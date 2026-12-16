"""Typed Provider transport and response-ingress context for ADR-080 CU-B."""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from agent.computer_use.provider_tool_adapter import (
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_adapter_bindings import (
    ProviderToolAdapterRegistry,
)
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry
from agent.computer_use.provider_tool_response_adapter import (
    ProviderToolResponseContext,
)
from agent.computer_use.provider_tool_response_ingress import (
    ProviderToolResponseAdmission,
    ProviderToolResponseIngress,
)
from agent.computer_use.session_store import ComputerUseSessionStore


class ProviderToolTurnError(ValueError):
    """A Provider turn cannot cross its trusted transport/ingress boundary."""


@dataclass(frozen=True, slots=True, init=False)
class ProviderToolTransportRequest:
    """Immutable snapshot of Provider-facing declarations for one Session."""

    adapter_id: str
    model_id: str
    _tool_declarations_json: bytes
    _response_format_json: bytes | None
    tool_call_mode: str

    def __init__(
        self,
        *,
        adapter_id: str,
        model_id: str,
        tool_declarations: tuple[dict[str, Any], ...],
        tool_call_mode: str = "native",
        response_format: dict[str, Any] | None = None,
    ) -> None:
        if not isinstance(adapter_id, str) or not adapter_id:
            raise ProviderToolTurnError("Provider Tool transport adapter identity is invalid")
        if not isinstance(model_id, str) or not model_id.strip():
            raise ProviderToolTurnError("Provider Tool transport model identity is invalid")
        if tool_call_mode not in ("native", "structured_output"):
            raise ProviderToolTurnError("Provider Tool transport mode is invalid")
        if (
            not isinstance(tool_declarations, tuple)
            or len(tool_declarations) > 64
            or (tool_call_mode == "native" and not tool_declarations)
            or (tool_call_mode == "structured_output" and tool_declarations)
        ):
            raise ProviderToolTurnError(
                "Provider Tool declarations do not match the selected transport mode"
            )
        if tool_call_mode == "structured_output":
            json_schema = (
                response_format.get("json_schema")
                if isinstance(response_format, dict) else None
            )
            schema = (
                json_schema.get("schema")
                if isinstance(json_schema, dict) else None
            )
            if (
                adapter_id != "openai_chat_completions_v1"
                or not isinstance(response_format, dict)
                or set(response_format) != {"type", "json_schema"}
                or response_format.get("type") != "json_schema"
                or not isinstance(json_schema, dict)
                or set(json_schema) != {"name", "strict", "schema"}
                or json_schema.get("name") != "myagent_tool_intent_v1"
                or json_schema.get("strict") is not True
                or not isinstance(schema, dict)
                or schema.get("type") != "object"
                or schema.get("additionalProperties") is not False
                or schema.get("required") != ["intent"]
                or not isinstance(schema.get("properties"), dict)
                or set(schema["properties"]) != {"intent"}
                or not isinstance(schema["properties"].get("intent"), dict)
                or set(schema["properties"]["intent"]) != {"anyOf"}
                or not isinstance(schema["properties"]["intent"].get("anyOf"), list)
                or not schema["properties"]["intent"]["anyOf"]
            ):
                raise ProviderToolTurnError(
                    "Structured-output transport requires the closed OpenAI JSON Schema v1 envelope"
                )
        if tool_call_mode == "native" and response_format is not None:
            raise ProviderToolTurnError("Native Tool transport cannot carry response_format")
        if any(not isinstance(item, dict) for item in tool_declarations):
            raise ProviderToolTurnError("Provider Tool declarations must be objects")

        def validate_json_value(value: Any, depth: int = 0) -> None:
            if depth > 32:
                raise ProviderToolTurnError("Provider Tool declaration nesting is too deep")
            if value is None or isinstance(value, (str, bool, int)):
                return
            if isinstance(value, float):
                if not math.isfinite(value):
                    raise ProviderToolTurnError("Provider Tool declarations contain a non-finite number")
                return
            if isinstance(value, list):
                for item in value:
                    validate_json_value(item, depth + 1)
                return
            if isinstance(value, dict):
                if any(not isinstance(key, str) for key in value):
                    raise ProviderToolTurnError("Provider Tool declaration keys must be strings")
                for item in value.values():
                    validate_json_value(item, depth + 1)
                return
            raise ProviderToolTurnError("Provider Tool declarations must contain JSON values only")

        try:
            for declaration in tool_declarations:
                validate_json_value(declaration)
            if response_format is not None:
                validate_json_value(response_format)
            encoded = json.dumps(
                tool_declarations,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
        except ProviderToolTurnError:
            raise
        except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
            raise ProviderToolTurnError(
                "Provider Tool declarations are not valid canonical JSON"
            ) from exc
        if len(encoded) > 256 * 1024:
            raise ProviderToolTurnError("Provider Tool declarations exceed the transport size limit")

        response_format_encoded = (
            json.dumps(
                response_format, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            ).encode("utf-8")
            if response_format is not None else None
        )
        if (
            response_format_encoded is not None
            and len(encoded) + len(response_format_encoded) > 256 * 1024
        ):
            raise ProviderToolTurnError("Provider Tool transport exceeds the combined size limit")
        object.__setattr__(self, "adapter_id", adapter_id)
        object.__setattr__(self, "model_id", model_id)
        object.__setattr__(self, "_tool_declarations_json", encoded)
        object.__setattr__(self, "_response_format_json", response_format_encoded)
        object.__setattr__(self, "tool_call_mode", tool_call_mode)

    @property
    def tool_declarations(self) -> tuple[dict[str, Any], ...]:
        """Return fresh declaration objects; callers cannot mutate the snapshot."""
        return tuple(json.loads(self._tool_declarations_json))

    @property
    def response_format(self) -> dict[str, Any] | None:
        """Return a defensive copy of the strict structured-output contract."""
        return (
            json.loads(self._response_format_json)
            if self._response_format_json is not None else None
        )

    def to_wire(self) -> dict[str, Any]:
        """Return an isolated JSON-compatible Provider transport envelope."""
        result = {
            "adapter_id": self.adapter_id,
            "model_id": self.model_id,
            "tool_call_mode": self.tool_call_mode,
            "tool_declarations": list(self.tool_declarations),
        }
        if self._response_format_json is not None:
            result["response_format"] = self.response_format
        return result

class ProviderToolTurnContext:
    """Bind request projection and response admission to one active Provider turn."""
    def __init__(
        self, *, capabilities: SessionBoundProviderToolCapabilities,
        response_context: ProviderToolResponseContext,
        task_prompt_sha256: str,
        session_store: ComputerUseSessionStore,
        adapter_registry: ProviderToolAdapterRegistry,
        schema_registry: ProviderToolSchemaRegistry,
        response_ingress: ProviderToolResponseIngress,
    ) -> None:
        if not isinstance(capabilities, SessionBoundProviderToolCapabilities):
            raise TypeError("capabilities must be SessionBoundProviderToolCapabilities")
        if not isinstance(response_context, ProviderToolResponseContext):
            raise TypeError("response_context must be ProviderToolResponseContext")
        if (
            not isinstance(task_prompt_sha256, str)
            or len(task_prompt_sha256) != 64
            or any(char not in "0123456789abcdef" for char in task_prompt_sha256)
        ):
            raise ProviderToolTurnError("Original Request task digest is invalid")
        if not isinstance(session_store, ComputerUseSessionStore):
            raise TypeError("session_store must be a ComputerUseSessionStore")
        if not isinstance(adapter_registry, ProviderToolAdapterRegistry):
            raise TypeError("adapter_registry must be a ProviderToolAdapterRegistry")
        if not isinstance(schema_registry, ProviderToolSchemaRegistry):
            raise TypeError("schema_registry must be a ProviderToolSchemaRegistry")
        if not isinstance(response_ingress, ProviderToolResponseIngress):
            raise TypeError("response_ingress must be a ProviderToolResponseIngress")
        if response_context.session_id != capabilities.session_id or response_ingress.adapter_id != capabilities.adapter_id:
            raise ProviderToolTurnError("Provider Tool turn correlation or decoder binding mismatch")
        self._capabilities = capabilities
        self._response_context = response_context
        self._task_prompt_sha256 = task_prompt_sha256
        self._task_projection_sha256 = None
        self._session_store = session_store
        self._adapter_registry = adapter_registry
        self._schema_registry = schema_registry
        self._response_ingress = response_ingress

    @property
    def adapter_id(self) -> str:
        return self._capabilities.adapter_id

    @property
    def provider_id(self) -> str:
        """Return the exact Provider destination bound to this turn lease."""
        return self._capabilities.provider_id

    def _current_session(self) -> dict[str, Any]:
        try:
            session = self._session_store.get(self._capabilities.session_id)
        except (OSError, ValueError) as exc:
            raise ProviderToolTurnError("Provider Tool Session is unavailable") from exc
        if not isinstance(session, dict):
            raise ProviderToolTurnError("Provider Tool Session does not exist")
        try:
            self._capabilities.assert_current_session(session)
        except ValueError as exc:
            raise ProviderToolTurnError("Provider Tool capability lease is stale") from exc
        task_manifest = session.get("task_postcondition_manifest")
        if (
            not isinstance(task_manifest, dict)
            or task_manifest.get("task_sha256") != self._task_prompt_sha256
        ):
            raise ProviderToolTurnError("Original Request task digest no longer matches the Session")
        if (
            session.get("active_iteration_id") != self._response_context.iteration_id
            or session.get("active_provider_interaction_id") != self._response_context.provider_interaction_id
            or session.get("active_tool_call_id") is not None
        ):
            raise ProviderToolTurnError("Provider Tool turn correlation is no longer active")
        return session

    def bind_provider_prompt(self, provider_prompt: str) -> None:
        """Bind the exact prompt projection before the single Provider dispatch."""
        if not isinstance(provider_prompt, str) or not provider_prompt:
            raise ProviderToolTurnError("Provider task projection is invalid")
        try:
            digest = hashlib.sha256(provider_prompt.encode("utf-8")).hexdigest()
        except UnicodeError as exc:
            raise ProviderToolTurnError("Provider task projection is not valid UTF-8") from exc
        if self._task_projection_sha256 is not None and self._task_projection_sha256 != digest:
            raise ProviderToolTurnError("Provider task projection cannot change within an interaction")
        self._task_projection_sha256 = digest

    def build_transport_request(self) -> ProviderToolTransportRequest:
        self._current_session()
        try:
            binding = self._adapter_registry.resolve_for_capabilities(self._capabilities)
            if self._capabilities.tool_call_mode == "structured_output":
                from agent.computer_use.provider_tool_response_adapter import (
                    OpenAIStructuredOutputToolResponseAdapter,
                )
                response_format = OpenAIStructuredOutputToolResponseAdapter(
                    self._schema_registry,
                    allowed_tool_names=self._capabilities.negotiated.advertised_tool_names,
                ).build_response_format(capabilities=self._capabilities)
                declarations = ()
            else:
                response_format = None
                declarations = binding.request_adapter.build_tool_declarations(
                    capabilities=self._capabilities, registry=self._schema_registry,
                )
        except (TypeError, ValueError) as exc:
            raise ProviderToolTurnError("Provider Tool request projection failed closed") from exc
        if self._capabilities.tool_call_mode == "native" and not declarations:
            raise ProviderToolTurnError("No Provider Tools were negotiated for this Session")
        return ProviderToolTransportRequest(
            adapter_id=binding.adapter_id,
            model_id=self._capabilities.model_id,
            tool_declarations=tuple(deepcopy(item) for item in declarations),
            tool_call_mode=self._capabilities.tool_call_mode,
            response_format=response_format,
        )

    def admit_response(self, response: Mapping[str, Any]) -> ProviderToolResponseAdmission | None:
        if not isinstance(response, Mapping):
            raise ProviderToolTurnError("Provider Tool response must be a JSON object")
        session = self._current_session()
        if self._task_projection_sha256 is None:
            raise ProviderToolTurnError("Provider task projection was not bound before response ingress")
        try:
            return self._response_ingress.admit_response(
                response=response,
                context=self._response_context,
                capabilities=self._capabilities,
                session_snapshot=session,
                task_prompt_sha256=self._task_prompt_sha256,
                task_projection_sha256=self._task_projection_sha256,
                schema_registry=self._schema_registry,
            )
        except (TypeError, ValueError, RuntimeError) as exc:
            raise ProviderToolTurnError("Provider Tool response admission failed closed") from exc
