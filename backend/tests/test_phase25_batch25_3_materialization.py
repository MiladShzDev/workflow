from __future__ import annotations

import json
from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec, ProjectPlanBuilder
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.provider_project_planning import ValidatedProviderProjectPlan
from agent.domain.task_output_contract import TaskOutputContract, TaskOutputContractBinding, TaskOutputMode
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_control_plane_materializer import (
    ProjectControlPlaneMaterializer,
    ProjectMaterializationConflict,
)
from agent.project.project_manager import ProjectManager
from agent.workspace import WorkspaceManager


def build_validated_plan() -> ValidatedProviderProjectPlan:
    project = Project(
        id="project-25-3",
        name="Generic Durable Project",
        workspace_id="workspace-25-3",
    )
    mission = Mission(
        id="mission-25-3",
        project_id=project.id,
        title="Build a generic durable project",
        objective="Persist the admitted project control plane.",
        acceptance_criteria=("Project state survives reload.",),
        status=MissionStatus.ACTIVE,
    )
    tasks = (
        PlannedTaskSpec(
            id="task-1",
            title="Prepare control plane",
            description="Persist canonical project metadata.",
            acceptance_criteria=("Metadata is durable.",),
        ),
        PlannedTaskSpec(
            id="task-2",
            title="Verify control plane",
            description="Reload the canonical project state.",
            acceptance_criteria=("Reload returns the same identities.",),
            depends_on=("task-1",),
        ),
    )
    plan = ProjectPlanBuilder.build(
        plan_id="plan-25-3",
        request=ProjectPlanRequest(
            mission=mission,
            project=project,
            max_parallelism=1,
            max_tasks=8,
        ),
        tasks=tasks,
    )
    plan = replace(plan, output_contracts=(
        TaskOutputContract(task_id="task-1", relative_path="README.md", mode=TaskOutputMode.CREATE_FILE, format_id="markdown"),
        TaskOutputContract(task_id="task-2", relative_path="docs/verification.md", mode=TaskOutputMode.CREATE_FILE, format_id="markdown"),
    ))
    model = ProjectExecutionModel.from_project_plan(
        plan=plan,
        phases=(ProjectPhase(id="phase-1", order=1, batch_ids=("batch-1",)),),
        batches=(
            ProjectBatch(
                id="batch-1",
                phase_id="phase-1",
                order=1,
                task_ids=("task-1", "task-2"),
            ),
        ),
    )
    routing = ProjectTaskRoutingRequirements.from_model(
        model=model,
        workspace_id=project.workspace_id,
        requirements={
            "task-1": TaskRoutingRequirements(
                task_id="task-1",
                required_capabilities=("coding",),
                modality="text",
            ),
            "task-2": TaskRoutingRequirements(
                task_id="task-2",
                required_capabilities=("reasoning",),
                modality="text",
            ),
        },
    )
    return ValidatedProviderProjectPlan(
        plan=plan,
        execution_model=model,
        routing_requirements=routing,
        project_intent="generic durable project",
        mission_objective=mission.objective,
        architecture_intent=("canonical persistence",),
        architecture_plan=None,
        documentation_intent=(),
        execution_constraints=("bounded",),
        verification_intent=("reload persisted state",),
        schema_version="1",
        output_contracts=TaskOutputContractBinding(contracts=(
            TaskOutputContract(task_id="task-1", relative_path="README.md", mode=TaskOutputMode.CREATE_FILE, format_id="markdown"),
            TaskOutputContract(task_id="task-2", relative_path="docs/verification.md", mode=TaskOutputMode.CREATE_FILE, format_id="markdown"),
        )),
    )


class Phase25Batch25_3MaterializationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.manager = ProjectManager(base_path=str(self.root / "projects"))
        self.materializer = ProjectControlPlaneMaterializer(self.manager)
        self.plan = build_validated_plan()

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_fresh_materialization_persists_complete_control_plane(self) -> None:
        result = self.materializer.materialize(validated_plan=self.plan)

        self.assertTrue(result.created)
        self.assertEqual(result.materialized.plan.project.id, "project-25-3")
        self.assertEqual(result.materialized.plan.mission.id, "mission-25-3")
        self.assertEqual(result.materialized.plan.plan_id, "plan-25-3")
        self.assertEqual(
            result.materialized.execution_model.task_graph.task_ids,
            ("task-1", "task-2"),
        )
        self.assertEqual(
            tuple(batch.id for batch in result.materialized.execution_model.batches),
            ("batch-1",),
        )
        self.assertEqual(
            tuple(item.task_id for item in result.materialized.routing_requirements.requirements),
            ("task-1", "task-2"),
        )
        self.assertIsNone(self.manager.load_control_plane("missing-project"))

    def test_materializes_reviewable_plan_files_and_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace_manager = WorkspaceManager(
                project_workspaces_root=root / "workspaces",
            )
            workspace_manager.create_project_workspace(
                self.plan.plan.project.id,
                self.plan.plan.project.workspace_id,
            )
            project_manager = ProjectManager(base_path=str(root / "projects"))
            materializer = ProjectControlPlaneMaterializer(
                project_manager,
                workspace_manager,
            )

            materializer.materialize(validated_plan=self.plan)
            workspace = workspace_manager.get_project_workspace(
                self.plan.plan.project.id,
                self.plan.plan.project.workspace_id,
            )
            plan_file = workspace.planning_path / "project-plan.json"
            self.assertTrue(plan_file.is_file())
            persisted = json.loads(plan_file.read_text(encoding="utf-8"))
            self.assertEqual(persisted["plan_id"], self.plan.plan.plan_id)
            self.assertEqual(
                [task["id"] for task in persisted["task_graph"]["tasks"]],
                ["task-1", "task-2"],
            )
            self.assertTrue((workspace.planning_path / "phases.md").is_file())
            self.assertTrue((workspace.planning_path / "batches.md").is_file())
            self.assertTrue((workspace.planning_path / "tasks.md").is_file())
            self.assertEqual(
                materializer.lifecycle_status(self.plan.plan.project.id),
                "planning_review_required",
            )

            lifecycle_file = workspace.state_path / "project-lifecycle.json"
            self.assertTrue(lifecycle_file.is_file())
            self.assertEqual(
                json.loads(lifecycle_file.read_text(encoding="utf-8"))["status"],
                "planning_review_required",
            )

            materializer.set_lifecycle_status(self.plan.plan.project.id, "building")
            self.assertEqual(
                materializer.lifecycle_status(self.plan.plan.project.id),
                "building",
            )
            with self.assertRaises(ProjectMaterializationConflict):
                materializer.set_lifecycle_status(
                    self.plan.plan.project.id,
                    "planning_review_required",
                )

    def test_exact_retry_is_idempotent(self) -> None:
        first = self.materializer.materialize(validated_plan=self.plan)
        raw_before = self.manager.snapshot_project("project-25-3")

        second = self.materializer.materialize(validated_plan=self.plan)
        raw_after = self.manager.snapshot_project("project-25-3")

        self.assertTrue(first.created)
        self.assertFalse(second.created)
        self.assertEqual(raw_before, raw_after)
        self.assertEqual(second.materialized.plan.plan_id, "plan-25-3")

    def test_conflicting_retry_fails_without_mutating_existing_state(self) -> None:
        self.materializer.materialize(validated_plan=self.plan)
        before = self.manager.snapshot_project("project-25-3")

        conflicting_project = Project(
            id="project-25-3",
            name="Generic Durable Project",
            workspace_id="different-workspace",
        )
        conflicting_mission = Mission(
            id="mission-25-3",
            project_id=conflicting_project.id,
            title="Build a generic durable project",
            objective="Persist the admitted project control plane.",
            acceptance_criteria=("Project state survives reload.",),
            status=MissionStatus.ACTIVE,
        )
        conflicting_plan = ProjectPlanBuilder.build(
            plan_id="different-plan",
            request=__import__("agent.domain.planner", fromlist=["ProjectPlanRequest"]).ProjectPlanRequest(
                mission=conflicting_mission,
                project=conflicting_project,
                max_parallelism=1,
                max_tasks=8,
            ),
            tasks=(
                PlannedTaskSpec(
                    id="task-1",
                    title="Prepare control plane",
                    description="Persist canonical project metadata.",
                    acceptance_criteria=("Metadata is durable.",),
                ),
            ),
        )
        model = ProjectExecutionModel.from_project_plan(
            plan=conflicting_plan,
            phases=(ProjectPhase(id="phase-1", order=1, batch_ids=("batch-1",)),),
            batches=(ProjectBatch(id="batch-1", phase_id="phase-1", order=1, task_ids=("task-1",)),),
        )
        routing = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=conflicting_project.workspace_id,
            requirements={
                "task-1": TaskRoutingRequirements(
                    task_id="task-1",
                    required_capabilities=("coding",),
                ),
            },
        )
        conflicting = ValidatedProviderProjectPlan(
            plan=conflicting_plan,
            execution_model=model,
            routing_requirements=routing,
            project_intent="conflict",
            mission_objective=conflicting_mission.objective,
            architecture_intent=("different",),
            architecture_plan=None,
            documentation_intent=(),
            execution_constraints=("bounded",),
            verification_intent=("different",),
            schema_version="1",
            output_contracts=TaskOutputContractBinding(contracts=(
                TaskOutputContract(
                    task_id="task-1",
                    relative_path="README.md",
                    mode=TaskOutputMode.CREATE_FILE,
                    format_id="markdown",
                ),
            )),
        )

        with self.assertRaises(ProjectMaterializationConflict):
            self.materializer.materialize(validated_plan=conflicting)

        self.assertEqual(before, self.manager.snapshot_project("project-25-3"))

    def test_reload_reconstructs_same_canonical_state(self) -> None:
        self.materializer.materialize(validated_plan=self.plan)
        reloaded_manager = ProjectManager(base_path=str(self.root / "projects"))
        reloaded_materializer = ProjectControlPlaneMaterializer(reloaded_manager)
        reloaded = reloaded_materializer.load(project_id="project-25-3")

        self.assertIsNotNone(reloaded)
        assert reloaded is not None
        self.assertEqual(reloaded.plan, self.plan.plan)
        self.assertEqual(
            reloaded.execution_model,
            self.plan.execution_model,
        )
        self.assertEqual(
            reloaded.routing_requirements,
            self.plan.routing_requirements,
        )

    def test_materialization_does_not_create_workspace(self) -> None:
        self.materializer.materialize(validated_plan=self.plan)

        workspace_root = Path(self.root / "myagent-workspaces" / "project-25-3")
        self.assertFalse(workspace_root.exists())

        document = json.loads(
            (self.root / "projects" / "project-25-3.json").read_text(encoding="utf-8")
        )
        self.assertIn("control_plane", document["project"])


if __name__ == "__main__":
    unittest.main()
