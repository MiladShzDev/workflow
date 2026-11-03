import base64
import platform
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.macos_screen_observer import MacOSScreenObserver


PNG = b"\x89PNG\r\n\x1a\n" + b"valid-image-data"


class MacOSScreenObserverTests(unittest.TestCase):
    def test_non_macos_is_rejected(self):
        with patch.object(platform, "system", return_value="Linux"):
            with self.assertRaisesRegex(RuntimeError, "only on macOS"):
                MacOSScreenObserver().capture_png_base64(1)

    def test_capture_uses_argument_vector_and_cleans_file(self):
        captured = {}
        def fake_run(command, **kwargs):
            captured["command"] = command
            Path(command[-1]).write_bytes(PNG)
            return type("Completed", (), {"returncode": 0, "stderr": "", "stdout": ""})()
        with patch.object(platform, "system", return_value="Darwin"), patch(
            "agent.computer_use.macos_screen_observer.subprocess.run", side_effect=fake_run
        ):
            result = MacOSScreenObserver().capture_png_base64(2)
        self.assertEqual(captured["command"][:3], ["screencapture", "-x", "-t"])
        self.assertEqual(result, base64.b64encode(PNG).decode("ascii"))
        self.assertFalse(Path(captured["command"][-1]).exists())

    def test_selected_window_capture_uses_numeric_coregraphics_id(self):
        captured = {}
        def fake_run(command, **kwargs):
            captured["command"] = command
            Path(command[-1]).write_bytes(PNG)
            return type("Completed", (), {"returncode": 0, "stderr": "", "stdout": ""})()
        with patch.object(platform, "system", return_value="Darwin"), patch(
            "agent.computer_use.macos_screen_observer.subprocess.run", side_effect=fake_run
        ):
            result = MacOSScreenObserver().capture_window_png_base64("9876", 2)
        self.assertEqual(captured["command"][0:6], ["screencapture", "-x", "-t", "png", "-l", "9876"])
        self.assertEqual(result, base64.b64encode(PNG).decode("ascii"))
        self.assertFalse(Path(captured["command"][-1]).exists())

    def test_invalid_window_id_is_rejected_before_process_spawn(self):
        with patch.object(platform, "system", return_value="Darwin"), patch(
            "agent.computer_use.macos_screen_observer.subprocess.run"
        ) as run:
            with self.assertRaises(ValueError):
                MacOSScreenObserver().capture_window_png_base64("123; open -a Finder", 2)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
