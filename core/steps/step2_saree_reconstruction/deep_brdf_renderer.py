"""
Deep 3D-BRDF Continuous Distance-Field & Surface-Normal Renderer for Accessories
================================================================================
Eliminates flat 2D `ImageDraw` shapes by computing sub-pixel Signed Distance Fields (SDF),
3D hemisphere/cylinder surface normals `(Nx, Ny, Nz)`, Phong/Blinn specular highlights
`(N · H)^28`, neck-cylinder perspective foreshortening, vertical-gradient lens optics,
and multi-fold 3D toroidal turban (`pech`) shading in vectorized `np.float32`.
"""

from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageFilter


def _blur_2d(arr: np.ndarray, radius: float = 1.2) -> np.ndarray:
    u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    return np.asarray(
        Image.fromarray(u8, mode="L").filter(ImageFilter.GaussianBlur(radius=radius)),
        dtype=np.float32,
    ) / 255.0


def _stamp_3d_gem_or_pearl(
    rgb: np.ndarray,
    alpha: np.ndarray,
    cx: float,
    cy: float,
    radius: float,
    *,
    base_color: tuple[int, int, int],
    rim_gold: tuple[int, int, int] | None = None,
    shininess: float = 28.0,
    opacity_scale: float = 1.0,
) -> None:
    """Render a sub-pixel 3D hemisphere gem/pearl with gold bezel & Blinn-Phong specular glint."""
    h, w = alpha.shape
    r_total = radius + (1.4 if rim_gold else 0.0)
    x1, y1 = max(0, int(math.floor(cx - r_total - 1))), max(0, int(math.floor(cy - r_total - 1)))
    x2, y2 = min(w, int(math.ceil(cx + r_total + 2))), min(h, int(math.ceil(cy + r_total + 2)))
    if x2 <= x1 or y2 <= y1:
        return
    yy, xx = np.mgrid[y1:y2, x1:x2].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    dist = np.hypot(dx, dy)

    # Optional 3D gold bezel setting around the stone
    if rim_gold is not None:
        bezel_cov = np.clip(r_total - dist + 0.5, 0.0, 1.0) * opacity_scale
        nx_b = np.clip(dx / max(1.0, r_total), -1.0, 1.0)
        ny_b = np.clip(dy / max(1.0, r_total), -1.0, 1.0)
        nz_b = np.sqrt(np.maximum(0.0, 1.0 - nx_b * nx_b - ny_b * ny_b))
        diff_b = np.clip(-0.35 * nx_b - 0.55 * ny_b + 0.75 * nz_b, 0.25, 1.15)
        spec_b = np.power(np.clip(-0.25 * nx_b - 0.45 * ny_b + 0.85 * nz_b, 0.0, 1.0), 18.0) * 95.0
        g_col = np.array(rim_gold, dtype=np.float32).reshape((1, 1, 3))
        bezel_rgb = np.clip(g_col * diff_b[:, :, None] + spec_b[:, :, None], 0.0, 255.0)
        sub_a = alpha[y1:y2, x1:x2]
        blend_w = bezel_cov[:, :, None]
        rgb[y1:y2, x1:x2] = rgb[y1:y2, x1:x2] * (1.0 - blend_w) + bezel_rgb * blend_w
        alpha[y1:y2, x1:x2] = np.maximum(sub_a, bezel_cov * 255.0)

    # Inner 3D gemstone or pearl hemisphere
    gem_cov = np.clip(radius - dist + 0.5, 0.0, 1.0) * opacity_scale
    nx = np.clip(dx / max(1.0, radius), -1.0, 1.0)
    ny = np.clip(dy / max(1.0, radius), -1.0, 1.0)
    nz = np.sqrt(np.maximum(0.0, 1.0 - nx * nx - ny * ny))
    diffuse = np.clip(-0.38 * nx - 0.52 * ny + 0.76 * nz, 0.30, 1.12)
    spec = np.power(np.clip(-0.22 * nx - 0.42 * ny + 0.88 * nz, 0.0, 1.0), shininess) * 165.0
    b_col = np.array(base_color, dtype=np.float32).reshape((1, 1, 3))
    gem_rgb = np.clip(b_col * diffuse[:, :, None] + spec[:, :, None], 0.0, 255.0)
    gw = gem_cov[:, :, None]
    rgb[y1:y2, x1:x2] = rgb[y1:y2, x1:x2] * (1.0 - gw) + gem_rgb * gw
    alpha[y1:y2, x1:x2] = np.maximum(alpha[y1:y2, x1:x2], gem_cov * 255.0)


def render_deep_brdf_necklace_rgba(
    nw: int,
    nh: int,
    *,
    gold_rgb: tuple[int, int, int],
    gem_rgb: tuple[int, int, int],
    pearl_rgb: tuple[int, int, int],
    is_groom_mala: bool = False,
) -> np.ndarray:
    """Synthesize a 3D normal-mapped Kundan/Polki bridal necklace or Groom Kanthla Mala."""
    rgb = np.zeros((nh, nw, 3), dtype=np.float32)
    alpha = np.zeros((nh, nw), dtype=np.float32)
    cx, cy = nw / 2.0, 4.0

    if is_groom_mala:
        # 4-Strand 3D Basra Pearl & Emerald Kanthla Mala with cylinder perspective taper
        for strand_idx, r_off in enumerate((0.0, 6.5, 13.0, 19.5)):
            rx = nw * 0.41 + r_off * 0.28
            ry = nh * 0.44 + r_off
            num_nodes = 27 + strand_idx * 2
            for i in range(num_nodes):
                deg = 16.0 + (148.0 * i) / max(1, num_nodes - 1)
                rad = math.radians(deg)
                edge_taper = math.sin(math.radians((deg - 16.0) * 180.0 / 148.0))
                op_scale = float(np.clip(0.35 + 0.65 * edge_taper, 0.35, 1.0))
                bx, by = cx + rx * math.cos(rad), cy + ry * math.sin(rad)
                is_emerald = (strand_idx == 1) or (strand_idx == 3 and i % 3 == 0)
                _stamp_3d_gem_or_pearl(
                    rgb, alpha, bx, by, radius=2.1 * (0.78 + 0.22 * edge_taper),
                    base_color=gem_rgb if is_emerald else pearl_rgb,
                    rim_gold=gold_rgb if is_emerald else None,
                    shininess=34.0 if is_emerald else 18.0,
                    opacity_scale=op_scale,
                )
        return np.dstack([rgb, alpha])

    # 1. Continuous 3D Gold Base Collar Band under the Choker stones
    yy, xx = np.mgrid[0:nh, 0:nw].astype(np.float32)
    rx1, ry1 = nw * 0.36, nh * 0.32
    rx2, ry2 = nw * 0.44, nh * 0.62
    for rx, ry, band_w in ((rx1, ry1, 3.2), (rx2, ry2, 2.6)):
        ang = np.arctan2((yy - cy) / max(1.0, ry), (xx - cx) / max(1.0, rx))
        in_arc = (ang >= math.radians(18.0)) & (ang <= math.radians(162.0))
        ex, ey = cx + rx * np.cos(ang), cy + ry * np.sin(ang)
        d_arc = np.hypot(xx - ex, yy - ey)
        cov = np.clip(band_w - d_arc + 0.5, 0.0, 1.0) * in_arc.astype(np.float32)
        taper = np.clip(np.sin((ang - math.radians(18.0)) * math.pi / math.radians(144.0)), 0.25, 1.0)
        cov *= taper
        nz = np.sqrt(np.maximum(0.0, 1.0 - np.square(np.clip(d_arc / band_w, 0.0, 1.0))))
        shade = (0.65 + 0.45 * nz) * (0.75 + 0.25 * taper)
        g_arr = np.array(gold_rgb, dtype=np.float32).reshape((1, 1, 3)) * shade[:, :, None]
        w_m = cov[:, :, None]
        rgb = rgb * (1.0 - w_m) + np.clip(g_arr, 0.0, 255.0) * w_m
        alpha = np.maximum(alpha, cov * 242.0)

    # 2. Faceted Kundan & Gemstone Settings along Choker and Rani Haar
    for rx, ry, count, rad_px in ((rx1, ry1, 17, 2.6), (rx2, ry2, 21, 2.8)):
        for i in range(count):
            deg = 20.0 + (140.0 * i) / max(1, count - 1)
            rad = math.radians(deg)
            edge_taper = math.sin(math.radians((deg - 20.0) * 180.0 / 140.0))
            op = float(np.clip(0.38 + 0.62 * edge_taper, 0.38, 1.0))
            bx, by = cx + rx * math.cos(rad), cy + ry * math.sin(rad)
            stone_col = gem_rgb if i % 2 == 1 else pearl_rgb
            _stamp_3d_gem_or_pearl(
                rgb, alpha, bx, by, radius=rad_px * (0.76 + 0.24 * edge_taper),
                base_color=stone_col, rim_gold=gold_rgb, shininess=32.0, opacity_scale=op,
            )
            if i % 2 == 0 and 3 <= i <= count - 4:
                _stamp_3d_gem_or_pearl(
                    rgb, alpha, bx, by + rad_px + 3.4, radius=1.8,
                    base_color=gem_rgb, rim_gold=gold_rgb, shininess=36.0, opacity_scale=op * 0.92,
                )

    # 3. Central Royal Pendant Medallion at bottom of Rani Haar
    px, py = cx, cy + ry2 + 5.5
    _stamp_3d_gem_or_pearl(
        rgb, alpha, px, py, radius=5.2, base_color=gem_rgb, rim_gold=gold_rgb, shininess=40.0
    )
    for p_ang in (-35.0, 0.0, 35.0):
        pr = math.radians(90.0 + p_ang)
        _stamp_3d_gem_or_pearl(
            rgb, alpha, px + 7.2 * math.cos(pr), py + 7.2 * math.sin(pr),
            radius=1.7, base_color=pearl_rgb, shininess=20.0,
        )
    return np.dstack([rgb, alpha])


def render_deep_brdf_jhumka_rgba(
    ew: int,
    eh: int,
    *,
    gold_rgb: tuple[int, int, int],
    gem_rgb: tuple[int, int, int],
    pearl_rgb: tuple[int, int, int],
) -> np.ndarray:
    """Synthesize a 3D normal-mapped bell-dome Jhumka earring with earlobe top occlusion taper."""
    rgb = np.zeros((eh, ew, 3), dtype=np.float32)
    alpha = np.zeros((eh, ew), dtype=np.float32)
    cx = ew / 2.0
    # 1. Upper Karnphool ear-stud (with top-edge earlobe occlusion taper)
    _stamp_3d_gem_or_pearl(
        rgb, alpha, cx, ew * 0.34, radius=ew * 0.26,
        base_color=gem_rgb, rim_gold=gold_rgb, shininess=34.0, opacity_scale=0.92,
    )
    # 2. 3D Hemispherical Jhumka Bell Dome (Katori)
    dome_y0 = int(ew * 0.56)
    dome_y1 = eh - 4
    dome_r = ew * 0.44
    yy, xx = np.mgrid[0:eh, 0:ew].astype(np.float32)
    in_dome = (yy >= dome_y0) & (yy <= dome_y1) & (np.hypot(xx - cx, (yy - dome_y1) * 0.85) <= dome_r)
    nx = np.clip((xx - cx) / max(1.0, dome_r), -1.0, 1.0)
    ny = np.clip((yy - (dome_y0 + dome_y1) * 0.5) / max(1.0, (dome_y1 - dome_y0)), -1.0, 1.0)
    nz = np.sqrt(np.maximum(0.0, 1.0 - nx * nx - ny * ny))
    cyl_shade = np.clip(-0.35 * nx - 0.30 * ny + 0.82 * nz, 0.32, 1.18)
    spec = np.power(np.clip(-0.20 * nx - 0.30 * ny + 0.90 * nz, 0.0, 1.0), 22.0) * 110.0
    g_col = np.array(gold_rgb, dtype=np.float32).reshape((1, 1, 3))
    dome_rgb = np.clip(g_col * cyl_shade[:, :, None] + spec[:, :, None], 0.0, 255.0)
    dome_cov = _blur_2d(in_dome.astype(np.float32), radius=0.6)
    rgb = rgb * (1.0 - dome_cov[:, :, None]) + dome_rgb * dome_cov[:, :, None]
    alpha = np.maximum(alpha, dome_cov * 252.0)

    # 3. Hanging Pearl Ghungroo Drops along the Jhumka Rim
    for bx in np.linspace(cx - dome_r + 1.5, cx + dome_r - 1.5, 5):
        _stamp_3d_gem_or_pearl(
            rgb, alpha, float(bx), float(eh - 2.4), radius=1.4,
            base_color=pearl_rgb, shininess=20.0,
        )
    # Top 2px soft earlobe occlusion fade
    alpha[:2, :] *= 0.65
    return np.dstack([rgb, alpha])


def render_deep_brdf_tikka_rgba(
    tw: int,
    th: int,
    *,
    gold_rgb: tuple[int, int, int],
    gem_rgb: tuple[int, int, int],
    pearl_rgb: tuple[int, int, int],
) -> np.ndarray:
    """Synthesize a 3D normal-mapped Maang Tikka with pearl chain and faceted forehead drop."""
    rgb = np.zeros((th, tw, 3), dtype=np.float32)
    alpha = np.zeros((th, tw), dtype=np.float32)
    cx = tw / 2.0
    pend_y = th - tw * 0.50
    for y_chain in np.linspace(2.0, pend_y - tw * 0.34, 4):
        _stamp_3d_gem_or_pearl(
            rgb, alpha, cx, float(y_chain), radius=1.3, base_color=pearl_rgb, rim_gold=gold_rgb, opacity_scale=0.88
        )
    _stamp_3d_gem_or_pearl(
        rgb, alpha, cx, pend_y, radius=tw * 0.32, base_color=gem_rgb, rim_gold=gold_rgb, shininess=36.0
    )
    _stamp_3d_gem_or_pearl(
        rgb, alpha, cx, th - 2.0, radius=1.5, base_color=pearl_rgb, shininess=22.0
    )
    return np.dstack([rgb, alpha])


def render_deep_brdf_eyewear_rgba(
    fw: int,
    fh: int,
    *,
    rim_rgb: tuple[int, int, int],
    lens_rgb: tuple[int, int, int],
    lens_alpha: float = 0.56,
    frame_style: str = "aviator",
    ear_span_px: int = 80,
) -> np.ndarray:
    """Synthesize sub-pixel SDF zero-CAD sunglasses with 3D metallic rim, gradient tint & temple arms."""
    rgb = np.zeros((fh, fw, 3), dtype=np.float32)
    alpha = np.zeros((fh, fw), dtype=np.float32)
    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float32)
    cy = fh * 0.52
    lcx, rcx = fw * 0.26, fw * 0.74
    rx, ry = fw * 0.205, fh * 0.39

    for cx_lens, side_sign in ((lcx, -1.0), (rcx, 1.0)):
        dx = (xx - cx_lens) / max(1.0, rx)
        dy = (yy - cy) / max(1.0, ry)
        if frame_style == "cateye":
            # Upswept outer brow corner for bridal cat-eye silhouette
            dy_mod = dy + 0.18 * side_sign * dx * np.clip(-dy, 0.0, 1.0)
            p_norm = np.power(np.abs(dx) ** 2.5 + np.abs(dy_mod) ** 2.3, 1.0 / 2.4)
        else:
            # Classic Pilot Aviator teardrop contour
            dy_mod = dy - 0.14 * np.clip(dy, 0.0, 1.0) * (1.0 - 0.4 * side_sign * dx)
            p_norm = np.power(np.abs(dx) ** 2.3 + np.abs(dy_mod) ** 2.1, 1.0 / 2.2)

        # 1. Optical Vertical-Gradient Tinted Lens (darker at top brow, clearer at bottom cheek)
        in_lens = np.clip((0.94 - p_norm) * 14.0, 0.0, 1.0)
        vert_grad = np.clip(1.18 - 0.42 * (yy / max(1.0, fh)), 0.65, 1.20)
        l_col = np.array(lens_rgb, dtype=np.float32).reshape((1, 1, 3)) * (0.85 + 0.25 * (yy / max(1.0, fh)))[:, :, None]
        # Curved diagonal Fresnel sky-reflection band across upper-outer lens
        refl_band = np.exp(-np.square((dx * 0.75 + dy * 0.95 + 0.35) * 4.2)) * (1.0 - np.clip(p_norm, 0.0, 1.0))
        lens_shaded = np.clip(l_col + refl_band[:, :, None] * 145.0, 0.0, 255.0)
        lens_cov = in_lens * np.clip(lens_alpha * vert_grad + refl_band * 0.28, 0.18, 0.84)
        rgb = rgb * (1.0 - in_lens[:, :, None]) + lens_shaded * in_lens[:, :, None]
        alpha = np.maximum(alpha, lens_cov * 255.0)

        # 2. 3D Cylindrical Metallic Frame Rim around the lens perimeter
        rim_dist = np.abs(p_norm - 0.95) * min(rx, ry)
        rim_cov = np.clip(1.35 - rim_dist, 0.0, 1.0)
        nz_r = np.sqrt(np.maximum(0.0, 1.0 - np.square(np.clip(rim_dist / 1.35, 0.0, 1.0))))
        spec_r = np.power(nz_r, 24.0) * (1.0 - np.clip(dy, -0.8, 0.8) * 0.5) * 62.0
        r_col = np.array(rim_rgb, dtype=np.float32).reshape((1, 1, 3)) * (0.64 + 0.34 * nz_r)[:, :, None] + spec_r[:, :, None]
        rw = rim_cov[:, :, None]
        rgb = rgb * (1.0 - rw) + np.clip(r_col, 0.0, 255.0) * rw
        alpha = np.maximum(alpha, rim_cov * 252.0)

    # 3. Double Aviator / Sculpted Nose Bridge & Brow Bar + Temple Hinge Pins
    bridge_x = (xx >= lcx + rx * 0.78) & (xx <= rcx - rx * 0.78)
    for bar_y, bar_half_h in ((fh * 0.34, 1.15), (fh * 0.16, 0.85)):
        b_cov = np.clip(bar_half_h - np.abs(yy - bar_y) + 0.5, 0.0, 1.0) * bridge_x.astype(np.float32)
        b_col = np.clip(np.array(rim_rgb, dtype=np.float32).reshape((1, 1, 3)) * 1.08, 0.0, 255.0)
        bw = b_cov[:, :, None]
        rgb = rgb * (1.0 - bw) + b_col * bw
        alpha = np.maximum(alpha, b_cov * 248.0)

    # Outer temple hinge tips (tucking toward the ears)
    hinge_mask = ((xx <= lcx - rx * 0.92) | (xx >= rcx + rx * 0.92)) & (np.abs(yy - fh * 0.36) <= 1.6)
    h_cov = _blur_2d(hinge_mask.astype(np.float32), radius=0.5)
    rgb = rgb * (1.0 - h_cov[:, :, None]) + np.array(rim_rgb, dtype=np.float32).reshape((1, 1, 3)) * h_cov[:, :, None]
    alpha = np.maximum(alpha, h_cov * 240.0)
    return np.dstack([rgb, alpha])


def render_deep_brdf_safa_rgba(
    sw: int,
    sh: int,
    *,
    primary_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    pearl_rgb: tuple[int, int, int],
    cloth_tile: np.ndarray | None = None,
) -> np.ndarray:
    """Synthesize a 3D multi-fold toroidal Jodhpuri/Marwari Safa turban with Kalgi & Tura plume."""
    rgb = np.zeros((sh, sw, 3), dtype=np.float32)
    alpha = np.zeros((sh, sw), dtype=np.float32)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    cx = sw / 2.0
    nx = (xx - cx) / max(1.0, sw * 0.46)
    ny = (yy - sh * 0.62) / max(1.0, sh * 0.58)

    # 1. Sculpted Asymmetric Jodhpuri Turban Crown Silhouette + V-Parted Forehead Pagdi Wrap
    top_dome = (nx * nx * 0.88 + np.square((yy - sh * 0.56) / max(1.0, sh * 0.44))) <= 1.0
    # V-shaped brow line at bottom so center forehead shows the classic Rajputana V-arch
    brow_v_arch = sh * 0.88 - 7.5 * np.exp(-np.square(nx * 2.8))
    above_brow = yy <= brow_v_arch
    # Top-right Royal Tura fan crest
    tura_dx = (xx - sw * 0.66) / max(1.0, sw * 0.22)
    tura_dy = (yy - sh * 0.26) / max(1.0, sh * 0.25)
    in_tura = (tura_dx * tura_dx + tura_dy * tura_dy <= 1.0) & (yy <= sh * 0.44)
    safa_sil = (top_dome & above_brow) | in_tura
    sil_alpha = _blur_2d(safa_sil.astype(np.float32), radius=0.9)

    # 2. 3D Cylindrical Head-Wrap Volume Shading + 6 Overlapping Diagonal Pech (Pleat) Folds
    cyl_light = np.clip(np.cos(np.clip(nx * 1.12, -1.35, 1.35)) * 0.42 + 0.68, 0.42, 1.12)
    # Criss-cross diagonal turban folds (left-over-right & right-over-left pech)
    wave_left = np.sin((xx * 0.22 + yy * 0.38))
    wave_right = np.sin((-xx * 0.22 + yy * 0.38 + 1.2))
    pech_wave = np.where(xx < cx + 4.0 * np.sin(yy * 0.15), wave_left, wave_right)
    fold_shade = 0.84 + 0.20 * pech_wave
    crease_gold = np.clip(pech_wave - 0.72, 0.0, 0.28) / 0.28

    if cloth_tile is not None:
        th_c, tw_c = cloth_tile.shape[:2]
        tiled = np.tile(cloth_tile, (sh // th_c + 2, sw // tw_c + 2, 1))[:sh, :sw].astype(np.float32)
        base_tex = tiled
    else:
        p_col = np.array(primary_rgb, dtype=np.float32).reshape((1, 1, 3))
        a_col = np.array(accent_rgb, dtype=np.float32).reshape((1, 1, 3))
        # Subtle Bandhani diamond tie-dye micro-pattern across the silk folds
        b_grid = (np.sin(xx * 0.55 + yy * 0.55) * np.sin(xx * 0.55 - yy * 0.55)) > 0.78
        base_tex = np.where(b_grid[:, :, None], np.array(pearl_rgb, dtype=np.float32).reshape((1, 1, 3)), p_col)
        base_tex = base_tex * (1.0 - crease_gold[:, :, None] * 0.75) + a_col * (crease_gold[:, :, None] * 0.75)

    # Fan-pleated Tura texture on the upper-right crest
    tura_pleat = 0.80 + 0.25 * np.sin( np.arctan2(tura_dy, tura_dx) * 18.0 )
    total_shade = np.where(in_tura & (~top_dome), tura_pleat, cyl_light * fold_shade)
    rgb = np.clip(base_tex * total_shade[:, :, None], 0.0, 255.0)

    # 3. Gold Zari Forehead Border Trim along the V-Arch
    border_band = np.abs(yy - (brow_v_arch - 1.8)) <= 1.8
    b_mask = _blur_2d((border_band & safa_sil).astype(np.float32), radius=0.6)
    a_arr = np.array(accent_rgb, dtype=np.float32).reshape((1, 1, 3))
    rgb = rgb * (1.0 - b_mask[:, :, None] * 0.88) + a_arr * (b_mask[:, :, None] * 0.88)
    alpha = sil_alpha * 255.0

    # 4. 3D Jeweled Kalgi / Sarpech Brooch & Curved Pearl Plume at Forehead Center
    kx, ky = cx, float(sh * 0.88 - 9.0)
    for feather_step in range(7):
        fy = ky - 5.0 - feather_step * 2.2
        fx = kx + 0.25 * (feather_step ** 1.4)
        _stamp_3d_gem_or_pearl(
            rgb, alpha, fx, fy, radius=max(1.2, 2.6 - feather_step * 0.2),
            base_color=pearl_rgb, rim_gold=accent_rgb if feather_step == 0 else None, shininess=24.0,
        )
    _stamp_3d_gem_or_pearl(
        rgb, alpha, kx, ky, radius=4.2, base_color=primary_rgb, rim_gold=accent_rgb, shininess=38.0
    )
    return np.dstack([rgb, alpha])


def render_deep_brdf_nath_rgba(
    w: int,
    h: int,
    *,
    gold_rgb: tuple[int, int, int],
    gem_rgb: tuple[int, int, int],
    pearl_rgb: tuple[int, int, int],
    hoop_cx: float,
    hoop_cy: float,
    hoop_r: float,
    ear_target: tuple[float, float],
) -> np.ndarray:
    """Synthesize a 3D 22K Gold & Ruby Bridal Nath nose hoop + catenary pearl Sahara chain to left ear."""
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    alpha = np.zeros((h, w), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # 1. 3D Cylindrical Gold Nose Hoop SDF
    d_hoop = np.abs(np.hypot(xx - hoop_cx, yy - hoop_cy) - hoop_r)
    wire_r = 1.25
    cov = np.clip(wire_r - d_hoop + 0.45, 0.0, 1.0)
    nz = np.sqrt(np.maximum(0.0, 1.0 - np.square(np.clip(d_hoop / wire_r, 0.0, 1.0))))
    spec = np.power(nz, 18.0) * 75.0
    g_col = np.array(gold_rgb, dtype=np.float32).reshape((1, 1, 3)) * (0.68 + 0.36 * nz)[:, :, None] + spec[:, :, None]
    w_m = cov[:, :, None]
    rgb = rgb * (1.0 - w_m) + np.clip(g_col, 0.0, 255.0) * w_m
    alpha = np.maximum(alpha, cov * 250.0)

    # 2. Faceted Ruby & Pearl Cluster on Lower-Outer Rim of the Nath Hoop
    for deg_idx, deg in enumerate((115.0, 145.0, 175.0)):
        rad = math.radians(deg)
        bx = hoop_cx + (hoop_r + 1.2) * math.cos(rad)
        by = hoop_cy + (hoop_r + 1.2) * math.sin(rad)
        _stamp_3d_gem_or_pearl(
            rgb, alpha, bx, by, radius=1.9 if deg_idx == 1 else 1.5,
            base_color=gem_rgb if deg_idx == 1 else pearl_rgb,
            rim_gold=gold_rgb, shininess=32.0,
        )

    # 3. Catenary Pearl Sahara Chain Sweeping from Outer Hoop to Left Ear
    x0, y0 = hoop_cx - hoop_r, hoop_cy + 1.0
    x1, y1 = ear_target
    for s in range(9):
        t = s / 8.0
        cx_p = x0 + (x1 - x0) * t
        cy_p = y0 + (y1 - y0) * t + 5.2 * 4.0 * t * (1.0 - t)
        _stamp_3d_gem_or_pearl(
            rgb, alpha, cx_p, cy_p, radius=1.35,
            base_color=pearl_rgb if s % 2 == 0 else gold_rgb,
            shininess=22.0, opacity_scale=0.90,
        )
    return np.dstack([rgb, alpha])


def render_deep_brdf_matha_patti_rgba(
    mw: int,
    mh: int,
    *,
    gold_rgb: tuple[int, int, int],
    gem_rgb: tuple[int, int, int],
    pearl_rgb: tuple[int, int, int],
) -> np.ndarray:
    """Synthesize a 3D Twin-Arch Jadau Kundan & Pearl Matha Patti hairline headband."""
    rgb = np.zeros((mh, mw, 3), dtype=np.float32)
    alpha = np.zeros((mh, mw), dtype=np.float32)
    cx = mw / 2.0
    top_y = 5.0
    side_y = mh - 6.0

    # Left & Right hairline wings meeting at the central Maang Tikka medallion
    for wing_sign in (-1.0, 1.0):
        for i in range(8):
            t = i / 7.0
            wx = cx + wing_sign * (mw * 0.45) * t
            wy = top_y + (side_y - top_y) * (t ** 1.35)
            taper = float(np.clip(1.0 - 0.35 * (t ** 2), 0.55, 1.0))
            _stamp_3d_gem_or_pearl(
                rgb, alpha, wx, wy, radius=2.1 * taper,
                base_color=gem_rgb if i % 2 == 1 else pearl_rgb,
                rim_gold=gold_rgb, shininess=30.0, opacity_scale=taper,
            )
            if i in (2, 4, 6):
                _stamp_3d_gem_or_pearl(
                    rgb, alpha, wx, wy + 3.2, radius=1.35 * taper,
                    base_color=pearl_rgb, shininess=20.0, opacity_scale=taper * 0.9,
                )

    # Central Borla / Tikka Forehead Drop
    _stamp_3d_gem_or_pearl(
        rgb, alpha, cx, top_y + 7.5, radius=3.8,
        base_color=gem_rgb, rim_gold=gold_rgb, shininess=38.0,
    )
    return np.dstack([rgb, alpha])


def render_deep_brdf_kamarbandh_rgba(
    kw: int,
    kh: int,
    *,
    gold_rgb: tuple[int, int, int],
    gem_rgb: tuple[int, int, int],
    pearl_rgb: tuple[int, int, int],
) -> np.ndarray:
    """Synthesize a 3D cylindrical Temple Gold & Emerald Kamarbandh waist belt with pearl festoons."""
    rgb = np.zeros((kh, kw, 3), dtype=np.float32)
    alpha = np.zeros((kh, kw), dtype=np.float32)
    yy, xx = np.mgrid[0:kh, 0:kw].astype(np.float32)
    cx = kw / 2.0
    nx = (xx - cx) / max(1.0, kw * 0.46)
    curve_y = 6.0 + 7.5 * (1.0 - nx * nx)

    # 1. Continuous 3D Cylindrical Gold Waist Band
    d_band = np.abs(yy - curve_y)
    in_span = np.abs(nx) <= 0.96
    cov = np.clip(2.8 - d_band + 0.5, 0.0, 1.0) * in_span.astype(np.float32)
    cyl_foreshorten = np.sqrt(np.maximum(0.20, 1.0 - 0.60 * nx * nx))
    cov *= np.clip(cyl_foreshorten, 0.45, 1.0)
    nz_b = np.sqrt(np.maximum(0.0, 1.0 - np.square(np.clip(d_band / 2.8, 0.0, 1.0))))
    shade = (0.66 + 0.40 * nz_b) * cyl_foreshorten
    g_arr = np.array(gold_rgb, dtype=np.float32).reshape((1, 1, 3)) * shade[:, :, None]
    w_m = cov[:, :, None]
    rgb = rgb * (1.0 - w_m) + np.clip(g_arr, 0.0, 255.0) * w_m
    alpha = np.maximum(alpha, cov * 246.0)

    # 2. Faceted Gemstones Along the Waist Band + Left/Right Hip Pearl Festoon Swags
    for i in range(19):
        u = -0.90 + (1.80 * i) / 18.0
        bx = cx + u * (kw * 0.46)
        by = 6.0 + 7.5 * (1.0 - u * u)
        edge_op = float(np.clip(math.sqrt(max(0.2, 1.0 - 0.65 * u * u)), 0.45, 1.0))
        _stamp_3d_gem_or_pearl(
            rgb, alpha, bx, by, radius=2.3 if i == 9 else 1.75,
            base_color=gem_rgb if i % 2 == 1 else pearl_rgb,
            rim_gold=gold_rgb, shininess=32.0, opacity_scale=edge_op,
        )
    # Draped hip pearl chains on left and right sides
    for hip_sign in (-1.0, 1.0):
        for s in range(7):
            t = s / 6.0
            u = hip_sign * (0.12 + 0.62 * t)
            hx = cx + u * (kw * 0.46)
            hy = 6.0 + 7.5 * (1.0 - u * u) + 8.5 * 4.0 * t * (1.0 - t)
            _stamp_3d_gem_or_pearl(
                rgb, alpha, hx, hy, radius=1.35,
                base_color=pearl_rgb, shininess=20.0, opacity_scale=0.88,
            )
    return np.dstack([rgb, alpha])

