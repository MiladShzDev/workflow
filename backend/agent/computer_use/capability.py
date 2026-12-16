"""Shared, side-effect-free capability declarations for local Computer Use adapters.

This contract advertises what a trusted adapter can provide. It deliberately
contains no dispatch method: executable operations continue through
ActionProtocol -> ActionValidator -> ActionExecutor and the existing approval
boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re
from typing import Protocol, runtime_checkable


_IDENTIFIER_PATTERN = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")


def _validate_identifier(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not _IDENTIFIER_PATTERN.fullmatch(value):
        raise ValueError(
            f"{field_name} must be a lowercase identifier of at most 64 characters"
        )


class CapabilityAccessMode(str, Enum):
    """Effect category; policy, not adapter metadata, grants permission."""

    READ_ONLY = "read_only"
    MUTATION = "mutation"


@dataclass(frozen=True)
class CapabilityDescriptor:
    """Immutable declaration of one capability exposed by a local adapter."""

    capability_id: str
    operations: tuple[str, ...]
    target_kinds: tuple[str, ...]
    access_mode: CapabilityAccessMode

    def __post_init__(self) -> None:
        _validate_identifier(self.capability_id, "capability_id")
        if not isinstance(self.access_mode, CapabilityAccessMode):
            raise ValueError("access_mode must be a CapabilityAccessMode")

        for field_name in ("operations", "target_kinds"):
            values = getattr(self, field_name)
            if not isinstance(values, tuple) or not values:
                raise ValueError(f"{field_name} must be a non-empty tuple")
            for value in values:
                _validate_identifier(value, field_name)
            if len(values) != len(set(values)):
                raise ValueError(f"{field_name} must not contain duplicates")
            # Canonical ordering makes declarations stable for comparison,
            # hashing by callers and deterministic routing in the next slice.
            object.__setattr__(self, field_name, tuple(sorted(values)))


@runtime_checkable
class ComputerUseCapabilityAdapter(Protocol):
    """Read-only adapter capability surface for trusted runtime registration.

    Implementations expose a stable adapter identifier and immutable
    descriptors. Provider-supplied values must never be used to construct,
    select or replace an adapter. This protocol intentionally does not expose
    execute/dispatch methods; ActionProtocol, ActionValidator, ActionExecutor
    and approval remain the only action execution path.
    """

    @property
    def adapter_id(self) -> str:
        """Stable lowercase identifier assigned by trusted application code."""

    @property
    def capabilities(self) -> tuple[CapabilityDescriptor, ...]:
        """Capabilities available for the adapter's configured local target."""
