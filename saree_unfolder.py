"""
ShaadiVastra — Backward-Compatible Facade for `core.steps.step2_saree_reconstruction` & `core.steps.step4_identity_lock`
========================================================================================================================
All implementation lives cleanly in the modular `core/` package:
  - `core.steps.step2_saree_reconstruction.zone_splitter`: `extract_folded_saree_components`
  - `core.steps.step2_saree_reconstruction.nivi_drape_warper`: `unfold_saree_to_draped_reference`
  - `core.steps.step4_identity_lock.face_compositor`: `preserve_person_identity`
"""

from core.steps.step2_saree_reconstruction import (
    extract_folded_saree_components,
    unfold_saree_to_draped_reference,
)
from core.steps.step4_identity_lock import preserve_person_identity

__all__ = [
    "extract_folded_saree_components",
    "unfold_saree_to_draped_reference",
    "preserve_person_identity",
]
