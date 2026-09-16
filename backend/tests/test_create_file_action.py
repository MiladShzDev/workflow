from pathlib import Path

from agent.actions.models import ActionRequest
from agent.actions.create_file import CreateFileAction
from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


def test_create_file_requires_explicit_content(tmp_path: Path):
    workspace_manager = WorkspaceManager()
    workspace_manager.set_workspace(str(tmp_path))
    filesystem = FileSystemManager(workspace_manager)
    action = CreateFileAction(filesystem)

    result = action.execute(
        ActionRequest(
            name="create_file",
            parameters={"path": "missing-content.txt"},
        )
    )

    assert not result.success
    assert result.message == "File content is required"
    assert not (tmp_path / "missing-content.txt").exists()


def test_create_file_preserves_requested_content(tmp_path: Path):
    workspace_manager = WorkspaceManager()
    workspace_manager.set_workspace(str(tmp_path))
    filesystem = FileSystemManager(workspace_manager)
    action = CreateFileAction(filesystem)
    requested = "MYAGENT E2E PASS"

    result = action.execute(
        ActionRequest(
            name="create_file",
            parameters={
                "path": "myagent_e2e_test.txt",
                "content": requested,
            },
        )
    )

    assert result.success
    assert (tmp_path / "myagent_e2e_test.txt").read_text(encoding="utf-8") == requested


def test_create_file_allows_explicit_empty_content(tmp_path: Path):
    workspace_manager = WorkspaceManager()
    workspace_manager.set_workspace(str(tmp_path))
    filesystem = FileSystemManager(workspace_manager)
    action = CreateFileAction(filesystem)

    result = action.execute(
        ActionRequest(
            name="create_file",
            parameters={
                "path": "empty.txt",
                "content": "",
            },
        )
    )

    assert result.success
    assert (tmp_path / "empty.txt").read_text(encoding="utf-8") == ""
