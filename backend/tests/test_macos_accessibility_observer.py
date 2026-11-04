import json
import os
import platform
import subprocess
import time
import unittest
from unittest.mock import Mock, patch

from agent.computer_use.macos_accessibility_observer import MacOSAccessibilityObserver
from agent.process_manager import ProcessResult


class MacOSAccessibilityObserverTests(unittest.TestCase):
    def _output(self):
        return json.dumps({
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "observed_at": "2026-11-04T12:00:00Z",
            "text": "Hello",
            "elements": [{
                "element_id": "field-1",
                "role": "AXTextField",
                "label": "Document",
                "value": "Hello",
                "enabled": True,
                "focused": False,
            }],
        })

    def test_observe_returns_bounded_textual_accessibility_payload(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", self._output(), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            result = observer.observe(application_id="com.apple.TextEdit", window_id="Document", timeout_seconds=8)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["text"], "Hello")
        self.assertEqual(result["elements"][0]["value"], "Hello")
        self.assertNotIn("image", result)
        self.assertNotIn("screenshot", result)
        self.assertEqual(manager.run.call_args.args[0], "/usr/bin/swift")
        self.assertEqual(manager.run.call_args.args[3], 8)
        payload = json.loads(manager.run.call_args.kwargs["input_data"])
        self.assertEqual(payload["application_id"], "com.apple.TextEdit")

    def test_non_macos_host_fails_closed(self):
        observer = MacOSAccessibilityObserver()
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Linux"):
            with self.assertRaisesRegex(RuntimeError, "only on macOS"):
                observer.observe(application_id="com.apple.TextEdit")

    def test_cancelled_helper_is_reported(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            False, "Process execution cancelled", "", "", -15, cancelled=True
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "cancelled"):
                observer.observe(application_id="com.apple.TextEdit")

    def test_timed_out_helper_is_reported(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            False, "Process timed out", "", "", -9, timed_out=True
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "timed out"):
                observer.observe(application_id="com.apple.TextEdit")

    def test_invalid_or_mismatched_result_is_rejected(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully",
            json.dumps({
                "status": "complete", "application_id": "com.other.App",
                "window_id": None, "observed_at": "2026-11-04T12:00:00Z",
                "text": "", "elements": [],
            }), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "mismatched application"):
                observer.observe(application_id="com.apple.TextEdit")


@unittest.skipUnless(
    os.environ.get("MYAGENT_REAL_ACCESSIBILITY_OBSERVATION") == "1",
    "set MYAGENT_REAL_ACCESSIBILITY_OBSERVATION=1 to run the real macOS Accessibility smoke test",
)
class MacOSAccessibilityRealSmokeTests(unittest.TestCase):
    @unittest.skipUnless(platform.system() == "Darwin", "requires macOS")
    def test_textedit_accessibility_observation_returns_text_only_metadata(self):
        subprocess.run(
            ["open", "-a", "TextEdit"],
            check=True,
            capture_output=True,
            timeout=10,
            shell=False,
        )
        time.sleep(1)
        result = MacOSAccessibilityObserver().observe(
            application_id="com.apple.TextEdit",
            timeout_seconds=15,
        )
        self.assertIn(result["status"], {"complete", "truncated"})
        self.assertGreater(len(result["elements"]), 0)
        self.assertNotIn("image_base64", result)
        self.assertNotIn("screenshot", result)
