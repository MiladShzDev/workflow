import unittest

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest, ProjectPlan, ReplanPolicy
from agent.domain.planner_builder import PlannedTaskSpec, ProjectPlanBuilder
from agent.domain.planner_replan import BoundedReplanValidator, ReplanProposal


class BoundedReplanValidatorTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(id="project-1", name="Demo", workspace_id="ws-1")
        self.mission = Mission(
            id="mission-1",
            project_id=self.project.id,
            title="Build",
            objective="Build demo",
            acceptance_criteria=("works",),
        )
        self.request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            max_tasks=4,
            max_parallelism=1,
            replan_policy=ReplanPolicy(max_attempts=2, max_task_additions=1),
        )
        self.task_a = PlannedTaskSpec(
            id="task-a",
            title="A",
            description="A",
            acceptance_criteria=("A done",),
        )
        self.task_b = PlannedTaskSpec(
            id="task-b",
            title="B",
            description="B",
            acceptance_criteria=("B done",),
            depends_on=("task-a",),
        )
        self.plan = ProjectPlanBuilder.build(
            plan_id="plan-1",
            request=self.request,
            tasks=(self.task_a,),
        )

    def test_accepts_bounded_replacement_and_preserves_order(self):
        proposal = ReplanProposal(attempt=1, tasks=(self.task_b, self.task_a))
        result = BoundedReplanValidator.validate(
            request=self.request,
            current_plan=self.plan,
            proposal=proposal,
        )
        self.assertEqual(result, (self.task_b, self.task_a))

    def test_rejects_zero_attempt_policy(self):
        request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            replan_policy=ReplanPolicy(max_attempts=0, max_task_additions=1),
        )
        with self.assertRaises(ValueError):
            BoundedReplanValidator.validate(
                request=request,
                current_plan=self.plan,
                proposal=ReplanProposal(1, (self.task_a,)),
            )

    def test_rejects_attempt_over_budget(self):
        with self.assertRaises(ValueError):
            BoundedReplanValidator.validate(
                request=self.request,
                current_plan=self.plan,
                proposal=ReplanProposal(3, (self.task_a,)),
            )

    def test_rejects_task_addition_over_budget(self):
        task_c = PlannedTaskSpec(
            id="task-c",
            title="C",
            description="C",
            acceptance_criteria=("C done",),
        )
        with self.assertRaises(ValueError):
            BoundedReplanValidator.validate(
                request=self.request,
                current_plan=self.plan,
                proposal=ReplanProposal(1, (self.task_b, task_c, self.task_a)),
            )

    def test_rejects_total_task_budget_overflow(self):
        request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            max_tasks=2,
            max_parallelism=1,
            replan_policy=ReplanPolicy(max_attempts=2, max_task_additions=2),
        )
        with self.assertRaises(ValueError):
            BoundedReplanValidator.validate(
                request=request,
                current_plan=self.plan,
                proposal=ReplanProposal(
                    1,
                    (
                        self.task_a,
                        self.task_b,
                        PlannedTaskSpec(
                            id="task-c",
                            title="C",
                            description="C",
                            acceptance_criteria=("C done",),
                        ),
                    ),
                ),
            )

    def test_rejects_scope_mismatch(self):
        other_project = Project(id="project-2", name="Other", workspace_id="ws-2")
        other_mission = Mission(
            id="mission-2",
            project_id=other_project.id,
            title="Other",
            objective="Other",
            acceptance_criteria=("done",),
        )
        request = ProjectPlanRequest(
            mission=other_mission,
            project=other_project,
            replan_policy=ReplanPolicy(max_attempts=1, max_task_additions=1),
        )
        with self.assertRaises(ValueError):
            BoundedReplanValidator.validate(
                request=request,
                current_plan=self.plan,
                proposal=ReplanProposal(1, (self.task_a,)),
            )

    def test_rejects_invalid_proposal_item(self):
        with self.assertRaises(ValueError):
            ReplanProposal(1, ("invalid",))

    def test_does_not_mutate_current_plan(self):
        original = self.plan.task_graph.task_ids
        proposal = ReplanProposal(1, (self.task_b, self.task_a))
        BoundedReplanValidator.validate(
            request=self.request,
            current_plan=self.plan,
            proposal=proposal,
        )
        self.assertEqual(self.plan.task_graph.task_ids, original)


if __name__ == "__main__":
    unittest.main()
