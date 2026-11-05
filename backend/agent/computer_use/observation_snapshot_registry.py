"""Short-lived, request-scoped registry for trusted UI observations.

Snapshots are created only from validated local Accessibility observations. The
registry stores a minimal immutable copy in memory; it deliberately excludes
observation text and never persists snapshots to disk.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
import secrets
import threading
import time
from datetime import datetime
from typing import Any, Callable


@dataclass(frozen=True)
class SnapshotElement:
    element_id: str
    role: str
    label: str
    value: str
    enabled: bool | None
    focused: bool | None
    editable: bool | None
    bounds: dict[str, float] | None


@dataclass(frozen=True)
class ObservationSnapshot:
    observation_ref: str
    request_id: str
    application_id: str
    window_id: str
    observed_at: str
    elements: tuple[SnapshotElement, ...]


@dataclass(frozen=True)
class _StoredSnapshot:
    request_id: str
    application_id: str
    window_id: str
    observed_at: str
    elements_json: str
    expires_at: float
    created_at: float


class ObservationSnapshotRegistry:
    """Thread-safe, bounded, expiring registry for request-owned observations."""

    def __init__(
        self,
        *,
        ttl_seconds: float = 30.0,
        max_entries: int = 512,
        clock: Callable[[], float] = time.monotonic,
        token_factory: Callable[[], str] = lambda: secrets.token_urlsafe(32),
    ) -> None:
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, (int, float)) or not 1 <= ttl_seconds <= 300:
            raise ValueError("snapshot TTL must be between 1 and 300 seconds")
        if type(max_entries) is not int or not 1 <= max_entries <= 10_000:
            raise ValueError("snapshot capacity must be between 1 and 10000 entries")
        if not callable(clock) or not callable(token_factory):
            raise TypeError("clock and token_factory must be callable")
        self._ttl_seconds = float(ttl_seconds)
        self._max_entries = max_entries
        self._clock = clock
        self._token_factory = token_factory
        self._entries: dict[str, _StoredSnapshot] = {}
        self._lock = threading.RLock()

    def register(self, *, request_id: str, observation: dict[str, Any]) -> str:
        """Register a complete/truncated validated observation and return its opaque ref."""
        if not isinstance(request_id, str) or not request_id or request_id != request_id.strip() or len(request_id) > 256:
            raise ValueError("a valid owning request_id is required")
        if not isinstance(observation, dict):
            raise ValueError("observation must be an object")
        if observation.get("schema_version") != 1:
            raise ValueError("unsupported observation schema version")
        status = observation.get("status")
        if status not in {"complete", "truncated"}:
            raise ValueError("only complete or truncated observations can be registered")
        application_id = self._identifier(observation.get("application_id"), "application_id")
        window_id = self._identifier(observation.get("window_id"), "window_id")
        observed_at = observation.get("observed_at")
        if not isinstance(observed_at, str) or not observed_at or len(observed_at) > 64:
            raise ValueError("observation timestamp is invalid")
        try:
            parsed_timestamp = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("observation timestamp must be ISO-8601") from exc
        if parsed_timestamp.tzinfo is None or parsed_timestamp.utcoffset() is None:
            raise ValueError("observation timestamp must include a timezone")
        elements = observation.get("elements")
        if not isinstance(elements, list) or not elements or len(elements) > 256:
            raise ValueError("observation elements must be a non-empty bounded list")

        normalized: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for item in elements:
            if not isinstance(item, dict):
                raise ValueError("observation element must be an object")
            element_id = self._identifier(item.get("element_id"), "element_id")
            if element_id in seen_ids:
                raise ValueError("observation contains duplicate element identities")
            seen_ids.add(element_id)
            role = item.get("role")
            label = item.get("label", "")
            value = item.get("value", "")
            enabled = item.get("enabled")
            focused = item.get("focused")
            editable = item.get("editable")
            bounds = item.get("bounds")
            if not isinstance(role, str) or not role or len(role) > 128:
                raise ValueError("observation element role is invalid")
            if not isinstance(label, str) or len(label) > 1024:
                raise ValueError("observation element label is invalid")
            if not isinstance(value, str) or len(value) > 4096:
                raise ValueError("observation element value is invalid")
            if enabled is not None and type(enabled) is not bool:
                raise ValueError("observation element enabled flag is invalid")
            if focused is not None and type(focused) is not bool:
                raise ValueError("observation element focused flag is invalid")
            if editable is not None and type(editable) is not bool:
                raise ValueError("observation element editable flag is invalid")
            if bounds is not None:
                if not isinstance(bounds, dict) or set(bounds) != {"x", "y", "width", "height"}:
                    raise ValueError("observation element bounds are invalid")
                for coordinate in bounds.values():
                    if isinstance(coordinate, bool) or not isinstance(coordinate, (int, float)) or not math.isfinite(coordinate):
                        raise ValueError("observation element bounds must be finite numbers")
                if bounds["width"] <= 0 or bounds["height"] <= 0:
                    raise ValueError("observation element bounds dimensions must be positive")
                if abs(bounds["x"]) > 1_000_000 or abs(bounds["y"]) > 1_000_000:
                    raise ValueError("observation element bounds origin exceeds the allowed range")
                if bounds["width"] > 100_000 or bounds["height"] > 100_000:
                    raise ValueError("observation element bounds dimensions exceed the allowed range")
            normalized.append({
                "element_id": element_id,
                "role": role,
                "label": label,
                "value": value,
                "enabled": enabled,
                "focused": focused,
                "editable": editable,
                "bounds": bounds,
            })

        elements_json = json.dumps(normalized, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        now = self._clock()
        with self._lock:
            self._purge_expired(now)
            if len(self._entries) >= self._max_entries:
                oldest_ref = min(self._entries, key=lambda key: self._entries[key].created_at)
                del self._entries[oldest_ref]
            observation_ref = self._new_ref()
            self._entries[observation_ref] = _StoredSnapshot(
                request_id=request_id,
                application_id=application_id,
                window_id=window_id,
                observed_at=observed_at,
                elements_json=elements_json,
                expires_at=now + self._ttl_seconds,
                created_at=now,
            )
        return observation_ref

    def get(
        self,
        observation_ref: str,
        *,
        request_id: str,
        application_id: str | None = None,
        window_id: str | None = None,
    ) -> ObservationSnapshot | None:
        """Resolve a snapshot only for its owning request and optional exact scope."""
        if not isinstance(observation_ref, str) or not observation_ref:
            return None
        now = self._clock()
        with self._lock:
            self._purge_expired(now)
            stored = self._entries.get(observation_ref)
            if stored is None or stored.request_id != request_id:
                return None
            if application_id is not None and stored.application_id != application_id:
                return None
            if window_id is not None and stored.window_id != window_id:
                return None
            raw_elements = json.loads(stored.elements_json)
            elements = tuple(SnapshotElement(**item) for item in raw_elements)
            return ObservationSnapshot(
                observation_ref=observation_ref,
                request_id=stored.request_id,
                application_id=stored.application_id,
                window_id=stored.window_id,
                observed_at=stored.observed_at,
                elements=elements,
            )

    def revoke(self, observation_ref: str, *, request_id: str) -> bool:
        """Revoke a snapshot only when called by its owning request."""
        with self._lock:
            stored = self._entries.get(observation_ref)
            if stored is None or stored.request_id != request_id:
                return False
            del self._entries[observation_ref]
            return True

    def clear_request(self, request_id: str) -> int:
        """Remove all snapshots owned by a completed/cancelled request."""
        with self._lock:
            refs = [key for key, item in self._entries.items() if item.request_id == request_id]
            for key in refs:
                del self._entries[key]
            return len(refs)

    def _new_ref(self) -> str:
        for _ in range(8):
            candidate = self._token_factory()
            if isinstance(candidate, str) and len(candidate) >= 32 and candidate not in self._entries:
                return candidate
        raise RuntimeError("could not allocate a unique opaque observation reference")

    def _purge_expired(self, now: float) -> None:
        expired = [key for key, item in self._entries.items() if item.expires_at <= now]
        for key in expired:
            del self._entries[key]

    @staticmethod
    def _identifier(value: Any, field: str) -> str:
        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
            or len(value) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
        ):
            raise ValueError(f"observation {field} is invalid")
        return value
