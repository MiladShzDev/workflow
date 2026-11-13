import unittest
from unittest.mock import Mock

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest, ActionResult
from agent.actions.protocol import ActionProtocol
from agent.actions.registry import ActionRegistry
from agent.actions.computer_use import ComputerUseActionExecutor
from agent.computer_use.models import ComputerUseAction, ComputerUseResult
from agent.process_manager import ProcessManager
from agent.computer_use.operation_action_context import OperationActionTrustedContext


class ComputerUseActionIntegrationTests(unittest.TestCase):
    def test_protocol_normalizes_computer_use_action(self):
        action = ActionProtocol.normalize({
            "action": "computer",
            "parameters": {
                "action": "read_screen",
                "parameters": {},
            },
        })

        self.assertEqual(action.name, "computer_use")
        self.assertEqual(action.parameters["action"], "read_screen")

    def test_protocol_rejects_unexpected_computer_use_parameter(self):
        with self.assertRaises(ValueError):
            ActionProtocol.normalize_many_strict([ActionRequest(
                "computer_use",
                {
                    "action": "read_screen",
                    "parameters": {},
                    "unexpected": True,
                },
            )])

    def test_action_executor_reaches_computer_use_engine_with_text_only_result(self):
        engine = Mock()
        engine.execute.return_value = ComputerUseResult(
            True,
            "text observed",
            {"text": "Save dialog is open"},
        )
        registry = ActionRegistry()
        registry.register(ComputerUseActionExecutor(engine))
        executor = ActionExecutor(registry)

        result = executor.execute(ActionRequest(
            "computer_use",
            {
                "action": ComputerUseAction.OBSERVE_UI_TEXT.value,
                "parameters": {},
                "timeout_seconds": 30,
            },
        ))

        self.assertIsInstance(result, ActionResult)
        self.assertTrue(result.success)
        self.assertEqual(result.data["text"], "Save dialog is open")
        engine.execute.assert_called_once()
        request = engine.execute.call_args.args[0]
        self.assertEqual(request.action, ComputerUseAction.OBSERVE_UI_TEXT)
        self.assertEqual(request.timeout_seconds, 30)

    def test_action_executor_scopes_process_request_identity_and_resets_context(self):
        observed_request_ids = []
        engine = Mock()
        engine.execute.side_effect = lambda _request: (
            observed_request_ids.append(ProcessManager.current_request_id())
            or ComputerUseResult(True, "done")
        )
        registry = ActionRegistry()
        registry.register(ComputerUseActionExecutor(engine))
        executor = ActionExecutor(registry)

        result = executor.execute(ActionRequest(
            "computer_use",
            {
                "action": ComputerUseAction.OBSERVE_UI_TEXT.value,
                "parameters": {},
                "timeout_seconds": 5,
            },
            request_id="computer-use-request-42",
        ))

        self.assertTrue(result.success)
        self.assertEqual(observed_request_ids, ["computer-use-request-42"])
        self.assertIsNone(ProcessManager.current_request_id())

    def _trusted_text_context(self):
        return OperationActionTrustedContext(
            operation_id="o" * 32,
            action_id="a" * 32,
            request_id="request-1",
            conversation_id="c" * 32,
            operation_record={},
            request_state={},
            approved_text="approved payload",
        )

    def test_type_text_routes_only_through_native_adapter_with_trusted_context(self):
        engine = Mock()
        native_input = Mock()
        native_input.type_text_for_operation.return_value = Mock(
            status="dispatched_unverified", event_count=2, process_id=4321,
            verification_target={
                "observation_ref": "obs-1", "application_id": "com.example.editor",
                "window_id": "Document", "element_id": "notes-field", "process_id": 4321,
                "process_instance_id": "4321:1793872800000", "role": "AXTextField",
                "label": "Notes", "ax_identifier": "notes-field",
            },
        )
        registry = ActionRegistry()
        registry.register(ComputerUseActionExecutor(engine, native_input=native_input))
        executor = ActionExecutor(registry)
        locator = {
            "observation_ref": "obs-1",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "notes-field",
        }
        result = executor.execute(ActionRequest(
            "computer_use",
            {
                "action": ComputerUseAction.TYPE_TEXT.value,
                "parameters": locator,
                "timeout_seconds": 10,
            },
            request_id="request-1",
            trusted_context=self._trusted_text_context(),
        ))
        self.assertTrue(result.success)
        self.assertEqual(result.data["dispatch_status"], "dispatched_unverified")
        native_input.type_text_for_operation.assert_called_once_with(
            locator,
            trusted_context=self._trusted_text_context(),
            timeout_seconds=10,
        )
        engine.execute.assert_not_called()

    def test_native_input_getter_observes_recreated_payload_adapter(self):
        engine = Mock()
        first_adapter = Mock()
        current = {"adapter": first_adapter}
        executor_action = ComputerUseActionExecutor(
            engine, native_input_getter=lambda: current["adapter"]
        )
        second_adapter = Mock()
        current["adapter"] = second_adapter
        second_adapter.type_text_for_operation.return_value = Mock(
            status="dispatched_unverified", event_count=1, process_id=123,
            verification_target={
                "observation_ref": "obs", "application_id": "app", "window_id": "window",
                "element_id": "field", "process_id": 123, "process_instance_id": "123:1",
                "role": "AXTextField", "label": "Field", "ax_identifier": "field",
            },
        )
        request = ActionRequest(
            "computer_use",
            {
                "action": ComputerUseAction.TYPE_TEXT.value,
                "parameters": {
                    "observation_ref": "obs", "application_id": "app",
                    "window_id": "window", "element_id": "field",
                },
                "timeout_seconds": 5,
            },
            request_id="request-1",
            trusted_context=self._trusted_text_context(),
        )
        result = executor_action.execute(request)
        self.assertTrue(result.success)
        first_adapter.type_text_for_operation.assert_not_called()
        second_adapter.type_text_for_operation.assert_called_once()

    def test_type_text_rejects_missing_context_and_provider_text_without_engine_fallback(self):
        engine = Mock()
        native_input = Mock()
        registry = ActionRegistry()
        registry.register(ComputerUseActionExecutor(engine, native_input=native_input))
        executor = ActionExecutor(registry)
        for context, parameters in (
            (None, {
                "observation_ref": "obs-1", "application_id": "com.example.editor",
                "window_id": "Document", "element_id": "notes-field",
            }),
            (self._trusted_text_context(), {
                "observation_ref": "obs-1", "application_id": "com.example.editor",
                "window_id": "Document", "element_id": "notes-field",
                "text": "provider supplied text",
            }),
        ):
            result = executor.execute(ActionRequest(
                "computer_use",
                {"action": ComputerUseAction.TYPE_TEXT.value, "parameters": parameters},
                request_id="request-1",
                trusted_context=context,
            ))
            self.assertFalse(result.success)
        native_input.type_text_for_operation.assert_not_called()
        engine.execute.assert_not_called()

    def _trusted_action_context(self):
        return OperationActionTrustedContext(
            operation_id="o" * 32,
            action_id="a" * 32,
            request_id="request-1",
            conversation_id="c" * 32,
            operation_record={},
            request_state={},
        )

    def _native_receipt(self):
        return Mock(
            status="dispatched_unverified", event_count=2, process_id=4321,
            verification_target={
                "observation_ref": "obs-1", "application_id": "com.example.editor",
                "window_id": "Document", "element_id": "control-1", "process_id": 4321,
                "process_instance_id": "4321:1793872800000", "role": "AXCheckBox",
                "label": "Enable feature", "ax_identifier": "control-1",
            },
        )

    def test_checkbox_click_routes_only_through_native_adapter(self):
        engine = Mock()
        native_input = Mock()
        native_input.click_for_operation.return_value = self._native_receipt()
        executor = ComputerUseActionExecutor(engine, native_input=native_input)
        locator = {
            "observation_ref": "obs-1", "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "control-1",
        }
        context = self._trusted_action_context()
        result = executor.execute(ActionRequest(
            "computer_use",
            {"action": "click", "parameters": {"target": locator}, "timeout_seconds": 10},
            request_id="request-1", trusted_context=context,
        ))
        self.assertTrue(result.success)
        self.assertEqual(result.data["dispatch_status"], "dispatched_unverified")
        native_input.click_for_operation.assert_called_once_with(
            locator, trusted_context=context, timeout_seconds=10,
        )
        engine.execute.assert_not_called()

    def test_visual_checkbox_click_routes_only_through_visual_native_adapter(self):
        engine = Mock()
        native_input = Mock()
        native_input.click_visual_for_operation.return_value = self._native_receipt()
        executor = ComputerUseActionExecutor(engine, native_input=native_input)
        locator = {
            "evidence_ref": "visual-ref",
            "observation_ref": "obs-1",
            "application_id": "com.example.editor",
            "window_id": 42,
            "ax_window_id": "Document",
            "image_width": 100,
            "image_height": 80,
            "window_frame": {"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
            "x_pixel": 20,
            "y_pixel": 30,
        }
        context = self._trusted_action_context()
        result = executor.execute(ActionRequest(
            "computer_use",
            {"action": "click", "parameters": {"target": locator}, "timeout_seconds": 10},
            request_id="request-1", trusted_context=context,
        ))
        self.assertTrue(result.success)
        self.assertEqual(result.data["dispatch_status"], "dispatched_unverified")
        self.assertEqual(result.data["verification_target"]["role"], "AXCheckBox")
        native_input.click_visual_for_operation.assert_called_once_with(
            locator, trusted_context=context, timeout_seconds=10,
        )
        native_input.click_for_operation.assert_not_called()
        engine.execute.assert_not_called()

    def test_tab_key_routes_only_through_native_adapter(self):
        engine = Mock()
        native_input = Mock()
        native_input.press_key_for_operation.return_value = self._native_receipt()
        executor = ComputerUseActionExecutor(engine, native_input=native_input)
        locator = {
            "observation_ref": "obs-1", "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "control-1",
        }
        context = self._trusted_action_context()
        result = executor.execute(ActionRequest(
            "computer_use",
            {"action": "press_key", "parameters": {"target": locator, "key": "tab"}, "timeout_seconds": 10},
            request_id="request-1", trusted_context=context,
        ))
        self.assertTrue(result.success)
        native_input.press_key_for_operation.assert_called_once_with(
            locator, "tab", trusted_context=context, timeout_seconds=10,
        )
        engine.execute.assert_not_called()

    def test_semantic_input_rejects_untrusted_context_and_non_tab_keys_without_fallback(self):
        engine = Mock()
        native_input = Mock()
        executor = ComputerUseActionExecutor(engine, native_input=native_input)
        locator = {
            "observation_ref": "obs-1", "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "control-1",
        }
        for action, params, context in (
            ("click", {"target": locator}, None),
            ("press_key", {"target": locator, "key": "enter"}, self._trusted_action_context()),
        ):
            result = executor.execute(ActionRequest(
                "computer_use", {"action": action, "parameters": params, "timeout_seconds": 10},
                request_id="request-1", trusted_context=context,
            ))
            self.assertFalse(result.success)
        native_input.click_for_operation.assert_not_called()
        native_input.press_key_for_operation.assert_not_called()
        engine.execute.assert_not_called()


    def test_action_executor_propagates_native_unknown_outcome_to_durable_caller(self):
        from agent.computer_use.macos_native_input import NativeInputDispatchUnknown

        engine = Mock()
        native_input = Mock()
        native_input.click_for_operation.side_effect = NativeInputDispatchUnknown(
            "native_input_timed_out_dispatch_unknown"
        )
        registry = ActionRegistry()
        registry.register(ComputerUseActionExecutor(engine, native_input=native_input))
        executor = ActionExecutor(registry)
        locator = {
            "observation_ref": "obs-1", "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "control-1",
        }
        request = ActionRequest(
            "computer_use",
            {"action": "click", "parameters": {"target": locator}, "timeout_seconds": 10},
            request_id="request-1", trusted_context=self._trusted_action_context(),
        )
        with self.assertRaises(NativeInputDispatchUnknown):
            executor.execute(request)
        engine.execute.assert_not_called()

    def test_action_executor_fails_closed_for_invalid_computer_use_action(self):
        engine = Mock()
        registry = ActionRegistry()
        registry.register(ComputerUseActionExecutor(engine))
        executor = ActionExecutor(registry)

        result = executor.execute(ActionRequest(
            "computer_use",
            {
                "action": "not_allowed",
                "parameters": {},
            },
        ))

        self.assertFalse(result.success)
        engine.execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
