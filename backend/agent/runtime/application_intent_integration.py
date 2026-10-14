from __future__ import annotations

from dataclasses import dataclass
import hashlib
import logging

from agent.domain.canonical_application_intent import CanonicalApplicationIntentAdapter
from agent.domain.intake import MissionIntakeRequest
from agent.domain.intelligence import (
    IntelligenceBoundary,
    IntelligenceDecision,
    IntelligenceDecisionKind,
    IntelligenceRequest,
    IntentIntakeBoundary,
)
from agent.domain.intelligence_local_runtime import DeterministicLocalIntelligenceRuntime
from agent.domain.materialization import MissionProjectPlanMaterializationBoundary
from agent.domain.models import Mission, MissionStatus, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.provider_project_planning import (
    ProviderProjectPlanningAdapter,
    ValidatedProviderProjectPlan,
)
from agent.domain.phase25_intent_resolution import Phase25IntentResolutionBoundary
from agent.semantic.models import SemanticOperation, StructuredIntent
from agent.semantic.nlu import Phase25IntentKind
from agent.semantic.nlu import (
    NaturalLanguageIntent,
    NaturalLanguageIntentResolver,
    ProviderRequiredError,
)
from agent.domain.intelligence_runtime import RuntimeIntelligenceAdapter


_logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ApplicationIntentIntegrationResult:
    """Bounded production-submission decision for explicit/project workflow intent."""

    handled: bool
    decision: IntelligenceDecision | None = None
    plan: object | None = None
    provider_plan: ValidatedProviderProjectPlan | None = None
    resolved_intent: object | None = None
    execution_intent: object | None = None

    @property
    def kind(self) -> str | None:
        if self.decision is not None:
            return self.decision.kind.value
        if self.provider_plan is not None:
            return IntelligenceDecisionKind.PROPOSE.value
        return None


class _PassthroughIntentIntake:
    """Admission adapter for already bounded application task text."""

    def intake(self, *, request: MissionIntakeRequest) -> MissionIntakeRequest:
        if not isinstance(request, MissionIntakeRequest):
            raise ValueError("request must be a MissionIntakeRequest")
        return request


class ApplicationIntentIntegrationBoundary:
    """Connect bounded Phase 19/20 intent and intelligence into task submission.

    Ordinary coding/file requests remain on the existing path. Explicit
    mission/project contracts remain compatible; generic natural-language
    Projects are admitted only through the canonical async semantic/provider
    path.
    """

    _EXPLICIT_PREFIXES = ("mission:", "project:")

    def __init__(
        self,
        *,
        intake=None,
        intelligence=None,
        materialization=None,
        project_workflow=None,
        semantic_resolver=None,
        project_planner=None,
    ) -> None:
        self._intake = intake or _PassthroughIntentIntake()
        self._intelligence = intelligence or RuntimeIntelligenceAdapter(
            DeterministicLocalIntelligenceRuntime()
        )
        self._materialization = (
            materialization or MissionProjectPlanMaterializationBoundary()
        )
        self._semantic_resolver = semantic_resolver or NaturalLanguageIntentResolver()
        self._project_planner = project_planner or ProviderProjectPlanningAdapter()

    def evaluate(
        self,
        *,
        request_id: str,
        task: str,
    ) -> ApplicationIntentIntegrationResult:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string")
        if not isinstance(task, str) or not task.strip():
            raise ValueError("task must be a non-empty string")

        normalized = task.strip()
        is_explicit = normalized.casefold().startswith(self._EXPLICIT_PREFIXES)
        # Generic natural-language Project admission is intentionally async-only:
        # the canonical provider-backed semantic boundary lives in evaluate_async().
        # The former Flutter/Android Studio/counter recognizer is not consulted.
        if not is_explicit:
            return ApplicationIntentIntegrationResult(handled=False)

        request = MissionIntakeRequest(
            request_id=request_id,
            text=normalized,
        )
        admitted = IntentIntakeBoundary.intake(
            intake=self._intake,
            request=request,
        )
        decision = IntelligenceBoundary.decide(
            intelligence=self._intelligence,
            request=IntelligenceRequest(
                request_id=request_id,
                intent=admitted,
            ),
        )

        plan = None
        if decision.kind is IntelligenceDecisionKind.PROPOSE:
            plan = self._materialization.materialize(proposal=decision.proposal)

        return ApplicationIntentIntegrationResult(
            handled=True,
            decision=decision,
            plan=plan,
        )

    async def evaluate_async(
        self,
        *,
        request_id: str,
        task: str,
    ) -> ApplicationIntentIntegrationResult:
        """Admit generic high-level natural-language project intent.

        Explicit mission/project contracts and the legacy counter workflow keep
        their existing deterministic path. Other requests are resolved through
        the canonical non-executing NLU boundary; low-level literal actions are
        deliberately left to the existing semantic/action pipeline.
        """
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string")
        if not isinstance(task, str) or not task.strip():
            raise ValueError("task must be a non-empty string")

        normalized = task.strip()
        is_explicit = normalized.casefold().startswith(self._EXPLICIT_PREFIXES)
        if is_explicit:
            return self.evaluate(request_id=request_id, task=normalized)

        try:
            resolved = await self._semantic_resolver.resolve_async(
                normalized,
                request_id,
            )
            phase25 = Phase25IntentResolutionBoundary.resolve(resolved)
        except (ValueError, ProviderRequiredError) as exc:
            return ApplicationIntentIntegrationResult(
                handled=True,
                decision=IntelligenceDecision(
                    kind=IntelligenceDecisionKind.REJECT,
                    reason=f"Natural-language intent admission failed: {exc}",
                ),
            )

        if phase25.kind == Phase25IntentKind.TASK:
            executable_intent = self._local_execution_intent(resolved)
            if executable_intent is None:
                return ApplicationIntentIntegrationResult(
                    handled=True,
                    decision=IntelligenceDecision(
                        kind=IntelligenceDecisionKind.REJECT,
                        reason=(
                            "The task graph contains an operation that is not "
                            "supported by the local execution boundary. No "
                            "workspace mutation was attempted."
                        ),
                    ),
                    resolved_intent=resolved,
                )
            return ApplicationIntentIntegrationResult(
                handled=False,
                resolved_intent=resolved,
                execution_intent=executable_intent,
            )

        if phase25.kind in {
            Phase25IntentKind.CHAT,
            Phase25IntentKind.QUESTION,
        }:
            return ApplicationIntentIntegrationResult(
                handled=False,
                resolved_intent=resolved,
            )

        if phase25.kind == Phase25IntentKind.AMBIGUOUS:
            return ApplicationIntentIntegrationResult(
                handled=True,
                decision=IntelligenceDecision(
                    kind=IntelligenceDecisionKind.REJECT,
                    reason="Natural-language intent is ambiguous or below the admission confidence threshold.",
                ),
            )

        # An explicit workspace_name with root-level artifacts describes work
        # inside the active workspace, not creation of a new Project. Prefer that
        # bounded execution route before deriving a Project name from the NLU goal.
        # An explicit project_name/project/name still takes precedence and keeps
        # genuine Project planning on the canonical provider-backed path.
        entities = resolved.entities if isinstance(resolved.entities, dict) else {}
        parameters = resolved.parameters if isinstance(resolved.parameters, dict) else {}
        has_existing_workspace = (
            isinstance(entities.get("workspace_name"), str)
            and bool(entities["workspace_name"].strip())
        )
        has_explicit_project_identity = any(
            isinstance(source.get(key), str) and bool(source[key].strip())
            for source in (parameters, entities)
            for key in ("project_name", "project", "name")
        )
        if (
            has_existing_workspace
            and not has_explicit_project_identity
            and self._is_existing_workspace_task(resolved)
        ):
            _logger.info(
                "NLU_EXISTING_WORKSPACE_TASK request_id=%s operations=%s",
                request_id,
                sorted({operation["kind"] for operation in resolved.operations}),
            )
            return ApplicationIntentIntegrationResult(
                handled=False,
                resolved_intent=resolved,
                execution_intent=self._local_execution_intent(resolved),
            )

        application_intent = CanonicalApplicationIntentAdapter.adapt(resolved)
        if application_intent is None:
            if resolved.kind == "create_file":
                return ApplicationIntentIntegrationResult(handled=False)
            if self._is_existing_workspace_task(resolved):
                _logger.info(
                    "NLU_EXISTING_WORKSPACE_TASK request_id=%s operations=%s",
                    request_id,
                    sorted({operation["kind"] for operation in resolved.operations}),
                )
                return ApplicationIntentIntegrationResult(
                    handled=False,
                    resolved_intent=resolved,
                    execution_intent=self._local_execution_intent(resolved),
                )
            return ApplicationIntentIntegrationResult(
                handled=True,
                decision=IntelligenceDecision(
                    kind=IntelligenceDecisionKind.REJECT,
                    reason="Natural-language project intent is insufficient or ambiguous.",
                ),
            )

        try:
            planning_request = self._canonical_project_plan_request(
                request_id=request_id,
                intent=application_intent,
            )
            provider_plan = await self._project_planner.plan(
                request=planning_request,
                user_request=normalized,
                request_id=request_id,
            )
        except (TypeError, ValueError, RuntimeError) as exc:
            return ApplicationIntentIntegrationResult(
                handled=True,
                decision=IntelligenceDecision(
                    kind=IntelligenceDecisionKind.REJECT,
                    reason=f"Provider-backed project planning failed: {exc}",
                ),
            )

        return ApplicationIntentIntegrationResult(
            handled=True,
            plan=provider_plan.plan,
            provider_plan=provider_plan,
        )

    @staticmethod
    def _local_execution_intent(intent) -> StructuredIntent | None:
        """Adapt admitted NLU operations to the existing ActionProtocol path.

        NaturalLanguageIntent is an admission graph, not an executable intent
        for ExecutionEngine. Convert only supported local action kinds to the
        canonical StructuredIntent consumed by IntentConverter/ActionMapper;
        ActionProtocol and ActionValidator remain the execution boundary.
        """
        if not isinstance(intent, NaturalLanguageIntent) or not intent.operations:
            return None

        executable_kinds = {
            "create_file",
            "write_file",
            "read_file",
            "create_directory",
            "list_files",
            "search_files",
            "delete_file",
            "move_file",
            "computer_use",
        }
        verification_kinds = {
            "verify_file_content",
            "verify_workspace_ui_visibility",
            "report_operation_results",
        }
        operations = []
        expected_file_contents = {}
        ui_visibility_paths = []
        saw_report_step = False
        for operation in intent.operations:
            if not isinstance(operation, dict):
                return None
            kind = operation.get("kind")
            parameters = operation.get("parameters", {})
            if not isinstance(parameters, dict):
                return None
            if kind == "verify_file_content":
                path = parameters.get("path")
                expected = parameters.get("expected_content")
                if not isinstance(path, str) or not path.strip() or not isinstance(expected, str):
                    return None
                expected_file_contents[path.strip()] = expected
                # A read is an executable action; exact comparison is performed
                # after the local ActionProtocol pipeline returns its read-back.
                operations.append(SemanticOperation(name="read_file", parameters={"path": path.strip()}))
                continue
            if kind == "verify_workspace_ui_visibility":
                path = parameters.get("path")
                if not isinstance(path, str) or not path.strip():
                    return None
                ui_visibility_paths.append(path.strip())
                continue
            if kind == "report_operation_results":
                if parameters.get("only_report_verified_results") is not True:
                    return None
                saw_report_step = True
                continue
            if kind == "create_project":
                # Provider NLU sometimes emits create_project as a high-level
                # label even when the request targets the active workspace.
                # Do not create project metadata or a second workspace here:
                # safely interpret a single-segment project name as the folder
                # requested by subsequent file operations, through ActionProtocol.
                project_name = parameters.get("project_name")
                if (
                    not isinstance(project_name, str)
                    or not project_name.strip()
                    or project_name.strip() in {".", ".."}
                    or "/" in project_name.strip()
                    or "\\" in project_name.strip()
                ):
                    return None
                operations.append(
                    SemanticOperation(
                        name="create_directory",
                        parameters={"path": project_name.strip()},
                    )
                )
                continue
            if kind not in executable_kinds:
                return None
            if kind == "read_file":
                path = parameters.get("path")
                if not isinstance(path, str) or not path.strip():
                    return None
            operations.append(
                SemanticOperation(name=kind, parameters=dict(parameters))
            )

        if not operations:
            return None
        return StructuredIntent(
            intent=intent.kind,
            requires_execution=True,
            operations=operations,
            explanation=intent.goal,
            metadata={
                "intent_resolution": "provider_nlu",
                "expected_file_contents": expected_file_contents,
                "ui_visibility_paths": ui_visibility_paths,
                "report_verified_results": saw_report_step,
            },
        )

    @staticmethod
    def _is_existing_workspace_task(intent) -> bool:
        """Route bounded artifact/UI tasks to normal execution when no Project identity exists.

        A PROJECT classification alone must not force Project creation for a task
        that targets an existing workspace. These operations still pass through
        the ordinary provider execution and ActionProtocol validation boundary;
        this predicate never executes the provider-supplied operation graph.
        """
        if not isinstance(intent, NaturalLanguageIntent):
            return False
        if intent.phase25_kind != Phase25IntentKind.PROJECT or not intent.operations:
            return False

        allowed_operations = {
            "create_project",
            "create_file",
            "write_file",
            "read_file",
            "create_directory",
            "list_files",
            "search_files",
            "verify_file_content",
            "verify_workspace_ui_visibility",
            "report_operation_results",
            "computer_use",
        }
        if any(
            not isinstance(operation, dict)
            or operation.get("kind") not in allowed_operations
            or not isinstance(operation.get("parameters", {}), dict)
            for operation in intent.operations
        ):
            return False

        artifact_operations = [
            operation
            for operation in intent.operations
            if operation["kind"] in {"create_file", "write_file"}
        ]
        if not artifact_operations:
            return False

        for operation in intent.operations:
            kind = operation["kind"]
            parameters = operation.get("parameters", {})
            if kind == "create_project":
                project_name = parameters.get("project_name")
                if (
                    not isinstance(project_name, str)
                    or not project_name.strip()
                    or project_name.strip() in {".", ".."}
                    or "/" in project_name.strip()
                    or "\\" in project_name.strip()
                ):
                    return False
                continue

            if kind in {
                "create_file",
                "write_file",
                "read_file",
                "create_directory",
                "list_files",
                "search_files",
                "verify_file_content",
                "verify_workspace_ui_visibility",
            }:
                path = parameters.get("path")
                if not isinstance(path, str) or not path.strip():
                    return False
                normalized = path.strip().replace("\\", "/")
                # Listing the workspace root is a legitimate inspection step;
                # dot segments remain forbidden for every other operation and
                # parent traversal is never accepted.
                if kind == "list_files" and normalized == ".":
                    continue
                if normalized.startswith("/") or any(
                    part in {".", ".."} for part in normalized.split("/")
                ):
                    return False
                if kind in {"create_file", "write_file"} and not isinstance(
                    parameters.get("content"), str
                ):
                    return False
                if kind == "verify_file_content" and not isinstance(
                    parameters.get("expected_content"), str
                ):
                    return False

            if kind == "report_operation_results" and parameters.get(
                "only_report_verified_results"
            ) is not True:
                return False

        return True

    @staticmethod
    def _canonical_project_plan_request(
        *,
        request_id: str,
        intent,
    ) -> ProjectPlanRequest:
        suffix = hashlib.sha256(request_id.encode("utf-8")).hexdigest()[:16]
        mission_id = f"mission-nlu-{suffix}"
        project_id = f"project-nlu-{suffix}"
        workspace_id = f"workspace-nlu-{suffix}"
        criteria = intent.requirements
        if not criteria:
            raise ValueError("canonical project intent requires at least one requirement")

        mission = Mission(
            id=mission_id,
            project_id=project_id,
            title=intent.project_name,
            objective=intent.goal,
            acceptance_criteria=criteria,
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id=project_id,
            name=intent.project_name,
            workspace_id=workspace_id,
        )
        return ProjectPlanRequest(
            mission=mission,
            project=project,
            max_parallelism=1,
            max_tasks=64,
        )

    @staticmethod
    def summarize(
        result: ApplicationIntentIntegrationResult,
    ) -> dict[str, object]:
        if not isinstance(result, ApplicationIntentIntegrationResult):
            raise ValueError("result must be an ApplicationIntentIntegrationResult")
        if not result.handled:
            return {"handled": False}

        decision = result.decision
        if decision is None and result.provider_plan is None:
            raise ValueError("handled result must contain a decision or provider plan")

        payload: dict[str, object] = {
            "handled": True,
            "decision": (
                decision.kind.value
                if decision is not None
                else IntelligenceDecisionKind.PROPOSE.value
            ),
        }
        if decision is not None and decision.reason:
            payload["reason"] = decision.reason
        if result.provider_plan is not None:
            payload["planning"] = {
                "schema_version": result.provider_plan.schema_version,
                "project_intent": result.provider_plan.project_intent,
                "mission_objective": result.provider_plan.mission_objective,
                "architecture_intent": list(result.provider_plan.architecture_intent),
                "execution_constraints": list(result.provider_plan.execution_constraints),
                "verification_intent": list(result.provider_plan.verification_intent),
            }

        if result.plan is not None:
            payload["mission"] = {
                "id": result.plan.mission.id,
                "title": result.plan.mission.title,
                "objective": result.plan.mission.objective,
                "acceptance_criteria": list(
                    result.plan.mission.acceptance_criteria
                ),
            }
            payload["project"] = {
                "id": result.plan.project.id,
                "name": result.plan.project.name,
                "workspace_id": result.plan.project.workspace_id,
            }
            payload["project_plan"] = {
                "id": result.plan.plan_id,
                "task_graph_id": result.plan.task_graph.id,
                "task_ids": list(result.plan.task_graph.task_ids),
            }

        return payload
