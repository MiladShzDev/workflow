from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit, urlunsplit

import httpx

from agent.providers.core.base_provider import BaseAIProvider
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.models import ProviderDefinition
from agent.computer_use.provider_tool_turn import ProviderToolTransportRequest
from agent.provider_capability_matrix import tool_adapter_for_provider


class DynamicHTTPProvider(BaseAIProvider):
    """Declarative HTTP runtime for API/local providers and trusted custom HTTP manifests."""

    def __init__(
        self,
        definition: ProviderDefinition,
        credential_resolver: ProviderCredentialResolver | None = None,
    ) -> None:
        if definition.endpoint is None:
            raise ValueError("HTTP provider requires an endpoint")
        super().__init__(definition.id)
        self.definition = definition
        self._credential_resolver = credential_resolver
        self._validate_configuration()

    def capabilities(self) -> list[str]:
        return list(self.definition.capabilities)

    def _ollama_tool_endpoint(self, configuration: Any) -> str:
        """Resolve the same-origin Ollama /api/chat endpoint for Tool calls."""
        base_url = self.definition.endpoint
        base = urlsplit(base_url)
        if (
            base.scheme not in {"http", "https"}
            or not base.hostname
            or base.username is not None
            or base.password is not None
            or base.query
            or base.fragment
        ):
            raise ValueError("Ollama Tool transport requires a clean HTTP(S) Provider endpoint")
        base_path = base.path.rstrip("/")
        if base_path.endswith("/api/generate"):
            expected_path = base_path[:-len("/api/generate")] + "/api/chat"
        elif base_path.endswith("/api/chat"):
            expected_path = base_path
        else:
            raise ValueError("Ollama Tool transport requires an /api/generate or /api/chat endpoint")
        configured = configuration.get("computer_use_tool_endpoint")
        if configured is None:
            candidate = base._replace(path=expected_path)
        else:
            if not isinstance(configured, str) or not configured.strip():
                raise ValueError("computer_use_tool_endpoint must be a non-empty URL")
            candidate = urlsplit(configured)
            if (
                candidate.scheme != base.scheme
                or candidate.netloc != base.netloc
                or candidate.path.rstrip("/") != expected_path
                or candidate.query
                or candidate.fragment
                or candidate.username is not None
                or candidate.password is not None
            ):
                raise ValueError("Ollama Tool endpoint must be the same-origin /api/chat path")
        return urlunsplit(candidate)


    def status(self) -> dict[str, Any]:
        base = super().status()
        base["connected"] = self.definition.enabled and self.definition.endpoint is not None
        return base

    async def send(
        self,
        message: str,
        request_id: str,
        *,
        interaction_kind: str = "execution",
        computer_use_tool_request: ProviderToolTransportRequest | None = None,
    ) -> Any:
        if not isinstance(message, str):
            raise ValueError("message must be a string")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string")

        headers = {"Content-Type": "application/json"}
        if self._credential_resolver is not None and self.definition.secret_refs:
            credentials = self._credential_resolver.resolve(self.definition)
            for logical_name, value in credentials.values.items():
                headers[logical_name] = value

        configuration = self.definition.configuration
        endpoint = self.definition.endpoint
        prompt_field = str(configuration.get("prompt_field", "prompt"))
        request_id_field = str(configuration.get("request_id_field", "request_id"))
        body: dict[str, Any] = {}
        static_body = configuration.get("body")
        if static_body is not None:
            if not isinstance(static_body, dict):
                raise ValueError("configuration.body must be an object")
            body.update(static_body)
        if computer_use_tool_request is None:
            body[prompt_field] = message
            body[request_id_field] = request_id
        else:
            if not isinstance(computer_use_tool_request, ProviderToolTransportRequest):
                raise TypeError("computer_use_tool_request must be a ProviderToolTransportRequest")
            protocol = configuration.get("protocol") or configuration.get("vision_protocol")
            if (
                str(self.definition.provider_type) == "local"
                and configuration.get("model_kind") not in (None, "ollama")
            ):
                raise ValueError("Local Computer Use Tool transport currently supports Ollama only")
            if (
                str(self.definition.provider_type) == "local"
                and protocol is None
                and configuration.get("model_kind") == "ollama"
            ):
                protocol = "ollama_chat_v1"
            protocol_adapter = tool_adapter_for_provider(
                self.definition.provider_type,
                protocol,
            )
            configured_adapter = configuration.get("computer_use_tool_adapter")
            if (
                protocol_adapter != computer_use_tool_request.adapter_id
                or configured_adapter not in (None, computer_use_tool_request.adapter_id)
            ):
                raise ValueError("Provider Tool adapter does not match the reviewed wire protocol")
            transport_wire = computer_use_tool_request.to_wire()
            tool_declarations = transport_wire["tool_declarations"]
            adapter_id = computer_use_tool_request.adapter_id
            tool_call_mode = transport_wire["tool_call_mode"]
            if (
                configuration.get("computer_use_tool_mode", "native") != tool_call_mode
                or (tool_call_mode == "structured_output" and adapter_id != "openai_chat_completions_v1")
            ):
                raise ValueError("Provider Tool mode does not match the trusted configured route")
            if adapter_id == "ollama_chat_v1":
                endpoint = self._ollama_tool_endpoint(configuration)
            configured_body_model = body.get("model")
            if configured_body_model is not None:
                if configured_body_model != computer_use_tool_request.model_id:
                    raise ValueError("Provider body model does not match the bound Tool model")
                body.pop("model")
            reserved_fields = {"messages", "tools", "stream", "prompt", "response_format"}
            if adapter_id == "anthropic_messages_v1":
                reserved_fields.add("max_tokens")
            elif adapter_id == "gemini_generate_content_v1":
                reserved_fields.update({"contents", "generationConfig"})
            if (
                reserved_fields.intersection(body)
                or request_id_field in reserved_fields
                or request_id_field in body
            ):
                raise ValueError("Tool-enabled Provider body cannot override protocol-owned fields")
            if adapter_id in {"openai_chat_completions_v1", "ollama_chat_v1"}:
                body.update({
                    "model": computer_use_tool_request.model_id,
                    "messages": [{"role": "user", "content": message}],
                    "stream": False,
                })
                if tool_call_mode == "structured_output":
                    response_format = transport_wire.get("response_format")
                    if not isinstance(response_format, dict) or tool_declarations:
                        raise ValueError("Structured-output transport contract is invalid")
                    body["response_format"] = response_format
                else:
                    if not tool_declarations or "response_format" in transport_wire:
                        raise ValueError("Native Tool transport contract is invalid")
                    body["tools"] = tool_declarations
                body[request_id_field] = request_id
            elif adapter_id == "anthropic_messages_v1":
                headers["anthropic-version"] = "2023-06-01"
                body.update({
                    "model": computer_use_tool_request.model_id,
                    "max_tokens": 1024,
                    "messages": [{"role": "user", "content": message}],
                    "tools": tool_declarations,
                })
            elif adapter_id == "gemini_generate_content_v1":
                if "{model}" not in self.definition.endpoint:
                    raise ValueError("Gemini Tool endpoint requires a model placeholder")
                endpoint = self.definition.endpoint.replace(
                    "{model}", computer_use_tool_request.model_id
                )
                body.update({
                    "contents": [{"parts": [{"text": message}]}],
                    "tools": [{"function_declarations": tool_declarations}],
                    "generationConfig": {"maxOutputTokens": 1024},
                })
            else:
                raise ValueError("Provider Tool transport adapter is unsupported")

        timeout = float(configuration.get("timeout_seconds", 60.0))
        if timeout <= 0 or timeout > 300:
            raise ValueError("configuration.timeout_seconds must be between 0 and 300")

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                endpoint,
                headers=headers,
                json=body,
            )
            response.raise_for_status()

        try:
            payload = response.json()
        except ValueError:
            if computer_use_tool_request is not None:
                raise ValueError("Tool-enabled Provider response must be a JSON object")
            return {"result": response.text}

        if isinstance(payload, dict):
            return payload
        if computer_use_tool_request is not None:
            raise ValueError("Tool-enabled Provider response must be a JSON object")
        if isinstance(payload, str):
            return {"result": payload}
        return {"result": str(payload)}

    def _validate_configuration(self) -> None:
        configuration = self.definition.configuration
        for field_name in ("prompt_field", "request_id_field"):
            value = configuration.get(field_name)
            if value is not None and (
                not isinstance(value, str) or not value.strip()
            ):
                raise ValueError(f"configuration.{field_name} must be a non-empty string")
        body = configuration.get("body")
        if body is not None and not isinstance(body, dict):
            raise ValueError("configuration.body must be an object")
