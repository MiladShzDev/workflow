"""Explicit prompt execution against an already-running loopback Ollama service.

This adapter never pulls models, invokes a shell, or connects to non-loopback hosts.
"""
from __future__ import annotations

import base64
import os
from typing import Any

import httpx

from agent.inference.model_sources import (
    ModelSourceValidationError,
    validate_ollama_model_name,
)
from agent.inference.ollama_discovery import validate_ollama_base_url


class OllamaInferenceError(RuntimeError):
    """A local Ollama prompt could not be completed safely."""


class OllamaInferenceService:
    def __init__(self, base_url: str | None = None, *, timeout_seconds: float = 120.0):
        raw_url = base_url if base_url is not None else os.environ.get(
            "MYAGENT_OLLAMA_BASE_URL", "http://127.0.0.1:11434"
        )
        self.base_url = validate_ollama_base_url(raw_url)
        if not 0.1 <= timeout_seconds <= 600:
            raise ValueError("timeout_seconds must be between 0.1 and 600 seconds")
        self.timeout_seconds = timeout_seconds

    async def generate(self, *, model: str, prompt: str, images: list[bytes] | None = None) -> dict[str, Any]:
        try:
            model = validate_ollama_model_name(model)
        except ModelSourceValidationError as exc:
            raise OllamaInferenceError("invalid_model_identifier") from exc
        if not isinstance(prompt, str):
            raise OllamaInferenceError("invalid_prompt")
        prompt = prompt.strip()
        if not prompt or len(prompt) > 100_000 or any(
            ord(char) == 0 for char in prompt
        ):
            raise OllamaInferenceError("invalid_prompt")

        payload = {"model": model, "prompt": prompt, "stream": False}
        if images is not None:
            if not isinstance(images, list) or len(images) > 4:
                raise OllamaInferenceError("invalid_images")
            total_bytes = 0
            encoded_images = []
            for image in images:
                if not isinstance(image, bytes) or not image or len(image) > 10 * 1024 * 1024:
                    raise OllamaInferenceError("invalid_images")
                total_bytes += len(image)
                if total_bytes > 20 * 1024 * 1024:
                    raise OllamaInferenceError("invalid_images")
                encoded_images.append(base64.b64encode(image).decode("ascii"))
            if encoded_images:
                payload["images"] = encoded_images
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout_seconds), trust_env=False
            ) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate", json=payload
                )
                response.raise_for_status()
                result = response.json()
        except httpx.TimeoutException as exc:
            raise OllamaInferenceError("inference_timeout") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise OllamaInferenceError("ollama_inference_unavailable") from exc

        if not isinstance(result, dict):
            raise OllamaInferenceError("invalid_ollama_response")
        response_text = result.get("response")
        if not isinstance(response_text, str):
            raise OllamaInferenceError("invalid_ollama_response")
        return {
            "status": "completed",
            "model_id": model,
            "response": response_text,
            "done": result.get("done") is True,
            "total_duration_ns": result.get("total_duration")
            if isinstance(result.get("total_duration"), int)
            else None,
            "generation_enabled": True,
            "runtime_acquisition_enabled": False,
        }
