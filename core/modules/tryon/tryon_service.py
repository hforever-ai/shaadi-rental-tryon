"""Layer 4 (Domain Service): Health Probes, Programmatic SEO/GEO, PWA & Try-On Orchestration."""

from __future__ import annotations

import html
import textwrap
from typing import Any, Final

from core.modules.tryon.tryon_adapter import TryOnPipelineAdapter
from core.modules.tryon.tryon_repository import TryOnRepository
from core.utils.core_utils import (
    GLOBAL_TELEMETRY,
    HealthProbeResultDto,
    HealthStatus,
    StringUtils,
    TimeUtils,
)

BASE_PUBLIC_URL: Final[str] = "https://shaadivastra.aarambhax.in"


class TryOnDomainService:
    """Constructor-injected domain service for ShaadiVastra Couture Virtual Try-On."""

    def __init__(
        self,
        *,
        repository: TryOnRepository | None = None,
        adapter: TryOnPipelineAdapter | None = None,
    ) -> None:
        self._repo = repository or TryOnRepository()
        self._adapter = adapter or TryOnPipelineAdapter()
        self._boot_ns = TimeUtils.start_timer_ns()

    def get_liveness_probe(self) -> HealthProbeResultDto:
        """Return `< 2ms` liveness probe (`cicd-deployment-guardian` Section 2)."""
        return HealthProbeResultDto(
            status=HealthStatus.HEALTHY,
            service="shaadivastra-tryon",
            uptime_ms=TimeUtils.elapsed_ms(self._boot_ns),
            checks={"process": "alive"},
        )

    def get_readiness_probe(self) -> HealthProbeResultDto:
        """Verify catalog registry (24), body twins (11), and writable outputs dir."""
        cat_count = self._repo.get_base_catalog_count()
        twins_count = self._repo.get_body_twins_count()
        writable = self._repo.is_outputs_writable()
        is_ready = cat_count == 24 and twins_count == 11 and writable
        return HealthProbeResultDto(
            status=HealthStatus.HEALTHY if is_ready else HealthStatus.DEGRADED,
            service="shaadivastra-tryon",
            uptime_ms=TimeUtils.elapsed_ms(self._boot_ns),
            checks={
                "catalog_registry": f"ok ({cat_count})",
                "body_twins_registry": f"ok ({twins_count})",
                "outputs_dir": "writable" if writable else "read_only",
            },
        )

    def get_metrics_snapshot(self) -> dict[str, Any]:
        """Return `GLOBAL_TELEMETRY` latency percentiles (`p50_ms`, `p95_ms`, `p99_ms`) and counters."""
        return GLOBAL_TELEMETRY.snapshot()

    def build_llms_txt(self) -> str:
        """Build `/llms.txt` Markdown index for AI search citations (`enterprise-platform-blueprints` Pillar 4)."""
        lines = [
            "# ShaadiVastra Couture — Indian Wedding & Couture Virtual Try-On Studio",
            "",
            "> Zero-GPU & Multi-Engine Virtual Fitting Room for 24 Indian Bridal, Groom & Kids Outfits across 11 Full-Body Models and Unstitched Counter Packets.",
            "",
            "## Core Studio Pages",
            "",
            f"- [Home Boutique]({BASE_PUBLIC_URL}/): Flagship Indian bridal, groom, and kids couture rental & purchase showroom",
            f"- [Full-Body Catalog (24 Outfits)]({BASE_PUBLIC_URL}/catalog): Kanjeevaram sarees, bridal lehengas, Anarkali suits, sherwanis, tuxedos, kids wear & counter packets",
            f"- [Virtual Fitting Studio]({BASE_PUBLIC_URL}/tryon): 4-Step Guardrail + Counter-Packet Unfolding + VTON Draping + 100% Face & Body Identity Lock",
            f"- [Saved Looks & Wardrobe]({BASE_PUBLIC_URL}/wardrobe): Persistent saved try-on looks, wishlist & instant rental/purchase booking",
            f"- [Live Vision Benchmarks]({BASE_PUBLIC_URL}/demos): Verified 9-use-case triptych benchmarks across Female, Male & Kids full-body models",
            "",
            "## API & Observability Endpoints",
            "",
            f"- [Bootstrap Catalog & Models]({BASE_PUBLIC_URL}/api/v1/bootstrap): JSON payload of 24 outfits and 11 3-area full-body models",
            f"- [Readiness Probe]({BASE_PUBLIC_URL}/health/ready): Live health verification of catalog, body twins & storage",
        ]
        return "\n".join(lines) + "\n"

    def build_sitemap_xml(self) -> str:
        """Build XML `<urlset>` covering all canonical routes."""
        today = TimeUtils.to_iso_utc(TimeUtils.utc_now())[:10]
        routes = [
            ("/", "1.0", "daily"),
            ("/catalog", "0.9", "daily"),
            ("/tryon", "0.95", "daily"),
            ("/wardrobe", "0.8", "weekly"),
            ("/demos", "0.85", "weekly"),
        ]
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        ]
        for rel, prio, freq in routes:
            loc = html.escape(f"{BASE_PUBLIC_URL}{rel}", quote=True)
            lines.extend(
                [
                    "  <url>",
                    f"    <loc>{loc}</loc>",
                    f"    <lastmod>{today}</lastmod>",
                    f"    <changefreq>{freq}</changefreq>",
                    f"    <priority>{prio}</priority>",
                    "  </url>",
                ]
            )
        lines.append("</urlset>")
        return "\n".join(lines)

    def build_robots_txt(self) -> str:
        """Build `robots.txt` with `Sitemap` directive."""
        return (
            "User-agent: *\n"
            "Allow: /\n"
            "Disallow: /api/v1/jobs/\n\n"
            f"Sitemap: {BASE_PUBLIC_URL}/sitemap.xml\n"
        )

    def render_og_svg_card(
        self,
        *,
        title: str = "ShaadiVastra Couture Virtual Fitting Studio",
        subtitle: str = "Try 24 Sarees, Lehengas, Sherwanis, Suits & Unstitched Counter Packets on 11 Full-Body Models",
        badge_text: str = "BRIDAL & GROOM VTON",
        dark_mode: bool = False,
    ) -> str:
        """Render deterministic `1200x630` SVG OpenGraph preview card (`Matte Warm Paper` `#FAF7F0`)."""
        clean_title = StringUtils.default_if_blank(title, "ShaadiVastra Couture Virtual Fitting Studio")
        clean_sub = StringUtils.default_if_blank(
            subtitle,
            "Try 24 Sarees, Lehengas, Sherwanis, Suits & Unstitched Counter Packets on 11 Full-Body Models",
        )
        clean_badge = StringUtils.default_if_blank(badge_text, "BRIDAL & GROOM VTON").upper()

        bg_color = "#161614" if dark_mode else "#FAF7F0"
        card_bg = "#20201D" if dark_mode else "#F4ECD8"
        ink_primary = "#F5F2EB" if dark_mode else "#1F1E1B"
        ink_secondary = "#B8B2A6" if dark_mode else "#57534E"
        accent = "#F59E0B" if dark_mode else "#B45309"

        wrapped_title = textwrap.wrap(clean_title, width=34)[:3]
        title_tspans = "".join(
            f'<tspan x="88" dy="{0 if idx == 0 else 64}">{html.escape(line)}</tspan>'
            for idx, line in enumerate(wrapped_title)
        )
        safe_sub = html.escape(textwrap.shorten(clean_sub, width=95, placeholder="..."))
        safe_badge = html.escape(clean_badge)

        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="{bg_color}"/>
  <rect x="44" y="44" width="1112" height="542" rx="28" fill="{card_bg}" stroke="{accent}" stroke-width="2" stroke-opacity="0.35"/>
  <rect x="88" y="92" width="320" height="44" rx="22" fill="{accent}" fill-opacity="0.14"/>
  <text x="112" y="121" fill="{accent}" font-family="system-ui, -apple-system, sans-serif" font-size="20" font-weight="700" letter-spacing="1.5">{safe_badge}</text>
  <text x="88" y="220" fill="{ink_primary}" font-family="system-ui, -apple-system, sans-serif" font-size="52" font-weight="800">{title_tspans}</text>
  <text x="88" y="455" fill="{ink_secondary}" font-family="system-ui, -apple-system, sans-serif" font-size="28" font-weight="500">{safe_sub}</text>
  <line x1="88" y1="505" x2="1112" y2="505" stroke="{accent}" stroke-opacity="0.25" stroke-width="1.5"/>
  <text x="88" y="548" fill="{accent}" font-family="system-ui, -apple-system, sans-serif" font-size="24" font-weight="700">shaadivastra.aarambhax.in • 100% Face &amp; Body Identity Lock</text>
</svg>"""

    def build_pwa_manifest(self) -> dict[str, Any]:
        """Build installable PWA `manifest.webmanifest` (`enterprise-platform-blueprints` Pillar 6)."""
        return {
            "name": "ShaadiVastra Couture — Virtual Fitting Studio",
            "short_name": "ShaadiVastra",
            "description": "Indian Wedding & Couture Virtual Try-On across 24 Outfits, Counter Packets & 11 Full-Body Models.",
            "start_url": "/tryon",
            "display": "standalone",
            "background_color": "#FAF7F0",
            "theme_color": "#FAF7F0",
            "icons": [
                {"src": "/api/v1/og-card.svg", "sizes": "1200x630", "type": "image/svg+xml", "purpose": "any"}
            ],
        }

    def build_service_worker_js(self) -> str:
        """Build offline-resilient Service Worker `/sw.js`."""
        return """const CACHE_NAME = 'shaadivastra-shell-v7';
const SHELL_ASSETS = ['/', '/catalog', '/studio', '/tryon', '/wardrobe', '/demos', '/static/shaadi_common.js'];
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET' || event.request.url.includes('/api/')) return;
  event.respondWith(fetch(event.request).catch(() => caches.match(event.request)));
});
"""
