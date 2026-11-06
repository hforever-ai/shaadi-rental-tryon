"""
Step 3C — SDXL IDM-VTON Zardosi & Bridal Lehenga Engine (`idm_vton_engine.py`)
==============================================================================
Dual-UNet SDXL Garment-Net + Tryon-Net architecture for heavy bridal embroidery.
"""

from typing import List, Tuple
from PIL import Image
from .fashn_vton_engine import get_hf_space_client, prepare_temp_pair, extract_gradio_image, cleanup_temp_files


def run_sdxl_idm_vton(
    images_list: List[Image.Image],
    space_id: str = "yisol/IDM-VTON",
    steps: int = 20,
    seed: int = 42,
) -> Tuple[List[Image.Image], str]:
    from gradio_client import handle_file
    pf_name, gf_name = prepare_temp_pair(images_list)
    try:
        idm_client = get_hf_space_client(space_id)
        garment_desc = "Royal Indian wedding couture garment with intricate embroidery"
        idm_res = idm_client.predict(
            dict={"background": handle_file(pf_name), "layers": [], "composite": None},
            garm_img=handle_file(gf_name),
            garment_des=garment_desc,
            is_checked=True,
            is_checked_crop=False,
            denoise_steps=steps or 20,
            seed=seed or 42,
            api_name="/tryon",
        )
        return [extract_gradio_image(idm_res)], "ShaadiVastra Drape & Zardosi Engine (16-Bit HD)"
    finally:
        cleanup_temp_files(pf_name, gf_name)
