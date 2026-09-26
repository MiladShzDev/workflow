# Phase 23.3 — Durable Project Execution Restart & Resume Contract

## Scope

Batch 23.3 establishes the durable restart/resume composition between the existing `ProjectExecutionStateStore` and the existing `ProjectLifecycleCheckpointStore`.

The batch does not introduce a second execution authority. `ProjectLifecycleExecutor` remains the only authority that executes bounded BUILD / TEST / LINT / FORMAT operations.

## Problem

Phase 23.2 persists a lifecycle checkpoint for a paused bounded operation, while `ProjectExecutionStateStore` independently persists project-level task progress. After process restart, these durable records are not yet composed into one validated recovery context.

A restart path must therefore:

- reload durable project execution state;
- reload the lifecycle checkpoint;
- validate project/workspace identity across both records;
- validate that the checkpoint represents the same resumable operation;
- preserve the persisted task-progress state without reconstructing or guessing progress;
- fail closed when either durable record is missing, corrupt, malformed, or inconsistent;
- delegate actual operation resume to the existing `ProjectLifecycleExecutor`.

## Canonical Recovery Flow

```text
process restart
    ↓
ProjectExecutionStateStore.load()
    +
ProjectLifecycleCheckpointStore.load(identity)
    ↓
Durable Restart/Resume Composition
    ↓
identity + plan/task coverage + operation/checkpoint validation
    ↓
validated resume context
    ↓
ProjectLifecycleExecutor.resume()
    ↓
ActionExecutor → ProcessAction → ProcessManager
```

## Invariants

1. `ProjectLifecycleExecutor` remains the sole execution authority.
2. `ProjectExecutionStateStore` remains the sole persistence authority for `ProjectExecutionState`.
3. `ProjectLifecycleCheckpointStore` remains the sole persistence authority for lifecycle checkpoints.
4. Recovery must not create a second scheduler, executor, retry engine, provider router, or replan authority.
5. `project_id` and `workspace_id` must match across durable records.
6. The persisted `ProjectExecutionState` must be internally valid and must not be replaced by reconstructed task progress.
7. The lifecycle checkpoint must be present, valid, paused, and operation-specific.
8. The checkpoint operation and operation ID must be the exact operation selected for resume.
9. The checkpoint resume token must satisfy the existing lifecycle contract.
10. A missing, corrupt, malformed, or identity-mismatched durable record must fail closed.
11. Recovery must not execute an operation before all durable consistency checks succeed.
12. Resume must delegate to the existing `ProjectLifecycleExecutor.resume()`.
13. Successful or terminal lifecycle execution keeps the existing Phase 23.2 checkpoint cleanup semantics.
14. Recovery metadata must contain no secrets, credentials, raw process output, or filesystem contents.

## ProjectExecutionState Relationship

`ProjectExecutionState` remains task-progress state. The lifecycle checkpoint remains operation-progress state.

Batch 23.3 composes these records at the restart boundary rather than duplicating lifecycle checkpoint fields into every task record or moving execution authority into the persistence layer.

The recovery composition may expose both validated records as one immutable recovery context. It must not mutate either persistence store merely by loading or validating them.

## Fail-Closed Rules

Recovery is rejected when:

- project identity differs;
- workspace identity differs;
- execution state is corrupt or invalid;
- lifecycle checkpoint is corrupt or invalid;
- checkpoint is absent;
- checkpoint is not paused;
- checkpoint operation ID does not match the requested operation;
- checkpoint operation is not supported by the bounded lifecycle executor;
- checkpoint resume token is invalid;
- the execution state cannot be associated with the expected project/plan/task coverage.

No fallback reconstruction, guessed task progress, or implicit operation selection is permitted.

## Out of Scope

- planner replan;
- autonomous retry;
- provider failover;
- concurrent project resume;
- TaskGraph redesign;
- Desktop UI;
- `/api/v1/task` changes;
- project-level orchestration beyond the restart/resume composition boundary;
- artifact reconciliation;
- new process or scheduling authority.
