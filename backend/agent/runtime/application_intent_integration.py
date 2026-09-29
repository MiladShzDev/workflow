from __future__ import annotations

from dataclasses import dataclass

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
from agent.domain.project_workflow_intent import (
    DeterministicProjectWorkflowIntent,
)
from agent.domain.phase25_intent_resolution import Phase25IntentResolutionBoundary
from agent.semantic.nlu import Phase25IntentKind
from agent.semantic.nlu import NaturalLanguageIntentResolver, ProviderRequiredError
from agent.domain.intelligence_runtime import RuntimeIntelligenceAdapter


@dataclass(frozen=True, slots=True)
class ApplicationIntentIntegrationResult:
    """Bounded production-submission decision for explicit/project workflow intent."""

    handled: bool
    decision: IntelligenceDecision | None = None
    plan: object | None = None

    @property
    def kind(self) -> str | None:
        return self.decision.kind.value if self.decision is not None else None


class _PassthroughIntentIntake:
    """Admission adapter for already bounded application task text."""

    def intake(self, *, request: MissionIntakeRequest) -> MissionIntakeRequest:
        if not isinstance(request, MissionIntakeRequest):
            raise ValueError("request must be a MissionIntakeRequest")
        return request


class ApplicationIntentIntegrationBoundary:
    """Connect bounded Phase 19/20 intent and intelligence into task submission.

    Ordinary coding/file requests remain on the existing path. In addition to
    explicit mission/project contracts, Slice 2.2 admits only the allowlisted
    Flutter + Android Studio counter project workflow.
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
    ) -> None:
        self._intake = intake or _PassthroughIntentIntake()
        self._intelligence = intelligence or RuntimeIntelligenceAdapter(
            DeterministicLocalIntelligenceRuntime()
        )
        self._materialization = (
            materialization or MissionProjectPlanMaterializationBoundary()
        )
        self._project_workflow = (
            project_workflow or DeterministicProjectWorkflowIntent()
        )
        self._semantic_resolver = semantic_resolver or NaturalLanguageIntentResolver()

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
        is_supported_project_workflow = (
            self._project_workflow.recognize(normalized) is not None
        )
        if not is_explicit and not is_supported_project_workflow:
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

        if phase25.kind in {
            Phase25IntentKind.TASK,
            Phase25IntentKind.CHAT,
            Phase25IntentKind.QUESTION,
        }:
            return ApplicationIntentIntegrationResult(handled=False)

        if phase25.kind == Phase25IntentKind.AMBIGUOUS:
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
            return ApplicationIntentIntegrationResult(
                handled=True,
                decision=IntelligenceDecision(
                    kind=IntelligenceDecisionKind.REJECT,
                    reason="Natural-language project intent is insufficient or ambiguous.",
                ),
            )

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
                application_intent=application_intent,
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

    @staticmethod
    def summarize(
        result: ApplicationIntentIntegrationResult,
    ) -> dict[str, object]:
        if not isinstance(result, ApplicationIntentIntegrationResult):
            raise ValueError("result must be an ApplicationIntentIntegrationResult")
        if not result.handled:
            return {"handled": False}

        decision = result.decision
        if decision is None:
            raise ValueError("handled result must contain a decision")

        payload: dict[str, object] = {
            "handled": True,
            "decision": decision.kind.value,
        }
        if decision.reason:
            payload["reason"] = decision.reason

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
