"""Step 4: Post-VTON 100% Face, Hair & Head Identity Pixel-Lock Compositor."""
from .face_compositor import preserve_person_identity, detect_dynamic_head_bounds

__all__ = ["preserve_person_identity", "detect_dynamic_head_bounds"]
