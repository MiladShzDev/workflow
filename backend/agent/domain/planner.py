from __future__ import annotations

from dataclasses import dataclass, field

from agent.domain.task_output_contract import TaskOutputContract

from agent.domain.architecture_plan import ProjectArchitecturePlan
from agent.domain.models import Mission, Project, Task
from agent.domain.task_graph import DEFAULT_MAX_DEPENDENCIES_PER_TASK, DEFAULT_MAX_TASKS, TaskGraph

MAX_ARCHITECTURE_RULES = 32
MAX_ARCHITECTURE_RULE_CHARS = 400
MAX_REPLAN_ATTEMPTS = 8
MAX_REPLAN_TASK_ADDITIONS = DEFAULT_MAX_TASKS


def _required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    return value


def _bounded_unique_texts(values: tuple[str, ...], *, field_name: str, max_items: int, max_chars: int) -> tuple[str, ...]:
    values = tuple(values)
    if len(values) > max_items:
        raise ValueError(f"{field_name} exceeds its maximum size")
    normalized = tuple(_required_text(value, field_name) for value in values)
    if any(len(value) > max_chars for value in normalized):
        raise ValueError(f"{field_name} contains an item that is too long")
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"{field_name} must not contain duplicates")
    return normalized


@dataclass(frozen=True, slots=True)
class ReplanPolicy:
    max_attempts: int = 0
    max_task_additions: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.max_attempts, int) or not 0 <= self.max_attempts <= MAX_REPLAN_ATTEMPTS:
            raise ValueError(f"replan_policy.max_attempts must be between 0 and {MAX_REPLAN_ATTEMPTS}")
        if not isinstance(self.max_task_additions, int) or not 0 <= self.max_task_additions <= MAX_REPLAN_TASK_ADDITIONS:
            raise ValueError("replan_policy.max_task_additions is outside the allowed bound")


@dataclass(frozen=True, slots=True)
class ProjectPlanRequest:
    mission: Mission
    project: Project
    architecture_rules: tuple[str, ...] = field(default_factory=tuple)
    max_parallelism: int = 1
    max_tasks: int = DEFAULT_MAX_TASKS
    max_dependencies_per_task: int = DEFAULT_MAX_DEPENDENCIES_PER_TASK
    replan_policy: ReplanPolicy = field(default_factory=ReplanPolicy)
    architecture_plan: ProjectArchitecturePlan | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.mission, Mission):
            raise ValueError("plan_request.mission must be a Mission")
        if not isinstance(self.project, Project):
            raise ValueError("plan_request.project must be a Project")
        if self.mission.project_id != self.project.id:
            raise ValueError("mission and project ids must match")
        rules = _bounded_unique_texts(tuple(self.architecture_rules), field_name="plan_request.architecture_rules", max_items=MAX_ARCHITECTURE_RULES, max_chars=MAX_ARCHITECTURE_RULE_CHARS)
        if self.architecture_plan is not None:
            if not isinstance(self.architecture_plan, ProjectArchitecturePlan):
                raise ValueError("plan_request.architecture_plan must be a ProjectArchitecturePlan")
            if not self.architecture_plan.matches_project(self.project):
                raise ValueError("plan_request.architecture_plan does not match project identity")
            if rules and rules != self.architecture_plan.architecture_rules:
                raise ValueError("plan_request.architecture_rules must match architecture_plan")
            if not rules:
                rules = self.architecture_plan.architecture_rules
        object.__setattr__(self, "architecture_rules", rules)
        if not isinstance(self.replan_policy, ReplanPolicy):
            raise ValueError("plan_request.replan_policy must be a ReplanPolicy")
        if not isinstance(self.max_tasks, int) or not 1 <= self.max_tasks <= DEFAULT_MAX_TASKS:
            raise ValueError(f"plan_request.max_tasks must be between 1 and {DEFAULT_MAX_TASKS}")
        if not isinstance(self.max_dependencies_per_task, int) or not 0 <= self.max_dependencies_per_task <= DEFAULT_MAX_DEPENDENCIES_PER_TASK:
            raise ValueError("plan_request.max_dependencies_per_task is outside the allowed bound")
        if not isinstance(self.max_parallelism, int) or not 1 <= self.max_parallelism <= self.max_tasks:
            raise ValueError("plan_request.max_parallelism must be between 1 and max_tasks")


@dataclass(frozen=True, slots=True)
class ProjectPlan:
    plan_id: str
    mission: Mission
    project: Project
    task_graph: TaskGraph
    architecture_rules: tuple[str, ...] = field(default_factory=tuple)
    replan_policy: ReplanPolicy = field(default_factory=ReplanPolicy)
    architecture_plan: ProjectArchitecturePlan | None = None
    output_contracts: tuple[TaskOutputContract, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        _required_text(self.plan_id, "project_plan.plan_id")
        if not isinstance(self.mission, Mission):
            raise ValueError("project_plan.mission must be a Mission")
        if not isinstance(self.project, Project):
            raise ValueError("project_plan.project must be a Project")
        if self.mission.project_id != self.project.id:
            raise ValueError("mission and project ids must match")
        if not isinstance(self.task_graph, TaskGraph):
            raise ValueError("project_plan.task_graph must be a TaskGraph")
        if self.task_graph.mission_id != self.mission.id:
            raise ValueError("task_graph mission does not match the plan")
        if self.task_graph.project_id != self.project.id:
            raise ValueError("task_graph project does not match the plan")
        rules = _bounded_unique_texts(tuple(self.architecture_rules), field_name="project_plan.architecture_rules", max_items=MAX_ARCHITECTURE_RULES, max_chars=MAX_ARCHITECTURE_RULE_CHARS)
        if self.architecture_plan is not None:
            if not isinstance(self.architecture_plan, ProjectArchitecturePlan):
                raise ValueError("project_plan.architecture_plan must be a ProjectArchitecturePlan")
            if not self.architecture_plan.matches_project(self.project):
                raise ValueError("project_plan.architecture_plan does not match project identity")
            if rules and rules != self.architecture_plan.architecture_rules:
                raise ValueError("project_plan.architecture_rules must match architecture_plan")
            if not rules:
                rules = self.architecture_plan.architecture_rules
        object.__setattr__(self, "architecture_rules", rules)
        if not isinstance(self.replan_policy, ReplanPolicy):
            raise ValueError("project_plan.replan_policy must be a ReplanPolicy")
        contracts = tuple(self.output_contracts)
        if any(not isinstance(item, TaskOutputContract) for item in contracts):
            raise ValueError("project_plan.output_contracts must contain TaskOutputContract instances")
        if len({item.task_id for item in contracts}) != len(contracts):
            raise ValueError("project_plan.output_contracts must not contain duplicate task ids")
        if contracts and {item.task_id for item in contracts} != set(self.task_graph.task_ids):
            raise ValueError("project_plan.output_contracts must cover every task exactly once")
        object.__setattr__(self, "output_contracts", tuple(sorted(contracts, key=lambda item: item.task_id)))

    @classmethod
    def from_tasks(
        cls, *, plan_id: str, mission: Mission, project: Project, tasks: list[Task] | tuple[Task, ...],
        architecture_rules: tuple[str, ...] = (), architecture_plan: ProjectArchitecturePlan | None = None,
        max_parallelism: int = 1, max_tasks: int = DEFAULT_MAX_TASKS,
        max_dependencies_per_task: int = DEFAULT_MAX_DEPENDENCIES_PER_TASK,
        replan_policy: ReplanPolicy | None = None,
        output_contracts: tuple[TaskOutputContract, ...] = (),
    ) -> "ProjectPlan":
        graph = TaskGraph.from_tasks(
            graph_id=f"{plan_id}:task-graph", mission_id=mission.id, project_id=project.id,
            tasks=tasks, max_parallelism=max_parallelism, max_tasks=max_tasks,
            max_dependencies_per_task=max_dependencies_per_task,
        )
        return cls(
            plan_id=plan_id, mission=mission, project=project, task_graph=graph,
            architecture_rules=architecture_rules, architecture_plan=architecture_plan,
            replan_policy=replan_policy or ReplanPolicy(),
            output_contracts=output_contracts,
        )
