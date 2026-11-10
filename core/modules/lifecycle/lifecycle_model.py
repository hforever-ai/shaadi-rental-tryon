"""Layer 1 (Model): Strict Frozen DTOs for Jodi, Parivaar Poll, B2B Gaddi, Zari Reel, Baraat & Hygiene."""

from __future__ import annotations

from urllib.parse import quote
from pydantic import Field, field_validator
from core.modules.lifecycle.nextgen_gap_model import (  # noqa: F401
    MasterjiFittingSlipRequestDto, MasterjiFittingSlipResponseDto,
    RentalTimelineQuoteRequestDto, RentalTimelineQuoteResponseDto,
    ShaadiTrunkStoryboardRequestDto, ShaadiTrunkStoryboardResponseDto,
    SkinUndertoneMatchRequestDto, SkinUndertoneMatchResponseDto, UndertoneMatchedSkuDto,
)
from core.utils.core_utils import BaseDto, StringUtils


class JodiCoupleFrameRequestDto(BaseDto):
    """Request DTO for generating a side-by-side Royal Mandap Bride + Groom Co-Try-On frame."""
    bride_image_url: str
    groom_image_url: str
    couple_title: str = "Shubh Vivah Royal Jodi Frame"
    venue_lighting_label: str = "Royal Warm Mandap (2700K)"
    bride_rent_inr: int = Field(default=4200, ge=500, le=200000)
    groom_rent_inr: int = Field(default=3800, ge=500, le=200000)

    @field_validator("bride_image_url", "groom_image_url")
    @classmethod
    def _validate_non_blank_url(cls, val: str) -> str:
        if StringUtils.is_blank(val):
            raise ValueError("Image URL cannot be empty")
        return val.strip()


class JodiCoupleFrameResponseDto(BaseDto):
    """Response DTO for a rendered Jodi Couple Co-Try-On Frame."""
    status: str = "success"
    output_url: str
    harmony_score_pct: float
    harmony_note: str
    combined_rent_inr: int
    bundle_savings_inr: int
    elapsed_ms: float


class ParivaarPollCardRequestDto(BaseDto):
    """Request DTO for generating a `1080x1350` WhatsApp Family Approval Poll card with a 4x Zari Loupe."""
    look_a_image_url: str
    look_b_image_url: str
    title_a: str = "Look A: Royal Banarasi Ensemble"
    title_b: str = "Look B: Couture Bridal Ensemble"
    rent_inr_a: int = Field(default=3600, ge=300, le=250000)
    mrp_inr_a: int = Field(default=38000, ge=1000, le=900000)
    rent_inr_b: int = Field(default=4200, ge=300, le=250000)
    mrp_inr_b: int = Field(default=45000, ge=1000, le=900000)
    family_note: str = "Family Poll: Reply 1 for Look A or 2 for Look B!"

    @field_validator("look_a_image_url", "look_b_image_url")
    @classmethod
    def _validate_urls(cls, val: str) -> str:
        if StringUtils.is_blank(val):
            raise ValueError("Look image URL cannot be empty")
        return val.strip()


class ParivaarPollCardResponseDto(BaseDto):
    """Response DTO for a rendered WhatsApp Parivaar Approval Poll card."""
    status: str = "success"
    output_url: str
    whatsapp_share_url: str
    loupe_zoom_factor: float = 4.0
    savings_a_inr: int
    savings_b_inr: int
    elapsed_ms: float

    @staticmethod
    def build_whatsapp_url(card_url: str, title_a: str, title_b: str, rent_a: int, rent_b: int) -> str:
        msg = (
            f"Namaste Parivaar! Help us choose for the wedding on ShaadiVastra:\n"
            f"1) {title_a} (3-Day Rent Rs.{rent_a:,})\n"
            f"2) {title_b} (3-Day Rent Rs.{rent_b:,})\n"
            f"Poll Card: https://shaadivastra.aarambhax.in{card_url}"
        )
        return f"https://wa.me/?text={quote(msg)}"


class B2BGaddiSheetRequestDto(BaseDto):
    """Request DTO for generating a B2B 4-Drape Wholesale Catalog Sheet from a single folded counter saree."""
    packet_image_url: str = "/static/catalog/SV-117.jpg"
    sku_code: str = "SV-GADDI-117"
    title: str = "Surat / Banaras Zari Counter Saree"
    wholesale_price_inr: int = Field(default=2450, ge=250, le=500000)
    moq_pieces: int = Field(default=4, ge=1, le=500)


class B2BGaddiSheetResponseDto(BaseDto):
    """Response DTO for a rendered B2B 4-Drape Wholesale Catalog Sheet."""
    status: str = "success"
    output_url: str
    sku_code: str
    drapes_rendered: tuple[str, ...]
    unchanged_fabric_verified: bool = True
    elapsed_ms: float


class HygienePassportDto(BaseDto):
    """Digital 6-Stage Medical-Grade Steam + UV-C + Ozone Sanitization Certificate for Rental Trust."""
    certificate_id: str
    protocol: str = "6-Stage Medical-Grade Steam + UV-C + Ozone Chamber"
    temperature_celsius: int = 135
    uvc_wavelength_nm: int = 254
    tamper_seal_code: str
    verified_safe_for_skin: bool = True


class ZariShimmerReelRequestDto(BaseDto):
    """Request DTO for generating a 10-frame looping Zari-Shimmer & Pallu-Sway GIF + 4-Phase Storyboard."""
    base_image_url: str = "/static/models/model_female_4.jpg"
    num_frames: int = Field(default=10, ge=4, le=16)
    duration_ms: int = Field(default=120, ge=60, le=300)


class ZariShimmerReelResponseDto(BaseDto):
    """Response DTO for a rendered Zari-Shimmer & Pallu-Sway Motion Micro-Reel."""
    status: str = "success"
    reel_gif_url: str
    storyboard_url: str
    num_frames: int
    peak_sparkle_gain_pct: float
    identity_locked: bool = True
    elapsed_ms: float


class BaraatFamilyFrameRequestDto(BaseDto):
    """Request DTO for a 4-Person Parivaar/Baraat Family Theme Coordinator Frame (Bride, Groom, Woman, Kid)."""
    bride_image_url: str = "/static/models/model_female_4.jpg"
    groom_image_url: str = "/static/models/model_male_2.jpg"
    family_woman_image_url: str = "/static/models/model_female_1.jpg"
    kid_image_url: str = "/static/models/model_kid_girl_1.jpg"
    family_title: str = "Shubh Vivah Royal Parivaar & Baraat Frame"
    rents_inr: tuple[int, int, int, int] = (4999, 4299, 3499, 1999)


class BaraatFamilyFrameResponseDto(BaseDto):
    """Response DTO for a rendered 4-Person Parivaar/Baraat Family Coordinator Frame."""
    status: str = "success"
    output_url: str
    harmony_score_pct: float
    palette_note: str
    combined_rent_inr: int
    family_savings_inr: int
    elapsed_ms: float
