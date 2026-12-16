import importlib.util
import unittest


class RetiredMacOSScreenObserverTests(unittest.TestCase):
    def test_screenshot_capture_module_remains_retired(self):
        self.assertIsNone(
            importlib.util.find_spec("agent.computer_use.macos_screen_observer")
        )


if __name__ == "__main__":
    unittest.main()
