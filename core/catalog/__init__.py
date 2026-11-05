"""Catalog & Body-Twin Model Registries."""
from .outfits_registry import SHAADI_CATALOG, get_outfit_by_id
from .body_twins_registry import BODY_TWIN_MODELS, get_body_twin_by_id

__all__ = ["SHAADI_CATALOG", "get_outfit_by_id", "BODY_TWIN_MODELS", "get_body_twin_by_id"]
