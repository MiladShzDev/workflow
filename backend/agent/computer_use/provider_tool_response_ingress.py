"""Admission-only Provider response ingress for ADR-080 CU-B.

This service connects a trusted wire decoder to Request/Session admission. It
never dispatches a Tool or treats Provider output as execution evidence.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from agent.computer_use.provider_tool_adapter import (
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_admission import ProviderToolAdmission
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_intent import (
    ProviderToolIntent,
    ProviderToolIntentError,
)
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry
from agent.computer_use.provider_tool_request_admission import (
    ProviderToolRequestAdmissionService,
)
from agent.computer_use.provider_tool_response_adapter import (
    ProviderToolResponseAdapter,
    ProviderToolResponseAdapterError,
    ProviderToolResponseContext,
)


class ProviderToolResponseIngressError(ValueError):
    """Provider response cannot cross the trusted Request-bound admission seam."""


@dataclass(frozen=True, slots=True)
class ProviderToolResponseAdmission:
    """In-memory correlation of a decoded call and its durable admission receipt."""

    call: ProviderToolCall
    admission: ProviderToolAdmission
    intent: ProviderToolIntent | None = None


class ProviderToolResponseIngress:
    """Decode and admit at most one call; intentionally has no dispatch method."""

    def __init__(
        self,
        *,
        adapter: ProviderToolResponseAdapter,
        request_admission: ProviderToolRequestAdmissionService,
    ) -> None:
        if not isinstance(getattr(adapter, "adapter_id", None), str):
            raise TypeError("adapter must expose a trusted adapter_id")
        if not callable(getattr(adapter, "parse_tool_calls", None)):
            raise TypeError("adapter must implement parse_tool_calls")
        if not isinstance(request_admission, ProviderToolRequestAdmissionService):
            raise TypeError(
                "request_admission must be a ProviderToolRequestAdmissionService"
            )
        self._adapter = adapter
        self._request_admission = request_admission

    @property
    def adapter_id(self) -> str:
        """Stable decoder identity for the paired request/response transport."""
        return self._adapter.adapter_id

    def admit_response(
        self,
        *,
        response: Mapping[str, Any],
        context: ProviderToolResponseContext,
        capabilities: SessionBoundProviderToolCapabilities,
        session_snapshot: Mapping[str, Any],
        task_prompt_sha256: str,
        task_projection_sha256: str,
        schema_registry: ProviderToolSchemaRegistry,
    ) -> ProviderToolResponseAdmission | None:
        """Return None for text-only responses; otherwise durably admit one call."""
        if not isinstance(context, ProviderToolResponseContext):
            raise TypeError("context must be ProviderToolResponseContext")
        if not isinstance(capabilities, SessionBoundProviderToolCapabilities):
            raise TypeError(
                "capabilities must be SessionBoundProviderToolCapabilities"
            )
        if not isinstance(session_snapshot, Mapping):
            raise TypeError("session_snapshot must be a trusted Session mapping")
        if not isinstance(schema_registry, ProviderToolSchemaRegistry):
            raise TypeError("schema_registry must be the trusted Tool schema registry")
        if (
            context.session_id != capabilities.session_id
            or self._adapter.adapter_id != capabilities.adapter_id
        ):
            raise ProviderToolResponseIngressError(
                "Provider response decoder and capability lease binding mismatch"
            )
        try:
            capabilities.assert_current_session(session_snapshot)
        except ValueError as exc:
            raise ProviderToolResponseIngressError(
                "Provider Tool intent Session does not match the active capability lease"
            ) from exc
        if (
            session_snapshot.get("active_iteration_id") != context.iteration_id
            or session_snapshot.get("active_provider_interaction_id") != context.provider_interaction_id
            or session_snapshot.get("active_tool_call_id") is not None
        ):
            raise ProviderToolResponseIngressError(
                "Provider Tool response context is not the active Session interaction"
            )
        try:
            calls = self._adapter.parse_tool_calls(
                response=response,
                context=context,
            )
        except ProviderToolResponseAdapterError as exc:
            raise ProviderToolResponseIngressError(
                "Provider response failed strict Tool-call decoding"
            ) from exc
        if not isinstance(calls, tuple) or len(calls) > 1:
            raise ProviderToolResponseIngressError(
                "Provider response adapter returned an invalid Tool-call collection"
            )
        if not calls:
            return None
        call = calls[0]
        if not isinstance(call, ProviderToolCall):
            raise ProviderToolResponseIngressError(
                "Provider response adapter returned an unvalidated Tool Call"
            )
        try:
            definition = schema_registry.resolve(call.tool_name)
            schema_registry.validate_call(call)
            origin = getattr(self._adapter, "intent_origin", "native_provider")
            intent = ProviderToolIntent.from_native_call(
                call=call,
                session=session_snapshot,
                task_prompt_sha256=task_prompt_sha256,
                task_projection_sha256=task_projection_sha256,
                tool_definition=definition,
                origin=origin,
            )
            receipt = self._request_admission.admit(
                call=intent.call,
                capabilities=capabilities,
            )
        except (ProviderToolIntentError, TypeError, ValueError, RuntimeError) as exc:
            raise ProviderToolResponseIngressError(
                "Provider Tool intent provenance or Request/Session admission was rejected"
            ) from exc
        return ProviderToolResponseAdmission(
            call=intent.call, admission=receipt, intent=intent,
        )
