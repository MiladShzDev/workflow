"""Resolve exact text only from a user-approved, digest-bound Operation payload."""
from __future__ import annotations

import hashlib
import secrets
from typing import Any, Mapping

from agent.computer_use.data_envelope import (
    ComputerUseDataDirection,
    ComputerUseDataEnvelope,
    ComputerUseDataSensitivity,
)
from agent.computer_use.operation_models import ComputerUseOperation
from agent.computer_use.payload_store import ComputerUsePayloadStore


class ApprovedOperationTextError(ValueError):
    """Approved Operation text is missing, stale, or outside its trust boundary."""


class OperationApprovedTextResolver:
    """Resolve one exact UTF-8 text binding from request-owned staged payload bytes.

    The Operation envelope metadata is covered by its approval digest. The
    payload store independently enforces request ownership, expiry and byte
    integrity. Only one small text/plain binding is supported. Text is never
    inferred from Action parameters or Provider output.
    """

    MAX_TEXT_BYTES = 40
    MAX_TEXT_CHARACTERS = 20

    def __init__(self, payload_store: ComputerUsePayloadStore) -> None:
        if not isinstance(payload_store, ComputerUsePayloadStore):
            raise TypeError("payload_store must be the trusted ComputerUsePayloadStore")
        self._payload_store = payload_store

    def __call__(
        self, *, operation_record: Mapping[str, Any], request_state: Mapping[str, Any],
        conversation_id: str, request_id: str,
    ) -> str:
        if not isinstance(operation_record, Mapping) or not isinstance(request_state, Mapping):
            raise ApprovedOperationTextError("approved_operation_context_invalid")
        operation_id = operation_record.get("operation_id")
        digest = operation_record.get("operation_digest")
        policy_version = operation_record.get("policy_version")
        envelope = operation_record.get("envelope")
        if (
            operation_record.get("status") != "executing"
            or not isinstance(operation_id, str)
            or not isinstance(operation_record.get("approval_id"), str)
            or not isinstance(digest, str)
            or not isinstance(policy_version, str)
            or operation_record.get("request_id") != request_id
            or operation_record.get("conversation_id") != conversation_id
            or not isinstance(envelope, Mapping)
            or envelope.get("operation_id") != operation_id
            or envelope.get("request_id") != request_id
            or envelope.get("conversation_id") != conversation_id
            or not ComputerUseOperation.verify_digest(
                envelope, policy_version=policy_version, expected_digest=digest
            )
        ):
            raise ApprovedOperationTextError("approved_operation_identity_or_digest_invalid")
        action_id = request_state.get("computer_use_operation_action_id")
        if (
            request_state.get("request_id") != request_id
            or request_state.get("status") != "awaiting_computer_use"
            or request_state.get("computer_use_enabled") is not True
            or request_state.get("computer_use_operation_id") != operation_id
            or request_state.get("computer_use_execution_admitted") is not True
            or not isinstance(action_id, str)
            or not action_id
        ):
            raise ApprovedOperationTextError("approved_operation_request_fence_missing")

        scope = envelope.get("scope")
        ledger = operation_record.get("action_ledger")
        action_entry = next(
            (
                item for item in ledger
                if isinstance(item, Mapping) and item.get("action_id") == action_id
            ),
            None,
        ) if isinstance(ledger, list) else None
        allowed_types = scope.get("allowed_action_types") if isinstance(scope, Mapping) else None
        allowed_effects = scope.get("allowed_effects") if isinstance(scope, Mapping) else None
        if (
            not isinstance(scope, Mapping)
            or not isinstance(allowed_types, list)
            or "TYPE_TEXT" not in allowed_types
            or not isinstance(allowed_effects, list)
            or "ui.type_text" not in allowed_effects
            or type(scope.get("max_action_count")) is not int
            or scope["max_action_count"] < len(allowed_types)
            or not isinstance(action_entry, Mapping)
            or action_entry.get("action_type") != "TYPE_TEXT"
            or action_entry.get("status") != "admitted"
        ):
            raise ApprovedOperationTextError("approved_text_action_binding_missing")

        bindings = envelope.get("content_bindings")
        if not isinstance(bindings, list) or len(bindings) != 1:
            raise ApprovedOperationTextError("one_exact_text_binding_required")
        binding = bindings[0]
        if not isinstance(binding, Mapping) or set(binding) != {
            "content_id", "media_type", "encoding", "byte_length", "sha256", "binding_mode"
        }:
            raise ApprovedOperationTextError("approved_text_binding_metadata_invalid")
        content_id = binding.get("content_id")
        byte_length = binding.get("byte_length")
        expected_digest = binding.get("sha256")
        if (
            not isinstance(content_id, str) or not content_id or len(content_id) > 128
            or binding.get("media_type") != "text/plain"
            or binding.get("encoding") != "utf-8"
            or binding.get("binding_mode") != "exact"
            or type(byte_length) is not int or not 1 <= byte_length <= self.MAX_TEXT_BYTES
            or not isinstance(expected_digest, str) or len(expected_digest) != 64
        ):
            raise ApprovedOperationTextError("approved_text_binding_not_supported")

        try:
            stored = self._payload_store.describe(content_id, request_id=request_id)
            if (
                not isinstance(stored, ComputerUseDataEnvelope)
                or stored.payload_ref != content_id
                or stored.request_id != request_id
                or stored.direction is not ComputerUseDataDirection.COMPUTER_TO_AGENT
                or stored.sensitivity is ComputerUseDataSensitivity.RESTRICTED
                or stored.media_type != "text/plain"
                or stored.byte_length != byte_length
                or not secrets.compare_digest(stored.sha256, expected_digest)
            ):
                raise ApprovedOperationTextError("approved_text_payload_metadata_mismatch")
            content = self._payload_store.read(content_id, request_id=request_id)
        except ApprovedOperationTextError:
            raise
        except Exception as exc:
            raise ApprovedOperationTextError("approved_text_payload_unavailable") from exc

        if len(content) != byte_length or not secrets.compare_digest(
            hashlib.sha256(content).hexdigest(), expected_digest
        ):
            raise ApprovedOperationTextError("approved_text_payload_integrity_mismatch")
        try:
            text = content.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise ApprovedOperationTextError("approved_text_payload_encoding_invalid") from exc
        if (
            not text or len(text) > self.MAX_TEXT_CHARACTERS or len(content) > self.MAX_TEXT_BYTES
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in text)
        ):
            raise ApprovedOperationTextError("approved_text_payload_out_of_bounds")
        return text
