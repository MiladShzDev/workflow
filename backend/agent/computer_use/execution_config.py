"""Explicit, platform-scoped opt-in for local Computer Use Action execution."""
from __future__ import annotations

import os
import sys
from collections.abc import Mapping


def computer_use_execution_enabled(
    environ: Mapping[str, str] | None = None,
    *,
    platform_name: str | None = None,
) -> bool:
    """Enable only after an operator explicitly opts in on macOS.

    The default is always disabled. This flag is not a substitute for TCC
    permission checks or local end-to-end acceptance; it is the final
    operator-controlled switch after those prerequisites have passed.
    """
    environment = os.environ if environ is None else environ
    current_platform = sys.platform if platform_name is None else platform_name
    configured = environment.get("MYAGENT_COMPUTER_USE_EXECUTION_ENABLED", "")
    return (
        current_platform == "darwin"
        and isinstance(configured, str)
        and configured.strip().lower() == "true"
    )
