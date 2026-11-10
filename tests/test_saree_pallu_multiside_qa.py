"""QA & CV TDD Suite for Scanned Saree, Pallu, Zari Border & Multi-Side Object Preservation.

Verifies the core motto: "Do Not Change the Object" (`100%` Pallu & Border fidelity):
1. Left/Right vertical border scans preserve `pallu_panel` (never overwrite with `border_strip`).
2. Auto-detects whether the ornate Pallu flap is on the Left or Right half of a scanned saree.
3. Zero `52%` body color bleed into contrast Pallu (`shaded_pallu` preserves true Pallu hue/chroma).
4. Zero upside-down motif flipping (`np.flipud` forbidden on directional saree/pallu motifs).
5. Multi-side / multi-photo saree scan (`[body_img, pallu_img, border_img]`) maps each side 1:1.
6. Multi-image cache key (`compute_tryon_cache_key`) hashes all uploaded garment sides.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def _make_synthetic_contrast_saree(
    *,
    pallu_on_left: bool = False,
    vertical_border_side: str | None = None,
) -> Image.Image:
    """Create a synthetic folded saree with Royal Blue body, Emerald Green Pallu, and Gold Border."""
    img = np.zeros((600, 800, 3), dtype=np.uint8)
    # Default Royal Blue body (R=25, G=55, B=210)
    img[:, :] = [25, 55, 210]

    if vertical_border_side == "right":
        # Vertical Gold Zari border on right edge (x=660..800) with high-frequency stripes
        for x in range(660, 800):
            img[:, x] = [245, 200, 35] if (x % 6 < 3) else [180, 120, 15]
        # Top half: Royal Blue body; Bottom half: High-ornamentation Emerald Green Pallu (R=20, G=195, B=65)
        for y in range(320, 580):
            for x in range(30, 640):
                img[y, x] = [20, 210, 65] if ((x + y) % 8 < 4) else [10, 130, 40]
    else:
        # Bottom Gold Zari border (y=490..600)
        for y in range(490, 600):
            img[y, :] = [245, 200, 35] if (y % 6 < 3) else [180, 120, 15]
        # Place ornate Emerald Green Pallu either on Left half or Right half
        x_start, x_end = (40, 380) if pallu_on_left else (420, 760)
        for y in range(40, 470):
            for x in range(x_start, x_end):
                img[y, x] = [20, 210, 65] if ((x * 3 + y * 5) % 10 < 5) else [10, 135, 45]

    return Image.fromarray(img)


def test_given_vertical_or_left_pallu_saree_scan_when_extracting_zones_then_pallu_and_body_never_swapped_or_dropped():
    """Verify `extract_folded_saree_components` detects Pallu on left/right or vertical orientation."""
    # Given
    from core.steps.step2_saree_reconstruction.zone_splitter import extract_folded_saree_components

    left_pallu_saree = _make_synthetic_contrast_saree(pallu_on_left=True)
    vert_border_saree = _make_synthetic_contrast_saree(vertical_border_side="right")

    # When
    comp_left = extract_folded_saree_components(left_pallu_saree)
    comp_vert = extract_folded_saree_components(vert_border_saree)

    # Then
    # 1. When Pallu (Green, G > B) is on the left half and Body (Blue, B > G) is on the right half:
    body_med_left = np.median(comp_left["body_swatch"].reshape(-1, 3), axis=0)
    pallu_med_left = np.median(comp_left["pallu_panel"].reshape(-1, 3), axis=0)
    assert body_med_left[2] > body_med_left[1], f"Body swatch grabbed green pallu instead of blue body: {body_med_left}"
    assert pallu_med_left[1] > pallu_med_left[2], f"Pallu panel missed green left-side pallu: {pallu_med_left}"

    # 2. When Border is on the right edge, Pallu (Green) must NOT be overwritten by Gold border_strip!
    pallu_med_vert = np.median(comp_vert["pallu_panel"].reshape(-1, 3), axis=0)
    assert pallu_med_vert[1] > pallu_med_vert[0], f"Vertical border scan dropped green pallu: {pallu_med_vert}"


def test_given_contrast_pallu_saree_when_unfolding_to_draped_reference_then_shoulder_aanchal_preserves_pallu_object_without_body_bleed():
    """Verify `unfold_saree_to_draped_reference` does not wash out contrast Pallu with 52% body color."""
    # Given
    from core.steps.step2_saree_reconstruction.nivi_drape_warper import unfold_saree_to_draped_reference

    contrast_saree = _make_synthetic_contrast_saree(pallu_on_left=False)

    # When
    draped_pil, meta = unfold_saree_to_draped_reference(contrast_saree, drape_style="Nivi Classic Drape")
    draped_arr = np.array(draped_pil)

    # Then
    # Shoulder Aanchal center region (y=270..330, x=350..380) must be strongly Green (G > B * 1.5 and G > R * 1.5),
    # while lower pleats (y=650..720, x=340..420) must be strongly Blue (B > G * 1.25).
    aanchal_patch = draped_arr[270:330, 350:380, :].reshape(-1, 3).mean(axis=0)
    pleats_patch = draped_arr[650:720, 340:420, :].reshape(-1, 3).mean(axis=0)
    assert meta.get("pallu_mapped") is True
    assert aanchal_patch[1] > aanchal_patch[2] * 1.5 and aanchal_patch[1] > aanchal_patch[0] * 1.5, (
        f"Contrast green pallu was washed out by blue body on shoulder Aanchal: {aanchal_patch}"
    )
    assert pleats_patch[2] > pleats_patch[1] * 1.25, (
        f"Lower pleats did not preserve royal blue body: {pleats_patch}"
    )


def test_given_multi_side_saree_photos_when_running_step2_and_cache_key_then_body_pallu_and_border_sides_preserved():
    """Verify multi-side upload (`[person, body_img, pallu_img, border_img]`) uses exact Pallu & Border photos."""
    # Given
    from core.pipeline_orchestrator import compute_tryon_cache_key, run_step2_if_folded_saree

    person_img = Image.open("static/models/model_female_4.jpg").convert("RGB")
    body_side = Image.new("RGB", (512, 512), (25, 50, 215))    # Royal Blue Body side
    pallu_side_a = Image.new("RGB", (512, 512), (20, 205, 60))  # Emerald Green Pallu side
    pallu_side_b = Image.new("RGB", (512, 512), (220, 30, 140)) # Magenta Pink Pallu side
    border_side = Image.new("RGB", (512, 160), (245, 200, 30))  # Gold Zari Border side

    # When
    key_a = compute_tryon_cache_key(
        person_img,
        body_side,
        garment_photo_type="folded-saree",
        extra_garment_images=[pallu_side_a, border_side],
    )
    key_b = compute_tryon_cache_key(
        person_img,
        body_side,
        garment_photo_type="folded-saree",
        extra_garment_images=[pallu_side_b, border_side],
    )
    out_imgs_a, _, _, meta_a = run_step2_if_folded_saree(
        [person_img, body_side, pallu_side_a, border_side],
        garment_photo_type="folded-saree",
    )

    # Then
    assert key_a != key_b, "Cache key ignored 2nd garment photo (Pallu side)!"
    assert meta_a is not None and meta_a.get("multi_side_count") == 3
    draped_arr = np.array(out_imgs_a[1])
    aanchal_rgb = draped_arr[270:330, 350:380, :].reshape(-1, 3).mean(axis=0)
    assert aanchal_rgb[1] > aanchal_rgb[0] * 1.5, f"Multi-side Pallu photo was not mapped to shoulder Aanchal: {aanchal_rgb}"


def test_given_directional_motif_swatch_when_tiling_saree_body_then_motifs_never_flipped_upside_down():
    """Verify `_create_seamless_tile` never calls `np.flipud` (which turns peacocks/paisleys upside-down)."""
    # Given
    nivi_src = Path("core/steps/step2_saree_reconstruction/nivi_drape_warper.py").read_text(encoding="utf-8")
    studio_html = Path("static/shaadi_studio.html").read_text(encoding="utf-8")

    # When / Then
    assert "np.flipud" not in nivi_src, "nivi_drape_warper.py must not flip saree motifs upside-down with np.flipud"
    assert "multiple" in studio_html, "shaadi_studio.html must support multi-side photo selection"

    # Also verify Gujarati Seedha Pallu never spills gold border outside the right hip onto grey background
    from core.steps.step2_saree_reconstruction.nivi_drape_warper import unfold_saree_to_draped_reference

    sv117 = Image.open("static/catalog/SV-117.jpg").convert("RGB")
    guj_pil, _ = unfold_saree_to_draped_reference(sv117, drape_style="Gujarati Seedha Pallu")
    guj_arr = np.array(guj_pil)
    bg_hip_px = guj_arr[620, 505].astype(np.float32)
    assert float(np.std(bg_hip_px)) < 15.0, f"Gujarati Seedha Pallu spilled gold onto studio background at (620, 505): {bg_hip_px}"
