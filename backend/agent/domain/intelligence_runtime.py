"""Replaceable runtime/provider seam for Phase 19 Intelligence.

This module separates the application-level Intelligence contract from any
runtime/provider implementation. A runtime receives only a validated
IntelligenceRequest and must return a bounded IntelligenceDecision. The
boundary owns no provider selection, credentials, Workspace, scheduling,
execution, persistence, or autonomous-loop authority.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent.domain.intelligence import (
    Intelligence,
    IntelligenceDecision,
    IntelligenceRequest,
)


@runtime_checkable
class IntelligenceRuntime(Protocol):
    """Replaceable runtime adapter behind the Intelligence contract."""

    def decide(self, *, request: IntelligenceRequest) -> IntelligenceDecision:
        ...


class IntelligenceRuntimeBoundary:
    """Fail-closed admission boundary for Intelligence runtime adapters."""

    @staticmethod
    def decide(
        *,
        runtime: IntelligenceRuntime,
        request: IntelligenceRequest,
    ) -> IntelligenceDecision:
        if not isinstance(request, IntelligenceRequest):
            raise ValueError("request must be an IntelligenceRequest")
        if not isinstance(runtime, IntelligenceRuntime):
            raise ValueError("runtime must implement IntelligenceRuntime")

        decision = runtime.decide(request=request)
        if not isinstance(decision, IntelligenceDecision):
            raise ValueError("intelligence runtime must return an IntelligenceDecision")

        validated = IntelligenceDecision(
            kind=decision.kind,
            proposal=decision.proposal,
            reason=decision.reason,
        )
        if validated.proposal is not None:
            if validated.proposal.request_id != request.request_id:
                raise ValueError(
                    "intelligence runtime proposal request_id does not match request"
                )
        return validated


class RuntimeIntelligenceAdapter:
    """Expose an assigned runtime as the canonical Intelligence contract."""

    def __init__(self, runtime: IntelligenceRuntime) -> None:
        if not isinstance(runtime, IntelligenceRuntime):
            raise ValueError("runtime must implement IntelligenceRuntime")
        self._runtime = runtime

    def decide(self, *, request: IntelligenceRequest) -> IntelligenceDecision:
        return IntelligenceRuntimeBoundary.decide(
            runtime=self._runtime,
            request=request,
        )

    @property
    def runtime(self) -> IntelligenceRuntime:
        """Return the assigned runtime without exposing routing or credentials."""
        return self._runtime


def validate_runtime_intelligence_adapter(
    adapter: RuntimeIntelligenceAdapter,
) -> Intelligence:
    """Validate that the runtime-backed adapter satisfies Intelligence."""
    if not isinstance(adapter, RuntimeIntelligenceAdapter):
        raise ValueError("adapter must be a RuntimeIntelligenceAdapter")
    if not isinstance(adapter, Intelligence):
        raise ValueError("adapter must implement Intelligence")
    return adapter
