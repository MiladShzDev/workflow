"""Explicit release composition for managed runtime activation.

Probe policies are resolved from the trust-verified signed manifest and bound
to the exact installed artifact. Composition performs no manifest fetch,
installation, activation or startup recovery.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from agent.inference.runtime_activation import RuntimeActivationManager
from agent.inference.runtime_activation_controller import (
    InstalledRuntimeClosureResolver,
    RuntimeActivationController,
)
from agent.inference.runtime_consent_provider import RuntimeConsentCandidateProvider
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_probe_callbacks import (
    RuntimeProbeCallbacks,
    TrustedRuntimeProbePolicyResolver,
)
from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
)
from agent.inference.video_runtime_resolution import (
    VideoRuntimeCompatibilityResolver,
)


def build_runtime_activation_controller(
    *,
    candidate_provider: RuntimeConsentCandidateProvider,
    target: PlatformTarget,
    video_driver_registry: VideoGenerationExecutionRegistry,
    primary_runtime_id: str = "llama.cpp-cli",
) -> RuntimeActivationController:
    """Build a controller when release trust/replay configuration is available.

    Provider context initialization reads release configuration and opens the
    existing replay checkpoint, but does not fetch a manifest or provision state.
    Candidate and probe-policy lookups perform signed-catalog resolution only
    during an explicit activation or recovery operation.
    """
    if not isinstance(candidate_provider, RuntimeConsentCandidateProvider):
        raise TypeError("runtime_consent_candidate_provider_required")
    if not isinstance(target, PlatformTarget):
        raise TypeError("runtime_target_required")
    if not isinstance(primary_runtime_id, str) or not primary_runtime_id.strip():
        raise ValueError("primary_runtime_id_required")
    if not isinstance(video_driver_registry, VideoGenerationExecutionRegistry):
        raise TypeError("trusted_video_generation_driver_registry_required")

    storage = candidate_provider.activation_storage()
    state_root = Path(storage.app_state_root)
    runtime_root = Path(storage.runtime_root)
    if (
        not state_root.is_absolute()
        or state_root.is_symlink()
        or not state_root.is_dir()
        or not runtime_root.is_absolute()
        or runtime_root.is_symlink()
        or runtime_root.parent.resolve() != state_root.resolve()
        or (runtime_root.exists() and not runtime_root.is_dir())
    ):
        raise ValueError("unsafe_runtime_activation_storage")

    manager = RuntimeActivationManager(
        app_state_root=state_root,
        runtime_root=runtime_root,
    )
    resolver = InstalledRuntimeClosureResolver(
        registry=manager.registry,
        target=target,
        candidate_lookup=candidate_provider.resolve_trusted_candidate,
    )
    policy_resolver = TrustedRuntimeProbePolicyResolver(
        policy_lookup=candidate_provider.resolve_trusted_probe_policy,
    )
    probes = RuntimeProbeCallbacks(
        registry=manager.registry,
        runtime_root=runtime_root,
        policy_lookup=policy_resolver,
    )
    controller = RuntimeActivationController(
        manager=manager,
        target=target,
        primary_runtime_id=primary_runtime_id,
        closure_resolver=resolver,
        health_check=probes.health_check,
        capability_probe=probes.capability_probe,
    )
    # Share the exact registry, trusted catalog closure and signed probe callbacks.
    # This composes a read-only video readiness resolver; it does not activate or
    # advertise a video Runtime when no signed candidate and probe policy exist.
    controller.video_runtime_compatibility_resolver = VideoRuntimeCompatibilityResolver(
        registry=manager.registry,
        runtime_root=runtime_root,
        closure_resolver=resolver,
        probes=probes,
        driver_registry=video_driver_registry,
    )
    return controller


def configure_runtime_activation_controller(
    app: Any,
    *,
    target: PlatformTarget,
    primary_runtime_id: str = "llama.cpp-cli",
) -> RuntimeActivationController:
    """Install an explicitly composed controller into a FastAPI app's state.

    The provider supplies signed probe policies from the trust-verified manifest.
    Missing trust/replay configuration or invalid storage raises and leaves the
    app's controller unset.
    """
    state = getattr(app, "state", None)
    if state is None:
        raise TypeError("fastapi_application_state_required")
    if getattr(state, "runtime_activation_lifecycle_started", False):
        raise RuntimeError("runtime_activation_composition_after_startup_forbidden")
    if getattr(state, "runtime_activation_controller", None) is not None:
        raise RuntimeError("runtime_activation_controller_already_configured")
    if getattr(state, "video_runtime_compatibility_resolver", None) is not None:
        raise RuntimeError("video_runtime_compatibility_resolver_already_configured")
    provider = getattr(state, "runtime_consent_candidate_provider", None)
    video_driver_registry = getattr(state, "video_generation_execution_registry", None)
    if not isinstance(video_driver_registry, VideoGenerationExecutionRegistry):
        raise TypeError("trusted_video_generation_driver_registry_required")
    controller = build_runtime_activation_controller(
        candidate_provider=provider,
        target=target,
        video_driver_registry=video_driver_registry,
        primary_runtime_id=primary_runtime_id,
    )
    state.runtime_activation_controller = controller
    state.video_runtime_compatibility_resolver = (
        controller.video_runtime_compatibility_resolver
    )
    state.runtime_activation_recovery_error = None
    return controller
