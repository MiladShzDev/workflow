from __future__ import annotations

from dataclasses import dataclass

from agent.domain.project_revision_impact import RevisionPlan
from agent.domain.task_graph import TaskGraph
from agent.domain.task_graph_revision_reconciliation import (
    TaskGraphReconciliationResult,
    TaskGraphRevisionReconciliationBoundary,
)


class ProjectRevisionTaskIntegrationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ProjectRevisionTaskIntegration:
    """Immutable admission result connecting a project revision plan to task reconciliation."""

    revision_id: str
    base_project_version: str
    resulting_project_version: str
    reconciliation: TaskGraphReconciliationResult
    invalidated_task_ids: tuple[str, ...]
    regenerated_targets: tuple
    reverified_targets: tuple
    preserved_task_ids: tuple[str, ...]
    requires_replan: bool

    def __post_init__(self) -> None:
        if not isinstance(self.revision_id, str) or not self.revision_id.strip():
            raise ProjectRevisionTaskIntegrationError("revision_id must not be empty")
        if not isinstance(self.base_project_version, str) or not self.base_project_version.strip():
            raise ProjectRevisionTaskIntegrationError("base_project_version must not be empty")
        if not isinstance(self.resulting_project_version, str) or not self.resulting_project_version.strip():
            raise ProjectRevisionTaskIntegrationError("resulting_project_version must not be empty")
        if not isinstance(self.reconciliation, TaskGraphReconciliationResult):
            raise ProjectRevisionTaskIntegrationError("reconciliation is required")
        object.__setattr__(self, "invalidated_task_ids", tuple(sorted(set(self.invalidated_task_ids))))
        object.__setattr__(self, "regenerated_targets", tuple(self.regenerated_targets))
        object.__setattr__(self, "reverified_targets", tuple(self.reverified_targets))
        object.__setattr__(self, "preserved_task_ids", tuple(sorted(set(self.preserved_task_ids))))


class ProjectRevisionTaskIntegrationBoundary:
    """Connects project-level revision intent to the existing task-level reconciliation authority.

    This boundary is admission-only: it never mutates a TaskGraph, executes a task,
    regenerates an artifact, or invokes the planner.
    """

    def __init__(
        self,
        reconciliation: TaskGraphRevisionReconciliationBoundary | None = None,
    ) -> None:
        self._reconciliation = reconciliation or TaskGraphRevisionReconciliationBoundary()

    def integrate(
        self,
        *,
        plan: RevisionPlan,
        revision_id: str,
        old_graph: TaskGraph,
        new_graph: TaskGraph,
    ) -> ProjectRevisionTaskIntegration:
        if not isinstance(plan, RevisionPlan):
            raise ProjectRevisionTaskIntegrationError("plan must be a RevisionPlan")
        if not isinstance(old_graph, TaskGraph) or not isinstance(new_graph, TaskGraph):
            raise ProjectRevisionTaskIntegrationError("old_graph and new_graph must be TaskGraph instances")
        if old_graph.project_id != new_graph.project_id:
            raise ProjectRevisionTaskIntegrationError("task graph project identity cannot change")
        if old_graph.mission_id != new_graph.mission_id:
            raise ProjectRevisionTaskIntegrationError("task graph mission identity cannot change")
        if old_graph.id == new_graph.id:
            raise ProjectRevisionTaskIntegrationError("revision requires a distinct task graph")
        if plan.base_project_version != plan.root_target.project_version:
            raise ProjectRevisionTaskIntegrationError("revision plan root version is inconsistent")
        if not isinstance(revision_id, str) or not revision_id.strip():
            raise ProjectRevisionTaskIntegrationError("revision_id must not be empty")

        result = self._reconciliation.reconcile(old_graph, new_graph)
        invalidated = set(plan.invalidated_task_ids_from_targets)
        reconciled_invalidated = set(result.modified_task_ids) | set(result.dependency_changed_task_ids)
        if invalidated != reconciled_invalidated:
            raise ProjectRevisionTaskIntegrationError(
                "revision invalidation scope does not match task graph reconciliation"
            )

        preserved = set(result.evidence_preserved_task_ids)
        planned_preserved_tasks = {
            target.reference
            for target in plan.preserved
            if target.kind.value == "task"
        }
        if preserved != planned_preserved_tasks:
            raise ProjectRevisionTaskIntegrationError(
                "preserved task evidence does not match revision plan"
            )

        requires_replan = bool(
            result.modified_task_ids
            or result.dependency_changed_task_ids
            or result.added_task_ids
            or result.removed_task_ids
        )
        return ProjectRevisionTaskIntegration(
            revision_id=revision_id.strip(),
            base_project_version=plan.base_project_version,
            resulting_project_version=plan.resulting_project_version,
            reconciliation=result,
            invalidated_task_ids=tuple(sorted(invalidated)),
            regenerated_targets=plan.regenerated,
            reverified_targets=plan.reverified,
            preserved_task_ids=tuple(sorted(preserved)),
            requires_replan=requires_replan,
        )


@property
def _invalidated_task_ids_from_targets(self: RevisionPlan) -> tuple[str, ...]:
    return tuple(
        sorted(
            target.reference
            for target in self.invalidated
            if target.kind.value == "task"
        )
    )


RevisionPlan.invalidated_task_ids_from_targets = _invalidated_task_ids_from_targets
