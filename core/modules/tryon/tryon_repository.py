"""Layer 2 (Repository): Atomic Persistence & Catalog Registry Access for ShaadiVastra Try-On."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from core.catalog.body_twins_registry import BODY_TWIN_MODELS
from core.catalog.outfits_registry import SHAADI_CATALOG
from core.utils.core_utils import FileAtomicUtils


class TryOnRepository:
    """Thread-safe atomic repository for catalog registries and JSON state persistence."""

    def __init__(self, *, outputs_dir: str | Path = "outputs") -> None:
        self._outputs_dir = Path(outputs_dir).resolve()
        self._outputs_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

    @property
    def outputs_dir(self) -> Path:
        return self._outputs_dir

    def get_catalog_items(self) -> list[dict[str, Any]]:
        """Return canonical 24 outfits plus any persisted custom designs."""
        custom_path = self._outputs_dir / "custom_catalog.json"
        custom_items = self.read_json_safe(custom_path, default=[])
        seen_ids = {item["id"] for item in SHAADI_CATALOG}
        merged = list(SHAADI_CATALOG)
        if isinstance(custom_items, list):
            for c_item in custom_items:
                if isinstance(c_item, dict) and c_item.get("id") and c_item["id"] not in seen_ids:
                    merged.append(c_item)
                    seen_ids.add(c_item["id"])
        return merged

    def get_base_catalog_count(self) -> int:
        return len(SHAADI_CATALOG)

    def get_body_twins_count(self) -> int:
        return len(BODY_TWIN_MODELS)

    def get_body_twins(self) -> list[dict[str, Any]]:
        return list(BODY_TWIN_MODELS)

    def is_outputs_writable(self) -> bool:
        probe_path = self._outputs_dir / ".health_probe.tmp"
        try:
            FileAtomicUtils.write_text_atomic(probe_path, "ok")
            probe_path.unlink(missing_ok=True)
            return True
        except OSError:
            return False

    def read_json_safe(self, target_path: str | Path, *, default: Any) -> Any:
        path = Path(target_path)
        with self._lock:
            if not path.exists():
                return default
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return default

    def write_json_safe(self, target_path: str | Path, payload: Any) -> Path:
        serialized = json.dumps(payload, ensure_ascii=False, indent=2)
        with self._lock:
            return FileAtomicUtils.write_text_atomic(target_path, serialized)
