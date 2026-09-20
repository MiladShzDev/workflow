from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from agent.domain.models import Task
from agent.domain.software_factory_project_lifecycle import (
    SoftwareFactoryProjectLifecycleResult,
)
from agent.domain.verification import VerificationEvidence


@dataclass(frozen=True, slots=True)
class SoftwareFactoryAcceptanceEvidenceResult:
    """Immutable evidence envelope admitted from an existing lifecycle result."""

    task: Task
    lifecycle: SoftwareFactoryProjectLifecycleResult
    evidence: tuple[VerificationEvidence, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(
            self.lifecycle, SoftwareFactoryProjectLifecycleResult
        ):
            raise ValueError(
                "lifecycle must be a SoftwareFactoryProjectLifecycleResult"
            )
        if self.lifecycle.task.id != self.task.id:
            raise ValueError("lifecycle task does not match task")
        if self.lifecycle.operation.state.identity.project_id != self.task.project_id:
            raise ValueError("lifecycle project does not match task")
        evidence = tuple(self.evidence)
        if any(not isinstance(item, VerificationEvidence) for item in evidence):
            raise ValueError(
                "evidence must contain VerificationEvidence"
            )
        object.__setattr__(self, "evidence", evidence)


class SoftwareFactoryAcceptanceEvidenceBoundary:
    """Adapt explicit lifecycle facts into the canonical verification evidence contract."""

    def compose(
        self,
        *,
        task: Task,
        lifecycle: SoftwareFactoryProjectLifecycleResult,
        operation_criteria: tuple[str, ...] = (),
        external_evidence: Iterable[VerificationEvidence] = (),
    ) -> SoftwareFactoryAcceptanceEvidenceResult:
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(
            lifecycle, SoftwareFactoryProjectLifecycleResult
        ):
            raise ValueError(
                "lifecycle must be a SoftwareFactoryProjectLifecycleResult"
            )
        if lifecycle.task.id != task.id:
            raise ValueError("lifecycle task does not match task")
        if lifecycle.operation.state.identity.project_id != task.project_id:
            raise ValueError("lifecycle project does not match task")
        if lifecycle.operation.state.identity.workspace_id != lifecycle.run.project.workspace_id:
            raise ValueError("lifecycle workspace does not match project")

        operation_criteria = tuple(operation_criteria)
        if len(set(operation_criteria)) != len(operation_criteria):
            raise ValueError("operation_criteria must not contain duplicates")
        unknown_operation_criteria = set(operation_criteria).difference(
            task.acceptance_criteria
        )
        if unknown_operation_criteria:
            raise ValueError("operation_criteria contains an unknown criterion")

        external = tuple(external_evidence)
        if any(not isinstance(item, VerificationEvidence) for item in external):
            raise ValueError(
                "external_evidence must contain VerificationEvidence"
            )

        operation_criterion_set = set(operation_criteria)
        external_criteria = tuple(item.criterion for item in external)
        if len(set(external_criteria)) != len(external_criteria):
            raise ValueError("external_evidence must not contain duplicate criteria")
        external_criterion_set = set(external_criteria)
        overlap = operation_criterion_set.intersection(external_criterion_set)
        if overlap:
            raise ValueError(
                "operation and external evidence must not cover the same criterion"
            )
        unknown_external = external_criterion_set.difference(task.acceptance_criteria)
        if unknown_external:
            raise ValueError("external_evidence contains an unknown criterion")

        operation = lifecycle.operation
        derived = {
            criterion: VerificationEvidence(
                criterion=criterion,
                satisfied=operation.action_result.success,
                source=f"project_lifecycle.{operation.operation.value}.result",
                detail=operation.action_result.message or (
                    "project lifecycle operation succeeded"
                    if operation.action_result.success
                    else "project lifecycle operation failed"
                ),
            )
            for criterion in operation_criteria
        }
        external_by_criterion = {item.criterion: item for item in external}

        ordered = tuple(
            derived.get(criterion) or external_by_criterion[criterion]
            for criterion in task.acceptance_criteria
            if criterion in derived or criterion in external_by_criterion
        )
        return SoftwareFactoryAcceptanceEvidenceResult(
            task=task,
            lifecycle=lifecycle,
            evidence=ordered,
        )
