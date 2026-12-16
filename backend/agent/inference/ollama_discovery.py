"""Read-only discovery of models already installed in a local Ollama service.

No model pulls, generation requests, or runtime installation are performed here.
"""
from __future__ import annotations

import ipaddress
import os
from urllib.parse import urlsplit

import httpx

from agent.inference.model_sources import (
    ModelSourceKind,
    ModelSourceReference,
    ModelSourceValidationError,
    ModelTrustTier,
    validate_ollama_model_name,
)


class OllamaDiscoveryError(RuntimeError):
    """Ollama is unavailable or returned an invalid model-list response."""


def validate_ollama_base_url(value: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise ModelSourceValidationError("Ollama base URL must be non-empty text")
    normalized = value.strip().rstrip("/")
    parsed = urlsplit(normalized)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ModelSourceValidationError("Ollama base URL must be an HTTP(S) URL")
    if parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment:
        raise ModelSourceValidationError("Ollama base URL cannot contain credentials, query, or fragment")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ModelSourceValidationError("Ollama base URL has an invalid port") from exc
    if port is None:
        port = 443 if parsed.scheme == "https" else 80

    hostname = parsed.hostname.lower()
    loopback = hostname == "localhost"
    address = None
    try:
        address = ipaddress.ip_address(hostname)
        loopback = loopback or address.is_loopback
    except ValueError:
        pass
    if not loopback:
        raise ModelSourceValidationError("Ollama endpoint must use a loopback host")
    if parsed.path not in {"", "/"}:
        raise ModelSourceValidationError("Ollama base URL cannot include a path")
    # IPv6 literals must remain bracketed when rendered into an authority.
    authority_host = f"[{hostname}]" if address is not None and address.version == 6 else hostname
    return f"{parsed.scheme}://{authority_host}:{port}"


class OllamaDiscoveryService:
    """List locally installed Ollama models without initiating acquisition or inference."""

    def __init__(self, base_url: str | None = None, *, timeout_seconds: float = 3.0):
        raw_url = base_url if base_url is not None else os.environ.get(
            "MYAGENT_OLLAMA_BASE_URL", "http://127.0.0.1:11434"
        )
        self.base_url = validate_ollama_base_url(raw_url)
        if not 0.1 <= timeout_seconds <= 15:
            raise ValueError("timeout_seconds must be between 0.1 and 15 seconds")
        self.timeout_seconds = timeout_seconds

    async def list_models(self) -> list[dict[str, object]]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds, trust_env=False) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise OllamaDiscoveryError("Local Ollama model discovery failed") from exc

        if not isinstance(payload, dict) or not isinstance(payload.get("models"), list):
            raise OllamaDiscoveryError("Ollama returned an invalid model-list response")

        result: list[dict[str, object]] = []
        seen: set[str] = set()
        for item in payload["models"]:
            if not isinstance(item, dict):
                raise OllamaDiscoveryError("Ollama returned an invalid model entry")
            raw_name = item.get("name") or item.get("model")
            try:
                name = validate_ollama_model_name(raw_name)
            except ModelSourceValidationError as exc:
                raise OllamaDiscoveryError("Ollama returned an invalid model identifier") from exc
            if name in seen:
                raise OllamaDiscoveryError("Ollama returned duplicate model identifiers")
            seen.add(name)
            size = item.get("size")
            if size is not None and (isinstance(size, bool) or not isinstance(size, int) or size < 0):
                raise OllamaDiscoveryError("Ollama returned an invalid model size")
            digest = item.get("digest")
            if digest is not None and not isinstance(digest, str):
                raise OllamaDiscoveryError("Ollama returned an invalid model digest")
            details = item.get("details")
            if details is not None and not isinstance(details, dict):
                raise OllamaDiscoveryError("Ollama returned invalid model details")

            source = ModelSourceReference(
                source_kind=ModelSourceKind.OLLAMA,
                trust_tier=ModelTrustTier.USER_SUPPLIED,
                model_id=name,
            )
            result.append({
                "model_id": source.model_id,
                "source_kind": source.source_kind.value,
                "trust_tier": source.trust_tier.value,
                "size_bytes": size,
                "digest": digest,
                "modified_at": item.get("modified_at") if isinstance(item.get("modified_at"), str) else None,
                "details": details or {},
                "download_started": False,
                "generation_enabled": False,
            })
        return result
