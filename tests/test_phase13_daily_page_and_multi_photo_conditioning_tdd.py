"""Phase 13 TDD Suite: Dedicated `/daily` vs `/studio` Pages & 4-Zone Multi-Photo AI Conditioning (`US-307`)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

import api_server
from core.catalog import ALL_CATALOG_OUTFITS, get_outfit_by_id
from core.pipeline_orchestrator import build_multi_photo_vton_conditioning
from core.steps.step2_saree_reconstruction import (
    classify_fabric_physics_from_pixels,
    compose_multi_photo_reference_sheet,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_given_daily_vs_wedding_catalog_when_inspected_then_separate_studio_pages_and_reference_zones_assigned() -> None:
    """Verify every daily_wear SKU routes to /daily, wedding_couture routes to /studio, and 4 AI zones exist."""
    # Given: all 28 catalog outfits
    assert len(ALL_CATALOG_OUTFITS) == 28

    # When / Then: checking studio_page and ai_reference_zones on every SKU
    daily_pages = set()
    wedding_pages = set()
    for sku in ALL_CATALOG_OUTFITS:
        zones = sku.get("ai_reference_zones", [])
        assert isinstance(zones, list) and len(zones) == 4
        if sku["shopping_segment"] == "daily_wear":
            assert sku["studio_page"] == "/daily"
            daily_pages.add(sku["id"])
        else:
            assert sku["studio_page"] == "/studio"
            wedding_pages.add(sku["id"])

    assert {"SV-115", "SV-116", "SV-125", "SV-126", "SV-127", "SV-128"}.issubset(daily_pages)
    assert {"SV-101", "SV-102", "SV-110"}.issubset(wedding_pages)


def test_given_get_daily_route_and_studio_route_when_requested_then_serves_dedicated_clutter_free_pages() -> None:
    """Verify GET /daily and GET /daily-studio serve dedicated Daily & Tailor Studio distinct from /studio."""
    # Given: FastAPI TestClient
    client = TestClient(api_server.app)

    # When: requesting /daily, /daily-studio, and /studio
    res_daily = client.get("/daily")
    res_daily_alias = client.get("/daily-studio")
    res_wedding = client.get("/studio")

    # Then: /daily serves the 365-Day Daily Wear & Custom Darzi Tailoring Studio
    assert res_daily.status_code == 200
    assert res_daily_alias.status_code == 200
    assert res_wedding.status_code == 200
    daily_html = res_daily.text
    wedding_html = res_wedding.text
    assert "Custom Darzi Tailoring Studio" in daily_html
    assert "multiPhotoRefBtn" in daily_html
    assert "multiPhotoRefBtn" in wedding_html
    assert 'href="/daily"' in wedding_html
    assert 'href="/studio"' in daily_html


def test_given_single_photo_vs_multi_photo_catalog_and_scan_when_conditioned_then_extracts_4_zones_and_physics() -> None:
    """Verify 1-photo vs 4-photo multi-zone conditioning sheet, fabric physics, and POST /api/v1/lifecycle/multi-photo-reference."""
    # Given: 1 catalog image vs 4 multi-angle garment images
    img1 = Image.open(PROJECT_ROOT / "static/catalog/SV-125.jpg").convert("RGB")
    img2 = Image.open(PROJECT_ROOT / "static/catalog/SV-126.jpg").convert("RGB")
    img3 = Image.open(PROJECT_ROOT / "static/catalog/SV-127.jpg").convert("RGB")
    img4 = Image.open(PROJECT_ROOT / "static/catalog/SV-128.jpg").convert("RGB")

    # When: composing 4-zone conditioning sheet from 1 photo vs 4 photos
    sheet_1, meta_1 = compose_multi_photo_reference_sheet([img1], design_id="SV-125", scan_mode="catalog_multi_zone")
    sheet_4, meta_4 = compose_multi_photo_reference_sheet(
        [img1, img2, img3, img4], design_id="SV-125", scan_mode="multi_angle_scan"
    )
    physics = classify_fabric_physics_from_pixels(img1, get_outfit_by_id("SV-125"))

    # Then: 1360x920 RGB sheet is generated and 4-photo scan increases texture lock confidence over 1-photo
    assert sheet_1.size == (1360, 920)
    assert sheet_4.size == (1360, 920)
    assert meta_1["num_input_photos"] == 1
    assert meta_4["num_input_photos"] == 4
    assert len(meta_4["zones_extracted"]) == 4
    assert meta_4["texture_lock_confidence_pct"] > meta_1["texture_lock_confidence_pct"]
    assert physics["dominant_hex"].startswith("#")
    assert "Matte Drape" in physics["drape_physics_label"]

    # And When: calling POST /api/v1/lifecycle/multi-photo-reference
    client = TestClient(api_server.app)
    api_res = client.post(
        "/api/v1/lifecycle/multi-photo-reference",
        json={
            "design_id": "SV-126",
            "image_urls": ["/static/catalog/SV-126.jpg", "/static/catalog/SV-125.jpg"],
            "scan_mode": "multi_angle_scan",
        },
    )
    assert api_res.status_code == 200
    body = api_res.json()
    assert body["status"] == "success"
    assert body["num_input_photos"] == 2
    assert len(body["zones_extracted"]) == 4
    assert body["output_url"].startswith("/outputs/multi_photo_ref_")


def test_given_virtual_tryon_pipeline_when_called_then_injects_zero_silo_multi_photo_conditioning() -> None:
    """Verify build_multi_photo_vton_conditioning enriches VTON prompt and /api/v1/virtual-tryon returns conditioning metadata."""
    # Given: a model image + 2 garment views
    model_img = Image.open(PROJECT_ROOT / "static/models/model_mature_female_1.jpg").convert("RGB")
    g1 = Image.open(PROJECT_ROOT / "static/catalog/SV-126.jpg").convert("RGB")
    g2 = Image.open(PROJECT_ROOT / "static/catalog/SV-125.jpg").convert("RGB")

    # When: building zero-silo VTON conditioning
    enriched_prompt, meta = build_multi_photo_vton_conditioning(
        [model_img, g1, g2], preset_design_id="SV-126", base_prompt="Base VTON prompt."
    )

    # Then: prompt contains 4-ZONE MULTI-PHOTO GARMENT CONDITIONING and physics metadata
    assert "4-ZONE MULTI-PHOTO GARMENT CONDITIONING" in enriched_prompt
    assert meta["num_input_photos"] == 2
    assert len(meta["zones_extracted"]) == 4
    assert meta["texture_lock_confidence_pct"] > 85.0


def test_given_all_static_html_and_js_files_when_audited_then_zero_broken_images_zero_console_and_exact_api_contracts() -> None:
    """Verify zero console.* calls, zero case-mismatched /static/ image paths, exact DTO field names, and base64 multi-photo upload."""
    import base64
    import io
    import re

    # Given: all static HTML and JS files
    static_dir = PROJECT_ROOT / "static"
    for p in sorted(static_dir.glob("*.*")):
        if p.suffix not in {".html", ".js"}:
            continue
        txt = p.read_text(encoding="utf-8")
        # 1. Zero console.* calls
        assert re.findall(r"console\.[a-zA-Z]+", txt) == [], f"Forbidden console call in {p.name}"
        # 2. Every /static/models/* and /static/catalog/* exists on disk with exact case match (Linux safe)
        img_refs = set(re.findall(r"/static/(?:models|catalog)/[A-Za-z0-9_.\-]+", txt))
        for ref in img_refs:
            disk_path = PROJECT_ROOT / ref.lstrip("/")
            assert disk_path.exists(), f"Missing image {ref} in {p.name}"
            assert disk_path.resolve().name == Path(ref).name, f"Case mismatch {ref} in {p.name}"

    # 3. Verify daily_studio.html uses exact backend DTO keys and canonical swatch keys
    daily_txt = (static_dir / "daily_studio.html").read_text(encoding="utf-8")
    assert "swatch_color:" in daily_txt
    assert "garment_zone:" in daily_txt
    assert "purchase_mode:" in daily_txt
    assert "image_urls: photosToSend" in daily_txt
    assert 'data-swatch="royal_navy"' in daily_txt
    assert 'data-swatch="emerald_olive"' in daily_txt
    assert 'data-swatch="mustard_haldi"' in daily_txt
    assert 'data-swatch="wine_maroon"' in daily_txt
    assert 'data-swatch="classic_charcoal"' in daily_txt
    assert "base_image_url" in daily_txt
    assert "preset_model_path" in daily_txt
    assert "preset_design_id" in daily_txt

    # 4. Verify base64 data:image/jpeg upload into POST /api/v1/lifecycle/multi-photo-reference works end-to-end
    img = Image.open(PROJECT_ROOT / "static/catalog/SV-125.jpg").convert("RGB").resize((240, 320))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82)
    b64_url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    client = TestClient(api_server.app)
    res = client.post(
        "/api/v1/lifecycle/multi-photo-reference",
        json={
            "design_id": "SV-125",
            "image_urls": [b64_url, "/static/catalog/SV-125.jpg"],
            "scan_mode": "multi_photo_product_scan",
        },
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["status"] == "success"
    assert payload["num_input_photos"] == 2
    assert payload["output_url"].startswith("/outputs/multi_photo_ref_")

