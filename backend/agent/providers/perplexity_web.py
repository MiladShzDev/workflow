from agent.providers.core.base_provider import BaseAIProvider
from agent.providers.capabilities import get_capabilities


class PerplexityWebProvider(BaseAIProvider):

    def __init__(self):
        super().__init__(
            "perplexity_web"
        )

    def capabilities(self) -> list:
        return get_capabilities(
            self.name
        )

    async def send(
        self,
        message: str,
        request_id: str,
        interaction_kind: str = "execution",
    ) -> str:
        return await super().send(
            message,
            request_id,
            interaction_kind=interaction_kind,
        )
