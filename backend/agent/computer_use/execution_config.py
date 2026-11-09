"""Platform capability detection for local Computer Use execution."""
from __future__ import annotations

import sys


def computer_use_execution_enabled(*, platform_name: str | None = None) -> bool:
    """Computer Use execution is available by default on macOS.

    OS permissions, per-action approval, request identity, ActionProtocol,
    ActionValidator and adapter-level checks remain independently enforced.
    """
    current_platform = sys.platform if platform_name is None else platform_name
    return current_platform == "darwin"
