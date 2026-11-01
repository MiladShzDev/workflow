"""Trusted macOS implementation of the screen observation boundary."""

from __future__ import annotations

import platform

from agent.computer_use.macos_screen_observer import MacOSScreenObserver
from agent.process_manager import ProcessManager
from agent.computer_use.screen_observation import (
    ScreenObservation,
    ScreenObservationAdapter,
    ScreenObservationRequest,
)

class MacOSScreenObservationAdapter(ScreenObservationAdapter):
    """Capture one bounded PNG through the existing permission-respecting observer."""

    def __init__(self, process_manager: ProcessManager | None = None):
        self._process_manager = process_manager
    @property
    def platform(self) -> str:
        return "macos"

    def capture(self, request: ScreenObservationRequest) -> ScreenObservation:
        if platform.system() != "Darwin":
            raise RuntimeError("Screen observation is available only on macOS")
        image = MacOSScreenObserver(self._process_manager).capture_png_base64(
            timeout_seconds=request.timeout_seconds,
            max_bytes=request.max_bytes,
        )
        return ScreenObservation(mime_type="image/png", image_base64=image)
