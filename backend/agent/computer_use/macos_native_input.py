"""Constrained Swift/Quartz native input boundary for ADR-076 Batch 4.

TYPE_TEXT is reachable only through the admitted durable Operation Action path.
The default Action catalogue remains disabled until all Batch 7 security and
macOS/TCC acceptance gates are satisfied.
"""
from __future__ import annotations

import json
import platform
import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from types import MappingProxyType
from typing import Any

from agent.actions.models import ActionExecutionOutcomeUnknown
from agent.computer_use.observation_snapshot_registry import ObservationTargetBinding
from agent.computer_use.operation_action_context import OperationActionTrustedContext
from agent.computer_use.operation_target_resolution import (
    OperationTargetResolver,
    SemanticOperationTarget,
    VisualOperationTarget,
)
from agent.process_manager import ProcessManager


class NativeInputError(RuntimeError):
    """A bounded native-input request was rejected or could not be dispatched."""


class NativeInputDispatchUnknown(NativeInputError, ActionExecutionOutcomeUnknown):
    """The helper may have posted an event but could not confirm its receipt."""


@dataclass(frozen=True, slots=True)
class NativeInputDispatchReceipt:
    status: str
    process_id: int
    event_count: int
    verification: str = "dispatch_unverified"
    verification_target: Mapping[str, Any] | None = None
    native_target: Mapping[str, Any] | None = None


class MacOSNativeInputAdapter:
    """Fixed-purpose native input adapter; no arbitrary events or text injection."""

    ALLOWED_KEYS = frozenset({"tab"})
    MAX_PAYLOAD_BYTES = 16_384
    MAX_TEXT_CHARACTERS = 20
    MAX_TEXT_BYTES = 40
    _SENSITIVE_MARKER = re.compile(r"password|passcode|passwd|pin|otp|verification code|api key|access token|secret|credential|recovery|private key|credit card|cvv|cvc|iban|bank account|رمز عبور|گذرواژه|رمز یکبار مصرف|کد تایید|کد تأیید|توکن|کلید خصوصی|اطلاعات بانکی|شماره کارت", re.IGNORECASE)
    MAX_OUTPUT_BYTES = 4_096
    MIN_TIMEOUT_SECONDS = 1
    MAX_TIMEOUT_SECONDS = 15

    def __init__(
        self,
        *,
        target_resolver: OperationTargetResolver,
        process_manager: ProcessManager,
        approved_text_resolver: Callable[..., str | None] | None = None,
    ) -> None:
        if not isinstance(target_resolver, OperationTargetResolver):
            raise TypeError("target_resolver must be the trusted OperationTargetResolver")
        if not isinstance(process_manager, ProcessManager):
            raise TypeError("process_manager must be the trusted ProcessManager")
        self._resolver = target_resolver
        self._process_manager = process_manager
        if approved_text_resolver is not None and not callable(approved_text_resolver):
            raise TypeError("approved_text_resolver must be a trusted callable")
        self._approved_text_resolver = approved_text_resolver

    @property
    def adapter_id(self) -> str:
        """Identity of the trusted native-input dispatch implementation."""
        return "macos.native-input"

    @property
    def operation_capabilities(self) -> tuple[str, ...]:
        """Capabilities this adapter can dispatch; policy admission remains separate."""
        return ("ui.native.input",)

    @property
    def operation_risk_classes(self) -> tuple[str, ...]:
        """Native UI input is always classified as medium risk."""
        return ("medium",)

    def click_semantic(
        self,
        target: SemanticOperationTarget,
        *,
        operation_record: Mapping[str, Any],
        request_state: Mapping[str, Any],
        conversation_id: str,
        timeout_seconds: int = 10,
    ) -> NativeInputDispatchReceipt:
        receipt: NativeInputDispatchReceipt | None = None
        dispatch_error: NativeInputError | None = None

        def dispatch(binding: ObservationTargetBinding) -> bool:
            nonlocal receipt, dispatch_error
            if (
                not isinstance(binding, ObservationTargetBinding)
                or binding.role != "AXCheckBox"
                or binding.enabled is not True
                or binding.value not in {"true", "false"}
            ):
                return False
            payload = self._semantic_payload("semantic_click", binding)
            deadline_epoch = self._operation_deadline_epoch(operation_record)
            payload["operation_deadline_epoch"] = deadline_epoch
            try:
                receipt = self._invoke(
                    target.request_id, payload, timeout_seconds,
                    deadline_epoch=deadline_epoch,
                    expected_code="mouse_click_posted",
                )
            except NativeInputError as exc:
                dispatch_error = exc
                return False
            if receipt.process_id != binding.process_id:
                dispatch_error = NativeInputDispatchUnknown("native_input_dispatch_identity_unconfirmed")
                return False
            return receipt.status == "dispatched_unverified" and receipt.event_count == 2

        valid = self._resolver.revalidate_semantic_target(
            target,
            operation_record=operation_record,
            request_state=request_state,
            conversation_id=conversation_id,
            live_revalidator=dispatch,
        )
        if not valid or receipt is None:
            if dispatch_error is not None:
                raise dispatch_error
            raise NativeInputError("semantic_target_revalidation_failed")
        return replace(
            receipt,
            verification_target=self._semantic_verification_target(target),
        )

    def press_key_semantic(
        self,
        target: SemanticOperationTarget,
        key: str,
        *,
        operation_record: Mapping[str, Any],
        request_state: Mapping[str, Any],
        conversation_id: str,
        timeout_seconds: int = 10,
    ) -> NativeInputDispatchReceipt:
        if not isinstance(key, str) or key != key.lower() or key not in self.ALLOWED_KEYS:
            raise NativeInputError("key_not_allowed")
        receipt: NativeInputDispatchReceipt | None = None
        dispatch_error: NativeInputError | None = None

        def dispatch(binding: ObservationTargetBinding) -> bool:
            nonlocal receipt, dispatch_error
            if (
                not isinstance(binding, ObservationTargetBinding)
                or binding.focused is not True
            ):
                return False
            payload = self._semantic_payload("semantic_key", binding)
            payload["key"] = key
            deadline_epoch = self._operation_deadline_epoch(operation_record)
            payload["operation_deadline_epoch"] = deadline_epoch
            try:
                receipt = self._invoke(
                    target.request_id, payload, timeout_seconds,
                    deadline_epoch=deadline_epoch,
                    expected_code="key_pair_posted",
                )
            except NativeInputError as exc:
                dispatch_error = exc
                return False
            if receipt.process_id != binding.process_id:
                dispatch_error = NativeInputDispatchUnknown("native_input_dispatch_identity_unconfirmed")
                return False
            return receipt.status == "dispatched_unverified" and receipt.event_count == 2

        valid = self._resolver.revalidate_semantic_target(
            target,
            operation_record=operation_record,
            request_state=request_state,
            conversation_id=conversation_id,
            live_revalidator=dispatch,
        )
        if not valid or receipt is None:
            if dispatch_error is not None:
                raise dispatch_error
            raise NativeInputError("semantic_target_revalidation_failed")
        return replace(
            receipt,
            verification_target=self._semantic_verification_target(target),
        )

    @staticmethod
    def _semantic_verification_target(target: SemanticOperationTarget) -> Mapping[str, Any]:
        """Expose only the exact request-owned AX identity needed by independent verification."""
        if not isinstance(target, SemanticOperationTarget):
            raise NativeInputError("semantic_verification_target_invalid")
        return MappingProxyType({
            "observation_ref": target.source_observation_ref,
            "application_id": target.application_id,
            "window_id": target.window_id,
            "element_id": target.element_id,
            "process_id": target.process_id,
            "process_instance_id": target.process_instance_id,
            "role": target.role,
            "label": target.label,
            "ax_identifier": target.ax_identifier,
        })

    def _resolve_admitted_semantic_target(
        self,
        target_locator: Mapping[str, Any],
        *,
        trusted_context: OperationActionTrustedContext,
        action_type: str,
        action_parameters: Mapping[str, Any],
    ) -> SemanticOperationTarget:
        """Resolve only the exact target in this admitted Operation ledger entry."""
        if not isinstance(trusted_context, OperationActionTrustedContext):
            raise NativeInputError("trusted_operation_context_missing")
        if trusted_context.approved_text is not None:
            raise NativeInputError("unexpected_approved_text_for_semantic_input")
        if not isinstance(target_locator, Mapping) or set(target_locator) != {
            "observation_ref", "application_id", "window_id", "element_id"
        }:
            raise NativeInputError("semantic_target_locator_invalid")
        locator = dict(target_locator)
        if any(
            not isinstance(locator.get(key), str)
            or not locator[key]
            or locator[key] != locator[key].strip()
            or len(locator[key]) > 256
            for key in ("observation_ref", "application_id", "window_id", "element_id")
        ):
            raise NativeInputError("semantic_target_locator_invalid")

        operation = trusted_context.operation_record
        state = trusted_context.request_state
        if (
            not isinstance(operation, Mapping)
            or not isinstance(state, Mapping)
            or operation.get("status") != "executing"
            or operation.get("operation_id") != trusted_context.operation_id
            or operation.get("request_id") != trusted_context.request_id
            or operation.get("conversation_id") != trusted_context.conversation_id
            or state.get("request_id") != trusted_context.request_id
            or state.get("status") != "awaiting_computer_use"
            or state.get("computer_use_enabled") is not True
            or state.get("computer_use_operation_id") != trusted_context.operation_id
            or state.get("computer_use_operation_action_id") != trusted_context.action_id
            or state.get("computer_use_execution_admitted") is not True
        ):
            raise NativeInputError("trusted_operation_context_invalid")
        ledger = operation.get("action_ledger")
        entry = next(
            (
                item for item in ledger
                if isinstance(item, Mapping)
                and item.get("action_id") == trusted_context.action_id
            ),
            None,
        ) if isinstance(ledger, list) else None
        if (
            entry is None
            or entry.get("action_type") != action_type
            or entry.get("status") != "admitted"
            or entry.get("parameters") != dict(action_parameters)
        ):
            raise NativeInputError("trusted_operation_action_not_admitted")
        envelope = operation.get("envelope")
        scope = envelope.get("scope") if isinstance(envelope, Mapping) else None
        allowed_apps = scope.get("application_targets") if isinstance(scope, Mapping) else None
        if not isinstance(allowed_apps, list) or locator["application_id"] not in allowed_apps:
            raise NativeInputError("semantic_target_outside_operation_scope")
        try:
            target = self._resolver.resolve_semantic_target(
                operation_record=operation,
                request_state=state,
                conversation_id=trusted_context.conversation_id,
                observation_ref=locator["observation_ref"],
                application_id=locator["application_id"],
                window_id=locator["window_id"],
                element_id=locator["element_id"],
            )
        except Exception as exc:
            raise NativeInputError("semantic_operation_target_resolution_failed") from exc
        if (
            not isinstance(target, SemanticOperationTarget)
            or target.operation_id != trusted_context.operation_id
            or target.request_id != trusted_context.request_id
            or target.conversation_id != trusted_context.conversation_id
            or target.application_id != locator["application_id"]
        ):
            raise NativeInputError("semantic_operation_target_identity_mismatch")
        if not self._resolver.matches_approved_semantic_selector(
            operation,
            sequence=entry.get("sequence"),
            action_type=action_type,
            target=target,
        ):
            raise NativeInputError("semantic_target_does_not_match_approved_selector")
        return target

    def click_for_operation(
        self,
        target_locator: Mapping[str, Any],
        *,
        trusted_context: OperationActionTrustedContext,
        timeout_seconds: int = 10,
    ) -> NativeInputDispatchReceipt:
        locator = dict(target_locator) if isinstance(target_locator, Mapping) else target_locator
        target = self._resolve_admitted_semantic_target(
            locator, trusted_context=trusted_context,
            action_type="CLICK", action_parameters={"target": locator},
        )
        return self.click_semantic(
            target, operation_record=trusted_context.operation_record,
            request_state=trusted_context.request_state,
            conversation_id=trusted_context.conversation_id,
            timeout_seconds=timeout_seconds,
        )

    def click_visual_for_operation(
        self,
        target_locator: Mapping[str, Any],
        *,
        trusted_context: OperationActionTrustedContext,
        timeout_seconds: int = 10,
    ) -> NativeInputDispatchReceipt:
        locator = dict(target_locator) if isinstance(target_locator, Mapping) else target_locator
        required = {
            "evidence_ref", "observation_ref", "application_id", "window_id",
            "ax_window_id", "image_width", "image_height", "window_frame",
            "x_pixel", "y_pixel",
        }
        if not isinstance(locator, dict) or set(locator) != required:
            raise NativeInputError("visual_action_target_locator_invalid")
        operation = getattr(trusted_context, "operation_record", None)
        state = getattr(trusted_context, "request_state", None)
        if (
            not isinstance(trusted_context, OperationActionTrustedContext)
            or not isinstance(operation, Mapping) or not isinstance(state, Mapping)
            or operation.get("status") != "executing"
            or operation.get("operation_id") != trusted_context.operation_id
            or operation.get("request_id") != trusted_context.request_id
            or operation.get("conversation_id") != trusted_context.conversation_id
            or state.get("request_id") != trusted_context.request_id
            or state.get("status") != "awaiting_computer_use"
            or state.get("computer_use_enabled") is not True
            or state.get("computer_use_operation_id") != trusted_context.operation_id
            or state.get("computer_use_operation_action_id") != trusted_context.action_id
            or state.get("computer_use_execution_admitted") is not True
        ):
            raise NativeInputError("trusted_operation_context_invalid")
        ledger = operation.get("action_ledger")
        entry = next((item for item in ledger if isinstance(item, Mapping)
                      and item.get("action_id") == trusted_context.action_id), None) if isinstance(ledger, list) else None
        if (
            entry is None or entry.get("action_type") != "CLICK"
            or entry.get("status") != "admitted"
            or entry.get("parameters") != {"target": locator}
        ):
            raise NativeInputError("trusted_operation_action_not_admitted")
        envelope = operation.get("envelope")
        plan = envelope.get("action_plan") if isinstance(envelope, Mapping) else None
        sequence = entry.get("sequence")
        planned_entry = (
            plan[sequence - 1]
            if isinstance(plan, list) and type(sequence) is int
            and 1 <= sequence <= len(plan) else None
        )
        approved_target = (
            planned_entry.get("target") if isinstance(planned_entry, Mapping) else None
        )
        if (
            not isinstance(planned_entry, Mapping)
            or planned_entry.get("action_type") != "CLICK"
            or not isinstance(approved_target, Mapping)
            or approved_target.get("kind") != "visual_point"
            or any(
                locator.get(key) != approved_target.get(key)
                for key in (
                    "application_id", "window_id", "ax_window_id",
                    "image_width", "image_height", "window_frame",
                    "x_pixel", "y_pixel",
                )
            )
        ):
            raise NativeInputError("visual_target_does_not_match_approved_action_plan")
        scope = envelope.get("scope") if isinstance(envelope, Mapping) else None
        allowed = scope.get("application_targets") if isinstance(scope, Mapping) else None
        if not isinstance(allowed, list) or locator["application_id"] not in allowed:
            raise NativeInputError("visual_target_outside_operation_scope")
        try:
            target = self._resolver.resolve_visual_target(
                operation_record=operation, request_state=state,
                conversation_id=trusted_context.conversation_id,
                evidence_ref=locator["evidence_ref"],
                application_id=locator["application_id"], window_id=locator["window_id"],
                x_pixel=locator["x_pixel"], y_pixel=locator["y_pixel"],
                observation_ref=locator["observation_ref"], ax_window_id=locator["ax_window_id"],
            )
        except Exception as exc:
            raise NativeInputError("visual_operation_target_resolution_failed") from exc
        if (
            target.operation_id != trusted_context.operation_id
            or target.request_id != trusted_context.request_id
            or target.conversation_id != trusted_context.conversation_id
            or target.observation_ref != locator["observation_ref"]
            or target.image_width != locator["image_width"]
            or target.image_height != locator["image_height"]
            or dict(target.window_frame) != locator["window_frame"]
        ):
            raise NativeInputError("visual_operation_target_identity_mismatch")
        return self.click_visual(
            target, operation_record=operation, request_state=state,
            conversation_id=trusted_context.conversation_id,
            timeout_seconds=timeout_seconds,
            expected_ax_target=approved_target,
        )

    def press_key_for_operation(
        self,
        target_locator: Mapping[str, Any],
        key: str,
        *,
        trusted_context: OperationActionTrustedContext,
        timeout_seconds: int = 10,
    ) -> NativeInputDispatchReceipt:
        if not isinstance(key, str) or key != "tab":
            raise NativeInputError("key_not_allowed")
        locator = dict(target_locator) if isinstance(target_locator, Mapping) else target_locator
        target = self._resolve_admitted_semantic_target(
            locator, trusted_context=trusted_context,
            action_type="PRESS_KEY", action_parameters={"target": locator, "key": key},
        )
        return self.press_key_semantic(
            target, key, operation_record=trusted_context.operation_record,
            request_state=trusted_context.request_state,
            conversation_id=trusted_context.conversation_id,
            timeout_seconds=timeout_seconds,
        )

    def type_text_for_operation(
        self,
        target_locator: Mapping[str, Any],
        *,
        trusted_context: OperationActionTrustedContext,
        timeout_seconds: int = 10,
    ) -> NativeInputDispatchReceipt:
        """Resolve an Operation-owned AX target and type only its approved payload.

        The locator contains identity references only; it has no text field.
        Plaintext comes exclusively from the Backend-created trusted context,
        then the payload resolver re-reads and verifies the approved bytes.
        """
        if not isinstance(trusted_context, OperationActionTrustedContext):
            raise NativeInputError("trusted_operation_context_missing")
        if not isinstance(target_locator, Mapping) or set(target_locator) != {
            "observation_ref", "application_id", "window_id", "element_id"
        }:
            raise NativeInputError("semantic_target_locator_invalid")
        if any(
            not isinstance(target_locator.get(key), str)
            or not target_locator[key]
            or target_locator[key] != target_locator[key].strip()
            or len(target_locator[key]) > 256
            for key in ("observation_ref", "application_id", "window_id", "element_id")
        ):
            raise NativeInputError("semantic_target_locator_invalid")

        operation = trusted_context.operation_record
        state = trusted_context.request_state
        if (
            not isinstance(operation, Mapping)
            or not isinstance(state, Mapping)
            or operation.get("status") != "executing"
            or operation.get("operation_id") != trusted_context.operation_id
            or operation.get("request_id") != trusted_context.request_id
            or operation.get("conversation_id") != trusted_context.conversation_id
            or state.get("request_id") != trusted_context.request_id
            or state.get("status") != "awaiting_computer_use"
            or state.get("computer_use_enabled") is not True
            or state.get("computer_use_operation_id") != trusted_context.operation_id
            or state.get("computer_use_operation_action_id") != trusted_context.action_id
            or state.get("computer_use_execution_admitted") is not True
            or not isinstance(trusted_context.approved_text, str)
            or not trusted_context.approved_text
        ):
            raise NativeInputError("trusted_operation_context_invalid")

        ledger = operation.get("action_ledger")
        entry = next(
            (
                item for item in ledger
                if isinstance(item, Mapping)
                and item.get("action_id") == trusted_context.action_id
            ),
            None,
        ) if isinstance(ledger, list) else None
        if (
            entry is None
            or entry.get("action_type") != "TYPE_TEXT"
            or entry.get("status") != "admitted"
        ):
            raise NativeInputError("trusted_operation_action_not_admitted")

        envelope = operation.get("envelope")
        scope = envelope.get("scope") if isinstance(envelope, Mapping) else None
        allowed_apps = scope.get("application_targets") if isinstance(scope, Mapping) else None
        application_id = target_locator["application_id"]
        if not isinstance(allowed_apps, list) or application_id not in allowed_apps:
            raise NativeInputError("semantic_target_outside_operation_scope")

        try:
            target = self._resolver.resolve_semantic_target(
                operation_record=operation,
                request_state=state,
                conversation_id=trusted_context.conversation_id,
                observation_ref=target_locator["observation_ref"],
                application_id=application_id,
                window_id=target_locator["window_id"],
                element_id=target_locator["element_id"],
            )
        except Exception as exc:
            raise NativeInputError("semantic_operation_target_resolution_failed") from exc
        if (
            not isinstance(target, SemanticOperationTarget)
            or target.operation_id != trusted_context.operation_id
            or target.request_id != trusted_context.request_id
            or target.conversation_id != trusted_context.conversation_id
            or target.application_id != application_id
        ):
            raise NativeInputError("semantic_operation_target_identity_mismatch")

        receipt = self.type_text_semantic(
            target,
            trusted_context.approved_text,
            operation_record=operation,
            request_state=state,
            conversation_id=trusted_context.conversation_id,
            timeout_seconds=timeout_seconds,
        )
        verification_target = MappingProxyType({
            "observation_ref": target.source_observation_ref,
            "application_id": target.application_id,
            "window_id": target.window_id,
            "element_id": target.element_id,
            "process_id": target.process_id,
            "process_instance_id": target.process_instance_id,
            "role": target.role,
            "label": target.label,
            "ax_identifier": target.ax_identifier,
        })
        return replace(receipt, verification_target=verification_target)

    def type_text_semantic(self, target, text, *, operation_record, request_state, conversation_id, timeout_seconds=10):
        # Reject unsafe or malformed text before consulting any approved-content
        # resolver. This keeps the local safety boundary deterministic even when
        # the Operation binding is absent or unavailable.
        if (not isinstance(text, str) or not text or len(text) > self.MAX_TEXT_CHARACTERS
                or self._SENSITIVE_MARKER.search(text) is not None
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in text)):
            raise NativeInputError("text_input_rejected_by_safety_policy")
        try:
            encoded = text.encode("utf-8", errors="strict")
            units = len(text.encode("utf-16-le", errors="strict")) // 2
        except UnicodeEncodeError as exc:
            raise NativeInputError("text_input_encoding_invalid") from exc
        if len(encoded) > self.MAX_TEXT_BYTES or not 1 <= units <= self.MAX_TEXT_CHARACTERS:
            raise NativeInputError("text_input_out_of_bounds")

        if not callable(self._approved_text_resolver):
            approved_resolver_error = NativeInputError("approved_operation_text_binding_missing")
        else:
            approved_resolver_error = None

        receipt = None
        dispatch_error = approved_resolver_error

        def dispatch(binding):
            nonlocal receipt, dispatch_error
            if not isinstance(binding, ObservationTargetBinding):
                return False
            # Validate the fresh AX target before attempting to resolve approved
            # plaintext, and always before creating or dispatching native input.
            if (binding.role not in {"AXTextField", "AXTextArea"} or binding.focused is not True
                    or binding.editable is not True or not binding.label
                    or self._SENSITIVE_MARKER.search(binding.label) is not None
                    or self._SENSITIVE_MARKER.search(binding.ax_identifier or "") is not None):
                dispatch_error = NativeInputError("text_target_is_sensitive_or_ambiguous")
                return False
            if approved_resolver_error is not None:
                return False
            try:
                approved_text = self._approved_text_resolver(
                    operation_record=operation_record,
                    request_state=request_state,
                    conversation_id=conversation_id,
                    request_id=target.request_id,
                )
            except Exception as exc:  # noqa: BLE001 — resolver failures must fail closed before dispatch.
                dispatch_error = NativeInputError("approved_operation_text_binding_unavailable")
                dispatch_error.__cause__ = exc
                return False
            if not isinstance(approved_text, str) or approved_text != text:
                dispatch_error = NativeInputError("text_does_not_match_approved_operation_binding")
                return False

            payload = self._semantic_payload("semantic_type_text", binding)
            payload["text"] = text
            deadline_epoch = self._operation_deadline_epoch(operation_record)
            payload["operation_deadline_epoch"] = deadline_epoch
            try:
                receipt = self._invoke(
                    target.request_id, payload, timeout_seconds,
                    deadline_epoch=deadline_epoch,
                    expected_code="unicode_text_posted",
                )
            except NativeInputError as exc:
                dispatch_error = exc
                return False
            if receipt.process_id != binding.process_id:
                dispatch_error = NativeInputDispatchUnknown("native_input_dispatch_identity_unconfirmed")
                return False
            return receipt.status == "dispatched_unverified" and receipt.event_count == 2

        valid = self._resolver.revalidate_semantic_target(
            target, operation_record=operation_record, request_state=request_state,
            conversation_id=conversation_id, live_revalidator=dispatch,
        )
        if not valid or receipt is None:
            if dispatch_error is not None:
                raise dispatch_error
            raise NativeInputError("semantic_target_revalidation_failed")
        return receipt

    def click_visual(
        self,
        target: VisualOperationTarget,
        *,
        operation_record: Mapping[str, Any],
        request_state: Mapping[str, Any],
        conversation_id: str,
        timeout_seconds: int = 10,
        expected_ax_target: Mapping[str, Any] | None = None,
    ) -> NativeInputDispatchReceipt:
        expected_keys = {
            "kind", "application_id", "window_id", "ax_window_id",
            "image_width", "image_height", "window_frame", "x_pixel",
            "y_pixel", "role", "label", "identifier",
        }
        if (
            not isinstance(target, VisualOperationTarget)
            or
            not isinstance(expected_ax_target, Mapping)
            or set(expected_ax_target) != expected_keys
            or expected_ax_target.get("kind") != "visual_point"
            or expected_ax_target.get("role") != "AXCheckBox"
            or not isinstance(expected_ax_target.get("label"), str)
            or not expected_ax_target["label"]
            or not isinstance(expected_ax_target.get("identifier"), str)
            or not expected_ax_target["identifier"]
        ):
            raise NativeInputError("visual_click_approved_target_missing")
        if any(
            expected_ax_target.get(key) != getattr(target, attr)
            for key, attr in (
                ("application_id", "application_id"),
                ("window_id", "window_id"),
                ("ax_window_id", "ax_window_id"),
                ("image_width", "image_width"),
                ("image_height", "image_height"),
                ("window_frame", "window_frame"),
                ("x_pixel", "x_pixel"),
                ("y_pixel", "y_pixel"),
            )
        ):
            raise NativeInputError("visual_click_approved_target_mismatch")
        if dict(expected_ax_target["window_frame"]) != dict(target.window_frame):
            raise NativeInputError("visual_click_approved_target_mismatch")
        if (
            target.observation_ref is None or target.ax_window_id is None
            or type(target.process_id) is not int
            or not isinstance(target.process_instance_id, str)
        ):
            raise NativeInputError("visual_click_requires_unique_ax_mapping")
        receipt: NativeInputDispatchReceipt | None = None
        dispatch_error: NativeInputError | None = None

        def dispatch(application_id: str, window_id: int) -> bool:
            nonlocal receipt, dispatch_error
            if application_id != target.application_id or window_id != target.window_id:
                return False
            payload = {
                "mode": "visual_click",
                "application_id": target.application_id,
                "window_id": target.window_id,
                "image_width": target.image_width,
                "image_height": target.image_height,
                "window_frame": dict(target.window_frame),
                "coordinate_space_version": target.coordinate_space_version,
                "display_origin": dict(target.display_origin or {}),
                "backing_scale_x": target.backing_scale_x,
                "backing_scale_y": target.backing_scale_y,
                "normalized_x": target.normalized_x,
                "normalized_y": target.normalized_y,
                "x_pixel": target.x_pixel,
                "y_pixel": target.y_pixel,
                "ax_window_id": target.ax_window_id,
                "process_id": target.process_id,
                "process_instance_id": target.process_instance_id,
            }
            payload["expected_ax_identifier"] = expected_ax_target["identifier"]
            payload["expected_ax_label"] = expected_ax_target["label"]
            payload["expected_ax_role"] = expected_ax_target["role"]
            deadline_epoch = self._operation_deadline_epoch(operation_record)
            payload["operation_deadline_epoch"] = deadline_epoch
            try:
                receipt = self._invoke(
                    target.request_id, payload, timeout_seconds,
                    deadline_epoch=deadline_epoch,
                    expected_code="mouse_click_posted",
                    require_ax_target=True,
                )
            except NativeInputError as exc:
                dispatch_error = exc
                return False
            return receipt.status == "dispatched_unverified" and receipt.event_count == 2

        valid = self._resolver.revalidate_visual_target(
            target,
            operation_record=operation_record,
            request_state=request_state,
            conversation_id=conversation_id,
            live_window_revalidator=dispatch,
        )
        if not valid or receipt is None:
            if dispatch_error is not None:
                raise dispatch_error
            raise NativeInputError("visual_target_revalidation_failed")
        if not isinstance(receipt.native_target, Mapping):
            raise NativeInputDispatchUnknown("visual_click_ax_target_receipt_missing")
        try:
            verification_target = self._resolver.bind_visual_click_target(
                target, process_id=receipt.process_id,
                native_ax_target=receipt.native_target,
                approved_selector=expected_ax_target,
            )
        except Exception as exc:
            raise NativeInputDispatchUnknown("visual_click_ax_target_binding_unknown") from exc
        return replace(receipt, verification_target=verification_target)

    @staticmethod
    def _semantic_payload(mode: str, binding: ObservationTargetBinding) -> dict[str, Any]:
        bounds = binding.bounds
        if (
            not isinstance(bounds, Mapping)
            or not binding.ax_identifier
            or type(binding.process_id) is not int
            or binding.process_id <= 0
        ):
            raise NativeInputError("semantic_target_is_not_natively_addressable")
        payload = {
            "mode": mode,
            "application_id": binding.application_id,
            "process_id": binding.process_id,
            "process_instance_id": binding.process_instance_id,
            "window_id": binding.window_id,
            "element_id": binding.element_id,
            "role": binding.role,
            "label": binding.label,
            "ax_identifier": binding.ax_identifier,
            "bounds": {
                "x": bounds["x"],
                "y": bounds["y"],
                "width": bounds["width"],
                "height": bounds["height"],
            },
        }
        if mode == "semantic_click":
            if binding.value not in {"true", "false"}:
                raise NativeInputError("checkbox_baseline_state_unavailable")
            payload["expected_value"] = binding.value
        return payload

    @staticmethod
    def _operation_deadline_epoch(operation_record: Mapping[str, Any]) -> float:
        if not isinstance(operation_record, Mapping):
            raise NativeInputError("operation_deadline_metadata_invalid")
        envelope = operation_record.get("envelope")
        scope = envelope.get("scope") if isinstance(envelope, Mapping) else None
        try:
            created_at = datetime.fromisoformat(operation_record["created_at"])
            deadline_seconds = scope.get("deadline_seconds") if isinstance(scope, Mapping) else None
        except (KeyError, TypeError, ValueError) as exc:
            raise NativeInputError("operation_deadline_metadata_invalid") from exc
        if (
            created_at.tzinfo is None or created_at.utcoffset() is None
            or type(deadline_seconds) is not int or not 1 <= deadline_seconds <= 900
        ):
            raise NativeInputError("operation_deadline_metadata_invalid")
        return (created_at + timedelta(seconds=deadline_seconds)).timestamp()

    def _invoke(
        self,
        request_id: str,
        payload: dict[str, Any],
        timeout_seconds: int,
        *,
        deadline_epoch: float,
        expected_code: str,
        require_ax_target: bool = False,
    ) -> NativeInputDispatchReceipt:
        if platform.system() != "Darwin":
            raise NativeInputError("native_input_requires_macos")
        if (
            not isinstance(request_id, str)
            or not request_id
            or request_id != request_id.strip()
            or len(request_id) > 256
        ):
            raise NativeInputError("request_identity_invalid")
        if (
            type(timeout_seconds) is not int
            or not self.MIN_TIMEOUT_SECONDS <= timeout_seconds <= self.MAX_TIMEOUT_SECONDS
        ):
            raise NativeInputError("native_input_timeout_invalid")
        if (
            isinstance(deadline_epoch, bool)
            or not isinstance(deadline_epoch, (int, float))
            or not time.time() < float(deadline_epoch)
        ):
            raise NativeInputError("operation_deadline_expired_before_dispatch")
        try:
            encoded = json.dumps(
                payload,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8", errors="strict")
        except (TypeError, ValueError, UnicodeEncodeError) as exc:
            raise NativeInputError("native_input_payload_invalid") from exc
        if not encoded or len(encoded) > self.MAX_PAYLOAD_BYTES:
            raise NativeInputError("native_input_payload_out_of_bounds")

        helper = Path(__file__).resolve().with_name("macos_native_input.swift")
        if helper.is_symlink() or not helper.is_file():
            raise NativeInputError("native_input_helper_unavailable")

        token = ProcessManager.set_request_id(request_id)
        try:
            result = self._process_manager.run_with_deadline(
                "/usr/bin/swift",
                [str(helper)],
                Path(__file__).resolve().parent,
                timeout_seconds,
                input_data=encoded,
                deadline_epoch=float(deadline_epoch),
            )
        except (OSError, TypeError, ValueError) as exc:
            raise NativeInputError("native_input_helper_failed") from exc
        finally:
            ProcessManager.reset_request_id(token)

        if getattr(result, "deadline_expired", False):
            raise NativeInputError("operation_deadline_expired_before_dispatch")
        if getattr(result, "cancelled", False):
            if getattr(result, "process_started", False) is True:
                raise NativeInputDispatchUnknown("native_input_cancelled_dispatch_unknown")
            raise NativeInputError("native_input_cancelled_before_dispatch")
        if getattr(result, "timed_out", False):
            raise NativeInputDispatchUnknown("native_input_timed_out_dispatch_unknown")
        if getattr(result, "success", False) is not True:
            raise NativeInputDispatchUnknown("native_input_helper_failed_dispatch_unknown")
        output = getattr(result, "stdout", None)
        if not isinstance(output, str):
            # The helper process completed successfully, so native events may
            # already have been posted. An unusable receipt is an uncertain
            # outcome, never proof that dispatch did not occur.
            raise NativeInputDispatchUnknown(
                "native_input_helper_output_invalid_dispatch_unknown"
            )
        try:
            raw = output.encode("utf-8", errors="strict")
            if not raw or len(raw) > self.MAX_OUTPUT_BYTES:
                raise ValueError("output_size")
            response = json.loads(raw)
        except (UnicodeEncodeError, ValueError, json.JSONDecodeError) as exc:
            raise NativeInputDispatchUnknown("native_input_helper_output_invalid_dispatch_unknown") from exc
        base_response_keys = {"status", "code", "process_id", "event_count"}
        if not isinstance(response, dict):
            raise NativeInputDispatchUnknown("native_input_helper_output_invalid_dispatch_unknown")
        if response.get("status") == "rejected":
            if set(response) != base_response_keys:
                raise NativeInputDispatchUnknown("native_input_helper_output_invalid_dispatch_unknown")
            code = response.get("code")
            if not isinstance(code, str) or re.fullmatch(r"[a-z0-9_]{1,96}", code) is None:
                code = "native_input_rejected"
            raise NativeInputError(code)
        expected_response_keys = base_response_keys | ({"ax_target"} if require_ax_target else set())
        if set(response) != expected_response_keys:
            raise NativeInputDispatchUnknown("native_input_helper_output_invalid_dispatch_unknown")
        if response.get("status") != "dispatched_unverified":
            raise NativeInputDispatchUnknown("native_input_helper_status_unknown")
        if response.get("code") != expected_code:
            raise NativeInputDispatchUnknown("native_input_helper_output_invalid_dispatch_unknown")
        process_id = response.get("process_id")
        event_count = response.get("event_count")
        if (
            type(process_id) is not int or not 1 <= process_id <= 2_147_483_647
            or type(event_count) is not int or event_count != 2
        ):
            raise NativeInputDispatchUnknown("native_input_helper_output_invalid_dispatch_unknown")
        native_target = None
        if require_ax_target:
            candidate = response.get("ax_target")
            if (
                not isinstance(candidate, dict)
                or set(candidate) != {"ax_identifier", "role", "label", "value", "ax_window_id"}
                or not isinstance(candidate.get("ax_identifier"), str)
                or not candidate["ax_identifier"] or len(candidate["ax_identifier"]) > 256
                or candidate.get("role") != "AXCheckBox"
                or not isinstance(candidate.get("label"), str)
                or not candidate["label"] or len(candidate["label"]) > 256
                or candidate.get("value") not in {"true", "false"}
                or not isinstance(candidate.get("ax_window_id"), str)
                or not candidate["ax_window_id"] or len(candidate["ax_window_id"]) > 256
            ):
                raise NativeInputDispatchUnknown("native_input_helper_ax_target_invalid_dispatch_unknown")
            native_target = MappingProxyType(dict(candidate))
        return NativeInputDispatchReceipt(
            status="dispatched_unverified", process_id=process_id,
            event_count=event_count, native_target=native_target,
        )
