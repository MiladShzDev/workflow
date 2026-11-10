"""Trusted, one-approved-proposal/one-Action execution use case."""
from __future__ import annotations

import hashlib
import hmac
import json
import re
from datetime import datetime, timedelta, timezone
from typing import Callable

from agent.actions.models import ActionRequest, ActionResult
from agent.computer_use.approval_store import (
    ApprovalConflict,
    ApprovalNotFound,
    ComputerUseApprovalStore,
)
from agent.computer_use.execution_coordinator import ComputerUseExecutionCoordinator
from agent.computer_use.outcome_verification import (
    ActionOutcomeVerificationRequest,
    ActionOutcomeVerificationService,
    ActionOutcomeVerificationStatus,
    expected_postcondition_for_action,
)
from agent.computer_use.execution_models import (
    ComputerUseExecutionRequest,
    ComputerUseExecutionResult,
    ComputerUseExecutionStatus,
)


class ComputerUseExecutionUseCase:
    """Consumes one approved proposal and dispatches exactly one canonical Action.

    Execution is disabled by default; an explicit local composition opt-in,
    proposal approval, request admission, identity binding, protocol validation
    and outcome handling remain required.
    """

    def __init__(
        self,
        *,
        approval_store: ComputerUseApprovalStore,
        action_executor,
        coordinator: ComputerUseExecutionCoordinator,
        request_state_getter: Callable[[str], dict | None],
        conversation_id_for_request: Callable[[str], str | None],
        request_admission: Callable[[str, Callable[[], object]], tuple[bool, object]],
        request_admission_release: Callable[[str], object] | None = None,
        target_revalidator: Callable[[str, str, dict, int], bool] | None = None,
        outcome_verification_service: ActionOutcomeVerificationService | None = None,
        enabled: bool = False,
    ):
        if not callable(request_state_getter):
            raise TypeError("request_state_getter must be callable")
        if not callable(conversation_id_for_request):
            raise TypeError("conversation_id_for_request must be callable")
        if not callable(request_admission):
            raise TypeError("request_admission must be callable")
        if request_admission_release is not None and not callable(request_admission_release):
            raise TypeError("request_admission_release must be callable")
        if target_revalidator is not None and not callable(target_revalidator):
            raise TypeError("target_revalidator must be callable")
        if outcome_verification_service is not None and not isinstance(
            outcome_verification_service, ActionOutcomeVerificationService
        ):
            raise TypeError("outcome_verification_service must be an ActionOutcomeVerificationService")
        if type(enabled) is not bool:
            raise TypeError("enabled must be a boolean")
        self._approval_store = approval_store
        self._action_executor = action_executor
        self._coordinator = coordinator
        self._request_state_getter = request_state_getter
        self._conversation_id_for_request = conversation_id_for_request
        self._request_admission = request_admission
        self._request_admission_release = request_admission_release
        self._target_revalidator = target_revalidator
        self._outcome_verification_service = outcome_verification_service
        self._enabled = enabled

    @property
    def enabled(self) -> bool:
        """Expose the immutable runtime gate for truthful API capability reporting."""
        return self._enabled

    def execute(self, request: ComputerUseExecutionRequest) -> ComputerUseExecutionResult:
        if not isinstance(request, ComputerUseExecutionRequest):
            raise TypeError("request must be ComputerUseExecutionRequest")
        if not self._enabled:
            return self._result(request, ComputerUseExecutionStatus.DISABLED, "execution_disabled")

        lease = self._coordinator.reserve()
        if lease is None:
            return self._result(request, ComputerUseExecutionStatus.BUSY, "execution_capacity_exhausted")

        with lease:
            try:
                proposal = self._approval_store.get(request.proposal_id)
            except (TypeError, ValueError):
                return self._result(request, ComputerUseExecutionStatus.NOT_FOUND, "proposal_not_found")
            if proposal is None:
                return self._result(request, ComputerUseExecutionStatus.NOT_FOUND, "proposal_not_found")

            identity = {
                "request_id": request.request_id,
                "conversation_id": request.conversation_id,
                "provider_id": request.provider_id,
                "model_id": request.model_id,
            }
            if any(proposal.get(key) != value for key, value in identity.items()):
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "proposal_identity_mismatch")
            if (
                not isinstance(request.expected_digest, str)
                or len(request.expected_digest) != 64
                or any(char not in "0123456789abcdef" for char in request.expected_digest)
                or not hmac.compare_digest(str(proposal.get("digest", "")), request.expected_digest)
            ):
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "proposal_digest_mismatch")

            if (
                not isinstance(proposal.get("action"), str) or not proposal["action"].strip()
                or not isinstance(proposal.get("parameters"), dict)
                or type(proposal.get("timeout_seconds")) is not int
                or not 1 <= proposal["timeout_seconds"] <= 120
                or type(proposal.get("destructive")) is not bool
            ):
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "proposal_record_invalid")
            try:
                recomputed_digest = self._approval_store.digest_payload(
                    request_id=proposal["request_id"],
                    conversation_id=proposal["conversation_id"],
                    provider_id=proposal["provider_id"],
                    model_id=proposal["model_id"],
                    action=proposal["action"],
                    parameters=proposal["parameters"],
                    timeout_seconds=proposal["timeout_seconds"],
                    destructive=proposal["destructive"],
                )
            except (KeyError, TypeError, ValueError):
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "proposal_record_invalid")
            if not hmac.compare_digest(recomputed_digest, request.expected_digest):
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "proposal_record_digest_invalid")

            try:
                owning_conversation_id = self._conversation_id_for_request(request.request_id)
            except Exception:
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "parent_conversation_unavailable")
            if owning_conversation_id != request.conversation_id:
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "parent_conversation_mismatch")
            try:
                request_state = self._request_state_getter(request.request_id)
            except Exception:
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "parent_request_unavailable")
            if request_state is None:
                return self._result(request, ComputerUseExecutionStatus.NOT_FOUND, "parent_request_not_found")
            if not isinstance(request_state, dict):
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "parent_request_state_invalid")
            if request_state.get("status") == "cancelled":
                return self._result(request, ComputerUseExecutionStatus.CANCELLED, "parent_request_cancelled")
            if request_state.get("status") != "awaiting_computer_use":
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "parent_request_not_awaiting_computer_use")
            if request_state.get("computer_use_enabled") is not True:
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "computer_use_not_enabled_for_request")

            # The request manager serializes this durable approval claim with
            # cancel(). It returns admitted=False when cancellation won first.
            try:
                admitted, claim = self._request_admission(
                    request.request_id,
                    lambda: self._approval_store.claim_for_execution(
                        request.proposal_id,
                        expected_digest=request.expected_digest,
                        **identity,
                    ),
                )
            except ApprovalNotFound:
                return self._result(request, ComputerUseExecutionStatus.NOT_FOUND, "proposal_not_found")
            except (ApprovalConflict, TypeError, ValueError):
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "proposal_not_claimable")
            except Exception:
                return self._result(request, ComputerUseExecutionStatus.CONFLICT, "atomic_admission_failed")
            if admitted is not True or not isinstance(claim, dict):
                if isinstance(claim, dict) and claim.get("admission_persistence_failed") is True:
                    claimed = claim.get("claim")
                    if isinstance(claimed, dict) and isinstance(claimed.get("execution_id"), str):
                        try:
                            self._approval_store.finish_execution(
                                request.proposal_id,
                                execution_id=claimed["execution_id"],
                                outcome="unknown",
                                result_code="admission_persistence_failed",
                            )
                        except (ApprovalConflict, ApprovalNotFound, TypeError, ValueError):
                            return self._result(request, ComputerUseExecutionStatus.UNKNOWN, "admission_recovery_required")
                        return self._result(request, ComputerUseExecutionStatus.UNKNOWN, "admission_persistence_failed")
                    return self._result(request, ComputerUseExecutionStatus.UNKNOWN, "admission_recovery_required")
                rejection = (
                    claim.get("admission_rejected")
                    if isinstance(claim, dict)
                    else None
                )
                if rejection == "request_not_found":
                    return self._result(request, ComputerUseExecutionStatus.NOT_FOUND, "parent_request_not_found")
                if rejection == "computer_use_not_enabled":
                    return self._result(request, ComputerUseExecutionStatus.CONFLICT, "computer_use_not_enabled_for_request")
                if rejection == "request_not_awaiting_computer_use":
                    return self._result(request, ComputerUseExecutionStatus.CONFLICT, "parent_request_not_awaiting_computer_use")
                if rejection == "execution_already_admitted":
                    return self._result(request, ComputerUseExecutionStatus.CONFLICT, "request_execution_already_admitted")
                return self._result(request, ComputerUseExecutionStatus.CANCELLED, "parent_request_cancelled")

            try:
                return self._execute_claimed(request, claim, lease)
            finally:
                if self._request_admission_release is not None:
                    try:
                        terminal_record = self._approval_store.get(request.proposal_id)
                        # Never release next-step admission while the durable
                        # proposal claim is still marked executing.
                        safe_terminal = (
                            isinstance(terminal_record, dict)
                            and (
                                terminal_record.get("status") in {"succeeded", "failed"}
                                or (
                                    terminal_record.get("status") == "unknown"
                                    and terminal_record.get("execution_result_code")
                                    == "action_dispatch_succeeded_outcome_unverified"
                                )
                            )
                        )
                        if safe_terminal:
                            self._request_admission_release(request.request_id)
                    except Exception:
                        # Keep the request fenced if terminal state or release
                        # cannot be established durably.
                        pass

    def _execute_claimed(self, request: ComputerUseExecutionRequest, claim: dict, lease):
        # Recheck identity and feature policy after the durable claim.
        # Cancellation is serialized with the claim above; once claimed,
        # later cancellation cannot retroactively revoke an accepted Action.
        try:
            latest_request_state = self._request_state_getter(request.request_id)
        except Exception:
            latest_request_state = None
        if latest_request_state is None or not isinstance(latest_request_state, dict):
            return self._finish_before_dispatch(
                request, claim["execution_id"], ComputerUseExecutionStatus.CONFLICT,
                "parent_request_unavailable_before_dispatch",
            )
        if latest_request_state.get("status") == "cancelled":
            return self._finish_before_dispatch(
                request, claim["execution_id"], ComputerUseExecutionStatus.CANCELLED,
                "parent_request_cancelled_before_dispatch",
            )
        if latest_request_state.get("status") != "awaiting_computer_use":
            return self._finish_before_dispatch(
                request, claim["execution_id"], ComputerUseExecutionStatus.CONFLICT,
                "parent_request_not_awaiting_computer_use_before_dispatch",
            )
        try:
            latest_conversation_id = self._conversation_id_for_request(request.request_id)
        except Exception:
            latest_conversation_id = None
        if latest_conversation_id != request.conversation_id:
            return self._finish_before_dispatch(
                request, claim["execution_id"], ComputerUseExecutionStatus.CONFLICT,
                "parent_conversation_changed_before_dispatch",
            )
        if latest_request_state.get("computer_use_enabled") is not True:
            return self._finish_before_dispatch(
                request, claim["execution_id"], ComputerUseExecutionStatus.CONFLICT,
                "computer_use_disabled_before_dispatch",
            )

        if claim["action"] in {"click", "type_text"}:
            try:
                target_is_fresh = (
                    self._target_revalidator is not None
                    and self._target_revalidator(
                        request.request_id,
                        claim["action"],
                        dict(claim["parameters"]),
                        claim["timeout_seconds"],
                    ) is True
                )
            except Exception:
                target_is_fresh = False
            if not target_is_fresh:
                return self._finish_before_dispatch(
                    request,
                    claim["execution_id"],
                    ComputerUseExecutionStatus.CONFLICT,
                    "ui_target_stale_or_ambiguous_before_dispatch",
                )

        action_request = ActionRequest(
            name="computer_use",
            request_id=request.request_id,
            parameters={
                "action": claim["action"],
                "parameters": dict(claim["parameters"]),
                "timeout_seconds": claim["timeout_seconds"],
                "destructive": claim["destructive"],
                "confirmation_required": claim["destructive"],
            },
        )
        dispatched_at = datetime.now(timezone.utc).isoformat()
        dispatch_status, action_result = lease.dispatch(
            lambda: self._action_executor.execute(action_request),
            timeout_seconds=claim["timeout_seconds"],
        )

        outcome = "unknown"
        result_code = {
            "timed_out": "execution_timeout_outcome_unknown",
            "dispatch_failed": "dispatch_failed_before_worker_start",
            "worker_failed": "worker_exception_outcome_unknown",
            "completed": "action_result_unconfirmed",
        }.get(dispatch_status, "execution_outcome_unknown")
        public_status = ComputerUseExecutionStatus.UNKNOWN
        result_data = None

        # A read-only Accessibility observation is evidence acquisition, not a
        # UI mutation. Return it only with exact request-scope and digest-checked
        # trusted provenance evidence.
        if (
            dispatch_status == "completed"
            and claim["action"] in {"observe_ui_text", "observe_running_applications"}
            and isinstance(action_result, ActionResult)
        ):
            valid_observation = (
                self._is_valid_ui_observation_result(
                    request.request_id, claim["parameters"], action_result.data
                )
                if claim["action"] == "observe_ui_text"
                else self._is_valid_running_application_discovery_result(
                    request.request_id, action_result.data
                )
            )
            if action_result.success is True and valid_observation:
                outcome = "succeeded"
                result_code = (
                    "ui_observation_captured_untrusted"
                    if claim["action"] == "observe_ui_text"
                    else "running_application_inventory_captured_untrusted"
                )
                public_status = ComputerUseExecutionStatus.SUCCEEDED
                result_data = action_result.data
            else:
                # Observation is read-only. If no exact trusted evidence was
                # captured, fail the step and close the session; never forward
                # malformed or unavailable UI content to the model.
                outcome = "failed"
                result_code = (
                    "ui_observation_unavailable_or_invalid"
                    if claim["action"] == "observe_ui_text"
                    else "running_application_inventory_unavailable_or_invalid"
                )
                public_status = ComputerUseExecutionStatus.FAILED
        elif (
            dispatch_status == "completed"
            and claim["action"] == "type_text"
            and isinstance(action_result, ActionResult)
            and action_result.success is False
            and isinstance(action_result.data, dict)
            and isinstance(action_result.data.get("verification"), dict)
            and action_result.data["verification"].get("status") == "dispatch_unverified"
        ):
            result_code = "action_dispatch_succeeded_outcome_unverified"
            public_status = ComputerUseExecutionStatus.UNVERIFIED
        elif dispatch_status == "completed" and isinstance(action_result, ActionResult) and action_result.success is True:
            target_application = claim["parameters"].get("application_id")
            if not isinstance(target_application, str) or not target_application:
                target_application = claim["parameters"].get("target_application")
            postcondition_id = expected_postcondition_for_action(claim["action"])
            if self._has_verified_macos_application_receipt(
                request_id=request.request_id,
                action=claim["action"],
                parameters=claim["parameters"],
                dispatched_at=dispatched_at,
                action_result=action_result,
            ):
                outcome = "succeeded"
                result_code = "action_outcome_verified"
                public_status = ComputerUseExecutionStatus.SUCCEEDED
                result_data = action_result.data
            elif (
                self._outcome_verification_service is None
                or not isinstance(target_application, str)
                or not target_application
                or postcondition_id is None
            ):
                result_code = "action_dispatch_succeeded_outcome_unverified"
                public_status = ComputerUseExecutionStatus.UNVERIFIED
            else:
                try:
                    parameters_sha256 = hashlib.sha256(
                        json.dumps(
                            claim["parameters"], ensure_ascii=False,
                            sort_keys=True, separators=(",", ":"), allow_nan=False,
                        ).encode("utf-8")
                    ).hexdigest()
                    verification_request = ActionOutcomeVerificationRequest(
                        request_id=request.request_id,
                        execution_id=claim["execution_id"],
                        action=claim["action"],
                        target_kind="application",
                        target_id=target_application,
                        postcondition_id=postcondition_id,
                        dispatched_at=dispatched_at,
                        parameters_sha256=parameters_sha256,
                    )
                    verification = self._outcome_verification_service.verify(
                        verification_request
                    )
                except Exception:
                    verification = None

                if verification is None:
                    result_code = "action_outcome_verification_unavailable"
                    public_status = ComputerUseExecutionStatus.UNVERIFIED
                elif verification.status is ActionOutcomeVerificationStatus.VERIFIED:
                    outcome = "succeeded"
                    result_code = verification.result_code
                    public_status = ComputerUseExecutionStatus.SUCCEEDED
                    result_data = action_result.data
                elif verification.status is ActionOutcomeVerificationStatus.FAILED:
                    outcome = "failed"
                    result_code = verification.result_code
                    public_status = ComputerUseExecutionStatus.FAILED
                else:
                    result_code = verification.result_code
                    public_status = ComputerUseExecutionStatus.UNVERIFIED

        try:
            self._approval_store.finish_execution(
                request.proposal_id,
                execution_id=claim["execution_id"],
                outcome=outcome,
                result_code=result_code,
                result_data=result_data,
            )
        except (ApprovalConflict, ApprovalNotFound, TypeError, ValueError):
            return self._result(request, ComputerUseExecutionStatus.UNKNOWN, "terminal_result_persistence_uncertain")

        return self._result(request, public_status, result_code, claim["execution_id"], result_data)


    @staticmethod
    def _is_valid_ui_observation_result(request_id: str, parameters: dict, data) -> bool:
        if not isinstance(data, dict):
            return False
        application_id = parameters.get("application_id")
        evidence = data.get("evidence")
        process_id = data.get("process_id")
        process_instance_id = data.get("process_instance_id")
        status = data.get("status")
        if (
            not isinstance(application_id, str)
            or data.get("schema_version") != 1
            or data.get("application_id") != application_id
            or status not in {"complete", "truncated"}
            or not isinstance(data.get("window_id"), str)
            or not data["window_id"]
            or type(process_id) is not int
            or process_id <= 0
            or not isinstance(process_instance_id, str)
            or not process_instance_id.startswith(f"{process_id}:")
            or not isinstance(data.get("observation_ref"), str)
            or not data["observation_ref"]
            or not isinstance(data.get("text"), str)
            or not isinstance(data.get("elements"), list)
            or not isinstance(evidence, dict)
        ):
            return False
        if (
            set(evidence) != {
                "schema_version", "request_id", "source_adapter_id", "source_kind",
                "target_kind", "target_id", "locator", "observed_at", "content_ref",
                "content_sha256", "content_type", "completeness", "trust_class",
            }
            or evidence.get("schema_version") != 1
            or evidence.get("request_id") != request_id
            or evidence.get("source_adapter_id") != "macos.accessibility"
            or evidence.get("source_kind") != "macos_accessibility"
            or evidence.get("target_kind") != "application"
            or evidence.get("target_id") != application_id
            or evidence.get("content_type") != "application/json"
            or evidence.get("completeness") != status
            or evidence.get("trust_class") != "local_source_untrusted_content"
            or evidence.get("observed_at") != data.get("observed_at")
            or not isinstance(evidence.get("content_ref"), str)
            or not evidence["content_ref"]
            or not isinstance(evidence.get("content_sha256"), str)
            or re.fullmatch(r"[0-9a-f]{64}", evidence["content_sha256"]) is None
        ):
            return False
        try:
            content = {key: value for key, value in data.items() if key != "evidence"}
            encoded = json.dumps(content, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
            digest = hashlib.sha256(encoded).hexdigest()
        except (TypeError, ValueError, UnicodeEncodeError):
            return False
        return hmac.compare_digest(digest, evidence["content_sha256"])

    @staticmethod
    def _is_valid_running_application_discovery_result(request_id: str, data) -> bool:
        if not isinstance(data, dict):
            return False
        evidence = data.get("evidence")
        status = data.get("status")
        applications = data.get("applications")
        if (
            set(data) != {"schema_version", "status", "observed_at", "applications", "evidence"}
            or data.get("schema_version") != 1
            or status not in {"complete", "truncated"}
            or not isinstance(data.get("observed_at"), str)
            or not isinstance(applications, list)
            or len(applications) > 100
            or not isinstance(evidence, dict)
        ):
            return False
        try:
            observed_at = datetime.fromisoformat(data["observed_at"].replace("Z", "+00:00"))
            if observed_at.tzinfo is None or observed_at.utcoffset() is None:
                return False
        except (AttributeError, TypeError, ValueError):
            return False
        total_windows = 0
        for app in applications:
            if (
                not isinstance(app, dict)
                or set(app) != {"application_id", "name", "windows"}
                or not isinstance(app.get("application_id"), str)
                or not app["application_id"]
                or len(app["application_id"]) > 256
                or "/" in app["application_id"] or "\\" in app["application_id"]
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in app["application_id"])
                or not isinstance(app.get("name"), str)
                or not app["name"]
                or len(app["name"]) > 256
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in app["name"])
                or not isinstance(app.get("windows"), list)
            ):
                return False
            total_windows += len(app["windows"])
            if total_windows > 100 or any(
                not isinstance(title, str) or not title or len(title) > 256
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in title)
                for title in app["windows"]
            ):
                return False
        if (
            set(evidence) != {
                "schema_version", "request_id", "source_adapter_id", "source_kind",
                "target_kind", "target_id", "locator", "observed_at", "content_ref",
                "content_sha256", "content_type", "completeness", "trust_class",
            }
            or evidence.get("schema_version") != 1
            or evidence.get("request_id") != request_id
            or evidence.get("source_adapter_id") != "macos.accessibility"
            or evidence.get("source_kind") != "macos_accessibility"
            or evidence.get("target_kind") != "desktop"
            or evidence.get("target_id") != "running-applications:v1"
            or evidence.get("locator") != "running-applications:v1"
            or evidence.get("content_type") != "application/json"
            or evidence.get("completeness") != status
            or evidence.get("trust_class") != "local_source_untrusted_content"
            or evidence.get("observed_at") != data.get("observed_at")
            or not isinstance(evidence.get("content_ref"), str)
            or not evidence["content_ref"]
            or not isinstance(evidence.get("content_sha256"), str)
            or re.fullmatch(r"[0-9a-f]{64}", evidence["content_sha256"]) is None
        ):
            return False
        try:
            content = {key: value for key, value in data.items() if key != "evidence"}
            encoded = json.dumps(content, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
            digest = hashlib.sha256(encoded).hexdigest()
        except (TypeError, ValueError, UnicodeEncodeError):
            return False
        return hmac.compare_digest(digest, evidence["content_sha256"])

    @staticmethod
    def _has_verified_macos_application_receipt(
        *, request_id: str, action: str, parameters: dict,
        dispatched_at: str, action_result: ActionResult,
    ) -> bool:
        """Accept only the macOS adapter's bounded launch/focus postcondition receipt."""
        expected = {
            "launch_application": ("running", "true"),
            "focus_application": ("frontmost", "true"),
        }.get(action)
        if expected is None or not isinstance(action_result.data, dict):
            return False
        verification = action_result.data.get("verification")
        if not isinstance(verification, dict):
            return False
        application = parameters.get("application")
        if not isinstance(application, str) or not application:
            return False
        if (
            verification.get("status") != "verified"
            or verification.get("method") != "system_events_process_state"
            or verification.get("source_adapter_id") != "macos.accessibility"
            or verification.get("action") != action
            or verification.get("application") != application
            or verification.get("request_id") != request_id
            or verification.get("property") != expected[0]
            or verification.get("expected") != expected[1]
            or verification.get("actual") != expected[1]
        ):
            return False
        try:
            observed_at = datetime.fromisoformat(
                verification["observed_at"].replace("Z", "+00:00")
            )
            dispatched = datetime.fromisoformat(dispatched_at.replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            if observed_at.tzinfo is None or dispatched.tzinfo is None:
                return False
            return (
                observed_at > dispatched
                and observed_at <= now + timedelta(seconds=2)
                and now - observed_at <= timedelta(seconds=30)
            )
        except (KeyError, TypeError, ValueError):
            return False

    def _finish_before_dispatch(self, request, execution_id, status, result_code):
        try:
            self._approval_store.finish_execution(
                request.proposal_id, execution_id=execution_id,
                outcome="failed", result_code=result_code,
            )
        except (ApprovalConflict, ApprovalNotFound, TypeError, ValueError):
            return self._result(request, ComputerUseExecutionStatus.UNKNOWN, "pre_dispatch_terminal_persistence_uncertain")
        return self._result(request, status, result_code)

    @staticmethod
    def _result(request, status, result_code, execution_id=None, result_data=None) -> ComputerUseExecutionResult:
        return ComputerUseExecutionResult(
            proposal_id=request.proposal_id,
            status=status,
            result_code=result_code,
            execution_id=execution_id,
            result_data=result_data,
        )
