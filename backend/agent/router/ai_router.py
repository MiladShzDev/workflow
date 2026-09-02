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


        for provider in ranked:

            if self.health.available(
                provider.name
            ):

                available.append(
                    provider
                )



        if not available:

            return {
                "provider": None,
                "reason": "No available provider",
                "fallback": [],
            }



        primary = available[0]


        return {

            "provider": primary.name,

            "reason": (
                f"Ranked best provider "
                f"for {capability}"
            ),

            "fallback": [
                p.name
                for p in available[1:]
            ],
        }
