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
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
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

    def test_task_postcondition_uses_bounded_ax_helper_and_exact_process_instance(self):
        manager = Mock()
        payload = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "condition": "application_focused",
            "observed": True,
            "pid": 4321,
            "process_instance_id": "4321:1793872800000",
            "observed_at": "2026-11-15T12:00:00Z",
            "source_adapter_id": "macos.accessibility",
            "capability_id": "ui.accessibility",
            "capability_operation": "verify_application_state",
        }
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", json.dumps(payload), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            result = observer.capture_task_postcondition(
                request_id="request-task-1",
                application_id="com.apple.TextEdit",
                condition="application_focused",
                timeout_seconds=9,
            )

        self.assertEqual(result, payload)
        self.assertEqual(manager.run.call_args.args[0], "/usr/bin/swift")
        self.assertEqual(manager.run.call_args.args[3], 9)
        request = json.loads(manager.run.call_args.kwargs["input_data"])
        self.assertEqual(request, {
            "scope": "task_postcondition",
            "application_id": "com.apple.TextEdit",
            "condition": "application_focused",
            "timeout_seconds": 9,
        })

    def test_task_postcondition_unavailable_ax_trust_fails_closed(self):
        manager = Mock()
        payload = {
            "schema_version": 1,
            "status": "unavailable",
            "application_id": "com.apple.TextEdit",
            "condition": "application_running",
            "observed": None,
            "pid": None,
            "process_instance_id": None,
            "observed_at": "2026-11-15T12:00:00Z",
            "source_adapter_id": "macos.accessibility",
            "capability_id": "ui.accessibility",
            "capability_operation": "verify_application_state",
        }
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", json.dumps(payload), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            result = observer.capture_task_postcondition(
                request_id="request-task-1",
                application_id="com.apple.TextEdit",
                condition="application_running",
            )
        self.assertIsNone(result)

    def test_task_postcondition_cancellation_is_reported(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            False, "Process execution cancelled", "", "", -15, cancelled=True
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "cancelled"):
                observer.capture_task_postcondition(
                    request_id="request-task-1",
                    application_id="com.apple.TextEdit",
                    condition="application_running",
                )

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

    def test_title_only_electron_accessibility_tree_is_not_reported_complete(self):
        manager = Mock()
        output = json.loads(self._output())
        output.update({
            "window_id": "myagent",
            "text": "myagent\nmyagent",
            "elements": [
                {
                    "element_id": "window.0",
                    "role": "AXWindow",
                    "label": "myagent",
                    "value": "",
                    "enabled": True,
                    "focused": False,
                    "editable": False,
                    "bounds": None,
                },
                {
                    "element_id": "window.0.0",
                    "role": "AXGroup",
                    "label": "myagent",
                    "value": "",
                    "enabled": True,
                    "focused": False,
                    "editable": False,
                    "bounds": None,
                },
                {
                    "element_id": "window.0.1",
                    "role": "AXButton",
                    "label": "",
                    "value": "",
                    "enabled": True,
                    "focused": False,
                    "editable": False,
                    "bounds": None,
                },
            ],
        })
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", json.dumps(output), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            result = observer.observe(application_id="com.apple.TextEdit")

        self.assertEqual(result["status"], "unsupported")
        self.assertEqual(result["text"], "")
        self.assertEqual(result["elements"], [])
        self.assertEqual(result["window_id"], "myagent")
        self.assertEqual(result["process_id"], 4321)

    def test_task_postcondition_helper_is_read_only_and_checks_process_instance(self):
        helper = (
            Path(__file__).parents[1]
            / "agent" / "computer_use" / "macos_accessibility_observer.swift"
        ).read_text(encoding="utf-8")
        self.assertIn('"task_postcondition"', helper)
        self.assertIn("NSWorkspace.shared.frontmostApplication", helper)
        self.assertIn("AXUIElementCreateApplication", helper)
        self.assertIn("AXUIElementGetPid(appElement, &accessibilityProcessID)", helper)
        self.assertIn("AXUIElementGetPid(", helper)
        self.assertIn("focusedWindowProcessID == application.processIdentifier", helper)
        self.assertIn("current.launchDate == launchDate", helper)
        self.assertNotIn("activate(options:", helper)
        self.assertNotIn("AXUIElementSetAttributeValue", helper)

    def test_observer_does_not_enable_or_mutate_target_accessibility_state(self):
        helper = (
            Path(__file__).parents[1]
            / "agent" / "computer_use" / "macos_accessibility_observer.swift"
        ).read_text(encoding="utf-8")
        self.assertNotIn("AXUIElementSetAttributeValue", helper)
        self.assertNotIn("AXManualAccessibility", helper)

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
            "process_id": None,
            "process_instance_id": None,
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

    def test_swift_helper_revalidates_application_focused_window_without_frontmost_requirement(self):
        helper = (
            Path(__file__).parents[1]
            / "agent" / "computer_use" / "macos_accessibility_observer.swift"
        ).read_text(encoding="utf-8")
        self.assertIn("kAXFocusedWindowAttribute", helper)
        observation_start = helper.index("// Read the target application's own focused window")
        observation_end = helper.index("let selected =", observation_start)
        self.assertNotIn("frontmostApplication", helper[observation_start:observation_end])
        self.assertIn("CFEqual($0, focusedWindow)", helper)
        self.assertIn("focusedWindowAfterRaw", helper)
        self.assertIn("CFEqual(unsafeBitCast(focusedWindowAfterRaw, to: AXUIElement.self), focusedWindow)", helper)
        self.assertIn("stableIDMatches.count == 1", helper)
        self.assertIn("AXPosition", helper)
        self.assertIn("AXSize", helper)
        self.assertIn("AXUIElementIsAttributeSettable", helper)
        self.assertIn('"editable": editable', helper)
        self.assertIn('func valueAttribute(_ element: AXUIElement, _ role: String, _ limit: Int)', helper)
        self.assertIn('if role == "AXCheckBox"', helper)
        self.assertIn('valueAttribute(node, role, 4096)', helper)
        self.assertIn('"bounds": bounds', helper)
        self.assertIn('"process_id": processID', helper)
        self.assertIn('"process_instance_id": processInstanceID', helper)
        self.assertIn('identifierCounts[identifier] == 1', helper)
        self.assertIn('elements[index]["identity_stable"] = true', helper)

    def test_swift_helper_does_not_report_ax_child_query_failures_as_complete(self):
        helper = (
            Path(__file__).parents[1]
            / "agent" / "computer_use" / "macos_accessibility_observer.swift"
        ).read_text(encoding="utf-8")
        self.assertIn("let childrenStatus = AXUIElementCopyAttributeValue(", helper)
        self.assertIn("if childrenStatus == .noValue", helper)
        self.assertIn("guard childrenStatus == .success,", helper)
        self.assertIn("truncated = true", helper)
        self.assertIn("incorrectly report a partially traversed UI tree as complete", helper)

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
                "process_id": None, "process_instance_id": None,
                "text": "", "elements": [],
            }), "", 0
        )
        observer = MacOSAccessibilityObserver(manager)
        with patch("agent.computer_use.macos_accessibility_observer.platform.system", return_value="Darwin"):
            with self.assertRaisesRegex(RuntimeError, "mismatched application"):
                observer.observe(application_id="com.apple.TextEdit")



class MacOSAccessibilityObserverFreshnessTests(unittest.TestCase):
    def setUp(self):
        self.observer = MacOSAccessibilityObserver()
        self.binding = type("Binding", (), {
            "request_id": "request-1",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "element_id": "save-button",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "ax_identifier": "save-button",
            "role": "AXButton",
            "label": "Save",
        })()
        self.element = {
            "element_id": "save-button",
            "ax_identifier": "save-button",
            "identity_stable": True,
            "role": "AXButton",
            "label": "Save",
            "enabled": True,
            "focused": False,
            "editable": False,
            "bounds": {"x": 10, "y": 20, "width": 100, "height": 40},
        }
        self.current = {
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "elements": [self.element],
        }

    def test_revalidation_returns_exact_unique_live_element(self):
        with patch.object(self.observer, "observe", return_value=self.current):
            self.assertEqual(self.observer.revalidate_target(self.binding), self.element)

    def test_revalidation_rejects_process_restart_and_window_change(self):
        restarted = dict(self.current, process_id=4322, process_instance_id="4322:1793872800001")
        with patch.object(self.observer, "observe", return_value=restarted):
            self.assertIsNone(self.observer.revalidate_target(self.binding))
        changed_window = dict(self.current, window_id="Other")
        with patch.object(self.observer, "observe", return_value=changed_window):
            self.assertIsNone(self.observer.revalidate_target(self.binding))

    def test_revalidation_accepts_unique_focused_text_path_without_ax_identifier(self):
        binding = type("Binding", (), {
            "request_id": "request-1",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "element_id": "window.0.1.2",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "ax_identifier": None,
            "role": "AXTextArea",
            "label": "",
        })()
        element = {
            "element_id": "window.0.1.2",
            "ax_identifier": None,
            "identity_stable": False,
            "role": "AXTextArea",
            "label": "",
            "enabled": True,
            "focused": True,
            "editable": True,
            "bounds": None,
        }
        current = dict(self.current, elements=[element])
        with patch.object(self.observer, "observe", return_value=current):
            self.assertEqual(self.observer.revalidate_target(binding), element)

        ambiguous = dict(current, elements=[
            element,
            dict(element, element_id="window.0.1.3"),
        ])
        with patch.object(self.observer, "observe", return_value=ambiguous):
            self.assertIsNone(self.observer.revalidate_target(binding))

        unfocused = dict(current, elements=[dict(element, focused=False)])
        with patch.object(self.observer, "observe", return_value=unfocused):
            self.assertIsNone(self.observer.revalidate_target(binding))

    def test_revalidation_rejects_missing_duplicate_or_changed_element(self):
        with patch.object(self.observer, "observe", return_value=dict(self.current, elements=[])):
            self.assertIsNone(self.observer.revalidate_target(self.binding))
        with patch.object(self.observer, "observe", return_value=dict(self.current, elements=[self.element, dict(self.element)])):
            self.assertIsNone(self.observer.revalidate_target(self.binding))
        changed = dict(self.element, role="AXTextField")
        with patch.object(self.observer, "observe", return_value=dict(self.current, elements=[changed])):
            self.assertIsNone(self.observer.revalidate_target(self.binding))
        changed_label = dict(self.element, label="Different control")
        with patch.object(self.observer, "observe", return_value=dict(self.current, elements=[changed_label])):
            self.assertIsNone(self.observer.revalidate_target(self.binding))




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
