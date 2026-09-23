import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.domain.architecture_plan import (
    ProjectArchitecturePlan,
    ProjectArchitecturePlanBuilder,
    ProjectArchitecturePlanRequest,
    TechnologySelection,
)
from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec, ProjectPlanBuilder
from agent.project.project_architecture_plan_persistence import ProjectArchitecturePlanPersistence
from agent.workspace import WorkspaceManager


class ProjectArchitecturePlanContractTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(id="project-1", name="Demo", workspace_id="workspace-1")
        self.mission = Mission(
            id="mission-1",
            project_id="project-1",
            title="Build demo",
            objective="Build a verifiable demo",
            acceptance_criteria=("demo works",),
        )

    def request(self):
        return ProjectArchitecturePlanRequest(
            project=self.project,
            technology_selections=(
                TechnologySelection("framework", "FastAPI", "1"),
                TechnologySelection("language", "Python", "3.14"),
            ),
            structure_constraints=("src layout", "tests required"),
            architecture_rules=("canonical actions", "fail closed"),
            required_phases=("bootstrap", "implementation", "verification"),
            required_capabilities=("coding", "testing"),
            verification_expectations=("unit tests pass", "compile succeeds"),
        )

    def test_materialization_is_deterministic_and_canonical(self):
        first = ProjectArchitecturePlanBuilder.build(plan_id="architecture-1", request=self.request())
        second = ProjectArchitecturePlanBuilder.build(plan_id="architecture-1", request=self.request())
        self.assertEqual(first, second)
        self.assertEqual(first.structure_constraints, ("src layout", "tests required"))
        self.assertEqual(first.technology_selections[0].category, "framework")
        self.assertEqual(first.required_capabilities, ("coding", "testing"))

    def test_project_plan_preserves_architecture_plan_identity(self):
        architecture = ProjectArchitecturePlanBuilder.build(plan_id="architecture-1", request=self.request())
        request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            architecture_plan=architecture,
            max_tasks=1,
        )
        plan = ProjectPlanBuilder.build(
            plan_id="plan-1",
            request=request,
            tasks=(PlannedTaskSpec("task-1", "Implement", "Implement the demo", ("demo works",)),),
        )
        self.assertIs(plan.architecture_plan, architecture)
        self.assertEqual(plan.architecture_rules, architecture.architecture_rules)

    def test_architecture_plan_identity_mismatch_is_rejected(self):
        architecture = ProjectArchitecturePlan(
            plan_id="architecture-1",
            project_id="project-1",
            workspace_id="other-workspace",
            technology_selections=(TechnologySelection("framework", "FastAPI"),),
        )
        with self.assertRaises(ValueError):
            ProjectPlanRequest(
                mission=self.mission,
                project=self.project,
                architecture_plan=architecture,
            )

    def test_bounded_fields_reject_overflow(self):
        with self.assertRaises(ValueError):
            ProjectArchitecturePlanRequest(
                project=self.project,
                technology_selections=(TechnologySelection("framework", "FastAPI"),),
                required_capabilities=tuple(f"cap-{i}" for i in range(33)),
            )

    def test_persistence_round_trip_stays_inside_planning_directory(self):
        with TemporaryDirectory() as temp:
            manager = WorkspaceManager(project_workspaces_root=Path(temp) / "workspaces")
            workspace = manager.create_project_workspace("project-1", "workspace-1")
            architecture = ProjectArchitecturePlanBuilder.build(plan_id="architecture-1", request=self.request())
            path = ProjectArchitecturePlanPersistence.save(workspace, architecture)
            restored = ProjectArchitecturePlanPersistence.load(workspace)

            self.assertEqual(path, workspace.planning_path / "architecture-plan.json")
            self.assertEqual(restored, architecture)
            self.assertTrue(path.is_file())
            self.assertFalse((workspace.root_path / "architecture-plan.json").exists())

    def test_persistence_rejects_identity_mismatch(self):
        with TemporaryDirectory() as temp:
            manager = WorkspaceManager(project_workspaces_root=Path(temp) / "workspaces")
            workspace = manager.create_project_workspace("project-1", "workspace-1")
            architecture = ProjectArchitecturePlanBuilder.build(plan_id="architecture-1", request=self.request())
            path = ProjectArchitecturePlanPersistence.save(workspace, architecture)
            payload = path.read_text(encoding="utf-8").replace(
                '"workspace_id": "workspace-1"',
                '"workspace_id": "other-workspace"',
            )
            path.write_text(payload, encoding="utf-8")
            with self.assertRaises(ValueError):
                ProjectArchitecturePlanPersistence.load(workspace)


if __name__ == "__main__":
    unittest.main()
