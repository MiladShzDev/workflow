import unittest
from unittest.mock import Mock, patch

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.execution.execution_engine import ExecutionEngine
from agent.orchestrator import Orchestrator
from agent.semantic.models import StructuredIntent


class ExecutionEngineLocalActionsTests(unittest.TestCase):
    def test_build_local_actions_does_not_normalize_mapped_actions_twice(self):
        engine = ExecutionEngine.__new__(ExecutionEngine)
        engine.semantic_analyzer = Mock()
        engine.intent_converter = Mock()
        engine.action_mapper = Mock()

        semantic_intent = object()
        structured_intent = StructuredIntent(
            intent="create_file",
            requires_execution=True,
            operations=[],
        )
        mapped_actions = [
            ActionRequest(
                name="create_file",
                parameters={"path": "example.txt", "content": "hello"},
            )
        ]
        engine.semantic_analyzer.analyze.return_value = semantic_intent
        engine.intent_converter.convert.return_value = structured_intent
        engine.action_mapper.map.return_value = mapped_actions

        with patch.object(ActionProtocol, "normalize_many") as normalize_many:
            actions, returned_intent = engine._build_local_actions("create example.txt")

        self.assertIs(returned_intent, structured_intent)
        self.assertIs(actions, mapped_actions)
        normalize_many.assert_not_called()
        engine.action_mapper.map.assert_called_once_with(structured_intent)


if __name__ == "__main__":
    unittest.main()
