from abc import ABC, abstractmethod
from typing import Any

from agent.providers.core.provider_session import ProviderSession
from agent.providers.core.provider_connection import ProviderConnection


class BaseAIProvider(ABC):

    def __init__(
        self,
        name: str,
    ):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("provider name is required")

        self.name = name
        self.definition = None
        self.connection = ProviderConnection(name)
        self.session = ProviderSession(name)

    @property
    def provider_id(self) -> str:
        return self.name

    def attach(
        self,
        controller: Any,
    ) -> None:
        self.connection.connect(controller)
        self.session.attach(controller)

    def detach(
        self,
    ) -> None:
        self.connection.disconnect()
        self.session.detach()

    def status(
        self,
    ) -> dict:
        return self.connection.status()

    def ready(self) -> bool:
        return bool(self.status().get("connected"))

    async def send(
        self,
        message: str,
        request_id: str,
        interaction_kind: str = "execution",
    ) -> str:
        return await self.session.send(
            message,
            request_id,
            interaction_kind=interaction_kind,
        )

    @abstractmethod
    def capabilities(
        self,
    ) -> list:
        raise NotImplementedError
