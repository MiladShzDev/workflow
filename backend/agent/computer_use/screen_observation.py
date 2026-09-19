"""Bounded, platform-neutral screen observation contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass(frozen=True)
class ScreenObservationRequest:
    """Explicit bounded request for a single screen observation."""
    timeout_seconds: int = 30
    max_bytes: int = 8 * 1024 * 1024

    def __post_init__(self) -> None:
        if isinstance(self.timeout_seconds, bool) or not isinstance(self.timeout_seconds, int):
            raise ValueError("timeout_seconds must be an integer")
        if self.timeout_seconds < 1 or self.timeout_seconds > 30:
            raise ValueError("timeout_seconds must be between 1 and 30 seconds")
        if isinstance(self.max_bytes, bool) or not isinstance(self.max_bytes, int):
            raise ValueError("max_bytes must be an integer")
        if self.max_bytes < 1 or self.max_bytes > 8 * 1024 * 1024:
            raise ValueError("max_bytes is outside the allowed range")

@dataclass(frozen=True)
class ScreenObservation:
    """Immutable bounded screen image returned by a trusted adapter."""
    mime_type: str
    image_base64: str

    def __post_init__(self) -> None:
        if self.mime_type != "image/png":
            raise ValueError("unsupported screen observation MIME type")
        if not isinstance(self.image_base64, str) or not self.image_base64:
            raise ValueError("screen observation payload must be non-empty")
        if len(self.image_base64) > ((8 * 1024 * 1024 + 2) // 3) * 4:
            raise ValueError("screen observation payload exceeds the allowed bound")

class ScreenObservationAdapter(ABC):
    """Trusted platform boundary for bounded screen capture."""
    @property
    @abstractmethod
    def platform(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def capture(self, request: ScreenObservationRequest) -> ScreenObservation:
        raise NotImplementedError

class ScreenObservationEngine:
    """Delegates one bounded observation to an injected trusted adapter."""
    def __init__(self, adapter: ScreenObservationAdapter):
        self._adapter = adapter

    @property
    def platform(self) -> str:
        return self._adapter.platform

    def capture(self, request: ScreenObservationRequest) -> ScreenObservation:
        if not isinstance(request, ScreenObservationRequest):
            raise TypeError("request must be ScreenObservationRequest")
        return self._adapter.capture(request)
