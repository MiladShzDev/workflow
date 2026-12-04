"""Strict Provider wire-response decoding for ADR-080 CU-B.

These adapters normalize supported Provider response formats into immutable,
correlated Tool Call envelopes. They do not execute, admit or dispatch Tools.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from agent.computer_use.provider_tool_contract import (
    MAX_TOOL_ARGUMENT_BYTES,
    ProviderToolCall,
    ProviderToolContractError,
)


_MAX_PROVIDER_CALL_ID_LENGTH = 256
_MAX_TOOL_CALLS_PER_RESPONSE = 1
_OPAQUE_ID = re.compile(r"^[0-9a-f]{32}$")
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")


class ProviderToolResponseAdapterError(ValueError):
    """Provider response cannot be safely normalized into a Tool Call."""


@dataclass(frozen=True, slots=True)
class ProviderToolResponseContext:
    """Trusted correlation identity supplied by the active Backend interaction."""

    session_id: str
    iteration_id: str
    provider_interaction_id: str

    def __post_init__(self) -> None:
        for field_name in ("session_id", "iteration_id", "provider_interaction_id"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not _OPAQUE_ID.fullmatch(value):
                raise ProviderToolResponseAdapterError(
                    f"{field_name} must be a 32-character lowercase hexadecimal ID"
                )


class ProviderToolResponseAdapter(Protocol):
    """Provider-specific response decoder; no transport or execution methods."""

    @property
    def adapter_id(self) -> str:
        """Stable trusted adapter identifier."""

    def parse_tool_calls(
        self,
        *,
        response: Mapping[str, Any],
        context: ProviderToolResponseContext,
    ) -> tuple[ProviderToolCall, ...]:
        """Decode one Provider response into zero or one validated Tool Call."""


def _canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
        raise ProviderToolResponseAdapterError(
            "Provider Tool arguments are not bounded canonical JSON"
        ) from exc


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProviderToolResponseAdapterError(
                "Provider Tool arguments contain duplicate object keys"
            )
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ProviderToolResponseAdapterError(
        f"Provider Tool arguments contain unsupported JSON constant: {value}"
    )


def _parse_openai_arguments(value: Any) -> dict[str, Any]:
    if not isinstance(value, str):
        raise ProviderToolResponseAdapterError(
            "OpenAI-compatible Tool arguments must be a JSON string"
        )
    try:
        encoded = value.encode("utf-8")
    except UnicodeError as exc:
        raise ProviderToolResponseAdapterError(
            "Provider Tool arguments are not valid UTF-8"
        ) from exc
    if len(encoded) > MAX_TOOL_ARGUMENT_BYTES:
        raise ProviderToolResponseAdapterError(
            "Provider Tool arguments exceed the Contract v1 byte limit"
        )
    try:
        parsed = json.loads(
            value,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_json_constant,
        )
    except ProviderToolResponseAdapterError:
        raise
    except (json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
        raise ProviderToolResponseAdapterError(
            "OpenAI-compatible Tool arguments are malformed JSON"
        ) from exc
    if not isinstance(parsed, dict):
        raise ProviderToolResponseAdapterError(
            "Provider Tool arguments must decode to a JSON object"
        )
    return parsed


def _validate_arguments(value: Any) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ProviderToolResponseAdapterError(
            "Provider Tool arguments must be an object"
        )
    result = dict(value)
    if len(_canonical_json(result)) > MAX_TOOL_ARGUMENT_BYTES:
        raise ProviderToolResponseAdapterError(
            "Provider Tool arguments exceed the Contract v1 byte limit"
        )
    return result


def _build_call(
    *,
    adapter_id: str,
    context: ProviderToolResponseContext,
    index: int,
    provider_call_id: str | None,
    name: Any,
    arguments: Any,
) -> ProviderToolCall:
    if not isinstance(name, str) or not _TOOL_NAME.fullmatch(name):
        raise ProviderToolResponseAdapterError("Provider Tool name is invalid")
    if provider_call_id is not None and (
        not isinstance(provider_call_id, str)
        or not provider_call_id
        or len(provider_call_id) > _MAX_PROVIDER_CALL_ID_LENGTH
        or any(ord(char) < 33 or ord(char) == 127 for char in provider_call_id)
    ):
        raise ProviderToolResponseAdapterError("Provider Tool Call ID is invalid")
    normalized_arguments = _validate_arguments(arguments)

    # Do not trust or persist a Provider-selected ID as our opaque correlation
    # identity. A stable mapping lets changed arguments under the same Provider
    # call identity be rejected by the durable admission idempotency check.
    identity = {
        "adapter_id": adapter_id,
        "session_id": context.session_id,
        "iteration_id": context.iteration_id,
        "provider_interaction_id": context.provider_interaction_id,
        "response_index": index,
        "provider_call_id": provider_call_id,
    }
    if provider_call_id is None:
        # Some wire formats (including Ollama chat) omit a call ID. In that
        # case the canonical argument digest distinguishes separate calls;
        # exact replay still maps to the same idempotency identity.
        identity["arguments_sha256"] = hashlib.sha256(
            _canonical_json(normalized_arguments)
        ).hexdigest()
    tool_call_id = hashlib.sha256(_canonical_json(identity)).hexdigest()[:32]
    idempotency_identity = (
        context.session_id,
        context.iteration_id,
        context.provider_interaction_id,
        tool_call_id,
    )
    idempotency_key = "tc:" + hashlib.sha256(
        _canonical_json(idempotency_identity)
    ).hexdigest()
    try:
        return ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": context.session_id,
            "iteration_id": context.iteration_id,
            "provider_interaction_id": context.provider_interaction_id,
            "tool_call_id": tool_call_id,
            "tool_name": name,
            "arguments": normalized_arguments,
            "idempotency_key": idempotency_key,
        })
    except ProviderToolContractError as exc:
        raise ProviderToolResponseAdapterError(
            "Normalized Provider Tool Call violates Contract v1"
        ) from exc


def _single_call_list(value: Any) -> list[Mapping[str, Any]]:
    if not isinstance(value, list):
        raise ProviderToolResponseAdapterError(
            "Provider Tool calls must be an array"
        )
    if len(value) > _MAX_TOOL_CALLS_PER_RESPONSE:
        raise ProviderToolResponseAdapterError(
            "Only one active Provider Tool Call is supported per interaction"
        )
    if any(not isinstance(item, Mapping) for item in value):
        raise ProviderToolResponseAdapterError(
            "Provider Tool Call entries must be objects"
        )
    return value


class AnthropicMessagesToolResponseAdapter:
    """Decode Anthropic Messages tool_use content blocks."""

    adapter_id = "anthropic_messages_v1"

    def parse_tool_calls(
        self,
        *,
        response: Mapping[str, Any],
        context: ProviderToolResponseContext,
    ) -> tuple[ProviderToolCall, ...]:
        if not isinstance(response, Mapping):
            raise ProviderToolResponseAdapterError("Provider response must be an object")
        if not isinstance(context, ProviderToolResponseContext):
            raise TypeError("context must be ProviderToolResponseContext")
        content = response.get("content")
        if not isinstance(content, list):
            raise ProviderToolResponseAdapterError("Anthropic response content is missing")
        raw_calls = [
            item for item in content
            if isinstance(item, Mapping) and item.get("type") == "tool_use"
        ]
        calls = _single_call_list(raw_calls)
        if not calls:
            return ()
        if response.get("stop_reason") != "tool_use":
            raise ProviderToolResponseAdapterError(
                "Anthropic stop_reason conflicts with Tool use"
            )
        raw_call = calls[0]
        if (
            set(raw_call) != {"type", "id", "name", "input"}
            or not isinstance(raw_call.get("id"), str)
        ):
            raise ProviderToolResponseAdapterError("Anthropic tool_use envelope is invalid")
        call = _build_call(
            adapter_id=self.adapter_id,
            context=context,
            index=0,
            provider_call_id=raw_call.get("id"),
            name=raw_call.get("name"),
            arguments=raw_call.get("input"),
        )
        return (call,)


class GeminiGenerateContentToolResponseAdapter:
    """Decode Gemini GenerateContent functionCall parts."""

    adapter_id = "gemini_generate_content_v1"

    def parse_tool_calls(
        self,
        *,
        response: Mapping[str, Any],
        context: ProviderToolResponseContext,
    ) -> tuple[ProviderToolCall, ...]:
        if not isinstance(response, Mapping):
            raise ProviderToolResponseAdapterError("Provider response must be an object")
        if not isinstance(context, ProviderToolResponseContext):
            raise TypeError("context must be ProviderToolResponseContext")
        candidates = response.get("candidates")
        if not isinstance(candidates, list) or len(candidates) != 1:
            raise ProviderToolResponseAdapterError(
                "Gemini response must contain exactly one candidate"
            )
        candidate = candidates[0]
        content = candidate.get("content") if isinstance(candidate, Mapping) else None
        parts = content.get("parts") if isinstance(content, Mapping) else None
        if not isinstance(parts, list):
            raise ProviderToolResponseAdapterError("Gemini response parts are missing")
        raw_calls = [
            part["functionCall"] for part in parts
            if isinstance(part, Mapping) and "functionCall" in part
        ]
        calls = _single_call_list(raw_calls)
        if not calls:
            return ()
        if candidate.get("finishReason") not in (None, "STOP", "FUNCTION_CALL"):
            raise ProviderToolResponseAdapterError(
                "Gemini finishReason conflicts with functionCall"
            )
        raw_call = calls[0]
        if set(raw_call) != {"name", "args"}:
            raise ProviderToolResponseAdapterError("Gemini functionCall envelope is invalid")
        call = _build_call(
            adapter_id=self.adapter_id,
            context=context,
            index=0,
            provider_call_id=None,
            name=raw_call.get("name"),
            arguments=raw_call.get("args"),
        )
        return (call,)


class OpenAIChatCompletionsToolResponseAdapter:
    """Decoder for the OpenAI Chat Completions function-tool response shape."""

    adapter_id = "openai_chat_completions_v1"

    def parse_tool_calls(
        self,
        *,
        response: Mapping[str, Any],
        context: ProviderToolResponseContext,
    ) -> tuple[ProviderToolCall, ...]:
        if not isinstance(response, Mapping):
            raise ProviderToolResponseAdapterError("Provider response must be an object")
        if not isinstance(context, ProviderToolResponseContext):
            raise TypeError("context must be ProviderToolResponseContext")
        choices = response.get("choices")
        if not isinstance(choices, list) or len(choices) != 1:
            raise ProviderToolResponseAdapterError(
                "OpenAI-compatible response must contain exactly one choice"
            )
        choice = choices[0]
        if not isinstance(choice, Mapping) or not isinstance(choice.get("message"), Mapping):
            raise ProviderToolResponseAdapterError(
                "OpenAI-compatible response message is missing"
            )
        message = choice["message"]
        raw_calls = message.get("tool_calls", [])
        calls = _single_call_list(raw_calls)
        if not calls:
            return ()
        finish_reason = choice.get("finish_reason")
        if finish_reason not in (None, "tool_calls"):
            raise ProviderToolResponseAdapterError(
                "OpenAI-compatible response finish_reason conflicts with Tool calls"
            )
        raw_call = calls[0]
        if (
            set(raw_call) != {"id", "type", "function"}
            or raw_call.get("type") != "function"
            or not isinstance(raw_call.get("id"), str)
        ):
            raise ProviderToolResponseAdapterError(
                "OpenAI-compatible Tool Call envelope is invalid"
            )
        function = raw_call.get("function")
        if not isinstance(function, Mapping) or set(function) != {"name", "arguments"}:
            raise ProviderToolResponseAdapterError(
                "OpenAI-compatible function envelope is invalid"
            )
        call = _build_call(
            adapter_id=self.adapter_id,
            context=context,
            index=0,
            provider_call_id=raw_call.get("id"),
            name=function.get("name"),
            arguments=_parse_openai_arguments(function.get("arguments")),
        )
        return (call,)


class OllamaChatToolResponseAdapter:
    """Decoder for the Ollama /api/chat message.tool_calls response shape."""

    adapter_id = "ollama_chat_v1"

    def parse_tool_calls(
        self,
        *,
        response: Mapping[str, Any],
        context: ProviderToolResponseContext,
    ) -> tuple[ProviderToolCall, ...]:
        if not isinstance(response, Mapping):
            raise ProviderToolResponseAdapterError("Provider response must be an object")
        if not isinstance(context, ProviderToolResponseContext):
            raise TypeError("context must be ProviderToolResponseContext")
        message = response.get("message")
        if not isinstance(message, Mapping):
            raise ProviderToolResponseAdapterError("Ollama response message is missing")
        calls = _single_call_list(message.get("tool_calls", []))
        if not calls:
            return ()
        raw_call = calls[0]
        if set(raw_call) != {"function"}:
            raise ProviderToolResponseAdapterError("Ollama Tool Call envelope is invalid")
        function = raw_call.get("function")
        if not isinstance(function, Mapping) or set(function) != {"name", "arguments"}:
            raise ProviderToolResponseAdapterError("Ollama function envelope is invalid")
        call = _build_call(
            adapter_id=self.adapter_id,
            context=context,
            index=0,
            # Ollama's chat tool-call shape does not require a Provider call ID;
            # the deterministic interaction-local index is used as the mapping.
            provider_call_id=None,
            name=function.get("name"),
            arguments=_validate_arguments(function.get("arguments")),
        )
        return (call,)



class OpenAIStructuredOutputToolResponseAdapter:
    """Strict JSON-Schema response mode for OpenAI Chat Completions.

    This adapter is intentionally separate from native function Tool Calling.
    It produces the same canonical ProviderToolCall and grants no authority.
    """

    adapter_id = "openai_chat_completions_v1"
    intent_origin = "structured_output"
    _MAX_RESPONSE_BYTES = 8 * 1024
    _MAX_DEPTH = 16

    def __init__(
        self,
        schema_registry: Any,
        *,
        allowed_tool_names: tuple[str, ...],
    ) -> None:
        from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry

        if not isinstance(schema_registry, ProviderToolSchemaRegistry):
            raise TypeError("schema_registry must be the trusted Tool schema registry")
        if (
            not isinstance(allowed_tool_names, tuple)
            or not allowed_tool_names
            or tuple(sorted(set(allowed_tool_names))) != allowed_tool_names
        ):
            raise TypeError("allowed_tool_names must be the canonical negotiated Tool tuple")
        for name in allowed_tool_names:
            schema_registry.resolve(name)
        self._schema_registry = schema_registry
        self._allowed_tool_names = allowed_tool_names

    @classmethod
    def _assert_strict_schema(cls, schema: Mapping[str, Any], depth: int = 0) -> None:
        if depth > cls._MAX_DEPTH or not isinstance(schema, Mapping):
            raise ProviderToolResponseAdapterError("Tool schema is not supported by strict JSON output")
        schema_type = schema.get("type")
        if schema_type == "object":
            properties = schema.get("properties")
            required = schema.get("required")
            if (
                not isinstance(properties, Mapping)
                or schema.get("additionalProperties") is not False
                or not isinstance(required, list)
                or set(required) != set(properties)
            ):
                raise ProviderToolResponseAdapterError(
                    "Strict JSON output requires closed objects with every property required"
                )
            for child in properties.values():
                cls._assert_strict_schema(child, depth + 1)
        elif schema_type == "array":
            cls._assert_strict_schema(schema.get("items"), depth + 1)
        elif schema_type not in {"string", "integer", "number", "boolean"}:
            raise ProviderToolResponseAdapterError("Tool schema uses an unsupported strict JSON type")

    def build_response_format(self, *, capabilities: Any) -> dict[str, Any]:
        """Build the exact strict schema for the negotiated Tool subset."""
        names = getattr(getattr(capabilities, "negotiated", None), "advertised_tool_names", None)
        if (
            getattr(capabilities, "adapter_id", None) != self.adapter_id
            or getattr(capabilities, "tool_call_mode", None) != "structured_output"
            or not isinstance(names, tuple)
            or names != self._allowed_tool_names
            or not names
            or tuple(sorted(set(names))) != names
        ):
            raise ProviderToolResponseAdapterError("Structured-output capability lease is invalid")
        variants = []
        for name in names:
            definition = self._schema_registry.resolve(name)
            schema = definition.input_schema
            self._assert_strict_schema(schema)
            variants.append({
                "type": "object",
                "properties": {
                    "tool_name": {"type": "string", "enum": [definition.name]},
                    "tool_schema_version": {"type": "string", "enum": [definition.schema_version]},
                    "arguments": schema,
                },
                "required": ["tool_name", "tool_schema_version", "arguments"],
                "additionalProperties": False,
            })
        return {
            "type": "json_schema",
            "json_schema": {
                "name": "myagent_tool_intent_v1",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {"intent": {"anyOf": variants}},
                    "required": ["intent"],
                    "additionalProperties": False,
                },
            },
        }

    @classmethod
    def _validate_depth(cls, value: Any, depth: int = 0) -> None:
        if depth > cls._MAX_DEPTH:
            raise ProviderToolResponseAdapterError("Structured Tool response nesting is too deep")
        if isinstance(value, Mapping):
            for item in value.values():
                cls._validate_depth(item, depth + 1)
        elif isinstance(value, list):
            for item in value:
                cls._validate_depth(item, depth + 1)

    def parse_tool_calls(
        self,
        *,
        response: Mapping[str, Any],
        context: ProviderToolResponseContext,
    ) -> tuple[ProviderToolCall, ...]:
        if not isinstance(response, Mapping):
            raise ProviderToolResponseAdapterError("Provider response must be an object")
        if not isinstance(context, ProviderToolResponseContext):
            raise TypeError("context must be ProviderToolResponseContext")
        choices = response.get("choices")
        if not isinstance(choices, list) or len(choices) != 1:
            raise ProviderToolResponseAdapterError("Structured output requires exactly one choice")
        choice = choices[0]
        if not isinstance(choice, Mapping) or choice.get("finish_reason") != "stop":
            raise ProviderToolResponseAdapterError("Structured output response did not finish normally")
        message = choice.get("message")
        if (
            not isinstance(message, Mapping)
            or message.get("role") != "assistant"
            or message.get("refusal") not in (None, "")
        ):
            raise ProviderToolResponseAdapterError("Structured output response is missing or refused")
        if message.get("tool_calls") not in (None, []):
            raise ProviderToolResponseAdapterError("Structured output cannot contain native Tool Calls")
        raw = message.get("content")
        if not isinstance(raw, str):
            raise ProviderToolResponseAdapterError("Structured output content must be one JSON string")
        try:
            encoded = raw.encode("utf-8")
        except UnicodeError as exc:
            raise ProviderToolResponseAdapterError("Structured output is not valid UTF-8") from exc
        if not encoded or len(encoded) > self._MAX_RESPONSE_BYTES:
            raise ProviderToolResponseAdapterError("Structured output exceeds its byte limit")
        try:
            payload = json.loads(
                raw,
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_json_constant,
            )
        except ProviderToolResponseAdapterError:
            raise
        except (json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
            raise ProviderToolResponseAdapterError("Structured output is not strict JSON") from exc
        self._validate_depth(payload)
        if not isinstance(payload, Mapping) or set(payload) != {"intent"}:
            raise ProviderToolResponseAdapterError("Structured output envelope fields are invalid")
        intent = payload.get("intent")
        if not isinstance(intent, Mapping) or set(intent) != {
            "tool_name", "tool_schema_version", "arguments",
        }:
            raise ProviderToolResponseAdapterError("Structured Tool intent fields are invalid")
        name = intent.get("tool_name")
        version = intent.get("tool_schema_version")
        try:
            definition = self._schema_registry.resolve(name)
        except (TypeError, ValueError) as exc:
            raise ProviderToolResponseAdapterError("Structured output references an unknown Tool") from exc
        if name not in self._allowed_tool_names:
            raise ProviderToolResponseAdapterError("Structured output Tool was not negotiated for this Session")
        if version != definition.schema_version:
            raise ProviderToolResponseAdapterError("Structured output Tool schema version mismatch")
        try:
            call = _build_call(
                adapter_id=self.adapter_id,
                context=context,
                index=0,
                provider_call_id=None,
                name=name,
                arguments=intent.get("arguments"),
            )
            self._schema_registry.validate_call(call)
        except (TypeError, ValueError) as exc:
            raise ProviderToolResponseAdapterError("Structured Tool arguments violate the trusted schema") from exc
        return (call,)
