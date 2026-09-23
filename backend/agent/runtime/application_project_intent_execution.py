from __future__ import annotations

from typing import Callable, Mapping

from agent.domain.models import Task
from agent.runtime.software_factory_project_intent_execution import (
    ProjectIntentExecutionResult,
    SoftwareFactoryProjectIntentExecutionBoundary,
)


class ApplicationProjectIntentExecutionBoundary:
    """Execute an admitted application ProjectPlan through the canonical factory.

    The application supplies the already-authorized per-task runtime inputs.
    This boundary never invents provider, routing, lifecycle, or artifact policy.
    """

    def __init__(
        self,
        *,
        project_execution: SoftwareFactoryProjectIntentExecutionBoundary,
        task_input_factory: Callable[[Task], Mapping[str, object]],
    ) -> None:
        if not isinstance(
            project_execution,
            SoftwareFactoryProjectIntentExecutionBoundary,
        ):
            raise ValueError(
                "project_execution must be a SoftwareFactoryProjectIntentExecutionBoundary"
            )
        if not callable(task_input_factory):
            raise ValueError("task_input_factory must be callable")
        self._project_execution = project_execution
        self._task_input_factory = task_input_factory

    async def execute(
        self,
        *,
        request_id: str,
        plan: object,
    ) -> ProjectIntentExecutionResult:
        mission = getattr(plan, "mission", None)
        project = getattr(plan, "project", None)
        if mission is None or project is None:
            raise ValueError("plan must expose mission and project")
        return await self._project_execution.execute(
            request_id=request_id,
            mission=mission,
            project=project,
            project_plan=plan,
        )
