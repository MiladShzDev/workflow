import unittest
from unittest.mock import patch

from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction


class MacOSComputerAdapterTests(unittest.TestCase):
    def test_non_macos_host_fails_closed(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Linux"):
            self.assertFalse(adapter.supports(ComputerUseAction.LAUNCH_APPLICATION))
            result = adapter.execute(
                ComputerUseAction.LAUNCH_APPLICATION,
                {"application": "Calculator"},
                5,
            )
        self.assertFalse(result.success)

    def test_unsupported_ui_action_is_rejected(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(ComputerUseAction.DOUBLE_CLICK, {"x": 1, "y": 2}, 5)
        self.assertFalse(result.success)
        self.assertIn("not implemented", result.message)

    def test_missing_application_is_rejected(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(ComputerUseAction.LAUNCH_APPLICATION, {}, 5)
        self.assertFalse(result.success)
        self.assertIn("required", result.message)

    def test_launch_uses_argument_vector_without_shell(self):
        adapter = MacOSComputerAdapter()
        completed = type("Completed", (), {"returncode": 0, "stdout": "", "stderr": ""})()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.subprocess.run", return_value=completed
        ) as run:
            result = adapter.execute(
                ComputerUseAction.LAUNCH_APPLICATION,
                {"application": "Visual Studio Code"},
                5,
            )
        self.assertTrue(result.success)
        run.assert_called_once_with(
            ["open", "-a", "Visual Studio Code"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )

    def test_read_screen_uses_observation_boundary(self):
        adapter = MacOSComputerAdapter()
        observation = type("Observation", (), {"mime_type": "image/png", "image_base64": "encoded"})()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSScreenObservationAdapter.capture", return_value=observation
        ) as capture:
            result = adapter.execute(ComputerUseAction.READ_SCREEN, {}, 7)
        self.assertTrue(result.success)
        self.assertEqual(result.data["mime_type"], "image/png")
        self.assertEqual(result.data["image_base64"], "encoded")
        request = capture.call_args.args[0]
        self.assertEqual(request.timeout_seconds, 7)

if __name__ == "__main__":
    unittest.main()
