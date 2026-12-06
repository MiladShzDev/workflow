"""Native inference foundation and explicit runtime package contracts."""

from agent.inference.bundled_runtime_inference_adapters import (
    BundledRuntimeInferenceAdapter,
    RuntimeInferenceAdapterUnavailableError,
    build_bundled_runtime_inference_adapters,
)
from agent.inference.gguf_compatibility_inspector import (
    GGUFArrayFingerprint,
    GGUFCompatibilityInspectionError,
    GGUFCompatibilityInspector,
    GGUFCompatibilityInventory,
    GGUFTensorInfo,
)
from agent.inference.gguf_parser import GGUFMetadata, GGUFMetadataParser, GGUFParseError
from agent.inference.gguf_planning import GGUFPlanningResult, GGUFPlanningService
from agent.inference.inspector import ModelInspector
from agent.inference.llama_cpp_adapter import LlamaCppCliAdapter, RuntimeAdapterError
from agent.inference.model_runtime_compatibility import (
    CapabilityRequirement,
    CompatibilityStatus,
    ModelCapabilityRequirements,
    ModelRuntimeCompatibilityError,
    ModelRuntimeInspection,
    ModelRuntimeInspector,
    ModelTask,
    RuntimeCapabilityProfile,
    RuntimeCompatibilityRejection,
    RuntimeCompatibilityResolution,
    RuntimeCompatibilityResolver,
    UnsupportedModelState,
)
from agent.inference.models import (
    ModelFormat,
    ModelInspection,
    ResourceEstimate,
    RuntimeResolution,
    SystemProfile,
)
from agent.inference.planner import ResourcePlanner
from agent.inference.runtime import RuntimeRegistry
from agent.inference.runtime_activation import (
    RuntimeActivationError,
    RuntimeActivationManager,
)
from agent.inference.runtime_activation_controller import (
    InstalledRuntimeClosureResolver,
    ResolvedRuntimeActivation,
    RuntimeActivationController,
)
from agent.inference.runtime_catalog import (
    RuntimeCatalogCandidate,
    RuntimeCatalogRejection,
    RuntimeCatalogResolution,
    RuntimeCatalogResolutionError,
    TrustedRuntimeCatalogResolver,
)
from agent.inference.runtime_consent_workflow import (
    RuntimeConsentDecision,
    RuntimeConsentDecisionStore,
    RuntimeConsentIdentity,
    RuntimeConsentReview,
    RuntimeConsentWorkflowError,
)
from agent.inference.runtime_inference_adapters import (
    ManagedRuntimeInferenceAdapterRegistry,
    RuntimeInferenceHostTarget,
)
from agent.inference.runtime_manifest_loader import (
    TrustedRuntimePackageManifest,
    TrustedRuntimePackageManifestError,
    TrustedRuntimePackageManifestLoader,
)
from agent.inference.runtime_manifest_signatures import (
    ManifestReplayState,
    RuntimeManifestSignatureVerifier,
    RuntimeManifestVerificationError,
    VerifiedRuntimeManifest,
)
from agent.inference.runtime_manifest_trust import (
    DurableManifestReplayStore,
    RuntimeManifestReplayStoreError,
    RuntimeManifestTrustStore,
    RuntimeManifestTrustStoreError,
)
from agent.inference.runtime_packages import (
    PlatformCapabilityDetector,
    PlatformTarget,
    RuntimeManifestError,
    RuntimePackage,
    RuntimePackageManifest,
)
from agent.inference.runtime_probe_callbacks import (
    RuntimeProbeCallbacks,
    RuntimeProbePolicy,
    RuntimeProbePolicyError,
    TrustedRuntimeProbePolicyResolver,
    runtime_probe_record_identity,
)
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
    RuntimeRecord,
)
from agent.inference.system_profiler import SystemProfiler

__all__ = [
    "BundledRuntimeInferenceAdapter",
    "CapabilityRequirement",
    "CompatibilityStatus",
    "DurableManifestReplayStore",
    "GGUFArrayFingerprint",
    "GGUFCompatibilityInspectionError",
    "GGUFCompatibilityInspector",
    "GGUFCompatibilityInventory",
    "GGUFTensorInfo",
    "GGUFMetadata",
    "GGUFMetadataParser",
    "GGUFParseError",
    "GGUFPlanningResult",
    "GGUFPlanningService",
    "InstalledRuntimeClosureResolver",
    "LlamaCppCliAdapter",
    "ManagedRuntimeInferenceAdapterRegistry",
    "ManagedRuntimeRegistry",
    "ManagedRuntimeRegistryError",
    "ManifestReplayState",
    "ModelCapabilityRequirements",
    "ModelFormat",
    "ModelInspection",
    "ModelInspector",
    "ModelRuntimeCompatibilityError",
    "ModelRuntimeInspection",
    "ModelRuntimeInspector",
    "ModelTask",
    "PlatformCapabilityDetector",
    "PlatformTarget",
    "ResolvedRuntimeActivation",
    "ResourceEstimate",
    "ResourcePlanner",
    "RuntimeActivationController",
    "RuntimeActivationError",
    "RuntimeActivationManager",
    "RuntimeAdapterError",
    "RuntimeCapabilityProfile",
    "RuntimeCatalogCandidate",
    "RuntimeCatalogRejection",
    "RuntimeCatalogResolution",
    "RuntimeCatalogResolutionError",
    "RuntimeCompatibilityRejection",
    "RuntimeCompatibilityResolution",
    "RuntimeCompatibilityResolver",
    "RuntimeConsentDecision",
    "RuntimeConsentDecisionStore",
    "RuntimeConsentIdentity",
    "RuntimeConsentReview",
    "RuntimeConsentWorkflowError",
    "RuntimeInferenceAdapterUnavailableError",
    "RuntimeInferenceHostTarget",
    "RuntimeManifestError",
    "RuntimeManifestReplayStoreError",
    "RuntimeManifestSignatureVerifier",
    "RuntimeManifestTrustStore",
    "RuntimeManifestTrustStoreError",
    "RuntimeManifestVerificationError",
    "RuntimePackage",
    "RuntimePackageManifest",
    "RuntimeProbeCallbacks",
    "RuntimeProbePolicy",
    "RuntimeProbePolicyError",
    "RuntimeRecord",
    "RuntimeRegistry",
    "RuntimeResolution",
    "SystemProfile",
    "SystemProfiler",
    "TrustedRuntimeCatalogResolver",
    "TrustedRuntimePackageManifest",
    "TrustedRuntimePackageManifestError",
    "TrustedRuntimePackageManifestLoader",
    "TrustedRuntimeProbePolicyResolver",
    "UnsupportedModelState",
    "VerifiedRuntimeManifest",
    "build_bundled_runtime_inference_adapters",
    "runtime_probe_record_identity",
]
