# Phase 15 — Autonomous Execution Lifecycle Contract

## Scope

This contract defines the bounded composition boundary for one autonomous Task lifecycle evaluation:

```
Execution Outcome
      ↓
VerificationEngine (completed execution only)
      ↓
DiagnosisEngine
      ↓
RecoveryManager
      ↓
RecoveryIntegrationBoundary
      ↓
NONE / BLOCKED / Phase 14 RETRY intent / Phase 13 REPLAN intent
```

The boundary evaluates exactly one lifecycle step. It does not execute providers, Actions, retries, replans or scheduling.

## Input

`AutonomousLifecycleInput` is immutable and bounded. It contains:

- `request_id`;
- a typed `Task`;
- `DiagnosisExecutionStatus`;
- bounded execution reason;
- optional `VerificationInput`;
- current immutable recovery budget consumption;
- immutable recovery policy;
- optional bounded retry/replan attempt indexes.

A completed execution must provide verification input. Non-completed execution must not provide verification input, preventing contradictory lifecycle evidence.

## Evaluation Semantics

1. For `COMPLETED`, `VerificationEngine` evaluates the Task acceptance criteria.
2. The resulting verification result is passed to `DiagnosisEngine`.
3. For non-completed execution statuses, verification is skipped and the execution outcome is diagnosed directly.
4. `RecoveryManager` consumes the typed diagnosis and current budgets.
5. `RecoveryIntegrationBoundary` translates the recovery intent into a provider-neutral Phase 14 retry request or Phase 13 replan request.
6. Terminal `NONE` and `BLOCKED` produce no dispatch request.

## Identity

The same `request_id`, mission ID, project ID and task ID must be preserved through:

```
Task
→ VerificationResult
→ DiagnosisResult
→ RecoveryDecision
→ RecoveryIntegrationDecision
```

Identity mismatch is fail-closed.

## Authority Boundaries

- Phase 15 lifecycle composition does not select providers.
- Phase 14 remains the provider-routing/session/failover authority.
- Phase 13 remains the replan validation/materialization authority.
- VerificationEngine remains the terminal Task verification authority.
- RecoveryManager remains the bounded recovery decision authority.

## Explicit Non-Goals

This boundary does not:

- invoke ProviderRuntimeCoordinator;
- select or replace providers;
- execute Actions;
- mutate Workspace/filesystem;
- mutate TaskGraph/ProjectPlan;
- invoke the planner;
- persist lifecycle state;
- implement a retry/replan loop;
- schedule Tasks;
- inspect credentials/secrets;
- bypass the canonical Action pipeline.

## Boundedness

The lifecycle boundary performs one deterministic evaluation and returns one immutable result. It never loops internally.

Retry and replan attempt numbers are explicit inputs and remain bounded by the existing RecoveryIntegrationBoundary and owning Phase 14/Phase 13 contracts.

## Validation Requirement

Acceptance requires real local evidence for:

- focused lifecycle + verification + diagnosis + recovery + integration tests;
- full backend regression;
- `python -m compileall -q agent api core main.py`;
- `git diff --check`.

Only after those commands pass may documentation history and project context be marked as validated.
