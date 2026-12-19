"""Canonical immutable Computer Use Operation envelope (Contract v1)."""
from __future__ import annotations

import hashlib
import json
import math
import re
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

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


def _action_plan(
    value: Any,
    *,
    actions: list[str],
    application_targets: list[str],
    effects: list[str] | None = None,
) -> tuple[list[dict[str, Any]], bool]:
    application_actions = {"LAUNCH_APPLICATION", "FOCUS_APPLICATION"}
    if not application_targets:
        raise OperationValidationError("action_plan requires an application target")
    if value is None:
        if any(action not in application_actions for action in actions):
            raise OperationValidationError(
                "interactive Actions require an exact pre-approval action_plan"
            )
        if len(application_targets) != 1:
            raise OperationValidationError(
                "multi-application Operations require an exact action_plan"
            )
        return [
            {
                "action_type": action,
                "target": {
                    "kind": "application",
                    "application_id": application_targets[0],
                },
            }
            for action in actions
        ], False
    if not isinstance(value, list) or len(value) != len(actions):
        raise OperationValidationError("action_plan must match the ordered Action types")

    result: list[dict[str, Any]] = []
    for index, (entry, action) in enumerate(zip(value, actions, strict=True)):
        if not isinstance(entry, Mapping) or set(entry) != {"action_type", "target"}:
            raise OperationValidationError(f"action_plan[{index}] fields are invalid")
        if entry.get("action_type") != action:
            raise OperationValidationError("action_plan order must match allowed_action_types")
        target = entry.get("target")
        if action in application_actions:
            if (
                not isinstance(target, Mapping)
                or set(target) != {"kind", "application_id"}
                or target.get("kind") != "application"
                or target.get("application_id") != application_targets[0]
            ):
                raise OperationValidationError(
                    "application Action target must match the approved application"
                )
            canonical_target = {
                "kind": "application",
                "application_id": application_targets[0],
            }
        elif action == "CLICK" and isinstance(target, Mapping) and target.get("kind") == "visual_point":
            required = {
                "kind", "application_id", "window_id", "ax_window_id",
                "image_width", "image_height", "window_frame", "x_pixel",
                "y_pixel", "role", "label", "identifier",
            }
            frame = target.get("window_frame")
            dimensions = (target.get("image_width"), target.get("image_height"))
            coords = (target.get("x_pixel"), target.get("y_pixel"))
            role, label, identifier = (
                target.get("role"), target.get("label"), target.get("identifier")
            )
            if (
                set(target) != required
                or target.get("application_id") != application_targets[0]
                or type(target.get("window_id")) is not int
                or not 1 <= target["window_id"] <= 0xffffffff
                or not isinstance(target.get("ax_window_id"), str)
                or not target["ax_window_id"].strip()
                or target["ax_window_id"] != target["ax_window_id"].strip()
                or len(target["ax_window_id"]) > 256
                or any(type(value) is not int for value in dimensions)
                or not 1 <= dimensions[0] <= 4096
                or not 1 <= dimensions[1] <= 4096
                or dimensions[0] * dimensions[1] > 4_194_304
                or any(type(value) is not int for value in coords)
                or not 0 <= coords[0] < dimensions[0]
                or not 0 <= coords[1] < dimensions[1]
                or not isinstance(frame, Mapping)
                or set(frame) != {"x", "y", "width", "height"}
                or any(
                    isinstance(frame.get(key), bool)
                    or not isinstance(frame.get(key), (int, float))
                    or not math.isfinite(float(frame[key]))
                    for key in ("x", "y", "width", "height")
                )
                or abs(float(frame["x"])) > 100_000
                or abs(float(frame["y"])) > 100_000
                or not 0 < float(frame["width"]) <= 100_000
                or not 0 < float(frame["height"]) <= 100_000
                or role != "AXCheckBox"
                or not isinstance(label, str) or not label or label != label.strip()
                or len(label) > 256
                or not isinstance(identifier, str) or not identifier
                or identifier != identifier.strip() or len(identifier) > 256
                or any(
                    ord(char) < 32 or 127 <= ord(char) <= 159
                    for char in label + identifier
                )
            ):
                raise OperationValidationError(
                    "visual click plan must bind exact bounded window, geometry, coordinates, and checkbox"
                )
            canonical_target = {
                "kind": "visual_point",
                "application_id": application_targets[0],
                "window_id": target["window_id"],
                "ax_window_id": target["ax_window_id"],
                "image_width": dimensions[0],
                "image_height": dimensions[1],
                "window_frame": {
                    key: float(frame[key]) for key in ("x", "y", "width", "height")
                },
                "x_pixel": coords[0],
                "y_pixel": coords[1],
                "role": role,
                "label": label,
                "identifier": identifier,
            }
        else:
            if len(application_targets) != 1:
                raise OperationValidationError(
                    "interactive Action plans require one exact application target"
                )
            if not isinstance(target, Mapping) or set(target) != {
                "kind", "role", "label", "identifier"
            }:
                raise OperationValidationError(
                    "interactive Action target must identify an exact semantic control"
                )
            role = target.get("role")
            label, identifier = target.get("label"), target.get("identifier")
            allowed_roles = {
                # A checkbox-toggle effect is only verifiable for checkbox controls.
                "CLICK": (
                    {"AXCheckBox"}
                    if "ui.checkbox.toggle" in (effects or ())
                    else {"AXButton", "AXCheckBox"}
                ),
                "PRESS_KEY": {"AXButton", "AXCheckBox", "AXPopUpButton", "AXTextArea", "AXTextField"},
                "TYPE_TEXT": {"AXTextArea", "AXTextField"},
            }.get(action)
            if (
                target.get("kind") != "semantic_element"
                or not isinstance(allowed_roles, set)
                or role not in allowed_roles
                or not isinstance(label, str)
                or not isinstance(identifier, str)
                or len(label) > 256 or len(identifier) > 256
                or label != label.strip() or identifier != identifier.strip()
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in label + identifier)
                or not label.strip() and not identifier.strip()
            ):
                raise OperationValidationError(
                    "interactive Action target selector is unsupported or ambiguous"
                )
            canonical_target = {
                "kind": "semantic_element",
                "role": role,
                "label": label,
                "identifier": identifier,
            }
        result.append({"action_type": action, "target": canonical_target})
    return result, any(
        entry["target"].get("kind") == "visual_point" for entry in result
    )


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
    ) -> ComputerUseOperation:
        if (
            not isinstance(proposal, Mapping)
            or set(proposal) not in (
                {"intent", "scope", "content_bindings", "visual_observation"},
                {"intent", "scope", "content_bindings", "visual_observation", "action_plan"},
            )
        ):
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
        application_targets = _strings(scope["application_targets"], "scope.application_targets")
        if len(application_targets) != 1:
            raise OperationValidationError("Operation must target exactly one application")
        canonical_scope = {
            "application_targets": application_targets,
            "workspace_root_id": workspace,
            "allowed_paths": _paths(scope["allowed_paths"]),
            "allowed_effects": effects, "allowed_action_types": actions,
            "max_action_count": count, "deadline_seconds": deadline,
        }
        action_plan, has_visual_point = _action_plan(
            proposal.get("action_plan"),
            actions=actions,
            application_targets=canonical_scope["application_targets"],
            effects=effects,
        )
        visual = proposal["visual_observation"]
        visual_keys = {"local_capture_allowed", "remote_provider_disclosure_allowed"}
        if not isinstance(visual, Mapping) or set(visual) != visual_keys:
            raise OperationValidationError("visual_observation fields are invalid")
        local_capture, remote = visual["local_capture_allowed"], visual["remote_provider_disclosure_allowed"]
        if type(local_capture) is not bool or type(remote) is not bool:
            raise OperationValidationError("visual observation flags must be booleans")
        if remote:
            raise OperationValidationError("remote Provider visual disclosure is prohibited by Contract v1")
        if has_visual_point and not local_capture:
            raise OperationValidationError(
                "visual-point Action plans require Operation-owned local visual capture"
            )
        operation_id = secrets.token_hex(16)
        envelope = {
            "schema_version": "1.0", "operation_id": operation_id,
            "request_id": identities["request_id"], "conversation_id": identities["conversation_id"],
            "provider_binding": {"provider_id": identities["provider_id"], "model_id": identities["model_id"]},
            "intent": canonical_intent, "scope": canonical_scope,
            "action_plan": action_plan,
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
