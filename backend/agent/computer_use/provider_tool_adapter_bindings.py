"""Closed composition registry for supported ADR-080 Provider Tool adapters.

The registry pairs each trusted request projector with its matching response
decoder. It is configuration metadata only: it performs no discovery,
transport, admission, dispatch, Operation creation or execution.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from agent.computer_use.provider_tool_adapter import SessionBoundProviderToolCapabilities
from agent.computer_use.provider_tool_request_adapter import (
    AnthropicMessagesToolRequestAdapter,
    GeminiGenerateContentToolRequestAdapter,
    OllamaChatToolRequestAdapter,
    OpenAIChatCompletionsToolRequestAdapter,
    ProviderToolRequestAdapter,
)
from agent.computer_use.provider_tool_response_adapter import (
    AnthropicMessagesToolResponseAdapter,
    GeminiGenerateContentToolResponseAdapter,
    OllamaChatToolResponseAdapter,
    OpenAIChatCompletionsToolResponseAdapter,
    ProviderToolResponseAdapter,
)


class ProviderToolAdapterBindingError(ValueError):
    """A Provider Tool adapter pair is unknown or inconsistently bound."""


@dataclass(frozen=True, slots=True)
class ProviderToolAdapterBinding:
    """One concrete, versioned request/response adapter pair."""

    adapter_id: str
    request_adapter: ProviderToolRequestAdapter
    response_adapter: ProviderToolResponseAdapter

    def __post_init__(self) -> None:
        supported_pairs = (
            (
                OpenAIChatCompletionsToolRequestAdapter,
                OpenAIChatCompletionsToolResponseAdapter,
                "openai_chat_completions_v1",
            ),
            (
                OllamaChatToolRequestAdapter,
                OllamaChatToolResponseAdapter,
                "ollama_chat_v1",
            ),
            (
                AnthropicMessagesToolRequestAdapter,
                AnthropicMessagesToolResponseAdapter,
                "anthropic_messages_v1",
            ),
            (
                GeminiGenerateContentToolRequestAdapter,
                GeminiGenerateContentToolResponseAdapter,
                "gemini_generate_content_v1",
            ),
        )
        if not isinstance(self.adapter_id, str) or not self.adapter_id:
            raise ProviderToolAdapterBindingError("adapter_id must be non-empty")
        for request_type, response_type, supported_id in supported_pairs:
            if (
                type(self.request_adapter) is request_type
                and type(self.response_adapter) is response_type
                and self.adapter_id == supported_id
            ):
                return
        raise ProviderToolAdapterBindingError(
            "Provider Tool request and response adapters must be a supported matching pair"
        )


class ProviderToolAdapterRegistry:
    """Immutable allowlist of concrete Provider Tool adapter bindings."""

    def __init__(
        self,
        bindings: tuple[ProviderToolAdapterBinding, ...] | None = None,
    ) -> None:
        if bindings is None:
            bindings = (
                ProviderToolAdapterBinding(
                    adapter_id="openai_chat_completions_v1",
                    request_adapter=OpenAIChatCompletionsToolRequestAdapter(),
                    response_adapter=OpenAIChatCompletionsToolResponseAdapter(),
                ),
                ProviderToolAdapterBinding(
                    adapter_id="ollama_chat_v1",
                    request_adapter=OllamaChatToolRequestAdapter(),
                    response_adapter=OllamaChatToolResponseAdapter(),
                ),
                ProviderToolAdapterBinding(
                    adapter_id="anthropic_messages_v1",
                    request_adapter=AnthropicMessagesToolRequestAdapter(),
                    response_adapter=AnthropicMessagesToolResponseAdapter(),
                ),
                ProviderToolAdapterBinding(
                    adapter_id="gemini_generate_content_v1",
                    request_adapter=GeminiGenerateContentToolRequestAdapter(),
                    response_adapter=GeminiGenerateContentToolResponseAdapter(),
                ),
            )
        if not isinstance(bindings, tuple):
            raise TypeError("bindings must be an immutable tuple")
        resolved: dict[str, ProviderToolAdapterBinding] = {}
        for binding in bindings:
            if not isinstance(binding, ProviderToolAdapterBinding):
                raise TypeError("bindings must contain ProviderToolAdapterBinding values")
            if binding.adapter_id in resolved:
                raise ProviderToolAdapterBindingError(
                    "Provider Tool adapter IDs must be unique"
                )
            resolved[binding.adapter_id] = binding
        self._bindings: Mapping[str, ProviderToolAdapterBinding] = MappingProxyType(
            resolved
        )

    @property
    def adapter_ids(self) -> tuple[str, ...]:
        """Return the deterministic, sorted allowlist of adapter IDs."""
        return tuple(sorted(self._bindings))

    def resolve(self, adapter_id: str) -> ProviderToolAdapterBinding:
        """Resolve one exact trusted adapter ID; unknown IDs fail closed."""
        if not isinstance(adapter_id, str) or not adapter_id:
            raise ProviderToolAdapterBindingError("adapter_id must be non-empty")
        try:
            return self._bindings[adapter_id]
        except KeyError as exc:
            raise ProviderToolAdapterBindingError(
                "Provider Tool adapter is not registered"
            ) from exc

    def resolve_for_capabilities(
        self,
        capabilities: SessionBoundProviderToolCapabilities,
    ) -> ProviderToolAdapterBinding:
        """Resolve only the adapter bound to the supplied Session capability lease."""
        if not isinstance(capabilities, SessionBoundProviderToolCapabilities):
            raise TypeError(
                "capabilities must be SessionBoundProviderToolCapabilities"
            )
        if capabilities.negotiated.adapter_id != capabilities.adapter_id:
            raise ProviderToolAdapterBindingError(
                "Session capability lease adapter identity is inconsistent"
            )
        return self.resolve(capabilities.adapter_id)
