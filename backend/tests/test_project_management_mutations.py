from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from agent.project.project_manager import ProjectManager


def test_update_project_changes_only_editable_metadata():
    with TemporaryDirectory() as temp:
        manager = ProjectManager(base_path=temp)
        manager.create_project("project-1", "Original")
        manager.update_project("project-1", {"name": "Renamed", "objective": "Updated objective"})

        record = manager.get_project("project-1")
        assert record["project"]["name"] == "Renamed"
        assert record["project"]["objective"] == "Updated objective"


def test_update_project_rejects_identity_and_unknown_fields():
    with TemporaryDirectory() as temp:
        manager = ProjectManager(base_path=temp)
        manager.create_project("project-1", "Original")

        with pytest.raises(ValueError):
            manager.update_project("project-1", {"workspace_id": "changed"})
        with pytest.raises(ValueError):
            manager.update_project("project-1", {"name": " "})


def test_delete_project_record_does_not_delete_workspace_files():
    with TemporaryDirectory() as temp:
        manager = ProjectManager(base_path=Path(temp) / "records")
        manager.create_project("project-1", "Original")
        workspace = Path(temp) / "MyAgentWorkspace" / "project-1"
        workspace.mkdir(parents=True)
        (workspace / "user-file.txt").write_text("keep", encoding="utf-8")

        assert manager.delete_project("project-1") is True
        assert not manager.exists("project-1")
        assert (workspace / "user-file.txt").read_text(encoding="utf-8") == "keep"
