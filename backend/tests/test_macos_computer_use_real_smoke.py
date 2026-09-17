import base64
import os
import platform
import time
import unittest

from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction


@unittest.skipUnless(
    os.environ.get("MYAGENT_REAL_COMPUTER_USE") == "1",
    "set MYAGENT_REAL_COMPUTER_USE=1 to run the real macOS Computer Use smoke test",
)
class MacOSComputerUseRealSmokeTests(unittest.TestCase):
    """Opt-in smoke coverage for real macOS Computer Use OS boundaries."""

    @classmethod
    def setUpClass(cls):
        if platform.system() != "Darwin":
            raise unittest.SkipTest("real Computer Use smoke test requires macOS")
        cls.adapter = MacOSComputerAdapter()
        cls.application = "Calculator"
        cls.timeout_seconds = 15
        cls.application_started = False

    def test_real_screen_and_application_lifecycle(self):
        launch = self.adapter.execute(
            ComputerUseAction.LAUNCH_APPLICATION,
            {"application": self.application},
            self.timeout_seconds,
        )
        self.assertTrue(launch.success, launch.message)
        self.__class__.application_started = True

        try:
            time.sleep(1.0)

            focus = self.adapter.execute(
                ComputerUseAction.FOCUS_APPLICATION,
                {"application": self.application},
                self.timeout_seconds,
            )
            self.assertTrue(focus.success, focus.message)

            screen = self.adapter.execute(
                ComputerUseAction.READ_SCREEN,
                {},
                self.timeout_seconds,
            )
            self.assertTrue(screen.success, screen.message)
            image_base64 = screen.data.get("image_base64")
            self.assertIsInstance(image_base64, str)
            self.assertGreater(len(image_base64), 0)
            decoded = base64.b64decode(image_base64, validate=True)
            self.assertTrue(decoded.startswith(b"\\x89PNG\\r\\n\\x1a\\n"))

            key = self.adapter.execute(
                ComputerUseAction.PRESS_KEY,
                {"key": "escape"},
                self.timeout_seconds,
            )
            self.assertTrue(key.success, key.message)
        finally:
            close = self.adapter.execute(
                ComputerUseAction.CLOSE_APPLICATION,
                {"application": self.application},
                self.timeout_seconds,
            )
            if self.application_started:
                self.assertTrue(close.success, close.message)
                self.__class__.application_started = False


if __name__ == "__main__":
    unittest.main()
