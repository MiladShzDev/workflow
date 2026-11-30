"""Session-bound Provider Tool admission for ADR-080 CU-B.

Admission validates and durably records one untrusted Provider Tool Call. It does
not invoke tools, create Operations, authorize Actions, or access the Workspace.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from typing import Any

from agent.computer_use.provider_tool_adapter import (
    ProviderToolAdapterError,
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_contract import (
    ProviderToolCall,
    ProviderToolContractError,
)
from agent.computer_use.provider_tool_registry import (
    ProviderToolNotRegistered,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.session_domain import (
    SessionConflict,
    canonical_json,
)
from agent.computer_use.session_store import (
    ComputerUseSessionStore,
    SessionNotFound,
)


class ProviderToolAdmissionError(ValueError):
    """A Provider Tool Call is not eligible for durable Session admission."""


@dataclass(frozen=True, slots=True)
class ProviderToolAdmission:
    """Immutable receipt for a durable admission event; never an execution handle."""

    session_id: str
    session_revision: int
    tool_call_id: str
    event_id: str
    event_sequence: int
    call_sha256: str


def _backend_idempotency_key(call: ProviderToolCall) -> str:
    identity = (
        call.session_id,
        call.iteration_id,
        call.provider_interaction_id,
        call.tool_call_id,
    )
    digest = hashlib.sha256(canonical_json(identity)).hexdigest()
    return f"tc:{digest}"


class ProviderToolAdmissionService:
    """Validate Provider calls against trusted capabilities and persist via Session CAS."""

    def __init__(
        self,
        *,
        session_store: ComputerUseSessionStore,
        registry: ProviderToolSchemaRegistry,
    ) -> None:
        if not isinstance(session_store, ComputerUseSessionStore):
            raise TypeError("session_store must be a ComputerUseSessionStore")
        if not isinstance(registry, ProviderToolSchemaRegistry):
            raise TypeError("registry must be a ProviderToolSchemaRegistry")
        self._session_store = session_store
        self._registry = registry

    def admit(
        self,
        *,
        call: ProviderToolCall,
        capabilities: SessionBoundProviderToolCapabilities,
    ) -> ProviderToolAdmission:
        """Atomically admit one call against the exact negotiated Session revision.

        A duplicate exact call returns its original durable admission receipt. A
        changed payload reusing the same opaque Tool Call ID is rejected.
        """
        if not isinstance(call, ProviderToolCall):
            raise TypeError("call must be a validated ProviderToolCall")
        if not isinstance(capabilities, SessionBoundProviderToolCapabilities):
            raise TypeError(
                "capabilities must be SessionBoundProviderToolCapabilities"
            )
        if capabilities.session_id != call.session_id:
            raise ProviderToolAdmissionError(
                "Negotiated capabilities belong to another Session"
            )

        try:
            self._registry.validate_call(call)
        except (ProviderToolContractError, ProviderToolNotRegistered) as exc:
            raise ProviderToolAdmissionError("Provider Tool call violates the trusted schema registry") from exc

        if call.idempotency_key != _backend_idempotency_key(call):
            raise ProviderToolAdmissionError("Provider Tool idempotency key is not Backend-canonical")

        envelope = call.to_dict()
        call_digest = hashlib.sha256(canonical_json(envelope)).hexdigest()
        payload = {
            "iteration_id": call.iteration_id,
            "provider_interaction_id": call.provider_interaction_id,
            "tool_call_id": call.tool_call_id,
            "tool_name": call.tool_name,
            "schema_version": envelope["schema_version"],
            "call_sha256": call_digest,
        }
        idempotency_key = _backend_idempotency_key(call)

        try:
            prior_events = self._session_store.list_events(call.session_id)
        except (SessionNotFound, ValueError) as exc:
            raise ProviderToolAdmissionError("Provider Tool Session event ledger is unavailable") from exc

        for event in prior_events:
            if event.get("event_type") != "ToolCallAdmitted":
                continue
            prior_payload = event.get("payload")
            if not isinstance(prior_payload, dict):
                continue
            if prior_payload.get("tool_call_id") != call.tool_call_id:
                continue
            if (
                event.get("idempotency_key") != idempotency_key
                or prior_payload != payload
            ):
                raise ProviderToolAdmissionError(
                    "Tool Call identity was already used with a different admission envelope"
                )
            return self._receipt(call, event, call_digest)

        session = self._session_store.get(call.session_id)
        if session is None:
            raise ProviderToolAdmissionError("Provider Tool Session does not exist")
        if capabilities.session_id != call.session_id:
            raise ProviderToolAdmissionError("Negotiated capabilities belong to another Session")
        try:
            capabilities.assert_current_session(session)
        except ProviderToolAdapterError as exc:
            raise ProviderToolAdmissionError(
                "Negotiated Provider Tool capabilities are stale or Session-ineligible"
            ) from exc

        if call.tool_name not in capabilities.negotiated.advertised_tool_names:
            raise ProviderToolAdmissionError("Provider Tool was not negotiated for this Session")
        if session.get("active_iteration_id") != call.iteration_id:
            raise ProviderToolAdmissionError("Provider Tool call does not match the active iteration")
        if session.get("active_provider_interaction_id") != call.provider_interaction_id:
            raise ProviderToolAdmissionError("Provider Tool call does not match the active Provider interaction")
        if session.get("active_tool_call_id") is not None:
            raise ProviderToolAdmissionError("Another Provider Tool call is already active")

        try:
            recorded = self._session_store.record_event(
                call.session_id,
                expected_revision=capabilities.session_revision,
                event_type="ToolCallAdmitted",
                payload=payload,
                idempotency_key=idempotency_key,
            )
        except (SessionConflict, SessionNotFound, ValueError) as exc:
            raise ProviderToolAdmissionError(
                "Provider Tool admission lost the Session lifecycle or revision race"
            ) from exc

        return self._receipt(call, recorded["event"], call_digest)

    @staticmethod
    def _receipt(
        call: ProviderToolCall,
        event: dict[str, Any],
        call_digest: str,
    ) -> ProviderToolAdmission:
        event_id = event.get("event_id")
        sequence = event.get("sequence")
        if (
            not isinstance(event_id, str)
            or type(sequence) is not int
            or sequence < 1
            or event.get("event_type") != "ToolCallAdmitted"
        ):
            raise ProviderToolAdmissionError("Durable Tool Call admission receipt is malformed")
        return ProviderToolAdmission(
            session_id=call.session_id,
            session_revision=sequence,
            tool_call_id=call.tool_call_id,
            event_id=event_id,
            event_sequence=sequence,
            call_sha256=call_digest,
        )
