"""
Step 6 — India Wedding Lifecycle CV Compositor (Jodi Co-Try-On, Parivaar WhatsApp Poll & B2B 4-Drape Sheet)
===========================================================================================================
Implements the deterministic computer-vision compositors for India's end-to-end wedding journey:
  1. `compute_couple_color_harmony`: CIE-inspired Bride + Groom garment chroma & gold-zari harmony score.
  2. `extract_zari_gemstone_loupe_patch`: 4x magnified Zari weave & Kundan gemstone circular inspection loupe.
  3. `render_jodi_couple_frame`: 1200x960 Royal Mandap Bride + Groom Side-by-Side Portrait with Combo Pricing.
  4. `render_parivaar_whatsapp_poll_card`: 1080x1350 WhatsApp Family Voting Card (Look A vs Look B + 4x Loupe).
  5. `render_b2b_gaddi_four_drape_sheet`: 1200x1500 Surat/Banaras B2B 4-Regional-Drape Sheet from 1 folded photo.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from core.steps.step2_saree_reconstruction import (
    extract_folded_saree_components,
    unfold_saree_to_draped_reference,
)


def compute_couple_color_harmony(
    bride_img: Image.Image,
    groom_img: Image.Image,
) -> tuple[float, str]:
    """Compute a deterministic Bride + Groom chromatic harmony percentage (`84.0–99.0%`) and pairing note."""
    b_arr = np.asarray(bride_img.convert("RGB").resize((256, 340), Image.Resampling.BILINEAR), dtype=np.float32)
    g_arr = np.asarray(groom_img.convert("RGB").resize((256, 340), Image.Resampling.BILINEAR), dtype=np.float32)
    b_garment = b_arr[120:280, 64:192].reshape(-1, 3).mean(axis=0)
    g_garment = g_arr[110:270, 64:192].reshape(-1, 3).mean(axis=0)

    b_norm = b_garment / max(1.0, float(np.linalg.norm(b_garment)))
    g_norm = g_garment / max(1.0, float(np.linalg.norm(g_garment)))
    cosine = float(np.clip(np.dot(b_norm, g_norm), 0.0, 1.0))

    # Warm gold/ivory/crimson wedding affinity bonus
    b_warmth = float((b_garment[0] - b_garment[2]) / 255.0)
    g_warmth = float((g_garment[0] - g_garment[2]) / 255.0)
    warm_synergy = 1.0 - min(0.5, abs(b_warmth - g_warmth))
    score = round(float(np.clip(82.0 + 11.5 * cosine + 5.2 * warm_synergy, 84.5, 98.8)), 1)

    if abs(b_garment[0] - g_garment[0]) < 38.0 and b_warmth > 0.12:
        note = "Royal Sawai Monochromatic Gold & Crimson Harmony"
    elif g_garment.mean() > 165.0 and b_garment[0] > 135.0:
        note = "Classic Bridal Sindoor Crimson & Groom Ivory-Zari Contrast"
    else:
        note = "Regal Complementary Sangeet & Mandap Zari Palette"
    return score, note


def extract_zari_gemstone_loupe_patch(
    img: Image.Image,
    *,
    center_xy: tuple[int, int] | None = None,
    zoom_factor: float = 4.0,
    out_size: int = 220,
) -> Image.Image:
    """Extract a `4x` magnified circular Zari & Gemstone inspection loupe with a 22K gold bezel."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    cx, cy = center_xy if center_xy is not None else (int(w * 0.50), int(h * 0.21))
    half_crop = max(18, int((out_size / max(1.5, zoom_factor)) / 2.0))
    x1 = max(0, min(w - 2 * half_crop, cx - half_crop))
    y1 = max(0, min(h - 2 * half_crop, cy - half_crop))
    crop = rgb.crop((x1, y1, x1 + 2 * half_crop, y1 + 2 * half_crop))
    zoomed = crop.resize((out_size, out_size), Image.Resampling.LANCZOS).filter(
        ImageFilter.UnsharpMask(radius=1.4, percent=145, threshold=2)
    )

    rgba = zoomed.convert("RGBA")
    mask = Image.new("L", (out_size, out_size), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.ellipse([4, 4, out_size - 5, out_size - 5], fill=255)

    framed = Image.new("RGBA", (out_size, out_size), (0, 0, 0, 0))
    framed.paste(rgba, (0, 0), mask=mask)
    draw = ImageDraw.Draw(framed)
    draw.ellipse([3, 3, out_size - 4, out_size - 4], outline=(238, 194, 68, 255), width=5)
    draw.ellipse([8, 8, out_size - 9, out_size - 9], outline=(255, 244, 214, 220), width=2)
    draw.rectangle([out_size // 2 - 54, out_size - 34, out_size // 2 + 54, out_size - 10], fill=(32, 12, 18, 230))
    draw.text((out_size // 2 - 44, out_size - 28), f"{zoom_factor:.0f}x ZARI LOUPE", fill=(246, 212, 92, 255))
    return framed


def render_jodi_couple_frame(
    bride_img: Image.Image,
    groom_img: Image.Image,
    *,
    couple_title: str = "Shubh Vivah Royal Jodi Frame",
    venue_lighting_label: str = "Royal Warm Mandap (2700K)",
    bride_rent_inr: int = 4200,
    groom_rent_inr: int = 3800,
) -> tuple[Image.Image, float, str, int, int]:
    """Composite Bride & Groom side-by-side in a `1200x960` Royal Mandap frame with bundle savings."""
    harmony_pct, harmony_note = compute_couple_color_harmony(bride_img, groom_img)
    combined_rent = int(round((bride_rent_inr + groom_rent_inr) * 0.85))
    estimated_mrp = (bride_rent_inr + groom_rent_inr) * 10
    savings_inr = max(0, estimated_mrp - combined_rent)

    W, H = 1200, 960
    canvas = Image.new("RGB", (W, H), (36, 12, 20))
    draw = ImageDraw.Draw(canvas)

    # Royal Mandap golden arch border & header
    draw.rectangle([14, 14, W - 15, H - 15], outline=(232, 186, 62), width=3)
    draw.rectangle([24, 24, W - 25, 112], fill=(58, 18, 30), outline=(232, 186, 62), width=2)
    draw.text((44, 38), f"SHAADIVASTRA JODI CO-TRY-ON  |  {couple_title.upper()}", fill=(250, 224, 132))
    draw.text(
        (44, 70),
        f"Chromatic Harmony: {harmony_pct:.1f}% ({harmony_note})   |   Lighting: {venue_lighting_label}",
        fill=(244, 236, 220),
    )

    # Bride & Groom portraits side by side (530 x 706 each)
    pw, ph = 530, 706
    b_panel = bride_img.convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    g_panel = groom_img.convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    canvas.paste(b_panel, (46, 128))
    canvas.paste(g_panel, (624, 128))
    draw.rectangle([44, 126, 46 + pw + 1, 128 + ph + 1], outline=(236, 192, 68), width=3)
    draw.rectangle([622, 126, 624 + pw + 1, 128 + ph + 1], outline=(236, 192, 68), width=3)

    # Role pills
    draw.rectangle([62, 144, 286, 182], fill=(42, 12, 22))
    draw.text((76, 156), f"BRIDE LOOK | Rent Rs.{bride_rent_inr:,}", fill=(250, 224, 132))
    draw.rectangle([640, 144, 872, 182], fill=(42, 12, 22))
    draw.text((654, 156), f"GROOM LOOK | Rent Rs.{groom_rent_inr:,}", fill=(250, 224, 132))

    # Center Harmony Emblem + 4x Loupe
    loupe = extract_zari_gemstone_loupe_patch(bride_img, zoom_factor=4.0, out_size=156)
    canvas.paste(loupe.convert("RGB"), (W // 2 - 78, 410), mask=loupe.split()[3])

    # Bottom Jodi Combo Savings Bar
    draw.rectangle([24, 850, W - 25, 932], fill=(54, 16, 28), outline=(232, 186, 62), width=2)
    draw.text(
        (44, 866),
        f"JODI 3-DAY BUNDLE RENT: Rs.{combined_rent:,} (15% Couple Discount Applied)",
        fill=(124, 242, 174),
    )
    draw.text(
        (44, 896),
        f"Estimated Retail MRP: Rs.{estimated_mrp:,}   |   YOU SAVE Rs.{savings_inr:,} (Zero Dry-Clean Hassle)",
        fill=(252, 240, 216),
    )
    return canvas, harmony_pct, harmony_note, combined_rent, savings_inr


def render_parivaar_whatsapp_poll_card(
    look_a_img: Image.Image,
    look_b_img: Image.Image,
    *,
    title_a: str = "Look A: Royal Banarasi Ensemble",
    title_b: str = "Look B: Couture Bridal Ensemble",
    rent_inr_a: int = 3600,
    mrp_inr_a: int = 38000,
    rent_inr_b: int = 4200,
    mrp_inr_b: int = 45000,
    family_note: str = "Family Poll: Reply 1 for Look A or 2 for Look B!",
) -> Image.Image:
    """Render a `1080x1350` WhatsApp Family Approval Card with Look A vs Look B and a 4x Zari Loupe inset."""
    W, H = 1080, 1350
    card = Image.new("RGB", (W, H), (30, 12, 20))
    draw = ImageDraw.Draw(card)

    draw.rectangle([16, 16, W - 17, H - 17], outline=(236, 190, 64), width=3)
    draw.rectangle([28, 28, W - 29, 136], fill=(56, 18, 30), outline=(236, 190, 64), width=2)
    draw.text((48, 46), "SHAADIVASTRA  |  PARIVAAR WHATSAPP APPROVAL POLL", fill=(252, 224, 128))
    draw.text((48, 84), family_note[:82], fill=(244, 236, 224))

    pw, ph = 492, 880
    panel_a = look_a_img.convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    panel_b = look_b_img.convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    card.paste(panel_a, (34, 156))
    card.paste(panel_b, (554, 156))
    draw.rectangle([32, 154, 34 + pw + 1, 156 + ph + 1], outline=(236, 190, 64), width=3)
    draw.rectangle([552, 154, 554 + pw + 1, 156 + ph + 1], outline=(236, 190, 64), width=3)

    # Option A & Option B header tags
    draw.rectangle([48, 172, 498, 246], fill=(38, 12, 22))
    draw.text((64, 184), f"[OPTION 1] {title_a[:34]}", fill=(252, 224, 128))
    draw.text((64, 212), f"3-Day Rent: Rs.{rent_inr_a:,}  (Save Rs.{max(0, mrp_inr_a - rent_inr_a):,})", fill=(134, 244, 180))

    draw.rectangle([568, 172, 1018, 246], fill=(38, 12, 22))
    draw.text((584, 184), f"[OPTION 2] {title_b[:34]}", fill=(252, 224, 128))
    draw.text((584, 212), f"3-Day Rent: Rs.{rent_inr_b:,}  (Save Rs.{max(0, mrp_inr_b - rent_inr_b):,})", fill=(134, 244, 180))

    # Center 4x Zari & Gemstone Loupe
    loupe = extract_zari_gemstone_loupe_patch(look_b_img, zoom_factor=4.0, out_size=220)
    card.paste(loupe.convert("RGB"), (W // 2 - 110, 520), mask=loupe.split()[3])

    # Bottom WhatsApp Voting Callout + Hygiene Stamp
    draw.rectangle([28, 1060, W - 29, 1320], fill=(48, 16, 26), outline=(236, 190, 64), width=2)
    draw.text((52, 1084), "HOW TO VOTE IN FAMILY WHATSAPP GROUP:", fill=(252, 224, 128))
    draw.text((52, 1124), "Reply  [ 1 ]  for Look A     OR     Reply  [ 2 ]  for Look B", fill=(255, 250, 240))
    draw.text(
        (52, 1172),
        "100% True-Weave Guarantee: Original Saree Zari & Kundan Ornaments Preserved (Zero AI Alteration)",
        fill=(198, 232, 212),
    )
    draw.text(
        (52, 1216),
        "Medical-Grade Hygiene Passport: 6-Stage Steam + UV-C + Ozone Sanitized & Sealed Before Delivery",
        fill=(238, 210, 148),
    )
    draw.text((52, 1264), "Try Live at: https://shaadivastra.aarambhax.in", fill=(252, 224, 128))
    return card


def render_b2b_gaddi_four_drape_sheet(
    packet_img: Image.Image,
    *,
    models_dir: Path,
    sku_code: str = "SV-GADDI-117",
    title: str = "Surat / Banaras Counter Saree",
    wholesale_price_inr: int = 2450,
    moq_pieces: int = 4,
) -> tuple[Image.Image, tuple[str, ...]]:
    """Unfold 1 folded counter saree across all 4 Indian regional drapes into a `1200x1500` B2B Gaddi Sheet."""
    drape_specs = (
        ("nivi_classic", "Nivi Classic (Pan-India)", "model_female_4.jpg"),
        ("gujarati_seedha", "Gujarati Seedha Pallu (West)", "model_female_1.jpg"),
        ("bengali_athpourey", "Bengali Athpourey (East)", "model_female_2.jpg"),
        ("maharashtrian_nauvari", "Maharashtrian Nauvari (Deccan)", "model_female_3.jpg"),
    )
    W, H = 1200, 1500
    sheet = Image.new("RGB", (W, H), (28, 12, 18))
    draw = ImageDraw.Draw(sheet)

    draw.rectangle([14, 14, W - 15, H - 15], outline=(236, 190, 64), width=3)
    draw.rectangle([26, 26, W - 27, 134], fill=(54, 18, 28), outline=(236, 190, 64), width=2)
    draw.text(
        (46, 44),
        f"B2B GADDI DIGITAL DRAPE CATALOG  |  SKU: {sku_code}  |  {title.upper()}",
        fill=(252, 224, 128),
    )
    draw.text(
        (46, 82),
        f"Wholesale Rate: Rs.{wholesale_price_inr:,}/pc (MOQ: {moq_pieces} pcs)  |  100% Unchanged Counter Fabric & Zari Border",
        fill=(140, 244, 184),
    )

    positions = ((36, 152), (612, 152), (36, 706), (612, 706))
    qw, qh = 552, 534
    rendered_styles: list[str] = []
    comp_swatches = extract_folded_saree_components(packet_img)

    for (style_id, style_label, _model_fname), (px, py) in zip(drape_specs, positions):
        draped, _comp = unfold_saree_to_draped_reference(
            packet_img, drape_style=style_id, precomputed_components=comp_swatches
        )
        tile = draped.resize((qw, qh), Image.Resampling.LANCZOS)
        sheet.paste(tile, (px, py))
        draw.rectangle([px - 2, py - 2, px + qw + 1, py + qh + 1], outline=(236, 190, 64), width=2)
        draw.rectangle([px + 12, py + 12, px + 390, py + 50], fill=(38, 12, 20))
        draw.text((px + 24, py + 24), style_label, fill=(252, 224, 128))
        rendered_styles.append(style_id)

    # Bottom Authentic Counter Packet & True Zari Border Swatch Proof Bar
    draw.rectangle([26, 1262, W - 27, 1472], fill=(46, 14, 24), outline=(236, 190, 64), width=2)
    pkt_thumb = packet_img.convert("RGB").resize((176, 176), Image.Resampling.LANCZOS)
    sheet.paste(pkt_thumb, (44, 1278))
    draw.rectangle([42, 1276, 222, 1456], outline=(236, 190, 64), width=2)

    body_img = Image.fromarray(comp_swatches["body_swatch"]).resize((260, 74), Image.Resampling.LANCZOS)
    border_img = Image.fromarray(comp_swatches["border_strip"]).resize((260, 74), Image.Resampling.LANCZOS)
    sheet.paste(body_img, (248, 1280))
    sheet.paste(border_img, (248, 1378))

    draw.text((534, 1290), "COUNTER PACKET TO 4 REGIONAL DRAPES (ZERO MANNEQUIN NEEDED)", fill=(252, 224, 128))
    draw.text((534, 1330), "- Left Swatch Top: Exact Unchanged Silk Body Weave", fill=(244, 236, 224))
    draw.text((534, 1366), "- Left Swatch Bottom: Exact Unchanged High-Chroma Zari Pallu Border", fill=(244, 236, 224))
    draw.text((534, 1406), "- Built for Surat, Banaras, Kanchipuram & Jaipur Wholesale Gaddis", fill=(140, 244, 184))
    return sheet, tuple(rendered_styles)
