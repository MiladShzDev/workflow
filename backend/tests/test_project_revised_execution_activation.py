from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan, ReplanPolicy
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.recovery import RecoveryBudgetConsumption
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.project_revised_execution_activation import (
    ProjectRevisedExecutionModelComposer,
    ProjectRevisedExecutionStateMaterializer,
)
from agent.domain.project_replan_admission import ProjectReplanAdmissionResult
from agent.domain.task_graph_revision_reconciliation import (
    TaskGraphRevisionReconciliationBoundary,
)
from agent.workspace import WorkspaceManager


class ProjectRevisedExecutionActivationTests(unittest.TestCase):
    def _context(self):
        project = Project("project-23-6-4", "Revision Project", "workspace-23-6-4")
        mission = Mission(
            "mission-23-6-4",
            project.id,
            "Build",
            "Build a revised project",
            ("project works",),
        )
        policy = ReplanPolicy(max_attempts=2, max_task_additions=2)
        current_plan = ProjectPlan.from_tasks(
            plan_id="plan-current-23-6-4",
            mission=mission,
            project=project,
            tasks=(
                Task("task-a", mission.id, project.id, "A", "A", ("a works",)),
                Task("task-b", mission.id, project.id, "B", "B", ("b works",), depends_on=("task-a",)),
                Task("task-removed", mission.id, project.id, "Removed", "Removed", ("removed",)),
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
        lineage = "execution-lineage-23-6-4"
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
                    attempt_count=2,
                    verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                ),
                ProjectTaskExecutionState(
                    "task-b",
                    TaskStatus.FAILED,
                    attempt_count=3,
                    last_error="verification failed",
                    verification_status=ProjectExecutionVerificationStatus.FAILED,
                    verification_reason="verification failed",
                ),
                ProjectTaskExecutionState(
                    "task-removed",
                    TaskStatus.PENDING,
                ),
            ),
            verification_status=ProjectExecutionVerificationStatus.FAILED,
            verification_reason="verification failed",
            recovery_attempts=3,
            replan_attempts=0,
            plan_revision_id=parent_revision.revision_id,
            execution_lineage_id=lineage,
        )
        return project, mission, policy, current_plan, current_model, current_state, parent_revision

    def _admission(self):
        (
            project,
            mission,
            policy,
            current_plan,
            current_model,
            current_state,
            parent_revision,
        ) = self._context()
        candidate_plan = ProjectPlan.from_tasks(
            plan_id="plan-revised-23-6-4",
            mission=mission,
            project=project,
            tasks=(
                Task("task-a", mission.id, project.id, "A", "A", ("a works",)),
                Task("task-b", mission.id, project.id, "B changed", "B", ("b works",), depends_on=("task-a",)),
                Task("task-added", mission.id, project.id, "Added", "Added", ("added works",), depends_on=("task-b",)),
            ),
            max_parallelism=1,
            replan_policy=policy,
        )
        revision = ProjectPlanRevision.replan(
            parent=parent_revision,
            plan_id=candidate_plan.plan_id,
            triggering_task_id="task-b",
            triggering_request_id="request-23-6-4",
            replan_attempt=1,
        )
        reconciliation = TaskGraphRevisionReconciliationBoundary().reconcile(
            current_plan.task_graph,
            candidate_plan.task_graph,
        )
        admission = ProjectReplanAdmissionResult(
            request_id="request-23-6-4",
            revision=revision,
            candidate_plan=candidate_plan,
            reconciliation=reconciliation,
        )
        return current_model, current_state, admission

    def test_materializes_new_revision_and_preserves_only_verified_unchanged_evidence(self):
        current_model, current_state, admission = self._admission()

        activation = ProjectRevisedExecutionStateMaterializer.materialize(
            current_model=current_model,
            current_state=current_state,
            admission=admission,
        )

        self.assertEqual(activation.state.plan_id, admission.revision.plan_id)
        self.assertEqual(activation.state.plan_revision_id, admission.revision.revision_id)
        self.assertEqual(
            activation.state.execution_lineage_id,
            current_state.execution_lineage_id,
        )
        self.assertEqual(activation.state.replan_attempts, 1)
        self.assertEqual(activation.state.recovery_attempts, 0)
        # Replan attempts are lineage-global; recovery attempts reset per generation.
        RecoveryBudgetConsumption(recovery_attempts=0, replan_attempts=1)
        self.assertEqual(activation.state.status, ProjectExecutionStatus.READY)
        self.assertEqual(activation.preserved_task_ids, ("task-a",))
        self.assertEqual(
            activation.invalidated_task_ids,
            ("task-b",),
        )
        self.assertEqual(activation.removed_task_ids, ("task-removed",))
        self.assertEqual(activation.state.task_state("task-a").attempt_count, 2)
        self.assertEqual(
            activation.state.task_state("task-a").verification_status,
            ProjectExecutionVerificationStatus.VERIFIED,
        )
        self.assertEqual(activation.state.task_state("task-b").status, TaskStatus.PENDING)
        self.assertEqual(activation.state.task_state("task-b").attempt_count, 0)
        self.assertEqual(
            activation.state.task_state("task-b").verification_status,
            ProjectExecutionVerificationStatus.NOT_STARTED,
        )
        self.assertEqual(activation.state.task_state("task-added").status, TaskStatus.PENDING)
        self.assertNotIn("task-removed", {task.task_id for task in activation.state.tasks})

    def test_composed_model_is_deterministic_and_contains_only_candidate_tasks(self):
        _, _, admission = self._admission()
        first = ProjectRevisedExecutionModelComposer.compose(
            plan=admission.candidate_plan,
            project_id=admission.revision.project_id,
        )
        second = ProjectRevisedExecutionModelComposer.compose(
            plan=admission.candidate_plan,
            project_id=admission.revision.project_id,
        )
        self.assertEqual(first, second)
        self.assertEqual(
            set(first.task_graph.task_ids),
            {"task-a", "task-b", "task-added"},
        )
        self.assertEqual(first.task_graph.topological_order(), ("task-a", "task-b", "task-added"))

    def test_activation_rejects_stale_parent_revision(self):
        current_model, current_state, admission = self._admission()
        stale = ProjectPlanRevision.initial(
            project_id=current_state.project_id,
            mission_id="mission-23-6-4",
            workspace_id=current_state.workspace_id,
            execution_lineage_id=current_state.execution_lineage_id,
            plan_id="stale-plan",
        )
        stale_admission = ProjectReplanAdmissionResult(
            request_id=admission.request_id,
            revision=ProjectPlanRevision.replan(
                parent=stale,
                plan_id=admission.revision.plan_id,
                triggering_task_id=admission.revision.triggering_task_id,
                triggering_request_id=admission.revision.triggering_request_id,
                replan_attempt=1,
            ),
            candidate_plan=admission.candidate_plan,
            reconciliation=admission.reconciliation,
        )
        with self.assertRaises(ValueError):
            ProjectRevisedExecutionStateMaterializer.materialize(
                current_model=current_model,
                current_state=current_state,
                admission=stale_admission,
            )

    def test_activation_rejects_lineage_mutation(self):
        current_model, current_state, admission = self._admission()
        mutated_parent = ProjectPlanRevision.initial(
            project_id=current_state.project_id,
            mission_id="mission-23-6-4",
            workspace_id=current_state.workspace_id,
            execution_lineage_id="different-lineage",
            plan_id=current_state.plan_id,
        )
        mutated = ProjectPlanRevision.replan(
            parent=mutated_parent,
            plan_id=admission.revision.plan_id,
            triggering_task_id="task-b",
            triggering_request_id="request-23-6-4",
            replan_attempt=1,
        )
        bad = ProjectReplanAdmissionResult(
            request_id=admission.request_id,
            revision=mutated,
            candidate_plan=admission.candidate_plan,
            reconciliation=admission.reconciliation,
        )
        with self.assertRaises(ValueError):
            ProjectRevisedExecutionStateMaterializer.materialize(
                current_model=current_model,
                current_state=current_state,
                admission=bad,
            )

    def test_activation_persists_only_after_materialization_succeeds(self):
        current_model, current_state, admission = self._admission()
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace(
                current_state.project_id,
                current_state.workspace_id,
            )
            from agent.project.project_execution_state_persistence import ProjectExecutionStateStore

            store = ProjectExecutionStateStore(workspace)
            activation = ProjectRevisedExecutionStateMaterializer.activate(
                current_model=current_model,
                current_state=current_state,
                admission=admission,
                state_store=store,
            )
            persisted = store.load()
            self.assertEqual(persisted, activation.state)
            self.assertEqual(persisted.plan_revision_id, admission.revision.revision_id)


if __name__ == "__main__":
    unittest.main()
