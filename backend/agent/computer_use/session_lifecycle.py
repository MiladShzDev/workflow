"""Cross-store reconciliation for Task Request and Computer Use Session lifecycles."""

from typing import Any

from agent.computer_use.session_domain import (
    SessionConflict,
    TERMINAL_SESSION_STATUSES,
    parse_utc,
    utc_now,
)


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
    if not isinstance(request_state, dict):
        raise ValueError("request_state must be an object")
    request_id = request_state.get("request_id")
    request_status = request_state.get("status")
    if (
        not isinstance(request_id, str) or not request_id.strip()
        or request_status not in {
            "completed", "failed", "cancelled", "intelligence_proposed",
            "planning_review_required", "clarify", "rejected",
        }
    ):
        raise ValueError("Request must have a valid terminal identity and status")

    for _ in range(8):
        session = session_store.find_by_request(request_id)
        if session is None or session.get("status") in TERMINAL_SESSION_STATUSES:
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
            if not isinstance(operation_id, str):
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
                and not deadline_elapsed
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
        elif request_status == "cancelled":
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
