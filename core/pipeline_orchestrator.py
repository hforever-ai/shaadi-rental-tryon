"""
ShaadiVastra Couture AI — End-to-End 4-Step Pipeline Orchestrator (`pipeline_orchestrator.py`)
==============================================================================================
Coordinates all 4 modular pipeline steps in strict sequence with Zero Gemini API calls:

  Step 1 (`core.steps.step1_guardrail`):
    - Validates customer portrait (`validate_customer_photo`), auto-transposes EXIF orientation,
      and prepares framing (`prepare_selfie_for_tryon`).
    - Validates uploaded garment photos (`validate_garment_photo`).

  Step 2 (`core.steps.step2_saree_reconstruction`):
    - Automatically unfolds & curve-warps folded/unopened sarees (`garment_photo_type == "folded-saree"` or `SV-117`)
      into a 3D cylindrical 7-pleat Nivi-drape reference (`unfold_saree_to_draped_reference`).
    - Edge-Case Guard: Verifies `not has_human_face_in_upper_zone(garment_img)` so if a customer selects or uploads
      a photo of a human model wearing a Lehenga/Sherwani while `folded-saree` is selected, it is never wrongly warped!

  Step 3 (`core.steps.step3_vton_engines`):
    - Dispatches to the requested 16-Bit VTON model via `dispatch_vton_engine`
      (Dedicated 24GB NVIDIA L4 GPU -> FASHN VTON v1.5 -> SDXL IDM-VTON -> Leffa -> Qwen-Image-Edit / FLUX.1-Kontext).

  Step 4 (`core.steps.step4_identity_lock`):
    - Applies `preserve_person_identity` to lock 100% of the customer's original uncompressed
      face, eyes, smile, and hair above the collar line (0.0% identity drift).
"""

from typing import Dict, Any, List, Optional, Tuple
from PIL import Image

from .steps.step1_guardrail import (
    normalize_exif_orientation,
    validate_customer_photo,
    validate_garment_photo,
    prepare_selfie_for_tryon,
    has_human_face_in_upper_zone,
    _image_fingerprint,
)
from .steps.step2_saree_reconstruction import (
    extract_folded_saree_components,
    unfold_saree_to_draped_reference,
    unfold_any_folded_garment,
    classify_fabric_physics_from_pixels,
    compose_multi_photo_reference_sheet,
)
from .catalog import get_outfit_by_id
from .steps.step3_vton_engines import dispatch_vton_engine
from .steps.step4_identity_lock import preserve_person_identity

FOLDED_GARMENT_TYPES = {
    "folded-saree",
    "folded-salwar",
    "folded-lehenga",
    "folded-kurta",
    "folded-sherwani",
    "folded-shirting",
    "folded-suiting",
}

PRESET_FOLDED_MAP = {
    "SV-117": "folded-saree",
    "SV-118": "folded-salwar",
    "SV-119": "folded-shirting",
    "SV-120": "folded-kurta",
    "SV-128": "folded-salwar",
}

DAILY_MIX_MATCH_SKUS = {"SV-115", "SV-116", "SV-125", "SV-127"}


def enforce_garment_category(
    preset_design_id: Optional[str],
    garment_photo_type: Optional[str],
    requested_category: Optional[str],
) -> str:
    """
    Server-side cross-validation between `preset_design_id`, `garment_photo_type`, and `category`.
    Allows `tops` / `bottoms` mix-and-match for daily Kurtis & Shirt-Pant sets (`DAILY_MIX_MATCH_SKUS`)
    while locking full-ensemble Sarees, Lehengas, Sherwanis, and folded packets to `one-pieces`.
    """
    clean_id = (preset_design_id or "").strip().upper()
    gtype = (garment_photo_type or "model").strip().lower()
    cat = (requested_category or "one-pieces").strip().lower()
    valid_cat = cat if cat in ("one-pieces", "tops", "bottoms") else "one-pieces"
    if gtype in FOLDED_GARMENT_TYPES:
        return "one-pieces"
    if clean_id in DAILY_MIX_MATCH_SKUS:
        return valid_cat
    if clean_id.startswith("SV-"):
        return "one-pieces"
    return valid_cat


def compute_tryon_cache_key(
    person_img: Image.Image,
    garment_img: Optional[Image.Image] = None,
    provider: str = "free-gpu-pool",
    category: str = "one-pieces",
    garment_photo_type: str = "model",
    drape_style: Optional[str] = None,
    backdrop: Optional[str] = None,
    accessories: Optional[str] = None,
    kiosk_style: Optional[str] = None,
    prompt: Optional[str] = None,
    seed: Optional[int] = None,
    extra_garment_images: Optional[List[Image.Image]] = None,
) -> str:
    """
    Computes a collision-free cache key BEFORE Step 2 saree unfolding so that:
      1. Different folded sarees (which get warped onto the same canonical pose template) never collide.
      2. Multi-side uploads (`extra_garment_images` for Pallu/Border sides) produce distinct fingerprints.
      3. Changing `accessories`, `drape_style`, `backdrop`, `kiosk_style`, or `seed` always produces a distinct key.
    """
    m_fp = _image_fingerprint(person_img, "m")
    if garment_img is not None:
        g_fp = _image_fingerprint(garment_img, "g")
        if extra_garment_images:
            extra_fps = "+".join(
                _image_fingerprint(ext_img, f"g{idx + 2}")
                for idx, ext_img in enumerate(extra_garment_images)
                if isinstance(ext_img, Image.Image)
            )
            if extra_fps:
                g_fp = f"{g_fp}+{extra_fps}"
    else:
        g_fp = f"kiosk:{kiosk_style or 'default'}|{(prompt or '')[:80]}"

    resolved_seed = seed if seed is not None else 42
    return (
        f"{m_fp}|{g_fp}|{provider}|{category}|{garment_photo_type or 'model'}|"
        f"{drape_style or ''}|{backdrop or ''}|{accessories or ''}|{kiosk_style or ''}|{resolved_seed}"
    )


def run_step2_if_folded_saree(
    images_list: List[Image.Image],
    garment_photo_type: Optional[str] = "model",
    preset_design_id: Optional[str] = None,
    effective_category: str = "one-pieces",
    drape_style: Optional[str] = "Nivi Classic Drape",
) -> Tuple[List[Image.Image], str, str, Optional[Dict[str, Any]]]:
    """
    Runs Step 2 (`step2_saree_reconstruction`) when a folded/unopened saree is selected or scanned.
    Includes an automatic safety guard: if `images_list[1]` already contains a human model wearing
    an outfit (e.g. Lehenga `SV-102` or Sherwani `SV-101`), it skips unfolding even if the user
    left `garment_photo_type == 'folded-saree'` active in the UI.
    """
    saree_comp = None
    clean_id = (preset_design_id or "").strip()
    preset_folded_type = PRESET_FOLDED_MAP.get(clean_id)
    is_other_catalog_outfit = bool(clean_id and clean_id not in PRESET_FOLDED_MAP)
    gtype = (garment_photo_type or "model").strip().lower()

    if len(images_list) > 1 and (gtype in FOLDED_GARMENT_TYPES or preset_folded_type):
        if is_other_catalog_outfit:
            return images_list, "model", effective_category, None
        # For custom uploads with a folded-* type, ensure it is not a photo of a person wearing a dress
        if not preset_folded_type and has_human_face_in_upper_zone(images_list[1]):
            return images_list, "model", effective_category, None

        target_folded_type = preset_folded_type if (preset_folded_type and gtype == "model") else gtype
        extra_sides = images_list[2:] if len(images_list) > 2 else None
        unfolded_pil, saree_comp = unfold_any_folded_garment(
            images_list[1],
            target_folded_type,
            drape_style=drape_style or "Nivi Classic Drape",
            extra_garment_images=extra_sides,
        )
        images_list[1] = unfolded_pil
        garment_photo_type = "model"
        effective_category = "one-pieces"
    return images_list, (garment_photo_type or "model"), effective_category, saree_comp


def run_step3_and_step4_vton(
    provider: str,
    images_list: List[Image.Image],
    effective_category: str = "one-pieces",
    garment_photo_type: str = "model",
    kiosk_style: Optional[str] = None,
    prompt: Optional[str] = None,
    steps: Optional[int] = None,
    guidance: Optional[float] = None,
    seed: Optional[int] = None,
) -> Tuple[Image.Image, str]:
    """
    Executes Step 3 (Model-Wise 16-Bit VTON Router) followed immediately by
    Step 4 (100% Face & Head Identity Pixel-Lock Compositor).
    Returns `(locked_result_pil, engine_used_label)`.
    """
    result_images, engine_used_label = dispatch_vton_engine(
        provider=provider,
        images_list=images_list,
        effective_category=effective_category,
        garment_photo_type=garment_photo_type,
        kiosk_style=kiosk_style,
        prompt=prompt,
        steps=steps,
        guidance=guidance,
        seed=seed,
    )
    if not result_images:
        raise RuntimeError("VTON engine returned no output images")

    raw_result = result_images[0]
    if raw_result.mode != "RGB":
        raw_result = raw_result.convert("RGB")

    # Step 4: 100% Face & Identity Pixel-Lock
    locked_result = preserve_person_identity(images_list[0], raw_result)
    return locked_result, engine_used_label


def build_multi_photo_vton_conditioning(
    images_list: List[Image.Image],
    preset_design_id: Optional[str] = None,
    base_prompt: Optional[str] = None,
) -> Tuple[str, Dict[str, Any]]:
    """
    Zero-Silo Multi-Photo & Catalog 4-Zone Conditioning for Step 3 VTON:
    Extracts Zone 1 (Silhouette), Zone 2 (Neck/Yoke/Pallu), Zone 3 (4x Macro Weave & Hex),
    and Zone 4 (Border/Hem/Companion) from `images_list[1:]` and injects fabric physics into `prompt`.
    """
    prompt_out = base_prompt or ""
    if len(images_list) < 2:
        return prompt_out, {"num_input_photos": 0, "zones_extracted": [], "texture_lock_confidence_pct": 0.0}
    clean_id = (preset_design_id or "SV-125").strip() or "SV-125"
    scan_mode = "multi_angle_scan" if len(images_list) > 2 else "catalog_multi_zone"
    _sheet, meta = compose_multi_photo_reference_sheet(
        images_list[1:], design_id=clean_id, scan_mode=scan_mode
    )
    directive = (
        f"\n4-ZONE MULTI-PHOTO GARMENT CONDITIONING ({meta['num_input_photos']} views -> 4 zones, "
        f"Confidence {meta['texture_lock_confidence_pct']}%): "
        f"Lock Dominant Color {meta['dominant_hex']}, Drape Physics '{meta['drape_physics_label']}', "
        f"Weave Energy {meta['weave_energy']}, Zones: {', '.join(meta['zones_extracted'])}."
    )
    return f"{prompt_out}{directive}", meta
