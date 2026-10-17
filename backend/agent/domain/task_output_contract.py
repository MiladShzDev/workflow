"""Canonical Task -> output target contract for generic Project execution.

Providers may produce content, but they do not select Workspace mutation authority.
This contract converts a validated provider output into canonical ActionRequest
objects while preserving the existing ActionProtocol -> ActionExecutor boundary.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol


MAX_OUTPUT_CONTRACTS = 256
MAX_PATH_LENGTH = 512
MAX_SECTION_LENGTH = 256
MAX_SYMBOL_LENGTH = 256
MAX_CONTENT_CHARS = 1_000_000


class TaskOutputMode(StrEnum):
    CREATE_FILE = "create_file"
    REPLACE_FILE = "replace_file"
    UPDATE_FILE = "update_file"
    UPDATE_SECTION = "update_section"
    UPDATE_SYMBOL = "update_symbol"


@dataclass(frozen=True, slots=True)
class TaskOutputContract:
    task_id: str
    relative_path: str
    mode: TaskOutputMode
    section: str | None = None
    symbol: str | None = None
    format_id: str | None = None
    expected_prior_sha256: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("task_id must not be empty")
        path = self._text(self.relative_path, "relative_path", MAX_PATH_LENGTH)
        normalized_path = path.replace("\\", "/")
        if normalized_path.startswith("/") or any(
            part == ".." for part in normalized_path.split("/")
        ):
            raise ValueError("relative_path must remain workspace-relative")
        if not isinstance(self.mode, TaskOutputMode):
            raise ValueError("mode must be TaskOutputMode")
        section = self._optional_text(self.section, "section", MAX_SECTION_LENGTH)
        symbol = self._optional_text(self.symbol, "symbol", MAX_SYMBOL_LENGTH)
        format_id = self._optional_text(self.format_id, "format_id", 64)
        expected_prior_sha256 = self.expected_prior_sha256
        if expected_prior_sha256 is not None and (
            not isinstance(expected_prior_sha256, str)
            or len(expected_prior_sha256) != 64
            or any(char not in "0123456789abcdef" for char in expected_prior_sha256)
        ):
            raise ValueError("expected_prior_sha256 must be a lowercase SHA-256 digest")
        if self.mode in (TaskOutputMode.REPLACE_FILE, TaskOutputMode.UPDATE_FILE) and expected_prior_sha256 is None:
            raise ValueError("replace/update output requires expected_prior_sha256")
        if self.mode is TaskOutputMode.CREATE_FILE and expected_prior_sha256 is not None:
            raise ValueError("create output must expect a missing target, not a prior fingerprint")
        if format_id is not None:
            format_id = format_id.lower()
            if not ("a" <= format_id[0] <= "z") or any(
                not ("a" <= char <= "z" or "0" <= char <= "9" or char in "_.-")
                for char in format_id
            ):
                raise ValueError("format_id has invalid syntax")
        if self.mode is TaskOutputMode.UPDATE_SECTION and not section:
            raise ValueError("UPDATE_SECTION requires section")
        if self.mode is TaskOutputMode.UPDATE_SYMBOL and not symbol:
            raise ValueError("UPDATE_SYMBOL requires symbol")
        if self.mode is not TaskOutputMode.UPDATE_SECTION and section is not None:
            raise ValueError("section is only valid for UPDATE_SECTION")
        if self.mode is not TaskOutputMode.UPDATE_SYMBOL and symbol is not None:
            raise ValueError("symbol is only valid for UPDATE_SYMBOL")
        object.__setattr__(self, "task_id", self.task_id.strip())
        object.__setattr__(self, "relative_path", path)
        object.__setattr__(self, "section", section)
        object.__setattr__(self, "symbol", symbol)
        object.__setattr__(self, "format_id", format_id)
        object.__setattr__(self, "expected_prior_sha256", expected_prior_sha256)

    @staticmethod
    def _text(value: Any, field_name: str, maximum: int) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must not be empty")
        value = value.strip()
        if len(value) > maximum:
            raise ValueError(f"{field_name} exceeds maximum length")
        return value

    @staticmethod
    def _optional_text(value: Any, field_name: str, maximum: int) -> str | None:
        if value is None:
            return None
        return TaskOutputContract._text(value, field_name, maximum)

    def bind_provider_output(self, content: Any) -> ActionRequest:
        """Bind provider-produced content to this target without mutating Workspace."""
        if not isinstance(content, str):
            raise ValueError("provider output content must be a string")
        if len(content) > MAX_CONTENT_CHARS:
            raise ValueError("provider output content exceeds maximum size")

        if self.mode is TaskOutputMode.CREATE_FILE:
            name = "create_file"
        elif self.mode in (TaskOutputMode.REPLACE_FILE, TaskOutputMode.UPDATE_FILE):
            name = "write_file"
        else:
            name = "write_file"

        parameters: dict[str, Any] = {
            "path": self.relative_path,
            "content": content,
        }
        if self.expected_prior_sha256 is not None:
            parameters["expected_prior_sha256"] = self.expected_prior_sha256
        if self.mode is TaskOutputMode.UPDATE_SECTION:
            parameters["section"] = self.section
        elif self.mode is TaskOutputMode.UPDATE_SYMBOL:
            parameters["symbol"] = self.symbol

        # Section/symbol are orchestration metadata, not currently executable
        # ActionProtocol parameters. Fail closed until the canonical mutation
        # protocol gains an explicit partial-update action.
        if self.mode in (TaskOutputMode.UPDATE_SECTION, TaskOutputMode.UPDATE_SYMBOL):
            raise ValueError(
                f"{self.mode.value} requires a canonical partial-file ActionProtocol operation"
            )

        action = ActionProtocol.normalize({"name": name, "parameters": parameters})
        if action is None:
            raise ValueError("output binding produced a non-canonical action")
        return action


@dataclass(frozen=True, slots=True)
class TaskOutputContractBinding:
    contracts: tuple[TaskOutputContract, ...]

    def __post_init__(self) -> None:
        contracts = tuple(self.contracts)
        if not contracts:
            raise ValueError("contracts must not be empty")
        if len(contracts) > MAX_OUTPUT_CONTRACTS:
            raise ValueError("contracts exceed maximum capacity")
        if any(not isinstance(item, TaskOutputContract) for item in contracts):
            raise ValueError("contracts must contain TaskOutputContract instances")
        task_ids = [item.task_id for item in contracts]
        if len(set(task_ids)) != len(task_ids):
            raise ValueError("each task may have only one output contract")
        canonical = tuple(sorted(contracts, key=lambda item: item.task_id))
        object.__setattr__(self, "contracts", canonical)

    def resolve(self, task_id: str) -> TaskOutputContract:
        for contract in self.contracts:
            if contract.task_id == task_id:
                return contract
        raise ValueError(f"no output contract is bound to task: {task_id}")
