from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import math
from typing import Any

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.domain.operation_precondition import DirectoryPrecondition, FilePrecondition, MovePrecondition

MAX_ID_LENGTH = 128
MAX_ACTION_NAME_LENGTH = 64
MAX_PARAMETERS_JSON_LENGTH = 64 * 1024
MAX_OPERATION_ATTEMPT = 32


def _text(value: str, field: str, maximum: int = MAX_ID_LENGTH) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field} must not be empty")
    if len(value) > maximum:
        raise ValueError(f"{field} exceeds maximum length")
    return value


def _canonical_parameters(request: ActionRequest) -> str:
    if not isinstance(request, ActionRequest):
        raise ValueError("request must be ActionRequest")
    normalized = ActionProtocol.normalize(request)
    if normalized is None or normalized.name != request.name:
        raise ValueError("operation action must be canonical")
    try:
        encoded = json.dumps(
            normalized.parameters,
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("operation parameters are not canonically serializable") from exc
    if len(encoded.encode("utf-8")) > MAX_PARAMETERS_JSON_LENGTH:
        raise ValueError("operation parameters exceed maximum size")
    return encoded


@dataclass(frozen=True, slots=True)
class OperationIntent:
    project_id: str
    workspace_id: str
    task_id: str
    plan_id: str
    plan_revision_id: str
    execution_lineage_id: str
    operation_id: str
    action_name: str
    parameters_json: str
    parameters_fingerprint: str
    attempt: int
    filesystem_precondition: FilePrecondition | DirectoryPrecondition | MovePrecondition | None = None
    state: str = "intended"

    def __post_init__(self) -> None:
        for name, value in (
            ("project_id", self.project_id),
            ("workspace_id", self.workspace_id),
            ("task_id", self.task_id),
            ("plan_id", self.plan_id),
            ("plan_revision_id", self.plan_revision_id),
            ("execution_lineage_id", self.execution_lineage_id),
            ("operation_id", self.operation_id),
        ):
            _text(value, f"operation_intent.{name}")
        _text(self.action_name, "operation_intent.action_name", MAX_ACTION_NAME_LENGTH)
        if self.filesystem_precondition is not None and not isinstance(
            self.filesystem_precondition, (FilePrecondition, DirectoryPrecondition, MovePrecondition)
        ):
            raise ValueError("operation_intent.filesystem_precondition is invalid")
        if self.state != "intended":
            raise ValueError("operation intent state must be intended in Phase 23.7.1")
        if not isinstance(self.parameters_json, str) or not self.parameters_json:
            raise ValueError("operation_intent.parameters_json must be non-empty")
        if len(self.parameters_json.encode("utf-8")) > MAX_PARAMETERS_JSON_LENGTH:
            raise ValueError("operation_intent.parameters_json exceeds maximum size")
        if not isinstance(self.parameters_fingerprint, str) or len(self.parameters_fingerprint) != 64:
            raise ValueError("operation_intent.parameters_fingerprint must be a SHA-256 hex digest")
        try:
            int(self.parameters_fingerprint, 16)
        except ValueError as exc:
            raise ValueError("operation_intent.parameters_fingerprint is invalid") from exc
        if not isinstance(self.attempt, int) or isinstance(self.attempt, bool):
            raise ValueError("operation_intent.attempt must be an integer")
        if not 0 <= self.attempt <= MAX_OPERATION_ATTEMPT:
            raise ValueError("operation_intent.attempt is outside the bounded range")
        if sha256(self.parameters_json.encode("utf-8")).hexdigest() != self.parameters_fingerprint:
            raise ValueError("operation_intent.parameters_fingerprint does not match parameters")
        try:
            decoded = json.loads(self.parameters_json)
        except json.JSONDecodeError as exc:
            raise ValueError("operation_intent.parameters_json is invalid JSON") from exc
        if not isinstance(decoded, dict):
            raise ValueError("operation_intent.parameters_json must encode an object")
        if any(isinstance(v, float) and (math.isnan(v) or math.isinf(v)) for v in _walk(decoded)):
            raise ValueError("operation_intent.parameters_json contains non-finite values")

    @classmethod
    def from_request(
        cls,
        *,
        project_id: str,
        workspace_id: str,
        task_id: str,
        plan_id: str,
        plan_revision_id: str,
        execution_lineage_id: str,
        operation_id: str,
        request: ActionRequest,
        attempt: int,
    ) -> "OperationIntent":
        normalized = ActionProtocol.normalize(request)
        if normalized is None or normalized.name != request.name:
            raise ValueError("operation request must use a canonical action name")
        parameters_json = _canonical_parameters(normalized)
        return cls(
            project_id=project_id,
            workspace_id=workspace_id,
            task_id=task_id,
            plan_id=plan_id,
            plan_revision_id=plan_revision_id,
            execution_lineage_id=execution_lineage_id,
            operation_id=operation_id,
            action_name=normalized.name,
            parameters_json=parameters_json,
            parameters_fingerprint=sha256(parameters_json.encode("utf-8")).hexdigest(),
            attempt=attempt,
        )

    def binding_key(self) -> tuple[str, str, str, str, str, str, str]:
        return (
            self.project_id,
            self.workspace_id,
            self.task_id,
            self.plan_id,
            self.plan_revision_id,
            self.execution_lineage_id,
            self.operation_id,
        )


def _walk(value: Any):
    if isinstance(value, dict):
        for item in value.values():
            yield from _walk(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _walk(item)
    else:
        yield value
