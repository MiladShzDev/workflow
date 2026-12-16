"""Provider-independent Intelligence and Intent Intake contracts.

Concrete Intelligence implementations may later use any provider/model/runtime,
but they must return only bounded, structured, untrusted decisions.
No Workspace, credential, routing, execution, persistence, or autonomous-loop
authority is exposed here.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol, runtime_checkable

from agent.domain.canonical_application_intent import CanonicalApplicationIntent
from agent.domain.intake import MissionIntakeRequest
from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.planner_proposal import SemanticPlannerProposal
from agent.domain.semantic_planner_materializer import SemanticPlannerMaterializer


MAX_INTELLIGENCE_REQUEST_ID_LENGTH = 200
MAX_INTELLIGENCE_REASON_LENGTH = 1000
MAX_PLAN_ID_LENGTH = 200


def _required_text(value: str, field_name: str, max_length: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{field_name} exceeds {max_length} characters")
    return value


@runtime_checkable
class IntentIntake(Protocol):
    """Replaceable boundary for accepting already-bounded user intent."""

    def intake(self, *, request: MissionIntakeRequest) -> MissionIntakeRequest:
        ...


class IntentIntakeBoundary:
    """Fail-closed admission boundary for Intent Intake implementations."""

    @staticmethod
    def intake(
        *,
        intake: IntentIntake,
        request: MissionIntakeRequest,
    ) -> MissionIntakeRequest:
        if not isinstance(request, MissionIntakeRequest):
            raise ValueError("request must be a MissionIntakeRequest")
        if not isinstance(intake, IntentIntake):
            raise ValueError("intake must implement IntentIntake")

        accepted = intake.intake(request=request)
        if not isinstance(accepted, MissionIntakeRequest):
            raise ValueError("intent intake must return a MissionIntakeRequest")
        if accepted.request_id != request.request_id:
            raise ValueError("intent intake must preserve request_id")
        return accepted


@dataclass(frozen=True, slots=True)
class IntelligenceRequest:
    """Structured request entering the replaceable Intelligence boundary."""

    request_id: str
    intent: MissionIntakeRequest
    application_intent: CanonicalApplicationIntent | None = None

    def __post_init__(self) -> None:
        _required_text(
            self.request_id,
            "intelligence_request.request_id",
            MAX_INTELLIGENCE_REQUEST_ID_LENGTH,
        )
        if not isinstance(self.intent, MissionIntakeRequest):
            raise ValueError("intelligence_request.intent must be a MissionIntakeRequest")
        if self.intent.request_id != self.request_id:
            raise ValueError(
                "intelligence_request.request_id must match intent.request_id"
            )
        if self.application_intent is not None and not isinstance(
            self.application_intent, CanonicalApplicationIntent
        ):
            raise ValueError(
                "intelligence_request.application_intent must be CanonicalApplicationIntent"
            )


@dataclass(frozen=True, slots=True)
class IntelligenceProposal:
    """Untrusted structured proposal spanning intent through plan materialization."""

    request_id: str
    mission: Mission
    project: Project
    plan_request: ProjectPlanRequest
    planner_proposal: SemanticPlannerProposal
    plan_id: str

    def __post_init__(self) -> None:
        _required_text(self.request_id, "intelligence_proposal.request_id", MAX_INTELLIGENCE_REQUEST_ID_LENGTH)
        if not isinstance(self.mission, Mission):
            raise ValueError("intelligence_proposal.mission must be a Mission")
        if not isinstance(self.project, Project):
            raise ValueError("intelligence_proposal.project must be a Project")
        if not isinstance(self.plan_request, ProjectPlanRequest):
            raise ValueError(
                "intelligence_proposal.plan_request must be a ProjectPlanRequest"
            )
        if not isinstance(self.planner_proposal, SemanticPlannerProposal):
            raise ValueError(
                "intelligence_proposal.planner_proposal must be a SemanticPlannerProposal"
            )

        if self.mission.project_id != self.project.id:
            raise ValueError("intelligence proposal mission/project scope mismatch")
        if self.plan_request.mission != self.mission:
            raise ValueError("intelligence proposal plan_request mission mismatch")
        if self.plan_request.project != self.project:
            raise ValueError("intelligence proposal plan_request project mismatch")
        if self.planner_proposal.mission_id != self.mission.id:
            raise ValueError("intelligence proposal planner mission mismatch")
        if self.planner_proposal.project_id != self.project.id:
            raise ValueError("intelligence proposal planner project mismatch")

        _required_text(self.plan_id, "intelligence_proposal.plan_id", MAX_PLAN_ID_LENGTH)


class IntelligenceDecisionKind(StrEnum):
    PROPOSE = "propose"
    CLARIFY = "clarify"
    REJECT = "reject"


@dataclass(frozen=True, slots=True)
class IntelligenceDecision:
    """Fail-closed decision produced by Intelligence."""

    kind: IntelligenceDecisionKind
    proposal: IntelligenceProposal | None = None
    reason: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.kind, IntelligenceDecisionKind):
            raise ValueError("intelligence_decision.kind must be an IntelligenceDecisionKind")

        if self.kind is IntelligenceDecisionKind.PROPOSE:
            if not isinstance(self.proposal, IntelligenceProposal):
                raise ValueError("propose decision requires an IntelligenceProposal")
            if self.reason:
                raise ValueError("propose decision must not carry a reason")
            return

        if self.proposal is not None:
            raise ValueError("non-propose decision must not carry a proposal")
        _required_text(
            self.reason,
            "intelligence_decision.reason",
            MAX_INTELLIGENCE_REASON_LENGTH,
        )


@runtime_checkable
class Intelligence(Protocol):
    """Replaceable application-level Intelligence contract."""

    def decide(self, *, request: IntelligenceRequest) -> IntelligenceDecision:
        ...


class IntelligenceBoundary:
    """Fail-closed boundary between Intelligence and deterministic materialization."""

    @staticmethod
    def decide(
        *,
        intelligence: Intelligence,
        request: IntelligenceRequest,
    ) -> IntelligenceDecision:
        if not isinstance(request, IntelligenceRequest):
            raise ValueError("request must be an IntelligenceRequest")
        if not isinstance(intelligence, Intelligence):
            raise ValueError("intelligence must implement Intelligence")

        decision = intelligence.decide(request=request)
        if not isinstance(decision, IntelligenceDecision):
            raise ValueError("intelligence must return an IntelligenceDecision")

        validated = IntelligenceDecision(
            kind=decision.kind,
            proposal=decision.proposal,
            reason=decision.reason,
        )
        if validated.proposal is not None and validated.proposal.request_id != request.request_id:
            raise ValueError("intelligence proposal request_id does not match request")
        return validated

    @staticmethod
    def materialize(*, decision: IntelligenceDecision) -> ProjectPlan:
        if not isinstance(decision, IntelligenceDecision):
            raise ValueError("decision must be an IntelligenceDecision")
        if decision.kind is not IntelligenceDecisionKind.PROPOSE:
            raise ValueError("only a PROPOSE decision can be materialized")
        if decision.proposal is None:
            raise ValueError("PROPOSE decision requires a proposal")

        proposal = decision.proposal
        return SemanticPlannerMaterializer.materialize(
            request=proposal.plan_request,
            proposal=proposal.planner_proposal,
            plan_id=proposal.plan_id,
        )
