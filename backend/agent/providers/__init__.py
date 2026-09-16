"""Dynamic provider platform primitives."""

from agent.providers.credential_resolver import (
    ProviderCredentialResolutionError,
    ProviderCredentialResolver,
    ResolvedProviderCredentials,
)
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.native_secrets import (
    NativeSecretStore,
    NativeSecretStoreError,
    PlatformSecretStoreConfig,
    create_platform_secret_store,
)
from agent.providers.registry import ProviderRegistry
from agent.providers.secrets import InMemorySecretStore, SecretReference, SecretStore

__all__ = [
    "ProviderDefinition",
    "ProviderType",
    "ProviderRegistry",
    "InMemorySecretStore",
    "SecretReference",
    "SecretStore",
    "NativeSecretStore",
    "NativeSecretStoreError",
    "PlatformSecretStoreConfig",
    "create_platform_secret_store",
    "ProviderCredentialResolver",
    "ProviderCredentialResolutionError",
    "ResolvedProviderCredentials",
]
