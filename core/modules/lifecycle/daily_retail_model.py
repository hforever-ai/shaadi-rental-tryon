"""Layer 1 (Model): Phase 12 Daily Retail, Multi-Generation & Indian Complexion DTOs (`US-306`)."""

from __future__ import annotations
from pydantic import field_validator
from core.utils.core_utils import BaseDto, StringUtils


class DailyRetailPreviewRequestDto(BaseDto):
    """Request DTO for 365-Day Daily Retail Buy/Stitch, Indian Complexion & 5-Color Swatch Preview (`US-306`)."""
    image_url: str = "/static/models/model_female_1.jpg"
    design_id: str = "SV-125"
    complexion_tone: str = "original"
    swatch_color: str = "original"
    garment_zone: str = "one-pieces"
    purchase_mode: str = "buy_stitched"

    @field_validator("image_url")
    @classmethod
    def _validate_image_url(cls, val: str) -> str:
        if StringUtils.is_blank(val):
            raise ValueError("image_url cannot be empty")
        return val.strip()


class DailyRetailPreviewResponseDto(BaseDto):
    """Response DTO for 365-Day Daily Retail Buy/Stitch, Indian Complexion & 5-Color Swatch Preview (`US-306`)."""
    status: str = "success"
    output_url: str
    design_id: str
    recommended_model_id: str
    complexion_applied: str
    swatch_applied: str
    garment_zone: str
    purchase_mode: str
    final_payable_inr: int
    deposit_inr: int
    price_breakdown_label: str
    elapsed_ms: float


class MultiPhotoReferenceRequestDto(BaseDto):
    """Request DTO for 4-Zone Multi-Photo Product Scan & Catalog AI Conditioning Sheet (`US-307`)."""
    design_id: str = "SV-125"
    image_urls: list[str] = ["/static/catalog/SV-125.jpg"]
    scan_mode: str = "catalog_multi_zone"


class MultiPhotoReferenceResponseDto(BaseDto):
    """Response DTO for 4-Zone Multi-Photo Product Scan & Catalog AI Conditioning Sheet (`US-307`)."""
    status: str = "success"
    output_url: str
    design_id: str
    scan_mode: str
    num_input_photos: int
    zones_extracted: list[str]
    dominant_hex: str
    weave_energy: float
    specular_ratio: float
    drape_physics_label: str
    texture_lock_confidence_pct: float
    elapsed_ms: float
