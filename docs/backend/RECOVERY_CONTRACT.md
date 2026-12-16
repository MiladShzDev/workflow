# Phase 15 — Recovery Contract + RecoveryManager Boundary

## Status

Bounded architectural contract for Phase 15 Batch 3. This batch defines a deterministic recovery-decision boundary above the existing DiagnosisEngine and Phase 14 provider orchestration.

## Canonical flow

```
ProviderOrchestrationResult / VerificationResult
                ↓
        DiagnosisEngine
                ↓
          DiagnosisResult
                ↓
        RecoveryManager
                ↓
       RecoveryDecision
        ↙            ↘
      RETRY          REPLAN
        ↓              ↓
 Phase 14 routing   Phase 13 planner
 boundary            boundary
```

RecoveryManager emits intent only. It does not execute the intent.

## Contract

### RecoveryPolicy

Explicit bounded policy fields:
- `max_recovery_attempts`
- `max_retry_attempts`
- `max_replan_attempts`
- `max_mission_recovery_attempts`
- `allow_retry`
- `allow_replan`

The implementation enforces hard upper bounds on all counters.

### RecoveryBudgetConsumption

Immutable counters record consumed recovery, retry, replan and Mission-level recovery attempts. A decision consumes at most one recovery strategy attempt.

### RecoveryInput

Contains a typed `DiagnosisResult` and current `RecoveryBudgetConsumption`. Raw provider output, credentials, filesystem state and arbitrary LLM text are outside this boundary.

### RecoveryDecision

Contains an explicit `RecoveryStrategy`, Mission/Project/Task identity, bounded reason and resulting budget consumption. It cannot contain a provider selection.

### Strategies

- `NONE`: no recovery is required.
- `RETRY`: request another execution attempt; any provider selection remains owned by Phase 14 `TaskRouter`/provider orchestration.
- `REPLAN`: request a bounded planner replan through the existing Phase 13 replan contract.
- `BLOCKED`: recovery is unsafe, unavailable, or budget-exhausted.

Deterministic order for recoverable failures:

```
retry budget available → RETRY
retry exhausted + replan budget available → REPLAN
otherwise → BLOCKED
```

Execution BLOCKED, CANCELLED and DIAGNOSIS_BLOCKED are fail-closed to `BLOCKED`.

## Explicit non-goals

This batch does not run a retry loop, invoke TaskRouter, select/replace a provider, mutate TaskGraph or ProjectPlan, invoke the planner, persist state, mutate Workspace/filesystem, inspect credentials, bypass the Action pipeline, schedule autonomous work, or own provider lifecycle.

## Acceptance criteria

- typed immutable RecoveryPolicy/Input/Decision contracts;
- explicit bounded recovery/retry/replan/Mission budgets;
- deterministic strategy ordering;
- no provider selection authority;
- no execution/retry loop;
- focused tests cover success, retry, replan fallback, blocked states, budget exhaustion and provider-selection rejection.