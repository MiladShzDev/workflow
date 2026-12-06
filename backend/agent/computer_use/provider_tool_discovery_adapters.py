"""Configured, fail-closed Provider Tool capability declarations for ADR-080 CU-B.

The initial discovery boundary reads an exact-model declaration from trusted
Provider configuration. The declaration remains untrusted input: it can only
narrow the Backend profile and closed Tool Schema Registry. No network probe or
model inference is performed.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agent.computer_use.provider_tool_capabilities import (
    ProviderToolCapabilityDeclaration,
)
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry
from agent.provider_capability_matrix import tool_adapter_for_provider


class ConfiguredProviderToolDiscoveryAdapter:
    """Resolve an optional exact-model narrowing over a reviewed adapter ceiling."""

    adapter_id = ""

    def __init__(
        self,
        *,
        provider_registry: Any,
        tool_registry: ProviderToolSchemaRegistry | None = None,
    ) -> None:
        if not callable(getattr(provider_registry, "get", None)):
            raise TypeError("provider_registry must expose get(provider_id)")
        if not isinstance(self.adapter_id, str) or not self.adapter_id:
            raise TypeError("adapter_id must be a non-empty reviewed identifier")
        if tool_registry is not None and not isinstance(
            tool_registry, ProviderToolSchemaRegistry
        ):
            raise TypeError("tool_registry must be a ProviderToolSchemaRegistry")
        self._provider_registry = provider_registry
        self._tool_registry = tool_registry

    def _backend_default_declaration(self) -> dict[str, Any]:
        tools = []
        if self._tool_registry is not None:
            for name in self._tool_registry.names:
                definition = self._tool_registry.resolve(name)
                tools.append({
                    "name": definition.name,
                    "schema_version": definition.schema_version,
                })
        return {"schema_version": "1.0", "tools": tools}

    async def discover_tool_capabilities(
        self,
        *,
        provider_id: str,
        model_id: str,
    ) -> Mapping[str, Any]:
        """Return the configured declaration for this exact Provider/model.

        An absent model-specific declaration uses the Backend-owned Tool
        Registry as the maximum protocol capability ceiling. An exact model
        declaration, when present, may narrow that set but cannot expand it.
        Provider metadata and model names are never Tool execution authority.
        """
        if (
            not isinstance(provider_id, str)
            or not provider_id.strip()
            or not isinstance(model_id, str)
            or not model_id.strip()
            or len(model_id) > 128
        ):
            raise ValueError("Provider/model discovery binding is invalid")
        definition = self._provider_registry.get(provider_id)
        if (
            definition is None
            or definition.id != provider_id
            or definition.enabled is not True
        ):
            raise ValueError("Provider is unavailable for this reviewed Tool adapter")
        configuration = definition.configuration
        if (
            str(definition.provider_type) == "local"
            and configuration.get("model_kind") not in (None, "ollama", "gguf")
        ):
            raise ValueError(
                "Local Computer Use Tool transport supports reviewed Ollama and GGUF protocols"
            )
        protocol = configuration.get("protocol") or configuration.get("vision_protocol")
        if str(definition.provider_type) == "local":
            model_kind = configuration.get("model_kind")
            if (
                (model_kind == "gguf" and protocol != "llama_cpp_chat_completions")
                or (protocol == "llama_cpp_chat_completions" and model_kind != "gguf")
            ):
                raise ValueError(
                    "Local GGUF requires the reviewed llama.cpp constrained-JSON protocol"
                )
            if model_kind == "gguf":
                if definition.endpoint != "http://127.0.0.1:8765/api/v1/native-inference/gguf/generate":
                    raise ValueError("Local GGUF must use the canonical loopback inference endpoint")
                tool_body = configuration.get("computer_use_tool_body")
                if (
                    not isinstance(configuration.get("model_path"), str)
                    or not isinstance(tool_body, Mapping)
                    or not isinstance(configuration.get("body"), Mapping)
                    or configuration["body"].get("model_path") != configuration.get("model_path")
                    or tool_body.get("model_path") != configuration.get("model_path")
                    or tool_body.get("mmproj_path") != configuration.get("mmproj_path")
                ):
                    raise ValueError(
                        "Local GGUF model and projector paths must match the Computer Use runtime binding"
                    )
            if model_kind == "ollama" and protocol not in (None, "ollama_chat_v1"):
                raise ValueError("Local Ollama requires the reviewed Ollama Chat protocol")
        if (
            definition.provider_type == "local"
            and protocol is None
            and configuration.get("model_kind") == "ollama"
        ):
            protocol = "ollama_chat_v1"
        protocol_adapter = tool_adapter_for_provider(
            definition.provider_type,
            protocol,
        )
        configured_adapter = configuration.get("computer_use_tool_adapter")
        if (
            protocol_adapter != self.adapter_id
            or configured_adapter not in (None, self.adapter_id)
        ):
            raise ValueError("Provider protocol does not select this reviewed Tool adapter")
        body = configuration.get("body")
        configured_models = {
            value
            for value in (
                configuration.get("model_id"),
                body.get("model") if isinstance(body, Mapping) else None,
            )
            if isinstance(value, str) and value.strip()
        }
        if configured_models != {model_id}:
            raise ValueError("Provider model does not match the discovery destination")

        declarations = configuration.get("computer_use_tool_capabilities")
        if declarations is None:
            return self._backend_default_declaration()
        if not isinstance(declarations, Mapping):
            raise ValueError("Provider Tool capability declarations must be model-keyed")
        # Exact model lookup only. No wildcard or fallback to another model.
        if model_id not in declarations:
            return self._backend_default_declaration()
        declaration = declarations[model_id]
        if not isinstance(declaration, Mapping):
            raise ValueError("Exact-model Provider Tool declaration must be an object")
        # Validate bounds and exact envelope keys before copying user-managed
        # configuration into the handshake result.
        parsed = ProviderToolCapabilityDeclaration.from_untrusted(declaration)
        return {
            "schema_version": "1.0",
            "tools": [
                {"name": name, "schema_version": version}
                for name, version in parsed.tool_schema_versions
            ],
        }


class OpenAIChatCompletionsToolDiscoveryAdapter(ConfiguredProviderToolDiscoveryAdapter):
    """Advisory discovery for the reviewed OpenAI Chat Completions v1 pair."""

    adapter_id = "openai_chat_completions_v1"


class AnthropicMessagesToolDiscoveryAdapter(ConfiguredProviderToolDiscoveryAdapter):
    """Backend-owned Tool ceiling for the Anthropic Messages wire protocol."""

    adapter_id = "anthropic_messages_v1"


class GeminiGenerateContentToolDiscoveryAdapter(ConfiguredProviderToolDiscoveryAdapter):
    """Backend-owned Tool ceiling for the Gemini GenerateContent wire protocol."""

    adapter_id = "gemini_generate_content_v1"


class OllamaChatToolDiscoveryAdapter(ConfiguredProviderToolDiscoveryAdapter):
    """Advisory discovery for the reviewed Ollama Chat v1 pair."""

    adapter_id = "ollama_chat_v1"
