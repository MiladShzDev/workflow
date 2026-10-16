from types import SimpleNamespace
import unittest

from agent.actions.models import ActionResult
from agent.domain.models import Task, TaskStatus
from agent.domain.task_output_contract import TaskOutputContract, TaskOutputContractBinding, TaskOutputMode
from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationKind,
)
from agent.runtime.project_execution_application import _ProductionTaskExecutor, ProjectExecutionApplicationBoundary


class _FakeActionExecutor:
    def __init__(self):
        self.requests = []

    def execute(self, request):
        self.requests.append(request)
        return ActionResult(True, "ok")


class _FakeRuntime:
    async def execute(self, *, outcome, prompt, bridge):
        return SimpleNamespace(
            status=SimpleNamespace(value="completed"),
            terminal_reason="provider_execution_completed",
            selected_provider_id="specialist",
            response={
                "result": "done",
                "actions": [
                    {"name": "write_file", "parameters": {"path": "README.md", "content": "# demo"}}
                ],
            },
        )


class ProviderProjectExecutionRegressionTests(unittest.IsolatedAsyncioTestCase):
    def _task(self):
        return Task(
            id="task-1",
            mission_id="mission-1",
            project_id="project-1",
            title="Write project documentation",
            description="Create the README for the project.",
            acceptance_criteria=("README.md exists",),
        )

    def test_provider_planned_models_use_provider_execution_for_each_task(self):
        model = SimpleNamespace(
            task_graph=SimpleNamespace(task_ids=("task-1", "task-2", "task-3"))
        )
        kinds = ProjectExecutionApplicationBoundary._operation_kinds(
            model,
            provider_planned=True,
        )
        self.assertEqual(
            kinds,
            {
                "task-1": ProjectExecutableOperationKind.PROVIDER_EXECUTION,
                "task-2": ProjectExecutableOperationKind.PROVIDER_EXECUTION,
                "task-3": ProjectExecutableOperationKind.PROVIDER_EXECUTION,
            },
        )

    async def test_provider_execution_normalizes_and_executes_actions_only(self):
        action_executor = _FakeActionExecutor()
        executor = _ProductionTaskExecutor(action_executor, object())
        executor._provider_bridge = object()
        executor._provider_runtime = _FakeRuntime()

        task = self._task()
        operation = ProjectExecutableOperation(
            task_id=task.id,
            project_id=task.project_id,
            workspace_id="workspace-1",
            kind=ProjectExecutableOperationKind.PROVIDER_EXECUTION,
        )
        routing = SimpleNamespace(
            outcome=SimpleNamespace(
                session=SimpleNamespace(provider_id="specialist"),
            )
        )

        result = await executor.execute(
            task=task,
            operation=operation,
            routing=routing,
        )

        self.assertEqual(result.status, TaskStatus.COMPLETED)
        self.assertEqual(len(action_executor.requests), 1)
        self.assertEqual(action_executor.requests[0].name, "write_file")
        self.assertEqual(action_executor.requests[0].parameters["path"], "README.md")
        self.assertEqual(executor.provider_result_for(task.id)["provider"], "specialist")


    async def test_invalid_registered_artifact_is_rejected_before_action_execution(self):
        action_executor = _FakeActionExecutor()
        contract = TaskOutputContract(
            task_id="task-1",
            relative_path="reports/result.json",
            mode=TaskOutputMode.CREATE_FILE,
        )
        executor = _ProductionTaskExecutor(
            action_executor,
            object(),
            output_contract_binding=TaskOutputContractBinding((contract,)),
        )
        executor._provider_bridge = object()
        executor._provider_runtime = _FakeRuntime()

        task = self._task()
        operation = ProjectExecutableOperation(
            task_id=task.id,
            project_id=task.project_id,
            workspace_id="workspace-1",
            kind=ProjectExecutableOperationKind.PROVIDER_EXECUTION,
        )
        routing = SimpleNamespace(
            outcome=SimpleNamespace(session=SimpleNamespace(provider_id="specialist"))
        )

        result = await executor.execute(task=task, operation=operation, routing=routing)

        self.assertEqual(result.status, TaskStatus.FAILED)
        self.assertIn("output contract binding failed", result.reason)
        self.assertEqual(action_executor.requests, [])

    async def test_provider_execution_without_actions_fails_closed(self):
        class EmptyRuntime(_FakeRuntime):
            async def execute(self, *, outcome, prompt, bridge):
                return SimpleNamespace(
                    status=SimpleNamespace(value="completed"),
                    terminal_reason="provider_execution_completed",
                    selected_provider_id="specialist",
                    response={"result": "I completed it", "actions": []},
                )

        executor = _ProductionTaskExecutor(_FakeActionExecutor(), object())
        executor._provider_bridge = object()
        executor._provider_runtime = EmptyRuntime()

        task = self._task()
        operation = ProjectExecutableOperation(
            task_id=task.id,
            project_id=task.project_id,
            workspace_id="workspace-1",
            kind=ProjectExecutableOperationKind.PROVIDER_EXECUTION,
        )
        routing = SimpleNamespace(
            outcome=SimpleNamespace(session=SimpleNamespace(provider_id="specialist"))
        )

        result = await executor.execute(
            task=task,
            operation=operation,
            routing=routing,
        )

        self.assertEqual(result.status, TaskStatus.FAILED)
        self.assertIn("without executable actions", result.reason)


if __name__ == "__main__":
    unittest.main()
