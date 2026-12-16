import importlib.util
import unittest


class RetiredScreenObservationTests(unittest.TestCase):
    def test_image_observation_modules_remain_retired(self):
        self.assertIsNone(
            importlib.util.find_spec("agent.computer_use.screen_observation")
        )
        self.assertIsNone(
            importlib.util.find_spec("agent.computer_use.macos_screen_observation")
        )


if __name__ == "__main__":
    unittest.main()
