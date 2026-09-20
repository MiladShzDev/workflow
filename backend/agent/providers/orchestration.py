from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import hashlib
from typing import Mapping, Protocol

from agent.domain.models import Task
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import (
    RoutingDecision,
    RoutingPolicy,
    TaskRouter,
    TaskRoutingRequirements,
)


_MAX_IDENTIFIER_LENGTH = 128


class ProviderSessionState(StrEnum):
    CREATED = "created"
    STARTING = "starting"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ProviderOrchestrationStatus(StrEnum):
    COMPLETED = "completed"
    BLOCKED = "blocked"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class ProviderOrchestrationPolicy:
    max_provider_attempts: int = 2
    max_failover_transitions: int = 1
    max_fan_out_providers: int = 1
    allow_fan_out: bool = False
    timeout_seconds: float = 60.0
    allow_repeat_provider: bool = False

    def __post_init__(self) -> None:
        if self.max_provider_attempts < 1:
            raise ValueError("max_provider_attempts must be at least 1")
        if self.max_failover_transitions < 0:
            raise ValueError("max_failover_transitions must be non-negative")
        if self.max_failover_transitions >= self.max_provider_attempts:
            raise ValueError(
                "max_failover_transitions must be less than max_provider_attempts"
            )
        if self.max_fan_out_providers < 1:
            raise ValueError("max_fan_out_providers must be at least 1")
        if not self.allow_fan_out and self.max_fan_out_providers != 1:
            raise ValueError(
                "max_fan_out_providers must be 1 when fan-out is disabled"
            )
        if self.allow_fan_out and self.max_fan_out_providers < 2:
            raise ValueError(
                "max_fan_out_providers must be at least 2 when fan-out is enabled"
            )
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")


@dataclass(frozen=True, slots=True)
class ProviderSession:
    session_id: str
    request_id: str
    task_id: str
    provider_id: str
    attempt_index: int
    state: ProviderSessionState = ProviderSessionState.CREATED


@dataclass(frozen=True, slots=True)
class ProviderRoutingEvidence:
    selected_provider_id: str
    candidate_provider_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _required_identifier(self.selected_provider_id, "selected_provider_id")
        candidates = tuple(self.candidate_provider_ids)
        if len(candidates) != len(set(candidates)):
            raise ValueError("candidate_provider_ids must be unique")
        for provider_id in candidates:
            _required_identifier(provider_id, "candidate_provider_id")
        if self.selected_provider_id not in candidates:
            raise ValueError(
                "selected_provider_id must be present in candidate_provider_ids"
            )


@dataclass(frozen=True, slots=True)
class ProviderBudgetConsumption:
    attempts: int = 0
    failover_transitions: int = 0
    fan_out_providers: int = 0

    def __post_init__(self) -> None:
        for field_name, value in (
            ("attempts", self.attempts),
            ("failover_transitions", self.failover_transitions),
            ("fan_out_providers", self.fan_out_providers),
        ):
            if not isinstance(value, int) or value < 0:
                raise ValueError(f"{field_name} must be non-negative")


@dataclass(frozen=True, slots=True)
class ProviderResult:
    request_id: str
    task_id: str
    provider_id: str
    result_id: str

    def __post_init__(self) -> None:
        _required_identifier(self.request_id, "result.request_id")
        _required_identifier(self.task_id, "result.task_id")
        _required_identifier(self.provider_id, "result.provider_id")
        _required_identifier(self.result_id, "result.result_id")


@dataclass(frozen=True, slots=True)
class ProviderAttemptEvidence:
    session_id: str
    request_id: str
    task_id: str
    provider_id: str
    attempt_index: int
    terminal_state: ProviderSessionState
    terminal_reason: str
    routing_evidence: ProviderRoutingEvidence
    budget_consumed: ProviderBudgetConsumption
    result_id: str | None = None

    def __post_init__(self) -> None:
        _required_identifier(self.session_id, "evidence.session_id")
        _required_identifier(self.request_id, "evidence.request_id")
        _required_identifier(self.task_id, "evidence.task_id")
        _required_identifier(self.provider_id, "evidence.provider_id")
        _required_identifier(self.terminal_reason, "evidence.terminal_reason")
        if self.terminal_state not in {
            ProviderSessionState.COMPLETED,
            ProviderSessionState.FAILED,
            ProviderSessionState.CANCELLED,
        }:
            raise ValueError("terminal_state must be terminal")
        if self.routing_evidence.selected_provider_id != self.provider_id:
            raise ValueError("routing evidence provider mismatch")
        if self.attempt_index < 0:
            raise ValueError("attempt_index must be non-negative")


@dataclass(frozen=True, slots=True)
class ProviderOrchestrationResult:
    status: ProviderOrchestrationStatus
    request_id: str
    task_id: str
    selected_provider_id: str | None
    attempts: tuple[ProviderAttemptEvidence, ...]
    terminal_reason: str
    budget_consumption: ProviderBudgetConsumption
    response: dict | None = None


class ProviderSessionManagerProtocol(Protocol):
    def create_session(
        self, request_id: str, task_id: str, provider_id: str, attempt_index: int
    ) -> ProviderSession: ...

    def start_session(self, session_id: str) -> ProviderSession: ...

    def mark_active(self, session_id: str) -> ProviderSession: ...

    def complete_session(
        self, session_id: str, provider_result: ProviderResult
    ) -> ProviderAttemptEvidence: ...

    def fail_session(
        self, session_id: str, reason: str
    ) -> ProviderAttemptEvidence: ...

    def cancel_session(
        self, session_id: str, reason: str
    ) -> ProviderAttemptEvidence: ...

    def get_session(self, session_id: str) -> ProviderSession: ...


class ProviderSessionManager(ProviderSessionManagerProtocol):
    def __init__(
        self,
        *,
        policy: ProviderOrchestrationPolicy | None = None,
        routing_evidence: ProviderRoutingEvidence | None = None,
    ) -> None:
        self.policy = policy or ProviderOrchestrationPolicy()
        self.routing_evidence = routing_evidence
        self._sessions: dict[str, ProviderSession] = {}
        self._identity_index: dict[tuple[str, str, str, int], str] = {}
        self._evidence: dict[str, ProviderAttemptEvidence] = {}

    def create_session(
        self, request_id: str, task_id: str, provider_id: str, attempt_index: int
    ) -> ProviderSession:
        request_id = _required_identifier(request_id, "request_id")
        task_id = _required_identifier(task_id, "task_id")
        provider_id = _required_identifier(provider_id, "provider_id")
        if not isinstance(attempt_index, int) or not (
            0 <= attempt_index < self.policy.max_provider_attempts
        ):
            raise ValueError("attempt_index is outside the provider attempt budget")

        identity = (request_id, task_id, provider_id, attempt_index)
        if identity in self._identity_index:
            raise ValueError("duplicate provider session identity")

        session_id = _session_id(*identity)
        session = ProviderSession(
            session_id=session_id,
            request_id=request_id,
            task_id=task_id,
            provider_id=provider_id,
            attempt_index=attempt_index,
        )
        self._sessions[session_id] = session
        self._identity_index[identity] = session_id
        return session

    def start_session(self, session_id: str) -> ProviderSession:
        session = self._require(session_id)
        self._require_state(session, ProviderSessionState.CREATED)
        return self._replace(session, ProviderSessionState.STARTING)

    def mark_active(self, session_id: str) -> ProviderSession:
        session = self._require(session_id)
        self._require_state(session, ProviderSessionState.STARTING)
        return self._replace(session, ProviderSessionState.ACTIVE)

    def complete_session(
        self, session_id: str, provider_result: ProviderResult
    ) -> ProviderAttemptEvidence:
        session = self._require(session_id)
        self._validate_result_identity(session, provider_result)
        if session.state == ProviderSessionState.COMPLETED:
            evidence = self._evidence[session.session_id]
            if evidence.result_id == provider_result.result_id:
                return evidence
            raise ValueError("conflicting terminal update")
        self._require_state(session, ProviderSessionState.ACTIVE)
        return self._terminal(
            session,
            ProviderSessionState.COMPLETED,
            "provider_completed",
            result_id=provider_result.result_id,
        )

    def fail_session(
        self, session_id: str, reason: str
    ) -> ProviderAttemptEvidence:
        return self._finish_with_reason(
            session_id, ProviderSessionState.FAILED, reason
        )

    def cancel_session(
        self, session_id: str, reason: str
    ) -> ProviderAttemptEvidence:
        return self._finish_with_reason(
            session_id, ProviderSessionState.CANCELLED, reason
        )

    def get_session(self, session_id: str) -> ProviderSession:
        return self._require(session_id)

    def _finish_with_reason(
        self, session_id: str, state: ProviderSessionState, reason: str
    ) -> ProviderAttemptEvidence:
        session = self._require(session_id)
        reason = _required_identifier(reason, "reason")
        if session.state == state:
            evidence = self._evidence[session.session_id]
            if evidence.terminal_reason == reason:
                return evidence
            raise ValueError("conflicting terminal update")
        self._require_state(session, ProviderSessionState.ACTIVE)
        return self._terminal(session, state, reason)

    def _terminal(
        self,
        session: ProviderSession,
        state: ProviderSessionState,
        reason: str,
        *,
        result_id: str | None = None,
    ) -> ProviderAttemptEvidence:
        evidence = ProviderAttemptEvidence(
            session_id=session.session_id,
            request_id=session.request_id,
            task_id=session.task_id,
            provider_id=session.provider_id,
            attempt_index=session.attempt_index,
            terminal_state=state,
            terminal_reason=reason,
            routing_evidence=self.routing_evidence
            or ProviderRoutingEvidence(
                selected_provider_id=session.provider_id,
                candidate_provider_ids=(session.provider_id,),
            ),
            budget_consumed=ProviderBudgetConsumption(
                attempts=session.attempt_index + 1
            ),
            result_id=result_id,
        )
        self._evidence[session.session_id] = evidence
        self._replace(session, state)
        return evidence

    def _replace(
        self, session: ProviderSession, state: ProviderSessionState
    ) -> ProviderSession:
        updated = ProviderSession(
            session_id=session.session_id,
            request_id=session.request_id,
            task_id=session.task_id,
            provider_id=session.provider_id,
            attempt_index=session.attempt_index,
            state=state,
        )
        self._sessions[session.session_id] = updated
        return updated

    def _require(self, session_id: str) -> ProviderSession:
        session_id = _required_identifier(session_id, "session_id")
        try:
            return self._sessions[session_id]
        except KeyError as exc:
            raise KeyError(f"Unknown provider session: {session_id}") from exc

    @staticmethod
    def _require_state(
        session: ProviderSession, expected: ProviderSessionState
    ) -> None:
        if session.state != expected:
            raise ValueError(
                f"invalid provider session transition from {session.state.value}"
            )

    @staticmethod
    def _validate_result_identity(
        session: ProviderSession, result: ProviderResult
    ) -> None:
        if not isinstance(result, ProviderResult):
            raise ValueError("provider_result must be a ProviderResult")
        if (
            result.request_id != session.request_id
            or result.task_id != session.task_id
            or result.provider_id != session.provider_id
        ):
            raise ValueError("provider_result identity does not match session")


def _required_identifier(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > _MAX_IDENTIFIER_LENGTH:
        raise ValueError(f"{field_name} exceeds {_MAX_IDENTIFIER_LENGTH} characters")
    return value


def _session_id(
    request_id: str, task_id: str, provider_id: str, attempt_index: int
) -> str:
    identity = f"{request_id}\x00{task_id}\x00{provider_id}\x00{attempt_index}"
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
    return f"provider-session-{digest}"


@dataclass(frozen=True, slots=True)
class ProviderRoutingOutcome:
    """Typed bounded outcome for routing and optional session creation."""

    request_id: str
    task_id: str
    routing_decision: RoutingDecision
    session: ProviderSession | None = None
    session_manager: ProviderSessionManager | None = None


class ProviderRoutingCoordinator:
    """Integrate canonical TaskRouter selection with bounded session creation.

    This coordinator does not execute providers, mutate TaskGraph/Workspace state,
    inspect credentials, or choose a provider outside TaskRouter's decision.
    """

    def __init__(self, router: TaskRouter | None = None) -> None:
        self._router = router or TaskRouter()

    def route_and_create_session(
        self,
        *,
        request_id: str,
        task: Task,
        requirements: TaskRoutingRequirements,
        registry: ProviderRegistry,
        profiles: Mapping[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        orchestration_policy: ProviderOrchestrationPolicy | None = None,
        routing_policy: RoutingPolicy | None = None,
        now=None,
        excluded_provider_ids: frozenset[str] = frozenset(),
        attempt_index: int = 0,
    ) -> ProviderRoutingOutcome:
        request_id = _required_identifier(request_id, "request_id")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if requirements.task_id != task.id:
            raise ValueError("routing requirements task_id must match task.id")

        decision = self._router.route(
            requirements,
            registry.list(),
            profiles,
            health,
            quota,
            policy=routing_policy,
            now=now,
            excluded_provider_ids=excluded_provider_ids,
        )
        if not decision.routable:
            return ProviderRoutingOutcome(
                request_id=request_id,
                task_id=task.id,
                routing_decision=decision,
            )

        selected_provider_id = decision.selected_provider_id
        if selected_provider_id is None:
            raise ValueError("routable routing decision must select a provider")
        if selected_provider_id in excluded_provider_ids:
            raise ValueError("routing decision selected an excluded provider")
        if registry.get(selected_provider_id) is None:
            raise ValueError("routing decision selected an unknown provider")

        policy = orchestration_policy or ProviderOrchestrationPolicy()
        if not isinstance(attempt_index, int) or not (
            0 <= attempt_index < policy.max_provider_attempts
        ):
            raise ValueError("attempt_index is outside the provider attempt budget")
        manager = ProviderSessionManager(
            policy=policy,
            routing_evidence=ProviderRoutingEvidence(
                selected_provider_id=selected_provider_id,
                candidate_provider_ids=tuple(
                    candidate.provider_id for candidate in decision.candidates
                ),
            ),
        )
        session = manager.create_session(
            request_id,
            task.id,
            selected_provider_id,
            attempt_index,
        )
        return ProviderRoutingOutcome(
            request_id=request_id,
            task_id=task.id,
            routing_decision=decision,
            session=session,
            session_manager=manager,
        )
