"""Fail-closed Provider Tool capability negotiation for ADR-080 CU-B-03.

Trusted adapter profiles define the maximum support surface. Provider declarations
are untrusted handshake data and can only narrow that surface; negotiation never
authorizes Tool execution or creates a dispatch path.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from agent.computer_use.provider_tool_contract import PROVIDER_TOOL_SCHEMA_VERSION
from agent.computer_use.provider_tool_registry import (
    MAX_TOOL_DEFINITIONS,
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)

_PROVIDER_ID = re.compile(r"^[a-z][a-z0-9_.-]{0,99}$")
_ADAPTER_ID = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")
_SCHEMA_VERSION = re.compile(r"^[0-9]{1,3}\.[0-9]{1,3}$")
_FINGERPRINT = re.compile(r"^[0-9a-f]{64}$")


class ProviderToolCapabilityError(ValueError):
    """A trusted profile or untrusted capability declaration is invalid."""


@dataclass(frozen=True, slots=True)
class TrustedProviderToolCapabilityProfile:
    """Backend-composed upper bound for one exact Provider/model destination.

    This profile must be built from trusted adapter configuration. It is not
    populated from Provider responses, model output, or generic task-specialty
    capability profiles.
    """

    provider_id: str
    model_id: str
    provider_fingerprint: str
    adapter_id: str
    tool_schema_versions: tuple[tuple[str, str], ...]
    tool_call_mode: str = "native"

    def __post_init__(self) -> None:
        if self.tool_call_mode not in ("native", "structured_output"):
            raise ProviderToolCapabilityError("tool_call_mode is unsupported")
        if self.tool_call_mode == "structured_output" and self.adapter_id != "openai_chat_completions_v1":
            raise ProviderToolCapabilityError("structured_output is supported only by OpenAI Chat Completions")
        if not isinstance(self.provider_id, str) or not _PROVIDER_ID.fullmatch(self.provider_id):
            raise ProviderToolCapabilityError("provider_id is invalid")
        if not isinstance(self.adapter_id, str) or not _ADAPTER_ID.fullmatch(self.adapter_id):
            raise ProviderToolCapabilityError("adapter_id is invalid")
        if (
            not isinstance(self.model_id, str)
            or not self.model_id
            or self.model_id != self.model_id.strip()
            or len(self.model_id) > 128
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in self.model_id)
        ):
            raise ProviderToolCapabilityError("model_id must be normalized bounded text")
        if (
            not isinstance(self.provider_fingerprint, str)
            or not _FINGERPRINT.fullmatch(self.provider_fingerprint)
        ):
            raise ProviderToolCapabilityError("provider_fingerprint must be a SHA-256 hex digest")
        if (
            not isinstance(self.tool_schema_versions, tuple)
            or len(self.tool_schema_versions) > MAX_TOOL_DEFINITIONS
        ):
            raise ProviderToolCapabilityError("tool_schema_versions must be a bounded immutable tuple")

        normalized: list[tuple[str, str]] = []
        for item in self.tool_schema_versions:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ProviderToolCapabilityError("each trusted Tool capability must be a name/version pair")
            name, version = item
            if not isinstance(name, str) or not _TOOL_NAME.fullmatch(name):
                raise ProviderToolCapabilityError("trusted Tool name is invalid")
            if not isinstance(version, str) or not _SCHEMA_VERSION.fullmatch(version):
                raise ProviderToolCapabilityError("trusted Tool schema version is invalid")
            normalized.append((name, version))
        if len({name for name, _ in normalized}) != len(normalized):
            raise ProviderToolCapabilityError("trusted Tool capability names must be unique")
        if tuple(sorted(normalized)) != self.tool_schema_versions:
            raise ProviderToolCapabilityError("trusted Tool capabilities must be canonically sorted")

    @classmethod
    def from_trusted(
        cls,
        *,
        provider_id: str,
        model_id: str,
        provider_fingerprint: str,
        adapter_id: str,
        tool_schema_versions: Mapping[str, str],
        tool_call_mode: str = "native",
    ) -> TrustedProviderToolCapabilityProfile:
        if not isinstance(tool_schema_versions, Mapping):
            raise ProviderToolCapabilityError("trusted Tool capabilities must be a mapping")
        if len(tool_schema_versions) > MAX_TOOL_DEFINITIONS:
            raise ProviderToolCapabilityError("trusted Tool capability set exceeds its limit")
        pairs = tuple(sorted(tool_schema_versions.items()))
        return cls(
            provider_id=provider_id,
            model_id=model_id,
            provider_fingerprint=provider_fingerprint,
            adapter_id=adapter_id,
            tool_schema_versions=pairs,
            tool_call_mode=tool_call_mode,
        )

    @property
    def tool_names(self) -> tuple[str, ...]:
        return tuple(name for name, _ in self.tool_schema_versions)

    def assert_destination(
        self,
        *,
        provider_id: str,
        model_id: str,
        provider_fingerprint: str,
    ) -> None:
        """Bind this trusted capability profile to the exact Session destination."""
        if (
            provider_id != self.provider_id
            or model_id != self.model_id
            or provider_fingerprint != self.provider_fingerprint
        ):
            raise ProviderToolCapabilityError("Provider Tool profile destination binding mismatch")


@dataclass(frozen=True, slots=True)
class ProviderToolCapabilityDeclaration:
    """Parsed but untrusted Provider handshake declaration."""

    tool_schema_versions: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.tool_schema_versions, tuple) or len(self.tool_schema_versions) > MAX_TOOL_DEFINITIONS:
            raise ProviderToolCapabilityError("Provider Tool capabilities must be a bounded immutable tuple")
        pairs: list[tuple[str, str]] = []
        for item in self.tool_schema_versions:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ProviderToolCapabilityError("Provider Tool capability entry is invalid")
            name, version = item
            if not isinstance(name, str) or not _TOOL_NAME.fullmatch(name):
                raise ProviderToolCapabilityError("Provider-declared Tool name is invalid")
            if not isinstance(version, str) or not _SCHEMA_VERSION.fullmatch(version):
                raise ProviderToolCapabilityError("Provider-declared Tool schema version is invalid")
            pairs.append((name, version))
        names = [name for name, _ in pairs]
        if len(names) != len(set(names)):
            raise ProviderToolCapabilityError("Provider Tool declaration contains duplicate names")
        if tuple(sorted(pairs)) != self.tool_schema_versions:
            raise ProviderToolCapabilityError("Provider Tool capabilities must be canonically sorted")

    @classmethod
    def from_untrusted(
        cls,
        value: Mapping[str, Any],
    ) -> ProviderToolCapabilityDeclaration:
        if not isinstance(value, Mapping) or set(value) != {"schema_version", "tools"}:
            raise ProviderToolCapabilityError("Provider capability declaration fields are invalid")
        if value.get("schema_version") != PROVIDER_TOOL_SCHEMA_VERSION:
            raise ProviderToolCapabilityError("Provider capability envelope version is unsupported")
        tools = value.get("tools")
        if not isinstance(tools, list) or len(tools) > MAX_TOOL_DEFINITIONS:
            raise ProviderToolCapabilityError("Provider Tool declaration must be a bounded array")

        pairs: list[tuple[str, str]] = []
        for item in tools:
            if not isinstance(item, Mapping) or set(item) != {"name", "schema_version"}:
                raise ProviderToolCapabilityError("Provider Tool declaration entry is invalid")
            name, version = item.get("name"), item.get("schema_version")
            if not isinstance(name, str) or not _TOOL_NAME.fullmatch(name):
                raise ProviderToolCapabilityError("Provider-declared Tool name is invalid")
            if not isinstance(version, str) or not _SCHEMA_VERSION.fullmatch(version):
                raise ProviderToolCapabilityError("Provider-declared Tool schema version is invalid")
            pairs.append((name, version))
        names = [name for name, _ in pairs]
        if len(names) != len(set(names)):
            raise ProviderToolCapabilityError("Provider Tool declaration contains duplicate names")
        return cls(tuple(sorted(pairs)))


@dataclass(frozen=True, slots=True)
class NegotiatedProviderToolCapabilities:
    """Read-only intersection for Provider advertisement, never execution authority."""

    provider_id: str
    model_id: str
    provider_fingerprint: str
    adapter_id: str
    advertised_tool_names: tuple[str, ...]
    unsupported_tool_names: tuple[str, ...]
    incompatible_schema_versions: tuple[tuple[str, str, str], ...]

    @property
    def is_empty(self) -> bool:
        return not self.advertised_tool_names


class ProviderToolCapabilityNegotiator:
    """Intersect untrusted Provider claims with trusted adapter and Tool registry bounds."""

    @staticmethod
    def negotiate(
        profile: TrustedProviderToolCapabilityProfile,
        declaration: ProviderToolCapabilityDeclaration,
        registry: ProviderToolSchemaRegistry,
    ) -> NegotiatedProviderToolCapabilities:
        if not isinstance(profile, TrustedProviderToolCapabilityProfile):
            raise TypeError("profile must be a trusted Backend capability profile")
        if not isinstance(declaration, ProviderToolCapabilityDeclaration):
            raise TypeError("declaration must be parsed Provider capability data")
        if not isinstance(registry, ProviderToolSchemaRegistry):
            raise TypeError("registry must be the trusted Provider Tool schema registry")

        trusted = dict(profile.tool_schema_versions)
        registered = set(registry.names)
        if not set(trusted).issubset(registered):
            raise ProviderToolCapabilityError(
                "trusted adapter profile references a Tool absent from the closed schema registry"
            )
        for name, version in trusted.items():
            definition = registry.resolve(name)
            if not isinstance(definition, ProviderToolDefinition) or definition.schema_version != version:
                raise ProviderToolCapabilityError(
                    "trusted adapter profile and Tool registry schema versions disagree"
                )

        advertised: list[str] = []
        unsupported: list[str] = []
        incompatible: list[tuple[str, str, str]] = []
        for name, claimed_version in declaration.tool_schema_versions:
            required_version = trusted.get(name)
            if required_version is None:
                unsupported.append(name)
            elif claimed_version != required_version:
                incompatible.append((name, claimed_version, required_version))
            else:
                advertised.append(name)

        return NegotiatedProviderToolCapabilities(
            provider_id=profile.provider_id,
            model_id=profile.model_id,
            provider_fingerprint=profile.provider_fingerprint,
            adapter_id=profile.adapter_id,
            advertised_tool_names=tuple(sorted(advertised)),
            unsupported_tool_names=tuple(sorted(unsupported)),
            incompatible_schema_versions=tuple(sorted(incompatible)),
        )
