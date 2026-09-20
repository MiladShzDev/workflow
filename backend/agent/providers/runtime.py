from __future__ import annotations

import hashlib
from typing import Any, Protocol

from agent.domain.models import Task
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.orchestration import (
    ProviderBudgetConsumption,
    ProviderOrchestrationPolicy,
    ProviderOrchestrationResult,
    ProviderOrchestrationStatus,
    ProviderRoutingCoordinator,
    ProviderRoutingOutcome,
    ProviderResult,
    ProviderSessionManager,
    ProviderSessionState,
)
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import RoutingPolicy, TaskRoutingRequirements


class ProviderExecutionBridge(Protocol):
    async def execute(self, provider_name: str, prompt: str, request_id: str) -> dict[str, Any]: ...

    async def cancel(self, request_id: str) -> bool: ...


class ProviderRuntimeCoordinator:
    """Execute one routed provider session through the existing ProviderBridge.

    This adapter owns only the bounded session lifecycle. It does not route,
    retry, fan out, mutate TaskGraph/Workspace, inspect credentials, or bypass
    ProviderBridge's existing execution and response pipeline.
    """

    async def execute(
        self,
        *,
        outcome: ProviderRoutingOutcome,
        prompt: str,
        bridge: ProviderExecutionBridge,
    ) -> ProviderOrchestrationResult:
        if not isinstance(outcome, ProviderRoutingOutcome):
            raise ValueError("outcome must be a ProviderRoutingOutcome")
        if not isinstance(prompt, str):
            raise ValueError("prompt must be a string")

        session = outcome.session
        manager = outcome.session_manager
        if session is None or manager is None:
            return ProviderOrchestrationResult(
                status=ProviderOrchestrationStatus.BLOCKED,
                request_id=outcome.request_id,
                task_id=outcome.task_id,
                selected_provider_id=None,
                attempts=(),
                terminal_reason=outcome.routing_decision.blocked_reason or "routing_blocked",
                budget_consumption=ProviderBudgetConsumption(),
            )

        manager.start_session(session.session_id)
        manager.mark_active(session.session_id)
        try:
            response = await bridge.execute(session.provider_id, prompt, outcome.request_id)
        except Exception:
            evidence = manager.fail_session(session.session_id, "provider_execution_failed")
            return ProviderOrchestrationResult(
                status=ProviderOrchestrationStatus.FAILED,
                request_id=outcome.request_id,
                task_id=outcome.task_id,
                selected_provider_id=session.provider_id,
                attempts=(evidence,),
                terminal_reason=evidence.terminal_reason,
                budget_consumption=evidence.budget_consumed,
            )

        if not isinstance(response, dict) or response.get("success") is not True:
            evidence = manager.fail_session(session.session_id, "provider_execution_failed")
            return ProviderOrchestrationResult(
                status=ProviderOrchestrationStatus.FAILED,
                request_id=outcome.request_id,
                task_id=outcome.task_id,
                selected_provider_id=session.provider_id,
                attempts=(evidence,),
                terminal_reason=evidence.terminal_reason,
                budget_consumption=evidence.budget_consumed,
                response=None,
            )

        result_id = _result_id(outcome.request_id, outcome.task_id, session.provider_id, response)
        evidence = manager.complete_session(
            session.session_id,
            ProviderResult(
                request_id=outcome.request_id,
                task_id=outcome.task_id,
                provider_id=session.provider_id,
                result_id=result_id,
            ),
        )
        return ProviderOrchestrationResult(
            status=ProviderOrchestrationStatus.COMPLETED,
            request_id=outcome.request_id,
            task_id=outcome.task_id,
            selected_provider_id=session.provider_id,
            attempts=(evidence,),
            terminal_reason=evidence.terminal_reason,
            budget_consumption=evidence.budget_consumed,
            response=response,
        )

    async def execute_with_failover(
        self,
        *,
        outcome: ProviderRoutingOutcome,
        task: Task,
        requirements: TaskRoutingRequirements,
        registry: ProviderRegistry,
        profiles: dict[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        prompt: str,
        bridge: ProviderExecutionBridge,
        orchestration_policy: ProviderOrchestrationPolicy | None = None,
        routing_policy: RoutingPolicy | None = None,
        now=None,
    ) -> ProviderOrchestrationResult:
        """Execute a task with explicitly bounded provider failover.

        Each attempt is a fresh routed session. Failover occurs only after a
        terminal FAILED attempt, excludes every previously attempted provider,
        and is stopped by the explicit attempt/failover budgets. This method
        does not select providers itself and does not retry cancelled, blocked,
        or completed outcomes.
        """
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(requirements, TaskRoutingRequirements):
            raise ValueError("requirements must be TaskRoutingRequirements")
        if requirements.task_id != task.id:
            raise ValueError("routing requirements task_id must match task.id")

        policy = (
            orchestration_policy
            or (
                outcome.session_manager.policy
                if outcome.session_manager is not None
                else ProviderOrchestrationPolicy()
            )
        )
        routing_coordinator = ProviderRoutingCoordinator()
        initial_result = await self.execute(
            outcome=outcome,
            prompt=prompt,
            bridge=bridge,
        )
        attempts = list(initial_result.attempts)
        attempted_provider_ids = {
            evidence.provider_id for evidence in attempts
        }

        if not attempts:
            return initial_result

        current_status = (
            ProviderOrchestrationStatus.COMPLETED
            if attempts[-1].terminal_state is ProviderSessionState.COMPLETED
            else (
                ProviderOrchestrationStatus.CANCELLED
                if attempts[-1].terminal_state is ProviderSessionState.CANCELLED
                else ProviderOrchestrationStatus.FAILED
            )
        )

        failover_transitions = 0
        if current_status in {
            ProviderOrchestrationStatus.COMPLETED,
            ProviderOrchestrationStatus.CANCELLED,
        }:
            return initial_result

        while current_status is ProviderOrchestrationStatus.FAILED:
            if len(attempts) >= policy.max_provider_attempts:
                return self._aggregate_result(
                    status=ProviderOrchestrationStatus.FAILED,
                    request_id=outcome.request_id,
                    task_id=task.id,
                    selected_provider_id=None,
                    attempts=attempts,
                    terminal_reason="provider_attempt_budget_exhausted",
                    failover_transitions=failover_transitions,
                    response=None,
                )
            if failover_transitions >= policy.max_failover_transitions:
                return self._aggregate_result(
                    status=ProviderOrchestrationStatus.FAILED,
                    request_id=outcome.request_id,
                    task_id=task.id,
                    selected_provider_id=None,
                    attempts=attempts,
                    terminal_reason="provider_failover_budget_exhausted",
                    failover_transitions=failover_transitions,
                )

            next_attempt_index = len(attempts)
            failover_transitions += 1
            next_outcome = routing_coordinator.route_and_create_session(
                request_id=outcome.request_id,
                task=task,
                requirements=requirements,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                orchestration_policy=policy,
                routing_policy=routing_policy,
                now=now,
                excluded_provider_ids=frozenset(attempted_provider_ids),
                attempt_index=next_attempt_index,
            )
            if next_outcome.session is None:
                return self._aggregate_result(
                    status=ProviderOrchestrationStatus.BLOCKED,
                    request_id=outcome.request_id,
                    task_id=task.id,
                    selected_provider_id=None,
                    attempts=attempts,
                    terminal_reason=(
                        next_outcome.routing_decision.blocked_reason
                        or "no_eligible_provider"
                    ),
                    failover_transitions=failover_transitions,
                    response=None,
                )

            next_result = await self.execute(
                outcome=next_outcome,
                prompt=prompt,
                bridge=bridge,
            )
            attempts.extend(next_result.attempts)
            attempted_provider_ids.update(
                evidence.provider_id for evidence in next_result.attempts
            )
            current_status = next_result.status

            if current_status is ProviderOrchestrationStatus.COMPLETED:
                return self._aggregate_result(
                    status=current_status,
                    request_id=outcome.request_id,
                    task_id=task.id,
                    selected_provider_id=next_outcome.session.provider_id,
                    attempts=attempts,
                    terminal_reason=next_result.terminal_reason,
                    failover_transitions=failover_transitions,
                    response=next_result.response,
                )
            if current_status is ProviderOrchestrationStatus.CANCELLED:
                return self._aggregate_result(
                    status=current_status,
                    request_id=outcome.request_id,
                    task_id=task.id,
                    selected_provider_id=next_outcome.session.provider_id,
                    attempts=attempts,
                    terminal_reason=next_result.terminal_reason,
                    failover_transitions=failover_transitions,
                )

        return self._aggregate_result(
            status=current_status,
            request_id=outcome.request_id,
            task_id=task.id,
            selected_provider_id=attempts[-1].provider_id,
            attempts=attempts,
            terminal_reason=attempts[-1].terminal_reason,
            failover_transitions=failover_transitions,
            response=None,
        )

    @staticmethod
    def _aggregate_result(
        *,
        status: ProviderOrchestrationStatus,
        request_id: str,
        task_id: str,
        selected_provider_id: str | None,
        attempts: list,
        terminal_reason: str,
        failover_transitions: int,
        response: dict | None = None,
    ) -> ProviderOrchestrationResult:
        return ProviderOrchestrationResult(
            status=status,
            request_id=request_id,
            task_id=task_id,
            selected_provider_id=selected_provider_id,
            attempts=tuple(attempts),
            terminal_reason=terminal_reason,
            budget_consumption=ProviderBudgetConsumption(
                attempts=len(attempts),
                failover_transitions=failover_transitions,
            ),
            response=response,
        )

    async def cancel(
        self,
        *,
        outcome: ProviderRoutingOutcome,
        bridge: ProviderExecutionBridge,
        reason: str = "cancelled_by_request",
    ) -> ProviderOrchestrationResult:
        if not isinstance(outcome, ProviderRoutingOutcome):
            raise ValueError("outcome must be a ProviderRoutingOutcome")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be a non-empty string")

        session = outcome.session
        manager = outcome.session_manager
        if session is None or manager is None:
            return ProviderOrchestrationResult(
                status=ProviderOrchestrationStatus.BLOCKED,
                request_id=outcome.request_id,
                task_id=outcome.task_id,
                selected_provider_id=None,
                attempts=(),
                terminal_reason=outcome.routing_decision.blocked_reason or "routing_blocked",
                budget_consumption=ProviderBudgetConsumption(),
            )

        current = manager.get_session(session.session_id)
        if current.state is not ProviderSessionState.ACTIVE:
            raise ValueError("session must be active before cancellation")

        cancellation_succeeded = await bridge.cancel(outcome.request_id)
        if cancellation_succeeded is not True:
            return ProviderOrchestrationResult(
                status=ProviderOrchestrationStatus.FAILED,
                request_id=outcome.request_id,
                task_id=outcome.task_id,
                selected_provider_id=session.provider_id,
                attempts=(),
                terminal_reason="provider_cancellation_failed",
                budget_consumption=ProviderBudgetConsumption(),
            )

        evidence = manager.cancel_session(session.session_id, reason.strip())
        return ProviderOrchestrationResult(
            status=ProviderOrchestrationStatus.CANCELLED,
            request_id=outcome.request_id,
            task_id=outcome.task_id,
            selected_provider_id=session.provider_id,
            attempts=(evidence,),
            terminal_reason=evidence.terminal_reason,
            budget_consumption=evidence.budget_consumed,
        )


def _result_id(request_id: str, task_id: str, provider_id: str, response: dict[str, Any]) -> str:
    material = f"{request_id}\x00{task_id}\x00{provider_id}\x00{repr(response)}"
    return "provider-result-" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:24]
