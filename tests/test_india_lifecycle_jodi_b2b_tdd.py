"""
TDD Test Suite — India Wedding Lifecycle, Solah-Shringar, Jodi Co-Try-On, Parivaar Poll & B2B 4-Drape Engine
=============================================================================================================
Covers US-101 through US-106 from `docs/specs/india_lifecycle_jodi_b2b_bridal_hld_lld_llp.md`:
  1. US-101: Deep 3D-BRDF Indian Bridal Solah-Shringar (`Nath` + Sahara chain, `Matha Patti`, `Kamarbandh`).
  2. US-102: Jodi Couple Co-Try-On Frame (`POST /api/v1/lifecycle/jodi-frame`) + Chromatic Harmony (`84–99%`).
  3. US-103: Parivaar WhatsApp Approval Poll Card (`POST /api/v1/lifecycle/parivaar-poll-card`) + `4x` Zari Loupe.
  4. US-104: B2B Wholesale Gaddi 4-Drape Sheet (`POST /api/v1/lifecycle/b2b-gaddi-sheet`) from 1 folded packet.
  5. US-105: 7-Day (`±3 day`) Rental Date-Collision Lock (`409 Conflict`) + Digital Hygiene Passport.
  6. US-106: Studio UI Solah-Shringar pills, Lifecycle buttons, and layered look persistence.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from core.modules.accessory.accessory_model import EnsembleLayerRequestDto, VenueLightingMode
from core.modules.accessory.accessory_repository import AccessoryRepository
from core.modules.accessory.accessory_service import AccessoryDomainService
from core.modules.lifecycle.lifecycle_repository import LifecycleRepository
from core.steps.step2_saree_reconstruction.accessory_compositor import (
    composite_kamarbandh_on_model,
    composite_matha_patti_on_model,
    composite_nath_on_model,
)
from core.steps.step2_saree_reconstruction.deep_brdf_renderer import (
    render_deep_brdf_kamarbandh_rgba,
    render_deep_brdf_matha_patti_rgba,
    render_deep_brdf_nath_rgba,
)
from core.steps.step2_saree_reconstruction.lifecycle_compositor import (
    compute_couple_color_harmony,
    extract_zari_gemstone_loupe_patch,
)
from core.utils.core_utils import AppBaseError


def test_given_solah_shringar_presets_when_rendering_3d_brdf_nath_mathapatti_kamarbandh_then_places_accurately() -> None:
    """US-101: Deep 3D-BRDF Bridal Nath, Matha Patti & Kamarbandh render non-flat normals and place on anatomy."""
    # Given
    root = Path(__file__).resolve().parents[1]
    bride_img = Image.open(root / "static/models/model_female_4.jpg").convert("RGB")
    repo = AccessoryRepository()
    lm = repo.get_model_landmarks("f4")

    # When: 1. Test low-level Deep 3D-BRDF RGBA patches
    nath_rgba = render_deep_brdf_nath_rgba(
        64, 48, hoop_cx=48.0, hoop_cy=24.0, hoop_r=9.0, ear_target=(6.0, 18.0),
        gold_rgb=(238, 192, 64), gem_rgb=(196, 18, 48), pearl_rgb=(252, 246, 232),
    )
    patti_rgba = render_deep_brdf_matha_patti_rgba(
        76, 28, gold_rgb=(240, 196, 68), gem_rgb=(16, 134, 78), pearl_rgb=(254, 248, 235)
    )
    kb_rgba = render_deep_brdf_kamarbandh_rgba(
        142, 34, gold_rgb=(236, 188, 56), gem_rgb=(188, 20, 44), pearl_rgb=(250, 244, 226)
    )

    # When: 2. Composite onto Priya (f4)
    nath_img = composite_nath_on_model(bride_img, lm, preset=repo.get_accessory_preset_by_id("acc_bridal_kundan_nath"))
    patti_img = composite_matha_patti_on_model(bride_img, lm, preset=repo.get_accessory_preset_by_id("acc_royal_matha_patti"))
    kb_img = composite_kamarbandh_on_model(bride_img, lm, preset=repo.get_accessory_preset_by_id("acc_zari_kamarbandh"))

    # Then
    assert np.unique(nath_rgba[nath_rgba[:, :, 3] > 80, 0].astype(int)).size >= 14
    assert np.unique(patti_rgba[patti_rgba[:, :, 3] > 80, 0].astype(int)).size >= 14
    assert np.unique(kb_rgba[kb_rgba[:, :, 3] > 80, 0].astype(int)).size >= 16
    assert nath_img.size == (768, 1024)
    assert patti_img.size == (768, 1024)
    assert kb_img.size == (768, 1024)

    # Verify full Solah-Shringar stack via AccessoryDomainService
    svc = AccessoryDomainService()
    res = svc.apply_ensemble_layers(
        EnsembleLayerRequestDto(
            base_image_url="/static/models/model_female_4.jpg",
            model_id="f4",
            preset_accessory_ids=(
                "acc_kundan_bridal_set",
                "acc_bridal_kundan_nath",
                "acc_royal_matha_patti",
                "acc_zari_kamarbandh",
                "acc_crimson_zardozi_potli",
            ),
            venue_lighting=VenueLightingMode.MANDAP_FIRELIGHT,
        )
    )
    assert res.status == "success"
    assert len(res.applied_layers) == 6


def test_given_bride_and_groom_looks_when_creating_jodi_couple_frame_then_returns_harmony_and_bundle_savings() -> None:
    """US-102: POST /api/v1/lifecycle/jodi-frame renders a 1200x960 Royal Mandap Couple Portrait with Harmony Score."""
    # Given
    from api_server import app

    client = TestClient(app)
    root = Path(__file__).resolve().parents[1]
    b_img = Image.open(root / "static/models/model_female_4.jpg").convert("RGB")
    g_img = Image.open(root / "static/models/model_male_1.jpg").convert("RGB")

    # When
    score, note = compute_couple_color_harmony(b_img, g_img)
    resp = client.post(
        "/api/v1/lifecycle/jodi-frame",
        json={
            "bride_image_url": "/static/models/model_female_4.jpg",
            "groom_image_url": "/static/models/model_male_1.jpg",
            "couple_title": "Ananya & Kabir Royal Vivah Jodi",
            "bride_rent_inr": 5000,
            "groom_rent_inr": 4000,
        },
    )

    # Then
    assert 84.0 <= score <= 99.0
    assert len(note) > 10
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    assert body["output_url"].startswith("/outputs/jodi_couple_")
    assert body["combined_rent_inr"] == 7650
    assert body["bundle_savings_inr"] > 70000
    out_img = Image.open(root / body["output_url"].lstrip("/"))
    assert out_img.size == (1200, 960)


def test_given_two_looks_when_creating_parivaar_poll_card_then_embeds_4x_zari_loupe_and_whatsapp_url() -> None:
    """US-103: POST /api/v1/lifecycle/parivaar-poll-card renders a 1080x1350 card with 4x Zari Loupe & wa.me link."""
    # Given
    from api_server import app

    client = TestClient(app)
    root = Path(__file__).resolve().parents[1]
    bride_img = Image.open(root / "static/models/model_female_4.jpg").convert("RGB")

    # When
    loupe_rgba = extract_zari_gemstone_loupe_patch(bride_img, zoom_factor=4.0, out_size=220)
    resp = client.post(
        "/api/v1/lifecycle/parivaar-poll-card",
        json={
            "look_a_image_url": "/static/models/model_female_1.jpg",
            "look_b_image_url": "/static/models/model_female_4.jpg",
            "title_a": "Look A: Banarasi Silk Saree",
            "title_b": "Look B: Crimson Bridal Lehenga",
            "rent_inr_a": 3500,
            "mrp_inr_a": 42000,
            "rent_inr_b": 4999,
            "mrp_inr_b": 68000,
        },
    )

    # Then
    assert loupe_rgba.size == (220, 220)
    assert resp.status_code == 200
    data = resp.json()
    assert data["output_url"].startswith("/outputs/parivaar_poll_")
    assert data["whatsapp_share_url"].startswith("https://wa.me/?text=")
    assert data["loupe_zoom_factor"] == 4.0
    assert data["savings_a_inr"] == 38500
    assert data["savings_b_inr"] == 63001
    card_img = Image.open(root / data["output_url"].lstrip("/"))
    assert card_img.size == (1080, 1350)


def test_given_folded_counter_saree_when_creating_b2b_gaddi_sheet_then_renders_all_4_regional_drapes() -> None:
    """US-104: POST /api/v1/lifecycle/b2b-gaddi-sheet unfolds 1 counter packet across 4 Indian regional drapes."""
    # Given
    from api_server import app

    client = TestClient(app)
    root = Path(__file__).resolve().parents[1]

    # When
    resp = client.post(
        "/api/v1/lifecycle/b2b-gaddi-sheet",
        json={
            "packet_image_url": "/static/catalog/folded_saree_packet_real.jpg",
            "sku_code": "SV-SURAT-117",
            "title": "Surat Royal Zari Counter Saree",
            "wholesale_price_inr": 2450,
            "moq_pieces": 4,
        },
    )

    # Then
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    assert body["drapes_rendered"] == [
        "nivi_classic",
        "gujarati_seedha",
        "bengali_athpourey",
        "maharashtrian_nauvari",
    ]
    assert body["unchanged_fabric_verified"] is True
    sheet_img = Image.open(root / body["output_url"].lstrip("/"))
    assert sheet_img.size == (1200, 1500)


def test_given_rental_booking_when_date_collides_within_3_days_then_raises_409_and_issues_hygiene_passport() -> None:
    """US-105: 7-Day (`±3 day`) Rental Date-Collision Lock rejects overlapping dates & attaches Hygiene Passport."""
    # Given
    from api_server import app

    repo = LifecycleRepository()
    existing_ledger = [
        {"booking_id": "BK-9001", "design_id": "SV-102", "size": "M", "event_date": "2026-12-15"},
    ]

    # When / Then: 1. Same SKU + Same Size within 2 days -> raises 409 Conflict
    try:
        repo.assert_no_rental_date_collision(
            design_id="SV-102", size="M", event_date="2026-12-17", existing_bookings=existing_ledger
        )
        raise AssertionError("Expected 409 Conflict for date within ±3-day buffer")
    except AppBaseError as exc:
        assert exc.http_status == 409
        assert exc.code == "CONFLICT"

    # When / Then: 2. Same SKU + Same Size 5 days later -> succeeds cleanly
    repo.assert_no_rental_date_collision(
        design_id="SV-102", size="M", event_date="2026-12-21", existing_bookings=existing_ledger
    )

    # When / Then: 3. POST /api/v1/bookings returns Hygiene Passport & blocks duplicate date (idempotent fixture)
    import api_server
    orig_bookings = api_server._load_json_file(api_server.BOOKINGS_FILE, api_server.DEFAULT_BOOKINGS)
    clean_bookings = [b for b in orig_bookings if b.get("event_date") not in ("2028-11-18", "2028-11-20")]
    api_server._save_json_file(api_server.BOOKINGS_FILE, clean_bookings)
    try:
        client = TestClient(app)
        unique_date = "2028-11-18"
        b1 = client.post(
            "/api/v1/bookings",
            json={"design_id": "SV-104", "size": "L", "event_date": unique_date, "customer_name": "Aarav"},
        )
        assert b1.status_code == 200
        b1_json = b1.json()["booking"]
        assert "hygiene_passport" in b1_json
        assert b1_json["hygiene_passport"]["certificate_id"].startswith("HYG-")

        b2_conflict = client.post(
            "/api/v1/bookings",
            json={"design_id": "SV-104", "size": "L", "event_date": "2028-11-20", "customer_name": "Rohan"},
        )
        assert b2_conflict.status_code == 409
        assert b2_conflict.json()["code"] == "CONFLICT"
    finally:
        api_server._save_json_file(api_server.BOOKINGS_FILE, clean_bookings)


def test_given_studio_ui_when_loading_studio_page_then_renders_solah_shringar_and_lifecycle_controls() -> None:
    """US-106: Studio UI serves Solah-Shringar preset pills, lifecycle controls, and full-URL/data-URI adapter normalization."""
    # Given
    import base64
    import io
    from api_server import app

    client = TestClient(app)

    # When: 1. Load Studio UI
    res = client.get("/studio")

    #When: 2. Call Parivaar Poll with full https:// URL and data:image/png;base64 URI (real browser DOM src edge case)
    tiny_img = Image.new("RGB", (64, 80), (180, 24, 48))
    buf = io.BytesIO()
    tiny_img.save(buf, format="PNG")
    b64_uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    poll_res = client.post(
        "/api/v1/lifecycle/parivaar-poll-card",
        json={
            "look_a_image_url": "https://shaadivastra.aarambhax.in/static/models/model_female_4.jpg?v=123",
            "look_b_image_url": b64_uri,
            "title_a": "Full URL Look A",
            "title_b": "Base64 URI Look B",
        },
    )

    # Then
    assert res.status_code == 200
    assert poll_res.status_code == 200
    html = res.text
    assert "acc_bridal_kundan_nath" in html
    assert "acc_royal_matha_patti" in html
    assert "acc_zari_kamarbandh" in html
    assert "runJodiCoupleFrameFromStudio()" in html
    assert "runParivaarPollFromStudio()" in html
    assert "runB2BGaddiSheetFromStudio()" in html
    assert "runZariShimmerReelFromStudio()" in html
    assert "runBaraatFamilyFrameFromStudio()" in html
    assert "toggleZariMagnifierLoupe(this)" in html
    assert "_isDerivedCompositeUrl(" in html
    assert 'id="mobileStudioAppTabs"' in html
    js_res = client.get("/static/shaadi_common.js", headers={"Accept-Encoding": "gzip"})
    assert js_res.status_code == 200
    assert "max-age=86400" in js_res.headers.get("Cache-Control", "")
    assert 'id="drawer"' in js_res.text and "speculationrules" in js_res.text


def test_given_fitted_look_when_creating_zari_shimmer_reel_then_returns_animated_gif_and_storyboard() -> None:
    """US-201: 3s Zari-Shimmer & Pallu-Sway Reel generates a multi-frame GIF + 1200x960 4-Phase Storyboard."""
    from api_server import app

    client = TestClient(app)
    res = client.post(
        "/api/v1/lifecycle/zari-shimmer-reel",
        json={"base_image_url": "/static/models/model_female_4.jpg", "num_frames": 8, "duration_ms": 120},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["reel_gif_url"].startswith("/outputs/zari_reel_")
    assert body["storyboard_url"].startswith("/outputs/zari_storyboard_")
    assert body["num_frames"] == 8
    assert body["peak_sparkle_gain_pct"] >= 18.0
    assert body["identity_locked"] is True

    root_dir = Path(__file__).resolve().parents[1]
    gif_path = root_dir / body["reel_gif_url"].lstrip("/")
    board_path = root_dir / body["storyboard_url"].lstrip("/")
    assert gif_path.exists() and gif_path.stat().st_size > 20_000
    assert Image.open(board_path).size == (1200, 960)


def test_given_four_family_looks_when_creating_baraat_family_frame_then_returns_harmony_and_group_savings() -> None:
    """US-202: 4-Person Parivaar/Baraat Coordinator Frame renders 1400x980 portrait with 20% group bundle discount."""
    from api_server import app

    client = TestClient(app)
    res = client.post(
        "/api/v1/lifecycle/baraat-family-frame",
        json={
            "bride_image_url": "/static/models/model_female_4.jpg",
            "groom_image_url": "/static/models/model_male_1.jpg",
            "family_woman_image_url": "/static/models/model_female_1.jpg",
            "kid_image_url": "/static/models/model_kid_girl_1.jpg",
            "rents_inr": [5000, 4000, 3500, 2500],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["output_url"].startswith("/outputs/baraat_family_")
    assert 86.0 <= body["harmony_score_pct"] <= 99.5
    assert body["combined_rent_inr"] == 12000  # 20% off Rs.15,000
    assert body["family_savings_inr"] == 138000
    assert Image.open(Path(__file__).resolve().parents[1] / body["output_url"].lstrip("/")).size == (1400, 980)
