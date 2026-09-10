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
            if not self.health.available(
                provider.name
            ):
                unavailable.append(provider)
                continue

            status = provider.status()

            if status.get(
                "connected",
                False,
            ):
                available.append(provider)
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
            "unavailable": [
                provider.name
                for provider in unavailable
            ],
        }

    def mark_rate_limit(
        self,
        provider: str,
        minutes: int | None = None,
    ):
        self.health.mark_rate_limit(
            provider,
            minutes,
        )

    def mark_error(
        self,
        provider: str,
    ):
        self.health.mark_error(
            provider,
        )

    def clear_health(
        self,
        provider: str,
    ):
        self.health.clear(
            provider,
        )

    def provider_health(
        self,
        provider: str,
    ):
        return self.health.status(
            provider,
        )
