"""Exact local preview of a text binding before Operation approval.

The preview is intentionally available only while an Operation awaits user
approval. It reads one request-owned payload and returns the exact UTF-8 text;
it never changes the durable Operation or approval state.
"""
from __future__ import annotations

import hashlib
import re
import secrets
from dataclasses import dataclass
from typing import Any, Mapping

from agent.computer_use.data_envelope import (
    ComputerUseDataDirection,
    ComputerUseDataEnvelope,
    ComputerUseDataSensitivity,
)
from agent.computer_use.operation_models import ComputerUseOperation
from agent.computer_use.payload_store import ComputerUsePayloadStore


class OperationContentPreviewError(ValueError):
    """A text binding cannot be safely disclosed for local approval review."""


@dataclass(frozen=True, slots=True)
class OperationContentPreview:
    operation_id: str
    operation_digest: str
    content_id: str
    sha256: str
    byte_length: int
    text: str


class OperationContentPreviewResolver:
    """Resolve only the exact, bounded text attached to a pending Operation."""

    MAX_TEXT_BYTES = 40
    MAX_TEXT_CHARACTERS = 20
    _SHA256 = re.compile(r"^[0-9a-f]{64}$")

    def __init__(self, payload_store: ComputerUsePayloadStore) -> None:
        if not isinstance(payload_store, ComputerUsePayloadStore):
            raise TypeError("payload_store must be the trusted ComputerUsePayloadStore")
        self._payload_store = payload_store

    def resolve(
        self,
        *,
        operation_record: Mapping[str, Any],
        request_state: Mapping[str, Any],
        conversation_id: str,
    ) -> OperationContentPreview:
        if not isinstance(operation_record, Mapping) or not isinstance(request_state, Mapping):
            raise OperationContentPreviewError("operation_content_preview_context_invalid")
        operation_id = operation_record.get("operation_id")
        operation_digest = operation_record.get("operation_digest")
        request_id = operation_record.get("request_id")
        policy_version = operation_record.get("policy_version")
        envelope = operation_record.get("envelope")
        if (
            operation_record.get("status") != "awaiting_user_approval"
            or not isinstance(operation_id, str) or not operation_id
            or not isinstance(operation_digest, str) or not self._SHA256.fullmatch(operation_digest)
            or not isinstance(request_id, str) or not request_id
            or not isinstance(policy_version, str) or not policy_version
            or operation_record.get("conversation_id") != conversation_id
            or not isinstance(envelope, Mapping)
            or envelope.get("operation_id") != operation_id
            or envelope.get("request_id") != request_id
            or envelope.get("conversation_id") != conversation_id
            or not ComputerUseOperation.verify_digest(
                envelope, policy_version=policy_version, expected_digest=operation_digest
            )
        ):
            raise OperationContentPreviewError("operation_content_preview_identity_invalid")
        if (
            request_state.get("request_id") != request_id
            or request_state.get("status") != "awaiting_computer_use"
            or request_state.get("computer_use_enabled") is not True
            or request_state.get("computer_use_operation_id") != operation_id
        ):
            raise OperationContentPreviewError("operation_content_preview_request_not_active")

        scope = envelope.get("scope")
        bindings = envelope.get("content_bindings")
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
            or not isinstance(bindings, list)
            or len(bindings) != 1
        ):
            raise OperationContentPreviewError("operation_content_preview_scope_unsupported")
        binding = bindings[0]
        if not isinstance(binding, Mapping) or set(binding) != {
            "content_id", "media_type", "encoding", "byte_length", "sha256", "binding_mode"
        }:
            raise OperationContentPreviewError("operation_content_preview_binding_invalid")
        content_id = binding.get("content_id")
        byte_length = binding.get("byte_length")
        expected_sha256 = binding.get("sha256")
        if (
            not isinstance(content_id, str) or not content_id or len(content_id) > 128
            or binding.get("media_type") != "text/plain"
            or binding.get("encoding") != "utf-8"
            or binding.get("binding_mode") != "exact"
            or type(byte_length) is not int or not 1 <= byte_length <= self.MAX_TEXT_BYTES
            or not isinstance(expected_sha256, str) or not self._SHA256.fullmatch(expected_sha256)
        ):
            raise OperationContentPreviewError("operation_content_preview_binding_unsupported")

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
                or not secrets.compare_digest(stored.sha256, expected_sha256)
            ):
                raise OperationContentPreviewError("operation_content_preview_payload_mismatch")
            content = self._payload_store.read(content_id, request_id=request_id)
        except OperationContentPreviewError:
            raise
        except Exception as exc:
            raise OperationContentPreviewError("operation_content_preview_payload_unavailable") from exc

        if (
            len(content) != byte_length
            or not secrets.compare_digest(hashlib.sha256(content).hexdigest(), expected_sha256)
        ):
            raise OperationContentPreviewError("operation_content_preview_integrity_mismatch")
        try:
            text = content.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise OperationContentPreviewError("operation_content_preview_encoding_invalid") from exc
        if (
            not text or len(text) > self.MAX_TEXT_CHARACTERS
            or len(content) > self.MAX_TEXT_BYTES
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in text)
        ):
            raise OperationContentPreviewError("operation_content_preview_text_out_of_bounds")
        return OperationContentPreview(
            operation_id=operation_id,
            operation_digest=operation_digest,
            content_id=content_id,
            sha256=expected_sha256,
            byte_length=byte_length,
            text=text,
        )
