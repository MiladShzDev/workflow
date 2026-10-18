import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.workspace import ProjectWorkspaceLifecycle, WorkspaceManager


class ProjectWorkspaceContractTests(unittest.TestCase):
    def test_creation_is_deterministic_and_idempotent(self):
        with TemporaryDirectory() as temp:
            manager = WorkspaceManager(project_workspaces_root=Path(temp) / "workspaces")
            first = manager.create_project_workspace("project-1", "workspace-1")
            second = manager.create_project_workspace("project-1", "workspace-1")

            self.assertEqual(first, second)
            self.assertEqual(first.lifecycle, ProjectWorkspaceLifecycle.READY)
            self.assertEqual(first.root_path, Path(temp) / "workspaces" / "project-1")
            metadata = first.metadata_path.read_text(encoding="utf-8")
            self.assertIn('"id": "project-1"', metadata)
            self.assertIn('"workspace_id": "workspace-1"', metadata)

    def test_workspace_collision_is_rejected(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "workspaces"
            manager = WorkspaceManager(project_workspaces_root=root)
            manager.create_project_workspace("project-1", "workspace-1")

            with self.assertRaises(FileExistsError):
                manager.create_project_workspace("project-1", "workspace-2")

    def test_identity_traversal_is_rejected(self):
        with TemporaryDirectory() as temp:
            manager = WorkspaceManager(project_workspaces_root=Path(temp) / "workspaces")
            for value in ("..", ".", "../escape", "nested/project", r"nested\project"):
                with self.assertRaises(ValueError):
                    manager.create_project_workspace(value, "workspace-1")

    def test_project_workspace_does_not_mutate_legacy_current_workspace(self):
        with TemporaryDirectory() as temp:
            legacy = Path(temp) / "legacy"
            legacy.mkdir()
            manager = WorkspaceManager(project_workspaces_root=Path(temp) / "workspaces")
            manager.set_workspace(str(legacy))

            project_workspace = manager.create_project_workspace("project-1", "workspace-1")

            self.assertEqual(manager.get_workspace(), legacy.resolve())
            self.assertNotEqual(manager.get_workspace(), project_workspace.root_path)

    def test_plan_materialization_creates_selected_implementation_roots(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "workspaces"
            manager = WorkspaceManager(project_workspaces_root=root)
            workspace = manager.create_project_workspace("project-1", "workspace-1")
            payload = {
                "plan_id": "plan-1",
                "mission_objective": "Build a full-stack application",
                "architecture_intent": ["Separate client and API"],
                "architecture_plan": {
                    "technology_selections": [
                        {"category": "mobile", "name": "Flutter", "version": None},
                        {"category": "backend", "name": "FastAPI", "version": None},
                    ],
                },
                "phases": [{"id": "phase-1", "order": 1, "batch_ids": ["batch-1"]}],
                "batches": [{"id": "batch-1", "phase_id": "phase-1", "order": 1, "task_ids": ["task-1"]}],
                "task_graph": {
                    "tasks": [{
                        "id": "task-1",
                        "title": "Create application",
                        "description": "Create client and API",
                        "depends_on": [],
                        "acceptance_criteria": ["Application exists"],
                    }],
                },
                "routing_requirements": [],
                "verification_intent": ["Run tests"],
            }

            manager.persist_project_plan_files("project-1", "workspace-1", payload)

            self.assertTrue((workspace.root_path / "flutter_app").is_dir())
            self.assertTrue((workspace.root_path / "fastapi_backend").is_dir())
            self.assertTrue((workspace.planning_path / "project-plan.json").is_file())
            self.assertTrue((workspace.planning_path / "batches.md").is_file())

    def test_conflicting_review_file_prevents_partial_root_creation(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "workspaces"
            manager = WorkspaceManager(project_workspaces_root=root)
            workspace = manager.create_project_workspace("project-1", "workspace-1")
            (workspace.planning_path / "tasks.md").write_text("external edit", encoding="utf-8")
            payload = {
                "mission_objective": "Build an application",
                "architecture_intent": [],
                "architecture_plan": {
                    "technology_selections": [{"category": "mobile", "name": "Flutter", "version": None}],
                },
                "phases": [],
                "batches": [],
                "task_graph": {"tasks": []},
                "routing_requirements": [],
                "verification_intent": [],
            }

            with self.assertRaises(FileExistsError):
                manager.persist_project_plan_files("project-1", "workspace-1", payload)

            self.assertFalse((workspace.root_path / "flutter_app").exists())

    def test_existing_workspace_with_invalid_metadata_is_rejected(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "workspaces"
            manager = WorkspaceManager(project_workspaces_root=root)
            existing = root / "project-1"
            (existing / ".myagent").mkdir(parents=True)

            with self.assertRaises(ValueError):
                manager.get_project_workspace("project-1", "workspace-1")

    def test_symlink_project_workspace_is_rejected(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "workspaces"
            root.mkdir()
            target = Path(temp) / "target"
            target.mkdir()
            (root / "project-1").symlink_to(target, target_is_directory=True)
            manager = WorkspaceManager(project_workspaces_root=root)

            with self.assertRaises(ValueError):
                manager.create_project_workspace("project-1", "workspace-1")


if __name__ == "__main__":
    unittest.main()
