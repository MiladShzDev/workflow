from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from agent.domain.models import Task


MAX_VERIFICATION_EVIDENCE = 32
MAX_EVIDENCE_SOURCE_LENGTH = 128
MAX_EVIDENCE_DETAIL_LENGTH = 2048


def _text(value: str, field_name: str, max_length: int | None = None) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if max_length is not None and len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class VerificationStatus(str, Enum):
    VERIFIED = "verified"
    FAILED = "failed"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class VerificationEvidence:
    criterion: str
    satisfied: bool
    source: str
    detail: str = ""

    def __post_init__(self) -> None:
        _text(self.criterion, "evidence.criterion")
        if not isinstance(self.satisfied, bool):
            raise ValueError("evidence.satisfied must be a bool")
        _text(self.source, "evidence.source", MAX_EVIDENCE_SOURCE_LENGTH)
        if not isinstance(self.detail, str):
            raise ValueError("evidence.detail must be a string")
        if len(self.detail) > MAX_EVIDENCE_DETAIL_LENGTH:
            raise ValueError("evidence.detail exceeds maximum length")


@dataclass(frozen=True, slots=True)
class VerificationInput:
    mission_id: str
    project_id: str
    task_id: str
    acceptance_criteria: tuple[str, ...]
    evidence: tuple[VerificationEvidence, ...]

    def __post_init__(self) -> None:
        mission_id = _text(self.mission_id, "verification.mission_id")
        project_id = _text(self.project_id, "verification.project_id")
        task_id = _text(self.task_id, "verification.task_id")
        criteria = tuple(_text(value, "verification.acceptance_criteria") for value in self.acceptance_criteria)
        if not criteria:
            raise ValueError("verification.acceptance_criteria must not be empty")
        if len(set(criteria)) != len(criteria):
            raise ValueError("verification.acceptance_criteria must not contain duplicates")
        evidence = tuple(self.evidence)
        if len(evidence) > MAX_VERIFICATION_EVIDENCE:
            raise ValueError("verification.evidence exceeds maximum count")
        if any(not isinstance(item, VerificationEvidence) for item in evidence):
            raise ValueError("verification.evidence must contain VerificationEvidence")
        object.__setattr__(self, "mission_id", mission_id)
        object.__setattr__(self, "project_id", project_id)
        object.__setattr__(self, "task_id", task_id)
        object.__setattr__(self, "acceptance_criteria", criteria)
        object.__setattr__(self, "evidence", evidence)

    @classmethod
    def from_task(cls, task: Task, evidence: tuple[VerificationEvidence, ...]) -> "VerificationInput":
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        return cls(
            mission_id=task.mission_id,
            project_id=task.project_id,
            task_id=task.id,
            acceptance_criteria=task.acceptance_criteria,
            evidence=evidence,
        )


@dataclass(frozen=True, slots=True)
class VerificationResult:
    status: VerificationStatus
    mission_id: str
    project_id: str
    task_id: str
    acceptance_criteria: tuple[str, ...]
    evidence: tuple[VerificationEvidence, ...]
    terminal_reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.status, VerificationStatus):
            raise ValueError("verification.status must be a VerificationStatus")
        _text(self.mission_id, "verification.mission_id")
        _text(self.project_id, "verification.project_id")
        _text(self.task_id, "verification.task_id")
        criteria = tuple(_text(value, "verification.acceptance_criteria") for value in self.acceptance_criteria)
        if not criteria:
            raise ValueError("verification.acceptance_criteria must not be empty")
        evidence = tuple(self.evidence)
        if len(evidence) > MAX_VERIFICATION_EVIDENCE:
            raise ValueError("verification.evidence exceeds maximum count")
        if any(not isinstance(item, VerificationEvidence) for item in evidence):
            raise ValueError("verification.evidence must contain VerificationEvidence")
        object.__setattr__(self, "acceptance_criteria", criteria)
        object.__setattr__(self, "evidence", evidence)
        object.__setattr__(self, "terminal_reason", _text(self.terminal_reason, "verification.terminal_reason"))


class VerificationEngine:
    """Pure, deterministic, fail-closed task verification boundary."""

    def verify(self, task: Task, verification: VerificationInput) -> VerificationResult:
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(verification, VerificationInput):
            raise ValueError("verification must be VerificationInput")

        if (
            verification.mission_id != task.mission_id
            or verification.project_id != task.project_id
            or verification.task_id != task.id
        ):
            return self._blocked(task, verification.evidence, "identity_mismatch")

        if verification.acceptance_criteria != task.acceptance_criteria:
            return self._blocked(task, verification.evidence, "acceptance_criteria_mismatch")

        evidence_by_criterion: dict[str, VerificationEvidence] = {}
        for item in verification.evidence:
            if item.criterion in evidence_by_criterion:
                return self._blocked(task, verification.evidence, "duplicate_criterion_evidence")
            if item.criterion not in task.acceptance_criteria:
                return self._blocked(task, verification.evidence, "unknown_criterion")
            evidence_by_criterion[item.criterion] = item

        if any(criterion not in evidence_by_criterion for criterion in task.acceptance_criteria):
            return self._blocked(task, verification.evidence, "incomplete_evidence")

        ordered_evidence = tuple(evidence_by_criterion[criterion] for criterion in task.acceptance_criteria)
        status = VerificationStatus.VERIFIED if all(item.satisfied for item in ordered_evidence) else VerificationStatus.FAILED
        reason = (
            "all_acceptance_criteria_satisfied"
            if status is VerificationStatus.VERIFIED
            else "acceptance_criterion_failed"
        )
        return VerificationResult(
            status=status,
            mission_id=task.mission_id,
            project_id=task.project_id,
            task_id=task.id,
            acceptance_criteria=task.acceptance_criteria,
            evidence=ordered_evidence,
            terminal_reason=reason,
        )

    @staticmethod
    def _blocked(task: Task, evidence: tuple[VerificationEvidence, ...], reason: str) -> VerificationResult:
        return VerificationResult(
            status=VerificationStatus.BLOCKED,
            mission_id=task.mission_id,
            project_id=task.project_id,
            task_id=task.id,
            acceptance_criteria=task.acceptance_criteria,
            evidence=tuple(evidence),
            terminal_reason=reason,
        )
