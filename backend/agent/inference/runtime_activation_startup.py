"""Fail-closed startup orchestration for managed runtime activation recovery."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from agent.inference.managed_storage import (
    ManagedInferenceStorage,
    ManagedInferenceStorageError,
)
from agent.inference.runtime_manifest_v2_installer import (
    RuntimeManifestV2Installer,
    RuntimeV2InstallError,
)

logger = logging.getLogger(__name__)

_VALID_RECOVERY_RESULTS = frozenset({"active", "rolled_back", "deactivated"})


async def recover_runtime_activation_at_startup(app: Any) -> str:
    """Run configured activation recovery before the application serves requests.

    Recovery executes off the event loop. Only the manager's documented terminal
    results are accepted; a missing controller, missing method, unexpected result
    or exception leaves lifecycle APIs fail-closed through the app-state error.
    """
    state = getattr(app, "state", None)
    if state is None:
        raise TypeError("fastapi_application_state_required")

    state.runtime_activation_recovery_error = None
    state.runtime_activation_recovery_status = "not_configured"
    controller = getattr(state, "runtime_activation_controller", None)
    if controller is None:
        return "not_configured"

    recover = getattr(controller, "recover", None)
    if not callable(recover):
        state.runtime_activation_recovery_status = "failed"
        state.runtime_activation_recovery_error = "recovery_unavailable"
        return "failed"

    try:
        result = await asyncio.to_thread(recover)
    except Exception:
        state.runtime_activation_recovery_status = "failed"
        state.runtime_activation_recovery_error = "recovery_failed"
        logger.exception("Managed runtime startup recovery failed")
        return "failed"

    if not isinstance(result, str) or result not in _VALID_RECOVERY_RESULTS:
        state.runtime_activation_recovery_status = "failed"
        state.runtime_activation_recovery_error = "recovery_result_invalid"
        logger.error("Managed runtime startup recovery returned an invalid result")
        return "failed"

    state.runtime_activation_recovery_status = result
    return result


async def recover_runtime_installations_at_startup(app: Any) -> str:
    """Clean abandoned installer-owned artifacts before serving lifecycle requests.

    Missing/unprovisioned app storage is a no-op. Recovery never provisions roots
    and never deletes entries without the installer's exact ownership markers.
    """
    state = getattr(app, "state", None)
    if state is None:
        raise TypeError("fastapi_application_state_required")
    state.runtime_install_recovery_status = "not_configured"
    try:
        storage = ManagedInferenceStorage.from_environment()
        if not storage.app_state_root.is_dir():
            return "not_configured"
        if storage.runtime_root.is_symlink():
            state.runtime_install_recovery_status = "failed"
            return "failed"
        await asyncio.to_thread(
            RuntimeManifestV2Installer.recover_abandoned_installations,
            app_state_root=storage.app_state_root,
            runtime_root=storage.runtime_root,
        )
    except ManagedInferenceStorageError:
        return "not_configured"
    except (RuntimeV2InstallError, OSError, RuntimeError, ValueError):
        state.runtime_install_recovery_status = "failed"
        logger.exception("Managed runtime installation recovery failed")
        return "failed"
    state.runtime_install_recovery_status = "recovered"
    return "recovered"


async def reconcile_stable_diffusion_cpp_at_startup(app: Any) -> str:
    """Activate one already-installed stable-diffusion.cpp release after its local probe."""
    state = getattr(app, "state", None)
    if state is None:
        raise TypeError("fastapi_application_state_required")
    state.stable_diffusion_cpp_startup_status = "not_configured"
    if getattr(state, "runtime_install_recovery_status", None) == "failed":
        state.stable_diffusion_cpp_startup_status = "blocked"
        return "blocked"
    try:
        storage = ManagedInferenceStorage.from_environment()
        if (
            not storage.app_state_root.is_dir()
            or not storage.runtime_root.is_dir()
            or storage.runtime_root.is_symlink()
        ):
            return "not_configured"
        result = await asyncio.to_thread(
            RuntimeManifestV2Installer.reconcile_stable_diffusion_cpp_at_startup,
            app_state_root=storage.app_state_root,
            runtime_root=storage.runtime_root,
        )
    except ManagedInferenceStorageError:
        return "not_configured"
    except (RuntimeV2InstallError, OSError, RuntimeError, ValueError):
        state.stable_diffusion_cpp_startup_status = "failed"
        logger.exception("stable-diffusion.cpp startup reconciliation failed")
        return "failed"
    state.stable_diffusion_cpp_startup_status = result
    if result not in {"active", "not_installed", "unsupported_host"}:
        logger.warning("stable-diffusion.cpp startup reconciliation: %s", result)
    return result


