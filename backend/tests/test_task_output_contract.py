from __future__ import annotations

import pytest

from agent.domain.task_output_contract import (
    TaskOutputContract,
    TaskOutputContractBinding,
    TaskOutputMode,
)


def test_whole_file_output_binds_to_canonical_create_action() -> None:
    contract = TaskOutputContract(
        task_id="task-a",
        relative_path="src/widget.py",
        mode=TaskOutputMode.CREATE_FILE,
    )

    action = contract.bind_provider_output("class Widget: pass\n")

    assert action.name == "create_file"
    assert action.parameters == {
        "path": "src/widget.py",
        "content": "class Widget: pass\n",
    }


def test_replace_file_output_binds_expected_prior_state_to_canonical_write_action() -> None:
    import hashlib

    expected_prior_sha256 = hashlib.sha256(b"previous project\n").hexdigest()
    contract = TaskOutputContract(
        task_id="task-a",
        relative_path="README.md",
        mode=TaskOutputMode.REPLACE_FILE,
        expected_prior_sha256=expected_prior_sha256,
    )

    action = contract.bind_provider_output("project\n")

    assert action.name == "write_file"
    assert action.parameters["path"] == "README.md"
    assert action.parameters["content"] == "project\n"
    assert action.parameters["expected_prior_sha256"] == expected_prior_sha256


def test_replace_file_output_without_expected_prior_state_fails_closed() -> None:
    contract = TaskOutputContract(
        task_id="task-a",
        relative_path="README.md",
        mode=TaskOutputMode.REPLACE_FILE,
    )

    with pytest.raises(ValueError, match="requires expected_prior_sha256"):
        contract.bind_provider_output("project\n")


@pytest.mark.parametrize(
    ("mode", "field"),
    [
        (TaskOutputMode.UPDATE_SECTION, "section"),
        (TaskOutputMode.UPDATE_SYMBOL, "symbol"),
    ],
)
def test_partial_output_modes_fail_closed_until_canonical_protocol_supports_them(
    mode: TaskOutputMode,
    field: str,
) -> None:
    contract = TaskOutputContract(
        task_id="task-a",
        relative_path="src/widget.py",
        mode=mode,
        **{field: "Widget"},
    )

    with pytest.raises(ValueError, match="canonical partial-file ActionProtocol"):
        contract.bind_provider_output("content")


def test_output_contract_binding_is_canonically_ordered_and_resolvable() -> None:
    binding = TaskOutputContractBinding(
        contracts=(
            TaskOutputContract(
                task_id="task-b",
                relative_path="b.txt",
                mode=TaskOutputMode.CREATE_FILE,
            ),
            TaskOutputContract(
                task_id="task-a",
                relative_path="a.txt",
                mode=TaskOutputMode.CREATE_FILE,
            ),
        )
    )

    assert [item.task_id for item in binding.contracts] == ["task-a", "task-b"]
    assert binding.resolve("task-b").relative_path == "b.txt"


def test_output_contract_rejects_parent_traversal() -> None:
    with pytest.raises(ValueError, match="workspace-relative"):
        TaskOutputContract(
            task_id="task-a",
            relative_path="../outside.txt",
            mode=TaskOutputMode.CREATE_FILE,
        )


def test_explicit_format_id_is_normalized_and_preserved() -> None:
    contract = TaskOutputContract(
        task_id="task-json",
        relative_path="reports/result.json",
        mode=TaskOutputMode.CREATE_FILE,
        format_id="JSON",
    )

    assert contract.format_id == "json"


def test_explicit_format_id_rejects_invalid_syntax() -> None:
    with pytest.raises(ValueError, match="format_id has invalid syntax"):
        TaskOutputContract(
            task_id="task-json",
            relative_path="reports/result.json",
            mode=TaskOutputMode.CREATE_FILE,
            format_id="../json",
        )
