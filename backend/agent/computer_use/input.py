"""Bounded pointer/keyboard interaction contract for Computer Use."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import re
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
    def execute(self, request: PointerKeyboardRequest, timeout_seconds: int) -> int | None:
        """Execute against the explicitly selected application and return its PID when targeted."""
        raise NotImplementedError


class PointerKeyboardBoundary:
    """Validates bounded input and delegates once to a trusted adapter.

    This is not a second Computer Use execution authority. ComputerUseEngine
    remains the canonical action execution boundary.
    """

    _MAX_COORDINATE = 10000
    _MAX_TEXT_LENGTH = 4096
    _MAX_TARGET_APPLICATION_LENGTH = 256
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
            cls._validate_target_application(parameters)
            if set(parameters) != {"x", "y", "target_application", "expected_pid"}:
                raise ValueError("Pointer/keyboard parameters contain unexpected or missing fields")
            cls._validate_expected_pid(parameters)
            cls._validate_coordinates(parameters)
        elif request.operation == "type_text":
            cls._validate_target_application(parameters)
            if set(parameters) != {
                "text", "target_application", "expected_pid",
                "expected_process_instance_id", "expected_window_id",
                "expected_element_id", "expected_role", "expected_label",
                "expected_ax_identifier",
            }:
                raise ValueError("Pointer/keyboard parameters contain unexpected or missing fields")
            cls._validate_expected_pid(parameters)
            instance_id = parameters.get("expected_process_instance_id")
            if not isinstance(instance_id, str) or not instance_id.startswith(f"{parameters['expected_pid']}:"):
                raise ValueError("A valid expected process-instance identity is required")
            window_id = parameters.get("expected_window_id")
            element_id = parameters.get("expected_element_id")
            role = parameters.get("expected_role")
            label = parameters.get("expected_label")
            ax_identifier = parameters.get("expected_ax_identifier")
            if not isinstance(window_id, str) or not window_id or window_id != window_id.strip() or len(window_id) > 256:
                raise ValueError("A valid expected focused-window identity is required")
            if not isinstance(element_id, str) or not element_id or element_id != element_id.strip() or len(element_id) > 256:
                raise ValueError("A valid expected focused-element identity is required")
            if not isinstance(role, str) or role not in {"AXTextField", "AXTextArea"}:
                raise ValueError("Expected focused element must be a supported text role")
            if not isinstance(label, str) or len(label) > 1024:
                raise ValueError("Expected focused-element label is invalid")
            if not isinstance(ax_identifier, str):
                raise ValueError("Expected AX element identifier must be a string")
            if ax_identifier:
                if element_id != ax_identifier:
                    raise ValueError("Stable AX identifier and element identity do not match")
            elif re.fullmatch(r"window\.0(?:\.\d+){1,32}", element_id) is None:
                raise ValueError("A valid focused text-element path is required when AXIdentifier is unavailable")
            text = parameters.get("text")
            if not isinstance(text, str) or not text or len(text) > cls._MAX_TEXT_LENGTH:
                raise ValueError("Text must be a non-empty string within the allowed length")
            try:
                text.encode("utf-8", errors="strict")
            except UnicodeEncodeError as exc:
                raise ValueError("Text must contain valid Unicode scalar values") from exc
        else:
            cls._validate_target_application(parameters)
            if set(parameters) != {"key", "target_application"}:
                raise ValueError("Pointer/keyboard parameters contain unexpected or missing fields")
            key = parameters.get("key")
            if not isinstance(key, str) or key.lower() not in cls._ALLOWED_KEYS:
                raise ValueError("Key is not in the allowed key set")

    @staticmethod
    def _validate_expected_pid(parameters: dict[str, Any]) -> None:
        if type(parameters.get("expected_pid")) is not int or parameters["expected_pid"] <= 0:
            raise ValueError("A positive expected process PID is required")

    @classmethod
    def _validate_target_application(cls, parameters: dict[str, Any]) -> None:
        target = parameters.get("target_application")
        if (
            not isinstance(target, str)
            or not target
            or target != target.strip()
            or len(target) > cls._MAX_TARGET_APPLICATION_LENGTH
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in target)
        ):
            raise ValueError("A valid target application process name is required")

    def execute(self, request: PointerKeyboardRequest, timeout_seconds: int) -> int | None:
        self.validate_request(request, timeout_seconds)
        return self._adapter.execute(request, timeout_seconds)

    @classmethod
    def _validate_coordinates(cls, parameters: dict[str, Any]) -> None:
        x, y = parameters.get("x"), parameters.get("y")
        if any(isinstance(value, bool) or not isinstance(value, int) for value in (x, y)):
            raise ValueError("Valid x and y coordinates are required")
        if not (0 <= x <= cls._MAX_COORDINATE and 0 <= y <= cls._MAX_COORDINATE):
            raise ValueError("Coordinates are outside the allowed range")
