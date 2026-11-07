"""Layer 5 (Router): FastAPI APIRouter (`<= 60` lines) for Health Probes, Metrics, SEO/GEO & PWA."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from core.modules.tryon.tryon_service import TryOnDomainService

tryon_enterprise_router = APIRouter(tags=["Enterprise Observability, SEO & PWA"])
_svc = TryOnDomainService()


@tryon_enterprise_router.get("/health/live")
async def get_health_live() -> dict[str, Any]:
    return _svc.get_liveness_probe().model_dump(mode="json")


@tryon_enterprise_router.get("/health/ready")
async def get_health_ready() -> JSONResponse:
    probe = _svc.get_readiness_probe()
    return JSONResponse(content=probe.model_dump(mode="json"), status_code=200 if probe.status == "HEALTHY" else 503)


@tryon_enterprise_router.get("/metrics")
async def get_metrics_telemetry() -> dict[str, Any]:
    return _svc.get_metrics_snapshot()


@tryon_enterprise_router.get("/llms.txt", response_class=PlainTextResponse)
async def get_llms_txt() -> PlainTextResponse:
    return PlainTextResponse(content=_svc.build_llms_txt(), media_type="text/plain; charset=utf-8")


@tryon_enterprise_router.get("/sitemap.xml")
async def get_sitemap_xml() -> Response:
    return Response(content=_svc.build_sitemap_xml(), media_type="application/xml; charset=utf-8")


@tryon_enterprise_router.get("/robots.txt", response_class=PlainTextResponse)
async def get_robots_txt() -> PlainTextResponse:
    return PlainTextResponse(content=_svc.build_robots_txt(), media_type="text/plain; charset=utf-8")


@tryon_enterprise_router.get("/api/v1/og-card.svg")
async def get_dynamic_og_card_svg(title: str = Query(default="ShaadiVastra Couture"), badge: str = Query(default="BRIDAL VTON")) -> Response:
    svg_body = _svc.render_og_svg_card(title=title, badge_text=badge)
    return Response(content=svg_body, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"})


@tryon_enterprise_router.get("/manifest.webmanifest")
async def get_pwa_manifest() -> JSONResponse:
    return JSONResponse(content=_svc.build_pwa_manifest(), media_type="application/manifest+json")


@tryon_enterprise_router.get("/sw.js")
async def get_service_worker_js() -> Response:
    return Response(content=_svc.build_service_worker_js(), media_type="application/javascript; charset=utf-8")
