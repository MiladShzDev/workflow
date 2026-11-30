from __future__ import annotations

from dataclasses import dataclass
import hashlib
import logging
import re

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
from agent.semantic.nlu import NaturalLanguageIntent, NaturalLanguageIntentResolver, ProviderRequiredError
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

        _logger.info(
            "SEMANTIC_ADMISSION_START request_id=%s request_chars=%s provider_first=true",
            request_id,
            len(normalized),
        )
        try:
            classifier = getattr(self._semantic_resolver, "classify_async", None)
            classification = None
            if callable(classifier):
                classification = await classifier(normalized, request_id)
                # The canonical boundary decides whether classification is reliable.
                resolution = Phase25IntentResolutionBoundary.resolve(classification)
                classified_kind = resolution.kind
                _logger.info(
                    "SEMANTIC_ADMISSION_CLASSIFIED request_id=%s kind=%s confidence=%.3f evidence_count=%s",
                    request_id,
                    classified_kind,
                    resolution.confidence,
                    len(resolution.evidence),
                )
                if classified_kind in {Phase25IntentKind.CHAT, Phase25IntentKind.QUESTION}:
                    # Stage A is control-plane metadata only. ExecutionEngine must
                    # continue with Stage B using the original user prompt.
                    _logger.info(
                        "SEMANTIC_ADMISSION_RESPONSE_ONLY_ROUTE request_id=%s kind=%s stage_b_required=true operations=%s",
                        request_id,
                        classified_kind,
                        len(classification.operations),
                    )
                    return ApplicationIntentIntegrationResult(
                        handled=False,
                        resolved_intent=classification,
                    )
                if classified_kind == Phase25IntentKind.PROJECT:
                    # Legacy injected interpreters may return a complete semantic
                    # graph from classify_async for compatibility. If so, validate
                    # it through the canonical adapter before planning; never let
                    # contradictory identities or mixed executable operations skip
                    # the fail-closed admission boundary.
                    if (
                        isinstance(classification, NaturalLanguageIntent)
                        and classification.operations
                        and classification.goal.strip() != "classification only"
                    ):
                        if (
                            self._is_existing_workspace_task(classification)
                            and not self._has_project_identity(classification)
                        ):
                            return ApplicationIntentIntegrationResult(
                                handled=False,
                                resolved_intent=classification,
                                execution_intent=self._local_execution_intent(classification),
                            )
                        application_intent = CanonicalApplicationIntentAdapter.adapt(
                            classification
                        )
                        if application_intent is None:
                            return ApplicationIntentIntegrationResult(
                                handled=True,
                                decision=IntelligenceDecision(
                                    kind=IntelligenceDecisionKind.REJECT,
                                    reason="Natural-language project intent is insufficient, contradictory, or contains unsupported operations.",
                                ),
                            )
                        planning_request = self._canonical_project_plan_request(
                            request_id=request_id,
                            intent=application_intent,
                        )
                    else:
                        # Production classification is deliberately minimal. Route
                        # it directly to the dedicated planner without generating
                        # a second semantic operation graph.
                        planning_request = self._canonical_project_plan_request_from_user_request(
                            request_id=request_id,
                            user_request=normalized,
                        )
                    try:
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

            # TASK needs its structured operation graph in a separate interaction.
            # The classifier's result is never treated as executable operation data.
            _logger.info(
                "SEMANTIC_ADMISSION_SECOND_PASS_START request_id=%s classified_kind=%s",
                request_id,
                getattr(classification, "phase25_kind", "legacy"),
            )
            resolved = await self._semantic_resolver.resolve_async(normalized, request_id)
            phase25 = Phase25IntentResolutionBoundary.resolve(resolved)
            if (
                classification is not None
                and resolution.kind != Phase25IntentKind.AMBIGUOUS
                and phase25.kind != resolution.kind
            ):
                raise ValueError("request classification disagreed with semantic resolution")
        except (ValueError, RuntimeError, ProviderRequiredError) as exc:
            # Keep provider payloads/prompts out of logs; traceback pinpoints the
            # exact admission boundary that raised the failure.
            _logger.exception(
                "SEMANTIC_ADMISSION_FAILED request_id=%s exception_type=%s",
                request_id,
                type(exc).__name__,
            )
            return ApplicationIntentIntegrationResult(
                handled=True,
                decision=IntelligenceDecision(
                    kind=IntelligenceDecisionKind.REJECT,
                    reason=f"Natural-language intent admission failed: {exc}",
                ),
            )

        if phase25.kind == Phase25IntentKind.TASK:
            executable_intent = self._local_execution_intent(resolved)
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
            # One bounded, provider-backed classification retry handles transient
            # classifier uncertainty without guessing from topic or wording. Only a
            # high-confidence CHAT/QUESTION result may enter the response-only path;
            # TASK/PROJECT still require their normal semantic contracts.
            if callable(classifier):
                try:
                    retry_classification = await classifier(normalized, request_id)
                    retry_resolution = Phase25IntentResolutionBoundary.resolve(
                        retry_classification
                    )
                except (ValueError, RuntimeError, ProviderRequiredError) as exc:
                    _logger.info(
                        "SEMANTIC_ADMISSION_RETRY_UNAVAILABLE request_id=%s exception_type=%s",
                        request_id,
                        type(exc).__name__,
                    )
                else:
                    _logger.info(
                        "SEMANTIC_ADMISSION_RETRY_RESULT request_id=%s kind=%s confidence=%.3f evidence_count=%s",
                        request_id,
                        retry_resolution.kind,
                        retry_resolution.confidence,
                        len(retry_resolution.evidence),
                    )
                    if retry_resolution.kind in {
                        Phase25IntentKind.CHAT,
                        Phase25IntentKind.QUESTION,
                    }:
                        # Classification carries no operation graph, so it can only
                        # authorize the isolated text-response path.
                        return ApplicationIntentIntegrationResult(
                            handled=False,
                            resolved_intent=retry_classification,
                        )
            # A narrow deterministic recovery is permitted only for an explicit
            # Persian explanation request. It produces a response-only QUESTION
            # with no operations; it cannot authorize workspace or application actions.
            if self._is_explicit_persian_explanation_request(normalized):
                recovered = NaturalLanguageIntent(
                    kind="question",
                    language="fa",
                    confidence=0.90,
                    parameters={},
                    operations=(),
                    goal="Answer the user's explicit informational question in chat.",
                    entities={},
                    requirements=(),
                    constraints={},
                    phase25_kind=Phase25IntentKind.QUESTION,
                    evidence=(
                        "The request explicitly asks in Persian for an explanation and contains no application-operation instruction.",
                    ),
                )
                _logger.warning(
                    "SEMANTIC_ADMISSION_RESPONSE_ONLY_RECOVERY request_id=%s kind=QUESTION reason=explicit_persian_explanation operations=0",
                    request_id,
                )
                return ApplicationIntentIntegrationResult(
                    handled=False,
                    resolved_intent=recovered,
                )
            return ApplicationIntentIntegrationResult(
                handled=True,
                decision=IntelligenceDecision(
                    kind=IntelligenceDecisionKind.REJECT,
                    reason="Natural-language intent is ambiguous or below the admission confidence threshold.",
                ),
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
    def _is_explicit_persian_explanation_request(text: str) -> bool:
        """Recognize a narrow, response-only Persian explanation form.

        This is intentionally not a topic classifier: it requires an explicit
        explanation verb at the end of the request and does not infer operations.
        """
        if not isinstance(text, str):
            return False
        normalized = " ".join(text.strip().casefold().split())
        return bool(
            re.fullmatch(
                r"(?:در مورد|درباره|راجع به)\s+.+\s+(?:به من\s+)?(?:توضیح بده|توضیح بدهید|توضیح دهید|شرح بده|شرح بدهید|شرح دهید)[.!؟?،,؛;]*",
                normalized,
            )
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
            "create_directory",
            "list_files",
            "search_files",
            "delete_file",
            "move_file",
            "computer_use",
        }
        operations = []
        for operation in intent.operations:
            if not isinstance(operation, dict):
                return None
            kind = operation.get("kind")
            parameters = operation.get("parameters", {})
            if kind not in executable_kinds or not isinstance(parameters, dict):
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
            metadata={"intent_resolution": "provider_nlu"},
        )

    @staticmethod
    def _has_project_identity(intent) -> bool:
        """Return whether the semantic graph carries a stable project identity.

        An explicit project label or a consistent directory root across file
        operations means the request describes a project layout, not merely
        artifacts to place in the current workspace.
        """
        if not isinstance(intent, NaturalLanguageIntent):
            return False

        name_keys = ("project_name", "project", "name")
        for source in (intent.parameters, intent.entities or {}):
            if any(
                isinstance(source.get(key), str) and source[key].strip()
                for key in name_keys
            ):
                return True

        roots: list[str] = []
        for operation in intent.operations:
            if not isinstance(operation, dict) or operation.get("kind") not in {
                "create_file", "write_file"
            }:
                continue
            parameters = operation.get("parameters", {})
            if not isinstance(parameters, dict):
                return False
            path = parameters.get("path")
            if not isinstance(path, str):
                return False
            normalized = path.strip().replace("\\", "/")
            if "/" not in normalized or normalized.startswith("/"):
                return False
            root = normalized.split("/", 1)[0].strip()
            if not root or root in {".", ".."}:
                return False
            roots.append(root.casefold())

        return bool(roots) and len(roots) == sum(
            1 for operation in intent.operations
            if isinstance(operation, dict)
            and operation.get("kind") in {"create_file", "write_file"}
        ) and len(set(roots)) == 1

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
            "create_file",
            "write_file",
            "create_directory",
            "list_files",
            "search_files",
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
            if kind in {"create_file", "write_file", "create_directory"}:
                path = parameters.get("path")
                if not isinstance(path, str) or not path.strip():
                    return False
                normalized = path.strip().replace("\\", "/")
                if normalized.startswith("/") or any(
                    part in {".", ".."} for part in normalized.split("/")
                ):
                    return False
                if kind in {"create_file", "write_file"} and not isinstance(
                    parameters.get("content"), str
                ):
                    return False

        return True

    @staticmethod
    def _canonical_project_plan_request_from_user_request(
        *,
        request_id: str,
        user_request: str,
    ) -> ProjectPlanRequest:
        """Create stable planning identity from the original request without NLU graph generation."""
        suffix = hashlib.sha256(request_id.encode("utf-8")).hexdigest()[:16]
        mission_id = f"mission-classified-{suffix}"
        project_id = f"project-classified-{suffix}"
        workspace_id = f"workspace-classified-{suffix}"
        objective = user_request.strip()
        if not objective:
            raise ValueError("project request must not be empty")
        project_name = " ".join(objective.split())[:80] or f"Requested project {suffix[:8]}"
        mission = Mission(
            id=mission_id,
            project_id=project_id,
            title=project_name,
            objective=objective,
            acceptance_criteria=(objective,),
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id=project_id,
            name=project_name,
            workspace_id=workspace_id,
        )
        return ProjectPlanRequest(
            mission=mission,
            project=project,
            max_parallelism=1,
            max_tasks=64,
        )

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
