"""
Step 2A — 3-Zone Saree Auto-Splitter (`zone_splitter.py`)
=========================================================
Separates an undraped or folded saree photo into 3 distinct textile components:
  1. `body_swatch`: Main repeating silk/cotton body with Buti/Print motifs.
  2. `border_strip`: High-frequency Zari/Embroidery kinari strip (normalized horizontally).
  3. `pallu_panel`: Dense brocade/zari Aanchal panel.
"""

from typing import Dict, Any
import numpy as np
from PIL import Image


def extract_folded_saree_components(folded_pil: Image.Image) -> Dict[str, Any]:
    """
    Given a camera/counter photo of a folded or semi-open saree, automatically strip
    the outer background and separate `body_swatch`, `border_strip`, and `pallu_panel`.
    """
    img_rgb = np.array(folded_pil.convert("RGB"))
    h, w, _ = img_rgb.shape

    edge_pixels = np.concatenate(
        [
            img_rgb[: max(4, int(h * 0.04)), :, :].reshape(-1, 3),
            img_rgb[h - max(4, int(h * 0.04)) :, :, :].reshape(-1, 3),
            img_rgb[:, : max(4, int(w * 0.04)), :].reshape(-1, 3),
            img_rgb[:, w - max(4, int(w * 0.04)) :, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_rgb = np.median(edge_pixels, axis=0)
    fg_dist = np.linalg.norm(img_rgb.astype(np.float32) - bg_rgb[None, None, :], axis=2)
    fg_mask = fg_dist > 28.0

    ys, xs = np.where(fg_mask)
    if ys.size > 100:
        ymin, ymax = int(np.percentile(ys, 6)), int(np.percentile(ys, 94))
        xmin, xmax = int(np.percentile(xs, 6)), int(np.percentile(xs, 94))
        saree_crop = img_rgb[ymin:ymax, xmin:xmax]
    else:
        saree_crop = img_rgb[int(h * 0.20) : int(h * 0.80), int(w * 0.20) : int(w * 0.80)]

    ch, cw, _ = saree_crop.shape
    core = saree_crop[int(ch * 0.22) : int(ch * 0.62), int(cw * 0.22) : int(cw * 0.72)]
    core_median = np.median(core.reshape(-1, 3), axis=0)

    bh = max(20, int(ch * 0.21))
    bw = max(20, int(cw * 0.21))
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

    if best_side == "bottom":
        body_swatch = saree_crop[int(ch * 0.06) : int(ch * 0.44), int(cw * 0.08) : int(cw * 0.88), :]
        pallu_panel = saree_crop[int(ch * 0.56) :, int(cw * 0.50) :, :]
    elif best_side == "top":
        body_swatch = saree_crop[int(ch * 0.54) : int(ch * 0.92), int(cw * 0.08) : int(cw * 0.88), :]
        pallu_panel = saree_crop[: int(ch * 0.44), int(cw * 0.50) :, :]
    elif best_side == "right":
        body_swatch = saree_crop[int(ch * 0.08) : int(ch * 0.45), int(cw * 0.06) : int(cw * 0.72), :]
        pallu_panel = border_strip
    else:
        body_swatch = saree_crop[int(ch * 0.08) : int(ch * 0.45), int(cw * 0.28) : int(cw * 0.94), :]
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
