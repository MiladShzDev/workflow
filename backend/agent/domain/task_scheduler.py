from __future__ import annotations

import asyncio
from dataclasses import dataclass
from enum import Enum
from typing import Protocol, runtime_checkable

from agent.domain.models import Task, TaskStatus
from agent.domain.task_graph import TaskGraph


MAX_SCHEDULER_REASON_LENGTH = 1000


class TaskScheduleStatus(str, Enum):
    COMPLETED = "completed"
    CHECKPOINTED = "checkpointed"
    FAILED = "failed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class TaskExecutionOutcome:
    task_id: str
    status: TaskStatus
    reason: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("task_execution_outcome.task_id must not be empty")
        if not isinstance(self.status, TaskStatus):
            raise ValueError("task_execution_outcome.status must be a TaskStatus")
        if self.status not in {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.BLOCKED, TaskStatus.CANCELLED}:
            raise ValueError("task_execution_outcome.status must be terminal")
        if not isinstance(self.reason, str):
            raise ValueError("task_execution_outcome.reason must be a string")
        if len(self.reason) > MAX_SCHEDULER_REASON_LENGTH:
            raise ValueError("task_execution_outcome.reason exceeds maximum length")
        if self.status is TaskStatus.COMPLETED and self.reason:
            raise ValueError("completed task outcome must not carry a reason")


@dataclass(frozen=True, slots=True)
class TaskScheduleWave:
    task_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        ids = tuple(self.task_ids)
        if not ids:
            raise ValueError("task_schedule_wave.task_ids must not be empty")
        if any(not isinstance(task_id, str) or not task_id.strip() for task_id in ids):
            raise ValueError("task_schedule_wave.task_ids must contain non-empty ids")
        if len(set(ids)) != len(ids):
            raise ValueError("task_schedule_wave.task_ids must not contain duplicates")
        object.__setattr__(self, "task_ids", ids)


@dataclass(frozen=True, slots=True)
class TaskSchedulingResult:
    graph: TaskGraph
    waves: tuple[TaskScheduleWave, ...]
    outcomes: tuple[TaskExecutionOutcome, ...]
    status: TaskScheduleStatus
    stopped_task_id: str | None = None
    stop_reason: str | None = None
    initial_completed_task_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not isinstance(self.graph, TaskGraph):
            raise ValueError("graph must be a TaskGraph")
        if not isinstance(self.waves, tuple):
            raise ValueError("waves must be a tuple")
        if not isinstance(self.outcomes, tuple):
            raise ValueError("outcomes must be a tuple")
        if not isinstance(self.status, TaskScheduleStatus):
            raise ValueError("status must be a TaskScheduleStatus")
        if not isinstance(self.initial_completed_task_ids, frozenset):
            raise ValueError("initial_completed_task_ids must be a frozenset")

        graph_ids = set(self.graph.task_ids)
        if not self.initial_completed_task_ids.issubset(graph_ids):
            raise ValueError("initial_completed_task_ids contains an unknown task")
        seen: set[str] = set()
        for wave in self.waves:
            if not isinstance(wave, TaskScheduleWave):
                raise ValueError("waves must contain TaskScheduleWave instances")
            for task_id in wave.task_ids:
                if task_id not in graph_ids:
                    raise ValueError("wave references an unknown task")
                if task_id in seen:
                    raise ValueError("a task may appear in only one schedule wave")
                seen.add(task_id)

        outcome_ids: set[str] = set()
        for outcome in self.outcomes:
            if not isinstance(outcome, TaskExecutionOutcome):
                raise ValueError("outcomes must contain TaskExecutionOutcome instances")
            if outcome.task_id not in graph_ids:
                raise ValueError("outcome references an unknown task")
            if outcome.task_id in outcome_ids:
                raise ValueError("outcomes must not repeat a task")
            outcome_ids.add(outcome.task_id)

        if self.initial_completed_task_ids.intersection(seen):
            raise ValueError("initially completed tasks must not appear in schedule waves")
        for outcome in self.outcomes:
            if (
                outcome.task_id in self.initial_completed_task_ids
                and outcome.status is not TaskStatus.COMPLETED
            ):
                raise ValueError("initially completed tasks must have completed outcomes")

        if self.status is TaskScheduleStatus.COMPLETED:
            if seen.union(self.initial_completed_task_ids) != graph_ids or outcome_ids != graph_ids:
                raise ValueError("completed scheduling requires every task to be traversed or initially completed")
            if any(outcome.status is not TaskStatus.COMPLETED for outcome in self.outcomes):
                raise ValueError("completed scheduling requires all tasks to complete")
        else:
            if self.stopped_task_id is None or self.stopped_task_id not in outcome_ids:
                raise ValueError("non-completed scheduling requires a stopped task outcome")
            if self.stop_reason is None or not self.stop_reason.strip():
                raise ValueError("non-completed scheduling requires a stop reason")

    @property
    def completed_task_ids(self) -> frozenset[str]:
        return frozenset(
            outcome.task_id
            for outcome in self.outcomes
            if outcome.status is TaskStatus.COMPLETED
        )


@runtime_checkable
class TaskDispatcher(Protocol):
    async def dispatch(self, task: Task) -> TaskExecutionOutcome:
        ...


@runtime_checkable
class TaskScheduler(Protocol):
    async def run(
        self,
        *,
        graph: TaskGraph,
        dispatcher: TaskDispatcher,
        initial_completed_task_ids: frozenset[str] = frozenset(),
        stop_after_task_ids: frozenset[str] = frozenset(),
    ) -> TaskSchedulingResult:
        ...


class DeterministicTaskScheduler:
    """Bounded TaskGraph scheduler; execution remains owned by the injected dispatcher."""

    async def run(
        self,
        *,
        graph: TaskGraph,
        dispatcher: TaskDispatcher,
        initial_completed_task_ids: frozenset[str] = frozenset(),
        stop_after_task_ids: frozenset[str] = frozenset(),
    ) -> TaskSchedulingResult:
        if not isinstance(graph, TaskGraph):
            raise ValueError("graph must be a TaskGraph")
        if not isinstance(dispatcher, TaskDispatcher):
            raise ValueError("dispatcher must implement TaskDispatcher")
        if any(task.status not in {TaskStatus.PENDING, TaskStatus.READY} for task in graph.tasks):
            raise ValueError("scheduler requires all graph tasks to be pending or ready")

        initial_completed = set(initial_completed_task_ids)
        stop_after = set(stop_after_task_ids)
        graph_ids = set(graph.task_ids)
        if not initial_completed.issubset(graph_ids):
            raise ValueError("initial_completed_task_ids contains an unknown task")
        if not stop_after.issubset(graph_ids):
            raise ValueError("stop_after_task_ids contains an unknown task")
        completed: set[str] = set(initial_completed)
        traversed: set[str] = set(initial_completed)
        waves: list[TaskScheduleWave] = []
        outcomes: list[TaskExecutionOutcome] = [
            TaskExecutionOutcome(task_id, TaskStatus.COMPLETED)
            for task_id in graph.task_ids
            if task_id in initial_completed
        ]

        while len(completed) < len(graph.tasks):
            ready = tuple(
                task_id
                for task_id in graph.ready_task_ids(completed)
                if task_id not in traversed
            )
            if not ready:
                return TaskSchedulingResult(
                    graph=graph,
                    waves=tuple(waves),
                    outcomes=tuple(outcomes),
                    initial_completed_task_ids=frozenset(initial_completed),
                    status=TaskScheduleStatus.BLOCKED,
                    stopped_task_id=self._last_outcome_id(outcomes),
                    stop_reason="no runnable task remains before graph completion",
                )

            selected = ready[: graph.max_parallelism]
            waves.append(TaskScheduleWave(selected))
            tasks = tuple(self._require_task(graph, task_id) for task_id in selected)
            traversed.update(selected)

            try:
                wave_outcomes = await asyncio.gather(
                    *(self._dispatch(dispatcher, task) for task in tasks)
                )
            except asyncio.CancelledError:
                for task in tasks:
                    # A dispatcher owns the concrete execution handle. Cancellation
                    # of the scheduler must propagate through the coroutine boundary.
                    pass
                raise

            for expected_task, outcome in zip(tasks, wave_outcomes):
                if outcome.task_id != expected_task.id:
                    raise ValueError(
                        "dispatcher outcome task_id does not match dispatched task"
                    )
                outcomes.append(outcome)

            failed = next(
                (
                    outcome
                    for outcome in wave_outcomes
                    if outcome.status in {
                        TaskStatus.FAILED,
                        TaskStatus.BLOCKED,
                        TaskStatus.CANCELLED,
                    }
                ),
                None,
            )
            if failed is not None:
                return TaskSchedulingResult(
                    graph=graph,
                    waves=tuple(waves),
                    outcomes=tuple(outcomes),
                    initial_completed_task_ids=frozenset(initial_completed),
                    status=self._schedule_status(failed.status),
                    stopped_task_id=failed.task_id,
                    stop_reason=failed.reason or f"task_{failed.status.value}",
                )

            completed.update(
                outcome.task_id
                for outcome in wave_outcomes
                if outcome.status is TaskStatus.COMPLETED
            )

            if (
                stop_after
                and stop_after.issubset(completed)
                and len(completed) < len(graph.tasks)
            ):
                return TaskSchedulingResult(
                    graph=graph,
                    waves=tuple(waves),
                    outcomes=tuple(outcomes),
                    initial_completed_task_ids=frozenset(initial_completed),
                    status=TaskScheduleStatus.CHECKPOINTED,
                    stopped_task_id=outcomes[-1].task_id,
                    stop_reason="batch_checkpoint_reached",
                )

        return TaskSchedulingResult(
            graph=graph,
            waves=tuple(waves),
            outcomes=tuple(outcomes),
            initial_completed_task_ids=frozenset(initial_completed),
            status=TaskScheduleStatus.COMPLETED,
        )

    @staticmethod
    async def _dispatch(dispatcher: TaskDispatcher, task: Task) -> TaskExecutionOutcome:
        outcome = await dispatcher.dispatch(task)
        if not isinstance(outcome, TaskExecutionOutcome):
            raise ValueError("dispatcher must return TaskExecutionOutcome")
        return outcome

    @staticmethod
    def _require_task(graph: TaskGraph, task_id: str) -> Task:
        task = graph.get_task(task_id)
        if task is None:
            raise ValueError("scheduler selected an unknown task")
        return task

    @staticmethod
    def _last_outcome_id(outcomes: list[TaskExecutionOutcome]) -> str | None:
        return outcomes[-1].task_id if outcomes else None

    @staticmethod
    def _schedule_status(status: TaskStatus) -> TaskScheduleStatus:
        return {
            TaskStatus.FAILED: TaskScheduleStatus.FAILED,
            TaskStatus.BLOCKED: TaskScheduleStatus.BLOCKED,
            TaskStatus.CANCELLED: TaskScheduleStatus.CANCELLED,
        }[status]
