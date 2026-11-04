import tempfile
import unittest

from agent.computer_use.capture_service import ComputerUseCaptureService
from agent.computer_use.discovery import (
    ApplicationDescriptor, ComputerDiscoveryEngine, WindowDescriptor,
)
from agent.computer_use.payload_store import ComputerUsePayloadStore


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
        raise AssertionError("screen observer must not be invoked")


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

    def test_screen_capture_fails_closed_before_observer_access(self):
        with self.assertRaisesRegex(ValueError, "screenshot capture is disabled"):
            self._capture()
        self.assertEqual(self.observer.calls, [])
        self.assertEqual(self.payloads._records, {})

    def test_discovery_metadata_remains_available_without_screen_capture(self):
        windows = self.service.list_windows("com.example.Editor")
        self.assertEqual([window.window_id for window in windows], ["42"])
        self.assertEqual(self.observer.calls, [])


if __name__ == "__main__":
    unittest.main()
