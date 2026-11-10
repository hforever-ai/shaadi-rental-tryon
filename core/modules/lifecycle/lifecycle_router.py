"""Layer 5 (Router): Thin FastAPI HTTP Controller for Jodi, Parivaar Poll, B2B Gaddi, Reel & Baraat."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from core.modules.lifecycle.lifecycle_model import (
    B2BGaddiSheetRequestDto,
    BaraatFamilyFrameRequestDto,
    JodiCoupleFrameRequestDto,
    ParivaarPollCardRequestDto,
    ZariShimmerReelRequestDto,
)
from core.modules.lifecycle.lifecycle_service import LifecycleDomainService
from core.modules.lifecycle.nextgen_gap_router import nextgen_gap_router
from core.utils.core_utils import AppBaseError, BaseDto

router = APIRouter(prefix="/api/v1/lifecycle", tags=["India Wedding Lifecycle"])
router.include_router(nextgen_gap_router)
_SERVICE = LifecycleDomainService()


def _respond(action: Callable[[], BaseDto]) -> JSONResponse:
    try:
        return JSONResponse(status_code=200, content=action().model_dump(mode="json"))
    except AppBaseError as exc:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())


@router.post("/jodi-frame")
async def create_jodi_frame_endpoint(payload: JodiCoupleFrameRequestDto) -> JSONResponse:
    """Render a side-by-side Royal Mandap Bride + Groom Co-Try-On Frame with Harmony Score."""
    return _respond(lambda: _SERVICE.create_jodi_couple_frame(payload))


@router.post("/parivaar-poll-card")
async def create_parivaar_poll_endpoint(payload: ParivaarPollCardRequestDto) -> JSONResponse:
    """Render a `1080x1350` WhatsApp Family Approval Card with Look A vs Look B & 4x Zari Loupe."""
    return _respond(lambda: _SERVICE.create_parivaar_poll_card(payload))


@router.post("/b2b-gaddi-sheet")
async def create_b2b_gaddi_sheet_endpoint(payload: B2BGaddiSheetRequestDto) -> JSONResponse:
    """Render a `1200x1500` B2B 4-Drape Wholesale Catalog Sheet from a single folded counter saree."""
    return _respond(lambda: _SERVICE.create_b2b_gaddi_sheet(payload))


@router.post("/zari-shimmer-reel")
async def create_zari_shimmer_reel_endpoint(payload: ZariShimmerReelRequestDto) -> JSONResponse:
    """Render a 10-frame looping Zari-Shimmer & Pallu-Sway GIF + `1200x960` 4-Phase Storyboard."""
    return _respond(lambda: _SERVICE.create_zari_shimmer_reel(payload))


@router.post("/baraat-family-frame")
async def create_baraat_family_frame_endpoint(payload: BaraatFamilyFrameRequestDto) -> JSONResponse:
    """Render a `1400x980` 4-Person Parivaar/Baraat Family Coordinator Frame (20% Group Discount)."""
    return _respond(lambda: _SERVICE.create_baraat_family_frame(payload))
