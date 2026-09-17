"""Bounded, permission-respecting macOS screen observation."""

from __future__ import annotations

import base64
import os
import platform
import subprocess
import tempfile
from pathlib import Path


class MacOSScreenObserver:
    """Capture the main display through Apple's screencapture utility.

    The utility is invoked without a shell. macOS controls Screen Recording
    permission; failures are returned to the caller and never bypassed.
    """

    def capture_png_base64(self, timeout_seconds: int, max_bytes: int = 8 * 1024 * 1024) -> str:
        if platform.system() != "Darwin":
            raise RuntimeError("Screen observation is available only on macOS")
        if timeout_seconds < 1:
            raise ValueError("timeout_seconds must be positive")
        if max_bytes < 1:
            raise ValueError("max_bytes must be positive")

        fd, filename = tempfile.mkstemp(prefix="myagent-screen-", suffix=".png")
        os.close(fd)
        path = Path(filename)
        try:
            completed = subprocess.run(
                ["screencapture", "-x", "-t", "png", str(path)],
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            if completed.returncode != 0:
                detail = (completed.stderr or completed.stdout).strip()
                raise RuntimeError(detail or "Screen capture failed")
            size = path.stat().st_size
            if size <= 0 or size > max_bytes:
                raise RuntimeError("Screen capture size is outside the allowed limit")
            return base64.b64encode(path.read_bytes()).decode("ascii")
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Screen capture timed out") from exc
        finally:
            path.unlink(missing_ok=True)
