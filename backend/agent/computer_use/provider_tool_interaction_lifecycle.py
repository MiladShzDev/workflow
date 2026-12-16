"""Request-fenced Provider Interaction lifecycle for ADR-080 CU-B.

This service owns only durable Session lifecycle events. It does not perform
Provider transport, Tool dispatch, Operation creation or Action execution.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from agent.computer_use.session_store import ComputerUseSessionStore
from agent.core.request_state import RequestStateManager


class ProviderToolInteractionLifecycleError(ValueError):
    """A Provider interaction cannot advance the owning Session lifecycle."""


@dataclass(frozen=True, slots=True)
class ProviderToolInteractionHandle:
    """Backend-owned correlation for one in-flight Request Provider turn."""

    session_id: str
    request_id: str
    iteration_id: str
    provider_interaction_id: str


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


    def begin_request_interaction(self, request_id: str) -> ProviderToolInteractionHandle:
        """Atomically activate the Request Session and open one Provider turn."""
        if not isinstance(request_id, str) or not request_id.strip():
            raise ProviderToolInteractionLifecycleError("Request identity is invalid")
        session = self._session_store.find_by_request(request_id)
        if not isinstance(session, dict) or session.get("request_id") != request_id:
            raise ProviderToolInteractionLifecycleError(
                "Computer Use Session is unavailable for the active Request"
            )
        session_id = session["session_id"]

        def transition(current: dict[str, Any]) -> ProviderToolInteractionHandle:
            if current["status"] in {"created", "feedback"}:
                self._record(
                    current, "SessionActivated", {},
                    f"session-activated:{session_id}",
                )
                current = self._current(session_id)
            elif current["status"] != "active":
                raise ProviderToolInteractionLifecycleError(
                    "Session status does not permit a Provider turn"
                )
            if (
                current.get("active_iteration_id") is not None
                or current.get("active_provider_interaction_id") is not None
                or current.get("active_tool_call_id") is not None
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Session already owns active iteration, interaction or Tool Call work"
                )
            iteration_id = uuid.uuid4().hex
            self._record(
                current, "IterationStarted", {"iteration_id": iteration_id},
                f"iteration-started:{iteration_id}", increment_iteration=True,
            )
            current = self._current(session_id)
            interaction_id = uuid.uuid4().hex
            self._record(
                current,
                "ProviderInteractionStarted",
                {"iteration_id": iteration_id, "provider_interaction_id": interaction_id},
                f"provider-interaction-started:{interaction_id}",
            )
            return ProviderToolInteractionHandle(
                session_id=session_id,
                request_id=request_id,
                iteration_id=iteration_id,
                provider_interaction_id=interaction_id,
            )

        return self._fenced(session_id, transition)

    def reject_request_tool_call(
        self,
        handle: ProviderToolInteractionHandle,
        *,
        tool_call_id: str,
    ) -> dict[str, Any]:
        """Durably reject an admitted call when no trusted dispatcher is installed."""
        if not isinstance(handle, ProviderToolInteractionHandle):
            raise TypeError("handle must be a ProviderToolInteractionHandle")
        if (
            not isinstance(tool_call_id, str)
            or len(tool_call_id) != 32
            or any(char not in "0123456789abcdef" for char in tool_call_id)
        ):
            raise ProviderToolInteractionLifecycleError("Tool Call identity is invalid")

        def transition(session: dict[str, Any]) -> dict[str, Any]:
            if (
                session.get("request_id") != handle.request_id
                or session.get("active_iteration_id") != handle.iteration_id
                or session.get("active_provider_interaction_id") != handle.provider_interaction_id
                or session.get("active_tool_call_id") != tool_call_id
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Tool Call rejection is stale or mismatched"
                )
            self._record(
                session,
                "ToolCallRejected",
                {
                    "iteration_id": handle.iteration_id,
                    "provider_interaction_id": handle.provider_interaction_id,
                    "tool_call_id": tool_call_id,
                },
                f"tool-call-rejected:{tool_call_id}",
            )
            return self._current(handle.session_id)

        return self._fenced(handle.session_id, transition)

    def claim_mediator_invocation(
        self,
        handle: ProviderToolInteractionHandle,
        *,
        mediator_provider_id: str,
        mediator_model_id: str,
        mediator_provider_fingerprint: str,
        mediator_config_revision: str,
        task_projection_sha256: str,
    ) -> dict[str, Any]:
        """Durably claim the sole mediator attempt before any remote submission.

        The claim is never cleared: timeout, cancellation or uncertain transport
        must not permit a second submission in the same interaction.
        """
        if not isinstance(handle, ProviderToolInteractionHandle):
            raise TypeError("handle must be a ProviderToolInteractionHandle")
        payload = {
            "iteration_id": handle.iteration_id,
            "provider_interaction_id": handle.provider_interaction_id,
            "mediator_provider_id": mediator_provider_id,
            "mediator_model_id": mediator_model_id,
            "mediator_provider_fingerprint": mediator_provider_fingerprint,
            "mediator_config_revision": mediator_config_revision,
            "task_projection_sha256": task_projection_sha256,
        }

        def transition(session: dict[str, Any]) -> dict[str, Any]:
            if (
                session.get("request_id") != handle.request_id
                or session.get("active_iteration_id") != handle.iteration_id
                or session.get("active_provider_interaction_id") != handle.provider_interaction_id
                or session.get("active_tool_call_id") is not None
                or session.get("status") != "active"
                or session.get("cancellation_state") != "not_cancelled"
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Mediator invocation is not bound to the active Session interaction"
                )
            prior = self._session_store.list_events(handle.session_id)
            if any(
                event.get("event_type") == "MediatorInvocationStarted"
                and isinstance(event.get("payload"), dict)
                and event["payload"].get("provider_interaction_id") == handle.provider_interaction_id
                for event in prior
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Mediator invocation was already attempted for this interaction"
                )
            self._record(
                session,
                "MediatorInvocationStarted",
                payload,
                f"mediator-invocation:{handle.provider_interaction_id}",
            )
            return self._current(handle.session_id)

        return self._fenced(handle.session_id, transition)

    def claim_primary_tool_result_continuation(
        self,
        handle: ProviderToolInteractionHandle,
        *,
        tool_call_id: str,
        tool_result_sha256: str,
        primary_provider_id: str,
        primary_model_id: str,
        primary_provider_fingerprint: str,
    ) -> dict[str, Any]:
        """Persist an at-most-once claim before relaying a trusted Tool Result.

        The claim is deliberately never cleared. A crash or uncertain Provider
        submission after this event must not replay the Tool Result continuation.
        """
        if not isinstance(handle, ProviderToolInteractionHandle):
            raise TypeError("handle must be a ProviderToolInteractionHandle")
        payload = {
            "request_id": handle.request_id,
            "session_id": handle.session_id,
            "iteration_id": handle.iteration_id,
            "provider_interaction_id": handle.provider_interaction_id,
            "tool_call_id": tool_call_id,
            "tool_result_sha256": tool_result_sha256,
            "primary_provider_id": primary_provider_id,
            "primary_model_id": primary_model_id,
            "primary_provider_fingerprint": primary_provider_fingerprint,
        }

        def transition(session: dict[str, Any]) -> dict[str, Any]:
            if (
                session.get("request_id") != handle.request_id
                or session.get("session_id") != handle.session_id
                or session.get("active_iteration_id") != handle.iteration_id
                or session.get("active_provider_interaction_id") != handle.provider_interaction_id
                or session.get("active_tool_call_id") is not None
                or session.get("status") != "active"
                or session.get("cancellation_state") != "not_cancelled"
                or session.get("provider_id") != primary_provider_id
                or session.get("model_id") != primary_model_id
                or session.get("provider_fingerprint") != primary_provider_fingerprint
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Primary Tool Result continuation is stale or has a different primary identity"
                )
            events = self._session_store.list_events(handle.session_id)
            if type(events) is not list or any(type(event) is not dict for event in events):
                raise ProviderToolInteractionLifecycleError(
                    "Primary Tool Result continuation event ledger is unavailable"
                )
            if any(
                event.get("event_type") == "PrimaryToolResultContinuationStarted"
                and isinstance(event.get("payload"), dict)
                and (
                    event["payload"].get("tool_call_id") == tool_call_id
                    or event["payload"].get("provider_interaction_id")
                    == handle.provider_interaction_id
                )
                for event in events
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Primary Tool Result continuation was already claimed"
                )
            self._record(
                session,
                "PrimaryToolResultContinuationStarted",
                payload,
                f"primary-tool-result-continuation:{tool_call_id}",
            )
            return self._current(handle.session_id)

        return self._fenced(handle.session_id, transition)

    def complete_request_interaction(
        self, handle: ProviderToolInteractionHandle,
    ) -> dict[str, Any]:
        """Atomically close the exact Provider turn and its iteration."""
        if not isinstance(handle, ProviderToolInteractionHandle):
            raise TypeError("handle must be a ProviderToolInteractionHandle")

        def transition(session: dict[str, Any]) -> dict[str, Any]:
            if (
                session.get("request_id") != handle.request_id
                or session.get("active_iteration_id") != handle.iteration_id
                or session.get("active_provider_interaction_id") != handle.provider_interaction_id
                or session.get("active_tool_call_id") is not None
            ):
                raise ProviderToolInteractionLifecycleError(
                    "Provider turn is stale, mismatched or still owns an active Tool Call"
                )
            self._record(
                session, "ProviderInteractionCompleted",
                {
                    "iteration_id": handle.iteration_id,
                    "provider_interaction_id": handle.provider_interaction_id,
                },
                f"provider-interaction-completed:{handle.provider_interaction_id}",
            )
            session = self._current(handle.session_id)
            self._record(
                session, "IterationCompleted", {"iteration_id": handle.iteration_id},
                f"iteration-completed:{handle.iteration_id}",
            )
            return self._current(handle.session_id)

        return self._fenced(handle.session_id, transition)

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
