"""Layer 1 (Models & DTOs): Immutable Pydantic DTOs and StrEnums for ShaadiVastra Try-On."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Mapping

from pydantic import field_validator

from core.utils.core_utils import BaseDto, StringUtils


class GarmentCategory(StrEnum):
    """Canonical garment categories across Sarees, Lehengas, Suits, Sherwanis & Kids wear."""

    ONE_PIECES = "one-pieces"
    TOPS = "tops"
    BOTTOMS = "bottoms"


class GarmentPhotoType(StrEnum):
    """Canonical input photo representation modes."""

    MODEL = "model"
    FLAT_LAY = "flat-lay"
    FOLDED_SAREE = "folded-saree"
    FOLDED_SALWAR = "folded-salwar"
    FOLDED_LEHENGA = "folded-lehenga"
    FOLDED_KURTA = "folded-kurta"
    FOLDED_SHIRTING = "folded-shirting"


class ModelArea(StrEnum):
    """Canonical 3-Area Full-Body Studio Model Partitioning."""

    FEMALE = "Female"
    MALE = "Male"
    KIDS = "Kids"


class TryOnJobStatus(StrEnum):
    """Canonical lifecycle states for asynchronous Virtual Try-On jobs."""

    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class TryOnRequestDto(BaseDto):
    """Immutable validated request DTO for Virtual Try-On orchestration."""

    preset_model_path: str | None = None
    preset_design_id: str | None = None
    provider: str = "antigravity-nano-banana"
    category: GarmentCategory = GarmentCategory.ONE_PIECES
    garment_photo_type: GarmentPhotoType = GarmentPhotoType.MODEL

    @field_validator("provider")
    @classmethod
    def _validate_provider(cls, value: str) -> str:
        if StringUtils.is_blank(value):
            raise ValueError("provider cannot be blank")
        return value.strip()


class TryOnResponseDto(BaseDto):
    """Immutable response DTO for Virtual Try-On execution."""

    status: str
    provider: str
    output_url: str
    elapsed_seconds: float
    identity_lock_status: str
    cache_hit: bool
    meta: Mapping[str, Any] = {}
