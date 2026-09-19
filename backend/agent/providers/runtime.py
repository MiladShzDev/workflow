from __future__ import annotations

import hashlib
from typing import Any, Protocol

from agent.providers.orchestration import (
    ProviderBudgetConsumption,
    ProviderOrchestrationResult,
    ProviderOrchestrationStatus,
    ProviderRoutingOutcome,
    ProviderResult,
    ProviderSessionManager,
    ProviderSessionState,
)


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
