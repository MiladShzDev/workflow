from agent.providers.core.base_provider import BaseAIProvider
from agent.response_parser import ResponseParser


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
        prompt: str,
        request_id: str,
    ) -> str:


        result = await super().send(
            prompt,
            request_id,
        )


        return ResponseParser.extract(
            result
        )