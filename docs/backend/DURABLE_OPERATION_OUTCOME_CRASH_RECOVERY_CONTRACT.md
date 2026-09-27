# Durable Operation Outcome & Crash Recovery Contract

**Phase:** 23.7.3
**Status:** IMPLEMENTED — locally validated and documentation-closed
**Date:** 2026-09-27

## 1. Canonical Boundary

`OperationIntent + SideEffectClassification → OperationOutcomeStore → RecoveryClassification → ProjectExecutionLoop`

The store is an evidence/state authority only. It does not execute operations, retry operations, reconcile external systems, or replace the canonical loop.

## 2. Outcome Model

Canonical status values:

`NOT_STARTED | IN_PROGRESS | SUCCEEDED | FAILED | UNKNOWN`

Required binding fields:

`project_id, workspace_id, task_id, plan_id, plan_revision_id, execution_lineage_id, operation_id, attempt, action_name, parameters_fingerprint, side_effect_classification`

Required state fields:

`status, reason/evidence`

All string fields are bounded and canonicalized according to existing project identity conventions. Evidence/reason is bounded and non-executable.

## 3. Binding Rules

An outcome is valid only when it matches the complete OperationIntent identity.

A record with the same `operation_id` but different project, workspace, task, plan, revision, lineage, attempt, action or parameter fingerprint is a conflict and must fail closed.

The outcome store must not reinterpret the runtime `operation_id` as a new identity scheme; it consumes the durable identity established by Batch 23.7.1.

## 4. Lifecycle

Allowed forward transitions:

`NOT_STARTED → IN_PROGRESS → SUCCEEDED`
`NOT_STARTED → IN_PROGRESS → FAILED`
`NOT_STARTED → IN_PROGRESS → UNKNOWN`

No transition may silently reset `IN_PROGRESS` to `NOT_STARTED`.

A terminal outcome is immutable for ordinary duplicate writes. Identical duplicate writes may be accepted idempotently; conflicting writes fail closed.

If later reconciliation proves an UNKNOWN outcome, a separate reconciliation contract may authorize a terminal resolution in Batch 23.7.4. This Batch does not invent that reconciliation mechanism.

## 5. Execution Ordering

For every operation:

1. validate/retrieve durable OperationIntent;
2. ensure durable `NOT_STARTED` outcome;
3. persist `IN_PROGRESS`;
4. invoke canonical ActionProtocol → ActionValidator → ActionExecutor;
5. persist known terminal execution outcome;
6. let existing verification/recovery orchestration continue.

No external side effect may begin before step 3.

## 6. Crash Rules

### Crash before IN_PROGRESS
No canonical external side effect is permitted to have started. On restart the operation remains `NOT_STARTED`.

### Crash after IN_PROGRESS, before terminal outcome
The outcome is ambiguous. Restart must classify it as `UNKNOWN` unless authoritative durable evidence proves success/failure.

### Crash after SUCCEEDED
The operation must not execute again. Verification may still be required.

### Crash after FAILED
The failure is known. Existing recovery policy may decide the next action according to the side-effect classification.

## 7. UNKNOWN Rule

`UNKNOWN` is a first-class durable state.

It must never be converted automatically to:

- `NOT_STARTED`;
- a fresh attempt;
- `SUCCEEDED`;
- silent retry.

The next authority is reconciliation or explicit fail-closed pause/stop.

## 8. Failure Semantics

A failure is `FAILED` only when the system has sufficient evidence that the operation did not successfully complete and no ambiguous external effect remains unresolved.

An exception after an operation has entered `IN_PROGRESS` is not, by itself, proof of `FAILED`. For side-effect-capable actions, absence of terminal evidence requires `UNKNOWN`.

Read-only/idempotent classifications may permit deterministic retry only through existing recovery policy; the outcome store itself never retries.

## 9. Verification Separation

`SUCCEEDED` means the execution boundary reported successful execution.

It does not mean the project acceptance/verification criteria passed. Verification remains a separate evidence boundary and can fail after execution success.

## 10. Persistence

The outcome store must provide:

- atomic write;
- bounded record size;
- strict schema validation;
- corruption detection;
- deterministic restart load;
- identity validation;
- conflict detection;
- durable terminal state;
- no dependency on checkpoint deletion.

Distributed atomicity across an external side effect and local storage is explicitly not provided.

## 11. Recovery Classification Contract

Input:

`OperationOutcome + SideEffectClassification + restart context`

Output must be deterministic and bounded:

| Outcome | Required recovery disposition |
|---|---|
| NOT_STARTED | proceed to canonical execution |
| IN_PROGRESS after restart | classify UNKNOWN unless terminal evidence exists |
| SUCCEEDED | skip duplicate execution; continue verification/terminal handling |
| FAILED | use existing recovery policy |
| UNKNOWN | reconciliation or fail-closed pause/stop |

The classifier must not create a second execution loop or recovery engine.

## 12. Safety

- No mutation occurs in the outcome store.
- ActionProtocol/Validator/Executor remain the only canonical Action mutation boundary.
- Side-effect classification can escalate safety but cannot weaken it.
- Confirmation does not prove that a prior UNKNOWN operation had no side effect.
- Exactly-once arbitrary external execution is not claimed.

## 13. Compatibility

Batch 23.7.3 must preserve:

- Batch 23.7.1 OperationIntent identity and persistence semantics;
- Batch 23.7.2 deterministic side-effect classification;
- existing ProjectExecutionState/checkpoint semantics;
- existing ProjectExecutionLoop orchestration;
- existing ActionProtocol/Validator/Executor contracts.

## 14. Acceptance Contract

Implementation is acceptable only when local tests prove:

- valid lifecycle transitions;
- restart-safe `IN_PROGRESS`;
- no silent UNKNOWN retry;
- no duplicate SUCCEEDED execution;
- identity/conflict fail-closed behavior;
- persistence corruption handling;
- canonical loop integration;
- relevant regression suites remain green.
