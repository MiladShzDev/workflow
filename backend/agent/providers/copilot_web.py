from agent.providers.core.base_provider import BaseAIProvider


class CopilotWebProvider(BaseAIProvider):

    def __init__(self):
        super().__init__("copilot_web")


    def capabilities(self) -> list:
        return [
            "coding",
            "code_review",
            "debugging",
            "repository_analysis",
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
