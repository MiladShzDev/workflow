"""Request-fenced Provider Interaction lifecycle for ADR-080 CU-B.

This service owns only durable Session lifecycle events. It does not perform
Provider transport, Tool dispatch, Operation creation or Action execution.
"""
from __future__ import annotations

import uuid
from typing import Any

from agent.computer_use.session_store import ComputerUseSessionStore
from agent.core.request_state import RequestStateManager


class ProviderToolInteractionLifecycleError(ValueError):
    """A Provider interaction cannot advance the owning Session lifecycle."""


class ProviderToolInteractionLifecycle:
    """Serialize Session iteration/interaction events against Request cancellation."""

    def __init__(
        self,
        *,
        request_state_manager: RequestStateManager,
        session_store: ComputerUseSessionStore,
    ) -> None:
        if not isinstance(request_state_manager, RequestStateManager):
            raise TypeError("request_state_manager must be a RequestStateManager")
        if not isinstance(session_store, ComputerUseSessionStore):
            raise TypeError("session_store must be a ComputerUseSessionStore")
        self._request_state_manager = request_state_manager
        self._session_store = session_store

    def activate(self, session_id: str) -> dict[str, Any]:
        """Activate a newly created Session under the owning Request fence."""
        def transition(session: dict[str, Any]) -> dict[str, Any]:
            if session["status"] == "active":
                return session
            if session["status"] not in {"created", "feedback"}:
                raise ProviderToolInteractionLifecycleError(
                    "Session status does not permit activation"
                )
            self._record(session, "SessionActivated", {}, f"session-activated:{session_id}")
            return self._current(session_id)
        return self._fenced(session_id, transition)

    def start_iteration(self, session_id: str) -> dict[str, Any]:
        """Start one bounded iteration and return its Backend-generated ID."""
        def transition(session: dict[str, Any]) -> dict[str, Any]:
            if session["status"] != "active" or session["active_iteration_id"] is not None:
                raise ProviderToolInteractionLifecycleError(
                    "Session is not ready to start an iteration"
                )
            iteration_id = uuid.uuid4().hex
            self._record(
                session, "IterationStarted", {"iteration_id": iteration_id},
                f"iteration-started:{iteration_id}", increment_iteration=True,
            )
            return self._current(session_id)
        return self._fenced(session_id, transition)

    def start_provider_interaction(
        self, session_id: str, *, iteration_id: str,
    ) -> dict[str, Any]:
        """Create one Backend-owned interaction correlation within the active iteration."""
        def transition(session: dict[str, Any]) -> dict[str, Any]:
            if (
                session["status"] != "active"
                or session["active_iteration_id"] != iteration_id
                or session.get("active_provider_interaction_id") is not None
                or session.get("active_tool_call_id") is not None
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Session is not ready for a Provider interaction"
                )
            interaction_id = uuid.uuid4().hex
            self._record(
                session,
                "ProviderInteractionStarted",
                {"iteration_id": iteration_id, "provider_interaction_id": interaction_id},
                f"provider-interaction-started:{interaction_id}",
            )
            return self._current(session_id)
        return self._fenced(session_id, transition)

    def complete_provider_interaction(
        self, session_id: str, *, iteration_id: str, provider_interaction_id: str,
    ) -> dict[str, Any]:
        """Complete only the exact active interaction after any Tool Call is resolved."""
        def transition(session: dict[str, Any]) -> dict[str, Any]:
            if (
                session["active_iteration_id"] != iteration_id
                or session.get("active_provider_interaction_id") != provider_interaction_id
                or session.get("active_tool_call_id") is not None
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Provider interaction is stale, mismatched or still owns an active Tool Call"
                )
            self._record(
                session, "ProviderInteractionCompleted",
                {"iteration_id": iteration_id, "provider_interaction_id": provider_interaction_id},
                f"provider-interaction-completed:{provider_interaction_id}",
            )
            return self._current(session_id)
        return self._fenced(session_id, transition)

    def complete_iteration(self, session_id: str, *, iteration_id: str) -> dict[str, Any]:
        """Close an iteration only after interaction and Tool Call slots are clear."""
        def transition(session: dict[str, Any]) -> dict[str, Any]:
            if (
                session.get("active_iteration_id") != iteration_id
                or session.get("active_provider_interaction_id") is not None
                or session.get("active_tool_call_id") is not None
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Iteration cannot complete while interaction or Tool Call work remains active"
                )
            self._record(
                session, "IterationCompleted", {"iteration_id": iteration_id},
                f"iteration-completed:{iteration_id}",
            )
            return self._current(session_id)
        return self._fenced(session_id, transition)

    def _fenced(self, session_id: str, transition):
        session = self._current(session_id)
        binding = self._binding(session)
        try:
            return self._request_state_manager.run_computer_use_session_transition(
                binding["request_id"],
                session_binding=binding,
                transition=lambda _request: transition(self._current(session_id)),
            )
        except ProviderToolInteractionLifecycleError:
            raise
        except (RuntimeError, ValueError) as exc:
            raise ProviderToolInteractionLifecycleError(
                "Owning Request or Session rejected the lifecycle transition"
            ) from exc

    def _current(self, session_id: str) -> dict[str, Any]:
        session = self._session_store.get(session_id)
        if not isinstance(session, dict):
            raise ProviderToolInteractionLifecycleError("Computer Use Session is unavailable")
        return session

    @staticmethod
    def _binding(session: dict[str, Any]) -> dict[str, str]:
        fields = {
            "request_id": session.get("request_id"),
            "conversation_id": session.get("conversation_id"),
            "provider_id": session.get("provider_id"),
            "model_id": session.get("model_id"),
            "provider_fingerprint": session.get("provider_fingerprint"),
        }
        if any(not isinstance(value, str) or not value.strip() for value in fields.values()):
            raise ProviderToolInteractionLifecycleError("Session identity binding is incomplete")
        return fields

    def _record(
        self, session: dict[str, Any], event_type: str, payload: dict[str, Any],
        idempotency_key: str, *, increment_iteration: bool = False,
    ) -> None:
        try:
            self._session_store.record_event(
                session["session_id"],
                expected_revision=session["revision"],
                event_type=event_type,
                payload=payload,
                idempotency_key=idempotency_key,
                increment_iteration=increment_iteration,
            )
        except (OSError, ValueError, RuntimeError) as exc:
            raise ProviderToolInteractionLifecycleError(
                "Durable Provider interaction lifecycle event was rejected"
            ) from exc
