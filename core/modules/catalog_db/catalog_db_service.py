"""Layer 4 (Domain Service): 6-Table SQLite WAL Catalog, 4-Zone Scan Ingestion & Try-On Matrix Service (`Phase 14`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.modules.catalog_db.catalog_db_model import (
    CatalogDatabaseStatsDto,
    CatalogMediaZoneDto,
    CatalogScanIngestRequestDto,
    CatalogScanIngestResponseDto,
    CatalogSkuDto,
    TryOnMatrixLookupRequestDto,
    TryOnMatrixLookupResponseDto,
)
from core.modules.catalog_db.catalog_db_repository import CatalogDatabaseRepository
from core.modules.catalog_db.catalog_db_schema import DEFAULT_ZONE_ROLES
from core.modules.lifecycle.nextgen_gap_adapter import NextGenGapAdapter
from core.utils.core_utils import (
    GLOBAL_TELEMETRY,
    AppBaseError,
    CryptoUtils,
    ErrorCode,
    InMemoryTtlCache,
    StringUtils,
    TimeUtils,
)


class CatalogDatabaseDomainService:
    """Domain service orchestrating 4-Zone Dress Scan Ingestion and `<1ms` O(1) Try-On Matrix Lookups."""

    def __init__(
        self,
        *,
        repository: CatalogDatabaseRepository | None = None,
        adapter: NextGenGapAdapter | None = None,
    ) -> None:
        self._repo = repository or CatalogDatabaseRepository()
        root = Path(__file__).resolve().parents[3]
        self._adapter = adapter or NextGenGapAdapter(
            project_root=root,
            outputs_dir=self._repo.db_path.parent,
            models_dir=root / "static" / "models",
        )
        self._matrix_cache = InMemoryTtlCache(ttl_seconds=1800.0, max_size=512)

    def get_database_stats(self) -> CatalogDatabaseStatsDto:
        """Return live row counts and WAL journal status across all 6 catalog tables."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("catalog_db.stats_total")
        stats = self._repo.get_stats()
        return CatalogDatabaseStatsDto(
            db_path=stats["db_path"],
            journal_mode=stats["journal_mode"],
            skus_count=stats["skus_count"],
            media_zones_count=stats["media_zones_count"],
            swatches_count=stats["swatches_count"],
            inventory_sizes_count=stats["inventory_sizes_count"],
            body_twins_count=stats["body_twins_count"],
            tryon_matrix_count=stats["tryon_matrix_count"],
            elapsed_ms=TimeUtils.elapsed_ms(t0),
        )

    def list_catalog_skus(
        self, *, shopping_segment: str | None = None, gender: str | None = None, limit: int = 50
    ) -> list[CatalogSkuDto]:
        """List catalog SKUs filtered by shopping segment (`daily_wear` / `wedding_couture`) and gender."""
        GLOBAL_TELEMETRY.increment_counter("catalog_db.list_skus_total")
        return self._repo.list_skus(shopping_segment=shopping_segment, gender=gender, limit=limit)

    def get_catalog_sku_detail(self, sku_id: str) -> dict[str, Any]:
        """Return full SKU metadata, 4 conditioning zones, 6 swatches, and inventory sizes."""
        GLOBAL_TELEMETRY.increment_counter("catalog_db.sku_detail_total")
        detail = self._repo.get_sku_detail(sku_id)
        if detail is None:
            raise AppBaseError(
                code=ErrorCode.NOT_FOUND,
                message=f"Catalog SKU not found in SQLite WAL DB: {sku_id}",
                http_status=404,
            )
        return detail

    def ingest_scanned_dress(self, request: CatalogScanIngestRequestDto) -> CatalogScanIngestResponseDto:
        """Scan 1–4 garment photos into a 4-Zone Reference Sheet, persist SKU + zones, and pre-warm Try-On Matrix."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("catalog_db.scan_ingest_total")
        urls = list(request.image_urls) if request.image_urls else ["/static/catalog/SV-125.jpg"]
        primary_url = urls[0]
        stem = Path(primary_url.split("?")[0]).stem
        thumb_url = f"/static/thumbs/catalog/{stem}.webp"
        sheet_url, meta = self._adapter.build_multi_photo_reference_sheet(
            urls, design_id=request.sku_id, scan_mode="catalog_multi_zone"
        )
        studio_page = "/daily" if request.shopping_segment == "daily_wear" else "/studio"
        sku_dto = CatalogSkuDto(
            sku_id=request.sku_id.strip().upper(),
            slug=f"{request.sku_id.strip().lower()}-{StringUtils.to_kebab_slug(request.title)}",
            title=request.title,
            designer=request.designer,
            shopping_segment=request.shopping_segment,
            studio_page=studio_page,
            gender=request.gender,
            garment_type=request.garment_type,
            vton_category=request.vton_category,
            garment_photo_type=request.garment_photo_type,
            is_unstitched_packet=request.is_unstitched_packet,
            buy_price_inr=request.buy_price_inr,
            stitching_price_inr=request.stitching_price_inr,
            rent_3day_inr=request.rent_3day_inr,
            mrp_inr=request.mrp_inr,
            refundable_deposit_inr=request.refundable_deposit_inr,
            recommended_model_id=request.recommended_model_id,
            primary_image_url=primary_url,
            thumb_webp_url=thumb_url,
            reference_sheet_4zone_url=sheet_url,
            dominant_hex=str(meta["dominant_hex"]),
            weave_energy=float(meta["weave_energy"]),
            specular_ratio=float(meta["specular_ratio"]),
            drape_physics_label=str(meta["drape_physics_label"]),
            texture_lock_confidence_pct=float(meta["texture_lock_confidence_pct"]),
        )
        zones = [
            CatalogMediaZoneDto(
                angle_index=idx,
                zone_role=role,
                original_image_url=urls[(idx - 1) % len(urls)],
                zone_description=desc,
            )
            for idx, role, desc in DEFAULT_ZONE_ROLES
        ]
        sw_count, sz_count = self._repo.upsert_scanned_sku(
            sku=sku_dto, zones=zones, sizes=list(request.sizes or ["S (36)", "M (38)", "L (40)"])
        )
        prewarmed = 0
        for mod_id in (request.prewarm_model_ids or [request.recommended_model_id]):
            self._repo.upsert_tryon_matrix(
                sku_id=sku_dto.sku_id,
                model_id=mod_id,
                garment_zone=sku_dto.vton_category,
                drape_style="Nivi Classic Drape",
                base_tryon_image_url=primary_url,
                engine_used="Scan-Ingest-PreWarmed-v1",
                render_elapsed_ms=TimeUtils.elapsed_ms(t0),
            )
            prewarmed += 1
        self._matrix_cache.clear()
        return CatalogScanIngestResponseDto(
            sku=sku_dto,
            zones_stored=tuple(zones),
            swatches_indexed=sw_count,
            sizes_indexed=sz_count,
            prewarmed_tryon_entries=prewarmed,
            elapsed_ms=TimeUtils.elapsed_ms(t0),
        )

    def lookup_or_compute_tryon_matrix(
        self, request: TryOnMatrixLookupRequestDto
    ) -> TryOnMatrixLookupResponseDto:
        """Perform `<2ms` O(1) lookup in `catalog_tryon_matrix` (or compute & persist on cache miss)."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("catalog_db.tryon_matrix_lookup_total")
        ck = CryptoUtils.cache_key("matrix_lookup", "v1", request.model_dump(mode="json"))
        cached = self._matrix_cache.get(ck)
        if cached is not None:
            return TryOnMatrixLookupResponseDto(
                **{**cached, "cache_hit": True, "elapsed_ms": TimeUtils.elapsed_ms(t0)}
            )

        row = self._repo.lookup_tryon_matrix(
            sku_id=request.sku_id,
            model_id=request.model_id,
            garment_zone=request.garment_zone,
            drape_style=request.drape_style,
        )
        hit = row is not None
        if row is None:
            detail = self._repo.get_sku_detail(request.sku_id)
            primary_img = (
                detail["sku"]["primary_image_url"]
                if detail is not None
                else "/static/catalog/SV-125.jpg"
            )
            mat_id = self._repo.upsert_tryon_matrix(
                sku_id=request.sku_id,
                model_id=request.model_id,
                garment_zone=request.garment_zone,
                drape_style=request.drape_style,
                base_tryon_image_url=primary_img,
                engine_used="OnDemand-Matrix-Cached-v1",
                render_elapsed_ms=TimeUtils.elapsed_ms(t0),
            )
            base_url = primary_img
            engine = "OnDemand-Matrix-Cached-v1"
        else:
            mat_id = str(row["matrix_id"])
            base_url = str(row["base_tryon_image_url"])
            engine = str(row["engine_used"])

        c_label = "Original Natural Complexion"
        s_label = "Original Catalog Shade"
        if request.complexion_tone != "original" or request.swatch_color != "original":
            base_url, c_label, s_label = self._adapter.build_daily_retail_preview(
                base_url,
                complexion_tone=request.complexion_tone,
                swatch_color=request.swatch_color,
                garment_zone=request.garment_zone,
            )

        payload = {
            "matrix_id": mat_id,
            "sku_id": request.sku_id.strip().upper(),
            "model_id": request.model_id.strip().lower(),
            "garment_zone": request.garment_zone,
            "drape_style": request.drape_style,
            "base_tryon_image_url": base_url,
            "complexion_applied": c_label,
            "swatch_applied": s_label,
            "engine_used": engine,
            "cache_hit": hit,
            "elapsed_ms": TimeUtils.elapsed_ms(t0),
        }
        self._matrix_cache.set(ck, payload)
        return TryOnMatrixLookupResponseDto(**payload)
