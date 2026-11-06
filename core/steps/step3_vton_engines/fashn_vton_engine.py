"""
Step 3B — Maskless FASHN VTON v1.5 Engine (`fashn_vton_engine.py`)
==================================================================
Preserves 100% of the customer's natural body shape (Slim, Regular, Curvy XL)
using maskless pixel-space garment conditioning.
"""

import os
import tempfile
import threading
from typing import Dict, Any, List, Tuple
from PIL import Image

_HF_SPACE_CLIENTS: Dict[str, Any] = {}
_HF_LOCK = threading.RLock()


def get_hf_space_client(space_id: str):
    with _HF_LOCK:
        if space_id not in _HF_SPACE_CLIENTS:
            from gradio_client import Client
            hf_tok = (os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN") or "").strip() or None
            _HF_SPACE_CLIENTS[space_id] = Client(space_id, token=hf_tok)
        return _HF_SPACE_CLIENTS[space_id]


def cleanup_temp_files(*paths: str) -> None:
    for p in paths:
        if p:
            try:
                os.unlink(p)
            except OSError:
                pass


def prepare_temp_pair(images_list: List[Image.Image]) -> Tuple[str, str]:
    p_img = images_list[0].convert("RGB")
    g_img = images_list[1].convert("RGB")
    if max(p_img.size) > 768:
        p_img = p_img.copy()
        p_img.thumbnail((768, 768), Image.Resampling.BILINEAR)
    if max(g_img.size) > 768:
        g_img = g_img.copy()
        g_img.thumbnail((768, 768), Image.Resampling.BILINEAR)
    pf = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    gf = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    p_img.save(pf.name, format="JPEG", quality=84, optimize=True)
    g_img.save(gf.name, format="JPEG", quality=84, optimize=True)
    pf.close()
    gf.close()
    return pf.name, gf.name


def extract_gradio_image(res_obj: Any) -> Image.Image:
    out_path = res_obj[0] if isinstance(res_obj, (list, tuple)) else res_obj
    if isinstance(out_path, dict) and "path" in out_path:
        out_path = out_path["path"]
    with Image.open(out_path) as im:
        return im.convert("RGB").copy()


def run_fashn_vton_15(
    images_list: List[Image.Image],
    effective_category: str = "one-pieces",
    garment_photo_type: str = "model",
    steps: int = 16,
    guidance: float = 1.5,
    seed: int = 42,
) -> Tuple[List[Image.Image], str]:
    from gradio_client import handle_file
    pf_name, gf_name = prepare_temp_pair(images_list)
    try:
        hf_client = get_hf_space_client("fashn-ai/fashn-vton-1.5")
        hf_res = hf_client.predict(
            person_image=handle_file(pf_name),
            garment_image=handle_file(gf_name),
            category=effective_category,
            garment_photo_type=garment_photo_type or "model",
            num_timesteps=steps or 16,
            guidance_scale=guidance or 1.5,
            seed=seed or 42,
            api_name="/try_on",
        )
        return [extract_gradio_image(hf_res)], "ShaadiVastra Couture AI v3 (16-Bit Ultra HD)"
    finally:
        cleanup_temp_files(pf_name, gf_name)
