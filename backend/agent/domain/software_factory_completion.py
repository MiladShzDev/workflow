from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Task
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
)
from agent.domain.software_factory_artifact import SoftwareFactoryArtifactResult


@dataclass(frozen=True, slots=True)
class SoftwareFactoryCompletionResult:
    """Immutable result of admitting a verified artifact run to completion."""

    run: SoftwareFactoryRun
    task: Task
    artifact_result: SoftwareFactoryArtifactResult

    def __post_init__(self) -> None:
        if not isinstance(self.run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        if not isinstance(self.task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(self.artifact_result, SoftwareFactoryArtifactResult):
            raise ValueError("artifact_result must be a SoftwareFactoryArtifactResult")
        if self.artifact_result.task.id != self.task.id:
            raise ValueError("artifact result task does not match task")
        if self.artifact_result.run.stages != self.run.stages[:-1]:
            raise ValueError("completion run must extend artifact result run")
        if not self.run.stages or self.run.stages[-1].stage is not SoftwareFactoryStage.COMPLETION:
            raise ValueError("completion run must end with COMPLETION")
        if not self.run.stages[-1].success:
            raise ValueError("completion stage must be successful")
        if self.artifact_result.artifact is None:
            raise ValueError("completion requires an artifact")


class SoftwareFactoryCompletionBoundary:
    """Admit valid artifact evidence to the existing COMPLETION stage."""

    def complete(
        self,
        *,
        artifact_result: SoftwareFactoryArtifactResult,
        task: Task,
    ) -> SoftwareFactoryCompletionResult:
        if not isinstance(artifact_result, SoftwareFactoryArtifactResult):
            raise ValueError("artifact_result must be a SoftwareFactoryArtifactResult")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if artifact_result.task.id != task.id:
            raise ValueError("artifact result task does not match task")

        run = artifact_result.run
        if run.terminal_status is not None:
            raise ValueError("completion cannot follow a terminal software factory run")
        if not run.stages or run.stages[-1].stage is not SoftwareFactoryStage.ARTIFACT:
            raise ValueError("completion requires an ARTIFACT stage")
        if not run.stages[-1].success:
            raise ValueError("completion requires successful artifact evidence")
        artifact = artifact_result.artifact
        if artifact is None:
            raise ValueError("completion requires an artifact")
        if artifact.identity.project_id != run.project.id:
            raise ValueError("artifact project does not match run project")
        if artifact_result.verification.task.id != task.id:
            raise ValueError("verification task does not match task")
        if artifact_result.verification.run.stages != run.stages[:-1]:
            raise ValueError("artifact result verification evidence does not match run")

        stage = SoftwareFactoryStageResult(
            stage=SoftwareFactoryStage.COMPLETION,
            mission_id=run.mission.id,
            project_id=run.project.id,
            task_id=task.id,
            success=True,
            reason=f"completed_with_artifact={artifact.artifact_id}",
        )
        completed_run = run.append_stage(stage)
        return SoftwareFactoryCompletionResult(
            run=completed_run,
            task=task,
            artifact_result=artifact_result,
        )
