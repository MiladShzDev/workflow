"""Explicit, bounded capture of one currently-discovered macOS application window."""
from __future__ import annotations

import base64
import binascii
import threading

from agent.computer_use.data_envelope import ComputerUseDataDirection, ComputerUseDataSensitivity
from agent.computer_use.discovery import (
    ApplicationDiscoveryRequest,
    ComputerDiscoveryEngine,
    WindowDiscoveryRequest,
)
from agent.computer_use.payload_store import ComputerUsePayloadStore
from agent.computer_use.screen_observation import ScreenObservationRequest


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
        self._lock = threading.RLock()
        self._captures = {}

    def list_applications(self):
        return self._discovery.list_applications(ApplicationDiscoveryRequest(running_only=True))

    def list_windows(self, application_id: str):
        return self._discovery.list_windows(WindowDiscoveryRequest(application_id=application_id))

    def capture_window(
        self, *, application_id: str, window_id: str, request_id: str,
        provider_id: str, model_id: str, idempotency_key: str,
        timeout_seconds: int = 30, max_bytes: int = 8 * 1024 * 1024,
    ):
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 30:
            raise ValueError("timeout_seconds must be between 1 and 30")
        if type(max_bytes) is not int or not 1 <= max_bytes <= 8 * 1024 * 1024:
            raise ValueError("max_bytes is outside the allowed range")
        values = (
            ("application_id", application_id), ("window_id", window_id),
            ("request_id", request_id), ("provider_id", provider_id),
            ("model_id", model_id), ("idempotency_key", idempotency_key),
        )
        if any(
            not isinstance(value, str) or not value.strip() or len(value) > 256
            or any(ord(char) < 32 for char in value)
            for _, value in values
        ):
            raise ValueError("capture identity fields must be bounded non-empty strings")
        if len(idempotency_key) > 128:
            raise ValueError("idempotency_key exceeds the allowed limit")

        windows = self._discovery.list_windows(
            WindowDiscoveryRequest(application_id=application_id),
            timeout_seconds=timeout_seconds,
        )
        if not any(item.window_id == window_id for item in windows):
            raise LookupError("selected window is no longer available for this application")

        source = f"screen:application:{application_id}:window:{window_id}"
        destination = self._payloads.provider_destination(provider_id, model_id)
        key = (request_id, idempotency_key)
        # Serialize same-key captures through read, capture, validation and stage.
        with self._lock:
            existing = self._captures.get(key)
            if existing is not None:
                if existing.source != source or existing.destination != destination:
                    raise ValueError("capture idempotency key was already used for another source or destination")
                self._payloads.describe(existing.payload_ref, request_id=request_id)
                return existing

            observation = self._observer.capture_window(
                window_id,
                ScreenObservationRequest(timeout_seconds=timeout_seconds, max_bytes=max_bytes),
            )
            try:
                image_bytes = base64.b64decode(observation.image_base64, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise ValueError("screen observer returned invalid base64 image data") from exc
            if len(image_bytes) > max_bytes or not image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("selected-window capture is not a bounded PNG image")
            envelope = self._payloads.stage(
                data=image_bytes,
                direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
                media_type="image/png",
                source=source,
                destination=destination,
                request_id=request_id,
                sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
            )
            self._captures[key] = envelope
            return envelope
