"""Session-bound Provider Tool adapter handshake boundary for ADR-080 CU-B.

Adapters may report only untrusted capability declarations. This interface does
not expose Tool invocation or execution; negotiated capabilities are descriptive
and must not be treated as Tool-call admission.
"""
from __future__ import annotations

import inspect
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
    ProviderToolCapabilityDeclaration,
    ProviderToolCapabilityError,
    ProviderToolCapabilityNegotiator,
    TrustedProviderToolCapabilityProfile,
)
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry

_SESSION_ID = re.compile(r"^[0-9a-f]{32}$")
_ADAPTER_ID = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
_ACTIVE_HANDSHAKE_STATUSES = frozenset({"created", "active"})


class ProviderToolAdapterError(ValueError):
    """The trusted adapter handshake boundary is invalid or unavailable."""


class ProviderToolAdapter(Protocol):
    """Minimal adapter contract for capability discovery only.

    Concrete adapters own provider-specific protocol details and return raw,
    untrusted handshake data. Tool invocation is intentionally not part of this
    CU-B interface; execution/admission belongs to later ADR-080 boundaries.
    """

    @property
    def adapter_id(self) -> str:
        """Stable trusted adapter identifier."""

    async def discover_tool_capabilities(
        self,
        *,
        provider_id: str,
        model_id: str,
    ) -> Mapping[str, Any]:
        """Return the Provider's untrusted versioned capability declaration."""


@dataclass(frozen=True, slots=True)
class SessionBoundProviderToolCapabilities:
    """Negotiated descriptive capabilities bound to one Session revision."""

    session_id: str
    session_revision: int
    provider_id: str
    model_id: str
    provider_fingerprint: str
    adapter_id: str
    negotiated: NegotiatedProviderToolCapabilities
    tool_call_mode: str = "native"

    def __post_init__(self) -> None:
        if not isinstance(self.session_id, str) or not _SESSION_ID.fullmatch(self.session_id):
            raise ProviderToolAdapterError("Negotiated Session identity is invalid")
        if type(self.session_revision) is not int or self.session_revision < 0:
            raise ProviderToolAdapterError("Negotiated Session revision is invalid")
        if self.tool_call_mode not in ("native", "structured_output"):
            raise ProviderToolAdapterError("Negotiated Tool-call mode is invalid")
        if self.tool_call_mode == "structured_output" and self.adapter_id != "openai_chat_completions_v1":
            raise ProviderToolAdapterError("Structured output requires the OpenAI Chat Completions adapter")
        if (
            not isinstance(self.adapter_id, str)
            or not _ADAPTER_ID.fullmatch(self.adapter_id)
            or not isinstance(self.negotiated, NegotiatedProviderToolCapabilities)
        ):
            raise ProviderToolAdapterError("Negotiated Provider Tool adapter result is invalid")
        if (
            self.negotiated.provider_id != self.provider_id
            or self.negotiated.model_id != self.model_id
            or self.negotiated.provider_fingerprint != self.provider_fingerprint
            or self.negotiated.adapter_id != self.adapter_id
        ):
            raise ProviderToolAdapterError("Negotiated capability destination binding is inconsistent")

    @property
    def advertised_tool_names(self) -> tuple[str, ...]:
        """Canonical Tool ceiling used by the shared admission boundary."""
        return self.negotiated.advertised_tool_names

    def assert_current_session(
        self,
        session: Mapping[str, Any],
        *,
        now: datetime | None = None,
    ) -> None:
        _validate_session_for_handshake(session, now=now)
        if (
            session.get("session_id") != self.session_id
            or session.get("revision") != self.session_revision
            or session.get("provider_id") != self.provider_id
            or session.get("model_id") != self.model_id
            or session.get("provider_fingerprint") != self.provider_fingerprint
        ):
            raise ProviderToolAdapterError(
                "Negotiated Provider Tool capabilities are stale or bound to another Session"
            )



@dataclass(frozen=True, slots=True)
class SessionBoundMediatorToolCapabilities:
    """Backend-owned Task Tool ceiling bound to the primary Session identity.

    Unlike Provider-negotiated capabilities, this set is derived only from the
    trusted Task Registry and is used solely for mediator proposal admission.
    """

    session_id: str
    session_revision: int
    provider_id: str
    model_id: str
    provider_fingerprint: str
    advertised_tool_names: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.session_id, str) or not _SESSION_ID.fullmatch(self.session_id):
            raise ProviderToolAdapterError("Mediator Session identity is invalid")
        if type(self.session_revision) is not int or self.session_revision < 0:
            raise ProviderToolAdapterError("Mediator Session revision is invalid")
        if (
            not isinstance(self.provider_id, str) or not self.provider_id
            or not isinstance(self.model_id, str) or not self.model_id
            or not isinstance(self.provider_fingerprint, str)
            or not re.fullmatch(r"[0-9a-f]{64}", self.provider_fingerprint)
        ):
            raise ProviderToolAdapterError("Mediator primary destination binding is invalid")
        if (
            not isinstance(self.advertised_tool_names, tuple)
            or not self.advertised_tool_names
            or tuple(sorted(set(self.advertised_tool_names))) != self.advertised_tool_names
            or any(not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_.]{0,63}", name)
                   for name in self.advertised_tool_names)
        ):
            raise ProviderToolAdapterError("Mediator Task Tool ceiling is invalid")

    def assert_current_session(
        self,
        session: Mapping[str, Any],
        *,
        now: datetime | None = None,
    ) -> None:
        _validate_session_for_handshake(session, now=now)
        if (
            session.get("session_id") != self.session_id
            or session.get("revision") != self.session_revision
            or session.get("provider_id") != self.provider_id
            or session.get("model_id") != self.model_id
            or session.get("provider_fingerprint") != self.provider_fingerprint
        ):
            raise ProviderToolAdapterError(
                "Mediator capability lease is stale or bound to another primary Session"
            )


def _validate_session_for_handshake(
    session: Mapping[str, Any],
    *,
    now: datetime | None = None,
) -> None:
    if not isinstance(session, Mapping):
        raise ProviderToolAdapterError("Session snapshot must be an object")
    session_id = session.get("session_id")
    revision = session.get("revision")
    if not isinstance(session_id, str) or not _SESSION_ID.fullmatch(session_id):
        raise ProviderToolAdapterError("Session identity is invalid")
    if type(revision) is not int or revision < 0:
        raise ProviderToolAdapterError("Session revision is invalid")
    if session.get("status") not in _ACTIVE_HANDSHAKE_STATUSES:
        raise ProviderToolAdapterError("Session status does not permit Provider negotiation")
    if session.get("cancellation_state") != "not_cancelled":
        raise ProviderToolAdapterError("Cancelled Session cannot negotiate Provider Tools")
    deadline = session.get("deadline_at")
    if not isinstance(deadline, str) or not deadline.strip():
        raise ProviderToolAdapterError("Session deadline is missing")
    try:
        parsed_deadline = datetime.fromisoformat(deadline.replace("Z", "+00:00"))  # noqa: FURB162
    except ValueError as exc:
        raise ProviderToolAdapterError("Session deadline is invalid") from exc
    if parsed_deadline.tzinfo is None or parsed_deadline.utcoffset() is None:
        raise ProviderToolAdapterError("Session deadline must be timezone-aware")
    instant = now or datetime.now(UTC)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ProviderToolAdapterError("Handshake clock must be timezone-aware")
    if parsed_deadline.astimezone(UTC) <= instant.astimezone(UTC):
        raise ProviderToolAdapterError("Expired Session cannot negotiate Provider Tools")
    for field in ("provider_id", "model_id", "provider_fingerprint"):
        value = session.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ProviderToolAdapterError(f"Session {field} is invalid")


class ProviderToolAdapterHandshake:
    """Perform a fail-closed, Session-bound capability handshake."""

    @staticmethod
    async def negotiate(
        *,
        session: Mapping[str, Any],
        adapter: ProviderToolAdapter,
        profile: TrustedProviderToolCapabilityProfile,
        registry: ProviderToolSchemaRegistry,
        now: datetime | None = None,
    ) -> SessionBoundProviderToolCapabilities:
        _validate_session_for_handshake(session, now=now)
        if not isinstance(profile, TrustedProviderToolCapabilityProfile):
            raise TypeError("profile must be a trusted Backend capability profile")
        if not isinstance(registry, ProviderToolSchemaRegistry):
            raise TypeError("registry must be the trusted Provider Tool schema registry")
        adapter_id = getattr(adapter, "adapter_id", None)
        if not isinstance(adapter_id, str) or not _ADAPTER_ID.fullmatch(adapter_id):
            raise ProviderToolAdapterError("Provider Tool adapter identity is invalid")
        if adapter_id != profile.adapter_id:
            raise ProviderToolAdapterError("Provider Tool adapter does not match trusted profile")
        try:
            profile.assert_destination(
                provider_id=session["provider_id"],
                model_id=session["model_id"],
                provider_fingerprint=session["provider_fingerprint"],
            )
        except ProviderToolCapabilityError as exc:
            raise ProviderToolAdapterError(
                "Provider Tool profile does not match the active Session destination"
            ) from exc
        discover = getattr(adapter, "discover_tool_capabilities", None)
        if not callable(discover) or not inspect.iscoroutinefunction(discover):
            raise ProviderToolAdapterError("Provider Tool adapter handshake method is unavailable")
        try:
            raw_declaration = await discover(
                provider_id=session["provider_id"],
                model_id=session["model_id"],
            )
        except Exception as exc:
            raise ProviderToolAdapterError("Provider Tool capability discovery failed") from exc
        try:
            declaration = ProviderToolCapabilityDeclaration.from_untrusted(raw_declaration)
            negotiated = ProviderToolCapabilityNegotiator.negotiate(
                profile,
                declaration,
                registry,
            )
            # A slow handshake must not return a capability set after the
            # Session deadline. Callers still re-check the live revision before use.
            _validate_session_for_handshake(session, now=now)
        except (ProviderToolCapabilityError, TypeError) as exc:
            raise ProviderToolAdapterError("Provider Tool capability negotiation failed closed") from exc
        return SessionBoundProviderToolCapabilities(
            session_id=session["session_id"],
            session_revision=session["revision"],
            provider_id=session["provider_id"],
            model_id=session["model_id"],
            provider_fingerprint=session["provider_fingerprint"],
            adapter_id=adapter_id,
            negotiated=negotiated,
            tool_call_mode=profile.tool_call_mode,
        )
