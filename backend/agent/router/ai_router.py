from agent.router.provider_ranker import (
    ProviderRanker,
)

from agent.router.provider_health import (
    ProviderHealth,
)


class AIRouter:

    def __init__(self):
        self.health = ProviderHealth()
        self.ranker = ProviderRanker()

    def select_provider(
        self,
        capability: str,
        task: str = "",
    ):
        ranked = self.ranker.rank(
            capability,
            task,
        )

        available = []
        unavailable = []

        for provider in ranked:
            if self.health.available(provider.name):
                status = provider.status()

                if status.get("connected", False):
                    available.append(provider)
                else:
                    unavailable.append(provider)
            else:
                unavailable.append(provider)

        if not available:
            return {
                "provider": None,
                "reason": "No connected provider available",
                "fallback": [],
            }

        primary = available[0]

        return {
            "provider": primary.name,
            "reason": (
                f"Ranked best connected provider "
                f"for {capability}"
            ),
            "fallback": [
                provider.name
                for provider in available[1:]
            ],
        }
