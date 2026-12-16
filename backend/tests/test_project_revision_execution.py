from datetime import datetime, timezone
import tempfile
import unittest
from unittest.mock import Mock

from agent.domain.models import Task, TaskStatus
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
from agent.domain.project_revision import ProjectChangeRequest, ProjectRevisionTargetKind
from agent.domain.project_revision_control import ProjectVersionedState, ProjectVersioningBoundary
from agent.domain.project_revision_execution import (
    ProjectRevisionExecutionBoundary,
    ProjectRevisionExecutionError,
    ProjectRevisionExecutionStage,
)
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.domain.project_revision_transaction import (
    ProjectRevisionTransactionBoundary,
    ProjectRevisionTransactionStage,
)


class ProjectRevisionExecutionBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.identity = ProjectLifecycleIdentity("project-1", "workspace-1")
        self.state = ProjectExecutionState(
            project_id="project-1",
            workspace_id="workspace-1",
            plan_id="plan-1",
            status=ProjectExecutionStatus.PAUSED,
            current_phase_id="phase-1",
            current_batch_id="batch-1",
            active_task_id=None,
            tasks=(
                ProjectTaskExecutionState("task-a", TaskStatus.READY),
                ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
            ),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            project_version="v1",
            project_revision_id="revision-v1",
        )
        self.checkpoint = ProjectLifecycleCheckpoint(
            identity=self.identity,
            operation=ProjectLifecycleOperation.TEST,
            operation_id="op-1",
            stage=ProjectLifecycleStage.PAUSED,
            step_index=0,
            total_steps=1,
            resume_token="operation:op-1",
        )
        request = ProjectChangeRequest(
            request_id="request-1",
            project_id="project-1",
            target_kind=ProjectRevisionTargetKind.FILE,
            target_reference="src/app.py",
            requested_change="change",
            base_project_version="v1",
            created_at=datetime.now(timezone.utc),
            idempotency_key="idem-1",
        )
        candidate = ProjectVersioningBoundary().prepare(
            request,
            current_project_version="v1",
            revision_id="revision-v2",
            resulting_project_version="v2",
        )
        revision_state = ProjectVersionedState(
            project_id="project-1",
            workspace_id="workspace-1",
            project_version="v2",
            parent_project_version="v1",
            revision_id="revision-v2",
            change_request_id="request-1",
            created_at=datetime.now(timezone.utc),
            state_snapshot=(("file:src/app.py", "new"),),
            active_execution_lineage_id=self.state.execution_lineage_id,
        )
        tx_boundary = ProjectRevisionTransactionBoundary()
        self.staged = tx_boundary.stage(candidate, revision_state)
        self.applied = tx_boundary.apply(self.staged)
        self.verified = tx_boundary.verify(self.applied)
        self.committed = tx_boundary.commit(self.verified)
        self.revision_store = Mock()
        self.checkpoint_store = Mock()
        self.execution_store = Mock()
        self.boundary = ProjectRevisionExecutionBoundary(
            checkpoint_store=self.checkpoint_store,
            revision_store=self.revision_store,
            execution_state_store=self.execution_store,
        )

    def test_executing_state_cannot_bind_revision(self):
        running = ProjectExecutionState(
            project_id=self.state.project_id,
            workspace_id=self.state.workspace_id,
            plan_id=self.state.plan_id,
            status=ProjectExecutionStatus.RUNNING,
            current_phase_id=self.state.current_phase_id,
            current_batch_id=self.state.current_batch_id,
            active_task_id="task-a",
            tasks=(
                ProjectTaskExecutionState("task-a", TaskStatus.RUNNING),
                ProjectTaskExecutionState("task-b", TaskStatus.PENDING),
            ),
            verification_status=self.state.verification_status,
            project_version="v1",
            project_revision_id="revision-v1",
        )
        with self.assertRaises(ProjectRevisionExecutionError):
            self.boundary.bind_staged_revision(
                execution_state=running,
                checkpoint=self.checkpoint,
                transaction=self.staged,
            )
        self.checkpoint_store.save.assert_not_called()

    def test_staged_revision_binds_to_existing_pause_checkpoint_without_activation(self):
        context = self.boundary.bind_staged_revision(
            execution_state=self.state,
            checkpoint=self.checkpoint,
            transaction=self.staged,
        )
        saved = self.checkpoint_store.save.call_args.args[0]
        self.assertEqual(context.revision_id, "revision-v2")
        self.assertEqual(context.project_version, "v2")
        self.assertEqual(context.stage, ProjectRevisionExecutionStage.PAUSED)
        self.assertEqual(saved.revision_id, "revision-v2")
        self.assertEqual(saved.revision_project_version, "v2")
        self.assertEqual(saved.revision_stage, ProjectRevisionTransactionStage.STAGED)
        self.assertEqual(self.revision_store.commit.call_count, 0)

    def test_recovery_loads_staged_revision_without_activation(self):
        self.checkpoint_store.load.return_value = ProjectLifecycleCheckpoint(
            identity=self.identity,
            operation=ProjectLifecycleOperation.TEST,
            operation_id="op-1",
            stage=ProjectLifecycleStage.PAUSED,
            step_index=0,
            total_steps=1,
            resume_token="operation:op-1",
            revision_id="revision-v2",
            revision_project_version="v2",
            revision_stage=ProjectRevisionTransactionStage.APPLIED,
        )
        self.revision_store.load_staged.return_value = self.applied
        self.execution_store.load.return_value = self.state
        context = self.boundary.recover(self.identity)
        self.assertEqual(context.revision_id, "revision-v2")
        self.assertEqual(context.transaction_stage, ProjectRevisionTransactionStage.APPLIED)
        self.revision_store.commit.assert_not_called()

    def test_recovery_mismatch_fails_closed(self):
        self.checkpoint_store.load.return_value = self.checkpoint
        self.execution_store.load.return_value = self.state
        with self.assertRaises(ProjectRevisionExecutionError):
            self.boundary.recover(self.identity)
        self.revision_store.load_staged.assert_not_called()

    def test_transaction_stage_is_durably_mirrored_in_checkpoint(self):
        context = self.boundary.bind_staged_revision(
            execution_state=self.state,
            checkpoint=self.checkpoint,
            transaction=self.staged,
        )
        self.checkpoint_store.load.return_value = self.checkpoint_store.save.call_args.args[0]
        updated = self.boundary.persist_transaction_stage(
            context,
            ProjectRevisionTransactionStage.APPLIED,
        )
        saved = self.checkpoint_store.save.call_args.args[0]
        self.assertEqual(updated.transaction_stage, ProjectRevisionTransactionStage.APPLIED)
        self.assertEqual(saved.revision_stage, ProjectRevisionTransactionStage.APPLIED)
        self.assertEqual(saved.revision_id, "revision-v2")
        self.assertEqual(saved.revision_project_version, "v2")

    def test_commit_rebinds_execution_state_to_exact_new_version(self):
        rebound = self.boundary.rebind_after_commit(
            execution_state=self.state,
            committed=self.committed,
        )
        self.assertEqual(rebound.status, ProjectExecutionStatus.PAUSED)
        self.assertEqual(rebound.project_version, "v2")
        self.assertEqual(rebound.project_revision_id, "revision-v2")
        self.assertEqual(rebound.execution_lineage_id, self.state.execution_lineage_id)
        self.assertEqual(rebound.plan_revision_id, self.state.plan_revision_id)

    def test_noncommitted_revision_cannot_rebind_execution_state(self):
        with self.assertRaises(ProjectRevisionExecutionError):
            self.boundary.rebind_after_commit(
                execution_state=self.state,
                committed=self.verified,
            )

    def test_revision_lineage_mismatch_fails_closed(self):
        mismatched = ProjectVersionedState(
            project_id="project-1",
            workspace_id="workspace-1",
            project_version="v2",
            parent_project_version="v1",
            revision_id="revision-v2",
            change_request_id="request-1",
            created_at=datetime.now(timezone.utc),
            state_snapshot=(("file:src/app.py", "new"),),
            active_execution_lineage_id="different-lineage",
        )
        transaction = ProjectRevisionTransactionBoundary().stage(self.staged.candidate, mismatched)
        with self.assertRaises(ProjectRevisionExecutionError):
            self.boundary.bind_staged_revision(
                execution_state=self.state,
                checkpoint=self.checkpoint,
                transaction=transaction,
            )


    def test_revision_binding_survives_checkpoint_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProjectLifecycleCheckpointStore(f"{directory}/checkpoints.json")
            bound = ProjectLifecycleCheckpoint(
                identity=self.identity,
                operation=ProjectLifecycleOperation.TEST,
                operation_id="op-1",
                stage=ProjectLifecycleStage.PAUSED,
                step_index=0,
                total_steps=1,
                resume_token="operation:op-1",
                revision_id="revision-v2",
                revision_project_version="v2",
                revision_stage=ProjectRevisionTransactionStage.APPLIED,
            )
            store.save(bound)
            recovered = store.load(self.identity)
            self.assertIsNotNone(recovered)
            self.assertEqual(recovered.revision_id, "revision-v2")
            self.assertEqual(recovered.revision_project_version, "v2")
            self.assertEqual(recovered.revision_stage, ProjectRevisionTransactionStage.APPLIED)

    def test_stage_transitions_are_deterministic(self):
        revising = self.boundary.mark_stage(
            self.boundary.bind_staged_revision(
                execution_state=self.state,
                checkpoint=self.checkpoint,
                transaction=self.staged,
            ),
            ProjectRevisionExecutionStage.REVISING,
        )
        impact = self.boundary.mark_stage(revising, ProjectRevisionExecutionStage.IMPACT_ANALYSIS)
        prepared = self.boundary.mark_stage(impact, ProjectRevisionExecutionStage.PREPARED)
        self.assertEqual(prepared.stage, ProjectRevisionExecutionStage.PREPARED)
        with self.assertRaises(ProjectRevisionExecutionError):
            self.boundary.mark_stage(prepared, ProjectRevisionExecutionStage.REVISING)


if __name__ == "__main__":
    unittest.main()
