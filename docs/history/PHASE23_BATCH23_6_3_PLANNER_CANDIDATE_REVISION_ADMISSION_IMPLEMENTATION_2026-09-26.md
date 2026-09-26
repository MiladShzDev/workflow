# Phase 23.6.3 — Planner Candidate Revision Admission & Replan Composition — Implementation Closure

## Status

**CLOSED — locally validated and documentation-closed; merge pending.**

## Date

2026-09-26

## Branch

`phase23-batch23-6-durable-replan-revision-definition`

## Validated implementation head

`6be9b542ab24f081d8045a0e1dba750359bb2651`

## Scope

Batch 23.6.3 closes the bounded admission gap between explicit `TaskReplanRequest` intent and the durable revision/reconciliation contracts established by Batches 23.6.1 and 23.6.2.

Canonical composition:

`TaskReplanRequest → existing planner authority → candidate ProjectPlan → revision admission/validation → TaskGraph reconciliation`

## Implementation

Added:

- `backend/agent/domain/project_replan_admission.py`
- `backend/tests/test_project_replan_admission.py`

The admission boundary:

1. requires an explicit `TaskReplanRequest`;
2. validates request mission/project/task/replan-attempt identity against the active execution context;
3. validates current plan, execution state, parent revision and workspace/execution lineage;
4. delegates candidate generation exactly once to the existing `SemanticPlanner` authority;
5. validates bounded candidate output through the existing `BoundedReplanValidator`;
6. materializes the candidate through the existing `ProjectPlanBuilder`;
7. creates immutable `ProjectPlanRevision.replan(...)` lineage;
8. invokes the existing `TaskGraphRevisionReconciliationBoundary`;
9. performs no durable revised-state mutation and no task/provider/process execution.

## Architectural invariants

- Existing planner authority remains the only planner authority.
- `ProjectExecutionLoop` remains the orchestration authority.
- Existing routing, lifecycle, action and process boundaries remain execution authorities.
- Verification and recovery remain recovery authorities.
- Invalid request, candidate or lineage fails closed before revised-state activation.
- No second scheduler, executor, verifier, recovery engine, provider or process authority is introduced.

## Validation evidence

### Focused

`python -m unittest tests.test_project_replan_admission`

**8/8 PASS**

### Regression

`python -m unittest tests.test_project_replan_admission tests.test_project_plan_revision tests.test_task_graph_revision_reconciliation tests.test_verification_diagnosis_recovery_loop tests.test_recovery_integration`

**37/37 PASS**

### Static / repository checks

- `python -m compileall agent tests` — **PASS**
- `git diff main...HEAD --check` — **PASS**
- `git status --short` — **clean**

An earlier regression command used the non-existent module `tests.test_recovery_integration_boundary`. The repository contains `tests.test_recovery_integration`; rerunning with the canonical module produced the final 37/37 PASS result. This was a test-command naming issue, not a production implementation failure.

## Corrective commits

- `3d9b144a47b69179a60faf1a7ae97dfc3260f3dc` — invoke the reconciliation boundary instance correctly.
- `6be9b542ab24f081d8045a0e1dba750359bb2651` — align the zero-budget test with the boundary's early policy-mismatch rejection.

## Non-goals

- durable revised `ProjectExecutionState` materialization;
- ProjectExecutionLoop revised-plan execution/resume integration;
- durable replan-budget activation;
- filesystem rollback;
- provider failover;
- concurrent replan;
- Desktop/API changes.

## Acceptance conclusion

Batch 23.6.3 satisfies its defined implementation and local-validation scope. The next architectural slice must be selected only after a fresh repository/code/contract audit.

GitHub Actions is not acceptance evidence.