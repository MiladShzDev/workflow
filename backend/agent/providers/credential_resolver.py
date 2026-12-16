from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from agent.providers.models import ProviderDefinition
from agent.providers.secrets import SecretStore


class ProviderCredentialResolutionError(RuntimeError):
    """Raised when provider credentials cannot be resolved safely."""


@dataclass(frozen=True, slots=True)
class ResolvedProviderCredentials:
    """Ephemeral runtime credentials; never intended for persistence or logging."""

    values: Mapping[str, str]

    def __post_init__(self) -> None:
        if not isinstance(self.values, Mapping):
            raise TypeError("Resolved credentials must be a mapping")


class ProviderCredentialResolver:
    """Resolve provider secret references only at the point of provider use."""

    def __init__(self, secret_store: SecretStore) -> None:
        self._secret_store = secret_store

    def resolve(self, provider: ProviderDefinition) -> ResolvedProviderCredentials:
        if not isinstance(provider, ProviderDefinition):
            raise TypeError("Provider definition is required")
        if not provider.enabled:
            raise ProviderCredentialResolutionError("Provider is disabled")

        resolved: dict[str, str] = {}
        for logical_name, reference in provider.secret_refs.items():
            try:
                value = self._secret_store.get(reference)
            except Exception as exc:
                # Do not chain storage exceptions: backend errors may embed
                # opaque references or credential-related metadata in tracebacks.
                raise ProviderCredentialResolutionError(
                    "Provider credential lookup failed"
                ) from None
            if value is None:
                raise ProviderCredentialResolutionError(
                    "Required provider credential is unavailable"
                )
            if not isinstance(value, str):
                raise ProviderCredentialResolutionError(
                    "Provider credential store returned an invalid value"
                )
            resolved[logical_name] = value
        return ResolvedProviderCredentials(resolved)

    def delete_provider_credentials(self, provider: ProviderDefinition) -> tuple[str, ...]:
        """Delete credentials owned exclusively by a provider instance.

        References are treated as opaque store keys. Shared-reference detection
        must be performed by the caller before invoking this operation.
        """
        deleted: list[str] = []
        for reference in provider.secret_refs.values():
            try:
                if self._secret_store.delete(reference):
                    deleted.append(reference)
            except Exception as exc:
                # Cleanup failures must not disclose the secret-store reference
                # through an implicitly logged exception chain.
                raise ProviderCredentialResolutionError(
                    "Provider credential cleanup failed"
                ) from None
        return tuple(deleted)
