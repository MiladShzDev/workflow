"""Backend-owned preparation and finalization of a Computer Use Task Session.

Observation capture and verification run outside the Request cancellation lock.
The final Session event is committed under that lock by RequestStateManager,
after a durable immutable attestation has been written.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from agent.computer_use.session_store import SessionConflict
from agent.computer_use.session_lifecycle import assert_request_session_binding
from agent.computer_use.task_completion_attestation_store import (
    TaskCompletionAttestationNotFound,
    TaskCompletionAttestationStore,
)
from agent.computer_use.task_postcondition_verifier import TaskPostconditionVerifier
from agent.computer_use.task_postcondition_evidence_capture import TaskPostconditionEvidenceCapture


@dataclass(frozen=True, slots=True)
class TaskCompletionFinalizationResult:
    status: str
    reason: str
    session: dict[str, Any] | None
    attestation_id: str | None


class TaskCompletionFinalizer:
    """Prepare trusted evidence outside locks, then CAS-complete under Request lock."""

    def __init__(
        self,
        *,
        session_store: Any,
        verifier: TaskPostconditionVerifier,
        attestation_store: TaskCompletionAttestationStore,
        request_state_getter: Callable[[str], dict[str, Any] | None],
        request_completion_guard: Callable[[str, Callable[[], Any]], tuple[bool, Any]],
        evidence_capture: TaskPostconditionEvidenceCapture | None = None,
    ) -> None:
        if not callable(getattr(session_store, "get", None)) or not callable(
            getattr(session_store, "record_completed_event", None)
        ):
            raise TypeError("session_store does not support trusted completion")
        if not isinstance(verifier, TaskPostconditionVerifier):
            raise TypeError("verifier must be a TaskPostconditionVerifier")
        if not isinstance(attestation_store, TaskCompletionAttestationStore):
            raise TypeError("attestation_store must be a TaskCompletionAttestationStore")
        if not callable(request_state_getter) or not callable(request_completion_guard):
            raise TypeError("completion Request callbacks must be callable")
        if evidence_capture is not None and not callable(getattr(evidence_capture, "capture", None)):
            raise TypeError("evidence_capture must support capture")
        self._evidence_capture = evidence_capture
        self._request_state_getter = request_state_getter
        self._sessions = session_store
        self._verifier = verifier
        self._attestations = attestation_store
        self._sessions.bind_completion_attestation_store(
            attestation_store,
            request_state_getter=request_state_getter,
            request_completion_guard=request_completion_guard,
        )

    def _request_session_binding_error(
        self,
        request_id: str,
        session: dict[str, Any],
    ) -> str | None:
        state = self._request_state_getter(request_id)
        if (
            not isinstance(state, dict)
            or state.get("request_id") != request_id
            or state.get("computer_use_enabled") is not True
            or state.get("status") not in {"running", "awaiting_computer_use"}
            or state.get("computer_use_execution_admitted") is True
        ):
            return "parent_request_not_active"
        try:
            assert_request_session_binding(state, session)
        except SessionConflict:
            return "task_session_identity_mismatch"
        return None

    @staticmethod
    def _session_ready(session: dict[str, Any]) -> bool:
        return bool(
            session.get("status") in {"active", "feedback", "completed"}
            and session.get("active_iteration_id") is None
            and session.get("active_operation_id") is None
            and session.get("active_tool_call_id") is None
            and session.get("cancellation_state") == "not_cancelled"
        )

    @staticmethod
    def _attestation_revision_matches(session: dict[str, Any], attestation: dict[str, Any]) -> bool:
        expected_revision = (
            session["revision"] - 1
            if session.get("status") == "completed"
            else session["revision"]
        )
        return attestation.get("session_revision") == expected_revision

    def _load_attestation(self, *, session: dict[str, Any], request_id: str):
        manifest = session["task_postcondition_manifest"]
        return self._attestations.read_for_session(
            session_id=session["session_id"],
            request_id=request_id,
            conversation_id=session["conversation_id"],
            task_sha256=manifest["task_sha256"],
            manifest_sha256=manifest["manifest_sha256"],
        )

    def prepare(
        self,
        *,
        session_id: str,
        request_id: str,
        evidence_ids: dict[str, str] | None = None,
    ) -> TaskCompletionFinalizationResult:
        """Capture/verify and persist an attestation; never mutates Session state."""
        session = self._sessions.get(session_id)
        if session is None:
            return TaskCompletionFinalizationResult(
                "unverified", "task_session_not_found", None, None,
            )
        binding_error = self._request_session_binding_error(request_id, session)
        if binding_error is not None:
            return TaskCompletionFinalizationResult(
                "unverified", binding_error, session, None,
            )
        if not self._session_ready(session):
            return TaskCompletionFinalizationResult(
                "unverified", "task_session_not_ready_for_completion", session, None,
            )
        manifest = session.get("task_postcondition_manifest")
        if (
            not isinstance(manifest, dict)
            or manifest.get("verification_status") != "ready"
            or not manifest.get("postconditions")
        ):
            return TaskCompletionFinalizationResult(
                "unverified", "task_postconditions_unverifiable", session, None,
            )

        try:
            record = self._load_attestation(session=session, request_id=request_id)
            if not self._attestation_revision_matches(session, record["attestation"]):
                return TaskCompletionFinalizationResult(
                    "unverified", "task_session_changed_since_attestation", session,
                    record["attestation_id"],
                )
            return TaskCompletionFinalizationResult(
                "prepared", "existing_task_completion_attestation", session,
                record["attestation_id"],
            )
        except TaskCompletionAttestationNotFound:
            pass
        except Exception:
            return TaskCompletionFinalizationResult(
                "unverified", "task_completion_attestation_unavailable", session, None,
            )

        if evidence_ids is None and self._evidence_capture is not None:
            capture = self._evidence_capture.capture(
                session=session,
                request_id=request_id,
            )
            if capture.status != "captured":
                return TaskCompletionFinalizationResult(
                    "unverified", capture.reason, session, None,
                )
            evidence_ids = capture.evidence_ids
        if not isinstance(evidence_ids, dict):
            return TaskCompletionFinalizationResult(
                "unverified", "task_postcondition_evidence_required", session, None,
            )
        verification = self._verifier.verify(
            session=session,
            request_id=request_id,
            evidence_ids=evidence_ids,
        )
        if verification.status != "verified" or verification.attestation_candidate is None:
            return TaskCompletionFinalizationResult(
                "unverified", verification.reason, session, None,
            )
        # Reject Session or Request drift that occurred during local observation.
        latest_session = self._sessions.get(session_id)
        if (
            latest_session is None
            or latest_session.get("revision") != session.get("revision")
            or latest_session.get("request_id") != request_id
            or not self._session_ready(latest_session)
            or latest_session.get("task_postcondition_manifest") != manifest
        ):
            return TaskCompletionFinalizationResult(
                "unverified", "task_session_changed_during_verification", latest_session, None,
            )
        binding_error = self._request_session_binding_error(request_id, latest_session)
        if binding_error is not None:
            return TaskCompletionFinalizationResult(
                "unverified", binding_error, latest_session, None,
            )
        try:
            record = self._attestations.persist(verification.attestation_candidate)
        except Exception:
            return TaskCompletionFinalizationResult(
                "unverified", "task_completion_attestation_persistence_failed", session, None,
            )
        return TaskCompletionFinalizationResult(
            "prepared", "task_completion_attestation_persisted", session,
            record["attestation_id"],
        )

    def commit(
        self,
        *,
        session_id: str,
        request_id: str,
    ) -> TaskCompletionFinalizationResult:
        """Append SessionCompleted using an already persisted attestation."""
        session = self._sessions.get(session_id)
        if session is None:
            return TaskCompletionFinalizationResult(
                "unverified", "task_session_not_found", None, None,
            )
        binding_error = self._request_session_binding_error(request_id, session)
        if binding_error is not None:
            return TaskCompletionFinalizationResult(
                "unverified", binding_error, session, None,
            )
        if not self._session_ready(session):
            return TaskCompletionFinalizationResult(
                "unverified", "task_session_not_ready_for_completion", session, None,
            )
        manifest = session.get("task_postcondition_manifest")
        if (
            not isinstance(manifest, dict)
            or manifest.get("verification_status") != "ready"
            or not manifest.get("postconditions")
        ):
            return TaskCompletionFinalizationResult(
                "unverified", "task_postconditions_unverifiable", session, None,
            )
        try:
            record = self._load_attestation(session=session, request_id=request_id)
        except TaskCompletionAttestationNotFound:
            return TaskCompletionFinalizationResult(
                "unverified", "task_completion_attestation_required", session, None,
            )
        except Exception:
            return TaskCompletionFinalizationResult(
                "unverified", "task_completion_attestation_unavailable", session, None,
            )
        attestation = record["attestation"]
        if not self._attestation_revision_matches(session, attestation):
            return TaskCompletionFinalizationResult(
                "unverified", "task_session_changed_since_attestation", session,
                record["attestation_id"],
            )
        try:
            result = self._sessions.record_completed_event(
                session_id,
                expected_revision=session["revision"],
                attestation_sha256=attestation["attestation_sha256"],
                idempotency_key=f"task-completed:{attestation['attestation_sha256']}",
            )
        except SessionConflict as exc:
            return TaskCompletionFinalizationResult(
                "unverified", str(exc), session, record["attestation_id"],
            )
        return TaskCompletionFinalizationResult(
            "completed",
            "all_task_postconditions_satisfied",
            result["session"],
            record["attestation_id"],
        )

    def finalize(
        self,
        *,
        session_id: str,
        request_id: str,
        evidence_ids: dict[str, str] | None = None,
    ) -> TaskCompletionFinalizationResult:
        """Convenience path for callers outside RequestStateManager's completion hook."""
        prepared = self.prepare(
            session_id=session_id,
            request_id=request_id,
            evidence_ids=evidence_ids,
        )
        if prepared.status != "prepared":
            return prepared
        return self.commit(session_id=session_id, request_id=request_id)
