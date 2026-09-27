# Phase 23.6.4 — Durable Revised Execution-State Activation & Canonical Loop Integration

## Status

CLOSED — locally validated and documentation-closed.

## Context

Phase 23.6.1 established immutable ProjectPlanRevision identity and lineage.
Phase 23.6.2 established deterministic old/new TaskGraph reconciliation.
Phase 23.6.3 established explicit TaskReplanRequest admission, existing-planner candidate generation, candidate validation, revision creation and reconciliation.

The remaining gap is activation: the admitted revision must become the durable active execution state and return control to the existing canonical ProjectExecutionLoop.

## Architectural Boundary

TaskReplanRequest → ProjectReplanAdmissionBoundary → ProjectPlanRevision + candidate ProjectPlan + TaskGraphReconciliationResult → Revised Execution-State Materialization → durable activation → ProjectExecutionLoop

The materialization/activation slice owns only:
- constructing revised durable execution state from the admitted revision and reconciliation result;
- preserving the existing execution lineage;
- activating the new plan/revision identity;
- applying deterministic task-state/evidence preservation and invalidation;
- consuming one bounded replan attempt;
- constructing the revised canonical execution model required by the existing loop;
- fail-closed activation when required invariants or persistence fail.

It must not become a planner, scheduler, executor, verifier or recovery authority.

## Required Invariants

1. The admitted revision must match the active execution project's mission, project, workspace and execution lineage.
2. The new durable state must use the new plan_id and plan_revision_id.
3. execution_lineage_id must remain unchanged across the revision.
4. replan_attempts must increase by exactly one and remain within ReplanPolicy.
5. UNCHANGED completed+verified tasks retain valid verification admission and are not re-executed.
6. MODIFIED and DEPENDENCY_CHANGED tasks lose prior verification admission unless a later explicit deterministic impact rule exists.
7. ADDED tasks enter the canonical nonterminal state and are eligible only through normal dependency/routing admission.
8. REMOVED tasks cannot be dispatched.
9. The revised execution model must represent the candidate plan rather than the stale plan.
10. Revised-state persistence must complete before resumed execution against the new revision.
11. A stale old-plan or old-revision resume must fail closed.
12. The canonical ProjectExecutionLoop remains the sole orchestration authority.

## Acceptance Path

RUNNING task → verification failure → Diagnosis → REPLAN → TaskReplanRequest → candidate revision admission → deterministic reconciliation → revised durable execution state → revised execution model → canonical ProjectExecutionLoop → canonical next runnable task → routing → bounded execution → verification → recovery/terminal admission

The batch must prove both fresh continuation and restart/resume after the revised state is durable.

## Failure Semantics

Activation must fail closed for:
- revision/project/mission/workspace/lineage mismatch;
- stale parent plan or revision identity;
- inconsistent reconciliation result;
- invalid task-state transition;
- exhausted or mismatched replan budget;
- inability to persist the revised state;
- inability to construct a valid revised execution model;
- stale old-plan resume.

A failed activation must not claim the revised plan is active.

## Non-Goals

- new planner;
- new scheduler;
- new executor;
- new verifier;
- new recovery engine;
- provider failover;
- filesystem/artifact rollback;
- step-level checkpointing;
- concurrent replanning;
- multi-task concurrent resume;
- Desktop/API changes;
- distributed cross-store transaction semantics;
- GitHub Actions as acceptance evidence.

## Expected Validation

Local developer-machine validation only:
- focused 23.6.4 unit tests;
- relevant regression suite covering 23.6.1–23.6.3;
- python -m compileall agent tests;
- git diff main...HEAD --check;
- clean working tree before closure.

GitHub Actions is not acceptance evidence.