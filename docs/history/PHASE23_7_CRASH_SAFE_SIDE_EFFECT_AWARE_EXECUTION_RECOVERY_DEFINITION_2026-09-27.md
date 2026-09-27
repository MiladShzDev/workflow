# Phase 23.7 — Crash-Safe & Side-Effect-Aware Autonomous Execution Recovery — Definition

**Status:** DEFINED — next architectural phase after Phase 23.6.11
**Date:** 2026-09-27
**Issue:** #239

## 1. Architectural intent
Phase 23.6.11 established durable revisability: an active revised ProjectExecutionState survives rehydration, remains authoritative for REPLAN, admits Revision N+1, durably activates it and re-enters the canonical ProjectExecutionLoop.

The next unresolved boundary is lower in the execution stack. The current lifecycle/process path persists a resumable checkpoint before an Action/Process side effect, but it does not durably record whether that external side effect actually started, succeeded, failed or became unknowable across a process crash.

Therefore the system can reach: `durable checkpoint → external side effect → process crash → checkpoint survives → resume` without an authoritative durable operation outcome. A naïve resume can consequently repeat an operation whose external effect may already have happened.

Phase 23.7 closes this bounded crash-safety boundary without replacing the existing Action, executor, scheduler, verifier, recovery manager or ProjectExecutionLoop authorities.

## 2. Repository evidence establishing the gap
- `ActionProtocol` is the canonical executable-action boundary and routes process execution through `process Action → ProcessManager → OS process`.
- `ActionValidator` / `ActionExecutor` remain the final mutation/execution authority.
- `ProjectLifecycleCheckpoint` contains project identity, operation, operation_id, stage, step index, total steps and resume token, but no durable side-effect outcome.
- `ProjectLifecycleCheckpointStore` provides atomic checkpoint persistence but is not an operation outcome ledger.
- `ProjectExecutionState` records task status, attempts, verification, plan revision and lineage, but does not represent arbitrary in-flight external operation outcome.
- `ProjectLifecycleExecutor.execute()` persists a checkpoint before calling `ActionExecutor.execute()`; after a crash in that call, the checkpoint can remain and resume can invoke the operation again.
- `operation_id` is propagated as process request identity/correlation but is not currently a durable idempotency ledger or outcome authority.
- No canonical repository contract currently defines idempotency, duplicate-execution prevention, explicit UNKNOWN outcome or side-effect reconciliation.

## 3. Target architecture
```text
Task / Plan Revision / Execution Lineage
                ↓
Durable Operation Intent + Identity
                ↓
ActionProtocol
                ↓
ActionValidator
                ↓
ActionExecutor
                ↓
External Side Effect
                ↓
Durable Outcome / Evidence
                ↓
Verification / Reconciliation
                ↓
Recovery Classification
                ↓
Canonical ProjectExecutionLoop
```

The durable operation record is state/evidence authority, not an execution authority.

## 4. Operation identity
Every crash-sensitive operation must have stable identity bound to project_id, workspace_id, task_id, plan_id, plan_revision_id, execution_lineage_id, operation/action identity and bounded attempt/generation information. Identity substitution, cross-project reuse, stale revision use and mismatched workspace binding must fail closed.

## 5. Operation lifecycle and outcome
Minimum durable outcome vocabulary: `NOT_STARTED`, `IN_PROGRESS`, `SUCCEEDED`, `FAILED`, `UNKNOWN`.

Intent must be persisted before the external side effect. Restart must not reset an existing operation to NOT_STARTED merely because the process restarted.

## 6. Side-effect classification
Actual supported Action/Process operations must be classified from repository evidence as `IDEMPOTENT`, `RETRY_SAFE`, `RECONCILIATION_REQUIRED` or `CONFIRMATION_REQUIRED`. Unsupported or unproven classification must fail closed.

## 7. Recovery semantics
```text
Durable Operation Record
        ↓
Outcome Classification
        ├─ known success → preserve outcome; do not duplicate
        ├─ known failure → apply bounded existing recovery policy
        ├─ not started → execute once through existing boundary
        └─ unknown → reconcile or fail closed
```

`UNKNOWN` must never silently become retry.

## 8. Filesystem / process reconciliation
Audit the actual supported side effects at minimum: create_file, write_file, delete_file, move_file and process/command execution. For each, define evidence for definitely absent, definitely present and unknown. Do not introduce generic rollback or a transactional filesystem.

## 9. Canonical integration
`ProjectExecutionLoop` remains the sole project orchestration authority. Mutation continues through `ActionProtocol → ActionValidator → ActionExecutor`. No second executor, scheduler, verifier, recovery engine or execution loop is introduced.

## 10. Bounded batches
- **23.7.1 — Durable Operation Intent & Identity Contract**
- **23.7.2 — Action Side-Effect Classification Contract**
- **23.7.3 — Durable Outcome & Crash Recovery Boundary**
- **23.7.4 — Filesystem / Process Side-Effect Reconciliation**
- **23.7.5 — Canonical ExecutionLoop Crash Recovery**
- **23.7.6 — Production Crash Acceptance**

## 11. Acceptance invariants
1. Operation identity remains stable across restart.
2. Durable intent exists before external execution begins.
3. A known successful operation is never automatically executed again.
4. A known failure follows existing bounded recovery semantics.
5. NOT_STARTED is executable only when durable evidence proves no attempt started.
6. UNKNOWN never silently becomes a retry.
7. Recovery never substitutes a stale plan revision, task or workspace.
8. Existing completed and verified task evidence is preserved.
9. Replan/recovery budgets are not reset by process recreation.
10. All mutation still crosses ActionProtocol/Validator/Executor.
11. ProjectExecutionLoop remains the only project orchestration authority.
12. Arbitrary external systems are not claimed to provide exactly-once semantics.

## 12. Guarantee boundary
Phase 23.7 does not promise exactly-once execution for arbitrary external systems. The target is **no unsafe duplicate + explicit UNKNOWN + reconciliation or fail-closed stop when outcome cannot be proven**.

## 13. Non-goals
- distributed transactions / two-phase commit;
- distributed lock service;
- provider failover;
- parallel task execution;
- generic step-level checkpointing;
- transactional filesystem or generic filesystem rollback;
- exactly-once semantics for arbitrary external systems;
- replacement/new implementations of scheduler, executor, verifier or recovery engine;
- replacement of ProjectExecutionLoop;
- Desktop/API changes unless a concrete contract dependency is proven.

## 14. Entry gate
Before each implementation batch, inspect the current repository implementation and contract surface again. No code change is accepted from this definition alone. Each batch requires direct tests, regression validation, local compile/diff checks, documentation synchronization and actual developer-machine evidence.