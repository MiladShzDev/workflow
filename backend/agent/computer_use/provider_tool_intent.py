"""Canonical, provenance-bound Tool intent envelope for ADR-080 CU-I.1.

This envelope is a validation/correlation contract only. It grants no Tool,
Operation, approval, Action, or Workspace authority. Admission remains owned by
the existing Request/Session admission services.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from agent.computer_use.provider_tool_contract import ProviderToolCall

PROVIDER_TOOL_INTENT_VERSION = "1.0"
_ORIGINS = frozenset({"native_provider", "structured_output", "mediator"})
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_OPAQUE_ID = re.compile(r"^[0-9a-f]{32}$")


class ProviderToolIntentError(ValueError):
    """A Tool intent has missing, stale, or conflicting provenance."""


def _bounded_text(value: Any, field: str, maximum: int = 256) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > maximum
        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
    ):
        raise ProviderToolIntentError(f"{field} is invalid")
    return value


def _digest(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise ProviderToolIntentError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _opaque(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _OPAQUE_ID.fullmatch(value):
        raise ProviderToolIntentError(f"{field} must be a canonical opaque ID")
    return value


@dataclass(frozen=True, slots=True, init=False)
class ProviderToolIntent:
    """Immutable canonical Tool Call plus mandatory route and identity provenance."""

    call: ProviderToolCall
    origin: str
    request_id: str
    session_revision: int
    primary_provider_id: str
    primary_model_id: str
    primary_provider_fingerprint: str
    task_prompt_sha256: str
    task_projection_sha256: str
    tool_schema_version: str
    tool_schema_sha256: str
    mediator_provider_id: str | None
    mediator_model_id: str | None
    mediator_provider_fingerprint: str | None
    mediator_config_revision: str | None

    @classmethod
    def from_untrusted(cls, value: Mapping[str, Any]) -> ProviderToolIntent:
        if not isinstance(value, Mapping) or set(value) != {"schema_version", "call", "provenance"}:
            raise ProviderToolIntentError("Tool intent envelope fields are missing or unknown")
        if value.get("schema_version") != PROVIDER_TOOL_INTENT_VERSION:
            raise ProviderToolIntentError("Unsupported Tool intent envelope version")
        provenance = value.get("provenance")
        if not isinstance(provenance, Mapping):
            raise ProviderToolIntentError("Tool intent provenance must be an object")
        required = {
            "origin", "request_id", "session_id", "session_revision",
            "primary_provider_id", "primary_model_id",
            "primary_provider_fingerprint", "iteration_id",
            "provider_interaction_id", "task_prompt_sha256",
            "task_projection_sha256", "tool_name", "tool_schema_version",
            "tool_schema_sha256",
        }
        origin = provenance.get("origin")
        if not isinstance(origin, str) or origin not in _ORIGINS:
            raise ProviderToolIntentError("Tool intent origin is unsupported")
        mediator_fields = {
            "mediator_provider_id", "mediator_model_id",
            "mediator_provider_fingerprint", "mediator_config_revision",
        }
        expected = required | (mediator_fields if origin == "mediator" else set())
        if set(provenance) != expected:
            raise ProviderToolIntentError("Tool intent provenance fields do not match its origin")

        try:
            call = ProviderToolCall.from_untrusted(value.get("call"))
        except (TypeError, ValueError) as exc:
            raise ProviderToolIntentError("Canonical Provider Tool Call is invalid") from exc

        session_id = _opaque(provenance.get("session_id"), "session_id")
        iteration_id = _opaque(provenance.get("iteration_id"), "iteration_id")
        interaction_id = _opaque(provenance.get("provider_interaction_id"), "provider_interaction_id")
        if (
            call.session_id != session_id
            or call.iteration_id != iteration_id
            or call.provider_interaction_id != interaction_id
            or call.tool_name != provenance.get("tool_name")
        ):
            raise ProviderToolIntentError("Tool Call and provenance identities do not correlate")

        revision = provenance.get("session_revision")
        if type(revision) is not int or revision < 0:
            raise ProviderToolIntentError("session_revision must be a non-negative integer")
        primary_provider_id = _bounded_text(provenance.get("primary_provider_id"), "primary_provider_id")
        primary_model_id = _bounded_text(provenance.get("primary_model_id"), "primary_model_id")
        fingerprint = _digest(provenance.get("primary_provider_fingerprint"), "primary_provider_fingerprint")
        prompt_digest = _digest(provenance.get("task_prompt_sha256"), "task_prompt_sha256")
        projection_digest = _digest(provenance.get("task_projection_sha256"), "task_projection_sha256")
        schema_version = _bounded_text(provenance.get("tool_schema_version"), "tool_schema_version", 64)
        schema_digest = _digest(provenance.get("tool_schema_sha256"), "tool_schema_sha256")
        request_id = _bounded_text(provenance.get("request_id"), "request_id")

        mediator_values: tuple[str | None, str | None, str | None, str | None] = (
            None, None, None, None,
        )
        if origin == "mediator":
            mediator_values = (
                _bounded_text(provenance.get("mediator_provider_id"), "mediator_provider_id"),
                _bounded_text(provenance.get("mediator_model_id"), "mediator_model_id"),
                _digest(provenance.get("mediator_provider_fingerprint"), "mediator_provider_fingerprint"),
                _bounded_text(provenance.get("mediator_config_revision"), "mediator_config_revision", 128),
            )
            if (
                mediator_values[0] == primary_provider_id
                and mediator_values[1] == primary_model_id
                and mediator_values[2] == fingerprint
            ):
                raise ProviderToolIntentError("Mediator identity must be separately bound from primary")
        instance = object.__new__(cls)
        fields = {
            "call": call, "origin": origin, "request_id": request_id,
            "session_revision": revision, "primary_provider_id": primary_provider_id,
            "primary_model_id": primary_model_id,
            "primary_provider_fingerprint": fingerprint,
            "task_prompt_sha256": prompt_digest,
            "task_projection_sha256": projection_digest,
            "tool_schema_version": schema_version,
            "tool_schema_sha256": schema_digest,
            "mediator_provider_id": mediator_values[0],
            "mediator_model_id": mediator_values[1],
            "mediator_provider_fingerprint": mediator_values[2],
            "mediator_config_revision": mediator_values[3],
        }
        for name, item in fields.items():
            object.__setattr__(instance, name, item)
        return instance

    @classmethod
    def from_native_call(
        cls,
        *,
        call: ProviderToolCall,
        session: Mapping[str, Any],
        task_prompt_sha256: str,
        task_projection_sha256: str,
        tool_definition: Any,
        origin: str = "native_provider",
    ) -> ProviderToolIntent:
        """Build route provenance exclusively from trusted Backend state."""
        if origin not in {"native_provider", "structured_output"}:
            raise ProviderToolIntentError("call origin is not supported by this builder")
        if not isinstance(call, ProviderToolCall):
            raise ProviderToolIntentError("call must be a validated ProviderToolCall")
        if not isinstance(session, Mapping):
            raise ProviderToolIntentError("session must be a trusted Session snapshot")
        task_manifest = session.get("task_postcondition_manifest")
        if (
            not isinstance(task_manifest, Mapping)
            or task_manifest.get("task_sha256") != task_prompt_sha256
        ):
            raise ProviderToolIntentError("Original task digest does not match the admitted Session")
        if (
            getattr(tool_definition, "name", None) != call.tool_name
            or not isinstance(getattr(tool_definition, "schema_version", None), str)
        ):
            raise ProviderToolIntentError("Tool definition does not match the canonical call")
        input_schema = getattr(tool_definition, "input_schema", None)
        if not isinstance(input_schema, Mapping):
            raise ProviderToolIntentError("Trusted Tool input schema is unavailable")
        try:
            schema_bytes = json.dumps(
                input_schema, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
            raise ProviderToolIntentError("Trusted Tool schema is not canonical JSON") from exc

        provenance = {
            "origin": origin,
            "request_id": session.get("request_id"),
            "session_id": session.get("session_id"),
            "session_revision": session.get("revision"),
            "primary_provider_id": session.get("provider_id"),
            "primary_model_id": session.get("model_id"),
            "primary_provider_fingerprint": session.get("provider_fingerprint"),
            "iteration_id": call.iteration_id,
            "provider_interaction_id": call.provider_interaction_id,
            "task_prompt_sha256": task_prompt_sha256,
            "task_projection_sha256": task_projection_sha256,
            "tool_name": call.tool_name,
            "tool_schema_version": tool_definition.schema_version,
            "tool_schema_sha256": hashlib.sha256(schema_bytes).hexdigest(),
        }
        intent = cls.from_untrusted({
            "schema_version": PROVIDER_TOOL_INTENT_VERSION,
            "call": call.to_dict(),
            "provenance": provenance,
        })
        intent.assert_matches(
            session,
            expected_task_prompt_sha256=task_prompt_sha256,
            expected_task_projection_sha256=task_projection_sha256,
            expected_tool_schema_version=tool_definition.schema_version,
            expected_tool_schema_sha256=provenance["tool_schema_sha256"],
        )
        return intent

    @classmethod
    def from_mediator_call(
        cls,
        *,
        call: ProviderToolCall,
        session: Mapping[str, Any],
        task_prompt_sha256: str,
        task_projection_sha256: str,
        tool_definition: Any,
        mediator_profile: Any,
    ) -> ProviderToolIntent:
        """Build mediator provenance only from trusted Session/profile state."""
        if not isinstance(call, ProviderToolCall):
            raise ProviderToolIntentError("call must be a validated ProviderToolCall")
        if not isinstance(session, Mapping):
            raise ProviderToolIntentError("session must be a trusted Session snapshot")
        if getattr(mediator_profile, "role", None) != "mediator":
            raise ProviderToolIntentError("A trusted mediator role profile is required")
        mediator_identity = (
            getattr(mediator_profile, "provider_id", None),
            getattr(mediator_profile, "model_id", None),
            getattr(mediator_profile, "provider_fingerprint", None),
            getattr(mediator_profile, "config_revision", None),
        )
        if any(not isinstance(value, str) or not value.strip() for value in mediator_identity):
            raise ProviderToolIntentError("Trusted mediator identity is incomplete")
        task_manifest = session.get("task_postcondition_manifest")
        if (
            not isinstance(task_manifest, Mapping)
            or task_manifest.get("task_sha256") != task_prompt_sha256
        ):
            raise ProviderToolIntentError("Original Request task digest does not match the admitted Session")
        if (
            getattr(tool_definition, "name", None) != call.tool_name
            or not isinstance(getattr(tool_definition, "schema_version", None), str)
            or not isinstance(getattr(tool_definition, "input_schema", None), Mapping)
        ):
            raise ProviderToolIntentError("Trusted Tool definition does not match the mediator proposal")
        try:
            schema_bytes = json.dumps(
                tool_definition.input_schema,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
            raise ProviderToolIntentError("Trusted Tool schema is not canonical JSON") from exc
        schema_digest = hashlib.sha256(schema_bytes).hexdigest()
        provenance = {
            "origin": "mediator",
            "request_id": session.get("request_id"),
            "session_id": session.get("session_id"),
            "session_revision": session.get("revision"),
            "primary_provider_id": session.get("provider_id"),
            "primary_model_id": session.get("model_id"),
            "primary_provider_fingerprint": session.get("provider_fingerprint"),
            "iteration_id": call.iteration_id,
            "provider_interaction_id": call.provider_interaction_id,
            "task_prompt_sha256": task_prompt_sha256,
            "task_projection_sha256": task_projection_sha256,
            "tool_name": call.tool_name,
            "tool_schema_version": tool_definition.schema_version,
            "tool_schema_sha256": schema_digest,
            "mediator_provider_id": mediator_identity[0],
            "mediator_model_id": mediator_identity[1],
            "mediator_provider_fingerprint": mediator_identity[2],
            "mediator_config_revision": mediator_identity[3],
        }
        intent = cls.from_untrusted({
            "schema_version": PROVIDER_TOOL_INTENT_VERSION,
            "call": call.to_dict(),
            "provenance": provenance,
        })
        intent.assert_matches(
            session,
            expected_task_prompt_sha256=task_prompt_sha256,
            expected_task_projection_sha256=task_projection_sha256,
            expected_tool_schema_version=tool_definition.schema_version,
            expected_tool_schema_sha256=schema_digest,
        )
        if (
            intent.mediator_provider_id,
            intent.mediator_model_id,
            intent.mediator_provider_fingerprint,
            intent.mediator_config_revision,
        ) != mediator_identity:
            raise ProviderToolIntentError("Mediator intent identity does not match the trusted profile")
        if (
            mediator_identity[0] == intent.primary_provider_id
            or mediator_identity[1] == intent.primary_model_id
            and mediator_identity[2] == intent.primary_provider_fingerprint
        ):
            raise ProviderToolIntentError("Mediator identity cannot replace the primary destination")
        return intent

    def to_dict(self) -> dict[str, Any]:
        """Return an isolated, versioned representation of this intent envelope."""
        provenance: dict[str, Any] = {
            "origin": self.origin,
            "request_id": self.request_id,
            "session_id": self.call.session_id,
            "session_revision": self.session_revision,
            "primary_provider_id": self.primary_provider_id,
            "primary_model_id": self.primary_model_id,
            "primary_provider_fingerprint": self.primary_provider_fingerprint,
            "iteration_id": self.call.iteration_id,
            "provider_interaction_id": self.call.provider_interaction_id,
            "task_prompt_sha256": self.task_prompt_sha256,
            "task_projection_sha256": self.task_projection_sha256,
            "tool_name": self.call.tool_name,
            "tool_schema_version": self.tool_schema_version,
            "tool_schema_sha256": self.tool_schema_sha256,
        }
        if self.origin == "mediator":
            provenance.update({
                "mediator_provider_id": self.mediator_provider_id,
                "mediator_model_id": self.mediator_model_id,
                "mediator_provider_fingerprint": self.mediator_provider_fingerprint,
                "mediator_config_revision": self.mediator_config_revision,
            })
        return {
            "schema_version": PROVIDER_TOOL_INTENT_VERSION,
            "call": self.call.to_dict(),
            "provenance": provenance,
        }

    def assert_matches(
        self,
        session: Mapping[str, Any],
        *,
        expected_task_prompt_sha256: str,
        expected_task_projection_sha256: str,
        expected_tool_schema_version: str,
        expected_tool_schema_sha256: str,
    ) -> None:
        """Reject replay/drift against the trusted active Request and Session snapshot."""
        if not isinstance(session, Mapping):
            raise TypeError("session must be a trusted Session mapping")
        expected = {
            "request_id": self.request_id,
            "session_id": self.call.session_id,
            "revision": self.session_revision,
            "provider_id": self.primary_provider_id,
            "model_id": self.primary_model_id,
            "provider_fingerprint": self.primary_provider_fingerprint,
            "active_iteration_id": self.call.iteration_id,
            "active_provider_interaction_id": self.call.provider_interaction_id,
        }
        if any(session.get(key) != value for key, value in expected.items()):
            raise ProviderToolIntentError("Tool intent is stale or bound to another Request/Session")
        task_manifest = session.get("task_postcondition_manifest")
        if (
            not isinstance(task_manifest, Mapping)
            or task_manifest.get("task_sha256") != self.task_prompt_sha256
        ):
            raise ProviderToolIntentError(
                "Original task digest does not match the admitted Session"
            )
        if session.get("active_tool_call_id") is not None:
            raise ProviderToolIntentError("Session already has an active Tool Call")
        if (
            self.task_prompt_sha256 != _digest(expected_task_prompt_sha256, "expected_task_prompt_sha256")
            or self.task_projection_sha256 != _digest(expected_task_projection_sha256, "expected_task_projection_sha256")
            or self.tool_schema_version != expected_tool_schema_version
            or self.tool_schema_sha256 != _digest(expected_tool_schema_sha256, "expected_tool_schema_sha256")
        ):
            raise ProviderToolIntentError("Tool intent task or Tool schema provenance is stale")
