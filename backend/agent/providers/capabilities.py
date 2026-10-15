from types import MappingProxyType
from typing import Mapping

from agent.providers.models import ProviderDefinition, ProviderType


TEXT_GENERATION_CAPABILITY = "text-generation"
TEXT_MODALITY = "text"

# Catalog capability IDs are not always identical to task-router domain IDs.
# Keep the provider's declared metadata intact and normalize only for matching.
CAPABILITY_ALIASES = MappingProxyType({
    "code-generation": "coding",
})


def canonical_capability(capability: str) -> str:
    return CAPABILITY_ALIASES.get(capability, capability)


def matching_capability_confidence(
    specialization_confidence: Mapping[str, float],
    required_capability: str,
) -> float:
    canonical_required = canonical_capability(required_capability)
    return max(
        (
            confidence
            for capability, confidence in specialization_confidence.items()
            if canonical_capability(capability) == canonical_required
        ),
        default=0.0,
    )

# All currently supported runtime adapters expose the same text prompt/response
# contract through BaseAIProvider.send(message: str, request_id: str) -> str.
TEXT_PROVIDER_TYPES = frozenset({
    ProviderType.WEB,
    ProviderType.API,
    ProviderType.LOCAL,
    ProviderType.CUSTOM,
})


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


def bootstrap_capabilities(definition: ProviderDefinition) -> tuple[str, ...]:
    """Return declared capabilities plus the runtime text baseline.

    Dynamic providers are currently text request/response adapters. The
    baseline is therefore a runtime contract, not a provider-name heuristic.
    Provider-specific declared capabilities remain the specialization signal.
    """
    capabilities = set(definition.capabilities)
    if definition.provider_type in TEXT_PROVIDER_TYPES:
        capabilities.add(TEXT_GENERATION_CAPABILITY)
    return tuple(sorted(capabilities))
