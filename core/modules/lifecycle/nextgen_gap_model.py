"""Layer 1 (Model): Phase 8 Next-Gen India Shaadi Gap-Closure DTOs (US-301 to US-305)."""

from __future__ import annotations
from pydantic import Field, field_validator
from core.utils.core_utils import BaseDto, StringUtils

class MasterjiFittingSlipRequestDto(BaseDto):
    """Request DTO for AI Masterji Sizing, Heel-Height & Blouse/Choli Customizer (`US-301`)."""
    base_image_url: str = "/static/models/model_female_4.jpg"
    gender: str = "Bride"
    height_cm: int = Field(default=163, ge=100, le=215)
    heel_inches: float = Field(default=3.0, ge=0.0, le=6.0)
    standard_size: str = "Auto"
    custom_chest_in: float | None = Field(default=None, ge=20.0, le=60.0)
    custom_waist_in: float | None = Field(default=None, ge=18.0, le=56.0)
    fit_preference: str = "Comfort Fit (+1.5 in Margin)"
    blouse_cut: str = "Sweetheart Bridal Cut"
    sleeve_length: str = "Elbow Zardosi Sleeve (11 in)"
    midriff_coverage: str = "Classic Half-Saree Coverage"
    reversible_margin_note: str = "100% Reversible Kachha-Tanka — Zero Permanent Cutting"

    @field_validator("base_image_url")
    @classmethod
    def _validate_base_url(cls, val: str) -> str:
        if StringUtils.is_blank(val):
            raise ValueError("base_image_url cannot be empty")
        return val.strip()

class MasterjiFittingSlipResponseDto(BaseDto):
    """Response DTO for a rendered 1200x900 Masterji Tailoring & Blouse-Cut Blueprint Card (`US-301`)."""
    status: str = "success"
    output_url: str
    recommended_size: str
    measurement_source: str = "ESTIMATED_SIZE_GUIDE_VERIFY_AT_TRIAL"
    chest_bust_in: float
    waist_in: float
    hip_in: float
    shoulder_in: float
    blouse_choli_length_in: float
    floor_skirt_length_with_heels_in: float
    reversible_margin_in: float = 2.0
    blouse_cut: str
    sleeve_length: str
    midriff_coverage: str
    masterji_summary: str
    elapsed_ms: float

class ShaadiTrunkStoryboardRequestDto(BaseDto):
    """Request DTO for a 4-Ceremony Complete Shaadi Trunk Storyboard (`US-302`)."""
    role: str = "Bride"
    haldi_image_url: str = ""
    mehendi_image_url: str = ""
    sangeet_image_url: str = ""
    wedding_image_url: str = ""
    trunk_title: str = "Complete 4-Ceremony Shaadi Trunk (25% Full-Wedding Bundle Off)"
    rents_inr: tuple[int, int, int, int] = (2499, 3999, 4499, 5999)

class ShaadiTrunkStoryboardResponseDto(BaseDto):
    """Response DTO for a rendered 1440x960 4-Ceremony Shaadi Trunk Storyboard (`US-302`)."""
    status: str = "success"
    output_url: str
    role: str
    ceremonies_rendered: tuple[str, ...]
    individual_total_inr: int
    trunk_bundle_rent_inr: int
    trunk_savings_inr: int
    elapsed_ms: float

class RentalTimelineQuoteRequestDto(BaseDto):
    """Request DTO for Fear-Free 3-Day Advance Trial Timeline & ₹299 Stain/Zari Waiver (`US-303`)."""
    design_id: str = "SV-101"
    size: str = "M"
    event_date: str = "2026-11-28"
    rent_price_inr: int = Field(default=4499, ge=300, le=500000)
    base_deposit_inr: int = Field(default=8000, ge=0, le=500000)
    opt_in_stain_protection_waiver: bool = True
    heel_inches: float = Field(default=2.5, ge=0.0, le=6.0)

class RentalTimelineQuoteResponseDto(BaseDto):
    """Response DTO for Fear-Free 3-Day Advance Trial Timeline & ₹299 Zari/Stain Waiver (`US-303`)."""
    status: str = "success"
    design_id: str
    size: str
    is_available: bool
    conflict_reason: str = ""
    dispatch_date: str
    doorstep_trial_delivery_date: str
    free_alteration_buffer_date: str
    event_date: str
    return_pickup_date: str
    waiver_fee_inr: int
    base_deposit_inr: int
    effective_refundable_deposit_inr: int
    deposit_saved_inr: int
    damage_coverage_limit_inr: int
    timeline_summary: str

class UndertoneMatchedSkuDto(BaseDto):
    """Single recommended catalog SKU matched to customer's skin undertone & ceremony light (`US-304`)."""
    sku_id: str
    title: str
    image_url: str
    rent_price_inr: int
    match_score_pct: float
    why_it_glows: str

class SkinUndertoneMatchRequestDto(BaseDto):
    """Request DTO for Deterministic CV Skin-Undertone & Ceremony Color Matchmaker (`US-304`)."""
    person_image_url: str = "/static/models/model_female_4.jpg"
    gender: str = "Bride"
    ceremony_time: str = "Night (Sangeet / Muhurtham / Reception)"

    @field_validator("person_image_url")
    @classmethod
    def _validate_person_url(cls, val: str) -> str:
        if StringUtils.is_blank(val):
            raise ValueError("person_image_url cannot be empty")
        return val.strip()

class SkinUndertoneMatchResponseDto(BaseDto):
    """Response DTO for Deterministic CV Skin-Undertone & Ceremony Color Matchmaker (`US-304`)."""
    status: str = "success"
    undertone_label: str
    undertone_hex: str
    ceremony_time: str
    styling_guidance: str
    avoid_palette_note: str
    recommended_skus: tuple[UndertoneMatchedSkuDto, ...]
    elapsed_ms: float

class QualityFeedbackRequestDto(BaseDto):
    """Request DTO for Customer Try-On / Fit Quality Issue Telemetry (`US-305`)."""
    image_url: str = "/static/models/model_female_4.jpg"
    design_id: str = "SV-102"
    model_id: str = "f4"
    issue_type: str = "fit_or_drape"
    notes: str = ""

class QualityFeedbackResponseDto(BaseDto):
    """Response DTO for Customer Try-On / Fit Quality Issue Telemetry (`US-305`)."""
    status: str = "success"
    ticket_id: str
    recorded: bool = True
    message: str
