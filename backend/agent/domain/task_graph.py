from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Task


DEFAULT_MAX_TASKS = 256
DEFAULT_MAX_DEPENDENCIES_PER_TASK = 64


@dataclass(frozen=True, slots=True)
class TaskGraph:
    id: str
    mission_id: str
    project_id: str
    tasks: tuple[Task, ...]
    max_parallelism: int = 1
    max_tasks: int = DEFAULT_MAX_TASKS
    max_dependencies_per_task: int = DEFAULT_MAX_DEPENDENCIES_PER_TASK

    def __post_init__(self) -> None:
        self._validate_text(self.id, "task_graph.id")
        self._validate_text(self.mission_id, "task_graph.mission_id")
        self._validate_text(self.project_id, "task_graph.project_id")

        if not isinstance(self.tasks, tuple):
            object.__setattr__(self, "tasks", tuple(self.tasks))
        if not self.tasks:
            raise ValueError("task_graph.tasks must not be empty")

        if not isinstance(self.max_tasks, int) or self.max_tasks < 1:
            raise ValueError("task_graph.max_tasks must be at least 1")
        if len(self.tasks) > self.max_tasks:
            raise ValueError("task_graph exceeds max_tasks")

        if (
            not isinstance(self.max_dependencies_per_task, int)
            or self.max_dependencies_per_task < 0
        ):
            raise ValueError(
                "task_graph.max_dependencies_per_task must be non-negative"
            )

        if (
            not isinstance(self.max_parallelism, int)
            or self.max_parallelism < 1
            or self.max_parallelism > min(self.max_tasks, len(self.tasks))
        ):
            raise ValueError(
                "task_graph.max_parallelism must be between 1 and the task count"
            )

        self._validate_tasks()
        self._validate_acyclic()

    @classmethod
    def from_tasks(
        cls,
        *,
        graph_id: str,
        mission_id: str,
        project_id: str,
        tasks: list[Task] | tuple[Task, ...],
        max_parallelism: int = 1,
        max_tasks: int = DEFAULT_MAX_TASKS,
        max_dependencies_per_task: int = DEFAULT_MAX_DEPENDENCIES_PER_TASK,
    ) -> "TaskGraph":
        return cls(
            id=graph_id,
            mission_id=mission_id,
            project_id=project_id,
            tasks=tuple(tasks),
            max_parallelism=max_parallelism,
            max_tasks=max_tasks,
            max_dependencies_per_task=max_dependencies_per_task,
        )

    @property
    def task_ids(self) -> tuple[str, ...]:
        return tuple(task.id for task in self.tasks)

    def get_task(self, task_id: str) -> Task | None:
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def dependencies_of(self, task_id: str) -> tuple[str, ...]:
        task = self.get_task(task_id)
        if task is None:
            raise KeyError(f"Unknown task: {task_id}")
        return task.depends_on

    def ready_task_ids(
        self,
        completed_task_ids: set[str] | frozenset[str] = frozenset(),
    ) -> tuple[str, ...]:
        completed = set(completed_task_ids)
        unknown = completed - set(self.task_ids)
        if unknown:
            raise ValueError("completed_task_ids contains unknown task ids")

        return tuple(
            task.id
            for task in self.tasks
            if task.id not in completed
            and task.status in ("pending", "ready")
            and set(task.depends_on).issubset(completed)
        )

    def topological_order(self) -> tuple[str, ...]:
        remaining = {task.id: set(task.depends_on) for task in self.tasks}
        order: list[str] = []

        while remaining:
            ready = sorted(
                task_id
                for task_id, dependencies in remaining.items()
                if not dependencies
            )
            if not ready:
                raise ValueError("task_graph contains a dependency cycle")

            order.extend(ready)
            for task_id in ready:
                remaining.pop(task_id)
            ready_set = set(ready)
            for dependencies in remaining.values():
                dependencies.difference_update(ready_set)

        return tuple(order)

    def _validate_tasks(self) -> None:
        task_id_set: set[str] = set()

        for task in self.tasks:
            if not isinstance(task, Task):
                raise ValueError("task_graph.tasks must contain Task instances")
            if task.mission_id != self.mission_id:
                raise ValueError("all tasks must belong to the graph mission")
            if task.project_id != self.project_id:
                raise ValueError("all tasks must belong to the graph project")
            if task.id in task_id_set:
                raise ValueError("task_graph task ids must be unique")
            task_id_set.add(task.id)

            if len(task.depends_on) > self.max_dependencies_per_task:
                raise ValueError(
                    f"task {task.id} exceeds max_dependencies_per_task"
                )

        valid_ids = task_id_set
        for task in self.tasks:
            unknown = set(task.depends_on) - valid_ids
            if unknown:
                raise ValueError(
                    f"task {task.id} depends on unknown task ids: "
                    + ", ".join(sorted(unknown))
                )

    def _validate_acyclic(self) -> None:
        self.topological_order()

    @staticmethod
    def _validate_text(value: str, field_name: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must not be empty")
