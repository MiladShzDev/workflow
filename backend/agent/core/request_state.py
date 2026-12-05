import logging
import math
import threading
from collections.abc import Callable
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import Any, ClassVar

from agent.core.memory_owner_scope import MemoryOwnerScope
from agent.core.request_metrics import request_metrics
from agent.storage.request_store import RequestStore


class RequestStateManager:

    _logger = logging.getLogger(__name__)

    TERMINAL_STATUSES = frozenset({
        "completed",
        "failed",
        "cancelled",
        "intelligence_proposed",
        "planning_review_required",
        "clarify",
        "rejected",
    })

    RECOVERABLE_INTERRUPTED_STATUSES = frozenset({
        "queued",
        "running",
    })

    ALLOWED_TRANSITIONS: ClassVar[dict[str, frozenset[str]]] = {
        "created": frozenset({"queued", "failed", "intelligence_proposed", "planning_review_required", "clarify", "rejected"}),
        "queued": frozenset({"running", "failed", "cancelled", "intelligence_proposed", "planning_review_required", "clarify", "rejected"}),
        "running": frozenset({"completed", "failed", "cancelled", "planning_review_required", "awaiting_computer_use", "rejected"}),
        "awaiting_computer_use": frozenset({"queued", "completed", "failed", "cancelled", "rejected"}),
        "completed": frozenset(),
        "failed": frozenset(),
        "cancelled": frozenset(),
        "rejected": frozenset(),
    }

    def __init__(
        self,
        store: RequestStore | None = None,
        *,
        on_terminal: Callable[[str], object] | None = None,
        before_complete: Callable[[str], bool] | None = None,
        prepare_complete: Callable[[str], bool] | None = None,
    ):
        # Serializes cancellation with Computer Use execution admission. The
        # approval claim callback must run while this lock is held.
        self._computer_use_admission_lock = threading.RLock()
        self.store = store or RequestStore()
        self.requests: dict[str, dict[str, Any]] = self.store.load_all()
        self._on_terminal = on_terminal
        if before_complete is not None and not callable(before_complete):
            raise TypeError("before_complete must be callable")
        if prepare_complete is not None and not callable(prepare_complete):
            raise TypeError("prepare_complete must be callable")
        if prepare_complete is not None and before_complete is None:
            raise ValueError("prepare_complete requires before_complete")
        self._before_complete = before_complete
        self._prepare_complete = prepare_complete
        self._terminal_cleanup_pending: set[str] = set()

    def create(
        self,
        request_id: str,
        provider: str,
        prompt: str,
        *,
        computer_use_enabled: bool = False,
        conversation_id: str | None = None,
        project_id: str | None = None,
        memory_owner_scope: MemoryOwnerScope | dict[str, Any] | None = None,
        computer_use_provider_id: str | None = None,
        computer_use_model_id: str | None = None,
        computer_use_provider_fingerprint: str | None = None,
        computer_use_task_postcondition_manifest: dict[str, Any] | None = None,
        computer_use_deadline_seconds: float = 180.0,
    ):
        if computer_use_enabled and (
            isinstance(computer_use_deadline_seconds, bool)
            or not isinstance(computer_use_deadline_seconds, (int, float))
            or not math.isfinite(float(computer_use_deadline_seconds))
            or computer_use_deadline_seconds <= 0
        ):
            raise ValueError("computer_use_deadline_seconds must be positive")
        if memory_owner_scope is None:
            owner_scope = MemoryOwnerScope.from_ids(
                conversation_id=conversation_id,
                project_id=project_id,
            )
        elif isinstance(memory_owner_scope, MemoryOwnerScope):
            owner_scope = memory_owner_scope
        elif type(memory_owner_scope) is dict:
            owner_scope = MemoryOwnerScope.from_dict(memory_owner_scope)
        else:
            raise TypeError("memory_owner_scope must be a MemoryOwnerScope or object")
        expected_conversation_id = (
            owner_scope.owner_id
            if owner_scope.kind.value == "conversation"
            else None
        )
        expected_project_id = (
            owner_scope.owner_id
            if owner_scope.kind.value == "project"
            else None
        )
        if (
            conversation_id not in (None, expected_conversation_id)
            or project_id not in (None, expected_project_id)
        ):
            raise ValueError("memory_owner_scope does not match supplied owner IDs")
        if conversation_id is not None and project_id is not None:
            raise ValueError("conversation_id and project_id are mutually exclusive")
        with self._computer_use_admission_lock:
            if request_id in self.requests:
                raise ValueError("request_id_already_exists")
            now = self._now()
            state = {
                "request_id": request_id,
                "provider": provider,
                "prompt": prompt,
                "computer_use_enabled": computer_use_enabled,
                "status": "created",
                "response": None,
                "progress": [],
                "created_at": now,
                "updated_at": now,
            }
            if computer_use_enabled:
                state["deadline_at"] = (
                    datetime.fromisoformat(now) + timedelta(seconds=float(computer_use_deadline_seconds))
                ).isoformat()
            state["memory_owner_scope"] = owner_scope.to_dict()
            if expected_conversation_id is not None:
                state["conversation_id"] = expected_conversation_id
            if expected_project_id is not None:
                state["project_id"] = expected_project_id
            if computer_use_provider_id is not None:
                state["computer_use_provider_id"] = computer_use_provider_id
            if computer_use_model_id is not None:
                state["computer_use_model_id"] = computer_use_model_id
            if computer_use_provider_fingerprint is not None:
                state["computer_use_provider_fingerprint"] = computer_use_provider_fingerprint
            if computer_use_task_postcondition_manifest is not None:
                state["computer_use_task_postcondition_manifest"] = deepcopy(
                    computer_use_task_postcondition_manifest
                )
            self.store.save(request_id, state)
            self.requests[request_id] = state
            request_metrics.request_created(request_id)

    def register_local_computer_use_request(
        self,
        request_id: str,
        provider: str,
        prompt: str,
        model_id: str | None = None,
    ) -> bool:
        """Register or resume a Local Chat Computer Use request.

        Initial registration is idempotent only for the exact same created
        request. A non-terminal awaiting session may queue a follow-up inference
        prompt without changing the immutable original user-intent prompt.
        Terminal/cancelled and non-Computer-Use requests are never reopened.
        """
        if (
            not isinstance(request_id, str) or not request_id.strip()
            or len(request_id) > 256
            or not isinstance(provider, str) or not provider.strip()
            or len(provider) > 256
            or not isinstance(prompt, str) or not prompt.strip()
            or (model_id is not None and (
                not isinstance(model_id, str) or not model_id.strip()
                or len(model_id) > 256 or any(ord(char) < 32 for char in model_id)
            ))
        ):
            return False
        with self._computer_use_admission_lock:
            existing = self.requests.get(request_id)
            if existing is not None:
                identity_matches = (
                    existing.get("provider") == provider
                    and existing.get("computer_use_model_id") == model_id
                    and existing.get("computer_use_enabled") is True
                    and existing.get("computer_use_execution_admitted") is not True
                )
                if not identity_matches:
                    return False
                if existing.get("status") == "created":
                    return existing.get("prompt") == prompt
                if existing.get("status") == "awaiting_computer_use":
                    # Keep the original user prompt immutable for Backend intent
                    # binding. Store only the new model context in a separate field.
                    updated_state = deepcopy(existing)
                    updated_state["computer_use_followup_prompt"] = prompt
                    updated_state["status"] = "queued"
                    updated_state["updated_at"] = self._now()
                    try:
                        self.store.save(request_id, updated_state)
                    except Exception:  # noqa: BLE001 - persistence boundary must fail closed.
                        return False
                    self.requests[request_id] = updated_state
                    request_metrics.status_changed(
                        request_id, "awaiting_computer_use", "queued"
                    )
                    return True
                return False
            now = self._now()
            state = {
                "request_id": request_id,
                "provider": provider,
                "prompt": prompt,
                "computer_use_enabled": True,
                "computer_use_model_id": model_id,
                "status": "created",
                "response": None,
                "progress": [],
                "created_at": now,
                "updated_at": now,
                "memory_owner_scope": MemoryOwnerScope.ephemeral().to_dict(),
            }
            self.store.save(request_id, state)
            self.requests[request_id] = state
            request_metrics.request_created(request_id)
            return True

    def recover_interrupted_requests(self) -> int:
        """Recover durable Task completions before failing interrupted Requests."""
        recovered = 0
        with self._computer_use_admission_lock:
            candidates = []
            for request_id, state in self.requests.items():
                valid_request_id = (
                    type(request_id) is str
                    and bool(request_id.strip())
                    and len(request_id) <= 256
                    and all(ord(character) >= 32 for character in request_id)
                )
                safe_request_id = request_id if valid_request_id else "invalid"
                if not valid_request_id:
                    self._logger.error(
                        "REQUEST_RECOVERY_INVALID_IDENTITY request_id=%s",
                        safe_request_id,
                    )
                    continue
                if type(state) is not dict:
                    self._logger.error(
                        "REQUEST_RECOVERY_INVALID_STATE request_id=%s state_type=%s",
                        safe_request_id,
                        type(state).__name__,
                    )
                    continue
                try:
                    live_request_id = state.get("request_id")
                    live_status = state.get("status")
                    if (
                        type(live_request_id) is not str
                        or live_request_id != request_id
                        or type(live_status) is not str
                    ):
                        self._logger.error(
                            "REQUEST_RECOVERY_IDENTITY_OR_STATUS_INVALID request_id=%s",
                            safe_request_id,
                        )
                        continue
                    snapshot = deepcopy(state)
                except Exception as exc:  # noqa: BLE001 - isolate malformed recovery candidates.
                    self._logger.error(
                        "REQUEST_RECOVERY_SNAPSHOT_READ_OR_COPY_FAILED request_id=%s error_type=%s",
                        safe_request_id,
                        type(exc).__name__,
                    )
                    continue
                try:
                    snapshot_request_id = snapshot.get("request_id")
                    snapshot_status = snapshot.get("status")
                    if (
                        type(snapshot_request_id) is not str
                        or snapshot_request_id != request_id
                        or type(snapshot_status) is not str
                    ):
                        self._logger.error(
                            "REQUEST_RECOVERY_SNAPSHOT_IDENTITY_OR_STATUS_INVALID request_id=%s",
                            safe_request_id,
                        )
                        continue
                except Exception as exc:  # noqa: BLE001 - isolate unreadable recovery snapshot fields.
                    self._logger.error(
                        "REQUEST_RECOVERY_SNAPSHOT_READ_FAILED request_id=%s error_type=%s",
                        safe_request_id,
                        type(exc).__name__,
                    )
                    continue
                candidates.append((request_id, snapshot))

        for request_id, snapshot in candidates:
            try:
                current = snapshot.get("status")
                if type(current) is not str:
                    continue
                admitted_computer_use = (
                    current == "awaiting_computer_use"
                    and snapshot.get("computer_use_execution_admitted") is True
                )
                interrupted_task_admission = (
                    current == "created"
                    and snapshot.get("request_id") == request_id
                    and snapshot.get("computer_use_enabled") is True
                    and type(snapshot.get("conversation_id")) is str
                    and bool(snapshot["conversation_id"].strip())
                    and type(snapshot.get("computer_use_provider_id")) is str
                    and bool(snapshot["computer_use_provider_id"].strip())
                    and type(snapshot.get("computer_use_model_id")) is str
                    and bool(snapshot["computer_use_model_id"].strip())
                    and type(snapshot.get("computer_use_provider_fingerprint")) is str
                    and len(snapshot["computer_use_provider_fingerprint"]) == 64
                    and all(
                        char in "0123456789abcdef"
                        for char in snapshot["computer_use_provider_fingerprint"]
                    )
                )
                if (
                    current not in self.RECOVERABLE_INTERRUPTED_STATUSES
                    and not admitted_computer_use
                    and not interrupted_task_admission
                ):
                    continue

                if (
                    snapshot.get("computer_use_enabled") is True
                    and current in {"running", "awaiting_computer_use"}
                    and not admitted_computer_use
                ):
                    completion_recovery = self._recover_durable_computer_use_completion(
                        request_id,
                        current,
                    )
                    if completion_recovery is True:
                        recovered += 1
                        continue
                    if completion_recovery is None:
                        # Persistence outcome could not be proven. Do not replace
                        # a potentially durable completion with an interrupted failure.
                        continue

                terminal_state = None
                with self._computer_use_admission_lock:
                    # The initial snapshot is enumeration evidence only. Re-read the
                    # live Request and refuse to overwrite any transition made since it.
                    state = self.requests.get(request_id)
                    if type(state) is not dict:
                        continue
                    live_request_id = state.get("request_id")
                    live_status = state.get("status")
                    if (
                        type(live_request_id) is not str
                        or live_request_id != request_id
                        or type(live_status) is not str
                        or live_status != current
                    ):
                        continue
                    live_task_admission = (
                        current == "created"
                        and state.get("request_id") == request_id
                        and state.get("computer_use_enabled") is True
                        and type(state.get("conversation_id")) is str
                        and bool(state["conversation_id"].strip())
                        and type(state.get("computer_use_provider_id")) is str
                        and bool(state["computer_use_provider_id"].strip())
                        and type(state.get("computer_use_model_id")) is str
                        and bool(state["computer_use_model_id"].strip())
                        and type(state.get("computer_use_provider_fingerprint")) is str
                        and len(state["computer_use_provider_fingerprint"]) == 64
                        and all(
                            char in "0123456789abcdef"
                            for char in state["computer_use_provider_fingerprint"]
                        )
                    )
                    if (
                        current not in self.RECOVERABLE_INTERRUPTED_STATUSES
                        and not (
                            current == "awaiting_computer_use"
                            and state.get("computer_use_execution_admitted") is True
                        )
                        and not live_task_admission
                    ):
                        continue
                    if "failed" not in self.ALLOWED_TRANSITIONS.get(current, frozenset()):
                        continue

                    feedback_state = state.get("computer_use_feedback_state")
                    feedback_operation_id = state.get("computer_use_feedback_operation_id")
                    feedback_digest = state.get("computer_use_feedback_digest")
                    feedback_claim_interrupted = (
                        current in {"queued", "running"}
                        and state.get("computer_use_enabled") is True
                        and type(feedback_state) is str
                        and feedback_state == "queued"
                        and type(feedback_operation_id) is str
                        and len(feedback_operation_id) == 32
                        and all(char in "0123456789abcdef" for char in feedback_operation_id)
                        and type(feedback_digest) is str
                        and len(feedback_digest) == 64
                        and all(char in "0123456789abcdef" for char in feedback_digest)
                    )
                    try:
                        updated_state = deepcopy(state)
                    except Exception as exc:  # noqa: BLE001 - isolate live recovery candidates.
                        self._logger.error(
                            "REQUEST_RECOVERY_LIVE_SNAPSHOT_COPY_FAILED request_id=%s error_type=%s",
                            request_id,
                            type(exc).__name__,
                        )
                        continue
                    updated_state["response"] = {
                        "success": False,
                        "status": "failed",
                        "reason": (
                            "computer_use_feedback_dispatch_interrupted"
                            if feedback_claim_interrupted
                            else (
                                "computer_use_session_admission_interrupted"
                                if live_task_admission
                                else "Execution interrupted by process restart"
                            )
                        ),
                    }
                    updated_state["progress"] = []
                    updated_state["status"] = "failed"
                    updated_state["updated_at"] = self._now()
                    if not self._persist_recovery_transition(
                        request_id,
                        updated_state,
                        expected_status="failed",
                    ):
                        # A failed or ambiguous write must not stop independent
                        # recovery candidates or be reflected only in memory.
                        continue
                    self.requests[request_id] = updated_state
                    request_metrics.status_changed(request_id, current, "failed")
                    terminal_state = updated_state

                if terminal_state is not None:
                    self._notify_terminal(request_id, terminal_state)
                    recovered += 1

            except Exception as exc:  # noqa: BLE001 - isolate malformed recovery candidates.
                self._logger.error(
                    "REQUEST_RECOVERY_CANDIDATE_FAILED request_id=%s error_type=%s",
                    request_id,
                    type(exc).__name__,
                )
                continue
        return recovered

    def _persist_recovery_transition(
        self,
        request_id: str,
        state: dict[str, Any],
        *,
        expected_status: str,
    ) -> bool:
        """Persist one startup transition, resolving post-replace errors by read-back."""
        response = state.get("response")
        expected_reason = (
            response.get("reason") if isinstance(response, dict) else None
        )
        try:
            self.store.save(request_id, state)
            return True
        except Exception as exc:  # noqa: BLE001 - filesystem/serialization failure requires durable read-back resolution.
            self._logger.error(
                "REQUEST_RECOVERY_PERSIST_FAILED request_id=%s error_type=%s",
                request_id,
                type(exc).__name__,
            )

        # RequestStore may raise after os.replace (for example, directory fsync).
        # Confirm the exact lifecycle marker before deciding whether the write
        # committed; never infer failure solely from the save exception.
        try:
            persisted = self.store.load(request_id)
        except Exception as exc:  # noqa: BLE001 - read-back boundary must distinguish unavailable persistence from absence.
            self._logger.error(
                "REQUEST_RECOVERY_READBACK_FAILED request_id=%s error_type=%s",
                request_id,
                type(exc).__name__,
            )
            return False
        persisted_response = (
            persisted.get("response") if isinstance(persisted, dict) else None
        )
        return bool(
            isinstance(persisted, dict)
            and persisted.get("request_id") == request_id
            and persisted.get("status") == expected_status
            and persisted.get("updated_at") == state.get("updated_at")
            and isinstance(persisted_response, dict)
            and persisted_response.get("reason") == expected_reason
        )

    def _recover_durable_computer_use_completion(
        self,
        request_id: str,
        expected_status: str,
    ) -> bool | None:
        """Replay only a previously persisted Task attestation; never capture on startup."""
        if self._before_complete is None:
            return False
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if (
                not isinstance(state, dict)
                or state.get("status") != expected_status
                or state.get("computer_use_enabled") is not True
                or state.get("computer_use_execution_admitted") is True
            ):
                return False
            try:
                if self._before_complete(request_id) is not True:
                    return False
            except Exception as exc:  # noqa: BLE001 - injected completion callback must fail closed when commit outcome is uncertain.
                self._logger.error(
                    "COMPUTER_USE_TASK_COMPLETION_RECOVERY_FAILED request_id=%s error_type=%s",
                    request_id,
                    type(exc).__name__,
                )
                # The Session completion callback may have committed durable
                # state before its adapter raised. Without positive evidence
                # either way, do not downgrade this Request to interrupted.
                return None
            try:
                updated_state = deepcopy(state)
            except Exception as exc:  # noqa: BLE001 - isolate live completion recovery candidates.
                self._logger.error(
                    "COMPUTER_USE_TASK_COMPLETION_RECOVERY_SNAPSHOT_FAILED request_id=%s error_type=%s",
                    request_id,
                    type(exc).__name__,
                )
                # The durable Request remains unchanged; do not turn an
                # unreadable completion candidate into an interrupted failure.
                return None
            updated_state["response"] = {
                "success": True,
                "status": "completed",
                "reason": "computer_use_task_completion_recovered",
            }
            updated_state["progress"] = []
            updated_state["status"] = "completed"
            updated_state["updated_at"] = self._now()
            if not self._persist_recovery_transition(
                request_id,
                updated_state,
                expected_status="completed",
            ):
                return None
            self.requests[request_id] = updated_state
            request_metrics.status_changed(request_id, expected_status, "completed")
        self._notify_terminal(request_id, updated_state)
        return True

    def run_if_computer_use_session_admission_active(
        self,
        request_id: str,
        operation: Callable[[dict[str, Any]], Any],
    ) -> tuple[bool, Any]:
        """Serialize initial durable Session creation against Request terminalization.

        The callback must be synchronous, bounded local persistence only, and
        must not mutate Request state or dispatch Worker/Provider/Tool work.
        Holding the admission lock until Session persistence completes ensures
        a terminal callback cannot run before the Session exists.
        """
        if (
            type(request_id) is not str
            or not request_id.strip()
            or len(request_id) > 256
            or any(ord(character) < 32 for character in request_id)
            or not callable(operation)
        ):
            return False, {"admission_rejected": "invalid_session_admission"}

        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if type(state) is not dict:
                return False, {"admission_rejected": "request_state_unavailable"}
            stored_request_id = state.get("request_id")
            status = state.get("status")
            if (
                type(stored_request_id) is not str
                or stored_request_id != request_id
                or type(status) is not str
                or status != "created"
                or state.get("computer_use_enabled") is not True
            ):
                return False, {"admission_rejected": "request_not_in_session_admission_state"}
            return True, operation(state)

    def update_status(self, request_id: str, status: str) -> bool:
        terminal_state = None
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if state is None:
                return False

            current = state["status"]
            if current == status:
                terminal_state = state if status in self.TERMINAL_STATUSES else None
            else:
                if status not in self.ALLOWED_TRANSITIONS.get(current, frozenset()):
                    return False

                updated_state = deepcopy(state)
                updated_state["status"] = status
                updated_state["updated_at"] = self._now()
                self.store.save(request_id, updated_state)
                self.requests[request_id] = updated_state
                request_metrics.status_changed(request_id, current, status)
                if status in self.TERMINAL_STATUSES:
                    terminal_state = updated_state

        # Terminal cleanup can perform I/O; keep it outside the admission lock.
        if terminal_state is not None:
            self._notify_terminal(request_id, terminal_state)
        return True

    def set_response(self, request_id: str, response, *, completion_prepared: bool | None = None):
        if completion_prepared is None and isinstance(response, dict) and response.get("success") is True and response.get("status") in {
            "completed", "response_completed", None,
        }:
            with self._computer_use_admission_lock:
                state = self.requests.get(request_id)
                should_prepare = bool(
                    state is not None
                    and state.get("status") not in self.TERMINAL_STATUSES
                    and state.get("computer_use_enabled") is True
                    and self._prepare_complete is not None
                    and (
                        response.get("status") != "response_completed"
                        or self._response_completed_rejection_code(response) is None
                    )
                )
            if should_prepare:
                try:
                    completion_prepared = self._prepare_complete(request_id) is True
                except Exception as exc:  # noqa: BLE001 - injected completion-preparation callback must fail closed.
                    self._logger.error(
                        "COMPUTER_USE_TASK_COMPLETION_PREPARATION_FAILED request_id=%s error_type=%s",
                        request_id,
                        type(exc).__name__,
                    )
                    completion_prepared = False
        with self._computer_use_admission_lock:
            succeeded, terminal_state = self._set_response_locked(
                request_id,
                response,
                completion_prepared=completion_prepared,
            )
        if terminal_state is not None:
            self._notify_terminal(request_id, terminal_state)
        return succeeded

    def _set_response_locked(
        self,
        request_id: str,
        response,
        *,
        completion_prepared: bool | None = None,
        clear_operation_scope: bool = False,
    ):
        state = self.requests.get(request_id)
        if state is None or state["status"] in self.TERMINAL_STATUSES:
            return False, None

        if isinstance(response, dict):
            execution_status = response.get("status")
            success = response.get("success")

            if execution_status == "completed":
                if success is not True:
                    response = self._invalid_execution_response(response)
                    target_status = "failed"
                else:
                    target_status = "completed"
            elif execution_status == "cancelled":
                if success is not False:
                    response = self._invalid_execution_response(response)
                    target_status = "failed"
                else:
                    target_status = "cancelled"
            elif execution_status == "failed":
                if success is not False:
                    response = self._invalid_execution_response(response)
                    target_status = "failed"
                else:
                    target_status = "failed"
            elif execution_status == "response_completed":
                response_payload = response.get("response")
                rejection_code = self._response_completed_rejection_code(response)
                if rejection_code is None:
                    # CHAT/QUESTION returns ordinary text and must not enter the
                    # Action execution contract. Normalize only the outer request
                    # lifecycle status; preserve the provider response payload.
                    target_status = "completed"
                else:
                    result_value = (
                        response_payload.get("result")
                        if isinstance(response_payload, dict)
                        else None
                    )
                    self._logger.error(
                        "REQUEST_RESPONSE_CONTRACT_REJECTED request_id=%s code=%s "
                        "outer_success=%s response_type=%s inner_success=%s "
                        "result_type=%s result_chars=%s actions_type=%s "
                        "interaction_kind=%s",
                        request_id,
                        rejection_code,
                        success is True,
                        type(response_payload).__name__,
                        (
                            response_payload.get("success") is True
                            if isinstance(response_payload, dict)
                            else False
                        ),
                        type(result_value).__name__,
                        len(result_value) if isinstance(result_value, str) else 0,
                        (
                            type(response_payload.get("actions")).__name__
                            if isinstance(response_payload, dict)
                            else "missing"
                        ),
                        (
                            response_payload.get("interaction_kind")
                            if isinstance(response_payload, dict)
                            else None
                        ),
                    )
                    response = self._invalid_execution_response(response)
                    target_status = "failed"
            elif execution_status in {"intelligence_proposed", "planning_review_required", "clarify", "rejected"}:
                if (
                    execution_status in {"intelligence_proposed", "planning_review_required"}
                    and success is not True
                ) or (
                    execution_status in {"clarify", "rejected"}
                    and success is not False
                ):
                    response = self._invalid_execution_response(response)
                    target_status = "failed"
                else:
                    target_status = execution_status
            elif execution_status in {"no_provider_available", "provider_required"}:
                target_status = "failed"
            elif execution_status is None and isinstance(success, bool):
                target_status = "completed" if success else "failed"
            else:
                response = self._invalid_execution_response(response)
                target_status = "failed"
        else:
            response = self._invalid_execution_response(response)
            target_status = "failed"

        if target_status not in self.ALLOWED_TRANSITIONS.get(
            state["status"],
            frozenset(),
        ):
            return False, None

        if target_status == "completed" and state.get("computer_use_enabled") is True:
            # A prepared flag is not a substitute for the Backend-owned Session commit.
            completion_verified = (
                completion_prepared is not False and self._before_complete is not None
            )
            if completion_verified:
                try:
                    completion_verified = self._before_complete(request_id) is True
                except Exception as exc:  # noqa: BLE001 - injected completion callback must fail closed.
                    self._logger.error(
                        "COMPUTER_USE_TASK_COMPLETION_FINALIZATION_FAILED request_id=%s error_type=%s",
                        request_id,
                        type(exc).__name__,
                    )
                    completion_verified = False
            if not completion_verified:
                response = {
                    "success": False,
                    "status": "failed",
                    "reason": "computer_use_task_completion_unverified",
                }
                target_status = "failed"

        updated_state = deepcopy(state)
        updated_state["response"] = response
        updated_state["progress"] = []
        updated_state["status"] = target_status
        if clear_operation_scope:
            updated_state["computer_use_operation_id"] = None
            updated_state["computer_use_operation_action_id"] = None
        updated_state["updated_at"] = self._now()
        self.store.save(request_id, updated_state)
        self.requests[request_id] = updated_state
        request_metrics.status_changed(
            request_id,
            state["status"],
            target_status,
        )
        return True, updated_state


    @staticmethod
    def _response_completed_rejection_code(response: dict[str, Any]) -> str | None:
        """Return a non-sensitive reason code for invalid CHAT/QUESTION envelopes."""
        if response.get("success") is not True:
            return "outer_success_not_true"
        payload = response.get("response")
        if not isinstance(payload, dict):
            return "response_payload_not_object"
        if payload.get("success") is not True:
            return "inner_success_not_true"
        result = payload.get("result")
        if not isinstance(result, str):
            return "result_not_string"
        if not result.strip():
            return "result_empty"
        if payload.get("actions") != []:
            return "actions_not_empty_list"
        if payload.get("interaction_kind") not in {"chat", "question"}:
            return "interaction_kind_invalid"
        return None

    @staticmethod
    def _invalid_execution_response(response):
        return {
            "success": False,
            "status": "failed",
            "reason": "Invalid execution response",
            "response": response,
        }

    def run_if_computer_use_active(self, request_id: str, operation):
        """Run an admission operation atomically against request cancellation.

        The callback must be short and must only perform the durable approval
        claim; never dispatch an OS action while this lock is held.
        """
        if not callable(operation):
            raise TypeError("operation must be callable")
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if state is None:
                return False, {"admission_rejected": "request_not_found"}
            if state.get("status") == "cancelled":
                return False, {"admission_rejected": "parent_request_cancelled"}
            if state.get("computer_use_enabled") is not True:
                return False, {"admission_rejected": "computer_use_not_enabled"}
            if state.get("status") != "awaiting_computer_use":
                return False, {"admission_rejected": "request_not_awaiting_computer_use"}
            if state.get("computer_use_execution_admitted") is True:
                return False, {"admission_rejected": "execution_already_admitted"}
            result = operation()
            if not isinstance(result, dict):
                return True, result
            # Persist the admission fence before releasing the cancellation
            # lock. A later cancellation may terminalize this Request, while its
            # synchronous process latch and the final dispatch check prevent a
            # not-yet-started Action from crossing the native side-effect boundary.
            # Startup recovery resolves interrupted claims as unknown.
            updated_state = deepcopy(state)
            updated_state["computer_use_execution_admitted"] = True
            updated_state["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated_state)
            except Exception:  # noqa: BLE001 - durable admission write failure must fence execution.
                # The approval claim already exists. Return its opaque claim
                # internally so the caller can fence it as unknown, never run it.
                return False, {"admission_persistence_failed": True, "claim": result}
            self.requests[request_id] = updated_state
            return True, result

    def run_if_computer_use_completion_active(self, request_id: str, operation):
        """Serialize Task completion persistence against Request terminalization/cancellation.

        The callback must be a bounded local persistence operation. Unlike Action
        admission, completion does not create a new execution-admission fence.
        """
        if not callable(operation):
            raise TypeError("operation must be callable")
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if state is None:
                return False, {"completion_rejected": "request_not_found"}
            if state.get("computer_use_enabled") is not True:
                return False, {"completion_rejected": "computer_use_not_enabled"}
            if state.get("status") not in {"running", "awaiting_computer_use"}:
                return False, {"completion_rejected": "parent_request_not_active"}
            if state.get("computer_use_execution_admitted") is True:
                return False, {"completion_rejected": "computer_use_execution_still_admitted"}
            return True, operation()

    def run_if_operation_action_active(self, request_id: str, operation_id: str, operation):
        """Atomically persist one Operation Action admission against request cancellation."""
        if not callable(operation):
            raise TypeError("operation must be callable")
        if not isinstance(operation_id, str) or len(operation_id) != 32:
            return False, {"admission_rejected": "invalid_operation_id"}
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if state is None or state.get("status") == "cancelled":
                return False, {"admission_rejected": "request_not_found_or_cancelled"}
            if state.get("computer_use_enabled") is not True or state.get("status") != "awaiting_computer_use":
                return False, {"admission_rejected": "computer_use_session_not_active"}
            bound = state.get("computer_use_operation_id")
            if bound not in (None, operation_id):
                return False, {"admission_rejected": "different_operation_already_bound"}
            if state.get("computer_use_execution_admitted") is True:
                return False, {"admission_rejected": "action_admission_already_in_flight"}
            result = operation()
            if isinstance(result, dict) and result.get("idempotent_replay") is True:
                # A terminal ledger replay is read-only: return its prior
                # result without acquiring a new in-flight cancellation fence.
                return True, result
            if not isinstance(result, dict) or not isinstance(result.get("action_id"), str):
                return False, {"admission_rejected": "durable_action_admission_failed"}
            updated = deepcopy(state)
            updated["computer_use_operation_id"] = operation_id
            updated["computer_use_operation_action_id"] = result["action_id"]
            updated["computer_use_execution_admitted"] = True
            updated["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - durable admission write failure must fence execution.
                return False, {"admission_persistence_failed": True, "claim": result}
            self.requests[request_id] = updated
            return True, result

    def bind_proposed_computer_use_operation(
        self,
        request_id: str,
        operation_id: str,
        *,
        conversation_id: str,
        provider_id: str,
        model_id: str,
    ) -> bool:
        """Move a running Computer Use Request into its exact pending-approval scope."""
        values = (request_id, operation_id, conversation_id, provider_id, model_id)
        if any(not isinstance(value, str) or not value.strip() for value in values):
            return False
        if len(operation_id) != 32 or any(char not in "0123456789abcdef" for char in operation_id):
            return False
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if (
                not isinstance(state, dict)
                or state.get("request_id") != request_id
                or state.get("conversation_id") != conversation_id
                or state.get("computer_use_enabled") is not True
                or state.get("computer_use_provider_id") != provider_id
                or state.get("computer_use_model_id") != model_id
                or state.get("computer_use_execution_admitted") is True
                or state.get("status") not in {"running", "awaiting_computer_use"}
            ):
                return False
            existing = state.get("computer_use_operation_id")
            if existing not in (None, operation_id):
                return False
            if state.get("status") == "awaiting_computer_use" and existing == operation_id:
                return True
            updated = deepcopy(state)
            previous_status = updated["status"]
            updated["status"] = "awaiting_computer_use"
            updated["computer_use_operation_id"] = operation_id
            updated["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - Request persistence failure must reject the state transition.
                return False
            self.requests[request_id] = updated
            request_metrics.status_changed(request_id, previous_status, "awaiting_computer_use")
            return True

    def rollback_proposed_computer_use_operation(
        self,
        request_id: str,
        operation_id: str,
    ) -> bool:
        """Undo only an uncommitted proposal binding; never clear an executing Operation."""
        if (
            not isinstance(request_id, str) or not request_id.strip()
            or not isinstance(operation_id, str) or len(operation_id) != 32
            or any(char not in "0123456789abcdef" for char in operation_id)
        ):
            return False
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if (
                not isinstance(state, dict)
                or state.get("status") != "awaiting_computer_use"
                or state.get("computer_use_enabled") is not True
                or state.get("computer_use_operation_id") != operation_id
                or state.get("computer_use_execution_admitted") is True
            ):
                return False
            updated = deepcopy(state)
            updated["status"] = "running"
            updated["computer_use_operation_id"] = None
            updated["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - Request persistence failure must reject the state transition.
                return False
            self.requests[request_id] = updated
            request_metrics.status_changed(request_id, "awaiting_computer_use", "running")
            return True

    def prepare_computer_use_feedback(
        self,
        request_id: str,
        *,
        operation_id: str,
        feedback_digest: str,
    ) -> bool:
        """Persist one exact terminal Operation feedback dispatch claim."""
        if (
            type(request_id) is not str or not request_id.strip()
            or type(operation_id) is not str or len(operation_id) != 32
            or any(char not in "0123456789abcdef" for char in operation_id)
            or type(feedback_digest) is not str or len(feedback_digest) != 64
            or any(char not in "0123456789abcdef" for char in feedback_digest)
        ):
            return False
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if type(state) is not dict:
                return False
            stored_request_id = state.get("request_id")
            stored_status = state.get("status")
            stored_operation_id = state.get("computer_use_operation_id")
            stored_feedback_operation_id = state.get("computer_use_feedback_operation_id")
            if (
                type(stored_request_id) is not str
                or stored_request_id != request_id
                or type(stored_status) is not str
                or stored_status != "awaiting_computer_use"
                or state.get("computer_use_enabled") is not True
                or state.get("computer_use_execution_admitted") is True
                or (
                    stored_operation_id is not None
                    and (
                        type(stored_operation_id) is not str
                        or stored_operation_id != operation_id
                    )
                )
                or (
                    stored_feedback_operation_id is not None
                    and type(stored_feedback_operation_id) is not str
                )
            ):
                return False
            if stored_feedback_operation_id == operation_id:
                return False
            updated = deepcopy(state)
            updated["computer_use_feedback_operation_id"] = operation_id
            updated["computer_use_feedback_digest"] = feedback_digest
            updated["computer_use_feedback_state"] = "queued"
            updated["status"] = "queued"
            updated["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - Request persistence failure must reject the state transition.
                return False
            self.requests[request_id] = updated
            request_metrics.status_changed(request_id, "awaiting_computer_use", "queued")
            return True

    def release_operation_scope_and_prepare_computer_use_feedback(
        self,
        request_id: str,
        *,
        operation_id: str,
        feedback_digest: str,
    ) -> bool:
        """Atomically release one Operation scope and claim its exact feedback."""
        if (
            type(request_id) is not str or not request_id.strip()
            or type(operation_id) is not str or len(operation_id) != 32
            or any(char not in "0123456789abcdef" for char in operation_id)
            or type(feedback_digest) is not str or len(feedback_digest) != 64
            or any(char not in "0123456789abcdef" for char in feedback_digest)
        ):
            return False
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if type(state) is not dict:
                return False
            stored_request_id = state.get("request_id")
            stored_status = state.get("status")
            stored_operation_id = state.get("computer_use_operation_id")
            stored_feedback_operation_id = state.get("computer_use_feedback_operation_id")
            execution_admitted = state.get("computer_use_execution_admitted")
            if (
                type(stored_request_id) is not str
                or stored_request_id != request_id
                or type(stored_status) is not str
                or stored_status != "awaiting_computer_use"
                or state.get("computer_use_enabled") is not True
                or (execution_admitted is not None and execution_admitted is not False)
                or (
                    stored_operation_id is not None
                    and (
                        type(stored_operation_id) is not str
                        or stored_operation_id != operation_id
                    )
                )
                or (
                    stored_feedback_operation_id is not None
                    and (
                        type(stored_feedback_operation_id) is not str
                        or stored_feedback_operation_id == operation_id
                    )
                )
            ):
                return False

            updated = deepcopy(state)
            updated["computer_use_operation_id"] = None
            updated["computer_use_operation_action_id"] = None
            updated["computer_use_feedback_operation_id"] = operation_id
            updated["computer_use_feedback_digest"] = feedback_digest
            updated["computer_use_feedback_state"] = "queued"
            updated["status"] = "queued"
            updated["updated_at"] = self._now()
            try:
                # One durable Request-store write is the commit point for both
                # scope release and the at-most-once feedback dispatch claim.
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - atomic Request persistence failure must reject dispatch admission.
                return False
            self.requests[request_id] = updated
            request_metrics.status_changed(request_id, "awaiting_computer_use", "queued")
            return True

    def run_computer_use_feedback_dispatch_admission(
        self,
        request_id: str,
        *,
        operation_id: str,
        feedback_digest: str,
        admission: Callable[[dict[str, Any]], Any],
        terminalize_on_rejection: bool = False,
    ) -> Any:
        """Register feedback dispatch while serialized against Request cancellation.

        The callback must be synchronous and bounded. For CU-E it may perform
        one read-only exact Session snapshot guard before creating/registering the
        local Worker task. It must not await, use network/Provider/Tool/Workspace I/O,
        or perform Session/Request mutations. When enabled, a rejected callback
        terminalizes the exact queued feedback Request under this same lock.
        """
        if (
            type(request_id) is not str or not request_id.strip()
            or type(operation_id) is not str or len(operation_id) != 32
            or any(char not in "0123456789abcdef" for char in operation_id)
            or type(feedback_digest) is not str or len(feedback_digest) != 64
            or any(char not in "0123456789abcdef" for char in feedback_digest)
            or not callable(admission)
            or type(terminalize_on_rejection) is not bool
        ):
            return None

        terminal_state = None
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if type(state) is not dict:
                return None
            stored_request_id = state.get("request_id")
            stored_status = state.get("status")
            stored_operation_id = state.get("computer_use_feedback_operation_id")
            stored_feedback_digest = state.get("computer_use_feedback_digest")
            stored_feedback_state = state.get("computer_use_feedback_state")
            execution_admitted = state.get("computer_use_execution_admitted")
            if (
                type(stored_request_id) is not str
                or stored_request_id != request_id
                or type(stored_status) is not str
                or stored_status != "queued"
                or state.get("computer_use_enabled") is not True
                or (execution_admitted is not None and execution_admitted is not False)
                or type(stored_operation_id) is not str
                or stored_operation_id != operation_id
                or type(stored_feedback_digest) is not str
                or stored_feedback_digest != feedback_digest
                or type(stored_feedback_state) is not str
                or stored_feedback_state != "queued"
            ):
                return None
            result = admission(deepcopy(state))
            if result is None and terminalize_on_rejection:
                # A guard rejection and its terminal Request transition are one
                # admission decision. Do not release the lock and race another
                # Worker registration before failing the Request closed.
                terminalized, terminal_state = self._set_response_locked(
                    request_id,
                    {
                        "success": False,
                        "status": "failed",
                        "reason": "computer_use_feedback_session_admission_rejected",
                    },
                )
                if not terminalized:
                    self._logger.error(
                        "COMPUTER_USE_FEEDBACK_ADMISSION_REJECTION_TERMINALIZATION_FAILED request_id=%s",
                        request_id,
                    )

        if terminal_state is not None:
            self._notify_terminal(request_id, terminal_state)
        return result

    def clear_computer_use_feedback_preparation(
        self,
        request_id: str,
        *,
        operation_id: str,
        feedback_digest: str,
    ) -> bool:
        """Release only the exact unqueued feedback claim after submission was refused."""
        if (
            type(request_id) is not str
            or not request_id.strip()
            or type(operation_id) is not str
            or len(operation_id) != 32
            or any(char not in "0123456789abcdef" for char in operation_id)
            or type(feedback_digest) is not str
            or len(feedback_digest) != 64
            or any(char not in "0123456789abcdef" for char in feedback_digest)
        ):
            return False
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if type(state) is not dict:
                return False

            stored_request_id = state.get("request_id")
            stored_status = state.get("status")
            stored_operation_id = state.get("computer_use_feedback_operation_id")
            stored_feedback_digest = state.get("computer_use_feedback_digest")
            stored_feedback_state = state.get("computer_use_feedback_state")
            if (
                type(stored_request_id) is not str
                or stored_request_id != request_id
                or type(stored_status) is not str
                or stored_status != "queued"
                or type(stored_operation_id) is not str
                or stored_operation_id != operation_id
                or type(stored_feedback_digest) is not str
                or stored_feedback_digest != feedback_digest
                or type(stored_feedback_state) is not str
                or stored_feedback_state != "queued"
            ):
                return False

            updated = deepcopy(state)
            updated.pop("computer_use_feedback_operation_id", None)
            updated.pop("computer_use_feedback_digest", None)
            updated.pop("computer_use_feedback_state", None)
            updated["status"] = "awaiting_computer_use"
            updated["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - Request persistence failure must reject the state transition.
                return False
            self.requests[request_id] = updated
            request_metrics.status_changed(request_id, "queued", "awaiting_computer_use")
            return True

    def bind_computer_use_operation(
        self,
        request_id: str,
        operation_id: str,
        *,
        provider_id: str,
        model_id: str,
    ) -> bool:
        """Bind an approved Operation before its first observation or Action."""
        if (
            not isinstance(operation_id, str)
            or len(operation_id) != 32
            or any(character not in "0123456789abcdef" for character in operation_id)
            or not isinstance(provider_id, str)
            or not provider_id.strip()
            or not isinstance(model_id, str)
            or not model_id.strip()
        ):
            return False
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if (
                state is None
                or state.get("status") != "awaiting_computer_use"
                or state.get("computer_use_enabled") is not True
                or state.get("provider") != provider_id
                or state.get("computer_use_model_id") != model_id
            ):
                return False
            bound = state.get("computer_use_operation_id")
            if bound not in (None, operation_id):
                return False
            if bound == operation_id:
                return True
            updated = deepcopy(state)
            updated["computer_use_operation_id"] = operation_id
            updated["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - Request persistence failure must reject the state transition.
                return False
            self.requests[request_id] = updated
            return True

    def release_operation_action_admission(self, request_id: str, operation_id: str, action_id: str) -> bool:
        """Release only the matching Action fence after a trusted terminal outcome."""
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if state is None or state.get("computer_use_execution_admitted") is not True or state.get("computer_use_operation_id") != operation_id or state.get("computer_use_operation_action_id") != action_id:
                return False
            updated = deepcopy(state)
            updated["computer_use_execution_admitted"] = False
            updated["computer_use_operation_action_id"] = None
            updated["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - Request persistence failure must reject the state transition.
                return False
            self.requests[request_id] = updated
            return True

    def run_if_operation_reconciliation_allowed(
        self, request_id: str, operation_id: str, operation
    ):
        """Serialize Session reconciliation with cancellation and use fresh Request state.

        Active Requests require the exact Operation scope and an idle Action
        admission fence. Terminal Requests may reconcile only to release the
        durable Operation fence; the callback receives the terminal snapshot so
        it cannot emit resumable Provider feedback.
        """
        if not callable(operation):
            raise TypeError("operation must be callable")
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            return False, {"reconciliation_rejected": "invalid_request_id"}
        if not isinstance(operation_id, str) or len(operation_id) != 32 or any(
            char not in "0123456789abcdef" for char in operation_id
        ):
            return False, {"reconciliation_rejected": "invalid_operation_id"}
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if state is None or state.get("computer_use_enabled") is not True:
                return False, {"reconciliation_rejected": "computer_use_request_unavailable"}
            status = state.get("status")
            if status == "awaiting_computer_use":
                # The Request scope may already have been released after the
                # Operation's terminal outcome became durable. In that case,
                # the callback must independently prove the exact Operation
                # against the durable Session while this lock excludes a new
                # Action admission. A different non-empty Request binding is
                # never eligible for reconciliation.
                if (
                    state.get("computer_use_operation_id") not in (None, operation_id)
                    or state.get("computer_use_execution_admitted") is True
                ):
                    return False, {"reconciliation_rejected": "active_operation_scope_mismatch"}
            elif status in self.TERMINAL_STATUSES:
                if state.get("computer_use_operation_id") not in (None, operation_id):
                    return False, {"reconciliation_rejected": "terminal_operation_scope_mismatch"}
            else:
                return False, {"reconciliation_rejected": "request_not_reconcilable"}
            return True, operation(deepcopy(state))

    def run_if_operation_scope_active(self, request_id: str, operation_id: str, operation):
        """Serialize a short durable terminal transition against request cancellation."""
        if not callable(operation):
            raise TypeError("operation must be callable")
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            return False, {"operation_rejected": "invalid_request_id"}
        if not isinstance(operation_id, str) or len(operation_id) != 32 or any(
            char not in "0123456789abcdef" for char in operation_id
        ):
            return False, {"operation_rejected": "invalid_operation_id"}
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if (
                state is None
                or state.get("status") != "awaiting_computer_use"
                or state.get("computer_use_enabled") is not True
                or state.get("computer_use_operation_id") != operation_id
                or state.get("computer_use_execution_admitted") is True
            ):
                return False, {"operation_rejected": "operation_scope_not_active"}
            return True, operation()

    def terminalize_computer_use_feedback(
        self,
        request_id: str,
        *,
        operation_id: str,
        reason: str,
        session_guard: Callable[[dict[str, Any]], bool],
    ) -> bool:
        """Atomically release the exact Operation scope and fail an idle CU-E Request.

        The synchronous Session guard runs under the Request admission/cancellation
        lock. It must perform only a bounded read-only Session check; it must not
        await or perform Provider, Tool, Workspace, or network I/O.
        """
        allowed_reasons = {
            "computer_use_feedback_deadline_elapsed",
            "computer_use_session_expired",
            "computer_use_iteration_budget_exhausted",
        }
        if (
            not isinstance(request_id, str)
            or not request_id.strip()
            or len(request_id) > 256
            or not isinstance(operation_id, str)
            or len(operation_id) != 32
            or any(character not in "0123456789abcdef" for character in operation_id)
            or not isinstance(reason, str)
            or reason not in allowed_reasons
            or not callable(session_guard)
        ):
            return False

        response = {
            "success": False,
            "status": "failed",
            "reason": reason,
        }
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if (
                not isinstance(state, dict)
                or state.get("request_id") != request_id
                or state.get("status") != "awaiting_computer_use"
                or state.get("computer_use_enabled") is not True
                or state.get("computer_use_execution_admitted") is True
                or state.get("computer_use_operation_id") not in (None, operation_id)
                or state.get("computer_use_operation_action_id") is not None
            ):
                return False
            try:
                if session_guard(deepcopy(state)) is not True:
                    return False
            except Exception as exc:  # noqa: BLE001 - injected Session guard failure must fail closed.
                self._logger.error(
                    "COMPUTER_USE_FEEDBACK_TERMINAL_SESSION_GUARD_FAILED request_id=%s error_type=%s",
                    request_id,
                    type(exc).__name__,
                )
                return False

            succeeded, terminal_state = self._set_response_locked(
                request_id,
                response,
                clear_operation_scope=True,
            )

        if terminal_state is not None:
            self._notify_terminal(request_id, terminal_state)
        return succeeded

    def release_operation_scope(self, request_id: str, operation_id: str) -> bool:
        """Unbind an Operation only after its trusted terminal outcome is durable."""
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if (
                state is None
                or state.get("status") != "awaiting_computer_use"
                or state.get("computer_use_enabled") is not True
                or state.get("computer_use_execution_admitted") is True
                or state.get("computer_use_operation_id") not in (None, operation_id)
            ):
                return False
            if state.get("computer_use_operation_id") is None:
                return True
            updated = deepcopy(state)
            updated["computer_use_operation_id"] = None
            updated["computer_use_operation_action_id"] = None
            updated["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - Request persistence failure must reject the state transition.
                return False
            self.requests[request_id] = updated
            return True

    def complete_computer_use_session(self, request_id: str) -> bool:
        """Atomically close an idle multi-step session against concurrent Action admission."""
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            return False
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if (
                state is None
                or state.get("computer_use_enabled") is not True
                or state.get("computer_use_execution_admitted") is True
            ):
                return False
            current = state.get("status")
            if current == "completed":
                return True
            if current != "awaiting_computer_use":
                return False
            updated_state = deepcopy(state)
            updated_state["status"] = "completed"
            updated_state["computer_use_followup_prompt"] = None
            updated_state["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated_state)
            except Exception:  # noqa: BLE001 - Request persistence failure must reject the state transition.
                return False
            self.requests[request_id] = updated_state
            request_metrics.status_changed(request_id, current, "completed")

        # Session reconciliation and payload cleanup perform durable/filesystem
        # I/O and must run after releasing the admission/cancellation lock.
        self._notify_terminal(request_id, updated_state)
        return True

    def release_computer_use_execution_admission(self, request_id: str) -> bool:
        """Release the in-flight fence after one Action reaches a durable terminal result.

        This permits the next separately approved Action in the same Computer Use
        request while preserving cancellation exclusion during each dispatch.
        """
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            return False
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if state is None or state.get("computer_use_execution_admitted") is not True:
                return False
            updated_state = deepcopy(state)
            updated_state["computer_use_execution_admitted"] = False
            updated_state["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated_state)
            except Exception:  # noqa: BLE001 - Request persistence failure must reject the state transition.
                return False
            self.requests[request_id] = updated_state
            return True

    def cancel(
        self,
        request_id: str,
        reason: str = "Request cancelled",
        *,
        on_cancel: Callable[[], object] | None = None,
    ) -> bool:
        if on_cancel is not None and not callable(on_cancel):
            raise TypeError("on_cancel must be callable")
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if state is None or state["status"] in self.TERMINAL_STATUSES:
                return False
            operation_action_in_flight = (
                state.get("computer_use_execution_admitted") is True
                and isinstance(state.get("computer_use_operation_id"), str)
                and isinstance(state.get("computer_use_operation_action_id"), str)
            )
            if (
                state.get("computer_use_execution_admitted") is True
                and not operation_action_in_flight
            ):
                return False
            if "cancelled" not in self.ALLOWED_TRANSITIONS.get(
                state["status"],
                frozenset(),
            ):
                return False
            if on_cancel is not None:
                try:
                    if on_cancel() is not True:
                        return False
                except Exception:
                    self._logger.exception(
                        "REQUEST_CANCELLATION_LATCH_FAILED request_id=%s",
                        request_id,
                    )
                    return False

            updated_state = deepcopy(state)
            updated_state["response"] = {
                "success": False,
                "status": "cancelled",
                "reason": reason,
            }
            updated_state["progress"] = []
            updated_state["status"] = "cancelled"
            updated_state["updated_at"] = self._now()
            self.store.save(request_id, updated_state)
            self.requests[request_id] = updated_state
            request_metrics.status_changed(
                request_id,
                state["status"],
                "cancelled",
            )

        # Payload cleanup performs filesystem I/O and must not run while the
        # Computer Use admission/cancellation lock is held.
        self._notify_terminal(request_id, updated_state)
        return True

    def set_progress(self, request_id: str, progress_id: str, label: str, *, active: bool = True) -> bool:
        if (
            not isinstance(progress_id, str) or not progress_id.strip() or len(progress_id.strip()) > 120
            or not isinstance(label, str) or not label.strip() or len(label.strip()) > 240
        ):
            return False
        state = self.requests.get(request_id)
        if state is None or state.get("status") in self.TERMINAL_STATUSES:
            return False
        updated_state = deepcopy(state)
        current = updated_state.get("progress")
        progress = list(current) if isinstance(current, list) else []
        progress_id = progress_id.strip()
        label = label.strip()
        progress = [item for item in progress if not isinstance(item, dict) or item.get("id") != progress_id]
        if active:
            progress.append({"id": progress_id, "label": label})
        updated_state["progress"] = progress[:20]
        updated_state["updated_at"] = self._now()
        self.store.save(request_id, updated_state)
        self.requests[request_id] = updated_state
        return True

    def run_computer_use_session_transition(
        self,
        request_id: str,
        *,
        session_binding: dict[str, str],
        transition: Callable[[dict[str, Any]], Any],
    ) -> Any:
        """Serialize a durable Session transition against Request cancellation.

        The callback executes while the Request admission lock is held. Keep it
        bounded and use SessionStore CAS; never perform network, Provider,
        dispatch, Operation or Workspace I/O inside this callback.
        """
        required_binding = {
            "request_id", "conversation_id", "provider_id",
            "model_id", "provider_fingerprint",
        }
        if (
            not isinstance(request_id, str)
            or not request_id.strip()
            or not isinstance(session_binding, dict)
            or set(session_binding) != required_binding
            or any(not isinstance(value, str) or not value.strip() for value in session_binding.values())
            or session_binding["request_id"] != request_id
            or not callable(transition)
        ):
            raise ValueError("Computer Use Session transition binding is invalid")

        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if (
                not isinstance(state, dict)
                or state.get("request_id") != request_id
                or state.get("computer_use_enabled") is not True
                or state.get("status") not in {"running", "awaiting_computer_use"}
            ):
                raise RuntimeError("Computer Use Request is not eligible for Session transition")

            request_binding = {
                "request_id": state.get("request_id"),
                "conversation_id": state.get("conversation_id"),
                "provider_id": state.get("computer_use_provider_id"),
                "model_id": state.get("computer_use_model_id"),
                "provider_fingerprint": state.get("computer_use_provider_fingerprint"),
            }
            if request_binding != session_binding:
                raise RuntimeError("Computer Use Request and Session identity do not match")

            deadline = state.get("deadline_at")
            if not isinstance(deadline, str) or not deadline.strip():
                raise RuntimeError("Computer Use Request deadline is unavailable")
            try:
                parsed_deadline = datetime.fromisoformat(
                    deadline.replace("Z", "+00:00")  # noqa: FURB162 - retain Python 3.10 trailing-Z compatibility.
                )
            except ValueError as exc:
                raise RuntimeError("Computer Use Request deadline is invalid") from exc
            now = datetime.now(timezone.utc)  # noqa: UP017 - preserve Python 3.10 support
            if (
                parsed_deadline.tzinfo is None
                or parsed_deadline.utcoffset() is None
                or parsed_deadline.astimezone(timezone.utc) <= now  # noqa: UP017 - preserve Python 3.10 support
            ):
                raise RuntimeError("Computer Use Request deadline has elapsed")
            return transition(deepcopy(state))

    def run_computer_use_tool_admission(
        self,
        request_id: str,
        *,
        session_binding: dict[str, str],
        admission: Callable[[dict[str, Any]], Any],
    ) -> Any:
        """Run durable Tool admission while serialized against Request cancellation."""
        def admit(state: dict[str, Any]) -> Any:
            if state.get("computer_use_execution_admitted") is True:
                raise RuntimeError("Computer Use Request is not eligible for Tool admission")
            return admission(state)

        return self.run_computer_use_session_transition(
            request_id,
            session_binding=session_binding,
            transition=admit,
        )

    def record_computer_use_tool_route(self, request_id: str, *, session_id: str, iteration_id: str,
        provider_interaction_id: str, route: str, status: str, reason_code: str | None = None,
        provider_id: str | None = None, model_id: str | None = None, protocol: str | None = None,
        mediator_provider_id: str | None = None, mediator_model_id: str | None = None) -> bool:
        """Persist one allowlisted, Request/interaction-bound route disclosure."""
        opaque_values = (session_id, iteration_id, provider_interaction_id)
        if any(not isinstance(value, str) or len(value) != 32 or
               any(char not in "0123456789abcdef" for char in value) for value in opaque_values):
            return False
        if not isinstance(route, str) or route not in {"native_provider", "structured_output", "mediator", "unavailable"}:
            return False
        if status not in {"selected", "unavailable"} or (status == "unavailable") != (route == "unavailable"):
            return False
        allowed_reasons = {"no_compatible_route", "capability_negotiation_failed", "adapter_binding_unavailable"}
        if (status == "unavailable" and reason_code not in allowed_reasons) or (status == "selected" and reason_code is not None):
            return False
        def valid_text(value: str | None, maximum: int = 256) -> bool:
            return value is None or (isinstance(value, str) and bool(value.strip()) and value == value.strip()
                and len(value) <= maximum and not any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value))
        if any(not valid_text(value) for value in (provider_id, model_id, protocol, mediator_provider_id, mediator_model_id)):
            return False
        if route in {"native_provider", "structured_output"} and not all(isinstance(v, str) and v for v in (provider_id, model_id, protocol)):
            return False
        if route == "mediator" and not all(isinstance(v, str) and v for v in (provider_id, model_id, mediator_provider_id, mediator_model_id, protocol)):
            return False
        diagnostic = {"request_id": request_id, "session_id": session_id, "iteration_id": iteration_id,
            "provider_interaction_id": provider_interaction_id, "route": route, "status": status}
        if reason_code is not None:
            diagnostic["reason_code"] = reason_code
        for key, value in (("provider_id", provider_id), ("model_id", model_id), ("protocol", protocol),
            ("mediator_provider_id", mediator_provider_id), ("mediator_model_id", mediator_model_id)):
            if value is not None:
                diagnostic[key] = value
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if type(state) is not dict or state.get("request_id") != request_id or state.get("computer_use_enabled") is not True or state.get("status") != "running":
                return False
            existing = state.get("computer_use_tool_routes", [])
            if not isinstance(existing, list) or len(existing) > 32:
                return False
            for item in existing:
                if isinstance(item, dict) and item.get("provider_interaction_id") == provider_interaction_id:
                    return item == diagnostic
            if len(existing) >= 32:
                return False
            updated = deepcopy(state)
            updated["computer_use_tool_routes"] = [*existing, diagnostic]
            updated["updated_at"] = self._now()
            try:
                self.store.save(request_id, updated)
            except Exception:  # noqa: BLE001 - route disclosure must fail closed.
                return False
            self.requests[request_id] = updated
            return True
    def get(self, request_id: str):
        with self._computer_use_admission_lock:
            state = self.requests.get(request_id)
            if state is None:
                return None
            return deepcopy(state)

    def snapshot_requests(
        self,
        *,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return one isolated, lock-consistent snapshot of persisted Request state."""
        if status is not None and status not in self.ALLOWED_TRANSITIONS:
            raise ValueError(f"Unknown request status: {status}")
        with self._computer_use_admission_lock:
            snapshots = []
            for request_id, request in self.requests.items():
                valid_request_key = (
                    type(request_id) is str
                    and request_id.strip()
                    and len(request_id) <= 256
                    and all(ord(character) >= 32 for character in request_id)
                )
                safe_request_id = request_id if valid_request_key else "invalid"
                if not valid_request_key:
                    self._logger.error(
                        "REQUEST_SNAPSHOT_INVALID_KEY request_id=%s",
                        safe_request_id,
                    )
                    continue
                if type(request) is not dict:
                    self._logger.error(
                        "REQUEST_SNAPSHOT_INVALID_STATE request_id=%s state_type=%s",
                        safe_request_id,
                        type(request).__name__,
                    )
                    continue
                try:
                    embedded_request_id = request.get("request_id")
                except Exception as exc:  # noqa: BLE001 - isolate unreadable identity fields.
                    self._logger.error(
                        "REQUEST_SNAPSHOT_IDENTITY_READ_FAILED request_id=%s error_type=%s",
                        safe_request_id,
                        type(exc).__name__,
                    )
                    continue
                # Type-check before equality so arbitrary objects and str
                # subclasses cannot execute custom comparison behavior here.
                if type(embedded_request_id) is not str or embedded_request_id != request_id:
                    self._logger.error(
                        "REQUEST_SNAPSHOT_IDENTITY_MISMATCH request_id=%s",
                        safe_request_id,
                    )
                    continue
                if status is not None:
                    try:
                        candidate_status = request.get("status")
                    except Exception as exc:  # noqa: BLE001 - isolate unreadable filter fields.
                        self._logger.error(
                            "REQUEST_SNAPSHOT_FILTER_FAILED request_id=%s error_type=%s",
                            safe_request_id,
                            type(exc).__name__,
                        )
                        continue
                    if type(candidate_status) is not str:
                        self._logger.error(
                            "REQUEST_SNAPSHOT_FILTER_INVALID request_id=%s status_type=%s",
                            safe_request_id,
                            type(candidate_status).__name__,
                        )
                        continue
                    if candidate_status != status:
                        continue
                try:
                    snapshots.append(deepcopy(request))
                except Exception as exc:  # noqa: BLE001 - isolate corrupt snapshots during startup recovery.
                    # A terminal Computer Use Request omitted from the snapshot
                    # still needs the in-process terminal cleanup retry path.
                    candidate_status = request.get("status")
                    if (
                        request.get("computer_use_enabled") is True
                        and type(candidate_status) is str
                        and candidate_status in self.TERMINAL_STATUSES
                    ):
                        self._terminal_cleanup_pending.add(request_id)
                    # One malformed in-memory Request must not prevent independent
                    # durable feedback Requests from being enumerated at startup.
                    self._logger.error(
                        "REQUEST_SNAPSHOT_COPY_FAILED request_id=%s error_type=%s",
                        safe_request_id,
                        type(exc).__name__,
                    )
            return snapshots

    def list_requests(
        self,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        if limit < 1:
            raise ValueError("limit must be at least 1")
        if offset < 0:
            raise ValueError("offset must be non-negative")
        if status is not None and status not in self.ALLOWED_TRANSITIONS:
            raise ValueError(f"Unknown request status: {status}")

        with self._computer_use_admission_lock:
            requests = [
                request
                for request in self.requests.values()
                if status is None or request.get("status") == status
            ]
            requests.sort(
                key=lambda request: request.get("created_at", ""),
                reverse=True,
            )
            return deepcopy(requests[offset : offset + limit])

    def retry_terminal_cleanup(self) -> int:
        """Retry terminal cleanup callbacks that failed earlier in this process."""
        with self._computer_use_admission_lock:
            pending = tuple(self._terminal_cleanup_pending)
        retried = 0
        for request_id in pending:
            valid_request_id = (
                type(request_id) is str
                and request_id.strip()
                and len(request_id) <= 256
                and all(ord(character) >= 32 for character in request_id)
            )
            safe_request_id = request_id if valid_request_id else "invalid"
            if not valid_request_id:
                self._logger.error(
                    "REQUEST_TERMINAL_CLEANUP_INVALID_KEY request_id=%s",
                    safe_request_id,
                )
                continue
            with self._computer_use_admission_lock:
                try:
                    state = self.requests.get(request_id)
                    if state is None:
                        self._terminal_cleanup_pending.discard(request_id)
                        continue
                    if type(state) is not dict:
                        self._logger.error(
                            "REQUEST_TERMINAL_CLEANUP_STATE_INVALID request_id=%s state_type=%s",
                            safe_request_id,
                            type(state).__name__,
                        )
                        continue
                    embedded_request_id = state.get("request_id")
                    computer_use_enabled = state.get("computer_use_enabled")
                    terminal_status = state.get("status")
                    # Match the startup snapshot identity fence: never invoke
                    # custom equality on an arbitrary object or str subclass.
                    if (
                        type(embedded_request_id) is not str
                        or embedded_request_id != request_id
                    ):
                        self._logger.error(
                            "REQUEST_TERMINAL_CLEANUP_IDENTITY_MISMATCH request_id=%s",
                            safe_request_id,
                        )
                        continue
                    if type(terminal_status) is not str:
                        self._logger.error(
                            "REQUEST_TERMINAL_CLEANUP_STATUS_INVALID request_id=%s status_type=%s",
                            safe_request_id,
                            type(terminal_status).__name__,
                        )
                        continue
                    if (
                        computer_use_enabled is not True
                        or terminal_status not in self.TERMINAL_STATUSES
                    ):
                        self._terminal_cleanup_pending.discard(request_id)
                        continue
                except Exception as exc:  # noqa: BLE001 - isolate unreadable cleanup candidates.
                    # A malformed mapping must remain pending and must not prevent
                    # independent terminal Requests from being retried.
                    self._logger.error(
                        "REQUEST_TERMINAL_CLEANUP_CANDIDATE_READ_FAILED request_id=%s error_type=%s",
                        safe_request_id,
                        type(exc).__name__,
                    )
                    continue
                try:
                    terminal_state = deepcopy(state)
                except Exception as exc:  # noqa: BLE001 - isolate terminal cleanup snapshots.
                    self._logger.error(
                        "REQUEST_TERMINAL_CLEANUP_SNAPSHOT_FAILED request_id=%s error_type=%s",
                        safe_request_id,
                        type(exc).__name__,
                    )
                    continue
            # Cleanup may access the Session store and must not run under the
            # Request admission lock. A failed snapshot remains pending for a
            # later retry; independent terminal Requests continue in this pass.
            self._notify_terminal(request_id, terminal_state)
            retried += 1
        return retried

    def reconcile_terminal_requests(self) -> int:
        """Re-run terminal callbacks for durable Computer Use Requests at startup."""
        reconciled = 0
        for snapshot in self.snapshot_requests():
            request_id = "unavailable"
            try:
                candidate_request_id = snapshot.get("request_id")
                if (
                    not isinstance(candidate_request_id, str)
                    or not candidate_request_id.strip()
                    or len(candidate_request_id) > 256
                    or any(ord(character) < 32 for character in candidate_request_id)
                ):
                    continue
                request_id = candidate_request_id
                snapshot_status = snapshot.get("status")
            except Exception as exc:  # noqa: BLE001 - isolate unreadable startup candidates.
                if request_id != "unavailable":
                    with self._computer_use_admission_lock:
                        self._terminal_cleanup_pending.add(request_id)
                self._logger.error(
                    "REQUEST_TERMINAL_RECONCILIATION_CANDIDATE_READ_FAILED request_id=%s error_type=%s",
                    request_id,
                    type(exc).__name__,
                )
                continue

            with self._computer_use_admission_lock:
                try:
                    state = self.requests.get(request_id)
                    if type(state) is not dict:
                        identity_or_state_mismatch = True
                    else:
                        live_request_id = state.get("request_id")
                        live_status = state.get("status")
                        computer_use_enabled = state.get("computer_use_enabled")
                        if (
                            type(live_request_id) is str
                            and live_request_id == request_id
                            and computer_use_enabled is not True
                        ):
                            # Ordinary Requests do not participate in Computer Use
                            # terminal Session reconciliation.
                            continue
                        if (
                            type(live_request_id) is str
                            and live_request_id == request_id
                            and type(live_status) is str
                            and live_status not in self.TERMINAL_STATUSES
                        ):
                            # A Request that is no longer terminal is not a cleanup
                            # candidate; this can also be a normal concurrent transition.
                            continue
                        identity_or_state_mismatch = (
                            type(live_request_id) is not str
                            or live_request_id != request_id
                            or type(snapshot_status) is not str
                            or type(live_status) is not str
                            or live_status != snapshot_status
                            or computer_use_enabled is not True
                            or live_status not in self.TERMINAL_STATUSES
                        )
                except Exception as exc:  # noqa: BLE001 - isolate unreadable live candidates.
                    self._terminal_cleanup_pending.add(request_id)
                    self._logger.error(
                        "REQUEST_TERMINAL_RECONCILIATION_CANDIDATE_READ_FAILED request_id=%s error_type=%s",
                        request_id,
                        type(exc).__name__,
                    )
                    continue
                if identity_or_state_mismatch:
                    self._logger.error(
                        "REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH request_id=%s",
                        request_id,
                    )
                    continue
                try:
                    terminal_state = deepcopy(state)
                except Exception as exc:  # noqa: BLE001 - isolate startup reconciliation candidates.
                    # Keep unreadable terminal Requests eligible for the bounded
                    # in-process cleanup retry sweep; never block independent ones.
                    self._terminal_cleanup_pending.add(request_id)
                    self._logger.error(
                        "REQUEST_TERMINAL_RECONCILIATION_SNAPSHOT_FAILED request_id=%s error_type=%s",
                        request_id,
                        type(exc).__name__,
                    )
                    continue
            # Reconcile the Request/Session pair only from a fresh terminal
            # state, with cross-store I/O outside the Request lock.
            self._notify_terminal(request_id, terminal_state)
            reconciled += 1
        return reconciled

    def _notify_terminal(self, request_id: str, state: dict[str, Any]) -> None:
        if (
            self._on_terminal is None
            or state.get("computer_use_enabled") is not True
            or state.get("status") not in self.TERMINAL_STATUSES
        ):
            return
        try:
            self._on_terminal(request_id)
        except Exception as exc:  # noqa: BLE001 - durable terminal state must survive best-effort cleanup callback failure.
            # The terminal state is already durable. Cleanup failure must not
            # roll back or mask that lifecycle result; the bounded expiry sweep retries.
            # Cleanup exceptions can expose storage paths or payload metadata, so
            # diagnostics intentionally contain only stable lifecycle identifiers.
            with self._computer_use_admission_lock:
                self._terminal_cleanup_pending.add(request_id)
            self._logger.error(
                "REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED request_id=%s status=%s error_type=%s",
                request_id,
                state.get("status"),
                type(exc).__name__,
            )
        else:
            with self._computer_use_admission_lock:
                self._terminal_cleanup_pending.discard(request_id)

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()  # noqa: UP017 - preserve Python 3.10 support
