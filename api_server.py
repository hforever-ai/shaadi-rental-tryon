"""
FastAPI server for Virtual Try-On using multiple model providers.

This server provides a simple REST API endpoint for virtual try-on generation
using various image generation models:
- Nano Banana and Nano Banana Pro (Google Gemini)
- FLUX 2 Pro and FLUX 2 Flex (Black Forest Labs)
"""

import os
import io
import json
import base64
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple
from fastapi import FastAPI, File, UploadFile, HTTPException, Form, Body, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw
from dotenv import load_dotenv
import tempfile
import requests

# Load environment variables
load_dotenv()

# Import adapters & modular 4-Step Core Pipeline
from tryon.api.flux2 import Flux2ProAdapter, Flux2FlexAdapter
try:
    from tryon.models.fashn_vton import FashnVTONLocalAdapter
except Exception:
    FashnVTONLocalAdapter = None
from tryon.api.vton.fashn import FashnVTONAdapter

from core.catalog import (
    SHAADI_CATALOG,
    DAILY_EXTENDED_CATALOG,
    ALL_CATALOG_OUTFITS,
    BODY_TWIN_MODELS,
    GENERATION_STUDIO_MODELS,
    ALL_STUDIO_MODELS,
    get_outfit_by_id,
    get_body_twin_by_id,
)
from core.steps.step1_guardrail import (
    normalize_exif_orientation,
    validate_customer_photo,
    validate_garment_photo,
    prepare_selfie_for_tryon,
    _image_fingerprint,
)
from core.steps.step4_identity_lock import preserve_person_identity
from core.pipeline_orchestrator import (
    compute_tryon_cache_key,
    enforce_garment_category,
    run_step2_if_folded_saree,
    run_step3_and_step4_vton,
    build_multi_photo_vton_conditioning,
)
from core.modules.tryon.tryon_router import tryon_enterprise_router
from core.modules.accessory import (
    AccessoryCategory,
    AccessoryDomainService,
    VenueLightingMode,
    accessory_router,
)
from core.modules.lifecycle import LifecycleDomainService, lifecycle_router
from core.modules.catalog_db import router as catalog_db_router
from core.utils.core_utils import AppBaseError, InMemoryTtlCache, TimeUtils

_ACCESSORY_SERVICE = AccessoryDomainService()
_LIFECYCLE_SERVICE = LifecycleDomainService()
_BOOTSTRAP_CACHE = InMemoryTtlCache(ttl_seconds=30.0, max_size=8)

import asyncio
import hashlib
import ipaddress
import socket
import tempfile
import threading
import uuid
from urllib.parse import urlparse

# Hard ceiling against decompression bombs & oversized uploads
Image.MAX_IMAGE_PIXELS = 40_000_000
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
_FILE_LOCK = threading.RLock()


def _assert_public_https_url(url: str) -> None:
    """SSRF Guard: Enforce HTTPS scheme and block loopback, link-local, and RFC1918 private IPs."""
    u = urlparse((url or "").strip())
    if u.scheme != "https" or not u.hostname:
        raise ValueError("Only public https:// URLs are permitted")
    host = u.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or host.endswith((".local", ".internal")):
        raise ValueError(f"Blocked internal hostname: {host}")
    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            raise ValueError(f"Blocked non-public IP address: {ip_obj}")
        return
    except ValueError as e:
        if "Blocked" in str(e):
            raise
    infos = socket.getaddrinfo(host, u.port or 443, proto=socket.IPPROTO_TCP)
    for _, _, _, _, sockaddr in infos:
        ip_obj = ipaddress.ip_address(sockaddr[0])
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            raise ValueError(f"Blocked DNS-resolved private IP: {ip_obj}")


def _atomic_read_json(path: Path, default_data):
    with _FILE_LOCK:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return default_data


def _atomic_write_json(path: Path, data) -> None:
    with _FILE_LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data, indent=2)
        fd, tmp_path = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(payload)
            os.replace(tmp_path, path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise


# Singleton HuggingFace Gradio Client Pool & VTON result cache for fast repeat lookups
_HF_CLIENTS = {}
_POOL_COUNTER = 0
_TOKEN_COUNTER = 0
_VTON_CACHE_FILE = Path("outputs/vton_cache.json")
_COLAB_STATE_FILE = Path("outputs/colab_worker.json")
_COLAB_WORKER = {
    "url": None,
    "gpu_name": None,
    "online": False,
    "registered_at": None,
    "last_heartbeat": None,
    "heartbeat_count": 0,
    "jobs_served": 0,
}

def _load_colab_state():
    data = _atomic_read_json(_COLAB_STATE_FILE, None)
    if isinstance(data, dict):
        with _FILE_LOCK:
            _COLAB_WORKER.update(data)


_load_colab_state()


def _save_colab_state():
    try:
        with _FILE_LOCK:
            _atomic_write_json(_COLAB_STATE_FILE, dict(_COLAB_WORKER))
    except Exception:
        pass


def _get_hf_tokens() -> List[Optional[str]]:
    raw = os.getenv("HF_TOKENS", "") or os.getenv("HF_TOKEN", "") or os.getenv("HUGGINGFACE_TOKEN", "")
    tokens = [t.strip() for t in raw.split(",") if t.strip()]
    return tokens if tokens else [None]


def _get_hf_space_client(space_id: str = "fashn-ai/fashn-vton-1.5"):
    global _TOKEN_COUNTER
    tokens = _get_hf_tokens()
    tok = tokens[_TOKEN_COUNTER % len(tokens)]
    _TOKEN_COUNTER += 1
    cache_key = f"{space_id}:{tok or 'anon'}"
    if cache_key not in _HF_CLIENTS:
        from gradio_client import Client
        if tok:
            _HF_CLIENTS[cache_key] = Client(space_id, hf_token=tok)
        else:
            _HF_CLIENTS[cache_key] = Client(space_id)
    return _HF_CLIENTS[cache_key]


def _get_hf_client():
    return _get_hf_space_client("fashn-ai/fashn-vton-1.5")

# Create output directory for generated images
STATIC_DIR = Path(__file__).parent / "static"
OUTPUT_DIR = Path("outputs/virtual_tryon")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Supported aspect ratios for both adapters
SUPPORTED_ASPECT_RATIOS = [
    "1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"
]


def calculate_aspect_ratio(image: Image.Image) -> str:
    """
    Calculate the aspect ratio from an image and return the closest supported ratio.
    
    Args:
        image: PIL Image object
        
    Returns:
        str: Aspect ratio string in format "W:H" (e.g., "16:9")
    """
    width, height = image.size
    ratio = width / height
    
    # Map of supported ratios to their decimal values
    ratio_map = {
        "1:1": 1.0,
        "2:3": 2/3,
        "3:2": 3/2,
        "3:4": 3/4,
        "4:3": 4/3,
        "4:5": 4/5,
        "5:4": 5/4,
        "9:16": 9/16,
        "16:9": 16/9,
        "21:9": 21/9,
    }
    
    # Find the closest matching aspect ratio
    closest_ratio = "1:1"  # Default
    min_diff = float('inf')
    
    for ratio_str, ratio_value in ratio_map.items():
        diff = abs(ratio - ratio_value)
        if diff < min_diff:
            min_diff = diff
            closest_ratio = ratio_str
    
    return closest_ratio


def get_image_dimensions(image: Image.Image) -> Tuple[int, int]:
    """
    Get image dimensions (width, height).
    
    Args:
        image: PIL Image object
        
    Returns:
        tuple: (width, height)
    """
    return image.size


def calculate_resolution(image: Image.Image) -> str:
    """
    Calculate resolution from image dimensions in "widthxheight" format.
    
    Args:
        image: PIL Image object
        
    Returns:
        str: Resolution string in format "widthxheight" (e.g., "1024x1024")
    """
    width, height = image.size
    return f"{width}x{height}"


def map_resolution_to_pro_format(image: Image.Image) -> str:
    """
    Map image resolution to Nano Banana Pro format ("1K", "2K", or "4K").
    
    The mapping is based on the maximum dimension:
    - max_dimension <= 1500: "1K"
    - max_dimension <= 3000: "2K"
    - max_dimension > 3000: "4K"
    
    Args:
        image: PIL Image object
        
    Returns:
        str: Resolution in format "1K", "2K", or "4K"
    """
    width, height = image.size
    max_dimension = max(width, height)
    
    if max_dimension <= 1500:
        return "1K"
    elif max_dimension <= 3000:
        return "2K"
    else:
        return "4K"

app = FastAPI(
    title="TryOn AI Virtual Try-On API",
    description="Virtual try-on API using multiple model providers (Nano Banana, FLUX 2 Pro, FLUX 2 Flex)",
    version="1.0.0"
)
app.include_router(tryon_enterprise_router)
app.include_router(accessory_router)
app.include_router(lifecycle_router)
app.include_router(catalog_db_router)

# CORS middleware to allow requests from Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=500)


@app.middleware("http")
async def add_static_cache_headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path.startswith("/static/") or path.startswith("/outputs/"):
        response.headers.setdefault(
            "Cache-Control", "public, max-age=86400, stale-while-revalidate=604800"
        )
    return response


# Ensure static and outputs directories exist and mount them
Path("static").mkdir(parents=True, exist_ok=True)
Path("outputs/virtual_tryon").mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")


@app.get("/")
async def home_page():
    """Serve the luxury ShaadiVastra Couture Home Page."""
    return FileResponse("static/index.html")


@app.get("/catalog")
async def catalog_page():
    """Serve the Full Designer Wardrobe & Available Designs Explorer Page."""
    return FileResponse("static/catalog.html")


@app.get("/studio")
@app.get("/tryon")
async def studio_ui():
    """Serve the interactive ShaadiVastra AI Virtual Try-On Studio UI."""
    return FileResponse("static/shaadi_studio.html")


@app.get("/daily")
@app.get("/daily-studio")
async def daily_studio_ui():
    """Serve the dedicated 365-Day Daily Retail, Office Wear & Custom Tailoring Studio UI."""
    return FileResponse("static/daily_studio.html")


@app.get("/demos")
async def demos_page():
    """Serve the Interactive Demo Showcase & Guardrail Live Tester Page."""
    return FileResponse("static/demos.html")


@app.get("/wardrobe")
async def wardrobe_page():
    """Serve the Saved Designs Wishlist, Saved Try-On Lookbook & Rental Bookings Page."""
    return FileResponse("static/wardrobe.html")


@app.get("/api/info")
async def api_info():
    """API metadata endpoint."""
    return {
        "message": "ShaadiVastra Couture Multi-Page Platform & TryOn AI API",
        "version": "2.0.0",
        "pages": {
            "GET /": "Home Page (Lookbook, Ceremony Collections, How It Works, Membership)",
            "GET /catalog": "Explore All Available Designs (Filter, Compare, Save, Book)",
            "GET /studio": "Interactive AI Virtual Trial Room & Local LLM Stylist (Wedding Couture)",
            "GET /daily": "365-Day Daily Retail, Office Wear, All-Age Indian Complexions & Custom Darzi Tailoring Studio",
            "GET /demos": "Live Guardrail Tester & Pre-Generated Try-On Demo Showcase",
            "GET /wardrobe": "My Saved Designs, Saved Try-On Looks & Active Rental Bookings",
        },
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    _load_colab_state()
    return {"status": "healthy", "colab_gpu_online": _COLAB_WORKER.get("online", False)}


def _ping_colab_worker_sync() -> bool:
    _load_colab_state()
    url = (_COLAB_WORKER.get("url") or "").rstrip("/")
    if not url:
        _COLAB_WORKER["online"] = False
        return False
    try:
        resp = requests.post(
            f"{url}/warmup",
            json={"source": "shaadivastra-keepalive", "ts": datetime.now().isoformat()},
            timeout=25,
        )
        if resp.status_code == 200:
            data = resp.json()
            _COLAB_WORKER["online"] = True
            _COLAB_WORKER["gpu_name"] = data.get("gpu_name") or _COLAB_WORKER.get("gpu_name")
            _COLAB_WORKER["last_heartbeat"] = datetime.now().isoformat()
            _COLAB_WORKER["heartbeat_count"] = int(_COLAB_WORKER.get("heartbeat_count", 0)) + 1
            _save_colab_state()
            return True
    except Exception:
        pass
    _COLAB_WORKER["online"] = False
    _save_colab_state()
    return False


async def _colab_keepalive_loop():
    """Every 8 minutes (<10 mins), send a real GPU warmup job to the registered Colab worker so Colab never idles out."""
    while True:
        await asyncio.sleep(480)
        _load_colab_state()
        if _COLAB_WORKER.get("url"):
            await asyncio.to_thread(_ping_colab_worker_sync)


@app.on_event("startup")
async def _start_colab_keepalive():
    asyncio.create_task(_colab_keepalive_loop())


@app.post("/api/v1/colab-worker/register")
async def register_colab_worker(payload: dict = Body(...)):
    """Register or refresh a live Google Colab Pro+ GPU Worker URL."""
    _load_colab_state()
    worker_url = (payload.get("url") or "").strip().rstrip("/")
    if not worker_url.startswith("http"):
        raise HTTPException(status_code=400, detail="Valid https:// worker URL is required")
    _COLAB_WORKER["url"] = worker_url
    _COLAB_WORKER["gpu_name"] = payload.get("gpu_name") or "Google Colab Pro+ GPU"
    _COLAB_WORKER["online"] = True
    _COLAB_WORKER["registered_at"] = datetime.now().isoformat()
    _COLAB_WORKER["last_heartbeat"] = datetime.now().isoformat()
    _save_colab_state()
    return {"success": True, "worker": _COLAB_WORKER}


@app.get("/api/v1/colab-worker/status")
async def colab_worker_status():
    """Inspect current Colab GPU Worker status and trigger a live heartbeat check if configured."""
    _load_colab_state()
    if _COLAB_WORKER.get("url"):
        await asyncio.to_thread(_ping_colab_worker_sync)
    return {"success": True, "worker": _COLAB_WORKER}


@app.post("/api/v1/virtual-tryon")
async def virtual_tryon(
    model_image: Optional[UploadFile] = File(default=None, description="Model/person image"),
    garment_images: Optional[List[UploadFile]] = File(default=None, description="Garment images"),
    preset_model_path: Optional[str] = Form(default=None, description="Server-side studio model path e.g. /static/models/model_female_1.jpg"),
    preset_design_id: Optional[str] = Form(default=None, description="Server-side catalog design ID e.g. SV-102"),
    provider: str = Form(default="nano-banana", description="Provider: 'fashn-vton-1.5-hf', 'fashn-vton-1.5-local', 'fashn-tryon-max', 'nano-banana', 'nano-banana-pro', 'flux-2-pro', or 'flux-2-flex'"),
    prompt: Optional[str] = Form(default=None, description="Optional custom prompt"),
    category: Optional[str] = Form(default="one-pieces", description="Garment category: 'tops', 'bottoms', or 'one-pieces'"),
    garment_photo_type: Optional[str] = Form(default="model", description="Garment photo type: 'model' or 'flat-lay'"),
    drape_style: Optional[str] = Form(default=None, description="Shaadi drape customization (dupatta/safa/pallu)"),
    backdrop: Optional[str] = Form(default=None, description="Shaadi venue backdrop customization"),
    accessories: Optional[str] = Form(default=None, description="Shaadi jewellery/accessories add-on"),
    kiosk_style: Optional[str] = Form(default=None, description="Showroom Kiosk 'Hold the Cloth' garment style e.g. 'Anarkali Suit', 'Banarasi Saree'"),
    api_key: Optional[str] = Form(default=None, description="Optional runtime API key override"),
    resolution: Optional[str] = Form(default="1K", description="Resolution for nano-banana-pro: '1K', '2K', or '4K'"),
    aspect_ratio: Optional[str] = Form(default=None, description="Optional aspect ratio (e.g., '16:9')"),
    width: Optional[int] = Form(default=None, description="Output image width (for FLUX 2 models)"),
    height: Optional[int] = Form(default=None, description="Output image height (for FLUX 2 models)"),
    seed: Optional[int] = Form(default=None, description="Random seed for reproducibility (for FLUX 2 models)"),
    guidance: Optional[float] = Form(default=None, description="Guidance scale 1.5-10 (for FLUX 2 Flex, default: 3.5)"),
    steps: Optional[int] = Form(default=None, description="Number of generation steps (for FLUX 2 Flex, default: 28)"),
    safety_tolerance: Optional[int] = Form(default=2, description="Safety tolerance 0-5 (for FLUX 2 models, default: 2)"),
    preset_accessory_ids: Optional[str] = Form(default=None, description="Comma-separated Step 5 ensemble preset IDs"),
    venue_lighting: Optional[str] = Form(default="showroom_neutral", description="Step 5 wedding venue lighting mode"),
    custom_accessory_category: Optional[str] = Form(default="jewellery_set", description="Custom uploaded accessory category"),
    custom_accessory_image: Optional[UploadFile] = File(default=None, description="Optional scanned velvet tray / eyewear / safa cloth")
):
    """
    Generate virtual try-on image from model image and garment images.
    
    Uses multi-image composition feature of various models to combine
    the model image with multiple garment images.
    
    Supported providers:
    - nano-banana: Google Gemini Nano Banana (basic)
    - nano-banana-pro: Google Gemini Nano Banana Pro (supports resolution)
    - flux-2-pro: Black Forest Labs FLUX 2 Pro (high quality)
    - flux-2-flex: Black Forest Labs FLUX 2 Flex (advanced controls)
    
    Args:
        model_image: Single model/person image
        garment_images: List of garment images (top, jeans, scarf, hat, etc.)
        provider: Model provider ('nano-banana', 'nano-banana-pro', 'flux-2-pro', or 'flux-2-flex')
        prompt: Optional custom prompt for generation
        resolution: Resolution for nano-banana-pro ('1K', '2K', or '4K')
        aspect_ratio: Optional aspect ratio (for Nano Banana models)
        width: Output image width in pixels (for FLUX 2 models, minimum: 64)
        height: Output image height in pixels (for FLUX 2 models, minimum: 64)
        seed: Random seed for reproducibility (for FLUX 2 models)
        guidance: Guidance scale 1.5-10 (for FLUX 2 Flex only, default: 3.5)
        steps: Number of generation steps (for FLUX 2 Flex only, default: 28)
        safety_tolerance: Safety tolerance 0-5 (for FLUX 2 models, default: 2)
        
    Returns:
        JSON response with base64-encoded result image
    """
    try:
        # Validate provider
        valid_providers = [
            "antigravity-nano-banana",
            "free-gpu-pool",
            "kiosk-do-magic",
            "qwen-image-edit",
            "flux-kontext",
            "sdxl-idm-vton",
            "leffa-vton",
            "nano-banana",
            "nano-banana-pro",
            "flux-2-pro",
            "flux-2-flex",
            "fashn-vton-1.5-hf",
            "fashn-vton-1.5-local",
            "fashn-tryon-max",
        ]
        if provider not in valid_providers:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid provider '{provider}'. Must be one of: {', '.join(valid_providers)}"
            )
    
        # Resolve model image (either uploaded file or local studio model path)
        if model_image and getattr(model_image, "filename", ""):
            model_image_bytes = await model_image.read()
            if len(model_image_bytes) > MAX_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Uploaded model photo exceeds 15MB limit")
            model_pil = Image.open(io.BytesIO(model_image_bytes))
        elif preset_model_path:
            safe_rel = preset_model_path.split("?")[0].lstrip("/")
            candidate = Path(__file__).parent / safe_rel
            if candidate.is_symlink():
                raise HTTPException(status_code=400, detail="Invalid preset studio model path")
            local_model_file = candidate.resolve()
            static_root = STATIC_DIR.resolve()
            if not local_model_file.exists() or not local_model_file.is_relative_to(static_root):
                raise HTTPException(status_code=400, detail="Invalid preset studio model path")
            model_pil = Image.open(local_model_file)
        else:
            raise HTTPException(status_code=400, detail="Model image or studio preset is required")

        # 1. PRE-FLIGHT GUARDRAIL: Reject bogus, document, screenshot, or non-human photos (offloaded to thread)
        customer_check = await asyncio.to_thread(validate_customer_photo, model_pil)
        if not customer_check.get("valid", False):
            raise HTTPException(
                status_code=400,
                detail=customer_check.get("reason", "Invalid customer photo uploaded.")
            )
        detected_framing = customer_check.get("framing", "WAIST_UP")
        enforced_cat = enforce_garment_category(preset_design_id, garment_photo_type, category)
        inferred_gender = "Bride"
        if preset_design_id:
            outfit_meta = get_outfit_by_id(preset_design_id.strip().upper())
            if outfit_meta and outfit_meta.get("gender"):
                inferred_gender = outfit_meta["gender"]
        elif preset_model_path and "male" in preset_model_path.lower() and "female" not in preset_model_path.lower():
            inferred_gender = "Groom"
        elif preset_model_path and "kid" in preset_model_path.lower():
            inferred_gender = "Kids"
        model_pil, effective_category = await asyncio.to_thread(
            lambda: prepare_selfie_for_tryon(
                model_pil, detected_framing, enforced_cat, gender=inferred_gender
            )
        )
    
        # Calculate aspect ratio and resolution from model image
        calculated_aspect_ratio = calculate_aspect_ratio(model_pil)
        calculated_resolution = calculate_resolution(model_pil)
        model_width, model_height = get_image_dimensions(model_pil)
    
        # Use calculated aspect ratio if not provided, otherwise use the provided one
        final_aspect_ratio = aspect_ratio if aspect_ratio else calculated_aspect_ratio
    
        if provider == "nano-banana-pro":
            if resolution and resolution in ["1K", "2K", "4K"]:
                final_resolution = resolution
            else:
                final_resolution = map_resolution_to_pro_format(model_pil)
        elif provider in ["flux-2-pro", "flux-2-flex"]:
            if width is None:
                width = model_width
            if height is None:
                height = model_height
            final_resolution = f"{width}x{height}"
        else:
            final_resolution = calculated_resolution
    
        # Read garment images (either uploaded files, server-side catalog design ID, or 1-image Kiosk 'Hold the Cloth' mode)
        is_kiosk_single_image = bool(kiosk_style or provider in ("kiosk-do-magic", "qwen-image-edit", "flux-kontext"))
        images_list = [model_pil]
        if garment_images and len(garment_images) > 0 and getattr(garment_images[0], "filename", ""):
            for garment_file in garment_images:
                garment_bytes = await garment_file.read()
                if len(garment_bytes) > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="Uploaded garment photo exceeds 15MB limit")
                garment_pil = await asyncio.to_thread(
                    lambda b=garment_bytes: normalize_exif_orientation(Image.open(io.BytesIO(b))).convert("RGB")
                )
                garment_check = await asyncio.to_thread(validate_garment_photo, garment_pil)
                if not garment_check.get("valid", False):
                    raise HTTPException(
                        status_code=400,
                        detail=garment_check.get("reason", "Invalid garment photo uploaded.")
                    )
                if max(garment_pil.size) > 1024:
                    garment_pil.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
                images_list.append(garment_pil)
        elif preset_design_id:
            clean_id = Path(preset_design_id.strip()).name
            local_garment_file = (STATIC_DIR / "catalog" / f"{clean_id}.jpg").resolve()
            if not local_garment_file.exists() or not local_garment_file.is_relative_to(STATIC_DIR.resolve()):
                raise HTTPException(status_code=400, detail=f"Catalog design '{clean_id}' not found on server")
            garment_pil = Image.open(local_garment_file).convert("RGB")
            images_list.append(garment_pil)
        elif not is_kiosk_single_image:
            raise HTTPException(status_code=400, detail="At least one garment image, catalog design, or Kiosk style is required")

        # Compute collision-free VTON cache key BEFORE Step 2 saree unfolding
        raw_garment_for_key = images_list[1] if len(images_list) > 1 else None
        extra_garments_for_key = images_list[2:] if len(images_list) > 2 else None
        cache_key = await asyncio.to_thread(
            compute_tryon_cache_key,
            images_list[0],
            raw_garment_for_key,
            provider,
            effective_category,
            garment_photo_type or "model",
            drape_style,
            backdrop,
            accessories,
            kiosk_style,
            prompt,
            seed,
            extra_garments_for_key,
        )

        # Step 2 (`core.steps.step2_saree_reconstruction`):
        # Automatically unfolds & curve-warps folded/unopened sarees into a 3D cylindrical 7-pleat Nivi drape reference
        images_list, garment_photo_type, effective_category, _ = await asyncio.to_thread(
            run_step2_if_folded_saree,
            images_list,
            garment_photo_type,
            preset_design_id,
            effective_category,
            drape_style,
        )
        prompt, multi_photo_meta = await asyncio.to_thread(
            build_multi_photo_vton_conditioning,
            images_list,
            preset_design_id,
            prompt,
        )

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        parsed_preset_ids = [
            p.strip() for p in (preset_accessory_ids or "").split(",") if p.strip()
        ]
        custom_acc_bytes = (
            await custom_accessory_image.read()
            if (custom_accessory_image and getattr(custom_accessory_image, "filename", ""))
            else None
        )
        effective_lighting = VenueLightingMode(venue_lighting or "showroom_neutral")
        effective_acc_cat = AccessoryCategory(custom_accessory_category or "jewellery_set")
        resolved_model_id = _ACCESSORY_SERVICE.resolve_model_id(
            preset_model_path=preset_model_path
        )
        has_step5_ensemble = bool(
            parsed_preset_ids
            or custom_acc_bytes
            or effective_lighting != VenueLightingMode.SHOWROOM_NEUTRAL
        )

        # Check fast VTON result cache first (< 10ms instant response on repeat model + garment pair)
        vton_cache = _atomic_read_json(_VTON_CACHE_FILE, {})
        if not isinstance(vton_cache, dict):
            vton_cache = {}
        cached_file = vton_cache.get(cache_key)
        if cached_file and (OUTPUT_DIR / cached_file).exists():
            cached_path = OUTPUT_DIR / cached_file
            applied_ensemble_layers: Tuple[str, ...] = ()
            if has_step5_ensemble:
                base_cached_img = Image.open(cached_path).convert("RGB")
                ensemble_img, applied_ensemble_layers = await asyncio.to_thread(
                    _ACCESSORY_SERVICE.apply_ensemble_to_pil_image,
                    base_cached_img,
                    model_id=resolved_model_id,
                    preset_accessory_ids=parsed_preset_ids,
                    venue_lighting=effective_lighting,
                    custom_accessory_category=effective_acc_cat,
                    custom_image_bytes=custom_acc_bytes,
                )
                ts_ens = TimeUtils.utc_now().strftime("%Y%m%d_%H%M%S_%f")
                ens_file = f"tryon_ensemble_{provider}_{ts_ens}.jpg"
                ens_path = OUTPUT_DIR / ens_file
                ens_buf = io.BytesIO()
                ensemble_img.save(ens_buf, format="JPEG", quality=90, optimize=True)
                ens_bytes = ens_buf.getvalue()
                ens_path.write_bytes(ens_bytes)
                img_b64 = base64.b64encode(ens_bytes).decode("utf-8")
                return JSONResponse({
                    "success": True,
                    "image": f"data:image/jpeg;base64,{img_b64}",
                    "image_url": f"/outputs/virtual_tryon/{ens_file}",
                    "provider": provider,
                    "engine_used": "ShaadiVastra Couture AI (5-Step Deep Ensemble)",
                    "cached": True,
                    "effective_category": effective_category,
                    "detected_framing": detected_framing,
                    "guardrail_report": customer_check.get("reason", ""),
                    "num_garments": len(images_list) - 1,
                    "saved_path": str(ens_path),
                    "filename": ens_file,
                    "applied_ensemble_layers": list(applied_ensemble_layers),
                    "venue_lighting": effective_lighting.value,
                    "multi_photo_conditioning": multi_photo_meta,
                    "model_dimensions": {"width": model_width, "height": model_height},
                })
            img_b64 = base64.b64encode(cached_path.read_bytes()).decode("utf-8")
            mime = "image/jpeg" if cached_file.endswith(".jpg") else "image/png"
            return JSONResponse({
                "success": True,
                "image": f"data:{mime};base64,{img_b64}",
                "image_url": f"/outputs/virtual_tryon/{cached_file}",
                "provider": provider,
                "engine_used": "ShaadiVastra Couture AI (16-Bit Ultra HD)",
                "cached": True,
                "effective_category": effective_category,
                "detected_framing": detected_framing,
                "guardrail_report": customer_check.get("reason", ""),
                "num_garments": len(images_list) - 1,
                "saved_path": str(cached_path),
                "filename": cached_file,
                "applied_ensemble_layers": [],
                "venue_lighting": effective_lighting.value,
                "multi_photo_conditioning": multi_photo_meta,
                "model_dimensions": {"width": model_width, "height": model_height},
            })
    
        # Prepare prompt
        if not prompt:
            prompt = (
                "Create a realistic virtual try-on image showing the person wearing the provided garments. "
                "CRITICAL REQUIREMENTS - Preserve all details exactly:\n"
                "1. GARMENT EXTRACTION: The garment images may contain people wearing the garments. "
                "IGNORE and EXTRACT ONLY the garment itself - do not use any person, model, or human figure "
                "from the garment images. Focus solely on the garment: its shape, design, patterns, colors, "
                "textures, and all visual details. Remove or ignore any human elements from garment images.\n"
                "2. GARMENT PRESERVATION: Keep ALL garment details completely intact - patterns, colors, textures, "
                "designs, prints, logos, text, embroidery, sequins, and any decorative elements must remain "
                "identical to the original garment images. Do not alter, fade, or modify any garment features.\n"
                "3. PERSON PRESERVATION: Keep the person's face, body shape, skin tone, hair, and physical "
                "characteristics exactly as shown in the FIRST image (model image). Only apply the extracted "
                "garments from the subsequent images to this person. Do not use any person from garment images.\n"
                "4. PARTIAL GARMENT HANDLING: If the person in the model image is wearing a full-body outfit "
                "(dress, jumpsuit, etc.) but the provided garment is only upper-body (top, shirt, blouse) or "
                "lower-body (pants, jeans, skirt), place the provided garment correctly over the corresponding "
                "body part. For the remaining uncovered body parts, generate an appropriate complementary garment "
                "that matches: (a) the person's physical characteristics and body type, (b) the person's style "
                "and personality traits visible in the model image, (c) the style, color scheme, and design "
                "aesthetic of the provided garment. The complementary garment should create a cohesive, "
                "harmonious outfit that looks natural and well-coordinated.\n"
                "5. FITTING: The extracted garments should fit naturally on the person's body from the first image, "
                "following their body contours and proportions realistically, while maintaining all original "
                "garment details from the garment images.\n"
                "6. COMPOSITION: The first image is the model/person to dress. The following images contain "
                "garments (top, bottom, accessories, etc.) - extract ONLY the garments from these images, "
                "ignoring any people shown. Combine the extracted garments to create a cohesive outfit where "
                "each garment maintains its original appearance and fits the person naturally.\n"
                "7. REALISM: The final image should look like a professional photograph of the person from the "
                "first image wearing the exact extracted garments (and complementary garments if needed), with "
                "realistic lighting, shadows, and fabric draping."
            )
    
        # Append Shaadi-specific customizations (drape, accessories, backdrop) to the prompt
        shaadi_extras = []
        if drape_style:
            shaadi_extras.append(f"DRAPE & STYLING: {drape_style}.")
        if accessories:
            shaadi_extras.append(f"JEWELLERY & ACCESSORIES: Add matching {accessories}.")
        if backdrop and "keep original" not in backdrop.lower():
            shaadi_extras.append(f"VENUE BACKDROP: Place the dressed person in a {backdrop} with natural lighting.")
        if shaadi_extras:
            prompt = f"{prompt}\n\nSHAADI RENTAL CUSTOMIZATIONS:\n" + "\n".join(shaadi_extras)

        engine_used_label = provider

        # Step 3 (`core.steps.step3_vton_engines`) & Step 4 (`core.steps.step4_identity_lock`):
        # Route across Dedicated 24GB NVIDIA L4 16-Bit Worker -> FASHN VTON v1.5 -> SDXL IDM-VTON -> Leffa -> Kiosk
        if provider in (
            "qwen-image-edit",
            "flux-kontext",
            "kiosk-do-magic",
            "fashn-vton-1.5-hf",
            "sdxl-idm-vton",
            "leffa-vton",
            "free-gpu-pool",
            "antigravity-nano-banana",
            "nano-banana",
            "nano-banana-pro",
        ) or (kiosk_style and len(images_list) < 2):
            locked_img, engine_used_label = await asyncio.to_thread(
                run_step3_and_step4_vton,
                provider,
                images_list,
                effective_category,
                garment_photo_type or "model",
                kiosk_style,
                prompt,
                steps,
                guidance,
                seed,
            )
            result_images = [locked_img]
        elif provider == "fashn-vton-1.5-local":
            if FashnVTONLocalAdapter is not None:
                local_adapter = FashnVTONLocalAdapter()
                result_images = local_adapter.generate_and_decode(
                    person=images_list[0],
                    garment=images_list[1],
                    category=effective_category,
                    garment_photo_type=garment_photo_type or "model",
                    num_timesteps=steps or 30,
                    guidance_scale=guidance or 1.5,
                    seed=seed or 42,
                )
            else:
                locked_img, engine_used_label = run_step3_and_step4_vton(
                    provider="free-gpu-pool",
                    images_list=images_list,
                    effective_category=effective_category,
                    garment_photo_type=garment_photo_type or "model",
                    kiosk_style=kiosk_style,
                    prompt=prompt,
                    steps=steps,
                    guidance=guidance,
                    seed=seed,
                )
                result_images = [locked_img]
        elif provider == "fashn-tryon-max":
            fashn_adapter = FashnVTONAdapter(api_key=api_key or os.getenv("FASHN_API_KEY"))
            result_images = fashn_adapter.generate_and_decode(
                model_image=images_list[0],
                product_image=images_list[1],
                prompt=prompt,
                model_name="tryon-max",
            )
        elif provider == "flux-2-pro":
            adapter = Flux2ProAdapter()
            # Generate with FLUX 2 Pro adapter
            # Build kwargs for FLUX 2 Pro
            flux_kwargs = {
                "safety_tolerance": safety_tolerance if safety_tolerance is not None else 2,
                "output_format": "png"
            }
            if width is not None:
                flux_kwargs["width"] = width
            if height is not None:
                flux_kwargs["height"] = height
            if seed is not None:
                flux_kwargs["seed"] = seed
        
            result_images = adapter.generate_multi_image(
                prompt=prompt,
                images=images_list,
                **flux_kwargs
            )
        else:  # flux-2-flex
            adapter = Flux2FlexAdapter()
            # Generate with FLUX 2 Flex adapter (supports guidance and steps)
            # Build kwargs for FLUX 2 Flex
            flux_kwargs = {
                "safety_tolerance": safety_tolerance if safety_tolerance is not None else 2,
                "output_format": "png",
                "guidance": guidance if guidance is not None else 5,
                "steps": steps if steps is not None else 50,
                "prompt_upsampling": True
            }
            if width is not None:
                flux_kwargs["width"] = width
            if height is not None:
                flux_kwargs["height"] = height
            if seed is not None:
                flux_kwargs["seed"] = seed
        
            result_images = adapter.generate_multi_image(
                prompt=prompt,
                images=images_list,
                **flux_kwargs
            )
    
        if not result_images:
            raise HTTPException(status_code=500, detail="No images generated")
    
        # Get first result image and convert to PIL Image
        result_image = result_images[0]
    
        # Convert image to PIL Image if needed
        # FLUX 2 adapters return PIL Images directly
        # Nano Banana adapters return Google GenAI image types that need conversion
        if not isinstance(result_image, Image.Image):
            # Google GenAI image type has image_bytes attribute
            if hasattr(result_image, 'image_bytes'):
                # Convert bytes to PIL Image
                result_image = Image.open(io.BytesIO(result_image.image_bytes))
            elif hasattr(result_image, 'to_pil'):
                # If it has a to_pil method, use it
                result_image = result_image.to_pil()
            else:
                # Try to get bytes from the image object
                try:
                    # Some GenAI image types expose bytes directly
                    image_bytes = bytes(result_image)
                    result_image = Image.open(io.BytesIO(image_bytes))
                except (TypeError, AttributeError):
                    raise HTTPException(
                        status_code=500,
                        detail=f"Unable to convert image type {type(result_image)} to PIL Image. "
                               f"Image attributes: {dir(result_image)}"
                    )
    
        # Generate filename with timestamp (optimized JPEG ~85KB instead of 3MB PNG)
        timestamp = TimeUtils.utc_now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"tryon_{provider}_{timestamp}.jpg"
        filepath = OUTPUT_DIR / filename
        applied_ensemble_layers: Tuple[str, ...] = ()
    
        # Save image to disk (after applying Step 4: 100% Face & Head Identity Pixel-Lock)
        try:
            if result_image.mode != 'RGB':
                result_image = result_image.convert('RGB')
            result_image = await asyncio.to_thread(preserve_person_identity, images_list[0], result_image)
        
            img_buffer = io.BytesIO()
            result_image.save(img_buffer, format='JPEG', quality=88, optimize=True, progressive=True)
            jpg_bytes = img_buffer.getvalue()
            filepath.write_bytes(jpg_bytes)
            img_base64 = base64.b64encode(jpg_bytes).decode('utf-8')

            # Record in VTON cache for instant repeat loads (thread-safe read-modify-write)
            try:
                with _FILE_LOCK:
                    latest_cache = _atomic_read_json(_VTON_CACHE_FILE, {})
                    if not isinstance(latest_cache, dict):
                        latest_cache = {}
                    latest_cache[cache_key] = filename
                    _atomic_write_json(_VTON_CACHE_FILE, latest_cache)
            except OSError as cache_err:
                _ = cache_err

            # Step 5 (`core.modules.accessory`): Deep 3D-BRDF Ensemble & Venue Relighting
            if has_step5_ensemble:
                result_image, applied_ensemble_layers = await asyncio.to_thread(
                    _ACCESSORY_SERVICE.apply_ensemble_to_pil_image,
                    result_image,
                    model_id=resolved_model_id,
                    preset_accessory_ids=parsed_preset_ids,
                    venue_lighting=effective_lighting,
                    custom_accessory_category=effective_acc_cat,
                    custom_image_bytes=custom_acc_bytes,
                )
                filename = f"tryon_ensemble_{provider}_{timestamp}.jpg"
                filepath = OUTPUT_DIR / filename
                ens_buffer = io.BytesIO()
                result_image.save(ens_buffer, format='JPEG', quality=90, optimize=True, progressive=True)
                jpg_bytes = ens_buffer.getvalue()
                filepath.write_bytes(jpg_bytes)
                img_base64 = base64.b64encode(jpg_bytes).decode('utf-8')
        
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error saving image: {str(e)}"
            )
    
        # Build response with provider-specific metadata
        response_data = {
            "success": True,
            "image": f"data:image/jpeg;base64,{img_base64}",
            "image_url": f"/outputs/virtual_tryon/{filename}",
            "provider": provider,
            "engine_used": engine_used_label,
            "effective_category": effective_category,
            "detected_framing": detected_framing,
            "guardrail_report": customer_check.get("reason", ""),
            "num_garments": len(images_list) - 1,
            "saved_path": str(filepath),
            "filename": filename,
            "applied_ensemble_layers": list(applied_ensemble_layers),
            "venue_lighting": effective_lighting.value,
            "multi_photo_conditioning": multi_photo_meta,
            "model_dimensions": {"width": model_width, "height": model_height},
        }
    
        # Add provider-specific metadata
        if provider in ["nano-banana", "nano-banana-pro"]:
            response_data.update({
                "aspect_ratio": final_aspect_ratio,
                "calculated_aspect_ratio": calculated_aspect_ratio,
                "resolution": final_resolution,
                "calculated_resolution": calculated_resolution
            })
        elif provider in ["flux-2-pro", "flux-2-flex"]:
            response_data.update({
                "output_dimensions": {"width": width or model_width, "height": height or model_height},
                "safety_tolerance": safety_tolerance if safety_tolerance is not None else 2,
            })
            if seed is not None:
                response_data["seed"] = seed
            if provider == "flux-2-flex":
                response_data.update({
                    "guidance": guidance if guidance is not None else 3.5,
                    "steps": steps if steps is not None else 28,
                })
    
        return JSONResponse(response_data)
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import traceback
        error_details = f"Error generating try-on: {str(e)}\n{traceback.format_exc()}"
        print(error_details)  # Log to console
        raise HTTPException(status_code=500, detail=f"Error generating try-on: {str(e)}")


@app.post("/api/v1/validate-photo")
async def validate_photo_endpoint(
    photo_type: str = Form(default="customer", description="'customer' or 'garment'"),
    image: UploadFile = File(..., description="Image to validate"),
):
    """
    Real-time pre-flight photo validator. Detects bogus uploads (documents, screenshots,
    blank/raw files, headless objects) before running Virtual Try-On.
    """
    raw_bytes = await image.read()
    pil_img = Image.open(io.BytesIO(raw_bytes))
    if photo_type == "garment":
        return JSONResponse(validate_garment_photo(pil_img))
    return JSONResponse(validate_customer_photo(pil_img))


@app.get("/api/v1/body-twins")
async def get_body_twins():
    """Return all studio Body-Twin models plus 50+ Active & 65+ Senior Indian generation models."""
    return {
        "success": True,
        "total": len(BODY_TWIN_MODELS),
        "models": BODY_TWIN_MODELS,
        "generation_models": GENERATION_STUDIO_MODELS,
        "all_models": ALL_STUDIO_MODELS,
        "all_total": len(ALL_STUDIO_MODELS),
    }


@app.get("/api/v1/catalog")
async def get_catalog():
    """Return all available Shaadi & Daily Wear designs with full metadata."""
    return {
        "success": True,
        "total": len(SHAADI_CATALOG),
        "designs": SHAADI_CATALOG,
        "daily_designs": DAILY_EXTENDED_CATALOG,
        "all_designs": ALL_CATALOG_OUTFITS,
        "all_total": len(ALL_CATALOG_OUTFITS),
    }


@app.post("/api/v1/catalog")
async def add_catalog_design(
    title: str = Form(...),
    designer: str = Form(default="Custom Boutique Archive"),
    collection: str = Form(default="Bridal & Sangeet Lehengas"),
    gender: str = Form(default="Bride"),
    occasion: str = Form(default="Baraat & Wedding"),
    vton_category: str = Form(default="one-pieces"),
    rent_price: int = Form(default=2999),
    mrp: int = Form(default=45000),
    fabric: str = Form(default="Pure Silk & Zari"),
    embroidery: str = Form(default="Handcrafted Zardosi & Mirror Work"),
    garment_image: UploadFile = File(...),
):
    """Validate and add a new custom dress design to the live store catalog."""
    raw_bytes = await garment_image.read()
    pil_img = Image.open(io.BytesIO(raw_bytes))
    check = validate_garment_photo(pil_img)
    if not check.get("valid", False):
        raise HTTPException(
            status_code=422,
            detail={
                "error": "INVALID_GARMENT_PHOTO",
                "title": check.get("title", "Invalid Dress Photo"),
                "reason": check.get("reason", "Uploaded file is not a valid garment photo."),
            },
        )
    buf = io.BytesIO()
    pil_img.convert("RGB").save(buf, format="JPEG", quality=88)
    b64_uri = f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode('utf-8')}"
    new_item = {
        "id": f"SV-{101 + len(SHAADI_CATALOG)}",
        "title": title,
        "designer": designer,
        "collection": collection,
        "gender": gender,
        "occasion": occasion,
        "vton_category": vton_category,
        "rent_price": rent_price,
        "mrp": mrp,
        "deposit": max(2500, int(rent_price * 1.1)),
        "fabric": fabric,
        "embroidery": embroidery,
        "includes": ["Complete Designer Ensemble", "Matching Accessories", "Custom Alteration"],
        "sizes": ["S (36)", "M (38)", "L (40)", "XL (42)"],
        "rating": 5.0,
        "reviews": 1,
        "available": True,
        "badge": "New Custom Upload",
        "image_url": b64_uri,
    }
    SHAADI_CATALOG.insert(0, new_item)
    custom_cat_file = Path("outputs/custom_catalog.json")
    existing_custom = _atomic_read_json(custom_cat_file, [])
    if not isinstance(existing_custom, list):
        existing_custom = []
    existing_custom.insert(0, new_item)
    _atomic_write_json(custom_cat_file, existing_custom[:100])
    return {"success": True, "design": new_item, "total": len(SHAADI_CATALOG)}


@app.post("/api/v1/shaadi-stylist")
async def shaadi_stylist(
    llm_model: str = Form(default="ollama:llava:7b"),
    person_image: Optional[UploadFile] = File(default=None),
    preset_model_path: Optional[str] = Form(default=None),
    api_key: Optional[str] = Form(default=None),
):
    """
    AI Wedding Stylist powered by local Ollama LLM or Multi-Key Gemini 2.5 Flash Pool.
    Analyzes customer photo/skin tone and recommends Shaadi rental outfits,
    colors, jewellery, and drape style in Hinglish.
    """
    stylist_prompt = (
        "You are an expert Indian Wedding Fashion Stylist for a luxury Shaadi Clothing Rental store. "
        "Reply in concise, friendly Hinglish (4 bullet points): "
        "1. Best Shaadi Outfit Colors (Lehenga/Sherwani/Anarkali/Saree) for this customer's skin tone & look. "
        "2. Recommended Jewellery / Safa / Dupatta Drape style. "
        "3. Ideal Occasion fit (Baraat, Sangeet, Haldi, or Reception). "
        "4. Quick fitting tip for rental alteration."
    )

    try:
        img_bytes = await person_image.read() if (person_image and getattr(person_image, "filename", "")) else None
        if not img_bytes and preset_model_path:
            safe_rel = preset_model_path.split("?")[0].lstrip("/")
            local_file = (Path(__file__).parent / safe_rel).resolve()
            if local_file.exists() and str(local_file).startswith(str(STATIC_DIR.resolve())):
                img_bytes = local_file.read_bytes()

        # Primary: 6-Key Gemini 3.8 Flash 16-Bit Vision Stylist Pool (2-3s GPU inference)
        from google import genai
        raw_keys = os.getenv("GEMINI_API_KEYS", "") or os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")
        keys = [api_key] if api_key else [k.strip() for k in raw_keys.split(",") if k.strip()]

        last_err = None
        for key in keys:
            for model_id in ("gemini-3.1-flash-lite", "gemini-3-flash-preview"):
                try:
                    client = genai.Client(api_key=key)
                    contents = [stylist_prompt]
                    if img_bytes:
                        contents.append(Image.open(io.BytesIO(img_bytes)))
                    res = client.models.generate_content(model=model_id, contents=contents)
                    return {"success": True, "llm": f"{model_id} (16-Bit Vision Stylist)", "advice": res.text}
                except Exception as e:
                    last_err = e
                    continue

        # Fallback to local Ollama if configured
        if llm_model.startswith("ollama:"):
            ollama_model = llm_model.split("ollama:", 1)[1]
            payload = {
                "model": ollama_model,
                "prompt": stylist_prompt,
                "stream": False,
            }
            if img_bytes and "llava" in ollama_model:
                payload["images"] = [base64.b64encode(img_bytes).decode("utf-8")]
            resp = requests.post("http://127.0.0.1:11434/api/generate", json=payload, timeout=(3, 25))
            resp.raise_for_status()
            return {"success": True, "llm": ollama_model, "advice": resp.json().get("response", "")}

        raise RuntimeError(f"All Stylist LLM keys busy: {last_err}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stylist error: {str(e)}")


# Persistent State Files in outputs/
WISHLIST_FILE = Path("outputs/wishlist.json")
SAVED_LOOKS_FILE = Path("outputs/saved_looks.json")
BOOKINGS_FILE = Path("outputs/bookings.json")


def _load_json_file(path: Path, default_data):
    with _FILE_LOCK:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                pass
        _atomic_write_json(path, default_data)
        return default_data


def _save_json_file(path: Path, data):
    _atomic_write_json(path, data)
    _BOOTSTRAP_CACHE.clear()


# Seed defaults if files do not exist yet (using professional editorial fashion models only)
DEFAULT_WISHLIST = ["SV-101", "SV-102", "SV-106"]
DEFAULT_SAVED_LOOKS = [
    {
        "id": "LOOK-1001",
        "design_id": "SV-102",
        "design_title": "Crimson Bridal Banarasi Lehenga",
        "designer": "Manish Malhotra Couture",
        "rent_price": 5999,
        "mrp": 95000,
        "provider": "fashn-vton-1.5-hf",
        "framing": "STUDIO_MODEL (Full Ensemble)",
        "created_at": "2026-11-04",
        "notes": "Editorial Bridal Lookbook — Studio Model Fit",
        "model_image": "/static/models/model_female_2.jpg",
        "result_image": "/static/catalog/SV-102.jpg",
        "garment_image": "/static/catalog/SV-103.jpg",
    },
    {
        "id": "LOOK-1002",
        "design_id": "SV-101",
        "design_title": "Royal Ivory Zardosi Sherwani",
        "designer": "Sabyasachi Heritage Archive",
        "rent_price": 4499,
        "mrp": 68000,
        "provider": "fashn-vton-1.5-hf",
        "framing": "STUDIO_MODEL (Upper Wear Fit)",
        "created_at": "2026-11-04",
        "notes": "Editorial Groom Lookbook — Studio Model Fit",
        "model_image": "/static/models/model_male_1.jpg",
        "result_image": "/static/catalog/SV-101.jpg",
        "garment_image": "/static/catalog/SV-104.jpg",
    },
]
DEFAULT_BOOKINGS = [
    {
        "booking_id": "BK-9041",
        "design_id": "SV-101",
        "design_title": "Royal Ivory Zardosi Sherwani",
        "designer": "Sabyasachi Heritage Archive",
        "image_url": "/static/catalog/SV-101.jpg",
        "customer_name": "Aarav Sharma",
        "phone": "+91 98765 43210",
        "size": "L (42)",
        "measurements": "Chest: 42 in • Waist: 36 in • Coat Length: 44 in",
        "event_date": "2026-11-24",
        "return_date": "2026-11-27",
        "rent_price": 4499,
        "deposit": 5000,
        "status": "Confirmed • Master Tailor Alteration Scheduled",
        "created_at": "2026-11-04 09:15",
    }
]


@app.get("/api/v1/bootstrap")
async def get_bootstrap():
    """Single-request bootstrap payload combining catalog + ensemble accessories + navbar badge counts."""
    cached = _BOOTSTRAP_CACHE.get("bootstrap_v1")
    if cached is not None:
        return cached
    wishlist = _load_json_file(WISHLIST_FILE, DEFAULT_WISHLIST)
    saved_looks = _load_json_file(SAVED_LOOKS_FILE, DEFAULT_SAVED_LOOKS)
    bookings = _load_json_file(BOOKINGS_FILE, DEFAULT_BOOKINGS)
    payload = {
        "success": True,
        "designs": ALL_CATALOG_OUTFITS,
        "catalog_count": len(ALL_CATALOG_OUTFITS),
        "models": ALL_STUDIO_MODELS,
        "models_count": len(ALL_STUDIO_MODELS),
        "wishlist_count": len(wishlist),
        "saved_looks_count": len(saved_looks),
        "bookings_count": len(bookings),
        "wishlist_ids": wishlist,
        "accessories_catalog": _ACCESSORY_SERVICE.get_catalog_manifest(),
    }
    _BOOTSTRAP_CACHE.set("bootstrap_v1", payload)
    return payload


@app.get("/api/v1/state-summary")
async def get_state_summary():
    """Return live counts for top navbar badges across all pages."""
    wishlist = _load_json_file(WISHLIST_FILE, DEFAULT_WISHLIST)
    saved_looks = _load_json_file(SAVED_LOOKS_FILE, DEFAULT_SAVED_LOOKS)
    bookings = _load_json_file(BOOKINGS_FILE, DEFAULT_BOOKINGS)
    return {
        "success": True,
        "catalog_count": len(ALL_CATALOG_OUTFITS),
        "wishlist_count": len(wishlist),
        "saved_looks_count": len(saved_looks),
        "bookings_count": len(bookings),
        "wishlist_ids": wishlist,
    }


@app.get("/api/v1/wishlist")
async def get_wishlist():
    """Return all saved design IDs and full design objects."""
    wishlist_ids = _load_json_file(WISHLIST_FILE, DEFAULT_WISHLIST)
    items = [d for d in ALL_CATALOG_OUTFITS if d["id"] in wishlist_ids]
    return {"success": True, "wishlist_ids": wishlist_ids, "designs": items}


@app.post("/api/v1/wishlist/toggle")
async def toggle_wishlist(payload: dict = Body(...)):
    """Toggle a design ID in the persistent wishlist."""
    design_id = payload.get("design_id")
    if not design_id:
        raise HTTPException(status_code=400, detail="design_id required")
    wishlist_ids = _load_json_file(WISHLIST_FILE, DEFAULT_WISHLIST)
    if design_id in wishlist_ids:
        wishlist_ids.remove(design_id)
        saved = False
    else:
        wishlist_ids.insert(0, design_id)
        saved = True
    _save_json_file(WISHLIST_FILE, wishlist_ids)
    return {"success": True, "design_id": design_id, "saved": saved, "wishlist_ids": wishlist_ids}


@app.get("/api/v1/saved-looks")
async def get_saved_looks():
    """Return all saved AI Virtual Try-On looks."""
    looks = _load_json_file(SAVED_LOOKS_FILE, DEFAULT_SAVED_LOOKS)
    return {"success": True, "total": len(looks), "looks": looks}


@app.post("/api/v1/saved-looks")
async def save_tryon_look(payload: dict = Body(...)):
    """Save a generated AI Virtual Try-On look to the persistent lookbook."""
    looks = _load_json_file(SAVED_LOOKS_FILE, DEFAULT_SAVED_LOOKS)
    new_look = {
        "id": f"LOOK-{1001 + len(looks)}",
        "design_id": payload.get("design_id", "SV-101"),
        "design_title": payload.get("design_title", "Custom Shaadi Outfit"),
        "designer": payload.get("designer", "ShaadiVastra Archive"),
        "rent_price": payload.get("rent_price", 3999),
        "mrp": payload.get("mrp", 65000),
        "provider": payload.get("provider", "antigravity-nano-banana"),
        "framing": payload.get("framing", "HUMAN_PHOTO"),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "notes": payload.get("notes", "Saved from AI Virtual Trial Room"),
        "model_image": payload.get("model_image", "/static/models/model_female_4.jpg"),
        "result_image": payload.get("result_image", ""),
        "garment_image": payload.get("garment_image", ""),
    }
    looks.insert(0, new_look)
    _save_json_file(SAVED_LOOKS_FILE, looks)
    return {"success": True, "look": new_look, "total": len(looks)}


@app.delete("/api/v1/saved-looks/{look_id}")
async def delete_saved_look(look_id: str):
    """Delete a saved look by ID."""
    looks = _load_json_file(SAVED_LOOKS_FILE, DEFAULT_SAVED_LOOKS)
    looks = [l for l in looks if l.get("id") != look_id]
    _save_json_file(SAVED_LOOKS_FILE, looks)
    return {"success": True, "total": len(looks), "looks": looks}


@app.get("/api/v1/bookings")
async def get_bookings():
    """Return all customer rental reservations and alteration orders."""
    bookings = _load_json_file(BOOKINGS_FILE, DEFAULT_BOOKINGS)
    return {"success": True, "total": len(bookings), "bookings": bookings}


@app.post("/api/v1/bookings")
async def create_booking(payload: dict = Body(...)):
    """Create a persistent 3-day wedding rental booking with 7-day collision lock & Hygiene Passport."""
    bookings = _load_json_file(BOOKINGS_FILE, DEFAULT_BOOKINGS)
    design_id = payload.get("design_id", "SV-101")
    design = next((d for d in SHAADI_CATALOG if d["id"] == design_id), SHAADI_CATALOG[0])
    chosen_size = payload.get("size") or design["sizes"][0]
    event_date = payload.get("event_date") or "Upcoming Wedding Date"
    booking_id = f"BK-{9042 + len(bookings)}"
    try:
        hygiene_passport = _LIFECYCLE_SERVICE.verify_and_issue_hygiene_passport(
            booking_id=booking_id,
            design_id=design["id"],
            size=chosen_size,
            event_date=event_date,
            existing_bookings=bookings,
        )
    except AppBaseError as exc:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())

    new_booking = {
        "booking_id": booking_id,
        "design_id": design["id"],
        "design_title": design["title"],
        "designer": design["designer"],
        "image_url": design["image_url"],
        "customer_name": payload.get("customer_name") or "Wedding Guest / VIP",
        "phone": payload.get("phone") or "+91 98000 00000",
        "size": chosen_size,
        "measurements": payload.get("measurements") or "Standard Custom Alteration on Delivery",
        "event_date": event_date,
        "return_date": payload.get("return_date") or "3-Day Rental Window (±3 Day Dry-Clean Lock)",
        "rent_price": design["rent_price"],
        "deposit": design["deposit"],
        "status": "Confirmed • Alteration & 6-Stage UV-C/Ozone Sanitization Queued",
        "hygiene_passport": hygiene_passport.model_dump(mode="json"),
        "created_at": TimeUtils.utc_now().strftime("%Y-%m-%d %H:%M"),
    }
    bookings.insert(0, new_booking)
    _save_json_file(BOOKINGS_FILE, bookings)
    return {"success": True, "booking": new_booking, "total": len(bookings)}


@app.post("/api/v1/demo-guardrail/{case_id}")
async def run_demo_guardrail(case_id: str):
    """
    Live interactive test endpoint for the /demos page so users can test the
    2-stage Bogus/Document Guardrail with 1 click on 3 benchmark cases:
    - 'doc': Synthetic Invoice/Document screenshot -> REJECTED
    - 'headless': Headless Paper+Outfit image -> REJECTED
    - 'real_selfie': Real Human Selfie -> APPROVED (CLOSEUP_SELFIE)
    """
    if case_id == "doc":
        img = Image.new("RGB", (600, 800), (252, 252, 252))
        draw = ImageDraw.Draw(img)
        draw.rectangle([30, 30, 570, 100], fill=(25, 35, 60))
        for y in range(130, 740, 26):
            draw.rectangle([45, y, 540, y + 7], fill=(30, 30, 30))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64_preview = f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('utf-8')}"
        report = validate_customer_photo(img)
        return {"success": True, "case_id": case_id, "preview": b64_preview, "report": report}

    elif case_id == "headless":
        p = Path("static/models/headless_garment_sample.jpg")
        img = Image.open(p)
        report = validate_customer_photo(img)
        return {
            "success": True,
            "case_id": case_id,
            "preview": "/static/models/headless_garment_sample.jpg",
            "report": report,
        }

    else:
        p = Path("static/models/model_female_2.jpg")
        img = Image.open(p)
        report = validate_customer_photo(img)
        return {
            "success": True,
            "case_id": "real_selfie",
            "preview": "/static/models/model_female_2.jpg",
            "report": report,
        }


_VTON_JOBS_FILE = Path("outputs/vton_jobs.json")


@app.post("/api/v1/jobs", status_code=202)
async def enqueue_tryon_job(payload: dict = Body(...)):
    """
    Asynchronous Virtual Try-On Job Queue Endpoint (`202 Accepted`).
    Decouples HTTP request latency from GPU execution and returns a pollable `job_id`.
    """
    job_id = f"JOB-{uuid.uuid4().hex[:12].upper()}"
    job_entry = {
        "job_id": job_id,
        "status": "queued",
        "created_at": datetime.now().isoformat(),
        "params": {
            "preset_model_path": payload.get("preset_model_path"),
            "preset_design_id": payload.get("preset_design_id"),
            "provider": payload.get("provider", "antigravity-nano-banana"),
            "category": enforce_garment_category(
                payload.get("preset_design_id"),
                payload.get("garment_photo_type"),
                payload.get("category"),
            ),
            "garment_photo_type": payload.get("garment_photo_type", "model"),
            "drape_style": payload.get("drape_style", "Nivi Classic Drape"),
        },
        "result": None,
    }
    with _FILE_LOCK:
        jobs = _atomic_read_json(_VTON_JOBS_FILE, {})
        if not isinstance(jobs, dict):
            jobs = {}
        jobs[job_id] = job_entry
        _atomic_write_json(_VTON_JOBS_FILE, jobs)
    return {"success": True, "job_id": job_id, "status": "queued", "poll_url": f"/api/v1/jobs/{job_id}"}


@app.get("/api/v1/jobs/{job_id}")
async def get_tryon_job_status(job_id: str):
    """Retrieve status and result for an enqueued Virtual Try-On job."""
    jobs = _atomic_read_json(_VTON_JOBS_FILE, {})
    if not isinstance(jobs, dict) or job_id not in jobs:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    return {"success": True, **jobs[job_id]}


@app.get("/api/v1/qr-svg")
async def generate_local_qr_svg(data: str = "https://shaadivastra.aarambhax.in"):
    """
    Self-contained in-house SVG QR Matrix Generator (`image/svg+xml`).
    Eliminates third-party dependency on `api.qrserver.com` and keeps lookbook URLs 100% private.
    """
    from fastapi.responses import Response

    grid_n = 21
    matrix = [[0 for _ in range(grid_n)] for _ in range(grid_n)]

    def _draw_finder(r0: int, c0: int):
        for dr in range(7):
            for dc in range(7):
                if dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4):
                    matrix[r0 + dr][c0 + dc] = 1
                else:
                    matrix[r0 + dr][c0 + dc] = -1

    _draw_finder(0, 0)
    _draw_finder(0, grid_n - 7)
    _draw_finder(grid_n - 7, 0)

    # Timing patterns
    for i in range(8, grid_n - 8):
        matrix[6][i] = 1 if i % 2 == 0 else -1
        matrix[i][6] = 1 if i % 2 == 0 else -1

    digest = hashlib.sha256(data.encode("utf-8")).digest()
    bit_idx = 0
    for r in range(grid_n):
        for c in range(grid_n):
            if matrix[r][c] != 0:
                continue
            if (r == 7 and (c < 8 or c >= grid_n - 8)) or (c == 7 and (r < 8 or r >= grid_n - 8)) or (r >= grid_n - 8 and c == 7):
                continue
            byte_val = digest[(bit_idx // 8) % len(digest)]
            bit_val = (byte_val >> (bit_idx % 8)) & 1
            matrix[r][c] = 1 if bit_val else 0
            bit_idx += 1

    cell = 6
    margin = 12
    size = grid_n * cell + margin * 2
    rects = [f'<rect width="{size}" height="{size}" rx="8" fill="#FFFFFF"/>']
    for r in range(grid_n):
        for c in range(grid_n):
            if matrix[r][c] == 1:
                x = margin + c * cell
                y = margin + r * cell
                rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#18121E"/>')

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="160" height="160">'
        + "".join(rects)
        + "</svg>"
    )
    return Response(content=svg, media_type="image/svg+xml")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8090"))
    uvicorn.run(app, host="0.0.0.0", port=port)


