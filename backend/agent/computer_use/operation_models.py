"""Canonical immutable Computer Use Operation envelope (Contract v1)."""
from __future__ import annotations

import hashlib
import json
import re
import secrets
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, Mapping

CONTRACT_VERSION = "1.0"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class OperationValidationError(ValueError):
    """An untrusted Operation proposal cannot form a valid canonical envelope."""


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise OperationValidationError("Operation contains a non-canonical JSON value") from exc


def _text(value: Any, field: str, maximum: int = 4096) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise OperationValidationError(f"{field} must be a non-empty bounded string")
    if any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value):
        raise OperationValidationError(f"{field} contains control characters")
    return value


def _strings(value: Any, field: str, maximum: int = 64) -> list[str]:
    if not isinstance(value, list) or len(value) > maximum:
        raise OperationValidationError(f"{field} must be a bounded array")
    result = [_text(item, field, 512) for item in value]
    if len(set(result)) != len(result):
        raise OperationValidationError(f"{field} must not contain duplicates")
    return result


def _paths(value: Any) -> list[str]:
    paths = _strings(value, "scope.allowed_paths")
    for item in paths:
        path = PurePosixPath(item)
        if path.is_absolute() or item == "." or "\\" in item or any(part in {"", ".", ".."} for part in item.split("/")) or str(path) != item:
            raise OperationValidationError("scope.allowed_paths must be canonical workspace-relative paths")
    return paths


def _bindings(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list) or len(value) > 32:
        raise OperationValidationError("content_bindings must be a bounded array")
    required = {"content_id", "media_type", "encoding", "byte_length", "sha256", "binding_mode"}
    result = []
    seen = set()
    for item in value:
        if not isinstance(item, Mapping) or set(item) != required:
            raise OperationValidationError("content binding fields are invalid")
        content_id = _text(item["content_id"], "content_id", 128)
        if content_id in seen:
            raise OperationValidationError("content_ids must be unique")
        seen.add(content_id)
        length, digest, mode = item["byte_length"], item["sha256"], item["binding_mode"]
        if type(length) is not int or not 0 <= length <= 9 * 1024 * 1024:
            raise OperationValidationError("content byte_length is outside the allowed bound")
        if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
            raise OperationValidationError("content sha256 must be lowercase SHA-256")
        if mode not in {"exact", "constraint"}:
            raise OperationValidationError("content binding_mode is invalid")
        result.append({
            "content_id": content_id,
            "media_type": _text(item["media_type"], "media_type", 128),
            "encoding": _text(item["encoding"], "encoding", 32),
            "byte_length": length, "sha256": digest, "binding_mode": mode,
        })
    return result


@dataclass(frozen=True)
class ComputerUseOperation:
    """Frozen envelope backed by canonical JSON; callers receive defensive copies."""
    operation_id: str
    request_id: str
    conversation_id: str
    provider_id: str
    model_id: str
    policy_version: str
    operation_digest: str
    _canonical_json: str

    @classmethod
    def from_proposal(
        cls, proposal: Mapping[str, Any], *, request_id: str, conversation_id: str,
        provider_id: str, model_id: str, workspace_root_id: str, policy_version: str,
    ) -> "ComputerUseOperation":
        if not isinstance(proposal, Mapping) or set(proposal) != {"intent", "scope", "content_bindings", "visual_observation"}:
            raise OperationValidationError("Operation proposal contains missing or untrusted fields")
        identities = {
            "request_id": _text(request_id, "request_id", 256),
            "conversation_id": _text(conversation_id, "conversation_id", 256),
            "provider_id": _text(provider_id, "provider_id", 256),
            "model_id": _text(model_id, "model_id", 256),
        }
        policy = _text(policy_version, "policy_version", 128)
        workspace = _text(workspace_root_id, "workspace_root_id", 256)
        intent = proposal["intent"]
        if not isinstance(intent, Mapping) or set(intent) != {"goal", "success_conditions"}:
            raise OperationValidationError("intent fields are invalid")
        conditions = _strings(intent["success_conditions"], "intent.success_conditions")
        if not conditions:
            raise OperationValidationError("at least one success condition is required")
        canonical_intent = {"goal": _text(intent["goal"], "intent.goal"), "success_conditions": conditions}
        scope = proposal["scope"]
        scope_keys = {"application_targets", "allowed_paths", "allowed_effects", "allowed_action_types", "max_action_count", "deadline_seconds"}
        if not isinstance(scope, Mapping) or set(scope) != scope_keys:
            raise OperationValidationError("scope fields are invalid")
        count, deadline = scope["max_action_count"], scope["deadline_seconds"]
        if type(count) is not int or not 1 <= count <= 64:
            raise OperationValidationError("max_action_count must be between 1 and 64")
        if type(deadline) is not int or not 1 <= deadline <= 900:
            raise OperationValidationError("deadline_seconds must be between 1 and 900")
        effects = _strings(scope["allowed_effects"], "scope.allowed_effects")
        actions = _strings(scope["allowed_action_types"], "scope.allowed_action_types")
        if not effects or not actions:
            raise OperationValidationError("at least one effect and Action type are required")
        canonical_scope = {
            "application_targets": _strings(scope["application_targets"], "scope.application_targets"),
            "workspace_root_id": workspace,
            "allowed_paths": _paths(scope["allowed_paths"]),
            "allowed_effects": effects, "allowed_action_types": actions,
            "max_action_count": count, "deadline_seconds": deadline,
        }
        visual = proposal["visual_observation"]
        visual_keys = {"local_capture_allowed", "remote_provider_disclosure_allowed"}
        if not isinstance(visual, Mapping) or set(visual) != visual_keys:
            raise OperationValidationError("visual_observation fields are invalid")
        local_capture, remote = visual["local_capture_allowed"], visual["remote_provider_disclosure_allowed"]
        if type(local_capture) is not bool or type(remote) is not bool:
            raise OperationValidationError("visual observation flags must be booleans")
        if remote:
            raise OperationValidationError("remote Provider visual disclosure is prohibited by Contract v1")
        operation_id = secrets.token_hex(16)
        envelope = {
            "schema_version": "1.0", "operation_id": operation_id,
            "request_id": identities["request_id"], "conversation_id": identities["conversation_id"],
            "provider_binding": {"provider_id": identities["provider_id"], "model_id": identities["model_id"]},
            "intent": canonical_intent, "scope": canonical_scope,
            "content_bindings": _bindings(proposal["content_bindings"]),
            "visual_observation": {"local_capture_allowed": local_capture, "remote_provider_disclosure_allowed": False},
        }
        digest_input = {"contract_version": CONTRACT_VERSION, "policy_version": policy, "operation": envelope}
        digest = hashlib.sha256(_canonical_bytes(digest_input)).hexdigest()
        return cls(operation_id, identities["request_id"], identities["conversation_id"], identities["provider_id"], identities["model_id"], policy, digest, _canonical_bytes(envelope).decode("utf-8"))

    def to_dict(self) -> dict[str, Any]:
        return json.loads(self._canonical_json)

    @staticmethod
    def verify_digest(envelope: Mapping[str, Any], *, policy_version: str, expected_digest: str) -> bool:
        if not isinstance(expected_digest, str) or not _SHA256.fullmatch(expected_digest):
            return False
        value = {"contract_version": CONTRACT_VERSION, "policy_version": policy_version, "operation": dict(envelope)}
        actual = hashlib.sha256(_canonical_bytes(value)).hexdigest()
        return secrets.compare_digest(actual, expected_digest)
