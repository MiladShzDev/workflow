"""Strict Provider wire-response decoding for ADR-080 CU-B.

These adapters normalize supported Provider response formats into immutable,
correlated Tool Call envelopes. They do not execute, admit or dispatch Tools.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any, Mapping, Protocol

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
