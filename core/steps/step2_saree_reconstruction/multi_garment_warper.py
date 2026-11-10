"""
Step 2C — Multi-Category Unstitched / Folded Garment Warper (`multi_garment_warper.py`)
======================================================================================
Extends our 3-Stage Reconstruction Architecture beyond Sarees to handle all 5 major
Indian Showroom Counter / Unstitched Packet categories + Kids' Wear proportions:

  1. `folded-saree` (Women's Saree):
     - 7 Cylindrical Nivi Pleats + Diagonal Shoulder Pallu + Zari Border + Contrast Choli Blouse (`SV-110`).
  2. `folded-salwar` (Women's Unstitched Salwar Kameez / Anarkali Suit Material):
     - Kameez/Anarkali Body (`body_swatch`) + Embroidered Neckline (Gala) & Daman Hem (`border_strip`)
       + Matching Dupatta (`pallu_panel`) on `SV-107`.
  3. `folded-lehenga` (Women's Folded Lehenga-Choli-Dupatta Packet):
     - Fitted Choli Blouse + Flared Kalidar Lehenga Ghera (`body_swatch`) + Wide Bottom Zari Border
       (`border_strip`) + Diagonal Dupatta (`pallu_panel`) on `SV-102`.
  4. `folded-kurta` (Men's Unstitched Kurta / Sherwani Silk Packet):
     - Full-Sleeve Kurta/Sherwani Coat (`body_swatch`) + Mandarin Collar, Center Button Placket &
       Cuff Zari Border (`border_strip`) + Contrast Ivory Churidar Pajama on `SV-105`.
  5. `folded-shirting` (Men's Shirting + Suiting 2-Piece Combo Box, e.g., Raymond/Siyaram):
     - Upper Shirting Swatch (`body_swatch`) -> Tailored Formal Shirt (`y=195..525`).
     - Lower Suiting Swatch (`border_strip`) -> Tailored Formal Trouser Pant (`y=525..945`) on `SV-115`.
"""

from pathlib import Path
from typing import Tuple, Dict, Any
import numpy as np
from PIL import Image

from .zone_splitter import extract_folded_saree_components
from .nivi_drape_warper import (
    _get_coord_grid,
    _blur_2d,
    _create_seamless_tile,
    _warp_border_along_diagonal_and_hem,
    unfold_saree_to_draped_reference,
)

STATIC_DIR = Path(__file__).resolve().parents[3] / "static"


def unfold_salwar_material_to_reference(folded_pil: Image.Image) -> Tuple[Image.Image, Dict[str, Any]]:
    """
    Unfolds a Women's Unstitched Salwar Kameez / Anarkali Dress Material packet onto `SV-107`:
      - Main Kameez / Anarkali Flared Body (`body_swatch`)
      - Embroidered Gala (Neckline `y=215..325`) & Daman Bottom Hem (`y=790..940`) from `border_strip`
      - Draped Dupatta (`pallu_panel`) across shoulders/arms
    """
    comp = extract_folded_saree_components(folded_pil)
    body_swatch = comp["body_swatch"]
    border_strip = comp["border_strip"]
    border_rgb = np.array(comp["border_rgb"], dtype=np.float32)

    base_path = STATIC_DIR / "catalog" / "SV-107.jpg"
    if not base_path.exists():
        base_path = STATIC_DIR / "catalog" / "template_SV-107.jpg"
    if not base_path.exists():
        return folded_pil.convert("RGB").resize((768, 1024)), comp

    base_pil = Image.open(base_path).convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    base_rgb = np.array(base_pil).astype(np.float32)
    H, W, _ = base_rgb.shape

    hsv = np.array(base_pil.convert("HSV")).astype(np.float32)
    hue, sat, val = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    yy, xx = _get_coord_grid(H, W)

    # Marigold/Gold Anarkali dress region in SV-107 (strictly excluding face, bare chest & bare arms/hands)
    # In SV-107.jpg, skin has hue <= 19 and sat <= 145, whereas yellow Anarkali has hue >= 21 OR sat >= 175
    skin_arms_exclude = (
        ((yy < 232) & (xx >= 330))
        | ((xx >= 445) & (yy <= 545) & (sat < 185))
        | ((yy >= 330) & (yy <= 535) & (xx >= 270) & (xx <= 328) & (hue <= 20) & (sat < 165))
        | ((yy >= 895) & (xx >= 335) & (xx <= 435) & (hue <= 20) & (sat < 170))
    )
    kameez_mask = (
        (yy >= 188)
        & (yy <= 912)
        & (xx >= 240)
        & (xx <= 520)
        & (~skin_arms_exclude)
        & (hue >= 12)
        & (hue <= 48)
        & ((hue >= 21) | (sat >= 175))
        & (sat >= 55)
        & (val >= 85)
    )
    # Embroidered Waist Belt + Dupatta Kinari + Lower Daman Ghera Border (no boxy chest rectangle)
    gala_and_daman_mask = kameez_mask & (
        ((yy >= 316) & (yy <= 338) & (xx >= 340) & (xx <= 440))
        | ((yy >= 818) & (yy <= 912))
    )

    body_alpha = _blur_2d(kameez_mask.astype(np.float32), radius=3.0)[:, :, None]
    border_alpha = _blur_2d(gala_and_daman_mask.astype(np.float32), radius=3.0)[:, :, None]

    R, G, B = base_rgb[:, :, 0], base_rgb[:, :, 1], base_rgb[:, :, 2]
    lum = (0.299 * R + 0.587 * G + 0.114 * B) / 255.0
    ref_lum = float(np.percentile(lum[kameez_mask], 60)) if kameez_mask.any() else 0.55
    shadow_map = np.clip(lum / max(ref_lum, 0.22), 0.32, 1.35)[:, :, None]

    tiled_body = _create_seamless_tile(body_swatch, H, W, tile_scale=140).astype(np.float32)
    gy, gx = np.gradient(lum)
    kalidar_wave = np.where(yy > 450, np.sin((xx - 384.0) / 16.0) * 8.0, 0.0)
    map_x = np.clip((xx + gx * 20.0 + kalidar_wave).astype(np.int32), 0, W - 1)
    map_y = np.clip((yy + gy * 16.0).astype(np.int32), 0, H - 1)
    shaded_body = np.clip(tiled_body[map_y, map_x] * shadow_map, 0, 255)

    warped_border = _warp_border_along_diagonal_and_hem(border_strip, H, W)
    shaded_border = np.clip((0.65 * warped_border + 0.35 * border_rgb[None, None, :]) * shadow_map, 0, 255)

    out_rgb = base_rgb * (1.0 - body_alpha) + shaded_body * body_alpha
    out_rgb = out_rgb * (1.0 - border_alpha) + shaded_border * border_alpha
    comp["garment_archetype"] = "salwar-kameez"
    comp["mapped_pixels"] = int(kameez_mask.sum())
    return Image.fromarray(np.clip(out_rgb, 0, 255).astype(np.uint8)), comp


def unfold_lehenga_packet_to_reference(folded_pil: Image.Image) -> Tuple[Image.Image, Dict[str, Any]]:
    """
    Unfolds a Women's Folded Bridal/Festive Lehenga-Choli Packet onto `SV-102`:
      - Choli Bodice (`y=200..360`) + Flared Kalidar Lehenga Skirt (`y=410..950`) from `body_swatch`
      - Heavy Zari Bottom Lehenga Ghera Border (`y=800..950`) & Dupatta Border from `border_strip`
    """
    comp = extract_folded_saree_components(folded_pil)
    body_swatch = comp["body_swatch"]
    border_strip = comp["border_strip"]
    border_rgb = np.array(comp["border_rgb"], dtype=np.float32)

    base_path = STATIC_DIR / "catalog" / "template_SV-102.jpg"
    if not base_path.exists():
        base_path = STATIC_DIR / "catalog" / "SV-102.jpg"
    if not base_path.exists():
        return folded_pil.convert("RGB").resize((768, 1024)), comp

    base_pil = Image.open(base_path).convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    base_rgb = np.array(base_pil).astype(np.float32)
    H, W, _ = base_rgb.shape

    hsv = np.array(base_pil.convert("HSV")).astype(np.float32)
    hue, sat, val = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    yy, xx = _get_coord_grid(H, W)
    R, G, B = base_rgb[:, :, 0], base_rgb[:, :, 1], base_rgb[:, :, 2]

    lehenga_mask = (
        (yy >= 205)
        & (yy <= 955)
        & (xx >= 170)
        & (xx <= 595)
        & ((hue <= 16) | (hue >= 225))
        & (sat >= 110)
        & (R > G * 1.65)
        & ((R - G) > 38)
    )
    ghera_border_mask = lehenga_mask & (yy >= 790) & (yy <= 955)

    body_alpha = _blur_2d(lehenga_mask.astype(np.float32), radius=3.0)[:, :, None]
    border_alpha = _blur_2d(ghera_border_mask.astype(np.float32), radius=3.0)[:, :, None]

    lum = (0.299 * R + 0.587 * G + 0.114 * B) / 255.0
    ref_lum = float(np.percentile(lum[lehenga_mask], 60)) if lehenga_mask.any() else 0.45
    shadow_map = np.clip(lum / max(ref_lum, 0.20), 0.30, 1.38)[:, :, None]

    tiled_body = _create_seamless_tile(body_swatch, H, W, tile_scale=150).astype(np.float32)
    gy, gx = np.gradient(lum)
    kali_flare = np.where(yy > 440, np.sin((xx - 384.0) / 22.0) * 11.0, 0.0)
    map_x = np.clip((xx + gx * 22.0 + kali_flare).astype(np.int32), 0, W - 1)
    map_y = np.clip((yy + gy * 18.0).astype(np.int32), 0, H - 1)
    shaded_body = np.clip(tiled_body[map_y, map_x] * shadow_map, 0, 255)

    warped_border = _warp_border_along_diagonal_and_hem(border_strip, H, W)
    shaded_border = np.clip((0.68 * warped_border + 0.32 * border_rgb[None, None, :]) * shadow_map, 0, 255)

    out_rgb = base_rgb * (1.0 - body_alpha) + shaded_body * body_alpha
    out_rgb = out_rgb * (1.0 - border_alpha) + shaded_border * border_alpha
    comp["garment_archetype"] = "lehenga-choli"
    comp["mapped_pixels"] = int(lehenga_mask.sum())
    return Image.fromarray(np.clip(out_rgb, 0, 255).astype(np.uint8)), comp


def unfold_mens_kurta_packet_to_reference(folded_pil: Image.Image) -> Tuple[Image.Image, Dict[str, Any]]:
    """
    Unfolds a Men's Unstitched Kurta / Sherwani Silk Packet onto `SV-105`:
      - Full-Sleeve Silk Kurta Body (`y=195..685`) from `body_swatch`
      - Mandarin Collar, Center Button Placket (`x=362..406, y=195..445`) & Sleeve Cuffs from `border_strip`
      - Keeps crisp Ivory/White Churidar Pajama (`y > 685`) intact!
    """
    comp = extract_folded_saree_components(folded_pil)
    body_swatch = comp["body_swatch"]
    border_strip = comp["border_strip"]
    border_rgb = np.array(comp["border_rgb"], dtype=np.float32)

    base_path = STATIC_DIR / "catalog" / "SV-105.jpg"
    if not base_path.exists():
        return folded_pil.convert("RGB").resize((768, 1024)), comp

    base_pil = Image.open(base_path).convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    base_rgb = np.array(base_pil).astype(np.float32)
    H, W, _ = base_rgb.shape

    hsv = np.array(base_pil.convert("HSV")).astype(np.float32)
    hue, sat, val = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    yy, xx = _get_coord_grid(H, W)
    R, G, B = base_rgb[:, :, 0], base_rgb[:, :, 1], base_rgb[:, :, 2]

    # Emerald green silk kurta + gold embroidery region in SV-105 (y=172..695)
    # Exclude neck skin (y<212, x in 360..410, hue<22) and bare hands (y>=500, x<=315 or x>=460, hue<22)
    skin_exclude = (
        ((yy < 215) & (xx >= 355) & (xx <= 415) & (hue < 24))
        | ((yy >= 498) & ((xx <= 318) | (xx >= 455)) & (hue < 24) & (R > G * 1.15))
    )
    kurta_mask = (
        (yy >= 172)
        & (yy <= 695)
        & (xx >= 195)
        & (xx <= 570)
        & (~skin_exclude)
        & (hue >= 24)
        & (hue <= 165)
        & (sat >= 38)
    )
    # All gold/zari embroidery pixels on collar, center placket, cuffs, and brooch (hue in 24..108 or placket strip)
    placket_and_cuff_mask = kurta_mask & (
        (hue <= 108)
        | ((yy >= 172) & (yy <= 610) & (xx >= 356) & (xx <= 412) & (sat < 190))
        | ((yy >= 465) & (yy <= 525) & ((xx <= 285) | (xx >= 485)))
    )

    body_alpha = _blur_2d(kurta_mask.astype(np.float32), radius=2.5)[:, :, None]
    placket_alpha = _blur_2d(placket_and_cuff_mask.astype(np.float32), radius=1.8)[:, :, None]

    lum = (0.299 * R + 0.587 * G + 0.114 * B) / 255.0
    ref_lum = float(np.percentile(lum[kurta_mask], 62)) if kurta_mask.any() else 0.38
    shadow_map = np.clip(lum / max(ref_lum, 0.18), 0.35, 1.38)[:, :, None]

    tiled_body = _create_seamless_tile(body_swatch, H, W, tile_scale=140).astype(np.float32)
    gy, gx = np.gradient(lum)
    map_x = np.clip((xx + gx * 18.0).astype(np.int32), 0, W - 1)
    map_y = np.clip((yy + gy * 16.0).astype(np.int32), 0, H - 1)
    shaded_body = np.clip(tiled_body[map_y, map_x] * shadow_map, 0, 255)

    warped_border = _warp_border_along_diagonal_and_hem(border_strip, H, W)
    gold_lum = np.clip(lum / 0.52, 0.55, 1.35)[:, :, None]
    shaded_placket = np.clip((0.35 * warped_border + 0.65 * border_rgb[None, None, :]) * gold_lum, 0, 255)

    out_rgb = base_rgb * (1.0 - body_alpha) + shaded_body * body_alpha
    out_rgb = out_rgb * (1.0 - placket_alpha) + shaded_placket * placket_alpha
    comp["garment_archetype"] = "mens-kurta"
    comp["mapped_pixels"] = int(kurta_mask.sum())
    return Image.fromarray(np.clip(out_rgb, 0, 255).astype(np.uint8)), comp


def unfold_mens_shirting_suiting_to_reference(folded_pil: Image.Image) -> Tuple[Image.Image, Dict[str, Any]]:
    """
    Unfolds a Men's Shirting + Suiting 2-Piece Combo Box (e.g., Raymond Shirt & Trouser Fabric Packet)
    onto `SV-115`:
      - `body_swatch` (Shirting fabric) -> Tailored Formal Shirt (`y=190..545`)
      - `border_strip` (Suiting fabric) -> Tailored Dress Trouser Pant (`y=460..892`)
    """
    comp = extract_folded_saree_components(folded_pil)
    shirt_swatch = comp["body_swatch"]
    pant_swatch = comp["border_strip"]

    base_path = STATIC_DIR / "catalog" / "SV-115.jpg"
    if not base_path.exists():
        return folded_pil.convert("RGB").resize((768, 1024)), comp

    base_pil = Image.open(base_path).convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    base_rgb = np.array(base_pil).astype(np.float32)
    H, W, _ = base_rgb.shape

    hsv = np.array(base_pil.convert("HSV")).astype(np.float32)
    hue, sat, val = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    yy, xx = _get_coord_grid(H, W)
    R, G, B = base_rgb[:, :, 0], base_rgb[:, :, 1], base_rgb[:, :, 2]

    # Sky-blue formal shirt in SV-115 (y=190..548, bright blue val >= 115 so navy waistband is never touched)
    shirt_mask = (
        (yy >= 190)
        & (yy <= 548)
        & (xx >= 200)
        & (xx <= 565)
        & (hue >= 120)
        & (hue <= 168)
        & (sat >= 38)
        & (val >= 115)
        & (B > R * 1.08)
    )
    # Dark navy formal trouser in SV-115 (y=460..892, blue-dominant B > R * 1.12, excluding right hand & brown shoes)
    hand_exclude = (yy >= 515) & (yy <= 635) & (xx <= 306)
    pant_mask = (
        (yy >= 460)
        & (yy <= 892)
        & (xx >= 275)
        & (xx <= 515)
        & (~hand_exclude)
        & (hue >= 125)
        & (hue <= 175)
        & (val <= 112)
        & (sat >= 40)
        & (B > R * 1.12)
    )

    shirt_alpha = _blur_2d(shirt_mask.astype(np.float32), radius=2.5)[:, :, None]
    pant_alpha = _blur_2d(pant_mask.astype(np.float32), radius=2.5)[:, :, None]

    lum = (0.299 * R + 0.587 * G + 0.114 * B) / 255.0
    shirt_ref = float(np.percentile(lum[shirt_mask], 60)) if shirt_mask.any() else 0.65
    pant_ref = float(np.percentile(lum[pant_mask], 60)) if pant_mask.any() else 0.22
    shirt_shadow = np.clip(lum / max(shirt_ref, 0.20), 0.40, 1.30)[:, :, None]
    pant_shadow = np.clip(lum / max(pant_ref, 0.12), 0.35, 1.35)[:, :, None]

    tiled_shirt = _create_seamless_tile(shirt_swatch, H, W, tile_scale=120).astype(np.float32)
    tiled_pant = _create_seamless_tile(pant_swatch, H, W, tile_scale=120).astype(np.float32)

    shaded_shirt = np.clip(tiled_shirt * shirt_shadow, 0, 255)
    shaded_pant = np.clip(tiled_pant * pant_shadow, 0, 255)

    out_rgb = base_rgb * (1.0 - shirt_alpha) + shaded_shirt * shirt_alpha
    out_rgb = out_rgb * (1.0 - pant_alpha) + shaded_pant * pant_alpha
    comp["garment_archetype"] = "mens-shirting-suiting"
    comp["mapped_pixels"] = int(shirt_mask.sum() + pant_mask.sum())
    return Image.fromarray(np.clip(out_rgb, 0, 255).astype(np.uint8)), comp


def unfold_any_folded_garment(
    folded_pil: Image.Image,
    garment_photo_type: str = "folded-saree",
    drape_style: str = "Nivi Classic Drape",
    extra_garment_images: list[Image.Image] | None = None,
) -> Tuple[Image.Image, Dict[str, Any]]:
    """
    Universal Step-2 Dispatcher for all 5 Unstitched / Folded Garment Archetypes:
      - `folded-saree` -> Women's 7-Pleat Nivi / Gujarati Seedha / Nauvari / Bengali Saree (`SV-110`)
      - `folded-salwar` -> Women's Salwar Kameez / Anarkali + Gala/Daman + Dupatta (`SV-107`)
      - `folded-lehenga` -> Women's Bridal Lehenga + Ghera Border + Choli (`SV-102`)
      - `folded-kurta` -> Men's Silk Kurta / Sherwani + Zari Placket + Churidar (`SV-105`)
      - `folded-shirting` -> Men's Formal Shirt + Trouser Suiting Combo (`SV-115`)
    """
    gtype = (garment_photo_type or "folded-saree").strip().lower()
    if gtype == "folded-salwar":
        return unfold_salwar_material_to_reference(folded_pil)
    if gtype == "folded-lehenga":
        return unfold_lehenga_packet_to_reference(folded_pil)
    if gtype in ("folded-kurta", "folded-sherwani"):
        return unfold_mens_kurta_packet_to_reference(folded_pil)
    if gtype in ("folded-shirting", "folded-suiting"):
        return unfold_mens_shirting_suiting_to_reference(folded_pil)
    return unfold_saree_to_draped_reference(
        folded_pil,
        drape_style=drape_style,
        extra_garment_images=extra_garment_images,
    )

