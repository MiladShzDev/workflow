from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

MAX_REVISION_NUMBER = 1024
MAX_REPLAN_ATTEMPT = 32

def _text(value: str, field_name: str, max_length: int = 128) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value

def _revision_id(*, project_id: str, mission_id: str, workspace_id: str,
                 execution_lineage_id: str, parent_revision_id: str | None,
                 parent_plan_id: str | None, plan_id: str, revision_number: int,
                 triggering_task_id: str | None, triggering_request_id: str | None,
                 replan_attempt: int) -> str:
    payload = "\x1f".join((project_id, mission_id, workspace_id, execution_lineage_id,
                            parent_revision_id or "", parent_plan_id or "", plan_id,
                            str(revision_number), triggering_task_id or "",
                            triggering_request_id or "", str(replan_attempt)))
    return "plan-revision-" + sha256(payload.encode("utf-8")).hexdigest()

@dataclass(frozen=True, slots=True)
class ProjectPlanRevision:
    revision_id: str
    project_id: str
    mission_id: str
    workspace_id: str
    execution_lineage_id: str
    parent_revision_id: str | None
    parent_plan_id: str | None
    plan_id: str
    revision_number: int
    triggering_task_id: str | None
    triggering_request_id: str | None
    replan_attempt: int

    def __post_init__(self) -> None:
        _text(self.revision_id, "plan_revision.revision_id")
        _text(self.project_id, "plan_revision.project_id")
        _text(self.mission_id, "plan_revision.mission_id")
        _text(self.workspace_id, "plan_revision.workspace_id")
        _text(self.execution_lineage_id, "plan_revision.execution_lineage_id")
        _text(self.plan_id, "plan_revision.plan_id")
        if self.parent_revision_id is not None:
            _text(self.parent_revision_id, "plan_revision.parent_revision_id")
        if self.parent_plan_id is not None:
            _text(self.parent_plan_id, "plan_revision.parent_plan_id")
        if not isinstance(self.revision_number, int) or isinstance(self.revision_number, bool):
            raise ValueError("plan_revision.revision_number must be an integer")
        if not 0 <= self.revision_number <= MAX_REVISION_NUMBER:
            raise ValueError("plan_revision.revision_number is outside the bounded range")
        if self.triggering_task_id is not None:
            _text(self.triggering_task_id, "plan_revision.triggering_task_id")
        if self.triggering_request_id is not None:
            _text(self.triggering_request_id, "plan_revision.triggering_request_id")
        if not isinstance(self.replan_attempt, int) or isinstance(self.replan_attempt, bool):
            raise ValueError("plan_revision.replan_attempt must be an integer")
        if not 0 <= self.replan_attempt <= MAX_REPLAN_ATTEMPT:
            raise ValueError("plan_revision.replan_attempt is outside the bounded range")
        if self.revision_number == 0:
            if self.parent_revision_id is not None or self.parent_plan_id is not None:
                raise ValueError("initial plan revision cannot have a parent")
            if self.triggering_task_id is not None or self.triggering_request_id is not None or self.replan_attempt != 0:
                raise ValueError("initial plan revision cannot have replan lineage")
        else:
            if self.parent_revision_id is None or self.parent_plan_id is None:
                raise ValueError("revised plan must have parent lineage")
            if self.triggering_task_id is None or self.triggering_request_id is None or self.replan_attempt < 1:
                raise ValueError("revised plan must have complete triggering replan lineage")
        expected = _revision_id(project_id=self.project_id, mission_id=self.mission_id,
                                workspace_id=self.workspace_id,
                                execution_lineage_id=self.execution_lineage_id,
                                parent_revision_id=self.parent_revision_id,
                                parent_plan_id=self.parent_plan_id, plan_id=self.plan_id,
                                revision_number=self.revision_number,
                                triggering_task_id=self.triggering_task_id,
                                triggering_request_id=self.triggering_request_id,
                                replan_attempt=self.replan_attempt)
        if self.revision_id != expected:
            raise ValueError("plan_revision.revision_id does not match deterministic lineage")

    @classmethod
    def initial(cls, *, project_id: str, mission_id: str, workspace_id: str,
                execution_lineage_id: str, plan_id: str) -> "ProjectPlanRevision":
        return cls(revision_id=_revision_id(project_id=project_id, mission_id=mission_id,
                                            workspace_id=workspace_id,
                                            execution_lineage_id=execution_lineage_id,
                                            parent_revision_id=None, parent_plan_id=None,
                                            plan_id=plan_id, revision_number=0,
                                            triggering_task_id=None,
                                            triggering_request_id=None, replan_attempt=0),
                   project_id=project_id, mission_id=mission_id,
                   workspace_id=workspace_id, execution_lineage_id=execution_lineage_id,
                   parent_revision_id=None, parent_plan_id=None, plan_id=plan_id,
                   revision_number=0, triggering_task_id=None,
                   triggering_request_id=None, replan_attempt=0)

    @classmethod
    def replan(cls, *, parent: "ProjectPlanRevision", plan_id: str,
                triggering_task_id: str, triggering_request_id: str,
                replan_attempt: int) -> "ProjectPlanRevision":
        if not isinstance(parent, ProjectPlanRevision):
            raise ValueError("parent must be a ProjectPlanRevision")
        revision_number = parent.revision_number + 1
        if revision_number > MAX_REVISION_NUMBER:
            raise ValueError("plan revision lineage exceeds the maximum revision count")
        return cls(revision_id=_revision_id(project_id=parent.project_id,
                                            mission_id=parent.mission_id,
                                            workspace_id=parent.workspace_id,
                                            execution_lineage_id=parent.execution_lineage_id,
                                            parent_revision_id=parent.revision_id,
                                            parent_plan_id=parent.plan_id, plan_id=plan_id,
                                            revision_number=revision_number,
                                            triggering_task_id=triggering_task_id,
                                            triggering_request_id=triggering_request_id,
                                            replan_attempt=replan_attempt),
                   project_id=parent.project_id, mission_id=parent.mission_id,
                   workspace_id=parent.workspace_id,
                   execution_lineage_id=parent.execution_lineage_id,
                   parent_revision_id=parent.revision_id, parent_plan_id=parent.plan_id,
                   plan_id=plan_id, revision_number=revision_number,
                   triggering_task_id=triggering_task_id,
                   triggering_request_id=triggering_request_id,
                   replan_attempt=replan_attempt)
