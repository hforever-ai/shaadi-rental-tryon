"""
ShaadiVastra — Diverse "Body Twin" Studio Model Registry
========================================================
Mirrors enterprise VTON standards (Myntra, Veesual, Lalaland.ai):
  - Women Body Twins: Slim/Petite (S), Regular/Medium (M), Curvy/Plus-Size (XL)
  - Men Body Twins: Lean/Slim (38), Regular/Classic (40), Broad/Plus-Size (44)
"""

from typing import Dict, Any, List, Optional

BODY_TWIN_MODELS: List[Dict[str, Any]] = [
    {
        "id": "f1",
        "name": "Ananya",
        "gender": "Bride",
        "body_type": "Regular",
        "size": "M",
        "height": "5'5\"",
        "meta": "Regular • Size M (5'5\")",
        "url": "/static/models/model_female_1.jpg",
    },
    {
        "id": "f2",
        "name": "Kavya",
        "gender": "Bride",
        "body_type": "Slim",
        "size": "S",
        "height": "5'7\"",
        "meta": "Slim • Size S (5'7\")",
        "url": "/static/models/model_female_2.jpg",
    },
    {
        "id": "f3",
        "name": "Meera",
        "gender": "Bride",
        "body_type": "Curvy Plus",
        "size": "XL",
        "height": "5'5\"",
        "meta": "Curvy Plus • Size XL (5'5\")",
        "url": "/static/models/model_female_3.jpg",
    },
    {
        "id": "m1",
        "name": "Aarav",
        "gender": "Groom",
        "body_type": "Lean",
        "size": "38",
        "height": "5'9\"",
        "meta": "Lean • Size 38 (5'9\")",
        "url": "/static/models/model_male_1.jpg",
    },
    {
        "id": "m2",
        "name": "Rohan",
        "gender": "Groom",
        "body_type": "Regular",
        "size": "40",
        "height": "5'10\"",
        "meta": "Regular • Size 40 (5'10\")",
        "url": "/static/models/model_male_2.jpg",
    },
    {
        "id": "m3",
        "name": "Vikram",
        "gender": "Groom",
        "body_type": "Broad Plus",
        "size": "44",
        "height": "6'0\"",
        "meta": "Broad Plus • Size 44 (6'0\")",
        "url": "/static/models/model_male_3.jpg",
    },
]


def get_body_twin_by_id(model_id: str) -> Optional[Dict[str, Any]]:
    for m in BODY_TWIN_MODELS:
        if m["id"] == model_id or m["url"] == model_id:
            return m
    return None
