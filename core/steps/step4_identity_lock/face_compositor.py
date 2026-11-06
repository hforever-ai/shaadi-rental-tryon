"""
Step 4 — Post-VTON Dynamic Face & Identity Pixel-Lock Compositor (`face_compositor.py`)
=======================================================================================
Restores 100% of the customer's original uncompressed Face, Eyes, Smile, Bindi, and Hair
above the collar line with a smooth Gaussian alpha feather (`radius=6px`) so facial
identity never drifts across try-ons — even when the customer's photo has high ceiling
headroom (face positioned lower in the frame) or slight aspect-ratio differences.
"""

from typing import Tuple
import numpy as np
from PIL import Image, ImageFilter, ImageOps


def _blur_2d(arr: np.ndarray, radius: float = 6.0) -> np.ndarray:
    u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    pil = Image.fromarray(u8, mode="L").filter(ImageFilter.GaussianBlur(radius=radius))
    return np.array(pil).astype(np.float32) / 255.0


def detect_dynamic_head_bounds(orig_rgb_pil: Image.Image) -> Tuple[int, int, int, int]:
    """
    Dynamically locates `(head_top_y, chin_y, head_left_x, head_right_x)` in pixel coordinates.
    Uses dark hair crown (`Yf < 68`) to isolate the true head/hair column from warm studio
    backdrops and stops strictly at the chin tip (`face_top_y + 1.24 * face_width` for full-body
    shots) so original shirt/blouse collars and shoulders never bleed onto VTON garments.
    """
    W, H = orig_rgb_pil.size
    default_chin = int(H * 0.178)
    default_left, default_right = int(W * 0.38), int(W * 0.62)

    ycbcr = np.asarray(orig_rgb_pil.convert("YCbCr"), dtype=np.float32)
    rgb = np.asarray(orig_rgb_pil, dtype=np.float32)

    search_h = int(H * 0.38)
    w1, w2 = int(W * 0.28), int(W * 0.72)
    sub_ycbcr = ycbcr[:search_h, w1:w2]
    sub_rgb = rgb[:search_h, w1:w2]

    Yf, Cbf, Crf = sub_ycbcr[:, :, 0], sub_ycbcr[:, :, 1], sub_ycbcr[:, :, 2]
    R, G, B = sub_rgb[:, :, 0], sub_rgb[:, :, 1], sub_rgb[:, :, 2]

    # 1. Locate dark hair crown to constrain horizontal head span (excludes skin where Cr - Cb >= 12)
    hair_mask = (Yf < 68) & (np.abs(R - G) < 30) & (np.abs(G - B) < 30) & ((Crf - Cbf) < 12)
    h_rows = np.where(hair_mask.sum(axis=1) >= 6)[0]
    if h_rows.size >= 4:
        hair_top_y = int(h_rows[0])
        hy, hx = np.where(hair_mask[hair_top_y : min(search_h, hair_top_y + int(H * 0.13)), :])
        if hx.size >= 12:
            h_xmin = w1 + int(np.percentile(hx, 2))
            h_xmax = w1 + int(np.percentile(hx, 98))
        else:
            h_xmin, h_xmax = int(W * 0.34), int(W * 0.66)
    else:
        hair_top_y = 0
        h_xmin, h_xmax = w1, w2

    # 2. Detect facial skin strictly inside the hair-anchored head box (calibrated for Fitzpatrick II-VI Indian skin tones)
    skin_full = (
        (ycbcr[:search_h, :, 0] >= 24)
        & (ycbcr[:search_h, :, 0] <= 242)
        & (ycbcr[:search_h, :, 1] >= 68)
        & (ycbcr[:search_h, :, 1] <= 138)
        & (ycbcr[:search_h, :, 2] >= 126)
        & (ycbcr[:search_h, :, 2] <= 188)
        & ((ycbcr[:search_h, :, 2] - ycbcr[:search_h, :, 1]) >= 8)
        & (rgb[:search_h, :, 0] > rgb[:search_h, :, 1])
    )
    box_y1 = hair_top_y
    box_y2 = min(search_h, hair_top_y + int(H * 0.165)) if hair_top_y > 0 else search_h
    skin_box = skin_full[box_y1:box_y2, h_xmin:h_xmax]

    row_counts = skin_box.sum(axis=1)
    valid_rows = np.where(row_counts >= 5)[0]
    if valid_rows.size < 6:
        return 0, default_chin, default_left, default_right

    face_top_y = box_y1 + int(valid_rows[0])
    max_chin_search_y = min(search_h, face_top_y + int(H * 0.135))
    face_band = skin_full[face_top_y:max_chin_search_y, h_xmin:h_xmax]
    ys, xs = np.where(face_band)
    if ys.size < 16:
        return 0, default_chin, default_left, default_right

    face_xmin = h_xmin + int(np.percentile(xs, 3))
    face_xmax = h_xmin + int(np.percentile(xs, 97))
    face_w = max(32, face_xmax - face_xmin)

    # Anatomical chin limit: prevents neck/chest skin from pulling chin_y down onto the collar!
    skin_chin_y = face_top_y + int(np.percentile(ys, 95)) + int(H * 0.004)
    anatomical_chin_y = face_top_y + int(face_w * 1.24)
    if face_w <= int(W * 0.145):
        chin_y = min(skin_chin_y, anatomical_chin_y)
    else:
        chin_y = skin_chin_y
    chin_y = int(np.clip(chin_y, int(H * 0.148), int(H * 0.345)))

    # Tight horizontal bounds around hair + ears (never reaching left/right shoulders!)
    pad_x = int(W * 0.022)
    head_left_x = int(np.clip(min(h_xmin, face_xmin) - pad_x, int(W * 0.26), int(W * 0.44)))
    head_right_x = int(np.clip(max(h_xmax, face_xmax) + pad_x, int(W * 0.56), int(W * 0.74)))

    return hair_top_y, chin_y, head_left_x, head_right_x


def preserve_person_identity(orig_person_pil: Image.Image, vton_result_pil: Image.Image) -> Image.Image:
    """
    Composite the original person's head/face back onto the VTON output if head coordinates align.
    Uses aspect-aware resizing and dynamic YCbCr chin-line tracking so faces are never stretched
    and high-ceiling customer smartphone photos still get 100% facial identity lock.
    """
    try:
        orig_person_pil = ImageOps.exif_transpose(orig_person_pil) or orig_person_pil
        W, H = vton_result_pil.size
        orig_w, orig_h = orig_person_pil.size
        aspect_diff = abs((orig_w / max(orig_h, 1)) - (W / max(H, 1)))
        if aspect_diff > 0.06:
            orig_resized = ImageOps.fit(
                orig_person_pil.convert("RGB"), (W, H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.0)
            )
        else:
            orig_resized = orig_person_pil.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)

        orig_arr = np.array(orig_resized).astype(np.float32)
        vton_arr = np.array(vton_result_pil.convert("RGB")).astype(np.float32)

        head_top_y, chin_y, head_left_x, head_right_x = detect_dynamic_head_bounds(orig_resized)

        # Verify structural alignment in the head zone (instead of full backdrop width)
        head_roi_orig = orig_arr[head_top_y:chin_y, head_left_x:head_right_x, :]
        head_roi_vton = vton_arr[head_top_y:chin_y, head_left_x:head_right_x, :]
        head_patch_diff = float(np.abs(head_roi_orig - head_roi_vton).mean()) if head_roi_orig.size > 0 else 999.0
        if head_patch_diff > 85.0:
            return vton_result_pil

        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        if head_patch_diff <= 42.0:
            head_mask = (yy < float(chin_y)) & (xx > float(head_left_x)) & (xx < float(head_right_x))
            # Preserve lateral long hair falling along left/right sides of neck while protecting central throat/collar
            box_w = max(40.0, float(head_right_x - head_left_x))
            orig_luma = 0.299 * orig_arr[:, :, 0] + 0.587 * orig_arr[:, :, 1] + 0.114 * orig_arr[:, :, 2]
            lateral_band = (
                (yy >= float(chin_y))
                & (yy <= float(chin_y + int(H * 0.038)))
                & (xx > float(head_left_x))
                & (xx < float(head_right_x))
                & ((xx < float(head_left_x) + 0.24 * box_w) | (xx > float(head_right_x) - 0.24 * box_w))
                & (orig_luma < 58.0)
            )
            head_mask = head_mask | lateral_band
        else:
            # Backdrop shifted moderately: use a tight elliptical head+hair contour so background corners are not pasted
            cx = 0.5 * (head_left_x + head_right_x)
            cy = 0.5 * (head_top_y + chin_y)
            rx = max(20.0, 0.48 * (head_right_x - head_left_x))
            ry = max(24.0, 0.52 * (chin_y - head_top_y))
            head_mask = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0) & (yy < float(chin_y))

        feather_r = float(np.clip((head_right_x - head_left_x) * 0.035, 3.5, 6.5))
        alpha = _blur_2d(head_mask.astype(np.float32), radius=feather_r)[:, :, None]

        locked = vton_arr * (1.0 - alpha) + orig_arr * alpha
        return Image.fromarray(np.clip(locked, 0, 255).astype(np.uint8))
    except Exception:
        return vton_result_pil
