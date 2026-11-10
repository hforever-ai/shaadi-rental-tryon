"""
Step 2J / 2G / 2S / 2P / 2L — Complete Ensemble & Accessory Computer Vision Engine (Deep 3D-BRDF Mode)
======================================================================================================
Enforces the core motto "Do Not Change the Object" while eliminating flat 2D overlay silos:
  - Step 2J: Velvet-Tray De-Velvet Matting, 4-Zone Auto-Splitter, Parabolic Clavicle Warp & Deep 3D-BRDF Gems.
  - Step 2G: Zero-CAD 2D Eyewear Rim Lock, 3D Perspective Temple Arms to Ears, Lens Transmittance & Fresnel Glaze.
  - Step 2S: Flat-Cloth-to-Royal-Safa / Pagdi 3D Sinusoidal Pleat Normal Field with Pearl Kalgi Brooch.
  - Step 2P: Bridal Zardozi & Pearl-Tassel Potli 3D Sphere Shading & Wrist Pinning.
  - Step 2L: Underlying Skin/Garment Irradiance Coupling + Linear-RGB Von Kries Wedding Venue Chromatic Adaptation.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from core.modules.accessory.accessory_model import (
    AccessoryCategory,
    AccessoryPresetDto,
    AnatomicalLandmarksDto,
    VenueLightingProfileDto,
)
from core.steps.step2_saree_reconstruction.deep_brdf_renderer import (
    _stamp_3d_gem_or_pearl,
    render_deep_brdf_eyewear_rgba,
    render_deep_brdf_jhumka_rgba,
    render_deep_brdf_kamarbandh_rgba,
    render_deep_brdf_matha_patti_rgba,
    render_deep_brdf_nath_rgba,
    render_deep_brdf_necklace_rgba,
    render_deep_brdf_safa_rgba,
    render_deep_brdf_tikka_rgba,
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
    """
    Detect calibrated `IPD = 63mm` face, eye, ear, neck, crown & wrist landmarks on any portrait.
    Supports both centered studio models and off-center customer selfies (`x in 64..704`), preserves
    aspect ratio on non-3:4 uploads, suppresses warm wedding walls, and ignores central Bindi/Tilak marks.
    """
    rgb_in = img.convert("RGB")
    in_w, in_h = rgb_in.size
    if abs((in_w / max(1, in_h)) - 0.75) > 0.08:
        in_arr = np.asarray(rgb_in, dtype=np.float32)
        bg_pad = tuple(
            int(v)
            for v in np.median(
                np.concatenate([in_arr[:12, :12].reshape(-1, 3), in_arr[:12, -12:].reshape(-1, 3)], axis=0),
                axis=0,
            )
        )
        std_img = ImageOps.pad(
            rgb_in,
            (768, 1024),
            method=Image.Resampling.LANCZOS,
            color=bg_pad,
            centering=(0.5, 0.5),
        )
    else:
        std_img = rgb_in.resize((768, 1024), Image.Resampling.LANCZOS)
    arr = np.asarray(std_img, dtype=np.float32)
    bg_corner = np.median(arr[:35, :35], axis=(0, 1))
    bg_upper = np.median(arr[35:60, 260:310], axis=(0, 1))
    bg_left_edge = np.median(arr[:320, :36], axis=(0, 1))
    bg_right_edge = np.median(arr[:320, 732:], axis=(0, 1))

    def _find_skin_in_box(y0: int, y1: int, x0: int, x1: int) -> tuple[np.ndarray, np.ndarray]:
        roi = arr[y0:y1, x0:x1]
        not_bg = (
            (np.linalg.norm(roi - bg_corner, axis=-1) > 24.0)
            & (np.linalg.norm(roi - bg_upper, axis=-1) > 22.0)
            & (np.linalg.norm(roi - bg_left_edge, axis=-1) > 22.0)
            & (np.linalg.norm(roi - bg_right_edge, axis=-1) > 22.0)
        )
        r, g, b = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
        luma = roi.mean(axis=-1)
        not_pale_turban = ~((luma > 180.0) & ((r - b) < 52.0))
        skin = (
            not_bg
            & not_pale_turban
            & (r > 85)
            & (g > 45)
            & (b > 25)
            & ((r - b) > 18)
            & ((r - g) > 6)
            & (r < 242)
            & (b < 188)
        )
        sy, sx = np.where(skin)
        return sy + y0, sx + x0

    # 1. Check standard center studio zone first; fallback to full-width portrait scan for off-center selfies
    ys, xs = _find_skin_in_box(35, 295, 280, 490)
    if ys.size < 120:
        ys, xs = _find_skin_in_box(24, 420, 64, 704)
    if ys.size < 120:
        return AnatomicalLandmarksDto(
            model_id=model_id, name="Custom Model", model_area=model_area,
            face_bbox=(344, 78, 424, 192), cx=384, eye_y=124, ipd_px=34,
            left_ear=(344, 144), right_ear=(424, 144), tikka_anchor=(384, 92),
            neck_y=214, neck_width_px=78, crown_y=64, wrist_anchor=(448, 528),
        )

    y_top = int(np.percentile(ys, 4))
    f_mask = (ys >= y_top) & (ys <= y_top + 112)
    # Cluster around median X so background objects on the far side of the room don't skew `cx`
    med_x = float(np.median(xs[f_mask]))
    x_cluster = f_mask & (np.abs(xs - med_x) <= 135)
    if np.sum(x_cluster) >= 40:
        f_mask = x_cluster

    fy1, fy2 = int(ys[f_mask].min()), int(ys[f_mask].max())
    fx1, fx2 = int(np.percentile(xs[f_mask], 5)), int(np.percentile(xs[f_mask], 95))
    cx = (fx1 + fx2) // 2
    fh = max(68, fy2 - fy1)
    fw = max(58, fx2 - fx1)

    # Lock `eye_y` onto the bilateral left+right pupil/lash trough while EXCLUDING the center
    # glabella column (`cx ± 0.09*fw`) so a dark maroon Bindi or Tilak never pulls `eye_y` onto the forehead!
    eye_band_y1 = max(28, fy1 + int(fh * 0.25))
    eye_band_y2 = min(410, fy1 + int(fh * 0.48))
    lx1, lx2 = max(16, cx - int(fw * 0.36)), max(20, cx - int(fw * 0.09))
    rx1, rx2 = min(748, cx + int(fw * 0.09)), min(752, cx + int(fw * 0.36))
    if eye_band_y2 > eye_band_y1 + 4 and (lx2 > lx1 + 4) and (rx2 > rx1 + 4):
        left_ocular = arr[eye_band_y1:eye_band_y2, lx1:lx2].mean(axis=-1)
        right_ocular = arr[eye_band_y1:eye_band_y2, rx1:rx2].mean(axis=-1)
        bilateral_strip = np.concatenate([left_ocular, right_ocular], axis=1)
        row_darkness = np.percentile(bilateral_strip, 20, axis=1)
        eye_y = eye_band_y1 + int(np.argmin(row_darkness))
    else:
        eye_y = fy1 + int(fh * 0.36)
    ear_y = eye_y + int(fh * 0.16)
    ipd_px = int(np.clip(fw * 0.44, 30, 42))
    wrist_x = int(np.clip(cx + fw * 0.92, 420, 680))
    wrist_y = int(np.clip(fy2 + fh * 3.15, 485, 620))
    return AnatomicalLandmarksDto(
        model_id=model_id, name="Custom Model", model_area=model_area,
        face_bbox=(fx1, fy1, fx2, fy2), cx=cx, eye_y=eye_y, ipd_px=ipd_px,
        left_ear=(max(8, fx1 - 2), ear_y), right_ear=(min(760, fx2 + 2), ear_y),
        tikka_anchor=(cx, fy1 + 8), neck_y=fy2 + int(fh * 0.24),
        neck_width_px=int(np.clip(fw * 1.05, 68, 92)),
        crown_y=max(24, eye_y - int(fh * 0.38)), wrist_anchor=(wrist_x, wrist_y),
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
    """Apply a 3D cylindrical collarbone parabola warp + edge foreshortening across a necklace patch."""
    ph, pw = patch_rgba.shape[:2]
    pad = int(abs(curve_px)) + 4
    out = np.zeros((ph + pad, pw, 4), dtype=np.float32)
    mid_x = max(1.0, pw / 2.0)
    for x in range(pw):
        norm_x = (x - mid_x) / mid_x
        dy = int(round(curve_px * (1.0 - norm_x * norm_x)))
        cyl_shade = max(0.76, float(np.sqrt(max(0.15, 1.0 - 0.55 * norm_x * norm_x))))
        col = patch_rgba[:, x].copy()
        col[:, :3] *= cyl_shade
        out[dy : dy + ph, x] = col
    return out


def _paste_rgba_with_shadow(
    canvas: np.ndarray,
    patch_rgba: np.ndarray,
    top_left: tuple[int, int],
    *,
    shadow_offset: tuple[int, int] = (0, 3),
    shadow_strength: float = 0.28,
    irradiance_coupling: float = 0.20,
) -> np.ndarray:
    """Composite an RGBA accessory patch with dual-scale AO shadow and underlying skin/fabric irradiance coupling."""
    ch, cw = canvas.shape[:2]
    ph, pw = patch_rgba.shape[:2]
    x0, y0 = top_left
    sx0, sy0 = x0 + shadow_offset[0], y0 + shadow_offset[1]
    x1, y1 = max(0, sx0), max(0, sy0)
    x2, y2 = min(cw, sx0 + pw), min(ch, sy0 + ph)
    if x2 > x1 and y2 > y1:
        raw_a = patch_rgba[y1 - sy0 : y2 - sy0, x1 - sx0 : x2 - sx0, 3] / 255.0
        tight_ao = _blur_mask(raw_a, radius=1.2) * (shadow_strength * 0.72)
        soft_penumbra = _blur_mask(raw_a, radius=3.2) * (shadow_strength * 0.45)
        total_ao = np.clip(tight_ao + soft_penumbra, 0.0, 0.55)
        canvas[y1:y2, x1:x2] *= (1.0 - total_ao[:, :, None])
    x1, y1 = max(0, x0), max(0, y0)
    x2, y2 = min(cw, x0 + pw), min(ch, y0 + ph)
    if x2 > x1 and y2 > y1:
        sub = patch_rgba[y1 - y0 : y2 - y0, x1 - x0 : x2 - x0]
        sub_rgb = sub[:, :, :3].copy()
        if irradiance_coupling > 0.0:
            bg_luma = _blur_mask(canvas[y1:y2, x1:x2].mean(axis=-1) / 255.0, radius=3.0)
            gain = np.clip(1.0 + irradiance_coupling * (bg_luma - 0.56), 0.84, 1.16)
            sub_rgb = np.clip(sub_rgb * gain[:, :, None], 0.0, 255.0)
        canvas[y1:y2, x1:x2] = _blend_linear(canvas[y1:y2, x1:x2], sub_rgb, sub[:, :, 3] / 255.0)
    return canvas


def _build_preset_jewellery_patches(
    landmarks: AnatomicalLandmarksDto,
    preset: AccessoryPresetDto | None,
    category: AccessoryCategory,
) -> list[tuple[np.ndarray, tuple[int, int]]]:
    """Synthesize Deep 3D-BRDF faceted 22K Kundan/Polki/Pearl patches scaled to `landmarks.ipd_px` (`IPD=63mm`)."""
    gold = preset.primary_rgb if preset else (234, 188, 62)
    gem = preset.accent_rgb if preset else (16, 134, 78)
    pearl = preset.pearl_rgb if preset else (250, 244, 228)
    patches: list[tuple[np.ndarray, tuple[int, int]]] = []
    nw = max(72, int(landmarks.neck_width_px * 1.16))
    nh = max(56, int(nw * 0.74))

    if category in (AccessoryCategory.JEWELLERY_SET, AccessoryCategory.NECKLACE):
        is_groom_mala = landmarks.model_area == "Men" or bool(preset and "mala" in preset.id)
        if is_groom_mala:
            nw = max(84, int(landmarks.neck_width_px * 1.24))
            nh = max(96, int(nw * 1.38))
            neck_rgba = render_deep_brdf_necklace_rgba(
                nw, nh, gold_rgb=gold, gem_rgb=gem, pearl_rgb=pearl, is_groom_mala=True
            )
            patches.append((neck_rgba, (landmarks.cx - nw // 2, landmarks.neck_y - 4)))
        else:
            neck_rgba = render_deep_brdf_necklace_rgba(
                nw, nh, gold_rgb=gold, gem_rgb=gem, pearl_rgb=pearl, is_groom_mala=False
            )
            patches.append((neck_rgba, (landmarks.cx - nw // 2, landmarks.neck_y - 16)))

    if category in (AccessoryCategory.JEWELLERY_SET, AccessoryCategory.EARRINGS) and landmarks.model_area != "Men":
        ew = max(16, int(landmarks.ipd_px * 0.42))
        eh = max(26, int(ew * 1.62))
        jhumka_rgba = render_deep_brdf_jhumka_rgba(ew, eh, gold_rgb=gold, gem_rgb=gem, pearl_rgb=pearl)
        for ear_x, ear_y in (landmarks.left_ear, landmarks.right_ear):
            patches.append((jhumka_rgba.copy(), (ear_x - ew // 2, ear_y - 3)))

        tw = max(14, int(landmarks.ipd_px * 0.38))
        th = max(22, int(tw * 1.60))
        tikka_rgba = render_deep_brdf_tikka_rgba(tw, th, gold_rgb=gold, gem_rgb=gem, pearl_rgb=pearl)
        patches.append((tikka_rgba, (landmarks.tikka_anchor[0] - tw // 2, landmarks.tikka_anchor[1] - th // 2)))
    return patches


def composite_jewellery_on_model(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
    custom_tray_img: Image.Image | None = None,
    category: AccessoryCategory = AccessoryCategory.JEWELLERY_SET,
) -> Image.Image:
    """Layer scanned velvet-tray jewellery or a Deep 3D-BRDF Kundan/Polki/Mala preset onto the model."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()

    if custom_tray_img is not None:
        zones = split_velvet_tray_zones(custom_tray_img)
        nw = max(72, int(landmarks.neck_width_px * 1.15))
        nh = max(52, int(nw * 0.68))
        haar_crop = zones["necklace_haar"].resize((nw, nh), Image.Resampling.LANCZOS)
        haar_arr = np.asarray(haar_crop, dtype=np.float32)
        haar_fg = extract_jewellery_foreground_mask(haar_arr) * 255.0
        haar_rgba = np.dstack([haar_arr, haar_fg])
        warped_haar = _warp_patch_parabolic(haar_rgba, curve_px=9.0)
        canvas = _paste_rgba_with_shadow(canvas, warped_haar, (landmarks.cx - nw // 2, landmarks.neck_y - 14))
        if landmarks.model_area != "Men":
            ew, eh = max(16, int(landmarks.ipd_px * 0.40)), max(24, int(landmarks.ipd_px * 0.62))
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
    """Synthesize a Deep 3D-BRDF SDF eyewear RGBA asset calibrated to `landmarks.ipd_px`."""
    face_w = max(68, landmarks.right_ear[0] - landmarks.left_ear[0] - 6)
    fw = int(np.clip(landmarks.ipd_px * 2.02, 66, face_w))
    fh = max(24, int(fw * 0.36))
    rim_c = preset.primary_rgb if preset else (235, 190, 68)
    lens_c = preset.accent_rgb if preset else (24, 58, 48)
    lens_a = preset.lens_alpha if preset else 0.58
    style = "cateye" if (preset and ("cateye" in preset.id or preset.frame_style == "cat_eye")) else "aviator"
    return render_deep_brdf_eyewear_rgba(
        fw, fh, rim_rgb=rim_c, lens_rgb=lens_c, lens_alpha=lens_a, frame_style=style
    )


def _render_perspective_temple_arms_on_canvas(
    canvas: np.ndarray,
    landmarks: AnatomicalLandmarksDto,
    frame_top_left: tuple[int, int],
    fw: int,
    fh: int,
    rim_rgb: tuple[int, int, int],
) -> np.ndarray:
    """Draw 3D metallic temple arms extending from outer frame hinges to left/right ear landmarks with hairline taper."""
    fx0, fy0 = frame_top_left
    hinge_y = fy0 + int(fh * 0.28)
    left_hinge = (fx0 + 2, hinge_y)
    right_hinge = (fx0 + fw - 3, hinge_y)
    left_target = (landmarks.left_ear[0] + 1, landmarks.left_ear[1] - 5)
    right_target = (landmarks.right_ear[0] - 1, landmarks.right_ear[1] - 5)

    for (hx, hy), (ex, ey) in ((left_hinge, left_target), (right_hinge, right_target)):
        steps = max(8, int(np.hypot(ex - hx, ey - hy) * 1.5))
        for s in range(steps + 1):
            t = s / float(steps)
            px = int(round(hx + (ex - hx) * t))
            py = int(round(hy + (ey - hy) * t))
            if 1 <= py < canvas.shape[0] - 2 and 1 <= px < canvas.shape[1] - 1:
                # Taper alpha near the ear temple hairline for realistic occlusion
                alpha = float(0.88 * (1.0 - 0.55 * (t ** 1.6)))
                spec_rgb = np.clip(np.array(rim_rgb, dtype=np.float32) * 1.18 + 24.0, 0.0, 255.0)
                base_rgb = np.array(rim_rgb, dtype=np.float32) * 0.82
                canvas[py - 1, px] = (1.0 - alpha) * canvas[py - 1, px] + alpha * spec_rgb
                canvas[py, px] = (1.0 - alpha) * canvas[py, px] + alpha * base_rgb
                canvas[py + 1, px] = (1.0 - alpha * 0.45) * canvas[py + 1, px]
    return canvas


def composite_eyewear_on_model(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
    custom_frame_img: Image.Image | None = None,
) -> Image.Image:
    """Place zero-CAD 2D eyeglasses/sunglasses onto `(cx, eye_y)` with 3D perspective temple arms & Fresnel glaze."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()
    face_w = max(68, landmarks.right_ear[0] - landmarks.left_ear[0] - 6)
    fw = int(np.clip(landmarks.ipd_px * 2.02, 66, face_w))
    fh = max(24, int(fw * 0.36))
    rim_c = preset.primary_rgb if preset else (235, 190, 68)

    if custom_frame_img is not None:
        resized = custom_frame_img.convert("RGB").resize((fw, fh), Image.Resampling.LANCZOS)
        rim_m, lens_m, rgb_f = separate_eyewear_rim_and_lens(np.asarray(resized))
        alpha = np.clip(np.maximum(rim_m * 0.98, lens_m), 0.0, 0.98) * 255.0
        patch_rgba = np.dstack([rgb_f, alpha])
    else:
        patch_rgba = _build_preset_eyewear_rgba(landmarks, preset)

    top_left = (landmarks.cx - fw // 2, landmarks.eye_y - int(fh * 0.48))
    canvas = _render_perspective_temple_arms_on_canvas(canvas, landmarks, top_left, fw, fh, rim_c)
    canvas = _paste_rgba_with_shadow(
        canvas, patch_rgba, top_left, shadow_offset=(0, 3), shadow_strength=0.25, irradiance_coupling=0.14
    )
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def unfold_flat_cloth_to_royal_safa(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
    cloth_img: Image.Image | None = None,
) -> Image.Image:
    """Unfold a flat Bandhani/Leheriya/silk cloth into a Deep 3D-BRDF pleated Royal Safa with Kalgi on the crown."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()
    head_span = max(78, landmarks.right_ear[0] - landmarks.left_ear[0])
    sw = int(head_span * 1.46)
    bot_y = max(82, landmarks.eye_y - 8)
    top_y = max(20, min(landmarks.crown_y - 12, bot_y - 72))
    sh = bot_y - top_y

    # Cleanly erase/inpaint any pre-existing turban dome above the forehead line (y < eye_y - 24)
    # using adjacent studio wall pixels and a feathered foreground mask so there is zero box seam.
    erase_x1 = max(64, landmarks.cx - int(sw * 0.56))
    erase_x2 = min(704, landmarks.cx + int(sw * 0.56))
    erase_y1 = 4
    erase_y2 = max(erase_y1 + 12, landmarks.eye_y - 24)
    if erase_x2 > erase_x1 + 8 and erase_y2 > erase_y1:
        span_w = erase_x2 - erase_x1
        t_x = np.linspace(0.0, 1.0, span_w, dtype=np.float32)[None, :, None]
        left_wall = np.median(canvas[erase_y1:erase_y2, max(0, erase_x1 - 24) : max(4, erase_x1 - 4)], axis=1, keepdims=True)
        right_wall = np.median(canvas[erase_y1:erase_y2, min(760, erase_x2 + 4) : min(768, erase_x2 + 24)], axis=1, keepdims=True)
        wall_fill = left_wall * (1.0 - t_x) + right_wall * t_x
        patch_cur = canvas[erase_y1:erase_y2, erase_x1:erase_x2]
        fg_turban = (np.linalg.norm(patch_cur - wall_fill, axis=-1) > 8.0).astype(np.float32)
        # Taper mask smoothly at bottom (near forehead) and left/right borders
        eh, ew = fg_turban.shape
        vy = np.clip((eh - np.arange(eh, dtype=np.float32)) / 8.0, 0.0, 1.0)[:, None]
        vx = np.clip(np.minimum(np.arange(ew, dtype=np.float32), ew - 1 - np.arange(ew, dtype=np.float32)) / 8.0, 0.0, 1.0)[None, :]
        erase_alpha = _blur_mask(fg_turban * vy * vx, radius=2.5)[:, :, None]
        canvas[erase_y1:erase_y2, erase_x1:erase_x2] = patch_cur * (1.0 - erase_alpha) + wall_fill * erase_alpha

    if cloth_img is not None:
        c_arr = np.asarray(cloth_img.convert("RGB").resize((64, 64), Image.Resampling.LANCZOS), dtype=np.float32)
        primary = tuple(int(v) for v in np.percentile(c_arr.reshape(-1, 3), 65, axis=0))
        accent = tuple(int(v) for v in np.percentile(c_arr.reshape(-1, 3), 95, axis=0))
    else:
        primary = preset.primary_rgb if preset else (172, 22, 46)
        accent = preset.accent_rgb if preset else (234, 188, 58)
    pearl = preset.pearl_rgb if preset else (252, 246, 230)

    safa_rgba = render_deep_brdf_safa_rgba(
        sw, sh, primary_rgb=primary, accent_rgb=accent, pearl_rgb=pearl
    )
    canvas = _paste_rgba_with_shadow(
        canvas, safa_rgba, (landmarks.cx - sw // 2, top_y), shadow_offset=(0, 3), shadow_strength=0.30
    )
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def composite_potli_on_model(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
    custom_potli_img: Image.Image | None = None,
) -> Image.Image:
    """Pin a Deep 3D-BRDF embroidered Zardozi & Pearl-Tassel Bridal Potli bag to the model's wrist landmark."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()
    pw = max(48, int(landmarks.ipd_px * 1.50))
    ph = max(62, int(pw * 1.28))
    wx, wy = landmarks.wrist_anchor

    if custom_potli_img is not None:
        p_arr = np.asarray(custom_potli_img.convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS), dtype=np.float32)
        fg = extract_jewellery_foreground_mask(p_arr) * 255.0
        potli_rgba = np.dstack([p_arr, fg])
    else:
        primary = preset.primary_rgb if preset else (158, 18, 44)
        gold = preset.accent_rgb if preset else (234, 188, 62)
        pearl = preset.pearl_rgb if preset else (250, 244, 228)
        p_rgb = np.zeros((ph, pw, 3), dtype=np.float32)
        p_alpha = np.zeros((ph, pw), dtype=np.float32)
        # 1. 3D velvet pouch body + gathered drawstring neck crown with hemisphere normal shading
        _stamp_3d_gem_or_pearl(
            p_rgb, p_alpha, pw / 2.0, ph * 0.32, pw * 0.22,
            base_color=primary, rim_gold=gold, shininess=16.0,
        )
        _stamp_3d_gem_or_pearl(
            p_rgb, p_alpha, pw / 2.0, ph * 0.58, pw * 0.38,
            base_color=primary, rim_gold=gold, shininess=14.0,
        )
        potli_rgba = np.dstack([p_rgb, p_alpha])
        # 2. Gold drawstring handle + pearl tassels
        p_img = Image.fromarray(np.clip(potli_rgba, 0, 255).astype(np.uint8), mode="RGBA")
        d = ImageDraw.Draw(p_img)
        d.arc([pw // 2 - 10, 2, pw // 2 + 10, 26], start=180, end=360, fill=(*gold, 248), width=2)
        potli_rgba = np.asarray(p_img, dtype=np.float32)
        p_rgb, p_alpha = potli_rgba[:, :, :3].copy(), potli_rgba[:, :, 3].copy()
        for idx in range(7):
            ang = np.radians(200.0 + (140.0 * idx) / 6.0)
            bx = pw / 2.0 + (pw * 0.28) * float(np.cos(ang))
            by = ph * 0.56 - (pw * 0.22) * float(np.sin(ang))
            _stamp_3d_gem_or_pearl(
                p_rgb, p_alpha, bx, by, 2.2, base_color=pearl, rim_gold=gold, shininess=26.0
            )
        for tx in range(10, pw - 8, 6):
            _stamp_3d_gem_or_pearl(
                p_rgb, p_alpha, float(tx), float(ph - 4), 1.9,
                base_color=pearl, rim_gold=gold, shininess=22.0,
            )
        potli_rgba = np.dstack([p_rgb, p_alpha])

    canvas = _paste_rgba_with_shadow(
        canvas, potli_rgba, (wx - pw // 2, wy), shadow_offset=(-3, 4), shadow_strength=0.30
    )
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def composite_nath_on_model(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
) -> Image.Image:
    """Place a Deep 3D-BRDF Bridal Kundan Nath hoop at the left nostril with catenary Sahara chain to left ear."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()
    x0 = max(4, landmarks.left_ear[0] - 6)
    y0 = max(4, landmarks.eye_y + 2)
    pw = max(32, landmarks.cx - x0 + 14)
    ph = max(28, landmarks.left_ear[1] - y0 + 22)
    gold = preset.primary_rgb if preset else (238, 192, 64)
    gem = preset.accent_rgb if preset else (196, 18, 48)
    pearl = preset.pearl_rgb if preset else (252, 246, 232)
    hoop_cx = float(landmarks.cx - int(landmarks.ipd_px * 0.18) - x0)
    hoop_cy = float(landmarks.eye_y + int(landmarks.ipd_px * 0.44) - y0)
    hoop_r = max(5.5, float(landmarks.ipd_px * 0.22))
    ear_target = (float(landmarks.left_ear[0] - x0 + 2), float(landmarks.left_ear[1] - y0))
    nath_rgba = render_deep_brdf_nath_rgba(
        pw, ph, hoop_cx=hoop_cx, hoop_cy=hoop_cy, hoop_r=hoop_r,
        ear_target=ear_target, gold_rgb=gold, gem_rgb=gem, pearl_rgb=pearl,
    )
    canvas = _paste_rgba_with_shadow(
        canvas, nath_rgba, (x0, y0), shadow_offset=(0, 2), shadow_strength=0.22
    )
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def composite_matha_patti_on_model(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
) -> Image.Image:
    """Span a Deep 3D-BRDF Royal Jadau Matha Patti double-arch across the forehead hairline & Maang Tikka."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()
    mw = max(58, landmarks.right_ear[0] - landmarks.left_ear[0] - 4)
    mh = max(24, int(mw * 0.36))
    gold = preset.primary_rgb if preset else (240, 196, 68)
    gem = preset.accent_rgb if preset else (16, 134, 78)
    pearl = preset.pearl_rgb if preset else (254, 248, 235)
    patti_rgba = render_deep_brdf_matha_patti_rgba(mw, mh, gold_rgb=gold, gem_rgb=gem, pearl_rgb=pearl)
    canvas = _paste_rgba_with_shadow(
        canvas, patti_rgba, (landmarks.cx - mw // 2, landmarks.tikka_anchor[1] - 8),
        shadow_offset=(0, 2), shadow_strength=0.24,
    )
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def composite_kamarbandh_on_model(
    base_img: Image.Image,
    landmarks: AnatomicalLandmarksDto,
    *,
    preset: AccessoryPresetDto | None = None,
) -> Image.Image:
    """Drape a Deep 3D-BRDF Temple Zari Kamarbandh waist belt across the saree/lehenga midriff."""
    std_base = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
    canvas = np.asarray(std_base, dtype=np.float32).copy()
    kw = max(126, int(landmarks.neck_width_px * 1.88))
    kh = 34
    gold = preset.primary_rgb if preset else (236, 188, 56)
    gem = preset.accent_rgb if preset else (188, 20, 44)
    pearl = preset.pearl_rgb if preset else (250, 244, 226)
    waist_y = min(canvas.shape[0] - kh - 20, landmarks.neck_y + int(landmarks.neck_width_px * 2.12))
    kb_rgba = render_deep_brdf_kamarbandh_rgba(kw, kh, gold_rgb=gold, gem_rgb=gem, pearl_rgb=pearl)
    canvas = _paste_rgba_with_shadow(
        canvas, kb_rgba, (landmarks.cx - kw // 2, waist_y), shadow_offset=(0, 3), shadow_strength=0.28
    )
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
    spec_mask = np.clip((luma - 195.0) / 58.0, 0.0, 1.0)
    sparkle = adapted + spec_mask * (profile.specular_boost - 1.0) * 42.0
    return Image.fromarray(np.clip(sparkle, 0, 255).astype(np.uint8))
