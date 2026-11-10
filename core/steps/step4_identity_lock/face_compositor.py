"""
Step 4 — Post-VTON Dynamic Face, Half-to-Full Identity Graft & Pixel-Lock Compositor (`face_compositor.py`)
===========================================================================================================
1. `detect_dynamic_head_bounds`: Locates `(head_top_y, chin_y, head_left_x, head_right_x)` on both
   full-body portraits (`fh/H <= 0.165`) and half-body/selfie portraits (`fh/H > 0.165`).
2. `graft_identity_onto_full_body`: Scale-and-translation affine head/face + skin-undertone transfer
   that fits any Half-Model (selfie / waist-up photo) or reference Bride/Groom identity onto a
   100% Full-Body Head-to-Toe model or multi-ceremony outfit.
3. `preserve_person_identity`: Restores 100% of the customer's original face, eyes, smile, and hair
   onto VTON outputs with automatic scale-normalization fallback when input framing differs.
"""

from typing import Tuple
import numpy as np
from PIL import Image, ImageFilter, ImageOps


def _blur_2d(arr: np.ndarray, radius: float = 6.0) -> np.ndarray:
    u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    pil = Image.fromarray(u8, mode="L").filter(ImageFilter.GaussianBlur(radius=radius))
    return np.array(pil).astype(np.float32) / 255.0


def _skin_mask_ycbcr(ycbcr: np.ndarray, rgb: np.ndarray) -> np.ndarray:
    """Calibrated Fitzpatrick II–VI Indian skin mask in YCbCr + RGB space (excludes pale & warm wedding walls)."""
    Yf, Cbf, Crf = ycbcr[:, :, 0], ycbcr[:, :, 1], ycbcr[:, :, 2]
    R, G, B = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    not_pale_wall = ~((Yf > 184.0) & ((R - B) < 48.0))
    raw_skin = (
        not_pale_wall
        & (Yf >= 28.0)
        & (Yf <= 238.0)
        & (Cbf >= 72.0)
        & (Cbf <= 136.0)
        & (Crf >= 130.0)
        & (Crf <= 186.0)
        & ((Crf - Cbf) >= 12.0)
        & (R > G)
    )
    H_arr, W_arr = Yf.shape[:2]
    b_w = max(2, int(W_arr * 0.06))
    border_raw = np.concatenate([raw_skin[:, :b_w].reshape(-1), raw_skin[:, -b_w:].reshape(-1)])
    if border_raw.size > 0 and float(border_raw.mean()) > 0.45:
        bg_Y = float(np.median(np.concatenate([Yf[:, :b_w].reshape(-1), Yf[:, -b_w:].reshape(-1)])))
        bg_Cb = float(np.median(np.concatenate([Cbf[:, :b_w].reshape(-1), Cbf[:, -b_w:].reshape(-1)])))
        bg_Cr = float(np.median(np.concatenate([Crf[:, :b_w].reshape(-1), Crf[:, -b_w:].reshape(-1)])))
        is_warm_wall = (
            (np.abs(Cbf - bg_Cb) < 5.0)
            & (np.abs(Crf - bg_Cr) < 5.0)
            & (np.abs(Yf - bg_Y) < 12.0)
        )
        raw_skin = raw_skin & (~is_warm_wall)
    return raw_skin


def detect_dynamic_head_bounds(orig_rgb_pil: Image.Image) -> Tuple[int, int, int, int]:
    """
    Dynamically locates `(head_top_y, chin_y, head_left_x, head_right_x)` in pixel coordinates.
    Supports both Full-Body portraits (head in top 25%) and Half-Body/Selfie portraits (head in top 65%).
    """
    W, H = orig_rgb_pil.size
    default_chin = int(H * 0.178)
    default_left, default_right = int(W * 0.38), int(W * 0.62)

    ycbcr = np.asarray(orig_rgb_pil.convert("YCbCr"), dtype=np.float32)
    rgb = np.asarray(orig_rgb_pil.convert("RGB"), dtype=np.float32)

    search_h = int(H * 0.65)
    w1, w2 = int(W * 0.18), int(W * 0.82)
    sub_ycbcr = ycbcr[:search_h, w1:w2]
    sub_rgb = rgb[:search_h, w1:w2]

    Yf, Cbf, Crf = sub_ycbcr[:, :, 0], sub_ycbcr[:, :, 1], sub_ycbcr[:, :, 2]
    R, G, B = sub_rgb[:, :, 0], sub_rgb[:, :, 1], sub_rgb[:, :, 2]

    # 1. Locate dark hair crown to constrain horizontal head span
    hair_mask = (Yf < 68) & (np.abs(R - G) < 30) & (np.abs(G - B) < 30) & ((Crf - Cbf) < 12)
    h_rows = np.where(hair_mask.sum(axis=1) >= 6)[0]
    if h_rows.size >= 4 and int(h_rows[0]) < int(H * 0.35):
        hair_top_y = int(h_rows[0])
        hy, hx = np.where(hair_mask[hair_top_y : min(search_h, hair_top_y + int(H * 0.22)), :])
        if hx.size >= 12:
            h_xmin = w1 + int(np.percentile(hx, 2))
            h_xmax = w1 + int(np.percentile(hx, 98))
        else:
            h_xmin, h_xmax = int(W * 0.26), int(W * 0.74)
    else:
        hair_top_y = 0
        h_xmin, h_xmax = w1, w2

    # 2. Detect facial skin inside the head search box
    skin_full = _skin_mask_ycbcr(ycbcr[:search_h, :, :], rgb[:search_h, :, :])
    box_y1 = hair_top_y
    box_y2 = min(search_h, hair_top_y + int(H * 0.48)) if hair_top_y > 0 else search_h
    skin_box = skin_full[box_y1:box_y2, h_xmin:h_xmax]

    row_counts = skin_box.sum(axis=1)
    valid_rows = np.where(row_counts >= 5)[0]
    if valid_rows.size < 6:
        return 0, default_chin, default_left, default_right

    face_top_y = box_y1 + int(valid_rows[0])
    # Estimate face width from the upper-middle face band (forehead/cheeks)
    probe_h = max(16, int(H * 0.14))
    probe_band = skin_full[face_top_y : min(search_h, face_top_y + probe_h), h_xmin:h_xmax]
    pys, pxs = np.where(probe_band)
    if pys.size < 12:
        return 0, default_chin, default_left, default_right

    face_xmin = h_xmin + int(np.percentile(pxs, 3))
    face_xmax = h_xmin + int(np.percentile(pxs, 97))
    face_w = max(32, face_xmax - face_xmin)

    # Framing-aware anatomical bounds: tight collar/shoulder guard for full-body models,
    # expanded bounds for close-up selfies / half-body portraits / round faces.
    is_full_body_head = (face_w <= int(W * 0.168)) and (face_top_y <= int(H * 0.145))
    max_chin_search_y = min(search_h, face_top_y + int(face_w * (1.22 if is_full_body_head else 1.44)))
    face_band = skin_full[face_top_y:max_chin_search_y, h_xmin:h_xmax]
    ys, xs = np.where(face_band)
    if ys.size < 16:
        return 0, default_chin, default_left, default_right

    skin_chin_y = face_top_y + int(np.percentile(ys, 96)) + int(H * 0.004)
    if is_full_body_head:
        anatomical_chin_y = face_top_y + int(face_w * 1.15)
        chin_y = min(skin_chin_y, anatomical_chin_y)
        min_chin_bound = max(int(H * 0.10), face_top_y + int(face_w * 0.85))
        max_chin_bound = min(int(H * 0.214), face_top_y + int(face_w * 1.20))
        chin_y = int(np.clip(chin_y, min_chin_bound, max(min_chin_bound + 6, max_chin_bound)))
    else:
        anatomical_chin_y = face_top_y + int(face_w * 1.42)
        chin_y = min(skin_chin_y, anatomical_chin_y)
        min_chin_bound = max(int(H * 0.10), face_top_y + int(face_w * 0.85))
        max_chin_bound = min(int(H * 0.82), face_top_y + int(face_w * 1.48))
        chin_y = int(np.clip(chin_y, min_chin_bound, max(min_chin_bound + 8, max_chin_bound)))

    # Scan upward above `face_top_y` for high bridal bun / gajra / maang tikka / safa crown against top corners
    bg_corner = np.median(
        np.concatenate([rgb[:8, :12].reshape(-1, 3), rgb[:8, -12:].reshape(-1, 3)], axis=0),
        axis=0,
    )
    crown_scan_top = max(2, face_top_y - int(face_w * 0.88))
    if face_top_y > crown_scan_top + 4:
        crown_strip = rgb[crown_scan_top:face_top_y, max(0, face_xmin - 8) : min(W, face_xmax + 8)]
        crown_fg = np.linalg.norm(crown_strip - bg_corner.reshape((1, 1, 3)), axis=-1) > 22.0
        crown_rows = np.where(crown_fg.mean(axis=1) >= 0.15)[0]
        dynamic_crown_y = (crown_scan_top + int(crown_rows[0])) if crown_rows.size > 0 else max(0, face_top_y - int(face_w * 0.36))
    else:
        dynamic_crown_y = max(0, face_top_y - int(face_w * 0.36))

    eff_top_y = min(hair_top_y, dynamic_crown_y) if hair_top_y > 0 else dynamic_crown_y
    if is_full_body_head:
        pad_x = max(int(W * 0.032), int(face_w * 0.18))
        head_left_x = int(np.clip(face_xmin - pad_x, int(W * 0.365), int(W * 0.42)))
        head_right_x = int(np.clip(face_xmax + pad_x, int(W * 0.58), int(W * 0.635)))
    else:
        pad_x = max(int(W * 0.045), int(face_w * 0.26))
        head_left_x = int(np.clip(face_xmin - pad_x, int(W * 0.12), int(W * 0.36)))
        head_right_x = int(np.clip(face_xmax + pad_x, int(W * 0.64), int(W * 0.88)))

    return eff_top_y, chin_y, head_left_x, head_right_x


def _detect_tight_head_oval(pil_img: Image.Image) -> Tuple[int, int, int, int]:
    """
    Locate tight anatomical `(head_top_y, chin_y, tight_left_x, tight_right_x)` without outer-box clamping
    so `graft_identity_onto_full_body` preserves full bridal high buns/gajras and full jawlines.
    """
    W, H = pil_img.size
    ycbcr = np.asarray(pil_img.convert("YCbCr"), dtype=np.float32)
    rgb = np.asarray(pil_img.convert("RGB"), dtype=np.float32)
    search_h = int(H * 0.78)
    w1, w2 = int(W * 0.12), int(W * 0.88)
    skin_full = _skin_mask_ycbcr(ycbcr[:search_h, :, :], rgb[:search_h, :, :])
    skin = skin_full[:, w1:w2]
    row_counts = skin.sum(axis=1)
    valid_rows = np.where(row_counts >= 5)[0]
    if valid_rows.size < 6:
        return int(H * 0.04), int(H * 0.18), int(W * 0.42), int(W * 0.58)

    face_top_y = int(valid_rows[0])
    probe_h = max(16, int(H * 0.14))
    pys, pxs = np.where(skin[face_top_y : min(search_h, face_top_y + probe_h), :])
    if pys.size < 10:
        return int(H * 0.04), int(H * 0.18), int(W * 0.42), int(W * 0.58)

    fx1 = w1 + int(np.percentile(pxs, 4))
    fx2 = w1 + int(np.percentile(pxs, 96))
    fw = max(32, fx2 - fx1)

    max_chin = min(search_h, face_top_y + int(fw * 1.44))
    ys, _xs = np.where(skin[face_top_y:max_chin, :])
    chin_y = face_top_y + (int(np.percentile(ys, 96)) if ys.size >= 10 else int(fw * 1.28))
    chin_y = min(chin_y, face_top_y + int(fw * 1.40))

    # Upward crown/bun/gajra detector so high buns or maang tikkas are never sliced at 0.36 * fw
    bg_corner = np.median(
        np.concatenate([rgb[:8, :12].reshape(-1, 3), rgb[:8, -12:].reshape(-1, 3)], axis=0),
        axis=0,
    )
    crown_scan_top = max(4, face_top_y - int(fw * 0.85))
    default_top = max(4, face_top_y - int(fw * 0.38))
    if face_top_y > crown_scan_top + 4:
        crown_strip = rgb[crown_scan_top:face_top_y, max(0, fx1 - 6) : min(W, fx2 + 6)]
        crown_fg = np.linalg.norm(crown_strip - bg_corner.reshape((1, 1, 3)), axis=-1) > 22.0
        crown_rows = np.where(crown_fg.mean(axis=1) >= 0.16)[0]
        head_top_y = min(default_top, crown_scan_top + int(crown_rows[0])) if crown_rows.size > 0 else default_top
    else:
        head_top_y = default_top

    pad_w = max(6, int(fw * 0.16))
    return head_top_y, chin_y, max(4, fx1 - pad_w), min(W - 4, fx2 + pad_w)


def graft_identity_onto_full_body(
    source_person_pil: Image.Image,
    target_full_body_pil: Image.Image,
    *,
    harmonize_body_skin: bool = True,
) -> Image.Image:
    """
    Scale-and-translation affine head/face + skin-undertone transfer (`US-401` & `US-404`):
    Transfers the person's head/face/smile from `source_person_pil` (which may be a Half-Body photo,
    Close-Up Selfie, or Wedding Hero look) onto `target_full_body_pil` (`768x1024` full-body model/outfit).
    """
    src_rgb = (ImageOps.exif_transpose(source_person_pil) or source_person_pil).convert("RGB")
    tgt_rgb = target_full_body_pil.convert("RGB")
    W, H = tgt_rgb.size

    s_top, s_chin, s_left, s_right = _detect_tight_head_oval(src_rgb)
    t_top, t_chin, t_left, t_right = _detect_tight_head_oval(tgt_rgb)

    sw = max(28, s_right - s_left)
    sh = max(32, s_chin - s_top)
    tw = max(28, t_right - t_left)
    th = max(32, t_chin - t_top)

    src_arr = np.asarray(src_rgb, dtype=np.float32)
    tgt_arr = np.asarray(tgt_rgb, dtype=np.float32).copy()

    # 1. Harmonize visible body skin on target (hands, neck, midriff) toward source facial skin tone
    src_ycbcr = np.asarray(src_rgb.convert("YCbCr"), dtype=np.float32)
    tgt_ycbcr = np.asarray(tgt_rgb.convert("YCbCr"), dtype=np.float32)
    s_skin = _skin_mask_ycbcr(src_ycbcr[s_top:s_chin, s_left:s_right], src_arr[s_top:s_chin, s_left:s_right])
    t_skin_head = _skin_mask_ycbcr(tgt_ycbcr[t_top:t_chin, t_left:t_right], tgt_arr[t_top:t_chin, t_left:t_right])

    if harmonize_body_skin and s_skin.sum() >= 25 and t_skin_head.sum() >= 25:
        s_mean = src_arr[s_top:s_chin, s_left:s_right][s_skin].mean(axis=0)
        t_mean = tgt_arr[t_top:t_chin, t_left:t_right][t_skin_head].mean(axis=0)
        delta_rgb = np.clip(s_mean - t_mean, -24.0, 24.0).reshape((1, 1, 3))
        full_body_skin = _skin_mask_ycbcr(tgt_ycbcr, tgt_arr)
        skin_alpha = _blur_2d(full_body_skin.astype(np.float32), radius=2.5)[:, :, None]
        tgt_arr = np.clip(tgt_arr + delta_rgb * skin_alpha * 0.72, 0.0, 255.0)

    # 2. Extract and proportionally scale the source head+face patch to match target head dimensions
    pad_s_top = max(0, s_top - int(sh * 0.08))
    pad_s_bot = min(src_rgb.height, s_chin + int(sh * 0.08))
    pad_s_l = max(0, s_left - int(sw * 0.10))
    pad_s_r = min(src_rgb.width, s_right + int(sw * 0.10))

    head_crop = src_rgb.crop((pad_s_l, pad_s_top, pad_s_r, pad_s_bot))
    scale = float(np.clip(1.04 * 0.5 * (tw / float(sw) + th / float(sh)), 0.24, 2.2))
    new_w = max(28, int(round(head_crop.width * scale)))
    new_h = max(32, int(round(head_crop.height * scale)))
    scaled_head = np.asarray(head_crop.resize((new_w, new_h), Image.Resampling.LANCZOS), dtype=np.float32)

    # Align chin & horizontal center
    chin_offset_in_crop = int(round((s_chin - pad_s_top) * scale))
    cx_target = (t_left + t_right) // 2
    paste_x = cx_target - new_w // 2
    paste_y = t_chin - chin_offset_in_crop

    # 3. Cleanly erase any old hair/crown above target neck using row-interpolated adjacent studio wall
    erase_y1 = max(2, min(t_top, paste_y) - 8)
    erase_y2 = min(H - 4, t_chin - int(th * 0.14))
    erase_x1 = max(24, min(t_left, paste_x) - 14)
    erase_x2 = min(W - 24, max(t_right, paste_x + new_w) + 14)
    if erase_y2 > erase_y1 + 6 and erase_x2 > erase_x1 + 8:
        ew = erase_x2 - erase_x1
        tx = np.linspace(0.0, 1.0, ew, dtype=np.float32)[None, :, None]
        l_wall = np.median(tgt_arr[erase_y1:erase_y2, max(0, erase_x1 - 20) : max(4, erase_x1 - 2)], axis=1, keepdims=True)
        r_wall = np.median(tgt_arr[erase_y1:erase_y2, min(W - 4, erase_x2 + 2) : min(W, erase_x2 + 20)], axis=1, keepdims=True)
        wall_fill = l_wall * (1.0 - tx) + r_wall * tx
        cur_sub = tgt_arr[erase_y1:erase_y2, erase_x1:erase_x2]
        fg_old = (np.linalg.norm(cur_sub - wall_fill, axis=-1) > 8.0).astype(np.float32)
        eh = erase_y2 - erase_y1
        vy = np.clip((eh - np.arange(eh, dtype=np.float32)) / 8.0, 0.0, 1.0)[:, None]
        e_alpha = _blur_2d(fg_old * vy, radius=2.5)[:, :, None]
        tgt_arr[erase_y1:erase_y2, erase_x1:erase_x2] = cur_sub * (1.0 - e_alpha) + wall_fill * e_alpha

    # 4. Build elliptical head+face alpha mask (rejecting bright studio background corners from source crop)
    yy_p, xx_p = np.mgrid[0:new_h, 0:new_w].astype(np.float32)
    pcx, pcy = new_w * 0.5, new_h * 0.48
    prx, pry = new_w * 0.43, new_h * 0.45
    ellipse = (((xx_p - pcx) / max(1.0, prx)) ** 2 + ((yy_p - pcy) / max(1.0, pry)) ** 2) <= 1.0
    src_corner_bg = np.median(
        np.concatenate([scaled_head[:4, :8].reshape(-1, 3), scaled_head[:4, -8:].reshape(-1, 3)], axis=0),
        axis=0,
    )
    not_src_bg = np.linalg.norm(scaled_head - src_corner_bg.reshape((1, 1, 3)), axis=-1) > 20.0
    raw_alpha = (ellipse & (not_src_bg | (yy_p > new_h * 0.25))).astype(np.float32)
    feather = _blur_2d(raw_alpha, radius=max(3.0, min(6.0, new_w * 0.045)))[:, :, None]

    x1, y1 = max(0, paste_x), max(0, paste_y)
    x2, y2 = min(W, paste_x + new_w), min(H, paste_y + new_h)
    if x2 > x1 and y2 > y1:
        sub_head = scaled_head[y1 - paste_y : y2 - paste_y, x1 - paste_x : x2 - paste_x]
        sub_a = feather[y1 - paste_y : y2 - paste_y, x1 - paste_x : x2 - paste_x]
        tgt_arr[y1:y2, x1:x2] = tgt_arr[y1:y2, x1:x2] * (1.0 - sub_a) + sub_head * sub_a

    return Image.fromarray(np.clip(tgt_arr, 0.0, 255.0).astype(np.uint8), mode="RGB")


def preserve_person_identity(orig_person_pil: Image.Image, vton_result_pil: Image.Image) -> Image.Image:
    """
    Composite the original person's head/face back onto the VTON output.
    If the customer uploaded a Half-Body / Selfie (`face_w` scale differs from VTON output),
    automatically delegates to `graft_identity_onto_full_body` so identity is 100% locked!
    """
    try:
        orig_person_pil = ImageOps.exif_transpose(orig_person_pil) or orig_person_pil
        W, H = vton_result_pil.size
        s_top, s_chin, s_left, s_right = detect_dynamic_head_bounds(orig_person_pil)
        s_fh_ratio = (s_chin - s_top) / max(1.0, float(orig_person_pil.height))
        if s_fh_ratio > 0.20:
            return graft_identity_onto_full_body(orig_person_pil, vton_result_pil, harmonize_body_skin=True)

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

        head_top_y, chin_y, head_left_x, head_right_x = detect_dynamic_head_bounds(orig_resized)

        head_roi_orig = orig_arr[head_top_y:chin_y, head_left_x:head_right_x, :]
        head_roi_vton = vton_arr[head_top_y:chin_y, head_left_x:head_right_x, :]
        head_patch_diff = float(np.abs(head_roi_orig - head_roi_vton).mean()) if head_roi_orig.size > 0 else 999.0
        if head_patch_diff > 85.0:
            return graft_identity_onto_full_body(orig_person_pil, vton_result_pil, harmonize_body_skin=True)

        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        if head_patch_diff <= 42.0:
            head_mask = (yy < float(chin_y)) & (xx > float(head_left_x)) & (xx < float(head_right_x))
            box_w = max(40.0, float(head_right_x - head_left_x))
            orig_luma = 0.299 * orig_arr[:, :, 0] + 0.587 * orig_arr[:, :, 1] + 0.114 * orig_arr[:, :, 2]
            lateral_band = (
                (yy >= float(chin_y))
                & (yy <= float(chin_y + int(H * 0.038)))
                & (xx > float(head_left_x))
                & (xx < float(head_right_x))
                & ((xx < float(head_left_x) + 0.24 * box_w) | (xx > float(head_right_x) - 0.24 * box_w))
                & (orig_luma < 58.0)
            )
            head_mask = head_mask | lateral_band
        else:
            cx = 0.5 * (head_left_x + head_right_x)
            cy = 0.5 * (head_top_y + chin_y)
            rx = max(20.0, 0.48 * (head_right_x - head_left_x))
            ry = max(24.0, 0.52 * (chin_y - head_top_y))
            head_mask = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0) & (yy < float(chin_y))

        feather_r = float(np.clip((head_right_x - head_left_x) * 0.035, 3.5, 6.5))
        alpha = _blur_2d(head_mask.astype(np.float32), radius=feather_r)[:, :, None]

        locked = vton_arr * (1.0 - alpha) + orig_arr * alpha
        return Image.fromarray(np.clip(locked, 0, 255).astype(np.uint8))
    except Exception:
        return vton_result_pil
