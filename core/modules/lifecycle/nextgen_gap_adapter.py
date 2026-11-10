"""Layer 3 (Adapter): Phase 8 Next-Gen India Shaadi Gap-Closure Adapter (US-301, US-302, US-304)."""

from __future__ import annotations

from typing import Any
from PIL import Image

from core.modules.lifecycle.lifecycle_adapter import LifecyclePipelineAdapter
from core.steps.step2_saree_reconstruction.nextgen_gap_compositor import (
    analyze_skin_undertone_and_match,
    apply_indian_complexion_and_swatch_preview,
    render_masterji_fitting_slip,
    render_shaadi_trunk_storyboard,
)


class NextGenGapAdapter(LifecyclePipelineAdapter):
    """Adapter bridging Masterji Fitting Slip, 4-Ceremony Shaadi Trunk & Undertone Matchmaker CV engines."""

    _TRUNK_DEFAULTS = {
        "Bride": (
            "/static/catalog/SV-107.jpg",
            "/static/catalog/SV-106.jpg",
            "/static/catalog/SV-108.jpg",
            "/static/catalog/SV-102.jpg",
        ),
        "Groom": (
            "/static/catalog/SV-109.jpg",
            "/static/catalog/SV-105.jpg",
            "/static/catalog/SV-113.jpg",
            "/static/catalog/SV-101.jpg",
        ),
    }

    def build_masterji_fitting_slip(
        self,
        base_img: Image.Image,
        *,
        gender: str,
        height_cm: int,
        heel_inches: float,
        fit_preference: str,
        blouse_cut: str,
        sleeve_length: str,
        midriff_coverage: str,
        standard_size: str = "Auto",
        custom_chest_in: float | None = None,
        custom_waist_in: float | None = None,
    ) -> tuple[str, dict[str, Any]]:
        """Render and save a `1200x900` Masterji Tailoring & Blouse-Cut Blueprint Sheet (`US-301`)."""
        kp = (
            self._img_sig(base_img), gender, height_cm, heel_inches, fit_preference,
            blouse_cut, sleeve_length, midriff_coverage, standard_size, custom_chest_in, custom_waist_in,
        )
        def _run() -> tuple[str, dict[str, Any]]:
            slip_img, meta = render_masterji_fitting_slip(
                base_img,
                gender=gender,
                height_cm=height_cm,
                heel_inches=heel_inches,
                fit_preference=fit_preference,
                blouse_cut=blouse_cut,
                sleeve_length=sleeve_length,
                midriff_coverage=midriff_coverage,
                standard_size=standard_size,
                custom_chest_in=custom_chest_in,
                custom_waist_in=custom_waist_in,
            )
            return self._save_jpeg(slip_img, "masterji_slip"), meta
        return self._cached_cv("masterji_slip", kp, _run)

    def build_shaadi_trunk_storyboard(
        self,
        *,
        role: str,
        haldi_url: str,
        mehendi_url: str,
        sangeet_url: str,
        wedding_url: str,
        trunk_title: str,
        rents_inr: tuple[int, int, int, int],
    ) -> tuple[str, tuple[str, ...], int, int, int]:
        """Render and save a `1440x960` 4-Ceremony Complete Shaadi Trunk Storyboard (`US-302`)."""
        key = "Groom" if role.strip().lower() == "groom" else "Bride"
        d_h, d_m, d_s, d_w = self._TRUNK_DEFAULTS[key]
        kp = (key, haldi_url or d_h, mehendi_url or d_m, sangeet_url or d_s, wedding_url or d_w, trunk_title, rents_inr)
        def _run() -> tuple[str, tuple[str, ...], int, int, int]:
            img_h = self.load_image_from_url(haldi_url or d_h)
            img_m = self.load_image_from_url(mehendi_url or d_m)
            img_s = self.load_image_from_url(sangeet_url or d_s)
            img_w = self.load_image_from_url(wedding_url or d_w)
            board_img, labels, indiv_total, bundle_rent, savings_inr = render_shaadi_trunk_storyboard(
                img_h, img_m, img_s, img_w, role=key, trunk_title=trunk_title, rents_inr=rents_inr
            )
            return self._save_jpeg(board_img, f"shaadi_trunk_{key.lower()}"), labels, indiv_total, bundle_rent, savings_inr
        return self._cached_cv("shaadi_trunk", kp, _run)

    def analyze_undertone_match(
        self,
        person_img: Image.Image,
        *,
        gender: str,
        ceremony_time: str,
    ) -> dict[str, Any]:
        """Run deterministic CV skin undertone analysis and return top 3 ceremony SKUs (`US-304`)."""
        kp = (self._img_sig(person_img), gender, ceremony_time)
        return self._cached_cv(
            "undertone", kp,
            lambda: analyze_skin_undertone_and_match(person_img, gender=gender, ceremony_time=ceremony_time),
        )

    def build_daily_retail_preview(
        self,
        image_url: str,
        *,
        complexion_tone: str,
        swatch_color: str,
        garment_zone: str,
    ) -> tuple[str, str, str]:
        """Render and save an Indian Complexion & 5-Color Retail Swatch preview (`US-306`)."""
        kp = (image_url, complexion_tone, swatch_color, garment_zone)
        def _run() -> tuple[str, str, str]:
            base_img = self.load_image_from_url(image_url)
            out_img, c_label, s_label = apply_indian_complexion_and_swatch_preview(
                base_img, complexion_tone=complexion_tone, swatch_color=swatch_color, garment_zone=garment_zone
            )
            return self._save_jpeg(out_img, "daily_retail_preview"), c_label, s_label
        return self._cached_cv("daily_retail_preview", kp, _run)

    def build_multi_photo_reference_sheet(
        self,
        image_urls: list[str],
        *,
        design_id: str = "SV-125",
        scan_mode: str = "catalog_multi_zone",
    ) -> tuple[str, dict[str, Any]]:
        """Render and save a 1360x920 4-Zone Multi-Photo AI Reference Sheet (`US-307`)."""
        from core.steps.step2_saree_reconstruction.multi_photo_reference_engine import (
            compose_multi_photo_reference_sheet,
        )
        eff_urls = tuple((image_urls or ["/static/catalog/SV-125.jpg"])[:4])
        kp = (eff_urls, design_id, scan_mode)
        def _run() -> tuple[str, dict[str, Any]]:
            imgs = [self.load_image_from_url(u) for u in eff_urls]
            sheet_img, meta = compose_multi_photo_reference_sheet(imgs, design_id=design_id, scan_mode=scan_mode)
            return self._save_jpeg(sheet_img, "multi_photo_ref"), meta
        return self._cached_cv("multi_photo_ref", kp, _run)
