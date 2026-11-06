"""
Step 3E — Showroom Kiosk Unstitched Fabric Engine (`kiosk_fabric_engine.py`)
============================================================================
Powers the 1-Image "Hold the Cloth -> Stitched Dress" Showroom Magic mode
using `Qwen-Image-Edit-2511` and `FLUX.1-Kontext-Dev`.
"""

import base64
import io
import json
import tempfile
from typing import List, Optional, Tuple
from PIL import Image
from .fashn_vton_engine import get_hf_space_client, extract_gradio_image, cleanup_temp_files


def build_kiosk_prompt(kiosk_style: Optional[str] = None, custom_prompt: Optional[str] = None) -> str:
    target_style = (kiosk_style or "Anarkali Suit").strip()
    if custom_prompt and len(custom_prompt.strip()) > 10 and "CRITICAL REQUIREMENTS" not in custom_prompt:
        return custom_prompt.strip()
    return (
        f"Look at the person in the image. If they are holding a piece of fabric/cloth in their hands, "
        f"remove the held cloth and dress the person in a realistic, custom-stitched {target_style} "
        f"tailored from that exact fabric's color, texture, and sheen. If no cloth is held, dress the person "
        f"in a royal Indian wedding {target_style} with intricate zari embroidery. "
        f"Keep the person's exact face, smile, hair, and background completely unchanged."
    )


def run_qwen_image_edit(
    images_list: List[Image.Image],
    kiosk_style: Optional[str] = None,
    custom_prompt: Optional[str] = None,
    seed: int = 42,
) -> Tuple[List[Image.Image], str]:
    p_img = images_list[0].convert("RGB")
    if max(p_img.size) > 896:
        p_img = p_img.copy()
        p_img.thumbnail((896, 896), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    p_img.save(buf, format="JPEG", quality=88)
    b64_uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")
    qwen_client = get_hf_space_client("prithivMLmods/Qwen-Image-Edit-2511-LoRAs-Fast")
    edit_prompt = build_kiosk_prompt(kiosk_style, custom_prompt)
    res = qwen_client.predict(
        json.dumps([b64_uri]),
        edit_prompt,
        "Anything2Real",
        seed or 42,
        False,
        1.0,
        4,
        api_name="/edit_image",
    )
    if isinstance(res, dict) and res.get("image", "").startswith("data:image"):
        raw_b64 = res["image"].split(",")[-1]
        out_pil = Image.open(io.BytesIO(base64.b64decode(raw_b64))).convert("RGB")
        return [out_pil], "ShaadiVastra Showroom Magic Engine (16-Bit HD)"
    raise RuntimeError(f"Qwen-Image-Edit returned unexpected payload: {str(res)[:160]}")


def run_flux_kontext(
    images_list: List[Image.Image],
    kiosk_style: Optional[str] = None,
    custom_prompt: Optional[str] = None,
    steps: int = 20,
    seed: int = 42,
) -> Tuple[List[Image.Image], str]:
    from gradio_client import handle_file
    p_img = images_list[0].convert("RGB")
    if max(p_img.size) > 896:
        p_img = p_img.copy()
        p_img.thumbnail((896, 896), Image.Resampling.LANCZOS)
    pf = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    p_img.save(pf.name, format="JPEG", quality=88)
    pf.close()
    try:
        flux_client = get_hf_space_client("black-forest-labs/FLUX.1-Kontext-Dev")
        edit_prompt = build_kiosk_prompt(kiosk_style, custom_prompt)
        flux_res = flux_client.predict(
            input_image=handle_file(pf.name),
            prompt=edit_prompt,
            seed=seed or 42,
            randomize_seed=False,
            guidance_scale=2.5,
            steps=steps or 20,
            api_name="/infer",
        )
        return [extract_gradio_image(flux_res)], "ShaadiVastra Bespoke Tailoring Engine (16-Bit HD)"
    finally:
        cleanup_temp_files(pf.name)
