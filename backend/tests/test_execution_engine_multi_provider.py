import unittest
from dataclasses import dataclass
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.actions.models import ActionExecutionResult, ActionResult
from agent.actions.protocol import ActionProtocol
from agent.execution.execution_engine import ExecutionEngine
from agent.orchestrator import Orchestrator


class FakeContext:
    def __init__(self):
        self.tasks = []
        self.provider_events = []
        self.file_changes = []
        self.decisions = []

    def add_task(self, task):
        self.tasks.append({"task": task, "status": "created"})

    def add_provider_event(self, provider, event):
        self.provider_events.append({"provider": provider, "event": event})

    def add_file_change(self, file, action):
        self.file_changes.append({"file": file, "action": action})

    def add_decision(self, decision):
        self.decisions.append(decision)

    def get_context(self):
        return {
            "tasks": self.tasks,
            "provider_events": self.provider_events,
            "file_changes": self.file_changes,
            "decisions": self.decisions,
        }

    def update_task(self, index, status, message, execution, actions):
        self.tasks[index].update({"status": status, "message": message, "execution": execution, "actions": actions})


class ExecutionEngineMultiProviderTests(unittest.IsolatedAsyncioTestCase):
    def _engine(self):
        context = FakeContext()
        orchestrator = Orchestrator.__new__(Orchestrator)

        def execute(actions, request_id=None):
            return [
                ActionExecutionResult(
                    request=action,
                    result=ActionResult(success=True, message="ok", data={}),
                    request_id=request_id,
                )
                for action in actions
            ]

        orchestrator.execute = unittest.mock.Mock(side_effect=execute)
        return ExecutionEngine(orchestrator, context), context

    async def test_partial_provider_failure_selects_successful_candidate_and_executes_once(self):
        engine, context = self._engine()
        action = ActionProtocol.normalize({"name": "create_file", "parameters": {"path": "selected.txt", "content": "SELECTED"}})
        execution = {"success": True, "request_id": "multi-001", "providers": ["provider_a", "provider_b"], "results": [
            {"success": False, "provider": "provider_a", "request_id": "multi-001", "result": "", "actions": [], "reason": "provider unavailable"},
            {"success": True, "provider": "provider_b", "request_id": "multi-001", "result": "selected", "actions": [action], "metadata": {"source": "provider_b"}},
        ]}
        with patch.object(engine.multi_provider_executor, "execute", new=AsyncMock(return_value=execution)):
            result = await engine.execute(project_id="project", capability="coding", task="create selected.txt", request_id="multi-001", provider_names=["provider_a", "provider_b"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["provider"], "provider_b")
        self.assertEqual(result["execution"]["result"], "selected")
        self.assertEqual(result["execution"]["actions"][0]["name"], "create_file")
        engine.orchestrator.execute.assert_called_once()
        executed_actions = engine.orchestrator.execute.call_args.args[0]
        self.assertEqual(len(executed_actions), 1)
        self.assertEqual(executed_actions[0].name, "create_file")
        engine.orchestrator.execute.assert_called_once_with(executed_actions, request_id="multi-001")
        self.assertEqual(context.tasks[0]["status"], "completed")

    async def test_duplicate_provider_names_are_passed_to_executor_once(self):
        engine, context = self._engine()
        execution = {"success": True, "request_id": "multi-002", "providers": ["provider_a"], "results": [{"success": True, "provider": "provider_a", "request_id": "multi-002", "result": "answer", "actions": [], "metadata": {}, "semantic": {"requires_execution": False}}]}
        with patch.object(engine.multi_provider_executor, "execute", new=AsyncMock(return_value=execution)) as execute:
            result = await engine.execute(project_id="project", capability="research", task="explain the result", request_id="multi-002", provider_names=["provider_a", "provider_a"])
        execute.assert_awaited_once_with(["provider_a"], "explain the result", "multi-002")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["provider"], "provider_a")
        self.assertEqual(result["execution"]["actions"], [])
        self.assertEqual(result["execution"]["semantic"], {"requires_execution": False})
        engine.orchestrator.execute.assert_not_called()
        self.assertEqual(context.tasks[0]["status"], "completed")

    async def test_no_successful_provider_fails_without_executing_actions(self):
        engine, context = self._engine()
        execution = {"success": False, "request_id": "multi-003", "providers": ["provider_a", "provider_b"], "results": [
            {"success": False, "provider": "provider_a", "request_id": "multi-003", "result": "", "actions": [], "reason": "timeout"},
            {"success": False, "provider": "provider_b", "request_id": "multi-003", "result": "", "actions": [], "reason": "disconnected"},
        ]}
        with patch.object(engine.multi_provider_executor, "execute", new=AsyncMock(return_value=execution)):
            result = await engine.execute(project_id="project", capability="coding", task="perform task", request_id="multi-003", provider_names=["provider_a", "provider_b"])
        self.assertEqual(result["status"], "failed")
        self.assertIsNone(result["provider"])
        self.assertEqual(result["execution"]["actions"], [])
        engine.orchestrator.execute.assert_not_called()
        self.assertEqual(context.tasks[0]["status"], "failed")

    async def test_selected_unknown_action_is_rejected_before_orchestrator_without_workspace_effect(self):
        engine, context = self._engine()
        execution = {"success": True, "request_id": "multi-004", "providers": ["provider_a"], "results": [{"success": True, "provider": "provider_a", "request_id": "multi-004", "result": "candidate", "actions": [{"name": "unknown_action", "parameters": {}}]}]}
        with patch.object(engine.multi_provider_executor, "execute", new=AsyncMock(return_value=execution)):
            result = await engine.execute(project_id="project", capability="coding", task="perform task", request_id="multi-004", provider_names=["provider_a"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["provider"], "provider_a")
        self.assertEqual(result["execution"]["actions"], [])
        self.assertIn("Invalid selected provider actions", result["execution"]["reason"])
        engine.orchestrator.execute.assert_not_called()
        self.assertEqual(context.tasks[0]["status"], "failed")

    async def test_single_provider_invalid_success_type_is_rejected_before_actions(self):
        engine, context = self._engine()
        bridge_result = {"success": "true", "provider": "provider_a", "request_id": "single-001", "result": "candidate", "actions": [{"name": "create_file", "parameters": {"path": "blocked.txt"}}]}
        with patch.object(engine.bridge, "execute", new=AsyncMock(return_value=bridge_result)):
            result = await engine.execute(project_id="project", capability="coding", task="create blocked.txt", request_id="single-001", provider_name="provider_a")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["execution"]["reason"], "Invalid provider result")
        engine.orchestrator.execute.assert_not_called()
        self.assertEqual(context.tasks[0]["status"], "failed")

    async def test_single_provider_identity_mismatch_is_rejected_before_actions(self):
        engine, context = self._engine()
        bridge_result = {"success": True, "provider": "other-provider", "request_id": "single-002", "result": "candidate", "actions": []}
        with patch.object(engine.bridge, "execute", new=AsyncMock(return_value=bridge_result)):
            result = await engine.execute(project_id="project", capability="research", task="explain result", request_id="single-002", provider_name="provider_a", semantic_intent=SimpleNamespace(requires_execution=True, operations=[]))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["execution"]["reason"], "Provider identity mismatch")
        engine.orchestrator.execute.assert_not_called()
        self.assertEqual(context.tasks[0]["status"], "failed")

    def test_json_safe_dataclass_avoids_asdict_double_traversal(self):
        @dataclass
        class Nested:
            value: str

        @dataclass
        class Payload:
            nested: Nested
            values: tuple[int, int]

        payload = Payload(nested=Nested("ok"), values=(1, 2))
        self.assertEqual(
            ExecutionEngine._json_safe(payload),
            {"nested": {"value": "ok"}, "values": [1, 2]},
        )

    def test_json_safe_preserves_mapping_key_stringification(self):
        self.assertEqual(
            ExecutionEngine._json_safe({1: "one", "two": {3: "three"}}),
            {"1": "one", "two": {"3": "three"}},
        )


if __name__ == "__main__":
    unittest.main()
