import hashlib
import json
import logging
import uuid

import httpx
from fastapi import APIRouter
from pydantic import BaseModel, field_validator

from agent.providers.core.webview_controller import WebViewController
from core.agent_container import container


_logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1/providers",
    tags=["providers"],
)


manager = container.provider_manager
request_manager = container.request_manager
request_worker = container.request_worker


class ControllerRequest(BaseModel):
    controller: str


class PromptRequest(BaseModel):
    prompt: str

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("prompt must be a non-empty string")
        return value


async def flutter_bridge_sender(
    provider: str,
    prompt: str,
    request_id: str,
    interaction_kind: str = "execution",
):
    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                "http://127.0.0.1:9876/send",
                json={
                    "provider": provider,
                    "prompt": prompt,
                    "request_id": request_id,
                    "interaction_kind": interaction_kind,
                },
            )
            data = response.json()
            _logger.info(
                "BRIDGE RESPONSE BOUNDARY provider=%s request=%s kind=%s diagnostics=%s",
                provider,
                request_id,
                interaction_kind,
                _response_boundary_diagnostics(data),
            )

            if not data:
                return {
                    "success": False,
                    "reason": "Empty bridge response",
                    "response": "",
                }

            return data

    except Exception as exc:
        return {
            "success": False,
            "provider": provider,
            "reason": str(exc),
            "response": "",
        }


def _response_boundary_diagnostics(data) -> dict[str, object]:
    """Log response shape only; never log provider response content."""
    response = data.get("response") if isinstance(data, dict) else None
    diagnostics: dict[str, object] = {
        "payload_type": type(data).__name__,
        "response_type": type(response).__name__,
        "response_length": len(response) if isinstance(response, str) else None,
        "json_parseable": False,
        "json_type": None,
        "has_intent_class": False,
        "has_operations": False,
        "response_hash": None,
    }
    if isinstance(response, str):
        diagnostics["response_hash"] = hashlib.sha256(
            response.encode("utf-8")
        ).hexdigest()[:12]
        try:
            parsed = json.loads(response)
        except (TypeError, ValueError, json.JSONDecodeError):
            return diagnostics
        diagnostics["json_parseable"] = True
        diagnostics["json_type"] = type(parsed).__name__
        if isinstance(parsed, dict):
            diagnostics["has_intent_class"] = "intent_class" in parsed
            diagnostics["has_operations"] = "operations" in parsed
    elif isinstance(response, dict):
        diagnostics["json_parseable"] = True
        diagnostics["json_type"] = type(response).__name__
        diagnostics["has_intent_class"] = "intent_class" in response
        diagnostics["has_operations"] = "operations" in response
    return diagnostics
