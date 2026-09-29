from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import TaskStatus
from agent.domain.project_execution_model import (
    ProjectBatch,
    ProjectExecutionModel,
    ProjectPhase,
)
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_replan_admission import ProjectReplanAdmissionResult
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore


MAX_REVISED_MODEL_PHASES = 32
MAX_REVISED_MODEL_BATCHES = 256


@dataclass(frozen=True, slots=True)
class ProjectRevisedExecutionActivation:
    revision: ProjectPlanRevision
    model: ProjectExecutionModel
    state: ProjectExecutionState
    preserved_task_ids: tuple[str, ...]
    invalidated_task_ids: tuple[str, ...]
    removed_task_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.revision, ProjectPlanRevision):
            raise ValueError("activation.revision must be a ProjectPlanRevision")
        if not isinstance(self.model, ProjectExecutionModel):
            raise ValueError("activation.model must be a ProjectExecutionModel")
        if not isinstance(self.state, ProjectExecutionState):
            raise ValueError("activation.state must be a ProjectExecutionState")
        if self.state.plan_id != self.revision.plan_id:
            raise ValueError("activation state plan must match revision")
        if self.state.plan_revision_id != self.revision.revision_id:
            raise ValueError("activation state revision must match revision")
        if self.state.execution_lineage_id != self.revision.execution_lineage_id:
            raise ValueError("activation state lineage must match revision")
        if self.model.plan_id != self.revision.plan_id:
            raise ValueError("activation model plan must match revision")


class ProjectRevisedExecutionModelComposer:
    """Build the deterministic execution model for an admitted candidate plan."""

    @staticmethod
    def compose(
        *,
        plan,
        project_id: str,
    ) -> ProjectExecutionModel:
        from agent.domain.planner import ProjectPlan

        if not isinstance(plan, ProjectPlan):
            raise ValueError("plan must be a ProjectPlan")
        if plan.project.id != project_id:
            raise ValueError("candidate plan project does not match active project")

        order = plan.task_graph.topological_order()
        depth: dict[str, int] = {}
        for task_id in order:
            task = plan.task_graph.get_task(task_id)
            if task is None:
                raise ValueError("candidate graph topological order contains an unknown task")
            depth[task_id] = (
                1
                + max((depth[dependency_id] for dependency_id in task.depends_on), default=0)
            )

        levels: dict[int, list[str]] = {}
        for task_id in order:
            levels.setdefault(depth[task_id], []).append(task_id)

        if len(levels) > MAX_REVISED_MODEL_PHASES:
            raise ValueError("candidate execution model exceeds maximum phase depth")
        if len(levels) > MAX_REVISED_MODEL_BATCHES:
            raise ValueError("candidate execution model exceeds maximum batch count")

        phases: list[ProjectPhase] = []
        batches: list[ProjectBatch] = []
        for phase_order, level in enumerate(sorted(levels), start=1):
            task_ids = tuple(sorted(levels[level], key=lambda task_id: order.index(task_id)))
            phase_id = f"{plan.plan_id}:phase:{phase_order}"
            batch_id = f"{plan.plan_id}:batch:{phase_order}"
            phases.append(ProjectPhase(phase_id, phase_order, (batch_id,)))
            batches.append(ProjectBatch(batch_id, phase_id, 1, task_ids))

        return ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=tuple(phases),
            batches=tuple(batches),
        )


class ProjectRevisedExecutionStateMaterializer:
    """Materialize and durably activate one admitted project-plan revision."""

    @staticmethod
    def materialize(
        *,
        current_model: ProjectExecutionModel,
        current_state: ProjectExecutionState,
        admission: ProjectReplanAdmissionResult,
    ) -> ProjectRevisedExecutionActivation:
        if not isinstance(current_model, ProjectExecutionModel):
            raise ValueError("current_model must be a ProjectExecutionModel")
        if not isinstance(current_state, ProjectExecutionState):
            raise ValueError("current_state must be a ProjectExecutionState")
        if not isinstance(admission, ProjectReplanAdmissionResult):
            raise ValueError("admission must be a ProjectReplanAdmissionResult")

        revision = admission.revision
        candidate = admission.candidate_plan
        reconciliation = admission.reconciliation

        if revision.parent_plan_id != current_model.plan_id:
            raise ValueError("revision parent plan does not match active model")
        if revision.parent_plan_id != current_state.plan_id:
            raise ValueError("revision parent plan does not match durable state")
        if revision.parent_revision_id != current_state.plan_revision_id:
            raise ValueError("revision parent does not match durable state revision")
        if revision.project_id != current_model.project_id:
            raise ValueError("revision project does not match active model")
        if revision.project_id != current_state.project_id:
            raise ValueError("revision project does not match durable state")
        if revision.workspace_id != current_state.workspace_id:
            raise ValueError("revision workspace does not match durable state")
        if revision.execution_lineage_id != current_state.execution_lineage_id:
            raise ValueError("revision execution lineage cannot change")
        if candidate.project.id != current_model.project_id:
            raise ValueError("candidate project does not match active model")
        if candidate.project.workspace_id != current_state.workspace_id:
            raise ValueError("candidate workspace does not match durable state")
        if reconciliation.old_graph_id != current_model.task_graph.id:
            raise ValueError("reconciliation must start from the active graph")
        if reconciliation.new_graph_id != candidate.task_graph.id:
            raise ValueError("reconciliation must target the candidate graph")
        expected_attempt = current_state.replan_attempts + 1
        if revision.replan_attempt != expected_attempt:
            raise ValueError("revision replan attempt does not match durable state")
        if revision.replan_attempt > candidate.replan_policy.max_attempts:
            raise ValueError("replan attempt exceeds candidate policy")

        model = ProjectRevisedExecutionModelComposer.compose(
            plan=candidate,
            project_id=current_model.project_id,
        )

        if revision.replan_attempt > current_state.recovery_attempts:
            raise ValueError("replan attempt exceeds durable recovery budget")

        old_tasks = {task.task_id: task for task in current_state.tasks}
        classifications = {
            item.task_id: item.classification for item in reconciliation.reconciliations
        }
        preserved: list[str] = []
        invalidated: list[str] = []
        task_states: list[ProjectTaskExecutionState] = []

        for task in candidate.task_graph.tasks:
            classification = classifications.get(task.id)
            if classification is None:
                raise ValueError("candidate task is missing reconciliation lineage")

            old_state = old_tasks.get(task.id)
            if classification.value == "added" and old_state is None:
                task_states.append(
                    ProjectTaskExecutionState(
                        task_id=task.id,
                        status=TaskStatus.PENDING,
                        attempt_count=0,
                        last_error=None,
                        verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
                        verification_reason=None,
                    )
                )
                continue

            if old_state is None:
                raise ValueError("candidate task is missing durable execution state")

            if (
                classification.value == "unchanged"
                and old_state.status is TaskStatus.COMPLETED
                and old_state.verification_status is ProjectExecutionVerificationStatus.VERIFIED
            ):
                task_states.append(old_state)
                preserved.append(task.id)
                continue

            task_states.append(
                ProjectTaskExecutionState(
                    task_id=task.id,
                    status=TaskStatus.PENDING,
                    attempt_count=0,
                    last_error=None,
                    verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
                    verification_reason=None,
                )
            )
            invalidated.append(task.id)

        first_task_id = model.task_graph.topological_order()[0]
        phase_id, batch_id = ProjectRevisedExecutionStateMaterializer._task_location(
            model, first_task_id
        )
        state = ProjectExecutionState(
            project_id=current_state.project_id,
            workspace_id=current_state.workspace_id,
            plan_id=revision.plan_id,
            status=ProjectExecutionStatus.READY,
            current_phase_id=phase_id,
            current_batch_id=batch_id,
            active_task_id=None,
            tasks=tuple(task_states),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            verification_reason=None,
            # Recovery attempts are generation-local. A successfully activated
            # revision starts a fresh recovery budget while the durable replan
            # counter remains monotonic across the project lineage.
            recovery_attempts=0,
            replan_attempts=revision.replan_attempt,
            plan_revision_id=revision.revision_id,
            execution_lineage_id=revision.execution_lineage_id,
            active_revision=revision,
        )

        if state.plan_id != model.plan_id:
            raise ValueError("materialized state/model plan identity mismatch")
        if state.plan_revision_id != revision.revision_id:
            raise ValueError("materialized state/revision identity mismatch")

        return ProjectRevisedExecutionActivation(
            revision=revision,
            model=model,
            state=state,
            preserved_task_ids=tuple(sorted(preserved)),
            invalidated_task_ids=tuple(sorted(invalidated)),
            removed_task_ids=reconciliation.removed_task_ids,
        )

    @staticmethod
    def activate(
        *,
        current_model: ProjectExecutionModel,
        current_state: ProjectExecutionState,
        admission: ProjectReplanAdmissionResult,
        state_store: ProjectExecutionStateStore,
    ) -> ProjectRevisedExecutionActivation:
        if not isinstance(state_store, ProjectExecutionStateStore):
            raise ValueError("state_store must be ProjectExecutionStateStore")
        activation = ProjectRevisedExecutionStateMaterializer.materialize(
            current_model=current_model,
            current_state=current_state,
            admission=admission,
        )
        state_store.save(activation.state)
        return activation

    @staticmethod
    def _task_location(
        model: ProjectExecutionModel,
        task_id: str,
    ) -> tuple[str, str]:
        for batch in model.batches:
            if task_id in batch.task_ids:
                return batch.phase_id, batch.id
        raise ValueError(f"task is not assigned to a project batch: {task_id}")
