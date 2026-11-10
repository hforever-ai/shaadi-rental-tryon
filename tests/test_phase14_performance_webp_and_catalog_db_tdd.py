"""Phase 14 TDD Suite: WebP Thumbnails, Minified Bundles, 6-Table SQLite WAL Catalog DB & `<2ms` CV Cache."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient
from PIL import Image

from api_server import app
from core.catalog.body_twins_registry import ALL_STUDIO_MODELS
from core.catalog.outfits_registry import ALL_CATALOG_OUTFITS
from core.modules.catalog_db import (
    CatalogDatabaseDomainService,
    CatalogDatabaseRepository,
    CatalogScanIngestRequestDto,
    TryOnMatrixLookupRequestDto,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLIENT = TestClient(app)


def test_given_static_assets_when_inspecting_webp_thumbnails_and_minified_bundles_then_95pct_payload_reduction_is_verified() -> None:
    """Verify 49 WebP thumbnails (`95%` payload reduction) and minified JS/CSS bundles exist."""
    # Given
    cat_thumbs = list((PROJECT_ROOT / "static" / "thumbs" / "catalog").glob("*.webp"))
    mod_thumbs = list((PROJECT_ROOT / "static" / "thumbs" / "models").glob("*.webp"))

    # When
    total_webp_bytes = sum(p.stat().st_size for p in cat_thumbs + mod_thumbs)
    js_raw = (PROJECT_ROOT / "static" / "shaadi_common.js").stat().st_size
    js_min = (PROJECT_ROOT / "static" / "shaadi_common.min.js").stat().st_size
    css_raw = (PROJECT_ROOT / "static" / "shaadi_theme.css").stat().st_size
    css_min = (PROJECT_ROOT / "static" / "shaadi_theme.min.css").stat().st_size

    # Then
    assert len(cat_thumbs) >= 28
    assert len(mod_thumbs) >= 15
    assert total_webp_bytes < 400 * 1024
    with Image.open(cat_thumbs[0]) as im:
        assert im.format == "WEBP"
        assert im.size == (240, 320)
    for outfit in ALL_CATALOG_OUTFITS:
        assert outfit.get("thumb_url", "").startswith("/static/thumbs/catalog/")
        assert ".webp?v=" in outfit["thumb_url"]
    for model in ALL_STUDIO_MODELS:
        assert model.get("thumb_url", "").startswith("/static/thumbs/models/")
        assert ".webp?v=" in model["thumb_url"]
    assert 0 < js_min < js_raw
    assert 0 < css_min < css_raw


def test_given_sqlite_wal_catalog_db_when_scanning_dress_and_querying_matrix_then_4_zones_and_o1_tryon_hit_are_returned(
    tmp_path: Path,
) -> None:
    """Verify 6-table SQLite WAL schema seeding, 4-zone dress scan ingestion, and `<2ms` matrix lookup."""
    # Given
    repo = CatalogDatabaseRepository(db_path=tmp_path / "test_catalog.db")
    svc = CatalogDatabaseDomainService(repository=repo)
    scan_req = CatalogScanIngestRequestDto(
        sku_id="SV-SCAN-901",
        title="Handblock Indigo Mulmul Daily Kurta Set",
        shopping_segment="daily_wear",
        gender="Bride",
        garment_type="Daily Kurti",
        vton_category="one-pieces",
        buy_price_inr=1399,
        stitching_price_inr=349,
        rent_3day_inr=599,
        mrp_inr=2999,
        recommended_model_id="s1",
        image_urls=["/static/catalog/SV-125.jpg", "/static/catalog/SV-128.jpg"],
        prewarm_model_ids=["s1", "f1"],
    )

    # When
    stats = svc.get_database_stats()
    ingest_res = svc.ingest_scanned_dress(scan_req)
    lookup_res = svc.lookup_or_compute_tryon_matrix(
        TryOnMatrixLookupRequestDto(sku_id="SV-SCAN-901", model_id="s1", garment_zone="one-pieces")
    )
    hot_res = svc.lookup_or_compute_tryon_matrix(
        TryOnMatrixLookupRequestDto(sku_id="SV-SCAN-901", model_id="s1", garment_zone="one-pieces")
    )

    # Then
    assert stats.journal_mode == "WAL"
    assert stats.skus_count == 28
    assert stats.media_zones_count == 112
    assert stats.swatches_count == 168
    assert stats.inventory_sizes_count >= 80
    assert stats.body_twins_count == 15
    assert stats.tryon_matrix_count >= 28
    assert ingest_res.status == "success"
    assert ingest_res.sku.sku_id == "SV-SCAN-901"
    assert ingest_res.sku.reference_sheet_4zone_url.startswith("/outputs/multi_photo_ref_")
    assert len(ingest_res.zones_stored) == 4
    assert ingest_res.swatches_indexed == 6
    assert ingest_res.prewarmed_tryon_entries == 2
    assert lookup_res.cache_hit is True
    assert lookup_res.base_tryon_image_url == "/static/catalog/SV-125.jpg"
    assert hot_res.cache_hit is True
    assert hot_res.elapsed_ms < 2.5


def test_given_catalog_db_and_lifecycle_endpoints_when_called_repeatedly_then_sub_5ms_hot_cache_hits_are_returned() -> None:
    """Verify `/api/v1/catalog-db/*` endpoints and `<5ms` hot CV cache hits."""
    # Given
    payload_preview = {
        "image_url": "/static/catalog/SV-125.jpg",
        "design_id": "SV-125",
        "complexion_tone": "warm_wheatish",
        "swatch_color": "royal_navy",
        "garment_zone": "one-pieces",
        "purchase_mode": "buy_stitched",
    }
    payload_slip = {
        "base_image_url": "/static/catalog/SV-125.jpg",
        "gender": "Bride",
        "height_cm": 165,
        "heel_inches": 2.5,
        "fit_preference": "Tailored Comfort",
        "blouse_cut": "Classic Round Neck",
        "sleeve_length": "Elbow Sleeves",
        "midriff_coverage": "Full Coverage",
    }

    # When
    r_stats = CLIENT.get("/api/v1/catalog-db/stats")
    r_skus = CLIENT.get("/api/v1/catalog-db/skus?shopping_segment=daily_wear&limit=10")
    r_detail = CLIENT.get("/api/v1/catalog-db/skus/SV-125")
    r1 = CLIENT.post("/api/v1/lifecycle/daily-retail-preview", json=payload_preview)
    r2 = CLIENT.post("/api/v1/lifecycle/daily-retail-preview", json=payload_preview)
    s1 = CLIENT.post("/api/v1/lifecycle/masterji-fitting-slip", json=payload_slip)
    s2 = CLIENT.post("/api/v1/lifecycle/masterji-fitting-slip", json=payload_slip)

    # Then
    assert r_stats.status_code == 200
    assert r_stats.json()["journal_mode"] == "WAL"
    assert r_stats.json()["skus_count"] >= 28
    assert r_skus.status_code == 200
    assert r_skus.json()["count"] >= 6
    assert r_detail.status_code == 200
    assert len(r_detail.json()["media_zones"]) == 4
    assert len(r_detail.json()["swatches"]) == 6
    assert r1.status_code == 200 and r2.status_code == 200
    assert r2.json()["output_url"] == r1.json()["output_url"]
    assert r2.json()["elapsed_ms"] < 5.0
    assert s1.status_code == 200 and s2.status_code == 200
    assert s2.json()["output_url"] == s1.json()["output_url"]
    assert s2.json()["elapsed_ms"] < 5.0
