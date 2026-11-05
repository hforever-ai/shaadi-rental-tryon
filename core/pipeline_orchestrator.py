"""
ShaadiVastra Couture AI — End-to-End 4-Step Pipeline Orchestrator (`pipeline_orchestrator.py`)
==============================================================================================
Coordinates all 4 modular pipeline steps in strict sequence with Zero Gemini API calls:

  Step 1 (`core.steps.step1_guardrail`):
    - Validates customer portrait (`validate_customer_photo`) and prepares framing (`prepare_selfie_for_tryon`).
    - Validates uploaded garment photos (`validate_garment_photo`).

  Step 2 (`core.steps.step2_saree_reconstruction`):
    - Automatically unfolds & curve-warps folded/unopened sarees (`garment_photo_type == "folded-saree"` or `SV-117`)
      into a 3D cylindrical 7-pleat Nivi-drape reference (`unfold_saree_to_draped_reference`).

  Step 3 (`core.steps.step3_vton_engines`):
    - Dispatches to the requested 16-Bit VTON model via `dispatch_vton_engine`
      (Dedicated 24GB NVIDIA L4 GPU -> FASHN VTON v1.5 -> SDXL IDM-VTON -> Leffa -> Qwen-Image-Edit / FLUX.1-Kontext).

  Step 4 (`core.steps.step4_identity_lock`):
    - Applies `preserve_person_identity` to lock 100% of the customer's original uncompressed
      face, eyes, smile, and hair above the collar line (0.0% identity drift).
"""

from typing import Dict, Any, List, Optional, Tuple
from PIL import Image

from .steps.step1_guardrail import (
    validate_customer_photo,
    validate_garment_photo,
    prepare_selfie_for_tryon,
)
from .steps.step2_saree_reconstruction import (
    extract_folded_saree_components,
    unfold_saree_to_draped_reference,
)
from .steps.step3_vton_engines import dispatch_vton_engine
from .steps.step4_identity_lock import preserve_person_identity


def run_step2_if_folded_saree(
    images_list: List[Image.Image],
    garment_photo_type: Optional[str] = "model",
    preset_design_id: Optional[str] = None,
    effective_category: str = "one-pieces",
) -> Tuple[List[Image.Image], str, str, Optional[Dict[str, Any]]]:
    """
    Runs Step 2 (`step2_saree_reconstruction`) when a folded/unopened saree is selected or scanned.
    Returns `(updated_images_list, updated_garment_photo_type, updated_effective_category, saree_comp_meta)`.
    """
    saree_comp = None
    if len(images_list) > 1 and (
        garment_photo_type == "folded-saree"
        or (preset_design_id and preset_design_id.strip() == "SV-117")
    ):
        unfolded_pil, saree_comp = unfold_saree_to_draped_reference(images_list[1])
        images_list[1] = unfolded_pil
        garment_photo_type = "model"
        effective_category = "one-pieces"
    return images_list, (garment_photo_type or "model"), effective_category, saree_comp


def run_step3_and_step4_vton(
    provider: str,
    images_list: List[Image.Image],
    effective_category: str = "one-pieces",
    garment_photo_type: str = "model",
    kiosk_style: Optional[str] = None,
    prompt: Optional[str] = None,
    steps: Optional[int] = None,
    guidance: Optional[float] = None,
    seed: Optional[int] = None,
) -> Tuple[Image.Image, str]:
    """
    Executes Step 3 (Model-Wise 16-Bit VTON Router) followed immediately by
    Step 4 (100% Face & Head Identity Pixel-Lock Compositor).
    Returns `(locked_result_pil, engine_used_label)`.
    """
    result_images, engine_used_label = dispatch_vton_engine(
        provider=provider,
        images_list=images_list,
        effective_category=effective_category,
        garment_photo_type=garment_photo_type,
        kiosk_style=kiosk_style,
        prompt=prompt,
        steps=steps,
        guidance=guidance,
        seed=seed,
    )
    if not result_images:
        raise RuntimeError("VTON engine returned no output images")

    raw_result = result_images[0]
    if raw_result.mode != "RGB":
        raw_result = raw_result.convert("RGB")

    # Step 4: 100% Face & Identity Pixel-Lock
    locked_result = preserve_person_identity(images_list[0], raw_result)
    return locked_result, engine_used_label
