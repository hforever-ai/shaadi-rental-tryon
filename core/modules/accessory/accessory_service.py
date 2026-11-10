"""Layer 4 (Domain Service): Complete Shaadi Ensemble, Jewellery, Eyewear, Safa & Relighting Orchestrator."""

from __future__ import annotations

from typing import Any, Sequence

from PIL import Image

from core.modules.accessory.accessory_adapter import AccessoryPipelineAdapter
from core.modules.accessory.accessory_model import (
    AccessoryCategory,
    AccessoryPresetDto,
    EnsembleLayerRequestDto,
    EnsembleLayerResponseDto,
    VenueLightingMode,
)
from core.modules.accessory.accessory_repository import AccessoryRepository
from core.utils.core_utils import GLOBAL_TELEMETRY, StringUtils, TimeUtils

_Z_ORDER_PRIORITY: dict[AccessoryCategory, int] = {
    AccessoryCategory.WAIST_BELT: 8,
    AccessoryCategory.NECKLACE: 10,
    AccessoryCategory.JEWELLERY_SET: 20,
    AccessoryCategory.HEADBAND: 25,
    AccessoryCategory.EARRINGS: 30,
    AccessoryCategory.NOSE_RING: 35,
    AccessoryCategory.SAFA_TURBAN: 40,
    AccessoryCategory.EYEWEAR: 50,
    AccessoryCategory.POTLI_BAG: 60,
}

_PATH_TO_MODEL_ID: dict[str, str] = {
    "model_female_1": "f1",
    "model_female_2": "f2",
    "model_female_3": "f3",
    "model_female_4": "f4",
    "model_male_1": "m1",
    "model_male_2": "m2",
    "model_male_3": "m3",
    "model_male_4": "m4",
    "model_kid_girl_1": "k1",
    "model_kid_girl_2": "k3",
    "model_kid_boy_1": "k2",
    "model_kid_1": "k1",
    "model_kid_2": "k2",
    "model_kid_3": "k3",
}


class AccessoryDomainService:
    """Constructor-injected domain service for Complete Shaadi Ensemble & Accessory layering."""

    def __init__(
        self,
        *,
        repository: AccessoryRepository | None = None,
        adapter: AccessoryPipelineAdapter | None = None,
    ) -> None:
        self._repo = repository or AccessoryRepository()
        self._adapter = adapter or AccessoryPipelineAdapter(
            project_root=self._repo.project_root,
            outputs_dir=self._repo.outputs_dir,
        )

    @staticmethod
    def resolve_model_id(
        *,
        explicit_model_id: str | None = None,
        preset_model_path: str | None = None,
    ) -> str:
        """Resolve canonical studio `model_id` (`f1..k3`) from either explicit ID or `/static/models/...` path."""
        for candidate in (explicit_model_id, preset_model_path):
            if not StringUtils.is_blank(candidate):
                clean = candidate.split("?")[0].strip().lower()
                if clean in {"f1", "f2", "f3", "f4", "m1", "m2", "m3", "m4", "k1", "k2", "k3"}:
                    return clean
                for stem, mid in _PATH_TO_MODEL_ID.items():
                    if stem in clean:
                        return mid
        if not StringUtils.is_blank(explicit_model_id):
            return explicit_model_id.strip()
        return "custom_user"

    def get_catalog_manifest(
        self,
        *,
        category: AccessoryCategory | None = None,
        model_area: str | None = None,
    ) -> dict[str, Any]:
        """Return all curated accessory presets and venue lighting modes for Studio UI bootstrap."""
        presets = self._repo.list_accessory_presets(category=category, model_area=model_area)
        lighting_modes = self._repo.list_venue_lighting_profiles()
        return {
            "reference_ipd_mm": 63.0,
            "presets": [p.model_dump(mode="json") for p in presets],
            "venue_lighting_modes": [m.model_dump(mode="json") for m in lighting_modes],
        }

    def apply_ensemble_to_pil_image(
        self,
        base_img: Image.Image,
        *,
        model_id: str = "f4",
        preset_accessory_ids: Sequence[str] = (),
        venue_lighting: VenueLightingMode = VenueLightingMode.SHOWROOM_NEUTRAL,
        custom_accessory_category: AccessoryCategory = AccessoryCategory.JEWELLERY_SET,
        custom_image_bytes: bytes | None = None,
    ) -> tuple[Image.Image, tuple[str, ...]]:
        """Step 5 Unified Pipeline entry-point: composite ensemble accessories & venue lighting in memory."""
        if self._repo.has_static_landmarks(model_id):
            landmarks = self._repo.get_model_landmarks(model_id)
        else:
            landmarks = self._adapter.resolve_dynamic_landmarks(
                base_img,
                model_id=StringUtils.default_if_blank(model_id, "custom_user"),
            )

        presets: list[AccessoryPresetDto] = []
        for pid in preset_accessory_ids:
            if not StringUtils.is_blank(pid):
                presets.append(self._repo.get_accessory_preset_by_id(pid.strip()))
        presets.sort(key=lambda p: _Z_ORDER_PRIORITY.get(p.category, 50))

        custom_img = (
            self._adapter.decode_uploaded_image(custom_image_bytes)
            if custom_image_bytes
            else None
        )
        lighting_profile = self._repo.get_venue_lighting_profile(venue_lighting)
        return self._adapter.render_ensemble_image(
            base_img,
            landmarks,
            presets=presets,
            custom_img=custom_img,
            custom_category=custom_accessory_category,
            lighting_profile=lighting_profile,
        )

    def apply_ensemble_layers(
        self,
        request: EnsembleLayerRequestDto,
        *,
        custom_image_bytes: bytes | None = None,
    ) -> EnsembleLayerResponseDto:
        """Stack curated accessory presets, optional custom scan, and venue lighting over a base look."""
        t0 = TimeUtils.start_timer_ns()
        GLOBAL_TELEMETRY.increment_counter("accessory.layer_requests_total")

        base_img = self._adapter.load_base_image(request.base_image_url)
        canonical_mid = self.resolve_model_id(
            explicit_model_id=request.model_id,
            preset_model_path=request.base_image_url,
        )
        if self._repo.has_static_landmarks(canonical_mid):
            landmarks = self._repo.get_model_landmarks(canonical_mid)
        else:
            landmarks = self._adapter.resolve_dynamic_landmarks(
                base_img,
                model_id=StringUtils.default_if_blank(canonical_mid, "custom_user"),
            )

        presets: list[AccessoryPresetDto] = []
        for pid in request.preset_accessory_ids:
            if not StringUtils.is_blank(pid):
                presets.append(self._repo.get_accessory_preset_by_id(pid.strip()))
        presets.sort(key=lambda p: _Z_ORDER_PRIORITY.get(p.category, 50))

        custom_img = (
            self._adapter.decode_uploaded_image(custom_image_bytes)
            if custom_image_bytes
            else None
        )
        lighting_profile = self._repo.get_venue_lighting_profile(request.venue_lighting)

        output_url, applied_labels = self._adapter.render_ensemble(
            base_img,
            landmarks,
            presets=presets,
            custom_img=custom_img,
            custom_category=request.custom_accessory_category,
            lighting_profile=lighting_profile,
        )
        elapsed_ms = TimeUtils.elapsed_ms(t0)
        GLOBAL_TELEMETRY.record_latency("accessory.layer_latency", elapsed_ms)

        return EnsembleLayerResponseDto(
            status="success",
            output_url=output_url,
            model_id=landmarks.model_id,
            applied_layers=applied_labels,
            venue_lighting=request.venue_lighting,
            ipd_mm_reference=63.0,
            elapsed_ms=elapsed_ms,
            meta={
                "landmarks_model_area": landmarks.model_area,
                "ipd_px": landmarks.ipd_px,
                "warmth_kelvin": lighting_profile.warmth_kelvin,
            },
        )
