from abc import ABC, abstractmethod
from typing import Any


class AIProvider(ABC):

    def __init__(
        self,
        name: str,
    ):
        self.name = name
        self._controller: Any = None


    def attach(
        self,
        controller: Any,
    ):

        self._controller = controller



    def detach(
        self,
    ):

        self._controller = None



    def status(
        self,
    ) -> dict:

        if self._controller is None:

            return {
                "available": False,
                "reason": "WebView not connected",
            }


        connected = True


        if hasattr(
            self._controller,
            "connected",
        ):

            connected = self._controller.connected()


        return {
            "available": connected,
            "reason": (
                "WebView connected"
                if connected
                else "Controller attached but sender missing"
            ),
        }



    async def send(
        self,
        message: str,
    ):

        if self._controller is None:

            return {
                "status": "controller_not_connected",
                "provider": self.name,
            }


        return await self._controller.send(
            message
        )



    @abstractmethod
    def capabilities(
        self,
    ) -> list:

        raise NotImplementedError
