"""
ShaadiVastra — 3-Stage Folded (Unopened) Saree to Full Draped Saree Engine
===========================================================================
Solves the real Indian showroom problem:
  "Saree open hui hi nahi hai (The 5.5m saree is still folded on the counter/shelf)"

Pure NumPy + PIL implementation (zero external C-extension dependencies).

Pipeline:
  Stage 1 (Auto-Split Swatch & Border Extractor):
    - Analyzes a camera/counter photo of a FOLDED / UNOPENED saree.
    - Automatically removes any outer table/counter background and separates the Zari/Embroidery
      Border strip from the Main Silk Body + Buti swatch.
  Stage 2 (White-Saree / Canonical Base UV Pleat & Shadow Mapping):
    - Uses our canonical full-body Draped Saree Base Model (`static/catalog/SV-110.jpg`).
    - Precisely segments the Silk Body & Pleats vs. Diagonal Pallu & Hem Zari Border while keeping
      100% of the face, neck, forearms, and hands untouched.
    - Multiplies the customer's Folded Saree Body Swatch + Butis with the real 3D pleat shadows &
      silk specular highlights, and maps the Folded Saree's Border color/weave onto the Pallu & Hem border.
  Stage 3 (16-Bit FASHN VTON v1.5 / GPU Refinement):
    - Passes `[Customer Photo, Stage-2 Reconstructed Draped Saree]` into the 16-Bit Virtual Try-On engine
      so the unfolded saree fits naturally onto ANY customer or studio model!
"""

from pathlib import Path
from typing import Tuple, Dict, Any
import numpy as np
from PIL import Image, ImageFilter


STATIC_DIR = Path(__file__).parent / "static"


def _blur_2d(arr: np.ndarray, radius: float = 3.0) -> np.ndarray:
    """Fast 2D Gaussian blur via PIL ImageFilter."""
    u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    pil = Image.fromarray(u8, mode="L").filter(ImageFilter.GaussianBlur(radius=radius))
    return np.array(pil).astype(np.float32) / 255.0


def extract_folded_saree_components(folded_pil: Image.Image) -> Dict[str, Any]:
    """
    Stage 1: Given a camera photo of a folded/unopened saree, automatically locate:
      - `saree_crop`: Clean inner crop of the folded saree (strictly inside the cloth)
      - `body_swatch`: The main saree body fabric texture & motif (without crease or border)
      - `border_strip`: The Zari/golden border strip
      - `dominant_rgb`: Median RGB of the main body
      - `border_rgb`: Median RGB of the border strip
    """
    img_rgb = np.array(folded_pil.convert("RGB"))
    h, w, _ = img_rgb.shape

    # Auto-detect background from outer 4% border and crop strictly inside the folded cloth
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
        # Shrink bounding box by 6% inward to avoid any anti-aliased table edge or shadow
        ymin, ymax = int(np.percentile(ys, 6)), int(np.percentile(ys, 94))
        xmin, xmax = int(np.percentile(xs, 6)), int(np.percentile(xs, 94))
        saree_crop = img_rgb[ymin:ymax, xmin:xmax]
    else:
        saree_crop = img_rgb[int(h * 0.22) : int(h * 0.78), int(w * 0.22) : int(w * 0.78)]

    ch, cw, _ = saree_crop.shape

    # Detect which edge of the folded cloth contains the contrasting Zari border
    # Compare color + gradient against the central core of the cloth
    core = saree_crop[int(ch * 0.25) : int(ch * 0.65), int(cw * 0.25) : int(cw * 0.75)]
    core_median = np.median(core.reshape(-1, 3), axis=0)

    bh = max(16, int(ch * 0.20))
    bw = max(16, int(cw * 0.20))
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
        return color_diff * 1.5 + edge_energy

    best_side = max(candidates.keys(), key=lambda k: _border_score(candidates[k]))
    border_strip = candidates[best_side]

    # Extract clean main body swatch from the upper-middle interior (avoiding border & middle fold line)
    if best_side == "bottom":
        body_swatch = saree_crop[int(ch * 0.06) : int(ch * 0.44), int(cw * 0.08) : int(cw * 0.92), :]
    elif best_side == "top":
        body_swatch = saree_crop[int(ch * 0.54) : int(ch * 0.92), int(cw * 0.08) : int(cw * 0.92), :]
    elif best_side == "right":
        body_swatch = saree_crop[int(ch * 0.08) : int(ch * 0.45), int(cw * 0.06) : int(cw * 0.72), :]
    else:
        body_swatch = saree_crop[int(ch * 0.08) : int(ch * 0.45), int(cw * 0.28) : int(cw * 0.94), :]

    dominant_rgb = tuple(int(v) for v in np.median(body_swatch.reshape(-1, 3), axis=0))
    border_rgb = tuple(int(v) for v in np.median(border_strip.reshape(-1, 3), axis=0))

    return {
        "saree_crop": saree_crop,
        "body_swatch": body_swatch,
        "border_strip": border_strip,
        "border_side": best_side,
        "dominant_rgb": dominant_rgb,
        "border_rgb": border_rgb,
    }


def _create_seamless_tile(swatch: np.ndarray, target_h: int, target_w: int, tile_scale: int = 160) -> np.ndarray:
    """
    Creates a smooth mirrored textile repeat from the folded saree's body swatch
    so motifs/butis repeat across the 5.5m drape without any seam lines.
    """
    pil_tile = Image.fromarray(swatch.astype(np.uint8)).resize((tile_scale, tile_scale), Image.Resampling.LANCZOS)
    tile = np.array(pil_tile)
    top_row = np.concatenate([tile, np.fliplr(tile)], axis=1)
    full_tile = np.concatenate([top_row, np.flipud(top_row)], axis=0)

    reps_y = int(np.ceil(target_h / full_tile.shape[0])) + 1
    reps_x = int(np.ceil(target_w / full_tile.shape[1])) + 1
    tiled = np.tile(full_tile, (reps_y, reps_x, 1))[:target_h, :target_w, :]
    return tiled


def unfold_saree_to_draped_reference(folded_pil: Image.Image) -> Tuple[Image.Image, Dict[str, Any]]:
    """
    Stage 1 + Stage 2:
    Converts a FOLDED / UNOPENED saree photo into a full-body 768x1024 Draped Saree Reference
    using our Canonical Saree Drape Base (`SV-110.jpg`) + 3D Pleat Shadow Multiplication + Border Mapping.
    """
    comp = extract_folded_saree_components(folded_pil)
    body_swatch = comp["body_swatch"]
    border_rgb = np.array(comp["border_rgb"], dtype=np.float32)

    base_path = STATIC_DIR / "catalog" / "SV-110.jpg"
    if not base_path.exists():
        return folded_pil.convert("RGB").resize((768, 1024)), comp

    base_pil = Image.open(base_path).convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    base_rgb = np.array(base_pil).astype(np.float32)
    H, W, _ = base_rgb.shape

    # Convert canonical base to HSV (PIL HSV: H=0..255, S=0..255, V=0..255)
    hsv = np.array(base_pil.convert("HSV")).astype(np.float32)
    hue, sat, val = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    yy, xx = np.mgrid[0:H, 0:W]
    saree_zone = (yy >= 185) & (yy <= 955) & (xx >= 210) & (xx <= 555)

    # 1. Exact Silk Body & Blouse Mask:
    # In SV-110, the crimson silk body & blouse have pure crimson RGB (R > G * 2.05 and R - G > 45),
    # whereas warm human skin (face, neck, forearms, and clasped hands) has balanced R/G (R < G * 1.85).
    # This cleanly separates 100% of bare forearms, wrists, and fingers from the saree fabric!
    R, G, B = base_rgb[:, :, 0], base_rgb[:, :, 1], base_rgb[:, :, 2]
    silk_body_mask = (
        saree_zone
        & ((hue <= 10) | (hue >= 232))
        & (sat >= 135)
        & (R > G * 2.05)
        & ((R - G) > 46)
    )

    # 2. Exact Diagonal Pallu & Bottom Hem Zari Border Mask:
    # Exclude the clasped hands region (y in 340..495, x in 260..485 where skin saturation is lower)
    hands_zone = (yy >= 335) & (yy <= 500) & (xx >= 255) & (xx <= 350) | (
        (yy >= 335) & (yy <= 495) & (xx >= 325) & (xx <= 490) & (sat < 148)
    )
    necklace_zone = (yy < 245) & (xx >= 330) & (xx <= 440)
    zari_border_mask = (
        saree_zone
        & (~hands_zone)
        & (~necklace_zone)
        & (hue >= 15)
        & (hue <= 44)
        & (sat >= 115)
        & (val >= 95)
    )

    body_alpha = _blur_2d(silk_body_mask.astype(np.float32), radius=2.5)[:, :, None]
    border_alpha = _blur_2d(zari_border_mask.astype(np.float32), radius=2.5)[:, :, None]

    # 3. Extract 3D Pleat & Fold Shadow Map from the canonical silk body's luminance
    lum = (0.299 * base_rgb[:, :, 0] + 0.587 * base_rgb[:, :, 1] + 0.114 * base_rgb[:, :, 2]) / 255.0
    body_lums = lum[silk_body_mask]
    ref_lum = float(np.percentile(body_lums, 62)) if body_lums.size > 0 else 0.42
    shadow_map = np.clip(lum / max(ref_lum, 0.20), 0.28, 1.38)[:, :, None]

    # 4. Tile the customer's folded saree body swatch (with its woven butis/motifs) and warp along pleats
    tiled_body = _create_seamless_tile(body_swatch, H, W, tile_scale=150).astype(np.float32)
    gy, gx = np.gradient(lum)
    map_x = np.clip((xx + gx * 24.0).astype(np.int32), 0, W - 1)
    map_y = np.clip((yy + gy * 18.0).astype(np.int32), 0, H - 1)
    warped_body = tiled_body[map_y, map_x]

    # Apply real 3D saree pleat shadows & silk specular highlights
    shaded_body = np.clip(warped_body * shadow_map, 0, 255)

    # 5. Tint the Zari Border & Pallu Band to match the customer's folded saree border color while
    # preserving the fine woven zari brocade texture & fold shading of the canonical border
    border_lums = lum[zari_border_mask]
    ref_border_lum = float(np.percentile(border_lums, 55)) if border_lums.size > 0 else 0.65
    border_shadow = np.clip(lum / max(ref_border_lum, 0.25), 0.45, 1.35)[:, :, None]
    recolored_border = np.clip(
        0.55 * base_rgb + 0.45 * (border_rgb[None, None, :] * border_shadow),
        0,
        255,
    )

    # Composite onto canonical base
    out_rgb = base_rgb * (1.0 - body_alpha) + shaded_body * body_alpha
    out_rgb = out_rgb * (1.0 - border_alpha) + recolored_border * border_alpha
    out_pil = Image.fromarray(np.clip(out_rgb, 0, 255).astype(np.uint8))

    return out_pil, comp
