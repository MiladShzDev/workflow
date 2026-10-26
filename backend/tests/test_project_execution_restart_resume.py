import tempfile
import unittest
from pathlib import Path

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
)
from agent.project.project_execution_restart_resume import (
    ProjectExecutionRecoveryContext,
    ProjectExecutionRestartResumeComposer,
    ProjectExecutionRestartResumeError,
)
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionResult
from agent.process_manager import ProcessManager
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.workspace import WorkspaceManager


class FakeActionExecutor(ActionExecutor):
    def __init__(self):
        self.calls = 0

    def execute(self, request):
        self.calls += 1
        return ActionResult(True, "ok", {"return_code": 0})


class ProjectExecutionRestartResumeComposerTests(unittest.TestCase):
    def setUp(self):
        project = Project("project-1", "Demo", "workspace-1")
        mission = Mission("mission-1", project.id, "Build", "Build a demo", ("works",))
        tasks = (
            Task("task-a", mission.id, project.id, "A", "A", ("A",)),
            Task("task-b", mission.id, project.id, "B", "B", ("B",), ("task-a",)),
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=mission,
            project=project,
            tasks=tasks,
        )
        self.model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a", "task-b")),),
        )
        self.identity = ProjectLifecycleIdentity("project-1", "workspace-1")

    def _composer(self, directory):
        workspace = WorkspaceManager(
            project_workspaces_root=Path(directory)
        ).create_project_workspace("project-1", "workspace-1")
        execution_store = ProjectExecutionStateStore(workspace)
        checkpoint_store = ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json")
        return (
            ProjectExecutionRestartResumeComposer(execution_store, checkpoint_store),
            execution_store,
            checkpoint_store,
        )

    def _save_valid_records(self, directory, operation=ProjectLifecycleOperation.TEST, operation_id="op-1"):
        composer, execution_store, checkpoint_store = self._composer(directory)
        execution_store.save(ProjectExecutionState.initial(self.model, workspace_id="workspace-1"))
        checkpoint_store.save(ProjectLifecycleCheckpoint(
            identity=self.identity,
            operation=operation,
            operation_id=operation_id,
            stage=ProjectLifecycleStage.PAUSED,
            step_index=0,
            total_steps=1,
            resume_token=f"operation:{operation_id}",
        ))
        return composer, execution_store, checkpoint_store

    def test_recover_composes_exact_persisted_state_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, _, _ = self._save_valid_records(directory)
            result = composer.recover(self.identity, self.model, "op-1")
            self.assertIsInstance(result, ProjectExecutionRecoveryContext)
            self.assertEqual(
                result.execution_state,
                ProjectExecutionState.initial(self.model, workspace_id="workspace-1"),
            )
            self.assertEqual(result.execution_state.plan_id, "plan-1")
            self.assertEqual(
                tuple(task.task_id for task in result.execution_state.tasks),
                ("task-a", "task-b"),
            )
            self.assertEqual(result.checkpoint.operation_id, "op-1")
            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.PAUSED)

    def test_recover_preserves_task_progress_without_reconstruction(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, checkpoint_store = self._save_valid_records(directory)
            original = ProjectExecutionState.initial(self.model, workspace_id="workspace-1")
            progressed = ProjectExecutionState(
                original.project_id,
                original.workspace_id,
                original.plan_id,
                original.status.PAUSED,
                original.current_phase_id,
                original.current_batch_id,
                None,
                (
                    ProjectTaskExecutionState("task-a", TaskStatus.COMPLETED),
                    ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
                ),
                original.verification_status,
                original.verification_reason,
                original.recovery_attempts,
                original.replan_attempts,
            )
            execution_store.save(progressed)
            checkpoint = checkpoint_store.load(self.identity)
            self.assertIsNotNone(checkpoint)
            result = composer.recover(self.identity, self.model, checkpoint.operation_id)
            self.assertEqual(result.execution_state, progressed)

    def test_identity_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, _, _ = self._save_valid_records(directory)
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.recover(
                    ProjectLifecycleIdentity("project-2", "workspace-1"),
                    self.model,
                    "op-1",
                )

    def test_missing_execution_state_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, _, checkpoint_store = self._composer(directory)
            checkpoint_store.save(ProjectLifecycleCheckpoint(
                identity=self.identity,
                operation=ProjectLifecycleOperation.TEST,
                operation_id="op-1",
                stage=ProjectLifecycleStage.PAUSED,
                step_index=0,
                total_steps=1,
                resume_token="operation:op-1",
            ))
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.recover(self.identity, self.model, "op-1")

    def test_missing_checkpoint_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, _ = self._composer(directory)
            execution_store.save(ProjectExecutionState.initial(self.model, workspace_id="workspace-1"))
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.recover(self.identity, self.model, "op-1")

    def test_checkpoint_operation_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, _, _ = self._save_valid_records(directory, operation_id="op-2")
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.recover(self.identity, self.model, "op-1")

    def test_checkpoint_must_be_paused(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, _, checkpoint_store = self._save_valid_records(directory)
            checkpoint_store.save(ProjectLifecycleCheckpoint(
                identity=self.identity,
                operation=ProjectLifecycleOperation.TEST,
                operation_id="op-1",
                stage=ProjectLifecycleStage.TESTING,
                step_index=0,
                total_steps=1,
                resume_token="operation:op-1",
            ))
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.recover(self.identity, self.model, "op-1")

    def test_invalid_resume_token_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, _, checkpoint_store = self._save_valid_records(directory)
            checkpoint_store.save(ProjectLifecycleCheckpoint(
                identity=self.identity,
                operation=ProjectLifecycleOperation.TEST,
                operation_id="op-1",
                stage=ProjectLifecycleStage.PAUSED,
                step_index=0,
                total_steps=1,
                resume_token="wrong-token",
            ))
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.recover(self.identity, self.model, "op-1")

    def test_execution_state_task_coverage_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, checkpoint_store = self._save_valid_records(directory)
            wrong_model = ProjectExecutionModel.from_project_plan(
                plan=ProjectPlan.from_tasks(
                    plan_id="plan-2",
                    mission=Mission("mission-2", "project-1", "Other", "Other", ("works",)),
                    project=Project("project-1", "Demo", "workspace-1"),
                    tasks=(Task("other-task", "mission-2", "project-1", "Other", "Other", ("works",)),),
                ),
                phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
                batches=(ProjectBatch("batch-1", "phase-1", 1, ("other-task",)),),
            )
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.recover(self.identity, wrong_model, "op-1")
            self.assertIsNotNone(checkpoint_store.load(self.identity))
            self.assertIsNotNone(execution_store.load())

    def test_verify_operation_is_not_resumable(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, _, _ = self._save_valid_records(
                directory,
                operation=ProjectLifecycleOperation.VERIFY,
            )
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.recover(self.identity, self.model, "op-1")

    def _paused_state(self):
        return ProjectExecutionState(
            "project-1",
            "workspace-1",
            "plan-1",
            ProjectExecutionStatus.PAUSED,
            "phase-1",
            "batch-1",
            None,
            (
                ProjectTaskExecutionState("task-a", TaskStatus.READY, attempt_count=1),
                ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
            ),
            ProjectExecutionVerificationStatus.NOT_STARTED,
        )

    def test_resume_requires_explicit_task_binding_and_persists_running_before_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, checkpoint_store = self._save_valid_records(directory)
            execution_store.save(self._paused_state())

            class ObservingExecutor(ProjectLifecycleExecutor):
                def __init__(self, action_executor, process_manager, checkpoint_store, store):
                    super().__init__(action_executor, process_manager, checkpoint_store)
                    self.store = store
                    self.observed_status = None

                def resume(self, state, operation_id, *, timeout=120):
                    self.observed_status = self.store.load()
                    return super().resume(state, operation_id, timeout=timeout)

            action_executor = FakeActionExecutor()
            executor = ObservingExecutor(action_executor, ProcessManager(), checkpoint_store, execution_store)
            result = composer.resume(self.identity, self.model, "op-1", "task-a", executor)
            self.assertEqual(result.state.stage, ProjectLifecycleStage.READY)
            self.assertEqual(action_executor.calls, 1)
            self.assertEqual(executor.observed_status.status, ProjectExecutionStatus.RUNNING)
            self.assertEqual(executor.observed_status.active_task_id, "task-a")
            self.assertEqual(execution_store.load().status, ProjectExecutionStatus.READY)
            self.assertEqual(execution_store.load().task_state("task-a").status, TaskStatus.READY)
            self.assertFalse(checkpoint_store.exists(self.identity))

    def test_resume_rejects_missing_or_invalid_task_binding_before_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, checkpoint_store = self._save_valid_records(directory)
            execution_store.save(self._paused_state())
            action_executor = FakeActionExecutor()
            executor = ProjectLifecycleExecutor(action_executor, ProcessManager(), checkpoint_store)
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.resume(self.identity, self.model, "op-1", "missing", executor)
            self.assertEqual(action_executor.calls, 0)

            execution_store.save(ProjectExecutionState(
                "project-1", "workspace-1", "plan-1", ProjectExecutionStatus.PAUSED,
                "phase-1", "batch-1", None,
                (
                    ProjectTaskExecutionState("task-a", TaskStatus.COMPLETED, verification_status=ProjectExecutionVerificationStatus.VERIFIED),
                    ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
                ),
                ProjectExecutionVerificationStatus.NOT_STARTED,
            ))
            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.resume(self.identity, self.model, "op-1", "task-a", executor)
            self.assertEqual(action_executor.calls, 0)

    def test_resume_cancellation_persists_paused_state_and_keeps_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, checkpoint_store = self._save_valid_records(directory)
            execution_store.save(self._paused_state())

            class CancelExecutor(ActionExecutor):
                def __init__(self):
                    self.calls = 0
                def execute(self, request):
                    self.calls += 1
                    return ActionResult(False, "cancelled", {"cancelled": True})

            executor = ProjectLifecycleExecutor(CancelExecutor(), ProcessManager(), checkpoint_store)
            result = composer.resume(self.identity, self.model, "op-1", "task-a", executor)
            self.assertEqual(result.state.stage, ProjectLifecycleStage.PAUSED)
            persisted = execution_store.load()
            self.assertEqual(persisted.status, ProjectExecutionStatus.PAUSED)
            self.assertIsNone(persisted.active_task_id)
            self.assertEqual(persisted.task_state("task-a").status, TaskStatus.READY)
            self.assertTrue(checkpoint_store.exists(self.identity))

    def test_resume_terminal_failure_persists_failed_state_without_stale_running(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, checkpoint_store = self._save_valid_records(directory)
            execution_store.save(self._paused_state())

            class FailExecutor(ActionExecutor):
                def __init__(self):
                    self.calls = 0

                def execute(self, request):
                    self.calls += 1
                    return ActionResult(False, "failed", {"return_code": 1})

            executor = ProjectLifecycleExecutor(FailExecutor(), ProcessManager(), checkpoint_store)
            result = composer.resume(self.identity, self.model, "op-1", "task-a", executor)
            self.assertEqual(result.state.stage, ProjectLifecycleStage.FAILED)
            persisted = execution_store.load()
            self.assertEqual(persisted.status, ProjectExecutionStatus.FAILED)
            self.assertIsNone(persisted.active_task_id)
            self.assertEqual(persisted.task_state("task-a").status, TaskStatus.FAILED)
            self.assertFalse(checkpoint_store.exists(self.identity))

    def test_resume_persistence_failure_prevents_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, checkpoint_store = self._save_valid_records(directory)
            execution_store.save(self._paused_state())

            class FailingStore(ProjectExecutionStateStore):
                def save(self, state):
                    raise RuntimeError("disk unavailable")

            failing_store = FailingStore(execution_store._workspace)
            failing_composer = ProjectExecutionRestartResumeComposer(failing_store, checkpoint_store)
            action_executor = FakeActionExecutor()
            executor = ProjectLifecycleExecutor(action_executor, ProcessManager(), checkpoint_store)
            with self.assertRaises(ProjectExecutionRestartResumeError):
                failing_composer.resume(self.identity, self.model, "op-1", "task-a", executor)
            self.assertEqual(action_executor.calls, 0)

    def test_revision_binding_survives_resume_and_exact_version_is_required(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, checkpoint_store = self._save_valid_records(directory)
            original = self._paused_state()
            bound = ProjectExecutionState(
                project_id=original.project_id,
                workspace_id=original.workspace_id,
                plan_id=original.plan_id,
                status=original.status,
                current_phase_id=original.current_phase_id,
                current_batch_id=original.current_batch_id,
                active_task_id=original.active_task_id,
                tasks=original.tasks,
                verification_status=original.verification_status,
                verification_reason=original.verification_reason,
                recovery_attempts=original.recovery_attempts,
                replan_attempts=original.replan_attempts,
                plan_revision_id=original.plan_revision_id,
                execution_lineage_id=original.execution_lineage_id,
                active_revision=original.active_revision,
                project_version="project-version-v2",
                project_revision_id="revision-v2",
            )
            execution_store.save(bound)
            self.assertEqual(execution_store.load().project_version, "project-version-v2")
            self.assertEqual(execution_store.load().project_revision_id, "revision-v2")

            with self.assertRaises(ProjectExecutionRestartResumeError):
                composer.resume(
                    self.identity,
                    self.model,
                    "op-1",
                    "task-a",
                    ProjectLifecycleExecutor(FakeActionExecutor(), ProcessManager(), checkpoint_store),
                    expected_project_version="project-version-v1",
                    expected_project_revision_id="revision-v2",
                )

    def test_recovery_does_not_mutate_persisted_records(self):
        with tempfile.TemporaryDirectory() as directory:
            composer, execution_store, checkpoint_store = self._save_valid_records(directory)
            before_state = execution_store.load()
            before_checkpoint = checkpoint_store.load(self.identity)
            result = composer.recover(self.identity, self.model, "op-1")
            self.assertEqual(result.execution_state, before_state)
            self.assertEqual(result.checkpoint, before_checkpoint)
            self.assertEqual(execution_store.load(), before_state)
            self.assertEqual(checkpoint_store.load(self.identity), before_checkpoint)


if __name__ == "__main__":
    unittest.main()
