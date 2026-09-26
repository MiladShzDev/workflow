# Phase 23.6.2 — Durable TaskGraph Revision Reconciliation — Definition

**Date:** 2026-09-26

## Repository-grounded inspection

The actual repository contracts were inspected before implementation planning:

- `TaskGraph` is immutable and validates mission/project identity, unique task IDs, dependency references, dependency limits and acyclicity.
- `Task` carries semantic fields `id`, `mission_id`, `project_id`, `title`, `description`, `acceptance_criteria`, and `depends_on`; `status` is execution state.
- `ProjectPlanBuilder` materializes `PlannedTaskSpec` into canonical `Task` instances.
- `ProjectPlan` and `ProjectExecutionModel` are immutable.
- `ProjectExecutionState` stores per-task execution and verification state and now carries durable revision/lineage identity.
- `VerificationDiagnosisRecoveryLoop` emits replan intent but does not execute it.
- `RecoveryIntegrationBoundary` produces the canonical `TaskReplanRequest`.
- Existing acceptance evidence is represented through the existing verification/lifecycle contracts; no separate replan evidence authority exists.

## Batch boundary

Batch 23.6.2 owns only deterministic reconciliation between an existing immutable TaskGraph and a validated candidate TaskGraph.

Required classifications:

1. UNCHANGED
2. MODIFIED
3. REMOVED
4. ADDED
5. DEPENDENCY_CHANGED

The classifications are mutually exclusive. Dependency changes are distinct from other semantic modifications.

## Evidence rule

Completed + VERIFIED evidence is preservable only when the task remains semantically unchanged. Any modified or dependency-changed task requires explicit deterministic invalidation semantics before execution can continue. Removed tasks are never dispatchable. Added tasks begin from the canonical nonterminal state.

No filesystem rollback or artifact reconciliation is introduced by this batch.

## Failure rule

Any ambiguous classification, invalid identity, invalid candidate TaskGraph, duplicate task identity, dependency violation or persistence failure must fail closed.

## Non-goals

No planner replacement, scheduler, executor, verifier, recovery engine, concurrent replan, UI/API change or distributed transaction is introduced.

## Status

**DEFINED — implementation pending local validation.**

Next implementation slice: deterministic reconciliation contract/model and focused regression tests.