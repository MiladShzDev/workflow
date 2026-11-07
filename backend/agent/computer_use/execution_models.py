"""Typed request/result contracts for the trusted single-Action runtime."""
from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True)
class ComputerUseExecutionRequest:
    proposal_id: str
    expected_digest: str
    request_id: str
    conversation_id: str
    provider_id: str
    model_id: str


class ComputerUseExecutionStatus(str, Enum):
    DISABLED = "disabled"
    BUSY = "busy"
    NOT_FOUND = "not_found"
    CANCELLED = "cancelled"
    CONFLICT = "conflict"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UNVERIFIED = "unverified"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ComputerUseExecutionResult:
    proposal_id: str
    status: ComputerUseExecutionStatus
    result_code: str
    execution_id: str | None = None
    result_data: dict | None = None
