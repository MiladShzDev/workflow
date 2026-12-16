# Phase 23.6.9 — Production Revised-Task Execution Binding — DEFINITION

Date: 2026-09-26
Status: CLOSED — implementation and local acceptance validated

## Objective

Close the production execution gap identified by the post-23.6.8 repository/code audit:

`Revised TaskGraph → existing executable-operation binding → existing Action/Process execution boundary → canonical ProjectExecutionLoop → existing verification/recovery`

Batch 23.6.8 proves that a revised TaskGraph can be durably admitted, activated and returned to the canonical `ProjectExecutionLoop`. The fresh audit shows that genuinely added tasks are currently assigned the existing `ACTION_EXECUTION` operation kind by `ExistingOperationBindingComposer`, but the production `_ProductionTaskExecutor` in `project_execution_application.py` has no concrete `ACTION_EXECUTION` request mapping. Its `_request_for()` supports only the existing fixed production workflow operations and raises for unsupported operation kinds.

Therefore the remaining bounded gap is not replan composition itself. It is the explicit production binding contract that makes a revised/new task executable through an already-authorized Action boundary, or fails closed before claiming execution.

## Repository Evidence

The current repository establishes:

- `ProjectExecutableOperationKind.ACTION_EXECUTION` is an existing operation kind.
- `ProjectExecutableOperationBinding` requires complete TaskGraph coverage and resolves one explicit operation for every task.
- `ExistingOperationBindingComposer` preserves operation kinds for existing tasks and assigns `ACTION_EXECUTION` to genuinely added tasks.
- `ExistingRoutingRequirementsComposer` preserves existing routing requirements and assigns the existing `coding` / `text` requirement to genuinely added tasks.
- `ProjectExecutionLoop` is already the canonical orchestration authority after revised context activation.
- `ActionExecutor` is the existing canonical Action execution boundary and validates/dispatches registered Actions.
- The production runtime currently registers the existing `ProcessAction` and `IdeAction` and maps only `PROJECT_BOOTSTRAP`, `PROJECT_VERIFICATION`, `IDE_OPEN`, `APPLICATION_RUN` and `TEST_VERIFICATION` to concrete `ActionRequest` values.
- A revised task receiving `ACTION_EXECUTION` therefore cannot currently traverse the production Action boundary as a concrete executable operation.

This batch must resolve that gap from repository-grounded existing contracts; it must not invent a second execution architecture.

## Scope

### 1. Explicit revised-task execution binding

Define one bounded production binding from an admitted revised task to an existing executable operation/action request.

The binding must be deterministic and identity-bound to:

- task id;
- project id;
- workspace id;
- active plan/revision identity where required by the existing execution context;
- operation kind;
- existing Action identity and validated request parameters.

### 2. Existing Action boundary reuse

Any actual execution of a revised task must traverse:

`ProjectExecutionLoop → existing operation binding → existing ActionExecutor → existing registered Action → Workspace/Process boundary`

No direct filesystem/process mutation may be introduced from the replan composition or TaskGraph layer.

### 3. Added-task semantics

A genuinely `ADDED` task must have one of two explicit outcomes:

1. it is deterministically bound to an existing executable Action contract and executed through that contract; or
2. admission to execution fails closed before the task can be reported as completed.

An added task must never be treated as completed merely because it has an admitted operation binding.

### 4. Reconciled-task semantics

The production execution binding must preserve the existing reconciliation semantics:

- `UNCHANGED` completed + verified tasks remain non-runnable;
- `MODIFIED` tasks execute only when reconciliation invalidates their prior evidence;
- `DEPENDENCY_CHANGED` tasks follow the existing reconciliation/evidence semantics and the canonical graph ordering;
- `REMOVED` tasks are never dispatched;
- `ADDED` tasks begin from canonical nonterminal execution state and require an executable production binding.

### 5. Verification continuity

Execution binding must not replace the existing verification authority.

The path remains:

`execute → existing verification → existing diagnosis/recovery/terminal admission`

If an execution binding cannot produce valid execution evidence, the task must not enter a false successful terminal state.

### 6. Production-path acceptance

Acceptance must traverse the real production application composition far enough to prove the revised task reaches the existing Action boundary and receives a concrete execution result.

Where an existing Action contract cannot safely express the revised task semantics, the acceptance must prove fail-closed behavior rather than introducing a generic raw-task interpreter.

## Required Acceptance Scenarios

### A — Added task reaches executable binding

A running production project receives a valid replan whose candidate graph adds one task.

Expected:

- revision is admitted and durably activated through existing 23.6.8 authorities;
- added task is classified as `ADDED`;
- canonical loop selects it when dependencies permit;
- an explicit production executable binding exists;
- the existing `ActionExecutor` boundary is invoked;
- the resulting task state is derived from the real execution result and subsequent verification.

### B — Added task cannot silently complete

If no valid existing Action binding can be derived for an added task:

- execution does not return `COMPLETED`;
- the task does not acquire VERIFIED evidence;
- the failure is represented through existing task/recovery semantics;
- no Workspace mutation occurs.

### C — Preserved verified work is not re-executed

An unchanged `COMPLETED + VERIFIED` task from the parent revision remains non-runnable after revision and receives no second Action invocation.

### D — Removed task is never dispatched

A removed task is absent from the revised executable binding and cannot reach routing, execution or verification.

### E — Modified/dependency-changed task evidence semantics

A task invalidated by existing reconciliation semantics is eligible for the canonical loop again; a task whose evidence remains valid is not re-executed.

### F — Existing routing authority remains canonical

Revised-task routing uses the existing task routing contract and provider routing authority. The new binding must not select providers itself.

### G — Action validation remains canonical

Every concrete Action request passes through the existing `ActionExecutor` / `ActionValidator` path. No direct Action implementation call is permitted from the revised-task binding.

### H — Failure does not corrupt durable revised state

An unsupported or failed revised-task execution must not mutate revision identity, falsely advance replan state, or mark the task verified.

### I — Restart/resume preserves executable binding

After process recreation, the persisted revised state and canonical revised context reconstruct enough identity to resolve the same executable binding deterministically; stale parent-plan state remains rejected by existing revision-aware resume rules.

## Authority Boundaries

| Responsibility | Existing authority |
|---|---|
| Replan intent | `TaskReplanRequest` / recovery integration |
| Candidate plan generation | existing `SemanticPlanner` |
| Revision admission | `ProjectReplanAdmissionBoundary` |
| Task reconciliation | `TaskGraphRevisionReconciliationBoundary` |
| Revised durable state | existing revised-state materializer/store |
| Canonical orchestration | `ProjectExecutionLoop` |
| Task/provider routing | existing project routing boundary |
| Executable operation identity | `ProjectExecutableOperationBinding` |
| Action validation/execution | existing `ActionExecutor` / `ActionValidator` / registered Actions |
| Workspace/process mutation | existing Action/Workspace/Process authorities |
| Verification | existing `VerificationEngine` / project verifier |
| Recovery | existing diagnosis/recovery authorities |

The new slice may introduce only the smallest missing production binding contract necessary to connect these existing authorities. It must not become a second executor or orchestration loop.

## Failure Semantics

The binding must fail closed for:

- unknown revised task identity;
- task/project/workspace mismatch;
- missing operation binding;
- unsupported operation kind;
- missing Action mapping;
- malformed Action request;
- invalid Action parameters;
- Action validation failure;
- execution failure;
- verification failure;
- stale revision identity;
- removed-task dispatch attempts.

No failure may be converted into successful task completion.

## Non-Goals

- new planner;
- new scheduler;
- new execution loop;
- new provider router;
- new generic raw-task interpreter;
- new verification engine;
- new recovery engine;
- provider failover;
- concurrency or distributed execution;
- filesystem rollback;
- step-level process checkpointing;
- arbitrary shell/command execution;
- bypassing Action validation;
- Desktop/API changes;
- changing `TaskReplanRequest`, revision identity or reconciliation semantics unless strictly required by the binding contract;
- replacing existing production workflow operations;
- GitHub Actions as acceptance evidence.

## Validation Matrix

Local developer-machine validation is authoritative.

Required gates after implementation:

1. focused revised-task execution-binding acceptance tests;
2. 23.6.8 production replan composition regression;
3. project execution loop + routing + Action boundary regression;
4. revised execution restart/resume regression;
5. `python -m compileall agent tests`;
6. `git diff main...HEAD --check`;
7. `git status --short` clean.

The final validation record must be added to `docs/history/VALIDATION_LOG.md` only after the implementation is actually green.

## Definition Boundary

This document defined the bounded Phase 23.6.9 slice. Implementation and local acceptance are recorded in `docs/history/PHASE23_BATCH23_6_9_PRODUCTION_REVISED_TASK_EXECUTION_BINDING_IMPLEMENTATION_2026-09-26.md`.

The authoritative target is:

`ADDED/invalidated revised task → explicit executable binding → existing Action boundary → real execution result → existing verification/recovery → canonical terminal admission`

with no new execution authority.
