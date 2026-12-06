"""Canonical ADR-080 Provider capability policy.

Tool transport eligibility is protocol-scoped, not tied to individual model IDs.
The selected model remains bound to its exact Provider/Session identity. This
matrix does not grant Tool execution, Action authorization, or Workspace access.
"""
from __future__ import annotations

from types import MappingProxyType



API_VISION_PROTOCOLS = frozenset({
    "openai_chat_completions",
    "anthropic_messages",
    "gemini_generate_content",
})

_TOOL_ADAPTERS_BY_PROVIDER_TYPE = MappingProxyType({
    "api": frozenset({
        "openai_chat_completions_v1",
        "anthropic_messages_v1",
        "gemini_generate_content_v1",
    }),
    "local": frozenset({"ollama_chat_v1", "openai_chat_completions_v1"}),
    "web": frozenset(),
    "custom": frozenset(),
})

_TOOL_ADAPTER_BY_PROTOCOL = MappingProxyType({
    ("api", "openai_chat_completions"): "openai_chat_completions_v1",
    ("api", "anthropic_messages"): "anthropic_messages_v1",
    ("api", "gemini_generate_content"): "gemini_generate_content_v1",
    ("local", "ollama_chat_v1"): "ollama_chat_v1",
    ("local", "llama_cpp_chat_completions"): "openai_chat_completions_v1",
})


def tool_adapter_for_provider(provider_type: object, protocol: object) -> str | None:
    """Resolve a reviewed Tool adapter from Provider class and wire protocol."""
    if not isinstance(provider_type, str) or not isinstance(protocol, str):
        return None
    return _TOOL_ADAPTER_BY_PROTOCOL.get((provider_type, protocol))


def supports_tool_adapter(provider_type: object, adapter_id: object) -> bool:
    """Return whether this Provider class may use this exact reviewed Tool pair."""
    if not isinstance(provider_type, str):
        return False
    if not isinstance(adapter_id, str) or not adapter_id:
        return False
    return adapter_id in _TOOL_ADAPTERS_BY_PROVIDER_TYPE.get(provider_type, ())


def vision_mode(provider_type: object, protocol: object, model_id: object) -> str:
    """Return the CU Vision mode for a selected model and typed protocol.

    API model eligibility is based on the configured, implemented wire protocol;
    the Provider's declared Vision specialty is checked at the API boundary.
    Model names are not hard-coded. Local Ollama still requires a live capability
    probe before every image-bearing request. Local GGUF and WebView remain
    outside the current Backend Computer Use transport.
    """
    if not isinstance(model_id, str) or not model_id.strip():
        return "unsupported"
    if provider_type == "api" and protocol in API_VISION_PROTOCOLS:
        return "protocol_supported"
    if provider_type == "local" and protocol == "ollama_chat_v1":
        return "live_probe"
    return "unsupported"


def supports_api_vision(protocol: object, model_id: object) -> bool:
    return vision_mode("api", protocol, model_id) == "protocol_supported"
