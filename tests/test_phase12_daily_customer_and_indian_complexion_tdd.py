"""Phase 12 TDD Suite: Daily Retail Customers, Multi-Generation Models (Kids, Young, 50+, 65+) & Indian Complexions."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

import api_server
from core.catalog import (
    ALL_CATALOG_OUTFITS,
    ALL_STUDIO_MODELS,
    DAILY_EXTENDED_CATALOG,
    GENERATION_STUDIO_MODELS,
    get_body_twin_by_id,
    get_outfit_by_id,
)
from core.pipeline_orchestrator import DAILY_MIX_MATCH_SKUS, PRESET_FOLDED_MAP, enforce_garment_category
from core.steps.step2_saree_reconstruction.nextgen_gap_compositor import (
    INDIAN_COMPLEXION_PROFILES,
    RETAIL_SWATCH_PROFILES,
    apply_indian_complexion_and_swatch_preview,
)
from shaadi_guardrail_agent import _resolve_body_twin_rel_path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_given_all_studio_models_when_inspected_then_all_age_generations_and_indian_complexions_exist() -> None:
    """Verify Kids (5-12), Young (22-32), 50+ Active ('50 Wale Jawan') & 65+ Seniors ('Boodhe') exist on disk."""
    # Given: ALL_STUDIO_MODELS registry combining 11 base models + 4 multi-generation 50+/65+ models
    assert len(GENERATION_STUDIO_MODELS) == 4
    assert len(ALL_STUDIO_MODELS) == 15

    # When: inspecting every model's disk asset, complexion metadata, and age generation
    age_groups_found: set[str] = set()
    complexions_found: set[str] = set()
    for model in ALL_STUDIO_MODELS:
        rel_url = str(model["url"]).split("?")[0].lstrip("/")
        disk_path = PROJECT_ROOT / rel_url
        assert disk_path.is_file(), f"Missing studio model image: {disk_path}"
        with Image.open(disk_path) as im:
            assert im.size == (768, 1024), f"Model {model['id']} size {im.size} != (768, 1024)"
            assert im.mode == "RGB"
        assert model["complexion_code"] in INDIAN_COMPLEXION_PROFILES
        assert str(model["complexion_hex"]).startswith("#")
        assert int(model["age_years"]) >= 5
        age_groups_found.add(str(model["age_group"]))
        complexions_found.add(str(model["complexion_code"]))

    # Then: all 4 Indian age brackets and all 4 Indian skin complexions are represented
    assert {
        "Kids (5-12 Yrs)",
        "Young Adults (22-32 Yrs)",
        "50+ Active (48-55 Yrs)",
        "Seniors 65+ (Elders)",
    }.issubset(age_groups_found)
    assert {"kashmiri_ivory", "warm_wheatish", "golden_medium", "rich_dusky"} == complexions_found
    assert "Sunita Ji" in get_body_twin_by_id("s1")["name"]
    assert "Rajesh Ji" in get_body_twin_by_id("s2")["name"]
    assert "Kamla Devi" in get_body_twin_by_id("s3")["name"]
    assert "Harish Ji" in get_body_twin_by_id("s4")["name"]


def test_given_all_28_outfits_when_inspected_then_every_outfit_maps_to_valid_model_and_pricing() -> None:
    """Verify all 28 outfits (including SV-125..SV-128 daily wear) have valid 768x1024 images and matched models."""
    # Given: ALL_CATALOG_OUTFITS (24 core + 4 extended daily wear SKUs)
    assert len(DAILY_EXTENDED_CATALOG) == 4
    assert len(ALL_CATALOG_OUTFITS) == 28
    valid_model_ids = {m["id"] for m in ALL_STUDIO_MODELS}

    # When: checking each outfit's image on disk and recommended_model_id mapping
    daily_skus_found: list[str] = []
    for item in ALL_CATALOG_OUTFITS:
        rel_url = str(item["image_url"]).split("?")[0].lstrip("/")
        disk_path = PROJECT_ROOT / rel_url
        assert disk_path.is_file(), f"Missing catalog outfit image: {disk_path}"
        with Image.open(disk_path) as im:
            assert im.size == (768, 1024), f"Outfit {item['id']} size {im.size} != (768, 1024)"
            assert im.mode == "RGB"
        rec_mid = item.get("recommended_model_id")
        assert rec_mid in valid_model_ids, f"Outfit {item['id']} has invalid recommended_model_id={rec_mid}"
        assert item.get("shopping_segment") in {"daily_wear", "wedding_couture"}
        assert int(item.get("buy_price", 0)) > 0
        assert isinstance(item.get("age_groups_supported"), list) and len(item["age_groups_supported"]) >= 1
        if item.get("shopping_segment") == "daily_wear":
            daily_skus_found.append(item["id"])

    # Then: SV-125..SV-128 are registered as daily_wear and mapped to f1, s1, s2, f1
    assert {"SV-125", "SV-126", "SV-127", "SV-128"}.issubset(set(daily_skus_found))
    assert get_outfit_by_id("SV-126")["recommended_model_id"] == "s1"
    assert get_outfit_by_id("SV-127")["recommended_model_id"] == "s2"
    assert PRESET_FOLDED_MAP["SV-128"] == "folded-salwar"


def test_given_daily_separates_vs_bridal_couture_when_enforcing_category_then_mix_and_match_unlocked() -> None:
    """Verify daily shirts/kurtis/palazzos honor tops/bottoms mix-and-match while bridal sarees/lehengas lock to one-pieces."""
    # Given: daily mix-and-match SKUs vs bridal lehenga/saree SKUs
    assert {"SV-115", "SV-116", "SV-125", "SV-127"}.issubset(DAILY_MIX_MATCH_SKUS)

    # When: requesting 'tops' or 'bottoms' on daily separates vs bridal couture
    cat_kurti_top = enforce_garment_category("SV-125", "model", "tops")
    cat_palazzo_bottom = enforce_garment_category("SV-116", "model", "bottoms")
    cat_shirt_top = enforce_garment_category("SV-127", "model", "tops")
    cat_bridal_lehenga = enforce_garment_category("SV-102", "model", "tops")
    cat_saree_packet = enforce_garment_category("SV-117", "folded-saree", "tops")

    # Then: daily separates preserve tops/bottoms while full bridal ensembles enforce one-pieces
    assert cat_kurti_top == "tops"
    assert cat_palazzo_bottom == "bottoms"
    assert cat_shirt_top == "tops"
    assert cat_bridal_lehenga == "one-pieces"
    assert cat_saree_packet == "one-pieces"


def test_given_50_plus_and_senior_size_hints_when_resolving_body_twin_then_generation_models_selected() -> None:
    """Verify guardrail body-twin resolver routes 50+ Active and 65+ Senior hints to s1..s4 portraits."""
    # Given / When: resolving body twin paths for 50+ mature and 65+ senior men & women
    path_50_woman = _resolve_body_twin_rel_path(gender="Bride", body_type="50 Mature Active Woman")
    path_52_man = _resolve_body_twin_rel_path(gender="Groom", body_type="52 Fit Uncle")
    path_66_dadi = _resolve_body_twin_rel_path(gender="Bride", body_type="66 Senior Dadi")
    path_68_dada = _resolve_body_twin_rel_path(gender="Groom", body_type="68 Senior Boodhe Dada")

    # Then: each resolves to the dedicated multi-generation full-body portrait
    assert path_50_woman == "static/models/model_mature_female_1.jpg"
    assert path_52_man == "static/models/model_mature_male_1.jpg"
    assert path_66_dadi == "static/models/model_senior_female_1.jpg"
    assert path_68_dada == "static/models/model_senior_male_1.jpg"


def test_given_indian_complexions_and_5_swatches_when_previewed_then_luminance_orders_and_zero_deposit() -> None:
    """Verify Indian skin tone calibration, 5-color swatch recoloring, and POST /api/v1/lifecycle/daily-retail-preview."""
    # Given: a studio model image and all 4 Indian skin complexions
    base_img = Image.open(PROJECT_ROOT / "static/models/model_mature_female_1.jpg").convert("RGB")
    H, W = base_img.height, base_img.width

    # When: generating previews across all 4 Indian complexions
    luma_by_code: dict[str, float] = {}
    for code in ("kashmiri_ivory", "warm_wheatish", "golden_medium", "rich_dusky"):
        out_img, c_label, _s_label = apply_indian_complexion_and_swatch_preview(
            base_img,
            complexion_tone=code,
            swatch_color="original",
            garment_zone="one-pieces",
        )
        assert out_img.size == base_img.size
        assert len(c_label) > 3
        y_arr = np.asarray(out_img.convert("YCbCr"), dtype=np.float32)[:, :, 0]
        luma_by_code[code] = float(y_arr[int(H * 0.06) : int(H * 0.18), int(W * 0.36) : int(W * 0.64)].mean())

    # Then: skin luminance monotonically follows Kashmiri Ivory > Warm Wheatish > Golden Medium > Rich Dusky
    assert luma_by_code["kashmiri_ivory"] > luma_by_code["warm_wheatish"]
    assert luma_by_code["warm_wheatish"] > luma_by_code["golden_medium"]
    assert luma_by_code["golden_medium"] > luma_by_code["rich_dusky"]

    # When: calling POST /api/v1/lifecycle/daily-retail-preview for a daily Kurti with swatch & custom stitching
    client = TestClient(api_server.app)
    resp = client.post(
        "/api/v1/lifecycle/daily-retail-preview",
        json={
            "image_url": "/static/catalog/SV-125.jpg",
            "design_id": "SV-125",
            "complexion_tone": "warm_wheatish",
            "swatch_color": "royal_navy",
            "purchase_mode": "buy_stitched",
            "garment_zone": "tops",
        },
    )

    # Then: HTTP 200, deposit is ₹0 for retail purchase, and garment region is recolored
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    assert payload["design_id"] == "SV-125"
    assert payload["deposit_inr"] == 0
    assert payload["final_payable_inr"] == 1848  # ₹1,499 Kurti + ₹349 Masterji Stitch
    assert "Navy" in payload["swatch_applied"]
    assert len(RETAIL_SWATCH_PROFILES) == 5

    out_rel = str(payload["output_url"]).split("?")[0].lstrip("/")
    out_img_disk = Image.open(PROJECT_ROOT / out_rel).convert("RGB")
    orig_img_disk = Image.open(PROJECT_ROOT / "static/catalog/SV-125.jpg").convert("RGB")
    garment_diff = float(
        np.abs(
            np.asarray(out_img_disk, dtype=np.float32)[300:540, 220:540]
            - np.asarray(orig_img_disk, dtype=np.float32)[300:540, 220:540]
        ).mean()
    )
    assert garment_diff > 4.0, f"Expected swatch recoloring on garment region, got diff={garment_diff}"
    wall_diff = float(
        np.abs(
            np.asarray(out_img_disk, dtype=np.float32)[:, :80]
            - np.asarray(orig_img_disk, dtype=np.float32)[:, :80]
        ).mean()
    )
    assert wall_diff < 0.5, f"Expected zero studio wall bleed, got wall_diff={wall_diff}"

    # Also verify /api/v1/bootstrap exposes all 28 designs and 15 models
    boot_resp = client.get("/api/v1/bootstrap")
    assert boot_resp.status_code == 200
    boot_data = boot_resp.json()
    assert boot_data["catalog_count"] == 28
    assert len(boot_data["models"]) == 15
