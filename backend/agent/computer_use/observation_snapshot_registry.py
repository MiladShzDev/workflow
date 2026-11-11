"""Short-lived, request-scoped registry for trusted UI observations.

Snapshots are created only from validated local Accessibility observations. The
registry stores a minimal immutable copy in memory; it deliberately excludes
observation text and never persists snapshots to disk.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
import math
import secrets
import threading
import time
from datetime import datetime, timezone
from types import MappingProxyType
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
    ax_identifier: str | None = None
    identity_stable: bool = False


@dataclass(frozen=True)
class ObservationSnapshot:
    observation_ref: str
    request_id: str
    application_id: str
    window_id: str
    observed_at: str
    elements: tuple[SnapshotElement, ...]
    status: str
    process_id: int | None = None
    process_instance_id: str | None = None


@dataclass(frozen=True)
class ObservationTargetBinding:
    """Immutable request-scoped identity for one uniquely addressable AX element."""

    request_id: str
    observation_ref: str
    application_id: str
    window_id: str
    element_id: str
    process_id: int
    process_instance_id: str
    observed_at: str
    role: str
    label: str
    ax_identifier: str | None
    enabled: bool | None
    focused: bool | None
    editable: bool | None
    bounds: dict[str, float] | None
    value: str = ""


@dataclass(frozen=True)
class _StoredSnapshot:
    request_id: str
    application_id: str
    window_id: str
    observed_at: str
    status: str
    elements_json: str
    process_id: int | None
    process_instance_id: str | None
    expires_at: float
    created_at: float


class ObservationSnapshotRegistry:
    """Thread-safe, bounded, expiring registry for request-owned observations."""

    MAX_OBSERVATION_AGE_SECONDS = 30
    MAX_FUTURE_CLOCK_SKEW_SECONDS = 2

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
        process_id = observation.get("process_id")
        process_instance_id = observation.get("process_instance_id")
        if process_id is not None and (type(process_id) is not int or process_id <= 0):
            raise ValueError("observation process_id is invalid")
        if process_instance_id is not None:
            process_instance_id = self._identifier(process_instance_id, "process_instance_id")
        if (process_id is None) != (process_instance_id is None):
            raise ValueError("observation process identity must be complete")
        if process_id is not None and not process_instance_id.startswith(f"{process_id}:"):
            raise ValueError("observation process-instance identity does not match its PID")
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
            ax_identifier = item.get("ax_identifier")
            identity_stable = item.get("identity_stable", False)
            if ax_identifier is not None:
                ax_identifier = self._identifier(ax_identifier, "ax_identifier")
            if type(identity_stable) is not bool or (identity_stable and not ax_identifier):
                raise ValueError("observation stable element identity is invalid")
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
                "ax_identifier": ax_identifier,
                "identity_stable": identity_stable,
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
                status=status,
                elements_json=elements_json,
                process_id=process_id,
                process_instance_id=process_instance_id,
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
                status=stored.status,
                process_id=stored.process_id,
                process_instance_id=stored.process_instance_id,
            )

    def bind_target(
        self,
        observation_ref: str,
        *,
        request_id: str,
        application_id: str,
        window_id: str,
        element_id: str,
        allow_index_path_fallback: bool = False,
    ) -> ObservationTargetBinding | None:
        """Bind an AXIdentifier target or an explicitly permitted focused text path.

        Index-path fallback is limited to TYPE_TEXT callers and accepted only
        for one focused, editable text element in the exact request-owned snapshot.
        The live target is revalidated again immediately before input dispatch.
        """
        if (
            not isinstance(application_id, str) or not application_id
            or not isinstance(window_id, str) or not window_id
            or not isinstance(element_id, str) or not element_id
        ):
            return None
        snapshot = self.get(
            observation_ref,
            request_id=request_id,
            application_id=application_id,
            window_id=window_id,
        )
        if (
            snapshot is None
            or snapshot.status != "complete"
            or snapshot.process_id is None
            or snapshot.process_instance_id is None
            or not self._is_fresh(snapshot.observed_at)
        ):
            return None
        matches = [item for item in snapshot.elements if item.element_id == element_id]
        if len(matches) != 1:
            return None
        element = matches[0]
        if element.identity_stable and element.ax_identifier:
            identifier_matches = [
                item for item in snapshot.elements
                if item.ax_identifier == element.ax_identifier
            ]
            if len(identifier_matches) != 1:
                return None
        else:
            if (
                not allow_index_path_fallback
                or element.identity_stable
                or element.ax_identifier
                or re.fullmatch(r"window\.0(?:\.\d+){1,32}", element.element_id) is None
                or element.role not in {"AXTextField", "AXTextArea"}
                or element.focused is not True
                or element.editable is not True
            ):
                return None
            equivalent_targets = [
                item for item in snapshot.elements
                if item.role == element.role
                and item.label == element.label
                and item.focused is True
                and item.editable is True
            ]
            if len(equivalent_targets) != 1:
                return None
        return ObservationTargetBinding(
            request_id=snapshot.request_id,
            observation_ref=snapshot.observation_ref,
            application_id=snapshot.application_id,
            window_id=snapshot.window_id,
            element_id=element.element_id,
            process_id=snapshot.process_id,
            process_instance_id=snapshot.process_instance_id,
            observed_at=snapshot.observed_at,
            role=element.role,
            label=element.label,
            ax_identifier=element.ax_identifier,
            enabled=element.enabled,
            focused=element.focused,
            editable=element.editable,
            bounds=MappingProxyType(dict(element.bounds)) if element.bounds is not None else None,
            value=element.value,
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

    @classmethod
    def _is_fresh(cls, observed_at: str) -> bool:
        """Reject stale/future source timestamps even when a snapshot was registered late."""
        try:
            parsed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                return False
            age = (datetime.now(timezone.utc) - parsed.astimezone(timezone.utc)).total_seconds()
            return -cls.MAX_FUTURE_CLOCK_SKEW_SECONDS <= age <= cls.MAX_OBSERVATION_AGE_SECONDS
        except (TypeError, ValueError, OverflowError):
            return False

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
