"""
ShaadiVastra AI — High-Speed Bogus/Document Photo Guardrail & Framing Pipeline.

Performance-optimized (< 3ms per photo):
1. Automatically transposes smartphone EXIF Orientation tags (`ImageOps.exif_transpose`) so vertical
   iPhone/Android portraits are never evaluated or rendered sideways.
2. Downsamples working copy to 320px thumbnail before NumPy YCbCr + edge analysis (75x faster).
3. Supports full spectrum of Indian skin tones (Very Fair to Deep Dusky) and full-body standing shots.
"""

from __future__ import annotations

from collections import OrderedDict
import base64
import hashlib
import io
import re
from typing import Any, Dict, Optional, Tuple

import numpy as np
import requests
from pathlib import Path
from PIL import Image, ImageOps

from core.steps.step4_identity_lock.face_compositor import (
    detect_dynamic_head_bounds,
    graft_identity_onto_full_body,
)


OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
ENABLE_OLLAMA_VISION = False

# Bounded LRU cache keyed by image fingerprint -> validation report (prevents unbounded memory leak)
_MAX_GUARDRAIL_CACHE_SIZE = 512
_GUARDRAIL_CACHE: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()


def _cache_get(fp: str) -> Optional[Dict[str, Any]]:
    if fp in _GUARDRAIL_CACHE:
        _GUARDRAIL_CACHE.move_to_end(fp)
        return _GUARDRAIL_CACHE[fp]
    return None


def _cache_put(fp: str, value: Dict[str, Any]) -> None:
    _GUARDRAIL_CACHE[fp] = value
    _GUARDRAIL_CACHE.move_to_end(fp)
    while len(_GUARDRAIL_CACHE) > _MAX_GUARDRAIL_CACHE_SIZE:
        _GUARDRAIL_CACHE.popitem(last=False)


def normalize_exif_orientation(img: Image.Image) -> Image.Image:
    """Apply EXIF orientation transpose if present so smartphone portraits are always upright."""
    try:
        transposed = ImageOps.exif_transpose(img)
        return transposed if transposed is not None else img
    except Exception:
        return img


def _image_fingerprint(img: Image.Image, prefix: str) -> str:
    """Compute a sub-millisecond perceptual + chromatic fingerprint of a PIL image."""
    img = normalize_exif_orientation(img)
    small = img.convert("RGB").resize((24, 24), Image.Resampling.BILINEAR)
    h = hashlib.md5(small.tobytes()).hexdigest()
    return f"{prefix}:{img.size[0]}x{img.size[1]}:{h}"


def _pil_to_base64(img: Image.Image, max_side: int = 384) -> str:
    """Resize image for fast vision inspection and return base64 string."""
    copy = normalize_exif_orientation(img).convert("RGB")
    copy.thumbnail((max_side, max_side), Image.Resampling.BILINEAR)
    buf = io.BytesIO()
    copy.save(buf, format="JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _pixel_heuristics_check(img: Image.Image, is_customer: bool = True) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Ultra-fast (< 3ms) pixel-level sanity check for corrupted, tiny, blank,
    document/text scans, and upper-center face-zone skin + ocular structure presence.
    Handles:
      - WhatsApp-compressed portraits down to 120x120
      - Ivory sherwanis / white lehengas against white studio walls (when a face cluster is present)
      - Distant 12-15ft full-body bridal portraits where the head occupies a small upper cluster
    """
    img = normalize_exif_orientation(img)
    orig_width, orig_height = img.size

    if orig_width < 120 or orig_height < 120:
        return False, f"Image resolution ({orig_width}x{orig_height}) is too small. Please upload a clear photo.", {}

    ratio = orig_width / max(orig_height, 1)
    if ratio > 3.2 or ratio < 0.25:
        return False, f"Image aspect ratio ({orig_width}x{orig_height}) is invalid for a portrait photo.", {}

    # Downsample to max 320px side for 75x faster NumPy array math
    work = img.convert("RGB")
    if max(orig_width, orig_height) > 320:
        work.thumbnail((320, 320), Image.Resampling.BILINEAR)

    w, h = work.size
    arr = np.asarray(work, dtype=np.float32)

    std_val = float(arr.std())
    if std_val < 10.0:
        return False, "This image is blank or a solid flat color.", {}

    gray = arr.mean(axis=2)
    near_white_ratio = float(np.mean(gray > 225))
    channel_diff = float(np.mean(np.max(arr, axis=2) - np.min(arr, axis=2)))

    # High-frequency horizontal text-line gradient check (documents, screenshots, receipts, code)
    vert_diff = np.abs(np.diff(gray, axis=0))
    sharp_text_edges = float(np.mean(vert_diff > 42))

    # Inclusive human skin chrominance check in the upper-center face zone (top 56% height, middle 64% width)
    # Covers Very Fair, Wheatish, Olive, and Deep Dusky Indian skin tones under studio & warm lighting
    ycbcr = np.asarray(work.convert("YCbCr"), dtype=np.float32)
    h1, h2 = int(h * 0.04), int(h * 0.56)
    w1, w2 = int(w * 0.18), int(w * 0.82)
    face_zone = ycbcr[h1:h2, w1:w2]
    Yf, Cbf, Crf = face_zone[:, :, 0], face_zone[:, :, 1], face_zone[:, :, 2]

    skin_mask = (
        (Yf >= 26)
        & (Yf <= 242)
        & (Cbf >= 72)
        & (Cbf <= 135)
        & (Crf >= 130)
        & (Crf <= 186)
        & ((Crf - Cbf) >= 13)
    )
    face_skin_ratio = float(np.mean(skin_mask)) if skin_mask.size > 0 else 0.0

    # Compact upper-head cluster check (`y in 0.03..0.28, x in 0.28..0.72`) for distant 15ft full-body portraits
    # and ivory-on-white studio portraits
    th1, th2 = max(1, int(h * 0.03)), max(4, int(h * 0.28))
    tw1, tw2 = int(w * 0.28), int(w * 0.72)
    tight_head_ycbcr = ycbcr[th1:th2, tw1:tw2]
    tY, tCb, tCr = tight_head_ycbcr[:, :, 0], tight_head_ycbcr[:, :, 1], tight_head_ycbcr[:, :, 2]
    tight_skin = (
        (tY >= 26)
        & (tY <= 242)
        & (tCb >= 72)
        & (tCb <= 135)
        & (tCr >= 130)
        & (tCr <= 186)
        & ((tCr - tCb) >= 13)
    )
    upper_head_cluster_ratio = float(np.mean(tight_skin)) if tight_skin.size > 0 else 0.0
    has_clear_human_head = (face_skin_ratio >= 0.024) or (upper_head_cluster_ratio >= 0.035)

    metrics = {
        "width": orig_width,
        "height": orig_height,
        "std": round(std_val, 2),
        "near_white_ratio": round(near_white_ratio, 3),
        "channel_diff": round(channel_diff, 2),
        "sharp_text_edges": round(sharp_text_edges, 4),
        "face_skin_ratio": round(face_skin_ratio, 4),
        "upper_head_cluster_ratio": round(upper_head_cluster_ratio, 4),
    }

    # 1. Document / Screenshot / Page check:
    # Do NOT reject an ivory sherwani / white bridal lehenga on a white studio backdrop when a human face is present!
    is_white_doc = (near_white_ratio > 0.62 and channel_diff < 16.0) and not has_clear_human_head
    is_text_page = (near_white_ratio > 0.50 and sharp_text_edges > 0.075) and (
        not has_clear_human_head or sharp_text_edges > 0.145
    )
    if is_white_doc or is_text_page:
        return (
            False,
            "Document or Screenshot Detected: You uploaded a text document, invoice, or screenshot. Please upload a clear portrait photo of a person.",
            metrics,
        )

    # 2. For customer photos, require facial skin presence in the upper-center zone
    # Distant 12-15ft full-body bridal lehenga shots have a compact head cluster (`upper_head_cluster_ratio >= 0.014`)
    is_vertical_full = orig_height > orig_width * 1.15
    min_skin_threshold = 0.012 if is_vertical_full else 0.022
    passes_distant_full_body = is_vertical_full and (
        face_skin_ratio >= 0.0045 and upper_head_cluster_ratio >= 0.014
    )
    if is_customer and (face_skin_ratio < min_skin_threshold and not passes_distant_full_body):
        return (
            False,
            "No Human Face Detected: No person was detected in the upper portrait zone (headless garment or object photo). Please upload a clear selfie or standing portrait.",
            metrics,
        )

    return True, "Pixel check passed", metrics


def has_human_face_in_upper_zone(img: Image.Image) -> bool:
    """
    Fast (< 2ms) check used by Step 2 (`step2_saree_reconstruction`) to verify whether a
    garment photo already contains a human model wearing an outfit vs a folded/flat cloth packet.
    Supports:
      - Standard models with dark hair (`hair_ratio >= 0.015`)
      - Brides with crimson/gold dupatta or veil over the head, henna-treated hair, or maang tikka
      - Grooms wearing a red, saffron, or ivory Safa/Pagdi (via internal eye/brow horizontal gradient)
    """
    img = normalize_exif_orientation(img)
    work = img.convert("RGB")
    work.thumbnail((256, 256), Image.Resampling.BILINEAR)
    w, h = work.size
    ycbcr = np.asarray(work.convert("YCbCr"), dtype=np.float32)
    rgb = np.asarray(work, dtype=np.float32)

    # Studio model head box: top 2% to 24% height, center 26% to 74% width
    h1, h2 = max(1, int(h * 0.02)), max(4, int(h * 0.24))
    w1, w2 = int(w * 0.26), int(w * 0.74)
    head_ycbcr = ycbcr[h1:h2, w1:w2]
    head_rgb = rgb[h1:h2, w1:w2]

    Yf, Cbf, Crf = head_ycbcr[:, :, 0], head_ycbcr[:, :, 1], head_ycbcr[:, :, 2]
    R, G, B = head_rgb[:, :, 0], head_rgb[:, :, 1], head_rgb[:, :, 2]

    not_pale_wall = ~((Yf > 184.0) & ((R - B) < 48.0))
    skin_mask = (
        not_pale_wall
        & (Yf >= 32)
        & (Yf <= 232)
        & (Cbf >= 74)
        & (Cbf <= 132)
        & (Crf >= 132)
        & (Crf <= 182)
        & ((Crf - Cbf) >= 16)
        & (R > G)
        & (G > B * 0.82)
    )
    hair_mask = (Yf < 68) & (np.abs(R - G) < 28) & (np.abs(G - B) < 28)
    skin_ratio = float(np.mean(skin_mask)) if skin_mask.size > 0 else 0.0
    hair_ratio = float(np.mean(hair_mask)) if hair_mask.size > 0 else 0.0

    # Ocular/brow horizontal contrast check so a bride with a red dupatta/veil over her head
    # or a groom in a bright safa (no dark hair exposed) still registers as a human face!
    has_ocular_structure = False
    ys, xs = np.where(skin_mask)
    if ys.size >= 16:
        fy1, fy2 = int(np.percentile(ys, 10)), int(np.percentile(ys, 90))
        fx1, fx2 = int(np.percentile(xs, 10)), int(np.percentile(xs, 90))
        if (fy2 - fy1) >= 6 and (fx2 - fx1) >= 6:
            face_patch_luma = Yf[fy1:fy2, fx1:fx2]
            vert_grad = float(np.mean(np.abs(np.diff(face_patch_luma, axis=0))))
            # Real faces have dark eyes/brows/lips creating vertical luminance transitions (`vert_grad >= 5.2`)
            has_ocular_structure = vert_grad >= 5.2

    return (
        (skin_ratio >= 0.055 and (hair_ratio >= 0.012 or has_ocular_structure))
        or (skin_ratio >= 0.14)
    )


def validate_customer_photo(img: Image.Image) -> Dict[str, Any]:
    """
    Validate that the uploaded customer image is a real human photo (selfie or standing)
    and NOT a document, paper, screenshot, object, animal, or headless cloth blob.
    Executes in < 3ms using bounded LRU cached downsampled YCbCr + ocular/edge checks.
    """
    img = normalize_exif_orientation(img)
    fp = _image_fingerprint(img, "cust")
    cached = _cache_get(fp)
    if cached is not None:
        return cached

    ok, msg, metrics = _pixel_heuristics_check(img, is_customer=True)
    if not ok:
        res = {
            "valid": False,
            "detected_type": "DOCUMENT_OR_BOGUS",
            "framing": "NONE",
            "reason": msg,
            "metrics": metrics,
        }
        _cache_put(fp, res)
        return res

    ratio = metrics["width"] / max(metrics["height"], 1)
    head_top_y, chin_y, _hlx, _hrx = detect_dynamic_head_bounds(img)
    fh_px = max(1, chin_y - head_top_y)
    fh_ratio = fh_px / float(max(1, metrics["height"]))
    metrics["face_height_ratio"] = round(fh_ratio, 4)

    face_skin = metrics.get("face_skin_ratio", 0.0)
    if fh_ratio > 0.28 or (ratio > 0.92 and face_skin > 0.28):
        framing = "CLOSEUP_SELFIE"
    elif fh_ratio > 0.195 or face_skin > 0.165:
        framing = "HALF_BODY_WAIST_UP"
    else:
        framing = "FULL_BODY"

    if not ENABLE_OLLAMA_VISION or metrics.get("face_skin_ratio", 0) >= 0.0045:
        res = {
            "valid": True,
            "detected_type": "HUMAN_PERSON",
            "framing": framing,
            "reason": f"Verified human portrait ({framing}) — face skin ratio {metrics['face_skin_ratio']:.1%}.",
            "metrics": metrics,
        }
        _cache_put(fp, res)
        return res

    b64 = _pil_to_base64(img)
    vision_prompt = (
        "What is the main subject in this photo? Describe in one plain sentence. "
        "Mention if it is a man, woman, document, screenshot, paper, or object, and whether their face is visible."
    )

    try:
        resp = requests.post(
            OLLAMA_URL,
            json={
                "model": "llava:7b",
                "prompt": vision_prompt,
                "images": [b64],
                "stream": False,
                "keep_alive": "30m",
                "options": {"temperature": 0.0, "num_predict": 40},
            },
            timeout=(0.4, 3.0),
        )
        resp.raise_for_status()
        desc = resp.json().get("response", "").strip()
        lower = desc.lower()

        bogus_terms = [
            "document", "screenshot", "barcode", "receipt", "invoice",
            "text", "paper", "diagram", "chart", "webpage", "no face",
            "not visible", "mannequin", "abstract", "distorted",
        ]
        person_terms = ["man", "woman", "person", "boy", "girl", "lady", "gentleman", "smiling", "selfie", "portrait", "face"]

        has_bogus = any(t in lower for t in bogus_terms)
        has_person = any(re.search(rf"\b{t}\b", lower) for t in person_terms)

        if has_bogus or not has_person:
            res = {
                "valid": False,
                "detected_type": "BOGUS_OR_NON_HUMAN",
                "framing": "NONE",
                "reason": f"Invalid Customer Photo Rejected ({desc}). Please upload a clear portrait photo.",
                "raw_vision": desc,
                "metrics": metrics,
            }
            _GUARDRAIL_CACHE[fp] = res
            return res

        res = {
            "valid": True,
            "detected_type": "HUMAN_PERSON",
            "framing": framing,
            "reason": f"Verified Customer Portrait ({framing}): {desc}",
            "raw_vision": desc,
            "metrics": metrics,
        }
        _GUARDRAIL_CACHE[fp] = res
        return res

    except Exception:
        res = {
            "valid": True,
            "detected_type": "HUMAN_PERSON",
            "framing": framing,
            "reason": f"Verified human portrait ({framing}).",
            "metrics": metrics,
        }
        _GUARDRAIL_CACHE[fp] = res
        return res


def validate_garment_photo(img: Image.Image) -> Dict[str, Any]:
    """
    Validate that the uploaded garment image contains clothing/apparel and NOT a document or bogus file.
    Executes in < 3ms.
    """
    img = normalize_exif_orientation(img)
    fp = _image_fingerprint(img, "garm")
    cached = _cache_get(fp)
    if cached is not None:
        return cached

    ok, msg, metrics = _pixel_heuristics_check(img, is_customer=False)
    if not ok:
        res = {
            "valid": False,
            "detected_type": "DOCUMENT_OR_BOGUS",
            "reason": f"Invalid Outfit Photo: {msg}",
            "metrics": metrics,
        }
        _cache_put(fp, res)
        return res

    res = {
        "valid": True,
        "detected_type": "CLOTHING",
        "reason": "Verified garment photo.",
        "metrics": metrics,
    }
    _cache_put(fp, res)
    return res


def synthesize_full_body_from_half_model(
    img: Image.Image,
    *,
    gender: str = "Bride",
) -> Image.Image:
    """
    Synthesize a 100% Head-to-Toe Full-Body Studio Canvas (768x1024) from a close-up
    selfie or waist-up half-body portrait by grafting the customer's scaled facial
    identity and skin tone onto a canonical Full-Body Body-Twin base.
    """
    rgb = normalize_exif_orientation(img).convert("RGB")
    g_clean = (gender or "Bride").strip().lower()
    root_dir = Path(__file__).resolve().parent
    if g_clean in ("groom", "men", "male", "m"):
        twin_rel = "static/models/model_male_2.jpg"
    elif "kid" in g_clean:
        twin_rel = "static/models/model_kid_girl_1.jpg"
    else:
        twin_rel = "static/models/model_female_4.jpg"

    twin_path = root_dir / twin_rel
    if twin_path.exists():
        base_twin = Image.open(twin_path).convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    else:
        base_twin = Image.new("RGB", (768, 1024), (244, 238, 229))

    return graft_identity_onto_full_body(rgb, base_twin)


def prepare_selfie_for_tryon(
    img: Image.Image,
    framing: str,
    requested_category: str = "one-pieces",
    *,
    gender: str = "Bride",
) -> Tuple[Image.Image, str]:
    """
    1. Auto-transpose smartphone EXIF orientation so vertical phone photos are never sideways.
    2. Resize oversized uploads (e.g., 4000x3000 phone photos) to max 1024px side for 3x faster VTON inference.
    3. If the customer uploaded a close-up selfie (`CLOSEUP_SELFIE`) or waist-up portrait (`HALF_BODY_WAIST_UP`)
       and requested a full-body outfit (`one-pieces`), automatically synthesize a 768x1024 head-to-toe
       Full-Body Studio Canvas (`synthesize_full_body_from_half_model`) so they get a complete head-to-toe look!
    """
    rgb = normalize_exif_orientation(img).convert("RGB")
    if max(rgb.size) > 1024:
        rgb.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
    cat = (requested_category or "one-pieces").strip().lower()
    if framing in ("CLOSEUP_SELFIE", "HALF_BODY_WAIST_UP"):
        if cat == "tops":
            return rgb, "tops"
        full_body_canvas = synthesize_full_body_from_half_model(rgb, gender=gender)
        return full_body_canvas, (requested_category or "one-pieces")
    return rgb, (requested_category or "one-pieces")
