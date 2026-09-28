from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_revision import ProjectChangeRequest, ProjectRevisionTargetKind
from agent.domain.project_revision_control import ProjectVersionedState, ProjectVersioningBoundary
from agent.domain.project_revision_execution_orchestration import ProjectRevisionExecutionOrchestrationBoundary
from agent.domain.project_revision_transaction import ProjectRevisionTransactionBoundary
from agent.domain.project_revision_execution_orchestration import ProjectRevisionExecutionActivation
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_revision_execution_activation import (
    ProjectRevisionExecutionActivationPersistenceBoundary,
    ProjectRevisionExecutionActivationPersistenceError,
)
from agent.workspace import WorkspaceManager


class ProjectRevisionExecutionActivationPersistenceTests(unittest.TestCase):
    def setUp(self):
        project = Project("project-activation", "Activation", "workspace-activation")
        mission = Mission(
            "mission-activation",
            project.id,
            "Build",
            "Build",
            ("works",),
        )
        task = Task(
            "task-a",
            mission.id,
            project.id,
            "A",
            "A",
            ("works",),
        )
        self.model = ProjectExecutionModel(
            plan_id="plan-activation",
            project_id=project.id,
            task_graph=__import__("agent.domain.task_graph", fromlist=["TaskGraph"]).TaskGraph.from_tasks(
                graph_id="graph-activation",
                mission_id=mission.id,
                project_id=project.id,
                tasks=(task,),
            ),
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a",)),),
        )
        self.binding = ProjectExecutableOperationBinding.from_model(
            model=self.model,
            workspace_id=project.workspace_id,
            operation_kinds={"task-a": ProjectExecutableOperationKind.ACTION_EXECUTION},
        )
        self.state = ProjectExecutionState(
            project_id=project.id,
            workspace_id=project.workspace_id,
            plan_id=self.model.plan_id,
            status=ProjectExecutionStatus.PAUSED,
            current_phase_id="phase-1",
            current_batch_id="batch-1",
            active_task_id=None,
            tasks=(ProjectTaskExecutionState("task-a", TaskStatus.READY),),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            project_version="v1",
            project_revision_id="revision-v1",
        )
        request = ProjectChangeRequest(
            request_id="request-activation",
            project_id=project.id,
            target_kind=ProjectRevisionTargetKind.FILE,
            target_reference="src/app.py",
            requested_change="change",
            base_project_version="v1",
            created_at=datetime.now(timezone.utc),
            idempotency_key="idem-activation",
        )
        candidate = ProjectVersioningBoundary().prepare(
            request,
            current_project_version="v1",
            revision_id="revision-v2",
            resulting_project_version="v2",
        )
        revision_state = ProjectVersionedState(
            project_id=project.id,
            workspace_id=project.workspace_id,
            project_version="v2",
            parent_project_version="v1",
            revision_id="revision-v2",
            change_request_id=request.request_id,
            created_at=datetime.now(timezone.utc),
            state_snapshot=(("file:src/app.py", "new"),),
            active_execution_lineage_id=self.state.execution_lineage_id,
        )
        tx = ProjectRevisionTransactionBoundary()
        self.committed = tx.commit(tx.verify(tx.apply(tx.stage(candidate, revision_state))))
        self.activation = ProjectRevisionExecutionOrchestrationBoundary().prepare(
            committed=self.committed,
            execution_state=self.state,
            execution_model=self.model,
        )

    def _store(self, directory: str) -> ProjectExecutionStateStore:
        workspace = WorkspaceManager(
            project_workspaces_root=Path(directory)
        ).create_project_workspace("project-activation", "workspace-activation")
        store = ProjectExecutionStateStore(workspace)
        store.save(self.state, model=self.model, operation_binding=self.binding)
        return store

    def test_durable_activation_rebinds_state_and_survives_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            activated = ProjectRevisionExecutionActivationPersistenceBoundary().activate(
                activation=self.activation,
                state_store=store,
                operation_binding=self.binding,
            )
            self.assertEqual(activated.state.project_version, "v2")
            self.assertEqual(activated.state.project_revision_id, "revision-v2")
            self.assertIsNone(store.load_pending_revision_activation())

            reloaded = store.load()
            self.assertIsNotNone(reloaded)
            self.assertEqual(reloaded.project_version, "v2")
            self.assertEqual(reloaded.project_revision_id, "revision-v2")
            self.assertEqual(store.load_active_plan_model(), self.model)

    def test_exact_retry_is_idempotent_after_activation(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            boundary = ProjectRevisionExecutionActivationPersistenceBoundary()
            boundary.activate(
                activation=self.activation,
                state_store=store,
                operation_binding=self.binding,
            )
            retried = boundary.activate(
                activation=self.activation,
                state_store=store,
                operation_binding=self.binding,
            )
            self.assertEqual(retried.state.project_version, "v2")
            self.assertEqual(retried.state.project_revision_id, "revision-v2")

    def test_conflicting_pending_activation_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            store.save_pending_revision_activation(
                self.activation.execution_state,
                model=self.model,
                operation_binding=self.binding,
            )
            conflicting = ProjectRevisionExecutionActivation(
                project_id=self.activation.project_id,
                workspace_id=self.activation.workspace_id,
                revision_id="revision-v3",
                project_version="v3",
                execution_lineage_id=self.activation.execution_lineage_id,
                plan_id=self.activation.plan_id,
                parent_project_version="v1",
                execution_state=ProjectExecutionState(
                    project_id=self.state.project_id,
                    workspace_id=self.state.workspace_id,
                    plan_id=self.state.plan_id,
                    status=ProjectExecutionStatus.PAUSED,
                    current_phase_id=self.state.current_phase_id,
                    current_batch_id=self.state.current_batch_id,
                    active_task_id=None,
                    tasks=self.state.tasks,
                    verification_status=self.state.verification_status,
                    project_version="v3",
                    project_revision_id="revision-v3",
                ),
                execution_model=self.model,
            )
            with self.assertRaises(ProjectRevisionExecutionActivationPersistenceError):
                ProjectRevisionExecutionActivationPersistenceBoundary().activate(
                    activation=conflicting,
                    state_store=store,
                    operation_binding=self.binding,
                )

    def test_pending_activation_recovers_after_new_store_instance(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            store.save_pending_revision_activation(
                self.activation.execution_state,
                model=self.model,
                operation_binding=self.binding,
            )
            recovered_store = ProjectExecutionStateStore(store._workspace)
            current = recovered_store.load()
            recovered = ProjectRevisionExecutionActivationPersistenceBoundary.recover_pending(
                state_store=recovered_store,
                current_state=current,
                model=self.model,
                operation_binding=self.binding,
            )
            self.assertIsNotNone(recovered)
            self.assertEqual(recovered.state.project_version, "v2")
            self.assertEqual(recovered.state.project_revision_id, "revision-v2")
            self.assertIsNone(recovered_store.load_pending_revision_activation())

    def test_activation_rejects_stale_current_version(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self._store(directory)
            stale = ProjectExecutionState(
                project_id=self.state.project_id,
                workspace_id=self.state.workspace_id,
                plan_id=self.state.plan_id,
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id=self.state.current_phase_id,
                current_batch_id=self.state.current_batch_id,
                active_task_id=None,
                tasks=self.state.tasks,
                verification_status=self.state.verification_status,
                project_version="other-version",
                project_revision_id="revision-other",
            )
            store.save(stale, model=self.model, operation_binding=self.binding)
            with self.assertRaises(ProjectRevisionExecutionActivationPersistenceError):
                ProjectRevisionExecutionActivationPersistenceBoundary().activate(
                    activation=self.activation,
                    state_store=store,
                    operation_binding=self.binding,
                )


if __name__ == "__main__":
    unittest.main()
