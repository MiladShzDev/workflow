from __future__ import annotations

from dataclasses import dataclass
from typing import Awaitable, Callable, Mapping

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_bootstrap import (
    SoftwareFactoryBootstrapBoundary,
    SoftwareFactoryBootstrapResult,
)
from agent.domain.software_factory_e2e_composition import (
    SoftwareFactoryE2ECompositionBoundary,
    SoftwareFactoryE2ECompositionResult,
)


@dataclass(frozen=True, slots=True)
class SoftwareFactoryTaskGraphE2ECompositionResult:
    """Immutable evidence envelope for a finite TaskGraph E2E traversal."""

    bootstrap: SoftwareFactoryBootstrapResult
    task_results: tuple[SoftwareFactoryE2ECompositionResult, ...]
    completed_task_ids: frozenset[str]
    stopped_task_id: str | None = None
    stop_reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.bootstrap, SoftwareFactoryBootstrapResult):
            raise ValueError("bootstrap must be a SoftwareFactoryBootstrapResult")
        if not isinstance(self.task_results, tuple):
            raise ValueError("task_results must be a tuple")
        graph = self.bootstrap.run.task_graph
        seen: set[str] = set()
        completed = set(self.completed_task_ids)
        if not completed.issubset(set(graph.task_ids)):
            raise ValueError("completed_task_ids contains unknown task ids")
        for result in self.task_results:
            if not isinstance(result, SoftwareFactoryE2ECompositionResult):
                raise ValueError("task_results must contain E2E composition results")
            if result.run.task_graph != graph:
                raise ValueError("all task results must use the bootstrapped TaskGraph")
            if result.task.id in seen:
                raise ValueError("task results must not repeat a task")
            seen.add(result.task.id)
            if result.task.id not in completed:
                raise ValueError("completed_task_ids must contain every traversed task")
        if completed != {result.task.id for result in self.task_results if result.run.terminal_status is SoftwareFactoryTerminalStatus.COMPLETED}:
            raise ValueError("completed_task_ids must contain only successfully completed tasks")
        if self.stopped_task_id is not None:
            if self.stopped_task_id not in seen:
                raise ValueError("stopped_task_id must reference a traversed task")
            if self.task_results[-1].task.id != self.stopped_task_id:
                raise ValueError("stopped_task_id must reference the final traversed task")
        elif self.stop_reason is not None:
            raise ValueError("stop_reason requires stopped_task_id")

    @property
    def task_ids(self) -> tuple[str, ...]:
        return tuple(result.task.id for result in self.task_results)


class SoftwareFactoryTaskGraphE2ECompositionBoundary:
    """Compose the existing one-task E2E boundary over a finite TaskGraph."""

    def __init__(
        self,
        *,
        bootstrap: SoftwareFactoryBootstrapBoundary | None = None,
        task_execution: SoftwareFactoryE2ECompositionBoundary,
    ) -> None:
        self._bootstrap = bootstrap or SoftwareFactoryBootstrapBoundary()
        self._task_execution = task_execution

    async def run_tasks(
        self,
        *,
        run_id_prefix: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_input_factory: Callable[[Task], Mapping[str, object]],
    ) -> SoftwareFactoryTaskGraphE2ECompositionResult:
        bootstrap = self._bootstrap.bootstrap(
            run_id=f"{run_id_prefix}:bootstrap",
            mission=mission,
            project=project,
            project_plan=project_plan,
        )
        graph = bootstrap.run.task_graph
        ordered_task_ids = graph.topological_order()

        results: list[SoftwareFactoryE2ECompositionResult] = []
        completed: set[str] = set()

        for task_id in ordered_task_ids:
            task = graph.get_task(task_id)
            if task is None:
                raise ValueError("TaskGraph order referenced an unknown task")

            if not set(graph.dependencies_of(task_id)).issubset(completed):
                raise ValueError("task dependencies are not completed")

            inputs = task_input_factory(task)
            if not isinstance(inputs, Mapping):
                raise ValueError("task_input_factory must return a mapping")
            if "task" in inputs and inputs["task"] is not task:
                raise ValueError("task input must reference the admitted Task")
            if "mission" in inputs and inputs["mission"] is not mission:
                raise ValueError("task input must reference the admitted Mission")
            if "project" in inputs and inputs["project"] is not project:
                raise ValueError("task input must reference the admitted Project")
            if "project_plan" in inputs and inputs["project_plan"] is not project_plan:
                raise ValueError("task input must reference the admitted ProjectPlan")

            kwargs = dict(inputs)
            kwargs.update(
                run_id=f"{run_id_prefix}:{task.id}",
                mission=mission,
                project=project,
                project_plan=project_plan,
                task=task,
                bootstrap=bootstrap,
            )
            result = await self._task_execution.run_task(**kwargs)
            results.append(result)

            if result.run.terminal_status is SoftwareFactoryTerminalStatus.COMPLETED:
                completed.add(task.id)
                continue

            return SoftwareFactoryTaskGraphE2ECompositionResult(
                bootstrap=bootstrap,
                task_results=tuple(results),
                completed_task_ids=frozenset(completed),
                stopped_task_id=task.id,
                stop_reason=self._stop_reason(result),
            )

        return SoftwareFactoryTaskGraphE2ECompositionResult(
            bootstrap=bootstrap,
            task_results=tuple(results),
            completed_task_ids=frozenset(completed),
        )

    @staticmethod
    def _stop_reason(result: SoftwareFactoryE2ECompositionResult) -> str:
        if result.recovery is not None:
            return "recovery_stop"
        terminal = result.run.terminal_status
        if terminal is not None:
            return f"terminal_{terminal.value}"
        return "non_completed_task_result"
