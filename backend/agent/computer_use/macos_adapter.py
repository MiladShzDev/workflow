"""Trusted macOS Computer Use adapter.

This adapter intentionally exposes only bounded application lifecycle
operations. UI automation and screen capture require explicit native
capability work and remain fail-closed until implemented.
"""

from __future__ import annotations

import platform
import subprocess
from typing import Any

from agent.computer_use.adapter import ComputerUseAdapter
from agent.computer_use.models import ComputerUseAction, ComputerUseResult


class MacOSComputerAdapter(ComputerUseAdapter):
    """Trusted adapter for narrowly-scoped macOS application operations."""

    _SUPPORTED = frozenset(
        {
            ComputerUseAction.LAUNCH_APPLICATION,
            ComputerUseAction.FOCUS_APPLICATION,
            ComputerUseAction.CLOSE_APPLICATION,
        }
    )

    @property
    def platform(self) -> str:
        return "macos"

    def supports(self, action: ComputerUseAction) -> bool:
        return platform.system() == "Darwin" and action in self._SUPPORTED

    def execute(
        self,
        action: ComputerUseAction,
        parameters: dict[str, Any],
        timeout_seconds: int,
    ) -> ComputerUseResult:
        if platform.system() != "Darwin":
            return ComputerUseResult(False, "macOS adapter used on a non-macOS host")
        if action not in self._SUPPORTED:
            return ComputerUseResult(False, "macOS action is not implemented")

        application = parameters.get("application")
        if not isinstance(application, str) or not application.strip():
            return ComputerUseResult(False, "Application name is required")
        application = application.strip()

        try:
            if action is ComputerUseAction.LAUNCH_APPLICATION:
                command = ["open", "-a", application]
            elif action is ComputerUseAction.FOCUS_APPLICATION:
                script = (
                    'tell application "System Events" to set frontmost of '
                    f'process "{self._escape_applescript(application)}" to true'
                )
                command = ["osascript", "-e", script]
            else:
                script = f'tell application "{self._escape_applescript(application)}" to quit'
                command = ["osascript", "-e", script]

            completed = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            return ComputerUseResult(False, "macOS application operation timed out")
        except OSError as exc:
            return ComputerUseResult(False, f"macOS application operation failed: {exc}")

        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            return ComputerUseResult(False, detail or "macOS application operation failed")
        return ComputerUseResult(True, "macOS application operation completed")

    @staticmethod
    def _escape_applescript(value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')
