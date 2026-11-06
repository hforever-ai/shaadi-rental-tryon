"""
Step 2A — 3-Zone Saree Auto-Splitter (`zone_splitter.py`)
========================================================
Separates an undraped or folded saree photo into 3 distinct textile components:
  1. `body_swatch`: Main repeating silk/cotton body with Buti/Print motifs.
  2. `border_strip`: High-frequency Zari/Embroidery kinari strip (always normalized horizontally: width > height).
  3. `pallu_panel`: Dense brocade/zari Aanchal panel.

Handles both:
  - Counter/table photos with an outer wooden/studio background (e.g., `SV-117.jpg`)
  - 100% full-frame camera close-up scans (`📷 Scan Folded Saree`) where no table border is visible.
"""

from typing import Dict, Any
import numpy as np
from PIL import Image, ImageOps


def extract_folded_saree_components(folded_pil: Image.Image) -> Dict[str, Any]:
    """
    Given a camera/counter photo of a folded or semi-open saree, automatically strip
    any outer table background (if present) and separate `body_swatch`, `border_strip`, and `pallu_panel`.
    """
    try:
        folded_pil = ImageOps.exif_transpose(folded_pil) or folded_pil
    except Exception:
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

    # Only crop to `fg_mask` if the outer border is genuinely distinct from the center cloth
    # AND the foreground cloth occupies a substantial region (>= 38% of frame)
    saree_crop = img_rgb
    if bg_to_center_dist > 34.0 and fg_area_ratio >= 0.38:
        ys, xs = np.where(fg_mask)
        if ys.size > 200:
            ymin, ymax = int(np.percentile(ys, 6)), int(np.percentile(ys, 94))
            xmin, xmax = int(np.percentile(xs, 6)), int(np.percentile(xs, 94))
            if (ymax - ymin) >= int(h * 0.42) and (xmax - xmin) >= int(w * 0.42):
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
        gy, gx = np.gradient(strip.mean(axis=2).astype(np.float32))
        edge_energy = float(np.hypot(gx, gy).mean())
        return color_diff * 1.6 + edge_energy

    best_side = max(candidates.keys(), key=lambda k: _border_score(candidates[k]))
    border_strip = candidates[best_side]
    if border_strip.shape[0] > border_strip.shape[1]:
        border_strip = np.rot90(border_strip)

    if best_side == "bottom":
        # Sample main body swatch from the upper-left/top zone so any lower-right dupatta inset box (e.g. SV-118) is never caught
        body_swatch = saree_crop[int(ch * 0.06) : int(ch * 0.38), int(cw * 0.06) : int(cw * 0.56), :]
        pallu_panel = saree_crop[int(ch * 0.40) : int(ch * 0.74), int(cw * 0.52) : int(cw * 0.92), :]
    elif best_side == "top":
        body_swatch = saree_crop[int(ch * 0.56) : int(ch * 0.92), int(cw * 0.06) : int(cw * 0.56), :]
        pallu_panel = saree_crop[int(ch * 0.24) : int(ch * 0.60), int(cw * 0.52) : int(cw * 0.92), :]
    elif best_side == "right":
        body_swatch = saree_crop[int(ch * 0.08) : int(ch * 0.55), int(cw * 0.06) : int(cw * 0.72), :]
        pallu_panel = border_strip
    else:
        body_swatch = saree_crop[int(ch * 0.08) : int(ch * 0.55), int(cw * 0.28) : int(cw * 0.94), :]
        pallu_panel = border_strip

    # Guarantee non-empty swatches even on extreme aspect ratios
    if body_swatch.size == 0 or body_swatch.shape[0] < 16 or body_swatch.shape[1] < 16:
        body_swatch = core
    if pallu_panel.size == 0 or pallu_panel.shape[0] < 16 or pallu_panel.shape[1] < 16:
        pallu_panel = border_strip

    dominant_rgb = tuple(int(v) for v in np.median(body_swatch.reshape(-1, 3), axis=0))
    border_rgb = tuple(int(v) for v in np.median(border_strip.reshape(-1, 3), axis=0))

    return {
        "saree_crop": saree_crop,
        "body_swatch": body_swatch,
        "border_strip": border_strip,
        "pallu_panel": pallu_panel,
        "border_side": best_side,
        "dominant_rgb": dominant_rgb,
        "border_rgb": border_rgb,
    }
