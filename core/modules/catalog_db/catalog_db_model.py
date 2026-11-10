"""Layer 1 (Model): Strict Frozen DTOs for 6-Table SQLite WAL Catalog, 4-Zone Scan & Instant Try-On Matrix (`Phase 14`)."""

from __future__ import annotations

from pydantic import Field, field_validator
from core.utils.core_utils import BaseDto, StringUtils


class CatalogMediaZoneDto(BaseDto):
    """Single conditioning zone row (`ZONE_1_SILHOUETTE` .. `ZONE_4_BORDER_HEM`) stored in `catalog_sku_media_zones`."""

    angle_index: int = Field(ge=1, le=4)
    zone_role: str
    original_image_url: str
    zone_description: str


class CatalogSwatchVariantDto(BaseDto):
    """Single retail color swatch row stored in `catalog_sku_swatches`."""

    swatch_code: str
    swatch_label: str
    hex_code: str
    in_stock: bool = True


class CatalogSkuDto(BaseDto):
    """Master catalog dress SKU row stored in `catalog_skus` with 4-zone physics & dual pricing."""

    sku_id: str
    slug: str
    title: str
    designer: str
    shopping_segment: str = "daily_wear"
    studio_page: str = "/daily"
    gender: str = "Bride"
    garment_type: str = "Daily Kurti"
    vton_category: str = "one-pieces"
    garment_photo_type: str = "model"
    is_unstitched_packet: bool = False
    buy_price_inr: int = Field(default=1499, ge=100)
    stitching_price_inr: int = Field(default=399, ge=0)
    rent_3day_inr: int = Field(default=999, ge=100)
    mrp_inr: int = Field(default=3499, ge=100)
    refundable_deposit_inr: int = Field(default=0, ge=0)
    recommended_model_id: str = "s1"
    primary_image_url: str = "/static/catalog/SV-125.jpg"
    thumb_webp_url: str = "/static/thumbs/catalog/SV-125.webp"
    reference_sheet_4zone_url: str = ""
    dominant_hex: str = "#F0D8C7"
    weave_energy: float = 5.5
    specular_ratio: float = 1.12
    drape_physics_label: str = "Soft Breathable Matte Drape (Zero Metallic Glare)"
    texture_lock_confidence_pct: float = 88.4


class CatalogScanIngestRequestDto(BaseDto):
    """Request DTO to scan 1–4 garment photos, extract 4 AI zones + physics, and persist into `catalog_skus`."""

    sku_id: str = "SV-SCAN-201"
    title: str = "Handloom Mulmul Chikankari Kurta & Palazzo"
    designer: str = "ShaadiVastra Studio Archive"
    shopping_segment: str = "daily_wear"
    gender: str = "Bride"
    garment_type: str = "Daily Kurti"
    vton_category: str = "one-pieces"
    garment_photo_type: str = "model"
    is_unstitched_packet: bool = False
    buy_price_inr: int = Field(default=1599, ge=100, le=500000)
    stitching_price_inr: int = Field(default=399, ge=0, le=50000)
    rent_3day_inr: int = Field(default=799, ge=100, le=500000)
    mrp_inr: int = Field(default=3299, ge=100, le=900000)
    refundable_deposit_inr: int = Field(default=0, ge=0, le=500000)
    recommended_model_id: str = "s1"
    image_urls: list[str] = Field(default_factory=lambda: ["/static/catalog/SV-125.jpg"])
    sizes: list[str] = Field(default_factory=lambda: ["S (36)", "M (38)", "L (40)", "XL (42)"])
    prewarm_model_ids: list[str] = Field(default_factory=lambda: ["s1", "f1"])

    @field_validator("sku_id", "title")
    @classmethod
    def _validate_non_blank(cls, val: str) -> str:
        if StringUtils.is_blank(val):
            raise ValueError("Field cannot be blank")
        return val.strip()


class CatalogScanIngestResponseDto(BaseDto):
    """Response DTO after scanning & indexing a garment into the 6-table SQLite WAL Catalog DB."""

    status: str = "success"
    sku: CatalogSkuDto
    zones_stored: tuple[CatalogMediaZoneDto, ...]
    swatches_indexed: int
    sizes_indexed: int
    prewarmed_tryon_entries: int
    elapsed_ms: float


class TryOnMatrixLookupRequestDto(BaseDto):
    """Request DTO for instant `<2ms` O(1) lookup (or compute-and-cache) in `catalog_tryon_matrix`."""

    sku_id: str = "SV-125"
    model_id: str = "s1"
    garment_zone: str = "one-pieces"
    drape_style: str = "Nivi Classic Drape"
    complexion_tone: str = "original"
    swatch_color: str = "original"


class TryOnMatrixLookupResponseDto(BaseDto):
    """Response DTO for `catalog_tryon_matrix` O(1) lookup."""

    status: str = "success"
    matrix_id: str
    sku_id: str
    model_id: str
    garment_zone: str
    drape_style: str
    base_tryon_image_url: str
    complexion_applied: str
    swatch_applied: str
    engine_used: str
    cache_hit: bool
    elapsed_ms: float


class CatalogDatabaseStatsDto(BaseDto):
    """Telemetry DTO reporting row counts and WAL status across all 6 catalog DB tables."""

    status: str = "success"
    db_path: str
    journal_mode: str
    skus_count: int
    media_zones_count: int
    swatches_count: int
    inventory_sizes_count: int
    body_twins_count: int
    tryon_matrix_count: int
    elapsed_ms: float
