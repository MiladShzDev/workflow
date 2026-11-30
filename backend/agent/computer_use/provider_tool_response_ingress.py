"""Admission-only Provider response ingress for ADR-080 CU-B.

This service connects a trusted wire decoder to Request/Session admission. It
never dispatches a Tool or treats Provider output as execution evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from agent.computer_use.provider_tool_adapter import SessionBoundProviderToolCapabilities
from agent.computer_use.provider_tool_admission import ProviderToolAdmission
from agent.computer_use.provider_tool_contract import ProviderToolCall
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
    ) -> ProviderToolResponseAdmission | None:
        """Return None for text-only responses; otherwise durably admit one call."""
        if not isinstance(context, ProviderToolResponseContext):
            raise TypeError("context must be ProviderToolResponseContext")
        if not isinstance(capabilities, SessionBoundProviderToolCapabilities):
            raise TypeError(
                "capabilities must be SessionBoundProviderToolCapabilities"
            )
        if (
            context.session_id != capabilities.session_id
            or self._adapter.adapter_id != capabilities.adapter_id
        ):
            raise ProviderToolResponseIngressError(
                "Provider response decoder and capability lease binding mismatch"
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
            receipt = self._request_admission.admit(
                call=call,
                capabilities=capabilities,
            )
        except (TypeError, ValueError, RuntimeError) as exc:
            raise ProviderToolResponseIngressError(
                "Provider Tool Call was not admitted by the active Request/Session"
            ) from exc
        return ProviderToolResponseAdmission(call=call, admission=receipt)
