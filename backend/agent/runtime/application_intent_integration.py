from __future__ import annotations

from dataclasses import dataclass

from agent.domain.intake import MissionIntakeRequest
from agent.domain.intelligence import (
    IntelligenceBoundary,
    IntelligenceDecision,
    IntelligenceDecisionKind,
    IntelligenceRequest,
    IntentIntakeBoundary,
)
from agent.domain.intelligence_local_runtime import (
    DeterministicLocalIntelligenceRuntime,
)
from agent.domain.intelligence_runtime import RuntimeIntelligenceAdapter
from agent.domain.materialization import MissionProjectPlanMaterializationBoundary
from agent.domain.provider_project_planning import ValidatedProviderProjectPlan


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
            raise TypeError("request must be a MissionIntakeRequest")
        return request


class ApplicationIntentIntegrationBoundary:
    """Connect bounded Phase 19/20 intent and intelligence into task submission.

    Ordinary coding/file requests remain on the existing path. Explicit
    mission/project contracts remain compatible; generic natural-language
    Generic natural-language requests are passed through unchanged; project
    admission requires an explicit machine-readable prefix.
    """

    _EXPLICIT_PREFIXES = ("mission:", "project:")

    def __init__(
        self,
        *,
        intake=None,
        intelligence=None,
        materialization=None,
    ) -> None:
        self._intake = intake or _PassthroughIntentIntake()
        self._intelligence = intelligence or RuntimeIntelligenceAdapter(
            DeterministicLocalIntelligenceRuntime()
        )
        self._materialization = (
            materialization or MissionProjectPlanMaterializationBoundary()
        )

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
        # Only explicit machine-readable project/mission prefixes enter this boundary.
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
        """Handle only explicit local project contracts; never ask a Provider to classify a request.

        All other user requests pass through unchanged to the normal response
        path. Provider-side intent classification and semantic-admission retries
        are intentionally not part of request admission.
        """
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string")
        if not isinstance(task, str) or not task.strip():
            raise ValueError("task must be a non-empty string")

        normalized = task.strip()
        if normalized.casefold().startswith(self._EXPLICIT_PREFIXES):
            return self.evaluate(request_id=request_id, task=normalized)

        return ApplicationIntentIntegrationResult(handled=False)

    @staticmethod
    def summarize(
        result: ApplicationIntentIntegrationResult,
    ) -> dict[str, object]:
        if not isinstance(result, ApplicationIntentIntegrationResult):
            raise TypeError("result must be an ApplicationIntentIntegrationResult")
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
