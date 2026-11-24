"""Bounded OpenAI-compatible HTTP inference protocol adapter."""
from __future__ import annotations

import ipaddress
import json
import re
from urllib.parse import urlsplit

import httpx


class OpenAIProtocolError(RuntimeError):
    """The OpenAI-compatible inference endpoint violated its protocol or policy."""


_MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
_MAX_RESPONSE_BYTES = 4 * 1024 * 1024


def _validate_origin(value: str) -> str:
    if not isinstance(value, str) or len(value) > 512:
        raise OpenAIProtocolError("inference_endpoint_invalid")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise OpenAIProtocolError("inference_endpoint_invalid") from exc
    if (
        parsed.scheme not in ("https", "http")
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or port is not None and not 1 <= port <= 65535
    ):
        raise OpenAIProtocolError("inference_endpoint_invalid")
    host = parsed.hostname.lower()
    if parsed.scheme == "http":
        try:
            loopback = ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = host == "localhost"
        if not loopback:
            raise OpenAIProtocolError("inference_http_requires_loopback")
    rendered_host = f"[{host}]" if ":" in host else host
    default_port = 443 if parsed.scheme == "https" else 80
    suffix = f":{port}" if port is not None and port != default_port else ""
    return f"{parsed.scheme}://{rendered_host}{suffix}"


class OpenAICompatibleInferenceAdapter:
    """Calls only explicitly allowlisted origins; redirects and ambient proxies are disabled."""

    def __init__(
        self,
        *,
        allowed_origins: tuple[str, ...],
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not isinstance(allowed_origins, tuple) or not 1 <= len(allowed_origins) <= 32:
            raise OpenAIProtocolError("inference_origin_allowlist_invalid")
        normalized = tuple(sorted({_validate_origin(item) for item in allowed_origins}))
        if len(normalized) != len(allowed_origins):
            raise OpenAIProtocolError("inference_origin_allowlist_duplicate")
        self._allowed_origins = frozenset(normalized)
        self._transport = transport

    async def generate(
        self,
        *,
        endpoint_origin: str,
        model: str,
        prompt: str,
        max_tokens: int = 512,
        timeout_seconds: float = 30,
    ) -> str:
        origin = _validate_origin(endpoint_origin)
        if origin not in self._allowed_origins:
            raise OpenAIProtocolError("inference_endpoint_not_allowed")
        if not isinstance(model, str) or not _MODEL_ID.fullmatch(model):
            raise OpenAIProtocolError("inference_model_id_invalid")
        if not isinstance(prompt, str) or not prompt or len(prompt.encode("utf-8")) > 256 * 1024:
            raise OpenAIProtocolError("inference_prompt_invalid")
        if (
            isinstance(max_tokens, bool)
            or not isinstance(max_tokens, int)
            or not 1 <= max_tokens <= 32768
        ):
            raise OpenAIProtocolError("inference_token_limit_invalid")
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 1 <= timeout_seconds <= 120
        ):
            raise OpenAIProtocolError("inference_timeout_invalid")

        request = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "stream": False,
        }
        timeout = httpx.Timeout(float(timeout_seconds))
        try:
            async with (
                httpx.AsyncClient(
                    timeout=timeout,
                    follow_redirects=False,
                    trust_env=False,
                    transport=self._transport,
                ) as client,
                client.stream(
                    "POST",
                    f"{origin}/v1/chat/completions",
                    json=request,
                    headers={"accept": "application/json", "content-type": "application/json"},
                ) as response,
            ):
                response.raise_for_status()
                content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                if content_type != "application/json":
                    raise OpenAIProtocolError("inference_response_content_type_invalid")
                chunks = bytearray()
                async for chunk in response.aiter_bytes():
                    chunks.extend(chunk)
                    if len(chunks) > _MAX_RESPONSE_BYTES:
                        raise OpenAIProtocolError("inference_response_too_large")
        except OpenAIProtocolError:
            raise
        except httpx.HTTPError as exc:
            raise OpenAIProtocolError("inference_endpoint_request_failed") from exc

        try:
            document = json.loads(chunks.decode("utf-8"))
            choices = document["choices"]
            content = choices[0]["message"]["content"]
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            raise OpenAIProtocolError("inference_response_schema_invalid") from exc
        if not isinstance(content, str):
            raise OpenAIProtocolError("inference_response_content_invalid")
        return content
