"""Explicit, bounded capture of one currently-discovered macOS application window."""
from __future__ import annotations


from agent.computer_use.data_envelope import ComputerUseDataDirection, ComputerUseDataSensitivity
from agent.computer_use.discovery import (
    ApplicationDiscoveryRequest,
    ComputerDiscoveryEngine,
    WindowDiscoveryRequest,
)
from agent.computer_use.payload_store import ComputerUsePayloadStore


class ComputerUseCaptureService:
    """Capture only a window ID freshly discovered for the selected application."""

    def __init__(self, *, discovery: ComputerDiscoveryEngine, screen_observer, payload_store: ComputerUsePayloadStore):
        if not isinstance(discovery, ComputerDiscoveryEngine):
            raise TypeError("a trusted ComputerDiscoveryEngine is required")
        if not callable(getattr(screen_observer, "capture_window", None)):
            raise TypeError("a trusted selected-window screen observer is required")
        if not isinstance(payload_store, ComputerUsePayloadStore):
            raise TypeError("a trusted ComputerUsePayloadStore is required")
        self._discovery = discovery
        self._observer = screen_observer
        self._payloads = payload_store

    def list_applications(self):
        return self._discovery.list_applications(ApplicationDiscoveryRequest(running_only=True))

    def list_windows(self, application_id: str):
        return self._discovery.list_windows(WindowDiscoveryRequest(application_id=application_id))

    def capture_window(
        self, *, application_id: str, window_id: str, request_id: str,
        provider_id: str, model_id: str, idempotency_key: str,
        timeout_seconds: int = 30, max_bytes: int = 8 * 1024 * 1024,
    ):
        """Reject legacy screenshot capture; ADR-073 permits text-only observations."""
        raise ValueError("Computer Use screenshot capture is disabled by the text-only contract")
