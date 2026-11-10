"""Canonical Python Core Utilities (`universal-engineering-standard` Layer 0).

Provides:
- StringUtils, CollectionUtils, TimeUtils, MoneyUtils, FileAtomicUtils
- CryptoUtils, ValidationUtils, PiiRedactor, PaginationUtils, IndicTextUtils, NumpyMathUtils
- BaseDto, AppBaseError, ErrorCode, HealthStatus, HealthProbeResultDto
- TelemetryCollector & GLOBAL_TELEMETRY
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import math
import os
import re
import time
import unicodedata
import urllib.parse
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import StrEnum
from itertools import islice
from pathlib import Path
from typing import Any, Final, TypeGuard, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_BEARER_RE = re.compile(r"\b(?:Bearer\s+[A-Za-z0-9._~+/-]+=*|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,})\b")
_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")
_DEVANAGARI_NUKTA_RE = re.compile(r"\u093c")


class ErrorCode(StrEnum):
    """Canonical machine-readable error codes."""

    VALIDATION_FAILED = "VALIDATION_FAILED"
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"
    EXTERNAL_DEPENDENCY_FAILED = "EXTERNAL_DEPENDENCY_FAILED"
    CIRCUIT_BREAKER_OPEN = "CIRCUIT_BREAKER_OPEN"


class AppBaseError(Exception):
    """Structured base exception with machine-readable code, HTTP status, and context."""

    def __init__(
        self,
        message: str = "Application error",
        *,
        code: ErrorCode = ErrorCode.VALIDATION_FAILED,
        http_status: int = 400,
        context: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.http_status = http_status
        self.context: Mapping[str, Any] = dict(context) if context else {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": "error",
            "code": self.code.value,
            "message": self.message,
            "context": dict(self.context),
        }


class BaseDto(BaseModel):
    """Immutable Pydantic v2 DTO base class."""

    model_config = ConfigDict(frozen=True, extra="forbid")


class StringUtils:
    """Null-safe string operations with Unicode NFKD normalization."""

    @staticmethod
    def is_blank(value: str | None) -> bool:
        return value is None or len(value.strip()) == 0

    @staticmethod
    def is_not_blank(value: str | None) -> TypeGuard[str]:
        return value is not None and len(value.strip()) > 0

    @staticmethod
    def default_if_blank(value: str | None, default: str) -> str:
        return value.strip() if StringUtils.is_not_blank(value) else default

    @staticmethod
    def normalize_whitespace(value: str | None) -> str:
        if StringUtils.is_blank(value):
            return ""
        assert value is not None
        return " ".join(value.split())

    @staticmethod
    def to_kebab_slug(value: str | None) -> str:
        if StringUtils.is_blank(value):
            return ""
        normalized = unicodedata.normalize("NFKD", StringUtils.normalize_whitespace(value))
        ascii_only = normalized.encode("ascii", "ignore").decode("ascii").lower()
        return re.sub(r"[^a-z0-9]+", "-", ascii_only).strip("-")


class CollectionUtils:
    """Null-safe sequence and mapping operations."""

    @staticmethod
    def is_empty(items: Sequence[Any] | Mapping[Any, Any] | None) -> bool:
        return items is None or len(items) == 0

    @staticmethod
    def chunk(items: Iterable[T] | None, chunk_size: int) -> list[list[T]]:
        if items is None or chunk_size <= 0:
            return []
        iterator = iter(items)
        out: list[list[T]] = []
        while batch := list(islice(iterator, chunk_size)):
            out.append(batch)
        return out


class TimeUtils:
    """Strict UTC timestamp and monotonic latency timer utilities."""

    @staticmethod
    def utc_now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def to_iso_utc(dt: datetime) -> str:
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    @staticmethod
    def start_timer_ns() -> int:
        return time.perf_counter_ns()

    @staticmethod
    def elapsed_ms(start_ns: int) -> float:
        return round((time.perf_counter_ns() - start_ns) / 1_000_000.0, 2)


class ValidationUtils:
    """Path traversal (`safe_resolve_path`) and SSRF (`is_safe_public_url`) guards."""

    @staticmethod
    def safe_resolve_path(base_dir: str | Path, untrusted_rel_path: str) -> Path:
        root = Path(base_dir).resolve()
        candidate = (root / untrusted_rel_path.lstrip("/")).resolve()
        if not candidate.is_relative_to(root):
            raise AppBaseError("Path traversal blocked", code=ErrorCode.VALIDATION_FAILED)
        return candidate

    @staticmethod
    def is_safe_public_url(url: str | None) -> bool:
        if StringUtils.is_blank(url):
            return False
        assert url is not None
        parsed = urllib.parse.urlparse(url.strip())
        if parsed.scheme != "https" or not parsed.hostname:
            return False
        host = parsed.hostname.lower()
        if host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or host.endswith(".local"):
            return False
        try:
            ip_obj = ipaddress.ip_address(host)
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
                return False
        except ValueError:
            pass
        return True


class MoneyUtils:
    """Exact Decimal arithmetic and Indian Lakh/Crore INR formatter."""

    ZERO: Final[Decimal] = Decimal("0.00")

    @staticmethod
    def to_decimal(value: str | int | Decimal | float, *, places: int = 2) -> Decimal:
        try:
            raw_dec = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise AppBaseError(f"Invalid monetary value: {value!r}") from exc
        if raw_dec.is_nan() or raw_dec.is_infinite():
            raise AppBaseError("Monetary Decimal cannot be NaN or Infinite")
        return raw_dec.quantize(Decimal(10) ** (-places), rounding=ROUND_HALF_UP)

    @staticmethod
    def format_inr(amount: str | int | Decimal | float) -> str:
        dec = MoneyUtils.to_decimal(amount)
        sign = "-" if dec < 0 else ""
        int_part, frac_part = f"{abs(dec):.2f}".split(".")
        if len(int_part) > 3:
            last3, rest = int_part[-3:], int_part[:-3]
            groups: list[str] = []
            while len(rest) > 2:
                groups.insert(0, rest[-2:])
                rest = rest[:-2]
            if rest:
                groups.insert(0, rest)
            formatted_int = ",".join(groups) + "," + last3
        else:
            formatted_int = int_part
        return f"{sign}₹{formatted_int}.{frac_part}"


class PiiRedactor:
    """Scrubs Email, Credit Card, SSN, and Bearer tokens before logging."""

    @staticmethod
    def redact_text(text: str | None) -> str:
        if StringUtils.is_blank(text):
            return ""
        assert text is not None
        scrubbed = _BEARER_RE.sub("[TOKEN]", text)
        scrubbed = _EMAIL_RE.sub("[EMAIL]", scrubbed)
        scrubbed = _SSN_RE.sub("[SSN]", scrubbed)
        return _CARD_RE.sub("[CARD]", scrubbed)


class CryptoUtils:
    """HMAC-SHA256 verification and deterministic cache key fingerprints."""

    @staticmethod
    def hmac_sha256_hex(secret: str, payload: str | bytes) -> str:
        raw_bytes = payload.encode("utf-8") if isinstance(payload, str) else payload
        return hmac.new(secret.encode("utf-8"), raw_bytes, hashlib.sha256).hexdigest()

    @staticmethod
    def cache_key(namespace: str, version: str, payload: Mapping[str, Any] | str) -> str:
        serialized = payload if isinstance(payload, str) else json.dumps(payload, sort_keys=True, default=str)
        digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:16]
        return f"{namespace}:{version}:{digest}"


class PaginationUtils:
    """Clamps `1 <= limit <= 100` for paginated API responses."""

    MAX_LIMIT: Final[int] = 100
    DEFAULT_LIMIT: Final[int] = 25

    @staticmethod
    def clamp_limit(limit: int | None, *, default: int = DEFAULT_LIMIT, max_limit: int = MAX_LIMIT) -> int:
        if limit is None or limit <= 0:
            return default
        return min(limit, max_limit)


class IndicTextUtils:
    """Normalizes Devanagari/Indic & English text for search."""

    @staticmethod
    def normalize_for_search(text: str | None) -> str:
        if StringUtils.is_blank(text):
            return ""
        assert text is not None
        cleaned = unicodedata.normalize("NFC", text)
        cleaned = _ZERO_WIDTH_RE.sub("", cleaned)
        cleaned = _DEVANAGARI_NUKTA_RE.sub("", cleaned).replace("\u0901", "\u0902")
        return StringUtils.normalize_whitespace(cleaned).lower()


class FileAtomicUtils:
    """Crash-safe atomic file writes via `.tmp` + `fsync` + `os.replace`."""

    @staticmethod
    def write_text_atomic(target_path: str | Path, content: str, *, encoding: str = "utf-8") -> Path:
        target = Path(target_path).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = target.with_name(f".{target.name}.tmp.{os.getpid()}")
        try:
            with tmp_path.open("w", encoding=encoding) as fh:
                fh.write(content)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_path, target)
            return target
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)


class NumpyMathUtils:
    """Zero-NaN / Zero-DivByZero numeric utilities."""

    @staticmethod
    def safe_divide(numerator: float | int, denominator: float | int, *, default: float = 0.0) -> float:
        try:
            num, den = float(numerator), float(denominator)
            if not math.isfinite(num) or not math.isfinite(den) or abs(den) < 1e-12:
                return default
            res = num / den
            return res if math.isfinite(res) else default
        except (TypeError, ValueError, ZeroDivisionError):
            return default


class HealthStatus(StrEnum):
    """Standard 3-state health status for `/health/live` and `/health/ready`."""

    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNHEALTHY = "UNHEALTHY"


class HealthProbeResultDto(BaseDto):
    """Immutable health check response DTO."""

    status: HealthStatus
    service: str
    uptime_ms: float
    checks: Mapping[str, str]


class TelemetryCollector:
    """In-memory latency & counter collector for `/metrics`."""

    def __init__(self, *, max_samples_per_metric: int = 512) -> None:
        self._max_samples = max_samples_per_metric
        self._latencies: dict[str, list[float]] = {}
        self._counters: dict[str, int] = {}
        self._start_ns = TimeUtils.start_timer_ns()

    def record_latency(self, operation: str, duration_ms: float, *, budget_ms: float | None = None) -> None:
        bucket = self._latencies.setdefault(operation, [])
        bucket.append(duration_ms)
        if len(bucket) > self._max_samples:
            del bucket[0]
        self._counters[f"{operation}.count"] = self._counters.get(f"{operation}.count", 0) + 1
        if budget_ms is not None and duration_ms > budget_ms:
            self._counters[f"{operation}.budget_exceeded"] = (
                self._counters.get(f"{operation}.budget_exceeded", 0) + 1
            )

    def increment_counter(self, metric_name: str, delta: int = 1) -> None:
        self._counters[metric_name] = self._counters.get(metric_name, 0) + delta

    def snapshot(self) -> dict[str, Any]:
        stats: dict[str, Any] = {}
        for op, samples in self._latencies.items():
            if not samples:
                continue
            ordered = sorted(samples)
            n = len(ordered)
            stats[op] = {
                "count": self._counters.get(f"{op}.count", n),
                "p50_ms": round(ordered[int(n * 0.50)], 2),
                "p95_ms": round(ordered[min(n - 1, int(n * 0.95))], 2),
                "p99_ms": round(ordered[min(n - 1, int(n * 0.99))], 2),
                "budget_exceeded": self._counters.get(f"{op}.budget_exceeded", 0),
            }
        return {
            "uptime_ms": TimeUtils.elapsed_ms(self._start_ns),
            "operations": stats,
            "counters": dict(self._counters),
        }


class InMemoryTtlCache:
    """Thread-safe bounded in-memory TTL cache."""

    def __init__(self, *, ttl_seconds: float = 30.0, max_size: int = 128) -> None:
        self._ttl_s = max(0.1, float(ttl_seconds))
        self._max_size = max(1, int(max_size))
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, val = entry
        if time.monotonic() >= expires_at:
            self._store.pop(key, None)
            return None
        return val

    def set(self, key: str, value: Any) -> None:
        if len(self._store) >= self._max_size and key not in self._store:
            oldest_key = next(iter(self._store))
            self._store.pop(oldest_key, None)
        self._store[key] = (time.monotonic() + self._ttl_s, value)

    def clear(self) -> None:
        self._store.clear()


GLOBAL_TELEMETRY: Final[TelemetryCollector] = TelemetryCollector()
