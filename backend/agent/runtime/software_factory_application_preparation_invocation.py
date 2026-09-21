from __future__ import annotations

from typing import Mapping, Protocol

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application import SoftwareFactoryApplicationResult
from agent.runtime.software_factory_application_preparation import (
    SoftwareFactoryApplicationPreparationBoundary,
)
from agent.runtime.software_factory_application_use_case import (
    SoftwareFactoryApplicationUseCaseInput,
)


class _InvocationAdapter(Protocol):
    async def run(
        self,
        inputs: SoftwareFactoryApplicationUseCaseInput,
    ) -> SoftwareFactoryApplicationResult: ...


class SoftwareFactoryApplicationPreparationInvocationBoundary:
    """Compose canonical evidence preparation with the existing invocation adapter."""

    def __init__(
        self,
        *,
        preparation: SoftwareFactoryApplicationPreparationBoundary,
        invocation_adapter: _InvocationAdapter,
    ) -> None:
        if not isinstance(preparation, SoftwareFactoryApplicationPreparationBoundary):
            raise ValueError(
                "preparation must be a SoftwareFactoryApplicationPreparationBoundary"
            )
        self._preparation = preparation
        self._invocation_adapter = invocation_adapter

    async def run(
        self,
        *,
        run_id_prefix: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_inputs: Mapping[str, Mapping[str, object]],
    ) -> SoftwareFactoryApplicationResult:
        prepared = self._preparation.prepare(
            run_id_prefix=run_id_prefix,
            mission=mission,
            project=project,
            project_plan=project_plan,
            task_inputs=task_inputs,
        )
        if not isinstance(prepared, SoftwareFactoryApplicationUseCaseInput):
            raise TypeError(
                "preparation must return SoftwareFactoryApplicationUseCaseInput"
            )
        return await self._invocation_adapter.run(prepared)
