from abc import ABC, abstractmethod

from agent.providers.core.provider_session import ProviderSession
from agent.providers.core.provider_connection import ProviderConnection


class BaseAIProvider(ABC):

    def __init__(
        self,
        name: str,
    ):
        self.name = name

        self.connection = ProviderConnection(
            name
        )

        self.session = ProviderSession(
            name
        )


    def attach(
        self,
        controller,
    ):

        self.connection.connect(
            controller
        )

        self.session.attach(
            controller
        )


    def detach(
        self,
    ):

        self.connection.disconnect()

        self.session.detach()


    def status(
        self,
    ) -> dict:

        return self.connection.status()

    async def send(
            self,
            message: str,
            request_id: str,
    ) -> str:
        return await self.session.send(
            message,
            request_id,
        )


    @abstractmethod
    def capabilities(
        self,
    ) -> list:
        raise NotImplementedError
