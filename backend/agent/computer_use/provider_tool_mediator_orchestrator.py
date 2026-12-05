"""Bounded, fail-closed mediator proposal orchestration for ADR-080 CU-I.5.

The injected transport is responsible only for one protocol-bound text request.
This service owns the minimal Task projection, one-shot durable attempt claim,
strict response normalization, provenance construction and shared admission.
It never dispatches a Tool or executes/approves an Action.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from agent.computer_use.observation_target_authorization import (
    ObservationTargetAuthorizationResolver,
)
from agent.computer_use.provider_tool_adapter import (
    SessionBoundMediatorToolCapabilities,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_definitions import (
    validate_reviewed_operation_proposal,
)
from agent.computer_use.provider_tool_intent import ProviderToolIntent
from agent.computer_use.provider_tool_interaction_lifecycle import (
    ProviderToolInteractionHandle,
    ProviderToolInteractionLifecycle,
)
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry
from agent.computer_use.provider_tool_response_adapter import (
    ProviderToolResponseContext,
)
from agent.computer_use.provider_tool_response_ingress import (
    ProviderToolResponseAdmission,
    ProviderToolResponseIngress,
)
from agent.computer_use.session_domain import (
    canonical_json,
    parse_utc,
    validate_task_postcondition_manifest,
)
from agent.computer_use.session_store import ComputerUseSessionStore

MAX_MEDIATOR_INPUT_BYTES = 8_192
MAX_MEDIATOR_OUTPUT_BYTES = 8_192
MAX_MEDIATOR_OUTPUT_TOKENS = 2_048
MAX_MEDIATOR_DEADLINE_SECONDS = 15.0
MEDIATOR_INTENT_VERSION = "1.0"


class ProviderToolMediatorOrchestrationError(ValueError):
    """Mediator orchestration failed closed before trusted Tool consumption."""


@dataclass(frozen=True, slots=True)
class ProviderToolMediatorProjection:
    """Immutable allowlist-built mediator input and its exact digest."""

    encoded: bytes
    sha256: str
    allowed_tool_names: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.encoded, bytes)
            or not self.encoded
            or len(self.encoded) > MAX_MEDIATOR_INPUT_BYTES
            or hashlib.sha256(self.encoded).hexdigest() != self.sha256
            or not isinstance(self.allowed_tool_names, tuple)
            or not self.allowed_tool_names
            or tuple(sorted(set(self.allowed_tool_names))) != self.allowed_tool_names
        ):
            raise ProviderToolMediatorOrchestrationError("Mediator projection is invalid")


MediatorTransport = Callable[
    [Any, str, bytes, float, int],
    Awaitable[Mapping[str, Any]],
]


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProviderToolMediatorOrchestrationError(
                "Mediator response contains duplicate JSON keys"
            )
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ProviderToolMediatorOrchestrationError(
        f"Mediator response contains unsupported JSON constant: {value}"
    )


def _validate_depth(value: Any, depth: int = 0) -> None:
    if depth > 16:
        raise ProviderToolMediatorOrchestrationError("Mediator response nesting exceeds its limit")
    if isinstance(value, Mapping):
        for item in value.values():
            _validate_depth(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _validate_depth(item, depth + 1)


def _response_text(profile: Any, response: Mapping[str, Any]) -> str:
    """Extract exactly one completed assistant text result for the trusted protocol."""
    protocol = getattr(profile, "protocol", None)
    if protocol == "openai_chat_completions":
        choices = response.get("choices")
        if not isinstance(choices, list) or len(choices) != 1:
            raise ProviderToolMediatorOrchestrationError("Mediator must return exactly one OpenAI choice")
        choice = choices[0]
        message = choice.get("message") if isinstance(choice, Mapping) else None
        if (
            not isinstance(choice, Mapping)
            or choice.get("finish_reason") != "stop"
            or not isinstance(message, Mapping)
            or message.get("role") != "assistant"
            or message.get("refusal") not in (None, "")
            or message.get("tool_calls") not in (None, [])
            or not isinstance(message.get("content"), str)
        ):
            raise ProviderToolMediatorOrchestrationError("OpenAI mediator response is incomplete or ambiguous")
        return message["content"]
    if protocol == "anthropic_messages":
        content = response.get("content")
        if (
            response.get("stop_reason") != "end_turn"
            or not isinstance(content, list)
            or len(content) != 1
            or not isinstance(content[0], Mapping)
            or set(content[0]) != {"type", "text"}
            or content[0].get("type") != "text"
            or not isinstance(content[0].get("text"), str)
        ):
            raise ProviderToolMediatorOrchestrationError("Anthropic mediator response is incomplete or ambiguous")
        return content[0]["text"]
    if protocol == "gemini_generate_content":
        candidates = response.get("candidates")
        if not isinstance(candidates, list) or len(candidates) != 1:
            raise ProviderToolMediatorOrchestrationError("Gemini mediator must return exactly one candidate")
        candidate = candidates[0]
        content = candidate.get("content") if isinstance(candidate, Mapping) else None
        parts = content.get("parts") if isinstance(content, Mapping) else None
        if (
            not isinstance(candidate, Mapping)
            or candidate.get("finishReason") != "STOP"
            or not isinstance(parts, list)
            or len(parts) != 1
            or not isinstance(parts[0], Mapping)
            or set(parts[0]) != {"text"}
            or not isinstance(parts[0].get("text"), str)
        ):
            raise ProviderToolMediatorOrchestrationError("Gemini mediator response is incomplete or ambiguous")
        return parts[0]["text"]
    if protocol == "ollama_chat_v1":
        message = response.get("message")
        if (
            response.get("done") is not True
            or not isinstance(message, Mapping)
            or message.get("role") != "assistant"
            or message.get("tool_calls") not in (None, [])
            or not isinstance(message.get("content"), str)
        ):
            raise ProviderToolMediatorOrchestrationError("Ollama mediator response is incomplete or ambiguous")
        return message["content"]
    raise ProviderToolMediatorOrchestrationError("Mediator protocol is unsupported")


def _parse_intent(profile: Any, response: Mapping[str, Any]) -> tuple[str, str, dict[str, Any]]:
    raw = _response_text(profile, response)
    try:
        encoded = raw.encode("utf-8")
    except UnicodeError as exc:
        raise ProviderToolMediatorOrchestrationError("Mediator output is not valid UTF-8") from exc
    if not encoded or len(encoded) > MAX_MEDIATOR_OUTPUT_BYTES:
        raise ProviderToolMediatorOrchestrationError("Mediator output exceeds its byte limit")
    try:
        payload = json.loads(
            raw,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_json_constant,
        )
    except ProviderToolMediatorOrchestrationError:
        raise
    except (json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
        raise ProviderToolMediatorOrchestrationError("Mediator output is not strict JSON") from exc
    _validate_depth(payload)
    if not isinstance(payload, Mapping) or set(payload) != {"schema_version", "intent"}:
        raise ProviderToolMediatorOrchestrationError("Mediator intent envelope fields are invalid")
    if payload.get("schema_version") != MEDIATOR_INTENT_VERSION:
        raise ProviderToolMediatorOrchestrationError("Mediator intent version is unsupported")
    intent = payload.get("intent")
    if not isinstance(intent, Mapping) or set(intent) != {
        "tool_name", "tool_schema_version", "arguments",
    }:
        raise ProviderToolMediatorOrchestrationError("Mediator must return exactly one canonical Tool intent")
    name = intent.get("tool_name")
    version = intent.get("tool_schema_version")
    arguments = intent.get("arguments")
    if (
        not isinstance(name, str)
        or not isinstance(version, str)
        or not isinstance(arguments, Mapping)
    ):
        raise ProviderToolMediatorOrchestrationError("Mediator Tool intent fields are invalid")
    return name, version, dict(arguments)


@dataclass(frozen=True, slots=True)
class ProviderToolMediatorTurnContext:
    """RequestWorker handoff that routes this turn to the explicit mediator only."""

    orchestrator: Any
    handle: ProviderToolInteractionHandle
    task_text: str
    primary_provider_id: str

    def __post_init__(self) -> None:
        if not callable(getattr(self.orchestrator, "invoke", None)):
            raise TypeError("orchestrator must expose async invoke")
        if not isinstance(self.handle, ProviderToolInteractionHandle):
            raise TypeError("handle must be a ProviderToolInteractionHandle")
        if not isinstance(self.task_text, str) or not self.task_text.strip():
            raise ValueError("task_text must be the exact admitted Task")
        if not isinstance(self.primary_provider_id, str) or not self.primary_provider_id.strip():
            raise ValueError("primary_provider_id is invalid")

    async def invoke(self) -> ProviderToolResponseAdmission:
        return await self.orchestrator.invoke(
            handle=self.handle,
            task_text=self.task_text,
        )


class ProviderToolMediatorOrchestrator:
    """One-shot mediator proposal path into the existing Request-bound admission."""

    def __init__(
        self,
        *,
        profile_resolver: Any,
        request_state_manager: Any,
        session_store: ComputerUseSessionStore,
        interaction_lifecycle: ProviderToolInteractionLifecycle,
        schema_registry: ProviderToolSchemaRegistry,
        response_ingress: ProviderToolResponseIngress,
        target_authorization: ObservationTargetAuthorizationResolver,
        transport: MediatorTransport,
    ) -> None:
        if not callable(getattr(profile_resolver, "resolve", None)):
            raise TypeError("profile_resolver must expose resolve(Session)")
        if not callable(getattr(request_state_manager, "get", None)):
            raise TypeError("request_state_manager must expose get(request_id)")
        if not isinstance(session_store, ComputerUseSessionStore):
            raise TypeError("session_store must be a ComputerUseSessionStore")
        if not isinstance(interaction_lifecycle, ProviderToolInteractionLifecycle):
            raise TypeError("interaction_lifecycle must be a ProviderToolInteractionLifecycle")
        if not isinstance(schema_registry, ProviderToolSchemaRegistry):
            raise TypeError("schema_registry must be a ProviderToolSchemaRegistry")
        if not isinstance(response_ingress, ProviderToolResponseIngress):
            raise TypeError("response_ingress must be a ProviderToolResponseIngress")
        if not isinstance(target_authorization, ObservationTargetAuthorizationResolver):
            raise TypeError("target_authorization must be an ObservationTargetAuthorizationResolver")
        if not callable(transport):
            raise TypeError("transport must be a trusted async mediator transport")
        self._profiles = profile_resolver
        self._requests = request_state_manager
        self._sessions = session_store
        self._lifecycle = interaction_lifecycle
        self._registry = schema_registry
        self._ingress = response_ingress
        self._targets = target_authorization
        self._transport = transport

    def _projection(
        self,
        *,
        request_id: str,
        task_text: str,
        session: Mapping[str, Any],
    ) -> ProviderToolMediatorProjection:
        manifest = session.get("task_postcondition_manifest")
        if not isinstance(manifest, Mapping):
            raise ProviderToolMediatorOrchestrationError("Trusted Task postconditions are unavailable")
        normalized_task = task_text.strip()
        if (
            re.search(
                r"(?i)\b(?:api[_-]?key|access[_-]?token|password|passwd|secret|authorization)\s*[:=]\s*\S+",
                normalized_task,
            )
            or re.search(r"(?i)\bbearer\s+\S+", normalized_task)
            or "-----BEGIN PRIVATE KEY-----" in normalized_task
        ):
            raise ProviderToolMediatorOrchestrationError(
                "Task projection contains credential-like material and cannot be disclosed to a mediator"
            )
        task_digest = hashlib.sha256(normalized_task.encode("utf-8")).hexdigest()
        try:
            validate_task_postcondition_manifest(manifest, task_digest)
        except (TypeError, ValueError) as exc:
            raise ProviderToolMediatorOrchestrationError("Task text does not match the admitted Task manifest") from exc
        conditions = manifest.get("postconditions")
        if not isinstance(conditions, list) or not conditions:
            raise ProviderToolMediatorOrchestrationError("Mediator requires explicit Task postconditions")
        target_ids = sorted({
            item["application_id"] for item in conditions
            if isinstance(item, Mapping) and isinstance(item.get("application_id"), str)
        })
        if not target_ids:
            raise ProviderToolMediatorOrchestrationError("Task has no authorized application target")
        names = ["propose_operation"] if "propose_operation" in self._registry.names else []
        requires_observation = any(
            isinstance(item, Mapping)
            and item.get("required_tool") == "observe_application"
            for item in conditions
        )
        observation_ids = (
            self._targets.authorized_application_ids(request_id)
            if requires_observation else frozenset()
        )
        if requires_observation and not observation_ids:
            raise ProviderToolMediatorOrchestrationError(
                "Task-required observation has no authorized application target"
            )
        if observation_ids:
            names.append("observe_application")
        names = sorted(set(names))
        if not names:
            raise ProviderToolMediatorOrchestrationError("Task has no eligible registered Tool")
        tools = []
        for name in names:
            definition = self._registry.resolve(name)
            tools.append({
                "name": definition.name,
                "description": definition.description,
                "schema_version": definition.schema_version,
                "input_schema": definition.input_schema,
            })
        projection = {
            "schema_version": "1.0",
            "task": normalized_task,
            "task_postconditions": [dict(item) for item in conditions],
            "authorized_application_ids": target_ids,
            "observation_application_ids": sorted(observation_ids),
            "tools": tools,
        }
        encoded = canonical_json(projection)
        if len(encoded) > MAX_MEDIATOR_INPUT_BYTES:
            raise ProviderToolMediatorOrchestrationError("Mediator Task projection exceeds 8 KiB")
        return ProviderToolMediatorProjection(
            encoded=encoded,
            sha256=hashlib.sha256(encoded).hexdigest(),
            allowed_tool_names=tuple(names),
        )

    def _deadline_seconds(
        self,
        *,
        request_id: str,
        session: Mapping[str, Any],
    ) -> float:
        request = self._requests.get(request_id)
        if (
            not isinstance(request, dict)
            or request.get("request_id") != request_id
            or request.get("computer_use_enabled") is not True
            or request.get("status") != "running"
        ):
            raise ProviderToolMediatorOrchestrationError("Owning Request is not active")
        now = datetime.now(UTC)
        try:
            request_deadline = parse_utc(request.get("deadline_at"), "request.deadline_at")
            session_deadline = parse_utc(session.get("deadline_at"), "session.deadline_at")
        except ValueError as exc:
            raise ProviderToolMediatorOrchestrationError("Request or Session deadline is invalid") from exc
        remaining = min((request_deadline - now).total_seconds(), (session_deadline - now).total_seconds())
        if remaining <= 0:
            raise ProviderToolMediatorOrchestrationError("Request or Session deadline has expired")
        return min(MAX_MEDIATOR_DEADLINE_SECONDS, remaining)

    async def invoke(
        self,
        *,
        handle: ProviderToolInteractionHandle,
        task_text: str,
    ) -> ProviderToolResponseAdmission:
        if not isinstance(handle, ProviderToolInteractionHandle):
            raise TypeError("handle must be a ProviderToolInteractionHandle")
        if not isinstance(task_text, str) or not task_text.strip():
            raise ProviderToolMediatorOrchestrationError("Exact admitted Task text is required")
        session = self._sessions.get(handle.session_id)
        if (
            not isinstance(session, dict)
            or session.get("request_id") != handle.request_id
            or session.get("active_iteration_id") != handle.iteration_id
            or session.get("active_provider_interaction_id") != handle.provider_interaction_id
            or session.get("active_tool_call_id") is not None
            or session.get("status") != "active"
            or session.get("cancellation_state") != "not_cancelled"
        ):
            raise ProviderToolMediatorOrchestrationError("Mediator interaction is stale or inactive")
        profile = self._profiles.resolve(session)
        if profile is None:
            raise ProviderToolMediatorOrchestrationError("Mediator is not explicitly enabled")
        projection = self._projection(
            request_id=handle.request_id,
            task_text=task_text,
            session=session,
        )
        timeout = self._deadline_seconds(request_id=handle.request_id, session=session)

        # Persist before submission. This claim is deliberately never rolled back:
        # uncertain transport outcome cannot trigger an automatic or manual replay.
        claimed_session = self._lifecycle.claim_mediator_invocation(
            handle,
            mediator_provider_id=profile.provider_id,
            mediator_model_id=profile.model_id,
            mediator_provider_fingerprint=profile.provider_fingerprint,
            mediator_config_revision=profile.config_revision,
            task_projection_sha256=projection.sha256,
        )
        if claimed_session.get("request_id") != handle.request_id:
            raise ProviderToolMediatorOrchestrationError("Mediator invocation claim is not Request-bound")
        try:
            raw_response = await asyncio.wait_for(
                self._transport(
                    profile,
                    handle.request_id,
                    projection.encoded,
                    timeout,
                    MAX_MEDIATOR_OUTPUT_TOKENS,
                ),
                timeout=timeout,
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            raise ProviderToolMediatorOrchestrationError(
                "Mediator submission failed or has an uncertain outcome; replay is prohibited"
            ) from exc
        if not isinstance(raw_response, Mapping):
            raise ProviderToolMediatorOrchestrationError("Mediator transport returned a non-object response")

        current_session = self._sessions.get(handle.session_id)
        current_profile = self._profiles.resolve(current_session) if isinstance(current_session, dict) else None
        if (
            not isinstance(current_session, dict)
            or current_session.get("revision") != claimed_session.get("revision")
            or current_session.get("active_iteration_id") != handle.iteration_id
            or current_session.get("active_provider_interaction_id") != handle.provider_interaction_id
            or current_session.get("active_tool_call_id") is not None
            or current_profile is None
            or (
                current_profile.provider_id,
                current_profile.model_id,
                current_profile.provider_fingerprint,
                current_profile.config_revision,
            ) != (
                profile.provider_id,
                profile.model_id,
                profile.provider_fingerprint,
                profile.config_revision,
            )
        ):
            raise ProviderToolMediatorOrchestrationError("Mediator result arrived after Request, Session or Provider drift")

        name, version, arguments = _parse_intent(profile, raw_response)
        if name not in projection.allowed_tool_names:
            raise ProviderToolMediatorOrchestrationError("Mediator proposed a Tool outside the Task projection")
        definition = self._registry.resolve(name)
        if version != definition.schema_version:
            raise ProviderToolMediatorOrchestrationError("Mediator Tool schema version is stale")

        if name == "observe_application":
            if set(arguments) != {"application_id"}:
                raise ProviderToolMediatorOrchestrationError("Observation proposal fields are invalid")
            self._targets.authorize(handle.request_id, arguments["application_id"])
            if not any(
                item.get("required_tool") == "observe_application"
                and item.get("application_id") == arguments["application_id"]
                for item in current_session["task_postcondition_manifest"]["postconditions"]
            ):
                raise ProviderToolMediatorOrchestrationError("Observation is not required by the admitted Task")
        elif name == "propose_operation":
            if set(arguments) != {"proposal"} or not isinstance(arguments["proposal"], Mapping):
                raise ProviderToolMediatorOrchestrationError("Operation proposal fields are invalid")
            try:
                validate_reviewed_operation_proposal(arguments["proposal"])
            except (TypeError, ValueError) as exc:
                raise ProviderToolMediatorOrchestrationError("Operation proposal violates the reviewed Action contract") from exc
            task_conditions = current_session["task_postcondition_manifest"]["postconditions"]
            task_targets = {item["application_id"] for item in task_conditions}
            targets = arguments["proposal"].get("scope", {}).get("application_targets", [])
            proposed_conditions = arguments["proposal"].get("intent", {}).get("success_conditions", [])
            required_conditions = {item["condition"] for item in task_conditions}
            if (
                not isinstance(targets, list)
                or len(task_targets) != 1
                or targets != [next(iter(task_targets))]
                or not isinstance(proposed_conditions, list)
                or set(proposed_conditions) != required_conditions
            ):
                raise ProviderToolMediatorOrchestrationError(
                    "Operation targets or success conditions do not exactly match the admitted Task"
                )
        else:
            raise ProviderToolMediatorOrchestrationError("Mediator Tool is not eligible for this orchestration")

        call_identity = {
            "origin": "mediator",
            "session_id": handle.session_id,
            "iteration_id": handle.iteration_id,
            "provider_interaction_id": handle.provider_interaction_id,
            "mediator_provider_fingerprint": profile.provider_fingerprint,
            "tool_name": name,
            "arguments": arguments,
        }
        tool_call_id = hashlib.sha256(canonical_json(call_identity)).hexdigest()[:32]
        idempotency_key = "tc:" + hashlib.sha256(canonical_json((
            handle.session_id, handle.iteration_id, handle.provider_interaction_id, tool_call_id,
        ))).hexdigest()
        call = ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": handle.session_id,
            "iteration_id": handle.iteration_id,
            "provider_interaction_id": handle.provider_interaction_id,
            "tool_call_id": tool_call_id,
            "tool_name": name,
            "arguments": arguments,
            "idempotency_key": idempotency_key,
        })
        self._registry.validate_call(call)
        intent = ProviderToolIntent.from_mediator_call(
            call=call,
            session=current_session,
            task_prompt_sha256=current_session["task_postcondition_manifest"]["task_sha256"],
            task_projection_sha256=projection.sha256,
            tool_definition=definition,
            mediator_profile=profile,
        )
        capabilities = SessionBoundMediatorToolCapabilities(
            session_id=current_session["session_id"],
            session_revision=current_session["revision"],
            provider_id=current_session["provider_id"],
            model_id=current_session["model_id"],
            provider_fingerprint=current_session["provider_fingerprint"],
            advertised_tool_names=projection.allowed_tool_names,
        )
        ingress_context = ProviderToolResponseContext(
            session_id=handle.session_id,
            iteration_id=handle.iteration_id,
            provider_interaction_id=handle.provider_interaction_id,
        )
        try:
            return self._ingress.admit_mediator_intent(
                intent=intent,
                mediator_profile=profile,
                context=ingress_context,
                capabilities=capabilities,
                session_snapshot=current_session,
                task_prompt_sha256=current_session["task_postcondition_manifest"]["task_sha256"],
                task_projection_sha256=projection.sha256,
                schema_registry=self._registry,
            )
        except (TypeError, ValueError, RuntimeError) as exc:
            raise ProviderToolMediatorOrchestrationError(
                "Mediator proposal failed the shared Provider Tool response ingress"
            ) from exc
