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
