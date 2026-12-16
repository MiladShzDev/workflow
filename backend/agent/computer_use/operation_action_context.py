"""Ephemeral trusted context for one admitted durable Operation Action."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True, slots=True)
class OperationActionTrustedContext:
    """Backend-only values that must never be reconstructed from Provider parameters."""

    operation_id: str
    action_id: str
    request_id: str
    conversation_id: str
    operation_record: Mapping[str, Any]
    request_state: Mapping[str, Any]
    approved_text: str | None = field(default=None, repr=False, compare=False)
