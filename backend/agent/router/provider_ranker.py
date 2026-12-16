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


        name = provider.name.lower()

        task = task.lower()


        capabilities = provider.capabilities()



        if "flutter" in task:

            if name == "chatgpt_web":
                score += 20



        if "search" in task:

            if name == "perplexity_web":
                score += 20



        if "research" in task:

            if name == "gemini_web":
                score += 20



        if any(
            word in task
            for word in [
                "code",
                "coding",
                "bug",
                "debug",
                "implementation",
                "architecture",
                "system design",
            ]
        ):

            if "coding" in capabilities:
                score += 10

            if "architecture" in capabilities:
                score += 8



        if any(
            word in task
            for word in [
                "hello",
                "hi",
                "test",
                "simple",
                "say",
            ]
        ):

            if name == "chatgpt_web":
                score += 20



        return score
