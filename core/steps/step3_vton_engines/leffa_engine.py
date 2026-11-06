"""
Step 3D — Leffa Flow-Field Attention VTON Engine (`leffa_engine.py`)
====================================================================
Learning Flow Fields in Attention for natural fabric fold bending.
"""

from typing import List, Tuple
from PIL import Image
from .fashn_vton_engine import get_hf_space_client, prepare_temp_pair, extract_gradio_image, cleanup_temp_files


def run_leffa_vton(
    images_list: List[Image.Image],
    effective_category: str = "one-pieces",
    steps: int = 20,
    seed: int = 42,
) -> Tuple[List[Image.Image], str]:
    from gradio_client import handle_file
    pf_name, gf_name = prepare_temp_pair(images_list)
    try:
        leffa_client = get_hf_space_client("franciszzj/Leffa")
        vt_cat = (
            "dresses"
            if effective_category == "one-pieces"
            else ("lower_body" if effective_category == "bottoms" else "upper_body")
        )
        vt_model = "dress_code" if vt_cat == "dresses" else "viton_hd"
        leffa_res = leffa_client.predict(
            src_image_path=handle_file(pf_name),
            ref_image_path=handle_file(gf_name),
            ref_acceleration="True",
            step=steps or 20,
            scale=2.5,
            seed=seed or 42,
            vt_model_type=vt_model,
            vt_garment_type=vt_cat,
            vt_repaint="False",
            api_name="/leffa_predict_vt",
        )
        return [extract_gradio_image(leffa_res)], "ShaadiVastra Flow-Field Fit Engine (16-Bit HD)"
    finally:
        cleanup_temp_files(pf_name, gf_name)
