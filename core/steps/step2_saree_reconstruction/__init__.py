"""
Step 2: 3-Zone Unstitched Textile Splitter & Multi-Category 3D Drape Warper
===========================================================================
Supports:
  - `folded-saree`: 7-Pleat Nivi Saree + Diagonal Pallu + Contrast Blouse (`SV-110`)
  - `folded-salwar`: Salwar Kameez / Anarkali + Gala/Daman + Dupatta (`SV-107`)
  - `folded-lehenga`: Bridal Lehenga + Ghera Border + Choli (`SV-102`)
  - `folded-kurta`: Men's Kurta / Sherwani + Mandarin Placket + Churidar (`SV-105`)
  - `folded-shirting`: Men's Formal Shirt + Trouser Suiting Combo (`SV-115`)
"""
from .zone_splitter import extract_folded_saree_components
from .nivi_drape_warper import unfold_saree_to_draped_reference
from .multi_garment_warper import (
    unfold_salwar_material_to_reference,
    unfold_lehenga_packet_to_reference,
    unfold_mens_kurta_packet_to_reference,
    unfold_mens_shirting_suiting_to_reference,
    unfold_any_folded_garment,
)
from .multi_photo_reference_engine import (
    classify_fabric_physics_from_pixels,
    compose_multi_photo_reference_sheet,
)

__all__ = [
    "extract_folded_saree_components",
    "unfold_saree_to_draped_reference",
    "unfold_salwar_material_to_reference",
    "unfold_lehenga_packet_to_reference",
    "unfold_mens_kurta_packet_to_reference",
    "unfold_mens_shirting_suiting_to_reference",
    "unfold_any_folded_garment",
    "classify_fabric_physics_from_pixels",
    "compose_multi_photo_reference_sheet",
]
