import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.provider_project_planning import (
    ProviderProjectPlanningAdapter,
    SUPPORTED_PROVIDER_PLANNING_VERSION,
)
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrator
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_verification_integrator import ProjectVerificationIntegrator
from agent.project.project_control_plane_materializer import ProjectControlPlaneMaterializer
from agent.project.project_creation_admission import ProjectCreationAdmissionBoundary
from agent.project.project_manager import ProjectManager
from agent.project.project_mission_initialization import ProjectMissionInitializationBoundary
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrator
from agent.workspace import WorkspaceManager


def _request() -> ProjectPlanRequest:
    project = Project(id="project-1", name="generic", workspace_id="workspace-1")
    mission = Mission(
        id="mission-1",
        project_id=project.id,
        title="Build product",
        objective="Build a generic product",
        acceptance_criteria=("product is verifiable",),
    )
    return ProjectPlanRequest(
        mission=mission,
        project=project,
        max_tasks=4,
        max_parallelism=2,
    )


def _payload(**overrides):
    payload = {
        "schema_version": SUPPORTED_PROVIDER_PLANNING_VERSION,
        "plan_id": "plan-1",
        "mission_id": "mission-1",
        "project_id": "project-1",
        "workspace_id": "workspace-1",
        "project_intent": "Build a generic product with a verifiable workflow",
        "mission_objective": "Build a generic product",
        "architecture_intent": ["separate domain and infrastructure"],
        "architecture_plan": {
            "technology_selections": [{"category": "backend", "name": "Python", "version": None}],
            "structure_constraints": ["Implementation root: python_backend/"],
            "architecture_rules": [],
            "required_phases": [],
            "required_capabilities": [],
            "verification_expectations": [],
        },
        "phases": [{"id": "phase-1", "order": 1, "batch_ids": ["batch-1", "batch-2"]}],
        "batches": [
            {"id": "batch-1", "phase_id": "phase-1", "order": 1, "task_ids": ["task-1"]},
            {"id": "batch-2", "phase_id": "phase-1", "order": 2, "task_ids": ["task-2"]},
        ],
        "tasks": [
            {
                "id": "task-1",
                "title": "Implement domain",
                "description": "Implement the domain layer",
                "acceptance_criteria": ["domain tests pass"],
                "depends_on": [],
            },
            {
                "id": "task-2",
                "title": "Verify product",
                "description": "Verify the product",
                "acceptance_criteria": ["verification passes"],
                "depends_on": ["task-1"],
            },
        ],
        "routing_requirements": [
            {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"},
            {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
        ],
        "execution_constraints": ["bounded", "no direct workspace mutation"],
        "verification_intent": ["run task acceptance checks"],
        "documentation_intent": [{
            "relative_path": "python_backend/src/domain.py",
            "purpose": "Describe domain model",
            "phase_id": "phase-1",
            "batch_id": "batch-1",
            "task_id": "task-1",
            "content_responsibility": "Document domain entities and invariants",
            "verification_expectation": "Ensure names and paths match implementation",
        }],
        "output_contracts": [
            {"task_id": "task-1", "relative_path": "python_backend/src/domain.py", "mode": "create_file"},
            {
                "task_id": "task-2",
                "relative_path": "README.md",
                "mode": "replace_file",
                "expected_prior_sha256": "a" * 64,
            },
        ],
    }
    payload.update(overrides)
    return payload


def _validated_plan():
    response = ProviderProjectPlanningAdapter.normalize_response(_payload())
    return ProviderProjectPlanningAdapter()._materialize(_request(), response)


class ProjectCreationAdmissionIntegrationTests(unittest.TestCase):
    def _build_boundary(self, root: Path):
        workspace_root = root / "workspaces"
        workspace_root.mkdir(parents=True)
        workspace_manager = WorkspaceManager(project_workspaces_root=workspace_root)
        project_manager = ProjectManager(base_path=str(root / "projects"))
        checkpoint_store = ProjectLifecycleCheckpointStore(root / "checkpoints.json")
        lifecycle_composer = ProjectLifecycleComposer(
            ProjectLifecycleExecutor.__new__(ProjectLifecycleExecutor),
            checkpoint_store,
            ProjectVerificationIntegrator(),
        )
        # Admission initializes the workspace and durable plan; it does not execute
        # planned Tasks, so the executor is not invoked by these regression tests.
        bootstrap = ProjectBootstrapIntegrator(
            workspace_manager,
            project_manager,
            lifecycle_composer,
        )
        mission_initialization = ProjectMissionInitializationBoundary(bootstrap)
        materializer = ProjectControlPlaneMaterializer(project_manager, workspace_manager)
        boundary = ProjectCreationAdmissionBoundary(
            project_manager=project_manager,
            workspace_manager=workspace_manager,
            mission_initialization=mission_initialization,
            materializer=materializer,
        )
        return boundary, project_manager, workspace_manager, materializer

    def test_admission_persists_plan_and_stops_at_review_required(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            boundary, project_manager, workspace_manager, _ = self._build_boundary(root)

            result = boundary.admit(_validated_plan())

            self.assertEqual(result.project_id, "project-1")
            self.assertEqual(result.workspace_id, "workspace-1")
            self.assertEqual(result.plan_id, "plan-1")
            self.assertEqual(result.lifecycle_status, "planning_review_required")
            self.assertTrue(Path(result.workspace_path).is_dir())
            self.assertTrue((Path(result.workspace_path) / ".myagent" / "planning").exists())

            durable = project_manager.load_control_plane("project-1")
            self.assertIsNotNone(durable)
            self.assertEqual(durable["lifecycle_status"], "planning_review_required")
            self.assertEqual(
                [task["id"] for task in durable["task_graph"]["tasks"]],
                ["task-1", "task-2"],
            )
            self.assertEqual(durable["batches"][1]["task_ids"], ["task-2"])
            self.assertEqual(durable["task_graph"]["tasks"][1]["depends_on"], ["task-1"])
            self.assertNotIn(durable["lifecycle_status"], {"building", "completed"})

    def test_identical_retry_is_idempotent(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            boundary, project_manager, _, _ = self._build_boundary(root)
            first = boundary.admit(_validated_plan())
            second = boundary.admit(_validated_plan())

            self.assertTrue(first.created)
            self.assertFalse(second.created)
            self.assertEqual(first.plan_id, second.plan_id)
            self.assertEqual(
                project_manager.load_control_plane("project-1")["lifecycle_status"],
                "planning_review_required",
            )

    def test_materialization_failure_compensates_new_project_and_workspace(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            boundary, project_manager, workspace_manager, materializer = self._build_boundary(root)

            def fail_materialization(*, validated_plan):
                raise RuntimeError("injected materialization failure")

            materializer.materialize = fail_materialization
            boundary._materializer = materializer

            with self.assertRaisesRegex(RuntimeError, "injected materialization failure"):
                boundary.admit(_validated_plan())

            self.assertIsNone(project_manager.snapshot_project("project-1"))
            self.assertFalse(workspace_manager.project_workspace_path("project-1").exists())


    def test_workspace_projection_failure_after_control_plane_persist_compensates_new_admission(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            boundary, project_manager, workspace_manager, materializer = self._build_boundary(root)

            def fail_workspace_projection(payload):
                raise OSError("injected workspace projection failure")

            materializer._persist_workspace_files = fail_workspace_projection
            boundary._materializer = materializer

            with self.assertRaisesRegex(OSError, "injected workspace projection failure"):
                boundary.admit(_validated_plan())

            # The failure occurs after ProjectManager has persisted the control plane.
            # Admission must compensate both durable project state and the new workspace.
            self.assertIsNone(project_manager.snapshot_project("project-1"))
            self.assertFalse(workspace_manager.project_workspace_path("project-1").exists())


    def test_existing_control_plane_projection_failure_preserves_state_and_reconciles(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            boundary, project_manager, workspace_manager, materializer = self._build_boundary(root)
            first = boundary.admit(_validated_plan())
            workspace_path = Path(first.workspace_path)
            plan_file = workspace_path / ".myagent" / "planning" / "project-plan.json"
            self.assertTrue(plan_file.is_file())
            plan_file.unlink()
            original_persist_workspace_files = materializer._persist_workspace_files

            def fail_workspace_projection(payload):
                raise OSError("injected existing-plan workspace projection failure")

            materializer._persist_workspace_files = fail_workspace_projection
            with self.assertRaisesRegex(
                OSError,
                "injected existing-plan workspace projection failure",
            ):
                boundary.admit(_validated_plan())

            # A failed retry must not compensate a plan/workspace owned by an earlier admission.
            durable = project_manager.load_control_plane("project-1")
            self.assertIsNotNone(durable)
            self.assertEqual(durable["lifecycle_status"], "planning_review_required")
            self.assertTrue(workspace_path.is_dir())
            self.assertFalse(plan_file.exists())

            # Reconciliation projects the durable Control Plane back into the incomplete workspace.
            materializer._persist_workspace_files = original_persist_workspace_files
            reconciled = materializer.reconcile_workspace_files("project-1")
            self.assertEqual(reconciled.plan.plan_id, "plan-1")
            self.assertTrue(plan_file.is_file())

            retry = boundary.admit(_validated_plan())
            self.assertFalse(retry.created)
            self.assertEqual(retry.lifecycle_status, "planning_review_required")


    def test_reconciliation_replaces_corrupt_plan_projection_from_durable_control_plane(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            boundary, project_manager, _, materializer = self._build_boundary(root)
            admitted = boundary.admit(_validated_plan())
            plan_file = Path(admitted.workspace_path) / ".myagent" / "planning" / "project-plan.json"
            durable = project_manager.load_control_plane("project-1")
            self.assertIsNotNone(durable)

            # Simulate a truncated/invalid projection left by an interrupted filesystem write.
            plan_file.write_text('{"plan_id":', encoding="utf-8")
            with self.assertRaises(json.JSONDecodeError):
                json.loads(plan_file.read_text(encoding="utf-8"))

            reconciled = materializer.reconcile_workspace_files("project-1")

            self.assertEqual(reconciled.plan.plan_id, "plan-1")
            projected = json.loads(plan_file.read_text(encoding="utf-8"))
            expected = {key: value for key, value in durable.items() if key != "lifecycle_status"}
            self.assertEqual(projected, expected)
            self.assertEqual(project_manager.load_control_plane("project-1"), durable)


    def test_reconciliation_rejects_symlinked_plan_projection_without_touching_target(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            boundary, _, _, materializer = self._build_boundary(root)
            admitted = boundary.admit(_validated_plan())
            plan_file = Path(admitted.workspace_path) / ".myagent" / "planning" / "project-plan.json"
            target = root / "outside-plan.json"
            sentinel = '{"outside": "must remain unchanged"}'
            target.write_text(sentinel, encoding="utf-8")
            plan_file.unlink()
            try:
                plan_file.symlink_to(target)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink creation is unavailable in this environment: {exc}")

            with self.assertRaisesRegex(ValueError, "cannot be a symlink"):
                materializer.reconcile_workspace_files("project-1")

            self.assertTrue(plan_file.is_symlink())
            self.assertEqual(target.read_text(encoding="utf-8"), sentinel)


if __name__ == "__main__":
    unittest.main()
