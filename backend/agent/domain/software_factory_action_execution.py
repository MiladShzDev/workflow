from __future__ import annotations

from dataclasses import dataclass

from agent.actions.extractor import ActionExtractor
from agent.actions.models import ActionExecutionResult
from agent.actions.executor import ActionExecutor
from agent.domain.models import Task
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.providers.software_factory_execution import SoftwareFactoryProviderExecutionResult


@dataclass(frozen=True, slots=True)
class SoftwareFactoryActionExecutionResult:
    """Immutable composition result for canonical Action execution."""

    run: SoftwareFactoryRun
    task: Task
    provider_execution: SoftwareFactoryProviderExecutionResult
    actions: tuple[ActionExecutionResult, ...]

    def __init__(
        self,
        *,
        run: SoftwareFactoryRun,
        task: Task,
        provider_execution: SoftwareFactoryProviderExecutionResult,
        actions: tuple[ActionExecutionResult, ...],
    ) -> None:
        if not isinstance(run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(
            provider_execution,
            SoftwareFactoryProviderExecutionResult,
        ):
            raise ValueError(
                "provider_execution must be a SoftwareFactoryProviderExecutionResult"
            )
        if provider_execution.task.id != task.id:
            raise ValueError("provider execution task does not match task")
        if not run.stages or run.stages[:-1] != provider_execution.run.stages:
            raise ValueError("action execution run must extend provider execution")
        if run.stages[-1].stage is not SoftwareFactoryStage.ACTION_EXECUTION:
            raise ValueError(
                "action execution run must end with ACTION_EXECUTION"
            )
        action_results = tuple(actions)
        if any(
            not isinstance(item, ActionExecutionResult)
            for item in action_results
        ):
            raise ValueError(
                "actions must contain ActionExecutionResult instances"
            )
        object.__setattr__(self, "run", run)
        object.__setattr__(self, "task", task)
        object.__setattr__(self, "provider_execution", provider_execution)
        object.__setattr__(self, "actions", action_results)


class SoftwareFactoryActionExecutionBoundary:
    """Cross the provider response into the canonical Action pipeline.

    Provider output remains untrusted. Actions are extracted into the canonical
    ActionRequest representation and every request is executed only through the
    existing ActionExecutor, which owns validation and execution.
    """

    def __init__(self, action_executor: ActionExecutor) -> None:
        if not isinstance(action_executor, ActionExecutor):
            raise ValueError("action_executor must be an ActionExecutor")
        self._executor = action_executor

    def execute_task(
        self,
        *,
        provider_execution: SoftwareFactoryProviderExecutionResult,
    ) -> SoftwareFactoryActionExecutionResult:
        if not isinstance(
            provider_execution,
            SoftwareFactoryProviderExecutionResult,
        ):
            raise ValueError(
                "provider_execution must be a SoftwareFactoryProviderExecutionResult"
            )

        run = provider_execution.run
        task = provider_execution.task
        execution = provider_execution.execution
        if run.terminal_status is not None:
            raise ValueError(
                "cannot execute Actions for a terminal software factory run"
            )
        if run.stages[-1].stage is not SoftwareFactoryStage.PROVIDER_EXECUTION:
            raise ValueError(
                "Action execution requires a PROVIDER_EXECUTION stage"
            )
        if not run.stages[-1].success:
            raise ValueError(
                "Action execution cannot follow failed provider execution"
            )
        if execution.response is None:
            raise ValueError(
                "completed provider execution must carry a response"
            )

        action_requests = ActionExtractor.extract(execution.response)
        if not action_requests:
            stage = SoftwareFactoryStageResult(
                stage=SoftwareFactoryStage.ACTION_EXECUTION,
                mission_id=run.mission.id,
                project_id=run.project.id,
                task_id=task.id,
                success=False,
                terminal_status=SoftwareFactoryTerminalStatus.FAILED,
                reason="no_actions_extracted",
            )
            return SoftwareFactoryActionExecutionResult(
                run=run.append_stage(stage),
                task=task,
                provider_execution=provider_execution,
                actions=(),
            )

        results: list[ActionExecutionResult] = []
        for action_request in action_requests:
            result = self._executor.execute(action_request)
            execution_result = ActionExecutionResult(
                request=action_request,
                result=result,
            )
            results.append(execution_result)
            if not result.success:
                stage = SoftwareFactoryStageResult(
                    stage=SoftwareFactoryStage.ACTION_EXECUTION,
                    mission_id=run.mission.id,
                    project_id=run.project.id,
                    task_id=task.id,
                    success=False,
                    terminal_status=SoftwareFactoryTerminalStatus.FAILED,
                    reason=result.message or "action_execution_failed",
                )
                return SoftwareFactoryActionExecutionResult(
                    run=run.append_stage(stage),
                    task=task,
                    provider_execution=provider_execution,
                    actions=tuple(results),
                )

        stage = SoftwareFactoryStageResult(
            stage=SoftwareFactoryStage.ACTION_EXECUTION,
            mission_id=run.mission.id,
            project_id=run.project.id,
            task_id=task.id,
            success=True,
            reason=f"actions_executed={len(results)}",
        )
        return SoftwareFactoryActionExecutionResult(
            run=run.append_stage(stage),
            task=task,
            provider_execution=provider_execution,
            actions=tuple(results),
        )
