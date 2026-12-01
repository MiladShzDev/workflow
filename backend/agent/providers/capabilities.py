from collections.abc import Mapping
from types import MappingProxyType

from agent.providers.models import ProviderDefinition, ProviderType


TEXT_GENERATION_CAPABILITY = "text-generation"
TEXT_MODALITY = "text"

# Catalog capability IDs are not always identical to task-router domain IDs.
# Keep declared metadata intact and normalize only when matching requirements.
CAPABILITY_ALIASES = MappingProxyType({
    "code-generation": "coding",
    "image-generation": "image_generation",
    "image-editing": "image_editing",
    "vision": "image_understanding",
    "image-input": "image_understanding",
    "file-analysis": "file_analysis",
    "web-browsing": "search",
    "deep-research": "research",
    "data-analysis": "data_analysis",
    "code-review": "code_review",
    "repository-analysis": "repository_analysis",
    "fact-checking": "fact_checking",
    "web-analysis": "web_analysis",
    "document-creation": "document_creation",
    "ui-design": "ui_design",
    "multimodal-input": "multimodal",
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


# Curated, code-owned capability profiles for the five cloud WebView providers.
# These are product-level specialization metadata, not runtime capability probes.
# Account, plan, region and rollout restrictions remain provider-side constraints.
_PROVIDER_CAPABILITIES = {
    "chatgpt_web": frozenset({
        "coding", "architecture", "reasoning", "research", "search",
        "ui_design", "multimodal", "image_generation", "image_editing", "image_understanding",
        "file_analysis", "data_analysis", "writing",
    }),
    "claude_web": frozenset({
        "architecture", "reasoning", "coding", "research", "search", "image_understanding",
        "file_analysis", "data_analysis", "document_creation", "writing", "artifacts",
    }),
    "gemini_web": frozenset({
        "reasoning", "research", "search", "multimodal", "architecture",
        "coding", "image_generation", "image_editing", "image_understanding",
        "file_analysis", "data_analysis", "writing", "ui_design",
    }),
    "copilot_web": frozenset({
        "coding", "search", "image_generation", "image_understanding",
        "file_analysis", "data_analysis", "document_creation", "writing",
    }),
    "perplexity_web": frozenset({
        "search", "research", "fact_checking", "web_analysis", "reasoning",
        "file_analysis", "image_generation", "document_creation",
    }),
}

PROVIDER_CAPABILITIES = MappingProxyType(_PROVIDER_CAPABILITIES)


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
    return canonical_capability(capability) in PROVIDER_CAPABILITIES.get(
        provider_name,
        frozenset(),
    )


def providers_for_capability(
    capability: str,
) -> list[str]:
    canonical_required = canonical_capability(capability)
    return [
        provider_name
        for provider_name, capabilities in PROVIDER_CAPABILITIES.items()
        if canonical_required in capabilities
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
