"""Layer 5 (Router): Thin FastAPI HTTP Controller for Jodi Frame, Parivaar Poll & B2B Gaddi Sheet."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from core.modules.lifecycle.lifecycle_model import (
    B2BGaddiSheetRequestDto,
    JodiCoupleFrameRequestDto,
    ParivaarPollCardRequestDto,
)
from core.modules.lifecycle.lifecycle_service import LifecycleDomainService
from core.utils.core_utils import AppBaseError

router = APIRouter(prefix="/api/v1/lifecycle", tags=["India Wedding Lifecycle"])
_SERVICE = LifecycleDomainService()


@router.post("/jodi-frame")
async def create_jodi_frame_endpoint(payload: JodiCoupleFrameRequestDto) -> JSONResponse:
    """Render a side-by-side Royal Mandap Bride + Groom Co-Try-On Frame with Harmony Score."""
    try:
        res = _SERVICE.create_jodi_couple_frame(payload)
        return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
    except AppBaseError as exc:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())


@router.post("/parivaar-poll-card")
async def create_parivaar_poll_endpoint(payload: ParivaarPollCardRequestDto) -> JSONResponse:
    """Render a `1080x1350` WhatsApp Family Approval Card with Look A vs Look B & 4x Zari Loupe."""
    try:
        res = _SERVICE.create_parivaar_poll_card(payload)
        return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
    except AppBaseError as exc:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())


@router.post("/b2b-gaddi-sheet")
async def create_b2b_gaddi_sheet_endpoint(payload: B2BGaddiSheetRequestDto) -> JSONResponse:
    """Render a `1200x1500` B2B 4-Drape Wholesale Catalog Sheet from a single folded counter saree."""
    try:
        res = _SERVICE.create_b2b_gaddi_sheet(payload)
        return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
    except AppBaseError as exc:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())
