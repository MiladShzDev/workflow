from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from agent.providers.models import ProviderDefinition


@runtime_checkable
class ProviderRuntimeAdapter(Protocol):
    """Stable contract implemented by every provider runtime adapter.

    This contract describes the adapter boundary only. It does not declare a
    provider operational; readiness still depends on runtime state and evidence.
    """

    @property
    def provider_id(self) -> str: ...

    @property
    def definition(self) -> ProviderDefinition: ...

    def capabilities(self) -> list[str]: ...

    def status(self) -> dict[str, Any]: ...

    def attach(self, controller: Any) -> None: ...

    def detach(self) -> None: ...

    async def send(\n        self,\n        message: str,\n        request_id: str,\n        interaction_kind: str = "execution",\n    ) -> Any: ...

    def ready(self) -> bool: ...
