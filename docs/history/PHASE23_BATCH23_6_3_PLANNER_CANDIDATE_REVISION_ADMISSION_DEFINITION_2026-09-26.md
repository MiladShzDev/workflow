# Phase 23.6.3 — Planner Candidate Revision Admission & Replan Composition — Definition

## Status

**CLOSED — locally validated and documentation-closed; merge pending.**

## Boundary

This batch closes the gap between the existing explicit `TaskReplanRequest` intent and the already-implemented immutable revision identity plus deterministic TaskGraph reconciliation.

Target:

`TaskReplanRequest → existing planner authority → candidate ProjectPlan → revision admission/validation → TaskGraph reconciliation`

## Repository-grounded authority

- `RecoveryIntegrationBoundary` remains the producer of explicit `TaskReplanRequest` intent.
- The existing planner authority remains responsible for candidate plan generation; no second planner is introduced.
- `ProjectPlanBuilder` remains the canonical materialization/validation seam for task specifications.
- `ProjectPlanRevision` is the durable immutable revision-lineage contract from Batch 23.6.1.
- `TaskGraphRevisionReconciliationBoundary` is the deterministic reconciliation authority from Batch 23.6.2.
- `ProjectExecutionLoop` remains the orchestration authority; this batch does not execute tasks.

## Scope

1. Consume only an explicit `TaskReplanRequest`.
2. Validate request mission/project/task/replan-attempt identity against the active execution context.
3. Delegate candidate plan generation to the existing planner authority.
4. Validate candidate plan mission/project/workspace lineage and bounded plan constraints.
5. Create the immutable `ProjectPlanRevision` using the existing parent revision and triggering request identity.
6. Invoke the existing deterministic TaskGraph reconciliation boundary.
7. Fail closed before any durable revised-state activation when candidate output or lineage is invalid.
8. Preserve the single-authority architecture.

## Acceptance

The batch is complete when focused local tests prove:

- explicit replan request is required;
- request identity and triggering task are bound to the active project execution context;
- candidate generation delegates to the existing planner authority exactly once;
- malformed candidate output is rejected;
- candidate mission/project lineage cannot change;
- revision lineage contains the parent revision, previous plan, triggering task/request and bounded replan attempt;
- deterministic reconciliation is invoked with the active and candidate TaskGraphs;
- no task/provider/process execution occurs in this boundary;
- no second planner, scheduler, executor, verifier or recovery authority is introduced.

## Explicit non-goals

- durable revised ProjectExecutionState materialization;
- ProjectExecutionLoop execution/resume integration;
- replan budget persistence beyond admission validation;
- filesystem rollback;
- provider failover;
- concurrent replan;
- Desktop/API changes.

## Next architectural boundary

After 23.6.3, a fresh repository/code/contract audit must determine the exact next slice for durable revised execution-state materialization and canonical ProjectExecutionLoop integration.


## Implementation Record

Implemented on the active branch:

- `backend/agent/domain/project_replan_admission.py`
- `backend/tests/test_project_replan_admission.py`

The boundary consumes `TaskReplanRequest`, validates current execution/revision lineage and plan constraints, calls the existing `SemanticPlanner` exactly once, validates bounded replan output, materializes the candidate with `ProjectPlanBuilder`, creates immutable `ProjectPlanRevision` lineage, and reconciles the candidate graph with the existing 23.6.2 boundary.

No durable revised-state mutation or ProjectExecutionLoop execution integration is included.

## Validation

Local developer-machine validation is complete.

Final evidence:

- `python -m unittest tests.test_project_replan_admission` — **8/8 PASS**
- `python -m unittest tests.test_project_replan_admission tests.test_project_plan_revision tests.test_task_graph_revision_reconciliation tests.test_verification_diagnosis_recovery_loop tests.test_recovery_integration` — **37/37 PASS**
- `python -m compileall agent tests` — **PASS**
- `git diff main...HEAD --check` — **PASS**
- `git status --short` — **clean**

History: `docs/history/PHASE23_BATCH23_6_3_PLANNER_CANDIDATE_REVISION_ADMISSION_IMPLEMENTATION_2026-09-26.md`.

GitHub Actions is not acceptance evidence.

**Closure:** Batch 23.6.3 is locally validated and documentation-closed. Merge remains the next repository operation.