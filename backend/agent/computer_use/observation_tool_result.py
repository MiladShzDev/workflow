"""ADR-080 CU-C: compose independent AX and visual evidence into one Tool Result.

This is a result-projection boundary only. It never captures media, performs
inference/disclosure, dispatches a Tool, creates an Operation, or authorizes an
Action. Visual bytes remain in VisualEvidenceStore and are never serialized.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Mapping

from agent.computer_use.provider_tool_contract import (
    MAX_TOOL_RESULT_BYTES,
    PROVIDER_TOOL_SCHEMA_VERSION,
    ProviderToolCall,
    ProviderToolResult,
)
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry
from agent.computer_use.visual_evidence_store import VisualEvidenceStore
from agent.core.request_state import RequestStateManager


_HEX_32 = re.compile(r"^[0-9a-f]{32}$")
_HEX_64 = re.compile(r"^[0-9a-f]{64}$")
_SENSITIVE_LABEL = re.compile(
    r"(?:password|passcode|one[- ]?time|otp|verification|recovery|security|"
    r"secret|token|api[ _-]?key|access[ _-]?key|credential|"
    r"رمز|گذرواژه|کد\s*تایید|کد\s*یکبار\s*مصرف|بازیابی)",
    re.IGNORECASE,
)
_SENSITIVE_VALUE = re.compile(
    r"^(?:\d{6,8}|(?:sk|ghp|github_pat|xox[baprs])-[-A-Za-z0-9_]{12,})$",
    re.IGNORECASE,
)
_MAX_PUBLIC_ELEMENTS = 32
_MAX_LABEL_CHARS = 256
_MAX_VALUE_CHARS = 512


class ObservationToolResultError(ValueError):
    """A CU-C observation cannot be safely projected into a Provider Tool Result."""


def _parse_utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ObservationToolResultError(f"{field}_invalid")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ObservationToolResultError(f"{field}_invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ObservationToolResultError(f"{field}_invalid")
    return parsed.astimezone(timezone.utc)


def _bounded_text(value: Any, maximum: int) -> str:
    if not isinstance(value, str):
        return ""
    return "".join(
        char for char in value[:maximum]
        if ord(char) >= 32 and not 127 <= ord(char) <= 159
    )


def _evidence_alias(
    modality: str,
    source_reference: str,
    *,
    session_id: str,
    iteration_id: str,
    interaction_id: str,
    tool_call_id: str,
) -> str:
    material = "\0".join((
        "adr080-observation-evidence-v1",
        modality,
        session_id,
        iteration_id,
        interaction_id,
        tool_call_id,
        source_reference,
    )).encode("utf-8")
    return hashlib.sha256(material).hexdigest()[:32]


class ObservationToolResultAssembler:
    """Build one correlated result from separately authorized observation modes."""

    def __init__(
        self,
        *,
        request_state_manager: RequestStateManager,
        session_store: ComputerUseSessionStore,
        observation_registry: ObservationSnapshotRegistry,
        visual_evidence_store: VisualEvidenceStore,
    ) -> None:
        dependencies = (
            request_state_manager,
            session_store,
            observation_registry,
            visual_evidence_store,
        )
        if not all(dependencies):
            raise TypeError("CU-C trusted dependencies are required")
        if not callable(getattr(request_state_manager, "run_computer_use_session_transition", None)):
            raise TypeError("request_state_manager does not expose the Request fence")
        if not callable(getattr(session_store, "get", None)):
            raise TypeError("session_store does not expose get")
        if not callable(getattr(observation_registry, "get", None)):
            raise TypeError("observation_registry does not expose get")
        if not callable(getattr(visual_evidence_store, "get_metadata", None)):
            raise TypeError("visual_evidence_store does not expose get_metadata")
        self._requests = request_state_manager
        self._sessions = session_store
        self._observations = observation_registry
        self._visual = visual_evidence_store

    @staticmethod
    def _validate_session(session: Mapping[str, Any], call: ProviderToolCall) -> dict[str, str]:
        if (
            session.get("session_id") != call.session_id
            or session.get("status") in {
                "completed", "cancelled", "failed", "rejected", "expired"
            }
            or session.get("cancellation_state") != "not_cancelled"
            or session.get("active_iteration_id") != call.iteration_id
            or session.get("active_provider_interaction_id") != call.provider_interaction_id
            or session.get("active_tool_call_id") != call.tool_call_id
        ):
            raise ObservationToolResultError("tool_call_session_binding_invalid")

        binding = {
            "request_id": session.get("request_id"),
            "conversation_id": session.get("conversation_id"),
            "provider_id": session.get("provider_id"),
            "model_id": session.get("model_id"),
            "provider_fingerprint": session.get("provider_fingerprint"),
        }
        if any(not isinstance(value, str) or not value.strip() for value in binding.values()):
            raise ObservationToolResultError("session_identity_invalid")
        return {key: value for key, value in binding.items()}

    @staticmethod
    def _validate_operation(
        operation: Mapping[str, Any],
        *,
        session: Mapping[str, Any],
        application_id: str,
    ) -> tuple[str, str, Mapping[str, Any], Mapping[str, Any]]:
        operation_id = operation.get("operation_id")
        digest = operation.get("operation_digest")
        approval_id = operation.get("approval_id")
        envelope = operation.get("envelope")
        if (
            not isinstance(operation_id, str) or not _HEX_32.fullmatch(operation_id)
            or not isinstance(digest, str) or not _HEX_64.fullmatch(digest)
            or not isinstance(approval_id, str) or not _HEX_32.fullmatch(approval_id)
            or operation.get("status") not in {"approved", "executing"}
            or operation.get("request_id") != session.get("request_id")
            or operation.get("conversation_id") != session.get("conversation_id")
            or operation.get("provider_id") != session.get("provider_id")
            or operation.get("model_id") != session.get("model_id")
            or session.get("active_operation_id") != operation_id
            or not isinstance(envelope, Mapping)
        ):
            raise ObservationToolResultError("operation_identity_or_state_mismatch")
        scope = envelope.get("scope")
        targets = scope.get("application_targets") if isinstance(scope, Mapping) else None
        if (
            not isinstance(targets, list)
            or len(targets) != 1
            or targets[0] != application_id
        ):
            raise ObservationToolResultError("observation_target_outside_operation_scope")
        return operation_id, approval_id, envelope, scope

    @staticmethod
    def _capture_consent(
        visual: Mapping[str, Any],
        *,
        operation_id: str,
        approval_id: str,
        request_id: str,
        conversation_id: str,
        application_id: str,
        operation: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        consent = visual.get("desktop_consent")
        if (
            visual.get("local_capture_allowed") is not True
            or visual.get("remote_provider_disclosure_allowed") is not False
            or not isinstance(consent, Mapping)
            or consent.get("granted") is not True
            or consent.get("source") != "authenticated_desktop_decision"
            or consent.get("operation_id") != operation_id
            or consent.get("request_id") != request_id
            or consent.get("conversation_id") != conversation_id
            or consent.get("approved_proposal_digest") != operation.get("decision_request_digest")
            or consent.get("target_application_id") != application_id
            or consent.get("target_scope") != "unique_visible_application_window"
            or consent.get("capture_mode") != "one_shot"
            or consent.get("max_frames") != 1
            or type(consent.get("retention_seconds")) is not int
            or not 1 <= consent["retention_seconds"] <= 30
            or operation.get("approval_id") != approval_id
        ):
            raise ObservationToolResultError("visual_capture_consent_missing_or_changed")
        return consent

    @staticmethod
    def _processing_consent(
        visual: Mapping[str, Any],
        *,
        operation_id: str,
        request_id: str,
        conversation_id: str,
        operation: Mapping[str, Any],
    ) -> dict[str, str]:
        local = visual.get("local_model_consent")
        api = visual.get("api_model_consent")
        local_granted = isinstance(local, Mapping) and local.get("granted") is True
        api_granted = isinstance(api, Mapping) and api.get("granted") is True
        if local_granted and api_granted:
            raise ObservationToolResultError("visual_processing_fanout_forbidden")
        expected = {
            "source": "authenticated_desktop_decision",
            "operation_id": operation_id,
            "request_id": request_id,
            "conversation_id": conversation_id,
            "approved_proposal_digest": operation.get("decision_request_digest"),
            "provider_id": operation.get("provider_id"),
            "model_id": operation.get("model_id"),
        }
        if local_granted:
            if (
                any(local.get(key) != value for key, value in expected.items())
                or local.get("destination") != "original_local_model"
            ):
                raise ObservationToolResultError("local_vision_consent_mismatch")
            return {"status": "consented_not_dispatched", "destination": "original_local_model"}
        if api_granted:
            if (
                any(api.get(key) != value for key, value in expected.items())
                or api.get("destination") != "exact_api_provider_model"
                or not isinstance(api.get("destination_sha256"), str)
                or not _HEX_64.fullmatch(api["destination_sha256"])
            ):
                raise ObservationToolResultError("api_vision_consent_mismatch")
            return {"status": "consented_not_dispatched", "destination": "exact_api_provider_model"}
        return {"status": "not_consented", "destination": "none"}

    @staticmethod
    def _project_accessibility(snapshot: Any) -> dict[str, Any]:
        elements: list[dict[str, Any]] = []
        truncated = getattr(snapshot, "status", None) != "complete"
        source_elements = tuple(getattr(snapshot, "elements", ()))
        if len(source_elements) > _MAX_PUBLIC_ELEMENTS:
            truncated = True
        for element in source_elements[:_MAX_PUBLIC_ELEMENTS]:
            role = _bounded_text(getattr(element, "role", ""), 128)
            label = _bounded_text(getattr(element, "label", ""), _MAX_LABEL_CHARS)
            raw_value = _bounded_text(getattr(element, "value", ""), _MAX_VALUE_CHARS)
            editable = getattr(element, "editable", None) is True
            sensitive = (
                role == "AXSecureTextField"
                or _SENSITIVE_LABEL.search(label) is not None
                or _SENSITIVE_VALUE.fullmatch(raw_value.strip()) is not None
            )
            value = "" if editable or sensitive else raw_value
            bounds = getattr(element, "bounds", None)
            if isinstance(bounds, Mapping):
                normalized_bounds = {
                    key: float(bounds[key])
                    for key in ("x", "y", "width", "height")
                    if key in bounds
                    and type(bounds[key]) in {int, float}
                    and abs(float(bounds[key])) <= 100_000
                }
                bounds = normalized_bounds if set(normalized_bounds) == {
                    "x", "y", "width", "height"
                } else None
            else:
                bounds = None
            elements.append({
                "element_id": _bounded_text(getattr(element, "element_id", ""), 256),
                "role": role or "unknown",
                "label": label,
                "value": value,
                "value_redacted": bool(editable or sensitive),
                "enabled": getattr(element, "enabled", None),
                "focused": getattr(element, "focused", None),
                "editable": getattr(element, "editable", None),
                "ax_identifier": _bounded_text(getattr(element, "ax_identifier", ""), 256) or None,
                "bounds": bounds,
            })
        return {
            "status": "partial" if truncated else "complete",
            "observation_ref": snapshot.observation_ref,
            "application_id": snapshot.application_id,
            "window_id": snapshot.window_id,
            "observed_at": snapshot.observed_at,
            "elements": elements,
        }

    def assemble(
        self,
        call: ProviderToolCall,
        *,
        application_id: str,
        authorized_application_ids: Iterable[str],
        observation_ref: str | None = None,
        visual_evidence_ref: str | None = None,
        operation_record: Mapping[str, Any] | None = None,
    ) -> ProviderToolResult:
        """Project one admitted observe_application call into a bounded Tool Result.

        authorized_application_ids must come from trusted Backend intent/policy
        evaluation, never directly from Provider arguments.
        """
        if not isinstance(call, ProviderToolCall):
            raise TypeError("call must be a validated ProviderToolCall")
        if call.tool_name != "observe_application":
            raise ObservationToolResultError("unsupported_observation_tool")
        arguments = call.to_dict()["arguments"]
        if set(arguments) != {"application_id"} or arguments.get("application_id") != application_id:
            raise ObservationToolResultError("observation_arguments_mismatch")
        allowed_targets = set(authorized_application_ids)
        if (
            not isinstance(application_id, str)
            or not application_id.strip()
            or application_id != application_id.strip()
            or len(application_id) > 256
            or application_id not in allowed_targets
        ):
            raise ObservationToolResultError("observation_target_not_authorized")
        if observation_ref is None and visual_evidence_ref is None:
            raise ObservationToolResultError("observation_evidence_missing")

        session = self._sessions.get(call.session_id)
        if not isinstance(session, dict):
            raise ObservationToolResultError("session_not_found")
        binding = self._validate_session(session, call)
        request_id = binding["request_id"]
        conversation_id = binding["conversation_id"]
        session_deadline = _parse_utc(session.get("deadline_at"), "session_deadline")
        if datetime.now(timezone.utc) >= session_deadline:
            raise ObservationToolResultError("deadline_expired")

        accessibility: dict[str, Any] = {"status": "not_requested", "elements": []}
        evidence_refs: list[str] = []
        if observation_ref is not None:
            snapshot = self._observations.get(
                observation_ref,
                request_id=request_id,
                application_id=application_id,
            )
            if snapshot is None:
                raise ObservationToolResultError("ax_observation_missing_stale_or_unowned")
            accessibility = self._project_accessibility(snapshot)
            evidence_refs.append(_evidence_alias(
                "accessibility", observation_ref,
                session_id=call.session_id,
                iteration_id=call.iteration_id,
                interaction_id=call.provider_interaction_id,
                tool_call_id=call.tool_call_id,
            ))

        visual_result: dict[str, Any] = {"status": "not_requested"}
        processing_consent: dict[str, str] = {"status": "not_consented", "destination": "none"}
        operation_id: str | None = None
        if visual_evidence_ref is not None:
            if not isinstance(operation_record, Mapping):
                raise ObservationToolResultError("visual_capture_requires_approved_operation")
            operation_id, approval_id, envelope, scope = self._validate_operation(
                operation_record, session=session, application_id=application_id,
            )
            operation_deadline = _parse_utc(operation_record.get("created_at"), "operation_created_at")
            deadline_seconds = scope.get("deadline_seconds")
            if type(deadline_seconds) is not int or not 1 <= deadline_seconds <= 900:
                raise ObservationToolResultError("operation_deadline_invalid")
            operation_deadline += timedelta(seconds=deadline_seconds)
            if datetime.now(timezone.utc) >= min(operation_deadline, session_deadline):
                raise ObservationToolResultError("deadline_expired")
            visual = envelope.get("visual_observation")
            if not isinstance(visual, Mapping):
                raise ObservationToolResultError("visual_observation_contract_invalid")
            self._capture_consent(
                visual,
                operation_id=operation_id,
                approval_id=approval_id,
                request_id=request_id,
                conversation_id=conversation_id,
                application_id=application_id,
                operation=operation_record,
            )
            processing_consent = self._processing_consent(
                visual,
                operation_id=operation_id,
                request_id=request_id,
                conversation_id=conversation_id,
                operation=operation_record,
            )
            metadata = self._visual.get_metadata(
                visual_evidence_ref,
                operation_id=operation_id,
                approval_id=approval_id,
                request_id=request_id,
                conversation_id=conversation_id,
                operation_digest=operation_record.get("operation_digest"),
            )
            if metadata is None or metadata.get("application_id") != application_id:
                raise ObservationToolResultError("visual_evidence_missing_stale_or_unowned")
            expiry = _parse_utc(metadata.get("expires_at"), "visual_evidence_expiry")
            if datetime.now(timezone.utc) >= min(expiry, operation_deadline, session_deadline):
                raise ObservationToolResultError("visual_evidence_expired")
            visual_result = {
                "status": "complete",
                "evidence_ref": visual_evidence_ref,
                "sha256": metadata["sha256"],
                "observed_at": metadata["observed_at"],
                "expires_at": metadata["expires_at"],
                "application_id": metadata["application_id"],
                "window_id": metadata["window_id"],
                "width": metadata["width"],
                "height": metadata["height"],
            }
            evidence_refs.append(_evidence_alias(
                "visual", visual_evidence_ref,
                session_id=call.session_id,
                iteration_id=call.iteration_id,
                interaction_id=call.provider_interaction_id,
                tool_call_id=call.tool_call_id,
            ))
        elif isinstance(operation_record, Mapping):
            operation_id, _, envelope, _ = self._validate_operation(
                operation_record, session=session, application_id=application_id,
            )
            visual = envelope.get("visual_observation")
            if isinstance(visual, Mapping):
                processing_consent = self._processing_consent(
                    visual,
                    operation_id=operation_id,
                    request_id=request_id,
                    conversation_id=conversation_id,
                    operation=operation_record,
                )
                consent = visual.get("desktop_consent")
                if (
                    isinstance(consent, Mapping)
                    and consent.get("granted") is True
                ) or processing_consent["status"] == "consented_not_dispatched":
                    self._capture_consent(
                        visual,
                        operation_id=operation_id,
                        approval_id=operation_record.get("approval_id"),
                        request_id=request_id,
                        conversation_id=conversation_id,
                        application_id=application_id,
                        operation=operation_record,
                    )
                    visual_result = {"status": "consented_not_captured"}
        elif operation_record is not None:
            raise ObservationToolResultError("operation_record_invalid")

        result_payload = {
            "accessibility": accessibility,
            "visual_capture": visual_result,
            "image_processing_consent": processing_consent,
            "content_trust": "untrusted_observation",
            "media_bytes_included": False,
        }
        encoded_result = json.dumps(
            result_payload, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
        if len(encoded_result) > MAX_TOOL_RESULT_BYTES:
            raise ObservationToolResultError("observation_result_exceeds_contract_limit")

        def finish(request_state: dict[str, Any]) -> ProviderToolResult:
            current = self._sessions.get(call.session_id)
            if (
                not isinstance(current, dict)
                or current.get("revision") != session.get("revision")
                or current.get("active_iteration_id") != call.iteration_id
                or current.get("active_provider_interaction_id") != call.provider_interaction_id
                or current.get("active_tool_call_id") != call.tool_call_id
                or current.get("cancellation_state") != "not_cancelled"
            ):
                raise ObservationToolResultError("session_changed_during_observation")
            if (
                request_state.get("request_id") != request_id
                or request_state.get("computer_use_enabled") is not True
                or request_state.get("computer_use_provider_id") != binding["provider_id"]
                or request_state.get("computer_use_model_id") != binding["model_id"]
                or request_state.get("computer_use_provider_fingerprint") != binding["provider_fingerprint"]
                or request_state.get("status") not in {"running", "awaiting_computer_use"}
                or (
                    operation_id is not None
                    and request_state.get("computer_use_operation_id") != operation_id
                )
            ):
                raise ObservationToolResultError("request_changed_during_observation")
            result_status = (
                "succeeded"
                if accessibility.get("status") in {"complete", "partial"}
                or visual_result.get("status") == "complete"
                else "failed"
            )
            payload = {
                "schema_version": PROVIDER_TOOL_SCHEMA_VERSION,
                "session_id": call.session_id,
                "iteration_id": call.iteration_id,
                "provider_interaction_id": call.provider_interaction_id,
                "tool_call_id": call.tool_call_id,
                "status": result_status,
                "result": result_payload,
                "evidence_refs": evidence_refs,
                "operation_id": operation_id,
                "retryable": False,
                "requires_reconciliation": False,
            }
            result = ProviderToolResult.from_untrusted(payload)
            result.assert_correlates_with(call)
            return result

        try:
            return self._requests.run_computer_use_session_transition(
                request_id,
                session_binding=binding,
                transition=finish,
            )
        except ObservationToolResultError:
            raise
        except (RuntimeError, ValueError, OSError, TypeError) as exc:
            raise ObservationToolResultError("observation_request_fence_rejected") from exc
