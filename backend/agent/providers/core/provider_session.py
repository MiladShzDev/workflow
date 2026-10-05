from typing import Any


class ProviderSession:

    def __init__(
        self,
        provider_name: str,
    ):
        self.provider_name = provider_name
        self.controller = None

    def attach(
        self,
        controller,
    ):

        self.controller = controller

    def detach(
        self,
    ):

        self.controller = None

    async def send(
        self,
        prompt: str,
        request_id: str,
        interaction_kind: str = "execution",
    ) -> Any:

        if self.controller is None:
            return {
                "success": False,
                "reason": "Provider session not connected",
                "provider": self.provider_name,
            }

        return await self.controller.send(
            prompt,
            request_id,
            interaction_kind=interaction_kind,
        )