# Phase 25.3 — Generic Project Materialization & Durable Control Plane

## Status

**CLOSED — LOCALLY VALIDATED**

- Issue: #266
- Phase: 25 — Generic Autonomous Project Orchestration
- Predecessor: Batch 25.2 — Provider-backed Generic Project Planning
- Boundary: Validated Project Plan → Existing Project Control Plane → Durable Project State

## Objective

Materialize the validated provider-backed Project plan produced by Batch 25.2 into the existing canonical Project control-plane persistence so that the already-existing execution lifecycle can consume durable Project state.

This batch is a persistence/control-plane integration slice. It does not execute Tasks, mutate the Workspace, route providers, or create a new execution authority.

## Required Behavior

1. Persist the canonical Project identity from the validated plan.
2. Persist Mission, Architecture intent, Phase/Batch decomposition and TaskGraph through existing canonical persistence seams.
3. Preserve exact project, mission, workspace and plan identity.
4. Bind execution-state identity where the existing lifecycle requires it.
5. Make exact admission retry idempotent for the same canonical Project identity and compatible plan identity.
6. Reject conflicting identity/version retries deterministically and fail closed.
7. Reconstruct the same canonical state after persistence-store restart/reload.
8. Keep materialization side-effect free with respect to Workspace and Task execution.
9. Expose durable state to downstream Phase 25.4/25.5 composition without adding a second persistence or execution authority.

## Architectural Constraints

- Reuse existing Project persistence/control-plane APIs and execution-state persistence.
- Do not introduce a second Project repository, scheduler, ProjectExecutionLoop, Task executor, verifier, recovery engine, or Workspace mutation boundary.
- Provider output remains semantic data only; the provider has no persistence or filesystem authority.
- Materialization must not call ActionExecutor or perform direct filesystem mutation.
- Existing revision/version/conflict invariants remain authoritative where applicable.
- Generic domain independence is preserved; Flutter/Android Studio/counter are not special cases.

## Acceptance Criteria

### AC-1 — Fresh Materialization

A valid Batch 25.2 ProjectPlan produces durable Project/Mission/Phase/Batch/TaskGraph state with exact canonical identities.

### AC-2 — Exact Idempotent Retry

Re-admitting the exact same Project identity and compatible plan produces the same canonical state without duplicate records or execution.

### AC-3 — Conflicting Retry

A conflicting project/workspace/plan/version identity is rejected deterministically and does not mutate existing durable state.

### AC-4 — Restart / Reload

A fresh persistence/control-plane instance reconstructs the same canonical Project state and identities.

### AC-5 — Side-effect Freedom

Materialization produces no Workspace mutation, Action execution, Task execution or provider filesystem access.

### AC-6 — Lifecycle Compatibility

Existing Project execution-state persistence and downstream lifecycle contracts remain compatible; no duplicate authority is introduced.

### AC-7 — Regression Safety

Relevant existing Project lifecycle, persistence, TaskGraph and revision/version tests remain green.

## Required Validation Evidence

Developer-machine validation is the acceptance basis.

Required evidence:

- focused Batch 25.3 tests;
- relevant Project persistence/lifecycle regression tests;
- python -m compileall agent tests;
- git diff --check;
- git diff main...HEAD --check;
- clean working tree for the batch branch.

The validation record SHALL be stored in docs/history/PHASE25_BATCH25_3_VALIDATION_2026-09-29.md after implementation validation succeeds.

## Non-Goals

- Batch 25.4 capability/modality-aware routing integration;
- Batch 25.5 generic ProjectExecutionLoop composition;
- Batch 25.6 removal/isolation of domain-specific admission recognizers;
- Batch 25.7 real Desktop E2E;
- Batch 25.8 Desktop UX, which is already closed.

## Completion Rule

Batch 25.3 may be marked CLOSED — LOCALLY VALIDATED only after implementation, focused/regression validation, documentation synchronization and a real developer-machine evidence record are complete.
