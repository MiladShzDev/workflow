from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

from agent.domain.architecture_plan import (
    ProjectArchitecturePlan,
    ProjectArchitecturePlanBuilder,
    ProjectArchitecturePlanRequest,
    TechnologySelection,
)
from agent.domain.models import Mission, MissionStatus, Project
from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_proposal import SemanticPlannerProposal
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.semantic_planner_materializer import SemanticPlannerMaterializer
from agent.router.provider_registry import get_all_providers


class ProjectPlanningProviderRequiredError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class AutonomousProjectProposal:
    mission: Mission
    project: Project
    architecture_plan: ProjectArchitecturePlan
    project_plan: ProjectPlan
    execution_model: ProjectExecutionModel


class ProviderBackedProjectPlanner:
    """Provider-backed, domain-independent Mission -> Project -> TaskGraph planner.

    The Provider supplies semantic planning only. All returned data is treated as
    untrusted and materialized through the existing bounded domain contracts.
    """

    _CAPABILITY_PREFERENCE = ("reasoning", "architecture", "coding", "long_context")

    async def plan(
        self,
        *,
        text: str,
        request_id: str,
        project_id: str | None,
        workspace_id: str,
        workspace_path: str | None = None,
    ) -> AutonomousProjectProposal:
        provider = self._select_provider()
        raw = await provider.send(
            self._build_prompt(text=text, project_id=project_id, workspace_id=workspace_id, workspace_path=workspace_path),
            request_id,
        )
        payload = self._extract_payload(raw)
        return self._materialize(
            payload,
            request_id=request_id,
            project_id=project_id,
            workspace_id=workspace_id,
        )

    def _select_provider(self):
        providers = [
            provider for provider in get_all_providers()
            if isinstance(provider.status(), dict)
            and provider.status().get("connected") is True
        ]
        if not providers:
            raise ProjectPlanningProviderRequiredError("ابتدا یک Provider اضافه و فعال کنید.")

        def rank(provider):
            capabilities = set(provider.capabilities())
            preference = next(
                (i for i, capability in enumerate(self._CAPABILITY_PREFERENCE) if capability in capabilities),
                len(self._CAPABILITY_PREFERENCE),
            )
            return preference, provider.name

        return sorted(providers, key=rank)[0]

    @staticmethod
    def _build_prompt(
        *,
        text: str,
        project_id: str,
        workspace_id: str,
        workspace_path: str | None,
    ) -> str:
        return f"""
You are MYAGENT's autonomous project planning layer.
Understand the user's request in its original language and produce ONLY a bounded JSON project plan.
The domain is arbitrary: software, design, 3D, media, data, terminal workflows, documents, or another user-defined project.
Never assume Flutter, Android Studio, coding, a fixed application type, or a predefined project template unless the user explicitly requests it.
Do not execute anything and do not invent hidden requirements.

Return exactly:
{{
  "project": {{
    "name": "human project name",
    "objective": "normalized objective",
    "acceptance_criteria": ["..."]
  }},
  "architecture": {{
    "technology_selections": [{{"category":"...","name":"...","version":"optional"}}],
    "structure_constraints": ["..."],
    "architecture_rules": ["..."],
    "required_phases": ["..."],
    "required_capabilities": ["..."],
    "verification_expectations": ["..."]
  }},
  "phases": [
    {{"id":"phase-1","order":1,"title":"...","batch_ids":["batch-1"]}}
  ],
  "batches": [
    {{"id":"batch-1","phase_id":"phase-1","order":1,"task_ids":["task-1"]}}
  ],
  "tasks": [
    {{
      "id":"task-1",
      "title":"...",
      "description":"...",
      "acceptance_criteria":["..."],
      "depends_on":[],
      "required_capabilities":["..."],
      "modality":"text"
    }}
  ]
}}

Rules:
- Use small independently verifiable tasks.
- Every task must have acceptance criteria.
- Dependencies must form an acyclic graph.
- Phases and batches must cover every task exactly once.
- Task capabilities describe what kind of Provider expertise is required; they are not vendor names.
- Keep the plan bounded: <=32 phases, <=256 batches, <=256 tasks, <=64 dependencies per task.
- Preserve the requested project name when one is explicitly given.
- If a workspace was explicitly selected, the project must target it; otherwise MYAGENT will create a project workspace.
- The identifiers below are system-assigned and must be preserved semantically:
  project_id={project_id}
  workspace_id={workspace_id}
  workspace_path={workspace_path or "auto-created"}

USER REQUEST:
{text}
""".strip()

    @classmethod
    def _extract_payload(cls, raw: Any) -> dict[str, Any]:
        value = raw
        if isinstance(value, dict) and "response" in value:
            if value.get("success") is not True:
                raise ValueError(str(value.get("reason") or "Provider planning failed"))
            value = value.get("response")
        if isinstance(value, str):
            try:
                value = json.loads(value.strip())
            except json.JSONDecodeError:
                match = re.search(r"\{.*\}", value, flags=re.DOTALL)
                if not match:
                    raise ValueError("Provider returned invalid project planning JSON")
                value = json.loads(match.group(0))
        if not isinstance(value, dict):
            raise ValueError("Provider returned invalid project planning payload")
        return value

    @classmethod
    def _materialize(
        cls,
        payload: dict[str, Any],
        *,
        request_id: str,
        project_id: str | None,
        workspace_id: str,
    ) -> AutonomousProjectProposal:
        project_data = payload.get("project")
        architecture = payload.get("architecture")
        raw_tasks = payload.get("tasks")
        raw_phases = payload.get("phases")
        raw_batches = payload.get("batches")
        if not all(isinstance(item, (dict, list)) for item in (project_data, architecture, raw_tasks, raw_phases, raw_batches)):
            raise ValueError("Provider project plan is missing required sections")
        if not isinstance(project_data, dict) or not isinstance(architecture, dict):
            raise ValueError("Provider project metadata is invalid")
        if not isinstance(raw_tasks, list) or not isinstance(raw_phases, list) or not isinstance(raw_batches, list):
            raise ValueError("Provider project decomposition is invalid")

        suffix = hashlib.sha256(request_id.encode("utf-8")).hexdigest()[:16]
        name = cls._text(project_data.get("name"), "project.name")
        objective = cls._text(project_data.get("objective"), "project.objective")
        if project_id is None:
            slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", name).strip("-_").lower() or "project"
            suffix_id = hashlib.sha256(request_id.encode("utf-8")).hexdigest()[:12]
            project_id = f"{slug[:80]}-{suffix_id}"
        criteria = cls._texts(project_data.get("acceptance_criteria"), "project.acceptance_criteria", required=True)

        mission = Mission(
            id=f"mission-provider-{suffix}",
            project_id=project_id,
            title=name,
            objective=objective,
            acceptance_criteria=criteria,
            status=MissionStatus.ACTIVE,
        )
        project = Project(id=project_id, name=name, workspace_id=workspace_id)

        technologies = tuple(
            TechnologySelection(
                category=cls._text(item.get("category"), "technology.category"),
                name=cls._text(item.get("name"), "technology.name"),
                version=cls._optional_text(item.get("version")),
            )
            for item in architecture.get("technology_selections", [])
            if isinstance(item, dict)
        )
        if not technologies:
            raise ValueError("Provider project plan must contain technology selections")

        architecture_plan = ProjectArchitecturePlanBuilder.build(
            plan_id=f"architecture-{suffix}",
            request=ProjectArchitecturePlanRequest(
                project=project,
                technology_selections=technologies,
                structure_constraints=cls._texts(architecture.get("structure_constraints"), "structure_constraints"),
                architecture_rules=cls._texts(architecture.get("architecture_rules"), "architecture_rules"),
                required_phases=cls._texts(architecture.get("required_phases"), "required_phases"),
                required_capabilities=cls._texts(architecture.get("required_capabilities"), "required_capabilities"),
                verification_expectations=cls._texts(architecture.get("verification_expectations"), "verification_expectations"),
            ),
        )

        task_specs: list[PlannedTaskSpec] = []
        for item in raw_tasks:
            if not isinstance(item, dict):
                raise ValueError("Provider task entry is invalid")
            task_specs.append(
                PlannedTaskSpec(
                    id=cls._text(item.get("id"), "task.id"),
                    title=cls._text(item.get("title"), "task.title"),
                    description=cls._text(item.get("description"), "task.description"),
                    acceptance_criteria=cls._texts(item.get("acceptance_criteria"), "task.acceptance_criteria", required=True),
                    depends_on=cls._texts(item.get("depends_on"), "task.depends_on"),
                    required_capabilities=cls._texts(item.get("required_capabilities"), "task.required_capabilities", required=True),
                    modality=cls._text(item.get("modality") or "text", "task.modality"),
                )
            )

        if not task_specs:
            raise ValueError("Provider project plan must contain tasks")

        plan_request = ProjectPlanRequest(
            mission=mission,
            project=project,
            architecture_rules=architecture_plan.architecture_rules,
            architecture_plan=architecture_plan,
            max_parallelism=1,
            max_tasks=256,
        )
        proposal = SemanticPlannerProposal(
            mission_id=mission.id,
            project_id=project.id,
            tasks=tuple(task_specs),
            architecture_rules=architecture_plan.architecture_rules,
        )
        project_plan = SemanticPlannerMaterializer.materialize(
            request=plan_request,
            proposal=proposal,
            plan_id=f"plan-provider-{suffix}",
        )

        task_ids = set(project_plan.task_graph.task_ids)
        phases: list[ProjectPhase] = []
        batches: list[ProjectBatch] = []
        for phase in raw_phases:
            if not isinstance(phase, dict):
                raise ValueError("Provider phase entry is invalid")
            phase_id = cls._text(phase.get("id"), "phase.id")
            batch_ids = tuple(cls._texts(phase.get("batch_ids"), "phase.batch_ids", required=True))
            phases.append(ProjectPhase(id=phase_id, order=int(phase.get("order", len(phases) + 1)), batch_ids=batch_ids))
        for batch in raw_batches:
            if not isinstance(batch, dict):
                raise ValueError("Provider batch entry is invalid")
            task_ids_for_batch = tuple(cls._texts(batch.get("task_ids"), "batch.task_ids", required=True))
            if not set(task_ids_for_batch).issubset(task_ids):
                raise ValueError("Provider batch references an unknown task")
            batches.append(
                ProjectBatch(
                    id=cls._text(batch.get("id"), "batch.id"),
                    phase_id=cls._text(batch.get("phase_id"), "batch.phase_id"),
                    order=int(batch.get("order", len(batches) + 1)),
                    task_ids=task_ids_for_batch,
                )
            )

        execution_model = ProjectExecutionModel.from_project_plan(
            plan=project_plan,
            phases=tuple(phases),
            batches=tuple(batches),
        )
        return AutonomousProjectProposal(
            mission=mission,
            project=project,
            architecture_plan=architecture_plan,
            project_plan=project_plan,
            execution_model=execution_model,
        )

    @staticmethod
    def _text(value: Any, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string")
        return value.strip()

    @classmethod
    def _optional_text(cls, value: Any) -> str | None:
        if value is None or value == "":
            return None
        return cls._text(value, "optional_text")

    @classmethod
    def _texts(cls, value: Any, field_name: str, *, required: bool = False) -> tuple[str, ...]:
        if value is None:
            if required:
                raise ValueError(f"{field_name} must be a non-empty list")
            return ()
        if not isinstance(value, list):
            raise ValueError(f"{field_name} must be a list")
        values = tuple(cls._text(item, field_name) for item in value)
        if required and not values:
            raise ValueError(f"{field_name} must not be empty")
        if len(values) != len(set(values)):
            raise ValueError(f"{field_name} must not contain duplicates")
        return values
