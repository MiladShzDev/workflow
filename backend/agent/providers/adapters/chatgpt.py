from __future__ import annotations

from typing import Any

from agent.providers.core.base_provider import BaseAIProvider
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition


class ChatGPTRuntimeAdapter(BaseAIProvider):
    """Dedicated ChatGPT Web runtime adapter.

    This adapter owns the ChatGPT provider identity and capability boundary while
    delegating transport/session mechanics to the existing provider lifecycle.
    It does not claim operational readiness without a real WebView smoke result.
    """

    PROVIDER_ID = "chatgpt_web"

    def __init__(
        self,
        definition: ProviderDefinition,
        profile: CapabilityProfile,
    ) -> None:
        if definition.id != self.PROVIDER_ID:
            raise ValueError("ChatGPT adapter requires chatgpt_web definition")
        if profile.provider_id != self.PROVIDER_ID:
            raise ValueError("ChatGPT profile must target chatgpt_web")
        super().__init__(self.PROVIDER_ID)
        self.definition = definition
        self._profile = profile

    @property
    def profile(self) -> CapabilityProfile:
        return self._profile

    def capabilities(self) -> list[str]:
        return list(self._profile.capabilities)

    def status(self) -> dict[str, Any]:
        status = super().status()
        status["capabilities"] = self.capabilities()
        status["profile_evidence_count"] = self._profile.evidence_count
        return status
