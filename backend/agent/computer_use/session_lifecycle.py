"""Cross-store reconciliation for Task Request and Computer Use Session lifecycles."""

from typing import Any

from agent.computer_use.operation_feedback import (
    OperationFeedbackError,
    _validate_source_snapshot,
    build_operation_feedback,
)
from agent.computer_use.session_domain import (
    SessionConflict,
    TERMINAL_SESSION_STATUSES,
    parse_utc,
    utc_now,
)


def assert_request_session_binding(
    request_state: dict[str, Any],
    session: dict[str, Any],
) -> None:
    """Reject a Request/Session pair whose persisted admission identity diverged."""
    if type(request_state) is not dict or type(session) is not dict:
        raise SessionConflict("Request and durable Session identity are unavailable")
    session_fields = (
        "request_id", "conversation_id", "provider_id", "model_id",
        "provider_fingerprint",
    )
    request_fields = (
        "request_id", "conversation_id", "provider",
        "computer_use_provider_id", "computer_use_model_id",
        "computer_use_provider_fingerprint",
    )
    if (
        request_state.get("computer_use_enabled") is not True
        or any(type(session.get(field)) is not str for field in session_fields)
        or any(type(request_state.get(field)) is not str for field in request_fields)
    ):
        raise SessionConflict("Request and durable Session immutable bindings are invalid")
    expected = {
        "request_id": session["request_id"],
        "conversation_id": session["conversation_id"],
        "provider": session["provider_id"],
        "computer_use_provider_id": session["provider_id"],
        "computer_use_model_id": session["model_id"],
        "computer_use_provider_fingerprint": session["provider_fingerprint"],
    }
    if any(request_state[field] != value for field, value in expected.items()):
        raise SessionConflict("Request and durable Session immutable bindings do not match")


def reconcile_terminal_request_session(
    session_store,
    request_state: dict[str, Any],
) -> dict[str, Any] | None:
    """Reconcile one terminal Request into its durable Session without replaying effects.

    A Request may terminate while a native Operation is executing. In that case
    the Session is fenced in RECONCILIATION_REQUIRED; it is never marked
    CANCELLED/FAILED until the unknown side effect has been independently
    reconciled.
    """
    _validate_source_snapshot(request_state, "Request")
    request_id = request_state.get("request_id")
    request_status = request_state.get("status")
    if (
        type(request_id) is not str or not request_id.strip()
        or type(request_status) is not str
        or request_status not in {
            "completed", "failed", "cancelled", "intelligence_proposed",
            "planning_review_required", "clarify", "rejected",
        }
    ):
        raise ValueError("Request must have a valid terminal identity and status")

    for _ in range(8):
        session = session_store.find_by_request(request_id)
        if session is None:
            return None
        _validate_source_snapshot(session, "Session")
        assert_request_session_binding(request_state, session)
        if session.get("status") in TERMINAL_SESSION_STATUSES:
            return session

        session_id = session["session_id"]
        revision = session["revision"]
        session_status = session["status"]
        cancellation_state = session["cancellation_state"]
        deadline_elapsed = utc_now() >= parse_utc(session["deadline_at"], "deadline_at")

        # A dispatched Operation has an unknown outcome until independent
        # reconciliation. Cancellation records intent, but cannot erase it.
        if session_status == "executing":
            if request_status == "cancelled" and cancellation_state != "cancel_requested":
                try:
                    session_store.record_event(
                        session_id,
                        expected_revision=revision,
                        event_type="SessionCancellationRequested",
                        payload={"reason": "parent_request_cancelled"},
                        idempotency_key="parent-request-cancel-requested",
                    )
                except SessionConflict:
                    continue
                continue
            operation_id = session.get("active_operation_id")
            if type(operation_id) is not str:
                raise SessionConflict("Executing Session has no active Operation")
            try:
                return session_store.record_event(
                    session_id,
                    expected_revision=revision,
                    event_type="ReconciliationRequired",
                    payload={
                        "operation_id": operation_id,
                        "reason": (
                            "parent_request_cancelled_during_execution"
                            if request_status == "cancelled"
                            else "parent_request_terminated_during_execution"
                        ),
                    },
                    idempotency_key=f"parent-request-reconciliation-{request_status}",
                )["session"]
            except SessionConflict:
                continue

        if session_status == "reconciliation_required":
            # Preserve the unknown side-effect fence. Record cancellation intent
            # when possible, but never terminalize or replay the Operation here.
            if (
                request_status == "cancelled"
                and cancellation_state != "cancel_requested"
            ):
                try:
                    return session_store.record_event(
                        session_id,
                        expected_revision=revision,
                        event_type="SessionCancellationRequested",
                        payload={"reason": "parent_request_cancelled"},
                        idempotency_key="parent-request-cancel-requested",
                    )["session"]
                except SessionConflict:
                    continue
            return session

        if deadline_elapsed:
            event_type = "SessionExpired"
            payload = {"reason": "session_deadline_elapsed_before_request_reconciliation"}
            idempotency_key = "parent-request-session-expired"
        elif cancellation_state == "cancel_requested" or request_status == "cancelled":
            if cancellation_state != "cancel_requested":
                try:
                    session_store.record_event(
                        session_id,
                        expected_revision=revision,
                        event_type="SessionCancellationRequested",
                        payload={"reason": "parent_request_cancelled"},
                        idempotency_key="parent-request-cancel-requested",
                    )
                except SessionConflict:
                    continue
                continue
            event_type = "SessionCancelled"
            payload = {"reason": "parent_request_cancelled"}
            idempotency_key = "parent-request-session-cancelled"
        elif request_status == "rejected":
            event_type = "SessionRejected"
            payload = {"reason": "parent_request_rejected"}
            idempotency_key = "parent-request-session-rejected"
        else:
            event_type = "SessionFailed"
            payload = {
                "reason": (
                    "request_completed_without_session_completion_evidence"
                    if request_status == "completed"
                    else f"parent_request_terminated:{request_status}"
                )
            }
            idempotency_key = f"parent-request-session-failed-{request_status}"

        try:
            return session_store.record_event(
                session_id,
                expected_revision=revision,
                event_type=event_type,
                payload=payload,
                idempotency_key=idempotency_key,
            )["session"]
        except SessionConflict:
            continue

    raise SessionConflict("Request-to-Session terminal reconciliation did not converge")


def _has_durable_terminal_operation_event(
    events: Any, operation_id: str, operation_status: str,
) -> bool:
    """Require matching durable Operation identity and terminal outcome before replay."""
    if (
        type(events) is not list
        or type(operation_id) is not str
        or type(operation_status) is not str
        or operation_status not in {"succeeded", "failed"}
    ):
        raise SessionConflict("Session reconciliation event ledger is invalid")

    found = False
    for event in events:
        if type(event) is not dict:
            raise SessionConflict("Session reconciliation event ledger is invalid")
        event_type = event.get("event_type")
        payload = event.get("payload")
        if type(event_type) is not str or type(payload) is not dict:
            raise SessionConflict("Session reconciliation event ledger is invalid")
        if event_type in {"OperationVerified", "Reconciled"}:
            candidate_operation_id = payload.get("operation_id")
            candidate_status = payload.get("operation_status")
            if (
                type(candidate_operation_id) is not str
                or type(candidate_status) is not str
                or candidate_status not in {"succeeded", "failed"}
            ):
                raise SessionConflict("Session reconciliation event identity or outcome is invalid")
            if candidate_operation_id == operation_id:
                if candidate_status != operation_status:
                    raise SessionConflict("Session reconciliation Operation outcome does not match")
                found = True
    return found


def reconcile_terminal_operation_session(
    session_store,
    request_state: dict[str, Any],
    operation: dict[str, Any],
) -> dict[str, Any] | None:
    """Release a Session's Operation fence only after durable terminal Operation proof.

    Operation finalization is authoritative; the Session event ledger advances
    with revision/CAS. Replays repair a crash between stores without replaying
    native side effects.
    """
    _validate_source_snapshot(request_state, "Request")
    _validate_source_snapshot(operation, "Operation")
    request_id = request_state.get("request_id")
    operation_id = operation.get("operation_id")
    operation_status = operation.get("status")
    operation_digest = operation.get("operation_digest")
    if (
        type(operation_digest) is not str
        or len(operation_digest) != 64
        or any(char not in "0123456789abcdef" for char in operation_digest)
    ):
        raise SessionConflict("Terminal Operation digest is invalid")
    if (
        type(request_id) is not str or not request_id.strip()
        or type(operation.get("request_id")) is not str
        or request_id != operation["request_id"]
        or type(operation_id) is not str or len(operation_id) != 32
        or any(char not in "0123456789abcdef" for char in operation_id)
        or type(operation_status) is not str
        or operation_status not in {"succeeded", "failed"}
    ):
        raise SessionConflict("Terminal Operation identity or outcome is invalid")
    if operation_status == "succeeded" and not isinstance(operation.get("terminal_verification"), dict):
        raise SessionConflict("Succeeded Operation has no terminal verification")
    if operation_status == "failed":
        failure_verified = isinstance(operation.get("terminal_failure_verification"), dict)
        action_failed = any(
            isinstance(entry, dict)
            and entry.get("status") == "failed"
            and entry.get("outcome_verified") is True
            and isinstance(entry.get("evidence_id"), str)
            for entry in operation.get("action_ledger", [])
        )
        if not failure_verified and not action_failed:
            raise SessionConflict("Failed Operation has no independently verified failure evidence")

    terminal_request_statuses = {
        "completed", "failed", "cancelled", "intelligence_proposed",
        "planning_review_required", "clarify", "rejected",
    }
    for _ in range(8):
        session = session_store.find_by_request(request_id)
        if session is None:
            raise SessionConflict("Durable Session for terminal Operation was not found")
        _validate_source_snapshot(session, "Session")
        assert_request_session_binding(request_state, session)
        if (
            session.get("conversation_id") != operation.get("conversation_id")
            or session.get("provider_id") != operation.get("provider_id")
            or session.get("model_id") != operation.get("model_id")
        ):
            raise SessionConflict("Session and Operation immutable bindings do not match")
        if session.get("status") in TERMINAL_SESSION_STATUSES:
            return session

        session_id = session["session_id"]
        revision = session["revision"]
        session_status = session["status"]
        cancellation_state = session["cancellation_state"]
        deadline_elapsed = utc_now() >= parse_utc(session["deadline_at"], "deadline_at")
        # A terminal parent Request, cancellation, or elapsed Session deadline
        # can only be reconciled to release the Operation fence. Its outcome
        # must not be handed back to a Provider for further planning. Do not
        # build a Provider-facing projection on paths that cannot dispatch it.
        feedback_allowed = (
            not deadline_elapsed
            and cancellation_state == "not_cancelled"
            and request_state.get("status") not in terminal_request_statuses
        )
        terminal_feedback = None
        if feedback_allowed:
            try:
                terminal_feedback = build_operation_feedback(session, operation)
            except OperationFeedbackError as exc:
                raise SessionConflict("Terminal Operation evidence is invalid") from exc
        feedback_payload = {}
        if feedback_allowed:
            feedback_payload["feedback"] = terminal_feedback

        if session.get("active_operation_id") == operation_id:
            if session_status == "executing":
                if deadline_elapsed or cancellation_state != "not_cancelled":
                    event_type = "ReconciliationRequired"
                    payload = {
                        "operation_id": operation_id,
                        "reason": "terminal_operation_verified_after_deadline_or_cancellation",
                    }
                else:
                    event_type = "OperationVerified"
                    payload = {
                        "operation_id": operation_id,
                        "operation_status": operation_status,
                        **feedback_payload,
                    }
            elif session_status == "reconciliation_required":
                event_type = "Reconciled"
                payload = {
                    "operation_id": operation_id,
                    "operation_status": operation_status,
                    **feedback_payload,
                }
            else:
                raise SessionConflict("Session is not awaiting this Operation's terminal outcome")
            try:
                session = session_store.record_event(
                    session_id,
                    expected_revision=revision,
                    event_type=event_type,
                    payload=payload,
                    idempotency_key=f"terminal-operation-{event_type.lower()}-{operation_id}",
                )["session"]
            except SessionConflict:
                continue
            if event_type == "ReconciliationRequired":
                continue
            continue

        if session.get("active_operation_id") is not None:
            raise SessionConflict("Session is bound to a different active Operation")
        prior = session_store.list_events(session_id)
        if not _has_durable_terminal_operation_event(prior, operation_id, operation_status):
            raise SessionConflict("Session has no durable reconciliation event for this Operation")
        request_status = request_state.get("status")
        if (
            session_status != "feedback"
            and request_status not in terminal_request_statuses
            and cancellation_state != "cancel_requested"
        ):
            return session

        if deadline_elapsed:
            event_type = "SessionExpired"
            payload = {"reason": "session_deadline_elapsed_after_operation_reconciliation"}
            idempotency_key = f"terminal-operation-session-expired-{operation_id}"
        elif cancellation_state == "cancel_requested" or request_status == "cancelled":
            if cancellation_state != "cancel_requested":
                try:
                    session_store.record_event(
                        session_id,
                        expected_revision=session["revision"],
                        event_type="SessionCancellationRequested",
                        payload={"reason": "parent_request_cancelled"},
                        idempotency_key="parent-request-cancel-requested",
                    )
                except SessionConflict:
                    continue
                continue
            event_type = "SessionCancelled"
            payload = {"reason": "parent_request_cancelled_after_operation_reconciliation"}
            idempotency_key = f"terminal-operation-session-cancelled-{operation_id}"
        elif request_status in terminal_request_statuses:
            if request_status == "rejected":
                event_type = "SessionRejected"
                payload = {"reason": "parent_request_rejected_after_operation_reconciliation"}
            else:
                event_type = "SessionFailed"
                payload = {
                    "reason": (
                        "request_completed_without_session_completion_evidence"
                        if request_status == "completed"
                        else f"parent_request_terminated:{request_status}"
                    )
                }
            idempotency_key = f"terminal-operation-{event_type.lower()}-{operation_id}-{request_status}"
        else:
            return session

        try:
            return session_store.record_event(
                session_id,
                expected_revision=session["revision"],
                event_type=event_type,
                payload=payload,
                idempotency_key=idempotency_key,
            )["session"]
        except SessionConflict:
            continue

    raise SessionConflict("Operation-to-Session reconciliation did not converge")
