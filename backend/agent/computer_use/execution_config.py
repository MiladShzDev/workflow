"""Local operator-controlled gate for Computer Use execution."""
from __future__ import annotations

import os
import sys


_EXECUTION_OPT_IN_ENV = "MYAGENT_COMPUTER_USE_EXECUTION_ENABLED"


def computer_use_execution_enabled(*, platform_name: str | None = None) -> bool:
    """Return true only for an explicit local operator opt-in on macOS.

    The exact lowercase value 'true' is required. Provider/API payloads do
    not participate in this decision. TCC readiness and product acceptance
    remain independent requirements.
    """
    current_platform = sys.platform if platform_name is None else platform_name
    if current_platform != 'darwin':
        return False
    return os.environ.get(_EXECUTION_OPT_IN_ENV) == 'true'
