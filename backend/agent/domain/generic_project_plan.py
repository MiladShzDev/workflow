"""Provider-backed, domain-neutral Project planning contract for Phase 25.2.

This module is a planning-only trust boundary. Provider output is untrusted,
normalized into immutable bounded structures, and validated before it can be
consumed by later Project materialization. It never executes Tasks or mutates
Project/Workspace state.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from agent.domain.generic_intent import GenericIntentKind, GenericIntentResolution
from agent.domain.models import Task
from agent.domain.task_graph import TaskGraph
from agent.router.provider_registry import get_all_providers

MAX_PLAN_TEXT_CHARS = 8000
MAX_PROJECT_NAME_CHARS = 200
MAX_MISSION_TITLE_CHARS = 200
MAX_OBJECTIVE_CHARS = 4000
MAX_ITEMS = 32
MAX_ITEM_CHARS = 400
MAX_TASKS = 256
MAX_TASK_ID_CHARS = 128
MAX_CAPABILITIES_PER_TASK = 16
MAX_CAPABILITY_CHARS = 128
MAX_MODALITY_CHARS = 64
MAX_EXECUTION_CONSTRAINTS = 32
MAX_VERIFICATION_INTENT = 32


def _text(value: Any, field_name: str, max_chars: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = unicodedata.normalize("NFKC", value).strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_chars:
        raise ValueError(f"{field_name} exceeds {max_chars} characters")
    return value


def _items(values: Any, field_name: str, max_items: int, max_chars: int) -> tuple[str, ...]:
    if not isinstance(values, (list, tuple)):
        raise ValueError(f"{field_name} must be a list")
    if len(values) > max_items:
        raise ValueError(f"{field_name} exceeds {max_items} items")
    normalized = tuple(_text(value, field_name, max_chars) for value in values)
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"{field_name} must not contain duplicates")
    return normalized


@dataclass(frozen=True, slots=True)
class GenericPlannedTask:
    id: str
    title: str
    description: str
    acceptance_criteria: tuple[str, ...]
    depends_on: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()
    modality: str | None = None
    phase_id: str = ""
    batch_id: str = ""

    def __post_init__(self) -> None:
        _text(self.id, "task.id", MAX_TASK_ID_CHARS)
        _text(self.title, "task.title", MAX_MISSION_TITLE_CHARS)
        _text(self.description, "task.description", MAX_OBJECTIVE_CHARS)
        criteria = _items(self.acceptance_criteria, "task.acceptance_criteria", MAX_ITEMS, MAX_ITEM_CHARS)
        if not criteria:
            raise ValueError("task.acceptance_criteria must not be empty")
        dependencies = _items(self.depends_on, "task.depends_on", MAX_TASKS, MAX_TASK_ID_CHARS)
        if self.id in dependencies:
            raise ValueError("task.depends_on must not contain itself")
        capabilities = _items(self.capabilities, "task.capabilities", MAX_CAPABILITIES_PER_TASK, MAX_CAPABILITY_CHARS)
        if not capabilities:
            raise ValueError("task.capabilities must not be empty")
        modality = None if self.modality is None else _text(self.modality, "task.modality", MAX_MODALITY_CHARS)
        phase_id = _text(self.phase_id, "task.phase_id", MAX_TASK_ID_CHARS)
        batch_id = _text(self.batch_id, "task.batch_id", MAX_TASK_ID_CHARS)
        object.__setattr__(self, "acceptance_criteria", criteria)
        object.__setattr__(self, "depends_on", dependencies)
        object.__setattr__(self, "capabilities", capabilities)
        object.__setattr__(self, "modality", modality)
        object.__setattr__(self, "phase_id", phase_id)
        object.__setattr__(self, "batch_id", batch_id)


@dataclass(frozen=True, slots=True)
class GenericProjectPlanProposal:
    request_id: str
    project_name: str
    mission_title: str
    mission_objective: str
    mission_acceptance_criteria: tuple[str, ...]
    architecture_intent: tuple[str, ...]
    phases: tuple[str, ...]
    batches: tuple[str, ...]
    tasks: tuple[GenericPlannedTask, ...]
    execution_constraints: tuple[str, ...] = ()
    verification_intent: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _text(self.request_id, "proposal.request_id", 200)
        _text(self.project_name, "proposal.project_name", MAX_PROJECT_NAME_CHARS)
        _text(self.mission_title, "proposal.mission_title", MAX_MISSION_TITLE_CHARS)
        _text(self.mission_objective, "proposal.mission_objective", MAX_OBJECTIVE_CHARS)
        criteria = _items(self.mission_acceptance_criteria, "proposal.mission_acceptance_criteria", MAX_ITEMS, MAX_ITEM_CHARS)
        if not criteria:
            raise ValueError("proposal.mission_acceptance_criteria must not be empty")
        architecture = _items(self.architecture_intent, "proposal.architecture_intent", MAX_ITEMS, MAX_ITEM_CHARS)
        phases = _items(self.phases, "proposal.phases", MAX_ITEMS, MAX_TASK_ID_CHARS)
        batches = _items(self.batches, "proposal.batches", MAX_ITEMS, MAX_TASK_ID_CHARS)
        tasks = tuple(self.tasks)
        if not tasks:
            raise ValueError("proposal.tasks must not be empty")
        if len(tasks) > MAX_TASKS:
            raise ValueError("proposal.tasks exceeds maximum size")
        if any(not isinstance(task, GenericPlannedTask) for task in tasks):
            raise ValueError("proposal.tasks must contain GenericPlannedTask instances")
        ids = tuple(task.id for task in tasks)
        if len(set(ids)) != len(ids):
            raise ValueError("proposal task ids must be unique")
        constraints = _items(self.execution_constraints, "proposal.execution_constraints", MAX_EXECUTION_CONSTRAINTS, MAX_ITEM_CHARS)
        verification = _items(self.verification_intent, "proposal.verification_intent", MAX_VERIFICATION_INTENT, MAX_ITEM_CHARS)
        object.__setattr__(self, "mission_acceptance_criteria", criteria)
        object.__setattr__(self, "architecture_intent", architecture)
        object.__setattr__(self, "phases", phases)
        object.__setattr__(self, "batches", batches)
        object.__setattr__(self, "tasks", tasks)
        object.__setattr__(self, "execution_constraints", constraints)
        object.__setattr__(self, "verification_intent", verification)


@dataclass(frozen=True, slots=True)
class ValidatedGenericProjectPlan:
    request_id: str
    proposal: GenericProjectPlanProposal

    def __post_init__(self) -> None:
        _text(self.request_id, "plan.request_id", 200)
        if not isinstance(self.proposal, GenericProjectPlanProposal):
            raise ValueError("plan.proposal must be GenericProjectPlanProposal")
        if self.request_id != self.proposal.request_id:
            raise ValueError("plan.request_id must match proposal.request_id")


@runtime_checkable
class ProjectPlanningInterpreter(Protocol):
    async def interpret(self, *, request_id: str, text: str) -> Any:
        ...


class GenericProjectPlanValidator:
    @staticmethod
    def validate(
        *,
        intent: GenericIntentResolution,
        proposal: GenericProjectPlanProposal,
    ) -> ValidatedGenericProjectPlan:
        if not isinstance(intent, GenericIntentResolution):
            raise ValueError("intent must be GenericIntentResolution")
        if not isinstance(proposal, GenericProjectPlanProposal):
            raise ValueError("proposal must be GenericProjectPlanProposal")
        if intent.intent_kind is not GenericIntentKind.PROJECT:
            raise ValueError("only PROJECT intent may be planned")
        if intent.confidence < 0.70:
            raise ValueError("PROJECT intent confidence is below planning threshold")
        if proposal.request_id != intent.request_id:
            raise ValueError("planner proposal request identity mismatch")
        if intent.project_candidate is not None:
            candidate = str(intent.project_candidate).strip()
            if candidate and proposal.project_name.casefold() != candidate.casefold():
                raise ValueError("planner project identity conflicts with admitted candidate")

        phase_ids = set(proposal.phases)
        batch_ids = set(proposal.batches)
        task_ids = {task.id for task in proposal.tasks}
        if len(proposal.tasks) > MAX_TASKS:
            raise ValueError("planner proposal exceeds task budget")
        if not phase_ids or not batch_ids:
            raise ValueError("planner proposal requires phases and batches")
        for task in proposal.tasks:
            if task.phase_id not in phase_ids:
                raise ValueError(f"task {task.id} references unknown phase")
            if task.batch_id not in batch_ids:
                raise ValueError(f"task {task.id} references unknown batch")
            if set(task.depends_on) - task_ids:
                raise ValueError(f"task {task.id} references unknown dependency")
        GenericProjectPlanValidator._validate_task_graph(proposal.tasks)
        GenericProjectPlanValidator._validate_with_canonical_task_graph(proposal.tasks)
        return ValidatedGenericProjectPlan(
            request_id=intent.request_id,
            proposal=proposal,
        )

    @staticmethod
    def _validate_with_canonical_task_graph(tasks: tuple[GenericPlannedTask, ...]) -> None:
        canonical_tasks = tuple(
            Task(
                id=task.id,
                mission_id="planning-mission",
                project_id="planning-project",
                title=task.title,
                description=task.description,
                acceptance_criteria=task.acceptance_criteria,
                depends_on=task.depends_on,
            )
            for task in tasks
        )
        TaskGraph.from_tasks(
            graph_id="planning-task-graph",
            mission_id="planning-mission",
            project_id="planning-project",
            tasks=canonical_tasks,
            max_parallelism=1,
            max_tasks=MAX_TASKS,
        )

    @staticmethod
    def _validate_task_graph(tasks: tuple[GenericPlannedTask, ...]) -> None:
        dependencies = {task.id: set(task.depends_on) for task in tasks}
        while dependencies:
            ready = {task_id for task_id, deps in dependencies.items() if not deps}
            if not ready:
                raise ValueError("planner task graph contains a dependency cycle")
            for task_id in ready:
                dependencies.pop(task_id)
            for deps in dependencies.values():
                deps.difference_update(ready)


class ProviderBackedGenericProjectPlanner:
    """Provider-backed planning boundary with fail-closed normalization."""

    _CAPABILITY_PREFERENCE = ("reasoning", "architecture", "coding", "long_context")

    def __init__(self, interpreter: ProjectPlanningInterpreter | None = None) -> None:
        self._interpreter = interpreter

    async def plan(
        self,
        *,
        intent: GenericIntentResolution,
        source_text: str,
    ) -> ValidatedGenericProjectPlan:
        if not isinstance(intent, GenericIntentResolution):
            raise ValueError("intent must be GenericIntentResolution")
        if intent.intent_kind is not GenericIntentKind.PROJECT:
            raise ValueError("only PROJECT intent may be planned")
        source_text = _text(source_text, "source_text", MAX_PLAN_TEXT_CHARS)
        interpreter = self._interpreter or _ExistingProviderProjectPlanningInterpreter()
        payload = await interpreter.interpret(request_id=intent.request_id, text=source_text)
        proposal = self._parse_proposal(payload, intent.request_id)
        return GenericProjectPlanValidator.validate(intent=intent, proposal=proposal)

    @staticmethod
    def _parse_proposal(payload: Any, request_id: str) -> GenericProjectPlanProposal:
        data = _unwrap_payload(payload)
        if not isinstance(data, dict):
            raise ValueError("provider returned an invalid project plan")

        def required(key: str) -> Any:
            if key not in data:
                raise ValueError(f"provider project plan missing {key}")
            return data[key]

        raw_tasks = required("tasks")
        if not isinstance(raw_tasks, list):
            raise ValueError("provider project plan tasks must be a list")

        tasks = tuple(
            GenericPlannedTask(
                id=item.get("id"),
                title=item.get("title"),
                description=item.get("description"),
                acceptance_criteria=tuple(item.get("acceptance_criteria", ())),
                depends_on=tuple(item.get("depends_on", ())),
                capabilities=tuple(item.get("capabilities", ())),
                modality=item.get("modality"),
                phase_id=item.get("phase_id"),
                batch_id=item.get("batch_id"),
            )
            for item in raw_tasks
            if isinstance(item, dict)
        )
        if len(tasks) != len(raw_tasks):
            raise ValueError("provider project plan contains malformed tasks")

        return GenericProjectPlanProposal(
            request_id=request_id,
            project_name=required("project_name"),
            mission_title=required("mission_title"),
            mission_objective=required("mission_objective"),
            mission_acceptance_criteria=tuple(required("mission_acceptance_criteria")),
            architecture_intent=tuple(required("architecture_intent")),
            phases=tuple(required("phases")),
            batches=tuple(required("batches")),
            tasks=tasks,
            execution_constraints=tuple(data.get("execution_constraints", ())),
            verification_intent=tuple(data.get("verification_intent", ())),
        )


class _ExistingProviderProjectPlanningInterpreter:
    async def interpret(self, *, request_id: str, text: str) -> Any:
        providers = [
            provider
            for provider in get_all_providers()
            if isinstance(provider.status(), dict)
            and provider.status().get("connected") is True
        ]
        if not providers:
            raise RuntimeError("provider required for generic project planning")

        def rank(provider):
            capabilities = set(provider.capabilities())
            preference = next(
                (index for index, capability in enumerate(self._CAPABILITY_PREFERENCE) if capability in capabilities),
                len(self._CAPABILITY_PREFERENCE),
            )
            return preference, provider.name

        provider = sorted(providers, key=rank)[0]
        prompt = _build_planning_prompt(text)
        return await provider.send(prompt, request_id)

    _CAPABILITY_PREFERENCE = ProviderBackedGenericProjectPlanner._CAPABILITY_PREFERENCE


def _build_planning_prompt(text: str) -> str:
    return f"""
You are MYAGENT's generic Project Planning layer.
Do not execute anything and do not mutate files, project state, or workspace.
Return ONLY valid JSON. The output is untrusted and will be validated.

Required top-level shape:
{{
  "project_name": "string",
  "mission_title": "string",
  "mission_objective": "string",
  "mission_acceptance_criteria": ["string"],
  "architecture_intent": ["string"],
  "phases": ["phase-id"],
  "batches": ["batch-id"],
  "tasks": [
    {{
      "id": "task-id",
      "title": "string",
      "description": "string",
      "acceptance_criteria": ["string"],
      "depends_on": ["task-id"],
      "capabilities": ["capability"],
      "modality": "optional-string",
      "phase_id": "phase-id",
      "batch_id": "batch-id"
    }}
  ],
  "execution_constraints": ["string"],
  "verification_intent": ["string"]
}}

Keep the plan domain-neutral. Frameworks, vendors, IDEs and product domains are
ordinary content and must not become classifier rules. Use bounded, concrete
tasks with explicit dependencies. Do not include shell commands, raw Actions,
filesystem paths requiring execution, credentials, or Workspace mutations.

USER REQUEST:
{text}
""".strip()


def _unwrap_payload(payload: Any) -> Any:
    if isinstance(payload, dict) and "response" in payload:
        if payload.get("success") is not True:
            return None
        response = payload.get("response")
        if isinstance(response, dict):
            return response
        if isinstance(response, str):
            return _parse_json(response)
        return None
    if isinstance(payload, str):
        return _parse_json(payload)
    return payload


def _parse_json(text: str) -> Any:
    text = text.strip()
    try:
        return json.loads(text)
    except (TypeError, ValueError, json.JSONDecodeError):
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            return None
        try:
            return json.loads(match.group(0))
        except (TypeError, ValueError, json.JSONDecodeError):
            return None
