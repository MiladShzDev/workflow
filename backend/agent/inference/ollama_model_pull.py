"""Explicit model acquisition through an already-running loopback Ollama service.

This does not install or launch Ollama. It only asks the local Ollama daemon to
pull a validated model identifier after explicit user consent.
"""
from __future__ import annotations

from typing import Any

import httpx

from agent.inference.model_sources import (
    ModelSourceValidationError,
    validate_ollama_model_name,
)
from agent.inference.ollama_discovery import validate_ollama_base_url


class OllamaModelPullError(RuntimeError):
    """A requested model could not be pulled by the local Ollama daemon."""


class OllamaModelPullService:
    def __init__(self, base_url: str | None = None, *, timeout_seconds: float = 1800.0):
        import os

        raw_url = base_url if base_url is not None else os.environ.get(
            "MYAGENT_OLLAMA_BASE_URL", "http://127.0.0.1:11434"
        )
        self.base_url = validate_ollama_base_url(raw_url)
        if not 1 <= timeout_seconds <= 3600:
            raise ValueError("timeout_seconds must be between 1 and 3600 seconds")
        self.timeout_seconds = timeout_seconds

    async def pull(self, *, model: str, consent_granted: bool) -> dict[str, Any]:
        if consent_granted is not True:
            raise OllamaModelPullError("explicit_download_consent_required")
        try:
            model = validate_ollama_model_name(model)
        except ModelSourceValidationError as exc:
            raise OllamaModelPullError("invalid_model_identifier") from exc

        try:
            timeout = httpx.Timeout(self.timeout_seconds, connect=5.0)
            async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
                response = await client.post(
                    f"{self.base_url}/api/pull",
                    json={"model": model, "stream": False},
                )
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException as exc:
            raise OllamaModelPullError("ollama_model_pull_timeout") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise OllamaModelPullError("ollama_model_pull_unavailable_or_failed") from exc

        if not isinstance(payload, dict) or payload.get("status") != "success":
            raise OllamaModelPullError("ollama_model_pull_response_invalid")
        return {
            "status": "completed",
            "model_id": model,
            "source_kind": "ollama",
            "download_started": True,
            "model_available": True,
            "generation_enabled": False,
        }
