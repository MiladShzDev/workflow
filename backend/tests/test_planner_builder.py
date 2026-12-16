import unittest

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest, ReplanPolicy
from agent.domain.planner_builder import PlannedTaskSpec, ProjectPlanBuilder

class PlannerBuilderTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(id="project-1", name="Demo", workspace_id="workspace-1")
        self.mission = Mission(id="mission-1", project_id=self.project.id, title="Build demo", objective="Build a verifiable demo", acceptance_criteria=("demo works",))

    def request(self, **overrides):
        values = dict(mission=self.mission, project=self.project, architecture_rules=("canonical actions",), max_parallelism=2, max_tasks=4, max_dependencies_per_task=2, replan_policy=ReplanPolicy(max_attempts=2, max_task_additions=2))
        values.update(overrides)
        return ProjectPlanRequest(**values)

    def test_materializes_canonical_task_graph(self):
        plan = ProjectPlanBuilder.build(plan_id="plan-1", request=self.request(), tasks=(PlannedTaskSpec("task-a", "Prepare", "Prepare", ("prepared",)), PlannedTaskSpec("task-b", "Verify", "Verify", ("verified",), ("task-a",))))
        self.assertEqual(plan.task_graph.topological_order(), ("task-a", "task-b"))
        self.assertEqual(plan.architecture_rules, ("canonical actions",))
        self.assertEqual(plan.replan_policy.max_attempts, 2)

    def test_preserves_acceptance_and_dependencies(self):
        plan = ProjectPlanBuilder.build(plan_id="plan-1", request=self.request(max_parallelism=1), tasks=(PlannedTaskSpec("task-a", "Implement", "Implement", ("unit tests pass", "lint passes")),))
        task = plan.task_graph.get_task("task-a")
        self.assertEqual(task.acceptance_criteria, ("unit tests pass", "lint passes"))
        self.assertEqual(task.depends_on, ())

    def test_rejects_empty_tasks(self):
        with self.assertRaises(ValueError):
            ProjectPlanBuilder.build(plan_id="plan-1", request=self.request(), tasks=())

    def test_rejects_task_count_over_budget(self):
        with self.assertRaises(ValueError):
            ProjectPlanBuilder.build(plan_id="plan-1", request=self.request(max_tasks=1, max_parallelism=1), tasks=(PlannedTaskSpec("a","A","A",("a",)), PlannedTaskSpec("b","B","B",("b",))))

    def test_rejects_duplicate_ids(self):
        task = PlannedTaskSpec("a","A","A",("a",))
        with self.assertRaises(ValueError):
            ProjectPlanBuilder.build(plan_id="plan-1", request=self.request(max_parallelism=1), tasks=(task, task))

    def test_rejects_parallelism_above_materialized_count(self):
        with self.assertRaises(ValueError):
            ProjectPlanBuilder.build(plan_id="plan-1", request=self.request(max_parallelism=2), tasks=(PlannedTaskSpec("a","A","A",("a",)),))

    def test_rejects_unknown_dependency(self):
        with self.assertRaises(ValueError):
            ProjectPlanBuilder.build(plan_id="plan-1", request=self.request(max_parallelism=1), tasks=(PlannedTaskSpec("a","A","A",("a",),("missing",)),))

    def test_boundary_has_no_execution_side_effects(self):
        plan = ProjectPlanBuilder.build(plan_id="plan-1", request=self.request(max_parallelism=1), tasks=(PlannedTaskSpec("a","A","A",("a",)),))
        self.assertEqual(plan.project.workspace_id, "workspace-1")
        self.assertEqual(plan.task_graph.task_ids, ("a",))

if __name__ == "__main__":
    unittest.main()
