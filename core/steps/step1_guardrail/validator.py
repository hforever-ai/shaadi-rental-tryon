"""
Step 1 — Portrait & Garment Guardrail Validator
===============================================
Validates customer portraits and garment images (<5ms pixel heuristics), auto-transposes
smartphone EXIF rotation, and detects FULL_BODY vs CLOSEUP_SELFIE framing.
"""

from shaadi_guardrail_agent import (
    normalize_exif_orientation,
    validate_customer_photo,
    validate_garment_photo,
    prepare_selfie_for_tryon,
    synthesize_full_body_from_half_model,
    has_human_face_in_upper_zone,
    _image_fingerprint,
)

__all__ = [
    "normalize_exif_orientation",
    "validate_customer_photo",
    "validate_garment_photo",
    "prepare_selfie_for_tryon",
    "synthesize_full_body_from_half_model",
    "has_human_face_in_upper_zone",
    "_image_fingerprint",
]
