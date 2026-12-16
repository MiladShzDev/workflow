from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.models import Task, TaskStatus
from agent.domain.task_graph import TaskGraph


MAX_TASK_RECONCILIATIONS = 256


def _text(value: str, field_name: str, max_length: int = 128) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


@dataclass(frozen=True, slots=True)
class TaskSemanticFingerprint:
    """Execution-independent identity of the task definition."""

    mission_id: str
    project_id: str
    title: str
    description: str
    acceptance_criteria: tuple[str, ...]
    depends_on: tuple[str, ...]

    @classmethod
    def from_task(cls, task: Task) -> "TaskSemanticFingerprint":
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        return cls(
            mission_id=task.mission_id,
            project_id=task.project_id,
            title=task.title,
            description=task.description,
            acceptance_criteria=task.acceptance_criteria,
            depends_on=task.depends_on,
        )


class TaskReconciliationClassification(StrEnum):
    UNCHANGED = "unchanged"
    MODIFIED = "modified"
    REMOVED = "removed"
    ADDED = "added"
    DEPENDENCY_CHANGED = "dependency_changed"


@dataclass(frozen=True, slots=True)
class TaskReconciliation:
    task_id: str
    classification: TaskReconciliationClassification
    old_fingerprint: TaskSemanticFingerprint | None
    new_fingerprint: TaskSemanticFingerprint | None
    evidence_preservable: bool

    def __post_init__(self) -> None:
        _text(self.task_id, "reconciliation.task_id")
        if not isinstance(self.classification, TaskReconciliationClassification):
            raise ValueError(
                "reconciliation.classification must be a TaskReconciliationClassification"
            )
        if self.classification is TaskReconciliationClassification.ADDED:
            if self.old_fingerprint is not None or self.new_fingerprint is None:
                raise ValueError("added task requires only the new fingerprint")
        elif self.classification is TaskReconciliationClassification.REMOVED:
            if self.old_fingerprint is None or self.new_fingerprint is not None:
                raise ValueError("removed task requires only the old fingerprint")
        else:
            if self.old_fingerprint is None or self.new_fingerprint is None:
                raise ValueError("matched task requires both fingerprints")

        expected_preservable = (
            self.classification is TaskReconciliationClassification.UNCHANGED
        )
        if self.evidence_preservable != expected_preservable:
            raise ValueError(
                "evidence_preservable must be true only for unchanged tasks"
            )


@dataclass(frozen=True, slots=True)
class TaskGraphReconciliationResult:
    old_graph_id: str
    new_graph_id: str
    reconciliations: tuple[TaskReconciliation, ...]

    def __post_init__(self) -> None:
        _text(self.old_graph_id, "reconciliation.old_graph_id")
        _text(self.new_graph_id, "reconciliation.new_graph_id")
        items = tuple(self.reconciliations)
        if not items:
            raise ValueError("reconciliation.reconciliations must not be empty")
        if len(items) > MAX_TASK_RECONCILIATIONS:
            raise ValueError("reconciliation exceeds maximum task count")
        if any(not isinstance(item, TaskReconciliation) for item in items):
            raise ValueError(
                "reconciliation.reconciliations must contain TaskReconciliation"
            )
        task_ids = tuple(item.task_id for item in items)
        if len(set(task_ids)) != len(task_ids):
            raise ValueError("reconciliation task ids must be unique")
        object.__setattr__(
            self,
            "reconciliations",
            tuple(sorted(items, key=lambda item: item.task_id)),
        )

    @property
    def unchanged_task_ids(self) -> tuple[str, ...]:
        return self._ids(TaskReconciliationClassification.UNCHANGED)

    @property
    def modified_task_ids(self) -> tuple[str, ...]:
        return self._ids(TaskReconciliationClassification.MODIFIED)

    @property
    def dependency_changed_task_ids(self) -> tuple[str, ...]:
        return self._ids(TaskReconciliationClassification.DEPENDENCY_CHANGED)

    @property
    def removed_task_ids(self) -> tuple[str, ...]:
        return self._ids(TaskReconciliationClassification.REMOVED)

    @property
    def added_task_ids(self) -> tuple[str, ...]:
        return self._ids(TaskReconciliationClassification.ADDED)

    @property
    def evidence_preserved_task_ids(self) -> tuple[str, ...]:
        return tuple(
            item.task_id for item in self.reconciliations if item.evidence_preservable
        )

    @property
    def evidence_invalidated_task_ids(self) -> tuple[str, ...]:
        return tuple(
            item.task_id
            for item in self.reconciliations
            if not item.evidence_preservable
            and item.classification
            not in {
                TaskReconciliationClassification.ADDED,
                TaskReconciliationClassification.REMOVED,
            }
        )

    def _ids(self, classification: TaskReconciliationClassification) -> tuple[str, ...]:
        return tuple(
            item.task_id
            for item in self.reconciliations
            if item.classification is classification
        )


class TaskGraphRevisionReconciliationBoundary:
    """Pure deterministic reconciliation between two validated TaskGraphs."""

    def reconcile(
        self,
        old_graph: TaskGraph,
        new_graph: TaskGraph,
    ) -> TaskGraphReconciliationResult:
        if not isinstance(old_graph, TaskGraph):
            raise ValueError("old_graph must be a TaskGraph")
        if not isinstance(new_graph, TaskGraph):
            raise ValueError("new_graph must be a TaskGraph")

        if old_graph.mission_id != new_graph.mission_id:
            raise ValueError("task graph mission identity cannot change")
        if old_graph.project_id != new_graph.project_id:
            raise ValueError("task graph project identity cannot change")

        old_by_id = {task.id: task for task in old_graph.tasks}
        new_by_id = {task.id: task for task in new_graph.tasks}
        reconciliations: list[TaskReconciliation] = []

        for task_id in sorted(set(old_by_id) | set(new_by_id)):
            old_task = old_by_id.get(task_id)
            new_task = new_by_id.get(task_id)

            if old_task is None:
                if new_task.status is not TaskStatus.PENDING:
                    raise ValueError(
                        "added task must enter reconciliation in the canonical pending state"
                    )
                reconciliations.append(
                    TaskReconciliation(
                        task_id=task_id,
                        classification=TaskReconciliationClassification.ADDED,
                        old_fingerprint=None,
                        new_fingerprint=TaskSemanticFingerprint.from_task(new_task),
                        evidence_preservable=False,
                    )
                )
                continue

            if new_task is None:
                reconciliations.append(
                    TaskReconciliation(
                        task_id=task_id,
                        classification=TaskReconciliationClassification.REMOVED,
                        old_fingerprint=TaskSemanticFingerprint.from_task(old_task),
                        new_fingerprint=None,
                        evidence_preservable=False,
                    )
                )
                continue

            old_fingerprint = TaskSemanticFingerprint.from_task(old_task)
            new_fingerprint = TaskSemanticFingerprint.from_task(new_task)

            old_non_dependency = (
                old_fingerprint.mission_id,
                old_fingerprint.project_id,
                old_fingerprint.title,
                old_fingerprint.description,
                old_fingerprint.acceptance_criteria,
            )
            new_non_dependency = (
                new_fingerprint.mission_id,
                new_fingerprint.project_id,
                new_fingerprint.title,
                new_fingerprint.description,
                new_fingerprint.acceptance_criteria,
            )

            if old_fingerprint == new_fingerprint:
                classification = TaskReconciliationClassification.UNCHANGED
            elif old_non_dependency == new_non_dependency:
                classification = TaskReconciliationClassification.DEPENDENCY_CHANGED
            else:
                classification = TaskReconciliationClassification.MODIFIED

            reconciliations.append(
                TaskReconciliation(
                    task_id=task_id,
                    classification=classification,
                    old_fingerprint=old_fingerprint,
                    new_fingerprint=new_fingerprint,
                    evidence_preservable=(
                        classification
                        is TaskReconciliationClassification.UNCHANGED
                    ),
                )
            )

        return TaskGraphReconciliationResult(
            old_graph_id=old_graph.id,
            new_graph_id=new_graph.id,
            reconciliations=tuple(reconciliations),
        )
