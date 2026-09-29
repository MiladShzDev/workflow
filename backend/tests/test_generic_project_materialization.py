import tempfile
import unittest
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.domain.generic_intent import (
    GenericIntentKind,
    GenericIntentResolution,
)
from agent.domain.generic_project_plan import (
    GenericPlannedTask,
    GenericProjectPlanProposal,
    GenericProjectPlanValidator,
)
from agent.domain.generic_project_materialization import (
    GenericProjectControlPlane,
    GenericProjectMaterializer,
)
from agent.domain.project_lifecycle import ProjectLifecycleStage
from agent.process_manager import ProcessManager
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrator
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_manager import ProjectManager
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_verification_integrator import ProjectVerificationIntegrator
from agent.workspace import WorkspaceManager


def make_validated():
    intent = GenericIntentResolution(
        request_id="request-25-3",
        intent_kind=GenericIntentKind.PROJECT,
        confidence=1.0,
        evidence=("user requested a project",),
        classifier_id="test",
        normalized_objective="Build a generic project",
        project_candidate="Generic Project",
    )
    proposal = GenericProjectPlanProposal(
        request_id=intent.request_id,
        project_name="Generic Project",
        mission_title="Build generic project",
        mission_objective="Build a generic project",
        mission_acceptance_criteria=("project is materialized",),
        architecture_intent=("bounded architecture",),
        phases=("phase-1", "phase-2"),
        batches=("batch-1", "batch-2"),
        tasks=(
            GenericPlannedTask(
                id="task-1",
                title="Prepare",
                description="Prepare the project",
                acceptance_criteria=("prepared",),
                capabilities=("coding",),
                phase_id="phase-1",
                batch_id="batch-1",
            ),
            GenericPlannedTask(
                id="task-2",
                title="Verify",
                description="Verify the project",
                acceptance_criteria=("verified",),
                depends_on=("task-1",),
                capabilities=("reasoning",),
                phase_id="phase-2",
                batch_id="batch-2",
            ),
        ),
        execution_constraints=("bounded",),
        verification_intent=("verify project state",),
    )
    return GenericProjectPlanValidator.validate(intent=intent, proposal=proposal)


class GenericProjectMaterializationTests(unittest.TestCase):
    def test_materializer_creates_canonical_project_mission_task_graph_and_execution_model(self):
        materialization = GenericProjectMaterializer.materialize(
            validated_plan=make_validated(),
        )

        self.assertEqual(materialization.project.name, "Generic Project")
        self.assertEqual(materialization.plan.mission, materialization.mission)
        self.assertEqual(materialization.plan.task_graph.project_id, materialization.project.id)
        self.assertEqual(
            materialization.execution_model.task_graph.task_ids,
            ("task-1", "task-2"),
        )
        self.assertEqual(
            tuple(phase.id for phase in materialization.execution_model.phases),
            ("phase-1", "phase-2"),
        )

    def test_control_plane_persists_initial_execution_state_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace_manager = WorkspaceManager(root / "workspaces")
            project_manager = ProjectManager(str(root / "projects"))
            checkpoint_store = ProjectLifecycleCheckpointStore(root / "checkpoints.json")
            composer = ProjectLifecycleComposer(
                ProjectLifecycleExecutor(
                    ActionExecutor(ActionRegistry()),
                    ProcessManager(),
                    checkpoint_store,
                ),
                checkpoint_store,
                ProjectVerificationIntegrator(),
            )
            control_plane = GenericProjectControlPlane(
                workspace_manager=workspace_manager,
                project_manager=project_manager,
                bootstrap_integrator=ProjectBootstrapIntegrator(
                    workspace_manager,
                    project_manager,
                    composer,
                ),
            )

            first = control_plane.materialize(validated_plan=make_validated())
            second = control_plane.materialize(validated_plan=make_validated())

            self.assertFalse(first.idempotent)
            self.assertTrue(second.idempotent)
            self.assertEqual(first.execution_state, second.execution_state)
            self.assertEqual(first.lifecycle_stage, ProjectLifecycleStage.READY)

            workspace = workspace_manager.get_project_workspace(
                first.materialization.project.id,
                first.materialization.project.workspace_id,
            )
            self.assertIsNotNone(ProjectExecutionStateStore(workspace).load())

    def test_conflicting_existing_project_identity_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace_manager = WorkspaceManager(root / "workspaces")
            project_manager = ProjectManager(str(root / "projects"))
            checkpoint_store = ProjectLifecycleCheckpointStore(root / "checkpoints.json")
            composer = ProjectLifecycleComposer(
                ProjectLifecycleExecutor(
                    ActionExecutor(ActionRegistry()),
                    ProcessManager(),
                    checkpoint_store,
                ),
                checkpoint_store,
                ProjectVerificationIntegrator(),
            )
            control_plane = GenericProjectControlPlane(
                workspace_manager=workspace_manager,
                project_manager=project_manager,
                bootstrap_integrator=ProjectBootstrapIntegrator(
                    workspace_manager,
                    project_manager,
                    composer,
                ),
            )

            first = control_plane.materialize(validated_plan=make_validated())
            snapshot = project_manager.snapshot_project(first.materialization.project.id)
            snapshot["project"]["name"] = "Conflicting Project"
            project_manager.restore_project(first.materialization.project.id, snapshot)

            with self.assertRaises(ValueError):
                control_plane.materialize(validated_plan=make_validated())


if __name__ == "__main__":
    unittest.main()
