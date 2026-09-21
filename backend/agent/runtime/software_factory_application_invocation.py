from __future__ import annotations

from agent.runtime.software_factory_application import SoftwareFactoryApplicationResult
from agent.runtime.software_factory_application_use_case import (
    SoftwareFactoryApplicationUseCase,
    SoftwareFactoryApplicationUseCaseInput,
)


class SoftwareFactoryApplicationInvocationBoundary:
    """Admits a prepared application invocation into the canonical use case."""

    def __init__(self, *, use_case: SoftwareFactoryApplicationUseCase) -> None:
        if not isinstance(use_case, SoftwareFactoryApplicationUseCase):
            raise ValueError("use_case must be a SoftwareFactoryApplicationUseCase")
        self._use_case = use_case

    async def run(
        self,
        inputs: SoftwareFactoryApplicationUseCaseInput,
    ) -> SoftwareFactoryApplicationResult:
        if not isinstance(inputs, SoftwareFactoryApplicationUseCaseInput):
            raise ValueError(
                "inputs must be a SoftwareFactoryApplicationUseCaseInput"
            )
        return await self._use_case.run(inputs)
