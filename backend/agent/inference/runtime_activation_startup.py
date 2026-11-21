"""Fail-closed startup orchestration for managed runtime activation recovery."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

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
