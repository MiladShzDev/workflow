import json
from pathlib import Path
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
            "schema_version": 1,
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
                "editable": True,
                "bounds": {"x": 10.0, "y": 20.0, "width": 300.0, "height": 40.0},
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
        self.assertTrue(result["elements"][0]["editable"])
        self.assertEqual(result["elements"][0]["bounds"]["width"], 300.0)
        self.assertNotIn("image", result)
        self.assertNotIn("screenshot", result)
        self.assertEqual(manager.run.call_args.args[0], "/usr/bin/swift")
        self.assertEqual(manager.run.call_args.args[3], 8)
        payload = json.loads(manager.run.call_args.kwargs["input_data"])
        self.assertEqual(payload["application_id"], "com.apple.TextEdit")

    def test_observe_without_requested_window_returns_focused_window_identity(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", self._output(), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            result = observer.observe(application_id="com.apple.TextEdit")
        self.assertEqual(result["window_id"], "Document")
        payload = json.loads(manager.run.call_args.kwargs["input_data"])
        self.assertIsNone(payload["window_id"])

    def test_observe_rejects_missing_focused_window_identity(self):
        manager = Mock()
        output = json.loads(self._output())
        output["window_id"] = None
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", json.dumps(output), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "unique focused window"):
                observer.observe(application_id="com.apple.TextEdit")

    def test_unavailable_without_focused_window_remains_an_unavailable_result(self):
        manager = Mock()
        output = {
            "schema_version": 1,
            "status": "unavailable",
            "application_id": "com.apple.TextEdit",
            "window_id": None,
            "observed_at": "2026-11-05T12:00:00Z",
            "text": "",
            "elements": [],
        }
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", json.dumps(output), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            result = observer.observe(application_id="com.apple.TextEdit")
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["window_id"])
        self.assertEqual(result["elements"], [])

    def test_observe_rejects_requested_window_when_helper_reports_another_focus(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", self._output(), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "mismatched focused window"):
                observer.observe(application_id="com.apple.TextEdit", window_id="Another Document")

    def test_swift_helper_requires_frontmost_focused_window_and_rechecks_after_read(self):
        helper = (
            Path(__file__).parents[1]
            / "agent" / "computer_use" / "macos_accessibility_observer.swift"
        ).read_text(encoding="utf-8")
        self.assertIn("kAXFocusedWindowAttribute", helper)
        self.assertIn("NSWorkspace.shared.frontmostApplication?.processIdentifier == runningApp.processIdentifier", helper)
        self.assertIn("CFEqual($0, focusedWindow)", helper)
        self.assertIn("focusedWindowAfterRaw", helper)
        self.assertIn("CFEqual(unsafeBitCast(focusedWindowAfterRaw, to: AXUIElement.self), focusedWindow)", helper)
        self.assertIn("stableIDMatches.count == 1", helper)
        self.assertIn("AXPosition", helper)
        self.assertIn("AXSize", helper)
        self.assertIn("AXUIElementIsAttributeSettable", helper)
        self.assertIn('"editable": editable', helper)
        self.assertIn('"bounds": bounds', helper)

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
                "schema_version": 1, "status": "complete", "application_id": "com.other.App",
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
