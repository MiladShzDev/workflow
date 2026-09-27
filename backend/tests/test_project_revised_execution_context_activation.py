from __future__ import annotations

import tempfile
from datetime import datetime, timezone
import unittest
from pathlib import Path

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan, ReplanPolicy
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
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.project_replan_admission import ProjectReplanAdmissionResult
from agent.domain.project_revision_control import ProjectVersionedState, RevisionVersionCandidate
from agent.domain.project_revision_transaction import ProjectRevisionTransaction, ProjectRevisionTransactionStage
from agent.domain.project_replan_composition import ExistingOperationBindingComposer
from agent.actions.models import ActionRequest
from agent.domain.project_revised_execution_context_activation import (
    ProjectRevisedExecutionContextActivationBoundary,
)
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.task_graph_revision_reconciliation import (
    TaskGraphRevisionReconciliationBoundary,
)
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.workspace import WorkspaceManager


class _OperationComposer:
    def __init__(self) -> None:
        self.calls = 0

    def compose(self, *, model, workspace_id):
        self.calls += 1
        return ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=workspace_id,
            operation_kinds={
                task_id: ProjectExecutableOperationKind.ACTION_EXECUTION
                for task_id in model.task_graph.task_ids
            },
        )


class _RoutingComposer:
    def __init__(self) -> None:
        self.calls = 0

    def compose(self, *, model, workspace_id):
        self.calls += 1
        return ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=workspace_id,
            requirements={
                task_id: TaskRoutingRequirements(
                    task_id=task_id,
                    required_capabilities=("coding",),
                )
                for task_id in model.task_graph.task_ids
            },
        )


class ProjectRevisedExecutionContextActivationTests(unittest.TestCase):
    def _context(self):
        project = Project("project-23-6-4-context", "Revision Project", "workspace-23-6-4-context")
        mission = Mission(
            "mission-23-6-4-context",
            project.id,
            "Build",
            "Build a revised project",
            ("project works",),
        )
        policy = ReplanPolicy(max_attempts=2, max_task_additions=2)
        current_plan = ProjectPlan.from_tasks(
            plan_id="plan-current-23-6-4-context",
            mission=mission,
            project=project,
            tasks=(
                Task("task-a", mission.id, project.id, "A", "A", ("a works",)),
                Task(
                    "task-b",
                    mission.id,
                    project.id,
                    "B",
                    "B",
                    ("b works",),
                    depends_on=("task-a",),
                ),
            ),
            max_parallelism=1,
            replan_policy=policy,
        )
        current_model = ProjectExecutionModel(
            plan_id=current_plan.plan_id,
            project_id=project.id,
            task_graph=current_plan.task_graph,
            phases=(ProjectPhase("phase-current", 1, ("batch-current",)),),
            batches=(
                ProjectBatch(
                    "batch-current",
                    "phase-current",
                    1,
                    current_plan.task_graph.task_ids,
                ),
            ),
        )
        lineage = "execution-lineage-23-6-4-context"
        parent_revision = ProjectPlanRevision.initial(
            project_id=project.id,
            mission_id=mission.id,
            workspace_id=project.workspace_id,
            execution_lineage_id=lineage,
            plan_id=current_plan.plan_id,
        )
        current_state = ProjectExecutionState(
            project_id=project.id,
            workspace_id=project.workspace_id,
            plan_id=current_plan.plan_id,
            status=ProjectExecutionStatus.FAILED,
            current_phase_id="phase-current",
            current_batch_id="batch-current",
            active_task_id=None,
            tasks=(
                ProjectTaskExecutionState(
                    "task-a",
                    TaskStatus.COMPLETED,
                    attempt_count=1,
                    verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                ),
                ProjectTaskExecutionState(
                    "task-b",
                    TaskStatus.FAILED,
                    attempt_count=1,
                    verification_status=ProjectExecutionVerificationStatus.FAILED,
                    verification_reason="verification failed",
                ),
            ),
            verification_status=ProjectExecutionVerificationStatus.FAILED,
            verification_reason="verification failed",
            recovery_attempts=2,
            replan_attempts=0,
            plan_revision_id=parent_revision.revision_id,
            execution_lineage_id=lineage,
        )
        candidate_plan = ProjectPlan.from_tasks(
            plan_id="plan-revised-23-6-4-context",
            mission=mission,
            project=project,
            tasks=(
                Task("task-a", mission.id, project.id, "A", "A", ("a works",)),
                Task(
                    "task-b",
                    mission.id,
                    project.id,
                    "B revised",
                    "B revised",
                    ("b works",),
                    depends_on=("task-a",),
                ),
                Task(
                    "task-c",
                    mission.id,
                    project.id,
                    "C",
                    "C",
                    ("c works",),
                    depends_on=("task-b",),
                ),
            ),
            max_parallelism=1,
            replan_policy=policy,
        )
        revision = ProjectPlanRevision.replan(
            parent=parent_revision,
            plan_id=candidate_plan.plan_id,
            triggering_task_id="task-b",
            triggering_request_id="request-context",
            replan_attempt=1,
        )
        reconciliation = TaskGraphRevisionReconciliationBoundary().reconcile(
            current_plan.task_graph,
            candidate_plan.task_graph,
        )
        admission = ProjectReplanAdmissionResult(
            request_id="request-context",
            revision=revision,
            candidate_plan=candidate_plan,
            reconciliation=reconciliation,
        )
        return current_model, current_state, admission

    def test_committed_project_revision_binds_project_version_before_persistence(self):
        current_model, current_state, admission = self._context()
        parent = ProjectExecutionState(
            project_id=current_state.project_id, workspace_id=current_state.workspace_id,
            plan_id=current_state.plan_id, status=current_state.status,
            current_phase_id=current_state.current_phase_id, current_batch_id=current_state.current_batch_id,
            active_task_id=current_state.active_task_id, tasks=current_state.tasks,
            verification_status=current_state.verification_status, verification_reason=current_state.verification_reason,
            recovery_attempts=current_state.recovery_attempts, replan_attempts=current_state.replan_attempts,
            plan_revision_id=current_state.plan_revision_id, execution_lineage_id=current_state.execution_lineage_id,
            active_revision=current_state.active_revision, project_version="project-version-v1",
            project_revision_id="project-revision-v1",
        )
        candidate = RevisionVersionCandidate("project-revision-v2", "project-version-v1", "project-version-v2", "change-request-v2", "idem-v2")
        versioned = ProjectVersionedState(
            project_id=parent.project_id, workspace_id=parent.workspace_id,
            project_version="project-version-v2", parent_project_version="project-version-v1",
            revision_id="project-revision-v2", change_request_id="change-request-v2",
            created_at=datetime.now(timezone.utc), state_snapshot=(("plan_id", admission.candidate_plan.plan_id),),
            active_execution_lineage_id=parent.execution_lineage_id,
        )
        committed = ProjectRevisionTransaction(candidate, versioned, ProjectRevisionTransactionStage.COMMITTED)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(parent.project_id, parent.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            context = ProjectRevisedExecutionContextActivationBoundary.activate_committed_revision(
                current_model=current_model, current_state=parent, admission=admission, committed=committed,
                project_revision_id="project-revision-v2", state_store=store,
                operation_binding_composer=_OperationComposer(), routing_requirements_composer=_RoutingComposer(),
            )
            persisted = store.load()
        self.assertEqual(context.state.project_version, "project-version-v2")
        self.assertEqual(context.state.project_revision_id, "project-revision-v2")
        self.assertEqual(persisted, context.state)

    def test_uncommitted_project_revision_cannot_activate_or_persist(self):
        current_model, current_state, admission = self._context()
        parent = ProjectExecutionState(
            project_id=current_state.project_id, workspace_id=current_state.workspace_id,
            plan_id=current_state.plan_id, status=current_state.status,
            current_phase_id=current_state.current_phase_id, current_batch_id=current_state.current_batch_id,
            active_task_id=current_state.active_task_id, tasks=current_state.tasks,
            verification_status=current_state.verification_status, verification_reason=current_state.verification_reason,
            recovery_attempts=current_state.recovery_attempts, replan_attempts=current_state.replan_attempts,
            plan_revision_id=current_state.plan_revision_id, execution_lineage_id=current_state.execution_lineage_id,
            active_revision=current_state.active_revision, project_version="project-version-v1", project_revision_id="project-revision-v1",
        )
        candidate = RevisionVersionCandidate("project-revision-v2", "project-version-v1", "project-version-v2", "change-request-v2", "idem-v2")
        versioned = ProjectVersionedState(
            project_id=parent.project_id, workspace_id=parent.workspace_id, project_version="project-version-v2",
            parent_project_version="project-version-v1", revision_id="project-revision-v2", change_request_id="change-request-v2",
            created_at=datetime.now(timezone.utc), state_snapshot=(("plan_id", admission.candidate_plan.plan_id),),
            active_execution_lineage_id=parent.execution_lineage_id,
        )
        staged = ProjectRevisionTransaction(candidate, versioned, ProjectRevisionTransactionStage.STAGED)
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(project_workspaces_root=Path(directory)).create_project_workspace(parent.project_id, parent.workspace_id)
            store = ProjectExecutionStateStore(workspace)
            with self.assertRaisesRegex(ValueError, "committed transaction"):
                ProjectRevisedExecutionContextActivationBoundary.activate_committed_revision(
                    current_model=current_model, current_state=parent, admission=admission, committed=staged,
                    project_revision_id="project-revision-v2", state_store=store,
                    operation_binding_composer=_OperationComposer(), routing_requirements_composer=_RoutingComposer(),
                )
            self.assertIsNone(store.load())

    def test_composes_contracts_and_persists_only_after_validation(self):
        current_model, current_state, admission = self._context()
        operations = _OperationComposer()
        routing = _RoutingComposer()

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                current_state.project_id,
                current_state.workspace_id,
            )
            store = ProjectExecutionStateStore(workspace)
            context = ProjectRevisedExecutionContextActivationBoundary.activate(
                current_model=current_model,
                current_state=current_state,
                admission=admission,
                state_store=store,
                operation_binding_composer=operations,
                routing_requirements_composer=routing,
            )

            self.assertEqual(operations.calls, 1)
            self.assertEqual(routing.calls, 1)
            self.assertEqual(context.model.plan_id, admission.revision.plan_id)
            self.assertEqual(context.state.plan_revision_id, admission.revision.revision_id)
            self.assertTrue(
                context.operation_binding.matches_model(
                    context.model,
                    context.state.workspace_id,
                )
            )
            self.assertTrue(
                context.routing_requirements.matches_model(
                    context.model,
                    context.state.workspace_id,
                )
            )
            self.assertEqual(store.load(), context.state)

    def test_missing_revised_action_binding_preserves_parent_durable_state(self):
        current_model, current_state, admission = self._context()
        initial_binding = ProjectExecutableOperationBinding.from_model(
            model=current_model,
            workspace_id=current_state.workspace_id,
            operation_kinds={
                task_id: ProjectExecutableOperationKind.ACTION_EXECUTION
                for task_id in current_model.task_graph.task_ids
            },
        )
        valid_request = ActionRequest(
            "process",
            {
                "executable": "flutter",
                "arguments": ["--version"],
                "cwd": ".",
                "timeout": 30,
            },
        )

        def resolve_action(task):
            if task.id == "task-a":
                return valid_request
            return None

        operations = ExistingOperationBindingComposer(
            initial_binding,
            action_request_resolver=resolve_action,
        )

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                current_state.project_id,
                current_state.workspace_id,
            )
            store = ProjectExecutionStateStore(workspace)
            store.save(current_state)
            with self.assertRaisesRegex(ValueError, "no valid Action binding for revised task"):
                ProjectRevisedExecutionContextActivationBoundary.activate(
                    current_model=current_model,
                    current_state=current_state,
                    admission=admission,
                    state_store=store,
                    operation_binding_composer=operations,
                    routing_requirements_composer=_RoutingComposer(),
                )

            persisted = store.load()

        self.assertEqual(persisted, current_state)
        self.assertEqual(persisted.plan_id, current_state.plan_id)
        self.assertEqual(persisted.plan_revision_id, current_state.plan_revision_id)
        self.assertEqual(persisted.replan_attempts, current_state.replan_attempts)
        self.assertTrue(all(task.verification_status is not ProjectExecutionVerificationStatus.VERIFIED for task in persisted.tasks if task.status is not TaskStatus.COMPLETED))

    def test_invalid_operation_contract_fails_before_durable_activation(self):
        current_model, current_state, admission = self._context()

        class InvalidOperationComposer:
            def compose(self, *, model, workspace_id):
                return ProjectExecutableOperationBinding.from_model(
                    model=current_model,
                    workspace_id=workspace_id,
                    operation_kinds={
                        task_id: ProjectExecutableOperationKind.ACTION_EXECUTION
                        for task_id in current_model.task_graph.task_ids
                    },
                )

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                current_state.project_id,
                current_state.workspace_id,
            )
            store = ProjectExecutionStateStore(workspace)
            with self.assertRaises(ValueError):
                ProjectRevisedExecutionContextActivationBoundary.activate(
                    current_model=current_model,
                    current_state=current_state,
                    admission=admission,
                    state_store=store,
                    operation_binding_composer=InvalidOperationComposer(),
                    routing_requirements_composer=_RoutingComposer(),
                )
            self.assertIsNone(store.load())

    def test_invalid_routing_contract_fails_before_durable_activation(self):
        current_model, current_state, admission = self._context()

        class InvalidRoutingComposer:
            def compose(self, *, model, workspace_id):
                return ProjectTaskRoutingRequirements.from_model(
                    model=current_model,
                    workspace_id=workspace_id,
                    requirements={
                        task_id: TaskRoutingRequirements(
                            task_id=task_id,
                            required_capabilities=("coding",),
                        )
                        for task_id in current_model.task_graph.task_ids
                    },
                )

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                current_state.project_id,
                current_state.workspace_id,
            )
            store = ProjectExecutionStateStore(workspace)
            with self.assertRaises(ValueError):
                ProjectRevisedExecutionContextActivationBoundary.activate(
                    current_model=current_model,
                    current_state=current_state,
                    admission=admission,
                    state_store=store,
                    operation_binding_composer=_OperationComposer(),
                    routing_requirements_composer=InvalidRoutingComposer(),
                )
            self.assertIsNone(store.load())


if __name__ == "__main__":
    unittest.main()
