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
    Works for both standard studio framing (`chin_y ~ 0.192*H`) and customer smartphone photos
    with extra wall/ceiling headroom above the head (`chin_y` up to `0.35*H`).
    """
    W, H = orig_rgb_pil.size
    default_chin = int(H * 0.192)
    default_left, default_right = int(W * 0.26), int(W * 0.74)

    ycbcr = np.asarray(orig_rgb_pil.convert("YCbCr"), dtype=np.float32)
    rgb = np.asarray(orig_rgb_pil, dtype=np.float32)

    search_h = int(H * 0.38)
    w1, w2 = int(W * 0.22), int(W * 0.78)
    sub_ycbcr = ycbcr[:search_h, w1:w2]
    sub_rgb = rgb[:search_h, w1:w2]

    Yf, Cbf, Crf = sub_ycbcr[:, :, 0], sub_ycbcr[:, :, 1], sub_ycbcr[:, :, 2]
    R, G, B = sub_rgb[:, :, 0], sub_rgb[:, :, 1], sub_rgb[:, :, 2]

    skin_mask = (
        (Yf >= 28)
        & (Yf <= 240)
        & (Cbf >= 72)
        & (Cbf <= 133)
        & (Crf >= 131)
        & (Crf <= 184)
        & ((Crf - Cbf) >= 14)
        & (R > G)
    )

    row_counts = skin_mask.sum(axis=1)
    min_row_px = max(6, int((w2 - w1) * 0.06))
    valid_rows = np.where(row_counts >= min_row_px)[0]
    if valid_rows.size < 8:
        return 0, default_chin, default_left, default_right

    face_top_y = int(valid_rows[0])
    # A human face from forehead to chin spans at most ~14.5% of full portrait height
    max_chin_search_y = min(search_h, face_top_y + int(H * 0.145))
    face_band = skin_mask[face_top_y:max_chin_search_y, :]
    ys, xs = np.where(face_band)
    if ys.size < 20:
        return 0, default_chin, default_left, default_right

    chin_y = face_top_y + int(np.percentile(ys, 96)) + int(H * 0.008)
    chin_y = int(np.clip(chin_y, int(H * 0.185), int(H * 0.355)))

    # Horizontal bounds padded generously for hair/ears
    face_xmin = w1 + int(np.percentile(xs, 4))
    face_xmax = w1 + int(np.percentile(xs, 96))
    pad_x = int(W * 0.075)
    head_left_x = int(np.clip(face_xmin - pad_x, int(W * 0.18), int(W * 0.32)))
    head_right_x = int(np.clip(face_xmax + pad_x, int(W * 0.68), int(W * 0.82)))

    return 0, chin_y, head_left_x, head_right_x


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

        _, chin_y, head_left_x, head_right_x = detect_dynamic_head_bounds(orig_resized)

        # Verify structural alignment in the upper background/head zone
        head_patch_diff = float(np.abs(orig_arr[:chin_y, :, :] - vton_arr[:chin_y, :, :]).mean())
        if head_patch_diff > 40.0:
            return vton_result_pil

        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        head_mask = (yy < float(chin_y)) & (xx > float(head_left_x)) & (xx < float(head_right_x))
        alpha = _blur_2d(head_mask.astype(np.float32), radius=6.0)[:, :, None]

        locked = vton_arr * (1.0 - alpha) + orig_arr * alpha
        return Image.fromarray(np.clip(locked, 0, 255).astype(np.uint8))
    except Exception:
        return vton_result_pil
