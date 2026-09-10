from types import MappingProxyType


_PROVIDER_CAPABILITIES = {
    "chatgpt_web": frozenset({
        "coding",
        "architecture",
        "reasoning",
        "ui_design",
    }),
    "claude_web": frozenset({
        "architecture",
        "reasoning",
        "coding",
        "research",
    }),
    "gemini_web": frozenset({
        "reasoning",
        "research",
        "search",
        "multimodal",
        "architecture",
    }),
    "copilot_web": frozenset({
        "coding",
        "code_review",
        "debugging",
        "repository_analysis",
    }),
    "perplexity_web": frozenset({
        "search",
        "research",
        "fact_checking",
        "web_analysis",
    }),
}

PROVIDER_CAPABILITIES = MappingProxyType(
    _PROVIDER_CAPABILITIES
)


def get_capabilities(provider_name: str) -> list[str]:
    return sorted(
        PROVIDER_CAPABILITIES.get(
            provider_name,
            frozenset(),
        )
    )


def has_capability(
    provider_name: str,
    capability: str,
) -> bool:
    return capability in PROVIDER_CAPABILITIES.get(
        provider_name,
        frozenset(),
    )


def providers_for_capability(
    capability: str,
) -> list[str]:
    return [
        provider_name
        for provider_name, capabilities in PROVIDER_CAPABILITIES.items()
        if capability in capabilities
    ]
