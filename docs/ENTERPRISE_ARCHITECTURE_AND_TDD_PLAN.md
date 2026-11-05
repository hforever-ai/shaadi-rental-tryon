# ShaadiVastra Couture AI — Enterprise Architecture, Multi-Category Garment Physics, Website Integration & TDD Master Plan

> [!IMPORTANT]
> **100% Open-Source 16-Bit Pipeline (Zero Gemini API Calls in VTON)**:
> Runs on our Dedicated 24GB `NVIDIA L4` GPU Worker (`FASHN VTON v1.5`, `SDXL IDM-VTON`, `Leffa`, `Qwen-Image-Edit-2511`, `FLUX.1-Kontext-Dev`) with a 4-Step Modular Architecture (`core/`) and 18/18 Automated TDD Verification Tests (`tests/test_tdd_pipeline_edge_cases.py`).

---

## 1. End-to-End 4-Step Modular Architecture (`core/`)

```mermaid
flowchart LR
    A["Customer Photo / Live Camera<br/>+ Garment / Folded Packet"] --> B["Step 1: Guardrail & EXIF<br/>(core/steps/step1_guardrail)"]
    B --> C{"Is Folded / Unstitched<br/>Counter Packet?"}
    C -- "Yes (Saree / Salwar / Lehenga / Kurta / Shirting)" --> D["Step 2: 3-Zone Splitter & 3D Warper<br/>(core/steps/step2_saree_reconstruction)"]
    C -- "No (Draped / Stitched Outfit)" --> E["Step 3: 16-Bit VTON Router<br/>(core/steps/step3_vton_engines)"]
    D --> E
    E --> F["Step 4: Dynamic Face & Chin Pixel-Lock<br/>(core/steps/step4_identity_lock)"]
    F --> G["Final 16-Bit Try-On Output<br/>(0.0% Face Drift + Compare/Slider)"]
```

### Folder Structure & Single-Responsibility Modules
- [api_server.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/api_server.py) — FastAPI REST Server & Static/SDK Host
- [pipeline_orchestrator.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/pipeline_orchestrator.py) — Coordinates Step 1 $\rightarrow$ Step 2 $\rightarrow$ Step 3 $\rightarrow$ Step 4 + collision-free cache keys
- **Catalog & Body-Twin Registries (`core/catalog/`)**:
  - [outfits_registry.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/catalog/outfits_registry.py) — 20 Curated Outfits (`SV-101`..`SV-120`), including 4 Unstitched Counter Packets (`SV-117` Folded Saree, `SV-118` Salwar Material, `SV-119` Shirting+Suiting Box, `SV-120` Men's Kurta Silk Packet)
  - [body_twins_registry.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/catalog/body_twins_registry.py) — 6 Studio Body-Twin Models (`Ananya M`, `Kavya S`, `Meera XL`, `Aarav 38`, `Rohan 40`, `Vikram 44`)
- **Step 1 — Guardrail & EXIF Normalization (`core/steps/step1_guardrail/`)**:
  - [validator.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step1_guardrail/validator.py) & [shaadi_guardrail_agent.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/shaadi_guardrail_agent.py)
- **Step 2 — 3-Zone Unstitched Splitter & Multi-Category 3D Warper (`core/steps/step2_saree_reconstruction/`)**:
  - [zone_splitter.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step2_saree_reconstruction/zone_splitter.py) — Extracts `body_swatch`, `border_strip`, `pallu_panel` (handles both counter table photos and 100%-frame close-up camera scans)
  - [nivi_drape_warper.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step2_saree_reconstruction/nivi_drape_warper.py) — Women's Saree 7-Pleat Wave + Shoulder Pallu Aanchal + Contrast Zari Blouse + Sleeve Kinari
  - [multi_garment_warper.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step2_saree_reconstruction/multi_garment_warper.py) — Unfolders for Salwar Kameez (`folded-salwar`), Bridal Lehenga (`folded-lehenga`), Men's Kurta (`folded-kurta`), and Men's Shirting+Suiting (`folded-shirting`)
- **Step 3 — Model-Wise 16-Bit VTON Engines (`core/steps/step3_vton_engines/`)**:
  - [colab_l4_engine.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step3_vton_engines/colab_l4_engine.py) — Dedicated 24GB `NVIDIA L4` GPU Worker
  - [fashn_vton_engine.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step3_vton_engines/fashn_vton_engine.py) — `fashn-ai/fashn-vton-1.5`
  - [idm_vton_engine.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step3_vton_engines/idm_vton_engine.py) — `yisol/IDM-VTON` & `Nymbo/Virtual-Try-On`
  - [leffa_engine.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step3_vton_engines/leffa_engine.py) — `franciszzj/Leffa`
  - [kiosk_fabric_engine.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step3_vton_engines/kiosk_fabric_engine.py) — `Qwen-Image-Edit-2511` & `FLUX.1-Kontext-Dev`
  - [router.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step3_vton_engines/router.py) — Priority dispatcher & automatic failover
- **Step 4 — Dynamic Face & Identity Pixel-Lock (`core/steps/step4_identity_lock/`)**:
  - [face_compositor.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/core/steps/step4_identity_lock/face_compositor.py) — Dynamic YCbCr chin-line tracker (`detect_dynamic_head_bounds`) + 6px Gaussian alpha feather

---

## 2. Multi-Category Garment Physics (Women's, Men's & Kids' Wear Fundamentals)

| Category Code | Target Garment | Extracted Zones (`Step 2A`) | 3D Anatomical Mapping (`Step 2B / 2C`) | Canonical Base |
| :--- | :--- | :--- | :--- | :--- |
| **`folded-saree`** | Women's Folded / Unopened Saree | 1. Main Silk Body + Buti<br>2. Pallu Flap<br>3. Zari Kinari Border | - 7 Cylindrical Lower Pleats (`y=460..950`)<br>- Diagonal Shoulder Pallu (`(485,200)->(355,440)`)<br>- Contrast Brocade Blouse + Sleeve Zari Kinari | `SV-110` (`SV-117` demo) |
| **`folded-salwar`** | Women's Unstitched Salwar / Anarkali Suit | 1. Kameez Body Cloth<br>2. Dupatta Flap<br>3. Gala/Daman Border | - Flared/Straight Kameez Body (`y=205..945`)<br>- Embroidered Neckline Gala (`y=210..315`)<br>- Lower Daman Hem Border (`y=815..945`) | `SV-107` (`SV-118` demo) |
| **`folded-lehenga`** | Women's Folded Lehenga-Choli Packet | 1. Kalidar Skirt Cloth<br>2. Choli/Dupatta<br>3. Heavy Ghera Border | - Fitted Choli Bodice (`y=205..355`)<br>- Kalidar Flared Lehenga Skirt (`y=405..955`)<br>- Wide Bottom Zari Ghera Border (`y=790..955`) | `SV-102` |
| **`folded-kurta`** | Men's Unstitched Kurta / Sherwani Packet | 1. Jacquard/Silk Body<br>2. Weave/Stole<br>3. Zari Placket Strip | - Full-Sleeve Kurta Coat (`y=190..695`)<br>- Mandarin Collar & Center Placket (`x=364..404`) + Cuffs<br>- Preserves White/Ivory Churidar (`y>695`) | `SV-105` (`SV-120` demo) |
| **`folded-shirting`** | Men's 2-Piece Shirting + Suiting Box | 1. Top: Shirting Cut<br>2. Weave/Check<br>3. Bottom: Dark Suiting | - Upper Shirting Swatch $\rightarrow$ Formal Shirt (`y=190..525`)<br>- Lower Suiting Swatch $\rightarrow$ Formal Trousers (`y=500..940`) | `SV-115` (`SV-119` demo) |
| **Kids' Wear** | Boys' Kurta / Girls' Pattu Pavadai & Lehenga | Full Ensemble (`one-pieces`) | - Dynamic Face Tracker (`detect_dynamic_head_bounds`) adapts to child head ratio (`1:4.5`, `chin_y` up to `0.355*H`) | Automatic via `Step 1 + Step 4` |

---

## 3. How to Integrate Into Any Website (3 Ready Methods)

### Method A: Built-In Live Studio (`https://shaadivastra.aarambhax.in/studio`)
- Open `https://shaadivastra.aarambhax.in/studio` (or `https://shaadi.aarambhax.in/studio`).
- In **Column 1 (Customer)**: Pick a Body-Twin (`S`, `M`, `XL`, `38`, `40`, `44`), upload a photo, or click **`📷 Live Camera`**.
- In **Column 2 (Outfit)**: Click any of the 5 **📦 Unstitched / Counter Packet Mode** pills (`🧣 Saree Packet`, `👘 Salwar Suit`, `💃 Lehenga Packet`, `🤵 Men Kurta Cloth`, `👔 Shirt+Pant Box`), then click **`📷 Scan Counter Packet (Camera)`** or **`+ Upload Packet / Dress`**.

### Method B: 1-Line Plug-and-Play Website Embed SDK ([shaadi-tryon-sdk.js](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/static/shaadi-tryon-sdk.js))
Drop these 2 lines into **any Shopify, WooCommerce, Next.js, React, or custom product page**:

```html
<script src="https://shaadivastra.aarambhax.in/static/shaadi-tryon-sdk.js"></script>

<!-- Example 1: Open Virtual Try-On for a Folded Saree Packet -->
<button onclick="ShaadiTryOn.open({ designId: 'SV-117', packetType: 'folded-saree' })">
  ✨ Try On This Saree Virtually
</button>

<!-- Example 2: Open Virtual Try-On for Men's Shirting + Suiting Box -->
<button onclick="ShaadiTryOn.open({ designId: 'SV-119', packetType: 'folded-shirting' })">
  ✨ Try On Shirt & Trouser Combo
</button>
```

### Method C: Direct Headless REST API (`POST /api/v1/virtual-tryon`)
```bash
curl -X POST https://shaadivastra.aarambhax.in/api/v1/virtual-tryon \
  -F "model_image=@customer_photo.jpg" \
  -F "garment_images=@counter_packet.jpg" \
  -F "garment_photo_type=folded-salwar" \
  -F "category=one-pieces" \
  -F "provider=free-gpu-pool"
```

---

## 4. Complete TDD Testing & Verification Approach ([test_tdd_pipeline_edge_cases.py](file:///Users/ajayagrawal/Documents/projects/shaadi-rental-tryon/tests/test_tdd_pipeline_edge_cases.py))

Run the entire 18-test automated TDD suite anytime with:
```bash
python3 -c "import tests.test_tdd_pipeline_edge_cases as t; [getattr(t, n)() for n in sorted(dir(t)) if n.startswith('test_')]"
```

| Test ID | Category | Edge Case Verified | Status |
| :--- | :--- | :--- | :--- |
| `test_1` | Step 1 (EXIF) | Sideways iPhone/Android portrait (`EXIF Orientation=6`) auto-rotated upright | ✅ PASS |
| `test_2` | Step 1 (Skin/Distance) | Deep dusky Indian skin tone & 8–10ft full-body standing portrait vs bogus invoice | ✅ PASS |
| `test_3a` | Step 2A (Camera Scan) | 100%-frame close-up saree camera scan (no table background) never over-crops | ✅ PASS |
| `test_3b` | Step 2A (Orientation) | Folded packet with border on `top`, `bottom`, `left`, or `right` normalized horizontally | ✅ PASS |
| `test_3c` | Step 2 Guard | Catalog human model (`SV-102` Lehenga) with `folded-saree` flag never warped into saree | ✅ PASS |
| `test_4` | Step 4 (Identity Lock) | `0.0%` facial drift on aligned portrait while preserving new garment on torso | ✅ PASS |
| `test_5` | Orchestrator Cache | Distinct cache keys across different folded packets, `accessories`, and `seed` | ✅ PASS |
| `test_6` | FastAPI Contract | Live `/api/v1/catalog` (22 items incl. Kids & Packets) & `/api/v1/body-twins` (8 Body-Twin models incl. Kids) | ✅ PASS |
| `test_7` | Step 2 Custom Upload | Custom uploaded human dress photo with `folded-saree` flag skipped by face detector | ✅ PASS |
| `test_8` | Step 1 (Image Modes) | Transparent `RGBA` PNG and `P` palette garment cutouts handled without crash | ✅ PASS |
| `test_9` | Step 2B (Low Contrast) | Monochrome pastel Organza saree unfolds to `768x1024` with zero `NaN` | ✅ PASS |
| `test_10` | Step 4 (Aspect Ratio) | Mismatched aspect ratio (`900x1000` vs `768x1024`) uses aspect-preserving fit | ✅ PASS |
| `test_11` | Step 4 (Dynamic Face) | Customer photo with 22% ceiling headroom (`face y=215..335`) tracked & locked (`L1 < 2.0`) | ✅ PASS |
| `test_12` | Step 2B (Pallu Aanchal) | Dedicated `pallu_panel` perspective-warped onto shoulder aanchal (`>2,500 px`) | ✅ PASS |
| `test_13` | Step 2B (Contrast Blouse) | Contrast Zari-matched Choli Blouse + Gold Zari Sleeve Cuff Kinari applied | ✅ PASS |
| `test_14` | Step 2C (Salwar Suit) | `folded-salwar` maps Kameez body + Gala neckline + Daman border (`SV-107`) | ✅ PASS |
| `test_15` | Step 2C (Lehenga Packet) | `folded-lehenga` maps Choli + Kalidar flare + Bottom Ghera border (`SV-102`) | ✅ PASS |
| `test_16` | Step 2C (Men's Wear) | `folded-kurta` (`SV-105` + placket) & `folded-shirting` (`SV-115` Shirt + Pant combo) | ✅ PASS |
| `test_17` | Step 2B (Regional Indian Drapes) | `Nivi Classic`, `Gujarati Seedha Pallu`, `Maharashtrian Nauvari Kashta`, `Bengali Athpourey` | ✅ PASS |
| `test_18` | Kids Ethnic & Full Catalog | Kids Girl (`Diya`, `SV-121` Pattu Pavadai) & Kids Boy (`Aarav Jr.`, `SV-122` Angrakha Kurta) | ✅ PASS |
