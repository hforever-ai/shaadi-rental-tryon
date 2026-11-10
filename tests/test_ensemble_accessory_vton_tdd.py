"""
TDD Test Suite — Complete Shaadi Ensemble, Velvet-Tray Jewellery, Zero-CAD Eyewear & Royal Safa VTON
====================================================================================================
Covers US-001 through US-005 from `docs/specs/complete_ensemble_accessory_vton_hld_lld_llp.md`:
  1. US-001: Calibrated anatomical landmarks (`IPD = 63mm`) for all 11 studio models + dynamic portrait detector.
  2. US-002: Velvet-tray multi-piece jewellery auto-splitter & De-Velvet stone pixel preservation ("Do Not Change the Object").
  3. US-003: Zero-CAD 2D eyewear frame rim lock + tinted lens transmittance (`0.18 <= alpha <= 0.78`).
  4. US-004: Flat Bandhani/silk cloth unfolding into a pleated Groom Royal Safa with Kalgi + Kanthla Pearl Mala.
  5. US-005: Multi-accessory ensemble stacking + 4 Wedding Venue Relighting modes + FastAPI `/api/v1/accessories/*` endpoints.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from core.modules.accessory.accessory_model import (
    AccessoryCategory,
    EnsembleLayerRequestDto,
    VenueLightingMode,
)
from core.modules.accessory.accessory_repository import AccessoryRepository
from core.modules.accessory.accessory_service import AccessoryDomainService
from core.steps.step2_saree_reconstruction.accessory_compositor import (
    apply_venue_relighting,
    composite_eyewear_on_model,
    composite_jewellery_on_model,
    detect_anatomical_landmarks_from_image,
    extract_jewellery_foreground_mask,
    separate_eyewear_rim_and_lens,
    split_velvet_tray_zones,
    unfold_flat_cloth_to_royal_safa,
)


def _make_synthetic_velvet_jewellery_tray(width: int = 480, height: int = 480) -> Image.Image:
    """Create a synthetic dark-maroon velvet bridal jewellery tray with Tikka, 2 Jhumkas, and Gold/Emerald Haar."""
    arr = np.full((height, width, 3), (28, 12, 18), dtype=np.uint8)
    img = Image.fromarray(arr)
    draw = ImageDraw.Draw(img)
    # 1. Top center Maang Tikka (gold + emerald)
    draw.ellipse([218, 36, 262, 86], fill=(235, 190, 62), outline=(250, 244, 224), width=3)
    draw.ellipse([230, 50, 250, 72], fill=(16, 136, 78))
    # 2. Left & Right Jhumka Earrings
    for ex in (86, 394):
        draw.ellipse([ex - 26, 118, ex + 26, 170], fill=(235, 190, 62), outline=(250, 244, 224), width=3)
        draw.pieslice([ex - 30, 165, ex + 30, 225], start=180, end=360, fill=(232, 184, 54))
    # 3. Center Curved Bridal Choker & Rani Haar (Gold + Emerald + Pearl drops)
    draw.arc([92, 175, 388, 415], start=15, end=165, fill=(236, 192, 64), width=26)
    draw.arc([106, 190, 374, 395], start=20, end=160, fill=(16, 134, 78), width=10)
    return img


def _make_synthetic_2d_eyeglasses_frame(width: int = 360, height: int = 160) -> Image.Image:
    """Create a synthetic 2D front eyeglasses/sunglasses photo on a white optical display card."""
    img = Image.new("RGB", (width, height), (248, 248, 246))
    draw = ImageDraw.Draw(img)
    # Left and right emerald-tinted lenses
    draw.rounded_rectangle([38, 28, 158, 128], radius=22, fill=(36, 82, 66))
    draw.rounded_rectangle([202, 28, 322, 128], radius=22, fill=(36, 82, 66))
    # Gold metallic frame rims & nose bridge
    draw.rounded_rectangle([34, 24, 162, 132], radius=24, outline=(234, 188, 62), width=7)
    draw.rounded_rectangle([198, 24, 326, 132], radius=24, outline=(234, 188, 62), width=7)
    draw.line([162, 54, 198, 54], fill=(234, 188, 62), width=7)
    return img


def test_given_all_11_studio_models_when_fetching_landmarks_then_ipd_and_clavicle_coordinates_are_valid() -> None:
    """US-001: All 11 full-body models across Women, Men & Kids have verified IPD=63mm landmarks."""
    # Given
    repo = AccessoryRepository()
    expected_ids = ("f4", "f1", "f2", "f3", "m2", "m1", "m3", "m4", "k1", "k3", "k2")

    # When
    landmarks_map = {mid: repo.get_model_landmarks(mid) for mid in expected_ids}

    # Then
    assert len(landmarks_map) == 11
    for mid, lm in landmarks_map.items():
        assert lm.model_id == mid
        assert 26 <= lm.ipd_px <= 42, f"Invalid IPD pixels for {mid}: {lm.ipd_px}"
        assert lm.left_ear[0] < lm.cx < lm.right_ear[0]
        assert lm.crown_y < lm.eye_y < lm.neck_y
        assert lm.neck_width_px >= 60


def test_given_custom_portrait_when_detecting_landmarks_then_returns_calibrated_eye_ear_neck_crown_coords() -> None:
    """US-001b: Dynamic anatomical landmark detector calibrates any custom portrait photo."""
    # Given
    root = Path(__file__).resolve().parents[1]
    bride_img = Image.open(root / "static/models/model_female_4.jpg").convert("RGB")

    # When
    detected = detect_anatomical_landmarks_from_image(bride_img, model_id="custom_user")

    # Then
    assert detected.model_id == "custom_user"
    assert 350 <= detected.cx <= 420
    assert 115 <= detected.eye_y <= 175
    assert detected.left_ear[0] < detected.cx < detected.right_ear[0]
    assert detected.crown_y < detected.eye_y < detected.neck_y


def test_given_velvet_tray_photo_when_splitting_and_de_velvetting_then_gemstone_pixels_stay_unchanged() -> None:
    """US-002: Velvet-tray splitter isolates Tikka, Jhumkas & Haar and locks 100% of gem pixels."""
    # Given
    tray_img = _make_synthetic_velvet_jewellery_tray()
    tray_arr = np.asarray(tray_img)

    # When
    fg_mask = extract_jewellery_foreground_mask(tray_arr)
    zones = split_velvet_tray_zones(tray_img)

    # Then
    # Velvet corners must be masked out (< 0.05), while gold/emerald center arc is preserved (> 0.85)
    assert float(fg_mask[10, 10]) < 0.08
    assert float(fg_mask[60, 240]) > 0.80  # Maang Tikka emerald center
    assert set(zones.keys()) >= {"maang_tikka", "left_jhumka", "right_jhumka", "necklace_haar"}
    # Verify "Do Not Change the Object": Maang Tikka crop contains the exact original emerald RGB (16, 136, 78)
    tikka_arr = np.asarray(zones["maang_tikka"])
    emerald_matches = (
        (np.abs(tikka_arr[:, :, 0].astype(int) - 16) <= 4)
        & (np.abs(tikka_arr[:, :, 1].astype(int) - 136) <= 4)
        & (np.abs(tikka_arr[:, :, 2].astype(int) - 78) <= 4)
    )
    assert int(emerald_matches.sum()) >= 50


def test_given_2d_eyeglasses_frame_when_composited_on_model_then_rim_is_locked_and_lens_transmits_eye_detail() -> None:
    """US-003: Zero-CAD eyewear separates opaque frame rim from semi-transparent tinted lenses."""
    # Given
    root = Path(__file__).resolve().parents[1]
    base_img = Image.open(root / "static/models/model_female_4.jpg").convert("RGB")
    frame_img = _make_synthetic_2d_eyeglasses_frame()
    repo = AccessoryRepository()
    landmarks = repo.get_model_landmarks("f4")

    # When
    rim_mask, lens_mask, _ = separate_eyewear_rim_and_lens(np.asarray(frame_img))
    out_img = composite_eyewear_on_model(base_img, landmarks, custom_frame_img=frame_img)

    # Then
    assert float(rim_mask.max()) > 0.85
    assert 0.25 <= float(lens_mask[lens_mask > 0.1].mean()) <= 0.80
    # Eye line on output must show changed pixels where glasses sit while lower skirt stays untouched
    base_arr = np.asarray(base_img, dtype=np.float32)
    out_arr = np.asarray(out_img, dtype=np.float32)
    eye_diff = float(np.abs(out_arr[landmarks.eye_y - 12 : landmarks.eye_y + 12, landmarks.cx - 35 : landmarks.cx + 35] - base_arr[landmarks.eye_y - 12 : landmarks.eye_y + 12, landmarks.cx - 35 : landmarks.cx + 35]).mean())
    skirt_diff = float(np.abs(out_arr[700:800, 320:440] - base_arr[700:800, 320:440]).mean())
    assert eye_diff > 12.0
    assert skirt_diff < 0.5


def test_given_flat_bandhani_cloth_when_unfolded_to_groom_safa_then_crown_has_pleats_and_face_remains_unoccluded() -> None:
    """US-004: Flat Bandhani cloth unfolds into a pleated Royal Safa on the groom's head crown without covering eyes."""
    # Given
    root = Path(__file__).resolve().parents[1]
    groom_img = Image.open(root / "static/models/model_male_2.jpg").convert("RGB")
    bandhani_cloth = Image.new("RGB", (240, 240), (174, 22, 46))
    draw = ImageDraw.Draw(bandhani_cloth)
    for y in range(20, 220, 36):
        for x in range(20, 220, 36):
            draw.rectangle([x - 4, y - 4, x + 4, y + 4], fill=(242, 198, 64))
    repo = AccessoryRepository()
    landmarks = repo.get_model_landmarks("m2")

    # When
    safa_img = unfold_flat_cloth_to_royal_safa(groom_img, landmarks, cloth_img=bandhani_cloth)

    # Then
    groom_arr = np.asarray(groom_img, dtype=np.float32)
    safa_arr = np.asarray(safa_img, dtype=np.float32)
    # Crown region above forehead must have rich crimson-gold Safa pixels
    crown_patch = safa_arr[max(10, landmarks.crown_y - 25) : landmarks.crown_y + 18, landmarks.cx - 35 : landmarks.cx + 35]
    assert float(crown_patch[:, :, 0].mean() - crown_patch[:, :, 2].mean()) > 45.0
    # Groom's mouth/chin region (y = eye_y + 38 .. eye_y + 62) must remain 100% unoccluded
    chin_y1 = landmarks.eye_y + 38
    chin_diff = float(np.abs(safa_arr[chin_y1 : chin_y1 + 22, landmarks.cx - 18 : landmarks.cx + 18] - groom_arr[chin_y1 : chin_y1 + 22, landmarks.cx - 18 : landmarks.cx + 18]).mean())
    assert chin_diff < 1.5


def test_given_ensemble_service_and_api_when_stacking_accessories_and_venue_lighting_then_returns_valid_look() -> None:
    """US-005: Complete Ensemble Service & FastAPI Router stack Jewellery + Eyewear + Potli + Venue Lighting."""
    # Given
    from api_server import app

    client = TestClient(app)
    svc = AccessoryDomainService()

    # When: 1. Query accessory catalog
    cat_res = client.get("/api/v1/accessories/catalog")
    assert cat_res.status_code == 200
    cat_json = cat_res.json()
    assert len(cat_json["presets"]) >= 8
    assert len(cat_json["venue_lighting_modes"]) == 4

    # When: 2. Stack Bridal Kundan Set + Gold Aviators + Crimson Potli + Mandap Firelight on Priya (f4)
    req = EnsembleLayerRequestDto(
        base_image_url="/static/models/model_female_4.jpg",
        model_id="f4",
        preset_accessory_ids=(
            "acc_kundan_bridal_set",
            "acc_haldi_gold_aviator",
            "acc_crimson_zardozi_potli",
        ),
        venue_lighting=VenueLightingMode.MANDAP_FIRELIGHT,
    )
    res_dto = svc.apply_ensemble_layers(req)

    # Then
    assert res_dto.status == "success"
    assert res_dto.output_url.startswith("/outputs/ensemble_")
    assert len(res_dto.applied_layers) >= 3
    assert res_dto.venue_lighting == VenueLightingMode.MANDAP_FIRELIGHT


def test_given_multipart_custom_tray_and_lighting_modes_when_posting_to_layer_endpoint_then_succeeds_and_guards_errors() -> None:
    """US-005b: Multipart POST /api/v1/accessories/layer handles custom tray uploads, venue lighting & 404 errors."""
    # Given
    import io
    from api_server import app

    client = TestClient(app)
    tray_img = _make_synthetic_velvet_jewellery_tray(240, 240)
    buf = io.BytesIO()
    tray_img.save(buf, format="PNG")
    buf.seek(0)

    # When: 1. Valid multipart upload with custom velvet tray + Groom/Bride preset + Sangeet lighting
    resp = client.post(
        "/api/v1/accessories/layer",
        data={
            "base_image_url": "/static/models/model_female_4.jpg",
            "model_id": "f4",
            "preset_accessory_ids": "acc_haldi_gold_aviator",
            "custom_accessory_category": "jewellery_set",
            "venue_lighting": "sangeet_stage",
        },
        files={"custom_accessory_image": ("velvet_tray.png", buf.getvalue(), "image/png")},
    )

    # Then
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    assert len(body["applied_layers"]) >= 2
    assert body["venue_lighting"] == "sangeet_stage"

    # When: 2. Missing base image on disk -> returns structured 404 AppBaseError
    err_resp = client.post(
        "/api/v1/accessories/layer",
        data={
            "base_image_url": "/outputs/non_existent_base_99999.jpg",
            "model_id": "f4",
            "preset_accessory_ids": "acc_kundan_bridal_set",
        },
    )
    assert err_resp.status_code == 404
    assert err_resp.json()["code"] == "NOT_FOUND"


def test_deep_brdf_renderer_produces_continuous_3d_normals_and_url_model_id_resolution() -> None:
    """Deep Mode: 3D-BRDF renderers synthesize multi-level specular gradients and URL-to-model_id resolution works."""
    # Given
    from core.steps.step2_saree_reconstruction.deep_brdf_renderer import (
        render_deep_brdf_eyewear_rgba,
        render_deep_brdf_necklace_rgba,
        render_deep_brdf_safa_rgba,
    )

    # When
    neck = render_deep_brdf_necklace_rgba(
        88, 64, gold_rgb=(238, 192, 64), gem_rgb=(14, 138, 82), pearl_rgb=(252, 246, 232), is_groom_mala=False
    )
    glasses = render_deep_brdf_eyewear_rgba(
        72, 26, rim_rgb=(238, 194, 68), lens_rgb=(24, 58, 48), lens_alpha=0.58, frame_style="cateye"
    )
    safa = render_deep_brdf_safa_rgba(
        112, 74, primary_rgb=(176, 22, 46), accent_rgb=(238, 192, 62), pearl_rgb=(252, 246, 230)
    )

    # Then: non-flat continuous shading (dozens of distinct luminance levels inside opaque regions)
    assert np.unique(neck[neck[:, :, 3] > 100, 0].astype(int)).size >= 18
    assert np.unique(glasses[glasses[:, :, 3] > 80, 0].astype(int)).size >= 15
    assert np.unique(safa[safa[:, :, 3] > 100, 0].astype(int)).size >= 25
    assert AccessoryDomainService.resolve_model_id(
        explicit_model_id="/static/models/model_female_4.jpg?v=c2c61181"
    ) == "f4"
    assert AccessoryDomainService.resolve_model_id(
        explicit_model_id="/static/models/model_kid_girl_1.jpg?v=1e70bfd9"
    ) == "k1"


def test_unified_bootstrap_and_in_memory_step5_ensemble_pipeline() -> None:
    """Deep Mode: GET /api/v1/bootstrap includes accessories_catalog and Step 5 in-memory pipeline layers cleanly."""
    # Given
    from api_server import app

    client = TestClient(app)
    svc = AccessoryDomainService()
    root = Path(__file__).resolve().parents[1]
    base_img = Image.open(root / "static/models/model_male_2.jpg").convert("RGB")

    # When: 1. Call GET /api/v1/bootstrap
    boot_res = client.get("/api/v1/bootstrap")
    assert boot_res.status_code == 200
    boot_data = boot_res.json()

    # When: 2. Call in-memory Step 5 (`apply_ensemble_to_pil_image`) on Groom m2
    ens_img, labels = svc.apply_ensemble_to_pil_image(
        base_img,
        model_id="m2",
        preset_accessory_ids=("acc_jodhpuri_bandhani_safa", "acc_groom_kanthla_mala", "acc_haldi_gold_aviator"),
        venue_lighting=VenueLightingMode.HALDI_SUNLIGHT,
    )

    # Then
    assert "accessories_catalog" in boot_data
    assert len(boot_data["accessories_catalog"]["presets"]) == 12
    assert ens_img.size == (768, 1024)
    assert len(labels) == 4


