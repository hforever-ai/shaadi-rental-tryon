"""Layer 3 (Adapter): Port/Adapter wrapping the 4-Step CV + VTON Pipeline with Telemetry."""

from __future__ import annotations

from typing import Any

from PIL import Image

from core.pipeline_orchestrator import (
    enforce_garment_category,
    run_step2_if_folded_saree,
    run_step3_and_step4_vton,
)
from core.utils.core_utils import GLOBAL_TELEMETRY, TimeUtils


class TryOnPipelineAdapter:
    """Adapter isolating external VTON engines and OpenCV/NumPy image processing behind a clean interface."""

    def execute_tryon(
        self,
        *,
        person_img: Image.Image,
        cloth_img: Image.Image,
        provider: str,
        category: str,
        garment_photo_type: str,
        preset_design_id: str | None = None,
    ) -> dict[str, Any]:
        """Run the 4-Step pipeline and record latency/counter telemetry into `GLOBAL_TELEMETRY`."""
        start_ns = TimeUtils.start_timer_ns()
        try:
            effective_cat = enforce_garment_category(preset_design_id, garment_photo_type, category)
            images_list = [person_img, cloth_img]
            images_list, effective_photo_type, step2_meta = run_step2_if_folded_saree(
                images_list=images_list,
                garment_photo_type=garment_photo_type,
                drape_style="Nivi Classic Drape",
            )
            result_img, engine_label = run_step3_and_step4_vton(
                provider=provider,
                images_list=images_list,
                effective_category=effective_cat,
                garment_photo_type=effective_photo_type,
            )
            GLOBAL_TELEMETRY.increment_counter("tryon.pipeline.success")
            return {
                "result_image": result_img,
                "engine_used": engine_label,
                "effective_category": effective_cat,
                "step2_meta": step2_meta,
            }
        except (ValueError, RuntimeError, OSError):
            GLOBAL_TELEMETRY.increment_counter("tryon.pipeline.error")
            raise
        finally:
            duration_ms = TimeUtils.elapsed_ms(start_ns)
            GLOBAL_TELEMETRY.record_latency("tryon.pipeline.execute", duration_ms, budget_ms=45_000.0)
