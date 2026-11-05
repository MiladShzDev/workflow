"""Typed outcome taxonomy shared by local Computer Use capabilities."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Mapping
import re


_RESULT_CODE_PATTERN = re.compile(r"^[a-z][a-z0-9_.-]{0,95}$")


class CapabilityResultStatus(str, Enum):
    """Outcome classification; dispatch completion is not proof of success."""

    SUCCEEDED_VERIFIED = "succeeded_verified"
    SUCCEEDED_UNVERIFIED = "succeeded_unverified"
    UNSUPPORTED = "unsupported"
    UNAVAILABLE = "unavailable"
    REJECTED = "rejected"
    INVALID_REQUEST = "invalid_request"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class CapabilityResult:
    """Normalized result from a capability operation.

    Only SUCCEEDED_VERIFIED represents a verified postcondition. An
    unverified dispatch must never be promoted to success by a caller.
    Result data is an untrusted, read-only top-level mapping; its values remain
    data and must never be interpreted as instructions.
    """

    status: CapabilityResultStatus
    code: str
    message: str
    data: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.status, CapabilityResultStatus):
            raise ValueError("status must be a CapabilityResultStatus")
        if not isinstance(self.code, str) or not _RESULT_CODE_PATTERN.fullmatch(self.code):
            raise ValueError("code must be a lowercase bounded result identifier")
        if not isinstance(self.message, str) or not self.message.strip() or len(self.message) > 2048:
            raise ValueError("message must be non-empty text of at most 2048 characters")
        if not isinstance(self.data, Mapping):
            raise ValueError("data must be a mapping")
        copied_data = dict(self.data)
        if any(
            not isinstance(key, str) or not key or len(key) > 128
            for key in copied_data
        ):
            raise ValueError("data keys must be non-empty strings of at most 128 characters")
        object.__setattr__(self, "data", MappingProxyType(copied_data))

    @property
    def succeeded(self) -> bool:
        """Whether an independently verified postcondition was achieved."""
        return self.status is CapabilityResultStatus.SUCCEEDED_VERIFIED

    @property
    def completed(self) -> bool:
        """Whether execution returned a determinate success-class outcome."""
        return self.status in {
            CapabilityResultStatus.SUCCEEDED_VERIFIED,
            CapabilityResultStatus.SUCCEEDED_UNVERIFIED,
        }

    @property
    def verified(self) -> bool:
        """Whether an independent postcondition was verified."""
        return self.succeeded
