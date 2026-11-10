# Complete Shaadi Ensemble, Jewellery Velvet-Tray, Zero-CAD Eyewear & Royal Safa VTON — HLD, LLD, LLP & TDD Specification

> **Canonical Engineering Constitution**: Strictly aligned with `universal-engineering-standard` (Gates 0, 0.5, 1, 2, 3; 5-Layer Architecture; Zero Hardcoding; Zero Silos), `modern-ui-architect` (`hospitality-wedding-venue` & `clothing-ecommerce-medusa`), `enterprise-platform-blueprints`, `cicd-deployment-guardian`, and `modern-web-guidance` (`optimize-image-priority`, `accessibility`).
> **Core Computer Vision Motto**: **"Do Not Change the Object"** — Preserve 100% of the scanned gemstone cuts, Kundan/Polki/Meenakari enamel, gold karat tone, spectacle frame rims, lens transmittance, and Bandhani/Zari fabric weaves with zero generative hallucination.

---

## 1. Requirement Summary, Web Research Intelligence & Gate 0 Clarity Matrix

### 1.1 Problem Statement
Indian wedding shopping is an **ensemble problem**, not a single-item problem. However, our 2025–2026 market & CVPR/ICCV research reveals that the industry is fractured into expensive, incompatible silos:
1. **3D CAD Cost Barrier (\$50–\$800/SKU)**: Eyewear platforms (*Auglio, FittingBox*) charge \$200–\$800 per frame for 3D GLTF models, while jewellery AR tools (*Camweara*) charge \$990–\$2,400/yr plus **\$0.70/image** for manual PNG cleanup. Local jewellers (with 3,000+ velvet trays) and optical/bridal boutiques cannot afford 3D CAD pipelines.
2. **Siloed Categories**: *mirrAR* (\$149/mo) works only on close-up bare-neck selfies and cannot drape a folded Saree/Lehenga; *AI Vastra* (₹5–₹10/render) only drapes clothing via diffusion (often mutating deep maroon to tomato red or melting Kundan stones) and cannot layer bridal jewellery, eyewear, or groom turbans (*Safa/Pagdi*) over the draped outfit.
3. **Scale & Micro-Structure Hallucination (*CVPR/ICCV 2024–2026: JewelTry, Shining Yourself, Garments2Look*)**: Generative diffusion distorts rigid micro-structures (gemstone facets, frame bridges, watch/brooch geometry) and fails to lock real millimeter proportions relative to the wearer's Inter-Pupillary Distance (`IPD = 63.0 mm`).

### 1.2 Target Personas & Devices
- **Bridal & Groom Showroom Staff / Shopkeepers**: Need a `< 350ms`, `₹0/click` counter companion on tablet (`768x1024`) or mobile (`390x844`) to scan a folded Saree/Sherwani + Velvet Jewellery Tray + Sunglasses + Flat Safa Cloth and show the complete look immediately.
- **Brides, Grooms & Families**: Previewing coordinated head-to-toe looks across **11 Full-Body Studio Models (3 Areas: 4 Women, 4 Men, 3 Kids)** or their own uploaded photo on Mobile (`390x844`) and Desktop (`1440x900`).

### 1.3 Hard Invariants & Non-Goals
- **Zero Object Mutation**: Gemstones, gold zari, spectacle rims, and fabric weaves are pixel-locked in linear RGB (`gamma = 2.2`) with zero generative stone/logo distortion.
- **Zero Hardcoding & Zero Silos**: All 11 model anatomical landmarks, 6 accessory categories, 4 venue relighting profiles, and curated studio presets live in a single canonical JSON manifest (`core/catalog/ensemble_accessories_manifest.json`) accessed exclusively through the 5-layer `core/modules/accessory/` module.
- **Sub-400ms Deterministic Execution (`₹0` GPU Cost)**: Runs 100% deterministically on CPU (`NumPy float32` + `PIL`) with thread-safe `InMemoryTtlCache` and atomic JSON persistence (`FileAtomicUtils`).

---

## 2. High-Level Design (HLD) & Architecture Diagram

### 2.1 Open-Source & `ModernUI` Reuse Decision Matrix (Gates 1 & 2)

| Capability | Gate 1 Tier | Decision & Implementation |
| :--- | :--- | :--- |
| **UI Layout & Luxury Bridal Tokens** | **Tier A (100% Reuse)** | Reuses `ModernUI` templates `hospitality-wedding-venue` & `clothing-ecommerce-medusa` (`#FAF7F0` Warm Paper, `#881337` Bridal Maroon, `#B45309` Royal Zari Gold) + `modern-web-guidance` accessible toolbar (`aria-pressed`, `fetchpriority`). |
| **Image I/O, Linear-RGB & Atomic Storage** | **Tier B (Wrap + Innovate)** | Wraps `Pillow (PIL)`, `NumPy (np.float32)`, and `core/utils/core_utils.py` (`FileAtomicUtils`, `InMemoryTtlCache`, `CryptoUtils`, `GLOBAL_TELEMETRY`). |
| **Step 2J Velvet-Tray De-Velvet & Multi-Piece Splitter, Step 2G Zero-CAD Eyewear Homography, Step 2S Flat-Cloth-to-Safa Pleat Warper & Venue Relighting** | **Tier C (Core Sovereign IP)** | Built in-house with 100% TDD coverage in `core/steps/step2_saree_reconstruction/accessory_compositor.py` and orchestrated via `core/modules/accessory/`. |

### 2.2 System Component Architecture (`flowchart LR`)

```mermaid
flowchart LR
    UI["Studio UI (shaadi_studio.html)<br/>Accessible Ensemble Layering Bar"] --> Router["Thin Router (<=60L)<br/>accessory_router.py"]
    Router --> Service["Domain Service (<=250L)<br/>accessory_service.py"]
    Service --> Repo["Repository (<=220L)<br/>accessory_repository.py"]
    Service --> Adapter["CV Adapter (<=180L)<br/>accessory_adapter.py"]
    Repo --> Manifest[("Single Source Manifest<br/>ensemble_accessories_manifest.json")]
    Adapter --> Engine["Deterministic CV Engine<br/>accessory_compositor.py"]
    Engine --> Step2J["Step 2J: Velvet-Tray Splitter<br/>& IPD=63mm Jewellery Lock"]
    Engine --> Step2G["Step 2G: Zero-CAD Eyewear<br/>Rim Lock + Lens Transmittance"]
    Engine --> Step2S["Step 2S: Flat Cloth -> Royal<br/>Safa/Pagdi + Kalgi & Potli"]
    Engine --> Relight["Venue Relighting Engine<br/>(Haldi / Sangeet / Mandap)"]
```

---

## 3. Low-Level Design (LLD) — Models, Anatomy, Algorithms & Diagrams

### 3.1 5-Layer Module File Map & Strict Line Budgets

| Layer | Exact File Path | Line Cap | Responsibility |
| :--- | :--- | :--- | :--- |
| **0. Manifest (Single Source of Truth)** | `core/catalog/ensemble_accessories_manifest.json` | Data Manifest | Verified anatomical landmarks for all 11 full-body models (`f1`–`f4`, `m1`–`m4`, `k1`–`k3`), 8 curated accessory presets, physical `IPD_MM = 63.0` ratios, and 4 venue lighting matrices. |
| **1. Model / DTO / Enums** | `core/modules/accessory/accessory_model.py` | `<= 150L` | `AccessoryCategory`, `VenueLightingMode`, `AccessoryInputMode` (`StrEnum`), `AnatomicalLandmarksDto`, `AccessoryPresetDto`, `EnsembleLayerRequestDto`, `EnsembleLayerResponseDto` (`BaseDto`). |
| **2. Repository (Data)** | `core/modules/accessory/accessory_repository.py` | `<= 220L` | Thread-safe reader/cache for `ensemble_accessories_manifest.json`, preset lookup by ID/category/model area, and atomic custom accessory persistence (`FileAtomicUtils`). |
| **3. Adapter (CV Port)** | `core/modules/accessory/accessory_adapter.py` | `<= 180L` | Bridges `AccessoryDomainService` to `accessory_compositor.py` with base-image resolution, custom tray/frame image decoding, and SHA-256 disk caching. |
| **4. Service (Domain)** | `core/modules/accessory/accessory_service.py` | `<= 250L` | Constructor-injected orchestration for stacking `Garment + Jewellery + Eyewear + Safa + Potli + Venue Lighting`, telemetry recording (`GLOBAL_TELEMETRY`), and `AppBaseError` handling. |
| **5. Router (Controller)** | `core/modules/accessory/accessory_router.py` | `<= 60L` | Thin FastAPI endpoints: `GET /api/v1/accessories/catalog` and `POST /api/v1/accessories/layer`. |
| **6. Core CV Engine** | `core/steps/step2_saree_reconstruction/accessory_compositor.py` | Core IP | Pure NumPy/PIL deterministic CV algorithms for Velvet-Tray De-Velvetting, Multi-Piece Splitting, Parabolic Clavicle Warp, Zero-CAD Eyewear Homography, Safa Turban Folding, Potli Pinning, and Venue Chromatic Adaptation. |

---

### 3.2 Complete 11-Model Anatomical Landmark & Millimeter Calibration Matrix (`768x1024` Studio Canvas)

Every model in our **3-Area Full-Body Registry** (`Women`, `Men`, `Kids`) has sub-pixel verified anatomical coordinates stored in `ensemble_accessories_manifest.json`. When a user uploads a **custom photo**, `detect_anatomical_landmarks_from_image()` automatically computes the exact same 9 landmarks via background-subtracted skin chrominance segmentation (`IPD = 63.0 mm` physical calibration):

| Model ID | Name & Area | Face BBox `(x1, y1, x2, y2)` | Center `cx` | Eye Line `eye_y` & `ipd_px` (`63mm`) | Earlobe `(left_ear, right_ear)` | Forehead Tikka `(cx, tikka_y)` | Clavicle Necklace Curve `(neck_y, width_px)` | Head Crown `crown_y` (Safa) | Wrist `(wrist_x, wrist_y)` (Potli/Kada) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`f4`** | **Priya** *(Women • Saree Base)* | `(349, 106, 419, 206)` | `384` | `y=141`, `ipd=32px` | `(346, 158)`, `(422, 158)` | `(384, 112)` | `y=232`, `w=78px` | `94` | `(448, 415)` |
| **`f1`** | **Ananya** *(Women • Salwar Base)* | `(354, 147, 418, 247)` | `386` | `y=182`, `ipd=30px` | `(351, 198)`, `(421, 198)` | `(386, 153)` | `y=272`, `w=74px` | `135` | `(442, 445)` |
| **`f2`** | **Kavya** *(Women • Tall Slim)* | `(361, 95, 430, 195)` | `395` | `y=130`, `ipd=32px` | `(358, 147)`, `(433, 147)` | `(395, 101)` | `y=221`, `w=76px` | `84` | `(450, 410)` |
| **`f3`** | **Meera** *(Women • Curvy Plus)* | `(347, 72, 419, 172)` | `383` | `y=107`, `ipd=33px` | `(344, 124)`, `(422, 124)` | `(383, 78)` | `y=198`, `w=84px` | `60` | `(456, 398)` |
| **`m2`** | **Rohan** *(Men • Sherwani Base)* | `(354, 88, 419, 188)` | `386` | `y=123`, `ipd=31px` | `(351, 140)`, `(422, 140)` | `(386, 94)` | `y=218`, `w=86px` | `74` | `(455, 430)` |
| **`m1`** | **Aarav** *(Men • Suit/Shirt Base)* | `(356, 92, 424, 192)` | `390` | `y=127`, `ipd=32px` | `(353, 144)`, `(427, 144)` | `(390, 98)` | `y=222`, `w=86px` | `78` | `(458, 435)` |
| **`m3`** | **Vikram** *(Men • Broad Plus)* | `(344, 91, 418, 191)` | `381` | `y=126`, `ipd=34px` | `(341, 143)`, `(421, 143)` | `(381, 97)` | `y=221`, `w=94px` | `76` | `(464, 435)` |
| **`m4`** | **Kabir** *(Men • Classic Tailored)* | `(353, 117, 421, 217)` | `387` | `y=152`, `ipd=32px` | `(350, 169)`, `(424, 169)` | `(387, 123)` | `y=246`, `w=86px` | `102` | `(456, 448)` |
| **`k1`** | **Diya** *(Kids Girl • 8 Yrs)* | `(332, 101, 442, 201)` | `387` | `y=136`, `ipd=36px` | `(348, 154)`, `(426, 154)` | `(387, 108)` | `y=226`, `w=68px` | `88` | `(436, 415)` |
| **`k3`** | **Myra** *(Kids Girl • 11 Yrs)* | `(336, 163, 423, 263)` | `379` | `y=198`, `ipd=32px` | `(342, 215)`, `(416, 215)` | `(379, 170)` | `y=288`, `w=68px` | `150` | `(432, 465)` |
| **`k2`** | **Aarav Jr.** *(Kids Boy • 8 Yrs)* | `(332, 110, 438, 210)` | `385` | `y=145`, `ipd=36px` | `(346, 162)`, `(424, 162)` | `(385, 116)` | `y=236`, `w=70px` | `96` | `(440, 425)` |

---

### 3.3 Detailed Algorithms for Each Accessory Category ("Do Not Change the Object")

#### 1. `JEWELLERY_SET` / `NECKLACE` / `EARRINGS` (`Step 2J — Velvet-Tray De-Velvet & Parabolic Clavicle Engine`)
- **De-Velvet Background Removal (`extract_jewellery_foreground_mask`)**:
  - Showroom jewellery is photographed on **black velvet**, **dark maroon velvet**, **royal blue velvet**, or **white/beige bust stands**.
  - We sample the border perimeter (`8%` margin) to estimate the background velvet color distribution $(\mu_{\text{bg}}, \sigma_{\text{bg}})$ in Lab/RGB space, and combine chromatic distance $\|\text{RGB} - \mu_{\text{bg}}\|_2 > \tau_c$ with metallic/gemstone specular luminance & local Sobel edge energy.
  - **100% Pixel Lock**: Inside the foreground mask, **zero RGB values of gold, Kundan, Polki, emerald, or ruby stones are modified**.
- **Velvet-Tray Multi-Piece Auto-Splitter (`split_velvet_tray_zones`)**:
  - Given a full bridal tray photo:
    - **Top Center Zone (`y: 0..32%, x: 32..68%`)** $\rightarrow$ `maang_tikka`
    - **Upper Left & Right Quadrants (`y: 12..55%, x: 0..32%` & `68..100%`)** $\rightarrow$ `left_jhumka`, `right_jhumka`
    - **Central/Lower Arc (`y: 28..96%, x: 15..85%`)** $\rightarrow$ `necklace_haar`
- **3D Cylindrical Clavicle Warp & Contact Shadow**:
  - A flat necklace pasted straight across a neck looks fake. We apply a vertical parabolic displacement $\Delta y(x) = \kappa \cdot \left(\frac{x - c_x}{w_{\text{neck}} / 2}\right)^2$ so the choker/Rani Haar curves naturally along the 3D collarbone contour, cast a soft `2.5px` ambient occlusion shadow (`0.32` opacity) onto the skin/blouse `3px` below the lower gem edge, and add a subtle specular highlight glint on high-luminance facets.

#### 2. `EYEWEAR` (`Step 2G — Zero-CAD Frame Rim Lock & Smart Lens Transmittance Engine`)
- **Rim vs. Lens Automatic Separation (`separate_eyewear_rim_and_lens`)**:
  - Given a 2D front photo of eyeglasses or sunglasses (on a white/neutral rack or counter):
    1. **Background Removal**: Strips outer background outside the frame silhouette.
    2. **Opaque Frame Rim & Nose Bridge Mask ($\alpha = 0.98$)**: High-contrast metal/acetate rim, bridge, hinge pins, and nose pads retain **100% of their original pixels**.
    3. **Interior Lens Region ($\alpha \in [0.18, 0.72]$)**: Automatically measures interior lens tint density. Clear optical lenses get $\alpha = 0.16$ with an angled linear Fresnel sky-reflection streak; tinted Aviator/Haldi/Kala-Chashma sunglasses preserve their exact tint color (emerald, amber-gold, rose-gradient, charcoal) at $\alpha = 0.58–0.72$ so the wearer's eyes remain naturally visible behind the glass!
    4. **Multi-Side Temple Arm Hint**: If a second side-arm photo is uploaded, extracts the temple arm colour/metal and projects temple tips toward `(left_ear, right_ear)` clipped behind the face contour.
    5. **Nose-Bridge & Lower-Rim Contact Shadow**: Casts a soft `3px` shadow below the bridge and lower rims onto the nose/cheeks.

#### 3. `SAFA_TURBAN` (`Step 2S — Flat-Cloth-to-Royal-Safa / Pagdi Unfolder with Kalgi`)
- **Real Showroom Workflow**: Groom *Safas* (Bandhani, Leheriya, Jodhpuri Pachrangi, or Royal Tissue Gold) are stored as **flat folded fabrics** on the counter.
- **Deterministic 3D Turban Pleat Synthesis (`unfold_flat_cloth_to_royal_safa`)**:
  - Extracts the true fabric colour and pattern tile from the uploaded cloth (right-side-up, zero `flipud`).
  - Constructs a 3D multi-tier diagonal criss-cross pleated Jodhpuri/Marwari Safa dome (`crown_y - 38` down to `forehead_y`), complete with a **fan-pleated *Tura* crest** at the top-right and an ornate **Gold & Pearl *Kalgi / Sarpech* feather brooch** pinned above the brow center!
  - Preserves 100% of the groom's face below the turban headband (`forehead_y`) with a natural brow-line contact shadow.

#### 4. `POTLI_BAG` (`Step 2P — Bridal Wrist Potli & Kada Pinning`)
- Segments the scanned embroidered Zardozi/Pearl *Potli* drawstring bag (or uses a curated royal Potli preset), calibrates scale to `1.85 × ipd_px`, pins the gold drawstring cord to the model's wrist landmark `(wrist_x, wrist_y)`, and casts a natural lateral drop shadow against the skirt/lehenga folds.

#### 5. `VenueLightingMode` (`Step 2L — Zero-Drift Wedding Venue Chromatic Relighting`)
- Applies a physics-based **Von Kries Linear-RGB Chromatic Adaptation + Specular Zari/Gemstone Glint Boost** without altering the underlying garment/gem structure:
  - `SHOWROOM_NEUTRAL`: Identity `1.0, 1.0, 1.0` studio reference.
  - `HALDI_SUNLIGHT`: Warm morning daylight (`5500K` golden-hour bounce + crisp shadow contrast).
  - `SANGEET_STAGE`: Evening sapphire-magenta stage rim ambiance + `1.28x` diamond/sequin/zari specular sparkle boost.
  - `MANDAP_FIRELIGHT`: Sacred `2800K` warm amber-gold *Havan* glow (`R: 1.07, G: 1.01, B: 0.91`) with rich gold zari resonance.

---

### 3.4 End-to-End Request & Failure Sequence Diagram (`sequenceDiagram`)

```mermaid
sequenceDiagram
    autonumber
    actor User as Bride / Groom / Salesman
    participant UI as shaadi_studio.html (Ensemble Bar)
    participant Router as accessory_router.py (<=60L)
    participant Svc as accessory_service.py (<=250L)
    participant Repo as accessory_repository.py (<=220L)
    participant Adapter as accessory_adapter.py (<=180L)
    participant Engine as accessory_compositor.py

    User->>UI: Selects Draped Look + Clicks Jewellery / Eyewear / Safa / Venue Light (or Uploads Tray Photo)
    UI->>Router: POST /api/v1/accessories/layer (FormData: base_image_url, model_id, accessory_ids, custom_files, lighting_mode)
    Router->>Svc: apply_ensemble_layers(EnsembleLayerRequestDto, uploaded_files)
    Svc->>Repo: get_model_landmarks(model_id) & get_accessory_presets(accessory_ids)
    alt Valid Landmarks & Inputs
        Repo-->>Svc: AnatomicalLandmarksDto + tuple[AccessoryPresetDto, ...]
        Svc->>Adapter: render_layered_ensemble(base_img, landmarks, presets, custom_images, lighting_mode)
        Adapter->>Engine: apply_complete_ensemble(base_img, ...)
        Engine-->>Adapter: Layered PIL.Image (Linear-RGB + Specular Locked)
        Adapter-->>Svc: Saved output_url (/outputs/ensemble_<sha256>.jpg)
        Svc-->>Router: EnsembleLayerResponseDto (200 OK)
        Router-->>UI: JSON {status: "success", output_url, applied_layers, lighting_mode}
        UI->>User: Updates Main Canvas + Before/After Slider + QR Download
    else Invalid Image or Missing Base Look
        Svc-->>Router: raises AppBaseError(ErrorCode.VALIDATION_FAILED, http_status=400)
        Router-->>UI: HTTP 400 Standard Error JSON
        UI->>User: Announces accessible error banner (role="alert")
    end
```

### 3.5 State Machine & Data Model Diagrams (`stateDiagram-v2` & `erDiagram`)

```mermaid
stateDiagram-v2
    [*] --> BASE_OUTFIT_READY
    BASE_OUTFIT_READY --> LAYERING_ACCESSORY : toggleAccessoryPreset / uploadCustomTray
    LAYERING_ACCESSORY --> ENSEMBLE_READY : 200 OK (< 350ms)
    LAYERING_ACCESSORY --> LAYER_ERROR : AppBaseError (400/422)
    ENSEMBLE_READY --> LAYERING_ACCESSORY : stackNextAccessory / changeVenueLighting
    ENSEMBLE_READY --> BASE_OUTFIT_READY : resetToOutfitOnly
    LAYER_ERROR --> LAYERING_ACCESSORY : retryClicked
```

```mermaid
erDiagram
    BODY_TWIN_MODEL ||--|| ANATOMICAL_LANDMARKS : "has calibrated IPD=63mm coordinates"
    ENSEMBLE_SESSION }|--|| BODY_TWIN_MODEL : "targets"
    ENSEMBLE_SESSION ||--o{ ACCESSORY_LAYER : "stacks in Z-order"
    ACCESSORY_PRESET ||--o{ ACCESSORY_LAYER : "provides pixel-locked asset"
    VENUE_LIGHTING_MODE ||--|| ENSEMBLE_SESSION : "adapts linear RGB & glint"
```

---

## 4. Low-Level Plan (LLP — Deterministic Step-by-Step Execution Runbook)

1. **Step 1 (Single-Source Manifest & Layer 1 Models/Enums)**:
   - Create `core/catalog/ensemble_accessories_manifest.json` with calibrated landmarks for all 11 models, 8 royal accessory presets (`Bridal Kundan Choker & Rani Haar Set`, `Emerald Polki Jhumka & Tikka Set`, `Groom Royal Kanthla Pearl Mala`, `Haldi Gold Aviator Kala Chashma`, `Rose-Gold Bridal Cat-Eye Sunglasses`, `Royal Bandhani Jodhpuri Safa with Kalgi`, `Ivory & Gold Marwari Pagdi with Kalgi`, `Crimson Zardozi Bridal Potli Bag`), and 4 venue lighting profiles.
   - Create `core/modules/accessory/accessory_model.py` (`<= 150L`) with `StrEnum` and frozen `BaseDto` contracts.
2. **Step 2 (TDD `RED` — Write Failing Tests First)**:
   - Create `tests/test_ensemble_accessory_vton_tdd.py` (`<= 350L`) with Given-When-Then tests covering:
     1. Velvet-tray multi-piece splitting & De-Velvet stone pixel preservation (`0%` stone hue drift).
     2. `IPD = 63mm` scale calibration across Female (`f4`), Male (`m2`), Kids (`k1`), and custom photos.
     3. Zero-CAD Eyewear rim pixel lock & tinted lens transmittance (`0.18 <= alpha <= 0.75`).
     4. Flat-Cloth-to-Royal-Safa turban unfolding on Groom head crown (`m2`) without occluding eyes/mouth.
     5. Stacking multiple accessories (`Jewellery Set + Eyewear + Potli` or `Safa + Mala + Aviators`) + Venue Relighting (`HALDI_SUNLIGHT`, `SANGEET_STAGE`, `MANDAP_FIRELIGHT`).
     6. FastAPI endpoints `GET /api/v1/accessories/catalog` & `POST /api/v1/accessories/layer` (Happy + Blank/Invalid `AppBaseError` paths).
3. **Step 3 (Layer 2 Repository & Deterministic Preset Asset Generator)**:
   - Implement `core/modules/accessory/accessory_repository.py` (`<= 220L`) to load `ensemble_accessories_manifest.json`, synthesize/load high-craft studio preset textures on demand if missing, and persist custom uploads atomically.
4. **Step 4 (Core CV Engine, Layer 3 Adapter & Layer 4 Service — TDD `GREEN`)**:
   - Implement `core/steps/step2_saree_reconstruction/accessory_compositor.py`, `core/modules/accessory/accessory_adapter.py` (`<= 180L`), and `core/modules/accessory/accessory_service.py` (`<= 250L`).
   - Run `pytest` and verify all new + existing tests turn **`100% GREEN`**.
5. **Step 5 (Layer 5 Thin Router & Accessible Studio UI Integration)**:
   - Implement `core/modules/accessory/accessory_router.py` (`<= 60L`) and mount it in `api_server.py`.
   - Add the **"4. Complete Shaadi Ensemble Stacker (Jewellery Tray • Sunglasses • Groom Safa • Venue Light)"** panel in `static/shaadi_studio.html` following `modern-web-guidance` (`<button type="button" aria-pressed="...">`, `fetchpriority="high"` on main canvas, keyboard-navigable controls, and multi-file tray/frame upload).
6. **Step 6 (Visual QA Proof, Playwright Verification & Production Deployment)**:
   - Generate a 6-panel visual QA proof (`qa_complete_ensemble_jewellery_glasses_safa_proof.jpg`) and inspect via `read_file`.
   - Deploy to `newvps2` (`https://shaadivastra.aarambhax.in`) and verify live endpoints & health probes.

---

## 5. Agile User Stories & Given-When-Then Acceptance Criteria (`US-001`..`US-006`)

| Story ID | User Story | Target Files | Given-When-Then Acceptance Criteria (1:1 Automated Tests) |
| :--- | :--- | :--- | :--- |
| **`US-001`** | **As a** bridal stylist, **I want** calibrated anatomical landmarks for all 11 full-body models and any custom photo, **so that** necklaces, earrings, glasses, and safas scale to true `IPD = 63mm` proportions. | `ensemble_accessories_manifest.json`<br>`accessory_model.py`<br>`accessory_repository.py` | - `test_given_all_11_studio_models_when_fetching_landmarks_then_ipd_and_clavicle_coordinates_are_valid`<br>- `test_given_custom_portrait_when_detecting_landmarks_then_returns_calibrated_eye_ear_neck_crown_coords` |
| **`US-002`** | **As a** jeweller or bride, **I want** to scan a velvet bridal jewellery tray (or pick a Kundan/Polki preset) and layer `Choker + Rani Haar + Jhumkas + Maang Tikka` over a draped Saree/Lehenga without changing a single stone, **so that** I can check neckline harmony. | `accessory_compositor.py`<br>`accessory_adapter.py` | - `test_given_velvet_tray_photo_when_splitting_and_de_velvetting_then_gemstone_pixels_stay_unchanged`<br>- `test_given_draped_bride_when_layering_jewellery_set_then_necklace_and_jhumkas_anchor_to_clavicle_and_ears` |
| **`US-003`** | **As an** optical/bridal shopper, **I want** zero-CAD 2D eyewear/sunglasses try-on that locks the frame rim and preserves lens tint transmittance, **so that** frames never warp and eyes remain visible through tinted lenses. | `accessory_compositor.py`<br>`accessory_service.py` | - `test_given_2d_eyeglasses_frame_when_composited_on_model_then_rim_is_locked_and_lens_transmits_eye_detail` |
| **`US-004`** | **As a** groom or shopkeeper, **I want** to unfold a flat Bandhani/Leheriya/silk cloth into a pleated Royal Safa/Pagdi with Kalgi on the groom's head crown and add a Pearl Kanthla Mala, **so that** the complete groom look is previewed. | `accessory_compositor.py`<br>`accessory_service.py` | - `test_given_flat_bandhani_cloth_when_unfolded_to_groom_safa_then_crown_has_pleats_and_face_remains_unoccluded` |
| **`US-005`** | **As a** wedding shopper, **I want** to toggle wedding venue lighting (`Showroom`, `Haldi Sunlight`, `Sangeet Stage`, `Mandap Firelight`) and stack multiple accessories via API & UI, **so that** I can preview the ensemble under real ceremony lighting. | `accessory_router.py`<br>`shaadi_studio.html` | - `test_given_ensemble_look_when_switching_venue_lighting_modes_then_chromatic_temperature_and_glint_adapt_cleanly`<br>- `test_given_accessory_api_endpoints_when_called_then_catalog_and_layering_return_validated_dtos` |
