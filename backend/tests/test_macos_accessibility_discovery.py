import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from agent.computer_use.macos_accessibility_observer import MacOSAccessibilityObserver


class MacOSAccessibilityDiscoveryTests(unittest.TestCase):
    def test_discovery_uses_existing_trusted_swift_ax_helper_and_bounded_request(self):
        manager = Mock()
        manager.run.return_value = SimpleNamespace(
            cancelled=False, timed_out=False, success=True,
            stdout=json.dumps({
                "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "complete", "truncation_reasons": [],
                "observed_at": "2026-11-10T12:00:00Z",
                "applications": [{
                    "application_id": "com.apple.TextEdit", "name": "TextEdit",
                    "windows": ["Notes"], "accessibility_status": "available",
                }],
            }),
            stderr="",
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            result = observer.discover_running_applications(timeout_seconds=7)
        self.assertEqual(result["applications"][0]["windows"], ["Notes"])
        executable, arguments, cwd, timeout = manager.run.call_args.args
        self.assertEqual(executable, "/usr/bin/swift")
        self.assertTrue(arguments[-1].endswith("macos_accessibility_observer.swift"))
        self.assertEqual(timeout, 7)
        payload = json.loads(manager.run.call_args.kwargs["input_data"])
        self.assertEqual(payload["scope"], "running_applications")
        self.assertEqual(payload["max_applications"], 100)
        self.assertEqual(payload["max_windows"], 100)

    def test_discovery_rejects_non_macos_and_unavailable_ax_trust(self):
        observer = MacOSAccessibilityObserver()
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Linux"):
            with self.assertRaisesRegex(RuntimeError, "only on macOS"):
                observer.discover_running_applications()
        manager = Mock()
        manager.run.return_value = SimpleNamespace(
            cancelled=False, timed_out=False, success=True,
            stdout=json.dumps({
                "schema_version": 3, "status": "unavailable", "applications": [],
                "background_applications": [], "helper_processes": [],
                "truncation_reasons": [], "observed_at": "now",
            }),
            stderr="",
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "trust is unavailable"):
                observer.discover_running_applications()

    def test_discovery_rejects_helper_output_over_byte_limit(self):
        manager = Mock()
        manager.run.return_value = SimpleNamespace(
            cancelled=False, timed_out=False, success=True,
            stdout=json.dumps({
                "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "complete", "truncation_reasons": [], "observed_at": "now",
                "applications": [], "padding": "x" * (61 * 1024),
            }),
            stderr="",
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "result byte bound"):
                observer.discover_running_applications()

    def test_helper_uses_ax_without_activation_media_or_input_apis(self):
        helper = Path(__file__).parents[1] / "agent" / "computer_use" / "macos_accessibility_observer.swift"
        source = helper.read_text(encoding="utf-8")
        start = source.index('request["scope"] as? String == "running_applications"')
        end = source.index("guard input.count <= 4096,", start)
        discovery = source[start:end]
        self.assertIn("NSWorkspace.shared.runningApplications", discovery)
        self.assertIn("activationPolicy", discovery)
        self.assertIn("var backgroundApplications", discovery)
        self.assertIn("var helperProcesses", discovery)
        self.assertIn("appendProcess(&backgroundApplications", discovery)
        self.assertIn("appendProcess(&helperProcesses", discovery)
        self.assertIn('"background_applications"', source)
        self.assertIn('"helper_processes"', source)
        self.assertIn("process_category_limit_reached", discovery)
        self.assertLess(discovery.index("if helperIdentity"), discovery.index("AXUIElementCreateApplication"))
        self.assertLess(discovery.index("if app.activationPolicy == .accessory"), discovery.index("AXUIElementCreateApplication"))
        self.assertNotIn("activationPolicy != .prohibited", discovery)
        self.assertIn("AXUIElementCreateApplication", discovery)
        self.assertIn('"AXWindows"', discovery)
        self.assertIn('"AXMinimized"', discovery)
        self.assertIn('"AXVisible"', discovery)
        self.assertIn('"truncation_reasons"', source)
        self.assertIn('"time_budget_exhausted"', discovery)
        self.assertIn('"accessibility_windows_unavailable"', discovery)
        self.assertIn('"windows_unavailable"', discovery)
        self.assertIn('"identity_unavailable"', discovery)
        self.assertIn('"accessibility_status"', discovery)
        self.assertIn("remainingSeconds(until: deadline)", discovery)
        for forbidden in ("activate(", "CGWindowList", "screencapture", "osascript", "AXUIElementPerformAction"):
            self.assertNotIn(forbidden, discovery)

    def test_discovery_rejects_control_characters_in_application_metadata(self):
        manager = Mock()
        manager.run.return_value = SimpleNamespace(
            cancelled=False, timed_out=False, success=True,
            stdout=json.dumps({
                "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "complete", "truncation_reasons": [], "observed_at": "now",
                "applications": [{
                    "application_id": "com.apple.TextEdit",
                    "name": "Text\nEdit",
                    "windows": [], "accessibility_status": "available",
                }],
            }),
            stderr="",
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "invalid application metadata"):
                observer.discover_running_applications()

    def test_discovery_accepts_per_app_status_and_missing_identity(self):
        manager = Mock()
        manager.run.return_value = SimpleNamespace(
            cancelled=False, timed_out=False, success=True,
            stdout=json.dumps({
                "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "truncated",
                "truncation_reasons": ["application_identity_unavailable", "accessibility_windows_unavailable"],
                "observed_at": "2026-11-10T12:00:00Z",
                "applications": [
                    {"application_id": None, "name": "Unknown Bundle", "windows": [], "accessibility_status": "identity_unavailable"},
                    {"application_id": "com.example.Blocked", "name": "Blocked", "windows": [], "accessibility_status": "windows_unavailable"},
                ],
            }), stderr="",
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            result = observer.discover_running_applications()
        self.assertIsNone(result["applications"][0]["application_id"])
        self.assertEqual(result["applications"][1]["accessibility_status"], "windows_unavailable")

    def test_discovery_rejects_invalid_per_app_status(self):
        manager = Mock()
        manager.run.return_value = SimpleNamespace(
            cancelled=False, timed_out=False, success=True,
            stdout=json.dumps({
                "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "complete", "truncation_reasons": [],
                "observed_at": "2026-11-10T12:00:00Z",
                "applications": [{
                    "application_id": "com.example.App", "name": "App", "windows": [],
                    "accessibility_status": "unknown",
                }],
            }), stderr="",
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "invalid application metadata"):
                observer.discover_running_applications()

    def test_discovery_rejects_invalid_truncation_reason_schema(self):
        manager = Mock()
        manager.run.return_value = SimpleNamespace(
            cancelled=False, timed_out=False, success=True,
            stdout=json.dumps({
                "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "truncated",
                "observed_at": "2026-11-10T12:00:00Z", "applications": [],
                "truncation_reasons": ["unknown_reason"],
            }),
            stderr="",
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "invalid result shape"):
                observer.discover_running_applications()

    def test_discovery_rejects_malformed_application_metadata(self):
        manager = Mock()
        manager.run.return_value = SimpleNamespace(
            cancelled=False, timed_out=False, success=True,
            stdout=json.dumps({
                "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "complete", "truncation_reasons": [], "observed_at": "now",
                "applications": [{
                    "application_id": "com.apple.TextEdit", "name": "TextEdit",
                    "windows": [42], "accessibility_status": "available",
                }],
            }),
            stderr="",
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "exceeded its window-title bounds"):
                observer.discover_running_applications()


if __name__ == "__main__":
    unittest.main()
