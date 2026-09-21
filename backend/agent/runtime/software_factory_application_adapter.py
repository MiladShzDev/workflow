from __future__ import annotations

from agent.runtime.software_factory_application import SoftwareFactoryApplicationResult
from agent.runtime.software_factory_application_invocation import (
    SoftwareFactoryApplicationInvocationBoundary,
)
from agent.runtime.software_factory_application_use_case import (
    SoftwareFactoryApplicationUseCaseInput,
)


class SoftwareFactoryApplicationInvocationAdapter:
    """Adapts a prepared application invocation source to the canonical boundary."""

    def __init__(
        self,
        *,
        invocation: SoftwareFactoryApplicationInvocationBoundary,
    ) -> None:
        if not isinstance(invocation, SoftwareFactoryApplicationInvocationBoundary):
            raise ValueError("invocation must be a SoftwareFactoryApplicationInvocationBoundary")
        self._invocation = invocation

    async def run(
        self,
        inputs: SoftwareFactoryApplicationUseCaseInput,
    ) -> SoftwareFactoryApplicationResult:
        if not isinstance(inputs, SoftwareFactoryApplicationUseCaseInput):
            raise ValueError("inputs must be a SoftwareFactoryApplicationUseCaseInput")
        return await self._invocation.run(inputs)