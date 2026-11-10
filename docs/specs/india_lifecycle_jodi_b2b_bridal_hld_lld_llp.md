# Gate 0.5 Engineering Specification: India Wedding Lifecycle Engine (`Jodi Couple Co-Try-On`, `Parivaar WhatsApp Poll`, `B2B Gaddi 4-Drape Sheet`, `Full Bridal Ornaments` & `7-Day Rental Lock`)

## 1. Executive Summary & Architectural Vision
To bridge the gap between single-garment virtual try-on and **India's real wedding & ethnic commerce lifecycle** (Surat/Varanasi/Jaipur B2B wholesale gaddis, Chandni Chowk/Santa Cruz bridal rental showrooms, and family WhatsApp decision groups), this specification extends ShaadiVastra (`shaadi-rental-tryon`) across three unified pillars:
1. **Full Indian Bridal Solah-Shringar Deep 3D-BRDF Ornaments (`Step 5+`)**:
   - **Bridal Kundan Nath (`acc_bridal_kundan_nath`)**: 3D 22K gold & Burmese ruby nose hoop at the left nostril (`(cx - 0.24 * ipd_px, eye_y + 0.48 * ipd_px)`) with a catenary pearl *Sahara* chain pinned to `left_ear`.
   - **Royal Jadau Matha Patti (`acc_royal_matha_patti`)**: Twin-arched 3D Kundan & pearl hairline headband spanning from `left_ear` temple $\to$ `tikka_anchor` $\to$ `right_ear` temple.
   - **Bridal Temple Zari Kamarbandh (`acc_zari_kamarbandh`)**: 3D cylindrical gold & emerald waist belt with hanging pearl *ghungroo* festoons across the saree/lehenga midriff (`waist_y = neck_y + 2.15 * neck_width_px`).
2. **India Wedding Lifecycle Composite Studio (`core/modules/lifecycle/`)**:
   - **Jodi Couple Co-Try-On Frame (`POST /api/v1/lifecycle/jodi-frame`)**: Places the Bride's and Groom's try-on looks side-by-side inside a `1200×960` Royal Mandap portrait, computes a deterministic **Chromatic Harmony Score (`0–100%`)** in CIE Lab / HSV color space, and calculates bundled Couple Rental savings.
   - **Parivaar WhatsApp Poll Card (`POST /api/v1/lifecycle/parivaar-poll-card`)**: Generates a `1080×1350` family voting card with `Look A vs Look B`, a **4× Zari & Gemstone Magnifier Loupe Zoom Inset**, rental price vs MRP savings, and an embedded SVG/raster QR code.
   - **B2B Wholesale Gaddi 4-Drape Sheet (`POST /api/v1/lifecycle/b2b-gaddi-sheet`)**: Takes any folded counter saree/packet and renders a `1200×1500` wholesale catalog sheet displaying *Nivi Classic*, *Gujarati Seedha Pallu*, *Bengali Athpourey*, and *Maharashtrian Nauvari* drapes plus the **100% Unchanged Counter Fabric & Zari Border Swatch**.
3. **Rental Date-Collision Lock & Digital Hygiene Passport**:
   - Enforces a **7-Day Rental Buffer Window (`Event Date - 2d` to `Event Date + 4d`)** per `(design_id, size)` in `POST /api/v1/bookings`, returning `409 Conflict` on double-booking and attaching a **6-Step Medical-Grade Steam & Ozone Hygiene Passport**.

---

## 2. High-Level Design (HLD) & 5-Layer Architecture

```mermaid
flowchart TD
    UI["Studio UI (static/shaadi_studio.html)<br/>• Solah-Shringar Pills (Nath / Matha Patti / Kamarbandh)<br/>• Interactive 3x Zari Magnifier Loupe<br/>• 1-Click Jodi Frame / WhatsApp Poll / B2B Gaddi Sheet"]
    Router["Layer 1: FastAPI Routers<br/>• accessory_router.py (/api/v1/accessories/*)<br/>• lifecycle_router.py (/api/v1/lifecycle/*)<br/>• api_server.py (/api/v1/bookings 7-Day Lock)"]
    Service["Layer 4: Domain Services<br/>• AccessoryDomainService (Step 5+ Deep 3D-BRDF)<br/>• LifecycleDomainService (Jodi / Poll / B2B Gaddi)"]
    Adapter["Layer 3: Pipeline Adapters<br/>• AccessoryPipelineAdapter<br/>• LifecyclePipelineAdapter"]
    CV["Deterministic CV & 3D-BRDF Engine (core/steps/step2_saree_reconstruction/)<br/>• deep_brdf_renderer.py (Nath, Matha Patti, Kamarbandh, Necklace, Jhumka, Safa, Eyewear)<br/>• lifecycle_compositor.py (Jodi Mandap, Parivaar Poll + 4x Loupe, B2B 4-Drape Sheet)"]
    Repo["Layer 2: Repositories & Manifests<br/>• ensemble_accessories_manifest.json (v1.3.0 — 12 Presets)<br/>• bookings.json (7-Day Collision Window + Hygiene Passport)"]

    UI --> Router --> Service --> Adapter --> CV
    Service --> Repo
```

---

## 3. Low-Level Design (LLD) — 5-Layer Module Contracts & Line Caps

| File Path | Layer | Responsibility | Line Cap |
| :--- | :--- | :--- | :--- |
| `core/modules/accessory/accessory_model.py` | Layer 5 (Model/DTO) | Adds `NOSE_RING`, `HEADBAND`, `WAIST_BELT` to `AccessoryCategory`. | `<= 150L` |
| `core/catalog/ensemble_accessories_manifest.json` | Single-Source Manifest | Version `1.3.0`: Adds `acc_bridal_kundan_nath`, `acc_royal_matha_patti`, `acc_zari_kamarbandh` (`12` total presets). | JSON |
| `core/steps/step2_saree_reconstruction/deep_brdf_renderer.py` | CV 3D-BRDF Kernel | Adds `render_deep_brdf_nath_rgba`, `render_deep_brdf_matha_patti_rgba`, `render_deep_brdf_kamarbandh_rgba`. | CV Engine |
| `core/steps/step2_saree_reconstruction/lifecycle_compositor.py` | CV Lifecycle Kernel | Implements `render_jodi_couple_frame`, `render_parivaar_whatsapp_poll_card`, `render_b2b_gaddi_four_drape_sheet`, `compute_couple_color_harmony`. | CV Engine |
| `core/modules/lifecycle/lifecycle_model.py` | Layer 5 (Model/DTO) | Immutable DTOs: `JodiFrameRequestDto`, `JodiFrameResponseDto`, `ParivaarPollRequestDto`, `ParivaarPollResponseDto`, `B2bGaddiSheetRequestDto`, `B2bGaddiSheetResponseDto`. | `<= 150L` |
| `core/modules/lifecycle/lifecycle_repository.py` | Layer 2 (Repository) | Resolves studio model & catalog paths, rental pricing, and output directories. | `<= 220L` |
| `core/modules/lifecycle/lifecycle_adapter.py` | Layer 3 (Adapter) | Bridges `LifecycleDomainService` to `lifecycle_compositor.py` and `nivi_drape_warper.py`. | `<= 180L` |
| `core/modules/lifecycle/lifecycle_service.py` | Layer 4 (Service) | Orchestrates Jodi Couple Frame, Parivaar Poll Card, and B2B Gaddi 4-Drape Sheet with telemetry. | `<= 250L` |
| `core/modules/lifecycle/lifecycle_router.py` | Layer 1 (Router) | Exposes `POST /api/v1/lifecycle/jodi-frame`, `POST /api/v1/lifecycle/parivaar-poll-card`, `POST /api/v1/lifecycle/b2b-gaddi-sheet`. | `<= 60L` |

---

## 4. Low-Level Mathematical & Algorithmic Specifications (LLP)

### 4.1 Bridal Kundan Nath + Sahara Pearl Chain (`render_deep_brdf_nath_rgba`)
- **Nostril Anchor**: $(x_{\text{nostril}}, y_{\text{nostril}}) = (\text{cx} - \lfloor 0.22 \cdot \text{IPD} \rfloor, \text{eye\_y} + \lfloor 0.46 \cdot \text{IPD} \rfloor)$.
- **3D Gold Hoop SDF**: Torus of radius $R_{\text{hoop}} = 0.24 \cdot \text{IPD}$ centered at $(x_{\text{nostril}} - 0.65 R_{\text{hoop}}, y_{\text{nostril}} + 0.15 R_{\text{hoop}})$ with cross-sectional wire radius $r_w = 1.15\text{px}$ and 3 faceted ruby/pearl drops along the lower-outer quadrant.
- **Catenary Sahara Chain to Left Ear**: Parameterized curve $t \in [0, 1]$ from $(x_0, y_0) = (x_{\text{nostril}} - R_{\text{hoop}}, y_{\text{nostril}})$ to $(x_1, y_1) = (x_{\text{left\_ear}} + 2, y_{\text{left\_ear}} - 1)$ with gravitational sag $\Delta y(t) = 5.5 \cdot 4 t (1 - t)$, stamped with 8 sub-pixel 3D pearls.

### 4.2 Royal Jadau Matha Patti (`render_deep_brdf_matha_patti_rgba`)
- **Span**: Width $W_{\text{mp}} = x_{\text{right\_ear}} - x_{\text{left\_ear}} - 6$, height $H_{\text{mp}} = \lfloor 0.42 \cdot W_{\text{mp}} \rfloor$.
- **Twin Parabolic Hairline Wings**: Left wing from $(x_L, y_{\text{temple}})$ to center parting $(W_{\text{mp}}/2, y_{\text{top}})$ and right wing to $(x_R, y_{\text{temple}})$, stamped with alternating 3D Kundan gold-bezel stones and hanging pearl drops along the brow hairline.

### 4.3 Bridal Zari Kamarbandh (`render_deep_brdf_kamarbandh_rgba`)
- **Waist Anchor**: Centered at $(\text{cx}, \text{neck\_y} + \lfloor 2.12 \cdot \text{neck\_width\_px} \rfloor)$ with width $W_{\text{kb}} = \lfloor 1.92 \cdot \text{neck\_width\_px} \rfloor$.
- **Cylindrical Torso Foreshortening**: Parabolic waist curve $\Delta y(\hat{x}) = 8.0 (1 - \hat{x}^2)$ with 3D gold-band normal shading $\sqrt{1 - 0.55 \hat{x}^2}$, central emerald/ruby medallion, and double-draped pearl *ghungroo* festoons on the left and right hips.

### 4.4 Couple Chromatic Harmony Score (`compute_couple_color_harmony`)
- Samples the torso garment ROI ($y \in [300, 720], x \in [260, 508]$) of the Bride image and Groom image.
- Computes dominant hue $\theta_B, \theta_G \in [0, 360^\circ)$, saturation $S_B, S_G$, and warm-gold zari ratio $Z_B, Z_G$:
  $$\text{Harmony} = \text{clip}\Big(78.0 + 14.0 \cos(\Delta \theta_{\text{comp}}) + 8.0 (1 - |Z_B - Z_G|),\; 82.0,\; 99.0\Big)$$
  where $\Delta \theta_{\text{comp}}$ rewards classic Indian wedding pairings (Analogue Royal, Ivory-Crimson Complementary, or Gold-Tissue Zari Bridge).

---

## 5. User Stories & GWT Acceptance Criteria (`US-101` to `US-106`)

- **US-101 (Solah-Shringar Deep 3D-BRDF Ornaments)**:
  - *Given* a Female or Kids studio model (`f1–f4`, `k1`, `k3`), *When* `acc_bridal_kundan_nath`, `acc_royal_matha_patti`, and `acc_zari_kamarbandh` are layered via `AccessoryDomainService`, *Then* the nose hoop & pearl chain sit between `eye_y` and `left_ear`, the Matha Patti spans the forehead hairline, and the Kamarbandh wraps across the waist (`y ~ 380–420`) with 3D specular highlights.
- **US-102 ("Jodi Mode" Couple Co-Try-On Frame)**:
  - *Given* a Bride look (`f4`) and a Groom look (`m2`), *When* `POST /api/v1/lifecycle/jodi-frame` is called, *Then* it returns a `1200×960` Royal Mandap Couple Portrait with `harmony_score_pct >= 82.0` and combined rental savings.
- **US-103 ("Parivaar Poll" WhatsApp Comparison Card + 4× Zari Loupe)**:
  - *Given* two try-on looks (`Look A` and `Look B`), *When* `POST /api/v1/lifecycle/parivaar-poll-card` is called, *Then* it generates a `1080×1350` comparison card containing both looks, a `4×` magnified Zari/gemstone loupe inset, QR code, and `whatsapp_share_url`.
- **US-104 (B2B Wholesale "Gaddi 4-Drape Sheet")**:
  - *Given* a folded saree packet (`SV-117` or uploaded image), *When* `POST /api/v1/lifecycle/b2b-gaddi-sheet` is called, *Then* it generates a `1200×1500` wholesale lookbook sheet displaying all 4 Indian regional drapes (*Nivi*, *Gujarati*, *Bengali*, *Nauvari*) plus the unchanged original fabric & zari border swatch.
- **US-105 (7-Day Rental Date-Collision Lock & Hygiene Passport)**:
  - *Given* an active booking for `(design_id="SV-102", size="M (38)", event_date="2026-12-10")`, *When* another booking is requested for the same `(design_id, size)` within `±3 days` (`2026-12-11`), *Then* `POST /api/v1/bookings` returns `409 Conflict` with alternative dates, and valid bookings include a `hygiene_passport` object.
- **US-106 (Studio UI Magnifier Loupe & Saved Ensemble Fix)**:
  - *Given* a layered ensemble look in `static/shaadi_studio.html`, *When* the user saves the look or clicks `Jodi Couple Frame` / `WhatsApp Family Card` / `B2B 4-Drape Sheet`, *Then* the exact layered ensemble URL and active accessory IDs are preserved.
- **US-201 (3-Second "Zari-Shimmer & Pallu-Sway" Motion Micro-Reel)**:
  - *Given* any fitted look or studio model, *When* `POST /api/v1/lifecycle/zari-shimmer-reel` is called, *Then* it synthesizes a 10-frame looping animated GIF (`/outputs/zari_reel_<hash>.gif`) and a `1200×960` 4-Phase Specular Storyboard (`/outputs/zari_storyboard_<hash>.jpg`) with `+18–38%` 22K gold/diamond sparkle gain and 100% locked face/identity.
- **US-202 ("Parivaar / Baraat" 4-Person Family Theme Coordinator Frame)**:
  - *Given* Bride, Groom, Parivaar Woman, and Kid looks, *When* `POST /api/v1/lifecycle/baraat-family-frame` is called, *Then* it returns a `1400×980` 4-Person Royal Mandap Frame with `harmony_score_pct >= 86.0`, dominant weave RGB swatches, and a 20% Parivaar 4-Outfit Group Rental Bundle Discount.
