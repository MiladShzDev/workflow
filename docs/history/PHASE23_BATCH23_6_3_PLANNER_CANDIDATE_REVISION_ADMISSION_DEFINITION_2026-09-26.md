# Phase 23.6.3 — Planner Candidate Revision Admission & Replan Composition — Definition

## Status

**DEFINED — implementation pending.**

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
