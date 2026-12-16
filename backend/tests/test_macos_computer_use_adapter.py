import json
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock, patch

from agent.computer_use.application_intent import replace_installed_application_catalog
from agent.computer_use.input import PointerKeyboardBoundary, PointerKeyboardRequest
from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import (
    ComputerUseAction,
    ComputerUseRequest,
    ComputerUseResult,
)
from agent.process_manager import ProcessManager, ProcessResult


class _RecordingAdapter:
    def __init__(self):
        self.calls = []

    def execute(self, request, timeout_seconds):
        self.calls.append((request, timeout_seconds))


class PointerKeyboardBoundaryTests(unittest.TestCase):
    def test_click_is_bounded_and_delegated_once(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        boundary.execute(PointerKeyboardRequest("click", {"x": 10, "y": 20, "target_application": "TextEdit", "expected_pid": 4321 }), 5)
        self.assertEqual(len(adapter.calls), 1)
        self.assertEqual(adapter.calls[0][1], 5)

    def test_invalid_coordinates_fail_closed(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaises(ValueError):
            boundary.execute(PointerKeyboardRequest("click", {"x": -1, "y": 2, "target_application": "TextEdit", "expected_pid": 4321 }), 5)
        self.assertEqual(adapter.calls, [])

    def test_text_is_bounded(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaises(ValueError):
            boundary.execute(PointerKeyboardRequest("type_text", {
                "text": "x" * 4097,
                "target_application": "TextEdit",
                "expected_pid": 4321,
                "expected_process_instance_id": "4321:1793872800000",
                "expected_window_id": "Document",
                "expected_element_id": "field-1",
                "expected_role": "AXTextArea",
                "expected_label": "",
                "expected_ax_identifier": "field-1",
            }), 5)
        self.assertEqual(adapter.calls, [])

    def test_key_allowlist_is_enforced(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaises(ValueError):
            boundary.execute(PointerKeyboardRequest("press_key", {"key": "command-q", "target_application": "TextEdit" }), 5)
        self.assertEqual(adapter.calls, [])

    def test_input_requires_an_explicit_target_application(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaisesRegex(ValueError, "target application"):
            boundary.execute(PointerKeyboardRequest("type_text", {"text": "hello"}), 5)
        self.assertEqual(adapter.calls, [])

    def test_target_application_rejects_control_characters(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaisesRegex(ValueError, "target application"):
            boundary.execute(
                PointerKeyboardRequest("click", {"x": 1, "y": 2, "target_application": "TextEdit\nquit", "expected_pid": 4321}),
                5,
            )
        self.assertEqual(adapter.calls, [])

    def test_timeout_is_bounded(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaises(ValueError):
            boundary.execute(PointerKeyboardRequest("click", {"x": 1, "y": 1, "target_application": "TextEdit", "expected_pid": 4321 }), 31)


class MacOSComputerAdapterInputTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(
            MacOSComputerAdapter,
            "revalidate_observation_target",
            return_value=True,
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def _text_target_metadata(self):
        return {
            "expected_window_id": "Document",
            "expected_element_id": "field-1",
            "expected_role": "AXTextArea",
            "expected_label": "",
            "expected_ax_identifier": "field-1",
        }

    def test_known_application_launch_uses_bundle_id_and_verifies_bundle_identity(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", "", "", 0
        )
        adapter = MacOSComputerAdapter(process_manager=manager)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter,
            "_verify_application_state",
            return_value=ComputerUseResult(True, "verified"),
        ) as verify:
            result = adapter.execute(
                ComputerUseAction.LAUNCH_APPLICATION,
                {"application": "com.apple.calculator"},
                5,
            )

        self.assertTrue(result.success)
        executable, arguments, cwd, timeout = manager.run.call_args.args
        self.assertEqual(executable, "open")
        self.assertEqual(arguments, ["-b", "com.apple.calculator"])
        self.assertEqual(cwd, Path.cwd())
        self.assertEqual(timeout, 5)
        verify.assert_called_once_with(
            ComputerUseAction.LAUNCH_APPLICATION,
            "com.apple.calculator",
            5,
            expected_pid=None,
            identity_property="bundle identifier",
        )

    def test_discovered_application_launch_uses_catalog_bundle_id(self):
        replace_installed_application_catalog(
            (("Example Editor", "com.example.editor"),)
        )
        self.addCleanup(replace_installed_application_catalog, ())
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", "", "", 0
        )
        adapter = MacOSComputerAdapter(process_manager=manager)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter,
            "_verify_application_state",
            return_value=ComputerUseResult(True, "verified"),
        ) as verify:
            result = adapter.execute(
                ComputerUseAction.LAUNCH_APPLICATION,
                {"application": "Example Editor"},
                5,
            )

        self.assertTrue(result.success)
        self.assertEqual(manager.run.call_args.args[0], "open")
        self.assertEqual(manager.run.call_args.args[1], ["-b", "com.example.editor"])
        verify.assert_called_once_with(
            ComputerUseAction.LAUNCH_APPLICATION,
            "com.example.editor",
            5,
            expected_pid=None,
            identity_property="bundle identifier",
        )

    def test_ambiguous_discovered_application_is_not_launched(self):
        replace_installed_application_catalog(
            (
                ("Duplicate Name", "com.example.first"),
                ("Duplicate Name", "com.example.second"),
            )
        )
        self.addCleanup(replace_installed_application_catalog, ())
        manager = Mock()
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.LAUNCH_APPLICATION,
                {"application": "Duplicate Name"},
                5,
            )

        self.assertFalse(result.success)
        manager.run.assert_not_called()

    def test_click_is_routed_through_input_boundary(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSPointerKeyboardAdapter.execute"
        ) as execute:
            execute.return_value = 4321
            result = adapter.execute(ComputerUseAction.CLICK, {"x": 12, "y": 34, "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"}, 5)
        self.assertTrue(result.success)
        execute.assert_called_once()

    def test_type_text_is_routed_through_input_boundary(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id",
            return_value="request-1",
        ), patch(
            "agent.computer_use.macos_adapter.MacOSPointerKeyboardAdapter.execute"
        ) as execute, patch.object(
            adapter,
            "_expected_text_target_parameters",
            return_value={
                "expected_window_id": "Document",
                "expected_element_id": "field-1",
                "expected_role": "AXTextArea",
                "expected_label": "",
                "expected_ax_identifier": "field-1",
            },
        ):
            execute.return_value = 4321
            result = adapter.execute(ComputerUseAction.TYPE_TEXT, {
                "text": "hello",
                "target_application": "TextEdit",
                "process_id": 4321,
                "process_instance_id": "4321:1793872800000",
                "element_id": "field-1",
            }, 5)
        self.assertFalse(result.success)
        self.assertEqual(result.data["verification"]["status"], "dispatch_unverified")
        self.assertIn("separate OBSERVE_UI_TEXT proposal", result.message)
        execute.assert_called_once()


    def test_input_helper_pid_must_match_approved_observation_process(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", "9999\n", "", 0
        )
        adapter = MacOSComputerAdapter(process_manager=manager)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter, "revalidate_observation_target", return_value=True
        ):
            result = adapter.execute(
                ComputerUseAction.CLICK,
                {
                    "x": 12, "y": 34, "target_application": "TextEdit",
                    "process_id": 4321,
                },
                5,
            )
        self.assertFalse(result.success)
        self.assertEqual(result.data["verification"]["status"], "target_process_changed")

    def test_press_key_is_routed_through_input_boundary(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSPointerKeyboardAdapter.execute"
        ) as execute:
            execute.return_value = 4321
            result = adapter.execute(ComputerUseAction.PRESS_KEY, {"key": "return", "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"}, 5)
        self.assertTrue(result.success)
        execute.assert_called_once()

    def test_macos_input_uses_non_shell_osascript(self):
        adapter = MacOSComputerAdapter()
        completed = type("Completed", (), {"returncode": 0, "stdout": "4321\n", "stderr": ""})()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.subprocess.run", return_value=completed
        ) as run:
            result = adapter.execute(ComputerUseAction.CLICK, {"x": 1, "y": 2, "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"}, 5)
        self.assertTrue(result.success)
        self.assertEqual(run.call_args.args[0][:2], ["osascript", "-e"])
        self.assertFalse(run.call_args.kwargs["shell"])
        script = run.call_args.args[0][2]
        self.assertIn('whose name is "TextEdit"', script)
        self.assertIn("frontmost of targetProcess", script)
        self.assertIn("if targetPid is not 4321 then error", script)
        self.assertIn("tell targetProcess to click at {1, 2}", script)
        self.assertEqual(result.data["verification"]["target_pid"], 4321)

    def test_non_frontmost_target_fails_closed(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            False, "Process failed", "", "Target application is not frontmost", 1
        )
        adapter = MacOSComputerAdapter(process_manager=manager)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter,
            "_expected_text_target_parameters",
            return_value=self._text_target_metadata(),
        ):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": "must not reach Terminal", "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"},
                5,
            )
        self.assertFalse(result.success)
        self.assertIn("not frontmost", result.message)

    def test_missing_target_pid_fails_closed(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(True, "Process completed successfully", "", "", 0)
        adapter = MacOSComputerAdapter(process_manager=manager)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter,
            "_expected_text_target_parameters",
            return_value=self._text_target_metadata(),
        ):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": "hello", "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"},
                5,
            )
        self.assertFalse(result.success)
        self.assertIn("did not confirm target and payload length", result.message)

    def test_type_text_uses_managed_layout_independent_unicode_helper(self):
        text = "سلام 👋 e\u0301"
        expected_units = len(text.encode("utf-16-le")) // 2
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True,
            "Process completed successfully",
            f"4321:{expected_units}\n",
            "",
            0,
        )
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id",
            return_value="request-1",
        ), patch.object(adapter, "revalidate_observation_target", return_value=True), patch.object(
            adapter,
            "_expected_text_target_parameters",
            return_value={
                "expected_window_id": "Document",
                "expected_element_id": "field-1",
                "expected_role": "AXTextArea",
                "expected_label": "",
                "expected_ax_identifier": "field-1",
            },
        ):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": text, "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"},
                5,
            )

        self.assertFalse(result.success)
        self.assertEqual(result.data["verification"]["status"], "dispatch_unverified")
        self.assertIn("document content was not read back", result.data["verification"]["claim"])
        manager.run.assert_called_once()
        executable, arguments, cwd, timeout = manager.run.call_args.args
        self.assertEqual(executable, "/usr/bin/swift")
        helper_path = str(
            Path(__file__).parents[1]
            / "agent"
            / "computer_use"
            / "macos_unicode_input.swift"
        )
        self.assertEqual(arguments, [helper_path])
        self.assertNotIn(text, arguments)
        self.assertEqual(cwd, Path.cwd())
        self.assertEqual(timeout, 5)
        payload = manager.run.call_args.kwargs["input_data"].decode("utf-8")
        self.assertIn('"target_application":"TextEdit"', payload)
        self.assertIn(text, payload)
        self.assertEqual(json.loads(payload)["expected_process_id"], 4321)
        self.assertEqual(
            json.loads(payload)["expected_process_instance_id"],
            "4321:1793872800000",
        )
        self.assertEqual(json.loads(payload)["expected_window_id"], "Document")
        self.assertEqual(json.loads(payload)["expected_element_id"], "field-1")
        self.assertEqual(json.loads(payload)["expected_role"], "AXTextArea")
        self.assertEqual(json.loads(payload)["expected_label"], "")
        self.assertEqual(json.loads(payload)["expected_ax_identifier"], "field-1")
        self.assertEqual(result.data["verification"]["target_pid"], 4321)
        self.assertEqual(
            result.data["verification"]["method"],
            "system_events_frontmost_check_coregraphics_unicode_event",
        )
        self.assertEqual(
            result.data["verification"]["method"],
            "system_events_frontmost_check_coregraphics_unicode_event",
        )

    def test_unicode_helper_uses_current_swift_instance_api(self):
        helper_path = (
            Path(__file__).parents[1]
            / "agent"
            / "computer_use"
            / "macos_unicode_input.swift"
        )
        source = helper_path.read_text(encoding="utf-8")

        self.assertIn(
            "keyDown.keyboardSetUnicodeString(",
            source,
        )
        self.assertIn("AXUIElementCopyAttributeValue(", source)
        self.assertIn("kAXFocusedUIElementAttribute", source)
        self.assertIn("AXUIElementIsAttributeSettable(", source)
        self.assertIn("target_application_focused_element_is_not_editable", source)
        self.assertIn("CFGetTypeID(focusedElementRaw) == AXUIElementGetTypeID()", source)
        self.assertIn("unsafeBitCast(focusedElementRaw, to: AXUIElement.self)", source)
        self.assertIn("stringLength: buffer.count", source)
        self.assertIn("unicodeString: buffer.baseAddress!", source)
        self.assertIn("expected_process_instance_id", source)
        self.assertIn("actualProcessInstanceID == expectedProcessInstanceID", source)
        self.assertIn("expected_ax_identifier", source)
        self.assertIn("focusedIdentifier == expectedAXIdentifier", source)
        self.assertNotIn("CGEventKeyboardSetUnicodeString(", source)

    def test_unicode_helper_rejects_unconfirmed_payload_length(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", "4321:1\n", "", 0
        )
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter,
            "_expected_text_target_parameters",
            return_value=self._text_target_metadata(),
        ):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": "hello", "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"},
                5,
            )

        self.assertFalse(result.success)
        self.assertIn("did not confirm target and payload length", result.message)

    def test_unicode_helper_cancellation_is_reported(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            False, "Process execution cancelled", "", "", -15, cancelled=True
        )
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter,
            "_expected_text_target_parameters",
            return_value=self._text_target_metadata(),
        ):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": "مرحبا", "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"},
                5,
            )

        self.assertFalse(result.success)
        self.assertTrue(result.cancelled)
        manager.run.assert_called_once()

    def test_cancel_reports_only_confirmed_process_termination(self):
        manager = Mock()
        manager.cancel.return_value = 1
        adapter = MacOSComputerAdapter(process_manager=manager)

        self.assertTrue(adapter.cancel("request-1"))
        manager.cancel.assert_called_once_with("request-1")

        manager.cancel.return_value = 0
        self.assertFalse(adapter.cancel("request-2"))

    def test_pointer_keyboard_operation_uses_injected_process_manager(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(True, "Process completed successfully", "4321\n", "", 0)
        adapter = MacOSComputerAdapter(process_manager=manager)
        token = ProcessManager.set_request_id("request-pointer-1")
        try:
            with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
                result = adapter.execute(ComputerUseAction.CLICK, {"x": 12, "y": 34, "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"}, 5)
        finally:
            ProcessManager.reset_request_id(token)

        self.assertTrue(result.success)
        args = manager.run.call_args.args
        self.assertEqual(args[0], "osascript")
        self.assertEqual(args[1][:1], ["-e"])
        self.assertEqual(args[2], Path.cwd())
        self.assertEqual(args[3], 5)

    def test_terminated_pointer_keyboard_operation_is_reported_as_cancelled(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            False,
            "Process execution cancelled",
            "",
            "",
            -15,
            cancelled=True,
        )
        adapter = MacOSComputerAdapter(process_manager=manager)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(ComputerUseAction.CLICK, {"x": 12, "y": 34, "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"}, 5)

        self.assertFalse(result.success)
        self.assertTrue(result.cancelled)

    def test_non_macos_host_fails_closed(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Linux"):
            self.assertFalse(adapter.supports(ComputerUseAction.LAUNCH_APPLICATION))
            result = adapter.execute(ComputerUseAction.LAUNCH_APPLICATION, {"application": "Calculator"}, 5)
        self.assertFalse(result.success)

    def test_unsupported_ui_action_is_rejected(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(ComputerUseAction.DOUBLE_CLICK, {"x": 1, "y": 2}, 5)
        self.assertFalse(result.success)
        self.assertIn("not implemented", result.message)

    def test_missing_application_is_rejected(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(ComputerUseAction.LAUNCH_APPLICATION, {}, 5)
        self.assertFalse(result.success)
        self.assertIn("required", result.message)

    def test_launch_uses_argument_vector_without_shell(self):
        adapter = MacOSComputerAdapter()
        completed = type("Completed", (), {"returncode": 0, "stdout": "", "stderr": ""})()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.subprocess.run", return_value=completed
        ) as run:
            result = adapter.execute(ComputerUseAction.LAUNCH_APPLICATION, {"application": "Visual Studio Code"}, 5)
        self.assertTrue(result.success)
        self.assertEqual(run.call_args.args[0], ["open", "-b", "com.microsoft.VSCode"])
        self.assertFalse(run.call_args.kwargs["shell"])

    def test_read_screen_is_not_supported_or_executable(self):
        adapter = MacOSComputerAdapter()
        request = ComputerUseRequest(ComputerUseAction.READ_SCREEN, {})
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            self.assertFalse(adapter.supports(ComputerUseAction.READ_SCREEN))
            self.assertEqual(adapter.validate_proposal_request(request), "Image-valued READ_SCREEN is retired; use OBSERVE_UI_TEXT")
            result = adapter.execute(ComputerUseAction.READ_SCREEN, {}, 7)
        self.assertFalse(result.success)
        self.assertEqual(result.data, {})
        self.assertEqual(result.message, "macOS action is not implemented")



class MacOSProposalValidationTests(unittest.TestCase):
    def setUp(self):
        self.adapter = MacOSComputerAdapter()
        self.binding = {
            "observation_ref": "o" * 43,
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "element_id": "save-button",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
        }

    def test_semantic_checkbox_click_proposal_accepts_only_request_owned_locator(self):
        locator = {
            "observation_ref": "opaque-observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "consent-checkbox",
        }
        request = ComputerUseRequest(ComputerUseAction.CLICK, {"target": locator}, timeout_seconds=10)
        self.assertIsNone(self.adapter.validate_proposal_request(request))

    def test_tab_proposal_accepts_only_tab_and_semantic_target(self):
        locator = {
            "observation_ref": "opaque-observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "focused-control",
        }
        request = ComputerUseRequest(
            ComputerUseAction.PRESS_KEY, {"target": locator, "key": "tab"}, timeout_seconds=10,
        )
        self.assertIsNone(self.adapter.validate_proposal_request(request))
        for key in ("enter", "command-tab", "TAB"):
            invalid = ComputerUseRequest(
                ComputerUseAction.PRESS_KEY, {"target": locator, "key": key}, timeout_seconds=10,
            )
            self.assertIn("bounded Tab", self.adapter.validate_proposal_request(invalid))

    def test_type_text_proposal_accepts_only_semantic_locator_without_provider_text(self):
        locator = {
            "observation_ref": "opaque-observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "notes-field",
        }
        self.assertIsNone(self.adapter.validate_proposal_request(
            ComputerUseRequest(ComputerUseAction.TYPE_TEXT, locator, timeout_seconds=10)
        ))
        self.assertIsNotNone(self.adapter.validate_proposal_request(
            ComputerUseRequest(ComputerUseAction.TYPE_TEXT, {**locator, "text": "untrusted"})
        ))

    def test_click_proposal_validates_coordinates_without_executing(self):
        request = ComputerUseRequest(
            ComputerUseAction.CLICK,
            {"x": 12, "y": 34, "target_application": "TextEdit", **self.binding},
        )
        self.assertIsNone(self.adapter.validate_proposal_request(request))

    def test_click_proposal_rejects_out_of_range_coordinates(self):
        request = ComputerUseRequest(
            ComputerUseAction.CLICK,
            {"x": -1, "y": 34, "target_application": "TextEdit", **self.binding},
        )
        self.assertIn("outside the allowed range", self.adapter.validate_proposal_request(request))

    def test_click_proposal_rejects_extra_parameters(self):
        request = ComputerUseRequest(
            ComputerUseAction.CLICK,
            {"x": 12, "y": 34, "target_application": "TextEdit", **self.binding, "script": "ignored"},
        )
        self.assertIn("unexpected or missing fields", self.adapter.validate_proposal_request(request))

    def test_text_proposal_is_bounded(self):
        request = ComputerUseRequest(
            ComputerUseAction.TYPE_TEXT,
            {"text": "x" * 4097, "target_application": "TextEdit", **self.binding},
        )
        self.assertIn("allowed length", self.adapter.validate_proposal_request(request))

    def test_text_proposal_rejects_unpaired_surrogates_at_request_boundary(self):
        with self.assertRaisesRegex(ValueError, "valid Unicode"):
            ComputerUseRequest(
                ComputerUseAction.TYPE_TEXT,
                {"text": "\ud800", "target_application": "TextEdit", "process_id": 4321, "process_instance_id": "4321:1793872800000", "element_id": "field-1"},
            )

    def test_input_proposal_requires_explicit_target_application(self):
        request = ComputerUseRequest(ComputerUseAction.TYPE_TEXT, {"text": "hello"})
        self.assertIn("unexpected or missing fields", self.adapter.validate_proposal_request(request))

    def test_application_proposal_rejects_control_characters(self):
        request = ComputerUseRequest(ComputerUseAction.LAUNCH_APPLICATION, {"application": "Calculator\nquit"})
        self.assertEqual(self.adapter.validate_proposal_request(request), "A valid application name is required")

    def test_screen_observation_rejects_parameters(self):
        request = ComputerUseRequest(ComputerUseAction.READ_SCREEN, {"path": "/tmp/file"})
        self.assertEqual(self.adapter.validate_proposal_request(request), "Image-valued READ_SCREEN is retired; use OBSERVE_UI_TEXT")


class MacOSObservationFreshnessTests(unittest.TestCase):
    def setUp(self):
        self.adapter = MacOSComputerAdapter()
        self.observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "observed_at": datetime.now(UTC).isoformat(),
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "text": "Save",
            "elements": [{
                "element_id": "save-button",
                "ax_identifier": "save-button",
                "identity_stable": True,
                "role": "AXButton",
                "label": "Save",
                "value": "",
                "enabled": True,
                "focused": False,
                "editable": False,
                "bounds": {"x": 10, "y": 20, "width": 100, "height": 40},
            }],
        }
        self.reference = self.adapter._observation_registry.register(
            request_id="request-1",
            observation=self.observation,
        )
        self.parameters = {
            "observation_ref": self.reference,
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "element_id": "save-button",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "target_application": "TextEdit",
            "x": 60,
            "y": 40,
        }

    def test_click_revalidation_uses_exact_bound_element_and_process(self):
        fresh_element = {
            "element_id": "save-button", "ax_identifier": "save-button",
            "identity_stable": True, "role": "AXButton", "enabled": True,
            "focused": False, "editable": False,
            "bounds": {"x": 10, "y": 20, "width": 100, "height": 40},
        }
        with patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.revalidate_target",
            return_value=fresh_element,
        ) as revalidate:
            self.assertTrue(self.adapter.revalidate_observation_target(
                "request-1", ComputerUseAction.CLICK, self.parameters, 5
            ))
        binding = revalidate.call_args.args[0]
        self.assertEqual(binding.element_id, "save-button")
        self.assertEqual(binding.process_id, 4321)

    def test_process_instance_mismatch_fails_before_live_revalidation(self):
        parameters = dict(self.parameters, process_instance_id="4321:other-launch")
        with patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.revalidate_target",
            return_value=True,
        ) as revalidate:
            self.assertFalse(self.adapter.revalidate_observation_target(
                "request-1", ComputerUseAction.CLICK, parameters, 5
            ))
        revalidate.assert_not_called()

    def test_type_text_accepts_unique_focused_path_without_ax_identifier(self):
        text_element = {
            "element_id": "window.0.1.2",
            "role": "AXTextArea",
            "label": "",
            "value": "",
            "enabled": True,
            "focused": True,
            "editable": True,
            "bounds": None,
            "ax_identifier": None,
            "identity_stable": False,
        }
        reference = self.adapter._observation_registry.register(
            request_id="request-1",
            observation=dict(self.observation, elements=[text_element]),
        )
        parameters = {
            "observation_ref": reference,
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "element_id": "window.0.1.2",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "target_application": "TextEdit",
            "text": "approved text",
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id",
            return_value="request-1",
        ), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.revalidate_target",
            return_value=text_element,
        ) as revalidate:
            self.assertTrue(self.adapter.revalidate_observation_target(
                "request-1", ComputerUseAction.TYPE_TEXT, parameters, 5
            ))
        revalidate.assert_called_once()

    def test_type_text_requires_the_same_element_to_be_focused_and_editable(self):
        text_element = dict(
            self.observation["elements"][0],
            role="AXTextArea",
            focused=True,
            editable=True,
        )
        reference = self.adapter._observation_registry.register(
            request_id="request-1",
            observation=dict(self.observation, elements=[text_element]),
        )
        parameters = {
            "observation_ref": reference,
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "element_id": "save-button",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "target_application": "TextEdit",
            "text": "approved text",
        }
        fresh_element = {
            "element_id": "save-button", "ax_identifier": "save-button",
            "identity_stable": True, "role": "AXTextArea", "enabled": True,
            "focused": True, "editable": True,
            "bounds": {"x": 10, "y": 20, "width": 100, "height": 40},
        }
        with patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.revalidate_target",
            return_value=fresh_element,
        ) as revalidate:
            self.assertTrue(self.adapter.revalidate_observation_target(
                "request-1", ComputerUseAction.TYPE_TEXT, parameters, 5
            ))
        revalidate.assert_called_once()



if __name__ == "__main__":
    unittest.main()


class TerminalProcessIntegrationTests(unittest.TestCase):
    def test_run_process_is_routed_through_terminal_boundary(self):
        adapter = MacOSComputerAdapter()
        fake_result = type("Result", (), {"success": True, "message": "Process completed successfully", "stdout": "ok", "stderr": "", "return_code": 0, "timed_out": False, "cancelled": False})()
        boundary = type("Boundary", (), {"execute": lambda self, request: fake_result})()
        adapter._terminal_boundary = boundary
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(ComputerUseAction.RUN_PROCESS, {"executable": "flutter", "arguments": ["--version"], "cwd": "."}, 10)
        self.assertTrue(result.success)
        self.assertEqual(result.data["stdout"], "ok")

    def test_run_process_fails_closed_without_terminal_boundary(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(ComputerUseAction.RUN_PROCESS, {"executable": "flutter", "arguments": []}, 10)
        self.assertFalse(result.success)
        self.assertIn("boundary is not configured", result.message)


class MacOSAccessibilityActionTests(unittest.TestCase):

    def test_accessibility_observer_marks_only_unique_ax_identifiers_actionable(self):
        helper = Path(__file__).parents[1] / "agent" / "computer_use" / "macos_accessibility_observer.swift"
        source = helper.read_text(encoding="utf-8")
        self.assertIn('"process_id": processID', source)
        self.assertIn('"process_instance_id": processInstanceID', source)
        self.assertIn('"ax_identifier": identifier.isEmpty ? NSNull() : identifier as Any', source)
        self.assertIn('identifierCounts[identifier] == 1', source)
        self.assertIn('elements[index]["identity_stable"] = true', source)
        self.assertIn('elements[index]["identity_stable"] = false', source)
        self.assertIn('elements[index]["element_id"] = fallback', source)

    def test_running_application_discovery_is_target_free_and_text_only(self):
        adapter = MacOSComputerAdapter()
        self.assertIsNone(adapter.validate_proposal_request(
            ComputerUseRequest(ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS, {})
        ))
        self.assertIn("does not accept model-selected targets", adapter.validate_proposal_request(
            ComputerUseRequest(
                ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS,
                {"application_id": "com.apple.TextEdit"},
            )
        ))

    def test_running_application_discovery_timeout_is_bounded(self):
        adapter = MacOSComputerAdapter()
        request = ComputerUseRequest(
            ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS, {}, timeout_seconds=31
        )
        self.assertIn("must not exceed 30 seconds", adapter.validate_proposal_request(request))

    def test_running_application_discovery_requires_request_identity_before_ax_read(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id",
            return_value=None,
        ), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.discover_running_applications"
        ) as discover:
            result = adapter.execute(
                ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS, {}, 7
            )
        self.assertFalse(result.success)
        self.assertIn("Owning request identity is unavailable", result.message)
        discover.assert_not_called()

    def test_running_application_discovery_executes_ax_observer_and_binds_evidence(self):
        adapter = MacOSComputerAdapter()
        discovery = {
            "schema_version": 1,
            "status": "truncated",
            "observed_at": "2026-11-10T12:00:00Z",
            "truncation_reasons": ["application_identity_unavailable"],
            "applications": [{
                "application_id": "com.apple.TextEdit",
                "name": "TextEdit",
                "process_id": 4321,
                "windows": ["Notes"],
                "accessibility_status": "available",
            }, {
                "application_id": None,
                "name": "Unidentified",
                "windows": [],
                "accessibility_status": "identity_unavailable",
            }],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id",
            return_value="request-1",
        ), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.discover_running_applications",
            return_value=discovery,
        ) as discover:
            result = adapter.execute(
                ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS, {}, 7
            )
        self.assertTrue(result.success)
        self.assertEqual(result.data["applications"][0]["windows"], ["Notes"])
        self.assertEqual(len(result.data["applications"]), 1)
        self.assertNotIn("process_id", result.data["applications"][0])
        self.assertNotIn("accessibility_status", result.data["applications"][0])
        self.assertNotIn("truncation_reasons", result.data)
        self.assertEqual(result.data["evidence"]["target_kind"], "desktop")
        self.assertEqual(result.data["evidence"]["target_id"], "running-applications:v1")
        self.assertNotIn("image_base64", result.data)
        discover.assert_called_once_with(timeout_seconds=7)

    def test_text_observation_proposal_requires_bundle_identifier(self):
        adapter = MacOSComputerAdapter()
        request = ComputerUseRequest(ComputerUseAction.OBSERVE_UI_TEXT, {})
        self.assertIn("unexpected or missing fields", adapter.validate_proposal_request(request))

    def test_text_observation_proposal_accepts_application_and_window(self):
        adapter = MacOSComputerAdapter()
        request = ComputerUseRequest(
            ComputerUseAction.OBSERVE_UI_TEXT,
            {"application_id": "com.apple.TextEdit", "window_id": "Document"},
        )
        self.assertIsNone(adapter.validate_proposal_request(request))

    def test_text_observation_proposal_rejects_media_fields_at_request_boundary(self):
        with self.assertRaisesRegex(ValueError, "media fields are forbidden"):
            ComputerUseRequest(
                ComputerUseAction.OBSERVE_UI_TEXT,
                {"application_id": "com.apple.TextEdit", "screenshot": "not-allowed"},
            )

    def test_text_observation_execution_rejects_unexpected_parameters(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.OBSERVE_UI_TEXT,
                {"application_id": "com.apple.TextEdit", "extra": "rejected"},
                7,
            )
        self.assertFalse(result.success)
        self.assertIn("unexpected or missing fields", result.message)

    def test_text_observation_does_not_register_without_request_identity(self):
        adapter = MacOSComputerAdapter()
        observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "observed_at": "2026-11-04T12:00:00Z",
            "text": "Document",
            "elements": [{
                "element_id": "field-1", "role": "AXTextArea", "label": "Document",
                "value": "hello", "enabled": True, "focused": True, "editable": True,
                "bounds": {"x": 10.0, "y": 20.0, "width": 300.0, "height": 200.0},
            }],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id", return_value=None
        ), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe",
            return_value=observation,
        ):
            result = adapter.execute(
                ComputerUseAction.OBSERVE_UI_TEXT,
                {"application_id": "com.apple.TextEdit"},
                7,
            )
        self.assertFalse(result.success)
        self.assertIn("Owning request identity is unavailable", result.message)

    def test_cancel_clears_request_owned_observation_snapshots(self):
        adapter = MacOSComputerAdapter()
        observation = {
            "schema_version": 1, "status": "complete",
            "application_id": "com.apple.TextEdit", "window_id": "Document",
            "observed_at": "2026-11-04T12:00:00Z", "text": "Document",
            "elements": [{
                "element_id": "field-1", "role": "AXTextArea", "label": "Document",
                "value": "hello", "enabled": True, "focused": True, "editable": True,
                "bounds": {"x": 10.0, "y": 20.0, "width": 300.0, "height": 200.0},
            }],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id", return_value="request-1"
        ), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe",
            return_value=observation,
        ):
            result = adapter.execute(
                ComputerUseAction.OBSERVE_UI_TEXT,
                {"application_id": "com.apple.TextEdit"},
                7,
            )
        reference = result.data["observation_ref"]
        self.assertTrue(adapter.cancel("request-1") is False)
        self.assertIsNone(adapter._observation_registry.get(reference, request_id="request-1"))

    def test_text_observation_executes_accessibility_observer_without_image_data(self):
        adapter = MacOSComputerAdapter()
        observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "observed_at": "2026-11-04T12:00:00Z",
            "text": "Document",
            "elements": [{
                "element_id": "field-1", "role": "AXTextArea", "label": "Document",
                "value": "hello", "enabled": True, "focused": True, "editable": True,
                "bounds": {"x": 10.0, "y": 20.0, "width": 300.0, "height": 200.0},
            }],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch("agent.computer_use.macos_adapter.ProcessManager.current_request_id", return_value="request-1"), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe",
            return_value=observation,
        ) as observe:
            result = adapter.execute(
                ComputerUseAction.OBSERVE_UI_TEXT,
                {"application_id": "com.apple.TextEdit"},
                7,
            )
        self.assertTrue(result.success)
        self.assertEqual(result.data["text"], "Document")
        self.assertTrue(result.data["observation_ref"])
        self.assertNotIn("image_base64", result.data)
        snapshot = adapter._observation_registry.get(
            result.data["observation_ref"], request_id="request-1",
            application_id="com.apple.TextEdit", window_id="Document",
        )
        self.assertIsNotNone(snapshot)
        self.assertTrue(snapshot.elements[0].editable)
        self.assertEqual(snapshot.elements[0].bounds["x"], 10.0)
        self.assertEqual(observe.call_args.kwargs["timeout_seconds"], 7)
