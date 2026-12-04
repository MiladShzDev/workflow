"""Request-bound admission composition for ADR-080 CU-B.

This boundary serializes Request cancellation against durable Session Tool-call
admission. It deliberately stops before dispatch, Operation creation or Action
authorization.
"""
from __future__ import annotations

from typing import Any

from agent.computer_use.provider_tool_adapter import (
    SessionBoundMediatorToolCapabilities,
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_admission import (
    ProviderToolAdmission,
    ProviderToolAdmissionError,
    ProviderToolAdmissionService,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.core.request_state import RequestStateManager


class ProviderToolRequestAdmissionError(ValueError):
    """A Provider Tool Call is not bound to an active Computer Use Request."""


class ProviderToolRequestAdmissionService:
    """Compose Request cancellation fencing with durable Session admission."""

    def __init__(
        self,
        *,
        request_state_manager: RequestStateManager,
        session_store: ComputerUseSessionStore,
        admission_service: ProviderToolAdmissionService,
    ) -> None:
        if not isinstance(request_state_manager, RequestStateManager):
            raise TypeError("request_state_manager must be a RequestStateManager")
        if not isinstance(session_store, ComputerUseSessionStore):
            raise TypeError("session_store must be a ComputerUseSessionStore")
        if not isinstance(admission_service, ProviderToolAdmissionService):
            raise TypeError("admission_service must be a ProviderToolAdmissionService")
        self._request_state_manager = request_state_manager
        self._session_store = session_store
        self._admission_service = admission_service

    def admit(
        self,
        *,
        call: ProviderToolCall,
        capabilities: SessionBoundProviderToolCapabilities | SessionBoundMediatorToolCapabilities,
    ) -> ProviderToolAdmission:
        """Admit only while the exact owning Request remains active.

        RequestStateManager holds its cancellation/admission lock until the
        SessionStore revision/CAS event has been committed or rejected.
        """
        if not isinstance(call, ProviderToolCall):
            raise TypeError("call must be a validated ProviderToolCall")
        if not isinstance(capabilities, (SessionBoundProviderToolCapabilities, SessionBoundMediatorToolCapabilities)):
            raise TypeError("capabilities must be a Session-bound Provider or mediator Tool lease")
        try:
            session = self._session_store.get(call.session_id)
        except (OSError, ValueError) as exc:
            raise ProviderToolRequestAdmissionError(
                "Provider Tool Session is unavailable"
            ) from exc
        if not isinstance(session, dict):
            raise ProviderToolRequestAdmissionError(
                "Provider Tool Session does not exist"
            )

        binding = {
            "request_id": session.get("request_id"),
            "conversation_id": session.get("conversation_id"),
            "provider_id": session.get("provider_id"),
            "model_id": session.get("model_id"),
            "provider_fingerprint": session.get("provider_fingerprint"),
        }
        if any(not isinstance(value, str) or not value.strip() for value in binding.values()):
            raise ProviderToolRequestAdmissionError(
                "Provider Tool Session identity is incomplete"
            )
        if capabilities.session_id != call.session_id:
            raise ProviderToolRequestAdmissionError(
                "Negotiated capabilities belong to another Session"
            )

        def commit(_request_state: dict[str, Any]) -> ProviderToolAdmission:
            try:
                return self._admission_service.admit(
                    call=call,
                    capabilities=capabilities,
                )
            except ProviderToolAdmissionError as exc:
                raise ProviderToolRequestAdmissionError(
                    "Provider Tool Session admission was rejected"
                ) from exc

        try:
            return self._request_state_manager.run_computer_use_tool_admission(
                binding["request_id"],
                session_binding=binding,
                admission=commit,
            )
        except (RuntimeError, ValueError) as exc:
            raise ProviderToolRequestAdmissionError(
                "Owning Request is not eligible for Provider Tool admission"
            ) from exc
