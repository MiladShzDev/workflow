"""Canonical, fail-closed ADR-080 Provider capability matrix.

This matrix describes Computer Use transport capability only. It is deliberately
separate from broad product-specialty metadata and never grants Tool execution,
Action authorization, or Workspace access.
"""
from __future__ import annotations

from types import MappingProxyType

from agent.providers.models import ProviderType


API_VISION_MODEL_ALLOWLIST = MappingProxyType({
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
})

_TOOL_ADAPTERS_BY_PROVIDER_TYPE = MappingProxyType({
    ProviderType.API: frozenset({
        "openai_chat_completions_v1",
        "ollama_chat_v1",
    }),
    ProviderType.LOCAL: frozenset({"ollama_chat_v1"}),
    ProviderType.WEB: frozenset(),
    ProviderType.CUSTOM: frozenset(),
})


def supports_tool_adapter(provider_type: object, adapter_id: object) -> bool:
    """Return whether this Provider class may use this exact reviewed Tool pair."""
    if not isinstance(provider_type, ProviderType):
        return False
    if not isinstance(adapter_id, str) or not adapter_id:
        return False
    return adapter_id in _TOOL_ADAPTERS_BY_PROVIDER_TYPE[provider_type]


def vision_mode(provider_type: object, protocol: object, model_id: object) -> str:
    """Return the CU Vision mode: allowlisted, live_probe, or unsupported.

    API models are exact allowlist entries. Local Ollama requires a live model
    capability probe before each image-bearing request. Local GGUF is text-only
    for Computer Use even though a separate ordinary-Chat GGUF vision service
    exists. WebView remains text-only and has no hidden image channel.
    """
    if not isinstance(model_id, str) or not model_id.strip():
        return "unsupported"
    if provider_type is ProviderType.API:
        if (
            isinstance(protocol, str)
            and model_id in API_VISION_MODEL_ALLOWLIST.get(protocol, ())
        ):
            return "allowlisted"
        return "unsupported"
    if provider_type is ProviderType.LOCAL and protocol == "ollama_chat_v1":
        return "live_probe"
    return "unsupported"


def supports_api_vision(protocol: object, model_id: object) -> bool:
    return vision_mode(ProviderType.API, protocol, model_id) == "allowlisted"
