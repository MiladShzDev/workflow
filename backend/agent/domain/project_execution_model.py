from __future__ import annotations

from dataclasses import dataclass

from agent.domain.planner import ProjectPlan
from agent.domain.task_graph import TaskGraph


MAX_PROJECT_PHASES = 32
MAX_PROJECT_BATCHES = 256


def _required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must not be empty")
    return value.strip()


@dataclass(frozen=True, slots=True)
class ProjectPhase:
    id: str
    order: int
    batch_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        _required_text(self.id, "project_phase.id")
        if not isinstance(self.order, int) or self.order < 1:
            raise ValueError("project_phase.order must be at least 1")
        batches = tuple(self.batch_ids)
        if not batches:
            raise ValueError("project_phase.batch_ids must not be empty")
        if any(not isinstance(batch_id, str) or not batch_id.strip() for batch_id in batches):
            raise ValueError("project_phase.batch_ids must contain non-empty ids")
        if len(set(batches)) != len(batches):
            raise ValueError("project_phase.batch_ids must not contain duplicates")
        object.__setattr__(self, "batch_ids", batches)


@dataclass(frozen=True, slots=True)
class ProjectBatch:
    id: str
    phase_id: str
    order: int
    task_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        _required_text(self.id, "project_batch.id")
        _required_text(self.phase_id, "project_batch.phase_id")
        if not isinstance(self.order, int) or self.order < 1:
            raise ValueError("project_batch.order must be at least 1")
        tasks = tuple(self.task_ids)
        if not tasks:
            raise ValueError("project_batch.task_ids must not be empty")
        if any(not isinstance(task_id, str) or not task_id.strip() for task_id in tasks):
            raise ValueError("project_batch.task_ids must contain non-empty ids")
        if len(set(tasks)) != len(tasks):
            raise ValueError("project_batch.task_ids must not contain duplicates")
        object.__setattr__(self, "task_ids", tasks)


@dataclass(frozen=True, slots=True)
class ProjectExecutionModel:
    """Explicit project Phase/Batch grouping over the canonical TaskGraph."""

    plan_id: str
    project_id: str
    task_graph: TaskGraph
    phases: tuple[ProjectPhase, ...]
    batches: tuple[ProjectBatch, ...]

    def __post_init__(self) -> None:
        _required_text(self.plan_id, "project_execution_model.plan_id")
        _required_text(self.project_id, "project_execution_model.project_id")
        if not isinstance(self.task_graph, TaskGraph):
            raise ValueError("project_execution_model.task_graph must be a TaskGraph")
        if self.task_graph.project_id != self.project_id:
            raise ValueError("project_execution_model project does not match task_graph")

        phases = tuple(self.phases)
        batches = tuple(self.batches)
        if not phases:
            raise ValueError("project_execution_model.phases must not be empty")
        if len(phases) > MAX_PROJECT_PHASES:
            raise ValueError("project_execution_model exceeds max phases")
        if not batches:
            raise ValueError("project_execution_model.batches must not be empty")
        if len(batches) > MAX_PROJECT_BATCHES:
            raise ValueError("project_execution_model exceeds max batches")
        if any(not isinstance(item, ProjectPhase) for item in phases):
            raise ValueError("project_execution_model.phases must contain ProjectPhase instances")
        if any(not isinstance(item, ProjectBatch) for item in batches):
            raise ValueError("project_execution_model.batches must contain ProjectBatch instances")

        phase_by_id = self._index_unique(phases, "project phase")
        batch_by_id = self._index_unique(batches, "project batch")

        phase_orders = [phase.order for phase in phases]
        if len(set(phase_orders)) != len(phase_orders):
            raise ValueError("project phase orders must be unique")
        ordered_phases = tuple(sorted(phases, key=lambda item: (item.order, item.id)))

        for phase in phases:
            if any(batch_id not in batch_by_id for batch_id in phase.batch_ids):
                raise ValueError(f"phase {phase.id} references an unknown batch")
            referenced = tuple(batch_by_id[batch_id] for batch_id in phase.batch_ids)
            if any(batch.phase_id != phase.id for batch in referenced):
                raise ValueError(f"phase {phase.id} references a batch from another phase")
            orders = [batch.order for batch in referenced]
            if orders != sorted(orders):
                raise ValueError(f"phase {phase.id} batch order must be ascending")
            if len(set(orders)) != len(orders):
                raise ValueError(f"phase {phase.id} batch orders must be unique")

        for batch in batches:
            if batch.phase_id not in phase_by_id:
                raise ValueError(f"batch {batch.id} references an unknown phase")

        phase_batch_ids = {batch_id for phase in phases for batch_id in phase.batch_ids}
        if phase_batch_ids != set(batch_by_id):
            raise ValueError("every batch must belong to exactly one phase")

        task_ids = set(self.task_graph.task_ids)
        assigned_tasks: list[str] = []
        for batch in batches:
            assigned_tasks.extend(batch.task_ids)
        if set(assigned_tasks) != task_ids:
            raise ValueError("phase/batch grouping must cover every TaskGraph task exactly once")
        if len(assigned_tasks) != len(set(assigned_tasks)):
            raise ValueError("a task may belong to only one project batch")

        phase_rank = {phase.id: index for index, phase in enumerate(ordered_phases)}
        batch_rank: dict[str, tuple[int, int]] = {}
        for phase in ordered_phases:
            phase_batches = sorted(
                (batch_by_id[batch_id] for batch_id in phase.batch_ids),
                key=lambda item: (item.order, item.id),
            )
            for batch_index, batch in enumerate(phase_batches):
                batch_rank[batch.id] = (phase_rank[phase.id], batch_index)

        task_batch: dict[str, str] = {}
        for batch in batches:
            for task_id in batch.task_ids:
                task_batch[task_id] = batch.id

        for task in self.task_graph.tasks:
            current_rank = batch_rank[task_batch[task.id]]
            for dependency_id in task.depends_on:
                dependency_rank = batch_rank[task_batch[dependency_id]]
                if dependency_rank > current_rank:
                    raise ValueError(
                        f"task {task.id} depends on task {dependency_id} in a later batch"
                    )

        object.__setattr__(self, "phases", ordered_phases)
        object.__setattr__(
            self,
            "batches",
            tuple(
                sorted(
                    batches,
                    key=lambda item: (
                        batch_rank[item.id][0],
                        batch_rank[item.id][1],
                        item.id,
                    ),
                )
            ),
        )

    @classmethod
    def from_project_plan(
        cls,
        *,
        plan: ProjectPlan,
        phases: tuple[ProjectPhase, ...] | list[ProjectPhase],
        batches: tuple[ProjectBatch, ...] | list[ProjectBatch],
    ) -> "ProjectExecutionModel":
        if not isinstance(plan, ProjectPlan):
            raise ValueError("plan must be a ProjectPlan")
        return cls(
            plan_id=plan.plan_id,
            project_id=plan.project.id,
            task_graph=plan.task_graph,
            phases=tuple(phases),
            batches=tuple(batches),
        )

    @staticmethod
    def _index_unique(items: tuple[object, ...], label: str) -> dict[str, object]:
        result: dict[str, object] = {}
        for item in items:
            item_id = item.id
            if item_id in result:
                raise ValueError(f"{label} ids must be unique")
            result[item_id] = item
        return result
