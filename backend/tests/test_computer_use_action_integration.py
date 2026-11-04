import unittest
from unittest.mock import Mock

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest, ActionResult
from agent.actions.protocol import ActionProtocol
from agent.actions.registry import ActionRegistry
from agent.actions.computer_use import ComputerUseActionExecutor
from agent.computer_use.models import ComputerUseAction, ComputerUseResult
from agent.process_manager import ProcessManager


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
