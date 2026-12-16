import json
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from agent.computer_use import macos_tcc_preflight as preflight


class MacOSTCCPreflightTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "schema_version": 1,
            "pid": 123,
            "parent_pid": 45,
            "process_path": "/usr/bin/swift",
            "parent_process_path": "/backend/.venv/bin/python",
            "parent_bundle_identifier": None,
            "helper_script_path": str(preflight._HELPER),
            "accessibility_trusted": False,
            "prompt_requested": False,
            "automation_status": "not_checked",
        }
        self.swift_runtime = SimpleNamespace(is_file=lambda: True)

    def _runner(self, payload=None, returncode=0):
        output = json.dumps(self.payload if payload is None else payload)
        return lambda *args, **kwargs: SimpleNamespace(
            returncode=returncode, stdout=output, stderr=""
        )

    @patch.object(preflight.platform, "system", return_value="Darwin")
    def test_status_check_never_requests_permission_prompt(self, _platform):
        calls = []
        base_runner = self._runner()

        def runner(command, **kwargs):
            calls.append((command, kwargs))
            return base_runner(command, **kwargs)

        with patch.object(preflight, "_SWIFT", self.swift_runtime):
            result = preflight.inspect_macos_tcc(runner=runner)

        self.assertFalse(result.accessibility_trusted)
        self.assertFalse(result.prompt_requested)
        self.assertEqual(result.automation_status, "not_checked")
        self.assertNotIn("--request-accessibility", calls[0][0])
        self.assertFalse(calls[0][1]["shell"])

    @patch.object(preflight.platform, "system", return_value="Darwin")
    def test_permission_prompt_requires_explicit_opt_in(self, _platform):
        payload = dict(self.payload, prompt_requested=True)
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")

        with patch.object(preflight, "_SWIFT", self.swift_runtime):
            result = preflight.inspect_macos_tcc(
                request_accessibility_prompt=True, runner=runner
            )

        self.assertTrue(result.prompt_requested)
        self.assertIn("--request-accessibility", calls[0])

    @patch.object(preflight.platform, "system", return_value="Linux")
    def test_non_macos_host_is_rejected_without_running_helper(self, _platform):
        runner = Mock()
        with self.assertRaisesRegex(RuntimeError, "only on macOS"):
            preflight.inspect_macos_tcc(runner=runner)
        runner.assert_not_called()

    @patch.object(preflight.platform, "system", return_value="Darwin")
    def test_invalid_result_shape_fails_closed(self, _platform):
        payload = dict(self.payload)
        payload["unexpected"] = True
        with patch.object(preflight, "_SWIFT", self.swift_runtime):
            with self.assertRaisesRegex(RuntimeError, "invalid result shape"):
                preflight.inspect_macos_tcc(runner=self._runner(payload))

    @patch.object(preflight.platform, "system", return_value="Darwin")
    def test_boolean_schema_version_is_rejected(self, _platform):
        payload = dict(self.payload, schema_version=True)
        with patch.object(preflight, "_SWIFT", self.swift_runtime):
            with self.assertRaisesRegex(RuntimeError, "unsupported schema version"):
                preflight.inspect_macos_tcc(runner=self._runner(payload))

    @patch.object(preflight.platform, "system", return_value="Darwin")
    def test_missing_helper_process_path_fails_closed(self, _platform):
        payload = dict(self.payload, process_path=None)
        with patch.object(preflight, "_SWIFT", self.swift_runtime):
            with self.assertRaisesRegex(RuntimeError, "could not identify its helper process path"):
                preflight.inspect_macos_tcc(runner=self._runner(payload))

    @patch.object(preflight.platform, "system", return_value="Darwin")
    def test_prompt_mismatch_fails_closed(self, _platform):
        with patch.object(preflight, "_SWIFT", self.swift_runtime):
            with self.assertRaisesRegex(RuntimeError, "inconsistent permission metadata"):
                preflight.inspect_macos_tcc(
                    request_accessibility_prompt=True, runner=self._runner()
                )

    @patch.object(preflight.platform, "system", return_value="Darwin")
    def test_nonzero_helper_exit_is_not_reported_as_permission_denial(self, _platform):
        runner = lambda *args, **kwargs: SimpleNamespace(
            returncode=1, stdout="", stderr="private diagnostic"
        )
        with patch.object(preflight, "_SWIFT", self.swift_runtime):
            with self.assertRaisesRegex(RuntimeError, "helper failed"):
                preflight.inspect_macos_tcc(runner=runner)

    @patch.object(preflight.platform, "system", return_value="Darwin")
    def test_timeout_is_reported(self, _platform):
        def runner(*args, **kwargs):
            raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])
        with patch.object(preflight, "_SWIFT", self.swift_runtime):
            with self.assertRaisesRegex(RuntimeError, "timed out"):
                preflight.inspect_macos_tcc(runner=runner)


if __name__ == "__main__":
    unittest.main()
