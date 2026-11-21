"""Native inference foundation and explicit runtime package contracts."""

from agent.inference.gguf_parser import GGUFMetadata, GGUFMetadataParser, GGUFParseError
from agent.inference.gguf_planning import GGUFPlanningResult, GGUFPlanningService
from agent.inference.inspector import ModelInspector
from agent.inference.llama_cpp_adapter import LlamaCppCliAdapter, RuntimeAdapterError
from agent.inference.models import (
    ModelInspection,
    ModelFormat,
    ResourceEstimate,
    RuntimeResolution,
    SystemProfile,
)
from agent.inference.planner import ResourcePlanner
from agent.inference.runtime import RuntimeRegistry
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
    RuntimeRecord,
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
from agent.inference.system_profiler import SystemProfiler

__all__ = [
    "GGUFMetadata",
    "GGUFMetadataParser",
    "GGUFParseError",
    "GGUFPlanningResult",
    "GGUFPlanningService",
    "LlamaCppCliAdapter",
    "ModelFormat",
    "ModelInspection",
    "ModelInspector",
    "PlatformCapabilityDetector",
    "PlatformTarget",
    "ResourceEstimate",
    "ResourcePlanner",
    "RuntimeAdapterError",
    "ManifestReplayState",
    "DurableManifestReplayStore",
    "RuntimeManifestReplayStoreError",
    "RuntimeManifestTrustStore",
    "RuntimeManifestTrustStoreError",
    "RuntimeManifestSignatureVerifier",
    "RuntimeManifestVerificationError",
    "VerifiedRuntimeManifest",
    "RuntimeManifestError",
    "RuntimePackage",
    "RuntimePackageManifest",
    "RuntimeRegistry",
    "ManagedRuntimeRegistry",
    "ManagedRuntimeRegistryError",
    "RuntimeRecord",
    "RuntimeResolution",
    "SystemProfile",
    "TrustedRuntimePackageManifest",
    "TrustedRuntimePackageManifestError",
    "TrustedRuntimePackageManifestLoader",
    "SystemProfiler",
]
