"""Bounded pointer/keyboard interaction contract for Computer Use."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PointerKeyboardRequest:
    operation: str
    parameters: dict[str, Any]

    def __post_init__(self) -> None:
        if self.operation not in {"click", "type_text", "press_key"}:
            raise ValueError("Unsupported pointer/keyboard operation")
        if not isinstance(self.parameters, dict):
            raise TypeError("Pointer/keyboard parameters must be a dictionary")
        object.__setattr__(self, "parameters", dict(self.parameters))


class PointerKeyboardAdapter(ABC):
    """Trusted platform adapter for already-bounded pointer/keyboard input."""

    @abstractmethod
    def execute(self, request: PointerKeyboardRequest, timeout_seconds: int) -> None:
        raise NotImplementedError


class PointerKeyboardBoundary:
    """Validates bounded input and delegates once to a trusted adapter.

    This is not a second Computer Use execution authority. ComputerUseEngine
    remains the canonical action execution boundary.
    """

    _MAX_COORDINATE = 10000
    _MAX_TEXT_LENGTH = 4096
    _ALLOWED_KEYS = frozenset(
        {
            "return", "enter", "tab", "escape", "esc", "space", "delete",
            "backspace", "up", "down", "left", "right", "home", "end",
            "pageup", "pagedown",
        }
    )

    def __init__(self, adapter: PointerKeyboardAdapter):
        self._adapter = adapter

    @classmethod
    def validate_request(cls, request: PointerKeyboardRequest, timeout_seconds: int) -> None:
        if not isinstance(request, PointerKeyboardRequest):
            raise ValueError("Invalid pointer/keyboard request")
        if not isinstance(timeout_seconds, int) or isinstance(timeout_seconds, bool):
            raise ValueError("Invalid pointer/keyboard timeout")
        if timeout_seconds < 1 or timeout_seconds > 30:
            raise ValueError("Pointer/keyboard timeout is outside the allowed range")
        parameters = request.parameters
        if request.operation == "click":
            cls._validate_coordinates(parameters)
        elif request.operation == "type_text":
            text = parameters.get("text")
            if not isinstance(text, str) or not text or len(text) > cls._MAX_TEXT_LENGTH:
                raise ValueError("Text must be a non-empty string within the allowed length")
        else:
            key = parameters.get("key")
            if not isinstance(key, str) or key.lower() not in cls._ALLOWED_KEYS:
                raise ValueError("Key is not in the allowed key set")

    def execute(self, request: PointerKeyboardRequest, timeout_seconds: int) -> None:
        self.validate_request(request, timeout_seconds)
        self._adapter.execute(request, timeout_seconds)

    @classmethod
    def _validate_coordinates(cls, parameters: dict[str, Any]) -> None:
        x, y = parameters.get("x"), parameters.get("y")
        if any(isinstance(value, bool) or not isinstance(value, int) for value in (x, y)):
            raise ValueError("Valid x and y coordinates are required")
        if not (0 <= x <= cls._MAX_COORDINATE and 0 <= y <= cls._MAX_COORDINATE):
            raise ValueError("Coordinates are outside the allowed range")
