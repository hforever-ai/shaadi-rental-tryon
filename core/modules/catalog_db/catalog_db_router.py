"""Layer 5 (Router): Thin FastAPI HTTP Controller for 6-Table SQLite WAL Catalog, Scan & Try-On Matrix (`Phase 14`)."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from core.modules.catalog_db.catalog_db_model import (
    CatalogScanIngestRequestDto,
    TryOnMatrixLookupRequestDto,
)
from core.modules.catalog_db.catalog_db_service import CatalogDatabaseDomainService
from core.utils.core_utils import AppBaseError, BaseDto

router = APIRouter(prefix="/api/v1/catalog-db", tags=["Catalog SQLite WAL & Try-On Matrix"])
_SERVICE = CatalogDatabaseDomainService()


def _respond(action: Callable[[], BaseDto]) -> JSONResponse:
    try:
        return JSONResponse(status_code=200, content=action().model_dump(mode="json"))
    except AppBaseError as exc:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())


@router.get("/stats")
async def get_catalog_db_stats_endpoint() -> JSONResponse:
    return _respond(_SERVICE.get_database_stats)


@router.get("/skus")
async def list_catalog_skus_endpoint(
    shopping_segment: str | None = Query(default=None),
    gender: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
) -> JSONResponse:
    skus = _SERVICE.list_catalog_skus(shopping_segment=shopping_segment, gender=gender, limit=limit)
    return JSONResponse(status_code=200, content={"status": "success", "count": len(skus), "items": [s.model_dump(mode="json") for s in skus]})


@router.get("/skus/{sku_id}")
async def get_catalog_sku_detail_endpoint(sku_id: str) -> JSONResponse:
    try:
        return JSONResponse(status_code=200, content={"status": "success", **_SERVICE.get_catalog_sku_detail(sku_id)})
    except AppBaseError as exc:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())


@router.post("/scan-ingest")
async def scan_and_ingest_dress_endpoint(payload: CatalogScanIngestRequestDto) -> JSONResponse:
    return _respond(lambda: _SERVICE.ingest_scanned_dress(payload))


@router.post("/tryon-matrix/lookup")
async def lookup_tryon_matrix_endpoint(payload: TryOnMatrixLookupRequestDto) -> JSONResponse:
    return _respond(lambda: _SERVICE.lookup_or_compute_tryon_matrix(payload))
