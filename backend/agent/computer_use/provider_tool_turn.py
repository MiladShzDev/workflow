"""Typed Provider transport and response-ingress context for ADR-080 CU-B."""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Mapping

from agent.computer_use.provider_tool_adapter import SessionBoundProviderToolCapabilities
from agent.computer_use.provider_tool_adapter_bindings import ProviderToolAdapterRegistry
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry
from agent.computer_use.provider_tool_response_adapter import ProviderToolResponseContext
from agent.computer_use.provider_tool_response_ingress import ProviderToolResponseAdmission, ProviderToolResponseIngress
from agent.computer_use.session_store import ComputerUseSessionStore


class ProviderToolTurnError(ValueError):
    """A Provider turn cannot cross its trusted transport/ingress boundary."""


@dataclass(frozen=True, slots=True)
class ProviderToolTransportRequest:
    """Provider-facing declarations bound to one negotiated Session."""
    adapter_id: str
    model_id: str
    tool_declarations: tuple[dict[str, Any], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.adapter_id, str) or not self.adapter_id:
            raise ProviderToolTurnError("Provider Tool transport adapter identity is invalid")
        if not isinstance(self.model_id, str) or not self.model_id.strip():
            raise ProviderToolTurnError("Provider Tool transport model identity is invalid")
        if not isinstance(self.tool_declarations, tuple) or not self.tool_declarations:
            raise ProviderToolTurnError("Provider Tool transport requires non-empty declarations")
        if any(not isinstance(item, dict) for item in self.tool_declarations):
            raise ProviderToolTurnError("Provider Tool declarations must be objects")

    def to_wire(self) -> dict[str, Any]:
        return {
            "adapter_id": self.adapter_id,
            "model_id": self.model_id,
            "tool_declarations": deepcopy(self.tool_declarations),
        }


class ProviderToolTurnContext:
    """Bind request projection and response admission to one active Provider turn."""
    def __init__(
        self, *, capabilities: SessionBoundProviderToolCapabilities,
        response_context: ProviderToolResponseContext,
        session_store: ComputerUseSessionStore,
        adapter_registry: ProviderToolAdapterRegistry,
        schema_registry: ProviderToolSchemaRegistry,
        response_ingress: ProviderToolResponseIngress,
    ) -> None:
        if not isinstance(capabilities, SessionBoundProviderToolCapabilities):
            raise TypeError("capabilities must be SessionBoundProviderToolCapabilities")
        if not isinstance(response_context, ProviderToolResponseContext):
            raise TypeError("response_context must be ProviderToolResponseContext")
        if not isinstance(session_store, ComputerUseSessionStore):
            raise TypeError("session_store must be a ComputerUseSessionStore")
        if not isinstance(adapter_registry, ProviderToolAdapterRegistry):
            raise TypeError("adapter_registry must be a ProviderToolAdapterRegistry")
        if not isinstance(schema_registry, ProviderToolSchemaRegistry):
            raise TypeError("schema_registry must be a ProviderToolSchemaRegistry")
        if not isinstance(response_ingress, ProviderToolResponseIngress):
            raise TypeError("response_ingress must be a ProviderToolResponseIngress")
        if response_context.session_id != capabilities.session_id or response_ingress.adapter_id != capabilities.adapter_id:
            raise ProviderToolTurnError("Provider Tool turn correlation or decoder binding mismatch")
        self._capabilities = capabilities
        self._response_context = response_context
        self._session_store = session_store
        self._adapter_registry = adapter_registry
        self._schema_registry = schema_registry
        self._response_ingress = response_ingress

    @property
    def adapter_id(self) -> str:
        return self._capabilities.adapter_id

    def _current_session(self) -> dict[str, Any]:
        try:
            session = self._session_store.get(self._capabilities.session_id)
        except (OSError, ValueError) as exc:
            raise ProviderToolTurnError("Provider Tool Session is unavailable") from exc
        if not isinstance(session, dict):
            raise ProviderToolTurnError("Provider Tool Session does not exist")
        try:
            self._capabilities.assert_current_session(session)
        except ValueError as exc:
            raise ProviderToolTurnError("Provider Tool capability lease is stale") from exc
        if (
            session.get("active_iteration_id") != self._response_context.iteration_id
            or session.get("active_provider_interaction_id") != self._response_context.provider_interaction_id
            or session.get("active_tool_call_id") is not None
        ):
            raise ProviderToolTurnError("Provider Tool turn correlation is no longer active")
        return session

    def build_transport_request(self) -> ProviderToolTransportRequest:
        self._current_session()
        try:
            binding = self._adapter_registry.resolve_for_capabilities(self._capabilities)
            declarations = binding.request_adapter.build_tool_declarations(
                capabilities=self._capabilities, registry=self._schema_registry,
            )
        except (TypeError, ValueError) as exc:
            raise ProviderToolTurnError("Provider Tool request projection failed closed") from exc
        if not declarations:
            raise ProviderToolTurnError("No Provider Tools were negotiated for this Session")
        return ProviderToolTransportRequest(
            adapter_id=binding.adapter_id, model_id=self._capabilities.model_id,
            tool_declarations=tuple(deepcopy(item) for item in declarations),
        )

    def admit_response(self, response: Mapping[str, Any]) -> ProviderToolResponseAdmission | None:
        if not isinstance(response, Mapping):
            raise ProviderToolTurnError("Provider Tool response must be a JSON object")
        self._current_session()
        try:
            return self._response_ingress.admit_response(
                response=response, context=self._response_context,
                capabilities=self._capabilities,
            )
        except (TypeError, ValueError, RuntimeError) as exc:
            raise ProviderToolTurnError("Provider Tool response admission failed closed") from exc
