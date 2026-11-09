import os
import unittest
from unittest.mock import patch

from agent.computer_use.execution_config import computer_use_execution_enabled


class ComputerUseExecutionConfigTests(unittest.TestCase):
    def test_execution_is_disabled_by_default_on_every_platform(self):
        with patch.dict(os.environ, {}, clear=True):
            for platform_name in ('darwin', 'linux', 'win32', 'freebsd'):
                with self.subTest(platform=platform_name):
                    self.assertFalse(
                        computer_use_execution_enabled(platform_name=platform_name)
                    )

    def test_exact_local_operator_opt_in_enables_only_macos(self):
        with patch.dict(os.environ, {'MYAGENT_COMPUTER_USE_EXECUTION_ENABLED': 'true'}):
            self.assertTrue(computer_use_execution_enabled(platform_name='darwin'))
            for platform_name in ('linux', 'win32', 'freebsd'):
                with self.subTest(platform=platform_name):
                    self.assertFalse(
                        computer_use_execution_enabled(platform_name=platform_name)
                    )

    def test_malformed_or_noncanonical_opt_in_values_fail_closed(self):
        for value in ('', 'false', '0', 'no', 'TRUE', 'True', '1', ' true ', 'yes'):
            with self.subTest(value=value):
                with patch.dict(
                    os.environ,
                    {'MYAGENT_COMPUTER_USE_EXECUTION_ENABLED': value},
                ):
                    self.assertFalse(
                        computer_use_execution_enabled(platform_name='darwin')
                    )
