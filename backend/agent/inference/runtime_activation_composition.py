"""Explicit release composition for managed runtime activation.

This module wires only caller-reviewed probes and the consent provider's
trust-verified candidate lookup. It performs no manifest fetch, installation,
activation or startup recovery during composition.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from agent.inference.runtime_activation import (
    CapabilityProbe,
    HealthCheck,
    RuntimeActivationManager,
)
from agent.inference.runtime_activation_controller import (
    InstalledRuntimeClosureResolver,
    RuntimeActivationController,
)
from agent.inference.runtime_consent_provider import RuntimeConsentCandidateProvider
from agent.inference.runtime_packages import PlatformTarget


def build_runtime_activation_controller(
    *,
    candidate_provider: RuntimeConsentCandidateProvider,
    target: PlatformTarget,
    health_check: HealthCheck,
    capability_probe: CapabilityProbe,
    primary_runtime_id: str = "llama.cpp-cli",
) -> RuntimeActivationController:
    """Build a controller only when release trust/replay and probes are supplied.

    Provider context initialization reads release configuration and opens the
    existing replay checkpoint, but does not fetch a manifest or provision state.
    The candidate lookup performs fresh signed-catalog resolution only when an
    explicit activation request is made.
    """
    if not isinstance(candidate_provider, RuntimeConsentCandidateProvider):
        raise TypeError("runtime_consent_candidate_provider_required")
    if not isinstance(target, PlatformTarget):
        raise TypeError("runtime_target_required")
    if not callable(health_check) or not callable(capability_probe):
        raise TypeError("release_owned_bounded_runtime_probes_required")
    if not isinstance(primary_runtime_id, str) or not primary_runtime_id.strip():
        raise ValueError("primary_runtime_id_required")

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
    return RuntimeActivationController(
        manager=manager,
        target=target,
        primary_runtime_id=primary_runtime_id,
        closure_resolver=resolver,
        health_check=health_check,
        capability_probe=capability_probe,
    )


def configure_runtime_activation_controller(
    app: Any,
    *,
    target: PlatformTarget,
    health_check: HealthCheck,
    capability_probe: CapabilityProbe,
    primary_runtime_id: str = "llama.cpp-cli",
) -> RuntimeActivationController:
    """Install an explicitly composed controller into a FastAPI app's state.

    Intended for a release bootstrap after its platform-specific, bounded,
    non-shell probes are constructed. Missing trust/replay configuration or
    invalid storage raises and leaves the app's controller unset.
    """
    state = getattr(app, "state", None)
    if state is None:
        raise TypeError("fastapi_application_state_required")
    if getattr(state, "runtime_activation_lifecycle_started", False):
        raise RuntimeError("runtime_activation_composition_after_startup_forbidden")
    if getattr(state, "runtime_activation_controller", None) is not None:
        raise RuntimeError("runtime_activation_controller_already_configured")
    provider = getattr(state, "runtime_consent_candidate_provider", None)
    controller = build_runtime_activation_controller(
        candidate_provider=provider,
        target=target,
        health_check=health_check,
        capability_probe=capability_probe,
        primary_runtime_id=primary_runtime_id,
    )
    state.runtime_activation_controller = controller
    state.runtime_activation_recovery_error = None
    return controller
