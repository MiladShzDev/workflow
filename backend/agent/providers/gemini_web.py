from agent.providers.core.base_provider import BaseAIProvider


class GeminiWebProvider(BaseAIProvider):

    def __init__(self):
        super().__init__("gemini_web")


    def capabilities(self) -> list:
        return [
            "reasoning",
            "research",
            "search",
            "multimodal",
            "architecture",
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
