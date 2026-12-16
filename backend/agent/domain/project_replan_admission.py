"""Fail-closed admission of explicit replan requests into a candidate plan revision."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from agent.domain.models import TaskStatus
from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.planner_builder import ProjectPlanBuilder
from agent.domain.planner_replan import BoundedReplanValidator, ReplanProposal
from agent.domain.planner_specification import MissionPlanSpecification
from agent.domain.project_execution_state import ProjectExecutionState
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.recovery_integration import TaskReplanRequest
from agent.domain.semantic_planner import SemanticPlanner, SemanticPlannerBoundary
from agent.domain.task_graph_revision_reconciliation import (
    TaskGraphReconciliationResult,
    TaskGraphRevisionReconciliationBoundary,
)


MAX_PLAN_ID_LENGTH = 200


def _text(value: str, field_name: str, max_length: int = 200) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


def _candidate_plan_id(
    *,
    parent_revision_id: str,
    request_id: str,
    tasks: MissionPlanSpecification,
) -> str:
    task_payload = "\x1f".join(
        "\x1e".join(
            (
                task.id,
                task.title,
                task.description,
                "\x1d".join(task.acceptance_criteria),
                "\x1c".join(task.depends_on),
            )
        )
        for task in tasks.tasks
    )
    digest = sha256(
        f"{parent_revision_id}\x1f{request_id}\x1f{task_payload}".encode("utf-8")
    ).hexdigest()
    return "plan-revision-" + digest


@dataclass(frozen=True, slots=True)
class ProjectReplanAdmissionResult:
    request_id: str
    revision: ProjectPlanRevision
    candidate_plan: ProjectPlan
    reconciliation: TaskGraphReconciliationResult

    def __post_init__(self) -> None:
        _text(self.request_id, "replan_admission.request_id")
        if not isinstance(self.revision, ProjectPlanRevision):
            raise ValueError("replan_admission.revision must be a ProjectPlanRevision")
        if not isinstance(self.candidate_plan, ProjectPlan):
            raise ValueError("replan_admission.candidate_plan must be a ProjectPlan")
        if not isinstance(self.reconciliation, TaskGraphReconciliationResult):
            raise ValueError(
                "replan_admission.reconciliation must be a TaskGraphReconciliationResult"
            )
        if self.revision.plan_id != self.candidate_plan.plan_id:
            raise ValueError("revision and candidate plan ids must match")
        if self.reconciliation.new_graph_id != self.candidate_plan.task_graph.id:
            raise ValueError("reconciliation must target the candidate plan graph")


class ProjectReplanAdmissionBoundary:
    """Compose existing planner, revision and reconciliation authorities only."""

    @staticmethod
    def admit(
        *,
        request: TaskReplanRequest,
        plan_request: ProjectPlanRequest,
        current_plan: ProjectPlan,
        execution_state: ProjectExecutionState,
        parent_revision: ProjectPlanRevision,
        planner: SemanticPlanner,
    ) -> ProjectReplanAdmissionResult:
        if not isinstance(request, TaskReplanRequest):
            raise ValueError("request must be a TaskReplanRequest")
        if not isinstance(plan_request, ProjectPlanRequest):
            raise ValueError("plan_request must be a ProjectPlanRequest")
        if not isinstance(current_plan, ProjectPlan):
            raise ValueError("current_plan must be a ProjectPlan")
        if not isinstance(execution_state, ProjectExecutionState):
            raise ValueError("execution_state must be a ProjectExecutionState")
        if not isinstance(parent_revision, ProjectPlanRevision):
            raise ValueError("parent_revision must be a ProjectPlanRevision")
        if not isinstance(planner, SemanticPlanner):
            raise ValueError("planner must implement SemanticPlanner")

        if request.mission_id != current_plan.mission.id:
            raise ValueError("replan request mission does not match current plan")
        if request.project_id != current_plan.project.id:
            raise ValueError("replan request project does not match current plan")
        if plan_request.mission != current_plan.mission:
            raise ValueError("plan request mission does not match current plan")
        if plan_request.project != current_plan.project:
            raise ValueError("plan request project does not match current plan")
        if plan_request.architecture_rules != current_plan.architecture_rules:
            raise ValueError("plan request architecture rules do not match current plan")
        if plan_request.replan_policy != current_plan.replan_policy:
            raise ValueError("plan request replan policy does not match current plan")
        if plan_request.max_parallelism != current_plan.task_graph.max_parallelism:
            raise ValueError("plan request max_parallelism does not match current plan")
        if plan_request.max_tasks != current_plan.task_graph.max_tasks:
            raise ValueError("plan request max_tasks does not match current plan")
        if plan_request.max_dependencies_per_task != current_plan.task_graph.max_dependencies_per_task:
            raise ValueError("plan request dependency bound does not match current plan")
        if execution_state.project_id != current_plan.project.id:
            raise ValueError("execution state project does not match current plan")
        if execution_state.workspace_id != current_plan.project.workspace_id:
            raise ValueError("execution state workspace does not match current plan")
        if execution_state.plan_id != current_plan.plan_id:
            raise ValueError("execution state plan does not match current plan")
        if execution_state.plan_revision_id != parent_revision.revision_id:
            raise ValueError("execution state revision does not match parent revision")
        if execution_state.execution_lineage_id != parent_revision.execution_lineage_id:
            raise ValueError("execution lineage does not match parent revision")

        triggering_task = current_plan.task_graph.get_task(request.task_id)
        if triggering_task is None:
            raise ValueError("replan request task does not exist in current plan")
        if execution_state.task_state(request.task_id).status not in {
            TaskStatus.RUNNING,
            TaskStatus.FAILED,
            TaskStatus.BLOCKED,
        }:
            raise ValueError("replan request task is not in an admissible recovery state")

        expected_attempt = execution_state.replan_attempts + 1
        if request.replan_attempt != expected_attempt:
            raise ValueError("replan request attempt does not match durable execution state")

        specification = SemanticPlannerBoundary.plan(
            planner=planner,
            request=plan_request,
        )
        proposal = ReplanProposal(
            attempt=request.replan_attempt,
            tasks=specification.tasks,
        )
        BoundedReplanValidator.validate(
            request=plan_request,
            current_plan=current_plan,
            proposal=proposal,
        )

        candidate_plan_id = _candidate_plan_id(
            parent_revision_id=parent_revision.revision_id,
            request_id=request.request_id,
            tasks=specification,
        )
        if candidate_plan_id == current_plan.plan_id:
            raise ValueError("candidate plan id must differ from current plan")

        candidate_plan = ProjectPlanBuilder.build(
            plan_id=candidate_plan_id,
            request=plan_request,
            tasks=specification.tasks,
        )

        revision = ProjectPlanRevision.replan(
            parent=parent_revision,
            plan_id=candidate_plan.plan_id,
            triggering_task_id=request.task_id,
            triggering_request_id=request.request_id,
            replan_attempt=request.replan_attempt,
        )

        reconciliation = TaskGraphRevisionReconciliationBoundary().reconcile(
            current_plan.task_graph,
            candidate_plan.task_graph,
        )

        return ProjectReplanAdmissionResult(
            request_id=request.request_id,
            revision=revision,
            candidate_plan=candidate_plan,
            reconciliation=reconciliation,
        )
