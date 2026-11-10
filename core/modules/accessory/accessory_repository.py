"""Layer 2 (Repository): Thread-Safe Access to `ensemble_accessories_manifest.json` & Persistence."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from core.modules.accessory.accessory_model import (
    AccessoryCategory,
    AccessoryPresetDto,
    AnatomicalLandmarksDto,
    VenueLightingMode,
    VenueLightingProfileDto,
)
from core.utils.core_utils import AppBaseError, ErrorCode, StringUtils

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_MANIFEST_PATH = _PROJECT_ROOT / "core/catalog/ensemble_accessories_manifest.json"

_MODEL_URL_TO_ID: dict[str, str] = {
    "model_female_4.jpg": "f4",
    "model_female_1.jpg": "f1",
    "model_female_2.jpg": "f2",
    "model_female_3.jpg": "f3",
    "model_male_2.jpg": "m2",
    "model_male_1.jpg": "m1",
    "model_male_3.jpg": "m3",
    "model_male_4.jpg": "m4",
    "model_kid_girl_1.jpg": "k1",
    "model_kid_girl_2.jpg": "k3",
    "model_kid_boy_1.jpg": "k2",
}


class AccessoryRepository:
    """Single-source-of-truth repository for anatomical landmarks, accessory presets & venue lighting."""

    def __init__(
        self,
        *,
        manifest_path: str | Path = _DEFAULT_MANIFEST_PATH,
        outputs_dir: str | Path = _PROJECT_ROOT / "outputs",
    ) -> None:
        self._manifest_path = Path(manifest_path).resolve()
        self._outputs_dir = Path(outputs_dir).resolve()
        self._outputs_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._manifest_cache: dict[str, Any] | None = None

    @property
    def outputs_dir(self) -> Path:
        return self._outputs_dir

    @property
    def project_root(self) -> Path:
        return _PROJECT_ROOT

    def _load_manifest(self) -> dict[str, Any]:
        with self._lock:
            if self._manifest_cache is not None:
                return self._manifest_cache
            if not self._manifest_path.exists():
                raise AppBaseError(
                    code=ErrorCode.NOT_FOUND,
                    message=f"Accessory manifest missing: {self._manifest_path}",
                    http_status=500,
                )
            raw = json.loads(self._manifest_path.read_text(encoding="utf-8"))
            self._manifest_cache = raw
            return raw

    def resolve_model_id(self, model_id_or_url: str) -> str:
        """Normalize a model ID (`f4`) or URL (`/static/models/model_female_4.jpg?v=...`) to canonical ID."""
        if StringUtils.is_blank(model_id_or_url):
            return "f4"
        clean = model_id_or_url.split("?")[0].strip()
        manifest = self._load_manifest()
        landmarks_map = manifest.get("model_landmarks", {})
        if clean in landmarks_map:
            return clean
        basename = Path(clean).name
        if basename in _MODEL_URL_TO_ID:
            return _MODEL_URL_TO_ID[basename]
        return clean

    def has_static_landmarks(self, model_id_or_url: str) -> bool:
        resolved = self.resolve_model_id(model_id_or_url)
        return resolved in self._load_manifest().get("model_landmarks", {})

    def get_model_landmarks(self, model_id_or_url: str) -> AnatomicalLandmarksDto:
        """Return calibrated `IPD = 63mm` anatomical landmarks for any of the 11 studio models."""
        resolved = self.resolve_model_id(model_id_or_url)
        landmarks_map = self._load_manifest().get("model_landmarks", {})
        entry = landmarks_map.get(resolved) or landmarks_map.get("f4")
        if not entry:
            raise AppBaseError(
                code=ErrorCode.NOT_FOUND,
                message=f"Landmarks not found for model: {model_id_or_url}",
                http_status=404,
            )
        return AnatomicalLandmarksDto(**entry)

    def list_accessory_presets(
        self,
        *,
        category: AccessoryCategory | None = None,
        model_area: str | None = None,
    ) -> tuple[AccessoryPresetDto, ...]:
        """List curated accessory presets filtered optionally by category and/or model area."""
        raw_list = self._load_manifest().get("accessory_presets", [])
        dtos: list[AccessoryPresetDto] = []
        for item in raw_list:
            dto = AccessoryPresetDto(**item)
            if category is not None and dto.category != category:
                continue
            if model_area and model_area not in dto.model_areas:
                continue
            dtos.append(dto)
        return tuple(dtos)

    def get_accessory_preset_by_id(self, preset_id: str) -> AccessoryPresetDto:
        """Fetch a single curated accessory preset by ID or raise `AppBaseError(NOT_FOUND)`."""
        for dto in self.list_accessory_presets():
            if dto.id == preset_id:
                return dto
        raise AppBaseError(
            code=ErrorCode.NOT_FOUND,
            message=f"Unknown accessory preset ID: {preset_id}",
            http_status=404,
            context={"preset_id": preset_id},
        )

    def list_venue_lighting_profiles(self) -> tuple[VenueLightingProfileDto, ...]:
        """Return all 4 calibrated wedding venue lighting profiles."""
        modes_map = self._load_manifest().get("venue_lighting_modes", {})
        return tuple(VenueLightingProfileDto(**val) for val in modes_map.values())

    def get_venue_lighting_profile(self, mode: VenueLightingMode) -> VenueLightingProfileDto:
        modes_map = self._load_manifest().get("venue_lighting_modes", {})
        raw = modes_map.get(mode.value) or modes_map.get(VenueLightingMode.SHOWROOM_NEUTRAL.value)
        return VenueLightingProfileDto(**raw)
