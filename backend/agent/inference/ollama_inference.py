"""Explicit prompt execution against an already-running loopback Ollama service.

This adapter never pulls models, invokes a shell, or connects to non-loopback hosts.
"""
from __future__ import annotations

import base64
import json
import os
from collections.abc import Callable
from typing import Any

import httpx

from agent.inference.model_sources import (
    ModelSourceValidationError,
    validate_ollama_model_name,
)
from agent.inference.ollama_discovery import validate_ollama_base_url
from agent.provider_capability_matrix import vision_mode


class OllamaInferenceError(RuntimeError):
    """A local Ollama prompt could not be completed safely."""


_MAX_RESPONSE_BYTES = 8 * 1024 * 1024


async def _read_bounded_response(response: httpx.Response) -> bytes:
    body = bytearray()
    async for chunk in response.aiter_bytes():
        if len(body) + len(chunk) > _MAX_RESPONSE_BYTES:
            raise OllamaInferenceError("response_too_large")
        body.extend(chunk)
    return bytes(body)


class OllamaInferenceService:
    def __init__(self, base_url: str | None = None, *, timeout_seconds: float = 120.0):
        raw_url = base_url if base_url is not None else os.environ.get(
            "MYAGENT_OLLAMA_BASE_URL", "http://127.0.0.1:11434"
        )
        self.base_url = validate_ollama_base_url(raw_url)
        if not 0.1 <= timeout_seconds <= 600:
            raise ValueError("timeout_seconds must be between 0.1 and 600 seconds")
        self.timeout_seconds = timeout_seconds

    async def generate(
        self,
        *,
        model: str,
        prompt: str,
        image: bytes | None = None,
        before_image_send: Callable[[], None] | None = None,
        options: dict[str, int] | None = None,
    ) -> dict[str, Any]:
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
        if image is not None and (
            not isinstance(image, bytes) or not 1 <= len(image) <= 4 * 1024 * 1024
        ):
            raise OllamaInferenceError("invalid_visual_evidence")
        if image is not None and not callable(before_image_send):
            raise OllamaInferenceError("image_dispatch_authorization_required")
        if image is not None and vision_mode("local", "ollama_chat_v1", model) != "live_probe":
            raise OllamaInferenceError("model_not_vision_capable")

        if options is None:
            options = {}
        if (
            not isinstance(options, dict)
            or set(options) - {"num_predict", "num_ctx"}
            or any(type(value) is not int for value in options.values())
            or (
                "num_predict" in options
                and not 1 <= options["num_predict"] <= 8192
            )
            or (
                "num_ctx" in options
                and not 128 <= options["num_ctx"] <= 131072
            )
        ):
            raise OllamaInferenceError("invalid_generation_options")
        payload: dict[str, Any] = {"model": model, "prompt": prompt, "stream": False}
        if options:
            payload["options"] = options
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout_seconds), trust_env=False
            ) as client:
                if image is not None:
                    async with client.stream(
                        "POST", f"{self.base_url}/api/show", json={"model": model}
                    ) as capability_response:
                        capability_response.raise_for_status()
                        capability_body = await _read_bounded_response(
                            capability_response
                        )
                    capability = json.loads(capability_body)
                    capabilities = (
                        capability.get("capabilities")
                        if isinstance(capability, dict) else None
                    )
                    if not isinstance(capabilities, list) or "vision" not in capabilities:
                        raise OllamaInferenceError("model_not_vision_capable")
                    payload["images"] = [base64.b64encode(image).decode("ascii")]
                    # Recheck the caller's Operation or Request authorization after
                    # capability discovery, immediately before image-bearing POST.
                    before_image_send()
                async with client.stream(
                    "POST", f"{self.base_url}/api/generate", json=payload
                ) as response:
                    response.raise_for_status()
                    response_body = await _read_bounded_response(response)
                result = json.loads(response_body)
        except httpx.TimeoutException as exc:
            raise OllamaInferenceError("inference_timeout") from exc
        except OllamaInferenceError:
            raise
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
