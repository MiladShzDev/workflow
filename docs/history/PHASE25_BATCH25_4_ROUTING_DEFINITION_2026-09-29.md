# Phase 25.4 — Capability / Modality-aware Task Routing Integration

## Status

**CLOSED — LOCALLY VALIDATED**

- Issue: #269
- Phase: 25 — Generic Autonomous Project Orchestration
- Predecessor: Batch 25.3 — Generic Project Materialization & Durable Control Plane
- Boundary: Validated TaskGraph → Existing Task Routing → Provider Assignment

## Objective

Integrate the task-scoped capability and modality requirements carried by the validated generic Project TaskGraph with the existing Provider Intelligence/routing authority.

This batch is a routing-integration slice. It does not execute Tasks, mutate the Workspace, or introduce a second scheduler/executor/routing authority.

## Required Behavior

1. Consume each executable Task's declared capability requirements.
2. Consume each executable Task's declared modality requirements.
3. Preserve existing provider health, quota/rate-limit and availability signals as routing inputs.
4. Preserve bounded failover/cooldown semantics.
5. Produce explicit, auditable provider assignments.
6. Keep routing deterministic and bounded for identical inputs/provider state.
7. Reject capability-incompatible and modality-incompatible providers.
8. Ensure unavailable/rate-limited providers leave normal routing.
9. Ensure compatible bounded failover can select another valid provider when available.
10. Keep provider routing separate from Task execution and Workspace mutation.
11. Preserve exact Task identity and Project/Workspace/Plan lineage through routing decisions.
12. Prevent duplicate Task execution as a consequence of routing.

## Architectural Constraints

- Reuse existing Provider Intelligence, health, quota, availability and routing contracts.
- Do not introduce a second routing repository or routing authority.
- Do not execute Tasks from the routing boundary.
- Do not invoke ActionExecutor or mutate Workspace.
- Do not instantiate a second ProjectExecutionLoop, scheduler or executor.
- Generic routing remains domain-independent; Flutter/Android Studio/counter are ordinary request content.
- Existing fail-closed semantics remain authoritative.

## Acceptance Criteria

### AC-1 — Capability Matching

A provider missing a required capability is not selected.

### AC-2 — Modality Matching

A provider incompatible with the Task modality is not selected.

### AC-3 — Availability / Rate-limit Handling

Unavailable or rate-limited providers are excluded according to existing bounded routing semantics.

### AC-4 — Bounded Compatible Failover

When the primary compatible provider is unavailable and another compatible provider exists, bounded failover selects only a valid compatible candidate.

### AC-5 — Deterministic Assignment

Identical routing inputs and provider state produce the same assignment and audit evidence.

### AC-6 — Identity Continuity

Routing preserves exact Task, Project, Workspace and Plan identity.

### AC-7 — Execution Separation

Routing produces assignment data only; it does not execute Tasks or mutate Workspace.

### AC-8 — Regression Safety

Existing routing/provider-intelligence and Project lifecycle tests remain green.

## Required Validation Evidence

Developer-machine validation is the acceptance basis.

Required evidence:

- focused Batch 25.4 routing tests;
- relevant existing Provider Intelligence/routing regressions;
- relevant Project TaskGraph/lifecycle regressions;
- `python -m compileall agent tests`;
- `git diff --check`;
- `git diff main...HEAD --check`;
- clean working tree.

The validation record is stored in `docs/history/PHASE25_BATCH25_4_VALIDATION_2026-09-29.md`. Developer-machine validation is the acceptance basis; GitHub Actions is not acceptance evidence.

## Non-Goals

- Batch 25.5 generic ProjectExecutionLoop composition;
- Batch 25.6 removal/isolation of domain-specific admission recognizers;
- Batch 25.7 real Desktop E2E;
- Batch 25.8 Desktop UX, which is already closed.

## Completion Rule

Batch 25.4 is CLOSED — LOCALLY VALIDATED after implementation, focused/regression validation, documentation synchronization and the developer-machine evidence record were completed.
