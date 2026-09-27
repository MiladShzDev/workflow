# Phase 23.7.5 — Canonical ExecutionLoop Crash Recovery — Definition

**Status:** CLOSED — implementation and local validation complete
**Date:** 2026-09-27
**Phase:** 23.7 — Crash-Safe & Side-Effect-Aware Autonomous Execution Recovery

## 1. Architectural gap

Phase 23.7.3 makes operation outcome durable and Phase 23.7.4 provides evidence-only reconciliation, but the production canonical execution path currently stops a task as BLOCKED when a durable operation is UNKNOWN. The reconciler is not yet composed into the canonical `ProjectExecutionLoop` recovery path.

The bounded gap is therefore:

`durable UNKNOWN → operation-specific reconciliation → recovery classification → canonical ProjectExecutionLoop continuation or fail-closed stop`

## 2. Goal

Make `ProjectExecutionLoop` the single authority that consumes reconciliation results for unresolved operations after restart/crash, without creating a second recovery or execution engine.

The loop must:
1. discover unresolved durable operations belonging to the active project execution;
2. bind them to the current persisted revision/lineage/task identity;
3. invoke the existing evidence-only reconciliation boundary;
4. consume only the resulting `EFFECT_PRESENT | EFFECT_ABSENT | EFFECT_UNKNOWN`;
5. prevent unsafe duplicate execution;
6. continue only when the reconciled effect establishes a safe canonical state;
7. remain fail-closed when evidence is missing, stale, conflicting or ambiguous.

## 3. Canonical flow

`ProjectExecutionLoop → OperationOutcomeStore → Reconciliation → EffectClassification → existing execution/recovery state transition → ProjectExecutionLoop`

The loop remains orchestration authority. `ActionProtocol → ActionValidator → ActionExecutor` remains the only mutation authority.

## 4. Required semantics

### EFFECT_PRESENT
The operation's side effect is established by authoritative evidence. The loop must not execute the same operation again. It may advance the task only through the existing state/verification machinery, with verification remaining distinct from reconciliation.

### EFFECT_ABSENT
No side effect is established. The loop may re-enter the existing canonical execution path only under the existing bounded policy and only with the same durable operation identity/attempt semantics. It must not silently reset the operation to `NOT_STARTED`.

### EFFECT_UNKNOWN
The loop must remain fail-closed. No automatic retry or duplicate execution is permitted.

### Identity / lineage
Reconciliation must use the durable active operation identity. Stale project/workspace/task/plan/revision/lineage/operation/attempt bindings must fail closed.

### Restart
A process recreation must discover the same durable unresolved operation rather than constructing a fresh identity that bypasses reconciliation.

## 5. State and verification boundaries

- `OperationOutcome` remains execution-outcome evidence, not project task state.
- Reconciliation result does not equal verification acceptance.
- Existing `ProjectExecutionState` remains the project lifecycle authority.
- Existing verification engine remains verification authority.
- Existing recovery policy remains recovery-budget/policy authority.
- No new scheduler, executor, verifier or recovery engine is introduced.

## 6. Safety invariants

- no duplicate execution after `EFFECT_PRESENT`;
- no implicit retry after `EFFECT_UNKNOWN`;
- no operation identity reset on restart;
- no stale revision/task/workspace acceptance;
- reconciliation cannot mutate or execute;
- project orchestration remains exclusively in `ProjectExecutionLoop`;
- verification is required where existing task semantics require it;
- recovery budgets are not reset or double-consumed by reconciliation;
- failure in reconciliation never produces optimistic success.

## 7. Acceptance scope

Focused acceptance must prove:
1. real durable UNKNOWN is discovered after process recreation;
2. filesystem `EFFECT_PRESENT` prevents duplicate mutation and reaches existing verification/state handling;
3. filesystem `EFFECT_ABSENT` can safely return to canonical execution only where the existing policy permits it;
4. `EFFECT_UNKNOWN` remains BLOCKED/fail-closed;
5. stale identity fails closed;
6. revised execution preserves plan revision and execution lineage;
7. reconciliation is invoked exactly once for an unresolved operation in one recovery pass;
8. no direct Action/Process execution occurs from the reconciliation boundary;
9. normal known `SUCCEEDED/FAILED` outcomes retain existing behavior;
10. production application path reaches the canonical loop rather than a parallel recovery path.

## 8. Non-goals

- new recovery engine or recovery policy;
- automatic retry policy redesign;
- distributed transactions/locks;
- filesystem rollback;
- process resurrection/checkpointing;
- arbitrary exactly-once external execution;
- concurrent reconciliation;
- step-level checkpointing;
- Desktop/API changes unless a concrete canonical dependency requires them.

**Status: CLOSED — implementation and local validation complete.**
