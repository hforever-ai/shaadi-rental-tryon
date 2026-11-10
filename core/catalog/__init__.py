"""Catalog & Body-Twin Model Registries (All Ages: Kids • Young • 50+ Active • 65+ Seniors)."""
from .outfits_registry import SHAADI_CATALOG, DAILY_EXTENDED_CATALOG, ALL_CATALOG_OUTFITS, get_outfit_by_id
from .body_twins_registry import (
    BODY_TWIN_MODELS,
    GENERATION_STUDIO_MODELS,
    ALL_STUDIO_MODELS,
    get_body_twin_by_id,
)

__all__ = [
    "SHAADI_CATALOG",
    "DAILY_EXTENDED_CATALOG",
    "ALL_CATALOG_OUTFITS",
    "get_outfit_by_id",
    "BODY_TWIN_MODELS",
    "GENERATION_STUDIO_MODELS",
    "ALL_STUDIO_MODELS",
    "get_body_twin_by_id",
]
