from typing import Callable, Awaitable, Optional


class WebViewController:

    def __init__(
        self,
        provider: str,
    ):
        self.provider = provider

        self._sender: Optional[
            Callable[[str, str, str], Awaitable[dict]]
        ] = None


    def attach(
        self,
        sender: Callable[[str, str, str], Awaitable[dict]],
    ):
        self._sender = sender


    def connected(
        self,
    ) -> bool:

        return self._sender is not None


    async def send(
        self,
        prompt: str,
        request_id: str,
        *,
        interaction_kind: str = "execution",
    ):

        if self._sender is None:

            return {
                "provider": self.provider,
                "status": "controller_not_connected",
            }


        return await self._sender(
            prompt,
            request_id,
            interaction_kind,
        )
