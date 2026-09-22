"""Bounded execute -> diagnose -> recover -> re-execute orchestration.

This boundary composes existing execution, lifecycle, diagnosis, recovery, and
verification contracts. It owns the loop only; providers and workspace mutation
remain behind injected callbacks.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from agent.domain.autonomous_runtime import (
    AutonomousRuntimeIntegration,
    AutonomousRuntimeIntegrationResult,
)
from agent.domain.models import Task
from agent.domain.recovery import RecoveryBudgetConsumption, RecoveryPolicy
from agent.domain.verification import VerificationEvidence
from agent.providers.orchestration import ProviderOrchestrationResult, ProviderOrchestrationStatus


@dataclass(frozen=True, slots=True)
class RepairAttempt:
    index: int
    execution: ProviderOrchestrationResult
    lifecycle: AutonomousRuntimeIntegrationResult


@dataclass(frozen=True, slots=True)
class AutonomousRepairResult:
    attempts: tuple[RepairAttempt, ...]
    terminal: AutonomousRuntimeIntegrationResult

    @property
    def completed(self) -> bool:
        return (
            self.terminal.execution.status is ProviderOrchestrationStatus.COMPLETED
            and self.terminal.lifecycle.verification is not None
            and self.terminal.lifecycle.verification.status.value == "verified"
        )


class AutonomousRepairOrchestrator:
    """Run a bounded execution/recovery loop without owning side effects."""

    def __init__(
        self,
        *,
        runtime: AutonomousRuntimeIntegration | None = None,
        policy: RecoveryPolicy | None = None,
    ) -> None:
        self._runtime = runtime or AutonomousRuntimeIntegration()
        self._policy = policy or RecoveryPolicy()

    def run(
        self,
        *,
        task: Task,
        execute_attempt: Callable[[int, str | None], ProviderOrchestrationResult],
        verify: Callable[[Task, ProviderOrchestrationResult], tuple[VerificationEvidence, ...]],
        replan: Callable[[Task, int, str], None] | None = None,
    ) -> AutonomousRepairResult:
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not callable(execute_attempt):
            raise ValueError("execute_attempt must be callable")
        if not callable(verify):
            raise ValueError("verify must be callable")
        if replan is not None and not callable(replan):
            raise ValueError("replan must be callable")

        budget = RecoveryBudgetConsumption()
        attempts: list[RepairAttempt] = []
        diagnosis_context: str | None = None

        for index in range(self._policy.max_recovery_attempts + 1):
            execution = execute_attempt(index, diagnosis_context)
            if not isinstance(execution, ProviderOrchestrationResult):
                raise ValueError("execute_attempt must return ProviderOrchestrationResult")
            if execution.task_id != task.id:
                raise ValueError("execution.task_id must match task.id")

            evidence = None
            if execution.status is ProviderOrchestrationStatus.COMPLETED:
                evidence = verify(task, execution)
                if not isinstance(evidence, tuple):
                    evidence = tuple(evidence)
                evidence = tuple(evidence)

            next_attempt_index = index + 1 if execution.status is not ProviderOrchestrationStatus.COMPLETED else None
            replan_attempt = budget.replan_attempts + 1 if execution.status is not ProviderOrchestrationStatus.COMPLETED else None

            lifecycle = self._runtime.evaluate(
                task=task,
                execution=execution,
                verification_evidence=evidence,
                recovery_budget=budget,
                recovery_policy=self._policy,
                next_attempt_index=next_attempt_index,
                replan_attempt=replan_attempt,
            )
            attempt = RepairAttempt(index=index, execution=execution, lifecycle=lifecycle)
            attempts.append(attempt)

            strategy = lifecycle.lifecycle.integration.strategy
            if strategy.value == "none":
                return AutonomousRepairResult(tuple(attempts), lifecycle)
            if strategy.value == "blocked":
                return AutonomousRepairResult(tuple(attempts), lifecycle)

            budget = lifecycle.lifecycle.recovery.budget_consumption
            diagnosis_context = lifecycle.lifecycle.diagnosis.reason

            if strategy.value == "replan":
                if replan is None:
                    return AutonomousRepairResult(tuple(attempts), lifecycle)
                replan(task, lifecycle.lifecycle.integration.replan.replan_attempt, diagnosis_context)

        raise RuntimeError("autonomous repair recovery loop exceeded its bound")
