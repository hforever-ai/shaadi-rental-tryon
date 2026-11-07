"""TDD Test Suite for Canonical 4-Skill & 5-Layer Architecture Alignment.

Verifies alignment of `shaadi-rental-tryon` with:
1. `universal-engineering-standard`: 5-Layer Domain Module (`core/modules/tryon/`) & `core/utils/core_utils.py`
2. `cicd-deployment-guardian`: 3-Tier Health & Observability Probes (`/health/live`, `/health/ready`, `/metrics`)
3. `enterprise-platform-blueprints`: Pillar 4 SEO/GEO (`/llms.txt`, `/sitemap.xml`, `/robots.txt`, `/api/v1/og-card.svg`) & Pillar 6 PWA (`/manifest.webmanifest`, `/sw.js`)
4. `modern-ui-architect`: Knob 11 Mobile Thumb-Zone Bottom Tab Bar & Zero iOS Auto-Zoom (`max(16px, 1rem)`)
"""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient


def test_given_canonical_engineering_standard_when_auditing_core_utils_and_five_layers_then_all_utilities_and_line_budgets_pass():
    """Verify canonical `core_utils` and 5-Layer Domain Module (`core/modules/tryon/`) adhere to line & contract gates."""
    # Given
    from core.utils.core_utils import (
        StringUtils,
        CollectionUtils,
        TimeUtils,
        MoneyUtils,
        FileAtomicUtils,
        CryptoUtils,
        ValidationUtils,
        TelemetryCollector,
        GLOBAL_TELEMETRY,
        HealthProbeResultDto,
        HealthStatus,
        PiiRedactor,
        PaginationUtils,
        IndicTextUtils,
        NumpyMathUtils,
    )
    from core.modules.tryon.tryon_model import GarmentCategory, ModelArea, TryOnJobStatus, TryOnRequestDto
    from core.modules.tryon.tryon_repository import TryOnRepository
    from core.modules.tryon.tryon_adapter import TryOnPipelineAdapter
    from core.modules.tryon.tryon_service import TryOnDomainService

    layer_budgets = [
        ("core/modules/tryon/tryon_model.py", 150),
        ("core/modules/tryon/tryon_repository.py", 220),
        ("core/modules/tryon/tryon_adapter.py", 180),
        ("core/modules/tryon/tryon_service.py", 250),
        ("core/modules/tryon/tryon_router.py", 160),
    ]

    # When
    slug = StringUtils.to_kebab_slug("  Kanjeevaram Zari Saree! ")
    formatted_inr = MoneyUtils.format_inr("2499")
    chunked = CollectionUtils.chunk([1, 2, 3, 4, 5], 2)
    redacted = PiiRedactor.redact_text("Contact bride@shaadivastra.in")
    safe_div = NumpyMathUtils.safe_divide(10, 0, default=-1.0)

    # Then
    assert slug == "kanjeevaram-zari-saree"
    assert formatted_inr == "₹2,499.00"
    assert chunked == [[1, 2], [3, 4], [5]]
    assert redacted == "Contact [EMAIL]"
    assert safe_div == -1.0
    assert TimeUtils.utc_now().tzinfo is not None
    assert CryptoUtils.cache_key("tryon", "v1", {"id": "SV-101"}).startswith("tryon:v1:")
    assert ValidationUtils.is_safe_public_url("https://shaadivastra.aarambhax.in/tryon") is True
    assert ValidationUtils.is_safe_public_url("http://127.0.0.1/admin") is False
    assert IndicTextUtils.normalize_for_search("कांजीवरम साड़ी") != ""
    assert PaginationUtils.clamp_limit(500) == 100
    assert isinstance(GLOBAL_TELEMETRY, TelemetryCollector)
    assert HealthStatus.HEALTHY == "HEALTHY"
    assert HealthProbeResultDto is not None
    assert FileAtomicUtils is not None
    assert GarmentCategory.ONE_PIECES == "one-pieces"
    assert ModelArea.FEMALE == "Female"
    assert TryOnJobStatus.COMPLETED == "completed"
    assert TryOnRequestDto is not None
    assert TryOnRepository is not None
    assert TryOnPipelineAdapter is not None
    assert TryOnDomainService is not None

    for rel_path, max_lines in layer_budgets:
        p = Path(rel_path)
        assert p.exists(), f"Missing 5-layer file: {rel_path}"
        line_count = len(p.read_text(encoding="utf-8").splitlines())
        assert line_count <= max_lines, f"{rel_path} exceeded line budget ({line_count} > {max_lines})"


def test_given_running_api_server_when_polling_three_tier_health_and_metrics_probes_then_healthy_telemetry_returned():
    """Verify `/health/live`, `/health/ready`, and `/metrics` satisfy `cicd-deployment-guardian` Section 2."""
    # Given
    from api_server import app

    client = TestClient(app)

    # When
    live_r = client.get("/health/live")
    ready_r = client.get("/health/ready")
    metrics_r = client.get("/metrics")

    # Then
    assert live_r.status_code == 200
    live_data = live_r.json()
    assert live_data["status"] == "HEALTHY"
    assert live_data["service"] == "shaadivastra-tryon"
    assert "uptime_ms" in live_data

    assert ready_r.status_code == 200
    ready_data = ready_r.json()
    assert ready_data["status"] == "HEALTHY"
    assert ready_data["checks"]["catalog_registry"] == "ok (24)"
    assert ready_data["checks"]["body_twins_registry"] == "ok (11)"
    assert ready_data["checks"]["outputs_dir"] == "writable"

    assert metrics_r.status_code == 200
    mdata = metrics_r.json()
    assert "uptime_ms" in mdata and "operations" in mdata and "counters" in mdata


def test_given_enterprise_seo_and_pwa_routes_when_requested_by_crawlers_or_browsers_then_valid_geo_and_manifest_returned():
    """Verify `/llms.txt`, `/sitemap.xml`, `/robots.txt`, `/api/v1/og-card.svg`, `/manifest.webmanifest`, and `/sw.js`."""
    # Given
    from api_server import app

    client = TestClient(app)

    # When
    llms_r = client.get("/llms.txt")
    sm_r = client.get("/sitemap.xml")
    rob_r = client.get("/robots.txt")
    og_r = client.get("/api/v1/og-card.svg?title=Royal+Kanjeevaram+Silk+Saree&badge=BRIDAL+VTON")
    mf_r = client.get("/manifest.webmanifest")
    sw_r = client.get("/sw.js")

    # Then
    assert llms_r.status_code == 200
    assert "# ShaadiVastra Couture" in llms_r.text
    assert "https://shaadivastra.aarambhax.in/tryon" in llms_r.text

    assert sm_r.status_code == 200
    assert "<urlset" in sm_r.text and "https://shaadivastra.aarambhax.in/catalog" in sm_r.text

    assert rob_r.status_code == 200
    assert "Sitemap: https://shaadivastra.aarambhax.in/sitemap.xml" in rob_r.text

    assert og_r.status_code == 200
    assert "image/svg+xml" in og_r.headers.get("content-type", "")
    assert 'width="1200" height="630"' in og_r.text
    assert "Royal Kanjeevaram Silk Saree" in og_r.text

    assert mf_r.status_code == 200
    assert mf_r.json().get("display") == "standalone"

    assert sw_r.status_code == 200
    assert "CACHE_NAME" in sw_r.text


def test_given_frontend_shared_runtime_when_checking_mobile_pwa_ergonomics_then_bottom_tab_bar_and_no_zoom_enforced():
    """Verify `static/shaadi_common.js` injects Mobile Thumb-Zone Bottom Tab Bar and `max(16px, 1rem)` input rule."""
    # Given
    common_js_path = Path("static/shaadi_common.js")

    # When
    common_js = common_js_path.read_text(encoding="utf-8")

    # Then
    assert "sv-mobile-bottom-nav" in common_js
    assert "env(safe-area-inset-bottom" in common_js
    assert "max(16px, 1rem)" in common_js
    assert "/manifest.webmanifest" in common_js
