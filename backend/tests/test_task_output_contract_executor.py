from __future__ import annotations

import pytest

from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.domain.task_output_contract import TaskOutputContract, TaskOutputMode
from agent.filesystem import FileSystemManager
from agent.project.task_output_contract_executor import TaskOutputContractExecutor
from agent.workspace import WorkspaceManager


class EmptyContentProvider:
    async def produce(self, *, task, routing, contract) -> str:
        return "unused"


def _executor(
    contract: TaskOutputContract,
    *,
    filesystem_manager: FileSystemManager | None = None,
    action_executor: ActionExecutor | None = None,
):
    return TaskOutputContractExecutor(
        contracts=(contract,),
        content_provider=EmptyContentProvider(),
        action_executor=action_executor or ActionExecutor(ActionRegistry()),
        filesystem_manager=filesystem_manager,
    )


def test_registered_artifact_format_requires_secure_workspace_readback() -> None:
    contract = TaskOutputContract(
        task_id="task-json",
        relative_path="reports/result.json",
        mode=TaskOutputMode.CREATE_FILE,
    )

    with pytest.raises(ValueError, match="require FileSystemManager"):
        _executor(contract)


def test_unknown_legacy_source_extension_does_not_require_artifact_readback() -> None:
    contract = TaskOutputContract(
        task_id="task-source",
        relative_path="src/module.py",
        mode=TaskOutputMode.CREATE_FILE,
    )

    executor = _executor(contract)
    assert isinstance(executor, TaskOutputContractExecutor)


def test_readback_manager_must_share_action_workspace_identity(tmp_path) -> None:
    contract = TaskOutputContract(
        task_id="task-markdown",
        relative_path="README.md",
        mode=TaskOutputMode.CREATE_FILE,
    )
    action_workspace = WorkspaceManager(project_workspaces_root=tmp_path / "action")
    filesystem_workspace = WorkspaceManager(project_workspaces_root=tmp_path / "readback")
    filesystem = FileSystemManager(filesystem_workspace)
    action_executor = ActionExecutor(ActionRegistry(), action_workspace)

    with pytest.raises(ValueError, match="must share the same WorkspaceManager"):
        _executor(
            contract,
            filesystem_manager=filesystem,
            action_executor=action_executor,
        )
