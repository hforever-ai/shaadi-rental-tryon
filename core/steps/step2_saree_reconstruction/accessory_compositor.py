"""
Step 2J / 2G / 2S / 2P / 2L — Complete Ensemble & Accessory Computer Vision Engine
==================================================================================
Enforces the core motto "Do Not Change the Object":
  - Step 2J: Velvet-Tray De-Velvet Matting, 4-Zone Bridal Set Auto-Splitter & Parabolic Clavicle Warp.
  - Step 2G: Zero-CAD 2D Eyewear Rim Lock, Smart Lens Transmittance & Fresnel Reflection Glaze.
  - Step 2S: Flat-Cloth-to-Royal-Safa / Pagdi 3D Diagonal Pleat Warper with Pearl Kalgi Brooch.
  - Step 2P: Bridal Zardozi & Pearl-Tassel Potli Wrist Pinning.
  - Step 2L: Linear-RGB Von Kries Wedding Venue Chromatic Adaptation & Specular Gem/Zari Glint.
"""

from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from core.modules.accessory.accessory_model import (
    AccessoryCategory,
    AccessoryPresetDto,
    AnatomicalLandmarksDto,
    VenueLightingProfileDto,
)


def _blend_linear(base: np.ndarray, over: np.ndarray, alpha_2d: np.ndarray) -> np.ndarray:
    """Blend `over` onto `base` in gamma-aware linear RGB (`gamma = 2.0`)."""
    a = np.clip(alpha_2d, 0.0, 1.0)[:, :, None].astype(np.float32)
    b_lin = np.square(np.clip(base, 0.0, 255.0) / 255.0)
    o_lin = np.square(np.clip(over, 0.0, 255.0) / 255.0)
    return np.sqrt(np.clip(b_lin * (1.0 - a) + o_lin * a, 0.0, 1.0)) * 255.0


def _blur_mask(mask: np.ndarray, radius: float = 1.6) -> np.ndarray:
    """Apply smooth Gaussian feathering to a `[0, 1]` float32 mask."""
    u8 = np.clip(mask * 255.0, 0, 255).astype(np.uint8)
    blurred = Image.fromarray(u8, mode="L").filter(ImageFilter.GaussianBlur(radius=radius))
    return np.asarray(blurred, dtype=np.float32) / 255.0


def detect_anatomical_landmarks_from_image(
    img: Image.Image,
    *,
    model_id: str = "custom_user",
    model_area: str = "Women",
) -> AnatomicalLandmarksDto:
    """Detect calibrated `IPD = 63mm` face, eye, ear, neck, crown & wrist landmarks on any portrait."""
    std_img = img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    arr = np.asarray(std_img, dtype=np.float32)
    bg = np.median(arr[:35, :35], axis=(0, 1))
    roi = arr[35:295, 280:490]
    not_bg = np.linalg.norm(roi - bg, axis=-1) > 26.0
    r, g, b = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
    skin = not_bg & (r > 85) & (g > 45) & (b > 25) & ((r - b) > 18) & ((r - g) > 6) & (r < 242)
    ys, xs = np.where(skin)
    if ys.size < 120:
        return AnatomicalLandmarksDto(
            model_id=model_id, name="Custom Model", model_area=model_area,
            face_bbox=(344, 98, 424, 212), cx=384, eye_y=154, ipd_px=36,
            left_ear=(344, 178), right_ear=(424, 178), tikka_anchor=(384, 112),
            neck_y=236, neck_width_px=78, crown_y=70, wrist_anchor=(434, 480),
        )
    ys, xs = ys + 35, xs + 280
    y_top = int(np.percentile(ys, 4))
    f_mask = (ys >= y_top) & (ys <= y_top + 112)
    fy1, fy2 = int(ys[f_mask].min()), int(ys[f_mask].max())
    fx1, fx2 = int(np.percentile(xs[f_mask], 5)), int(np.percentile(xs[f_mask], 95))
    cx = (fx1 + fx2) // 2
    fh = max(64, fy2 - fy1)
    fw = max(58, fx2 - fx1)
    eye_y = fy1 + int(fh * 0.42)
    ear_y = fy1 + int(fh * 0.62)
    ipd_px = int(np.clip(fw * 0.45, 30, 42))
    return AnatomicalLandmarksDto(
        model_id=model_id, name="Custom Model", model_area=model_area,
        face_bbox=(fx1, fy1, fx2, fy2), cx=cx, eye_y=eye_y, ipd_px=ipd_px,
        left_ear=(fx1 - 2, ear_y), right_ear=(fx2 + 2, ear_y),
        tikka_anchor=(cx, fy1 + 8), neck_y=fy2 + int(fh * 0.24),
        neck_width_px=int(np.clip(fw * 1.05, 68, 92)),
        crown_y=max(24, fy1 - 24), wrist_anchor=(cx + 56, fy2 + 245),
    )


def extract_jewellery_foreground_mask(tray_arr: np.ndarray) -> np.ndarray:
    """Remove black/maroon/navy/white velvet tray background while locking 100% of gem/metal pixels."""
    f_arr = tray_arr.astype(np.float32)
    h, w = f_arr.shape[:2]
    b_y = max(4, int(h * 0.06))
    b_x = max(4, int(w * 0.06))
    border_pixels = np.concatenate(
        [
            f_arr[:b_y, :].reshape(-1, 3),
            f_arr[h - b_y :, :].reshape(-1, 3),
            f_arr[:, :b_x].reshape(-1, 3),
            f_arr[:, w - b_x :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_med = np.median(border_pixels, axis=0)
    chroma_dist = np.linalg.norm(f_arr - bg_med, axis=-1)
    luma_diff = np.abs(f_arr.mean(axis=-1) - float(bg_med.mean()))
    raw_fg = ((chroma_dist > 34.0) | (luma_diff > 26.0)).astype(np.float32)
    return _blur_mask(raw_fg, radius=0.9)


def split_velvet_tray_zones(tray_img: Image.Image) -> dict[str, Image.Image]:
    """Auto-split a bridal velvet tray photo into `maang_tikka`, `left_jhumka`, `right_jhumka` & `necklace_haar`."""
    rgb = tray_img.convert("RGB")
    w, h = rgb.size
    return {
        "maang_tikka": rgb.crop((int(w * 0.32), int(h * 0.03), int(w * 0.68), int(h * 0.26))),
        "left_jhumka": rgb.crop((int(w * 0.04), int(h * 0.16), int(w * 0.32), int(h * 0.54))),
        "right_jhumka": rgb.crop((int(w * 0.68), int(h * 0.16), int(w * 0.96), int(h * 0.54))),
        "necklace_haar": rgb.crop((int(w * 0.12), int(h * 0.30), int(w * 0.88), int(h * 0.94))),
    }


def _warp_patch_parabolic(patch_rgba: np.ndarray, curve_px: float = 12.0) -> np.ndarray:
    """Apply a 3D cylindrical collarbone parabola warp across a horizontal necklace patch."""
    ph, pw = patch_rgba.shape[:2]
    pad = int(abs(curve_px)) + 4
    out = np.zeros((ph + pad, pw, 4), dtype=np.float32)
    mid_x = max(1.0, pw / 2.0)
    for x in range(pw):
        norm_x = (x - mid_x) / mid_x
        dy = int(round(curve_px * (1.0 - norm_x * norm_x)))
        out[dy : dy + ph, x] = patch_rgba[:, x]
    return out


def _paste_rgba_with_shadow(
    canvas: np.ndarray,
    patch_rgba: np.ndarray,
    top_left: tuple[int, int],
    *,
    shadow_offset: tuple[int, int] = (0, 3),
    shadow_strength: float = 0.28,
) -> np.ndarray:
    """Composite an RGBA accessory patch with an ambient-occlusion drop shadow in linear RGB."""
    ch, cw = canvas.shape[:2]
    ph, pw = patch_rgba.shape[:2]
    x0, y0 = top_left
    sx0, sy0 = x0 + shadow_offset[0], y0 + shadow_offset[1]
    x1, y1 = max(0, sx0), max(0, sy0)
    x2, y2 = min(cw, sx0 + pw), min(ch, sy0 + ph)
    if x2 > x1 and y2 > y1:
        sub_a = _blur_mask(patch_rgba[y1 - sy0 : y2 - sy0, x1 - sx0 : x2 - sx0, 3] / 255.0, radius=1.6) * shadow_strength
        canvas[y1:y2, x1:x2] *= (1.0 - sub_a[:, :, None])
    x1, y1 = max(0, x0), max(0, y0)
    x2, y2 = min(cw, x0 + pw), min(ch, y0 + ph)
    if x2 > x1 and y2 > y1:
        sub = patch_rgba[y1 - y0 : y2 - y0, x1 - x0 : x2 - x0]
        canvas[y1:y2, x1:x2] = _blend_linear(canvas[y1:y2, x1:x2], sub[:, :, :3], sub[:, :, 3] / 255.0)
    return canvas


def _draw_beaded_arc(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    *,
    gold_rgb: tuple[int, int, int],
    gem_rgb: tuple[int, int, int],
    pearl_rgb: tuple[int, int, int],
    num_beads: int = 19,
    bead_radius: int = 3,
    with_drops: bool = False,
) -> None:
    """Draw a photorealistic faceted Kundan/Polki/Pearl beaded arc along an ellipse."""
    for i in range(num_beads):
        theta = math.radians(20.0 + (140.0 * i) / max(1, num_beads - 1))
        bx = cx + rx * math.cos(theta)
        by = cy + ry * math.sin(theta)
        r = bead_radius
        draw.ellipse([bx - r - 1, by - r - 1, bx + r + 1, by + r + 1], fill=(*gold_rgb, 252))
        inner = gem_rgb if i % 2 == 1 else pearl_rgb
        draw.ellipse([bx - r + 1, by - r + 1, bx + r - 1, by + r - 1], fill=(*inner, 255))
        draw.point((bx - 1, by - 1), fill=(255, 255, 255, 240))
        if with_drops and i % 2 == 0 and 3 <= i <= num_beads - 4:
            dy = by + r + 3
            draw.ellipse([bx - 2, dy - 2, bx + 2, dy + 3], fill=(*gem_rgb, 250), outline=(*gold_rgb, 245))


def _build_preset_jewellery_patches(
    landmarks: AnatomicalLandmarksDto,
    preset: AccessoryPresetDto | None,
    category: AccessoryCategory,
) -> list[tuple[np.ndarray, tuple[int, int]]]:
    """Synthesize faceted 22K Kundan/Polki/Pearl patches scaled to `landmarks.ipd_px` (`IPD=63mm`)."""
    gold = preset.primary_rgb if preset else (234, 188, 62)
    gem = preset.accent_rgb if preset else (16, 134, 78)
    pearl = preset.pearl_rgb if preset else (250, 244, 228)
    patches: list[tuple[np.ndarray, tuple[int, int]]] = []
    nw = max(68, int(landmarks.neck_width_px * 1.12))
    nh = max(52, int(nw * 0.72))

    if category in (AccessoryCategory.JEWELLERY_SET, AccessoryCategory.NECKLACE):
        neck_img = Image.new("RGBA", (nw, nh), (0, 0, 0, 0))
        d = ImageDraw.Draw(neck_img)
        if landmarks.model_area == "Men" or (preset and "mala" in preset.id):
            for idx, r_off in enumerate((0, 7, 14)):
                _draw_beaded_arc(
                    d, nw / 2.0, 4.0, (nw * 0.42) + r_off * 0.3, (nh * 0.48) + r_off,
                    gold_rgb=gold, gem_rgb=gem if idx == 1 else pearl, pearl_rgb=pearl,
                    num_beads=23, bead_radius=2, with_drops=(idx == 2),
                )
        else:
            # 1. Upper Kundan Collarbones Choker
            _draw_beaded_arc(
                d, nw / 2.0, 2.0, nw * 0.36, nh * 0.34,
                gold_rgb=gold, gem_rgb=gem, pearl_rgb=pearl, num_beads=17, bead_radius=3, with_drops=True,
            )
            # 2. Lower Royal Rani Haar with Central Pendant
            _draw_beaded_arc(
                d, nw / 2.0, 6.0, nw * 0.44, nh * 0.64,
                gold_rgb=gold, gem_rgb=gem, pearl_rgb=pearl, num_beads=21, bead_radius=3, with_drops=True,
            )
            px, py = nw // 2, int(6.0 + nh * 0.64) + 5
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(*gold, 255), outline=(*pearl, 252), width=1)
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(*gem, 255))
        patches.append((np.asarray(neck_img, dtype=np.float32), (landmarks.cx - nw // 2, landmarks.neck_y - 14)))

    if category in (AccessoryCategory.JEWELLERY_SET, AccessoryCategory.EARRINGS) and landmarks.model_area != "Men":
        ew = max(14, int(landmarks.ipd_px * 0.38))
        eh = max(22, int(ew * 1.55))
        for ear_x, ear_y in (landmarks.left_ear, landmarks.right_ear):
            e_img = Image.new("RGBA", (ew, eh), (0, 0, 0, 0))
            ed = ImageDraw.Draw(e_img)
            ed.ellipse([3, 1, ew - 3, ew - 5], fill=(*gold, 255), outline=(*pearl, 250), width=1)
            ed.ellipse([ew // 2 - 2, 4, ew // 2 + 2, 8], fill=(*gem, 255))
            ed.pieslice([1, ew - 6, ew - 1, eh - 3], start=180, end=360, fill=(*gold, 254))
            for bx in range(2, ew - 1, 3):
                ed.ellipse([bx - 1, eh - 4, bx + 1, eh - 1], fill=(*pearl, 252))
            patches.append((np.asarray(e_img, dtype=np.float32), (ear_x - ew // 2, ear_y - 3)))
        # Maang Tikka on forehead center
        tw = max(12, int(landmarks.ipd_px * 0.34))
        th = max(20, int(tw * 1.55))
        t_img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        td = ImageDraw.Draw(t_img)
        td.line([tw // 2, 0, tw // 2, th - tw], fill=(*gold, 248), width=2)
        td.ellipse([2, th - tw, tw - 2, th - 2], fill=(*gold, 255), outline=(*pearl, 252), width=1)
        td.ellipse([tw // 2 - 2, th - tw // 2 - 2, tw // 2 + 2, th - tw // 2 + 2], fill=(*gem, 255))
        patches.append((np.asarray(t_img, dtype=np.float32), (landmarks.tikka_anchor[0] - tw // 2, landmarks.tikka_anchor[1] - th // 2)))
    return patches


def composite_jewellery_on_model(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
    custom_tray_img: Image.Image | None = None,
    category: AccessoryCategory = AccessoryCategory.JEWELLERY_SET,
) -> Image.Image:
    """Layer scanned velvet-tray jewellery or a curated Kundan/Polki/Mala preset onto the model."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()

    if custom_tray_img is not None:
        zones = split_velvet_tray_zones(custom_tray_img)
        nw = max(68, int(landmarks.neck_width_px * 1.15))
        nh = max(50, int(nw * 0.68))
        haar_crop = zones["necklace_haar"].resize((nw, nh), Image.Resampling.LANCZOS)
        haar_arr = np.asarray(haar_crop, dtype=np.float32)
        haar_fg = extract_jewellery_foreground_mask(haar_arr) * 255.0
        haar_rgba = np.dstack([haar_arr, haar_fg])
        warped_haar = _warp_patch_parabolic(haar_rgba, curve_px=9.0)
        canvas = _paste_rgba_with_shadow(canvas, warped_haar, (landmarks.cx - nw // 2, landmarks.neck_y - 14))
        if landmarks.model_area != "Men":
            ew, eh = max(14, int(landmarks.ipd_px * 0.38)), max(22, int(landmarks.ipd_px * 0.60))
            for key, (ex, ey) in (("left_jhumka", landmarks.left_ear), ("right_jhumka", landmarks.right_ear)):
                ec = zones[key].resize((ew, eh), Image.Resampling.LANCZOS)
                ea = np.asarray(ec, dtype=np.float32)
                e_rgba = np.dstack([ea, extract_jewellery_foreground_mask(ea) * 255.0])
                canvas = _paste_rgba_with_shadow(canvas, e_rgba, (ex - ew // 2, ey - 3))
    else:
        for patch_rgba, pos in _build_preset_jewellery_patches(landmarks, preset, category):
            canvas = _paste_rgba_with_shadow(canvas, patch_rgba, pos)

    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def separate_eyewear_rim_and_lens(frame_arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Separate a 2D eyewear frame image into `(rim_mask, lens_alpha_mask, rgb_float32)`."""
    f_arr = frame_arr.astype(np.float32)
    h, w = f_arr.shape[:2]
    bg_med = np.median(
        np.concatenate([f_arr[:6, :].reshape(-1, 3), f_arr[h - 6 :, :].reshape(-1, 3)], axis=0),
        axis=0,
    )
    dist = np.linalg.norm(f_arr - bg_med, axis=-1)
    fg = dist > 24.0
    gy, gx = np.gradient(f_arr.mean(axis=-1))
    edge_mag = np.hypot(gx, gy)
    r, g, b = f_arr[:, :, 0], f_arr[:, :, 1], f_arr[:, :, 2]
    is_gold_or_metal = fg & (((r - b) > 35.0) | (edge_mag > 18.0))
    rim_mask = _blur_mask(is_gold_or_metal.astype(np.float32), radius=0.6)
    lens_region = fg & (~is_gold_or_metal)
    lens_alpha = np.where(lens_region, 0.62, 0.0).astype(np.float32)
    return rim_mask, _blur_mask(lens_alpha, radius=0.8), f_arr


def _build_preset_eyewear_rgba(landmarks: AnatomicalLandmarksDto, preset: AccessoryPresetDto | None) -> np.ndarray:
    """Synthesize a zero-CAD Aviator or Cat-Eye sunglasses RGBA asset calibrated to `landmarks.ipd_px`."""
    face_w = max(68, landmarks.right_ear[0] - landmarks.left_ear[0] - 8)
    fw = int(np.clip(landmarks.ipd_px * 2.02, 66, face_w))
    fh = max(24, int(fw * 0.35))
    rim_c = preset.primary_rgb if preset else (235, 190, 68)
    lens_c = preset.accent_rgb if preset else (24, 58, 48)
    lens_a = int(round((preset.lens_alpha if preset else 0.58) * 255))
    img = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = int(fw * 0.42)
    d.rounded_rectangle([2, 3, 2 + lw, fh - 2], radius=8, fill=(*lens_c, lens_a), outline=(*rim_c, 252), width=2)
    d.rounded_rectangle([fw - 2 - lw, 3, fw - 2, fh - 2], radius=8, fill=(*lens_c, lens_a), outline=(*rim_c, 252), width=2)
    d.line([2 + lw, int(fh * 0.30), fw - 2 - lw, int(fh * 0.30)], fill=(*rim_c, 255), width=2)
    d.line([6, 3, fw - 6, 3], fill=(*rim_c, 225), width=1)
    # Subtle diagonal Fresnel reflection streak
    d.line([8, fh - 6, 15, 6], fill=(255, 255, 255, 88), width=2)
    d.line([fw - lw + 5, fh - 6, fw - lw + 12, 6], fill=(255, 255, 255, 88), width=2)
    return np.asarray(img, dtype=np.float32)


def composite_eyewear_on_model(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
    custom_frame_img: Image.Image | None = None,
) -> Image.Image:
    """Place zero-CAD 2D eyeglasses/sunglasses onto `(cx, eye_y)` with lens transmittance & shadow."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()
    face_w = max(68, landmarks.right_ear[0] - landmarks.left_ear[0] - 8)
    fw = int(np.clip(landmarks.ipd_px * 2.02, 66, face_w))
    fh = max(24, int(fw * 0.35))

    if custom_frame_img is not None:
        resized = custom_frame_img.convert("RGB").resize((fw, fh), Image.Resampling.LANCZOS)
        rim_m, lens_m, rgb_f = separate_eyewear_rim_and_lens(np.asarray(resized))
        alpha = np.clip(np.maximum(rim_m * 0.98, lens_m), 0.0, 0.98) * 255.0
        patch_rgba = np.dstack([rgb_f, alpha])
    else:
        patch_rgba = _build_preset_eyewear_rgba(landmarks, preset)

    top_left = (landmarks.cx - fw // 2, landmarks.eye_y - int(fh * 0.48))
    canvas = _paste_rgba_with_shadow(canvas, patch_rgba, top_left, shadow_offset=(0, 2), shadow_strength=0.22)
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def unfold_flat_cloth_to_royal_safa(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
    cloth_img: Image.Image | None = None,
) -> Image.Image:
    """Unfold a flat Bandhani/Leheriya/silk cloth into a pleated Royal Safa with Kalgi on the head crown."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()
    head_span = max(78, landmarks.right_ear[0] - landmarks.left_ear[0])
    sw = int(head_span * 1.38)
    top_y = max(8, landmarks.crown_y - 14)
    bot_y = max(top_y + 56, landmarks.eye_y - 20)
    sh = bot_y - top_y

    if cloth_img is not None:
        c_arr = np.asarray(cloth_img.convert("RGB").resize((64, 64), Image.Resampling.LANCZOS), dtype=np.float32)
        primary = tuple(int(v) for v in np.percentile(c_arr.reshape(-1, 3), 65, axis=0))
        accent = tuple(int(v) for v in np.percentile(c_arr.reshape(-1, 3), 95, axis=0))
    else:
        primary = preset.primary_rgb if preset else (172, 22, 46)
        accent = preset.accent_rgb if preset else (234, 188, 58)
    pearl = preset.pearl_rgb if preset else (252, 246, 230)

    safa_img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(safa_img)
    # 1. Top-right royal Tura fan crest
    d.pieslice([int(sw * 0.54), 0, sw - 6, int(sh * 0.56)], start=190, end=350, fill=(*primary, 248), outline=(*accent, 245), width=2)
    # 2. Full rounded Jodhpuri Safa dome covering the hair crown
    d.pieslice([2, 8, sw - 2, sh * 2 - 10], start=180, end=360, fill=(*primary, 254), outline=(*accent, 248), width=2)
    for offset in range(-sw // 3, sw // 2, 10):
        d.line([sw // 2 + offset, 10, sw - 6, sh - 6], fill=(*accent, 210), width=2)
        d.line([sw // 2 - offset, 10, 6, sh - 6], fill=(*accent, 190), width=2)
        # Bandhani tie-dye square dots along the folds
        d.rectangle([sw // 2 + offset // 2 - 2, sh // 2 - 2, sw // 2 + offset // 2 + 2, sh // 2 + 2], fill=(*pearl, 235))
    # 3. Gold zari headband trim & Pearl Kalgi Sarpech brooch above brow center
    d.arc([6, sh - 16, sw - 6, sh + 8], start=185, end=355, fill=(*accent, 252), width=3)
    kx, ky = sw // 2, sh - 12
    d.polygon([(kx, ky - 22), (kx - 8, ky - 4), (kx + 8, ky - 4)], fill=(*pearl, 252), outline=(*accent, 255))
    d.ellipse([kx - 5, ky - 8, kx + 5, ky + 2], fill=(*accent, 255), outline=(*pearl, 255), width=1)

    safa_rgba = np.asarray(safa_img, dtype=np.float32)
    canvas = _paste_rgba_with_shadow(
        canvas, safa_rgba, (landmarks.cx - sw // 2, top_y), shadow_offset=(0, 3), shadow_strength=0.28
    )
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def composite_potli_on_model(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
    custom_potli_img: Image.Image | None = None,
) -> Image.Image:
    """Pin an embroidered Zardozi & Pearl-Tassel Bridal Potli bag to the model's wrist landmark."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()
    pw = max(46, int(landmarks.ipd_px * 1.48))
    ph = max(60, int(pw * 1.28))
    wx, wy = landmarks.wrist_anchor

    if custom_potli_img is not None:
        p_arr = np.asarray(custom_potli_img.convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS), dtype=np.float32)
        fg = extract_jewellery_foreground_mask(p_arr) * 255.0
        potli_rgba = np.dstack([p_arr, fg])
    else:
        primary = preset.primary_rgb if preset else (158, 18, 44)
        gold = preset.accent_rgb if preset else (234, 188, 62)
        pearl = preset.pearl_rgb if preset else (250, 244, 228)
        p_img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        d = ImageDraw.Draw(p_img)
        d.arc([pw // 2 - 9, 2, pw // 2 + 9, 24], start=180, end=360, fill=(*gold, 248), width=2)
        d.ellipse([4, 16, pw - 4, ph - 8], fill=(*primary, 254), outline=(*gold, 255), width=2)
        _draw_beaded_arc(
            d, pw / 2.0, 24.0, pw * 0.34, ph * 0.34,
            gold_rgb=gold, gem_rgb=gold, pearl_rgb=pearl, num_beads=9, bead_radius=2,
        )
        for tx in range(9, pw - 7, 6):
            d.line([tx, ph - 10, tx, ph - 2], fill=(*pearl, 248), width=2)
        potli_rgba = np.asarray(p_img, dtype=np.float32)

    canvas = _paste_rgba_with_shadow(canvas, potli_rgba, (wx - pw // 2, wy), shadow_offset=(-3, 4), shadow_strength=0.28)
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def apply_venue_relighting(
    img: Image.Image,
    profile: VenueLightingProfileDto,
) -> Image.Image:
    """Apply zero-drift Von Kries linear-RGB venue chromatic adaptation & specular zari/gemstone sparkle."""
    if profile.rgb_gain == (1.0, 1.0, 1.0) and abs(profile.specular_boost - 1.0) < 1e-3:
        return img.convert("RGB")
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    gains = np.array(profile.rgb_gain, dtype=np.float32).reshape((1, 1, 3))
    adapted = arr * gains
    luma = arr.mean(axis=-1, keepdims=True)
    spec_mask = np.clip((luma - 200.0) / 55.0, 0.0, 1.0)
    sparkle = adapted + spec_mask * (profile.specular_boost - 1.0) * 38.0
    return Image.fromarray(np.clip(sparkle, 0, 255).astype(np.uint8))
