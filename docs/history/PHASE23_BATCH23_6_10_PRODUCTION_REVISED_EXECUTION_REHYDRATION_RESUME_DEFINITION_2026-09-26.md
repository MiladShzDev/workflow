# Phase 23.6.10 — Production Revised Execution Rehydration & Resume — DEFINITION

Date: 2026-09-26
Status: DEFINED — implementation pending local validation

## Fresh Audit Result

Post-23.6.9 repository/code/contract audit confirms that the domain-level revised execution state and canonical loop already support revision-aware restart/resume, and 23.6.9 proves deterministic revised-task Action binding in an isolated reconstruction test.

A remaining production-boundary gap exists:

- `ProjectExecutionApplicationBoundary` constructs its execution model and initial executable binding from the caller-supplied `ProjectPlan`.
- Its production `_operation_kinds()` is still hard-coded to the original five-task production workflow.
- A real replan can durably activate a revised TaskGraph with an added task and an explicit `ACTION_EXECUTION` binding.
- After process recreation, the current production application entry point does not accept the persisted revised execution context as its source of truth; it rebuilds from the original five-task plan and therefore cannot re-enter a six-task revised production graph through the same application boundary.
- The 23.6.9 restart/resume acceptance reconstructs the binding directly from domain objects and a resolver, but does not prove process recreation through the production `ProjectExecutionApplicationBoundary`.

Therefore the next bounded gap is **production rehydration of the durable revised execution context into the existing canonical execution loop**.

## Objective

Establish one production-safe restart/resume boundary:

`durable revised execution state + persisted active revision + revised execution model/binding context → production rehydration → existing ProjectExecutionLoop`

The persisted revised state must remain the source of truth for active revision identity and task execution evidence. Process recreation must not silently rebuild or downgrade execution to the original parent plan.

## Scope

### 1. Production revised-context rehydration

Extend the existing production application boundary so a process-recreated execution can re-enter from the durable revised execution context rather than assuming the original five-task production plan is still active.

### 2. Revised model continuity

A resumed revised execution must reconstruct or receive the exact active revised TaskGraph/model corresponding to the persisted `plan_id` and `plan_revision_id`, using existing revision/admission/reconciliation authorities. No second planner or execution model authority may be introduced.

### 3. Executable binding continuity

The resumed production path must reconstruct the executable operation binding for the active revised model, including explicit `ACTION_EXECUTION` requests where required, through the existing binding composer and Action protocol.

### 4. Revision-aware restart/resume

Preserve the existing 23.6.5 guarantees:

- exact active `plan_revision_id` required for revised execution;
- stale parent revision rejected;
- missing revision identity rejected;
- project/workspace/execution-lineage mismatch rejected;
- old parent TaskGraph cannot replace the persisted revised graph;
- preserved verified work is not re-executed.

### 5. Canonical loop continuity

After rehydration, execution must continue through the existing `ProjectExecutionLoop`. No second loop, scheduler, executor, verifier, router or recovery engine may be introduced.

### 6. Failure atomicity

Any inability to rehydrate the revised production context must fail closed before task dispatch and must not mutate durable revision identity or falsely advance task state.

## Required Acceptance Scenarios

### A — Production process recreation after replan

Run a real production replan that activates a revised graph with an added task, persist the revised state, recreate the production application dependencies, reload the durable state, and continue through the same `ProjectExecutionLoop`.

### B — Added revised task survives process recreation

The added task remains present in the active revised graph, retains its canonical executable Action binding, and can execute after process recreation.

### C — Parent plan cannot silently resume

Attempt to restart the persisted revised state through the original five-task parent plan. The production boundary must reject the stale model before dispatch.

### D — Exact revision identity required

Resume with the active revision succeeds; resume with a stale parent revision or omitted revision fails closed.

### E — Preserved verified work is not duplicated

Unchanged `COMPLETED + VERIFIED` tasks from the parent revision receive zero additional execution calls after production restart.

### F — Durable state is authoritative

The restarted path derives active revision/task evidence from persisted state and does not depend on an in-memory admission result from the previous process.

### G — Action boundary remains canonical

Any resumed `ACTION_EXECUTION` operation reaches the existing `ActionExecutor` / `ActionValidator` / registered Action path.

### H — Rehydration failure is atomic

Malformed, missing, stale or mismatched revised context causes fail-closed behavior with durable state unchanged and zero task dispatch.

## Authority Boundaries

| Responsibility | Existing authority |
|---|---|
| Durable execution state | `ProjectExecutionStateStore` |
| Revision identity | `ProjectPlanRevision` / existing execution-state invariants |
| Candidate plan generation | existing `SemanticPlanner` |
| Replan admission | `ProjectReplanAdmissionBoundary` |
| Task reconciliation | `TaskGraphRevisionReconciliationBoundary` |
| Revised context materialization | existing revised execution activation boundaries |
| Executable operation binding | existing `ProjectExecutableOperationBinding` / revised binding composer |
| Action validation/execution | existing `ActionExecutor` / registered Actions |
| Canonical orchestration | existing `ProjectExecutionLoop` |
| Verification/recovery | existing project verification/recovery authorities |

The slice may add only the missing production rehydration seam. It must not create a second lifecycle authority.

## Failure Semantics

Fail closed for:

- missing durable revised state;
- stale or omitted revision identity;
- parent/revised plan mismatch;
- project/workspace/lineage mismatch;
- missing revised TaskGraph/model;
- incomplete executable binding;
- missing/invalid Action binding;
- removed-task dispatch;
- malformed persisted context;
- any rehydration validation failure.

No failure may reset `replan_attempts`, replace the active revision with the parent revision, or mark a task completed.

## Non-Goals

- new planner;
- new scheduler;
- new execution loop;
- new ActionExecutor or verifier;
- new recovery engine;
- distributed execution;
- concurrent resume;
- step-level process checkpointing;
- filesystem rollback;
- Desktop/API changes;
- changing revision/reconciliation semantics;
- arbitrary raw command execution;
- replacing the existing five original operation mappings for fresh initial execution;
- GitHub Actions as acceptance evidence.

## Validation Matrix

Local developer-machine validation is authoritative.

Required validation:

1. focused production revised rehydration/restart acceptance;
2. Phase 23.6.5 restart/resume regression;
3. Phase 23.6.8/23.6.9 production replan and revised-task binding regression;
4. canonical ProjectExecutionLoop/routing/Action boundary regression;
5. `python -m compileall agent tests`;
6. `git diff main...HEAD --check`;
7. `git status --short` clean.

Only after all gates are green may implementation and closure documentation be recorded.

## Definition Boundary

This document defines the bounded Phase 23.6.10 slice only. It does not claim implementation, acceptance or closure.

Authoritative target:

`persisted revised execution state → production rehydration → revised executable context → existing ProjectExecutionLoop`

with the durable revised state remaining the source of truth and no new execution authority.
