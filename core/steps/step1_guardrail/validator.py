"""
Step 1 — Portrait & Garment Guardrail Validator
===============================================
Validates customer portraits and garment images (<5ms pixel heuristics) and detects
FULL_BODY vs CLOSEUP_SELFIE framing so VTON fit scope stays accurate.
"""

from shaadi_guardrail_agent import (
    validate_customer_photo,
    validate_garment_photo,
    prepare_selfie_for_tryon,
    _image_fingerprint,
)

__all__ = [
    "validate_customer_photo",
    "validate_garment_photo",
    "prepare_selfie_for_tryon",
    "_image_fingerprint",
]
