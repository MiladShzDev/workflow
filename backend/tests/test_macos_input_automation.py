import unittest
from unittest.mock import patch

from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction


class MacOSInputAutomationTests(unittest.TestCase):
    def setUp(self):
        self.adapter = MacOSComputerAdapter()

    @patch("agent.computer_use.macos_adapter.platform.system", return_value="Linux")
    def test_non_macos_fails_closed(self, _system):
        result = self.adapter.execute(ComputerUseAction.CLICK, {"x": 1, "y": 2}, 5)
        self.assertFalse(result.success)

    @patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin")
    def test_click_rejects_invalid_coordinates(self, _system):
        result = self.adapter.execute(ComputerUseAction.CLICK, {"x": -1, "y": 2}, 5)
        self.assertFalse(result.success)

    @patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin")
    def test_type_text_rejects_oversized_input(self, _system):
        result = self.adapter.execute(ComputerUseAction.TYPE_TEXT, {"text": "x" * 4097}, 5)
        self.assertFalse(result.success)

    @patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin")
    def test_press_key_rejects_unknown_key(self, _system):
        result = self.adapter.execute(ComputerUseAction.PRESS_KEY, {"key": "command"}, 5)
        self.assertFalse(result.success)

    @patch("agent.computer_use.macos_adapter.subprocess.run")
    @patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin")
    def test_click_uses_osascript_without_shell(self, _system, run):
        run.return_value.returncode = 0
        run.return_value.stdout = "12345\n"
        parameters = {
            "x": 10,
            "y": 20,
            "target_application": "Finder",
            "observation_ref": "o" * 43,
            "application_id": "com.apple.finder",
            "window_id": "Desktop",
            "element_id": "icon-1",
            "process_id": 12345,
            "process_instance_id": "12345:1793872800000",
        }
        with patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id",
            return_value="request-1",
        ), patch.object(self.adapter, "revalidate_observation_target", return_value=True):
            result = self.adapter.execute(ComputerUseAction.CLICK, parameters, 5)
        self.assertTrue(result.success)
        args, kwargs = run.call_args
        self.assertEqual(args[0][0], "osascript")
        self.assertFalse(kwargs["shell"] if "shell" in kwargs else False)
        self.assertEqual(kwargs["timeout"], 5)


if __name__ == "__main__":
    unittest.main()
