"""
Step 3F — Model-Wise VTON Dispatcher & Failover Router (`router.py`)
====================================================================
Routes Virtual Try-On requests to the Dedicated 24GB NVIDIA L4 16-Bit Worker first,
with automatic model-wise failover across `FASHN VTON v1.5`, `SDXL IDM-VTON`, `Leffa`,
`Qwen-Image-Edit-2511`, and `FLUX.1-Kontext-Dev` (Zero Gemini API calls).
"""

from typing import List, Optional, Tuple
from PIL import Image

from .colab_l4_engine import load_colab_state, run_colab_l4_vton
from .fashn_vton_engine import run_fashn_vton_15
from .idm_vton_engine import run_sdxl_idm_vton
from .leffa_engine import run_leffa_vton
from .kiosk_fabric_engine import build_kiosk_prompt, run_qwen_image_edit, run_flux_kontext

_POOL_COUNTER = 0


def dispatch_vton_engine(
    provider: str,
    images_list: List[Image.Image],
    effective_category: str = "one-pieces",
    garment_photo_type: str = "model",
    kiosk_style: Optional[str] = None,
    prompt: Optional[str] = None,
    steps: Optional[int] = None,
    guidance: Optional[float] = None,
    seed: Optional[int] = None,
) -> Tuple[List[Image.Image], str]:
    """
    Execute the requested VTON model with Dedicated L4 16-Bit priority and resilient failover.
    Returns `(result_images, engine_used_label)`.
    """
    global _POOL_COUNTER
    _POOL_COUNTER += 1
    colab_state = load_colab_state()
    has_l4 = bool(colab_state.get("url"))

    def _l4_call():
        k_prompt = build_kiosk_prompt(kiosk_style, prompt) if (kiosk_style or len(images_list) < 2) else (prompt or "")
        return run_colab_l4_vton(
            images_list=images_list,
            effective_category=effective_category,
            garment_photo_type=garment_photo_type,
            kiosk_style=kiosk_style or "",
            prompt=k_prompt,
            steps=steps or 16,
            seed=seed or 42,
        )

    def _fashn_call():
        return run_fashn_vton_15(
            images_list=images_list,
            effective_category=effective_category,
            garment_photo_type=garment_photo_type,
            steps=steps or 16,
            guidance=guidance or 1.5,
            seed=seed or 42,
        )

    def _idm_yisol_call():
        return run_sdxl_idm_vton(images_list, space_id="yisol/IDM-VTON", steps=steps or 20, seed=seed or 42)

    def _idm_nymbo_call():
        return run_sdxl_idm_vton(images_list, space_id="Nymbo/Virtual-Try-On", steps=steps or 20, seed=seed or 42)

    def _leffa_call():
        return run_leffa_vton(images_list, effective_category=effective_category, steps=steps or 20, seed=seed or 42)

    def _qwen_call():
        return run_qwen_image_edit(images_list, kiosk_style=kiosk_style, custom_prompt=prompt, seed=seed or 42)

    def _flux_call():
        return run_flux_kontext(images_list, kiosk_style=kiosk_style, custom_prompt=prompt, steps=steps or 20, seed=seed or 42)

    # 1. Kiosk / 1-Image Unstitched Cloth Mode
    if provider in ("qwen-image-edit", "flux-kontext", "kiosk-do-magic") or (kiosk_style and len(images_list) < 2):
        prefer_flux = provider == "flux-kontext"
        base_kiosk = [_flux_call, _qwen_call] if prefer_flux else [_qwen_call, _flux_call]
        runners = ([_l4_call] + base_kiosk) if has_l4 else base_kiosk
    # 2. Explicit SDXL IDM-VTON Zardosi Engine
    elif provider == "sdxl-idm-vton":
        base = [_idm_yisol_call, _idm_nymbo_call, _fashn_call, _leffa_call]
        runners = ([_l4_call] + base) if has_l4 else base
    # 3. Explicit Leffa Flow-Field Engine
    elif provider == "leffa-vton":
        base = [_leffa_call, _fashn_call, _idm_yisol_call]
        runners = ([_l4_call] + base) if has_l4 else base
    # 4. Default 16-Bit Couture AI (Dedicated L4 GPU -> FASHN VTON v1.5 -> IDM-VTON -> Leffa)
    else:
        primary = [_fashn_call, _idm_yisol_call, _idm_nymbo_call, _leffa_call]
        start_idx = (_POOL_COUNTER - 1) % 2
        rotated = primary[start_idx:] + primary[:start_idx]
        runners = ([_l4_call] + rotated) if has_l4 else rotated

    last_err = None
    for fn in runners:
        try:
            return fn()
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"All Couture GPU Engines busy: {last_err}")
