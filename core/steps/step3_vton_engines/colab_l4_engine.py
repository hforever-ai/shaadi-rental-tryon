"""
Step 3A — Dedicated 24GB NVIDIA L4 16-Bit GPU Engine (`colab_l4_engine.py`)
===========================================================================
Manages connection, heartbeat state, and 16-Bit (`bfloat16`) Virtual Try-On execution
on the dedicated `NVIDIA L4` GPU worker (`FASHN VTON v1.5` + `DWPose` + `YOLOX`).
"""

import base64
import io
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import requests
from PIL import Image

COLAB_WORKER_FILE = Path("outputs/colab_worker.json")

_COLAB_WORKER: Dict[str, Any] = {
    "url": "",
    "gpu_name": "",
    "online": False,
    "registered_at": None,
    "last_heartbeat": None,
    "heartbeat_count": 0,
    "jobs_served": 0,
}


def load_colab_state() -> Dict[str, Any]:
    global _COLAB_WORKER
    if COLAB_WORKER_FILE.exists():
        try:
            _COLAB_WORKER.update(json.loads(COLAB_WORKER_FILE.read_text()))
        except Exception:
            pass
    return _COLAB_WORKER


def save_colab_state(state_updates: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    global _COLAB_WORKER
    if state_updates:
        _COLAB_WORKER.update(state_updates)
    try:
        COLAB_WORKER_FILE.parent.mkdir(parents=True, exist_ok=True)
        COLAB_WORKER_FILE.write_text(json.dumps(_COLAB_WORKER, indent=2))
    except Exception:
        pass
    return _COLAB_WORKER


def run_colab_l4_vton(
    images_list: List[Image.Image],
    effective_category: str = "one-pieces",
    garment_photo_type: str = "model",
    kiosk_style: str = "",
    prompt: str = "",
    steps: int = 16,
    seed: int = 42,
) -> Tuple[List[Image.Image], str]:
    """Execute 16-Bit Virtual Try-On on the Dedicated 24GB NVIDIA L4 GPU Worker."""
    state = load_colab_state()
    colab_url = (state.get("url") or "").rstrip("/")
    if not colab_url:
        raise RuntimeError("No Dedicated L4 GPU Worker registered")

    p_buf = io.BytesIO()
    images_list[0].convert("RGB").save(p_buf, format="JPEG", quality=88)
    payload: Dict[str, Any] = {
        "person_b64": base64.b64encode(p_buf.getvalue()).decode("utf-8"),
        "category": effective_category,
        "garment_photo_type": garment_photo_type or "model",
        "kiosk_style": kiosk_style or "",
        "prompt": prompt or "",
        "steps": steps or 16,
        "seed": seed or 42,
    }
    if len(images_list) > 1:
        g_buf = io.BytesIO()
        images_list[1].convert("RGB").save(g_buf, format="JPEG", quality=88)
        payload["garment_b64"] = base64.b64encode(g_buf.getvalue()).decode("utf-8")

    resp = requests.post(f"{colab_url}/tryon", json=payload, timeout=90)
    if resp.status_code != 200:
        save_colab_state({"online": False})
        raise RuntimeError(f"Dedicated GPU Worker HTTP {resp.status_code}: {resp.text[:160]}")

    data = resp.json()
    out_b64 = data["image_b64"].split(",")[-1]
    out_pil = Image.open(io.BytesIO(base64.b64decode(out_b64))).convert("RGB")
    save_colab_state(
        {
            "online": True,
            "last_heartbeat": datetime.now().isoformat(),
            "jobs_served": int(state.get("jobs_served", 0)) + 1,
        }
    )
    return [out_pil], "ShaadiVastra Couture AI (16-Bit Ultra HD)"
