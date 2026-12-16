import unittest

from agent.domain.intake import MissionIntakeClassification, IntakeKind
from agent.domain.models import Mission, Project, Task
from agent.domain.planner import (
    MAX_ARCHITECTURE_RULES,
    MAX_REPLAN_ATTEMPTS,
    ProjectPlan,
    ProjectPlanRequest,
    ReplanPolicy,
)


class PlannerContractTests(unittest.TestCase):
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

    def test_replan_policy_is_bounded(self) -> None:
        policy = ReplanPolicy(max_attempts=MAX_REPLAN_ATTEMPTS, max_task_additions=256)
        self.assertEqual(policy.max_attempts, MAX_REPLAN_ATTEMPTS)
        with self.assertRaises(ValueError):
            ReplanPolicy(max_attempts=MAX_REPLAN_ATTEMPTS + 1)
        with self.assertRaises(ValueError):
            ReplanPolicy(max_task_additions=257)

    def test_architecture_rules_are_bounded_and_unique(self) -> None:
        rules = tuple(f"rule-{index}" for index in range(MAX_ARCHITECTURE_RULES))
        request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            architecture_rules=rules,
        )
        self.assertEqual(len(request.architecture_rules), MAX_ARCHITECTURE_RULES)
        with self.assertRaises(ValueError):
            ProjectPlanRequest(
                mission=self.mission,
                project=self.project,
                architecture_rules=("same", "same"),
            )

    def test_plan_request_requires_matching_project_scope(self) -> None:
        other_project = Project(
            id="project-2",
            name="Other",
            workspace_id="workspace-2",
        )
        with self.assertRaises(ValueError):
            ProjectPlanRequest(
                mission=self.mission,
                project=other_project,
            )

    def test_plan_request_is_immutable(self) -> None:
        request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
        )
        with self.assertRaises(Exception):
            request.max_parallelism = 2

    def test_plan_builds_canonical_task_graph(self) -> None:
        tasks = (
            Task(
                id="task-a",
                mission_id=self.mission.id,
                project_id=self.project.id,
                title="Prepare",
                description="Prepare the project",
                acceptance_criteria=("prepared",),
            ),
            Task(
                id="task-b",
                mission_id=self.mission.id,
                project_id=self.project.id,
                title="Verify",
                description="Verify the project",
                acceptance_criteria=("verified",),
                depends_on=("task-a",),
            ),
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=self.mission,
            project=self.project,
            tasks=tasks,
            architecture_rules=("Use canonical actions",),
            replan_policy=ReplanPolicy(max_attempts=2, max_task_additions=4),
        )
        self.assertEqual(plan.task_graph.topological_order(), ("task-a", "task-b"))
        self.assertEqual(plan.replan_policy.max_attempts, 2)

    def test_plan_rejects_graph_scope_mismatch(self) -> None:
        other_mission = Mission(
            id="mission-2",
            project_id=self.project.id,
            title="Other",
            objective="Other objective",
            acceptance_criteria=("other",),
        )
        task = Task(
            id="task-a",
            mission_id=other_mission.id,
            project_id=self.project.id,
            title="Other task",
            description="Other task",
            acceptance_criteria=("done",),
        )
        with self.assertRaises(ValueError):
            ProjectPlan.from_tasks(
                plan_id="plan-1",
                mission=self.mission,
                project=self.project,
                tasks=(task,),
            )

    def test_plan_does_not_execute_or_mutate_workspace(self) -> None:
        plan = ProjectPlan.from_tasks(
            plan_id="plan-1",
            mission=self.mission,
            project=self.project,
            tasks=(
                Task(
                    id="task-a",
                    mission_id=self.mission.id,
                    project_id=self.project.id,
                    title="Prepare",
                    description="Prepare",
                    acceptance_criteria=("prepared",),
                ),
            ),
        )
        self.assertEqual(plan.project.workspace_id, "workspace-1")
        self.assertEqual(plan.task_graph.task_ids, ("task-a",))


if __name__ == "__main__":
    unittest.main()
