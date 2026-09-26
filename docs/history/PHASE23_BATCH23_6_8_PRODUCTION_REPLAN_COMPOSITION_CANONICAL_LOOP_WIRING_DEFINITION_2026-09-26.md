# Phase 23.6.8 — Production Replan Composition & Canonical Loop Wiring — DEFINITION

Date: 2026-09-26
Status: DEFINED

## Fresh Audit Finding

After closure of Phase 23.6.7, the repository now has the bounded primitives required for durable revisable execution:

- explicit TaskReplanRequest intent;
- ProjectReplanAdmissionBoundary;
- immutable ProjectPlanRevision;
- deterministic TaskGraph reconciliation;
- durable revised ProjectExecutionState activation;
- revised operation/routing context validation;
- revision-aware restart/resume;
- domain and persistence identity invariants;
- the canonical ProjectExecutionLoop with a ProjectExecutionReplanHandler protocol.

The remaining bounded gap is **production composition of those existing authorities**.

The canonical loop currently accepts a replan handler, but the repository's verified acceptance path exercises that handler through test-local composition. The production architecture still needs one explicit composition boundary that consumes the canonical TaskReplanRequest, delegates to the existing planner/admission/reconciliation/activation/context authorities, and returns the durably activated ProjectRevisedExecutionContext to the same ProjectExecutionLoop.

This batch must close that composition gap without creating a second planner, scheduler, executor, verifier, recovery engine, or execution loop.

## Audit Correction — Durable Parent Revision Lineage Prerequisite

The implementation audit found one prerequisite that must be included in this batch before production composition can be considered restart-safe.

`ProjectReplanAdmissionBoundary.admit()` consumes the complete active `ProjectPlanRevision`, including parent revision/plan identity and triggering request lineage. `ProjectExecutionState` currently persists only the active `plan_revision_id` and `execution_lineage_id`. Therefore a recreated process cannot reconstruct the complete active `ProjectPlanRevision` from durable execution state alone.

Phase 23.6.8 therefore includes a **minimal durable revision-lineage extension** to the existing execution-state persistence boundary. It must persist enough immutable active-revision metadata to reconstruct the exact `ProjectPlanRevision` required by the existing admission boundary. This is not a new revision authority and not a second persistence protocol; it is an extension of the existing durable execution-state schema.

Required durable metadata for revised state:
- active revision number;
- parent revision id;
- parent plan id;
- triggering task id;
- triggering request id;
- replan attempt;
- existing project/mission/workspace/plan/revision/lineage identity.

Initial legacy state remains backward-compatible.

Only after this durable reconstruction contract is established may the production composition boundary invoke the existing admission authority after process recreation.

## Objective

Establish one production-grade **Project Replan Composition Boundary**:

TaskReplanRequest
→ existing current execution context
→ ProjectReplanAdmissionBoundary
→ existing revision/reconciliation authorities
→ ProjectRevisedExecutionStateMaterializer
→ ProjectRevisedExecutionContextActivationBoundary
→ durable revised state
→ ProjectRevisedExecutionContext
→ existing ProjectExecutionLoop

The boundary is composition/orchestration glue only. It must not become a new execution authority.

## Scope

### 1. Durable active-revision lineage reconstruction

Extend the existing `ProjectExecutionState` / `ProjectExecutionStateStore` contract minimally so a revised active state can reconstruct the exact `ProjectPlanRevision` consumed by `ProjectReplanAdmissionBoundary`.

Requirements:
- revised state requires complete active-revision lineage metadata;
- initial legacy state remains compatible;
- malformed/missing revised lineage fails closed before execution;
- round-trip preserves exact revision metadata;
- no synthetic parent revision is permitted.

### 2. Production replan handler composition

Implement the concrete production implementation of the existing `ProjectExecutionReplanHandler` contract.

It must:

- accept only the canonical `TaskReplanRequest`;
- bind the request to the current canonical model/state;
- invoke the existing planner authority exactly once;
- pass the candidate through `ProjectReplanAdmissionBoundary`;
- preserve immutable revision lineage and reconciliation semantics;
- invoke the existing revised-state materializer;
- invoke the existing operation/routing context activation boundary;
- persist the revised state before returning the revised execution context;
- return a `ProjectRevisedExecutionContext` that satisfies the canonical loop contract.

### 3. Failure atomicity at the existing persistence boundary

The composition must fail closed when any admission, reconciliation, materialization or revised-context validation step fails.

A failed composition must not return a context claiming the new revision is active.

The batch does not introduce a distributed transaction. It must preserve the existing persistence ordering and existing fail-closed behavior.

### 4. Exactly-once composition semantics

For one canonical replan request handled by one loop iteration:

- planner delegation occurs exactly once;
- admission occurs exactly once;
- revision activation occurs exactly once;
- the returned context has a new plan/revision identity and preserved execution lineage;
- a stale repeated request cannot activate against an already advanced parent revision.

### 5. Canonical loop integration

Wire the concrete composition into the real production execution composition root.

The existing `ProjectExecutionLoop` remains the only orchestration authority for task scheduling/execution/recovery.

The new composition boundary must not:

- execute tasks;
- verify tasks;
- schedule tasks;
- route providers;
- mutate Workspace;
- implement retry/recovery;
- create a second execution loop.

### 6. Real production-path acceptance tests

Add tests proving the complete production composition path from `TaskReplanRequest` to canonical loop continuation.

Required evidence:

- a recovery-generated REPLAN request reaches the concrete production handler;
- existing planner is invoked exactly once;
- candidate revision is admitted and reconciled;
- durable revised state is persisted before continuation;
- preserved COMPLETED+VERIFIED work is not re-executed;
- added tasks execute through the existing loop;
- removed tasks are never dispatched;
- dependency changes follow the reconciled graph;
- exact revision/lineage identity is preserved;
- stale repeated activation fails closed;
- a failed composition does not expose a falsely active revised context.

### 7. Process-recreation boundary regression

Retain the existing Phase 23.6.5/23.6.6/23.6.7 restart/resume guarantees and add only the minimum composition-level regression needed to prove that production wiring does not rely on in-memory admission or handler state after process recreation.

## Acceptance Scenarios

### A — Real production replan path

A recovery `REPLAN` decision produces a canonical `TaskReplanRequest`, the concrete production composition handles it, and the same canonical ProjectExecutionLoop continues with the activated revised context.

### B — Existing planner authority

The production composition delegates to the existing planner exactly once and introduces no second planner.

### C — Durable activation ordering

Revised state is durably persisted before the revised context is returned to the canonical loop.

### D — Evidence preservation

Unchanged COMPLETED+VERIFIED tasks are preserved and are not re-executed.

### E — Revised graph execution

ADDED tasks become executable through the existing scheduler/routing/execution/verification path; REMOVED tasks are never dispatched; dependency changes follow the canonical reconciled graph.

### F — Identity invariants

The returned context preserves execution_lineage_id and activates a new plan_revision_id/plan_id consistent with the admitted revision.

### G — Duplicate/stale protection

A repeated request against an already advanced parent revision fails closed and cannot activate a second revision from stale state.

### H — Failure safety

Planner, admission, reconciliation, materialization or context-composition failure does not return a falsely active revised context and does not invoke task execution for an uncommitted revision.

### I — Restart/resume compatibility

After process recreation, the canonical loop continues from durable revised state and does not depend on transient production-handler memory.

## Required Validation

Focused:

- new production replan composition tests;
- existing revised execution activation/context tests;
- existing revised execution restart/resume tests.

Regression:

- Phase 23.6.1–23.6.7 relevant suites;
- canonical ProjectExecutionLoop tests.

Required local gates:

```
python -m unittest <focused production composition suites>
python -m unittest <Phase 23.6.1–23.6.7 relevant regression suites>
python -m compileall agent tests
git diff main...HEAD --check
git status --short
```

Closure requires:

- all required local suites PASS;
- compileall PASS;
- diff-check PASS;
- clean working tree;
- implementation history with real commit SHAs;
- Validation Log update;
- Changelog update;
- contract/context/roadmap synchronization;
- actual repository state consistent with the documented production composition.

## Non-Goals

- new planner;
- new scheduler;
- new executor;
- new verifier;
- new recovery engine;
- new ProjectExecutionLoop;
- concurrent replanning;
- multi-task concurrent resume;
- provider failover;
- filesystem rollback;
- distributed transactions;
- step-level process checkpointing;
- Desktop/API changes;
- changing TaskReplanRequest semantics;
- changing revision/reconciliation semantics;
- replacing existing execution authorities.

## Architectural Boundary

The intended authority graph is:

Recovery/Diagnosis
→ TaskReplanRequest
→ **Production Project Replan Composition Boundary**
→ existing Planner
→ ProjectReplanAdmissionBoundary
→ TaskGraph Revision Reconciliation
→ ProjectRevisedExecutionStateMaterializer
→ ProjectRevisedExecutionContextActivationBoundary
→ durable revised state
→ ProjectExecutionLoop
→ existing Scheduler/Routing/Execution/Verification/Recovery

Only the existing ProjectExecutionLoop schedules and executes project work.

## Closure Rule

This definition is not implementation or closure evidence.

Phase 23.6.8 may be marked CLOSED only after the production composition is implemented, locally validated end-to-end, documented, and recorded with real commit SHA(s).

## Updated Architectural Constraint

The production replan path must remain restart-safe without reconstructing revision lineage from heuristics. The existing durable execution-state store is the sole persistence boundary for the minimum active-revision lineage needed by the existing admission authority.
