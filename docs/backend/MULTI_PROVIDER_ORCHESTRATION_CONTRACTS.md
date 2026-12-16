# Phase 14 — Intelligent Multi-Provider Orchestration Contracts

## Status

Contract-first definition for Phase 14. This document defines the boundary only; it does not introduce provider execution, verification/recovery loops, persistence, or Workspace mutation.

## Architectural position

Phase 13 terminates at a validated and materialized `ProjectPlan / TaskGraph`. Phase 14 introduces the bounded orchestration boundary that can consume a TaskGraph task, obtain a deterministic routing decision, establish a bounded provider session, and return typed provider-attribution evidence.

Canonical flow:

```text
ProjectPlan / TaskGraph
        ↓
TaskRoutingRequirements
        ↓
TaskRouter
        ↓
ProviderSessionManager
        ↓
ProviderBridge / existing provider runtime
        ↓
Typed ProviderOrchestrationResult
```

The existing deterministic execution boundary remains authoritative:

```text
Provider output
    ↓
Semantic Layer
    ↓
ActionProtocol
    ↓
ActionValidator
    ↓
ActionExecutor
    ↓
Workspace / Process / Computer Use
```

No provider/session component may bypass this path.

## Goals

1. Consume structured TaskGraph task intent, not raw planner text.
2. Reuse `TaskRouter` as the canonical provider eligibility and selection boundary.
3. Define explicit provider session identity and bounded lifecycle.
4. Preserve provider health/quota eligibility and observable routing evidence.
5. Support bounded compatible failover with explicit budget consumption.
6. Permit bounded fan-out/collaboration only through an explicit orchestration policy.
7. Preserve deterministic result attribution and ordering.
8. Return typed, non-executable provider orchestration evidence.
9. Fail closed on malformed routing decisions, unavailable providers, session failures, and exhausted budgets.
10. Keep the orchestration layer free of Workspace, credential inspection, persistence, and arbitrary process execution.

## Non-goals

- NLP/LLM planner implementation.
- Provider-specific vendor heuristics.
- Autonomous verification/recovery loops.
- Unbounded retry, fan-out, or TaskGraph growth.
- Credential/password/token/cookie inspection.
- Direct Workspace/filesystem mutation.
- Arbitrary shell/process execution.
- Replacing `ExecutionEngine`.
- Persisting execution evidence outside existing lifecycle boundaries.

## Contracts

### 1. Provider session identity

A session is scoped to one task execution attempt and one selected provider.

Required identity fields:

- `session_id`: non-empty bounded identifier.
- `request_id`: existing request identity.
- `task_id`: TaskGraph task identity.
- `provider_id`: selected provider identity.
- `attempt_index`: zero-based bounded attempt number.

The session record is immutable evidence; mutable runtime state belongs to the session manager implementation.

### 2. Session lifecycle

Allowed lifecycle states:

```text
CREATED → STARTING → ACTIVE → COMPLETED
                     └──────→ FAILED
                     └──────→ CANCELLED
```

Terminal states cannot transition again.

A session cannot become ACTIVE unless the selected provider remains eligible under the current routing/health/quota boundary.



### 2.1 Session manager command surface

The first implementation slice SHALL expose a typed, synchronous domain surface with these operations:

```
create_session(request_id, task_id, provider_id, attempt_index) -> ProviderSession
start_session(session_id) -> ProviderSession
mark_active(session_id) -> ProviderSession
complete_session(session_id, provider_result) -> ProviderAttemptEvidence
fail_session(session_id, reason) -> ProviderAttemptEvidence
cancel_session(session_id, reason) -> ProviderAttemptEvidence
get_session(session_id) -> ProviderSession
```

`create_session` is the only operation that creates a session identity. Lifecycle commands SHALL validate the current state and reject invalid transitions. Terminal operations SHALL be idempotent only when the requested terminal state and identity are identical; conflicting terminal updates are rejected.

The manager SHALL maintain an in-memory identity index for the active orchestration scope. A duplicate `(request_id, task_id, provider_id, attempt_index)` MUST NOT create a second session.

The manager SHALL NOT call `ProviderBridge`, `ExecutionEngine`, `Workspace`, `ProcessManager`, or credential stores in this domain-only slice. Runtime composition is a later adapter concern.

### 2.2 Session identity and attempt bounds

`attempt_index` is zero-based and MUST satisfy `0 <= attempt_index < policy.max_provider_attempts`. `provider_id` MUST be the canonical `ProviderDefinition.id` and MUST NOT be derived from display names.

The manager SHALL reject empty or malformed request/task/provider identifiers, negative or out-of-budget attempt indexes, duplicate session identity, and any mutation whose supplied request/task/provider identity differs from the stored identity.

### 2.3 Explicit transition table

| Current | Command | Next |
|---|---|---|
| `CREATED` | `start_session` | `STARTING` |
| `STARTING` | `mark_active` | `ACTIVE` |
| `ACTIVE` | `complete_session` | `COMPLETED` |
| `ACTIVE` | `fail_session` | `FAILED` |
| `ACTIVE` | `cancel_session` | `CANCELLED` |

No other transition is valid. In particular, `CREATED -> ACTIVE` is invalid; `STARTING -> terminal` is invalid; terminal -> any state is invalid; cancellation does not transition through `FAILED`; and failover cannot begin until the prior session is terminal.
### 3. Orchestration policy

The policy must explicitly bound:

- maximum provider attempts;
- maximum compatible failover transitions;
- maximum fan-out providers;
- whether collaboration/fan-out is permitted;
- per-task timeout/budget;
- whether a failed provider may be retried only through a fresh bounded session.

Defaults must be finite and safe. Zero means disabled where a budget is optional; there is no unlimited sentinel.

### 4. Routing boundary

The orchestrator must invoke `TaskRouter.route(...)` and consume only its typed `RoutingDecision`.

It must not:

- infer provider capability itself;
- override health/quota eligibility;
- select by provider name;
- inspect credentials;
- silently substitute a provider outside the routing decision.

A non-routable decision is a bounded blocked outcome.

### 5. Failover

Failover is allowed only when:

- the policy permits another attempt;
- a compatible candidate exists;
- the new candidate is eligible under `TaskRouter`;
- the previous attempt has reached a terminal state;
- the transition is recorded in typed evidence.

Failover is not an autonomous retry loop. The attempt/failover budgets are authoritative.



### 5.1 Deterministic failover procedure

Failover SHALL be a bounded orchestration decision, not an internal retry loop.

For a failed terminal attempt:

1. Record the failed `provider_id` and `attempt_index`.
2. Increment consumed attempt/failover budget exactly once.
3. Construct fresh routing requirements from the same immutable TaskGraph task and request context.
4. Invoke `TaskRouter.route(...)` again through its typed interface.
5. The routing invocation MUST receive an exclusion set containing every provider already attempted for the task execution scope.
6. Accept only a typed decision whose selected provider is eligible and is not in the exclusion set.
7. If no eligible candidate remains, return the typed blocked/failed outcome; do not synthesize a provider.
8. Create the next session with `attempt_index + 1`.
9. A failed provider may only be reused if an explicit policy permits a fresh session; the default Phase 14.1 policy is no repeat of an already-attempted provider.

The orchestration layer SHALL NOT select the next provider by iterating the registry, provider display name, capability strings, or health fields itself. Eligibility and candidate selection remain owned by `TaskRouter`.

The router invocation and resulting candidate identity SHALL be recorded in `ProviderAttemptEvidence`.
### 6. Bounded fan-out / collaboration

Fan-out is opt-in through policy and has a finite provider count.

Every provider attempt receives an explicit attribution. Results are never merged by positional assumption.

If aggregation is required, the existing deterministic decision/aggregation contract remains authoritative; this Phase does not redefine winner semantics.

### 7. Provider output trust boundary

Provider output remains untrusted.

The orchestration result may carry structured provider metadata/evidence needed by downstream semantic processing, but it must not expose executable Workspace mutation instructions as an execution authority.

No raw provider response may be sent directly to `ActionExecutor`, `Workspace`, or `ProcessManager`.

### 8. Typed orchestration result

The result must distinguish at least:

- `COMPLETED`
- `BLOCKED`
- `FAILED`
- `CANCELLED`

It must include:

- task identity;
- request identity;
- final selected provider or explicit absence;
- ordered attempt evidence;
- terminal reason;
- bounded budget consumption.

Result records are immutable and deterministic in representation.

### 9. Cancellation and timeout

Cancellation must terminate the active session and prevent creation of additional attempts.

Timeout must be bounded at the orchestration boundary and must not create an implicit retry.

### 10. Side-effect boundary

Provider orchestration may coordinate provider runtime calls, but it must not:

- mutate Workspace;
- mutate TaskGraph;
- mutate ProjectPlan;
- inspect or persist credentials;
- bypass `ProviderBridge`;
- execute arbitrary processes;
- own verification or recovery policy.



### 8.1 Typed result shapes

The minimum typed fields are:

```
ProviderSession
  session_id: str
  request_id: str
  task_id: str
  provider_id: str
  attempt_index: int
  state: ProviderSessionState

ProviderOrchestrationPolicy
  max_provider_attempts: int
  max_failover_transitions: int
  max_fan_out_providers: int
  allow_fan_out: bool
  timeout_seconds: finite positive number
  allow_repeat_provider: bool

ProviderAttemptEvidence
  session_id: str
  request_id: str
  task_id: str
  provider_id: str
  attempt_index: int
  terminal_state: ProviderSessionState
  terminal_reason: str
  routing_evidence: typed routing evidence
  budget_consumed: typed bounded counters

ProviderOrchestrationResult
  status: COMPLETED | BLOCKED | FAILED | CANCELLED
  request_id: str
  task_id: str
  selected_provider_id: str | None
  attempts: ordered immutable sequence[ProviderAttemptEvidence]
  terminal_reason: str
  budget_consumption: typed bounded counters
```

The exact Python representation MAY use frozen dataclasses/enums or an equivalent typed immutable representation, but mutable dictionaries MUST NOT be the canonical domain contract. `routing_evidence` MUST reference provider IDs and typed routing facts; it MUST NOT contain credentials, secret values, or provider-name-based selection rationale.
## Failure-closed requirements

The implementation must reject:

- invalid request/task identity;
- malformed routing decision;
- unavailable or ineligible provider;
- invalid session transition;
- duplicate session identity;
- attempt/fan-out budget overflow;
- provider result with mismatched request/task/provider identity;
- non-terminal failover transition;
- post-cancellation attempt creation.

No partial orchestration result may be reported as successful.

## Determinism requirements

For identical validated inputs and equivalent provider state:

- candidate selection remains delegated to deterministic `TaskRouter`;
- attempt ordering is explicit;
- provider attribution is identity-based;
- fan-out result ordering is deterministic;
- budget accounting is deterministic;
- terminal status and reason are deterministic.

No wall-clock randomness, provider-name preference, or unordered collection iteration may influence selection.

## Required implementation surface

The implementation slice should introduce the smallest typed surface necessary for:

- `ProviderSession` immutable identity/state evidence;
- `ProviderOrchestrationPolicy`;
- `ProviderAttemptEvidence`;
- `ProviderOrchestrationResult`;
- `ProviderSessionManager` protocol/implementation;
- orchestration tests covering valid flow, failover, fan-out bounds, cancellation, timeout, identity mismatch, invalid transitions, unavailable providers and budget exhaustion.

The implementation must compose existing routing/provider runtime boundaries rather than duplicate them.

## Validation

Before implementation is considered complete:

1. focused Phase 14 contract tests pass;
2. planner/provider routing regression passes;
3. full backend test suite passes;
4. `python -m compileall` passes;
5. `git diff --check` passes;
6. validation evidence is added to `docs/history/VALIDATION_LOG.md`;
7. `CURRENT_PHASE.md`, Phase 14 handoff/context and relevant architecture documentation are synchronized.

## Explicit dependency on later phases

VerificationEngine and RecoveryManager belong to Phase 15. Phase 14 may emit bounded orchestration evidence for them, but must not implement their autonomous lifecycle.

Project lifecycle/build/test/artifact orchestration belongs to Phase 16. General Computer Use belongs to Phase 17.
