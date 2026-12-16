from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.verification import VerificationResult, VerificationStatus


MAX_DIAGNOSIS_REASON_LENGTH = 256
MAX_REQUEST_ID_LENGTH = 128


def _text(value: str, field_name: str, max_length: int | None = None) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if max_length is not None and len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class DiagnosisExecutionStatus(StrEnum):
    COMPLETED = "completed"
    BLOCKED = "blocked"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DiagnosisCategory(StrEnum):
    NONE = "none"
    EXECUTION_FAILED = "execution_failed"
    EXECUTION_BLOCKED = "execution_blocked"
    CANCELLED = "cancelled"
    VERIFICATION_FAILED = "verification_failed"
    VERIFICATION_BLOCKED = "verification_blocked"
    DIAGNOSIS_BLOCKED = "diagnosis_blocked"


@dataclass(frozen=True, slots=True)
class DiagnosisInput:
    request_id: str
    mission_id: str
    project_id: str
    task_id: str
    execution_status: DiagnosisExecutionStatus
    execution_reason: str
    verification: VerificationResult | None = None

    def __post_init__(self) -> None:
        request_id = _text(self.request_id, "diagnosis.request_id", MAX_REQUEST_ID_LENGTH)
        mission_id = _text(self.mission_id, "diagnosis.mission_id")
        project_id = _text(self.project_id, "diagnosis.project_id")
        task_id = _text(self.task_id, "diagnosis.task_id")
        if not isinstance(self.execution_status, DiagnosisExecutionStatus):
            raise ValueError("diagnosis.execution_status must be a DiagnosisExecutionStatus")
        execution_reason = _text(
            self.execution_reason,
            "diagnosis.execution_reason",
            MAX_DIAGNOSIS_REASON_LENGTH,
        )
        if self.verification is not None and not isinstance(
            self.verification, VerificationResult
        ):
            raise ValueError("diagnosis.verification must be a VerificationResult")
        object.__setattr__(self, "request_id", request_id)
        object.__setattr__(self, "mission_id", mission_id)
        object.__setattr__(self, "project_id", project_id)
        object.__setattr__(self, "task_id", task_id)
        object.__setattr__(self, "execution_reason", execution_reason)


@dataclass(frozen=True, slots=True)
class DiagnosisResult:
    category: DiagnosisCategory
    request_id: str
    mission_id: str
    project_id: str
    task_id: str
    reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.category, DiagnosisCategory):
            raise ValueError("diagnosis.category must be a DiagnosisCategory")
        _text(self.request_id, "diagnosis.request_id", MAX_REQUEST_ID_LENGTH)
        _text(self.mission_id, "diagnosis.mission_id")
        _text(self.project_id, "diagnosis.project_id")
        _text(self.task_id, "diagnosis.task_id")
        _text(self.reason, "diagnosis.reason", MAX_DIAGNOSIS_REASON_LENGTH)


class DiagnosisEngine:
    """Pure deterministic failure classification; no recovery or provider selection."""

    def diagnose(self, diagnosis: DiagnosisInput) -> DiagnosisResult:
        if not isinstance(diagnosis, DiagnosisInput):
            raise ValueError("diagnosis must be a DiagnosisInput")

        verification = diagnosis.verification
        if verification is not None and (
            verification.mission_id != diagnosis.mission_id
            or verification.project_id != diagnosis.project_id
            or verification.task_id != diagnosis.task_id
        ):
            return self._blocked(diagnosis, "verification_identity_mismatch")

        if diagnosis.execution_status is DiagnosisExecutionStatus.FAILED:
            return self._result(
                diagnosis,
                DiagnosisCategory.EXECUTION_FAILED,
                diagnosis.execution_reason,
            )

        if diagnosis.execution_status is DiagnosisExecutionStatus.BLOCKED:
            return self._result(
                diagnosis,
                DiagnosisCategory.EXECUTION_BLOCKED,
                diagnosis.execution_reason,
            )

        if diagnosis.execution_status is DiagnosisExecutionStatus.CANCELLED:
            return self._result(
                diagnosis,
                DiagnosisCategory.CANCELLED,
                diagnosis.execution_reason,
            )

        if verification is None:
            return self._blocked(diagnosis, "verification_result_required")

        if verification.status is VerificationStatus.VERIFIED:
            return self._result(
                diagnosis,
                DiagnosisCategory.NONE,
                "verification_succeeded",
            )

        if verification.status is VerificationStatus.FAILED:
            return self._result(
                diagnosis,
                DiagnosisCategory.VERIFICATION_FAILED,
                verification.terminal_reason,
            )

        return self._result(
            diagnosis,
            DiagnosisCategory.VERIFICATION_BLOCKED,
            verification.terminal_reason,
        )

    @staticmethod
    def _blocked(diagnosis: DiagnosisInput, reason: str) -> DiagnosisResult:
        return DiagnosisResult(
            category=DiagnosisCategory.DIAGNOSIS_BLOCKED,
            request_id=diagnosis.request_id,
            mission_id=diagnosis.mission_id,
            project_id=diagnosis.project_id,
            task_id=diagnosis.task_id,
            reason=reason,
        )

    @staticmethod
    def _result(
        diagnosis: DiagnosisInput,
        category: DiagnosisCategory,
        reason: str,
    ) -> DiagnosisResult:
        return DiagnosisResult(
            category=category,
            request_id=diagnosis.request_id,
            mission_id=diagnosis.mission_id,
            project_id=diagnosis.project_id,
            task_id=diagnosis.task_id,
            reason=reason,
        )
