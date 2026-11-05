"""Strict text-only Computer Use boundary and UI observation schemas.

These DTOs define the bounded wire contract. The macOS Accessibility observer is
implemented separately; runtime permission, per-action approval and product
acceptance remain independent requirements.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json
import math
import re
from typing import Any


MAX_MODEL_BOUNDARY_BYTES = 64 * 1024
MAX_MODEL_BOUNDARY_DEPTH = 8
MAX_MODEL_BOUNDARY_NODES = 1024
MAX_BOUNDARY_STRING_CHARS = 16_384
MAX_OBSERVATION_TEXT_CHARS = 16_384
MAX_OBSERVATION_ELEMENTS = 256

_FORBIDDEN_MEDIA_KEYS = frozenset({
    "image", "images", "imagebase64", "imageurl", "screenshot",
    "screenshotbase64", "audio", "audiobase64", "video",
    "videobase64", "binary", "attachment", "attachments",
    "multimodal", "media", "mediaurl", "mediaref", "base64", "mediabase64",
})
_MEDIA_TYPE_KEYS = frozenset({"mimetype", "contenttype"})
_FORBIDDEN_MEDIA_MIME_PREFIXES = ("image/", "audio/", "video/")
_FORBIDDEN_MEDIA_MIME_TYPES = frozenset({"application/pdf", "application/octet-stream"})
_DATA_MEDIA_URI = re.compile(r"^data:(?:image|audio|video)/", re.IGNORECASE)


def _normalized_key(value: str) -> str:
    return "".join(character for character in value.lower() if character.isalnum())


def validate_text_only_payload(value: Any) -> None:
    """Validate a JSON-compatible, bounded payload with no media-shaped fields.

    This validator is deliberately structural: semantic Action validation and
    authorization remain the responsibility of ActionProtocol/Policy.
    """
    visited = 0

    def visit(item: Any, depth: int) -> None:
        nonlocal visited
        visited += 1
        if visited > MAX_MODEL_BOUNDARY_NODES:
            raise ValueError("text-only payload contains too many values")
        if depth > MAX_MODEL_BOUNDARY_DEPTH:
            raise ValueError("text-only payload is nested too deeply")
        if item is None or isinstance(item, bool):
            return
        if isinstance(item, int):
            return
        if isinstance(item, float):
            if not math.isfinite(item):
                raise ValueError("text-only payload contains a non-finite number")
            return
        if isinstance(item, str):
            if len(item) > MAX_BOUNDARY_STRING_CHARS:
                raise ValueError("text-only payload string exceeds the allowed bound")
            try:
                item.encode("utf-8", errors="strict")
            except UnicodeEncodeError as exc:
                raise ValueError("text-only payload must contain valid Unicode") from exc
            if _DATA_MEDIA_URI.match(item):
                raise ValueError("media data URIs are forbidden at the text-only boundary")
            return
        if isinstance(item, list):
            for child in item:
                visit(child, depth + 1)
            return
        if isinstance(item, dict):
            for key, child in item.items():
                if not isinstance(key, str) or not key or len(key) > 128:
                    raise ValueError("text-only payload object keys must be bounded strings")
                normalized_key = _normalized_key(key)
                if normalized_key in _FORBIDDEN_MEDIA_KEYS:
                    raise ValueError("media fields are forbidden at the text-only boundary")
                if normalized_key in _MEDIA_TYPE_KEYS:
                    if not isinstance(child, str):
                        raise ValueError("MIME metadata must be a string")
                    media_type = child.split(";", 1)[0].strip().lower()
                    if (
                        media_type.startswith(_FORBIDDEN_MEDIA_MIME_PREFIXES)
                        or media_type in _FORBIDDEN_MEDIA_MIME_TYPES
                    ):
                        raise ValueError("media MIME types are forbidden at the text-only boundary")
                visit(child, depth + 1)
            return
        raise ValueError("text-only payload must contain JSON-compatible text and scalar values")

    visit(value, 0)
    try:
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ValueError("text-only payload is not valid UTF-8 JSON") from exc
    if len(encoded) > MAX_MODEL_BOUNDARY_BYTES:
        raise ValueError("text-only payload exceeds the model-boundary byte limit")


class TextObservationStatus(str, Enum):
    COMPLETE = "complete"
    TRUNCATED = "truncated"
    UNSUPPORTED = "unsupported"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class TextObservationRequest:
    """Bounded request schema for the local text-observation adapter."""

    application_id: str
    window_id: str | None = None
    timeout_seconds: int = 15
    max_text_chars: int = MAX_OBSERVATION_TEXT_CHARS
    max_elements: int = MAX_OBSERVATION_ELEMENTS

    def __post_init__(self) -> None:
        _validate_identifier("application_id", self.application_id)
        if self.window_id is not None:
            _validate_identifier("window_id", self.window_id)
        if type(self.timeout_seconds) is not int or not 1 <= self.timeout_seconds <= 30:
            raise ValueError("timeout_seconds must be between 1 and 30")
        if type(self.max_text_chars) is not int or not 1 <= self.max_text_chars <= MAX_OBSERVATION_TEXT_CHARS:
            raise ValueError("max_text_chars is outside the allowed range")
        if type(self.max_elements) is not int or not 0 <= self.max_elements <= MAX_OBSERVATION_ELEMENTS:
            raise ValueError("max_elements is outside the allowed range")


@dataclass(frozen=True)
class ObservedUIElement:
    """Textual metadata for one locally observed UI element; never pixel data."""

    element_id: str
    role: str
    label: str = ""
    value: str = ""
    enabled: bool | None = None
    focused: bool | None = None
    editable: bool | None = None
    bounds: dict[str, float] | None = None
    ax_identifier: str | None = None
    identity_stable: bool = False

    def __post_init__(self) -> None:
        _validate_identifier("element_id", self.element_id)
        _validate_text("role", self.role, 128, allow_empty=False)
        _validate_text("label", self.label, 1024)
        _validate_text("value", self.value, 4096)
        if self.enabled is not None and type(self.enabled) is not bool:
            raise ValueError("enabled must be a boolean or null")
        if self.focused is not None and type(self.focused) is not bool:
            raise ValueError("focused must be a boolean or null")
        if self.editable is not None and type(self.editable) is not bool:
            raise ValueError("editable must be a boolean or null")
        if self.ax_identifier is not None:
            _validate_identifier("ax_identifier", self.ax_identifier)
        if type(self.identity_stable) is not bool or (self.identity_stable and not self.ax_identifier):
            raise ValueError("identity_stable requires a unique AX identifier")
        if self.bounds is not None:
            if not isinstance(self.bounds, dict) or set(self.bounds) != {"x", "y", "width", "height"}:
                raise ValueError("bounds must contain x, y, width and height")
            for key, number in self.bounds.items():
                if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):
                    raise ValueError("bounds coordinates must be finite numbers")
            if self.bounds["width"] <= 0 or self.bounds["height"] <= 0:
                raise ValueError("bounds dimensions must be positive")
            if abs(self.bounds["x"]) > 1_000_000 or abs(self.bounds["y"]) > 1_000_000:
                raise ValueError("bounds origin exceeds the allowed range")
            if self.bounds["width"] > 100_000 or self.bounds["height"] > 100_000:
                raise ValueError("bounds dimensions exceed the allowed range")

    def to_dict(self) -> dict[str, Any]:
        return {
            "element_id": self.element_id,
            "role": self.role,
            "label": self.label,
            "value": self.value,
            "enabled": self.enabled,
            "focused": self.focused,
            "editable": self.editable,
            "bounds": self.bounds,
            "ax_identifier": self.ax_identifier,
            "identity_stable": self.identity_stable,
        }


@dataclass(frozen=True)
class TextObservationResult:
    """Bounded textual observation result; no screenshot or media field exists."""

    status: TextObservationStatus
    application_id: str
    window_id: str | None
    observed_at: str
    text: str = ""
    elements: tuple[ObservedUIElement, ...] = field(default_factory=tuple)
    process_id: int | None = None
    process_instance_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, TextObservationStatus):
            raise ValueError("status must be a TextObservationStatus")
        _validate_identifier("application_id", self.application_id)
        if self.window_id is not None:
            _validate_identifier("window_id", self.window_id)
        _validate_text("observed_at", self.observed_at, 64, allow_empty=False)
        try:
            timestamp = datetime.fromisoformat(self.observed_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("observed_at must be an ISO-8601 timestamp") from exc
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("observed_at must include a timezone")
        if self.process_id is not None and (type(self.process_id) is not int or self.process_id <= 0):
            raise ValueError("process_id must be a positive integer")
        if self.process_instance_id is not None:
            _validate_identifier("process_instance_id", self.process_instance_id)
        if (self.process_id is None) != (self.process_instance_id is None):
            raise ValueError("process identity must be complete")
        if self.process_id is not None and not self.process_instance_id.startswith(f"{self.process_id}:"):
            raise ValueError("process-instance identity does not match process_id")
        _validate_text("text", self.text, MAX_OBSERVATION_TEXT_CHARS)
        if not isinstance(self.elements, tuple) or len(self.elements) > MAX_OBSERVATION_ELEMENTS:
            raise ValueError("elements must be a bounded tuple")
        if any(not isinstance(item, ObservedUIElement) for item in self.elements):
            raise ValueError("elements must contain ObservedUIElement values")
        if self.status in {TextObservationStatus.UNSUPPORTED, TextObservationStatus.UNAVAILABLE}:
            if self.text or self.elements:
                raise ValueError("unsupported/unavailable observations cannot contain UI content")

    def to_model_payload(self) -> dict[str, Any]:
        payload = {
            "schema_version": 1,
            "status": self.status.value,
            "application_id": self.application_id,
            "window_id": self.window_id,
            "observed_at": self.observed_at,
            "process_id": self.process_id,
            "process_instance_id": self.process_instance_id,
            "text": self.text,
            "elements": [item.to_dict() for item in self.elements],
        }
        validate_text_only_payload(payload)
        return payload


def _validate_identifier(name: str, value: str) -> None:
    _validate_text(name, value, 256, allow_empty=False)
    if value != value.strip() or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value):
        raise ValueError(f"{name} must be a normalized identifier")


def _validate_text(name: str, value: str, maximum: int, *, allow_empty: bool = True) -> None:
    if not isinstance(value, str) or len(value) > maximum or (not allow_empty and not value):
        raise ValueError(f"{name} must be a bounded string")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{name} must contain valid Unicode") from exc
