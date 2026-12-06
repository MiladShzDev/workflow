"""Resolve trusted Provider Tool capability ceilings for ADR-080 CU-B.

This resolver never consumes Provider/model output. It derives the trusted
upper bound from the exact enabled DynamicHTTPProvider configuration, the
Session's immutable destination fingerprint, the closed request/response
adapter registry, and the Backend-owned Tool schema registry.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agent.computer_use.provider_tool_adapter_bindings import (
    ProviderToolAdapterRegistry,
)
from agent.computer_use.provider_tool_capabilities import (
    ProviderToolCapabilityError,
    TrustedProviderToolCapabilityProfile,
)
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.session_domain import build_provider_fingerprint
from agent.provider_capability_matrix import (
    supports_tool_adapter,
    tool_adapter_for_provider,
)
from agent.providers.http import DynamicHTTPProvider
from agent.providers.models import ProviderType


class ProviderToolCapabilityProfileResolverError(ValueError):
    """A trusted Provider capability ceiling cannot be resolved safely."""


class ProviderToolCapabilityProfileResolver:
    """Resolve a destination-bound upper bound from trusted Backend state.

    Provider configuration must explicitly select one of the closed
    request/response adapter pairs through `computer_use_tool_adapter`.
    The Tool set itself is never read from Provider configuration: it comes
    exclusively from the closed Backend schema registry.
    """

    def __init__(
        self,
        *,
        provider_registry: Any,
        provider_manager: Any,
        tool_registry: ProviderToolSchemaRegistry,
        adapter_registry: ProviderToolAdapterRegistry,
    ) -> None:
        if not callable(getattr(provider_registry, "get", None)):
            raise TypeError("provider_registry must expose get(provider_id)")
        if not callable(getattr(provider_manager, "get", None)) or not callable(
            getattr(provider_manager, "is_dynamic", None)
        ):
            raise TypeError("provider_manager must expose get and is_dynamic")
        if not isinstance(tool_registry, ProviderToolSchemaRegistry):
            raise TypeError("tool_registry must be a ProviderToolSchemaRegistry")
        if not isinstance(adapter_registry, ProviderToolAdapterRegistry):
            raise TypeError("adapter_registry must be a ProviderToolAdapterRegistry")
        self._provider_registry = provider_registry
        self._provider_manager = provider_manager
        self._tool_registry = tool_registry
        self._adapter_registry = adapter_registry

    def resolve(
        self,
        session: Mapping[str, Any],
    ) -> TrustedProviderToolCapabilityProfile:
        """Resolve the trusted profile for one exact active Session snapshot."""
        if not isinstance(session, Mapping):
            raise ProviderToolCapabilityProfileResolverError(
                "Session snapshot must be an object"
            )
        provider_id = session.get("provider_id")
        model_id = session.get("model_id")
        fingerprint = session.get("provider_fingerprint")
        if any(
            not isinstance(value, str) or not value.strip()
            for value in (provider_id, model_id, fingerprint)
        ):
            raise ProviderToolCapabilityProfileResolverError(
                "Session Provider destination binding is incomplete"
            )
        if session.get("status") not in {"created", "active"}:
            raise ProviderToolCapabilityProfileResolverError(
                "Session status does not permit Provider Tool profile resolution"
            )
        if session.get("cancellation_state") != "not_cancelled":
            raise ProviderToolCapabilityProfileResolverError(
                "Cancelled Session cannot resolve Provider Tool capabilities"
            )

        definition = self._provider_registry.get(provider_id)
        if (
            definition is None
            or definition.id != provider_id
            or definition.enabled is not True
            or definition.provider_type not in {ProviderType.API, ProviderType.LOCAL}
        ):
            raise ProviderToolCapabilityProfileResolverError(
                "Session Provider is missing, disabled or ineligible"
            )
        if not {"chat", "text-generation"}.intersection(definition.capabilities):
            raise ProviderToolCapabilityProfileResolverError(
                "Session Provider is not declared for the Text & conversation specialty"
            )
        if not self._provider_manager.is_dynamic(provider_id):
            raise ProviderToolCapabilityProfileResolverError(
                "Session Provider has no supported dynamic HTTP runtime"
            )
        runtime = self._provider_manager.get(provider_id)
        if (
            not isinstance(runtime, DynamicHTTPProvider)
            or runtime.definition != definition
        ):
            raise ProviderToolCapabilityProfileResolverError(
                "Provider runtime does not match the trusted Provider definition"
            )

        configuration = definition.configuration
        if not isinstance(configuration, Mapping):
            raise ProviderToolCapabilityProfileResolverError(
                "Provider configuration is unavailable"
            )
        if (
            definition.provider_type is ProviderType.LOCAL
            and configuration.get("model_kind") not in (None, "ollama", "gguf")
        ):
            raise ProviderToolCapabilityProfileResolverError(
                "Local Computer Use Tool transport supports reviewed Ollama and GGUF protocols"
            )
        body = configuration.get("body")
        configured_models = {
            value
            for value in (
                configuration.get("model_id"),
                body.get("model") if isinstance(body, Mapping) else None,
            )
            if isinstance(value, str) and value.strip()
        }
        if len(configured_models) != 1:
            raise ProviderToolCapabilityProfileResolverError(
                "Provider must have one unambiguous configured model"
            )
        configured_model_id = next(iter(configured_models))
        if configured_model_id != model_id:
            raise ProviderToolCapabilityProfileResolverError(
                "Provider model does not match the immutable Session destination"
            )
        try:
            current_fingerprint = build_provider_fingerprint(
                definition,
                configured_model_id,
            )
        except (TypeError, ValueError) as exc:
            raise ProviderToolCapabilityProfileResolverError(
                "Provider destination fingerprint cannot be reconstructed"
            ) from exc
        if current_fingerprint != fingerprint:
            raise ProviderToolCapabilityProfileResolverError(
                "Provider configuration drifted from the immutable Session fingerprint"
            )

        protocol = configuration.get("protocol") or configuration.get("vision_protocol")
        if definition.provider_type is ProviderType.LOCAL:
            model_kind = configuration.get("model_kind")
            if (
                (model_kind == "gguf" and protocol != "llama_cpp_chat_completions")
                or (protocol == "llama_cpp_chat_completions" and model_kind != "gguf")
            ):
                raise ProviderToolCapabilityProfileResolverError(
                    "Local GGUF requires the reviewed llama.cpp constrained-JSON protocol"
                )
            if model_kind == "gguf":
                if definition.endpoint != "http://127.0.0.1:8765/api/v1/native-inference/gguf/generate":
                    raise ProviderToolCapabilityProfileResolverError(
                        "Local GGUF must use the canonical loopback inference endpoint"
                    )
                tool_body = configuration.get("computer_use_tool_body")
                if (
                    not isinstance(configuration.get("model_path"), str)
                    or not isinstance(tool_body, Mapping)
                    or not isinstance(configuration.get("body"), Mapping)
                    or configuration["body"].get("model_path") != configuration.get("model_path")
                    or tool_body.get("model_path") != configuration.get("model_path")
                    or tool_body.get("mmproj_path") != configuration.get("mmproj_path")
                ):
                    raise ProviderToolCapabilityProfileResolverError(
                        "Local GGUF model and projector paths must match the Computer Use runtime binding"
                    )
            if model_kind == "ollama" and protocol not in (None, "ollama_chat_v1"):
                raise ProviderToolCapabilityProfileResolverError(
                    "Local Ollama requires the reviewed Ollama Chat protocol"
                )
        if (
            definition.provider_type is ProviderType.LOCAL
            and protocol is None
            and configuration.get("model_kind") == "ollama"
        ):
            protocol = "ollama_chat_v1"
        protocol_adapter = tool_adapter_for_provider(
            definition.provider_type,
            protocol,
        )
        configured_adapter = configuration.get("computer_use_tool_adapter")
        adapter_id = configured_adapter or protocol_adapter
        tool_call_mode = configuration.get("computer_use_tool_mode", "native")
        if tool_call_mode not in ("native", "structured_output"):
            raise ProviderToolCapabilityProfileResolverError(
                "computer_use_tool_mode must be native or structured_output"
            )
        if tool_call_mode == "structured_output" and adapter_id != "openai_chat_completions_v1":
            raise ProviderToolCapabilityProfileResolverError(
                "Structured-output mode is currently supported only for OpenAI Chat Completions"
            )
        if (
            not isinstance(adapter_id, str)
            or not adapter_id
            or adapter_id != protocol_adapter
            or not supports_tool_adapter(definition.provider_type, adapter_id)
        ):
            raise ProviderToolCapabilityProfileResolverError(
                "Provider type and wire protocol do not resolve to a reviewed Computer Use Tool adapter"
            )

        try:
            binding = self._adapter_registry.resolve(adapter_id)
        except (TypeError, ValueError) as exc:
            raise ProviderToolCapabilityProfileResolverError(
                "Provider Tool transport adapter is not in the closed allowlist"
            ) from exc

        schema_versions: dict[str, str] = {}
        try:
            for name in self._tool_registry.names:
                definition = self._tool_registry.resolve(name)
                if not isinstance(definition, ProviderToolDefinition):
                    raise ProviderToolCapabilityProfileResolverError(
                        "Trusted Tool registry returned an invalid definition"
                    )
                schema_versions[name] = definition.schema_version
            return TrustedProviderToolCapabilityProfile.from_trusted(
                provider_id=provider_id,
                model_id=model_id,
                provider_fingerprint=fingerprint,
                adapter_id=binding.adapter_id,
                tool_schema_versions=schema_versions,
                tool_call_mode=tool_call_mode,
            )
        except (ProviderToolCapabilityError, TypeError, ValueError) as exc:
            if isinstance(exc, ProviderToolCapabilityProfileResolverError):
                raise
            raise ProviderToolCapabilityProfileResolverError(
                "Trusted Provider Tool capability profile could not be composed"
            ) from exc
