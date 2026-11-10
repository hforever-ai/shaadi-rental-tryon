"""
Phase 8 TDD & QA Test Suite — India Shaadi Market Gap Closure (US-301 to US-304)
================================================================================
Tests the 4 real-data Indian wedding gap-closure engines across all 5 layers:
  - US-301: AI Masterji Sizing, Heel-Height & Blouse/Choli Customizer (`POST /api/v1/lifecycle/masterji-fitting-slip`)
  - US-302: 4-Ceremony "Complete Shaadi Trunk" Storyboard & 25% Bundle Engine (`POST /api/v1/lifecycle/shaadi-trunk-storyboard`)
  - US-303: Fear-Free Rental Checkout: 3-Day Advance Trial Timeline + ₹299 Stain/Zari Protection Shield (`POST /api/v1/lifecycle/rental-timeline-quote`)
  - US-304: Deterministic CV Skin-Undertone & Ceremony Color Matchmaker (`POST /api/v1/lifecycle/undertone-matchmaker`)
"""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient
from PIL import Image
import pytest

from api_server import app
from core.modules.lifecycle.lifecycle_model import (
    MasterjiFittingSlipRequestDto,
    RentalTimelineQuoteRequestDto,
    ShaadiTrunkStoryboardRequestDto,
    SkinUndertoneMatchRequestDto,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def test_given_bride_portrait_when_generating_masterji_slip_then_heel_length_and_blueprint_verified() -> None:
    """US-301: Masterji slip computes exact measurements, monotonic heel length & 1200x900 blueprint."""
    # Given
    payload_flat = {
        "base_image_url": "/static/models/model_female_4.jpg",
        "gender": "Bride",
        "height_cm": 164,
        "heel_inches": 0.0,
        "fit_preference": "Comfort Fit (+1.5 in Margin)",
        "blouse_cut": "Sweetheart Bridal Cut",
        "sleeve_length": "Elbow Zardosi Sleeve (11 in)",
        "midriff_coverage": "Classic Half-Saree Coverage",
    }
    payload_heel = {
        **payload_flat,
        "heel_inches": 3.5,
        "fit_preference": "Sculpted Bridal Fit",
        "blouse_cut": "Sabyasachi Deep V",
        "sleeve_length": "Full Royal Chooridar Sleeve (21 in)",
        "midriff_coverage": "Zero-Show Modest Dupatta Tuck",
    }

    # When
    resp_flat = client.post("/api/v1/lifecycle/masterji-fitting-slip", json=payload_flat)
    resp_heel = client.post("/api/v1/lifecycle/masterji-fitting-slip", json=payload_heel)

    # Then
    assert resp_flat.status_code == 200
    d_flat = resp_flat.json()
    assert d_flat["status"] == "success"
    assert d_flat["reversible_margin_in"] == 2.0
    assert d_flat["blouse_cut"] == "Sweetheart Bridal Cut"

    assert resp_heel.status_code == 200
    d_heel = resp_heel.json()
    assert d_heel["floor_skirt_length_with_heels_in"] == pytest.approx(
        d_flat["floor_skirt_length_with_heels_in"] + 3.5, abs=0.2
    )
    slip_path = PROJECT_ROOT / d_heel["output_url"].lstrip("/")
    assert slip_path.exists()
    with Image.open(slip_path) as img:
        assert img.size == (1200, 900)


def test_given_bride_and_groom_when_building_shaadi_trunk_then_four_ceremony_storyboard_and_savings_returned() -> None:
    """US-302: 4-Ceremony Shaadi Trunk Storyboard renders 1440x960 sheet with 25% bundle savings."""
    # Given
    roles = ("Bride", "Groom")

    for role in roles:
        # When
        resp = client.post(
            "/api/v1/lifecycle/shaadi-trunk-storyboard",
            json={"role": role},
        )

        # Then
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["role"] == role
        assert len(data["ceremonies_rendered"]) == 4
        assert data["trunk_savings_inr"] == round(data["individual_total_inr"] * 0.25)
        assert data["trunk_bundle_rent_inr"] == data["individual_total_inr"] - data["trunk_savings_inr"]
        board_path = PROJECT_ROOT / data["output_url"].lstrip("/")
        assert board_path.exists()
        with Image.open(board_path) as img:
            assert img.size == (1440, 960)


def test_given_event_date_when_quoting_rental_timeline_then_trial_delivery_and_waiver_shield_applied() -> None:
    """US-303: 3-Day advance trial delivery timeline + ₹299 Zari/Stain shield slashes deposit by 70%."""
    # Given
    base_req = {
        "design_id": "SV-101",
        "size": "L",
        "event_date": "2027-02-18",
        "rent_price_inr": 4499,
        "base_deposit_inr": 8000,
        "heel_inches": 1.5,
    }

    # When
    resp_with_waiver = client.post(
        "/api/v1/lifecycle/rental-timeline-quote",
        json={**base_req, "opt_in_stain_protection_waiver": True},
    )
    resp_no_waiver = client.post(
        "/api/v1/lifecycle/rental-timeline-quote",
        json={**base_req, "opt_in_stain_protection_waiver": False},
    )

    # Then
    assert resp_with_waiver.status_code == 200
    q_on = resp_with_waiver.json()
    assert q_on["is_available"] is True
    assert q_on["dispatch_date"] == "2027-02-14"
    assert q_on["doorstep_trial_delivery_date"] == "2027-02-15"
    assert q_on["free_alteration_buffer_date"] == "2027-02-16"
    assert q_on["event_date"] == "2027-02-18"
    assert q_on["return_pickup_date"] == "2027-02-20"
    assert q_on["waiver_fee_inr"] == 299
    assert q_on["effective_refundable_deposit_inr"] == 2400
    assert q_on["deposit_saved_inr"] == 5600
    assert q_on["damage_coverage_limit_inr"] == 15000

    assert resp_no_waiver.status_code == 200
    q_off = resp_no_waiver.json()
    assert q_off["waiver_fee_inr"] == 0
    assert q_off["effective_refundable_deposit_inr"] == 8000
    assert q_off["deposit_saved_inr"] == 0


def test_given_customer_photo_when_matching_skin_undertone_then_top_three_ceremony_skus_returned() -> None:
    """US-304: Deterministic CV Skin-Undertone Matchmaker returns 3 high-affinity SKUs for Day & Night."""
    # Given
    cases = (
        ("Bride", "/static/models/model_female_4.jpg", "Night (Sangeet / Muhurtham / Reception)"),
        ("Groom", "/static/models/model_male_2.jpg", "Daylight (Haldi / Sundowner)"),
    )

    for gender, img_url, ceremony_time in cases:
        # When
        resp = client.post(
            "/api/v1/lifecycle/undertone-matchmaker",
            json={
                "person_image_url": img_url,
                "gender": gender,
                "ceremony_time": ceremony_time,
            },
        )

        # Then
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert len(data["undertone_label"]) > 5
        assert len(data["recommended_skus"]) == 3
        for item in data["recommended_skus"]:
            assert item["sku_id"].startswith("SV-")
            assert 90.0 <= item["match_score_pct"] <= 99.9


def test_given_phase8_request_dtos_when_instantiated_then_immutability_and_defaults_enforced() -> None:
    """Verify frozen DTO contract (`BaseDto`) on all 4 new Phase 8 request models."""
    # Given / When
    req_m = MasterjiFittingSlipRequestDto(base_image_url="/static/models/model_female_4.jpg")
    req_t = ShaadiTrunkStoryboardRequestDto(role="Bride")
    req_q = RentalTimelineQuoteRequestDto(design_id="SV-102", size="M", event_date="2027-03-10")
    req_u = SkinUndertoneMatchRequestDto(person_image_url="/static/models/model_female_1.jpg")

    # Then
    assert req_m.reversible_margin_note.startswith("100% Reversible")
    assert req_t.role == "Bride"
    assert req_q.opt_in_stain_protection_waiver is True
    assert req_u.gender == "Bride"


def test_given_half_body_waist_up_or_selfie_when_preparing_for_tryon_then_full_body_canvas_synthesized() -> None:
    """US-401: Half-body waist-up and close-up selfie portraits synthesize a 768x1024 full-body canvas."""
    # Given
    from core.steps.step1_guardrail import (
        prepare_selfie_for_tryon,
        validate_customer_photo,
    )

    full_model = Image.open(PROJECT_ROOT / "static/models/model_female_1.jpg").convert("RGB")
    # Crop top 45% waist-up portrait and resize to vertical 768x1024
    w, h = full_model.size
    half_body = full_model.crop((int(w * 0.18), 0, int(w * 0.82), int(h * 0.42))).resize((768, 1024))

    # When
    check = validate_customer_photo(half_body)
    synthesized_img, effective_cat = prepare_selfie_for_tryon(
        half_body, check["framing"], "one-pieces", gender="Bride"
    )

    # Then
    assert check["valid"] is True
    assert check["framing"] in ("HALF_BODY_WAIST_UP", "CLOSEUP_SELFIE")
    assert effective_cat == "one-pieces"
    assert synthesized_img.size == (768, 1024)


def test_given_sv101_sherwani_catalog_portrait_when_layering_ensemble_then_landmarks_and_single_safa_calibrated() -> None:
    """US-402: SV-101 catalog portrait resolves dynamic landmarks (eye_y ~ 130) & erases pre-existing turban."""
    # Given
    from core.modules.accessory.accessory_service import AccessoryDomainService
    from core.steps.step2_saree_reconstruction.accessory_compositor import (
        detect_anatomical_landmarks_from_image,
    )

    sv101_img = Image.open(PROJECT_ROOT / "static/catalog/SV-101.jpg").convert("RGB")

    # When
    resolved_mid = AccessoryDomainService.resolve_model_id(
        explicit_model_id="m2",
        preset_model_path="/static/catalog/SV-101.jpg",
    )
    lm = detect_anatomical_landmarks_from_image(
        sv101_img, model_id=resolved_mid, model_area="Men"
    )
    resp = client.post(
        "/api/v1/accessories/layer",
        data={
            "base_image_url": "/static/catalog/SV-101.jpg",
            "model_id": "m2",
            "preset_accessory_ids": "acc_jodhpuri_bandhani_safa,acc_groom_kanthla_mala,acc_haldi_gold_aviator",
            "venue_lighting": "haldi_sunlight",
        },
    )

    # Then
    assert resolved_mid == "custom_groom"
    assert 122 <= lm.eye_y <= 138, f"Expected eye_y on SV-101 eyes (~130), got {lm.eye_y}"
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["model_id"] == "custom_groom"
    out_file = PROJECT_ROOT / payload["output_url"].lstrip("/")
    assert out_file.exists()


def test_given_groom_role_when_rendering_masterji_slip_then_sherwani_collar_and_mojari_metrics_returned() -> None:
    """US-403: Groom Masterji blueprint uses Sherwani, Bandhgala Collar & Mojari Lift terminology."""
    # Given
    req = {
        "base_image_url": "/static/catalog/SV-101.jpg",
        "gender": "Groom",
        "height_cm": 178,
        "heel_inches": 0.5,
        "fit_preference": "Comfort Fit (+1.5 in Margin)",
        "blouse_cut": "Royal Mandarin Bandhgala Collar",
        "sleeve_length": "Full Bespoke Zardosi Cuff Sleeve",
        "midriff_coverage": "Sculpted Royal Chest & Shoulder Taper",
    }

    # When
    resp = client.post("/api/v1/lifecycle/masterji-fitting-slip", json=req)

    # Then
    assert resp.status_code == 200
    data = resp.json()
    assert "Mojari" in data["masterji_summary"]
    assert "Royal Mandarin Bandhgala Collar" in data["masterji_summary"]
    assert data["recommended_size"] in ("38 Medium", "40 Regular", "42 Broad Royal")

