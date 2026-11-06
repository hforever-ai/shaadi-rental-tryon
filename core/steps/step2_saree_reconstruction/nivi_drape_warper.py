"""
Step 2B — Cylindrical 7-Pleat, Diagonal Pallu Aanchal & Contrast Blouse Nivi-Drape Warper (`nivi_drape_warper.py`)
==================================================================================================================
Maps the 3 extracted saree components (`body_swatch`, `border_strip`, `pallu_panel`) onto a 3D Nivi Saree silhouette:
  1. `body_swatch` -> Cylindrical 7-pleat foreshortening wave across the lower skirt & pleats.
  2. `pallu_panel` -> Diagonal perspective-warped Shoulder Aanchal drape (`y in 195..435, x in 350..515`).
  3. `border_strip` -> Diagonal shoulder-to-hip Zari border + sinusoidal bottom pleat hem.
  4. `blouse_mask` -> Contrast Border/Pallu-matched Designer Choli Blouse + Gold Zari Sleeve Cuff Kinari.
"""

import functools
from pathlib import Path
from typing import Tuple, Dict, Any
import numpy as np
from PIL import Image, ImageFilter

from .zone_splitter import extract_folded_saree_components

STATIC_DIR = Path(__file__).resolve().parents[3] / "static"


@functools.lru_cache(maxsize=8)
def _get_coord_grid(H: int, W: int) -> Tuple[np.ndarray, np.ndarray]:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yy.setflags(write=False)
    xx.setflags(write=False)
    return yy, xx


def _blend_linear_rgb(base_arr: np.ndarray, target_arr: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """
    Gamma-aware linear-light RGB blend (`sRGB -> linear -> blend -> sRGB`).
    Prevents dark/muddy transition fringes on high-contrast Zari & Silk edges.
    """
    b_lin = np.square(np.clip(base_arr, 0.0, 255.0) / 255.0)
    t_lin = np.square(np.clip(target_arr, 0.0, 255.0) / 255.0)
    mixed_lin = b_lin * (1.0 - alpha) + t_lin * alpha
    return np.sqrt(np.clip(mixed_lin, 0.0, 1.0)) * 255.0


def _blur_2d(arr: np.ndarray, radius: float = 3.0) -> np.ndarray:
    u8 = np.clip(np.nan_to_num(arr, nan=0.0) * 255.0, 0, 255).astype(np.uint8)
    pil = Image.fromarray(u8, mode="L").filter(ImageFilter.GaussianBlur(radius=radius))
    return np.array(pil).astype(np.float32) / 255.0


def _create_seamless_tile(swatch: np.ndarray, target_h: int, target_w: int, tile_scale: int = 150) -> np.ndarray:
    contig = np.ascontiguousarray(swatch.astype(np.uint8))
    pil_tile = Image.fromarray(contig).resize((tile_scale, tile_scale), Image.Resampling.LANCZOS)
    tile = np.array(pil_tile)
    top_row = np.concatenate([tile, np.fliplr(tile)], axis=1)
    full_tile = np.concatenate([top_row, np.flipud(top_row)], axis=0)

    reps_y = int(np.ceil(target_h / full_tile.shape[0])) + 1
    reps_x = int(np.ceil(target_w / full_tile.shape[1])) + 1
    tiled = np.tile(full_tile, (reps_y, reps_x, 1))[:target_h, :target_w, :]
    return tiled


def _warp_pallu_onto_shoulder_aanchal(pallu_panel: np.ndarray, H: int, W: int) -> np.ndarray:
    """
    Perspective-warps the extracted `pallu_panel` (Zone 2 brocade/motif panel) along the
    diagonal shoulder-to-chest Nivi Aanchal trajectory (`(485, 200) -> (355, 440)`).
    """
    panel_h, panel_w = 220, 260
    norm_panel = np.array(
        Image.fromarray(np.ascontiguousarray(pallu_panel.astype(np.uint8))).resize((panel_w, panel_h), Image.Resampling.LANCZOS)
    ).astype(np.float32)
    mirrored = np.concatenate([norm_panel, np.fliplr(norm_panel)], axis=1)
    tiled_pallu = np.concatenate([mirrored, np.flipud(mirrored)], axis=0)
    ph, pw, _ = tiled_pallu.shape

    yy, xx = _get_coord_grid(H, W)
    dx, dy = 355.0 - 485.0, 440.0 - 200.0
    length = float(np.hypot(dx, dy))
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux

    rx = xx - 485.0
    ry = yy - 200.0
    u_coord = rx * ux + ry * uy
    v_coord = rx * nx + ry * ny

    u_idx = np.clip((u_coord * 1.35) % pw, 0, pw - 1).astype(np.int32)
    v_idx = np.clip(((v_coord + 140.0) * 1.25) % ph, 0, ph - 1).astype(np.int32)
    return tiled_pallu[v_idx, u_idx]


def _warp_border_along_diagonal_and_hem(border_strip: np.ndarray, H: int, W: int) -> np.ndarray:
    strip_h, strip_w = 110, 240
    norm_strip = np.array(
        Image.fromarray(np.ascontiguousarray(border_strip.astype(np.uint8))).resize((strip_w, strip_h), Image.Resampling.LANCZOS)
    ).astype(np.float32)
    long_strip = np.concatenate([norm_strip, np.fliplr(norm_strip)] * 4, axis=1)
    lh, lw, _ = long_strip.shape

    yy, xx = _get_coord_grid(H, W)
    dx, dy = 325.0 - 485.0, 650.0 - 205.0
    length = float(np.hypot(dx, dy))
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux

    rx = xx - 485.0
    ry = yy - 205.0
    u_coord = rx * ux + ry * uy
    v_coord = rx * nx + ry * ny

    diag_u_idx = np.clip(u_coord * 1.4, 0, lw - 1).astype(np.int32)
    diag_v_idx = np.clip(((v_coord + 55.0) / 110.0) * (lh - 1), 0, lh - 1).astype(np.int32)
    diag_warped = long_strip[diag_v_idx, diag_u_idx]

    pleat_wave = np.sin((xx - 280.0) / 18.0) * 8.0
    hem_u_idx = np.clip((xx * 1.6), 0, lw - 1).astype(np.int32)
    hem_v_idx = np.clip((((yy + pleat_wave) - 815.0) / 115.0) * (lh - 1), 0, lh - 1).astype(np.int32)
    hem_warped = long_strip[hem_v_idx, hem_u_idx]

    lower_weight = np.clip((yy - 730.0) / 40.0, 0.0, 1.0)[:, :, None]
    return diag_warped * (1.0 - lower_weight) + hem_warped * lower_weight


def unfold_saree_to_draped_reference(
    folded_pil: Image.Image,
    drape_style: str = "Nivi Classic Drape",
) -> Tuple[Image.Image, Dict[str, Any]]:
    """
    Converts a FOLDED / UNOPENED saree photo into a full-body 768x1024 Draped Saree Reference
    supporting Regional Indian Saree Draping Geometries:
      - `Nivi Classic Drape` (Default pan-India left-shoulder pallu + 7 pleats)
      - `Gujarati Seedha Pallu` (Right-shoulder front-fan pallu with reverse diagonal border)
      - `Maharashtrian Nauvari Kashta` (Center vertical Ochha border between lower pleats)
      - `Bengali Athpourey Drape` (Double-shoulder broad border box-pleat drape)
    """
    comp = extract_folded_saree_components(folded_pil)
    body_swatch = comp["body_swatch"]
    border_strip = comp["border_strip"]
    pallu_panel = comp["pallu_panel"]
    dominant_rgb = np.array(comp["dominant_rgb"], dtype=np.float32)
    border_rgb = np.array(comp["border_rgb"], dtype=np.float32)
    style_lower = (drape_style or "Nivi Classic Drape").lower()

    base_path = STATIC_DIR / "catalog" / "template_SV-110.jpg"
    if not base_path.exists():
        base_path = STATIC_DIR / "catalog" / "SV-110.jpg"
    if not base_path.exists():
        comp["pallu_mapped"] = False
        comp["blouse_styled"] = False
        return folded_pil.convert("RGB").resize((768, 1024)), comp

    base_pil = Image.open(base_path).convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    base_rgb = np.array(base_pil).astype(np.float32)
    H, W, _ = base_rgb.shape

    hsv = np.array(base_pil.convert("HSV")).astype(np.float32)
    hue, sat, val = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    yy, xx = _get_coord_grid(H, W)
    saree_zone = (yy >= 185) & (yy <= 955) & (xx >= 210) & (xx <= 555)

    R, G, B = base_rgb[:, :, 0], base_rgb[:, :, 1], base_rgb[:, :, 2]
    # Protect bare forearms, wrists, and fingers holding the pleats (where skin has G > B * 1.12 and R < G * 2.35)
    hands_zone = (
        ((yy >= 310) & (yy <= 435) & (xx >= 245) & (xx <= 355) & (sat < 195))
        | ((yy >= 310) & (yy <= 415) & (xx >= 420) & (xx <= 525) & (sat < 195))
        | ((yy >= 340) & (yy <= 515) & (xx >= 320) & (xx <= 490) & ((sat < 168) | (G > B * 1.15)))
    )
    necklace_zone = (yy < 245) & (xx >= 330) & (xx <= 440)
    silk_body_mask = (
        saree_zone
        & (~hands_zone)
        & ((hue <= 10) | (hue >= 232))
        & (sat >= 135)
        & (R > G * 2.05)
        & ((R - G) > 46)
    )
    zari_border_mask = (
        saree_zone
        & (~hands_zone)
        & (~necklace_zone)
        & (hue >= 15)
        & (hue <= 44)
        & (sat >= 115)
        & (val >= 95)
    )

    # 1. Dedicated Shoulder Pallu Aanchal Zone (upper-right shoulder & diagonal chest drape)
    pallu_aanchal_mask = (
        silk_body_mask
        & (yy >= 195)
        & (yy <= 445)
        & (xx >= 345)
        & (xx <= 505)
        & (~necklace_zone)
    )

    # 2. Dedicated Choli Blouse Sleeve & Bodice Zone + Sleeve Zari Cuff Kinari
    blouse_mask = (
        silk_body_mask
        & (yy >= 195)
        & (yy <= 348)
        & ((xx <= 318) | (xx >= 468))
    )
    sleeve_kinari_mask = blouse_mask & (yy >= 304) & (yy <= 348)

    # Regional Indian Drape Geometry Modifiers (Gujarati Seedha Pallu / Maharashtrian Nauvari / Bengali)
    regional_drape = "nivi-classic"
    if "gujarati" in style_lower or "seedha" in style_lower or "marwari" in style_lower:
        regional_drape = "gujarati-seedha-pallu"
        # Mirror pallu & diagonal border across vertical torso centerline (x=384) for Right-Shoulder Seedha Pallu!
        pallu_aanchal_mask = np.fliplr(pallu_aanchal_mask) & silk_body_mask
        zari_border_mask = (np.fliplr(zari_border_mask) | (zari_border_mask & (yy > 740))) & saree_zone & (~hands_zone)
    elif "nauvari" in style_lower or "maharashtrian" in style_lower:
        regional_drape = "maharashtrian-nauvari"
        # Add center vertical Kashta/Ochha Zari border strip down the lower legs (x=362..406, y=540..940)
        nauvari_center_strip = silk_body_mask & (yy >= 540) & (yy <= 940) & (xx >= 362) & (xx <= 406)
        zari_border_mask = zari_border_mask | nauvari_center_strip
    elif "bengali" in style_lower or "athpourey" in style_lower:
        regional_drape = "bengali-athpourey"
        # Broaden pallu across both shoulders + broad double border for Bengali Athpourey drape
        pallu_aanchal_mask = silk_body_mask & (yy >= 195) & (yy <= 465) & (xx >= 275) & (xx <= 505) & (~necklace_zone)
        bengali_upper_border = silk_body_mask & (yy >= 445) & (yy <= 485) & (xx >= 275) & (xx <= 490)
        zari_border_mask = zari_border_mask | bengali_upper_border

    body_alpha = _blur_2d(silk_body_mask.astype(np.float32), radius=2.5)[:, :, None]
    pallu_alpha = _blur_2d(pallu_aanchal_mask.astype(np.float32), radius=6.5)[:, :, None]
    blouse_alpha = _blur_2d(blouse_mask.astype(np.float32), radius=3.0)[:, :, None]
    kinari_alpha = _blur_2d(sleeve_kinari_mask.astype(np.float32), radius=2.0)[:, :, None]
    border_alpha = _blur_2d(zari_border_mask.astype(np.float32), radius=2.5)[:, :, None]

    lum = (0.299 * R + 0.587 * G + 0.114 * B) / 255.0
    body_lums = lum[silk_body_mask]
    ref_lum = float(np.percentile(body_lums, 62)) if body_lums.size > 0 else 0.42
    shadow_map = np.clip(lum / max(ref_lum, 0.20), 0.28, 1.38)[:, :, None]

    # Step A: Cylindrical 7-Pleat Foreshortened Main Body
    tiled_body = _create_seamless_tile(body_swatch, H, W, tile_scale=150).astype(np.float32)
    gy, gx = np.gradient(lum)
    pleat_phase = (xx - 310.0) / 19.0
    cyl_compress_x = np.where(yy > 460, np.sin(pleat_phase) * 9.5, 0.0)
    cyl_wave_y = np.where(yy > 460, np.cos(pleat_phase) * 4.5, 0.0)

    map_x = np.clip((xx + gx * 24.0 + cyl_compress_x).astype(np.int32), 0, W - 1)
    map_y = np.clip((yy + gy * 18.0 + cyl_wave_y).astype(np.int32), 0, H - 1)
    warped_body = tiled_body[map_y, map_x]
    shaded_body = np.clip(warped_body * shadow_map, 0, 255)

    # Step B: Dedicated `pallu_panel` Warped onto Shoulder Aanchal
    warped_pallu_tex = _warp_pallu_onto_shoulder_aanchal(pallu_panel, H, W)
    shaded_pallu = np.clip((0.48 * warped_pallu_tex + 0.52 * warped_body) * shadow_map, 0, 255)

    # Step C: Contrast Border-Matched Designer Blouse + Gold Zari Sleeve Cuff Kinari
    # Rich royal brocade blouse: deepened body silk woven with 38% Zari border sheen
    blouse_tint = 0.62 * (dominant_rgb * 0.78) + 0.38 * border_rgb
    shaded_blouse = np.clip(
        (0.55 * warped_body + 0.45 * blouse_tint[None, None, :]) * shadow_map,
        0,
        255,
    )

    # Step D: Curve-Warped Diagonal & Hem Zari Border + Sleeve Kinari Cuff
    warped_border_tex = _warp_border_along_diagonal_and_hem(border_strip, H, W)
    border_lums = lum[zari_border_mask]
    ref_border_lum = float(np.percentile(border_lums, 55)) if border_lums.size > 0 else 0.65
    border_shadow = np.clip(lum / max(ref_border_lum, 0.25), 0.42, 1.35)[:, :, None]

    shaded_border = np.clip(
        (0.62 * warped_border_tex + 0.38 * border_rgb[None, None, :]) * border_shadow,
        0,
        255,
    )

    # Composite layers in physical textile order:
    # 1. Main Body Pleats -> 2. Shoulder Pallu Aanchal -> 3. Contrast Blouse -> 4. Sleeve Kinari & Zari Border
    out_rgb = base_rgb * (1.0 - body_alpha) + shaded_body * body_alpha
    out_rgb = out_rgb * (1.0 - pallu_alpha) + shaded_pallu * pallu_alpha
    out_rgb = out_rgb * (1.0 - blouse_alpha) + shaded_blouse * blouse_alpha
    out_rgb = out_rgb * (1.0 - kinari_alpha) + shaded_border * kinari_alpha
    out_rgb = out_rgb * (1.0 - border_alpha) + shaded_border * border_alpha
    out_pil = Image.fromarray(np.clip(out_rgb, 0, 255).astype(np.uint8))

    comp["pallu_mapped"] = True
    comp["pallu_aanchal_pixels"] = int(pallu_aanchal_mask.sum())
    comp["blouse_styled"] = True
    comp["blouse_pixels"] = int(blouse_mask.sum())
    comp["mapped_pixels"] = int((silk_body_mask | zari_border_mask).sum())
    comp["regional_drape"] = regional_drape
    comp["drape_style_applied"] = drape_style or "Nivi Classic Drape"

    return out_pil, comp
