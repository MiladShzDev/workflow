from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlan
from agent.domain.project_artifact import ProjectArtifact


MAX_RUN_ID_LENGTH = 128
MAX_STAGE_REASON_LENGTH = 256
MAX_STAGE_RESULTS = 1024
MAX_ARTIFACT_EVIDENCE = 256


def _text(value: str, field_name: str, max_length: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class SoftwareFactoryStage(StrEnum):
    MISSION = "mission"
    PROJECT = "project"
    TASK_GRAPH = "task_graph"
    ROUTING = "routing"
    PROVIDER_EXECUTION = "provider_execution"
    ACTION_EXECUTION = "action_execution"
    PROJECT_LIFECYCLE = "project_lifecycle"
    VERIFICATION = "verification"
    RECOVERY = "recovery"
    ARTIFACT = "artifact"
    COMPLETION = "completion"


_STAGE_ORDER = tuple(SoftwareFactoryStage)


class SoftwareFactoryTerminalStatus(StrEnum):
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class SoftwareFactoryStageResult:
    stage: SoftwareFactoryStage
    mission_id: str
    project_id: str
    task_id: str | None
    success: bool
    terminal_status: SoftwareFactoryTerminalStatus | None = None
    reason: str = ""
    recoverable: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.stage, SoftwareFactoryStage):
            raise ValueError("stage must be a SoftwareFactoryStage")
        _text(self.mission_id, "stage_result.mission_id", MAX_RUN_ID_LENGTH)
        _text(self.project_id, "stage_result.project_id", MAX_RUN_ID_LENGTH)
        if self.task_id is not None:
            _text(self.task_id, "stage_result.task_id", MAX_RUN_ID_LENGTH)
        if not isinstance(self.success, bool):
            raise ValueError("stage_result.success must be a bool")
        if not isinstance(self.recoverable, bool):
            raise ValueError("stage_result.recoverable must be a bool")
        if self.terminal_status is not None and not isinstance(
            self.terminal_status, SoftwareFactoryTerminalStatus
        ):
            raise ValueError("stage_result.terminal_status must be a SoftwareFactoryTerminalStatus")
        if self.success and (self.terminal_status is not None or self.recoverable):
            raise ValueError("successful stage cannot be terminal or recoverable")
        if not self.success and self.terminal_status is None and not self.recoverable:
            raise ValueError("failed stage must carry terminal_status unless recoverable")
        if self.recoverable and self.stage is not SoftwareFactoryStage.VERIFICATION:
            raise ValueError("only VERIFICATION may be recoverable")
        if self.recoverable and self.terminal_status is not None:
            raise ValueError("recoverable stage cannot carry terminal_status")
        if self.terminal_status is SoftwareFactoryTerminalStatus.COMPLETED:
            raise ValueError("COMPLETED is not a failure terminal status")
        if self.reason:
            _text(self.reason, "stage_result.reason", MAX_STAGE_REASON_LENGTH)


@dataclass(frozen=True, slots=True)
class SoftwareFactoryRun:
    """Immutable identity/evidence envelope for one Phase 18 E2E run."""

    run_id: str
    mission: Mission
    project: Project
    project_plan: ProjectPlan
    stages: tuple[SoftwareFactoryStageResult, ...] = ()
    artifacts: tuple[ProjectArtifact, ...] = ()

    def __post_init__(self) -> None:
        _text(self.run_id, "run.run_id", MAX_RUN_ID_LENGTH)
        if not isinstance(self.mission, Mission):
            raise ValueError("run.mission must be Mission")
        if not isinstance(self.project, Project):
            raise ValueError("run.project must be Project")
        if not isinstance(self.project_plan, ProjectPlan):
            raise ValueError("run.project_plan must be ProjectPlan")

        if self.mission.project_id != self.project.id:
            raise ValueError("mission.project_id must match project.id")
        if self.project_plan.mission.id != self.mission.id:
            raise ValueError("project_plan mission must match run.mission")
        if self.project_plan.project.id != self.project.id:
            raise ValueError("project_plan project must match run.project")

        stages = tuple(self.stages)
        if len(stages) > MAX_STAGE_RESULTS:
            raise ValueError("run.stages exceeds maximum count")
        if any(not isinstance(stage, SoftwareFactoryStageResult) for stage in stages):
            raise ValueError("run.stages must contain SoftwareFactoryStageResult")

        artifacts = tuple(self.artifacts)
        if len(artifacts) > MAX_ARTIFACT_EVIDENCE:
            raise ValueError("run.artifacts exceeds maximum count")
        if any(not isinstance(item, ProjectArtifact) for item in artifacts):
            raise ValueError("run.artifacts must contain ProjectArtifact")

        self._validate_stage_sequence(stages)
        self._validate_artifacts(artifacts)
        object.__setattr__(self, "stages", stages)
        object.__setattr__(self, "artifacts", artifacts)

    @property
    def task_graph(self):
        return self.project_plan.task_graph

    @property
    def terminal_status(self) -> SoftwareFactoryTerminalStatus | None:
        for stage in reversed(self.stages):
            if not stage.success and stage.terminal_status is not None:
                return stage.terminal_status
        if any(stage.stage is SoftwareFactoryStage.COMPLETION for stage in self.stages):
            return SoftwareFactoryTerminalStatus.COMPLETED
        return None

    def append_stage(self, result: SoftwareFactoryStageResult) -> "SoftwareFactoryRun":
        if not isinstance(result, SoftwareFactoryStageResult):
            raise ValueError("result must be SoftwareFactoryStageResult")
        return SoftwareFactoryRun(
            run_id=self.run_id,
            mission=self.mission,
            project=self.project,
            project_plan=self.project_plan,
            stages=self.stages + (result,),
            artifacts=self.artifacts,
        )

    def with_artifacts(self, artifacts: tuple[ProjectArtifact, ...]) -> "SoftwareFactoryRun":
        return SoftwareFactoryRun(
            run_id=self.run_id,
            mission=self.mission,
            project=self.project,
            project_plan=self.project_plan,
            stages=self.stages,
            artifacts=artifacts,
        )

    def is_terminal(self) -> bool:
        return self.terminal_status is not None

    @staticmethod
    def _validate_stage_sequence(stages: tuple[SoftwareFactoryStageResult, ...]) -> None:
        previous_index = -1
        seen: set[SoftwareFactoryStage] = set()
        terminal_seen = False

        for item in stages:
            if item.stage in seen:
                raise ValueError("run.stages must not repeat a stage")
            seen.add(item.stage)

            index = _STAGE_ORDER.index(item.stage)
            if index <= previous_index:
                raise ValueError("run.stages must follow canonical stage order")
            previous_index = index

            if terminal_seen:
                raise ValueError("no stage may follow a failed terminal stage")
            if not item.success and item.terminal_status is not None:
                terminal_seen = True

    def _validate_artifacts(self, artifacts: tuple[ProjectArtifact, ...]) -> None:
        if any(item.identity.project_id != self.project.id for item in artifacts):
            raise ValueError("artifact project identity does not match run project")
