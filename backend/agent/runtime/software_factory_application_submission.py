from __future__ import annotations

from typing import Callable, Mapping

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application import SoftwareFactoryApplicationResult
from agent.runtime.software_factory_application_preparation_invocation import (
    SoftwareFactoryApplicationPreparationInvocationBoundary,
)
from agent.runtime.software_factory_application_task_input_binding import (
    SoftwareFactoryApplicationTaskInputBindingBoundary,
)


class SoftwareFactoryApplicationSubmissionBoundary:
    """Expose bounded application-facing Software Factory submission."""

    def __init__(
        self,
        *,
        preparation_invocation: SoftwareFactoryApplicationPreparationInvocationBoundary,
        task_input_binding: SoftwareFactoryApplicationTaskInputBindingBoundary | None = None,
    ) -> None:
        if not isinstance(
            preparation_invocation,
            SoftwareFactoryApplicationPreparationInvocationBoundary,
        ):
            raise ValueError(
                "preparation_invocation must be a "
                "SoftwareFactoryApplicationPreparationInvocationBoundary"
            )
        if task_input_binding is not None and not isinstance(
            task_input_binding,
            SoftwareFactoryApplicationTaskInputBindingBoundary,
        ):
            raise ValueError(
                "task_input_binding must be a "
                "SoftwareFactoryApplicationTaskInputBindingBoundary"
            )
        self._preparation_invocation = preparation_invocation
        self._task_input_binding = (
            task_input_binding or SoftwareFactoryApplicationTaskInputBindingBoundary()
        )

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

    async def submit_project(
        self,
        *,
        run_id_prefix: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_input_factory: Callable[[Task], Mapping[str, object]],
    ) -> SoftwareFactoryApplicationResult:
        """Bind the admitted TaskGraph once, then submit through the canonical path."""
        task_inputs = self._task_input_binding.bind(
            mission=mission,
            project=project,
            project_plan=project_plan,
            task_input_factory=task_input_factory,
        )
        return await self.submit(
            run_id_prefix=run_id_prefix,
            mission=mission,
            project=project,
            project_plan=project_plan,
            task_inputs=task_inputs,
        )
