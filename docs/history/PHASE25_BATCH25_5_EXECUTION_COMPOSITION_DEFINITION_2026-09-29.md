# Phase 25.5 — Generic Project Execution Composition — Definition

## Status

**CLOSED — LOCALLY VALIDATED**

- Issue: #273
- Branch: `phase25-batch25-5-generic-project-execution-composition`

## Objective

Connect an already-materialized provider-backed generic Project TaskGraph to the existing `ProjectExecutionLoop`.

## Boundary

`Durable Validated Project → GenericProjectExecutionComposition → Existing ProjectExecutionLoop → Existing routing/executor/verifier/recovery → canonical Action boundary`

## Repository audit

The repository already contains the required canonical execution authorities:

- `ProjectExecutionLoop`;
- `DeterministicTaskScheduler`;
- `ProjectTaskCapabilityRoutingBoundary`;
- `ProjectExecutionStateStore`;
- `ProjectExecutableOperationBinding`;
- existing verification/diagnosis/recovery composition;
- canonical ActionProtocol/ActionValidator/ActionExecutor boundary.

The missing Phase 25 seam was the generic durable Project-plan admission into that existing loop.

## Implementation

Added:

`backend/agent/project/generic_project_execution_composition.py`

The boundary:

1. loads the Project from the existing `ProjectControlPlaneMaterializer`;
2. validates exact Project/Workspace/Plan identity;
3. requires an explicit `ProjectExecutableOperationBinding`;
4. reuses the materialized `ProjectTaskRoutingRequirements`;
5. delegates directly to the existing `ProjectExecutionLoop.run()`;
6. passes through existing state, routing, recovery, replan and revision authorities.

It does **not** create a Workspace, scheduler, executor, verifier, recovery engine, or mutation path.

## Safety rule

Arbitrary natural-language Task text is never converted here into a privileged `ActionRequest`. Executable operation binding remains an explicit upstream contract.

## Validation

Validation evidence: `docs/history/PHASE25_BATCH25_5_VALIDATION_2026-09-29.md`.

Developer-machine evidence: **91/91 tests PASS; compileall PASS; diff checks PASS; clean working tree**.

## Non-goals

- domain-specific recognizer removal (25.6);
- real Desktop E2E (25.7);
- Desktop UX (25.8, already closed);
- rewriting the ProjectExecutionLoop;
- creating a second execution/scheduling/mutation/verification/recovery authority.
