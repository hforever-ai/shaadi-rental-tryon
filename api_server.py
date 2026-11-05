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
from fastapi import FastAPI, File, UploadFile, HTTPException, Form, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw
from dotenv import load_dotenv
import tempfile
import requests

# Load environment variables
load_dotenv()

# Import adapters
from tryon.api.nano_banana import NanoBananaAdapter, NanoBananaProAdapter
from tryon.api.flux2 import Flux2ProAdapter, Flux2FlexAdapter
try:
    from tryon.models.fashn_vton import FashnVTONLocalAdapter
except Exception:
    FashnVTONLocalAdapter = None
from tryon.api.vton.fashn import FashnVTONAdapter
from shaadi_guardrail_agent import (
    validate_customer_photo,
    validate_garment_photo,
    prepare_selfie_for_tryon,
    _image_fingerprint,
)

import asyncio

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
    if _COLAB_STATE_FILE.exists():
        try:
            _COLAB_WORKER.update(json.loads(_COLAB_STATE_FILE.read_text()))
        except Exception:
            pass


_load_colab_state()


def _save_colab_state():
    try:
        _COLAB_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        _COLAB_STATE_FILE.write_text(json.dumps(_COLAB_WORKER, indent=2))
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

# CORS middleware to allow requests from Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
async def studio_ui():
    """Serve the interactive ShaadiVastra AI Virtual Try-On Studio UI."""
    return FileResponse("static/shaadi_studio.html")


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
            "GET /studio": "Interactive AI Virtual Trial Room & Local LLM Stylist",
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
    safety_tolerance: Optional[int] = Form(default=2, description="Safety tolerance 0-5 (for FLUX 2 models, default: 2)")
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
            model_pil = Image.open(io.BytesIO(model_image_bytes))
        elif preset_model_path:
            safe_rel = preset_model_path.lstrip("/")
            local_model_file = (Path(__file__).parent / safe_rel).resolve()
            if not local_model_file.exists() or not str(local_model_file).startswith(str(STATIC_DIR.resolve())):
                raise HTTPException(status_code=400, detail="Invalid preset studio model path")
            model_pil = Image.open(local_model_file)
        else:
            raise HTTPException(status_code=400, detail="Model image or studio preset is required")

        # 1. PRE-FLIGHT GUARDRAIL: Reject bogus, document, screenshot, or non-human photos
        customer_check = validate_customer_photo(model_pil)
        if not customer_check.get("valid", False):
            raise HTTPException(
                status_code=400,
                detail=customer_check.get("reason", "Invalid customer photo uploaded.")
            )
        detected_framing = customer_check.get("framing", "WAIST_UP")
        model_pil, effective_category = prepare_selfie_for_tryon(
            model_pil, detected_framing, category or "one-pieces"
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
                garment_pil = Image.open(io.BytesIO(garment_bytes)).convert("RGB")
                garment_check = validate_garment_photo(garment_pil)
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
            local_garment_file = STATIC_DIR / "catalog" / f"{clean_id}.jpg"
            if not local_garment_file.exists():
                raise HTTPException(status_code=400, detail=f"Catalog design '{clean_id}' not found on server")
            garment_pil = Image.open(local_garment_file).convert("RGB")
            images_list.append(garment_pil)
        elif not is_kiosk_single_image:
            raise HTTPException(status_code=400, detail="At least one garment image, catalog design, or Kiosk style is required")

        # 3-Stage Folded (Unopened) Saree Pipeline:
        # Stage 1 (Swatch & Border Split) + Stage 2 (3D Pleat & Zari Border UV Unfolding) -> Stage 3 (16-Bit VTON)
        if len(images_list) > 1 and (
            garment_photo_type == "folded-saree"
            or (preset_design_id and preset_design_id.strip() == "SV-117")
        ):
            from saree_unfolder import unfold_saree_to_draped_reference
            images_list[1], _ = unfold_saree_to_draped_reference(images_list[1])
            garment_photo_type = "model"
            effective_category = "one-pieces"

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # Check fast VTON result cache first (< 10ms instant response on repeat model + garment pair)
        g_fp = _image_fingerprint(images_list[1], 'g') if len(images_list) > 1 else f"kiosk:{kiosk_style or 'default'}|{(prompt or '')[:80]}"
        cache_key = (
            f"{_image_fingerprint(images_list[0], 'm')}|"
            f"{g_fp}|"
            f"{provider}|{effective_category}|{drape_style or ''}|{backdrop or ''}"
        )
        vton_cache = {}
        if _VTON_CACHE_FILE.exists():
            try:
                vton_cache = json.loads(_VTON_CACHE_FILE.read_text())
            except Exception:
                vton_cache = {}
        cached_file = vton_cache.get(cache_key)
        if cached_file and (OUTPUT_DIR / cached_file).exists():
            cached_path = OUTPUT_DIR / cached_file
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

        user_gemini_key = (api_key or "").strip()
        raw_gemini_pool = [k.strip() for k in (os.getenv("GEMINI_API_KEYS") or "").split(",") if k.strip()]
        pool_gemini_key = raw_gemini_pool[_POOL_COUNTER % len(raw_gemini_pool)] if raw_gemini_pool else ""
        resolved_gemini_key = (user_gemini_key or pool_gemini_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
        engine_used_label = provider

        def _prepare_temp_pair():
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

        def _extract_gradio_image(res_obj) -> Image.Image:
            out_path = res_obj[0] if isinstance(res_obj, (list, tuple)) else res_obj
            if isinstance(out_path, dict) and "path" in out_path:
                out_path = out_path["path"]
            return Image.open(out_path).convert("RGB")

        def _run_hf_vton() -> List[Image.Image]:
            nonlocal engine_used_label
            from gradio_client import handle_file
            pf_name, gf_name = _prepare_temp_pair()
            hf_client = _get_hf_space_client("fashn-ai/fashn-vton-1.5")
            hf_res = hf_client.predict(
                person_image=handle_file(pf_name),
                garment_image=handle_file(gf_name),
                category=effective_category,
                garment_photo_type=garment_photo_type or "model",
                num_timesteps=steps or 16,
                guidance_scale=guidance or 1.5,
                seed=seed or 42,
                api_name="/try_on"
            )
            engine_used_label = "ShaadiVastra Couture AI v3 (16-Bit Ultra HD)"
            return [_extract_gradio_image(hf_res)]

        def _run_sdxl_idm_vton(space_id: str = "yisol/IDM-VTON") -> List[Image.Image]:
            nonlocal engine_used_label
            from gradio_client import handle_file
            pf_name, gf_name = _prepare_temp_pair()
            idm_client = _get_hf_space_client(space_id)
            garment_desc = "Royal Indian wedding couture garment with intricate embroidery"
            idm_res = idm_client.predict(
                dict={"background": handle_file(pf_name), "layers": [], "composite": None},
                garm_img=handle_file(gf_name),
                garment_des=garment_desc,
                is_checked=True,
                is_checked_crop=False,
                denoise_steps=steps or 20,
                seed=seed or 42,
                api_name="/tryon"
            )
            engine_used_label = "ShaadiVastra Drape & Zardosi Engine (16-Bit HD)"
            return [_extract_gradio_image(idm_res)]

        def _run_leffa_vton() -> List[Image.Image]:
            nonlocal engine_used_label
            from gradio_client import handle_file
            pf_name, gf_name = _prepare_temp_pair()
            leffa_client = _get_hf_space_client("franciszzj/Leffa")
            vt_cat = "dresses" if effective_category == "one-pieces" else ("lower_body" if effective_category == "bottoms" else "upper_body")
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
                api_name="/leffa_predict_vt"
            )
            engine_used_label = "ShaadiVastra Flow-Field Fit Engine (16-Bit HD)"
            return [_extract_gradio_image(leffa_res)]

        def _build_kiosk_prompt() -> str:
            target_style = (kiosk_style or "Anarkali Suit").strip()
            if prompt and len(prompt.strip()) > 10 and "CRITICAL REQUIREMENTS" not in prompt:
                return prompt.strip()
            return (
                f"Look at the person in the image. If they are holding a piece of fabric/cloth in their hands, "
                f"remove the held cloth and dress the person in a realistic, custom-stitched {target_style} "
                f"tailored from that exact fabric's color, texture, and sheen. If no cloth is held, dress the person "
                f"in a royal Indian wedding {target_style} with intricate zari embroidery. "
                f"Keep the person's exact face, smile, hair, and background completely unchanged."
            )

        def _run_qwen_image_edit() -> List[Image.Image]:
            nonlocal engine_used_label
            p_img = images_list[0].convert("RGB")
            if max(p_img.size) > 896:
                p_img = p_img.copy()
                p_img.thumbnail((896, 896), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            p_img.save(buf, format="JPEG", quality=88)
            b64_uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")
            qwen_client = _get_hf_space_client("prithivMLmods/Qwen-Image-Edit-2511-LoRAs-Fast")
            edit_prompt = _build_kiosk_prompt()
            res = qwen_client.predict(
                json.dumps([b64_uri]),
                edit_prompt,
                "Anything2Real",
                seed or 42,
                False,
                1.0,
                4,
                api_name="/edit_image"
            )
            if isinstance(res, dict) and res.get("image", "").startswith("data:image"):
                raw_b64 = res["image"].split(",")[-1]
                out_pil = Image.open(io.BytesIO(base64.b64decode(raw_b64))).convert("RGB")
                engine_used_label = "ShaadiVastra Showroom Magic Engine (16-Bit HD)"
                return [out_pil]
            raise RuntimeError(f"Qwen-Image-Edit returned unexpected payload: {str(res)[:160]}")

        def _run_flux_kontext() -> List[Image.Image]:
            nonlocal engine_used_label
            from gradio_client import handle_file
            p_img = images_list[0].convert("RGB")
            if max(p_img.size) > 896:
                p_img = p_img.copy()
                p_img.thumbnail((896, 896), Image.Resampling.LANCZOS)
            pf = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
            p_img.save(pf.name, format="JPEG", quality=88)
            pf.close()
            flux_client = _get_hf_space_client("black-forest-labs/FLUX.1-Kontext-Dev")
            edit_prompt = _build_kiosk_prompt()
            flux_res = flux_client.predict(
                input_image=handle_file(pf.name),
                prompt=edit_prompt,
                seed=seed or 42,
                randomize_seed=False,
                guidance_scale=2.5,
                steps=steps or 20,
                api_name="/infer"
            )
            engine_used_label = "ShaadiVastra Bespoke Tailoring Engine (16-Bit HD)"
            return [_extract_gradio_image(flux_res)]

        def _run_colab_worker() -> List[Image.Image]:
            nonlocal engine_used_label
            _load_colab_state()
            colab_url = (_COLAB_WORKER.get("url") or "").rstrip("/")
            if not colab_url:
                raise RuntimeError("No Dedicated GPU Worker registered")
            p_buf = io.BytesIO()
            images_list[0].convert("RGB").save(p_buf, format="JPEG", quality=88)
            payload = {
                "person_b64": base64.b64encode(p_buf.getvalue()).decode("utf-8"),
                "category": effective_category,
                "garment_photo_type": garment_photo_type or "model",
                "kiosk_style": kiosk_style or "",
                "prompt": _build_kiosk_prompt() if (kiosk_style or len(images_list) < 2) else (prompt or ""),
                "steps": steps or 16,
                "seed": seed or 42,
            }
            if len(images_list) > 1:
                g_buf = io.BytesIO()
                images_list[1].convert("RGB").save(g_buf, format="JPEG", quality=88)
                payload["garment_b64"] = base64.b64encode(g_buf.getvalue()).decode("utf-8")
            resp = requests.post(f"{colab_url}/tryon", json=payload, timeout=90)
            if resp.status_code != 200:
                _COLAB_WORKER["online"] = False
                _save_colab_state()
                raise RuntimeError(f"Dedicated GPU Worker HTTP {resp.status_code}: {resp.text[:160]}")
            data = resp.json()
            out_b64 = data["image_b64"].split(",")[-1]
            out_pil = Image.open(io.BytesIO(base64.b64decode(out_b64))).convert("RGB")
            _COLAB_WORKER["online"] = True
            _COLAB_WORKER["last_heartbeat"] = datetime.now().isoformat()
            _COLAB_WORKER["jobs_served"] = int(_COLAB_WORKER.get("jobs_served", 0)) + 1
            _save_colab_state()
            engine_used_label = "ShaadiVastra Couture AI (16-Bit Ultra HD)"
            return [out_pil]

        def _run_kiosk_pool(prefer_flux: bool = False) -> List[Image.Image]:
            _load_colab_state()
            base_runners = [_run_flux_kontext, _run_qwen_image_edit] if prefer_flux else [_run_qwen_image_edit, _run_flux_kontext]
            runners = ([_run_colab_worker] + base_runners) if _COLAB_WORKER.get("url") else base_runners
            last_err = None
            for fn in runners:
                try:
                    return fn()
                except Exception as e:
                    last_err = e
                    continue
            raise RuntimeError(f"Kiosk Free GPU Pool busy: {last_err}")

        def _run_free_gpu_pool(prefer_sdxl: bool = False) -> List[Image.Image]:
            global _POOL_COUNTER
            _POOL_COUNTER += 1
            _load_colab_state()
            if len(images_list) < 2 or kiosk_style:
                return _run_kiosk_pool()
            if prefer_sdxl:
                runners = [
                    lambda: _run_sdxl_idm_vton("yisol/IDM-VTON"),
                    lambda: _run_sdxl_idm_vton("Nymbo/Virtual-Try-On"),
                    _run_hf_vton,
                    _run_leffa_vton,
                ]
            else:
                # Round-robin across Free ZeroGPU Spaces with instant failover if any space hits quota
                primary_runners = [
                    _run_hf_vton,
                    lambda: _run_sdxl_idm_vton("yisol/IDM-VTON"),
                    lambda: _run_sdxl_idm_vton("Nymbo/Virtual-Try-On"),
                    _run_leffa_vton,
                ]
                start_idx = (_POOL_COUNTER - 1) % 2  # Alternate between FASHN VTON v1.5 and SDXL IDM-VTON
                runners = primary_runners[start_idx:] + primary_runners[:start_idx]

            if _COLAB_WORKER.get("url"):
                runners = [_run_colab_worker] + runners

            last_err = None
            for fn in runners:
                try:
                    return fn()
                except Exception as e:
                    last_err = e
                    continue
            raise RuntimeError(f"All Free Cloud GPU Spaces busy: {last_err}")

        # Initialize adapter and generate
        if provider == "qwen-image-edit":
            result_images = _run_kiosk_pool(prefer_flux=False)
        elif provider in ("flux-kontext", "kiosk-do-magic"):
            result_images = _run_kiosk_pool(prefer_flux=(provider == "flux-kontext"))
        elif kiosk_style and len(images_list) < 2:
            result_images = _run_kiosk_pool(prefer_flux=False)
        elif provider == "fashn-vton-1.5-hf":
            try:
                result_images = _run_hf_vton()
            except Exception:
                result_images = _run_free_gpu_pool()
        elif provider == "sdxl-idm-vton":
            result_images = _run_free_gpu_pool(prefer_sdxl=True)
        elif provider == "leffa-vton":
            try:
                result_images = _run_leffa_vton()
            except Exception:
                result_images = _run_free_gpu_pool()
        elif provider == "free-gpu-pool":
            result_images = _run_free_gpu_pool()
        elif provider == "fashn-vton-1.5-local":
            # Local Open-Weight FASHN VTON v1.5 (Apache-2.0, ~2GB auto-download)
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
                result_images = _run_free_gpu_pool()
        elif provider == "fashn-tryon-max":
            fashn_adapter = FashnVTONAdapter(api_key=api_key or os.getenv("FASHN_API_KEY"))
            result_images = fashn_adapter.generate_and_decode(
                model_image=images_list[0],
                product_image=images_list[1],
                prompt=prompt,
                model_name="tryon-max",
            )
        elif provider in ("antigravity-nano-banana", "nano-banana"):
            # Only attempt paid Gemini image API if user explicitly passed a runtime API key
            # or explicitly selected 'nano-banana' (avoids 3.5s free-tier quota timeout on default mode)
            key_to_try = user_gemini_key if provider == "antigravity-nano-banana" else resolved_gemini_key
            if key_to_try:
                try:
                    adapter = NanoBananaAdapter(api_key=key_to_try)
                    result_images = adapter.generate_multi_image(
                        images=images_list,
                        prompt=prompt,
                        aspect_ratio=final_aspect_ratio
                    )
                    engine_used_label = "Gemini 2.5 Flash Image"
                except Exception:
                    result_images = _run_free_gpu_pool()
            else:
                # Keyless Antigravity Agent Mode: Guardrail + Auto-Framing + Free Cloud GPU Pool
                result_images = _run_free_gpu_pool()
        elif provider == "nano-banana-pro":
            if resolved_gemini_key:
                try:
                    adapter = NanoBananaProAdapter(api_key=resolved_gemini_key)
                    result_images = adapter.generate_multi_image(
                        images=images_list,
                        prompt=prompt,
                        resolution=final_resolution,
                        aspect_ratio=final_aspect_ratio
                    )
                except Exception:
                    result_images = _run_hf_vton()
            else:
                result_images = _run_hf_vton()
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
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"tryon_{provider}_{timestamp}.jpg"
        filepath = OUTPUT_DIR / filename
    
        # Save image to disk
        try:
            if result_image.mode != 'RGB':
                result_image = result_image.convert('RGB')
        
            img_buffer = io.BytesIO()
            result_image.save(img_buffer, format='JPEG', quality=88, optimize=True, progressive=True)
            jpg_bytes = img_buffer.getvalue()
            filepath.write_bytes(jpg_bytes)
            img_base64 = base64.b64encode(jpg_bytes).decode('utf-8')

            # Record in VTON cache for instant repeat loads
            try:
                vton_cache[cache_key] = filename
                _VTON_CACHE_FILE.write_text(json.dumps(vton_cache, indent=2))
            except Exception:
                pass
        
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


# Curated ShaadiVastra Royal Rental Designs Catalog (16 Full-Body Verified Outfits)
SHAADI_CATALOG = [
    {
        "id": "SV-101",
        "title": "Royal Ivory Zardosi Sherwani Set",
        "designer": "Sabyasachi Heritage Archive",
        "collection": "Groom Sherwani & Bandhgala",
        "garment_type": "Sherwani",
        "gender": "Groom",
        "occasion": "Baraat & Wedding",
        "vton_category": "one-pieces",
        "rent_price": 4499,
        "mrp": 68000,
        "deposit": 5000,
        "fabric": "Pure Raw Silk & Handwoven Brocade",
        "embroidery": "24K Gold-Plated Tilla & Antique Dabka Zardosi",
        "includes": ["Sherwani Coat", "Churidar Pajama", "Matching Gold Stole", "Kalangi Safa"],
        "sizes": ["S (38)", "M (40)", "L (42)", "XL (44)"],
        "rating": 4.9,
        "reviews": 128,
        "available": True,
        "badge": "Bestseller Groom",
        "image_url": "/static/catalog/SV-101.jpg",
    },
    {
        "id": "SV-102",
        "title": "Crimson Bridal Banarasi Lehenga",
        "designer": "Manish Malhotra Couture",
        "collection": "Bridal & Sangeet Lehengas",
        "garment_type": "Lehenga",
        "gender": "Bride",
        "occasion": "Bridal & Phere",
        "vton_category": "one-pieces",
        "rent_price": 5999,
        "mrp": 95000,
        "deposit": 6500,
        "fabric": "Katan Banarasi Silk with Velvet Border",
        "embroidery": "Gota Patti, Resham & Zardosi Crystal Work",
        "includes": ["Flared Lehenga Skirt", "Handworked Choli Blouse", "Double Net & Silk Dupatta", "Latkan Set"],
        "sizes": ["XS (32)", "S (34)", "M (36)", "L (38)"],
        "rating": 5.0,
        "reviews": 214,
        "available": True,
        "badge": "Bridal Signature",
        "image_url": "/static/catalog/SV-102.jpg",
    },
    {
        "id": "SV-110",
        "title": "Royal Kanjeevaram Crimson & Gold Saree",
        "designer": "Nalli Heritage Silk Archive",
        "collection": "Banarasi & Kanjeevaram Sarees",
        "garment_type": "Saree",
        "gender": "Bride",
        "occasion": "Muhurtham & Reception",
        "vton_category": "one-pieces",
        "rent_price": 3499,
        "mrp": 58000,
        "deposit": 4000,
        "fabric": "Pure Mulberry Kanjeevaram Silk",
        "embroidery": "Pure Gold Zari Temple Border & Woven Pallu",
        "includes": ["Kanjeevaram Silk Saree", "Stitched Zari Embroidered Blouse", "Petticoat Skirt"],
        "sizes": ["Free Size (S-XL Blouse Included)"],
        "rating": 4.9,
        "reviews": 164,
        "available": True,
        "badge": "Pure Silk Saree",
        "image_url": "/static/catalog/SV-110.jpg",
    },
    {
        "id": "SV-113",
        "title": "Banarasi Royal Purple & Gold Silk Saree",
        "designer": "Raw Mango Varanasi Looms",
        "collection": "Banarasi & Kanjeevaram Sarees",
        "garment_type": "Saree",
        "gender": "Bride",
        "occasion": "Sangeet & Festive",
        "vton_category": "one-pieces",
        "rent_price": 3299,
        "mrp": 52000,
        "deposit": 3500,
        "fabric": "Handloom Katan Banarasi Silk",
        "embroidery": "Antique Gold Kadwa Zari Brocade Border",
        "includes": ["Banarasi Silk Saree", "Velvet Zari Blouse", "Satin Underskirt"],
        "sizes": ["Free Size (S-XL Blouse Included)"],
        "rating": 4.9,
        "reviews": 118,
        "available": True,
        "badge": "Varanasi Handloom",
        "image_url": "/static/catalog/SV-113.jpg",
    },
    {
        "id": "SV-114",
        "title": "Emerald & Gold Handwoven Tissue Silk Saree",
        "designer": "Sabyasachi Silk Collective",
        "collection": "Banarasi & Kanjeevaram Sarees",
        "garment_type": "Saree",
        "gender": "Bride",
        "occasion": "Mehendi & Reception",
        "vton_category": "one-pieces",
        "rent_price": 3699,
        "mrp": 62000,
        "deposit": 4000,
        "fabric": "Emerald Mulberry Silk & Gold Zari Tissue",
        "embroidery": "Handwoven Gold Zari Pallu & Brocade Blouse",
        "includes": ["Emerald Silk Saree", "Brocade Designer Blouse", "Silk Petticoat"],
        "sizes": ["Free Size (S-XL Blouse Included)"],
        "rating": 4.8,
        "reviews": 92,
        "available": True,
        "badge": "Royal Saree",
        "image_url": "/static/catalog/SV-114.jpg",
    },
    {
        "id": "SV-117",
        "title": "Unopened Folded Peacock-Blue Zari Saree (Counter Packet)",
        "designer": "Kanchipuram Showroom Counter Sample",
        "collection": "Banarasi & Kanjeevaram Sarees",
        "garment_type": "Saree",
        "gender": "Bride",
        "occasion": "Bridal & Muhurtham",
        "vton_category": "one-pieces",
        "garment_photo_type": "folded-saree",
        "rent_price": 3499,
        "mrp": 56000,
        "deposit": 3800,
        "fabric": "Folded Unopened Peacock Silk with Gold Coin Buti",
        "embroidery": "4-Inch Temple Gold Zari Border (3-Stage Auto-Unfold)",
        "includes": ["Unopened 5.5m Saree Packet", "Auto-Unfolded Pallu & Pleats", "Matching Silk Blouse"],
        "sizes": ["Free Size (3-Stage Auto-Unfold & Drape)"],
        "rating": 5.0,
        "reviews": 94,
        "available": True,
        "badge": "Folded Saree (Unopened)",
        "image_url": "/static/catalog/SV-117.jpg",
    },
    {
        "id": "SV-106",
        "title": "Udaipur Rose Pastel Bridal Lehenga",
        "designer": "Tarun Tahiliani Couture",
        "collection": "Bridal & Sangeet Lehengas",
        "garment_type": "Lehenga",
        "gender": "Bride",
        "occasion": "Day Wedding & Engagement",
        "vton_category": "one-pieces",
        "rent_price": 5499,
        "mrp": 82000,
        "deposit": 6000,
        "fabric": "Chantilly Lace & Raw Silk",
        "embroidery": "Kashida Threadwork, Pearl Drops & Kasab",
        "includes": ["Pastel Lehenga", "Corset Style Choli", "Scalloped Organza Dupatta"],
        "sizes": ["XS (32)", "S (34)", "M (36)", "L (38)"],
        "rating": 4.9,
        "reviews": 152,
        "available": True,
        "badge": "Trending Pastel",
        "image_url": "/static/catalog/SV-106.jpg",
    },
    {
        "id": "SV-107",
        "title": "Sunburst Marigold Haldi Anarkali & Lehenga",
        "designer": "Abhinav Mishra Studio",
        "collection": "Haldi & Mehendi Festive",
        "garment_type": "Anarkali",
        "gender": "Bride",
        "occasion": "Haldi & Carnival",
        "vton_category": "one-pieces",
        "rent_price": 2499,
        "mrp": 38000,
        "deposit": 3000,
        "fabric": "Pure Georgette & Raw Silk",
        "embroidery": "Authentic Sheesha Mirror-Work & Gold Gota Border",
        "includes": ["Floor-Length Flared Anarkali / Lehenga", "Mirror Dupatta"],
        "sizes": ["S (34)", "M (36)", "L (38)", "XL (40)"],
        "rating": 4.8,
        "reviews": 110,
        "available": True,
        "badge": "Haldi Must-Have",
        "image_url": "/static/catalog/SV-107.jpg",
    },
    {
        "id": "SV-103",
        "title": "Ruby Red Mirror-Work Reception Gown",
        "designer": "Falguni Shane Peacock",
        "collection": "Gowns & Indo-Western",
        "garment_type": "Gown",
        "gender": "Bride",
        "occasion": "Reception & Cocktail",
        "vton_category": "one-pieces",
        "rent_price": 3999,
        "mrp": 54000,
        "deposit": 4500,
        "fabric": "Italian Tulle & Silk Satin",
        "embroidery": "3D Cutdana, Sequins & Flared Couture Skirt",
        "includes": ["Floor-Length Couture Gown", "Attached Trail"],
        "sizes": ["S (34)", "M (36)", "L (38)"],
        "rating": 4.8,
        "reviews": 89,
        "available": True,
        "badge": "Cocktail Favorite",
        "image_url": "/static/catalog/SV-103.jpg",
    },
    {
        "id": "SV-108",
        "title": "Midnight Shimmer Sangeet Draped Gown",
        "designer": "Gaurav Gupta Sculpt",
        "collection": "Gowns & Indo-Western",
        "garment_type": "Gown",
        "gender": "Bride",
        "occasion": "Sangeet & Cocktail",
        "vton_category": "one-pieces",
        "rent_price": 4799,
        "mrp": 74000,
        "deposit": 5500,
        "fabric": "Metallic Sculpted Satin & Crepe",
        "embroidery": "Architectural One-Shoulder Drape & Crystal Belt",
        "includes": ["Pre-Draped Saree Gown", "Sculpted Shoulder Bodice"],
        "sizes": ["XS (32)", "S (34)", "M (36)", "L (38)"],
        "rating": 4.9,
        "reviews": 76,
        "available": True,
        "badge": "Runway Edition",
        "image_url": "/static/catalog/SV-108.jpg",
    },
    {
        "id": "SV-104",
        "title": "Nizami Maroon Velvet Bandhgala & Trouser",
        "designer": "Raghavendra Rathore Jodhpur",
        "collection": "Groom Sherwani & Bandhgala",
        "garment_type": "Bandhgala",
        "gender": "Groom",
        "occasion": "Reception & Sangeet",
        "vton_category": "one-pieces",
        "rent_price": 3499,
        "mrp": 48000,
        "deposit": 4000,
        "fabric": "Micro-Silk Maroon Velvet & Tailored Wool Trouser",
        "embroidery": "Heritage Jodhpuri Brass Buttons & Gold Collar Crest",
        "includes": ["Jodhpuri Bandhgala Jacket", "Tailored Cream Trouser", "Gold Pocket Square"],
        "sizes": ["M (40)", "L (42)", "XL (44)", "XXL (46)"],
        "rating": 4.9,
        "reviews": 94,
        "available": True,
        "badge": "Royal Jodhpuri",
        "image_url": "/static/catalog/SV-104.jpg",
    },
    {
        "id": "SV-105",
        "title": "Emerald Green Silk Kurta & Churidar Set",
        "designer": "Anita Dongre Grassroot",
        "collection": "Haldi & Mehendi Festive",
        "garment_type": "Kurta Set",
        "gender": "Groom",
        "occasion": "Mehendi & Haldi",
        "vton_category": "one-pieces",
        "rent_price": 2499,
        "mrp": 32000,
        "deposit": 3000,
        "fabric": "Pure Banarasi Raw Silk",
        "embroidery": "Gold Zari Placket & Cuff Embroidery",
        "includes": ["Embroidered Emerald Silk Kurta", "White Churidar Pajama", "Gold Brooch"],
        "sizes": ["S (38)", "M (40)", "L (42)", "XL (44)"],
        "rating": 4.7,
        "reviews": 67,
        "available": True,
        "badge": "Mehendi Special",
        "image_url": "/static/catalog/SV-105.jpg",
    },
    {
        "id": "SV-109",
        "title": "Champagne Gold Indo-Western Achkan Set",
        "designer": "Shantanu & Nikhil Ceremonial",
        "collection": "Groom Sherwani & Bandhgala",
        "garment_type": "Sherwani",
        "gender": "Groom",
        "occasion": "Sangeet & Engagement",
        "vton_category": "one-pieces",
        "rent_price": 3799,
        "mrp": 52000,
        "deposit": 4500,
        "fabric": "Textured Jacquard Tussar Silk",
        "embroidery": "Asymmetric Draped Front & Antique Gold Buttons",
        "includes": ["Asymmetric Achkan Coat", "Dhoti-Style Draped Trouser"],
        "sizes": ["S (38)", "M (40)", "L (42)", "XL (44)"],
        "rating": 4.8,
        "reviews": 63,
        "available": True,
        "badge": "Sangeet Edit",
        "image_url": "/static/catalog/SV-109.jpg",
    },
    {
        "id": "SV-111",
        "title": "Imperial Black Velvet Reception Tuxedo",
        "designer": "Rohit Bal Luxury Menswear",
        "collection": "Men's Tuxedo, Suit & Formal Shirt-Pant",
        "garment_type": "Suit & Tuxedo",
        "gender": "Groom",
        "occasion": "Reception & Cocktail",
        "vton_category": "one-pieces",
        "rent_price": 3899,
        "mrp": 58000,
        "deposit": 4500,
        "fabric": "Italian Velvet & Satin Peak Lapel",
        "embroidery": "Bespoke Satin Lapel, Crisp Pleated Tuxedo Shirt & Bowtie",
        "includes": ["Velvet Tuxedo Jacket", "Crisp White Tuxedo Shirt", "Tailored Black Trouser", "Silk Bowtie"],
        "sizes": ["S (38)", "M (40)", "L (42)", "XL (44)"],
        "rating": 4.9,
        "reviews": 141,
        "available": True,
        "badge": "Reception Classic",
        "image_url": "/static/catalog/SV-111.jpg",
    },
    {
        "id": "SV-112",
        "title": "Charcoal Bespoke Three-Piece Shaadi Suit",
        "designer": "Manish Malhotra Menswear",
        "collection": "Men's Tuxedo, Suit & Formal Shirt-Pant",
        "garment_type": "Suit & Tuxedo",
        "gender": "Groom",
        "occasion": "Engagement & Cocktail",
        "vton_category": "one-pieces",
        "rent_price": 3199,
        "mrp": 44000,
        "deposit": 3500,
        "fabric": "Super 130s Worsted Italian Wool",
        "embroidery": "Tailored Waistcoat, White Dress Shirt & Royal Silk Tie",
        "includes": ["Suit Jacket", "Tailored Waistcoat", "Charcoal Trouser", "White Shirt & Silk Tie"],
        "sizes": ["S (38)", "M (40)", "L (42)", "XL (44)", "XXL (46)"],
        "rating": 4.8,
        "reviews": 82,
        "available": True,
        "badge": "Three-Piece Suit",
        "image_url": "/static/catalog/SV-112.jpg",
    },
    {
        "id": "SV-115",
        "title": "Royal Sky-Blue Embroidered Shirt & Navy Pant",
        "designer": "Raymond Bespoke Ceremonial",
        "collection": "Men's Tuxedo, Suit & Formal Shirt-Pant",
        "garment_type": "Shirt & Pant",
        "gender": "Groom",
        "occasion": "Day Wedding & Cocktail",
        "vton_category": "one-pieces",
        "rent_price": 1799,
        "mrp": 22000,
        "deposit": 2000,
        "fabric": "Egyptian Giza Cotton & Superfine Navy Wool Blend",
        "embroidery": "Subtle Tone-on-Tone Placket Embroidery & Tailored Pleats",
        "includes": ["Embroidered Sky-Blue Formal Shirt", "Tailored Navy Dress Trouser"],
        "sizes": ["S (38)", "M (40)", "L (42)", "XL (44)"],
        "rating": 4.8,
        "reviews": 74,
        "available": True,
        "badge": "Shirt & Pant Set",
        "image_url": "/static/catalog/SV-115.jpg",
    },
    {
        "id": "SV-116",
        "title": "Classic Ivory Silk Formal Shirt & Charcoal Pant",
        "designer": "Louis Philippe Luxure Wedding",
        "collection": "Men's Tuxedo, Suit & Formal Shirt-Pant",
        "garment_type": "Shirt & Pant",
        "gender": "Groom",
        "occasion": "Reception & Formal Dinner",
        "vton_category": "one-pieces",
        "rent_price": 1699,
        "mrp": 19500,
        "deposit": 2000,
        "fabric": "Pure Mulberry Silk Blend Shirt & Charcoal Worsted Trouser",
        "embroidery": "French Cuffs & Custom Slim-Fit Tailored Trouser",
        "includes": ["Ivory Silk Formal Shirt", "Charcoal Tailored Dress Pant", "Leather Belt"],
        "sizes": ["S (38)", "M (40)", "L (42)", "XL (44)", "XXL (46)"],
        "rating": 4.9,
        "reviews": 98,
        "available": True,
        "badge": "Formal Shirt & Pant",
        "image_url": "/static/catalog/SV-116.jpg",
    },
]


@app.get("/api/v1/catalog")
async def get_catalog():
    """Return all available Shaadi rental designs with full metadata."""
    return {
        "success": True,
        "total": len(SHAADI_CATALOG),
        "designs": SHAADI_CATALOG,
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
            safe_rel = preset_model_path.lstrip("/")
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
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(default_data, indent=2), encoding="utf-8")
    return default_data


def _save_json_file(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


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
    """Single-request bootstrap payload combining catalog + navbar badge counts."""
    wishlist = _load_json_file(WISHLIST_FILE, DEFAULT_WISHLIST)
    saved_looks = _load_json_file(SAVED_LOOKS_FILE, DEFAULT_SAVED_LOOKS)
    bookings = _load_json_file(BOOKINGS_FILE, DEFAULT_BOOKINGS)
    return {
        "success": True,
        "designs": SHAADI_CATALOG,
        "catalog_count": len(SHAADI_CATALOG),
        "wishlist_count": len(wishlist),
        "saved_looks_count": len(saved_looks),
        "bookings_count": len(bookings),
        "wishlist_ids": wishlist,
    }


@app.get("/api/v1/state-summary")
async def get_state_summary():
    """Return live counts for top navbar badges across all pages."""
    wishlist = _load_json_file(WISHLIST_FILE, DEFAULT_WISHLIST)
    saved_looks = _load_json_file(SAVED_LOOKS_FILE, DEFAULT_SAVED_LOOKS)
    bookings = _load_json_file(BOOKINGS_FILE, DEFAULT_BOOKINGS)
    return {
        "success": True,
        "catalog_count": len(SHAADI_CATALOG),
        "wishlist_count": len(wishlist),
        "saved_looks_count": len(saved_looks),
        "bookings_count": len(bookings),
        "wishlist_ids": wishlist,
    }


@app.get("/api/v1/wishlist")
async def get_wishlist():
    """Return all saved design IDs and full design objects."""
    wishlist_ids = _load_json_file(WISHLIST_FILE, DEFAULT_WISHLIST)
    items = [d for d in SHAADI_CATALOG if d["id"] in wishlist_ids]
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
    """Create a persistent 3-day wedding rental booking with custom measurements."""
    bookings = _load_json_file(BOOKINGS_FILE, DEFAULT_BOOKINGS)
    design_id = payload.get("design_id", "SV-101")
    design = next((d for d in SHAADI_CATALOG if d["id"] == design_id), SHAADI_CATALOG[0])
    new_booking = {
        "booking_id": f"BK-{9042 + len(bookings)}",
        "design_id": design["id"],
        "design_title": design["title"],
        "designer": design["designer"],
        "image_url": design["image_url"],
        "customer_name": payload.get("customer_name") or "Wedding Guest / VIP",
        "phone": payload.get("phone") or "+91 98000 00000",
        "size": payload.get("size") or design["sizes"][0],
        "measurements": payload.get("measurements") or "Standard Custom Alteration on Delivery",
        "event_date": payload.get("event_date") or "Upcoming Wedding Date",
        "return_date": payload.get("return_date") or "3-Day Rental Window",
        "rent_price": design["rent_price"],
        "deposit": design["deposit"],
        "status": "Confirmed • Alteration & Steam Sanitization Queued",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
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


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8090"))
    uvicorn.run(app, host="0.0.0.0", port=port)


