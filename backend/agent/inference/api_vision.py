"""Typed, allowlisted image-input adapters for configured API providers."""
from __future__ import annotations

import base64
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

import httpx


_VISION_MODELS = {
    "openai_chat_completions": frozenset({
        "gpt-4o", "gpt-4o-mini", "gpt-4.1", "gpt-4.1-mini",
    }),
    "anthropic_messages": frozenset({
        "claude-3-5-sonnet-20241022", "claude-3-5-haiku-20241022",
        "claude-3-7-sonnet-20250219", "claude-sonnet-4-20250514",
        "claude-opus-4-20250514",
    }),
    "gemini_generate_content": frozenset({
        "gemini-1.5-pro", "gemini-1.5-flash", "gemini-2.0-flash",
        "gemini-2.5-pro", "gemini-2.5-flash",
    }),
}


class ApiVisionInferenceError(RuntimeError):
    """A typed API image inference request could not be completed safely."""


def supports_api_vision(protocol: object, model_id: object) -> bool:
    return (
        isinstance(protocol, str)
        and isinstance(model_id, str)
        and model_id in _VISION_MODELS.get(protocol, ())
    )


class ApiVisionInferenceService:
    """Send one Operation-bound image through a known, exact API wire protocol."""

    def __init__(
        self,
        *,
        timeout_seconds: float = 120.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not 1 <= timeout_seconds <= 180:
            raise ValueError("timeout_seconds must be between 1 and 180")
        self.timeout_seconds = timeout_seconds
        self._transport = transport

    async def generate(
        self,
        *,
        protocol: str,
        model_id: str,
        endpoint: str,
        credentials: Mapping[str, str],
        prompt: str,
        image: bytes | None = None,
        media_type: str | None = None,
    ) -> dict[str, str]:
        if not supports_api_vision(protocol, model_id):
            raise ApiVisionInferenceError("api_model_not_allowlisted_for_vision")
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 100_000:
            raise ApiVisionInferenceError("invalid_prompt")
        if (image is None) != (media_type is None):
            raise ApiVisionInferenceError("incomplete_visual_evidence")
        if image is not None and (
            not isinstance(image, bytes) or not 1 <= len(image) <= 4 * 1024 * 1024
        ):
            raise ApiVisionInferenceError("invalid_visual_evidence")
        if media_type is not None and media_type not in {"image/png", "image/jpeg"}:
            raise ApiVisionInferenceError("unsupported_visual_media_type")
        parsed = urlsplit(endpoint) if isinstance(endpoint, str) else None
        if (
            parsed is None
            or parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ApiVisionInferenceError("api_vision_endpoint_invalid")
        if (
            not isinstance(credentials, Mapping)
            or any(
                not isinstance(key, str) or not key or not isinstance(value, str) or not value
                for key, value in credentials.items()
            )
        ):
            raise ApiVisionInferenceError("api_vision_credentials_invalid")

        auth_header = {
            "openai_chat_completions": "authorization",
            "anthropic_messages": "x-api-key",
            "gemini_generate_content": "x-goog-api-key",
        }[protocol]
        credential_values = [
            value for key, value in credentials.items()
            if key.lower() == auth_header
        ]
        if len(credentials) != 1 or len(credential_values) != 1:
            raise ApiVisionInferenceError("api_vision_credentials_invalid")
        header_name = {
            "authorization": "Authorization",
            "x-api-key": "x-api-key",
            "x-goog-api-key": "x-goog-api-key",
        }[auth_header]
        headers = {"Content-Type": "application/json", header_name: credential_values[0]}
        encoded_image = base64.b64encode(image).decode("ascii") if image is not None else None
        if protocol == "openai_chat_completions":
            content: str | list[dict[str, Any]] = prompt
            if encoded_image is not None and media_type is not None:
                content = [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {
                        "url": f"data:{media_type};base64,{encoded_image}",
                    }},
                ]
            payload: dict[str, Any] = {
                "model": model_id,
                "messages": [{
                    "role": "user",
                    "content": content,
                }],
                "stream": False,
            }
        elif protocol == "anthropic_messages":
            headers["anthropic-version"] = "2023-06-01"
            content: str | list[dict[str, Any]] = prompt
            if encoded_image is not None and media_type is not None:
                content = [
                    {"type": "text", "text": prompt},
                    {"type": "image", "source": {
                        "type": "base64", "media_type": media_type,
                        "data": encoded_image,
                    }},
                ]
            payload = {
                "model": model_id,
                "max_tokens": 1024,
                "messages": [{"role": "user", "content": content}],
            }
        elif protocol == "gemini_generate_content":
            if "{model}" not in endpoint:
                raise ApiVisionInferenceError("gemini_endpoint_requires_model_placeholder")
            endpoint = endpoint.replace("{model}", model_id)
            parts: list[dict[str, Any]] = [{"text": prompt}]
            if encoded_image is not None and media_type is not None:
                parts.append({"inline_data": {
                    "mime_type": media_type, "data": encoded_image,
                }})
            payload = {
                "contents": [{"parts": parts}],
                "generationConfig": {"maxOutputTokens": 1024},
            }
        else:
            raise ApiVisionInferenceError("api_vision_protocol_unsupported")

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout_seconds),
                trust_env=False,
                follow_redirects=False,
                transport=self._transport,
            ) as client:
                response = await client.post(endpoint, headers=headers, json=payload)
                response.raise_for_status()
                result = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ApiVisionInferenceError("api_vision_request_failed") from None
        text = _response_text(protocol, result)
        if not text:
            raise ApiVisionInferenceError("api_vision_response_invalid")
        return {"model_id": model_id, "response": text}

    async def generate_text(
        self,
        *,
        protocol: str,
        model_id: str,
        endpoint: str,
        credentials: Mapping[str, str],
        prompt: str,
    ) -> dict[str, str]:
        """Generate Computer Use text without image disclosure."""
        return await self.generate(
            protocol=protocol,
            model_id=model_id,
            endpoint=endpoint,
            credentials=credentials,
            prompt=prompt,
        )


def _response_text(protocol: str, result: object) -> str | None:
    if not isinstance(result, dict):
        return None
    try:
        if protocol == "openai_chat_completions":
            text = result["choices"][0]["message"]["content"]
            if isinstance(text, str):
                return text[:100_000]
            if isinstance(text, list):
                return "".join(
                    item["text"] for item in text
                    if isinstance(item, dict) and isinstance(item.get("text"), str)
                )[:100_000]
        elif protocol == "anthropic_messages":
            content = result["content"]
            if isinstance(content, list):
                return "".join(
                    item["text"] for item in content
                    if isinstance(item, dict)
                    and item.get("type") == "text"
                    and isinstance(item.get("text"), str)
                )[:100_000]
        elif protocol == "gemini_generate_content":
            parts = result["candidates"][0]["content"]["parts"]
            if isinstance(parts, list):
                return "".join(
                    item["text"] for item in parts
                    if isinstance(item, dict) and isinstance(item.get("text"), str)
                )[:100_000]
    except (IndexError, KeyError, TypeError):
        return None
    return None
