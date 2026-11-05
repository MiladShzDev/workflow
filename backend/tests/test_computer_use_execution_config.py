import unittest

from agent.computer_use.execution_config import computer_use_execution_enabled


class ComputerUseExecutionConfigTests(unittest.TestCase):
    def test_execution_is_disabled_by_default_on_macos(self):
        self.assertFalse(computer_use_execution_enabled({}, platform_name="darwin"))

    def test_execution_requires_explicit_true_opt_in_on_macos(self):
        self.assertTrue(computer_use_execution_enabled(
            {"MYAGENT_COMPUTER_USE_EXECUTION_ENABLED": "true"},
            platform_name="darwin",
        ))
        self.assertTrue(computer_use_execution_enabled(
            {"MYAGENT_COMPUTER_USE_EXECUTION_ENABLED": " TRUE "},
            platform_name="darwin",
        ))

    def test_execution_opt_in_is_rejected_on_non_macos_platforms(self):
        for platform_name in ("linux", "win32", "freebsd"):
            with self.subTest(platform=platform_name):
                self.assertFalse(computer_use_execution_enabled(
                    {"MYAGENT_COMPUTER_USE_EXECUTION_ENABLED": "true"},
                    platform_name=platform_name,
                ))

    def test_truthy_looking_values_do_not_enable_execution(self):
        for value in ("1", "yes", "on", "enabled", "false", ""):
            with self.subTest(value=value):
                self.assertFalse(computer_use_execution_enabled(
                    {"MYAGENT_COMPUTER_USE_EXECUTION_ENABLED": value},
                    platform_name="darwin",
                ))
