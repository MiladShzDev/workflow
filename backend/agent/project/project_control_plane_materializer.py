from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
from typing import Any

from agent.domain.architecture_plan import ProjectArchitecturePlan, TechnologySelection
from agent.domain.models import Mission, MissionStatus, Project, ProjectStatus, Task, TaskStatus
from agent.domain.planner import ProjectPlan, ProjectPlanRequest, ReplanPolicy
from agent.domain.planner_builder import PlannedTaskSpec, ProjectPlanBuilder
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.provider_project_planning import ValidatedProviderProjectPlan
from agent.domain.task_output_contract import TaskOutputContract, TaskOutputContractBinding, TaskOutputMode
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_manager import ProjectManager
from agent.workspace import WorkspaceManager


PROJECT_CONTROL_PLANE_SCHEMA_VERSION = 1
_CONTROL_PLANE_KEY = "control_plane"


class ProjectMaterializationConflict(ValueError):
    """Raised when durable Project identity or plan state conflicts with admission."""


@dataclass(frozen=True, slots=True)
class ProjectMaterializationResult:
    materialized: ValidatedProviderProjectPlan
    created: bool


class ProjectControlPlaneMaterializer:
    """Persist one validated Project plan through the canonical ProjectManager seam.

    This boundary owns validated plan persistence and lifecycle state only. It
    writes into an initialized Workspace, but never creates the Workspace, executes
    a Task, routes a provider, or invokes the ProjectExecutionLoop.
    """

    def __init__(
        self,
        project_manager: ProjectManager,
        workspace_manager: WorkspaceManager | None = None,
    ) -> None:
        if not isinstance(project_manager, ProjectManager):
            raise TypeError("project_manager must be ProjectManager")
        if workspace_manager is not None and not isinstance(workspace_manager, WorkspaceManager):
            raise TypeError("workspace_manager must be WorkspaceManager")
        self._project_manager = project_manager
        self._workspace_manager = workspace_manager

    def load(
        self,
        *,
        project_id: str,
    ) -> ValidatedProviderProjectPlan | None:
        """Reconstruct the admitted Project plan from durable control-plane state."""
        payload = self._project_manager.load_control_plane(project_id)
        if payload is None:
            return None
        return self._decode(payload)

    def materialize(
        self,
        *,
        validated_plan: ValidatedProviderProjectPlan,
    ) -> ProjectMaterializationResult:
        if not isinstance(validated_plan, ValidatedProviderProjectPlan):
            raise TypeError("validated_plan must be ValidatedProviderProjectPlan")

        payload = self._encode(validated_plan)
        existing = self._project_manager.load_control_plane(
            validated_plan.plan.project.id,
        )
        if existing is not None:
            existing_plan = {key: value for key, value in existing.items() if key != "lifecycle_status"}
            if existing_plan != payload:
                raise ProjectMaterializationConflict(
                    "project already has a conflicting durable control-plane plan"
                )
            payload = existing
            self._persist_workspace_files(payload)
            if self.lifecycle_status(validated_plan.plan.project.id) is None:
                self.set_lifecycle_status(validated_plan.plan.project.id, "planning_review_required")
            return ProjectMaterializationResult(
                materialized=self._decode(payload),
                created=False,
            )

        snapshot = self._project_manager.snapshot_project(
            validated_plan.plan.project.id,
        )
        self._validate_existing_project_identity(
            snapshot,
            validated_plan,
        )
        self._project_manager.persist_control_plane(
            validated_plan.plan.project.id,
            workspace_id=validated_plan.plan.project.workspace_id,
            mission_id=validated_plan.plan.mission.id,
            objective=validated_plan.plan.mission.objective,
            control_plane=payload,
        )
        self._persist_workspace_files(payload)
        self.set_lifecycle_status(
            validated_plan.plan.project.id,
            "planning_review_required",
        )
        return ProjectMaterializationResult(
            materialized=self._decode(payload),
            created=True,
        )

    def reconcile_workspace_files(self, project_id: str) -> ValidatedProviderProjectPlan:
        """Read the canonical plan and verify/restore its immutable review-file projection."""
        payload = self._project_manager.load_control_plane(project_id)
        if payload is None:
            raise ProjectMaterializationConflict("project control-plane plan was not found")
        self._persist_workspace_files(payload, repair_project_plan_file=True)
        return self._decode(payload)

    def _persist_workspace_files(
        self,
        payload: dict[str, Any],
        *,
        repair_project_plan_file: bool = False,
    ) -> None:
        if self._workspace_manager is None:
            return
        project = payload.get("project")
        if not isinstance(project, dict):
            raise ProjectMaterializationConflict("project metadata is malformed")
        plan_payload = {key: value for key, value in payload.items() if key != "lifecycle_status"}
        if repair_project_plan_file:
            self._workspace_manager.persist_project_plan_files(
                project["id"],
                project["workspace_id"],
                plan_payload,
                repair_project_plan_file=True,
            )
        else:
            self._workspace_manager.persist_project_plan_files(
                project["id"],
                project["workspace_id"],
                plan_payload,
            )

    def lifecycle_status(self, project_id: str) -> str | None:
        payload = self._project_manager.load_control_plane(project_id)
        if payload is None:
            return None
        status = payload.get("lifecycle_status")
        return status if isinstance(status, str) else None

    def set_lifecycle_status(self, project_id: str, status: str) -> None:
        allowed = {
            "planning_review_required", "building", "verifying", "completed",
            "failed", "cancelled", "partial", "recovery_required", "blocked",
        }
        if status not in allowed:
            raise ValueError("project lifecycle status is invalid")
        payload = self._project_manager.load_control_plane(project_id)
        if payload is None:
            raise ProjectMaterializationConflict("project control-plane plan was not found")
        current = payload.get("lifecycle_status")
        transitions = {
            None: {"planning_review_required"},
            "planning_review_required": {"building", "cancelled"},
            "building": {"verifying", "completed", "failed", "cancelled", "partial", "recovery_required", "blocked"},
            # A restarted backend may resume a durable execution that was
            # interrupted during verification; the execution application then
            # replays/reconciles its persisted verification state.
            "verifying": {"building", "completed", "failed", "cancelled", "partial", "recovery_required", "blocked"},
            "recovery_required": {"building", "blocked"},
            "blocked": {"building", "cancelled"},
            "partial": {"building", "cancelled"},
            "failed": {"building", "cancelled"},
            "cancelled": {"building"},
            "completed": set(),
        }
        if current == status:
            return
        if status not in transitions.get(current, set()):
            raise ProjectMaterializationConflict(
                f"invalid project lifecycle transition: {current!r} -> {status!r}"
            )
        project = payload["project"]
        mission = payload["mission"]
        payload["lifecycle_status"] = status
        self._project_manager.persist_control_plane(
            project_id,
            workspace_id=project["workspace_id"],
            mission_id=mission["id"],
            objective=mission["objective"],
            control_plane=payload,
        )
        if self._workspace_manager is not None:
            self._workspace_manager.persist_project_lifecycle_state(
                project_id,
                project["workspace_id"],
                status,
            )

    @staticmethod
    def _validate_existing_project_identity(
        snapshot: dict[str, Any] | None,
        validated_plan: ValidatedProviderProjectPlan,
    ) -> None:
        if snapshot is None:
            return
        project = snapshot.get("project")
        if not isinstance(project, dict):
            raise ProjectMaterializationConflict("existing Project metadata is malformed")
        expected = validated_plan.plan.project
        existing_workspace = project.get("workspace_id")
        existing_mission = project.get("mission_id")
        if existing_workspace is not None and existing_workspace != expected.workspace_id:
            raise ProjectMaterializationConflict("existing workspace identity conflicts")
        if existing_mission is not None and existing_mission != validated_plan.plan.mission.id:
            raise ProjectMaterializationConflict("existing mission identity conflicts")

    @classmethod
    def _encode(cls, validated: ValidatedProviderProjectPlan) -> dict[str, Any]:
        plan = validated.plan
        graph = plan.task_graph
        model = validated.execution_model
        routing = validated.routing_requirements
        output_contracts = plan.output_contracts or validated.output_contracts.contracts

        if model.plan_id != plan.plan_id or model.project_id != plan.project.id:
            raise ValueError("validated execution model identity mismatch")
        if not routing.matches_model(model, plan.project.workspace_id):
            raise ValueError("validated routing requirements do not match execution model")

        return {
            "schema_version": PROJECT_CONTROL_PLANE_SCHEMA_VERSION,
            "plan_id": plan.plan_id,
            "project_intent": validated.project_intent,
            "mission_objective": validated.mission_objective,
            "architecture_intent": list(validated.architecture_intent),
            "architecture_rules": list(plan.architecture_rules),
            "architecture_plan": (
                {
                    "plan_id": validated.architecture_plan.plan_id,
                    "project_id": validated.architecture_plan.project_id,
                    "workspace_id": validated.architecture_plan.workspace_id,
                    "technology_selections": [
                        {"category": item.category, "name": item.name, "version": item.version}
                        for item in validated.architecture_plan.technology_selections
                    ],
                    "structure_constraints": list(validated.architecture_plan.structure_constraints),
                    "architecture_rules": list(validated.architecture_plan.architecture_rules),
                    "required_phases": list(validated.architecture_plan.required_phases),
                    "required_capabilities": list(validated.architecture_plan.required_capabilities),
                    "verification_expectations": list(validated.architecture_plan.verification_expectations),
                }
                if validated.architecture_plan is not None else None
            ),
            "documentation_intent": [
                {
                    "relative_path": item.relative_path,
                    "purpose": item.purpose,
                    "phase_id": item.phase_id,
                    "batch_id": item.batch_id,
                    "task_id": item.task_id,
                    "content_responsibility": item.content_responsibility,
                    "verification_expectation": item.verification_expectation,
                }
                for item in validated.documentation_intent
            ],
            "execution_constraints": list(validated.execution_constraints),
            "verification_intent": list(validated.verification_intent),
            "output_contracts": [
                {
                    "task_id": item.task_id,
                    "relative_path": item.relative_path,
                    "mode": item.mode.value,
                    "section": item.section,
                    "symbol": item.symbol,
                    "format_id": item.format_id,
                    "expected_prior_sha256": item.expected_prior_sha256,
                }
                for item in output_contracts
            ],
            "project": {
                "id": plan.project.id,
                "name": plan.project.name,
                "workspace_id": plan.project.workspace_id,
                "status": plan.project.status.value,
            },
            "mission": {
                "id": plan.mission.id,
                "project_id": plan.mission.project_id,
                "title": plan.mission.title,
                "objective": plan.mission.objective,
                "acceptance_criteria": list(plan.mission.acceptance_criteria),
                "status": plan.mission.status.value,
            },
            "task_graph": {
                "id": graph.id,
                "mission_id": graph.mission_id,
                "project_id": graph.project_id,
                "max_parallelism": graph.max_parallelism,
                "max_tasks": graph.max_tasks,
                "max_dependencies_per_task": graph.max_dependencies_per_task,
                "tasks": [
                    {
                        "id": task.id,
                        "mission_id": task.mission_id,
                        "project_id": task.project_id,
                        "title": task.title,
                        "description": task.description,
                        "acceptance_criteria": list(task.acceptance_criteria),
                        "depends_on": list(task.depends_on),
                        "status": task.status.value,
                    }
                    for task in graph.tasks
                ],
            },
            "phases": [
                {"id": phase.id, "order": phase.order, "batch_ids": list(phase.batch_ids)}
                for phase in model.phases
            ],
            "batches": [
                {
                    "id": batch.id,
                    "phase_id": batch.phase_id,
                    "order": batch.order,
                    "task_ids": list(batch.task_ids),
                }
                for batch in model.batches
            ],
            "routing_requirements": [
                {
                    "task_id": item.task_id,
                    "required_capabilities": list(item.required_capabilities),
                    "modality": item.modality,
                    "min_context_capacity": item.min_context_capacity,
                    "complexity": item.complexity,
                    "min_reliability": item.min_reliability,
                    "max_latency_ms": item.max_latency_ms,
                }
                for item in routing.requirements
            ],
            "replan_policy": {
                "max_attempts": plan.replan_policy.max_attempts,
                "max_task_additions": plan.replan_policy.max_task_additions,
            },
        }

    @classmethod
    def _decode(cls, payload: dict[str, Any]) -> ValidatedProviderProjectPlan:
        if not isinstance(payload, dict) or payload.get("schema_version") != PROJECT_CONTROL_PLANE_SCHEMA_VERSION:
            raise ProjectMaterializationConflict("durable Project control-plane schema is invalid")

        project_payload = payload["project"]
        mission_payload = payload["mission"]
        graph_payload = payload["task_graph"]

        project = Project(
            id=project_payload["id"],
            name=project_payload["name"],
            workspace_id=project_payload["workspace_id"],
            status=ProjectStatus(project_payload["status"]),
        )
        mission = Mission(
            id=mission_payload["id"],
            project_id=mission_payload["project_id"],
            title=mission_payload["title"],
            objective=mission_payload["objective"],
            acceptance_criteria=tuple(mission_payload["acceptance_criteria"]),
            status=MissionStatus(mission_payload["status"]),
        )
        specs = tuple(
            PlannedTaskSpec(
                id=item["id"],
                title=item["title"],
                description=item["description"],
                acceptance_criteria=tuple(item["acceptance_criteria"]),
                depends_on=tuple(item["depends_on"]),
            )
            for item in graph_payload["tasks"]
        )
        request_max_tasks = graph_payload["max_tasks"]
        plan = ProjectPlanBuilder.build(
            plan_id=payload["plan_id"],
            request=ProjectPlanRequest(
                mission=mission,
                project=project,
                max_parallelism=graph_payload["max_parallelism"],
                max_tasks=request_max_tasks,
                max_dependencies_per_task=graph_payload["max_dependencies_per_task"],
                replan_policy=ReplanPolicy(**payload["replan_policy"]),
            ),
            tasks=specs,
        )
        if any(task.status is not TaskStatus.PENDING for task in plan.task_graph.tasks):
            plan = ProjectPlan.from_tasks(
                plan_id=plan.plan_id,
                mission=mission,
                project=project,
                tasks=tuple(
                    Task(
                        id=item["id"],
                        mission_id=item["mission_id"],
                        project_id=item["project_id"],
                        title=item["title"],
                        description=item["description"],
                        acceptance_criteria=tuple(item["acceptance_criteria"]),
                        depends_on=tuple(item["depends_on"]),
                        status=TaskStatus(item["status"]),
                    )
                    for item in graph_payload["tasks"]
                ),
                max_parallelism=graph_payload["max_parallelism"],
                max_tasks=request_max_tasks,
                max_dependencies_per_task=graph_payload["max_dependencies_per_task"],
                replan_policy=ReplanPolicy(**payload["replan_policy"]),
            )

        architecture_payload = payload.get("architecture_plan")
        architecture_plan = None
        if architecture_payload is not None:
            if not isinstance(architecture_payload, dict):
                raise ProjectMaterializationConflict("durable architecture plan is malformed")
            architecture_plan = ProjectArchitecturePlan(
                plan_id=architecture_payload["plan_id"],
                project_id=architecture_payload["project_id"],
                workspace_id=architecture_payload["workspace_id"],
                technology_selections=tuple(
                    TechnologySelection(
                        category=item["category"], name=item["name"], version=item.get("version")
                    )
                    for item in architecture_payload["technology_selections"]
                ),
                structure_constraints=tuple(architecture_payload.get("structure_constraints", [])),
                architecture_rules=tuple(architecture_payload.get("architecture_rules", [])),
                required_phases=tuple(architecture_payload.get("required_phases", [])),
                required_capabilities=tuple(architecture_payload.get("required_capabilities", [])),
                verification_expectations=tuple(architecture_payload.get("verification_expectations", [])),
            )
            if not architecture_plan.matches_project(project):
                raise ProjectMaterializationConflict("durable architecture plan identity conflicts")

        from agent.domain.provider_project_planning import ProjectDocumentationIntent
        documentation_payload = payload.get("documentation_intent", [])
        if not isinstance(documentation_payload, list):
            raise ProjectMaterializationConflict("durable documentation intent is malformed")
        documentation_intent = tuple(
            ProjectDocumentationIntent(
                relative_path=item["relative_path"],
                purpose=item["purpose"],
                phase_id=item["phase_id"],
                batch_id=item["batch_id"],
                task_id=item["task_id"],
                content_responsibility=item["content_responsibility"],
                verification_expectation=item["verification_expectation"],
            )
            for item in documentation_payload
        )

        output_contracts = TaskOutputContractBinding(
            contracts=tuple(
                TaskOutputContract(
                    task_id=item["task_id"],
                    relative_path=item["relative_path"],
                    mode=TaskOutputMode(item["mode"]),
                    section=item.get("section"),
                    symbol=item.get("symbol"),
                    format_id=item.get("format_id"),
                    expected_prior_sha256=item.get("expected_prior_sha256"),
                )
                for item in payload.get("output_contracts", [])
            )
        )
        plan = replace(
            plan,
            output_contracts=output_contracts.contracts,
            architecture_rules=tuple(payload.get("architecture_rules", [])),
            architecture_plan=architecture_plan,
        )
        model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=tuple(
                ProjectPhase(
                    id=item["id"],
                    order=item["order"],
                    batch_ids=tuple(item["batch_ids"]),
                )
                for item in payload["phases"]
            ),
            batches=tuple(
                ProjectBatch(
                    id=item["id"],
                    phase_id=item["phase_id"],
                    order=item["order"],
                    task_ids=tuple(item["task_ids"]),
                )
                for item in payload["batches"]
            ),
        )
        task_to_batch = {task_id: batch.id for batch in model.batches for task_id in batch.task_ids}
        output_by_task = {item.task_id: item for item in output_contracts.contracts}
        seen_documentation_tasks: set[str] = set()
        phase_by_batch = {batch.id: batch.phase_id for batch in model.batches}
        for item in documentation_intent:
            if item.phase_id != phase_by_batch.get(item.batch_id):
                raise ProjectMaterializationConflict("durable documentation intent phase/batch identity conflicts")
            if task_to_batch.get(item.task_id) != item.batch_id:
                raise ProjectMaterializationConflict("durable documentation intent task/batch identity conflicts")
            if item.task_id in seen_documentation_tasks:
                raise ProjectMaterializationConflict("durable documentation intent task ids are duplicated")
            seen_documentation_tasks.add(item.task_id)
            output = output_by_task.get(item.task_id)
            if output is None or output.relative_path != item.relative_path:
                raise ProjectMaterializationConflict("durable documentation intent output contract conflicts")
            if output.mode not in (TaskOutputMode.CREATE_FILE, TaskOutputMode.REPLACE_FILE):
                raise ProjectMaterializationConflict("durable documentation intent requires a complete-file output")

        routing = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=project.workspace_id,
            requirements={
                item["task_id"]: TaskRoutingRequirements(
                    task_id=item["task_id"],
                    required_capabilities=tuple(item["required_capabilities"]),
                    modality=item["modality"],
                    min_context_capacity=item["min_context_capacity"],
                    complexity=item["complexity"],
                    min_reliability=item["min_reliability"],
                    max_latency_ms=item["max_latency_ms"],
                )
                for item in payload["routing_requirements"]
            },
        )
        return ValidatedProviderProjectPlan(
            plan=plan,
            execution_model=model,
            routing_requirements=routing,
            project_intent=payload["project_intent"],
            mission_objective=payload["mission_objective"],
            architecture_intent=tuple(payload["architecture_intent"]),
            architecture_plan=architecture_plan,
            documentation_intent=documentation_intent,
            execution_constraints=tuple(payload["execution_constraints"]),
            verification_intent=tuple(payload["verification_intent"]),
            schema_version=str(payload["schema_version"]),
            output_contracts=output_contracts,
        )
