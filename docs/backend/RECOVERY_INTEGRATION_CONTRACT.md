# Phase 15 — Recovery Integration Boundary Contract

## Status

Bounded contract for connecting the Phase 15 recovery decision boundary to the existing Phase 14 provider orchestration and Phase 13 planner/replan boundaries.

## Canonical flow

```
VerificationResult
      ↓
DiagnosisEngine
      ↓
DiagnosisResult + request_id
      ↓
RecoveryManager
      ↓
RecoveryDecision + request_id
      ↓
RecoveryIntegrationBoundary
      ├── RETRY  → ProviderRetryRequest → Phase 14
      └── REPLAN → TaskReplanRequest   → Phase 13
```

The integration boundary translates intent. It does not execute retry, route providers, mutate TaskGraph/ProjectPlan, or invoke the planner.

## Execution identity

Phase 14 orchestration is scoped by `request_id` in addition to Mission/Project/Task identity. Therefore Phase 15 Diagnosis and Recovery results explicitly preserve the originating `request_id`.

Identity is fail-closed:
- request/mission/project/task identity is required and bounded;
- the integration decision must exactly match the RecoveryDecision identity;
- no downstream request may synthesize or replace an identity field.

## RETRY integration

`RecoveryStrategy.RETRY` becomes an immutable `ProviderRetryRequest` containing:
- request_id;
- mission_id;
- project_id;
- task_id;
- next_attempt_index;
- recovery reason.

It contains no provider ID and performs no routing. Phase 14 remains responsible for invoking `TaskRouter`, applying provider exclusions, creating a fresh session and enforcing provider attempt/failover budgets.

The integration boundary requires an explicit bounded next attempt index and never loops internally.

## REPLAN integration

`RecoveryStrategy.REPLAN` becomes an immutable `TaskReplanRequest` containing:
- request_id;
- mission_id;
- project_id;
- task_id;
- replan_attempt;
- recovery reason.

It contains no TaskGraph mutation or planner output. Phase 13 remains responsible for validating and materializing any explicit replan proposal through its existing bounded replan contracts.

The integration boundary requires an explicit bounded replan attempt and never invokes the planner internally.

## Terminal strategies

`NONE` and `BLOCKED` produce no dispatch request.

A blocked/cancelled/diagnosis-blocked recovery outcome cannot accidentally become a retry or replan request.

## Explicit non-goals

- no provider selection;
- no provider replacement by name;
- no retry loop;
- no replan loop;
- no TaskGraph/ProjectPlan mutation;
- no planner invocation;
- no ProviderRuntimeCoordinator ownership;
- no persistence;
- no Workspace/filesystem mutation;
- no credential inspection;
- no Action-pipeline bypass;
- no autonomous scheduling.

## Bounds

Integration attempt indexes are bounded to the existing Phase 15 integration safety ceiling and are validated as integers. Actual provider attempt and planner replan budgets remain authoritative in their owning Phase 14 and Phase 13 contracts.

## Validation requirement

This batch is not considered locally validated until the developer machine demonstrates:
- focused diagnosis/recovery/integration tests pass;
- full backend regression passes;
- `python -m compileall -q agent api core main.py` passes;
- `git diff --check` passes.

Documentation history must only be marked PASS after those commands produce real evidence.
