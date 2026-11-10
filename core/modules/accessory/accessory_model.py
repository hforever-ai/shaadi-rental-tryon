"""Layer 1 (Models & DTOs): Immutable Pydantic DTOs and StrEnums for Complete Ensemble & Accessories."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Mapping

from pydantic import field_validator

from core.utils.core_utils import BaseDto, StringUtils


class AccessoryCategory(StrEnum):
    """Canonical accessory categories for Jewellery, Nath, Matha Patti, Kamarbandh, Eyewear, Safa & Potli."""

    JEWELLERY_SET = "jewellery_set"
    NECKLACE = "necklace"
    EARRINGS = "earrings"
    NOSE_RING = "nose_ring"
    HEADBAND = "headband"
    WAIST_BELT = "waist_belt"
    EYEWEAR = "eyewear"
    SAFA_TURBAN = "safa_turban"
    POTLI_BAG = "potli_bag"


class VenueLightingMode(StrEnum):
    """Zero-drift wedding venue chromatic adaptation & specular glint modes."""

    SHOWROOM_NEUTRAL = "showroom_neutral"
    HALDI_SUNLIGHT = "haldi_sunlight"
    SANGEET_STAGE = "sangeet_stage"
    MANDAP_FIRELIGHT = "mandap_firelight"


class AnatomicalLandmarksDto(BaseDto):
    """Calibrated anatomical landmark coordinates (`IPD = 63.0 mm`) on a `768x1024` canvas."""

    model_id: str
    name: str
    model_area: str
    face_bbox: tuple[int, int, int, int]
    cx: int
    eye_y: int
    ipd_px: int
    left_ear: tuple[int, int]
    right_ear: tuple[int, int]
    tikka_anchor: tuple[int, int]
    neck_y: int
    neck_width_px: int
    crown_y: int
    wrist_anchor: tuple[int, int]


class VenueLightingProfileDto(BaseDto):
    """Linear-RGB gain and specular boost parameters for a wedding venue lighting mode."""

    id: VenueLightingMode
    label: str
    rgb_gain: tuple[float, float, float]
    specular_boost: float
    warmth_kelvin: int


class AccessoryPresetDto(BaseDto):
    """Curated showroom accessory preset metadata from `ensemble_accessories_manifest.json`."""

    id: str
    title: str
    short_label: str
    category: AccessoryCategory
    model_areas: tuple[str, ...]
    primary_rgb: tuple[int, int, int]
    accent_rgb: tuple[int, int, int]
    pearl_rgb: tuple[int, int, int]
    lens_alpha: float = 0.60
    frame_style: str = "aviator"
    rent_inr: int = 999
    mrp_inr: int = 15000


class EnsembleLayerRequestDto(BaseDto):
    """Validated request DTO for stacking accessories & venue lighting over a base look."""

    base_image_url: str
    model_id: str = "f4"
    preset_accessory_ids: tuple[str, ...] = ()
    custom_accessory_category: AccessoryCategory = AccessoryCategory.JEWELLERY_SET
    venue_lighting: VenueLightingMode = VenueLightingMode.SHOWROOM_NEUTRAL

    @field_validator("base_image_url")
    @classmethod
    def _validate_base_image_url(cls, value: str) -> str:
        if StringUtils.is_blank(value):
            raise ValueError("base_image_url cannot be blank")
        return value.strip()


class EnsembleLayerResponseDto(BaseDto):
    """Immutable response DTO for Complete Shaadi Ensemble & Accessory layering."""

    status: str
    output_url: str
    model_id: str
    applied_layers: tuple[str, ...]
    venue_lighting: VenueLightingMode
    ipd_mm_reference: float = 63.0
    elapsed_ms: float = 0.0
    meta: Mapping[str, Any] = {}
