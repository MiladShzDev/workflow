from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.project_revision_transaction_stage import ProjectRevisionTransactionStage


MAX_PROJECT_ID_LENGTH = 128
MAX_WORKSPACE_ID_LENGTH = 128
MAX_OPERATION_ID_LENGTH = 128
MAX_RESUME_TOKEN_LENGTH = 256
MAX_TOTAL_STEPS = 1024


def _text(value: str, field_name: str, max_length: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class ProjectLifecycleStage(StrEnum):
    PLANNED = "planned"
    BOOTSTRAPPING = "bootstrapping"
    READY = "ready"
    BUILDING = "building"
    TESTING = "testing"
    LINTING = "linting"
    FORMATTING = "formatting"
    VERIFYING = "verifying"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    ARCHIVED = "archived"


class ProjectLifecycleOperation(StrEnum):
    BUILD = "build"
    TEST = "test"
    LINT = "lint"
    FORMAT = "format"
    VERIFY = "verify"


_OPERATION_STAGE = {
    ProjectLifecycleOperation.BUILD: ProjectLifecycleStage.BUILDING,
    ProjectLifecycleOperation.TEST: ProjectLifecycleStage.TESTING,
    ProjectLifecycleOperation.LINT: ProjectLifecycleStage.LINTING,
    ProjectLifecycleOperation.FORMAT: ProjectLifecycleStage.FORMATTING,
    ProjectLifecycleOperation.VERIFY: ProjectLifecycleStage.VERIFYING,
}

_ACTIVE_OPERATION_STAGES = frozenset(_OPERATION_STAGE.values())

_ALLOWED_TRANSITIONS = {
    ProjectLifecycleStage.PLANNED: frozenset({ProjectLifecycleStage.BOOTSTRAPPING}),
    ProjectLifecycleStage.BOOTSTRAPPING: frozenset({ProjectLifecycleStage.READY, ProjectLifecycleStage.FAILED}),
    ProjectLifecycleStage.READY: frozenset(
        {
            ProjectLifecycleStage.BUILDING,
            ProjectLifecycleStage.TESTING,
            ProjectLifecycleStage.LINTING,
            ProjectLifecycleStage.FORMATTING,
            ProjectLifecycleStage.VERIFYING,
            ProjectLifecycleStage.PAUSED,
            ProjectLifecycleStage.ARCHIVED,
        }
    ),
    ProjectLifecycleStage.BUILDING: frozenset(
        {ProjectLifecycleStage.READY, ProjectLifecycleStage.PAUSED, ProjectLifecycleStage.FAILED}
    ),
    ProjectLifecycleStage.TESTING: frozenset(
        {ProjectLifecycleStage.READY, ProjectLifecycleStage.PAUSED, ProjectLifecycleStage.FAILED}
    ),
    ProjectLifecycleStage.LINTING: frozenset(
        {ProjectLifecycleStage.READY, ProjectLifecycleStage.PAUSED, ProjectLifecycleStage.FAILED}
    ),
    ProjectLifecycleStage.FORMATTING: frozenset(
        {ProjectLifecycleStage.READY, ProjectLifecycleStage.PAUSED, ProjectLifecycleStage.FAILED}
    ),
    ProjectLifecycleStage.VERIFYING: frozenset(
        {ProjectLifecycleStage.READY, ProjectLifecycleStage.COMPLETED, ProjectLifecycleStage.PAUSED, ProjectLifecycleStage.FAILED}
    ),
    ProjectLifecycleStage.PAUSED: frozenset(
        {
            ProjectLifecycleStage.READY,
            ProjectLifecycleStage.BUILDING,
            ProjectLifecycleStage.TESTING,
            ProjectLifecycleStage.LINTING,
            ProjectLifecycleStage.FORMATTING,
            ProjectLifecycleStage.VERIFYING,
            ProjectLifecycleStage.FAILED,
        }
    ),
    ProjectLifecycleStage.COMPLETED: frozenset(),
    ProjectLifecycleStage.FAILED: frozenset(),
    ProjectLifecycleStage.ARCHIVED: frozenset(),
}


@dataclass(frozen=True, slots=True)
class ProjectLifecycleIdentity:
    project_id: str
    workspace_id: str

    def __post_init__(self) -> None:
        _text(self.project_id, "lifecycle.project_id", MAX_PROJECT_ID_LENGTH)
        _text(self.workspace_id, "lifecycle.workspace_id", MAX_WORKSPACE_ID_LENGTH)


@dataclass(frozen=True, slots=True)
class ProjectLifecycleState:
    identity: ProjectLifecycleIdentity
    stage: ProjectLifecycleStage
    operation: ProjectLifecycleOperation | None = None
    operation_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.identity, ProjectLifecycleIdentity):
            raise ValueError("lifecycle.identity must be ProjectLifecycleIdentity")
        if not isinstance(self.stage, ProjectLifecycleStage):
            raise ValueError("lifecycle.stage must be ProjectLifecycleStage")
        if self.operation is not None and not isinstance(self.operation, ProjectLifecycleOperation):
            raise ValueError("lifecycle.operation must be ProjectLifecycleOperation or None")
        if self.operation_id is not None:
            _text(self.operation_id, "lifecycle.operation_id", MAX_OPERATION_ID_LENGTH)
        if self.stage in _ACTIVE_OPERATION_STAGES:
            if self.operation is None or self.operation_id is None:
                raise ValueError("active operation stages require operation and operation_id")
            if _OPERATION_STAGE[self.operation] is not self.stage:
                raise ValueError("operation does not match lifecycle stage")
        elif self.stage is ProjectLifecycleStage.PAUSED:
            if self.operation is not None and self.operation_id is None:
                raise ValueError("paused operation state requires operation_id")
        elif self.operation is not None or self.operation_id is not None:
            raise ValueError("non-operation lifecycle stages cannot carry operation metadata")

    @classmethod
    def restore_from_checkpoint(
        cls,
        checkpoint: "ProjectLifecycleCheckpoint",
        expected_identity: ProjectLifecycleIdentity,
    ) -> "ProjectLifecycleState":
        if not isinstance(checkpoint, ProjectLifecycleCheckpoint):
            raise ValueError("checkpoint must be ProjectLifecycleCheckpoint")
        if not isinstance(expected_identity, ProjectLifecycleIdentity):
            raise ValueError("expected_identity must be ProjectLifecycleIdentity")
        if checkpoint.identity != expected_identity:
            raise ValueError("checkpoint identity does not match expected project")
        return checkpoint.as_state()

    def transition(
        self,
        target: ProjectLifecycleStage,
        *,
        operation: ProjectLifecycleOperation | None = None,
        operation_id: str | None = None,
    ) -> "ProjectLifecycleState":
        if not isinstance(target, ProjectLifecycleStage):
            raise ValueError("target must be ProjectLifecycleStage")
        if target not in _ALLOWED_TRANSITIONS[self.stage]:
            raise ValueError(
                f"invalid project lifecycle transition: {self.stage.value} -> {target.value}"
            )

        if target in _ACTIVE_OPERATION_STAGES:
            if operation is None or operation_id is None:
                raise ValueError("active operation transitions require operation and operation_id")
            if _OPERATION_STAGE[operation] is not target:
                raise ValueError("operation does not match target lifecycle stage")
            if self.stage is ProjectLifecycleStage.PAUSED:
                if self.operation is not operation or self.operation_id != operation_id:
                    raise ValueError("paused lifecycle operation does not match resume operation")
            return ProjectLifecycleState(
                identity=self.identity,
                stage=target,
                operation=operation,
                operation_id=operation_id,
            )

        if target is ProjectLifecycleStage.PAUSED and self.stage in _ACTIVE_OPERATION_STAGES:
            return ProjectLifecycleState(
                identity=self.identity,
                stage=target,
                operation=self.operation,
                operation_id=self.operation_id,
            )

        if target is ProjectLifecycleStage.PAUSED and operation is not None:
            if operation_id is None:
                raise ValueError("paused operation transitions require operation_id")
            return ProjectLifecycleState(
                identity=self.identity,
                stage=target,
                operation=operation,
                operation_id=operation_id,
            )

        return ProjectLifecycleState(identity=self.identity, stage=target)


@dataclass(frozen=True, slots=True)
class ProjectLifecycleCheckpoint:
    identity: ProjectLifecycleIdentity
    operation: ProjectLifecycleOperation
    operation_id: str
    stage: ProjectLifecycleStage
    step_index: int
    total_steps: int
    resume_token: str
    revision_id: str | None = None
    revision_project_version: str | None = None
    revision_stage: ProjectRevisionTransactionStage | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.identity, ProjectLifecycleIdentity):
            raise ValueError("checkpoint.identity must be ProjectLifecycleIdentity")
        if not isinstance(self.operation, ProjectLifecycleOperation):
            raise ValueError("checkpoint.operation must be ProjectLifecycleOperation")
        _text(self.operation_id, "checkpoint.operation_id", MAX_OPERATION_ID_LENGTH)
        if self.stage not in _ACTIVE_OPERATION_STAGES and self.stage is not ProjectLifecycleStage.PAUSED:
            raise ValueError("checkpoint.stage must be an active operation stage or paused")
        if self.stage in _ACTIVE_OPERATION_STAGES and _OPERATION_STAGE[self.operation] is not self.stage:
            raise ValueError("checkpoint.operation does not match checkpoint.stage")
        if not isinstance(self.step_index, int) or isinstance(self.step_index, bool):
            raise ValueError("checkpoint.step_index must be an integer")
        if not isinstance(self.total_steps, int) or isinstance(self.total_steps, bool):
            raise ValueError("checkpoint.total_steps must be an integer")
        if not 1 <= self.total_steps <= MAX_TOTAL_STEPS:
            raise ValueError("checkpoint.total_steps is outside the bounded range")
        if not 0 <= self.step_index <= self.total_steps:
            raise ValueError("checkpoint.step_index is outside the bounded range")
        _text(self.resume_token, "checkpoint.resume_token", MAX_RESUME_TOKEN_LENGTH)
        if self.revision_id is not None:
            _text(self.revision_id, "checkpoint.revision_id", MAX_OPERATION_ID_LENGTH)
        if self.revision_project_version is not None:
            _text(self.revision_project_version, "checkpoint.revision_project_version", MAX_OPERATION_ID_LENGTH)
        if self.revision_stage is not None and not isinstance(self.revision_stage, ProjectRevisionTransactionStage):
            raise ValueError("checkpoint.revision_stage must be a ProjectRevisionTransactionStage or None")
        if (self.revision_id is None) != (self.revision_project_version is None) or (self.revision_id is None) != (self.revision_stage is None):
            raise ValueError("checkpoint revision binding must be complete")

    def as_state(self) -> ProjectLifecycleState:
        return ProjectLifecycleState(
            identity=self.identity,
            stage=self.stage,
            operation=self.operation,
            operation_id=self.operation_id,
        )
