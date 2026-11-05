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
        "meta": "Full-Body Saree Base • Size M (5'6\")",
        "url": "/static/models/model_female_4.jpg",
    },
    {
        "id": "f1",
        "name": "Ananya",
        "gender": "Bride",
        "model_area": "Women",
        "body_type": "Regular Ethnic Base",
        "garment_focus": "Best for Salwar, Anarkali & Saree",
        "size": "M",
        "height": "5'5\"",
        "meta": "Full-Body Regular • Size M (5'5\")",
        "url": "/static/models/model_female_1.jpg",
    },
    {
        "id": "f2",
        "name": "Kavya",
        "gender": "Bride",
        "model_area": "Women",
        "body_type": "Tall Slim Base",
        "garment_focus": "Best for Gowns, Lehengas & Sarees",
        "size": "S",
        "height": "5'7\"",
        "meta": "Full-Body Slim • Size S (5'7\")",
        "url": "/static/models/model_female_2.jpg",
    },
    {
        "id": "f3",
        "name": "Meera",
        "gender": "Bride",
        "model_area": "Women",
        "body_type": "Curvy Plus Base",
        "garment_focus": "Best for Plus-Size Saree & Salwar",
        "size": "XL",
        "height": "5'5\"",
        "meta": "Full-Body Curvy Plus • Size XL (5'5\")",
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
        "meta": "Full-Body Ethnic • Size 40 (5'10\")",
        "url": "/static/models/model_male_2.jpg",
    },
    {
        "id": "m1",
        "name": "Aarav",
        "gender": "Groom",
        "model_area": "Men",
        "body_type": "Lean Formal Base",
        "garment_focus": "Best for Shirt-Pant, Suit & Bandhgala",
        "size": "38",
        "height": "5'9\"",
        "meta": "Full-Body Lean • Size 38 (5'9\")",
        "url": "/static/models/model_male_1.jpg",
    },
    {
        "id": "m3",
        "name": "Vikram",
        "gender": "Groom",
        "model_area": "Men",
        "body_type": "Broad Plus Base",
        "garment_focus": "Best for Plus-Size Sherwani & Suits",
        "size": "44",
        "height": "6'0\"",
        "meta": "Full-Body Broad • Size 44 (6'0\")",
        "url": "/static/models/model_male_3.jpg",
    },
    {
        "id": "m4",
        "name": "Kabir",
        "gender": "Groom",
        "model_area": "Men",
        "body_type": "Classic Tailored Base",
        "garment_focus": "Best for Tuxedo, Shirt & Kurta",
        "size": "40",
        "height": "5'11\"",
        "meta": "Full-Body Classic • Size 40 (5'11\")",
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
        "meta": "Full-Body Girl • 8 Yrs (4'2\")",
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
        "meta": "Full-Body Girl • 11 Yrs (4'8\")",
        "url": "/static/models/model_kid_girl_2.jpg",
    },
    {
        "id": "k2",
        "name": "Aarav Jr. (Kid Boy)",
        "gender": "Groom",
        "model_area": "Kids",
        "body_type": "Kids Boy Kurta Base",
        "garment_focus": "Best for Kids Kurta & Sherwani",
        "size": "8 Yrs",
        "height": "4'3\"",
        "meta": "Full-Body Boy • 8 Yrs (4'3\")",
        "url": "/static/models/model_kid_boy_1.jpg",
    },
]


import hashlib
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
for _m in BODY_TWIN_MODELS:
    _rel = _m.get("url", "").split("?")[0].lstrip("/")
    _fp = _PROJECT_ROOT / _rel
    if _fp.exists():
        _h = hashlib.md5(_fp.read_bytes()).hexdigest()[:8]
        _m["url"] = f"/{_rel}?v={_h}"


def get_body_twin_by_id(model_id: str) -> Optional[Dict[str, Any]]:
    clean_query = (model_id or "").split("?")[0]
    for m in BODY_TWIN_MODELS:
        if m["id"] == model_id or m["url"] == model_id or m["url"].split("?")[0] == clean_query:
            return m
    return None
