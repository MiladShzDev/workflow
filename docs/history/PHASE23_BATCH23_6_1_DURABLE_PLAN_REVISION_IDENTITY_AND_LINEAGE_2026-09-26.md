# Phase 23.6.1 — Durable Plan Revision Identity & Lineage

**Date:** 2026-09-26

## Scope

Bound the first durable revision slice of Phase 23.6 without introducing replan execution or a second orchestration authority.

## Implemented

- Immutable `ProjectPlanRevision` with deterministic SHA-256 identity.
- Explicit mission, project, workspace and execution-lineage binding.
- Explicit parent revision and previous-plan identity.
- Explicit triggering task and triggering request identity.
- Bounded revision number and replan attempt.
- Durable `ProjectExecutionState.plan_revision_id`.
- Durable `ProjectExecutionState.execution_lineage_id`.
- Persistence of the new lineage fields with legacy-payload compatibility.
- Focused regression coverage.

## Corrective validation

The first R1 implementation omitted assigning `triggering_request_id` in the `ProjectPlanRevision.replan()` constructor while including it in the deterministic identity input. Local validation caught the defect. Commit `8099e707a4314124618d2f82647cecbfcfd30285` corrected it.

## Validation Evidence

- **17/17 tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- `git status --short` — clean
- GitHub Actions is not acceptance evidence.

## Architecture Boundaries Preserved

This slice does not introduce:
- planner authority;
- scheduler authority;
- executor authority;
- verifier/recovery authority;
- replan execution;
- TaskGraph reconciliation;
- concurrent replan;
- UI/API changes.

## Result

**PASS — Phase 23.6.1 closed.**

Next bounded slice: **Phase 23.6.2 — Durable TaskGraph Revision Reconciliation**.