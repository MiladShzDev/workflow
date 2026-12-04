"""Trusted opt-in mediator identity resolution for ADR-080 CU-I.4.

This module resolves configuration only. It never dispatches a request, parses a
mediator response, creates a Tool intent, admits a Tool Call, or grants authority.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from agent.computer_use.session_domain import build_provider_fingerprint
from agent.providers.credential_resolver import (
    ProviderCredentialResolutionError,
    ProviderCredentialResolver,
)
from agent.providers.http import DynamicHTTPProvider
from agent.providers.models import ProviderDefinition, ProviderType


_MEDIATOR_CONFIG_KEY = "computer_use_mediator"
_SUPPORTED_PROTOCOLS = frozenset({
    "openai_chat_completions",
    "anthropic_messages",
    "gemini_generate_content",
    "ollama_chat_v1",
})
_SUPPORTED_LOCAL_MODEL_KINDS = frozenset({None, "ollama"})
_SUPPORTED_API_PROTOCOLS = frozenset({
    "openai_chat_completions",
    "anthropic_messages",
    "gemini_generate_content",
})


class ProviderToolMediatorProfileError(ValueError):
    """The explicitly configured mediator cannot be trusted for this Session."""


@dataclass(frozen=True, slots=True)
class TrustedProviderToolMediatorProfile:
    """Immutable mediator role identity, separate from the primary Session."""

    role: str
    provider_id: str
    model_id: str
    provider_fingerprint: str
    protocol: str
    config_revision: str
    credentials_available: bool

    def __post_init__(self) -> None:
        if self.role != "mediator":
            raise ProviderToolMediatorProfileError("Mediator role is invalid")
        for field_name in ("provider_id", "model_id", "protocol", "config_revision"):
            value = getattr(self, field_name)
            if (
                not isinstance(value, str) or not value or value != value.strip()
                or len(value) > 256
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
            ):
                raise ProviderToolMediatorProfileError(f"{field_name} is invalid")
        if (
            not isinstance(self.provider_fingerprint, str)
            or len(self.provider_fingerprint) != 64
            or any(char not in "0123456789abcdef" for char in self.provider_fingerprint)
        ):
            raise ProviderToolMediatorProfileError("Mediator fingerprint is invalid")
        if self.protocol not in _SUPPORTED_PROTOCOLS:
            raise ProviderToolMediatorProfileError("Mediator protocol is unsupported")
        if type(self.credentials_available) is not bool or not self.credentials_available:
            raise ProviderToolMediatorProfileError("Mediator credentials are unavailable")


class ProviderToolMediatorProfileResolver:
    """Resolve an explicit mediator selection from trusted Provider state.

    Configuration shape:
      computer_use_mediator = {
        "enabled": true,
        "provider_id": "...",
        "model_id": "...",
        "config_revision": "..."
      }

    No secret values or references are copied into the resulting profile.
    """

    def __init__(
        self,
        *,
        provider_registry: Any,
        provider_manager: Any,
        credential_resolver: ProviderCredentialResolver | None = None,
    ) -> None:
        if not callable(getattr(provider_registry, "get", None)):
            raise TypeError("provider_registry must expose get(provider_id)")
        if not callable(getattr(provider_manager, "get", None)) or not callable(
            getattr(provider_manager, "is_dynamic", None)
        ):
            raise TypeError("provider_manager must expose get and is_dynamic")
        if credential_resolver is not None and not isinstance(
            credential_resolver, ProviderCredentialResolver
        ):
            raise TypeError("credential_resolver must be a ProviderCredentialResolver")
        self._provider_registry = provider_registry
        self._provider_manager = provider_manager
        self._credential_resolver = credential_resolver

    def resolve(
        self,
        primary_session: Mapping[str, Any],
    ) -> TrustedProviderToolMediatorProfile | None:
        """Return None when disabled; otherwise resolve one exact mediator identity."""
        if not isinstance(primary_session, Mapping):
            raise ProviderToolMediatorProfileError("Primary Session snapshot must be an object")
        primary_provider_id = primary_session.get("provider_id")
        primary_model_id = primary_session.get("model_id")
        primary_fingerprint = primary_session.get("provider_fingerprint")
        if any(not isinstance(value, str) or not value.strip() for value in (
            primary_provider_id, primary_model_id, primary_fingerprint,
        )):
            raise ProviderToolMediatorProfileError("Primary Session identity is incomplete")
        if primary_session.get("status") not in {"created", "active"}:
            raise ProviderToolMediatorProfileError("Primary Session is not active")
        if primary_session.get("cancellation_state") != "not_cancelled":
            raise ProviderToolMediatorProfileError("Cancelled Session cannot use a mediator")

        primary = self._provider_registry.get(primary_provider_id)
        try:
            primary_fingerprint_current = (
                build_provider_fingerprint(primary, primary_model_id)
                if isinstance(primary, ProviderDefinition) and primary.enabled is True
                else None
            )
        except (TypeError, ValueError):
            primary_fingerprint_current = None
        if primary_fingerprint_current != primary_fingerprint:
            raise ProviderToolMediatorProfileError("Primary Provider identity has drifted")

        raw = primary.configuration.get(_MEDIATOR_CONFIG_KEY)
        if raw is None:
            return None
        if not isinstance(raw, Mapping) or set(raw) != {
            "enabled", "provider_id", "model_id", "config_revision",
        }:
            raise ProviderToolMediatorProfileError("Mediator configuration fields are invalid")
        if type(raw.get("enabled")) is not bool:
            raise ProviderToolMediatorProfileError("Mediator enabled flag must be boolean")
        if raw["enabled"] is False:
            return None

        mediator_id = raw.get("provider_id")
        model_id = raw.get("model_id")
        revision = raw.get("config_revision")
        if any(
            not isinstance(value, str) or not value or value != value.strip()
            or len(value) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
            for value in (mediator_id, model_id, revision)
        ):
            raise ProviderToolMediatorProfileError(
                "Enabled mediator requires exact Provider, model and configuration revision"
            )
        if mediator_id == primary_provider_id:
            raise ProviderToolMediatorProfileError(
                "Mediator must use a Provider distinct from the primary Provider"
            )

        definition = self._provider_registry.get(mediator_id)
        if (
            not isinstance(definition, ProviderDefinition)
            or definition.id != mediator_id
            or definition.enabled is not True
            or definition.provider_type not in {ProviderType.API, ProviderType.LOCAL}
        ):
            raise ProviderToolMediatorProfileError(
                "Mediator Provider is missing, disabled or unsupported"
            )
        if not {"chat", "text-generation"}.intersection(definition.capabilities):
            raise ProviderToolMediatorProfileError(
                "Mediator Provider must declare text/chat generation capability"
            )
        if not self._provider_manager.is_dynamic(mediator_id):
            raise ProviderToolMediatorProfileError(
                "Mediator Provider has no supported dynamic HTTP runtime"
            )
        runtime = self._provider_manager.get(mediator_id)
        if not isinstance(runtime, DynamicHTTPProvider) or runtime.definition != definition:
            raise ProviderToolMediatorProfileError(
                "Mediator runtime does not match its trusted Provider definition"
            )

        configuration = definition.configuration
        if not isinstance(configuration, Mapping):
            raise ProviderToolMediatorProfileError("Mediator Provider configuration is invalid")
        if (
            definition.provider_type is ProviderType.LOCAL
            and configuration.get("model_kind") not in _SUPPORTED_LOCAL_MODEL_KINDS
        ):
            raise ProviderToolMediatorProfileError("Only the Ollama local mediator runtime is supported")
        body = configuration.get("body")
        configured_models = {
            value for value in (
                configuration.get("model_id"),
                body.get("model") if isinstance(body, Mapping) else None,
            )
            if isinstance(value, str) and value.strip()
        }
        if configured_models != {model_id}:
            raise ProviderToolMediatorProfileError(
                "Mediator model does not match one unambiguous configured model"
            )
        protocol = configuration.get("protocol") or configuration.get("vision_protocol")
        if (
            definition.provider_type is ProviderType.LOCAL
            and protocol is None
            and configuration.get("model_kind") == "ollama"
        ):
            protocol = "ollama_chat_v1"
        if definition.provider_type is ProviderType.API and protocol not in _SUPPORTED_API_PROTOCOLS:
            raise ProviderToolMediatorProfileError(
                "API mediator protocol is not in the reviewed text-generation allowlist"
            )
        if definition.provider_type is ProviderType.LOCAL and protocol != "ollama_chat_v1":
            raise ProviderToolMediatorProfileError(
                "Local mediator transport currently supports Ollama Chat only"
            )

        try:
            fingerprint = build_provider_fingerprint(definition, model_id)
        except (TypeError, ValueError):
            raise ProviderToolMediatorProfileError(
                "Mediator Provider fingerprint cannot be established"
            ) from None

        credentials_available = True
        if definition.secret_refs:
            if self._credential_resolver is None:
                raise ProviderToolMediatorProfileError(
                    "Mediator credentials are configured but no credential resolver is available"
                )
            try:
                resolved = self._credential_resolver.resolve(definition)
            except ProviderCredentialResolutionError:
                raise ProviderToolMediatorProfileError(
                    "Mediator credentials are unavailable"
                ) from None
            credentials_available = bool(resolved.values) and all(
                isinstance(value, str) and bool(value) for value in resolved.values.values()
            )
            if not credentials_available:
                raise ProviderToolMediatorProfileError("Mediator credentials are unavailable")

        if (
            mediator_id == primary_provider_id
            or (mediator_id, model_id, fingerprint)
            == (primary_provider_id, primary_model_id, primary_fingerprint)
        ):
            raise ProviderToolMediatorProfileError(
                "Mediator identity must remain separate from the primary destination"
            )
        return TrustedProviderToolMediatorProfile(
            role="mediator",
            provider_id=mediator_id,
            model_id=model_id,
            provider_fingerprint=fingerprint,
            protocol=protocol,
            config_revision=revision,
            credentials_available=credentials_available,
        )
