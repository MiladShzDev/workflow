from __future__ import annotations

from typing import Mapping, Protocol

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application import SoftwareFactoryApplicationResult
from agent.runtime.software_factory_application_preparation_invocation import (
    SoftwareFactoryApplicationPreparationInvocationBoundary,
)

class _PreparationInvocation(Protocol):
    async def run(
        self,
        *,
        run_id_prefix: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_inputs: Mapping[str, Mapping[str, object]],
    ) -> SoftwareFactoryApplicationResult: ...

class SoftwareFactoryApplicationSubmissionBoundary:
    """Expose one bounded application-facing submission consumer."""

    def __init__(
        self,
        *,
        preparation_invocation: SoftwareFactoryApplicationPreparationInvocationBoundary,
    ) -> None:
        if not isinstance(
            preparation_invocation,
            SoftwareFactoryApplicationPreparationInvocationBoundary,
        ):
            raise ValueError(
                "preparation_invocation must be a "
                "SoftwareFactoryApplicationPreparationInvocationBoundary"
            )
        self._preparation_invocation = preparation_invocation

    async def submit(
        self,
        *,
        run_id_prefix: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_inputs: Mapping[str, Mapping[str, object]],
    ) -> SoftwareFactoryApplicationResult:
        return await self._preparation_invocation.run(
            run_id_prefix=run_id_prefix,
            mission=mission,
            project=project,
            project_plan=project_plan,
            task_inputs=task_inputs,
        )
