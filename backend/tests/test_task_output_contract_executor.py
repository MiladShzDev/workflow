from __future__ import annotations

import pytest

from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.domain.task_output_contract import TaskOutputContract, TaskOutputMode
from agent.project.task_output_contract_executor import TaskOutputContractExecutor


class EmptyContentProvider:
    async def produce(self, *, task, routing, contract) -> str:
        return "unused"


def _executor(contract: TaskOutputContract, *, filesystem_manager=None):
    return TaskOutputContractExecutor(
        contracts=(contract,),
        content_provider=EmptyContentProvider(),
        action_executor=ActionExecutor(ActionRegistry()),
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
