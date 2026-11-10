# ShaadiVastra Couture — Canonical Master System Architecture (HLD, LLD, LLP & Non-Silo MVP Bible)

> **Core Engineering Motto**: **"Do Not Change the Object"** — Zero hallucination, zero motif inversion, and sub-pixel fabric/gemstone/frame preservation across **24 Couture Outfits**, **1–3 Multi-Side Unstitched Counter Packets**, **12 Deep 3D-BRDF Bridal Solah-Shringar & Groom Accessories**, **4 Indian Regional Saree Drapes**, **4 Wedding Venue Lighting Environments**, **Jodi Couple Co-Try-On**, **Parivaar WhatsApp Poll Cards (with 4× Zari Loupe)**, **B2B Wholesale Gaddi 4-Drape Sheets**, and **7-Day Rental Date-Collision Lock + Digital Hygiene Passports**.

---

## 1. Why Zero-Silo Unified MVP Architecture Matters

Traditional virtual try-on tools fail in Indian wedding retail & rental because they operate in disconnected silos (garment try-on in one tool, flat 2D sticker jewellery in another, static catalog browsing without date locking, and zero family/couple approval workflows).

ShaadiVastra is engineered as a **single, unified, non-siloed MVP state machine** across all 5 web surfaces (`/`, `/catalog`, `/studio`, `/wardrobe`, `/demos`) and 1 unified backend pipeline:

```mermaid
flowchart TB
    subgraph Surfaces["1. Unified Multi-Page Web & PWA Frontend (Zero Silo Mode)"]
        Home["/ (Home Boutique)<br/>Ceremony Collections • Live Navbar Badges"]
        Catalog["/catalog (24 Outfits + Packets)<br/>Filter • Bookmark • 7-Day Date-Locked Booking Modal"]
        Studio["/studio (Unified 6-Stage Fitting Room)<br/>Selfie/11 Models + Outfit/Packet + Deep 3D-BRDF Solah-Shringar + Lifecycle Tools"]
        Wardrobe["/wardrobe (Personal Lookbook & Ledger)<br/>Saved Ensemble Looks • 1-Click WhatsApp Poll • Hygiene Passport Bookings"]
        Demos["/demos (Live Guardrail & 9-Case Vision Proof)"]
    end

    subgraph SharedState["2. Unified Client State & Cache Bus (static/shaadi_common.js)"]
        Bootstrap["GET /api/v1/bootstrap<br/>Single-RTT Hydration: 24 Designs + 11 Models + 12 3D-BRDF Presets + 4 Venue Lights + Counts"]
        SessionSWR["Stale-While-Revalidate Session Cache (sv_bootstrap_v5)"]
    end

    subgraph Layer5["3. Layer 5 — Thin FastAPI Routers (<= 60 Lines Each)"]
        ApiMain["api_server.py<br/>POST /api/v1/virtual-tryon • GET /api/v1/bootstrap • POST /api/v1/bookings"]
        TryOnRtr["core/modules/tryon/tryon_router.py<br/>/health/live • /health/ready • /health/startup • /metrics • /llms.txt • /sitemap.xml"]
        AccRtr["core/modules/accessory/accessory_router.py<br/>GET /api/v1/accessories/catalog • POST /api/v1/accessories/layer"]
        LifeRtr["core/modules/lifecycle/lifecycle_router.py<br/>POST /jodi-frame • POST /parivaar-poll-card • POST /b2b-gaddi-sheet"]
    end

    subgraph Layer4["4. Layer 4 — Domain Services (<= 250 Lines Each)"]
        Orch["core/pipeline_orchestrator.py<br/>Unified Steps 1 -> 2 -> 3 -> 4 -> 5 Orchestrator"]
        TryOnSvc["TryOnDomainService<br/>(tryon_service.py)"]
        AccSvc["AccessoryDomainService<br/>(accessory_service.py)"]
        LifeSvc["LifecycleDomainService<br/>(lifecycle_service.py)"]
    end

    subgraph Layer2_3["5. Layers 2 & 3 — Repositories (<= 220L) & Adapters (<= 180L)"]
        TryOnRepo["TryOnRepository & TryOnPipelineAdapter"]
        AccRepo["AccessoryRepository & AccessoryPipelineAdapter<br/>(ensemble_accessories_manifest.json)"]
        LifeRepo["LifecycleRepository & LifecyclePipelineAdapter<br/>(7-Day Collision Guard + Hygiene Passport Generator)"]
    end

    subgraph CoreCV["6. Deterministic Computer Vision & Deep 3D-BRDF Engine (core/steps/)"]
        Step1["Step 1: Pre-Flight Guardrail & EXIF/Skin-Tone Normalizer<br/>(step1_guardrail/)"]
        Step2["Step 2: 3-Zone & Multi-Side (1–3 Photos) Saree/Packet Unfolder<br/>(zone_splitter.py • nivi_drape_warper.py • multi_garment_warper.py)"]
        Step3["Step 3: Multi-Engine VTON Draping<br/>(Fashn 1.5 • IDM-VTON • Qwen/Flux • Local Compositor)"]
        Step4["Step 4: Elliptical Feathered Face, Hair, Hands & Feet Identity Lock<br/>(step4_identity_lock/)"]
        Step5["Step 5: Deep 3D-BRDF Solah-Shringar, Eyewear, Groom Safa & Venue Relighting<br/>(deep_brdf_renderer.py • accessory_compositor.py)"]
        Step6["Step 6: Jodi Couple Frame, Parivaar Poll + 4x Zari Loupe & B2B 4-Drape Sheet<br/>(lifecycle_compositor.py)"]
    end

    Surfaces --> SharedState
    SharedState --> Layer5
    Layer5 --> Layer4
    Layer4 --> Layer2_3
    Layer2_3 --> CoreCV
```

---

## 2. Canonical 5-Layer Module Inventory & Line-Budget Compliance

Every domain module strictly obeys the `universal-engineering-standard` 5-layer separation and line caps (`*_model.py <= 150L`, `*_repository.py <= 220L`, `*_adapter.py <= 180L`, `*_service.py <= 250L`, `*_router.py <= 60L`, `tests/*.py <= 350L`):

| Domain Module | Layer 1: Frozen DTOs (`<=150L`) | Layer 2: Repository (`<=220L`) | Layer 3: Adapter (`<=180L`) | Layer 4: Domain Service (`<=250L`) | Layer 5: FastAPI Router (`<=60L`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Layer 0 Core Utilities** | [`core_utils.py`](../core/utils/core_utils.py) (`BaseDto`, `AppBaseError`, `ErrorCode`, `TimeUtils`, `StringUtils`, `MoneyUtils`, `FileAtomicUtils`, `CryptoUtils`, `GLOBAL_TELEMETRY`) | — | — | — | — |
| **`tryon`** (`core/modules/tryon/`) | [`tryon_model.py`](../core/modules/tryon/tryon_model.py) | [`tryon_repository.py`](../core/modules/tryon/tryon_repository.py) | [`tryon_adapter.py`](../core/modules/tryon/tryon_adapter.py) | [`tryon_service.py`](../core/modules/tryon/tryon_service.py) | [`tryon_router.py`](../core/modules/tryon/tryon_router.py) |
| **`accessory`** (`core/modules/accessory/`) | [`accessory_model.py`](../core/modules/accessory/accessory_model.py) | [`accessory_repository.py`](../core/modules/accessory/accessory_repository.py) | [`accessory_adapter.py`](../core/modules/accessory/accessory_adapter.py) | [`accessory_service.py`](../core/modules/accessory/accessory_service.py) | [`accessory_router.py`](../core/modules/accessory/accessory_router.py) |
| **`lifecycle`** (`core/modules/lifecycle/`) | [`lifecycle_model.py`](../core/modules/lifecycle/lifecycle_model.py) | [`lifecycle_repository.py`](../core/modules/lifecycle/lifecycle_repository.py) | [`lifecycle_adapter.py`](../core/modules/lifecycle/lifecycle_adapter.py) | [`lifecycle_service.py`](../core/modules/lifecycle/lifecycle_service.py) | [`lifecycle_router.py`](../core/modules/lifecycle/lifecycle_router.py) |

---

## 3. End-to-End Non-Silo Execution Sequence (`sequenceDiagram`)

```mermaid
sequenceDiagram
    autonumber
    actor User as Bride / Groom / Family / Gaddi Merchant
    participant UI as Studio & Wardrobe UI (/studio, /wardrobe)
    participant API as FastAPI Server (api_server.py + Routers)
    participant S1_4 as Steps 1–4: Guardrail, 3-Zone Unfold, VTON & Identity Lock
    participant S5 as Step 5: AccessoryDomainService (Deep 3D-BRDF)
    participant S6 as Step 6: LifecycleDomainService (Jodi / Poll / B2B / Lock)

    User->>UI: Open /studio (Hydrates 24 Outfits + 11 Models + 12 Presets via GET /api/v1/bootstrap)
    User->>UI: Select Model (or Selfie) + Outfit/Folded Packet + Solah-Shringar Presets + Venue Light
    UI->>API: POST /api/v1/virtual-tryon (Unified Single-Pass Request)
    API->>S1_4: Validate Photo -> Unfold 1-3 Saree Sides -> Drape Garment -> Lock Face/Hands/Feet
    S1_4-->>API: Pure Fitted Outfit PIL Image (768x1024)
    API->>S5: apply_ensemble_to_pil_image(fitted_pil, preset_accessory_ids, venue_lighting)
    S5-->>API: Deep 3D-BRDF Layered Ensemble PIL + Applied Layer Labels
    API-->>UI: 200 OK (image_url, pure_outfit_url, applied_ensemble_layers)

    opt Instant Post-Try-On Accessory / Lighting Toggling (<350ms, Zero Re-Generation)
        User->>UI: Toggle Bridal Kundan Nath / Matha Patti / Kamarbandh / Safa / Eyewear / Venue Light
        UI->>API: POST /api/v1/accessories/layer (base_image_url = pureOutfitBaseUrl)
        API->>S5: apply_ensemble_layers(request)
        S5-->>UI: 200 OK (output_url, applied_layers, elapsed_ms)
    end

    opt India Wedding Lifecycle Actions (Studio OR Wardrobe — Zero Silo)
        User->>UI: Click "💑 Jodi Couple Frame"
        UI->>API: POST /api/v1/lifecycle/jodi-frame
        API->>S6: create_jodi_couple_frame() -> 1200x960 Mandap Frame + Harmony % + 15% Bundle Savings
        S6-->>UI: 200 OK (output_url, harmony_score_pct, combined_rent_inr)

        User->>UI: Click "📲 WhatsApp Family Poll Card"
        UI->>API: POST /api/v1/lifecycle/parivaar-poll-card
        API->>S6: create_parivaar_poll_card() -> 1080x1350 Card + 4x Zari Loupe + wa.me Deep Link
        S6-->>UI: 200 OK (output_url, whatsapp_share_url)

        User->>UI: Click "🏪 B2B 4-Drape Gaddi Sheet"
        UI->>API: POST /api/v1/lifecycle/b2b-gaddi-sheet
        API->>S6: create_b2b_gaddi_sheet() -> 1200x1500 4-Regional-Drape Sheet + Counter Swatch Proof
        S6-->>UI: 200 OK (output_url, drapes_rendered)
    end

    User->>UI: Save Look to Wardrobe -> Book 3-Day Rental (POST /api/v1/bookings)
    API->>S6: verify_and_issue_hygiene_passport(design_id, size, event_date)
    alt Date within ±3 Days of Existing Booking for Same (design_id, size)
        S6-->>UI: 409 Conflict (7-Day Dry-Clean & Transit Buffer Lock)
    else Date Available
        S6-->>UI: 200 OK (Booking Confirmed + Digital Hygiene Passport HYG-... & SEAL-UV254-...)
    end
```

---

## 4. Low-Level Pipeline & Mathematical Specification (Steps 1 to 6)

### 4.1 Step 1 — Pre-Flight Customer & Garment Guardrails (`core/steps/step1_guardrail/`)
- **EXIF Orientation Normalization**: Transposes smartphone portraits (`Orientation` tags `1..8`) before any pixel slicing.
- **Document / Screenshot / Headless Rejector**: Rejects invoices, text screenshots, and headless mannequins while supporting inclusive Indian skin tones (`YCbCr` + `HSV` dusky/wheatish/fair thresholds) and full-body studio shots.
- **Server-Side Category Enforcer (`enforce_garment_category`)**: Guarantees sarees, lehengas, salwar suits, sherwanis, and kurtas always run as `one-pieces` (`Full-Body Head-to-Toe`) so lower skirts/pleats are never truncated at the waist.

### 4.2 Step 2 — 3-Zone & Multi-Side (1–3 Photos) Unstitched Saree & Packet Reconstruction (`core/steps/step2_saree_reconstruction/`)
- **Multi-Side Photo Assignment (`zone_splitter.py`)**:
  - **1 Photo**: Deskews rotated counter packets via covariance eigenvectors, strips background table margins, locates the highest-frequency Zari border strip across all 4 edges (`bottom`, `top`, `left`, `right`) and normalizes it horizontally (`width >= height`), and separates the high-ornamentation `pallu_panel` from the repeating `body_swatch`.
  - **2 Photos**: Photo 1 $\to$ `body_swatch` + `border_strip`; Photo 2 $\to$ dedicated `pallu_panel`.
  - **3+ Photos**: Photo 1 $\to$ `body_swatch`; Photo 2 $\to$ `pallu_panel`; Photo 3 $\to$ `border_strip`.
- **Aspect-Preserving Right-Side-Up Seamless Tiling (`nivi_drape_warper.py`)**:
  - Uses edge roll-crossfade (`15%` margin) without `np.flipud` or `np.fliplr` so directional mango/paisley/peacock *butis* never turn upside down.
- **4 Regional Indian Saree Drapes**:
  1. `nivi_classic`: Left-shoulder diagonal Pallu Aanchal (`92%` true Pallu fidelity) + 7 cylindrical lower pleats + contrast border-matched blouse.
  2. `gujarati_seedha`: Front-right-to-left diagonal *Seedha Pallu* apron with silhouette-clamped Zari border (zero background spill).
  3. `bengali_athpourey`: Wide double-shoulder *Laal-Paar* box-pleated front cowl with upper chest Zari band.
  4. `maharashtrian_nauvari`: 9-yard *Kashta* center-leg Zari border division.

### 4.3 Step 3 & Step 4 — Multi-Engine Draping & Elliptical Feathered Identity Lock (`core/steps/step4_identity_lock/`)
- **Step 3 Routing**: Supports `antigravity-nano-banana`, `sdxl-idm-vton`, `fashn-vton-1.5-hf`, `qwen-image-edit`, `flux-kontext`, and deterministic local fallback with output skin-corruption validation (`validate_tryon_output_quality`).
- **Step 4 Identity Lock (`preserve_person_identity`)**: Restores 100% of the customer's original face, hair, hairline, bare forearms/hands, and feet/ankles using an elliptical Gaussian-feathered alpha mask in linear RGB (`gamma = 2.0`) so facial identity never drifts.

### 4.4 Step 5 — Deep 3D-BRDF Complete Ensemble & Solah-Shringar Engine (`deep_brdf_renderer.py` & `accessory_compositor.py`)
Eliminates flat 2D sticker overlays via physically-based 3D surface normals $\mathbf{N} = (n_x, n_y, n_z)$ and Blinn-Phong specular reflection:
$$I_{\text{spec}} = k_s \cdot \max\left(0, \mathbf{N} \cdot \mathbf{H}\right)^{\alpha}, \quad \mathbf{H} = \frac{\mathbf{L} + \mathbf{V}}{\|\mathbf{L} + \mathbf{V}\|}$$
- **12 Curated Presets Across 8 Categories (`core/catalog/ensemble_accessories_manifest.json`)**:
  1. `acc_kundan_bridal_set` (`jewellery_set` — Royal Bikaneri Kundan & Emerald Choker + Jhumkas + Tikka)
  2. `acc_polki_ruby_set` (`jewellery_set` — Jaipur Jadau Uncut Polki & Burmese Ruby Bridal Set)
  3. `acc_temple_jhumka_tikka` (`earrings` — South Indian 22K Kemp Temple Jhumka & Maang Tikka)
  4. `acc_bridal_kundan_nath` (`nose_ring` — 3D 22K Gold & Ruby Bridal Nath Hoop + Catenary Pearl *Sahara* Chain to Left Ear)
  5. `acc_royal_matha_patti` (`headband` — Twin-Arched Jadau Kundan & Pearl Hairline *Matha Patti* across Forehead)
  6. `acc_zari_kamarbandh` (`waist_belt` — 3D Cylindrical Temple Gold & Emerald *Kamarbandh* Waist Belt with Pearl *Ghungroo* Drops)
  7. `acc_haldi_gold_aviator` (`eyewear` — Haldi & Mehendi 22K Gold Rim Emerald Aviator Sunglasses with 3D Temple Arms to Ears)
  8. `acc_bridal_rosegold_cateye` (`eyewear` — Sangeet Rose-Gold Rim Crystal Cat-Eye Glasses with Fresnel Glaze)
  9. `acc_jodhpuri_bandhani_safa` (`safa_turban` — Jodhpuri Crimson & Gold Bandhani Royal Groom Safa + Pearl Kalgi)
  10. `acc_marwari_ivory_safa` (`safa_turban` — Udaipur Ivory & Gold Tissue Zari Groom Pagdi + Emerald Kalgi)
  11. `acc_groom_kanthla_mala` (`necklace` — Royal Groom 5-Strand Basra Pearl & Emerald Kanthla Haar)
  12. `acc_crimson_zardozi_potli` (`potli_bag` — Bridal Crimson Velvet & Gold Zardozi Pearl-Tassel Potli Bag)
- **4 Wedding Venue Chromatic Adaptation Modes (`VenueLightingMode`)**:
  - `showroom_neutral` (`4500K`), `haldi_sunlight` (`5500K`), `sangeet_stage` (`6200K` diamond sparkle), and `mandap_firelight` (`2800K` sacred fire gold).

### 4.5 Step 6 — India Wedding Lifecycle & B2B Wholesale Engine (`lifecycle_compositor.py` & `core/modules/lifecycle/`)
1. **Jodi Couple Co-Try-On Frame (`POST /api/v1/lifecycle/jodi-frame`)**:
   - Composites Bride & Groom full-body looks side-by-side inside a `1200×960` Royal Mandap portrait, computes CIE/RGB **Chromatic Harmony (`84.5–98.8%`)**, embeds a central `4×` Zari Loupe, and applies a **15% Jodi 3-Day Bundle Discount**.
2. **Parivaar WhatsApp Approval Poll Card (`POST /api/v1/lifecycle/parivaar-poll-card`)**:
   - Renders a `1080×1350` (4:5 portrait) WhatsApp story/chat card comparing `Look A` vs `Look B`, embeds a **`4×` Magnified Zari & Gemstone Circular Loupe (`220×220`)**, displays 3-Day Rental vs MRP savings, and returns a pre-formatted `https://wa.me/?text=...` deep link.
3. **B2B Wholesale Gaddi 4-Drape Sheet (`POST /api/v1/lifecycle/b2b-gaddi-sheet`)**:
   - Takes 1 folded counter saree photo (`SV-117` or uploaded image), unfolds it across all 4 Indian regional drapes (*Nivi Classic*, *Gujarati Seedha Pallu*, *Bengali Athpourey*, *Maharashtrian Nauvari*) into a `1200×1500` wholesale catalog sheet, and prints the **100% Unchanged Counter Packet + Extracted Body & Zari Border Swatches** at the bottom.
4. **7-Day (`±3 Day`) Rental Date-Collision Lock & Digital Hygiene Passport (`POST /api/v1/bookings`)**:
   - Blocks overlapping reservations for the same `(design_id, size)` within `±3 days` (`409 Conflict`) to guarantee outbound shipping + 3-day event wear + return transit + **6-Stage 135°C Steam + 254nm UV-C + Ozone Sanitization**, and issues a deterministic `HygienePassportDto` (`HYG-...` + `SEAL-UV254-...`).
5. **3-Second "Zari-Shimmer & Pallu-Sway" Motion Micro-Reel (`POST /api/v1/lifecycle/zari-shimmer-reel`, `US-201`)**:
   - Synthesizes a 10-frame looping animated GIF (`/outputs/zari_reel_<hash>.gif`) + a `1200×960` 4-Phase Specular Shimmer Storyboard (`/outputs/zari_storyboard_<hash>.jpg`). Sweeps a diagonal 22K gold & diamond spotlight across the Zari border and 3D-BRDF jewellery while applying a gentle lower-pleat silk breeze wave ($\Delta x(y, \theta_k) = A(y)\sin(y/24 + \theta_k)$ for $y > 272$) with the upper face, hair, and hands 100% locked.
6. **"Parivaar / Baraat" 4-Person Family Theme Coordinator Frame (`POST /api/v1/lifecycle/baraat-family-frame`, `US-202`)**:
   - Composites **Bride (`Dulhan`)**, **Groom (`Dulha`)**, **Parivaar Woman (`Sister / Mother`)**, and **Kid (`Baraat Junior`)** side-by-side inside a `1400×980` Royal Mandap frame, extracts dominant weave swatches, computes **4-Way Family Chromatic Harmony (`86.5–99.1%`)**, and applies a **20% Parivaar 4-Outfit Group Rental Bundle Discount**.

---

## 5. Complete REST API Contract Registry

| Method & Path | Layer / Module | Purpose & Response Contract |
| :--- | :--- | :--- |
| `GET /api/v1/bootstrap` | `api_server.py` | Single-RTT hydration: `designs` (24), `accessories_catalog` (12 presets + 4 lights), `wishlist_ids`, counts |
| `POST /api/v1/virtual-tryon` | `api_server.py` | Unified 5-Step Virtual Try-On (Steps 1–4 Garment VTON + Step 5 Deep 3D-BRDF Ensemble + Venue Light) |
| `GET /api/v1/accessories/catalog` | `accessory_router.py` | Query 12 Deep 3D-BRDF presets & 4 venue lighting modes (filterable by `category`, `model_area`) |
| `POST /api/v1/accessories/layer` | `accessory_router.py` | `<350ms` instant stacking of presets, custom velvet-tray/frame/safa scans & venue lighting |
| `POST /api/v1/lifecycle/jodi-frame` | `lifecycle_router.py` | Render `1200×960` Bride + Groom Royal Mandap Frame + Harmony Score + 15% Jodi Bundle Discount |
| `POST /api/v1/lifecycle/baraat-family-frame` | `lifecycle_router.py` | Render `1400×980` 4-Person Parivaar/Baraat Family Frame + 4-Way Harmony + 20% Group Discount |
| `POST /api/v1/lifecycle/zari-shimmer-reel` | `lifecycle_router.py` | Render 10-Frame Looping Zari-Shimmer & Pallu-Sway GIF + `1200×960` 4-Phase Specular Storyboard |
| `POST /api/v1/lifecycle/parivaar-poll-card` | `lifecycle_router.py` | Render `1080×1350` WhatsApp Family Poll Card (`Look A vs Look B` + `4×` Zari Loupe + `wa.me` link) |
| `POST /api/v1/lifecycle/b2b-gaddi-sheet` | `lifecycle_router.py` | Render `1200×1500` B2B 4-Regional-Drape Wholesale Catalog Sheet from 1 folded counter saree |
| `POST /api/v1/bookings` | `api_server.py` + `lifecycle` | Create 3-day rental reservation with `±3 day` (`7-day`) collision lock (`409 Conflict`) + `hygiene_passport` |
| `GET /api/v1/saved-looks` / `POST` / `DELETE` | `api_server.py` | Persistent Lookbook CRUD (supports pure looks, Step 5 layered ensembles, and Lifecycle frames) |
| `GET /health/live`, `/ready`, `/startup`, `/metrics` | `tryon_router.py` | 3-Tier Kubernetes/Systemd health probes + Prometheus latency/counter metrics |
| `GET /llms.txt`, `/sitemap.xml`, `/robots.txt`, `/sw.js` | `tryon_router.py` | AI Search GEO manifest, XML Sitemap, and Offline-First PWA Service Worker |

---

## 6. Automated TDD Verification Matrix (`57/57 Passing Tests`)

| Test Suite File | Stories / Scope Covered | Test Count |
| :--- | :--- | :--- |
| [`tests/test_saree_pallu_multiside_qa.py`](../tests/test_saree_pallu_multiside_qa.py) | 1–3 Multi-Side Saree Zone Splitter, Contrast Pallu Aanchal Lock, Right-Side-Up Motif Tiling | `4` |
| [`tests/test_ensemble_accessory_vton_tdd.py`](../tests/test_ensemble_accessory_vton_tdd.py) | `US-001..US-005`: 11-Model IPD=63mm Landmarks, Velvet-Tray De-Velvet, Zero-CAD Eyewear, Royal Safa, Deep 3D-BRDF Normals, Unified Bootstrap | `9` |
| [`tests/test_india_lifecycle_jodi_b2b_tdd.py`](../tests/test_india_lifecycle_jodi_b2b_tdd.py) | `US-101..US-106`, `US-201..US-202`: Solah-Shringar (`Nath`, `Matha Patti`, `Kamarbandh`), Jodi Frame, Parivaar WhatsApp Poll + `4×` Loupe, B2B 4-Drape Sheet, 7-Day Booking Collision Lock (`409`), 3s Zari-Shimmer Reel, 4-Person Baraat Family Frame | `8` |
| [`tests/test_canonical_skills_alignment.py`](../tests/test_canonical_skills_alignment.py) | Layer 0 Core Utilities, 5-Layer File Line Budgets, 3-Tier Health Probes, GEO `/llms.txt`, Mobile PWA Tab Bar | `6` |
| [`tests/test_tdd_pipeline_edge_cases.py`](../tests/test_tdd_pipeline_edge_cases.py) | 30 Real-World Computer Vision, Security (SSRF/XSS), Concurrency, PSNR/SSIM & Identity Lock Benchmarks | `30` |

### Companion Deep-Dive Specification Documents
- [`docs/specs/complete_ensemble_accessory_vton_hld_lld_llp.md`](./specs/complete_ensemble_accessory_vton_hld_lld_llp.md) — Step 5 Deep 3D-BRDF Jewellery, Eyewear & Safa Specification
- [`docs/specs/india_lifecycle_jodi_b2b_bridal_hld_lld_llp.md`](./specs/india_lifecycle_jodi_b2b_bridal_hld_lld_llp.md) — Step 6 India Wedding Lifecycle, Solah-Shringar & B2B Gaddi Specification
- [`docs/specs/code_review_india_market_lifecycle_master_audit.md`](./specs/code_review_india_market_lifecycle_master_audit.md) — India Market Lifecycle & Customer Experience Audit
