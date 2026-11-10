"""Layer 5 (Router): Thin FastAPI HTTP Controller for Phase 8–12 Gap Closure (US-301 to US-306)."""

from __future__ import annotations
from typing import Callable
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from core.modules.lifecycle.daily_retail_model import DailyRetailPreviewRequestDto
from core.modules.lifecycle.nextgen_gap_model import (
    MasterjiFittingSlipRequestDto,
    QualityFeedbackRequestDto,
    RentalTimelineQuoteRequestDto,
    ShaadiTrunkStoryboardRequestDto,
    SkinUndertoneMatchRequestDto,
)
from core.modules.lifecycle.nextgen_gap_service import NextGenGapDomainService
from core.utils.core_utils import AppBaseError, BaseDto

nextgen_gap_router = APIRouter(tags=["India Wedding & Daily Retail Gap Closure"])
_NEXTGEN_SERVICE = NextGenGapDomainService()

def _respond(action: Callable[[], BaseDto]) -> JSONResponse:
    try:
        return JSONResponse(status_code=200, content=action().model_dump(mode="json"))
    except AppBaseError as exc:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())

@nextgen_gap_router.post("/masterji-fitting-slip")
async def create_masterji_fitting_slip_endpoint(payload: MasterjiFittingSlipRequestDto) -> JSONResponse:
    """Render a `1200x900` AI Masterji Sizing, Heel-Height & Blouse/Choli Blueprint Card (`US-301`)."""
    return _respond(lambda: _NEXTGEN_SERVICE.create_masterji_fitting_slip(payload))

@nextgen_gap_router.post("/shaadi-trunk-storyboard")
async def create_shaadi_trunk_storyboard_endpoint(payload: ShaadiTrunkStoryboardRequestDto) -> JSONResponse:
    """Render a `1440x960` 4-Ceremony Complete Shaadi Trunk Storyboard (`US-302`)."""
    return _respond(lambda: _NEXTGEN_SERVICE.create_shaadi_trunk_storyboard(payload))

@nextgen_gap_router.post("/rental-timeline-quote")
async def quote_rental_timeline_endpoint(payload: RentalTimelineQuoteRequestDto) -> JSONResponse:
    """Compute 3-Day Advance Trial Delivery Timeline & ₹299 Zari/Stain Protection Waiver (`US-303`)."""
    return _respond(lambda: _NEXTGEN_SERVICE.quote_rental_timeline_and_waiver(payload))

@nextgen_gap_router.post("/undertone-matchmaker")
async def match_skin_undertone_endpoint(payload: SkinUndertoneMatchRequestDto) -> JSONResponse:
    """Analyze Indian skin undertone & recommend top 3 ceremony-matched SKUs (`US-304`)."""
    return _respond(lambda: _NEXTGEN_SERVICE.match_skin_undertone_and_ceremony(payload))

@nextgen_gap_router.post("/quality-feedback")
async def record_quality_feedback_endpoint(payload: QualityFeedbackRequestDto) -> JSONResponse:
    """Record user Try-On / Fit quality telemetry report (`US-305`)."""
    return _respond(lambda: _NEXTGEN_SERVICE.record_quality_feedback(payload))

@nextgen_gap_router.post("/daily-retail-preview")
async def create_daily_retail_preview_endpoint(payload: DailyRetailPreviewRequestDto) -> JSONResponse:
    """Render Indian Complexion + 5-Color Retail Swatch preview & Buy/Stitch checkout quote (`US-306`)."""
    return _respond(lambda: _NEXTGEN_SERVICE.create_daily_retail_preview(payload))
