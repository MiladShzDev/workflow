"""Trusted macOS Computer Use adapter."""

from __future__ import annotations

import platform
import subprocess
from typing import Any

from agent.computer_use.adapter import ComputerUseAdapter
from agent.computer_use.macos_screen_observer import MacOSScreenObserver
from agent.computer_use.models import ComputerUseAction, ComputerUseResult


class MacOSComputerAdapter(ComputerUseAdapter):
    """Trusted adapter for bounded macOS application, screen and input operations."""

    _SUPPORTED = frozenset(
        {
            ComputerUseAction.LAUNCH_APPLICATION,
            ComputerUseAction.FOCUS_APPLICATION,
            ComputerUseAction.CLOSE_APPLICATION,
            ComputerUseAction.READ_SCREEN,
            ComputerUseAction.CLICK,
            ComputerUseAction.TYPE_TEXT,
            ComputerUseAction.PRESS_KEY,
        }
    )
    _MAX_TEXT_LENGTH = 4096
    _MAX_COORDINATE = 10000
    _ALLOWED_KEYS = frozenset(
        {"return", "enter", "tab", "escape", "esc", "space", "delete", "backspace", "up", "down", "left", "right", "home", "end", "pageup", "pagedown"}
    )

    @property
    def platform(self) -> str:
        return "macos"

    def supports(self, action: ComputerUseAction) -> bool:
        return platform.system() == "Darwin" and action in self._SUPPORTED

    def execute(self, action: ComputerUseAction, parameters: dict[str, Any], timeout_seconds: int) -> ComputerUseResult:
        if platform.system() != "Darwin":
            return ComputerUseResult(False, "macOS adapter used on a non-macOS host")
        if action not in self._SUPPORTED:
            return ComputerUseResult(False, "macOS action is not implemented")

        if action is ComputerUseAction.READ_SCREEN:
            try:
                image = MacOSScreenObserver().capture_png_base64(timeout_seconds)
            except (OSError, RuntimeError, ValueError) as exc:
                return ComputerUseResult(False, str(exc))
            return ComputerUseResult(True, "macOS screen capture completed", {"mime_type": "image/png", "image_base64": image})

        if action is ComputerUseAction.CLICK:
            return self._click(parameters, timeout_seconds)
        if action is ComputerUseAction.TYPE_TEXT:
            return self._type_text(parameters, timeout_seconds)
        if action is ComputerUseAction.PRESS_KEY:
            return self._press_key(parameters, timeout_seconds)

        application = parameters.get("application")
        if not isinstance(application, str) or not application.strip():
            return ComputerUseResult(False, "Application name is required")
        application = application.strip()
        try:
            if action is ComputerUseAction.LAUNCH_APPLICATION:
                command = ["open", "-a", application]
            elif action is ComputerUseAction.FOCUS_APPLICATION:
                script = ('tell application "System Events" to set frontmost of '
                          f'process "{self._escape_applescript(application)}" to true')
                command = ["osascript", "-e", script]
            else:
                script = f'tell application "{self._escape_applescript(application)}" to quit'
                command = ["osascript", "-e", script]
            completed = subprocess.run(command, check=False, capture_output=True, text=True, timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            return ComputerUseResult(False, "macOS application operation timed out")
        except OSError as exc:
            return ComputerUseResult(False, f"macOS application operation failed: {exc}")
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            return ComputerUseResult(False, detail or "macOS application operation failed")
        return ComputerUseResult(True, "macOS application operation completed")

    def _click(self, parameters: dict[str, Any], timeout_seconds: int) -> ComputerUseResult:
        x, y = self._coordinates(parameters)
        if x is None or y is None:
            return ComputerUseResult(False, "Valid x and y coordinates are required")
        script = f'tell application "System Events" to click at {{{x}, {y}}}'
        return self._run_osascript(script, timeout_seconds, "macOS click operation")

    def _type_text(self, parameters: dict[str, Any], timeout_seconds: int) -> ComputerUseResult:
        text = parameters.get("text")
        if not isinstance(text, str) or not text or len(text) > self._MAX_TEXT_LENGTH:
            return ComputerUseResult(False, "Text must be a non-empty string within the allowed length")
        escaped = self._escape_applescript(text)
        return self._run_osascript(f'tell application "System Events" to keystroke "{escaped}"', timeout_seconds, "macOS text input operation")

    def _press_key(self, parameters: dict[str, Any], timeout_seconds: int) -> ComputerUseResult:
        key = parameters.get("key")
        if not isinstance(key, str) or key.lower() not in self._ALLOWED_KEYS:
            return ComputerUseResult(False, "Key is not in the allowed key set")
        return self._run_osascript(f'tell application "System Events" to key code {self._key_code(key.lower())}', timeout_seconds, "macOS key press operation")

    @staticmethod
    def _key_code(key: str) -> int:
        return {"return": 36, "enter": 36, "tab": 48, "escape": 53, "esc": 53, "space": 49, "delete": 51, "backspace": 51, "up": 126, "down": 125, "left": 123, "right": 124, "home": 115, "end": 119, "pageup": 116, "pagedown": 121}[key]

    def _run_osascript(self, script: str, timeout_seconds: int, operation: str) -> ComputerUseResult:
        try:
            completed = subprocess.run(["osascript", "-e", script], check=False, capture_output=True, text=True, timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            return ComputerUseResult(False, f"{operation} timed out")
        except OSError as exc:
            return ComputerUseResult(False, f"{operation} failed: {exc}")
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            return ComputerUseResult(False, detail or f"{operation} failed; Accessibility permission may be required")
        return ComputerUseResult(True, f"{operation} completed")

    @classmethod
    def _coordinates(cls, parameters: dict[str, Any]) -> tuple[int | None, int | None]:
        x, y = parameters.get("x"), parameters.get("y")
        if any(isinstance(value, bool) or not isinstance(value, int) for value in (x, y)):
            return None, None
        if not (0 <= x <= cls._MAX_COORDINATE and 0 <= y <= cls._MAX_COORDINATE):
            return None, None
        return x, y

    @staticmethod
    def _escape_applescript(value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')
