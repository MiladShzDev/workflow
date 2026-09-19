import tempfile
import unittest

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionResult
from agent.actions.process import ProcessAction
from agent.actions.registry import ActionRegistry
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.process_manager import ProcessManager
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.workspace import WorkspaceManager


class ProjectLifecycleExecutorTests(unittest.TestCase):
    def _executor(self, workspace_path, action_executor=None, process_manager=None):
        workspace = WorkspaceManager()
        workspace.set_workspace(workspace_path)
        process_manager = process_manager or ProcessManager()
        if action_executor is None:
            registry = ActionRegistry()
            registry.register(ProcessAction(process_manager, workspace))
            action_executor = ActionExecutor(registry, workspace)
        return ProjectLifecycleExecutor(action_executor, process_manager)

    def _ready_state(self):
        return ProjectLifecycleState(
            ProjectLifecycleIdentity("project-1", "workspace-1"),
            ProjectLifecycleStage.READY,
        )

    def test_build_maps_to_flutter_build_and_returns_ready_on_success(self):
        class FakeActionExecutor(ActionExecutor):
            def __init__(self):
                pass

            def execute(self, request):
                self.request = request
                return ActionResult(True, "ok", {"return_code": 0})

        with tempfile.TemporaryDirectory() as directory:
            action_executor = FakeActionExecutor()
            result = self._executor(directory, action_executor).execute(
                self._ready_state(),
                ProjectLifecycleOperation.BUILD,
                "op-build",
            )

        self.assertEqual(result.action_result.success, True)
        self.assertEqual(action_executor.request.name, "process")
        self.assertEqual(
            action_executor.request.parameters["arguments"],
            ["build"],
        )
        self.assertEqual(result.state.stage, ProjectLifecycleStage.READY)

    def test_test_lint_and_format_have_deterministic_process_mapping(self):
        class FakeActionExecutor(ActionExecutor):
            def __init__(self):
                self.requests = []

            def execute(self, request):
                self.requests.append(request)
                return ActionResult(True, "ok", {})

        expected = {
            ProjectLifecycleOperation.TEST: ("flutter", ["test"]),
            ProjectLifecycleOperation.LINT: ("flutter", ["analyze"]),
            ProjectLifecycleOperation.FORMAT: (
                "dart",
                ["format", "--output=none", "--set-exit-if-changed", "."],
            ),
        }

        with tempfile.TemporaryDirectory() as directory:
            action_executor = FakeActionExecutor()
            executor = self._executor(directory, action_executor)
            for operation, (executable, arguments) in expected.items():
                result = executor.execute(
                    self._ready_state(),
                    operation,
                    f"op-{operation.value}",
                )
                request = action_executor.requests[-1]
                self.assertEqual(request.parameters["executable"], executable)
                self.assertEqual(request.parameters["arguments"], arguments)
                self.assertEqual(result.state.stage, ProjectLifecycleStage.READY)

    def test_failure_transitions_to_failed(self):
        class FakeActionExecutor(ActionExecutor):
            def __init__(self):
                pass

            def execute(self, request):
                return ActionResult(False, "process failed", {"return_code": 1})

        with tempfile.TemporaryDirectory() as directory:
            result = self._executor(directory, FakeActionExecutor()).execute(
                self._ready_state(),
                ProjectLifecycleOperation.TEST,
                "op-test",
            )

        self.assertFalse(result.action_result.success)
        self.assertEqual(result.state.stage, ProjectLifecycleStage.FAILED)
        self.assertIsNone(result.state.operation)

    def test_execution_is_workspace_scoped(self):
        class FakeActionExecutor(ActionExecutor):
            def __init__(self):
                pass

            def execute(self, request):
                self.request = request
                return ActionResult(True, "ok", {})

        with tempfile.TemporaryDirectory() as directory:
            action_executor = FakeActionExecutor()
            self._executor(directory, action_executor).execute(
                self._ready_state(),
                ProjectLifecycleOperation.TEST,
                "op-test",
            )

        self.assertEqual(action_executor.request.parameters["cwd"], ".")

    def test_non_ready_state_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            state = ProjectLifecycleState(
                ProjectLifecycleIdentity("project-1", "workspace-1"),
                ProjectLifecycleStage.FAILED,
            )
            with self.assertRaises(ValueError):
                self._executor(directory).execute(
                    state,
                    ProjectLifecycleOperation.TEST,
                    "op-test",
                )

    def test_verify_is_out_of_scope_for_this_batch(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                self._executor(directory).execute(
                    self._ready_state(),
                    ProjectLifecycleOperation.VERIFY,
                    "op-verify",
                )

    def test_cancel_delegates_to_process_manager(self):
        class FakeProcessManager(ProcessManager):
            def __init__(self):
                pass

            def cancel(self, operation_id):
                self.operation_id = operation_id
                return 1

        process_manager = FakeProcessManager()
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager()
            workspace.set_workspace(directory)
            registry = ActionRegistry()
            registry.register(ProcessAction(process_manager, workspace))
            executor = ProjectLifecycleExecutor(
                ActionExecutor(registry, workspace),
                process_manager,
            )
            self.assertEqual(executor.cancel("op-1"), 1)
            self.assertEqual(process_manager.operation_id, "op-1")


if __name__ == "__main__":
    unittest.main()
