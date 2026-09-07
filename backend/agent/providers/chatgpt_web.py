from agent.providers.core.base_provider import BaseAIProvider


class ChatGPTWebProvider(BaseAIProvider):

    def __init__(self):
        super().__init__(
            "chatgpt_web"
        )


    def capabilities(self) -> list:

        return [
            "coding",
            "architecture",
            "reasoning",
            "ui_design",
        ]

    async def send(
            self,
            message: str,
            request_id: str,
    ):
        return await super().send(
            message,
            request_id,
        )