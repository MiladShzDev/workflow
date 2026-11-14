"""Versioned, bounded Provider Tool Call/Result envelopes for ADR-080 CU-B.

These immutable envelopes validate correlation and JSON shape only. They do not
admit, dispatch, authorize, execute, or verify a Tool or Operation.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any, Mapping


PROVIDER_TOOL_SCHEMA_VERSION = "1.0"
MAX_PROVIDER_TOOL_ENVELOPE_BYTES = 64 * 1024
MAX_TOOL_ARGUMENT_BYTES = 32 * 1024
MAX_TOOL_RESULT_BYTES = 48 * 1024
MAX_EVIDENCE_REFS = 32

_OPAQUE_ID = re.compile(r"^[0-9a-f]{32}$")
_IDEMPOTENCY_KEY = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")
_RESULT_STATUSES = frozenset({"succeeded", "failed", "rejected", "unknown"})


class ProviderToolContractError(ValueError):
    """An untrusted Provider Tool envelope violates Contract v1."""


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
        raise ProviderToolContractError("Tool envelope is not canonical JSON") from exc


def _opaque_id(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _OPAQUE_ID.fullmatch(value):
        raise ProviderToolContractError(
            f"{field} must be a 32-character lowercase hexadecimal ID"
        )
    return value


def _text(value: Any, field: str, maximum: int = 256) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > maximum
        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
    ):
        raise ProviderToolContractError(f"{field} must be normalized bounded text")
    return value


def _json_value(value: Any, *, depth: int = 0) -> None:
    if depth > 16:
        raise ProviderToolContractError("Tool JSON nesting exceeds its limit")
    if value is None or type(value) in {bool, int}:
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise ProviderToolContractError("Tool JSON numbers must be finite")
        return
    if isinstance(value, str):
        if len(value) > 16_384:
            raise ProviderToolContractError("Tool JSON string exceeds its limit")
        return
    if isinstance(value, list):
        if len(value) > 256:
            raise ProviderToolContractError("Tool JSON array exceeds its limit")
        for item in value:
            _json_value(item, depth=depth + 1)
        return
    if isinstance(value, Mapping):
        if len(value) > 256 or any(not isinstance(key, str) for key in value):
            raise ProviderToolContractError("Tool JSON object keys or size are invalid")
        for item in value.values():
            _json_value(item, depth=depth + 1)
        return
    raise ProviderToolContractError("Tool payload contains a non-JSON value")


def _object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ProviderToolContractError(f"{field} must be an object")
    result = dict(value)
    _json_value(result)
    return result


def _envelope_bytes(value: dict[str, Any], *, maximum: int) -> str:
    encoded = _canonical_bytes(value)
    if len(encoded) > maximum:
        raise ProviderToolContractError("Tool envelope exceeds its byte limit")
    return encoded.decode("utf-8")


@dataclass(frozen=True)
class ProviderToolCall:
    """Validated immutable Tool Call; nested arguments are exposed as copies."""

    session_id: str
    iteration_id: str
    provider_interaction_id: str
    tool_call_id: str
    tool_name: str
    idempotency_key: str
    _canonical_json: str

    @classmethod
    def from_untrusted(cls, value: Mapping[str, Any]) -> "ProviderToolCall":
        if not isinstance(value, Mapping) or set(value) != {
            "schema_version", "session_id", "iteration_id",
            "provider_interaction_id", "tool_call_id", "tool_name",
            "arguments", "idempotency_key",
        }:
            raise ProviderToolContractError("Tool Call fields are missing or untrusted")
        if value.get("schema_version") != PROVIDER_TOOL_SCHEMA_VERSION:
            raise ProviderToolContractError("Unsupported Tool Call schema version")
        session_id = _opaque_id(value.get("session_id"), "session_id")
        iteration_id = _opaque_id(value.get("iteration_id"), "iteration_id")
        interaction_id = _opaque_id(
            value.get("provider_interaction_id"), "provider_interaction_id"
        )
        tool_call_id = _opaque_id(value.get("tool_call_id"), "tool_call_id")
        tool_name = value.get("tool_name")
        if not isinstance(tool_name, str) or not _TOOL_NAME.fullmatch(tool_name):
            raise ProviderToolContractError("tool_name is invalid")
        arguments = _object(value.get("arguments"), "arguments")
        if len(_canonical_bytes(arguments)) > MAX_TOOL_ARGUMENT_BYTES:
            raise ProviderToolContractError("Tool arguments exceed their byte limit")
        idempotency_key = value.get("idempotency_key")
        if (
            not isinstance(idempotency_key, str)
            or not _IDEMPOTENCY_KEY.fullmatch(idempotency_key)
        ):
            raise ProviderToolContractError("idempotency_key is invalid")
        canonical = {
            "schema_version": PROVIDER_TOOL_SCHEMA_VERSION,
            "session_id": session_id,
            "iteration_id": iteration_id,
            "provider_interaction_id": interaction_id,
            "tool_call_id": tool_call_id,
            "tool_name": tool_name,
            "arguments": arguments,
            "idempotency_key": idempotency_key,
        }
        encoded = _envelope_bytes(canonical, maximum=MAX_PROVIDER_TOOL_ENVELOPE_BYTES)
        return cls(
            session_id, iteration_id, interaction_id, tool_call_id,
            tool_name, idempotency_key, encoded,
        )

    def to_dict(self) -> dict[str, Any]:
        return json.loads(self._canonical_json)


@dataclass(frozen=True)
class ProviderToolResult:
    """Validated result envelope; success is not independent execution evidence."""

    session_id: str
    iteration_id: str
    provider_interaction_id: str
    tool_call_id: str
    status: str
    retryable: bool
    requires_reconciliation: bool
    operation_id: str | None
    _canonical_json: str

    @classmethod
    def from_untrusted(cls, value: Mapping[str, Any]) -> "ProviderToolResult":
        if not isinstance(value, Mapping) or set(value) != {
            "schema_version", "session_id", "iteration_id",
            "provider_interaction_id", "tool_call_id", "status",
            "result", "evidence_refs", "operation_id", "retryable",
            "requires_reconciliation",
        }:
            raise ProviderToolContractError("Tool Result fields are missing or untrusted")
        if value.get("schema_version") != PROVIDER_TOOL_SCHEMA_VERSION:
            raise ProviderToolContractError("Unsupported Tool Result schema version")
        session_id = _opaque_id(value.get("session_id"), "session_id")
        iteration_id = _opaque_id(value.get("iteration_id"), "iteration_id")
        interaction_id = _opaque_id(
            value.get("provider_interaction_id"), "provider_interaction_id"
        )
        tool_call_id = _opaque_id(value.get("tool_call_id"), "tool_call_id")
        status = value.get("status")
        if not isinstance(status, str) or status not in _RESULT_STATUSES:
            raise ProviderToolContractError("Tool Result status is invalid")
        result = _object(value.get("result"), "result")
        if len(_canonical_bytes(result)) > MAX_TOOL_RESULT_BYTES:
            raise ProviderToolContractError("Tool result exceeds its byte limit")
        evidence_refs = value.get("evidence_refs")
        if (
            not isinstance(evidence_refs, list)
            or len(evidence_refs) > MAX_EVIDENCE_REFS
        ):
            raise ProviderToolContractError("evidence_refs must be a bounded array")
        refs = [_opaque_id(item, "evidence_refs[]") for item in evidence_refs]
        if len(set(refs)) != len(refs):
            raise ProviderToolContractError("evidence_refs must be unique")
        operation_id = value.get("operation_id")
        if operation_id is not None:
            operation_id = _opaque_id(operation_id, "operation_id")
        retryable = value.get("retryable")
        requires_reconciliation = value.get("requires_reconciliation")
        if type(retryable) is not bool or type(requires_reconciliation) is not bool:
            raise ProviderToolContractError("Tool Result retry flags must be booleans")
        if status == "unknown" and (retryable or not requires_reconciliation):
            raise ProviderToolContractError(
                "Unknown Tool outcomes must be non-retryable and require reconciliation"
            )
        if status in {"succeeded", "rejected"} and (retryable or requires_reconciliation):
            raise ProviderToolContractError(
                "Succeeded or rejected Tool outcomes cannot be retried or reconciled"
            )
        if requires_reconciliation and status != "unknown":
            raise ProviderToolContractError(
                "Only an unknown Tool outcome may require reconciliation"
            )
        canonical = {
            "schema_version": PROVIDER_TOOL_SCHEMA_VERSION,
            "session_id": session_id,
            "iteration_id": iteration_id,
            "provider_interaction_id": interaction_id,
            "tool_call_id": tool_call_id,
            "status": status,
            "result": result,
            "evidence_refs": refs,
            "operation_id": operation_id,
            "retryable": retryable,
            "requires_reconciliation": requires_reconciliation,
        }
        encoded = _envelope_bytes(canonical, maximum=MAX_PROVIDER_TOOL_ENVELOPE_BYTES)
        return cls(
            session_id, iteration_id, interaction_id, tool_call_id,
            status, retryable, requires_reconciliation, operation_id, encoded,
        )

    def assert_correlates_with(self, call: ProviderToolCall) -> None:
        if not isinstance(call, ProviderToolCall):
            raise TypeError("call must be a validated ProviderToolCall")
        if (
            self.session_id != call.session_id
            or self.iteration_id != call.iteration_id
            or self.provider_interaction_id != call.provider_interaction_id
            or self.tool_call_id != call.tool_call_id
        ):
            raise ProviderToolContractError(
                "Tool Result does not correlate with its admitted Tool Call"
            )

    def to_dict(self) -> dict[str, Any]:
        return json.loads(self._canonical_json)
