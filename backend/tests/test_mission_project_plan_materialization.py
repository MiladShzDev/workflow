from __future__ import annotations

import unittest

from agent.domain.intelligence import (
    IntelligenceDecision,
    IntelligenceDecisionKind,
    IntelligenceProposal,
)
from agent.domain.materialization import MissionProjectPlanMaterializationBoundary
from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_proposal import SemanticPlannerProposal


class MaterializationBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.project = Project(
            id="project-1",
            name="Demo",
            workspace_id="workspace-1",
        )
        self.mission = Mission(
            id="mission-1",
            project_id=self.project.id,
            title="Build demo",
            objective="Build a verifiable demo",
            acceptance_criteria=("demo works",),
        )
        self.plan_request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            max_tasks=2,
        )
        self.proposal = IntelligenceProposal(
            request_id="request-1",
            mission=self.mission,
            project=self.project,
            plan_request=self.plan_request,
            planner_proposal=SemanticPlannerProposal(
                mission_id=self.mission.id,
                project_id=self.project.id,
                tasks=(
                    PlannedTaskSpec(
                        id="task-1",
                        title="Implement",
                        description="Implement the demo",
                        acceptance_criteria=("demo works",),
                    ),
                    PlannedTaskSpec(
                        id="task-2",
                        title="Verify",
                        description="Verify the demo",
                        acceptance_criteria=("demo works",),
                        depends_on=("task-1",),
                    ),
                ),
            ),
            plan_id="plan-1",
        )

    def test_materializes_canonical_plan_and_task_graph(self) -> None:
        plan = MissionProjectPlanMaterializationBoundary.materialize(
            proposal=self.proposal,
        )

        self.assertEqual(plan.plan_id, "plan-1")
        self.assertEqual(plan.mission, self.mission)
        self.assertEqual(plan.project, self.project)
        self.assertEqual(plan.task_graph.mission_id, self.mission.id)
        self.assertEqual(plan.task_graph.project_id, self.project.id)
        self.assertEqual(plan.task_graph.task_ids, ("task-1", "task-2"))
        self.assertEqual(plan.task_graph.topological_order(), ("task-1", "task-2"))
        self.assertEqual(plan.task_graph.dependencies_of("task-2"), ("task-1",))

    def test_rejects_wrong_proposal_type(self) -> None:
        with self.assertRaises(ValueError):
            MissionProjectPlanMaterializationBoundary.materialize(
                proposal=object(),
            )

    def test_rejects_unknown_task_dependency_at_canonical_graph_boundary(self) -> None:
        malformed_proposal = IntelligenceProposal(
            request_id=self.proposal.request_id,
            mission=self.mission,
            project=self.project,
            plan_request=self.plan_request,
            planner_proposal=SemanticPlannerProposal(
                mission_id=self.mission.id,
                project_id=self.project.id,
                tasks=(
                    PlannedTaskSpec(
                        id="task-1",
                        title="Implement",
                        description="Implement the demo",
                        acceptance_criteria=("demo works",),
                        depends_on=("missing-task",),
                    ),
                ),
            ),
            plan_id=self.proposal.plan_id,
        )
        with self.assertRaises(ValueError):
            MissionProjectPlanMaterializationBoundary.materialize(
                proposal=malformed_proposal,
            )

    def test_clarification_decision_never_enters_materialization(self) -> None:
        decision = IntelligenceDecision(
            kind=IntelligenceDecisionKind.CLARIFY,
            reason="Need more information.",
        )
        with self.assertRaises(ValueError):
            MissionProjectPlanMaterializationBoundary.materialize(
                proposal=decision.proposal,  # type: ignore[arg-type]
            )


if __name__ == "__main__":
    unittest.main()
