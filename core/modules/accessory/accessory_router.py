"""Layer 5 (Router): Thin FastAPI APIRouter (`<= 60` lines) for Complete Ensemble & Accessory Layering."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import JSONResponse
from core.modules.accessory.accessory_model import AccessoryCategory, EnsembleLayerRequestDto, VenueLightingMode
from core.modules.accessory.accessory_service import AccessoryDomainService
from core.utils.core_utils import AppBaseError

accessory_router = APIRouter(prefix="/api/v1/accessories", tags=["Complete Ensemble & Accessories"])
_svc = AccessoryDomainService()


@accessory_router.get("/catalog")
async def get_accessories_catalog(
    category: AccessoryCategory | None = Query(default=None),
    model_area: str | None = Query(default=None),
) -> dict[str, Any]:
    return _svc.get_catalog_manifest(category=category, model_area=model_area)


@accessory_router.post("/layer")
async def post_ensemble_layer(
    base_image_url: str = Form(...),
    model_id: str = Form(default="f4"),
    preset_accessory_ids: str = Form(default=""),
    custom_accessory_category: AccessoryCategory = Form(default=AccessoryCategory.JEWELLERY_SET),
    venue_lighting: VenueLightingMode = Form(default=VenueLightingMode.SHOWROOM_NEUTRAL),
    custom_accessory_image: UploadFile | None = File(default=None),
) -> JSONResponse:
    try:
        ids = tuple(x.strip() for x in preset_accessory_ids.split(",") if x.strip())
        dto = EnsembleLayerRequestDto(
            base_image_url=base_image_url,
            model_id=model_id,
            preset_accessory_ids=ids,
            custom_accessory_category=custom_accessory_category,
            venue_lighting=venue_lighting,
        )
        raw_bytes = await custom_accessory_image.read() if custom_accessory_image else None
        res = _svc.apply_ensemble_layers(dto, custom_image_bytes=raw_bytes)
        return JSONResponse(content=res.model_dump(mode="json"), status_code=200)
    except AppBaseError as exc:
        return JSONResponse(content=exc.to_dict(), status_code=exc.http_status)
