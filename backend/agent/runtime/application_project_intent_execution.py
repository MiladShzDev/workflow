from __future__ import annotations

from agent.runtime.software_factory_project_intent_execution import (
    ProjectIntentExecutionResult,
    SoftwareFactoryProjectIntentExecutionBoundary,
)


class ApplicationProjectIntentExecutionBoundary:
    """Execute an already-admitted application ProjectPlan through Software Factory.

    This boundary owns no planning, routing, provider selection, lifecycle policy,
    Action execution, Workspace mutation, or TaskGraph mutation.
    """

    def __init__(
        self,
        *,
        project_execution: SoftwareFactoryProjectIntentExecutionBoundary,
    ) -> None:
        if not isinstance(
            project_execution,
            SoftwareFactoryProjectIntentExecutionBoundary,
        ):
            raise ValueError(
                "project_execution must be a SoftwareFactoryProjectIntentExecutionBoundary"
            )
        self._project_execution = project_execution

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
