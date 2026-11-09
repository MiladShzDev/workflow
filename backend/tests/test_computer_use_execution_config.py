import os
import unittest
from unittest.mock import patch

from agent.computer_use.execution_config import computer_use_execution_enabled


class ComputerUseExecutionConfigTests(unittest.TestCase):
    def test_execution_is_enabled_by_default_on_macos(self):
        self.assertTrue(computer_use_execution_enabled(platform_name="darwin"))

    def test_environment_variables_do_not_disable_macos_execution(self):
        for value in ("", "false", "0", "no"):
            with self.subTest(value=value):
                with patch.dict(os.environ, {"MYAGENT_COMPUTER_USE_EXECUTION_ENABLED": value}):
                    self.assertTrue(computer_use_execution_enabled(platform_name="darwin"))

    def test_execution_is_unavailable_on_non_macos_platforms(self):
        for platform_name in ("linux", "win32", "freebsd"):
            with self.subTest(platform=platform_name):
                self.assertFalse(computer_use_execution_enabled(platform_name=platform_name))
