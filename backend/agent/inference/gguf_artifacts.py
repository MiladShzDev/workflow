"""Classification for GGUF files that are not standalone text-generation models."""

from __future__ import annotations

import re
from pathlib import Path


_AUXILIARY_NAME = re.compile(r"(?:^|_)(?:mmproj|projector)(?:_|$)")


def is_auxiliary_gguf_artifact(filename: object) -> bool:
    """Return true for multimodal projector sidecars, never standalone chat models."""
    if not isinstance(filename, str) or not filename.strip():
        return False
    name = Path(filename.replace("\\", "/")).name.lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", name)
    return "mmproj" in name or _AUXILIARY_NAME.search(normalized) is not None
