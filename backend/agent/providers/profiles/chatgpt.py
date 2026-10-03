from __future__ import annotations

from agent.providers.intelligence import (
    CapabilityEvidence,
    CapabilityProfile,
    CapabilityProfileBuilder,
)


CHATGPT_PROVIDER_ID = "chatgpt_web"


def build_chatgpt_profile(
    evidence: tuple[CapabilityEvidence, ...],
    *,
    capability_threshold: float = 0.50,
) -> CapabilityProfile:
    """Build an evidence-backed ChatGPT profile.

    An empty evidence set intentionally produces an empty capability profile;
    legacy static capability mappings are not promoted to operational evidence.
    """

    return CapabilityProfileBuilder().build(
        CHATGPT_PROVIDER_ID,
        evidence,
        capability_threshold=capability_threshold,
    )
