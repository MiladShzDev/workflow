"""Provider-specific Tool schema projection for ADR-080 CU-B.

This layer converts only trusted Registry definitions already negotiated for
one Session into provider wire declarations. It performs no transport,
capability discovery, Tool admission, dispatch, or execution.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Protocol

from agent.computer_use.provider_tool_adapter import (
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry


class ProviderToolRequestAdapterError(ValueError):
    """Trusted Tool declarations cannot be projected for this Provider."""


class ProviderToolRequestAdapter(Protocol):
    @property
    def adapter_id(self) -> str:
        """Stable ID shared with the matching response decoder."""
        ...

    def build_tool_declarations(
        self,
        *,
        capabilities: SessionBoundProviderToolCapabilities,
        registry: ProviderToolSchemaRegistry,
    ) -> tuple[dict[str, Any], ...]:
        """Return defensive provider-facing declarations for negotiated Tools."""
        ...


class _FunctionToolRequestAdapter:
    """Shared projection for function-style Provider Tool request envelopes."""

    adapter_id = ""

    def build_tool_declarations(
        self,
        *,
        capabilities: SessionBoundProviderToolCapabilities,
        registry: ProviderToolSchemaRegistry,
    ) -> tuple[dict[str, Any], ...]:
        if not isinstance(capabilities, SessionBoundProviderToolCapabilities):
            raise TypeError(
                "capabilities must be SessionBoundProviderToolCapabilities"
            )
        if not isinstance(registry, ProviderToolSchemaRegistry):
            raise TypeError("registry must be a ProviderToolSchemaRegistry")
        if capabilities.adapter_id != self.adapter_id:
            raise ProviderToolRequestAdapterError(
                "Provider Tool request adapter does not match the Session capability lease"
            )

        names = capabilities.negotiated.advertised_tool_names
        if (
            not isinstance(names, tuple)
            or len(names) != len(set(names))
            or tuple(sorted(names)) != names
        ):
            raise ProviderToolRequestAdapterError(
                "Negotiated Provider Tool names are not canonical"
            )

        declarations: list[dict[str, Any]] = []
        for name in names:
            try:
                definition = registry.resolve(name)
            except (TypeError, ValueError) as exc:
                raise ProviderToolRequestAdapterError(
                    "Negotiated Provider Tool is absent from the trusted Registry"
                ) from exc
            if definition.schema_version != "1.0":
                raise ProviderToolRequestAdapterError(
                    "Trusted Tool schema version is unsupported by this adapter"
                )
            declarations.append({
                "type": "function",
                "function": {
                    "name": definition.name,
                    "description": definition.description,
                    "parameters": definition.input_schema,
                },
            })
        return tuple(deepcopy(item) for item in declarations)


class _NamedToolRequestAdapter:
    """Shared trusted projection for named-function API protocols."""

    adapter_id = ""

    def _definitions(
        self,
        *,
        capabilities: SessionBoundProviderToolCapabilities,
        registry: ProviderToolSchemaRegistry,
    ) -> tuple[Any, ...]:
        if not isinstance(capabilities, SessionBoundProviderToolCapabilities):
            raise TypeError("capabilities must be SessionBoundProviderToolCapabilities")
        if not isinstance(registry, ProviderToolSchemaRegistry):
            raise TypeError("registry must be a ProviderToolSchemaRegistry")
        if capabilities.adapter_id != self.adapter_id:
            raise ProviderToolRequestAdapterError(
                "Provider Tool request adapter does not match the Session capability lease"
            )
        names = capabilities.negotiated.advertised_tool_names
        if (
            not isinstance(names, tuple)
            or len(names) != len(set(names))
            or tuple(sorted(names)) != names
        ):
            raise ProviderToolRequestAdapterError(
                "Negotiated Provider Tool names are not canonical"
            )
        definitions = []
        for name in names:
            try:
                definition = registry.resolve(name)
            except (TypeError, ValueError) as exc:
                raise ProviderToolRequestAdapterError(
                    "Negotiated Provider Tool is absent from the trusted Registry"
                ) from exc
            if definition.schema_version != "1.0":
                raise ProviderToolRequestAdapterError(
                    "Trusted Tool schema version is unsupported by this adapter"
                )
            definitions.append(definition)
        return tuple(definitions)


class AnthropicMessagesToolRequestAdapter(_NamedToolRequestAdapter):
    """Project trusted definitions to Anthropic Messages tool declarations."""

    adapter_id = "anthropic_messages_v1"

    def build_tool_declarations(
        self,
        *,
        capabilities: SessionBoundProviderToolCapabilities,
        registry: ProviderToolSchemaRegistry,
    ) -> tuple[dict[str, Any], ...]:
        return tuple(deepcopy({
            "name": item.name,
            "description": item.description,
            "input_schema": item.input_schema,
        }) for item in self._definitions(capabilities=capabilities, registry=registry))


class GeminiGenerateContentToolRequestAdapter(_NamedToolRequestAdapter):
    """Project trusted definitions to Gemini function declarations."""

    adapter_id = "gemini_generate_content_v1"

    def build_tool_declarations(
        self,
        *,
        capabilities: SessionBoundProviderToolCapabilities,
        registry: ProviderToolSchemaRegistry,
    ) -> tuple[dict[str, Any], ...]:
        return tuple(deepcopy({
            "name": item.name,
            "description": item.description,
            "parameters": item.input_schema,
        }) for item in self._definitions(capabilities=capabilities, registry=registry))


class OpenAIChatCompletionsToolRequestAdapter(_FunctionToolRequestAdapter):
    """Project trusted definitions to Chat Completions function-tool objects."""

    adapter_id = "openai_chat_completions_v1"


class OllamaChatToolRequestAdapter(_FunctionToolRequestAdapter):
    """Project trusted definitions to Ollama /api/chat function-tool objects."""

    adapter_id = "ollama_chat_v1"
