import unittest
from unittest.mock import patch

from agent.computer_use.macos_screen_observation import MacOSScreenObservationAdapter
from agent.computer_use.screen_observation import (
    ScreenObservation,
    ScreenObservationEngine,
    ScreenObservationRequest,
)

class ScreenObservationTests(unittest.TestCase):
    def test_request_is_bounded(self):
        with self.assertRaises(ValueError):
            ScreenObservationRequest(timeout_seconds=31)
        with self.assertRaises(ValueError):
            ScreenObservationRequest(max_bytes=8 * 1024 * 1024 + 1)

    def test_malformed_request_is_rejected_by_engine(self):
        engine = ScreenObservationEngine(MacOSScreenObservationAdapter())
        with self.assertRaises(TypeError):
            engine.capture(object())

    def test_non_macos_fails_closed(self):
        adapter = MacOSScreenObservationAdapter()
        with patch("agent.computer_use.macos_screen_observation.platform.system", return_value="Linux"):
            with self.assertRaises(RuntimeError):
                adapter.capture(ScreenObservationRequest())

    def test_macos_adapter_delegates_bounded_request(self):
        adapter = MacOSScreenObservationAdapter()
        with patch("agent.computer_use.macos_screen_observation.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_screen_observation.MacOSScreenObserver.capture_png_base64",
            return_value="encoded",
        ) as capture:
            result = adapter.capture(ScreenObservationRequest(timeout_seconds=7, max_bytes=1024))
        self.assertEqual(result, ScreenObservation("image/png", "encoded"))
        capture.assert_called_once_with(timeout_seconds=7, max_bytes=1024)

    def test_observation_rejects_wrong_mime_type(self):
        with self.assertRaises(ValueError):
            ScreenObservation("text/plain", "encoded")

    def test_engine_preserves_adapter_result(self):
        class Adapter(MacOSScreenObservationAdapter):
            @property
            def platform(self):
                return "test"

            def capture(self, request):
                return ScreenObservation("image/png", "encoded")

        engine = ScreenObservationEngine(Adapter())
        self.assertEqual(engine.capture(ScreenObservationRequest()), ScreenObservation("image/png", "encoded"))

if __name__ == "__main__":
    unittest.main()
