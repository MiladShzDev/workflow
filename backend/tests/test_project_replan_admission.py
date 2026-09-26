from __future__ import annotations

import unittest
from dataclasses import replace

from agent.domain.models import Mission, Project, TaskStatus
from agent.domain.planner import ProjectPlanRequest, ReplanPolicy
from agent.domain.planner_builder import PlannedTaskSpec, ProjectPlanBuilder
from agent.domain.planner_proposal import SemanticPlannerProposal
from agent.domain.project_execution_model import (
    ProjectBatch,
    ProjectExecutionModel,
    ProjectPhase,
)
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
)
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.project_replan_admission import ProjectReplanAdmissionBoundary
from agent.domain.recovery_integration import TaskReplanRequest


class FakePlanner:
    def __init__(self, proposal: SemanticPlannerProposal):
        self.proposal = proposal
        self.calls = 0

    def plan(self, *, request: ProjectPlanRequest) -> SemanticPlannerProposal:
        self.calls += 1
        return self.proposal


class ProjectReplanAdmissionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.project = Project(id="project-1", name="Demo", workspace_id="workspace-1")
        self.mission = Mission(
            id="mission-1",
            project_id=self.project.id,
            title="Build demo",
            objective="Build a verifiable demo",
            acceptance_criteria=("demo works",),
        )
        self.request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            max_tasks=3,
            replan_policy=ReplanPolicy(max_attempts=2, max_task_additions=1),
        )
        self.original_task = PlannedTaskSpec(
            id="task-1",
            title="Implement",
            description="Implement the demo",
            acceptance_criteria=("demo works",),
        )
        self.current_plan = ProjectPlanBuilder.build(
            plan_id="plan-1",
            request=self.request,
            tasks=(self.original_task,),
        )
        model = ProjectExecutionModel.from_project_plan(
            plan=self.current_plan,
            phases=(ProjectPhase(id="phase-1", order=1, batch_ids=("batch-1",)),),
            batches=(ProjectBatch(
                id="batch-1",
                phase_id="phase-1",
                order=1,
                task_ids=("task-1",),
            ),),
        )
        self.state = ProjectExecutionState.initial(
            model,
            workspace_id=self.project.workspace_id,
        )
        self.state = replace(
            self.state,
            status=ProjectExecutionStatus.RUNNING,
            active_task_id="task-1",
            tasks=(replace(
                self.state.task_state("task-1"),
                status=TaskStatus.RUNNING,
            ),),
        )
        self.parent_revision = ProjectPlanRevision.initial(
            project_id=self.project.id,
            mission_id=self.mission.id,
            workspace_id=self.project.workspace_id,
            execution_lineage_id=self.state.execution_lineage_id,
            plan_id=self.current_plan.plan_id,
        )
        self.replan_request = TaskReplanRequest(
            request_id="replan-1",
            mission_id=self.mission.id,
            project_id=self.project.id,
            task_id="task-1",
            replan_attempt=1,
            reason="verification failed",
        )

    def _planner(self) -> FakePlanner:
        proposal = SemanticPlannerProposal(
            mission_id=self.mission.id,
            project_id=self.project.id,
            tasks=(
                self.original_task,
                PlannedTaskSpec(
                    id="task-2",
                    title="Verify",
                    description="Verify the demo",
                    acceptance_criteria=("verification passes",),
                    depends_on=("task-1",),
                ),
            ),
        )
        return FakePlanner(proposal)

    def test_admits_candidate_once_and_reconciles(self) -> None:
        planner = self._planner()
        result = ProjectReplanAdmissionBoundary.admit(
            request=self.replan_request,
            plan_request=self.request,
            current_plan=self.current_plan,
            execution_state=self.state,
            parent_revision=self.parent_revision,
            planner=planner,
        )

        self.assertEqual(planner.calls, 1)
        self.assertEqual(result.request_id, "replan-1")
        self.assertEqual(result.revision.parent_revision_id, self.parent_revision.revision_id)
        self.assertEqual(result.revision.parent_plan_id, self.current_plan.plan_id)
        self.assertEqual(result.revision.triggering_task_id, "task-1")
        self.assertEqual(result.revision.triggering_request_id, "replan-1")
        self.assertEqual(result.revision.replan_attempt, 1)
        self.assertEqual(result.candidate_plan.task_graph.task_ids, ("task-1", "task-2"))
        self.assertEqual(result.reconciliation.unchanged_task_ids, ("task-1",))
        self.assertEqual(result.reconciliation.added_task_ids, ("task-2",))

    def test_candidate_plan_identity_is_deterministic(self) -> None:
        planner_a = self._planner()
        planner_b = self._planner()
        result_a = ProjectReplanAdmissionBoundary.admit(
            request=self.replan_request,
            plan_request=self.request,
            current_plan=self.current_plan,
            execution_state=self.state,
            parent_revision=self.parent_revision,
            planner=planner_a,
        )
        result_b = ProjectReplanAdmissionBoundary.admit(
            request=self.replan_request,
            plan_request=self.request,
            current_plan=self.current_plan,
            execution_state=self.state,
            parent_revision=self.parent_revision,
            planner=planner_b,
        )
        self.assertEqual(result_a.candidate_plan.plan_id, result_b.candidate_plan.plan_id)
        self.assertEqual(result_a.revision.revision_id, result_b.revision.revision_id)

    def test_rejects_request_scope_mismatch_before_planner(self) -> None:
        planner = self._planner()
        request = replace(self.replan_request, project_id="other-project")
        with self.assertRaises(ValueError):
            ProjectReplanAdmissionBoundary.admit(
                request=request,
                plan_request=self.request,
                current_plan=self.current_plan,
                execution_state=self.state,
                parent_revision=self.parent_revision,
                planner=planner,
            )
        self.assertEqual(planner.calls, 0)

    def test_rejects_request_task_not_in_current_plan(self) -> None:
        planner = self._planner()
        request = replace(self.replan_request, task_id="missing")
        with self.assertRaises(ValueError):
            ProjectReplanAdmissionBoundary.admit(
                request=request,
                plan_request=self.request,
                current_plan=self.current_plan,
                execution_state=self.state,
                parent_revision=self.parent_revision,
                planner=planner,
            )
        self.assertEqual(planner.calls, 0)

    def test_rejects_attempt_not_bound_to_durable_state(self) -> None:
        planner = self._planner()
        request = replace(self.replan_request, replan_attempt=2)
        with self.assertRaises(ValueError):
            ProjectReplanAdmissionBoundary.admit(
                request=request,
                plan_request=self.request,
                current_plan=self.current_plan,
                execution_state=self.state,
                parent_revision=self.parent_revision,
                planner=planner,
            )
        self.assertEqual(planner.calls, 0)

    def test_rejects_parent_revision_mismatch(self) -> None:
        planner = self._planner()
        wrong_parent = ProjectPlanRevision.initial(
            project_id=self.project.id,
            mission_id=self.mission.id,
            workspace_id=self.project.workspace_id,
            execution_lineage_id=self.state.execution_lineage_id,
            plan_id="other-plan",
        )
        with self.assertRaises(ValueError):
            ProjectReplanAdmissionBoundary.admit(
                request=self.replan_request,
                plan_request=self.request,
                current_plan=self.current_plan,
                execution_state=self.state,
                parent_revision=wrong_parent,
                planner=planner,
            )
        self.assertEqual(planner.calls, 0)

    def test_rejects_invalid_candidate_dependency(self) -> None:
        planner = FakePlanner(SemanticPlannerProposal(
            mission_id=self.mission.id,
            project_id=self.project.id,
            tasks=(
                PlannedTaskSpec(
                    id="task-1",
                    title="Implement",
                    description="Implement the demo",
                    acceptance_criteria=("demo works",),
                    depends_on=("missing",),
                ),
            ),
        ))
        with self.assertRaises(ValueError):
            ProjectReplanAdmissionBoundary.admit(
                request=self.replan_request,
                plan_request=self.request,
                current_plan=self.current_plan,
                execution_state=self.state,
                parent_revision=self.parent_revision,
                planner=planner,
            )
        self.assertEqual(planner.calls, 1)

    def test_rejects_zero_replan_budget(self) -> None:
        planner = self._planner()
        request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            max_tasks=3,
            replan_policy=ReplanPolicy(max_attempts=0, max_task_additions=1),
        )
        with self.assertRaises(ValueError):
            ProjectReplanAdmissionBoundary.admit(
                request=self.replan_request,
                plan_request=request,
                current_plan=self.current_plan,
                execution_state=self.state,
                parent_revision=self.parent_revision,
                planner=planner,
            )
        self.assertEqual(planner.calls, 1)


if __name__ == "__main__":
    unittest.main()
