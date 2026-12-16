from pathlib import Path

from agent.workspace import WorkspaceManager


def test_workspace_manager_uses_os_user_default_and_persists_selection(tmp_path, monkeypatch):
    default_path = tmp_path / "MyAgentWorkSpaces"
    config_path = tmp_path / "config" / "workspace.json"

    monkeypatch.setattr(
        WorkspaceManager,
        "default_workspace_path",
        classmethod(lambda cls: default_path),
    )
    monkeypatch.setattr(
        WorkspaceManager,
        "default_config_path",
        classmethod(lambda cls: config_path),
    )

    manager = WorkspaceManager()
    assert manager.get_default_workspace() == default_path.resolve()
    assert default_path.is_dir()
    assert manager.get_workspace() == default_path.resolve()

    custom_default = tmp_path / "CustomWorkspaces"
    assert manager.set_default_workspace(custom_default) == custom_default.resolve()
    assert custom_default.is_dir()

    active = tmp_path / "ActiveProject"
    active.mkdir()
    assert manager.set_workspace(str(active)) == active.resolve()

    restored = WorkspaceManager()
    assert restored.get_default_workspace() == custom_default.resolve()
    assert restored.get_workspace() == active.resolve()
    assert Path(config_path).is_file()



def test_workspace_identity_is_persisted_per_canonical_workspace(tmp_path, monkeypatch):
    default_path = tmp_path / "DefaultWorkspace"
    config_path = tmp_path / "config" / "workspace.json"
    monkeypatch.setattr(
        WorkspaceManager,
        "default_workspace_path",
        classmethod(lambda cls: default_path),
    )
    monkeypatch.setattr(
        WorkspaceManager,
        "default_config_path",
        classmethod(lambda cls: config_path),
    )

    first = WorkspaceManager()
    first_id = first.get_workspace_identity()
    restored = WorkspaceManager()
    assert restored.get_workspace_identity() == first_id

    other_path = tmp_path / "OtherWorkspace"
    other_path.mkdir()
    restored.set_workspace(str(other_path))
    other_id = restored.get_workspace_identity()
    assert other_id != first_id

    restored.set_workspace(str(default_path))
    assert restored.get_workspace_identity() == first_id
