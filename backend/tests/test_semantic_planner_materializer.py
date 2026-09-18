from __future__ import annotations

import unittest

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_proposal import SemanticPlannerProposal
from agent.domain.semantic_planner_materializer import SemanticPlannerMaterializer


class SemanticPlannerMaterializerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.project = Project(
            id="project-1",
            name="Test Project",
            workspace_id="workspace-1",
        )
        self.mission = Mission(
            id="mission-1",
            project_id=self.project.id,
            title="Test Mission",
            objective="Build a bounded plan",
            acceptance_criteria=("plan is materially bounded",),
        )
        self.request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            architecture_rules=("keep boundaries explicit",),
            max_parallelism=1,
            max_tasks=4,
        )
        self.tasks = (
            PlannedTaskSpec(
                id="task-1",
                title="First",
                description="First task",
                acceptance_criteria=("first is complete",),
            ),
            PlannedTaskSpec(
                id="task-2",
                title="Second",
                description="Second task",
                acceptance_criteria=("second is complete",),
                depends_on=("task-1",),
            ),
        )

    def _proposal(self, *, mission_id=None, project_id=None, architecture_rules=None):
        return SemanticPlannerProposal(
            mission_id=mission_id or self.mission.id,
            project_id=project_id or self.project.id,
            tasks=self.tasks,
            architecture_rules=(
                self.request.architecture_rules
                if architecture_rules is None
                else architecture_rules
            ),
        )

    def test_materialize_preserves_scope_order_acceptance_and_dependencies(self):
        plan = SemanticPlannerMaterializer.materialize(
            request=self.request,
            proposal=self._proposal(),
            plan_id="plan-1",
        )

        self.assertEqual(plan.plan_id, "plan-1")
        self.assertEqual(plan.mission.id, self.mission.id)
        self.assertEqual(plan.project.id, self.project.id)
        self.assertEqual(
            tuple(task.id for task in plan.task_graph.tasks),
            ("task-1", "task-2"),
        )
        self.assertEqual(plan.task_graph.tasks[1].depends_on, ("task-1",))
        self.assertEqual(
            plan.task_graph.tasks[1].acceptance_criteria,
            ("second is complete",),
        )
        self.assertEqual(plan.architecture_rules, self.request.architecture_rules)
        self.assertEqual(plan.replan_policy, self.request.replan_policy)

    def test_invalid_mission_identity_fails_before_materialization(self):
        with self.assertRaisesRegex(ValueError, "mission"):
            SemanticPlannerMaterializer.materialize(
                request=self.request,
                proposal=self._proposal(mission_id="other-mission"),
                plan_id="plan-1",
            )

    def test_invalid_project_identity_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "project"):
            SemanticPlannerMaterializer.materialize(
                request=self.request,
                proposal=self._proposal(project_id="other-project"),
                plan_id="plan-1",
            )

    def test_architecture_scope_mismatch_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "architecture_rules"):
            SemanticPlannerMaterializer.materialize(
                request=self.request,
                proposal=self._proposal(architecture_rules=("different rule",)),
                plan_id="plan-1",
            )

    def test_empty_plan_id_fails_before_materialization(self):
        with self.assertRaisesRegex(ValueError, "plan_id"):
            SemanticPlannerMaterializer.materialize(
                request=self.request,
                proposal=self._proposal(),
                plan_id=" ",
            )

    def test_dependency_cycle_fails_closed_by_project_plan_builder(self):
        cyclic_tasks = (
            PlannedTaskSpec(
                id="task-1",
                title="First",
                description="First task",
                acceptance_criteria=("first is complete",),
                depends_on=("task-2",),
            ),
            PlannedTaskSpec(
                id="task-2",
                title="Second",
                description="Second task",
                acceptance_criteria=("second is complete",),
                depends_on=("task-1",),
            ),
        )
        proposal = SemanticPlannerProposal(
            mission_id=self.mission.id,
            project_id=self.project.id,
            tasks=cyclic_tasks,
            architecture_rules=self.request.architecture_rules,
        )

        with self.assertRaises(ValueError):
            SemanticPlannerMaterializer.materialize(
                request=self.request,
                proposal=proposal,
                plan_id="plan-1",
            )

    def test_invalid_dependency_reference_fails_closed(self):
        tasks = (
            PlannedTaskSpec(
                id="task-1",
                title="First",
                description="First task",
                acceptance_criteria=("first is complete",),
                depends_on=("missing-task",),
            ),
        )
        proposal = SemanticPlannerProposal(
            mission_id=self.mission.id,
            project_id=self.project.id,
            tasks=tasks,
            architecture_rules=self.request.architecture_rules,
        )

        with self.assertRaises(ValueError):
            SemanticPlannerMaterializer.materialize(
                request=self.request,
                proposal=proposal,
                plan_id="plan-1",
            )

    def test_over_budget_proposal_fails_closed(self):
        request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            max_parallelism=1,
            max_tasks=1,
        )
        proposal = SemanticPlannerProposal(
            mission_id=self.mission.id,
            project_id=self.project.id,
            tasks=self.tasks,
        )

        with self.assertRaisesRegex(ValueError, "max_tasks"):
            SemanticPlannerMaterializer.materialize(
                request=request,
                proposal=proposal,
                plan_id="plan-1",
            )

    def test_invalid_input_types_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "request"):
            SemanticPlannerMaterializer.materialize(
                request=object(),  # type: ignore[arg-type]
                proposal=self._proposal(),
                plan_id="plan-1",
            )
        with self.assertRaisesRegex(ValueError, "proposal"):
            SemanticPlannerMaterializer.materialize(
                request=self.request,
                proposal=object(),  # type: ignore[arg-type]
                plan_id="plan-1",
            )


if __name__ == "__main__":
    unittest.main()
