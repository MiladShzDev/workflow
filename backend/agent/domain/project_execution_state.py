from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from enum import StrEnum

from agent.domain.models import TaskStatus
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_plan_revision import ProjectPlanRevision


MAX_TASK_EXECUTION_RECORDS = 256
MAX_ATTEMPTS = 32
MAX_ERROR_LENGTH = 2048
MAX_VERIFICATION_REASON_LENGTH = 512
MAX_RECOVERY_ATTEMPTS = 32
MAX_REPLAN_ATTEMPTS = 32


def _execution_lineage_id(project_id: str, workspace_id: str) -> str:
    return "execution-lineage-" + sha256(f"{project_id}|{workspace_id}".encode("utf-8")).hexdigest()


def _text(value: str, field_name: str, max_length: int = 128) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class ProjectExecutionStatus(StrEnum):
    INITIALIZED = "initialized"
    READY = "ready"
    RUNNING = "running"
    PAUSED = "paused"
    PAUSED_AT_BATCH_CHECKPOINT = "paused_at_batch_checkpoint"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


class ProjectExecutionVerificationStatus(StrEnum):
    NOT_STARTED = "not_started"
    VERIFIED = "verified"
    FAILED = "failed"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class ProjectTaskExecutionState:
    task_id: str
    status: TaskStatus
    attempt_count: int = 0
    last_error: str | None = None
    verification_status: ProjectExecutionVerificationStatus = ProjectExecutionVerificationStatus.NOT_STARTED
    verification_reason: str | None = None

    def __post_init__(self) -> None:
        _text(self.task_id, "task_state.task_id")
        if not isinstance(self.status, TaskStatus):
            raise ValueError("task_state.status must be a TaskStatus")
        if not isinstance(self.attempt_count, int) or isinstance(self.attempt_count, bool):
            raise ValueError("task_state.attempt_count must be an integer")
        if not 0 <= self.attempt_count <= MAX_ATTEMPTS:
            raise ValueError("task_state.attempt_count is outside the bounded range")
        if self.last_error is not None:
            _text(self.last_error, "task_state.last_error", MAX_ERROR_LENGTH)
        if not isinstance(self.verification_status, ProjectExecutionVerificationStatus):
            raise ValueError("task_state.verification_status must be a ProjectExecutionVerificationStatus")
        if self.verification_reason is not None:
            _text(self.verification_reason, "task_state.verification_reason", MAX_VERIFICATION_REASON_LENGTH)


@dataclass(frozen=True, slots=True)
class ProjectExecutionState:
    project_id: str
    workspace_id: str
    plan_id: str
    status: ProjectExecutionStatus
    current_phase_id: str | None
    current_batch_id: str | None
    active_task_id: str | None
    tasks: tuple[ProjectTaskExecutionState, ...]
    verification_status: ProjectExecutionVerificationStatus
    verification_reason: str | None = None
    recovery_attempts: int = 0
    replan_attempts: int = 0
    plan_revision_id: str | None = None
    execution_lineage_id: str | None = None
    active_revision: ProjectPlanRevision | None = None
    project_version: str | None = None
    project_revision_id: str | None = None

    def __post_init__(self) -> None:
        _text(self.project_id, "execution_state.project_id")
        _text(self.workspace_id, "execution_state.workspace_id")
        _text(self.plan_id, "execution_state.plan_id")
        if self.replan_attempts > 0:
            _text(self.plan_revision_id, "execution_state.plan_revision_id")
            _text(self.execution_lineage_id, "execution_state.execution_lineage_id")
            if not isinstance(self.active_revision, ProjectPlanRevision):
                raise ValueError("revised execution state requires active revision lineage")
            if self.active_revision.revision_id != self.plan_revision_id:
                raise ValueError("active revision id does not match execution state")
            if self.active_revision.plan_id != self.plan_id:
                raise ValueError("active revision plan does not match execution state")
            if self.active_revision.execution_lineage_id != self.execution_lineage_id:
                raise ValueError("active revision lineage does not match execution state")
            if self.active_revision.replan_attempt != self.replan_attempts:
                raise ValueError("active revision replan attempt does not match execution state")
        else:
            if self.active_revision is not None:
                if not isinstance(self.active_revision, ProjectPlanRevision):
                    raise ValueError("execution_state.active_revision must be a ProjectPlanRevision")
                if self.active_revision.plan_id != self.plan_id:
                    raise ValueError("initial active revision plan does not match execution state")
                if self.active_revision.replan_attempt != 0:
                    raise ValueError("initial active revision cannot carry replan lineage")
            if self.execution_lineage_id is None:
                object.__setattr__(self, "execution_lineage_id", _execution_lineage_id(self.project_id, self.workspace_id))
            else:
                _text(self.execution_lineage_id, "execution_state.execution_lineage_id")
            if self.plan_revision_id is None:
                object.__setattr__(self, "plan_revision_id", "legacy-plan-revision:" + sha256(f"{self.project_id}|{self.plan_id}".encode("utf-8")).hexdigest())
            else:
                _text(self.plan_revision_id, "execution_state.plan_revision_id")

        if self.project_version is not None:
            _text(self.project_version, "execution_state.project_version")
        if self.project_revision_id is not None:
            _text(self.project_revision_id, "execution_state.project_revision_id")
        if (self.project_version is None) != (self.project_revision_id is None):
            raise ValueError("project version and project revision identity must be supplied together")

        if not isinstance(self.status, ProjectExecutionStatus):
            raise ValueError("execution_state.status must be a ProjectExecutionStatus")
        if not isinstance(self.verification_status, ProjectExecutionVerificationStatus):
            raise ValueError("execution_state.verification_status must be a ProjectExecutionVerificationStatus")
        if self.verification_reason is not None:
            _text(self.verification_reason, "execution_state.verification_reason", MAX_VERIFICATION_REASON_LENGTH)
        for name, value, maximum in (
            ("recovery_attempts", self.recovery_attempts, MAX_RECOVERY_ATTEMPTS),
            ("replan_attempts", self.replan_attempts, MAX_REPLAN_ATTEMPTS),
        ):
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"execution_state.{name} must be an integer")
            if not 0 <= value <= maximum:
                raise ValueError(f"execution_state.{name} is outside the bounded range")

        tasks = tuple(self.tasks)
        if not tasks:
            raise ValueError("execution_state.tasks must not be empty")
        if len(tasks) > MAX_TASK_EXECUTION_RECORDS:
            raise ValueError("execution_state.tasks exceeds maximum count")
        if any(not isinstance(task, ProjectTaskExecutionState) for task in tasks):
            raise ValueError("execution_state.tasks must contain ProjectTaskExecutionState")
        if len({task.task_id for task in tasks}) != len(tasks):
            raise ValueError("execution_state.tasks must not contain duplicate task ids")
        object.__setattr__(self, "tasks", tuple(sorted(tasks, key=lambda item: item.task_id)))
        task_by_id = {task.task_id: task for task in self.tasks}

        for name, value in (
            ("current_phase_id", self.current_phase_id),
            ("current_batch_id", self.current_batch_id),
        ):
            if value is not None:
                _text(value, f"execution_state.{name}")
        if self.active_task_id is not None:
            _text(self.active_task_id, "execution_state.active_task_id")
            if self.active_task_id not in task_by_id:
                raise ValueError("active_task_id must reference a known task")
            if task_by_id[self.active_task_id].status is not TaskStatus.RUNNING:
                raise ValueError("active_task_id must reference a running task")

        running_tasks = [task for task in self.tasks if task.status is TaskStatus.RUNNING]
        if len(running_tasks) > 1:
            raise ValueError("execution state may contain at most one running task")
        if running_tasks and running_tasks[0].task_id != self.active_task_id:
            raise ValueError("running task must be the active task")

        if self.status is ProjectExecutionStatus.INITIALIZED:
            if self.active_task_id is not None or any(
                task.status not in {TaskStatus.PENDING, TaskStatus.READY} for task in self.tasks
            ):
                raise ValueError("initialized execution contains an invalid active or task state")
        if self.status is ProjectExecutionStatus.READY and self.active_task_id is not None:
            raise ValueError("ready execution cannot have an active task")
        if self.status is ProjectExecutionStatus.RUNNING and self.active_task_id is None:
            raise ValueError("running execution requires an active task")
        if self.status in {ProjectExecutionStatus.PAUSED, ProjectExecutionStatus.PAUSED_AT_BATCH_CHECKPOINT} and self.active_task_id is not None:
            raise ValueError("paused execution cannot have an active task")
        if self.status in {ProjectExecutionStatus.FAILED, ProjectExecutionStatus.BLOCKED} and self.active_task_id is not None:
            raise ValueError("failed or blocked execution cannot have an active task")
        if self.status is ProjectExecutionStatus.COMPLETED:
            if any(task.status is not TaskStatus.COMPLETED for task in self.tasks):
                raise ValueError("completed execution requires every task to be completed")
            if any(task.verification_status is not ProjectExecutionVerificationStatus.VERIFIED for task in self.tasks):
                raise ValueError("completed execution requires every task to be verified")
            if self.verification_status is not ProjectExecutionVerificationStatus.VERIFIED:
                raise ValueError("completed execution requires verified project state")
            if self.active_task_id is not None:
                raise ValueError("completed execution cannot have an active task")
        if self.status in {ProjectExecutionStatus.FAILED, ProjectExecutionStatus.BLOCKED} and self.verification_status is ProjectExecutionVerificationStatus.VERIFIED:
            raise ValueError("failed or blocked execution cannot be verified")
        if self.verification_status is ProjectExecutionVerificationStatus.VERIFIED and any(
            task.verification_status is not ProjectExecutionVerificationStatus.VERIFIED
            for task in self.tasks
            if task.status is TaskStatus.COMPLETED
        ):
            raise ValueError("verified project state requires verified completed tasks")

    @classmethod
    def initial(cls, model: ProjectExecutionModel, *, workspace_id: str) -> "ProjectExecutionState":
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        return cls(
            project_id=model.project_id,
            workspace_id=_text(workspace_id, "execution_state.workspace_id"),
            plan_id=model.plan_id,
            status=ProjectExecutionStatus.INITIALIZED,
            current_phase_id=model.phases[0].id,
            current_batch_id=model.batches[0].id,
            active_task_id=None,
            tasks=tuple(ProjectTaskExecutionState(task_id=task.id, status=TaskStatus.PENDING) for task in model.task_graph.tasks),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            plan_revision_id=ProjectPlanRevision.initial(
                project_id=model.project_id,
                mission_id=model.task_graph.mission_id,
                workspace_id=_text(workspace_id, "execution_state.workspace_id"),
                execution_lineage_id=_execution_lineage_id(model.project_id, _text(workspace_id, "execution_state.workspace_id")),
                plan_id=model.plan_id,
            ).revision_id,
            execution_lineage_id=_execution_lineage_id(model.project_id, _text(workspace_id, "execution_state.workspace_id")),
            active_revision=ProjectPlanRevision.initial(
                project_id=model.project_id,
                mission_id=model.task_graph.mission_id,
                workspace_id=_text(workspace_id, "execution_state.workspace_id"),
                execution_lineage_id=_execution_lineage_id(model.project_id, _text(workspace_id, "execution_state.workspace_id")),
                plan_id=model.plan_id,
            ),
        )

    def matches_model(
        self,
        model: ProjectExecutionModel,
        *,
        workspace_id: str,
        plan_revision_id: str | None = None,
    ) -> bool:
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        if self.replan_attempts > 0 and plan_revision_id is None:
            return False
        requested_revision = (
            None if plan_revision_id is None else _text(plan_revision_id, "plan_revision_id")
        )
        return (
            self.project_id == model.project_id
            and self.plan_id == model.plan_id
            and self.workspace_id == _text(workspace_id, "workspace_id")
            and {task.task_id for task in self.tasks} == set(model.task_graph.task_ids)
            and (requested_revision is None or self.plan_revision_id == requested_revision)
        )

    def task_state(self, task_id: str) -> ProjectTaskExecutionState:
        task_id = _text(task_id, "task_id")
        for task in self.tasks:
            if task.task_id == task_id:
                return task
        raise KeyError(task_id)
