import base64
import platform
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.macos_screen_observer import MacOSScreenObserver


class MacOSScreenObserverTests(unittest.TestCase):
    def test_non_macos_is_rejected(self):
        with patch.object(platform, "system", return_value="Linux"):
            with self.assertRaisesRegex(RuntimeError, "only on macOS"):
                MacOSScreenObserver().capture_png_base64(1)

    def test_capture_uses_argument_vector_and_cleans_file(self):
        captured = {}

        def fake_run(command, **kwargs):
            captured["command"] = command
            Path(command[-1]).write_bytes(b"png")
            return type("Completed", (), {"returncode": 0, "stderr": "", "stdout": ""})()

        with patch.object(platform, "system", return_value="Darwin"), patch(
            "agent.computer_use.macos_screen_observer.subprocess.run", side_effect=fake_run
        ):
            result = MacOSScreenObserver().capture_png_base64(2)

        self.assertEqual(captured["command"][:3], ["screencapture", "-x", "-t"])
        self.assertEqual(result, base64.b64encode(b"png").decode("ascii"))
        self.assertFalse(Path(captured["command"][-1]).exists())


if __name__ == "__main__":
    unittest.main()
