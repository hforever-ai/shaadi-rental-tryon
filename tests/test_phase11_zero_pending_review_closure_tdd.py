"""
Phase 11 TDD Suite — 100% Zero-Pending Closure of DeepSeek + Gemini Pro Review Items
====================================================================================
Verifies:
1. Warm Wedding Background Immunity (`not_warm_wall`) across `has_human_face_in_upper_zone`,
   `detect_dynamic_head_bounds`, and `detect_anatomical_landmarks_from_image` + Guardrail `"confidence"` (`0.0–1.0`).
2. Back-View Human Model Protection in `has_human_face_in_upper_zone` (prevents warping a back-view bride as a folded saree).
3. Seam-Free Studio Framing Default (`use_head_graft=False`) in `prepare_selfie_for_tryon` + Body-Type Twin Matching (`_resolve_body_twin_rel_path`).
4. Non-3:4 Aspect-Ratio Landmark Padding, Proportional Wrist Anchor (`wrist_y >= 485`), and 1-to-1 `_PATH_TO_MODEL_ID` bijection.
5. Quality Feedback Telemetry Endpoint (`POST /api/v1/lifecycle/quality-feedback`) & Studio UI `reportTryonQualityIssue` button.
"""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

from shaadi_guardrail_agent import (
    _resolve_body_twin_rel_path,
    has_human_face_in_upper_zone,
    prepare_selfie_for_tryon,
    validate_customer_photo,
    validate_garment_photo,
)
from core.steps.step4_identity_lock.face_compositor import detect_dynamic_head_bounds
from core.steps.step2_saree_reconstruction.accessory_compositor import detect_anatomical_landmarks_from_image
from core.modules.accessory.accessory_service import _PATH_TO_MODEL_ID
from core.modules.lifecycle.nextgen_gap_model import QualityFeedbackRequestDto
from core.modules.lifecycle.nextgen_gap_service import NextGenGapDomainService

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _make_warm_wooden_wall_portrait(w: int = 768, h: int = 1024) -> Image.Image:
    """Create a portrait in front of a warm wooden/terracotta mandap wall whose YCbCr falls in raw skin bounds."""
    img = Image.new("RGB", (w, h), (178, 128, 96))
    draw = ImageDraw.Draw(img)
    draw.ellipse((325, 58, 443, 180), fill=(26, 22, 20))
    draw.ellipse((338, 84, 430, 198), fill=(214, 166, 132))
    draw.ellipse((356, 124, 372, 134), fill=(22, 18, 18))
    draw.ellipse((396, 124, 412, 134), fill=(22, 18, 18))
    draw.rectangle((370, 168, 398, 176), fill=(155, 58, 62))
    draw.polygon([(270, 225), (498, 225), (560, 980), (208, 980)], fill=(138, 24, 34))
    return img


def test_given_warm_wedding_wall_when_detecting_face_and_guardrail_then_wall_suppressed_and_confidence_returned() -> None:
    # Given a portrait standing in front of a warm wooden/terracotta wall AND a solid warm wall with no person
    portrait_on_warm_wall = _make_warm_wooden_wall_portrait()
    empty_warm_wall = Image.new("RGB", (768, 1024), (178, 128, 96))
    f4_img = Image.open(PROJECT_ROOT / "static/models/model_female_4.jpg").convert("RGB")

    # When running face detection, dynamic head bounds, anatomical landmarks, and guardrail validation
    has_face_portrait = has_human_face_in_upper_zone(portrait_on_warm_wall)
    has_face_empty_wall = has_human_face_in_upper_zone(empty_warm_wall)
    top_y, chin_y, left_x, right_x = detect_dynamic_head_bounds(portrait_on_warm_wall)
    landmarks = detect_anatomical_landmarks_from_image(portrait_on_warm_wall)
    valid_res = validate_customer_photo(f4_img)
    invalid_res = validate_customer_photo(empty_warm_wall)
    garment_res = validate_garment_photo(Image.open(PROJECT_ROOT / "static/catalog/SV-102.jpg"))

    # Then the warm wall is rejected when empty, does not stretch head bounds across the room, and confidence is in [0, 1]
    assert has_face_portrait is True
    assert has_face_empty_wall is False
    assert (right_x - left_x) < 260, f"Warm wall bled into head width: left={left_x}, right={right_x}"
    assert 350 <= landmarks.cx <= 418, f"Warm wall skewed landmark cx={landmarks.cx}"
    assert valid_res["valid"] is True and float(valid_res["confidence"]) >= 0.78
    assert invalid_res["valid"] is False and float(invalid_res["confidence"]) <= 0.25
    assert "confidence" in garment_res and 0.0 <= float(garment_res["confidence"]) <= 1.0


def test_given_back_view_bridal_model_when_checking_upper_zone_then_human_model_is_detected() -> None:
    # Given a back-view bridal model showing dark braided hair bun + exposed upper-back/neck skin (no frontal eyes)
    back_view = Image.new("RGB", (768, 1024), (236, 229, 214))
    draw = ImageDraw.Draw(back_view)
    draw.ellipse((330, 62, 438, 182), fill=(24, 20, 18))
    draw.ellipse((312, 175, 456, 310), fill=(198, 148, 114))
    arr = np.array(back_view, dtype=np.int16)
    rng = np.random.default_rng(42)
    arr[175:310, 312:456] = np.clip(arr[175:310, 312:456] + rng.integers(-6, 7, size=(135, 144, 3)), 0, 255)
    back_view = Image.fromarray(arr.astype(np.uint8), mode="RGB")

    # When checking whether Step 2 should treat this image as a human model
    is_human = has_human_face_in_upper_zone(back_view)

    # Then back-view human model returns True so Step 2 never warps the model into a folded saree packet
    assert is_human is True


def test_given_closeup_selfie_when_preparing_for_tryon_then_seam_free_canvas_and_body_twin_selected() -> None:
    # Given a close-up half-body customer selfie cropped from model_female_1
    f1_full = Image.open(PROJECT_ROOT / "static/models/model_female_1.jpg").convert("RGB")
    f4_full = Image.open(PROJECT_ROOT / "static/models/model_female_4.jpg").convert("RGB")
    close_up_selfie = f1_full.crop((170, 0, 598, 430))

    # When preparing the selfie with default seam-free mode (`use_head_graft=False`) and resolving body twins
    prepared, eff_cat = prepare_selfie_for_tryon(close_up_selfie, "CLOSEUP_SELFIE", gender="Bride")
    curvy_female_path = _resolve_body_twin_rel_path("Bride", "Curvy Plus XL")
    broad_male_path = _resolve_body_twin_rel_path("Groom", "Broad 44 Chest")
    petite_female_path = _resolve_body_twin_rel_path("Bride", "Petite Slim")

    # Then `prepared` is 768x1024, does NOT paste onto model_female_4's lower skirt, and body types map to matching twins
    assert prepared.size == (768, 1024)
    assert eff_cat == "one-pieces"
    diff_vs_f4_skirt = np.abs(
        np.asarray(prepared, dtype=np.float32)[650:900, 250:520]
        - np.asarray(f4_full, dtype=np.float32)[650:900, 250:520]
    ).mean()
    assert diff_vs_f4_skirt > 12.0, "Default prepare_selfie_for_tryon must not paste head onto model_female_4 skirt"
    assert curvy_female_path == "static/models/model_female_3.jpg"
    assert broad_male_path == "static/models/model_male_3.jpg"
    assert petite_female_path == "static/models/model_female_1.jpg"


def test_given_square_upload_when_detecting_landmarks_then_aspect_preserved_and_wrist_at_hip_level() -> None:
    # Given a square 1000x1000 portrait upload (non-3:4 aspect ratio)
    f4_full = Image.open(PROJECT_ROOT / "static/models/model_female_4.jpg").convert("RGB")
    square_1000 = Image.new("RGB", (1000, 1000), (232, 222, 200))
    square_1000.paste(f4_full.crop((0, 0, 768, 768)), (116, 116))

    # When detecting anatomical landmarks and inspecting `_PATH_TO_MODEL_ID`
    lm = detect_anatomical_landmarks_from_image(square_1000)

    # Then wrist_anchor is at natural hip/wrist level (>= 485px) and `_PATH_TO_MODEL_ID` has a strict 11-entry bijection
    assert lm.wrist_anchor[1] >= 485, f"Wrist anchor Y={lm.wrist_anchor[1]} is too high (floating on chest)"
    assert 420 <= lm.wrist_anchor[0] <= 680
    assert len(_PATH_TO_MODEL_ID) == 11
    assert len(set(_PATH_TO_MODEL_ID.values())) == 11


def test_given_quality_issue_payload_when_recording_feedback_then_ticket_logged_and_ui_button_wired() -> None:
    # Given a customer quality report payload and the Studio HTML file
    svc = NextGenGapDomainService()
    req = QualityFeedbackRequestDto(
        image_url="/outputs/tryon_test.jpg",
        design_id="SV-101",
        model_id="m1",
        issue_type="fit_or_drape",
        notes="Collar alignment check",
    )
    studio_html = (PROJECT_ROOT / "static/shaadi_studio.html").read_text(encoding="utf-8")

    # When recording the quality feedback via `NextGenGapDomainService`
    resp = svc.record_quality_feedback(req)

    # Then a deterministic `QF-...` ticket is returned and the Studio UI wires `reportTryonQualityIssue()`
    assert resp.status == "success"
    assert resp.recorded is True
    assert resp.ticket_id.startswith("QF-")
    assert "reportTryonIssueBtn" in studio_html
    assert "reportTryonQualityIssue()" in studio_html
    assert "/api/v1/lifecycle/quality-feedback" in studio_html
