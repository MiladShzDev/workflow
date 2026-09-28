from __future__ import annotations

from dataclasses import dataclass

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.domain.project_revision import ProjectRevisionTargetKind, ProjectTarget
from agent.domain.project_revision_transaction import (
    ProjectRevisionTransaction,
    ProjectRevisionTransactionStage,
)
from agent.domain.project_revision_execution_orchestration import (
    ProjectRevisionExecutionActivation,
)


class ProjectRevisionWorkspaceMutationError(ValueError):
    """Raised when a revision workspace mutation plan cannot be admitted safely."""


_WORKSPACE_MUTATION_ACTIONS = frozenset(
    {
        "create_file",
        "write_file",
        "delete_file",
        "move_file",
        "create_directory",
    }
)


@dataclass(frozen=True, slots=True)
class ProjectRevisionWorkspaceMutationPlan:
    """Immutable, canonical mutation plan bound to one committed revision.

    This object is an admission artifact only. It never executes an Action or
    mutates the workspace. Runtime validation and mutation remain owned by
    ActionValidator and ActionExecutor.
    """

    project_id: str
    workspace_id: str
    revision_id: str
    project_version: str
    plan_id: str
    target: ProjectTarget
    actions: tuple[ActionRequest, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.target, ProjectTarget):
            raise ProjectRevisionWorkspaceMutationError("target must be ProjectTarget")
        if self.target.project_id != self.project_id:
            raise ProjectRevisionWorkspaceMutationError("mutation target project does not match plan")
        if self.target.workspace_id != self.workspace_id:
            raise ProjectRevisionWorkspaceMutationError("mutation target workspace does not match plan")
        if self.target.project_version != self.project_version:
            raise ProjectRevisionWorkspaceMutationError("mutation target version does not match plan")
        if not isinstance(self.actions, tuple) or not self.actions:
            raise ProjectRevisionWorkspaceMutationError("mutation plan must contain at least one action")
        if any(not isinstance(action, ActionRequest) for action in self.actions):
            raise ProjectRevisionWorkspaceMutationError("mutation plan actions must be ActionRequest instances")
        if any(action.name not in _WORKSPACE_MUTATION_ACTIONS for action in self.actions):
            raise ProjectRevisionWorkspaceMutationError("mutation plan contains a non-workspace mutation action")
        canonical = ActionProtocol.normalize_many_strict(list(self.actions))
        if tuple(canonical) != self.actions:
            raise ProjectRevisionWorkspaceMutationError("mutation plan actions must be canonical and normalized")


class ProjectRevisionWorkspaceMutationBoundary:
    """Admit canonical workspace mutations for an already committed revision.

    The boundary binds mutation intent to the committed revision and execution
    activation, but delegates actual safety validation and execution to the
    existing ActionValidator/ActionExecutor chain.
    """

    def prepare(
        self,
        *,
        committed: ProjectRevisionTransaction,
        activation: ProjectRevisionExecutionActivation,
        target: ProjectTarget,
        actions: list[ActionRequest] | tuple[ActionRequest, ...],
    ) -> ProjectRevisionWorkspaceMutationPlan:
        if not isinstance(committed, ProjectRevisionTransaction):
            raise ProjectRevisionWorkspaceMutationError("committed must be a ProjectRevisionTransaction")
        if committed.stage is not ProjectRevisionTransactionStage.COMMITTED:
            raise ProjectRevisionWorkspaceMutationError("workspace mutation requires a COMMITTED revision")
        if not isinstance(activation, ProjectRevisionExecutionActivation):
            raise ProjectRevisionWorkspaceMutationError("activation must be ProjectRevisionExecutionActivation")
        if not isinstance(target, ProjectTarget):
            raise ProjectRevisionWorkspaceMutationError("target must be ProjectTarget")
        if target.kind not in {
            ProjectRevisionTargetKind.FILE,
            ProjectRevisionTargetKind.ARTIFACT,
            ProjectRevisionTargetKind.TASK,
            ProjectRevisionTargetKind.PROJECT,
        }:
            raise ProjectRevisionWorkspaceMutationError("target kind is not eligible for workspace mutation")
        state = committed.state
        if (
            activation.project_id != state.project_id
            or activation.workspace_id != state.workspace_id
            or activation.revision_id != state.revision_id
            or activation.project_version != state.project_version
            or activation.plan_id != activation.execution_state.plan_id
        ):
            raise ProjectRevisionWorkspaceMutationError("activation does not match committed revision")
        if target.project_id != state.project_id or target.workspace_id != state.workspace_id:
            raise ProjectRevisionWorkspaceMutationError("mutation target identity does not match committed revision")
        if target.project_version != state.project_version:
            raise ProjectRevisionWorkspaceMutationError("mutation target version does not match committed revision")
        try:
            canonical = tuple(ActionProtocol.normalize_many_strict(list(actions)))
        except (TypeError, ValueError) as exc:
            raise ProjectRevisionWorkspaceMutationError(
                "workspace mutation actions are not canonical executable actions"
            ) from exc
        if not canonical:
            raise ProjectRevisionWorkspaceMutationError("workspace mutation actions must not be empty")
        if any(action.name not in _WORKSPACE_MUTATION_ACTIONS for action in canonical):
            raise ProjectRevisionWorkspaceMutationError("workspace mutation plan contains an unsupported action")
        return ProjectRevisionWorkspaceMutationPlan(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            revision_id=state.revision_id,
            project_version=state.project_version,
            plan_id=activation.execution_state.plan_id,
            target=target,
            actions=canonical,
        )

from agent.actions.models import ActionExecutionResult
from agent.actions.executor import ActionExecutor
from agent.domain.task_graph_revision_reconciliation import (
    TaskGraphReconciliationResult,
    TaskGraphRevisionReconciliationBoundary,
)
from agent.domain.task_graph import TaskGraph
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore


@dataclass(frozen=True, slots=True)
class ProjectRevisionWorkspaceMutationExecutionResult:
    """Runtime result for one admitted revision mutation and its graph reconciliation."""

    plan: ProjectRevisionWorkspaceMutationPlan
    actions: tuple[ActionExecutionResult, ...]
    reconciliation: TaskGraphReconciliationResult | None
    success: bool

    def __post_init__(self) -> None:
        if not isinstance(self.plan, ProjectRevisionWorkspaceMutationPlan):
            raise ProjectRevisionWorkspaceMutationError("execution result plan must be a mutation plan")
        if not isinstance(self.actions, tuple):
            raise ProjectRevisionWorkspaceMutationError("execution result actions must be a tuple")
        if any(not isinstance(item, ActionExecutionResult) for item in self.actions):
            raise ProjectRevisionWorkspaceMutationError(
                "execution result actions must contain ActionExecutionResult instances"
            )
        if self.reconciliation is not None and not isinstance(
            self.reconciliation,
            TaskGraphReconciliationResult,
        ):
            raise ProjectRevisionWorkspaceMutationError(
                "execution result reconciliation must be a TaskGraphReconciliationResult"
            )
        if not isinstance(self.success, bool):
            raise ProjectRevisionWorkspaceMutationError("execution result success must be a bool")


class ProjectRevisionWorkspaceMutationExecutionBoundary:
    """Execute an admitted plan only after durable activation is revalidated.

    The durable execution-state checkpoint is checked immediately before any
    workspace action. Runtime validation and mutation remain owned by the
    existing ActionExecutor; graph reconciliation remains delegated to the
    existing pure reconciliation boundary. This class introduces neither
    filesystem authority nor a second execution/reconciliation engine.
    """

    def __init__(
        self,
        *,
        reconciliation: TaskGraphRevisionReconciliationBoundary | None = None,
    ) -> None:
        self._reconciliation = reconciliation or TaskGraphRevisionReconciliationBoundary()

    def execute(
        self,
        *,
        plan: ProjectRevisionWorkspaceMutationPlan,
        activation: ProjectRevisionExecutionActivation,
        state_store: ProjectExecutionStateStore,
        action_executor: ActionExecutor,
        old_graph: TaskGraph | None = None,
        new_graph: TaskGraph | None = None,
    ) -> ProjectRevisionWorkspaceMutationExecutionResult:
        if not isinstance(plan, ProjectRevisionWorkspaceMutationPlan):
            raise ProjectRevisionWorkspaceMutationError("plan must be ProjectRevisionWorkspaceMutationPlan")
        if not isinstance(activation, ProjectRevisionExecutionActivation):
            raise ProjectRevisionWorkspaceMutationError(
                "activation must be ProjectRevisionExecutionActivation"
            )
        if not isinstance(state_store, ProjectExecutionStateStore):
            raise ProjectRevisionWorkspaceMutationError(
                "state_store must be ProjectExecutionStateStore"
            )
        if not isinstance(action_executor, ActionExecutor):
            raise ProjectRevisionWorkspaceMutationError("action_executor must be ActionExecutor")
        current = state_store.load()
        if current is None:
            raise ProjectRevisionWorkspaceMutationError(
                "workspace mutation requires a durably activated execution state"
            )
        if current != activation.execution_state:
            raise ProjectRevisionWorkspaceMutationError(
                "durable execution state does not match revision activation"
            )
        if (
            plan.project_id != activation.project_id
            or plan.workspace_id != activation.workspace_id
            or plan.revision_id != activation.revision_id
            or plan.project_version != activation.project_version
            or plan.plan_id != activation.plan_id
        ):
            raise ProjectRevisionWorkspaceMutationError(
                "mutation plan does not match revision activation"
            )
        if (old_graph is None) != (new_graph is None):
            raise ProjectRevisionWorkspaceMutationError(
                "old_graph and new_graph must be provided together"
            )
        if old_graph is not None and not isinstance(old_graph, TaskGraph):
            raise ProjectRevisionWorkspaceMutationError("old_graph must be TaskGraph")
        if new_graph is not None and not isinstance(new_graph, TaskGraph):
            raise ProjectRevisionWorkspaceMutationError("new_graph must be TaskGraph")

        results: list[ActionExecutionResult] = []
        for request in plan.actions:
            result = action_executor.execute(request)
            execution = ActionExecutionResult(
                request=request,
                result=result,
            )
            results.append(execution)
            if not result.success:
                return ProjectRevisionWorkspaceMutationExecutionResult(
                    plan=plan,
                    actions=tuple(results),
                    reconciliation=None,
                    success=False,
                )

        reconciliation = None
        if old_graph is not None and new_graph is not None:
            reconciliation = self._reconciliation.reconcile(old_graph, new_graph)

        return ProjectRevisionWorkspaceMutationExecutionResult(
            plan=plan,
            actions=tuple(results),
            reconciliation=reconciliation,
            success=True,
        )
