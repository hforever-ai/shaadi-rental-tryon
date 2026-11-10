"""
Phase 8 — Next-Gen India Shaadi Gap-Closure CV Compositors (US-301, US-302, US-304)
===================================================================================
Deterministic computer-vision compositors and anthropometric calculators for:
  1. `render_masterji_fitting_slip` (`US-301`): 1200x900 Masterji Tailoring & Blouse-Cut Blueprint Card.
  2. `render_shaadi_trunk_storyboard` (`US-302`): 1440x960 4-Ceremony Complete Shaadi Trunk Storyboard.
  3. `analyze_skin_undertone_and_match` (`US-304`): CIE-inspired Indian Skin-Undertone & Ceremony Matchmaker.
"""

from __future__ import annotations

from typing import Any
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from core.steps.step2_saree_reconstruction.accessory_compositor import (
    detect_anatomical_landmarks_from_image,
)
from core.steps.step2_saree_reconstruction.lifecycle_compositor import (
    _adorn_bride_with_solah_shringar,
    harmonize_studio_portrait_backdrop,
)
from core.steps.step4_identity_lock.face_compositor import (
    graft_identity_onto_full_body,
)


def _font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """Return a scalable Pillow font at `size` px (`Pillow >= 10.1` built-in scalable font)."""
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _relight_ceremony_card(img: Image.Image, gain_rgb: tuple[float, float, float]) -> Image.Image:
    """Apply subtle ceremony color-temperature relighting to a portrait card."""
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    gains = np.array(gain_rgb, dtype=np.float32).reshape((1, 1, 3))
    out = np.clip(arr * gains, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


_BRIDE_SIZE_CHART: dict[str, dict[str, float]] = {
    "S (34)": {"chest": 34.0, "waist": 28.0, "hip": 37.5, "shoulder": 13.8},
    "M (36)": {"chest": 36.0, "waist": 30.0, "hip": 39.5, "shoulder": 14.3},
    "L (38-40)": {"chest": 38.5, "waist": 32.5, "hip": 42.0, "shoulder": 14.8},
    "XL (42)": {"chest": 42.0, "waist": 36.0, "hip": 45.5, "shoulder": 15.5},
}

_GROOM_SIZE_CHART: dict[str, dict[str, float]] = {
    "38 Medium": {"chest": 38.5, "waist": 33.0, "hip": 39.0, "shoulder": 17.4},
    "40 Regular": {"chest": 40.5, "waist": 35.0, "hip": 41.0, "shoulder": 18.0},
    "42 Broad Royal": {"chest": 42.5, "waist": 37.5, "hip": 43.0, "shoulder": 18.6},
    "44 Plus Royal": {"chest": 44.5, "waist": 40.0, "hip": 45.0, "shoulder": 19.2},
}


def render_masterji_fitting_slip(
    base_img: Image.Image,
    *,
    gender: str = "Bride",
    height_cm: int = 163,
    heel_inches: float = 3.0,
    standard_size: str = "Auto",
    custom_chest_in: float | None = None,
    custom_waist_in: float | None = None,
    fit_preference: str = "Comfort Fit (+1.5 in Margin)",
    blouse_cut: str = "Sweetheart Bridal Cut",
    sleeve_length: str = "Elbow Zardosi Sleeve (11 in)",
    midriff_coverage: str = "Classic Half-Saree Coverage",
) -> tuple[Image.Image, dict[str, Any]]:
    """
    Compute SKU Garment Size & Alteration Match and render a `1200x900` Masterji Blueprint Sheet (`US-301`).
    Prioritizes user-entered `custom_chest_in`/`custom_waist_in` or selected `standard_size` over height estimates,
    and clearly labels `measurement_source` (`USER_ENTERED_OR_SIZE_CHART` vs `ESTIMATED_SIZE_GUIDE_VERIFY_AT_TRIAL`).
    """
    portrait = harmonize_studio_portrait_backdrop(base_img.convert("RGB"))
    is_groom = gender.strip().lower() == "groom"
    is_kids = gender.strip().lower() == "kids"
    lm = detect_anatomical_landmarks_from_image(
        portrait,
        model_id="masterji_subject",
        model_area="Men" if is_groom else ("Kids" if is_kids else "Women"),
    )

    shoulder_px = max(48.0, float(lm.neck_width_px) * 2.15)
    waist_width_ratio = np.clip(shoulder_px / max(1.0, float(portrait.width)), 0.22, 0.48)
    comfort_delta = 0.8 if "Comfort" in fit_preference else (0.0 if "Sculpted" in fit_preference else 1.2)
    clean_std_size = (standard_size or "Auto").strip()
    has_explicit_input = (custom_chest_in is not None) or (custom_waist_in is not None) or (clean_std_size not in ("", "Auto"))
    measurement_source = (
        "USER_ENTERED_OR_SIZE_CHART"
        if has_explicit_input
        else "ESTIMATED_SIZE_GUIDE_VERIFY_AT_TRIAL"
    )

    if is_kids:
        chest_in = round(float(custom_chest_in) if custom_chest_in is not None else (24.0 + (height_cm - 120) * 0.16 + comfort_delta * 0.5), 1)
        waist_in = round(float(custom_waist_in) if custom_waist_in is not None else (chest_in - 2.5), 1)
        hip_in = round(chest_in + 1.5, 1)
        shoulder_in = round(10.5 + (height_cm - 120) * 0.05, 1)
        blouse_len_in = round(height_cm * 0.11, 1)
        rec_size = clean_std_size if clean_std_size not in ("", "Auto") else "Kids 8-10Y (Custom Margin)"
    elif is_groom:
        if clean_std_size in _GROOM_SIZE_CHART and custom_chest_in is None:
            spec = _GROOM_SIZE_CHART[clean_std_size]
            chest_in = round(spec["chest"] + (0.5 if "Comfort" in fit_preference else 0.0), 1)
            waist_in = round(float(custom_waist_in) if custom_waist_in is not None else spec["waist"], 1)
            hip_in = spec["hip"]
            shoulder_in = spec["shoulder"]
            rec_size = clean_std_size
        elif custom_chest_in is not None:
            chest_in = round(float(custom_chest_in), 1)
            waist_in = round(float(custom_waist_in) if custom_waist_in is not None else (chest_in - 5.5), 1)
            hip_in = round(chest_in - 1.0, 1)
            shoulder_in = round(17.2 + (chest_in - 38.0) * 0.25, 1)
            rec_size = (
                "38 Medium"
                if chest_in < 39.5
                else ("40 Regular" if chest_in < 41.5 else ("42 Broad Royal" if chest_in <= 43.0 else "44 Plus Royal"))
            )
        else:
            chest_in = round(38.0 + (height_cm - 170) * 0.22 + waist_width_ratio * 4.0 + comfort_delta, 1)
            waist_in = round(chest_in - 5.5, 1)
            hip_in = round(chest_in - 1.0, 1)
            shoulder_in = round(17.2 + (height_cm - 170) * 0.06, 1)
            rec_size = "38 Medium" if chest_in < 39.5 else ("40 Regular" if chest_in < 42.0 else "42 Broad Royal")
        blouse_len_in = round(height_cm * 0.235, 1)
    else:
        if clean_std_size in _BRIDE_SIZE_CHART and custom_chest_in is None:
            spec = _BRIDE_SIZE_CHART[clean_std_size]
            chest_in = round(spec["chest"] + (0.5 if "Comfort" in fit_preference else 0.0), 1)
            waist_in = round(float(custom_waist_in) if custom_waist_in is not None else spec["waist"], 1)
            hip_in = spec["hip"]
            shoulder_in = spec["shoulder"]
            rec_size = clean_std_size
        elif custom_chest_in is not None:
            chest_in = round(float(custom_chest_in), 1)
            waist_in = round(float(custom_waist_in) if custom_waist_in is not None else (chest_in - 6.0), 1)
            hip_in = round(chest_in + 3.5, 1)
            shoulder_in = round(13.8 + (chest_in - 34.0) * 0.20, 1)
            rec_size = (
                "S (34)"
                if chest_in < 35.0
                else ("M (36)" if chest_in < 37.5 else ("L (38-40)" if chest_in <= 40.5 else "XL (42)"))
            )
        else:
            chest_in = round(34.0 + (height_cm - 158) * 0.20 + waist_width_ratio * 3.5 + comfort_delta, 1)
            waist_in = round(chest_in - 6.0, 1)
            hip_in = round(chest_in + 3.5, 1)
            shoulder_in = round(14.0 + (height_cm - 158) * 0.05, 1)
            rec_size = "S (34)" if chest_in < 35.0 else ("M (36)" if chest_in < 37.5 else "L (38-40)")
        blouse_len_in = round(14.0 + (0.8 if "Zero-Show" in midriff_coverage else 0.0), 1)

    floor_skirt_in = round(height_cm * 0.245 + float(heel_inches), 1)

    W, H = 1200, 900
    canvas = Image.new("RGB", (W, H), (250, 247, 240))
    draw = ImageDraw.Draw(canvas)
    f_title = _font(22)
    f_sub = _font(16)
    f_sec = _font(17)
    f_row = _font(15)

    # Top Royal Header Banner
    draw.rectangle([0, 0, W, 78], fill=(28, 17, 20))
    header_title = (
        "SHAADIVASTRA AI MASTERJI | GROOM SHERWANI, COLLAR & MOJARI BLUEPRINT"
        if is_groom
        else "SHAADIVASTRA AI MASTERJI | TAILORING & BLOUSE-CUT BLUEPRINT"
    )
    footwear_tag = f"Mojari / Shoe Lift: +{heel_inches:.1f} in" if is_groom else f"Footwear Heel: +{heel_inches:.1f} in"
    draw.text((28, 14), header_title, fill=(253, 230, 138), font=f_title)
    draw.text(
        (28, 44),
        f"Recommended Fit: {rec_size}  |  Height: {height_cm} cm  |  {footwear_tag}  |  100% Reversible Kachha-Tanka (+2.0 in)",
        fill=(245, 240, 230),
        font=f_sub,
    )

    # Left Panel: Annotated Model Portrait (Full Head-to-Toe Contained)
    p_card = ImageOps.pad(portrait, (460, 740), method=Image.Resampling.LANCZOS, color=(236, 229, 214), centering=(0.5, 0.5))
    canvas.paste(p_card, (32, 102))
    draw.rectangle([32, 102, 492, 842], outline=(180, 140, 80), width=2)

    guide_rows = (
        [
            (245, f"Shoulder Span: {shoulder_in}\""),
            (320, f"Royal Chest: {chest_in}\""),
            (410, f"Waist Taper: {waist_in}\" ({fit_preference.split('(')[0].strip()})"),
            (510, f"Sherwani Ghera / Flare: {hip_in}\""),
            (785, f"Churidar Outseam (+{heel_inches:.1f}\" Mojari): {floor_skirt_in}\""),
        ]
        if is_groom
        else [
            (245, f"Shoulder: {shoulder_in}\""),
            (320, f"Bust / Chest: {chest_in}\""),
            (410, f"Waist: {waist_in}\" ({fit_preference.split('(')[0].strip()})"),
            (510, f"Hip / Flare: {hip_in}\""),
            (785, f"Floor Hem (+{heel_inches:.1f}\" Heel): {floor_skirt_in}\""),
        ]
    )
    for gy, glabel in guide_rows:
        draw.line([(54, gy), (470, gy)], fill=(217, 119, 6), width=2)
        draw.rectangle([62, gy - 26, 412, gy - 2], fill=(28, 17, 20))
        draw.text((70, gy - 22), glabel, fill=(253, 230, 138), font=f_row)

    # Right Panel: Masterji Specification Sheet & Role-Aware Customizer Card
    rx0, ry0, rx1, ry1 = 524, 102, 1168, 842
    draw.rectangle([rx0, ry0, rx1, ry1], fill=(255, 255, 255), outline=(220, 210, 195), width=2)
    draw.rectangle([rx0, ry0, rx1, ry0 + 54], fill=(136, 19, 55))
    draw.text(
        (rx0 + 20, ry0 + 16),
        f"MASTERJI REVERSIBLE FITTING SLIP  |  SIZE {rec_size}",
        fill=(255, 255, 255),
        font=f_sec,
    )

    metrics = (
        [
            ("1. Recommended Groom Size", rec_size),
            ("2. Royal Chest Circumference", f"{chest_in} in (+2.0 in Reversible Margin)"),
            ("3. Natural Waist Taper", f"{waist_in} in ({fit_preference})"),
            ("4. Sherwani Hem Flare / Ghera", f"{hip_in} in"),
            ("5. Shoulder Seam Span", f"{shoulder_in} in"),
            ("6. Sherwani / Achkan Coat Length", f"{blouse_len_in} in"),
            ("7. Churidar / Trouser Outseam (with Mojari)", f"{floor_skirt_in} in (includes +{heel_inches:.1f} in Lift)"),
        ]
        if is_groom
        else [
            ("1. Recommended Studio Size", rec_size),
            ("2. Chest / Bust Circumference", f"{chest_in} in (+2.0 in Reversible Margin)"),
            ("3. Natural Waist Fit", f"{waist_in} in ({fit_preference})"),
            ("4. Hip / Kalidar Ghera", f"{hip_in} in"),
            ("5. Shoulder Seam Span", f"{shoulder_in} in"),
            ("6. Blouse / Jacket Length", f"{blouse_len_in} in"),
            ("7. Floor Skirt / Saree Fall (with Heels)", f"{floor_skirt_in} in (includes +{heel_inches:.1f} in Heel)"),
        ]
    )
    cy = ry0 + 72
    for label, val in metrics:
        draw.rectangle([rx0 + 20, cy, rx1 - 20, cy + 46], fill=(250, 247, 240), outline=(232, 224, 212))
        draw.text((rx0 + 30, cy + 14), label, fill=(87, 83, 78), font=f_row)
        draw.text((rx0 + 345, cy + 14), val, fill=(17, 17, 17), font=f_row)
        cy += 55

    # Role-Aware Customizer Box (Groom Bandhgala/Sherwani vs Bridal Blouse/Choli)
    draw.rectangle([rx0 + 20, cy + 8, rx1 - 20, ry1 - 20], fill=(253, 242, 248), outline=(244, 114, 182), width=2)
    spec_heading = (
        "BESPOKE GROOM COLLAR, CUFF & CHEST TAPER SPECIFICATION"
        if is_groom
        else "CUSTOM BLOUSE / CHOLI & MODESTY SPECIFICATION"
    )
    cut_prefix = "Collar & Placket" if is_groom else "Neckline Cut"
    sleeve_prefix = "Cuff & Sleeve Finish" if is_groom else "Sleeve Style"
    drape_prefix = "Dupatta / Stole Drape" if is_groom else "Drape & Coverage"
    draw.text((rx0 + 32, cy + 22), spec_heading, fill=(136, 19, 55), font=f_sec)
    draw.text((rx0 + 32, cy + 54), f"- {cut_prefix}: {blouse_cut}", fill=(17, 17, 17), font=f_row)
    draw.text((rx0 + 32, cy + 82), f"- {sleeve_prefix}: {sleeve_length}", fill=(17, 17, 17), font=f_row)
    draw.text((rx0 + 32, cy + 110), f"- {drape_prefix}: {midriff_coverage}", fill=(17, 17, 17), font=f_row)
    source_note = (
        "Verified User / Size-Chart Spec | Non-Destructive Kachha-Tanka Included Free"
        if measurement_source == "USER_ENTERED_OR_SIZE_CHART"
        else "Estimated Size Guide | Verify Exact Fit During 3-Day Advance Home Trial"
    )
    draw.text(
        (rx0 + 32, cy + 142),
        f"[OK] {source_note}",
        fill=(21, 128, 61),
        font=f_row,
    )

    foot_word = "Mojari" if is_groom else "Heel"
    summary = (
        f"Size {rec_size} • Chest/Bust {chest_in}\" • Waist {waist_in}\" • "
        f"Length {floor_skirt_in}\" (+{heel_inches:.1f}\" {foot_word}) • {blouse_cut}"
    )
    return canvas, {
        "recommended_size": rec_size,
        "chest_bust_in": chest_in,
        "waist_in": waist_in,
        "hip_in": hip_in,
        "shoulder_in": shoulder_in,
        "blouse_choli_length_in": blouse_len_in,
        "floor_skirt_length_with_heels_in": floor_skirt_in,
        "reversible_margin_in": 2.0,
        "measurement_source": measurement_source,
        "masterji_summary": summary,
    }


def render_shaadi_trunk_storyboard(
    haldi_img: Image.Image,
    mehendi_img: Image.Image,
    sangeet_img: Image.Image,
    wedding_img: Image.Image,
    *,
    role: str = "Bride",
    trunk_title: str = "Complete 4-Ceremony Shaadi Trunk (25% Full-Wedding Bundle Off)",
    rents_inr: tuple[int, int, int, int] = (2499, 3999, 4499, 5999),
    lock_identity_graft: bool = False,
) -> tuple[Image.Image, tuple[str, ...], int, int, int]:
    """Render a `1440x960` 4-Ceremony Shaadi Trunk Storyboard with 25% bundle discount (`US-302`)."""
    w_base = harmonize_studio_portrait_backdrop(wedding_img)

    # Preserve 100% photorealistic lookbook cards by default; only graft if explicitly requested
    haldi_id = graft_identity_onto_full_body(w_base, haldi_img) if lock_identity_graft else haldi_img
    mehendi_id = graft_identity_onto_full_body(w_base, mehendi_img) if lock_identity_graft else mehendi_img
    sangeet_id = graft_identity_onto_full_body(w_base, sangeet_img) if lock_identity_graft else sangeet_img

    c1 = _relight_ceremony_card(
        harmonize_studio_portrait_backdrop(haldi_id),
        (1.06, 1.03, 0.94),
    )
    c2 = _relight_ceremony_card(
        harmonize_studio_portrait_backdrop(mehendi_id),
        (1.02, 1.04, 0.96),
    )
    c3 = _relight_ceremony_card(
        harmonize_studio_portrait_backdrop(sangeet_id),
        (1.05, 0.99, 0.95),
    )
    c4 = _relight_ceremony_card(
        w_base,
        (1.08, 1.01, 0.92),
    )

    ceremonies = (
        ("1. Haldi Morning (5500K Sun)", c1, rents_inr[0], (217, 119, 6)),
        ("2. Mehendi Sundowner", c2, rents_inr[1], (5, 150, 105)),
        ("3. Sangeet & Cocktail Night", c3, rents_inr[2], (91, 33, 182)),
        ("4. Shubh Vivah Muhurtham", c4, rents_inr[3], (157, 23, 77)),
    )

    indiv_total = int(sum(rents_inr))
    savings_inr = int(round(indiv_total * 0.25))
    bundle_rent = indiv_total - savings_inr

    W, H = 1440, 960
    canvas = Image.new("RGB", (W, H), (28, 16, 20))
    draw = ImageDraw.Draw(canvas)
    f_title = _font(22)
    f_sub = _font(16)
    f_card = _font(16)

    draw.rectangle([0, 0, W, 86], fill=(42, 20, 27))
    draw.text(
        (28, 14),
        f"SHAADIVASTRA 4-CEREMONY {role.upper()} TRUNK  |  {trunk_title.upper()}",
        fill=(253, 230, 138),
        font=f_title,
    )
    draw.text(
        (28, 48),
        f"4-Ceremony Individual Rent: Rs.{indiv_total:,}  |  Complete Trunk Price (25% Off): Rs.{bundle_rent:,}  |  You Save: Rs.{savings_inr:,}  |  100% Photorealistic Lookbook",
        fill=(255, 255, 255),
        font=f_sub,
    )

    col_w = 330
    gap = 24
    x_start = 24
    labels_out: list[str] = []
    for idx, (label, img_c, rent_val, badge_rgb) in enumerate(ceremonies):
        labels_out.append(label)
        x0 = x_start + idx * (col_w + gap)
        y0 = 108
        draw.rectangle([x0, y0, x0 + col_w, y0 + 760], fill=(250, 247, 240), outline=(217, 119, 6), width=2)
        draw.rectangle([x0, y0, x0 + col_w, y0 + 44], fill=badge_rgb)
        draw.text((x0 + 14, y0 + 12), label, fill=(255, 255, 255), font=f_card)
        fitted = ImageOps.pad(img_c, (col_w - 16, 648), method=Image.Resampling.LANCZOS, color=(236, 229, 214), centering=(0.5, 0.5))
        canvas.paste(fitted, (x0 + 8, y0 + 52))
        draw.rectangle([x0 + 8, y0 + 706, x0 + col_w - 8, y0 + 750], fill=(28, 16, 20))
        draw.text((x0 + 18, y0 + 718), f"Ceremony {idx + 1} Rent: Rs.{rent_val:,}", fill=(253, 230, 138), font=f_card)

    draw.rectangle([24, 886, W - 24, 942], fill=(21, 128, 61))
    draw.text(
        (42, 904),
        f"[OK] ALL 4 CEREMONY OUTFITS + 135C STEAM HYGIENE PASSPORTS + FREE ALTERATION FOR RS.{bundle_rent:,} (SAVE RS.{savings_inr:,})",
        fill=(255, 255, 255),
        font=f_sub,
    )
    return canvas, tuple(labels_out), indiv_total, bundle_rent, savings_inr


def analyze_skin_undertone_and_match(
    person_img: Image.Image,
    *,
    gender: str = "Bride",
    ceremony_time: str = "Night (Sangeet / Muhurtham / Reception)",
) -> dict[str, Any]:
    """Deterministically classify Indian skin undertone from portrait pixels & return top 3 SKUs (`US-304`)."""
    rgb = np.asarray(person_img.convert("RGB").resize((240, 320), Image.Resampling.BILINEAR), dtype=np.float32)
    face_neck_patch = rgb[42:118, 84:156].reshape(-1, 3)
    mean_rgb = face_neck_patch.mean(axis=0)
    r_val, g_val, b_val = float(mean_rgb[0]), float(mean_rgb[1]), float(mean_rgb[2])
    luma = 0.299 * r_val + 0.587 * g_val + 0.114 * b_val
    warmth = (r_val - b_val) / max(g_val, 1.0)

    if luma >= 175.0:
        undertone_label = "Luminous Warm Ivory (Chandan-Kesar Undertone)"
        undertone_hex = "#E8C39E"
        avoid_note = "Avoid pale washed-out beige without zari contrast; anchor with ruby, emerald, or antique gold."
    elif warmth >= 0.22:
        undertone_label = "Warm Golden-Honey (Kesar-Haldi Undertone)"
        undertone_hex = "#D49B6A"
        avoid_note = "Avoid icy silver-grey; 22K antique zari, sindoori crimson, and royal ivory amplify golden warmth."
    else:
        undertone_label = "Rich Olive-Bronze (Kundan-Teak Undertone)"
        undertone_hex = "#B87D52"
        avoid_note = "Avoid muted muddy browns; jewel tones (peacock, ruby, emerald) and ivory-gold create striking radiance."

    is_groom = gender.strip().lower() == "groom"
    is_day = "day" in ceremony_time.lower() or "haldi" in ceremony_time.lower()

    if is_groom:
        if is_day:
            skus = (
                ("SV-101", "Royal Ivory Zardosi Sherwani Set", "/static/catalog/SV-101.jpg", 4499, 98.4, "Ivory silk & 22K gold zardosi reflect 5500K daylight cleanly against warm Indian skin."),
                ("SV-109", "Champagne Gold Silk Achkan & Dhoti", "/static/catalog/SV-109.jpg", 3999, 96.8, "Warm champagne weave harmonizes with Kesar/Olive undertones for outdoor Haldi & Pheras."),
                ("SV-105", "Emerald Silk Zardosi Sherwani", "/static/catalog/SV-105.jpg", 4299, 95.2, "Deep emerald jewel tone provides high-contrast royal definition in garden sunlight."),
            )
        else:
            skus = (
                ("SV-104", "Midnight Maroon Velvet Bandhgala", "/static/catalog/SV-104.jpg", 3899, 98.7, "Rich maroon velvet absorbs stage glare and makes warm skin glow under 2700K lights."),
                ("SV-101", "Royal Ivory Zardosi Sherwani Set", "/static/catalog/SV-101.jpg", 4499, 97.5, "22K gold zardosi catches Mandap firelight with regal contrast."),
                ("SV-113", "Classic Black Velvet Reception Tuxedo", "/static/catalog/SV-113.jpg", 4199, 95.9, "Satin lapel framing sharpens jawline and skin luminance for Sangeet/Reception."),
            )
    else:
        if is_day:
            skus = (
                ("SV-106", "Pastel Rose Organza Sangeet Lehenga", "/static/catalog/SV-106.jpg", 4299, 98.2, "Warm rose-gold zari prevents pastel washout under natural sunlight."),
                ("SV-107", "Mustard & Emerald Bandhani Anarkali", "/static/catalog/SV-107.jpg", 2499, 97.1, "Haldi saffron-mustard and emerald complement Golden-Honey undertones."),
                ("SV-110", "Royal Kanjeevaram Crimson & Gold Saree", "/static/catalog/SV-110.jpg", 3499, 96.4, "Pure temple-gold korvai border radiates under daylight."),
            )
        else:
            skus = (
                ("SV-102", "Crimson Bridal Banarasi Lehenga", "/static/catalog/SV-102.jpg", 5999, 99.1, "Sindoori crimson + 22K antique zari is the #1 high-luminance match for warm Indian undertones."),
                ("SV-110", "Royal Kanjeevaram Crimson & Gold Saree", "/static/catalog/SV-110.jpg", 3499, 97.9, "22K gold zari weave amplifies skin warmth under 2700K Mandap firelight."),
                ("SV-103", "Ruby Velvet Zardosi Bridal Lehenga", "/static/catalog/SV-103.jpg", 6499, 96.6, "Deep ruby velvet creates plush jewel-toned contrast for evening ceremonies."),
            )

    guidance = (
        f"Detected {undertone_label} • Optimized for {ceremony_time}: "
        f"Prioritize 22K antique gold zari and high-chroma jewel or warm ivory hues."
    )
    return {
        "undertone_label": undertone_label,
        "undertone_hex": undertone_hex,
        "styling_guidance": guidance,
        "avoid_palette_note": avoid_note,
        "recommended_skus": skus,
    }
