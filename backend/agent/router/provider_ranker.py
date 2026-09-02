from agent.router.provider_registry import (
    get_providers_for_capability,
)


class ProviderRanker:


    def rank(
        self,
        capability: str,
        task: str = "",
    ):

        providers = get_providers_for_capability(
            capability
        )


        ranked = []


        for provider in providers:

            score = self._score(
                provider,
                task,
            )


            ranked.append(
                {
                    "provider": provider,
                    "score": score,
                }
            )


        ranked.sort(
            key=lambda x: x["score"],
            reverse=True,
        )


        return [
            item["provider"]
            for item in ranked
        ]


    def _score(
        self,
        provider,
        task: str,
    ):

        score = 0


        capabilities = provider.capabilities()


        if "coding" in capabilities:
            score += 10


        if "architecture" in capabilities:
            score += 8


        if "research" in capabilities:
            score += 7


        if "search" in capabilities:
            score += 7


        if "ui_design" in capabilities:
            score += 6


        if "debugging" in capabilities:
            score += 5


        name = provider.name.lower()


        task = task.lower()


        if "flutter" in task and name == "chatgpt_web":
            score += 5


        if "search" in task and name == "perplexity_web":
            score += 10


        if "research" in task and name == "gemini_web":
            score += 8


        return score
