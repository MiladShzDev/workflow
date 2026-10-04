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
from agent.providers.capabilities import (
    get_capabilities,
    has_capability,
    providers_for_capability,
)
from agent.providers.capability_profile_service import CapabilityProfileService, default_capability_profile_service
from agent.providers.profile_persistence import CapabilityProfileStore
from agent.providers.intelligence import (
    CapabilityEvidence,
    CapabilityProfile,
    CapabilityProfileBuilder,
    EvidenceSource,
    ProviderCapabilityRegistry,
)
from agent.providers.health import (
    ProviderFailureKind,
    ProviderHealth,
    ProviderHealthState,
    ProviderHealthTracker,
)
from agent.providers.quota import ProviderQuota, ProviderQuotaTracker
from agent.providers.routing import (
    RoutingCandidate,
    RoutingDecision,
    RoutingPolicy,
    TaskRouter,
    TaskRoutingRequirements,
)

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
    "CapabilityEvidence",
    "CapabilityProfile",
    "CapabilityProfileBuilder",
    "EvidenceSource",
    "ProviderCapabilityRegistry",
    "CapabilityProfileStore",
    "CapabilityProfileService",
    "default_capability_profile_service",
    "ProviderFailureKind",
    "ProviderHealth",
    "ProviderHealthState",
    "ProviderHealthTracker",
    "ProviderQuota",
    "ProviderQuotaTracker",
    "RoutingCandidate",
    "RoutingDecision",
    "RoutingPolicy",
    "TaskRouter",
    "TaskRoutingRequirements",
    "get_capabilities",
    "has_capability",
    "providers_for_capability",
]
