"""
ShaadiVastra — 100% Full-Body Head-to-Toe Studio Model Registry (Women • Men • Kids)
====================================================================================
Organized into 3 Separate Full-Body Model Areas (Zero Half-Body / Zero Jewellery Clutter):
  1. Women's Full-Body Models (4 Distinct Types):
     - `f4` Priya: Full-Body Saree & Lehenga Drape Base (Size M • 5'6") — Plain blouse & ankle-length drape skirt
     - `f1` Ananya: Full-Body Salwar & Kurta Base (Size M • 5'5") — Plain cream kurta & straight trousers
     - `f2` Kavya: Full-Body Tall Slim Gown/Lehenga Base (Size S • 5'7") — Fitted sleeveless top & tailored trousers
     - `f3` Meera: Full-Body Curvy Plus-Size Base (Size XL • 5'5") — Plain ivory kurta & straight trousers
  2. Men's Full-Body Models (4 Distinct Types):
     - `m2` Rohan: Full-Body Sherwani & Kurta Base (Size 40 • 5'10") — Plain cream kurta & dhoti/pajama
     - `m1` Aarav: Full-Body Formal Shirt & Bandhgala Base (Size 38 • 5'9") — Crisp white shirt & navy trousers
     - `m3` Vikram: Full-Body Broad Plus-Size Base (Size 44 • 6'0") — Sand-beige mandarin shirt & dark trousers
     - `m4` Kabir: Full-Body Clean-Shaven Suit/Casual Base (Size 40 • 5'11") — Fitted ivory crew tee & beige chinos
  3. Kids' Full-Body Models (3 Distinct Types):
     - `k1` Diya: Full-Body Kid Girl Kurta Base (8 Yrs • 4'2") — Plain cream kurta-salwar
     - `k3` Myra: Full-Body Girl Saree & Lehenga Skirt Base (11 Yrs • 4'8") — Plain cream top & flared ankle skirt
     - `k2` Aarav Jr.: Full-Body Kid Boy Kurta Base (8 Yrs • 4'3") — Plain cream kurta-pajama
"""

from typing import Dict, Any, List, Optional

BODY_TWIN_MODELS: List[Dict[str, Any]] = [
    # =========================================================================
    # AREA 1: WOMEN'S FULL-BODY STUDIO MODELS (4 Distinct Head-to-Toe Models)
    # =========================================================================
    {
        "id": "f4",
        "name": "Priya",
        "gender": "Bride",
        "model_area": "Women",
        "body_type": "Saree & Lehenga Base",
        "garment_focus": "Best for Sarees & Lehengas",
        "size": "M",
        "height": "5'6\"",
        "complexion_code": "golden_medium",
        "complexion_label": "Warm Golden",
        "complexion_hex": "#CF966C",
        "meta": "Warm Golden • Size M (5'6\")",
        "url": "/static/models/model_female_4.jpg",
    },
    {
        "id": "f1",
        "name": "Ananya",
        "gender": "Bride",
        "model_area": "Women",
        "body_type": "Regular Ethnic Base",
        "garment_focus": "Best for Daily Kurti, Salwar & Saree",
        "size": "M",
        "height": "5'5\"",
        "complexion_code": "warm_wheatish",
        "complexion_label": "Warm Wheatish",
        "complexion_hex": "#D69F78",
        "meta": "Warm Wheatish • Size M (5'5\")",
        "url": "/static/models/model_female_1.jpg",
    },
    {
        "id": "f2",
        "name": "Kavya",
        "gender": "Bride",
        "model_area": "Women",
        "body_type": "Tall Slim Base",
        "garment_focus": "Best for Gowns, Tops & Lehengas",
        "size": "S",
        "height": "5'7\"",
        "complexion_code": "kashmiri_ivory",
        "complexion_label": "Fair Ivory",
        "complexion_hex": "#E6B896",
        "meta": "Fair Ivory • Size S (5'7\")",
        "url": "/static/models/model_female_2.jpg",
    },
    {
        "id": "f3",
        "name": "Meera",
        "gender": "Bride",
        "model_area": "Women",
        "body_type": "Curvy Plus Base",
        "garment_focus": "Best for Plus-Size Saree, Kurti & Salwar",
        "size": "XL",
        "height": "5'5\"",
        "complexion_code": "golden_medium",
        "complexion_label": "Golden Medium",
        "complexion_hex": "#C4885E",
        "meta": "Golden Medium • Curvy XL (5'5\")",
        "url": "/static/models/model_female_3.jpg",
    },
    # =========================================================================
    # AREA 2: MEN'S FULL-BODY STUDIO MODELS (4 Distinct Head-to-Toe Models)
    # =========================================================================
    {
        "id": "m2",
        "name": "Rohan",
        "gender": "Groom",
        "model_area": "Men",
        "body_type": "Ethnic Kurta Base",
        "garment_focus": "Best for Sherwani & Kurta Sets",
        "size": "40",
        "height": "5'10\"",
        "complexion_code": "golden_medium",
        "complexion_label": "Golden Olive",
        "complexion_hex": "#C2885E",
        "meta": "Golden Olive • Size 40 (5'10\")",
        "url": "/static/models/model_male_2.jpg",
    },
    {
        "id": "m1",
        "name": "Aarav",
        "gender": "Groom",
        "model_area": "Men",
        "body_type": "Lean Formal Base",
        "garment_focus": "Best for Daily Shirt-Pant, Suit & Bandhgala",
        "size": "38",
        "height": "5'9\"",
        "complexion_code": "warm_wheatish",
        "complexion_label": "Warm Wheatish",
        "complexion_hex": "#CE966E",
        "meta": "Warm Wheatish • Size 38 (5'9\")",
        "url": "/static/models/model_male_1.jpg",
    },
    {
        "id": "m3",
        "name": "Vikram",
        "gender": "Groom",
        "model_area": "Men",
        "body_type": "Broad Plus Base",
        "garment_focus": "Best for Broad Plus-Size Shirts, Suits & Sherwani",
        "size": "44",
        "height": "6'0\"",
        "complexion_code": "rich_dusky",
        "complexion_label": "Rich Dusky Bronze",
        "complexion_hex": "#A66C46",
        "meta": "Rich Dusky • Broad 44 (6'0\")",
        "url": "/static/models/model_male_3.jpg",
    },
    {
        "id": "m4",
        "name": "Kabir",
        "gender": "Groom",
        "model_area": "Men",
        "body_type": "Classic Tailored Base",
        "garment_focus": "Best for Casual Linen Shirt, Chinos & Tuxedo",
        "size": "40",
        "height": "5'11\"",
        "complexion_code": "golden_medium",
        "complexion_label": "Medium Golden Tan",
        "complexion_hex": "#C68C62",
        "meta": "Golden Tan • Size 40 (5'11\")",
        "url": "/static/models/model_male_4.jpg",
    },
    # =========================================================================
    # AREA 3: KIDS' FULL-BODY STUDIO MODELS (3 Distinct Head-to-Toe Models)
    # =========================================================================
    {
        "id": "k1",
        "name": "Diya (Kid Girl)",
        "gender": "Bride",
        "model_area": "Kids",
        "body_type": "Kids Girl Kurta Base",
        "garment_focus": "Best for Kids Pattu & Salwar",
        "size": "8 Yrs",
        "height": "4'2\"",
        "complexion_code": "warm_wheatish",
        "complexion_label": "Warm Golden",
        "complexion_hex": "#D49C74",
        "meta": "Warm Golden • 8 Yrs (4'2\")",
        "url": "/static/models/model_kid_girl_1.jpg",
    },
    {
        "id": "k3",
        "name": "Myra (Pre-Teen Girl)",
        "gender": "Bride",
        "model_area": "Kids",
        "body_type": "Kids Skirt & Lehenga Base",
        "garment_focus": "Best for Kids Lehenga & Saree",
        "size": "11 Yrs",
        "height": "4'8\"",
        "complexion_code": "warm_wheatish",
        "complexion_label": "Warm Wheatish",
        "complexion_hex": "#D8A27A",
        "meta": "Warm Wheatish • 11 Yrs (4'8\")",
        "url": "/static/models/model_kid_girl_2.jpg",
    },
    {
        "id": "k2",
        "name": "Aarav Jr. (Kid Boy)",
        "gender": "Groom",
        "model_area": "Kids",
        "age_group": "Kids (5-12 Yrs)",
        "age_years": 8,
        "body_type": "Kids Boy Kurta Base",
        "garment_focus": "Best for Kids Kurta & Sherwani",
        "size": "8 Yrs",
        "height": "4'3\"",
        "complexion_code": "warm_wheatish",
        "complexion_label": "Warm Golden",
        "complexion_hex": "#D29A72",
        "meta": "Warm Golden • 8 Yrs (4'3\")",
        "url": "/static/models/model_kid_boy_1.jpg",
    },
]

# =========================================================================
# AREA 4: 50+ ACTIVE ("50 WALE JAWAN") & 65+ SENIOR ELDERS ("BOODHE DADA/DADI")
# =========================================================================
GENERATION_STUDIO_MODELS: List[Dict[str, Any]] = [
    {
        "id": "s1",
        "name": "Sunita Ji (50+ Active)",
        "gender": "Bride",
        "model_area": "50+ & Seniors",
        "age_group": "50+ Active (48-55 Yrs)",
        "age_years": 50,
        "body_type": "50+ Graceful Ethnic Base",
        "garment_focus": "Best for Daily Cotton/Silk Sarees, Kurtis & Salwar",
        "size": "L",
        "height": "5'4\"",
        "complexion_code": "warm_wheatish",
        "complexion_label": "Warm Wheatish",
        "complexion_hex": "#D69F78",
        "meta": "50 Yrs Active • Warm Wheatish • Size L",
        "url": "/static/models/model_mature_female_1.jpg",
    },
    {
        "id": "s2",
        "name": "Rajesh Ji (50+ Fit)",
        "gender": "Groom",
        "model_area": "50+ & Seniors",
        "age_group": "50+ Active (48-55 Yrs)",
        "age_years": 52,
        "body_type": "50+ Fit Executive Base",
        "garment_focus": "Best for Linen Shirts, Chinos, Suits, Bandhgala & Kurta",
        "size": "42",
        "height": "5'10\"",
        "complexion_code": "golden_medium",
        "complexion_label": "Golden Medium",
        "complexion_hex": "#C4885E",
        "meta": "52 Yrs Fit • Golden Medium • Size 42",
        "url": "/static/models/model_mature_male_1.jpg",
    },
    {
        "id": "s3",
        "name": "Kamla Devi (66+ Dadi)",
        "gender": "Bride",
        "model_area": "50+ & Seniors",
        "age_group": "Seniors 65+ (Elders)",
        "age_years": 66,
        "body_type": "Senior Saree & Shawl Base",
        "garment_focus": "Best for Traditional Sarees, Kasavu, Paithani & Suits",
        "size": "L",
        "height": "5'3\"",
        "complexion_code": "kashmiri_ivory",
        "complexion_label": "Warm Ivory-Wheatish",
        "complexion_hex": "#DEB08E",
        "meta": "66 Yrs Senior • Warm Ivory • Size L",
        "url": "/static/models/model_senior_female_1.jpg",
    },
    {
        "id": "s4",
        "name": "Harish Ji (68+ Dada)",
        "gender": "Groom",
        "model_area": "50+ & Seniors",
        "age_group": "Seniors 65+ (Elders)",
        "age_years": 68,
        "body_type": "Senior Kurta & Dhoti Base",
        "garment_focus": "Best for Kurta-Pajama, Dhoti, Bandhgala & Sherwani",
        "size": "42",
        "height": "5'8\"",
        "complexion_code": "warm_wheatish",
        "complexion_label": "Warm Wheatish",
        "complexion_hex": "#D29A72",
        "meta": "68 Yrs Senior • Warm Wheatish • Size 42",
        "url": "/static/models/model_senior_male_1.jpg",
    },
]

ALL_STUDIO_MODELS: List[Dict[str, Any]] = BODY_TWIN_MODELS + GENERATION_STUDIO_MODELS


import hashlib
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
for _m in ALL_STUDIO_MODELS:
    if _m["model_area"] == "Kids":
        _m.setdefault("age_group", "Kids (5-12 Yrs)")
        _m.setdefault("age_years", 11 if _m["id"] == "k3" else 8)
    elif _m["model_area"] in ("Women", "Men"):
        _m.setdefault("age_group", "Young Adults (22-32 Yrs)")
        _m.setdefault("age_years", 26)
    _rel = _m.get("url", "").split("?")[0].lstrip("/")
    _fp = _PROJECT_ROOT / _rel
    if _fp.exists():
        _h = hashlib.md5(_fp.read_bytes()).hexdigest()[:8]
        _m["url"] = f"/{_rel}?v={_h}"
    _thumb_rel = f"static/thumbs/models/{_fp.stem}.webp"
    _thumb_fp = _PROJECT_ROOT / _thumb_rel
    if _thumb_fp.exists():
        _th = hashlib.md5(_thumb_fp.read_bytes()).hexdigest()[:8]
        _m["thumb_url"] = f"/{_thumb_rel}?v={_th}"
    else:
        _m["thumb_url"] = _m["url"]


def get_body_twin_by_id(model_id: str) -> Optional[Dict[str, Any]]:
    clean_query = (model_id or "").split("?")[0]
    for m in ALL_STUDIO_MODELS:
        if m["id"] == model_id or m["url"] == model_id or m["url"].split("?")[0] == clean_query:
            return m
    return None
