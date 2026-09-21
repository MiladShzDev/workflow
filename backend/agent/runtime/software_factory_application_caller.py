from __future__ import annotations

from agent.runtime.software_factory_application import (
    SoftwareFactoryApplicationEntryPoint,
    SoftwareFactoryApplicationRequest,
    SoftwareFactoryApplicationResult,
)


class SoftwareFactoryApplicationCaller:
    """Application use-case caller over the canonical Software Factory entry point."""

    def __init__(self, *, entry_point: SoftwareFactoryApplicationEntryPoint) -> None:
        if not isinstance(entry_point, SoftwareFactoryApplicationEntryPoint):
            raise ValueError("entry_point must be a SoftwareFactoryApplicationEntryPoint")
        self._entry_point = entry_point

    async def run(
        self,
        request: SoftwareFactoryApplicationRequest,
    ) -> SoftwareFactoryApplicationResult:
        if not isinstance(request, SoftwareFactoryApplicationRequest):
            raise ValueError("request must be a SoftwareFactoryApplicationRequest")
        return await self._entry_point.run(request)
