from agent.providers.core.base_provider import BaseAIProvider


class ClaudeWebProvider(BaseAIProvider):

    def __init__(self):
        super().__init__("claude_web")


    def capabilities(self) -> list:
        return [
            "architecture",
            "reasoning",
            "coding",
            "research",
        ]


    async def send(
        self,
        prompt: str,
        request_id: str,
    ) -> str:

        return await super().send(
            prompt,
            request_id,
        )
