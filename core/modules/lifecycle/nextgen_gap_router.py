"""Layer 5 (Router): Thin FastAPI HTTP Controller for Phase 8–13 Gap Closure (US-301 to US-307)."""

from __future__ import annotations
from typing import Callable
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from core.modules.lifecycle.daily_retail_model import (
    DailyRetailPreviewRequestDto,
    MultiPhotoReferenceRequestDto,
)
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
    return _respond(lambda: _NEXTGEN_SERVICE.create_masterji_fitting_slip(payload))

@nextgen_gap_router.post("/shaadi-trunk-storyboard")
async def create_shaadi_trunk_storyboard_endpoint(payload: ShaadiTrunkStoryboardRequestDto) -> JSONResponse:
    return _respond(lambda: _NEXTGEN_SERVICE.create_shaadi_trunk_storyboard(payload))

@nextgen_gap_router.post("/rental-timeline-quote")
async def quote_rental_timeline_endpoint(payload: RentalTimelineQuoteRequestDto) -> JSONResponse:
    return _respond(lambda: _NEXTGEN_SERVICE.quote_rental_timeline_and_waiver(payload))

@nextgen_gap_router.post("/undertone-matchmaker")
async def match_skin_undertone_endpoint(payload: SkinUndertoneMatchRequestDto) -> JSONResponse:
    return _respond(lambda: _NEXTGEN_SERVICE.match_skin_undertone_and_ceremony(payload))

@nextgen_gap_router.post("/quality-feedback")
async def record_quality_feedback_endpoint(payload: QualityFeedbackRequestDto) -> JSONResponse:
    return _respond(lambda: _NEXTGEN_SERVICE.record_quality_feedback(payload))

@nextgen_gap_router.post("/daily-retail-preview")
async def create_daily_retail_preview_endpoint(payload: DailyRetailPreviewRequestDto) -> JSONResponse:
    return _respond(lambda: _NEXTGEN_SERVICE.create_daily_retail_preview(payload))

@nextgen_gap_router.post("/multi-photo-reference")
async def create_multi_photo_reference_endpoint(payload: MultiPhotoReferenceRequestDto) -> JSONResponse:
    return _respond(lambda: _NEXTGEN_SERVICE.create_multi_photo_reference_sheet(payload))
