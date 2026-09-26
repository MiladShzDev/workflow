# Phase 23.6.5 — Durable Revised Execution Restart/Resume & Revision Identity Hardening

## Status

CLOSED — locally validated and documentation-closed.

Implementation history: docs/history/PHASE23_BATCH23_6_5_DURABLE_REVISED_EXECUTION_RESTART_RESUME_IMPLEMENTATION_2026-09-26.md.

Validated implementation commits: 965c0bf15ac4e6d9cdbfdfd25678545039767b21, 648543c5eb65990ce4cac5cebfc8ad684527bc96.

## Fresh Audit Result — 2026-09-26

Phase 23.6.4 is closed and locally validated. The fresh repository/code/contract audit identified one bounded remaining acceptance gap:

- The canonical ProjectExecutionLoop can consume a durably persisted revised READY state and continue execution.
- Phase 23.6.4 proves canonical continuation from a prepared/persisted revised state, but does not provide a dedicated process-recreation regression covering activation → persistence → reload → restart/resume.
- There is no dedicated regression proving that an old plan_revision_id is rejected against the persisted revised state at the restart/resume boundary.
- ProjectExecutionState.matches_model intentionally treats plan_revision_id as an optional caller-supplied constraint. For revised execution, the restart/resume boundary therefore needs an explicit revision-identity requirement rather than allowing omitted revision identity to weaken stale-revision protection.
- No new planner, scheduler, executor, verifier, recovery engine, routing authority or second execution loop is required.

## Scope

Phase 23.6.5 closes the restart/resume acceptance boundary for an already durably admitted revised plan.

### 1. Durable activation → process restart → canonical continuation

Prove: REPLAN → revision admission → reconciliation → revised state persistence → process recreation → state reload → canonical ProjectExecutionLoop.

The restarted loop must derive the next runnable task from the persisted revised state plus the revised TaskGraph and must not reuse old-plan ordering or checkpoint assumptions.

### 2. Revision-aware resume identity

For a revised execution state, restart/resume must require the exact active plan_revision_id.

- matching revision identity: continue;
- stale parent/old revision identity: fail closed;
- missing revision identity for a revised persisted state: fail closed;
- plan identity mismatch: fail closed;
- project/workspace identity mismatch: fail closed.

Fresh initial execution semantics must remain unchanged.

### 3. Revised paused-state resume

If revised execution later becomes PAUSED, resume must require the canonical resume_task_id and exact active plan_revision_id, validate the task against the revised TaskGraph and durable evidence, and continue through the existing ProjectExecutionLoop.

### 4. Evidence and execution non-duplication

Acceptance must prove preserved unchanged COMPLETED + VERIFIED tasks are not re-executed after restart; invalidated tasks execute only according to the revised graph; added tasks enter only through normal dependency/routing rules; removed tasks are never dispatched.

### 5. Persistence boundary

Restart/resume must consume only the durable revised state. It must not reconstruct or infer revised state from an in-memory admission result, stale parent state, checkpoint index or old plan.

## Required Architectural Boundary

Durable Revised ExecutionState → Revision-aware Restart/Resume Admission → Existing ProjectExecutionLoop → Existing Routing/Execution/Verification/Recovery

This is a hardening/acceptance slice around existing authorities. It must not introduce a second planner, scheduler, execution loop, executor, verifier or recovery engine.

## Required Invariants

1. The persisted revised state remains the source of truth after process recreation.
2. Active plan_id, plan_revision_id and execution_lineage_id remain internally consistent.
3. Revised execution cannot resume with an old revision identity.
4. Revised execution cannot silently downgrade to revision-unbound resume by omitting revision identity.
5. Fresh initial execution remains backward-compatible.
6. Canonical next-task admission is derived from the revised TaskGraph plus durable task evidence.
7. Already verified unchanged work is never duplicated.
8. Removed work is never dispatched.
9. The canonical ProjectExecutionLoop remains the only orchestration authority.
10. Restart/resume failure does not mutate durable state into a falsely active revision.

## Acceptance Scenarios

### A. Revised-state restart continuation

Activate revision, persist revised READY state, recreate loop dependencies, reload from the same state store, invoke the canonical loop with exact revised plan/revision identity, and assert only expected revised runnable work executes.

### B. Stale revision rejection

Persist revision N+1, invoke restart/resume with revision N, and assert fail-closed before task execution with zero executor/verifier calls and durable revision unchanged.

### C. Missing revision rejection

Persist a revised state, invoke restart/resume without plan_revision_id, and assert fail-closed before execution with no state downgrade.

### D. Revised paused-state resume

Persist a revised PAUSED state with a canonical ready task, recreate the loop, and resume with exact revised plan_revision_id plus exact canonical resume_task_id. Assert only the canonical next task executes and preserved verified evidence is not re-executed.

### E. Old-plan rejection

Attempt restart/resume using the previous plan model against the persisted revised state. Assert fail-closed before execution and no mutation of the revised durable state.

## Validation

Required local developer-machine validation:

1. Focused Phase 23.6.5 restart/resume tests.
2. Relevant Phase 23.6.1–23.6.4 regression suites.
3. python -m compileall agent tests
4. git diff main...HEAD --check
5. git status --short

Acceptance is based on real local evidence. GitHub Actions is ancillary and is not acceptance evidence.

## Closure Criteria

Phase 23.6.5 may close only when all scenarios are green, stale/missing revision identity is fail-closed, restart/resume consumes persisted revised state, validation is recorded in docs/history/VALIDATION_LOG.md, relevant context/roadmap/contract/history documents are synchronized, and a real commit SHA is recorded.

## Non-Goals

New plan generation, planner contract changes, concurrent replanning, multi-task concurrent resume, step-level process continuation, filesystem/artifact rollback, provider failover, Desktop UI, API changes, distributed cross-file transactions, and GitHub Actions as acceptance evidence.