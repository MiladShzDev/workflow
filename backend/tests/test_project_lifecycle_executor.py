import tempfile
import unittest
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionResult
from agent.actions.process import ProcessAction
from agent.actions.registry import ActionRegistry
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.process_manager import ProcessManager
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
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
        checkpoint_store = ProjectLifecycleCheckpointStore(Path(workspace_path) / "checkpoints.json")
        return ProjectLifecycleExecutor(action_executor, process_manager, checkpoint_store)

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


    def test_success_deletes_operation_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint_store = ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json")

            class FakeActionExecutor(ActionExecutor):
                def __init__(self):
                    pass

                def execute(self, request):
                    return ActionResult(True, "ok", {"return_code": 0})

            executor = ProjectLifecycleExecutor(FakeActionExecutor(), ProcessManager(), checkpoint_store)
            result = executor.execute(self._ready_state(), ProjectLifecycleOperation.TEST, "op-success")
            self.assertEqual(result.state.stage, ProjectLifecycleStage.READY)
            self.assertFalse(checkpoint_store.exists(self._ready_state().identity))

    def test_cancellation_persists_paused_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint_store = ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json")

            class FakeActionExecutor(ActionExecutor):
                def __init__(self):
                    pass

                def execute(self, request):
                    return ActionResult(False, "cancelled", {"cancelled": True})

            executor = ProjectLifecycleExecutor(FakeActionExecutor(), ProcessManager(), checkpoint_store)
            result = executor.execute(self._ready_state(), ProjectLifecycleOperation.TEST, "op-pause")
            self.assertEqual(result.state.stage, ProjectLifecycleStage.PAUSED)
            checkpoint = checkpoint_store.load(self._ready_state().identity)
            self.assertIsNotNone(checkpoint)
            self.assertEqual(checkpoint.operation_id, "op-pause")
            self.assertEqual(checkpoint.stage, ProjectLifecycleStage.PAUSED)

    def test_resume_requires_matching_persisted_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint_store = ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json")

            class FakeActionExecutor(ActionExecutor):
                def __init__(self):
                    self.calls = 0

                def execute(self, request):
                    self.calls += 1
                    return ActionResult(True, "ok", {"return_code": 0})

            action_executor = FakeActionExecutor()
            executor = ProjectLifecycleExecutor(action_executor, ProcessManager(), checkpoint_store)
            identity = self._ready_state().identity
            checkpoint_store.save(ProjectLifecycleCheckpoint(
                identity=identity, operation=ProjectLifecycleOperation.TEST,
                operation_id="op-resume", stage=ProjectLifecycleStage.PAUSED,
                step_index=0, total_steps=1, resume_token="operation:op-resume",
            ))
            result = executor.resume(
                ProjectLifecycleState(identity, ProjectLifecycleStage.PAUSED, ProjectLifecycleOperation.TEST, "op-resume"),
                "op-resume",
            )
            self.assertEqual(result.state.stage, ProjectLifecycleStage.READY)
            self.assertEqual(action_executor.calls, 1)
            self.assertFalse(checkpoint_store.exists(identity))

    def test_resume_fails_closed_when_checkpoint_is_missing_or_mismatched(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint_store = ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json")

            class FakeActionExecutor(ActionExecutor):
                def __init__(self):
                    pass

                def execute(self, request):
                    return ActionResult(True, "ok", {})

            executor = ProjectLifecycleExecutor(FakeActionExecutor(), ProcessManager(), checkpoint_store)
            state = ProjectLifecycleState(
                self._ready_state().identity, ProjectLifecycleStage.PAUSED,
                ProjectLifecycleOperation.TEST, "op-1",
            )
            with self.assertRaises(ValueError):
                executor.resume(state, "op-1")
            checkpoint_store.save(ProjectLifecycleCheckpoint(
                identity=state.identity, operation=ProjectLifecycleOperation.TEST,
                operation_id="op-2", stage=ProjectLifecycleStage.PAUSED,
                step_index=0, total_steps=1, resume_token="operation:op-2",
            ))
            with self.assertRaises(ValueError):
                executor.resume(state, "op-1")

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
                ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json"),
            )
            self.assertEqual(executor.cancel("op-1"), 1)
            self.assertEqual(process_manager.operation_id, "op-1")


if __name__ == "__main__":
    unittest.main()
