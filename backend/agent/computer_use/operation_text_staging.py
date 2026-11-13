"""Stage exact model-proposed Operation text for local approval review."""
from __future__ import annotations

import hashlib
import secrets
from copy import deepcopy
from typing import Any, Mapping

from agent.computer_use.data_envelope import (
    ComputerUseDataDirection,
    ComputerUseDataSensitivity,
)
from agent.computer_use.payload_store import (
    ComputerUsePayloadStore,
    PayloadAccessDenied,
    PayloadNotFound,
)


class OperationTextStagingError(ValueError):
    """Operation text cannot be safely staged for approval."""


class OperationTextStager:
    MAX_TEXT_BYTES = 40
    MAX_TEXT_CHARACTERS = 20

    def __init__(self, payload_store: ComputerUsePayloadStore) -> None:
        if not isinstance(payload_store, ComputerUsePayloadStore):
            raise TypeError("payload_store must be the trusted ComputerUsePayloadStore")
        self._payload_store = payload_store

    def prepare(
        self,
        proposal: Mapping[str, Any],
        *,
        request_id: str,
    ) -> dict[str, Any]:
        if not isinstance(proposal, Mapping) or not isinstance(request_id, str) or not request_id:
            raise OperationTextStagingError("operation_text_staging_context_invalid")
        staged_proposal = deepcopy(dict(proposal))
        scope = staged_proposal.get("scope")
        bindings = staged_proposal.get("content_bindings")
        if not isinstance(scope, Mapping) or not isinstance(bindings, list):
            raise OperationTextStagingError("operation_text_staging_proposal_invalid")
        action_types = scope.get("allowed_action_types")
        if not isinstance(action_types, list):
            raise OperationTextStagingError("operation_text_staging_scope_invalid")
        if "TYPE_TEXT" not in action_types:
            if bindings:
                raise OperationTextStagingError("content_binding_without_type_text")
            return staged_proposal
        if len(bindings) != 1 or not isinstance(bindings[0], Mapping):
            raise OperationTextStagingError("one_exact_text_binding_required")

        binding = bindings[0]
        if set(binding) == {"text"}:
            text = binding.get("text")
            if (
                not isinstance(text, str)
                or not text
                or len(text) > self.MAX_TEXT_CHARACTERS
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in text)
            ):
                raise OperationTextStagingError("operation_text_out_of_bounds")
            data = text.encode("utf-8", errors="strict")
            if not 1 <= len(data) <= self.MAX_TEXT_BYTES:
                raise OperationTextStagingError("operation_text_out_of_bounds")
            stored = self._payload_store.stage(
                data=data,
                direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
                media_type="text/plain",
                source="model-proposed-operation-text",
                destination="local-operation-approval",
                request_id=request_id,
                sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
            )
            staged_proposal["content_bindings"] = [{
                "content_id": stored.payload_ref,
                "media_type": stored.media_type,
                "encoding": "utf-8",
                "byte_length": stored.byte_length,
                "sha256": stored.sha256,
                "binding_mode": "exact",
            }]
            return staged_proposal

        if set(binding) != {
            "content_id", "media_type", "encoding", "byte_length", "sha256", "binding_mode"
        }:
            raise OperationTextStagingError("operation_text_binding_fields_invalid")
        content_id = binding.get("content_id")
        try:
            stored = self._payload_store.describe(content_id, request_id=request_id)
            data = self._payload_store.read(content_id, request_id=request_id)
        except (PayloadAccessDenied, PayloadNotFound, OSError, TypeError, ValueError) as exc:
            raise OperationTextStagingError("operation_text_payload_not_request_owned") from exc
        digest = binding.get("sha256")
        if (
            stored.direction is not ComputerUseDataDirection.COMPUTER_TO_AGENT
            or stored.sensitivity is ComputerUseDataSensitivity.RESTRICTED
            or stored.media_type != "text/plain"
            or binding.get("media_type") != "text/plain"
            or binding.get("encoding") != "utf-8"
            or binding.get("binding_mode") != "exact"
            or type(binding.get("byte_length")) is not int
            or binding["byte_length"] != stored.byte_length
            or not isinstance(digest, str)
            or not secrets.compare_digest(stored.sha256, digest)
            or len(data) != stored.byte_length
            or not secrets.compare_digest(hashlib.sha256(data).hexdigest(), digest)
        ):
            raise OperationTextStagingError("operation_text_payload_binding_mismatch")
        try:
            text = data.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise OperationTextStagingError("operation_text_encoding_invalid") from exc
        if (
            not text
            or len(text) > self.MAX_TEXT_CHARACTERS
            or len(data) > self.MAX_TEXT_BYTES
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in text)
        ):
            raise OperationTextStagingError("operation_text_out_of_bounds")
        return staged_proposal
