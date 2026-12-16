"""Admission-only Provider response ingress for ADR-080 CU-B.

This service connects a trusted wire decoder to Request/Session admission. It
never dispatches a Tool or treats Provider output as execution evidence.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from agent.computer_use.provider_tool_adapter import (
    SessionBoundMediatorToolCapabilities,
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
        adapter: ProviderToolResponseAdapter | None,
        request_admission: ProviderToolRequestAdmissionService,
    ) -> None:
        if adapter is not None and (
            not isinstance(getattr(adapter, "adapter_id", None), str)
            or not callable(getattr(adapter, "parse_tool_calls", None))
        ):
            raise TypeError(
                "adapter must expose a trusted adapter_id and parse_tool_calls"
            )
        if not isinstance(request_admission, ProviderToolRequestAdmissionService):
            raise TypeError(
                "request_admission must be a ProviderToolRequestAdmissionService"
            )
        self._adapter = adapter
        self._request_admission = request_admission

    @property
    def adapter_id(self) -> str:
        """Stable decoder identity for the paired request/response transport."""
        if self._adapter is None:
            raise ProviderToolResponseIngressError(
                "This ingress is reserved for already-normalized mediator intents"
            )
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
        if self._adapter is None:
            raise ProviderToolResponseIngressError(
                "A wire response cannot enter the mediator-only ingress"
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
        expected_origin = (
            "structured_output"
            if capabilities.tool_call_mode == "structured_output"
            else "native_provider"
        )
        adapter_origin = getattr(self._adapter, "intent_origin", "native_provider")
        if adapter_origin != expected_origin:
            raise ProviderToolResponseIngressError(
                "Provider response decoder does not match the trusted Tool-call mode"
            )
        try:
            capabilities.assert_current_session(session_snapshot)
        except ValueError as exc:
            raise ProviderToolResponseIngressError(
                "Provider Tool intent Session does not match "
                "the active capability lease"
            ) from exc
        if (
            session_snapshot.get("active_iteration_id") != context.iteration_id
            or session_snapshot.get("active_provider_interaction_id")
            != context.provider_interaction_id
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
        except (ProviderToolIntentError, TypeError, ValueError, RuntimeError) as exc:
            raise ProviderToolResponseIngressError(
                "Provider Tool intent provenance was rejected"
            ) from exc
        return self._admit_intent(
            intent=intent,
            context=context,
            capabilities=capabilities,
            session_snapshot=session_snapshot,
            task_prompt_sha256=task_prompt_sha256,
            task_projection_sha256=task_projection_sha256,
            schema_registry=schema_registry,
        )

    def admit_mediator_intent(
        self,
        *,
        intent: ProviderToolIntent,
        mediator_profile: Any,
        context: ProviderToolResponseContext,
        capabilities: SessionBoundMediatorToolCapabilities,
        session_snapshot: Mapping[str, Any],
        task_prompt_sha256: str,
        task_projection_sha256: str,
        schema_registry: ProviderToolSchemaRegistry,
    ) -> ProviderToolResponseAdmission:
        """Admit one strictly parsed mediator proposal through shared ingress."""
        if self._adapter is not None:
            raise ProviderToolResponseIngressError(
                "Mediator intents require the mediator-only ingress binding"
            )
        if not isinstance(intent, ProviderToolIntent) or intent.origin != "mediator":
            raise ProviderToolResponseIngressError(
                "A trusted mediator-origin intent is required"
            )
        if not isinstance(capabilities, SessionBoundMediatorToolCapabilities):
            raise TypeError("capabilities must be SessionBoundMediatorToolCapabilities")
        if not isinstance(context, ProviderToolResponseContext):
            raise TypeError("context must be ProviderToolResponseContext")
        if not isinstance(session_snapshot, Mapping):
            raise TypeError("session_snapshot must be a trusted Session mapping")
        if not isinstance(schema_registry, ProviderToolSchemaRegistry):
            raise TypeError("schema_registry must be the trusted Tool schema registry")
        if context.session_id != capabilities.session_id:
            raise ProviderToolResponseIngressError(
                "Mediator response context and capability lease differ"
            )
        if (
            context.iteration_id != intent.call.iteration_id
            or context.provider_interaction_id != intent.call.provider_interaction_id
            or context.session_id != intent.call.session_id
        ):
            raise ProviderToolResponseIngressError(
                "Mediator intent is not bound to the active interaction"
            )
        try:
            capabilities.assert_current_session(session_snapshot)
            definition = schema_registry.resolve(intent.call.tool_name)
            schema_registry.validate_call(intent.call)
            if intent.call.tool_name not in capabilities.advertised_tool_names:
                raise ProviderToolIntentError(
                    "Mediator Tool exceeds the Task capability ceiling"
                )
            trusted_intent = ProviderToolIntent.from_mediator_call(
                call=intent.call,
                session=session_snapshot,
                task_prompt_sha256=task_prompt_sha256,
                task_projection_sha256=task_projection_sha256,
                tool_definition=definition,
                mediator_profile=mediator_profile,
            )
            if trusted_intent.to_dict() != intent.to_dict():
                raise ProviderToolIntentError(
                    "Mediator intent differs from trusted Backend provenance"
                )
        except (ProviderToolIntentError, TypeError, ValueError, RuntimeError) as exc:
            raise ProviderToolResponseIngressError(
                "Mediator intent provenance or Request/Session binding was rejected"
            ) from exc
        return self._admit_intent(
            intent=trusted_intent,
            context=context,
            capabilities=capabilities,
            session_snapshot=session_snapshot,
            task_prompt_sha256=task_prompt_sha256,
            task_projection_sha256=task_projection_sha256,
            schema_registry=schema_registry,
        )

    def _admit_intent(
        self,
        *,
        intent: ProviderToolIntent,
        context: ProviderToolResponseContext,
        capabilities: (
            SessionBoundProviderToolCapabilities
            | SessionBoundMediatorToolCapabilities
        ),
        session_snapshot: Mapping[str, Any],
        task_prompt_sha256: str,
        task_projection_sha256: str,
        schema_registry: ProviderToolSchemaRegistry,
    ) -> ProviderToolResponseAdmission:
        """Apply one canonical provenance and Request-admission path to every route."""
        if not isinstance(context, ProviderToolResponseContext):
            raise TypeError("context must be ProviderToolResponseContext")
        if not isinstance(
            capabilities,
            (
                SessionBoundProviderToolCapabilities,
                SessionBoundMediatorToolCapabilities,
            ),
        ):
            raise TypeError(
                "capabilities must be a Session-bound Provider or mediator lease"
            )
        if not isinstance(session_snapshot, Mapping):
            raise TypeError("session_snapshot must be a trusted Session mapping")
        if not isinstance(schema_registry, ProviderToolSchemaRegistry):
            raise TypeError("schema_registry must be the trusted Tool schema registry")
        call = intent.call
        if (
            context.session_id != call.session_id
            or context.iteration_id != call.iteration_id
            or context.provider_interaction_id != call.provider_interaction_id
        ):
            raise ProviderToolResponseIngressError(
                "Tool intent does not match the active response context"
            )
        if call.tool_name not in capabilities.advertised_tool_names:
            raise ProviderToolResponseIngressError(
                "Tool intent exceeds the bound capability lease"
            )
        try:
            capabilities.assert_current_session(session_snapshot)
            definition = schema_registry.resolve(call.tool_name)
            schema_registry.validate_call(call)
            intent.assert_matches(
                session_snapshot,
                expected_task_prompt_sha256=task_prompt_sha256,
                expected_task_projection_sha256=task_projection_sha256,
                expected_tool_schema_version=definition.schema_version,
                expected_tool_schema_sha256=hashlib.sha256(
                    json.dumps(
                        definition.input_schema,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                        allow_nan=False,
                    ).encode("utf-8")
                ).hexdigest(),
            )
            receipt = self._request_admission.admit(
                call=call,
                capabilities=capabilities,
            )
        except (ProviderToolIntentError, TypeError, ValueError, RuntimeError) as exc:
            raise ProviderToolResponseIngressError(
                "Tool intent provenance or Request/Session admission was rejected"
            ) from exc
        return ProviderToolResponseAdmission(
            call=call,
            admission=receipt,
            intent=intent,
        )
