"""Provider-backed generic Project planning boundary for Phase 25.2A.

This module is deliberately limited to semantic planning. Provider output is
untrusted data; normalization is deterministic and the resulting objects are
fed into the repository's existing ProjectPlan/ProjectExecutionModel/routing
contracts. No persistence, scheduling, execution, or Workspace access exists
here.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
from dataclasses import dataclass, replace
from enum import Enum
from typing import Any, Protocol

from agent.domain.architecture_plan import (
    ProjectArchitecturePlan,
    ProjectArchitecturePlanBuilder,
    ProjectArchitecturePlanRequest,
    TechnologySelection,
)
from agent.domain.models import Project
from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec, ProjectPlanBuilder
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.task_output_contract import TaskOutputContract, TaskOutputContractBinding, TaskOutputMode
from agent.providers.routing import TaskRoutingRequirements
from agent.router.provider_registry import get_all_providers


logger = logging.getLogger(__name__)


def _declared_provider_capabilities(provider: Any) -> tuple[str, ...]:
    """Read optional provider capability metadata without trusting its shape."""
    capability_reader = getattr(provider, "capabilities", None)
    if not callable(capability_reader):
        return ()
    declared = capability_reader()
    if not isinstance(declared, (list, tuple, set, frozenset)):
        return ()
    return tuple(capability for capability in declared if isinstance(capability, str))


SUPPORTED_PROVIDER_PLANNING_VERSION = "1"
MAX_PHASES = 32
MAX_BATCHES = 256
MAX_VERIFICATION_INTENT_ITEMS = 32
MAX_EXECUTION_CONSTRAINT_ITEMS = 32
MAX_TEXT_CHARS = 400

MAX_DOCUMENTATION_INTENTS = 64


@dataclass(frozen=True, slots=True)
class ProjectDocumentationIntent:
    """Structured documentation artifact bound to one planned Task and Batch."""

    relative_path: str
    purpose: str
    phase_id: str
    batch_id: str
    task_id: str
    content_responsibility: str
    verification_expectation: str

    def __post_init__(self) -> None:
        for field_name in (
            "relative_path", "purpose", "phase_id", "batch_id", "task_id",
            "content_responsibility", "verification_expectation",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"documentation_intent.{field_name} must not be empty")
            value = value.strip()
            if len(value) > 512:
                raise ValueError(f"documentation_intent.{field_name} exceeds maximum length")
            object.__setattr__(self, field_name, value)
        normalized = self.relative_path.replace(chr(92), "/")
        if normalized.startswith("/") or any(part == ".." for part in normalized.split("/")):
            raise ValueError("documentation_intent.relative_path must remain workspace-relative")



class ProviderTransportOutcome(str, Enum):
    """Transport result classification; separate from plan validity."""

    COMPLETED = "completed"
    INCOMPLETE = "incomplete"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    TRANSPORT_ERROR = "transport_error"
    INVALID_RESPONSE = "invalid_response"


@dataclass(frozen=True, slots=True)
class ProviderTransportResult:
    """Transport-neutral response envelope correlated to one logical request."""

    request_id: str
    outcome: ProviderTransportOutcome
    payload: Any = None
    provider_id: str = "unknown"
    provider_response_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("provider transport request_id must not be empty")
        if not isinstance(self.outcome, ProviderTransportOutcome):
            raise ValueError("provider transport outcome is invalid")
        if not isinstance(self.provider_id, str) or not self.provider_id.strip():
            raise ValueError("provider transport provider_id must not be empty")
        if self.provider_response_id is not None and not isinstance(self.provider_response_id, str):
            raise ValueError("provider transport provider_response_id must be a string or None")
        if self.outcome is not ProviderTransportOutcome.COMPLETED and self.payload is not None:
            raise ValueError("non-completed provider transport result must not carry a payload")

class ProviderTransportError(RuntimeError):
    """Safe, stable failure raised when transport did not complete successfully."""

    def __init__(self, outcome: ProviderTransportOutcome) -> None:
        self.outcome = outcome
        super().__init__(f"provider transport did not complete: {outcome.value}")


class ProviderProjectPlanningTransport(Protocol):
    async def plan(self, *, prompt: str, request_id: str) -> ProviderTransportResult | Any:
        ...


@dataclass(frozen=True, slots=True)
class ProviderProjectPlanningRequest:
    request: ProjectPlanRequest
    user_request: str
    request_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.request, ProjectPlanRequest):
            raise ValueError("planning request must be a ProjectPlanRequest")
        if not isinstance(self.user_request, str) or not self.user_request.strip():
            raise ValueError("user_request must not be empty")
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("request_id must not be empty")


@dataclass(frozen=True, slots=True)
class ProviderProjectPlanningResponse:
    schema_version: str
    plan_id: str
    mission_id: str
    project_id: str
    workspace_id: str
    project_intent: str
    mission_objective: str
    architecture_intent: tuple[str, ...]
    architecture_plan: ProjectArchitecturePlan | None
    documentation_intent: tuple[ProjectDocumentationIntent, ...]
    phases: tuple[ProjectPhase, ...]
    batches: tuple[ProjectBatch, ...]
    tasks: tuple[PlannedTaskSpec, ...]
    routing_requirements: tuple[TaskRoutingRequirements, ...]
    execution_constraints: tuple[str, ...]
    verification_intent: tuple[str, ...]
    output_contracts: TaskOutputContractBinding


@dataclass(frozen=True, slots=True)
class ValidatedProviderProjectPlan:
    plan: ProjectPlan
    execution_model: ProjectExecutionModel
    routing_requirements: ProjectTaskRoutingRequirements
    project_intent: str
    mission_objective: str
    architecture_intent: tuple[str, ...]
    architecture_plan: ProjectArchitecturePlan | None
    documentation_intent: tuple[ProjectDocumentationIntent, ...]
    execution_constraints: tuple[str, ...]
    verification_intent: tuple[str, ...]
    schema_version: str
    output_contracts: TaskOutputContractBinding


def _safe_validation_error_code(error: TypeError | ValueError) -> str:
    """Return a stable, privacy-safe category for known validator failures."""
    message = str(error)
    known_codes = {
        "provider planning response must be an object": "response_not_object",
        "unsupported provider planning schema_version": "unsupported_schema_version",
        "provider planning response is missing required fields": "missing_required_fields",
        "provider planning response is not valid JSON": "invalid_json",
        "provider planning response has unsupported type": "unsupported_response_type",
        "phases and batches must be arrays": "invalid_phase_batch_shape",
        "tasks and routing_requirements must be arrays": "invalid_task_routing_shape",
        "tasks must not be empty": "empty_tasks",
        "output_contracts must be a non-empty array": "empty_output_contracts",
        "invalid phase count": "invalid_phase_count",
        "invalid batch count": "invalid_batch_count",
        "phase entries must be objects": "invalid_phase_entry",
        "batch entries must be objects": "invalid_batch_entry",
        "task entries must be objects": "invalid_task_entry",
        "routing requirement entries must be objects": "invalid_routing_entry",
        "output_contract entries must be objects": "invalid_output_contract_entry",
    }
    if message in known_codes:
        return known_codes[message]
    # Do not log arbitrary exception text: validators may include provider-controlled
    # field names or values. Unknown failures remain diagnosable as a safe category.
    return "unclassified_validation_error"


def _safe_correction_feedback(error: TypeError | ValueError) -> str:
    """Map known validation failures to bounded feedback without echoing raw details."""
    known_feedback = {
        "provider planning response must be an object": (
            "Return one complete planning JSON object directly, not a list, scalar, null, or envelope."
        ),
        "unsupported provider planning schema_version": (
            "Set schema_version to the string '1' and return the complete supported schema."
        ),
        "provider planning response is missing required fields": (
            "Return one complete planning JSON object directly. Include every required top-level field listed in required_shape."
        ),
        "provider planning response is not valid JSON": (
            "Return one complete valid JSON planning object without Markdown or commentary."
        ),
        "provider planning response has unsupported type": (
            "Return a JSON object or a string containing one complete JSON object."
        ),
        "phases and batches must be arrays": (
            "Provide phases and batches as JSON arrays."
        ),
        "tasks and routing_requirements must be arrays": (
            "Provide tasks and routing_requirements as JSON arrays."
        ),
        "tasks must not be empty": (
            "Provide at least one valid task and matching routing requirement."
        ),
        "output_contracts must be a non-empty array": (
            "Provide a non-empty output_contracts array covering every task."
        ),
    }
    feedback = known_feedback.get(
        str(error),
        "Return one complete JSON planning object matching required_shape exactly, without commentary.",
    )
    return feedback[:120]


class ProviderProjectPlanningAdapter:
    """Provider-backed semantic planning adapter with deterministic normalization."""

    _CAPABILITY_PREFERENCE = ("reasoning", "architecture", "coding", "long_context")

    def __init__(self, transport: ProviderProjectPlanningTransport | None = None) -> None:
        self._transport = transport

    async def plan(
        self,
        *,
        request: ProjectPlanRequest,
        user_request: str,
        request_id: str,
    ) -> ValidatedProviderProjectPlan:
        envelope = ProviderProjectPlanningRequest(
            request=request,
            user_request=user_request,
            request_id=request_id,
        )
        raw = await self._request_provider(envelope)
        raw = self._unwrap_transport_result(raw, envelope.request_id)
        raw = self._extract_marked_response(raw, envelope.request_id)
        try:
            response = self.normalize_response(raw)
        except (TypeError, ValueError) as first_error:
            # One bounded correction attempt for malformed response shape only.
            # Keep provider/user content out of logs and never relax validation.
            logger.warning(
                "provider_planning_normalization_rejected attempt=1 error_type=%s error_code=%s correction_available=true",
                type(first_error).__name__,
                _safe_validation_error_code(first_error),
            )
            logger.info("provider_planning_correction_started")
            try:
                raw = await self._request_provider(
                    envelope,
                    correction_feedback=_safe_correction_feedback(first_error),
                )
                raw = self._unwrap_transport_result(raw, envelope.request_id)
                raw = self._extract_marked_response(raw, envelope.request_id)
            except Exception as correction_error:
                logger.error(
                    "provider_planning_correction_request_failed error_type=%s",
                    type(correction_error).__name__,
                )
                raise
            try:
                response = self.normalize_response(raw)
            except (TypeError, ValueError) as second_error:
                logger.error(
                    "provider_planning_normalization_rejected attempt=2 error_type=%s error_code=%s correction_available=false",
                    type(second_error).__name__,
                    _safe_validation_error_code(second_error),
                )
                raise
            logger.info("provider_planning_correction_accepted")
        return self._materialize(envelope.request, response)

    @staticmethod
    def _unwrap_transport_result(raw: Any, expected_request_id: str) -> Any:
        """Reject failed or stale typed transport results before planner parsing.

        Raw payloads remain temporarily accepted for existing provider adapters;
        new adapters should return ProviderTransportResult. The compatibility
        path is explicit and can be removed after every adapter migrates.
        """
        if not isinstance(raw, ProviderTransportResult):
            return raw
        if raw.request_id != expected_request_id:
            logger.warning("provider_transport_result_rejected reason=request_id_mismatch")
            raise ProviderTransportError(ProviderTransportOutcome.INVALID_RESPONSE)
        if raw.outcome is not ProviderTransportOutcome.COMPLETED:
            logger.warning(
                "provider_transport_result_rejected outcome=%s provider_id=%s",
                raw.outcome.value,
                raw.provider_id,
            )
            raise ProviderTransportError(raw.outcome)
        if raw.payload is None:
            logger.warning("provider_transport_result_rejected reason=completed_without_payload")
            raise ProviderTransportError(ProviderTransportOutcome.INVALID_RESPONSE)
        return raw.payload

    async def _request_provider(
        self,
        envelope: ProviderProjectPlanningRequest,
        *,
        correction_feedback: str | None = None,
    ) -> Any:
        prompt = self._build_prompt(
            envelope,
            correction_feedback=correction_feedback,
        )
        if self._transport is not None:
            return await self._transport.plan(prompt=prompt, request_id=envelope.request_id)

        providers = [
            provider for provider in get_all_providers()
            if isinstance(provider.status(), dict)
            and provider.status().get("connected") is True
        ]
        if not providers:
            raise RuntimeError("no connected provider is available for project planning")

        def rank(provider: Any) -> tuple[int, str]:
            capabilities = set(_declared_provider_capabilities(provider))
            index = next(
                (i for i, capability in enumerate(self._CAPABILITY_PREFERENCE) if capability in capabilities),
                len(self._CAPABILITY_PREFERENCE),
            )
            return index, provider.name

        provider = sorted(providers, key=rank)[0]
        payload = await provider.send(
            prompt,
            envelope.request_id,
            interaction_kind="planning",
        )
        return ProviderTransportResult(
            request_id=envelope.request_id,
            outcome=ProviderTransportOutcome.COMPLETED,
            payload=payload,
            provider_id=str(provider.name),
        )

    @staticmethod
    def _response_markers(request_id: str) -> tuple[str, str]:
        token = hashlib.sha256(request_id.encode("utf-8")).hexdigest()[:20]
        return (
            f"MYAGENT_PROJECT_BEGIN_{token}",
            f"MYAGENT_PROJECT_END_{token}",
        )

    @classmethod
    def _extract_marked_response(cls, raw: Any, request_id: str) -> Any:
        """Require request-correlated framing on textual Provider planning responses."""
        if isinstance(raw, dict) and "response" in raw:
            if raw.get("success") is not True:
                raise ValueError("provider planning response envelope unsuccessful")
            raw = raw.get("response")
        # Structured test transports may return a pre-parsed object. Real Provider
        # text responses must carry exact request-specific framing.
        if isinstance(raw, dict):
            return raw
        if not isinstance(raw, str):
            raise ValueError("provider planning response has unsupported type")
        begin_marker, end_marker = cls._response_markers(request_id)
        lines = raw.strip().splitlines()
        if len(lines) < 3 or lines[0].strip() != begin_marker or lines[-1].strip() != end_marker:
            raise ValueError("provider planning response markers missing or mismatched")
        payload = "\n".join(lines[1:-1]).strip()
        if not payload:
            raise ValueError("provider planning response body is empty")
        return payload

    @staticmethod
    def _build_prompt(
        envelope: ProviderProjectPlanningRequest,
        *,
        correction_feedback: str | None = None,
    ) -> str:
        request = envelope.request
        payload = {
                "system": "MYAGENT generic Project planner. This is the second, dedicated Project-planning conversation after request classification. The entire prompt is delivered as a user message. Return exactly three parts on separate lines: the exact begin marker, one valid RFC 8259 JSON object matching required_shape, and the exact end marker. No Markdown fences, DIL, prose, explanations, headings, or other text. Copy schema_version, request_id, mission_id, project_id, and workspace_id exactly from this request. Use concrete values instead of descriptive placeholders. Keep every phase, batch, task, documentation_intent, routing_requirement, and output_contract reference internally consistent. This is planning only: never claim to have executed actions or created/read files.",
                "output_format": "FRAMED_JSON_OBJECT_ONLY: begin marker line, one JSON object, end marker line; no other content.",
                "schema_version": SUPPORTED_PROVIDER_PLANNING_VERSION,
                "request_id": envelope.request_id,
                "response_markers": {
                    "begin": ProviderProjectPlanningAdapter._response_markers(envelope.request_id)[0],
                    "end": ProviderProjectPlanningAdapter._response_markers(envelope.request_id)[1],
                },
                "user_request": envelope.user_request,
                "mission_id": request.mission.id,
                "project_id": request.project.id,
                "workspace_id": request.project.workspace_id,
                "project_intent": envelope.user_request,
                "project_name": request.project.name,
                "mission_title": request.mission.title,
                "mission_objective": request.mission.objective,
                "mission_acceptance_criteria": list(request.mission.acceptance_criteria),
                "max_tasks": request.max_tasks,
                "max_parallelism": request.max_parallelism,
                "max_dependencies_per_task": request.max_dependencies_per_task,
                "architecture_rules": list(request.architecture_rules),
                "provider_capability_vocabulary": sorted({
                    capability
                    for provider in get_all_providers()
                    for capability in _declared_provider_capabilities(provider)
                }),
                "routing_guidance": {
                    "rule": "required_capabilities must use provider capability vocabulary; do not use Workspace action names.",
                    "file_creation": "prefer coding when the task requires generating executable file actions",
                    "file_verification": "prefer reasoning when the task requires inspecting or verifying generated artifacts",
                    "runtime_thresholds": "Use JSON null (not the string 'null') for unspecified modality, min_context_capacity, and max_latency_ms. min_context_capacity must be a positive JSON integer or null; do not infer a threshold.",
                },
                "output_contract_guidance": {
                    "rule": "create_file is for a new target. replace_file and update_file require expected_prior_sha256 to be the known lowercase SHA-256 digest of the current target. Never invent or guess a digest; if the prior digest is not supplied or known, do not plan a replacement.",
                },
                "implementation_layout_guidance": {
                    "rule": "Separate MYAGENT control-plane files from implementation outputs. Never target the .myagent directory from a project implementation task.",
                    "flutter_root": "When Flutter is selected, use flutter_app/ as its implementation root and prefix Flutter source/config output_contract paths with flutter_app/.",
                    "fastapi_root": "When FastAPI is selected for the backend, use fastapi_backend/ as its implementation root and prefix backend source/config output_contract paths with fastapi_backend/.",
                    "other_stacks": "For other selected frontend/client/desktop/CLI/tool technologies use a stable category_technology root; for backend/server/API/service technologies use technology_backend. Record chosen roots in architecture_plan.structure_constraints and prefix implementation output_contract paths with the matching root. Project-level documentation may remain at the project root.",
                },
                "graph_consistency_guidance": {
                    "rule": "The phases, batches, tasks, documentation_intent, routing_requirements, and output_contracts form one linked graph and must use the exact same IDs.",
                    "phase_batch_binding": "For every batch, batch.phase_id must exactly equal the id of the phase whose batch_ids contains that batch id. For every documentation_intent item, phase_id must exactly equal the phase referenced by batch_id; never invent, renumber, or normalize these IDs.",
                    "task_batch_binding": "For every batch, every task_ids entry must exactly identify a task in tasks. For every documentation_intent item, task_id must belong to batch_id through batches[].task_ids. Never use an example task/batch/phase ID unless it is actually present in the corresponding arrays.",
                    "copy_ids_exactly": "After choosing phase, batch, and task objects, copy their IDs verbatim into all cross-references. Do not synthesize alternate IDs such as phase-1, batch-1, or task-1 when the generated graph uses different IDs.",
                },
                "required_shape": {
                    "schema_version": SUPPORTED_PROVIDER_PLANNING_VERSION,
                    "plan_id": "string",
                    "mission_id": request.mission.id,
                    "project_id": request.project.id,
                    "workspace_id": request.project.workspace_id,
                    "project_intent": "string",
                    "mission_objective": "string",
                    "architecture_intent": ["string"],
                    "architecture_plan": {
                        "technology_selections": [{"category": "string", "name": "string", "version": None}],
                        "structure_constraints": ["string"],
                        "architecture_rules": ["string"],
                        "required_phases": ["string"],
                        "required_capabilities": ["string"],
                        "verification_expectations": ["string"]
                    },
                    "documentation_intent": [{
                        "relative_path": "docs/README.md", "purpose": "Project usage guide",
                        "phase_id": "string", "batch_id": "string", "task_id": "string",
                        "content_responsibility": "Explain setup and usage",
                        "verification_expectation": "Verify referenced commands and paths"
                    }],
                    "phases": [{"id": "string", "order": 1, "batch_ids": ["string"]}],
                    "batches": [{"id": "string", "phase_id": "string", "order": 1, "task_ids": ["string"]}],
                    "tasks": [{
                        "id": "string",
                        "title": "string",
                        "description": "string",
                        "acceptance_criteria": ["string"],
                        "depends_on": ["task-id"]
                    }],
                    "routing_requirements": [{
                        "task_id": "string",
                        "required_capabilities": ["string"],
                        "modality": None,
                        "min_context_capacity": None,
                        "complexity": 0.5,
                        "min_reliability": 0.0,
                        "max_latency_ms": None,
                    }],
                    "execution_constraints": ["string"],
                    "verification_intent": ["string"],
                    "output_contracts": [{
                        "task_id": "string",
                        "relative_path": "string",
                        "mode": "create_file",
                        "section": None,
                        "symbol": None,
                        "format_id": None,
                        "expected_prior_sha256": None
                    }]
                },
            }
        if correction_feedback is not None:
            payload["correction"] = {
                "previous_response_rejected_because": correction_feedback[:120],
                "instruction": (
                    "This is one bounded repair attempt. Return a fresh complete response: "
                    "JSON object matching required_shape, with schema_version as "
                    "the string \"1\" and every required field, enclosed by the exact "
                    "response begin/end marker lines supplied in the prompt. No Markdown, "
                    "commentary, or execution claims."
                ),
            }
        return json.dumps(payload, ensure_ascii=False)

    @classmethod
    def normalize_response(cls, raw: Any) -> ProviderProjectPlanningResponse:
        data = cls._unwrap(raw)
        if not isinstance(data, dict):
            raise ValueError("provider planning response must be an object")
        if data.get("schema_version") != SUPPORTED_PROVIDER_PLANNING_VERSION:
            raise ValueError("unsupported provider planning schema_version")

        required = (
            "plan_id", "mission_id", "project_id", "workspace_id",
            "project_intent", "mission_objective", "architecture_intent", "phases", "batches",
            "tasks", "routing_requirements", "execution_constraints", "verification_intent",
            "output_contracts", "documentation_intent",
        )
        if any(key not in data for key in required):
            raise ValueError("provider planning response is missing required fields")

        plan_id = cls._text(data["plan_id"], "plan_id")
        mission_id = cls._text(data["mission_id"], "mission_id")
        project_id = cls._text(data["project_id"], "project_id")
        workspace_id = cls._text(data["workspace_id"], "workspace_id")
        project_intent = cls._text(data["project_intent"], "project_intent")
        objective = cls._text(data["mission_objective"], "mission_objective")
        architecture_intent = cls._texts(data["architecture_intent"], "architecture_intent")
        architecture_plan = cls._architecture_plan(
            data.get("architecture_plan"), plan_id=plan_id, request_project_id=project_id,
            request_workspace_id=workspace_id,
        )
        execution_constraints = cls._texts(data["execution_constraints"], "execution_constraints", MAX_EXECUTION_CONSTRAINT_ITEMS)
        verification_intent = cls._texts(data["verification_intent"], "verification_intent", MAX_VERIFICATION_INTENT_ITEMS)

        phases_raw = data["phases"]
        batches_raw = data["batches"]
        tasks_raw = data["tasks"]
        routing_raw = data["routing_requirements"]
        if not isinstance(phases_raw, list) or not isinstance(batches_raw, list):
            raise ValueError("phases and batches must be arrays")
        if not isinstance(tasks_raw, list) or not isinstance(routing_raw, list):
            raise ValueError("tasks and routing_requirements must be arrays")
        if not phases_raw or len(phases_raw) > MAX_PHASES:
            raise ValueError("invalid phase count")
        if not batches_raw or len(batches_raw) > MAX_BATCHES:
            raise ValueError("invalid batch count")
        if not tasks_raw:
            raise ValueError("tasks must not be empty")

        phases = tuple(ProjectPhase(
            id=cls._text(item.get("id"), "phase.id"),
            order=cls._positive_int(item.get("order"), "phase.order"),
            batch_ids=cls._text_tuple(item.get("batch_ids"), "phase.batch_ids"),
        ) for item in phases_raw if isinstance(item, dict))
        if len(phases) != len(phases_raw):
            raise ValueError("phase entries must be objects")

        batches = tuple(ProjectBatch(
            id=cls._text(item.get("id"), "batch.id"),
            phase_id=cls._text(item.get("phase_id"), "batch.phase_id"),
            order=cls._positive_int(item.get("order"), "batch.order"),
            task_ids=cls._text_tuple(item.get("task_ids"), "batch.task_ids"),
        ) for item in batches_raw if isinstance(item, dict))
        if len(batches) != len(batches_raw):
            raise ValueError("batch entries must be objects")

        tasks = tuple(PlannedTaskSpec(
            id=cls._text(item.get("id"), "task.id"),
            title=cls._text(item.get("title"), "task.title"),
            description=cls._text(item.get("description"), "task.description"),
            acceptance_criteria=cls._text_tuple(item.get("acceptance_criteria"), "task.acceptance_criteria"),
            depends_on=cls._text_tuple(item.get("depends_on", []), "task.depends_on", allow_empty=True),
        ) for item in tasks_raw if isinstance(item, dict))
        if len(tasks) != len(tasks_raw):
            raise ValueError("task entries must be objects")

        routing = tuple(cls._routing(item) for item in routing_raw if isinstance(item, dict))
        if len(routing) != len(routing_raw):
            raise ValueError("routing requirement entries must be objects")

        documentation_intent = cls._documentation_intents(data["documentation_intent"])

        output_raw = data["output_contracts"]
        if not isinstance(output_raw, list) or not output_raw:
            raise ValueError("output_contracts must be a non-empty array")
        output_contracts = tuple(
            cls._output_contract(item) for item in output_raw if isinstance(item, dict)
        )
        if len(output_contracts) != len(output_raw):
            raise ValueError("output_contract entries must be objects")

        return ProviderProjectPlanningResponse(
            schema_version=SUPPORTED_PROVIDER_PLANNING_VERSION,
            plan_id=plan_id,
            mission_id=mission_id,
            project_id=project_id,
            workspace_id=workspace_id,
            project_intent=project_intent,
            mission_objective=objective,
            architecture_intent=architecture_intent,
            architecture_plan=architecture_plan,
            documentation_intent=documentation_intent,
            phases=phases,
            batches=batches,
            tasks=tasks,
            routing_requirements=routing,
            execution_constraints=execution_constraints,
            verification_intent=verification_intent,
            output_contracts=TaskOutputContractBinding(contracts=output_contracts),
        )

    @classmethod
    def _materialize(
        cls,
        request: ProjectPlanRequest,
        response: ProviderProjectPlanningResponse,
    ) -> ValidatedProviderProjectPlan:
        if response.mission_id != request.mission.id:
            raise ValueError("provider plan mission identity mismatch")
        if response.project_id != request.project.id:
            raise ValueError("provider plan project identity mismatch")
        if response.workspace_id != request.project.workspace_id:
            raise ValueError("provider plan workspace identity mismatch")
        if len(response.tasks) > request.max_tasks:
            raise ValueError("provider plan exceeds max_tasks")
        task_ids = {task.id for task in response.tasks}
        if len(task_ids) != len(response.tasks):
            raise ValueError("provider plan task ids must be unique")
        routing_task_ids = [item.task_id for item in response.routing_requirements]
        if len(set(routing_task_ids)) != len(routing_task_ids):
            raise ValueError("routing requirement task ids must be unique")
        if set(routing_task_ids) != task_ids:
            raise ValueError("routing requirements must cover every task exactly once")
        if {item.task_id for item in response.output_contracts.contracts} != task_ids:
            raise ValueError("output contracts must cover every task exactly once")
        phase_by_batch = {batch.id: batch.phase_id for batch in response.batches}
        task_by_batch = {task_id: batch.id for batch in response.batches for task_id in batch.task_ids}
        output_by_task = {item.task_id: item for item in response.output_contracts.contracts}

        # Resolve the requested architecture before validating output paths. A provider
        # may omit an architecture plan that was already selected by the caller.
        architecture_plan = response.architecture_plan or request.architecture_plan
        implementation_roots: list[tuple[str, str]] = []
        if architecture_plan is not None:
            for selection in architecture_plan.technology_selections:
                category = selection.category.strip().lower()
                name = selection.name.strip()
                normalized_name = name.lower()
                root = None
                if "flutter" in normalized_name:
                    root = "flutter_app"
                elif "fastapi" in normalized_name:
                    root = "fastapi_backend"
                elif category in {"frontend", "web_frontend", "client", "mobile", "desktop", "cli", "application", "tool"} and name:
                    category_slug = "".join(ch.lower() if ch.isalnum() else "_" for ch in category).strip("_")
                    technology_slug = "".join(ch.lower() if ch.isalnum() else "_" for ch in name).strip("_")
                    root = f"{category_slug}_{technology_slug}"
                elif category in {"backend", "server", "api"} and name:
                    slug = "".join(ch.lower() if ch.isalnum() else "_" for ch in name).strip("_")
                    root = f"{slug}_backend"
                if root is not None:
                    implementation_roots.append((category, root))

        source_extensions = {
            ".py", ".dart", ".js", ".jsx", ".ts", ".tsx", ".html", ".css",
            ".go", ".rs", ".java", ".kt", ".swift", ".c", ".cc", ".cpp",
            ".h", ".hpp", ".cs", ".php", ".rb", ".vue", ".svelte",
        }
        for contract in response.output_contracts.contracts:
            path = contract.relative_path.replace(chr(92), "/")
            if path == ".myagent" or path.startswith(".myagent/"):
                raise ValueError("project implementation output cannot target the MYAGENT control plane")
            filename = path.rsplit("/", 1)[-1]
            suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
            if suffix not in source_extensions:
                continue
            if not implementation_roots:
                raise ValueError("source output requires a selected technology implementation root")
            if suffix == ".dart":
                required_roots = [root for _, root in implementation_roots if root == "flutter_app"]
            elif suffix == ".py":
                required_roots = [root for category, root in implementation_roots if category in {"backend", "server", "api", "service"} or root == "fastapi_backend"]
                if not required_roots:
                    required_roots = [root for category, root in implementation_roots if category in {"desktop", "cli", "application", "tool"}]
            else:
                required_roots = [root for _, root in implementation_roots]
            if not required_roots or not any(path == root or path.startswith(root + "/") for root in required_roots):
                raise ValueError(f"implementation output path is outside its selected technology root: {path}")

        documentation_task_ids: set[str] = set()
        for item in response.documentation_intent:
            expected_phase_id = phase_by_batch.get(item.batch_id)
            if item.phase_id != expected_phase_id:
                raise ValueError(
                    "documentation intent phase/batch identity mismatch: "
                    f"documentation phase_id={item.phase_id!r}, "
                    f"batch_id={item.batch_id!r}, "
                    f"expected_phase_id={expected_phase_id!r}"
                )
            if task_by_batch.get(item.task_id) != item.batch_id:
                raise ValueError("documentation intent task/batch assignment mismatch")
            if item.task_id in documentation_task_ids:
                raise ValueError("documentation intent task ids must be unique")
            documentation_task_ids.add(item.task_id)
            output = output_by_task.get(item.task_id)
            if output is None or output.relative_path != item.relative_path:
                raise ValueError("documentation intent must match its Task output contract path")
            if output.mode not in (TaskOutputMode.CREATE_FILE, TaskOutputMode.REPLACE_FILE):
                raise ValueError("documentation intent must target a complete-file output contract")
        effective_request = request
        if architecture_plan is not None:
            if architecture_plan.project_id != request.project.id or architecture_plan.workspace_id != request.project.workspace_id:
                raise ValueError("provider architecture plan identity mismatch")
            if request.architecture_plan is not None and architecture_plan != request.architecture_plan:
                raise ValueError("provider architecture plan conflicts with the requested architecture plan")
            if request.architecture_rules and request.architecture_rules != architecture_plan.architecture_rules:
                raise ValueError("provider architecture rules conflict with requested architecture rules")
            effective_request = replace(
                request,
                architecture_rules=architecture_plan.architecture_rules,
                architecture_plan=architecture_plan,
            )
        plan = ProjectPlanBuilder.build(
            plan_id=response.plan_id,
            request=effective_request,
            tasks=response.tasks,
        )
        plan = replace(
            plan,
            output_contracts=response.output_contracts.contracts,
        )
        model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=response.phases,
            batches=response.batches,
        )
        routing = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=request.project.workspace_id,
            requirements={item.task_id: item for item in response.routing_requirements},
        )
        return ValidatedProviderProjectPlan(
            plan=plan,
            execution_model=model,
            routing_requirements=routing,
            project_intent=response.project_intent,
            mission_objective=response.mission_objective,
            architecture_intent=response.architecture_intent,
            architecture_plan=architecture_plan,
            documentation_intent=response.documentation_intent,
            execution_constraints=response.execution_constraints,
            verification_intent=response.verification_intent,
            schema_version=response.schema_version,
            output_contracts=response.output_contracts,
        )


    @classmethod
    def _documentation_intents(cls, value: Any) -> tuple[ProjectDocumentationIntent, ...]:
        if not isinstance(value, list) or not value:
            raise ValueError("documentation_intent must be a non-empty array")
        if len(value) > MAX_DOCUMENTATION_INTENTS:
            raise ValueError("documentation_intent exceeds maximum size")
        items: list[ProjectDocumentationIntent] = []
        for item in value:
            if not isinstance(item, dict):
                raise ValueError("documentation_intent entries must be objects")
            items.append(ProjectDocumentationIntent(
                relative_path=cls._text(item.get("relative_path"), "documentation_intent.relative_path"),
                purpose=cls._text(item.get("purpose"), "documentation_intent.purpose"),
                phase_id=cls._text(item.get("phase_id"), "documentation_intent.phase_id"),
                batch_id=cls._text(item.get("batch_id"), "documentation_intent.batch_id"),
                task_id=cls._text(item.get("task_id"), "documentation_intent.task_id"),
                content_responsibility=cls._text(item.get("content_responsibility"), "documentation_intent.content_responsibility"),
                verification_expectation=cls._text(item.get("verification_expectation"), "documentation_intent.verification_expectation"),
            ))
        if len({item.task_id for item in items}) != len(items):
            raise ValueError("documentation_intent task ids must be unique")
        return tuple(items)

    @classmethod
    def _architecture_plan(
        cls, value: Any, *, plan_id: str, request_project_id: str, request_workspace_id: str,
    ) -> ProjectArchitecturePlan | None:
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("architecture_plan must be an object or null")
        technologies_raw = value.get("technology_selections")
        if not isinstance(technologies_raw, list) or not technologies_raw:
            raise ValueError("architecture_plan.technology_selections must be a non-empty array")
        technologies: list[TechnologySelection] = []
        for item in technologies_raw:
            if not isinstance(item, dict):
                raise ValueError("architecture_plan technology entries must be objects")
            version = item.get("version")
            if version is not None and not isinstance(version, str):
                raise ValueError("architecture_plan technology version must be a string or null")
            technologies.append(TechnologySelection(
                category=cls._text(item.get("category"), "architecture_plan.technology.category"),
                name=cls._text(item.get("name"), "architecture_plan.technology.name"),
                version=version,
            ))

        def texts(field_name: str) -> tuple[str, ...]:
            items = cls._text_tuple(value.get(field_name, []), f"architecture_plan.{field_name}", allow_empty=True)
            if len(items) > MAX_PHASES or len(set(items)) != len(items):
                raise ValueError(f"architecture_plan.{field_name} is invalid")
            return items

        return ProjectArchitecturePlanBuilder.build(
            plan_id=plan_id,
            request=ProjectArchitecturePlanRequest(
                project=Project(id=request_project_id, name="provider-planning", workspace_id=request_workspace_id),
                technology_selections=tuple(technologies),
                structure_constraints=texts("structure_constraints"),
                architecture_rules=texts("architecture_rules"),
                required_phases=texts("required_phases"),
                required_capabilities=texts("required_capabilities"),
                verification_expectations=texts("verification_expectations"),
            ),
        )

    @staticmethod
    def _unwrap(raw: Any) -> Any:
        if isinstance(raw, dict) and "response" in raw:
            if raw.get("success") is not True:
                return None
            raw = raw.get("response")
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, str):
            candidate = raw.strip()
            if candidate.startswith("```") and candidate.endswith("```"):
                lines = candidate.splitlines()
                if len(lines) >= 3 and lines[0].strip().startswith("```") and lines[-1].strip() == "```":
                    candidate = "\n".join(lines[1:-1]).strip()
            try:
                return json.loads(candidate)
            except (TypeError, ValueError, json.JSONDecodeError):
                extracted = ProviderProjectPlanningAdapter._extract_json_object(candidate)
                if extracted is not None:
                    return extracted
                raise ValueError("provider planning response is not valid JSON")

        raise ValueError("provider planning response has unsupported type")

    @staticmethod
    def _extract_json_object(text: str) -> dict[str, Any] | None:
        """Extract one planning JSON object from otherwise noisy provider text."""
        if '"schema_version"' not in text:
            return None

        for start, character in enumerate(text):
            if character != "{":
                continue
            depth = 0
            in_string = False
            escaped = False
            for index in range(start, len(text)):
                character = text[index]
                if in_string:
                    if escaped:
                        escaped = False
                    elif character == "\\":
                        escaped = True
                    elif character == '"':
                        in_string = False
                    continue
                if character == '"':
                    in_string = True
                elif character == "{":
                    depth += 1
                elif character == "}":
                    depth -= 1
                    if depth == 0:
                        candidate = text[start : index + 1]
                        try:
                            decoded = json.loads(candidate)
                        except (TypeError, ValueError, json.JSONDecodeError):
                            break
                        if (
                            isinstance(decoded, dict)
                            and decoded.get("schema_version") == SUPPORTED_PROVIDER_PLANNING_VERSION
                        ):
                            return decoded
                        break
        return None

    @staticmethod
    def _text(value: Any, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must not be empty")
        value = value.strip()
        if len(value) > MAX_TEXT_CHARS:
            raise ValueError(f"{field_name} exceeds maximum length")
        return value

    @classmethod
    def _texts(cls, value: Any, field_name: str, maximum: int = MAX_PHASES) -> tuple[str, ...]:
        values = cls._text_tuple(value, field_name)
        if len(values) > maximum:
            raise ValueError(f"{field_name} exceeds maximum size")
        if len(set(values)) != len(values):
            raise ValueError(f"{field_name} must not contain duplicates")
        return values

    @classmethod
    def _text_tuple(cls, value: Any, field_name: str, allow_empty: bool = False) -> tuple[str, ...]:
        if not isinstance(value, list):
            raise ValueError(f"{field_name} must be an array")
        if not allow_empty and not value:
            raise ValueError(f"{field_name} must not be empty")
        return tuple(cls._text(item, field_name) for item in value)

    @staticmethod
    def _positive_int(value: Any, field_name: str) -> int:
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{field_name} must be a positive integer")
        return value

    @classmethod
    def _output_contract(cls, item: dict[str, Any]) -> TaskOutputContract:
        mode_value = item.get("mode")
        try:
            mode = TaskOutputMode(mode_value)
        except ValueError as exc:
            raise ValueError(
                f"output contract mode is unsupported: {mode_value!r}"
            ) from exc
        return TaskOutputContract(
            task_id=cls._text(item.get("task_id"), "output contract task_id"),
            relative_path=cls._text(item.get("relative_path"), "output contract relative_path"),
            mode=mode,
            section=item.get("section"),
            symbol=item.get("symbol"),
            format_id=item.get("format_id"),
            expected_prior_sha256=item.get("expected_prior_sha256"),
        )

    @classmethod
    def _routing(cls, item: dict[str, Any]) -> TaskRoutingRequirements:
        capabilities = item.get("required_capabilities")
        if not isinstance(capabilities, list) or not capabilities:
            raise ValueError("routing requirement required_capabilities must not be empty")
        modality = item.get("modality")
        if modality is not None:
            modality = cls._text(modality, "routing requirement modality")
        min_context = item.get("min_context_capacity")
        if min_context is not None:
            min_context = cls._positive_int(min_context, "routing requirement min_context_capacity")
        try:
            complexity = float(item.get("complexity", 0.5))
            min_reliability = float(item.get("min_reliability", 0.0))
            max_latency_ms = (
                float(item["max_latency_ms"])
                if item.get("max_latency_ms") is not None
                else None
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("routing requirement numeric values are invalid") from exc
        if not math.isfinite(complexity) or not math.isfinite(min_reliability):
            raise ValueError("routing requirement numeric values must be finite")
        if max_latency_ms is not None and not math.isfinite(max_latency_ms):
            raise ValueError("routing requirement max_latency_ms must be finite")
        return TaskRoutingRequirements(
            task_id=cls._text(item.get("task_id"), "routing requirement task_id"),
            required_capabilities=tuple(cls._text(value, "routing capability") for value in capabilities),
            modality=modality,
            min_context_capacity=min_context,
            complexity=complexity,
            min_reliability=min_reliability,
            max_latency_ms=max_latency_ms,
        )
