"""Layer 2 (Repository): Rental Calendar 7-Day Collision Guard & Digital Hygiene Passport Generator."""

from __future__ import annotations

from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Any

from core.modules.lifecycle.lifecycle_model import HygienePassportDto
from core.utils.core_utils import AppBaseError, ErrorCode, StringUtils


class LifecycleRepository:
    """Repository for checking 7-day (`±3 day`) rental date collisions and issuing hygiene passports."""

    def __init__(
        self,
        *,
        project_root: str | Path | None = None,
        bookings_file: str | Path | None = None,
    ) -> None:
        self._root = Path(project_root or Path(__file__).resolve().parents[3])
        self._outputs_dir = self._root / "outputs"
        self._models_dir = self._root / "static" / "models"
        self._bookings_file = (
            Path(bookings_file)
            if bookings_file is not None
            else (self._outputs_dir / "bookings.json")
        )

    @property
    def project_root(self) -> Path:
        return self._root

    @property
    def outputs_dir(self) -> Path:
        return self._outputs_dir

    @property
    def models_dir(self) -> Path:
        return self._models_dir

    def load_bookings(self) -> list[dict[str, Any]]:
        if not self._bookings_file.exists():
            return []
        try:
            data = json.loads(self._bookings_file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, ValueError):
            return []

    @staticmethod
    def _parse_iso_date(date_str: str) -> date | None:
        if StringUtils.is_blank(date_str):
            return None
        clean = date_str.strip()[:10]
        try:
            return date.fromisoformat(clean)
        except ValueError:
            return None

    def assert_no_rental_date_collision(
        self,
        *,
        design_id: str,
        size: str,
        event_date: str,
        existing_bookings: list[dict[str, Any]] | None = None,
        buffer_days: int = 3,
    ) -> None:
        """Raise HTTP 409 Conflict if `(design_id, size)` is already booked within `±buffer_days` (`7-day window`)."""
        req_date = self._parse_iso_date(event_date)
        if req_date is None:
            return
        norm_design = design_id.strip().upper()
        norm_size = size.strip().upper()
        ledger = existing_bookings if existing_bookings is not None else self.load_bookings()

        for entry in ledger:
            if str(entry.get("design_id", "")).strip().upper() != norm_design:
                continue
            if str(entry.get("size", "")).strip().upper() != norm_size:
                continue
            booked_date = self._parse_iso_date(str(entry.get("event_date", "")))
            if booked_date is None:
                continue
            gap = abs((req_date - booked_date).days)
            if gap <= buffer_days:
                raise AppBaseError(
                    code=ErrorCode.CONFLICT,
                    message=(
                        f"Rental Date Collision: SKU {norm_design} (Size {norm_size}) is reserved on "
                        f"{booked_date.isoformat()} (±{buffer_days}-day dry-clean & transit lock)."
                    ),
                    http_status=409,
                    context={
                        "design_id": norm_design,
                        "size": norm_size,
                        "requested_date": req_date.isoformat(),
                        "conflicting_date": booked_date.isoformat(),
                        "buffer_days": buffer_days,
                    },
                )

    @staticmethod
    def build_hygiene_passport(*, booking_id: str, design_id: str, event_date: str) -> HygienePassportDto:
        """Generate a deterministic Digital Hygiene & Sanitization Passport for every confirmed booking."""
        seed = f"{booking_id}:{design_id}:{event_date}".encode("utf-8")
        digest = hashlib.sha256(seed).hexdigest().upper()
        return HygienePassportDto(
            certificate_id=f"HYG-{digest[:8]}",
            tamper_seal_code=f"SEAL-UV254-{digest[8:14]}",
        )
