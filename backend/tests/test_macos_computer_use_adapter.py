import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from agent.computer_use.input import PointerKeyboardBoundary, PointerKeyboardRequest
from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.macos_screen_observer import MacOSScreenObserver, ScreenObservationCancelled
from agent.computer_use.models import ComputerUseAction, ComputerUseRequest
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
        boundary.execute(PointerKeyboardRequest("click", {"x": 10, "y": 20, "target_application": "TextEdit"}), 5)
        self.assertEqual(len(adapter.calls), 1)
        self.assertEqual(adapter.calls[0][1], 5)

    def test_invalid_coordinates_fail_closed(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaises(ValueError):
            boundary.execute(PointerKeyboardRequest("click", {"x": -1, "y": 2, "target_application": "TextEdit"}), 5)
        self.assertEqual(adapter.calls, [])

    def test_text_is_bounded(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaises(ValueError):
            boundary.execute(PointerKeyboardRequest("type_text", {"text": "x" * 4097, "target_application": "TextEdit"}), 5)
        self.assertEqual(adapter.calls, [])

    def test_key_allowlist_is_enforced(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaises(ValueError):
            boundary.execute(PointerKeyboardRequest("press_key", {"key": "command-q", "target_application": "TextEdit"}), 5)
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
                PointerKeyboardRequest("click", {"x": 1, "y": 2, "target_application": "TextEdit\nquit"}),
                5,
            )
        self.assertEqual(adapter.calls, [])

    def test_timeout_is_bounded(self):
        adapter = _RecordingAdapter()
        boundary = PointerKeyboardBoundary(adapter)
        with self.assertRaises(ValueError):
            boundary.execute(PointerKeyboardRequest("click", {"x": 1, "y": 1, "target_application": "TextEdit"}), 31)


class MacOSComputerAdapterInputTests(unittest.TestCase):
    def test_click_is_routed_through_input_boundary(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSPointerKeyboardAdapter.execute"
        ) as execute:
            execute.return_value = 4321
            result = adapter.execute(ComputerUseAction.CLICK, {"x": 12, "y": 34, "target_application": "TextEdit"}, 5)
        self.assertTrue(result.success)
        execute.assert_called_once()

    def test_type_text_is_routed_through_input_boundary(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSPointerKeyboardAdapter.execute"
        ) as execute:
            execute.return_value = 4321
            result = adapter.execute(ComputerUseAction.TYPE_TEXT, {"text": "hello", "target_application": "TextEdit"}, 5)
        self.assertTrue(result.success)
        execute.assert_called_once()

    def test_press_key_is_routed_through_input_boundary(self):
        adapter = MacOSComputerAdapter()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSPointerKeyboardAdapter.execute"
        ) as execute:
            execute.return_value = 4321
            result = adapter.execute(ComputerUseAction.PRESS_KEY, {"key": "return", "target_application": "TextEdit"}, 5)
        self.assertTrue(result.success)
        execute.assert_called_once()

    def test_macos_input_uses_non_shell_osascript(self):
        adapter = MacOSComputerAdapter()
        completed = type("Completed", (), {"returncode": 0, "stdout": "4321\n", "stderr": ""})()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.subprocess.run", return_value=completed
        ) as run:
            result = adapter.execute(ComputerUseAction.CLICK, {"x": 1, "y": 2, "target_application": "TextEdit"}, 5)
        self.assertTrue(result.success)
        self.assertEqual(run.call_args.args[0][:2], ["osascript", "-e"])
        self.assertFalse(run.call_args.kwargs["shell"])
        script = run.call_args.args[0][2]
        self.assertIn('whose name is "TextEdit"', script)
        self.assertIn("frontmost of targetProcess", script)
        self.assertIn("tell targetProcess to click at {1, 2}", script)
        self.assertEqual(result.data["verification"]["target_pid"], 4321)

    def test_non_frontmost_target_fails_closed(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            False, "Process failed", "", "Target application is not frontmost", 1
        )
        adapter = MacOSComputerAdapter(process_manager=manager)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": "must not reach Terminal", "target_application": "TextEdit"},
                5,
            )
        self.assertFalse(result.success)
        self.assertIn("not frontmost", result.message)

    def test_missing_target_pid_fails_closed(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(True, "Process completed successfully", "", "", 0)
        adapter = MacOSComputerAdapter(process_manager=manager)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": "hello", "target_application": "TextEdit"},
                5,
            )
        self.assertFalse(result.success)
        self.assertIn("did not confirm the target process identity", result.message)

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

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": text, "target_application": "TextEdit"},
                5,
            )

        self.assertTrue(result.success)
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
        self.assertEqual(result.data["verification"]["target_pid"], 4321)
        self.assertEqual(
            result.data["verification"]["status"],
            "helper_completed",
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
        self.assertIn("stringLength: buffer.count", source)
        self.assertIn("unicodeString: buffer.baseAddress!", source)
        self.assertNotIn("CGEventKeyboardSetUnicodeString(", source)

    def test_unicode_helper_rejects_unconfirmed_payload_length(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            True, "Process completed successfully", "4321:1\n", "", 0
        )
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": "hello", "target_application": "TextEdit"},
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

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.TYPE_TEXT,
                {"text": "مرحبا", "target_application": "TextEdit"},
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
                result = adapter.execute(ComputerUseAction.CLICK, {"x": 12, "y": 34, "target_application": "TextEdit"}, 5)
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
            result = adapter.execute(ComputerUseAction.CLICK, {"x": 12, "y": 34, "target_application": "TextEdit"}, 5)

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
        self.assertEqual(run.call_args.args[0], ["open", "-a", "Visual Studio Code"])
        self.assertFalse(run.call_args.kwargs["shell"])

    def test_read_screen_uses_process_manager_and_reports_cancellation(self):
        manager = Mock()
        manager.run.return_value = ProcessResult(
            False,
            "Process execution cancelled",
            "",
            "",
            -15,
            cancelled=True,
        )
        observer = MacOSScreenObserver(process_manager=manager)
        with patch("agent.computer_use.macos_screen_observer.platform.system", return_value="Darwin"):
            with self.assertRaises(ScreenObservationCancelled):
                observer.capture_png_base64(timeout_seconds=7)

        self.assertEqual(manager.run.call_args.args[0], "screencapture")
        self.assertEqual(manager.run.call_args.args[1][:3], ["-x", "-t", "png"])

    def test_read_screen_cancellation_is_exposed_in_computer_use_result(self):
        adapter = MacOSComputerAdapter(process_manager=Mock())
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSScreenObservationAdapter.capture",
            side_effect=ScreenObservationCancelled("Screen capture was cancelled"),
        ):
            result = adapter.execute(ComputerUseAction.READ_SCREEN, {}, 7)

        self.assertFalse(result.success)
        self.assertTrue(result.cancelled)

    def test_read_screen_uses_observation_boundary(self):
        adapter = MacOSComputerAdapter()
        observation = type("Observation", (), {"mime_type": "image/png", "image_base64": "encoded"})()
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSScreenObservationAdapter.capture", return_value=observation
        ) as capture:
            result = adapter.execute(ComputerUseAction.READ_SCREEN, {}, 7)
        self.assertTrue(result.success)
        self.assertEqual(result.data["mime_type"], "image/png")
        self.assertEqual(result.data["image_base64"], "encoded")
        self.assertEqual(capture.call_args.args[0].timeout_seconds, 7)



class MacOSProposalValidationTests(unittest.TestCase):
    def setUp(self):
        self.adapter = MacOSComputerAdapter()

    def test_click_proposal_validates_coordinates_without_executing(self):
        request = ComputerUseRequest(ComputerUseAction.CLICK, {"x": 12, "y": 34, "target_application": "TextEdit"})
        self.assertIsNone(self.adapter.validate_proposal_request(request))

    def test_click_proposal_rejects_out_of_range_coordinates(self):
        request = ComputerUseRequest(ComputerUseAction.CLICK, {"x": -1, "y": 34, "target_application": "TextEdit"})
        self.assertIn("outside the allowed range", self.adapter.validate_proposal_request(request))

    def test_click_proposal_rejects_extra_parameters(self):
        request = ComputerUseRequest(ComputerUseAction.CLICK, {"x": 12, "y": 34, "target_application": "TextEdit", "script": "ignored"})
        self.assertIn("unexpected or missing fields", self.adapter.validate_proposal_request(request))

    def test_text_proposal_is_bounded(self):
        request = ComputerUseRequest(ComputerUseAction.TYPE_TEXT, {"text": "x" * 4097, "target_application": "TextEdit"})
        self.assertIn("allowed length", self.adapter.validate_proposal_request(request))

    def test_text_proposal_rejects_unpaired_surrogates(self):
        request = ComputerUseRequest(
            ComputerUseAction.TYPE_TEXT,
            {"text": "\ud800", "target_application": "TextEdit"},
        )
        self.assertIn(
            "valid Unicode scalar values",
            self.adapter.validate_proposal_request(request),
        )

    def test_input_proposal_requires_explicit_target_application(self):
        request = ComputerUseRequest(ComputerUseAction.TYPE_TEXT, {"text": "hello"})
        self.assertIn("unexpected or missing fields", self.adapter.validate_proposal_request(request))

    def test_application_proposal_rejects_control_characters(self):
        request = ComputerUseRequest(ComputerUseAction.LAUNCH_APPLICATION, {"application": "Calculator\nquit"})
        self.assertEqual(self.adapter.validate_proposal_request(request), "A valid application name is required")

    def test_screen_observation_rejects_parameters(self):
        request = ComputerUseRequest(ComputerUseAction.READ_SCREEN, {"path": "/tmp/file"})
        self.assertEqual(self.adapter.validate_proposal_request(request), "Screen observation does not accept parameters")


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

    def test_text_observation_proposal_rejects_extra_fields(self):
        adapter = MacOSComputerAdapter()
        request = ComputerUseRequest(
            ComputerUseAction.OBSERVE_UI_TEXT,
            {"application_id": "com.apple.TextEdit", "screenshot": "not-allowed"},
        )
        with self.assertRaises(ValueError):
            # The text-only request boundary rejects media fields before proposal validation.
            adapter.validate_proposal_request(request)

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

    def test_text_observation_executes_accessibility_observer_without_image_data(self):
        adapter = MacOSComputerAdapter()
        observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": None,
            "observed_at": "2026-11-04T12:00:00Z",
            "text": "Document",
            "elements": [],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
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
        self.assertNotIn("image_base64", result.data)
        self.assertEqual(observe.call_args.kwargs["timeout_seconds"], 7)
