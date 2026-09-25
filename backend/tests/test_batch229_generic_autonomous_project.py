import json
import tempfile
import unittest
from pathlib import Path

from agent.domain.architecture_plan import (
    ProjectArchitecturePlanBuilder,
    ProjectArchitecturePlanRequest,
    TechnologySelection,
)
from agent.domain.models import Mission, MissionStatus, Project
from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_proposal import SemanticPlannerProposal
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.semantic_planner_materializer import SemanticPlannerMaterializer
from agent.domain.project_workflow_intent import DeterministicProjectWorkflowIntent
from agent.project.project_control_plane_persistence import ProjectControlPlanePersistence
from agent.workspace import WorkspaceManager


class TestBatch229GenericAutonomousProject(unittest.TestCase):
    def _plan(self):
        mission = Mission(
            id="mission-1",
            project_id="mytasks-1",
            title="MyTasks",
            objective="Build a task-management application",
            acceptance_criteria=("CRUD works", "Data persists"),
            status=MissionStatus.ACTIVE,
        )
        project = Project(id="mytasks-1", name="MyTasks", workspace_id="workspace-1")
        architecture = ProjectArchitecturePlanBuilder.build(
            plan_id="architecture-1",
            request=ProjectArchitecturePlanRequest(
                project=project,
                technology_selections=(TechnologySelection("framework", "Flutter"),),
                architecture_rules=("clean layered architecture",),
                required_phases=("foundation", "implementation"),
                required_capabilities=("coding", "testing"),
                verification_expectations=("flutter analyze passes",),
            ),
        )
        tasks = (
            PlannedTaskSpec(
                id="task-foundation",
                title="Create project foundation",
                description="Create the requested project foundation and configuration.",
                acceptance_criteria=("Project foundation exists",),
                required_capabilities=("coding",),
            ),
            PlannedTaskSpec(
                id="task-tests",
                title="Implement tests",
                description="Implement and run the project's core tests.",
                acceptance_criteria=("Core tests pass",),
                depends_on=("task-foundation",),
                required_capabilities=("coding", "testing"),
            ),
        )
        request = ProjectPlanRequest(
            mission=mission,
            project=project,
            architecture_rules=architecture.architecture_rules,
            architecture_plan=architecture,
            max_parallelism=1,
            max_tasks=8,
        )
        proposal = SemanticPlannerProposal(
            mission_id=mission.id,
            project_id=project.id,
            tasks=tasks,
            architecture_rules=architecture.architecture_rules,
        )
        plan = SemanticPlannerMaterializer.materialize(
            request=request,
            proposal=proposal,
            plan_id="plan-1",
        )
        model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=(
                ProjectPhase("phase-foundation", 1, ("batch-foundation",)),
                ProjectPhase("phase-implementation", 2, ("batch-tests",)),
            ),
            batches=(
                ProjectBatch("batch-foundation", "phase-foundation", 1, ("task-foundation",)),
                ProjectBatch("batch-tests", "phase-implementation", 1, ("task-tests",)),
            ),
        )
        return plan, model

    def test_provider_materialized_task_metadata_survives_plan(self):
        plan, _ = self._plan()
        task = plan.task_graph.get_task("task-tests")
        self.assertIsNotNone(task)
        self.assertEqual(task.required_capabilities, ("coding", "testing"))
        self.assertEqual(task.modality, "text")

    def test_control_plane_persists_mission_phases_batches_rules_and_state(self):
        plan, model = self._plan()
        with tempfile.TemporaryDirectory() as tmp:
            manager = WorkspaceManager(project_workspaces_root=Path(tmp) / "workspaces")
            workspace = manager.create_project_workspace("mytasks-1", "workspace-1")
            files = ProjectControlPlanePersistence.save(
                workspace,
                plan=plan,
                execution_model=model,
            )
            self.assertTrue(all(path.is_file() for path in files))
            self.assertEqual(json.loads((workspace.planning_path / "mission.json").read_text())["mission"]["title"], "MyTasks")
            self.assertEqual(len(json.loads((workspace.planning_path / "task-graph.json").read_text())["task_graph"]["tasks"]), 2)
            self.assertEqual(len(json.loads((workspace.planning_path / "execution-model.json").read_text())["phases"]), 2)
            self.assertEqual(json.loads((workspace.rules_path / "project-rules.json").read_text())["required_capabilities"], ["coding", "testing"])

    def test_legacy_project_workflow_recognizer_has_no_domain_allowlist(self):
        self.assertIsNone(
            DeterministicProjectWorkflowIntent.recognize(
                "Build a Flutter counter project and open it in Android Studio"
            )
        )


if __name__ == "__main__":
    unittest.main()
