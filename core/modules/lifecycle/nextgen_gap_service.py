"""Layer 4 (Domain Service): Phase 8 Next-Gen India Shaadi Gap-Closure Orchestrator (US-301 to US-304)."""

from __future__ import annotations

from core.catalog import get_outfit_by_id
from core.modules.lifecycle.daily_retail_model import (
    DailyRetailPreviewRequestDto,
    DailyRetailPreviewResponseDto,
    MultiPhotoReferenceRequestDto,
    MultiPhotoReferenceResponseDto,
)
from core.modules.lifecycle.lifecycle_repository import LifecycleRepository
from core.modules.lifecycle.nextgen_gap_adapter import NextGenGapAdapter
from core.modules.lifecycle.nextgen_gap_model import (
    MasterjiFittingSlipRequestDto,
    MasterjiFittingSlipResponseDto,
    QualityFeedbackRequestDto,
    QualityFeedbackResponseDto,
    RentalTimelineQuoteRequestDto,
    RentalTimelineQuoteResponseDto,
    ShaadiTrunkStoryboardRequestDto,
    ShaadiTrunkStoryboardResponseDto,
    SkinUndertoneMatchRequestDto,
    SkinUndertoneMatchResponseDto,
    UndertoneMatchedSkuDto,
)
from core.pipeline_orchestrator import enforce_garment_category
from core.utils.core_utils import GLOBAL_TELEMETRY, TimeUtils


class NextGenGapDomainService:
    """Constructor-injected domain service for Masterji Slip, 4-Ceremony Trunk, Timeline Quote & Undertone Match."""

    def __init__(
        self,
        *,
        repository: LifecycleRepository | None = None,
        adapter: NextGenGapAdapter | None = None,
    ) -> None:
        self._repo = repository or LifecycleRepository()
        self._adapter = adapter or NextGenGapAdapter(
            project_root=self._repo.project_root,
            outputs_dir=self._repo.outputs_dir,
            models_dir=self._repo.models_dir,
        )

    def create_masterji_fitting_slip(
        self,
        request: MasterjiFittingSlipRequestDto,
    ) -> MasterjiFittingSlipResponseDto:
        """Render a `1200x900` Masterji Tailoring & Blouse-Cut Blueprint Sheet (`US-301`)."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("lifecycle.masterji_slip_total")
        base_img = self._adapter.load_image_from_url(request.base_image_url)
        out_url, meta = self._adapter.build_masterji_fitting_slip(
            base_img,
            gender=request.gender,
            height_cm=request.height_cm,
            heel_inches=request.heel_inches,
            fit_preference=request.fit_preference,
            blouse_cut=request.blouse_cut,
            sleeve_length=request.sleeve_length,
            midriff_coverage=request.midriff_coverage,
            standard_size=request.standard_size,
            custom_chest_in=request.custom_chest_in,
            custom_waist_in=request.custom_waist_in,
        )
        elapsed_ms = TimeUtils.elapsed_ms(t0)
        return MasterjiFittingSlipResponseDto(
            output_url=out_url,
            recommended_size=meta["recommended_size"],
            chest_bust_in=meta["chest_bust_in"],
            waist_in=meta["waist_in"],
            hip_in=meta["hip_in"],
            shoulder_in=meta["shoulder_in"],
            blouse_choli_length_in=meta["blouse_choli_length_in"],
            floor_skirt_length_with_heels_in=meta["floor_skirt_length_with_heels_in"],
            reversible_margin_in=meta["reversible_margin_in"],
            blouse_cut=request.blouse_cut,
            sleeve_length=request.sleeve_length,
            midriff_coverage=request.midriff_coverage,
            masterji_summary=meta["masterji_summary"],
            elapsed_ms=elapsed_ms,
            measurement_source=meta.get("measurement_source", "ESTIMATED_SIZE_GUIDE_VERIFY_AT_TRIAL"),
        )

    def create_shaadi_trunk_storyboard(
        self,
        request: ShaadiTrunkStoryboardRequestDto,
    ) -> ShaadiTrunkStoryboardResponseDto:
        """Render a `1440x960` 4-Ceremony Complete Shaadi Trunk Storyboard (`US-302`)."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("lifecycle.shaadi_trunk_total")
        out_url, labels, indiv_total, bundle_rent, savings_inr = self._adapter.build_shaadi_trunk_storyboard(
            role=request.role,
            haldi_url=request.haldi_image_url,
            mehendi_url=request.mehendi_image_url,
            sangeet_url=request.sangeet_image_url,
            wedding_url=request.wedding_image_url,
            trunk_title=request.trunk_title,
            rents_inr=request.rents_inr,
        )
        elapsed_ms = TimeUtils.elapsed_ms(t0)
        norm_role = "Groom" if request.role.strip().lower() == "groom" else "Bride"
        return ShaadiTrunkStoryboardResponseDto(
            output_url=out_url,
            role=norm_role,
            ceremonies_rendered=labels,
            individual_total_inr=indiv_total,
            trunk_bundle_rent_inr=bundle_rent,
            trunk_savings_inr=savings_inr,
            elapsed_ms=elapsed_ms,
        )

    def quote_rental_timeline_and_waiver(
        self,
        request: RentalTimelineQuoteRequestDto,
    ) -> RentalTimelineQuoteResponseDto:
        """Compute 3-Day Advance Trial Delivery Timeline & ₹299 Stain Protection Waiver (`US-303`)."""
        GLOBAL_TELEMETRY.increment_counter("lifecycle.rental_timeline_quote_total")
        return self._repo.compute_rental_timeline_and_waiver(request)

    def match_skin_undertone_and_ceremony(
        self,
        request: SkinUndertoneMatchRequestDto,
    ) -> SkinUndertoneMatchResponseDto:
        """Analyze Indian skin undertone & recommend top 3 ceremony-matched SKUs (`US-304`)."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("lifecycle.undertone_match_total")
        person_img = self._adapter.load_image_from_url(request.person_image_url)
        res = self._adapter.analyze_undertone_match(
            person_img,
            gender=request.gender,
            ceremony_time=request.ceremony_time,
        )
        skus = tuple(
            UndertoneMatchedSkuDto(
                sku_id=sku_id,
                title=title,
                image_url=img_url,
                rent_price_inr=rent_inr,
                match_score_pct=score_pct,
                why_it_glows=why,
            )
            for sku_id, title, img_url, rent_inr, score_pct, why in res["recommended_skus"]
        )
        elapsed_ms = TimeUtils.elapsed_ms(t0)
        return SkinUndertoneMatchResponseDto(
            undertone_label=res["undertone_label"],
            undertone_hex=res["undertone_hex"],
            ceremony_time=request.ceremony_time,
            styling_guidance=res["styling_guidance"],
            avoid_palette_note=res["avoid_palette_note"],
            recommended_skus=skus,
            elapsed_ms=elapsed_ms,
        )

    def record_quality_feedback(
        self,
        request: QualityFeedbackRequestDto,
    ) -> QualityFeedbackResponseDto:
        """Record user Try-On / Fit quality report for continuous CV telemetry (`US-305`)."""
        GLOBAL_TELEMETRY.increment_counter("lifecycle.quality_feedback_total")
        ticket_seed = f"{request.design_id}:{request.model_id}:{request.issue_type}:{request.image_url}"
        short_hash = abs(hash(ticket_seed)) % 900000 + 100000
        ticket_id = f"QF-{short_hash}"
        return QualityFeedbackResponseDto(
            ticket_id=ticket_id,
            recorded=True,
            message=f"Quality report {ticket_id} logged for {request.design_id} ({request.issue_type}).",
        )

    def create_daily_retail_preview(
        self,
        request: DailyRetailPreviewRequestDto,
    ) -> DailyRetailPreviewResponseDto:
        """Render Indian Complexion + 5-Color Retail Swatch preview and compute Buy/Stitch/Rent pricing (`US-306`)."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("lifecycle.daily_retail_preview_total")
        sku = get_outfit_by_id(request.design_id) or get_outfit_by_id("SV-125") or {}
        eff_zone = enforce_garment_category(request.design_id, sku.get("garment_photo_type", "model"), request.garment_zone)
        out_url, c_label, s_label = self._adapter.build_daily_retail_preview(
            request.image_url,
            complexion_tone=request.complexion_tone,
            swatch_color=request.swatch_color,
            garment_zone=eff_zone,
        )
        buy_inr = int(sku.get("buy_price", 1499))
        stitch_inr = int(sku.get("stitching_price", 349))
        rent_inr = int(sku.get("rent_price", 599))
        pm = (request.purchase_mode or "buy_stitched").strip().lower()
        if pm == "buy_unstitched":
            payable = buy_inr
            dep = 0
            label = f"Buy Unstitched Fabric: Rs.{buy_inr:,} (Zero Deposit)"
        elif pm == "buy_ready":
            payable = buy_inr
            dep = 0
            label = f"Buy Ready-to-Wear: Rs.{buy_inr:,} (Zero Deposit)"
        elif pm == "rent_trial":
            dep = int(sku.get("deposit", 1500))
            payable = rent_inr + dep
            label = f"3-Day Rental: Rs.{rent_inr:,} + Refundable Deposit Rs.{dep:,}"
        else:
            pm = "buy_stitched"
            payable = buy_inr + stitch_inr
            dep = 0
            label = f"Buy + Masterji Custom Stitching: Rs.{buy_inr:,} + Rs.{stitch_inr:,} = Rs.{payable:,} (Zero Deposit)"
        return DailyRetailPreviewResponseDto(
            output_url=out_url,
            design_id=sku.get("id", request.design_id),
            recommended_model_id=sku.get("recommended_model_id", "f1"),
            complexion_applied=c_label,
            swatch_applied=s_label,
            garment_zone=eff_zone,
            purchase_mode=pm,
            final_payable_inr=payable,
            deposit_inr=dep,
            price_breakdown_label=label,
            elapsed_ms=TimeUtils.elapsed_ms(t0),
        )

    def create_multi_photo_reference_sheet(
        self,
        request: MultiPhotoReferenceRequestDto,
    ) -> MultiPhotoReferenceResponseDto:
        """Render 4-Zone Multi-Photo Product Scan & Catalog AI Conditioning Sheet (`US-307`)."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("lifecycle.multi_photo_reference_total")
        sku = get_outfit_by_id(request.design_id) or {}
        urls = list(request.image_urls) if request.image_urls else [sku.get("image_url", "/static/catalog/SV-125.jpg")]
        out_url, meta = self._adapter.build_multi_photo_reference_sheet(
            urls,
            design_id=request.design_id,
            scan_mode=request.scan_mode,
        )
        return MultiPhotoReferenceResponseDto(
            output_url=out_url,
            design_id=meta["design_id"],
            scan_mode=meta["scan_mode"],
            num_input_photos=meta["num_input_photos"],
            zones_extracted=meta["zones_extracted"],
            dominant_hex=meta["dominant_hex"],
            weave_energy=meta["weave_energy"],
            specular_ratio=meta["specular_ratio"],
            drape_physics_label=meta["drape_physics_label"],
            texture_lock_confidence_pct=meta["texture_lock_confidence_pct"],
            elapsed_ms=TimeUtils.elapsed_ms(t0),
        )
