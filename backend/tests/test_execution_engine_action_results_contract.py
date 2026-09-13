import unittest
from unittest.mock import AsyncMock, Mock, patch

from agent.actions.models import ActionExecutionResult, ActionResult
from agent.actions.protocol import ActionProtocol
from agent.execution.execution_engine import ExecutionEngine
from agent.orchestrator import Orchestrator


class FakeContext:
    def __init__(self):
        self.tasks = []
        self.file_changes = []

    def add_task(self, task):
        self.tasks.append({"task": task, "status": "created"})

    def add_file_change(self, file, action):
        self.file_changes.append({"file": file, "action": action})

    def get_context(self):
        return {"tasks": self.tasks, "file_changes": self.file_changes}

    def update_task(self, index, status, message, execution, actions):
        self.tasks[index].update(
            status=status,
            message=message,
            execution=execution,
            actions=actions,
        )


class ExecutionEngineActionResultsContractTests(unittest.IsolatedAsyncioTestCase):
    def _engine(self):
        context = FakeContext()
        orchestrator = Orchestrator.__new__(Orchestrator)
        engine = ExecutionEngine(orchestrator, context)
        return engine, context

    def _action(self, name="create_file", path="a.txt"):
        return ActionProtocol.normalize(
            {"name": name, "parameters": {"path": path}}
        )

    def _executed(self, action, result):
        return ActionExecutionResult(request=action, result=result)

    async def _execute(self, engine, context, actions):
        context.add_task("test task")
        return await engine._execute_actions(
            project_id="project",
            task="test task",
            request_id="contract-test",
            provider="local",
            route={"provider": "local"},
            actions=actions,
            task_index=0,
            context=context,
            execution_result={
                "result": "",
                "metadata": {},
                "raw": None,
                "semantic": None,
            },
            event_type="action_executed",
            started_event_type=None,
            completion_message="completed",
            failure_message="failed",
        )

    async def test_orchestrator_exception_fails_closed_and_updates_task(self):
        engine, context = self._engine()
        engine.orchestrator.execute = Mock(
            side_effect=RuntimeError("orchestrator boom")
        )

        result = await self._execute(engine, context, [self._action()])

        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["reason"],
            "Orchestrator execution failed: orchestrator boom",
        )
        self.assertEqual(context.tasks[0]["status"], "failed")
        self.assertEqual(result["execution"]["actions"], [])

    async def test_non_list_orchestrator_result_fails_closed(self):
        engine, context = self._engine()
        engine.orchestrator.execute = Mock(return_value=None)

        result = await self._execute(engine, context, [self._action()])

        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["reason"],
            "Invalid orchestrator result collection",
        )
        self.assertEqual(context.tasks[0]["status"], "failed")

    async def test_empty_orchestrator_result_fails_closed(self):
        engine, context = self._engine()
        engine.orchestrator.execute = Mock(return_value=[])

        result = await self._execute(engine, context, [self._action()])

        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["reason"],
            "Invalid orchestrator result count",
        )
        self.assertEqual(context.tasks[0]["status"], "failed")

    async def test_too_many_orchestrator_results_fail_before_action_events(self):
        engine, context = self._engine()
        actions = [self._action()]
        engine.orchestrator.execute = Mock(
            return_value=[
                self._executed(actions[0], ActionResult(success=True, message="ok")),
                self._executed(actions[0], ActionResult(success=True, message="unexpected")),
            ]
        )

        with patch(
            "agent.execution.execution_engine.event_manager.publish",
            new=AsyncMock(),
        ) as publish:
            result = await self._execute(engine, context, actions)

        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["reason"],
            "Invalid orchestrator result count",
        )
        self.assertEqual(context.tasks[0]["status"], "failed")
        action_events = [
            call
            for call in publish.await_args_list
            if call.args[0].get("type") == "action_executed"
        ]
        self.assertEqual(action_events, [])

    async def test_malformed_action_result_fails_before_action_events(self):
        engine, context = self._engine()
        engine.orchestrator.execute = Mock(
            return_value=[{"success": True, "message": "ok", "data": {}}]
        )

        with patch(
            "agent.execution.execution_engine.event_manager.publish",
            new=AsyncMock(),
        ) as publish:
            result = await self._execute(engine, context, [self._action()])

        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["reason"],
            "Invalid orchestrator action result",
        )
        self.assertEqual(context.tasks[0]["status"], "failed")
        action_events = [
            call
            for call in publish.await_args_list
            if call.args[0].get("type") == "action_executed"
        ]
        self.assertEqual(action_events, [])

    async def test_valid_action_results_preserve_action_identity(self):
        engine, context = self._engine()
        action = self._action()
        engine.orchestrator.execute = Mock(
            return_value=[
                self._executed(
                    action,
                    ActionResult(
                        success=True,
                        message="created",
                        data={"path": "a.txt"},
                    ),
                )
            ]
        )

        with patch(
            "agent.execution.execution_engine.event_manager.publish",
            new=AsyncMock(),
        ) as publish:
            result = await self._execute(engine, context, [action])

        self.assertEqual(result["status"], "completed")
        self.assertTrue(result["execution"]["success"])
        self.assertEqual(result["execution"]["actions"][0]["name"], "create_file")
        self.assertEqual(result["execution"]["actions"][0]["data"]["path"], "a.txt")
        self.assertEqual(context.tasks[0]["status"], "completed")
        self.assertEqual(context.file_changes, [{"file": "a.txt", "action": "create_file"}])
        action_events = [
            call
            for call in publish.await_args_list
            if call.args[0].get("type") == "action_executed"
        ]
        self.assertEqual(len(action_events), 1)

    async def test_reordered_orchestrator_results_keep_correct_action_identity(self):
        engine, context = self._engine()
        command = self._action("command", "command.txt")
        write = self._action("write_file", "write.txt")
        engine.orchestrator.execute = Mock(
            return_value=[
                self._executed(
                    write,
                    ActionResult(success=True, message="written", data={"path": "write.txt"}),
                ),
                self._executed(
                    command,
                    ActionResult(success=False, message="command failed", data={}),
                ),
            ]
        )

        result = await self._execute(engine, context, [command, write])

        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["actions"],
            [
                {
                    "name": "write_file",
                    "success": True,
                    "message": "written",
                    "data": {"path": "write.txt"},
                },
                {
                    "name": "command",
                    "success": False,
                    "message": "command failed",
                    "data": {},
                },
            ],
        )
        self.assertEqual(
            context.file_changes,
            [{"file": "write.txt", "action": "write_file"}],
        )

    async def test_failed_action_result_is_preserved_and_marks_execution_failed(self):
        engine, context = self._engine()
        action = self._action()
        engine.orchestrator.execute = Mock(
            return_value=[
                self._executed(
                    action,
                    ActionResult(
                        success=False,
                        message="Action not registered",
                        data={},
                    ),
                )
            ]
        )

        result = await self._execute(engine, context, [action])

        self.assertEqual(result["status"], "failed")
        self.assertFalse(result["execution"]["success"])
        self.assertEqual(result["execution"]["actions"][0]["name"], "create_file")
        self.assertFalse(result["execution"]["actions"][0]["success"])
        self.assertEqual(result["execution"]["actions"][0]["message"], "Action not registered")
        self.assertEqual(context.tasks[0]["status"], "failed")


if __name__ == "__main__":
    unittest.main()
