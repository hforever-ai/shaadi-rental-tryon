"""Standalone headless Google Colab GPU Worker for ShaadiVastra (FASHN VTON v1.5 + Cloudflare Tunnel)."""

import base64
import functools
import io
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime

import requests
import torch
import uvicorn
from fastapi import Body, FastAPI
from huggingface_hub import hf_hub_download
from PIL import Image

SHAADIVASTRA_SERVER = "https://shaadivastra.aarambhax.in"
WEIGHTS_DIR = "/content/fashn_weights"
TUNNEL_URL_FILE = "/content/tunnel_url.txt"
TUNNEL_LOG_FILE = "/content/tunnel.log"
CLOUDFLARED_BIN = "/usr/local/bin/cloudflared"
SELF_PATH = os.path.abspath(__file__)
BOOT_MTIME = os.path.getmtime(SELF_PATH) if os.path.exists(SELF_PATH) else 0.0
GPU_LOCK = threading.Lock()

os.makedirs(os.path.join(WEIGHTS_DIR, "dwpose"), exist_ok=True)

if not os.path.exists(os.path.join(WEIGHTS_DIR, "model.safetensors")):
    print("==> Downloading 16-Bit FASHN VTON v1.5 & DWPose weights...", flush=True)
    hf_hub_download(repo_id="fashn-ai/fashn-vton-1.5", filename="model.safetensors", local_dir=WEIGHTS_DIR)
    for fn in ("yolox_l.onnx", "dw-ll_ucoco_384.onnx"):
        hf_hub_download(repo_id="fashn-ai/DWPose", filename=fn, local_dir=os.path.join(WEIGHTS_DIR, "dwpose"))

IS_PRE_AMPERE = False
if torch.cuda.is_available():
    major, minor = torch.cuda.get_device_capability(0)
    IS_PRE_AMPERE = major < 8
    GPU_NAME = torch.cuda.get_device_name(0)
    if IS_PRE_AMPERE:
        # Turing (e.g., Tesla T4 SM_75) lacks native BF16 Tensor Cores; force FP16 AMP instead of emulated BF16.
        torch.cuda.is_bf16_supported = lambda *args, **kwargs: False
        print(f"==> Pre-Ampere GPU detected ({GPU_NAME} SM_{major}{minor}); enabling FP16 Tensor Core AMP...", flush=True)
else:
    GPU_NAME = "Colab CPU"

from fashn_vton import TryOnPipeline

print(f"==> Loading FASHN VTON v1.5 onto {GPU_NAME} ...", flush=True)
pipeline = TryOnPipeline(weights_dir=WEIGHTS_DIR)

if IS_PRE_AMPERE and torch.cuda.is_available():
    _orig_forward_for_cfg = pipeline.tryon_model.forward_for_cfg

    @functools.wraps(_orig_forward_for_cfg)
    def _fp16_amp_forward(*args, **kwargs):
        with torch.amp.autocast("cuda", dtype=torch.float16):
            return _orig_forward_for_cfg(*args, **kwargs)

    pipeline.tryon_model.forward_for_cfg = _fp16_amp_forward
    torch.cuda.empty_cache()
    print("✓ FP16 Tensor Core AMP wrapper active on TryOnModel!", flush=True)

print("✓ FASHN VTON v1.5 loaded in VRAM!", flush=True)

app = FastAPI(title="ShaadiVastra Colab Dedicated GPU Worker")


@app.get("/health")
def health():
    return {
        "ok": True,
        "status": "healthy",
        "gpu_name": GPU_NAME,
        "fp16_amp": IS_PRE_AMPERE,
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/warmup")
def warmup_gpu(payload: dict = Body(default={})):
    if not GPU_LOCK.acquire(blocking=False):
        return {
            "status": "busy_inferring",
            "gpu_name": GPU_NAME,
            "timestamp": datetime.now().isoformat(),
        }
    try:
        if torch.cuda.is_available():
            a = torch.randn((512, 512), device="cuda", dtype=torch.float16)
            b = torch.matmul(a, a)
            torch.cuda.synchronize()
            del a, b
    finally:
        GPU_LOCK.release()
    return {
        "status": "warm",
        "gpu_name": GPU_NAME,
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/tryon")
def run_tryon(payload: dict = Body(...)):
    p_bytes = base64.b64decode(payload["person_b64"].split(",")[-1])
    person_pil = Image.open(io.BytesIO(p_bytes)).convert("RGB")
    category = payload.get("category") or "one-pieces"
    garment_photo_type = payload.get("garment_photo_type") or "model"
    default_steps = 12 if IS_PRE_AMPERE else 18
    steps = int(payload.get("steps") or default_steps)
    seed = int(payload.get("seed") or 42)

    if payload.get("garment_b64"):
        g_bytes = base64.b64decode(payload["garment_b64"].split(",")[-1])
        garment_pil = Image.open(io.BytesIO(g_bytes)).convert("RGB")
        with GPU_LOCK:
            res = pipeline(
                person_image=person_pil,
                garment_image=garment_pil,
                category=category,
                garment_photo_type=garment_photo_type,
                num_timesteps=steps,
                guidance_scale=1.5,
                seed=seed,
            )
        out_pil = res.images[0].convert("RGB")
    else:
        from gradio_client import Client

        b64_uri = "data:image/jpeg;base64," + payload["person_b64"].split(",")[-1]
        c = Client("prithivMLmods/Qwen-Image-Edit-2511-LoRAs-Fast", verbose=False)
        r = c.predict(
            json.dumps([b64_uri]),
            payload.get("prompt") or "Dress the person in a royal stitched Anarkali suit.",
            "Anything2Real",
            seed,
            False,
            1.0,
            4,
            api_name="/edit_image",
        )
        raw_b64 = r["image"].split(",")[-1]
        out_pil = Image.open(io.BytesIO(base64.b64decode(raw_b64))).convert("RGB")

    buf = io.BytesIO()
    out_pil.save(buf, format="JPEG", quality=92)
    out_b64 = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")
    return {"success": True, "image_b64": out_b64, "gpu_name": GPU_NAME}


def ensure_cloudflared_binary():
    if os.path.exists(CLOUDFLARED_BIN):
        return
    print("==> Downloading cloudflared binary...", flush=True)
    subprocess.run(
        f"wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O {CLOUDFLARED_BIN} && chmod +x {CLOUDFLARED_BIN}",
        shell=True,
        check=False,
    )


def _launch_and_poll_tunnel(cmd, url_pattern: str, timeout_sec: int, label: str):
    with open(TUNNEL_LOG_FILE, "w", encoding="utf-8") as log_w:
        proc = subprocess.Popen(
            cmd,
            stdout=log_w,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
        )
    deadline = time.monotonic() + timeout_sec
    regex = re.compile(url_pattern)
    while time.monotonic() < deadline:
        if os.path.exists(TUNNEL_LOG_FILE):
            with open(TUNNEL_LOG_FILE, "r", encoding="utf-8", errors="replace") as log_r:
                content = log_r.read()
            m = regex.search(content)
            if m:
                return proc, m.group(0)
        if proc.poll() is not None:
            break
        time.sleep(0.5)

    tail = ""
    if os.path.exists(TUNNEL_LOG_FILE):
        with open(TUNNEL_LOG_FILE, "r", encoding="utf-8", errors="replace") as log_r:
            tail = log_r.read()[-400:].strip()
    print(f"⚠ {label} tunnel did not yield URL within {timeout_sec}s. Log tail: {tail}", flush=True)
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
    return None, None


def start_public_tunnel():
    ensure_cloudflared_binary()
    if os.path.exists(CLOUDFLARED_BIN):
        proc, url = _launch_and_poll_tunnel(
            [CLOUDFLARED_BIN, "tunnel", "--no-autoupdate", "--protocol", "http2", "--url", "http://127.0.0.1:8000"],
            r"https://[a-zA-Z0-9-]+\.trycloudflare\.com",
            timeout_sec=25,
            label="cloudflared-http2",
        )
        if proc and url:
            with open(TUNNEL_URL_FILE, "w", encoding="utf-8") as fh:
                fh.write(url + "\n")
            print(f"✓ Live Colab GPU Tunnel URL (cloudflared): {url}", flush=True)
            return proc, url

    # Fallback: localhost.run SSH tunnel over TCP 22/443 if Cloudflare Quick Tunnel is blocked/throttled
    proc, url = _launch_and_poll_tunnel(
        [
            "ssh",
            "-o", "StrictHostKeyChecking=no",
            "-o", "UserKnownHostsFile=/dev/null",
            "-o", "ExitOnForwardFailure=yes",
            "-o", "ServerAliveInterval=30",
            "-R", "80:127.0.0.1:8000",
            "nokey@localhost.run",
        ],
        r"https://[a-zA-Z0-9-]+\.lhr\.life",
        timeout_sec=20,
        label="localhost.run",
    )
    if proc and url:
        with open(TUNNEL_URL_FILE, "w", encoding="utf-8") as fh:
            fh.write(url + "\n")
        print(f"✓ Live Colab GPU Tunnel URL (localhost.run): {url}", flush=True)
        return proc, url

    return None, None


def watch_self_reload(get_tunnel_proc):
    if not BOOT_MTIME:
        return
    while True:
        time.sleep(10)
        try:
            current_mtime = os.path.getmtime(SELF_PATH)
            if current_mtime > BOOT_MTIME + 1 and not GPU_LOCK.locked():
                print("==> Detected updated colab_worker.py; hot-reloading worker...", flush=True)
                proc = get_tunnel_proc()
                if proc is not None and proc.poll() is None:
                    proc.terminate()
                os.execv(sys.executable, [sys.executable, "-u", SELF_PATH])
        except Exception:
            pass


def main():
    tunnel_proc = None
    public_url = None

    threading.Thread(
        target=lambda: uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning"),
        daemon=True,
    ).start()
    threading.Thread(target=watch_self_reload, args=(lambda: tunnel_proc,), daemon=True).start()
    time.sleep(2)

    tunnel_proc, public_url = start_public_tunnel()

    while True:
        registered_ok = False
        try:
            if tunnel_proc is None or tunnel_proc.poll() is not None or not public_url:
                print("==> Restarting public tunnel...", flush=True)
                if tunnel_proc is not None and tunnel_proc.poll() is None:
                    tunnel_proc.terminate()
                tunnel_proc, public_url = start_public_tunnel()

            warmup_gpu()
            if public_url:
                reg = requests.post(
                    f"{SHAADIVASTRA_SERVER}/api/v1/colab-worker/register",
                    json={"url": public_url, "gpu_name": GPU_NAME},
                    headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) ShaadiVastraColabWorker/2.0"},
                    timeout=15,
                )
                if reg.ok:
                    registered_ok = True
                    print(
                        f"[{datetime.now().strftime('%H:%M:%S')}] ♥ Heartbeat & CUDA Warmup OK -> Registered with {SHAADIVASTRA_SERVER} ({reg.status_code})",
                        flush=True,
                    )
                else:
                    print(
                        f"⚠ Register failed HTTP {reg.status_code}: {reg.text[:200]}",
                        flush=True,
                    )
        except Exception as e:
            print(f"Heartbeat warning: {e}", flush=True)
        time.sleep(240 if registered_ok else 15)


if __name__ == "__main__":
    main()
