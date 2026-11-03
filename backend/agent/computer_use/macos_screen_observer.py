"""Bounded, permission-respecting macOS screen observation."""
from __future__ import annotations

import base64
import os
import platform
import subprocess
import tempfile
from pathlib import Path

from agent.process_manager import ProcessManager


class ScreenObservationCancelled(RuntimeError):
    """Raised when the managed screen-capture helper is terminated."""


class MacOSScreenObserver:
    """Capture the main display or one exact CoreGraphics window identifier."""

    def __init__(self, process_manager: ProcessManager | None = None):
        self._process_manager = process_manager

    def capture_png_base64(self, timeout_seconds: int, max_bytes: int = 8 * 1024 * 1024) -> str:
        return self._capture_png_base64(
            ["-x", "-t", "png"], timeout_seconds=timeout_seconds, max_bytes=max_bytes,
        )

    def capture_window_png_base64(
        self, window_id: str, timeout_seconds: int, max_bytes: int = 8 * 1024 * 1024,
    ) -> str:
        if not isinstance(window_id, str) or not window_id.isascii() or not window_id.isdigit():
            raise ValueError("window_id must be a numeric CoreGraphics window identifier")
        numeric_id = int(window_id)
        if not 1 <= numeric_id <= 0xFFFFFFFF:
            raise ValueError("window_id is outside the CoreGraphics identifier range")
        return self._capture_png_base64(
            ["-x", "-t", "png", "-l", str(numeric_id)],
            timeout_seconds=timeout_seconds, max_bytes=max_bytes,
        )

    def _capture_png_base64(
        self, arguments: list[str], *, timeout_seconds: int, max_bytes: int,
    ) -> str:
        if platform.system() != "Darwin":
            raise RuntimeError("Screen observation is available only on macOS")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 30:
            raise ValueError("timeout_seconds must be between 1 and 30")
        if type(max_bytes) is not int or not 1 <= max_bytes <= 8 * 1024 * 1024:
            raise ValueError("max_bytes is outside the allowed range")
        fd, filename = tempfile.mkstemp(prefix="myagent-screen-", suffix=".png")
        os.close(fd)
        path = Path(filename)
        try:
            command_args = [*arguments, str(path)]
            if self._process_manager is not None:
                managed = self._process_manager.run(
                    "screencapture", command_args, Path.cwd(), timeout_seconds,
                )
                if managed.cancelled:
                    raise ScreenObservationCancelled("Screen capture was cancelled")
                if managed.timed_out:
                    raise RuntimeError("Screen capture timed out")
                if not managed.success:
                    detail = (managed.stderr or managed.stdout).strip()
                    raise RuntimeError(detail or managed.message or "Screen capture failed")
            else:
                completed = subprocess.run(
                    ["screencapture", *command_args],
                    check=False, capture_output=True, text=True,
                    timeout=timeout_seconds, shell=False,
                )
                if completed.returncode != 0:
                    detail = (completed.stderr or completed.stdout).strip()
                    raise RuntimeError(detail or "Screen capture failed")
            size = path.stat().st_size
            if size <= 8 or size > max_bytes:
                raise RuntimeError("Screen capture size is outside the allowed limit")
            data = path.read_bytes()
            if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                raise RuntimeError("Screen capture did not produce a valid PNG")
            return base64.b64encode(data).decode("ascii")
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Screen capture timed out") from exc
        finally:
            path.unlink(missing_ok=True)
