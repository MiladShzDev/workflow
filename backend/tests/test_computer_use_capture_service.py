import base64
import tempfile
import unittest

from agent.computer_use.capture_service import ComputerUseCaptureService
from agent.computer_use.discovery import (
    ApplicationDescriptor, ComputerDiscoveryEngine, WindowDescriptor,
)
from agent.computer_use.payload_store import ComputerUsePayloadStore
from agent.computer_use.screen_observation import ScreenObservation


PNG = b"\x89PNG\r\n\x1a\n" + b"selected-window-image"


class _Discovery:
    platform = "test"

    def list_applications(self, request, limits, timeout_seconds):
        return (ApplicationDescriptor("com.example.Editor", "Editor", running=True),)

    def list_windows(self, request, limits, timeout_seconds):
        if request.application_id != "com.example.Editor":
            return ()
        return (WindowDescriptor("42", request.application_id, "Document"),)


class _Observer:
    def __init__(self):
        self.calls = []

    def capture_window(self, window_id, request):
        self.calls.append((window_id, request))
        return ScreenObservation("image/png", base64.b64encode(PNG).decode("ascii"))


class ComputerUseCaptureServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.payloads = ComputerUsePayloadStore(self.temp.name)
        self.observer = _Observer()
        self.service = ComputerUseCaptureService(
            discovery=ComputerDiscoveryEngine(_Discovery()),
            screen_observer=self.observer,
            payload_store=self.payloads,
        )

    def tearDown(self):
        self.payloads.close()
        self.temp.cleanup()

    def _capture(self, **overrides):
        args = {
            "application_id": "com.example.Editor",
            "window_id": "42",
            "request_id": "request-1",
            "provider_id": "provider-a",
            "model_id": "model-a",
            "idempotency_key": "capture-1",
        }
        args.update(overrides)
        return self.service.capture_window(**args)

    def test_capture_stages_only_currently_discovered_selected_window(self):
        envelope = self._capture()
        self.assertEqual(envelope.source, "screen:application:com.example.Editor:window:42")
        self.assertEqual(envelope.destination, self.payloads.provider_destination("provider-a", "model-a"))
        self.assertEqual(self.payloads.read(envelope.payload_ref, request_id="request-1"), PNG)
        self.assertEqual(len(self.observer.calls), 1)

    def test_unknown_window_is_rejected_without_capture(self):
        with self.assertRaises(LookupError):
            self._capture(window_id="999")
        self.assertEqual(self.observer.calls, [])

    def test_capture_idempotency_returns_same_payload_for_exact_retry(self):
        first = self._capture()
        second = self._capture()
        self.assertEqual(first.payload_ref, second.payload_ref)
        self.assertEqual(len(self.observer.calls), 1)

    def test_capture_idempotency_key_cannot_change_source_or_destination(self):
        self._capture()
        with self.assertRaises(ValueError):
            self._capture(model_id="model-b")
        self.assertEqual(len(self.observer.calls), 1)

    def test_non_png_observation_is_rejected(self):
        class BadObserver:
            def capture_window(self, window_id, request):
                return ScreenObservation("image/png", base64.b64encode(b"not-png-data").decode("ascii"))
        self.service = ComputerUseCaptureService(
            discovery=ComputerDiscoveryEngine(_Discovery()),
            screen_observer=BadObserver(),
            payload_store=self.payloads,
        )
        with self.assertRaises(ValueError):
            self._capture(idempotency_key="bad-png")


if __name__ == "__main__":
    unittest.main()
