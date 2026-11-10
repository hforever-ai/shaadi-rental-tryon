"""6-Table SQLite WAL Catalog, 4-Zone Scan & Instant Try-On Matrix Module (`Phase 14`)."""

from core.modules.catalog_db.catalog_db_model import (
    CatalogDatabaseStatsDto,
    CatalogMediaZoneDto,
    CatalogScanIngestRequestDto,
    CatalogScanIngestResponseDto,
    CatalogSkuDto,
    CatalogSwatchVariantDto,
    TryOnMatrixLookupRequestDto,
    TryOnMatrixLookupResponseDto,
)
from core.modules.catalog_db.catalog_db_repository import CatalogDatabaseRepository
from core.modules.catalog_db.catalog_db_router import router
from core.modules.catalog_db.catalog_db_service import CatalogDatabaseDomainService

__all__ = [
    "CatalogDatabaseDomainService",
    "CatalogDatabaseRepository",
    "CatalogDatabaseStatsDto",
    "CatalogMediaZoneDto",
    "CatalogScanIngestRequestDto",
    "CatalogScanIngestResponseDto",
    "CatalogSkuDto",
    "CatalogSwatchVariantDto",
    "TryOnMatrixLookupRequestDto",
    "TryOnMatrixLookupResponseDto",
    "router",
]
