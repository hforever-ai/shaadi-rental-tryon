"""Layer 3 (Adapter): Port/Adapter Bridging `LifecycleDomainService` to CV Lifecycle Compositors."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path
from PIL import Image

from core.steps.step2_saree_reconstruction.lifecycle_compositor import (
    render_b2b_gaddi_four_drape_sheet,
    render_baraat_family_frame,
    render_jodi_couple_frame,
    render_parivaar_whatsapp_poll_card,
    render_zari_shimmer_micro_reel,
)
from core.utils.core_utils import AppBaseError, ErrorCode, StringUtils


class LifecyclePipelineAdapter:
    """Adapter that loads studio/output images and saves rendered Jodi, Parivaar, B2B, Reel & Baraat sheets."""

    def __init__(self, *, project_root: str | Path, outputs_dir: str | Path, models_dir: str | Path) -> None:
        self._project_root = Path(project_root).resolve()
        self._outputs_dir = Path(outputs_dir).resolve()
        self._models_dir = Path(models_dir).resolve()
        self._outputs_dir.mkdir(parents=True, exist_ok=True)

    _ROLE_COUTURE_DEFAULTS = {
        "bride": "static/catalog/SV-102.jpg",
        "groom": "static/catalog/SV-101.jpg",
        "sister": "static/catalog/SV-123.jpg",
        "kid": "static/catalog/SV-121.jpg",
    }

    def load_image_from_url(self, image_url: str, *, role: str | None = None) -> Image.Image:
        """Load an image from `/outputs/...`, `/static/...`, full URL, or `data:image/` on disk."""
        if StringUtils.is_blank(image_url):
            raise AppBaseError(code=ErrorCode.VALIDATION_FAILED, message="image_url cannot be empty", http_status=400)
        raw = image_url.strip()
        if raw.startswith("data:image/") and ";base64," in raw:
            import base64
            return self.decode_uploaded_bytes(base64.b64decode(raw.split(";base64,", 1)[1]))
        if raw.startswith(("http://", "https://")):
            from urllib.parse import urlparse
            raw = urlparse(raw).path
        clean_rel = raw.split("?")[0].strip().lstrip("/")
        if clean_rel == "static/catalog/folded_saree_packet_real.jpg":
            clean_rel = "static/catalog/SV-117.jpg"
        elif clean_rel == "static/models/model_kids_1.jpg":
            clean_rel = "static/models/model_kid_girl_1.jpg"
        if role in self._ROLE_COUTURE_DEFAULTS and clean_rel.startswith("static/models/model_"):
            clean_rel = self._ROLE_COUTURE_DEFAULTS[role]
        candidate = (self._project_root / clean_rel).resolve()
        if not candidate.is_relative_to(self._project_root) or not candidate.exists() or not candidate.is_file():
            raise AppBaseError(
                code=ErrorCode.NOT_FOUND, message=f"Image not found on disk: {image_url}", http_status=404
            )
        return Image.open(candidate).convert("RGB")

    def decode_uploaded_bytes(self, raw_bytes: bytes) -> Image.Image:
        """Decode uploaded raw image bytes into an RGB `PIL.Image`."""
        try:
            return Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        except Exception as exc:
            raise AppBaseError(
                code=ErrorCode.VALIDATION_FAILED, message="Invalid uploaded image bytes", http_status=400
            ) from exc

    def _save_jpeg(self, img: Image.Image, prefix: str) -> str:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=93)
        raw = buf.getvalue()
        digest = hashlib.sha256(raw).hexdigest()[:14]
        fname = f"{prefix}_{digest}.jpg"
        (self._outputs_dir / fname).write_bytes(raw)
        return f"/outputs/{fname}"

    def _save_gif(self, gif_bytes: bytes, prefix: str) -> str:
        digest = hashlib.sha256(gif_bytes).hexdigest()[:14]
        fname = f"{prefix}_{digest}.gif"
        (self._outputs_dir / fname).write_bytes(gif_bytes)
        return f"/outputs/{fname}"

    def build_jodi_frame(
        self,
        bride_img: Image.Image,
        groom_img: Image.Image,
        *,
        couple_title: str,
        venue_lighting_label: str,
        bride_rent_inr: int,
        groom_rent_inr: int,
    ) -> tuple[str, float, str, int, int]:
        frame_img, score_pct, note, combined_rent, savings_inr = render_jodi_couple_frame(
            bride_img,
            groom_img,
            couple_title=couple_title,
            venue_lighting_label=venue_lighting_label,
            bride_rent_inr=bride_rent_inr,
            groom_rent_inr=groom_rent_inr,
        )
        return self._save_jpeg(frame_img, "jodi_couple"), score_pct, note, combined_rent, savings_inr

    def build_parivaar_poll_card(
        self,
        look_a_img: Image.Image,
        look_b_img: Image.Image,
        *,
        title_a: str,
        title_b: str,
        rent_inr_a: int,
        mrp_inr_a: int,
        rent_inr_b: int,
        mrp_inr_b: int,
        family_note: str,
    ) -> str:
        card_img = render_parivaar_whatsapp_poll_card(
            look_a_img,
            look_b_img,
            title_a=title_a,
            title_b=title_b,
            rent_inr_a=rent_inr_a,
            mrp_inr_a=mrp_inr_a,
            rent_inr_b=rent_inr_b,
            mrp_inr_b=mrp_inr_b,
            family_note=family_note,
        )
        return self._save_jpeg(card_img, "parivaar_poll")

    def build_b2b_gaddi_sheet(
        self,
        packet_img: Image.Image,
        *,
        sku_code: str,
        title: str,
        wholesale_price_inr: int,
        moq_pieces: int,
    ) -> tuple[str, tuple[str, ...]]:
        sheet_img, styles = render_b2b_gaddi_four_drape_sheet(
            packet_img,
            models_dir=self._models_dir,
            sku_code=sku_code,
            title=title,
            wholesale_price_inr=wholesale_price_inr,
            moq_pieces=moq_pieces,
        )
        return self._save_jpeg(sheet_img, f"b2b_gaddi_{sku_code.lower().replace('-', '_')}"), styles

    def build_zari_shimmer_reel(
        self,
        base_img: Image.Image,
        *,
        num_frames: int = 10,
        duration_ms: int = 120,
    ) -> tuple[str, str, float]:
        gif_bytes, storyboard_img, peak_gain = render_zari_shimmer_micro_reel(
            base_img, num_frames=num_frames, duration_ms=duration_ms
        )
        gif_url = self._save_gif(gif_bytes, "zari_reel")
        board_url = self._save_jpeg(storyboard_img, "zari_storyboard")
        return gif_url, board_url, peak_gain

    def build_baraat_family_frame(
        self,
        bride_img: Image.Image,
        groom_img: Image.Image,
        family_woman_img: Image.Image,
        kid_img: Image.Image,
        *,
        family_title: str,
        rents_inr: tuple[int, int, int, int],
    ) -> tuple[str, float, str, int, int]:
        frame_img, score_pct, note, combined_rent, savings_inr = render_baraat_family_frame(
            bride_img, groom_img, family_woman_img, kid_img, family_title=family_title, rents_inr=rents_inr
        )
        return self._save_jpeg(frame_img, "baraat_family"), score_pct, note, combined_rent, savings_inr
