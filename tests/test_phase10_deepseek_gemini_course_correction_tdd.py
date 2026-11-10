"""Phase 10 TDD Suite: DeepSeek + Gemini Pro Course-Correction & Edge-Case Immunity."""

from __future__ import annotations

from fastapi.testclient import TestClient
import numpy as np
from PIL import Image, ImageDraw

from api_server import app
from core.modules.accessory.accessory_service import AccessoryDomainService
from core.pipeline_orchestrator import compute_tryon_cache_key
from core.steps.step2_saree_reconstruction.accessory_compositor import (
    detect_anatomical_landmarks_from_image,
)
from core.steps.step2_saree_reconstruction.nextgen_gap_compositor import (
    render_shaadi_trunk_storyboard,
)
from core.steps.step4_identity_lock.face_compositor import _detect_tight_head_oval
import shaadi_guardrail_agent as sga


def _make_skin_portrait_with_features(
    width: int = 480,
    height: int = 640,
    bg_rgb: tuple[int, int, int] = (250, 250, 250),
    garment_rgb: tuple[int, int, int] = (246, 244, 238),
    crown_rgb: tuple[int, int, int] = (25, 20, 18),
    face_box: tuple[int, int, int, int] = (180, 75, 300, 215),
) -> Image.Image:
    """Build a deterministic synthetic portrait with eyes, brows, nose, and lips."""
    img = Image.new("RGB", (width, height), bg_rgb)
    draw = ImageDraw.Draw(img)
    fx0, fy0, fx1, fy1 = face_box
    fw = fx1 - fx0
    fh = fy1 - fy0
    draw.ellipse([fx0 - 12, max(4, fy0 - int(fw * 0.45)), fx1 + 12, fy0 + int(fh * 0.35)], fill=crown_rgb)
    draw.ellipse([fx0, fy0, fx1, fy1], fill=(198, 146, 114))
    nx0 = fx0 + int(fw * 0.30)
    nx1 = fx1 - int(fw * 0.30)
    draw.rectangle([nx0, fy1 - 6, nx1, fy1 + int(fh * 0.35)], fill=(192, 140, 108))
    eye_y = fy0 + int(fh * 0.38)
    draw.rectangle([fx0 + int(fw * 0.18), eye_y - 6, fx0 + int(fw * 0.40), eye_y - 3], fill=(30, 22, 18))
    draw.rectangle([fx0 + int(fw * 0.60), eye_y - 6, fx0 + int(fw * 0.82), eye_y - 3], fill=(30, 22, 18))
    draw.ellipse([fx0 + int(fw * 0.22), eye_y, fx0 + int(fw * 0.38), eye_y + 8], fill=(24, 18, 16))
    draw.ellipse([fx0 + int(fw * 0.62), eye_y, fx0 + int(fw * 0.78), eye_y + 8], fill=(24, 18, 16))
    lip_y = fy0 + int(fh * 0.76)
    draw.rectangle([fx0 + int(fw * 0.32), lip_y, fx0 + int(fw * 0.68), lip_y + 7], fill=(155, 62, 68))
    draw.rectangle([int(width * 0.22), fy1 + int(fh * 0.28), int(width * 0.78), int(height * 0.94)], fill=garment_rgb)
    return img


def test_given_ivory_sherwani_on_white_studio_backdrop_when_validating_photo_then_passes_guardrail() -> None:
    """Edge Case 1: Groom in white/ivory sherwani on white studio cyclorama is NOT falsely rejected as a document."""
    # Given
    img = _make_skin_portrait_with_features(
        width=480,
        height=640,
        bg_rgb=(252, 252, 252),
        garment_rgb=(248, 246, 240),
    )
    # When
    res = sga.validate_customer_photo(img)
    # Then
    assert res["valid"] is True, f"Expected ivory sherwani on white studio wall to pass, got: {res}"


def test_given_distant_full_body_and_whatsapp_low_res_portraits_when_validating_then_passes_guardrail() -> None:
    """Edge Case 2: Distant 15ft full-body vertical shot and 144x192 WhatsApp-compressed portrait pass guardrail."""
    # Given
    distant_img = _make_skin_portrait_with_features(
        width=420,
        height=760,
        bg_rgb=(228, 220, 208),
        garment_rgb=(150, 24, 45),
        face_box=(184, 52, 236, 118),
    )
    whatsapp_small = _make_skin_portrait_with_features(
        width=144,
        height=192,
        bg_rgb=(235, 228, 215),
        garment_rgb=(165, 32, 52),
        face_box=(44, 24, 100, 92),
    )
    # When
    res_distant = sga.validate_customer_photo(distant_img)
    res_small = sga.validate_customer_photo(whatsapp_small)
    # Then
    assert res_distant["valid"] is True, f"Distant full-body portrait rejected: {res_distant}"
    assert res_small["valid"] is True, f"WhatsApp 144x192 portrait rejected: {res_small}"


def test_given_bride_with_crimson_dupatta_over_head_when_checking_upper_face_then_detected_as_human() -> None:
    """Edge Case 3: Bride with bright crimson/gold head-dupatta (no dark hair exposed) is still detected as human."""
    # Given
    img = _make_skin_portrait_with_features(
        width=480,
        height=640,
        bg_rgb=(236, 228, 214),
        garment_rgb=(175, 22, 42),
        crown_rgb=(210, 38, 52),
    )
    # When
    is_human = sga.has_human_face_in_upper_zone(img)
    # Then
    assert is_human is True


def test_given_bridal_high_bun_or_safa_when_detecting_head_oval_then_preserves_full_crown() -> None:
    """Edge Case 4: High bridal bun / gajra / safa extending 0.70*fw above forehead is preserved, not sliced at 0.36*fw."""
    # Given
    img = _make_skin_portrait_with_features(
        width=480,
        height=640,
        bg_rgb=(240, 236, 228),
        garment_rgb=(160, 28, 48),
        crown_rgb=(32, 22, 20),
        face_box=(195, 140, 285, 250),
    )
    draw = ImageDraw.Draw(img)
    draw.ellipse([190, 72, 290, 145], fill=(35, 22, 20))
    # When
    head_top_y, head_bot_y, _lx, _rx = _detect_tight_head_oval(img)
    # Then
    assert head_top_y <= 82, f"Expected high bridal bun crown (y=72) to be preserved, got head_top_y={head_top_y}"
    assert head_bot_y >= 240


def test_given_off_center_selfie_with_dark_maroon_bindi_when_detecting_landmarks_then_tracks_face_and_eyes() -> None:
    """Edge Case 5: Off-center portrait (cx=200) + dark maroon forehead bindi does not corrupt cx or eye_y."""
    # Given
    img = _make_skin_portrait_with_features(
        width=768,
        height=1024,
        bg_rgb=(238, 232, 222),
        garment_rgb=(140, 24, 48),
        face_box=(140, 110, 260, 260),
    )
    draw = ImageDraw.Draw(img)
    draw.ellipse([194, 132, 206, 144], fill=(32, 6, 10))
    # When
    lm = detect_anatomical_landmarks_from_image(img)
    # Then
    assert 170 <= lm.cx <= 230, f"Expected off-center cx near 200, got {lm.cx}"
    assert lm.eye_y >= 156, f"Expected eye_y on bilateral eyes (>=156), not pulled to forehead bindi (138): {lm.eye_y}"


def test_given_guardrail_lru_cache_and_tryon_cache_key_and_catalog_resolver_when_stressed_then_behaves_deterministically() -> None:
    """Edge Case 6: Bounded LRU cache evicts beyond 512, seed=0 != seed=None, and resolve_model_id uses catalog."""
    # Given
    sga._GUARDRAIL_CACHE.clear()
    p_img = Image.new("RGB", (64, 64), (120, 80, 60))
    g_img = Image.new("RGB", (64, 64), (180, 20, 40))
    # When
    for i in range(600):
        sga._cache_put(f"synthetic_key_{i}", {"valid": True, "idx": i})
    key_none = compute_tryon_cache_key(p_img, g_img, "one-pieces", "Keep Original", "Nivi", seed=None)
    key_zero = compute_tryon_cache_key(p_img, g_img, "one-pieces", "Keep Original", "Nivi", seed=0)
    # Then
    assert len(sga._GUARDRAIL_CACHE) <= sga._MAX_GUARDRAIL_CACHE_SIZE
    assert sga._cache_get("synthetic_key_0") is None
    assert sga._cache_get("synthetic_key_599") is not None
    assert key_none != key_zero
    assert AccessoryDomainService.resolve_model_id(explicit_model_id="", preset_model_path="/static/catalog/SV-101.jpg") == "custom_groom"
    assert AccessoryDomainService.resolve_model_id(explicit_model_id="", preset_model_path="/static/catalog/SV-102.jpg") == "custom_user"
    assert AccessoryDomainService.resolve_model_id(explicit_model_id="", preset_model_path="/static/catalog/SV-121.jpg") == "custom_kid"


def test_given_plus_size_groom_chest_measurement_when_generating_masterji_slip_then_uses_exact_size_chart() -> None:
    """Edge Case 7: Masterji Fitting Slip uses explicit standard_size / custom_chest_in instead of height-only guessing."""
    # Given
    client = TestClient(app)
    # When
    res_custom = client.post(
        "/api/v1/lifecycle/masterji-fitting-slip",
        json={
            "base_image_url": "/static/catalog/SV-101.jpg",
            "gender": "Groom",
            "height_cm": 168,
            "heel_inches": 0.5,
            "custom_chest_in": 44.0,
        },
    )
    res_auto = client.post(
        "/api/v1/lifecycle/masterji-fitting-slip",
        json={
            "base_image_url": "/static/catalog/SV-102.jpg",
            "gender": "Bride",
            "height_cm": 165,
            "heel_inches": 3.0,
            "standard_size": "Auto",
        },
    )
    # Then
    assert res_custom.status_code == 200
    body = res_custom.json()
    assert body["recommended_size"] == "44 Plus Royal"
    assert body["chest_bust_in"] == 44.0
    assert body["measurement_source"] == "USER_ENTERED_OR_SIZE_CHART"
    assert res_auto.status_code == 200
    assert res_auto.json()["measurement_source"] == "ESTIMATED_SIZE_GUIDE_VERIFY_AT_TRIAL"


def test_given_4_ceremony_trunk_when_rendering_default_storyboard_then_preserves_photorealistic_portraits_without_head_graft() -> None:
    """Edge Case 8: 4-Ceremony Shaadi Trunk defaults to pure photorealistic studio cards without 2D bobblehead grafting."""
    # Given
    haldi = _make_skin_portrait_with_features(bg_rgb=(245, 238, 225), garment_rgb=(235, 175, 25))
    mehendi = _make_skin_portrait_with_features(bg_rgb=(245, 238, 225), garment_rgb=(25, 145, 85))
    sangeet = _make_skin_portrait_with_features(bg_rgb=(245, 238, 225), garment_rgb=(85, 35, 165))
    wedding = _make_skin_portrait_with_features(bg_rgb=(245, 238, 225), garment_rgb=(175, 20, 45))
    # When
    board_img, labels, indiv_total, bundle_rent, savings_inr = render_shaadi_trunk_storyboard(
        haldi, mehendi, sangeet, wedding, role="Bride"
    )
    # Then
    assert board_img.size == (1440, 960)
    assert len(labels) == 4
    assert bundle_rent == indiv_total - savings_inr
