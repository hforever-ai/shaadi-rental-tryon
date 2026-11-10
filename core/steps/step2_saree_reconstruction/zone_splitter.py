"""Step 2A — 3-Zone & Multi-Side Saree Auto-Splitter (`zone_splitter.py`).

Separates an undraped, folded, or multi-angle saree scan into 3 distinct textile components
while strictly preserving the original garment object ("Do Not Change the Object"):
  1. `body_swatch`: Main repeating silk/cotton body with Buti/Print motifs.
  2. `border_strip`: High-frequency Zari/Embroidery kinari strip (normalized horizontally: width > height).
  3. `pallu_panel`: Dense brocade/zari Aanchal panel (extracted from left/right/top/bottom or 2nd side photo).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any
import numpy as np
from PIL import Image, ImageOps


def _ornamentation_score(patch: np.ndarray) -> float:
    """Compute textile brocade/motif ornamentation density (gradient energy + local std)."""
    if patch.size == 0 or patch.shape[0] < 8 or patch.shape[1] < 8:
        return 0.0
    gray = patch.mean(axis=2).astype(np.float32)
    gy, gx = np.gradient(gray)
    edge_energy = float(np.hypot(gx, gy).mean())
    texture_std = float(np.std(gray)) * 0.35
    return edge_energy + texture_std


def extract_folded_saree_components(
    folded_pil: Image.Image,
    *,
    extra_garment_images: Sequence[Image.Image] | None = None,
) -> dict[str, Any]:
    """Extract `body_swatch`, `border_strip`, and `pallu_panel` from 1 to 3 garment side photos."""
    try:
        folded_pil = ImageOps.exif_transpose(folded_pil) or folded_pil
    except (OSError, ValueError):
        pass

    img_rgb = np.array(folded_pil.convert("RGB"))
    h, w, _ = img_rgb.shape

    # 1. Detect whether an outer table/counter background surrounds the saree
    pad_y = max(4, int(h * 0.04))
    pad_x = max(4, int(w * 0.04))
    edge_pixels = np.concatenate(
        [
            img_rgb[:pad_y, :, :].reshape(-1, 3),
            img_rgb[h - pad_y :, :, :].reshape(-1, 3),
            img_rgb[:, :pad_x, :].reshape(-1, 3),
            img_rgb[:, w - pad_x :, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_rgb = np.median(edge_pixels, axis=0)

    center_patch = img_rgb[int(h * 0.25) : int(h * 0.75), int(w * 0.25) : int(w * 0.75), :]
    center_rgb = np.median(center_patch.reshape(-1, 3), axis=0)
    bg_to_center_dist = float(np.linalg.norm(bg_rgb - center_rgb))

    fg_dist = np.linalg.norm(img_rgb.astype(np.float32) - bg_rgb[None, None, :], axis=2)
    fg_mask = fg_dist > 28.0
    fg_area_ratio = float(np.mean(fg_mask))

    # 2. Deskew rotated/tilted counter packets via Minimum-Area Bounding Box angle sweep
    skew_angle_deg = 0.0
    saree_crop = img_rgb
    if bg_to_center_dist > 34.0 and fg_area_ratio >= 0.22:
        ys, xs = np.where(fg_mask)
        if ys.size > 400:
            step = max(1, ys.size // 2500)
            sx = (xs[::step] - (w * 0.5)).astype(np.float32)
            sy = (ys[::step] - (h * 0.5)).astype(np.float32)
            angles = np.linspace(-38.0, 38.0, 77, dtype=np.float32)
            rads = np.deg2rad(angles)[:, None]
            cos_a = np.cos(rads)
            sin_a = np.sin(rads)
            rx = cos_a * sx[None, :] - sin_a * sy[None, :]
            ry = sin_a * sx[None, :] + cos_a * sy[None, :]
            w_span = np.percentile(rx, 96, axis=1) - np.percentile(rx, 4, axis=1)
            h_span = np.percentile(ry, 96, axis=1) - np.percentile(ry, 4, axis=1)
            areas = w_span * h_span
            zero_idx = 38
            best_idx = int(np.argmin(areas))
            best_angle = float(angles[best_idx])
            if abs(best_angle) >= 3.0 and areas[best_idx] < areas[zero_idx] * 0.93:
                skew_angle_deg = best_angle
                fill_bg = (int(bg_rgb[0]), int(bg_rgb[1]), int(bg_rgb[2]))
                deskewed_pil = folded_pil.convert("RGB").rotate(
                    -best_angle, resample=Image.Resampling.BILINEAR, expand=False, fillcolor=fill_bg
                )
                img_rgb = np.array(deskewed_pil)
                fg_dist = np.linalg.norm(img_rgb.astype(np.float32) - bg_rgb[None, None, :], axis=2)
                fg_mask = fg_dist > 28.0
                ys, xs = np.where(fg_mask)

        if ys.size > 200:
            ymin, ymax = int(np.percentile(ys, 6)), int(np.percentile(ys, 94))
            xmin, xmax = int(np.percentile(xs, 6)), int(np.percentile(xs, 94))
            if (ymax - ymin) >= int(h * 0.36) and (xmax - xmin) >= int(w * 0.36):
                saree_crop = img_rgb[ymin:ymax, xmin:xmax]

    ch, cw, _ = saree_crop.shape
    core = saree_crop[int(ch * 0.24) : int(ch * 0.64), int(cw * 0.24) : int(cw * 0.74)]
    core_median = np.median(core.reshape(-1, 3), axis=0)

    bh = max(20, int(ch * 0.20))
    bw = max(20, int(cw * 0.20))
    candidates = {
        "bottom": saree_crop[ch - bh :, :, :],
        "top": saree_crop[:bh, :, :],
        "right": np.rot90(saree_crop[:, cw - bw :, :]),
        "left": np.rot90(saree_crop[:, :bw, :]),
    }

    def _border_score(strip: np.ndarray) -> float:
        color_diff = float(np.linalg.norm(np.median(strip.reshape(-1, 3), axis=0) - core_median))
        return color_diff * 1.6 + _ornamentation_score(strip)

    best_side = max(candidates.keys(), key=lambda k: _border_score(candidates[k]))
    border_strip = candidates[best_side]
    if border_strip.shape[0] > border_strip.shape[1]:
        border_strip = np.rot90(border_strip)

    # 3. Orientation-adaptive Body vs Pallu separation (supports Left/Right/Top/Bottom Pallu placement)
    if best_side == "bottom":
        left_zone = saree_crop[int(ch * 0.06) : int(ch * 0.38), int(cw * 0.06) : int(cw * 0.48), :]
        right_zone = saree_crop[int(ch * 0.40) : int(ch * 0.74), int(cw * 0.52) : int(cw * 0.92), :]
        if _ornamentation_score(left_zone) > _ornamentation_score(right_zone) * 1.45:
            body_swatch, pallu_panel = right_zone, left_zone
        else:
            body_swatch, pallu_panel = left_zone, right_zone
    elif best_side == "top":
        left_zone = saree_crop[int(ch * 0.56) : int(ch * 0.92), int(cw * 0.06) : int(cw * 0.48), :]
        right_zone = saree_crop[int(ch * 0.24) : int(ch * 0.60), int(cw * 0.52) : int(cw * 0.92), :]
        if _ornamentation_score(left_zone) > _ornamentation_score(right_zone) * 1.45:
            body_swatch, pallu_panel = right_zone, left_zone
        else:
            body_swatch, pallu_panel = left_zone, right_zone
    elif best_side == "right":
        top_zone = saree_crop[int(ch * 0.06) : int(ch * 0.48), int(cw * 0.06) : int(cw * 0.74), :]
        bot_zone = saree_crop[int(ch * 0.52) : int(ch * 0.94), int(cw * 0.06) : int(cw * 0.74), :]
        if _ornamentation_score(top_zone) > _ornamentation_score(bot_zone) * 1.25:
            body_swatch, pallu_panel = bot_zone, top_zone
        else:
            body_swatch, pallu_panel = top_zone, bot_zone
    else:
        top_zone = saree_crop[int(ch * 0.06) : int(ch * 0.48), int(cw * 0.26) : int(cw * 0.94), :]
        bot_zone = saree_crop[int(ch * 0.52) : int(ch * 0.94), int(cw * 0.26) : int(cw * 0.94), :]
        if _ornamentation_score(top_zone) > _ornamentation_score(bot_zone) * 1.25:
            body_swatch, pallu_panel = bot_zone, top_zone
        else:
            body_swatch, pallu_panel = top_zone, bot_zone

    # 4. Multi-Side Override: When user uploads separate photos for Pallu (Photo 2) and/or Border (Photo 3)
    multi_side_count = 1
    if extra_garment_images:
        valid_extras = [img for img in extra_garment_images if isinstance(img, Image.Image)]
        if len(valid_extras) >= 1:
            pallu_panel = np.array(valid_extras[0].convert("RGB"))
            multi_side_count = 2
        if len(valid_extras) >= 2:
            raw_border = np.array(valid_extras[1].convert("RGB"))
            border_strip = np.rot90(raw_border) if raw_border.shape[0] > raw_border.shape[1] else raw_border
            multi_side_count = 3

    if body_swatch.size == 0 or body_swatch.shape[0] < 16 or body_swatch.shape[1] < 16:
        body_swatch = core
    if pallu_panel.size == 0 or pallu_panel.shape[0] < 16 or pallu_panel.shape[1] < 16:
        pallu_panel = border_strip

    saree_crop = np.ascontiguousarray(saree_crop)
    body_swatch = np.ascontiguousarray(body_swatch)
    border_strip = np.ascontiguousarray(border_strip)
    pallu_panel = np.ascontiguousarray(pallu_panel)

    dominant_rgb = tuple(int(v) for v in np.median(body_swatch.reshape(-1, 3), axis=0))
    border_rgb = tuple(int(v) for v in np.median(border_strip.reshape(-1, 3), axis=0))
    pallu_rgb = tuple(int(v) for v in np.median(pallu_panel.reshape(-1, 3), axis=0))

    return {
        "saree_crop": saree_crop,
        "body_swatch": body_swatch,
        "border_strip": border_strip,
        "pallu_panel": pallu_panel,
        "border_side": best_side,
        "dominant_rgb": dominant_rgb,
        "border_rgb": border_rgb,
        "pallu_rgb": pallu_rgb,
        "skew_angle_deg": skew_angle_deg,
        "multi_side_count": multi_side_count,
    }
