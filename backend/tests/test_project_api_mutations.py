import asyncio
from pathlib import Path

from agent.project.project_manager import ProjectManager
from api import project as project_api


def test_project_api_updates_metadata_and_deletes_record_only(tmp_path, monkeypatch):
    manager = ProjectManager(base_path=str(tmp_path / "records"))
    manager.create_project("api-project", "Original")
    workspace = tmp_path / "MyAgentWorkspace" / "api-project"
    workspace.mkdir(parents=True)
    preserved = workspace / "keep.txt"
    preserved.write_text("keep", encoding="utf-8")
    monkeypatch.setattr(project_api, "project_manager", manager)

    updated = asyncio.run(project_api.update_project(
        "api-project",
        {"name": "Updated", "objective": "A new objective"},
    ))
    assert updated["success"] is True
    assert updated["editable_fields"]["name"] == "Updated"

    deleted = asyncio.run(project_api.delete_project("api-project"))
    assert deleted["success"] is True
    assert deleted["workspace_files_deleted"] is False
    assert not manager.exists("api-project")
    assert preserved.read_text(encoding="utf-8") == "keep"


def test_project_api_rejects_non_editable_fields(tmp_path, monkeypatch):
    manager = ProjectManager(base_path=str(tmp_path))
    manager.create_project("api-project", "Original")
    monkeypatch.setattr(project_api, "project_manager", manager)

    response = asyncio.run(project_api.update_project(
        "api-project",
        {"workspace_id": "unexpected"},
    ))
    assert response["success"] is False
    assert response["status"] == "invalid_request"
