from agent.providers.core.base_provider import BaseAIProvider


class PerplexityWebProvider(BaseAIProvider):

    def __init__(self):
        super().__init__("perplexity_web")


    def capabilities(self) -> list:
        return [
            "search",
            "research",
            "fact_checking",
            "web_analysis",
        ]


    async def send(
        self,
        message: str,
        request_id: str,
    ) -> str:

        return await super().send(
            message,
            request_id,
        )
