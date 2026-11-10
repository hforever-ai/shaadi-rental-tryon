"""Layer 3 (Adapter): Port/Adapter Bridging `AccessoryDomainService` to Deterministic CV Compositor."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path
from typing import Sequence

from PIL import Image

from core.modules.accessory.accessory_model import (
    AccessoryCategory,
    AccessoryPresetDto,
    AnatomicalLandmarksDto,
    VenueLightingProfileDto,
)
from core.steps.step2_saree_reconstruction.accessory_compositor import (
    apply_venue_relighting,
    composite_eyewear_on_model,
    composite_jewellery_on_model,
    composite_kamarbandh_on_model,
    composite_matha_patti_on_model,
    composite_nath_on_model,
    composite_potli_on_model,
    detect_anatomical_landmarks_from_image,
    unfold_flat_cloth_to_royal_safa,
)
from core.utils.core_utils import AppBaseError, ErrorCode, StringUtils


class AccessoryPipelineAdapter:
    """Adapter that resolves base studio/output images and runs multi-layer accessory compositing."""

    def __init__(self, *, project_root: str | Path, outputs_dir: str | Path) -> None:
        self._project_root = Path(project_root).resolve()
        self._outputs_dir = Path(outputs_dir).resolve()
        self._outputs_dir.mkdir(parents=True, exist_ok=True)

    def load_base_image(self, base_image_url: str) -> Image.Image:
        """Load a base outfit/model image from `/outputs/...`, `/static/...`, full URL, or `data:image/`."""
        if StringUtils.is_blank(base_image_url):
            raise AppBaseError(code=ErrorCode.VALIDATION_FAILED, message="base_image_url cannot be empty", http_status=400)
        raw = base_image_url.strip()
        if raw.startswith("data:image/") and ";base64," in raw:
            import base64
            return self.decode_uploaded_image(base64.b64decode(raw.split(";base64,", 1)[1]))
        if raw.startswith(("http://", "https://")):
            from urllib.parse import urlparse
            raw = urlparse(raw).path
        clean_rel = raw.split("?")[0].strip().lstrip("/")
        candidate = (self._project_root / clean_rel).resolve()
        if not candidate.is_relative_to(self._project_root) or not candidate.exists() or not candidate.is_file():
            raise AppBaseError(code=ErrorCode.NOT_FOUND, message=f"Base image not found on disk: {base_image_url}", http_status=404)
        return Image.open(candidate).convert("RGB")

    def decode_uploaded_image(self, raw_bytes: bytes) -> Image.Image:
        """Decode uploaded custom tray/frame/safa bytes into an RGB `PIL.Image`."""
        try:
            return Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        except Exception as exc:
            raise AppBaseError(
                code=ErrorCode.VALIDATION_FAILED,
                message="Invalid uploaded accessory image bytes",
                http_status=400,
            ) from exc

    def resolve_dynamic_landmarks(
        self,
        base_img: Image.Image,
        *,
        model_id: str,
    ) -> AnatomicalLandmarksDto:
        return detect_anatomical_landmarks_from_image(base_img, model_id=model_id)

    def render_ensemble_image(
        self,
        base_img: Image.Image,
        landmarks: AnatomicalLandmarksDto,
        *,
        presets: Sequence[AccessoryPresetDto],
        custom_img: Image.Image | None = None,
        custom_category: AccessoryCategory = AccessoryCategory.JEWELLERY_SET,
        lighting_profile: VenueLightingProfileDto,
    ) -> tuple[Image.Image, tuple[str, ...]]:
        """Composite all requested presets + optional custom scan + venue lighting in memory."""
        current = base_img.convert("RGB").resize((768, 1024), Image.Resampling.LANCZOS)
        applied_labels: list[str] = []

        for preset in presets:
            current = self._apply_single_preset(current, landmarks, preset)
            applied_labels.append(preset.short_label)

        if custom_img is not None:
            current = self._apply_custom_scan(current, landmarks, custom_img, custom_category)
            applied_labels.append(f"Scanned {custom_category.value.replace('_', ' ').title()}")

        current = apply_venue_relighting(current, lighting_profile)
        if lighting_profile.id.value != "showroom_neutral":
            applied_labels.append(lighting_profile.label)
        return current, tuple(applied_labels)

    def render_ensemble(
        self,
        base_img: Image.Image,
        landmarks: AnatomicalLandmarksDto,
        *,
        presets: Sequence[AccessoryPresetDto],
        custom_img: Image.Image | None = None,
        custom_category: AccessoryCategory = AccessoryCategory.JEWELLERY_SET,
        lighting_profile: VenueLightingProfileDto,
    ) -> tuple[str, tuple[str, ...]]:
        """Composite all requested presets + optional custom scan + venue lighting and save to `/outputs/`."""
        current, applied_labels = self.render_ensemble_image(
            base_img,
            landmarks,
            presets=presets,
            custom_img=custom_img,
            custom_category=custom_category,
            lighting_profile=lighting_profile,
        )
        buf = io.BytesIO()
        current.save(buf, format="JPEG", quality=93)
        raw_jpeg = buf.getvalue()
        digest = hashlib.sha256(raw_jpeg).hexdigest()[:14]
        out_name = f"ensemble_{landmarks.model_id}_{digest}.jpg"
        out_path = self._outputs_dir / out_name
        out_path.write_bytes(raw_jpeg)
        return f"/outputs/{out_name}", applied_labels

    def _apply_single_preset(
        self,
        img: Image.Image,
        landmarks: AnatomicalLandmarksDto,
        preset: AccessoryPresetDto,
    ) -> Image.Image:
        if preset.category in (AccessoryCategory.JEWELLERY_SET, AccessoryCategory.NECKLACE, AccessoryCategory.EARRINGS):
            return composite_jewellery_on_model(img, landmarks, preset=preset, category=preset.category)
        if preset.category == AccessoryCategory.NOSE_RING:
            return composite_nath_on_model(img, landmarks, preset=preset)
        if preset.category == AccessoryCategory.HEADBAND:
            return composite_matha_patti_on_model(img, landmarks, preset=preset)
        if preset.category == AccessoryCategory.WAIST_BELT:
            return composite_kamarbandh_on_model(img, landmarks, preset=preset)
        if preset.category == AccessoryCategory.EYEWEAR:
            return composite_eyewear_on_model(img, landmarks, preset=preset)
        if preset.category == AccessoryCategory.SAFA_TURBAN:
            return unfold_flat_cloth_to_royal_safa(img, landmarks, preset=preset)
        if preset.category == AccessoryCategory.POTLI_BAG:
            return composite_potli_on_model(img, landmarks, preset=preset)
        return img

    def _apply_custom_scan(
        self,
        img: Image.Image,
        landmarks: AnatomicalLandmarksDto,
        custom_img: Image.Image,
        category: AccessoryCategory,
    ) -> Image.Image:
        if category in (
            AccessoryCategory.JEWELLERY_SET,
            AccessoryCategory.NECKLACE,
            AccessoryCategory.EARRINGS,
        ):
            return composite_jewellery_on_model(img, landmarks, custom_tray_img=custom_img, category=category)
        if category == AccessoryCategory.EYEWEAR:
            return composite_eyewear_on_model(img, landmarks, custom_frame_img=custom_img)
        if category == AccessoryCategory.SAFA_TURBAN:
            return unfold_flat_cloth_to_royal_safa(img, landmarks, cloth_img=custom_img)
        if category == AccessoryCategory.POTLI_BAG:
            return composite_potli_on_model(img, landmarks, custom_potli_img=custom_img)
        return img
