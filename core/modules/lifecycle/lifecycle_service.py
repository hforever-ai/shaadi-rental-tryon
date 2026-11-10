"""Layer 4 (Domain Service): India Wedding Lifecycle Orchestrator (Jodi, Parivaar Poll, B2B Gaddi & Hygiene)."""

from __future__ import annotations

from typing import Any

from core.modules.lifecycle.lifecycle_adapter import LifecyclePipelineAdapter
from core.modules.lifecycle.lifecycle_model import (
    B2BGaddiSheetRequestDto,
    B2BGaddiSheetResponseDto,
    HygienePassportDto,
    JodiCoupleFrameRequestDto,
    JodiCoupleFrameResponseDto,
    ParivaarPollCardRequestDto,
    ParivaarPollCardResponseDto,
)
from core.modules.lifecycle.lifecycle_repository import LifecycleRepository
from core.utils.core_utils import GLOBAL_TELEMETRY, TimeUtils


class LifecycleDomainService:
    """Constructor-injected domain service for Jodi Co-Try-On, Parivaar Poll, B2B Gaddi & Rental Lock."""

    def __init__(
        self,
        *,
        repository: LifecycleRepository | None = None,
        adapter: LifecyclePipelineAdapter | None = None,
    ) -> None:
        self._repo = repository or LifecycleRepository()
        self._adapter = adapter or LifecyclePipelineAdapter(
            project_root=self._repo.project_root,
            outputs_dir=self._repo.outputs_dir,
            models_dir=self._repo.models_dir,
        )

    def create_jodi_couple_frame(
        self,
        request: JodiCoupleFrameRequestDto,
    ) -> JodiCoupleFrameResponseDto:
        """Render a Bride + Groom Royal Mandap Co-Try-On Frame with Chromatic Harmony & Bundle Pricing."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("lifecycle.jodi_frame_total")
        bride_img = self._adapter.load_image_from_url(request.bride_image_url)
        groom_img = self._adapter.load_image_from_url(request.groom_image_url)
        out_url, score_pct, note, combined_rent, savings_inr = self._adapter.build_jodi_frame(
            bride_img,
            groom_img,
            couple_title=request.couple_title,
            venue_lighting_label=request.venue_lighting_label,
            bride_rent_inr=request.bride_rent_inr,
            groom_rent_inr=request.groom_rent_inr,
        )
        elapsed_ms = TimeUtils.elapsed_ms(t0)
        return JodiCoupleFrameResponseDto(
            output_url=out_url,
            harmony_score_pct=score_pct,
            harmony_note=note,
            combined_rent_inr=combined_rent,
            bundle_savings_inr=savings_inr,
            elapsed_ms=elapsed_ms,
        )

    def create_parivaar_poll_card(
        self,
        request: ParivaarPollCardRequestDto,
    ) -> ParivaarPollCardResponseDto:
        """Render a `1080x1350` WhatsApp Family Approval Card with Look A vs Look B and a 4x Zari Loupe."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("lifecycle.parivaar_poll_total")
        look_a = self._adapter.load_image_from_url(request.look_a_image_url)
        look_b = self._adapter.load_image_from_url(request.look_b_image_url)
        out_url = self._adapter.build_parivaar_poll_card(
            look_a,
            look_b,
            title_a=request.title_a,
            title_b=request.title_b,
            rent_inr_a=request.rent_inr_a,
            mrp_inr_a=request.mrp_inr_a,
            rent_inr_b=request.rent_inr_b,
            mrp_inr_b=request.mrp_inr_b,
            family_note=request.family_note,
        )
        wa_url = ParivaarPollCardResponseDto.build_whatsapp_url(
            out_url, request.title_a, request.title_b, request.rent_inr_a, request.rent_inr_b
        )
        elapsed_ms = TimeUtils.elapsed_ms(t0)
        return ParivaarPollCardResponseDto(
            output_url=out_url,
            whatsapp_share_url=wa_url,
            savings_a_inr=max(0, request.mrp_inr_a - request.rent_inr_a),
            savings_b_inr=max(0, request.mrp_inr_b - request.rent_inr_b),
            elapsed_ms=elapsed_ms,
        )

    def create_b2b_gaddi_sheet(
        self,
        request: B2BGaddiSheetRequestDto,
        *,
        uploaded_packet_bytes: bytes | None = None,
    ) -> B2BGaddiSheetResponseDto:
        """Render a `1200x1500` B2B 4-Regional-Drape Wholesale Catalog Sheet from a single folded counter saree."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("lifecycle.b2b_gaddi_sheet_total")
        if uploaded_packet_bytes:
            packet_img = self._adapter.decode_uploaded_bytes(uploaded_packet_bytes)
        else:
            packet_img = self._adapter.load_image_from_url(request.packet_image_url)
        out_url, styles = self._adapter.build_b2b_gaddi_sheet(
            packet_img,
            sku_code=request.sku_code,
            title=request.title,
            wholesale_price_inr=request.wholesale_price_inr,
            moq_pieces=request.moq_pieces,
        )
        elapsed_ms = TimeUtils.elapsed_ms(t0)
        return B2BGaddiSheetResponseDto(
            output_url=out_url,
            sku_code=request.sku_code,
            drapes_rendered=styles,
            elapsed_ms=elapsed_ms,
        )

    def verify_and_issue_hygiene_passport(
        self,
        *,
        booking_id: str,
        design_id: str,
        size: str,
        event_date: str,
        existing_bookings: list[dict[str, Any]] | None = None,
    ) -> HygienePassportDto:
        """Enforce the 7-day (`±3 day`) rental date-collision lock and issue a Digital Hygiene Passport."""
        self._repo.assert_no_rental_date_collision(
            design_id=design_id,
            size=size,
            event_date=event_date,
            existing_bookings=existing_bookings,
        )
        return self._repo.build_hygiene_passport(
            booking_id=booking_id,
            design_id=design_id,
            event_date=event_date,
        )
