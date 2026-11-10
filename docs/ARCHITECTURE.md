# ShaadiVastra Couture — Canonical System Architecture (HLD, LLD & 5-Layer Blueprint)

> **Motto**: **"Do Not Change the Object"** — Deterministic, sub-pixel faithful Virtual Try-On for 24 Indian Bridal, Groom & Kids Outfits, Unstitched Counter Packets (`1–3 Multi-Side Photos`), Velvet-Tray Bridal Jewellery Sets, Zero-CAD 2D Eyewear/Sunglasses, and Flat-Cloth Groom Safas/Pagdis across 11 Full-Body Studio Models.

---

## 1. High-Level System Architecture (`flowchart TB`)

```mermaid
flowchart TB
    subgraph Client["Responsive Web & PWA Studio (Mobile 390x844 • Desktop 1440x900)"]
        Home["/ (Home Boutique)"]
        Catalog["/catalog (24 Outfits + Counter Packets)"]
        Studio["/tryon (Virtual Fitting & Ensemble Studio)"]
        Wardrobe["/wardrobe (Saved Looks & Booking)"]
        Demos["/demos (9 Verified Vision Benchmarks)"]
    end

    subgraph Layer5["Layer 5: Thin FastAPI Routers (<= 60 Lines Each)"]
        TryOnRouter["tryon_router.py<br/>(/health/*, /metrics, /llms.txt, /sitemap.xml, /sw.js)"]
        AccRouter["accessory_router.py<br/>(/api/v1/accessories/catalog, /api/v1/accessories/layer)"]
        ApiMain["api_server.py<br/>(/api/v1/tryon, /api/v1/bootstrap)"]
    end

    subgraph Layer4["Layer 4: Domain Services (<= 250 Lines Each)"]
        TryOnSvc["TryOnDomainService<br/>(tryon_service.py)"]
        AccSvc["AccessoryDomainService<br/>(accessory_service.py)"]
    end

    subgraph Layer2_3["Layers 2 & 3: Repositories (<= 220L) & Adapters (<= 180L)"]
        TryOnRepo["TryOnRepository"]
        TryOnAdapter["TryOnPipelineAdapter"]
        AccRepo["AccessoryRepository"]
        AccAdapter["AccessoryPipelineAdapter"]
    end

    subgraph CoreCV["Deterministic Computer Vision & Multi-Engine Pipeline (core/steps/)"]
        Step1["Step 1: Input Guardrails & Auto-Category Resolver"]
        Step2["Step 2: Saree/Garment Zone Splitter (1-3 Sides) & Nivi/Regional Drape Warper"]
        Step2Acc["Step 2J/2G/2S: Velvet-Tray Jewellery, Zero-CAD Eyewear, Groom Safa & Venue Relighting"]
        Step3["Step 3: Multi-Engine Draping (Local Compositor / Fal / Fashn / Gemini)"]
        Step4["Step 4: 100% Face, Hair, Hands & Feet Identity Lock"]
    end

    Client --> Layer5
    Layer5 --> Layer4
    Layer4 --> Layer2_3
    Layer2_3 --> CoreCV
```

---

## 2. Canonical 5-Layer Module Inventory

| Domain Module | Layer 1 (`*_model.py <=150L`) | Layer 2 (`*_repository.py <=220L`) | Layer 3 (`*_adapter.py <=180L`) | Layer 4 (`*_service.py <=250L`) | Layer 5 (`*_router.py <=60L`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`tryon`** (`core/modules/tryon/`) | [`tryon_model.py`](../core/modules/tryon/tryon_model.py) | [`tryon_repository.py`](../core/modules/tryon/tryon_repository.py) | [`tryon_adapter.py`](../core/modules/tryon/tryon_adapter.py) | [`tryon_service.py`](../core/modules/tryon/tryon_service.py) | [`tryon_router.py`](../core/modules/tryon/tryon_router.py) |
| **`accessory`** (`core/modules/accessory/`) | [`accessory_model.py`](../core/modules/accessory/accessory_model.py) | [`accessory_repository.py`](../core/modules/accessory/accessory_repository.py) | [`accessory_adapter.py`](../core/modules/accessory/accessory_adapter.py) | [`accessory_service.py`](../core/modules/accessory/accessory_service.py) | [`accessory_router.py`](../core/modules/accessory/accessory_router.py) |

Detailed feature specifications, sequence diagrams, and TDD user stories for the Complete Ensemble & Accessory Engine are documented in [`docs/specs/complete_ensemble_accessory_vton_hld_lld_llp.md`](./specs/complete_ensemble_accessory_vton_hld_lld_llp.md).
