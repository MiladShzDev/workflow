# Phase 23.4 — Durable Execution-State Resume Integration Contract

## Scope

Batch 23.4 closes the remaining durability gap between the existing project-level
`ProjectExecutionState` and the existing resumable `ProjectLifecycleCheckpoint`.

Phase 23.3 can reconstruct a validated pair of durable records and delegate resume
to `ProjectLifecycleExecutor`, but it does not yet persist the project execution
state transitions caused by that resume. This batch therefore adds the narrow
integration boundary required to keep task-progress state durable across
restart → resume → terminal outcome.

This batch does **not** introduce step-level process checkpointing. The lifecycle
checkpoint remains operation-level and its current bounded representation may
remain `step_index=0` / `total_steps=1`.

## Problem

The current durable records have separate authorities:

- `ProjectExecutionStateStore` owns project/task execution state.
- `ProjectLifecycleCheckpointStore` owns resumable lifecycle-operation state.
- `ProjectLifecycleExecutor` owns bounded BUILD / TEST / LINT / FORMAT execution.

After a validated restart recovery, the lifecycle executor can resume the
operation, but the corresponding `ProjectExecutionState` is not yet guaranteed
to move through the durable execution lifecycle and reach a terminal persisted
state.

The missing boundary is therefore:

```text
persisted ProjectExecutionState
        +
persisted lifecycle checkpoint
        ↓
validated recovery context
        ↓
explicit task binding
        ↓
ProjectExecutionState = RUNNING
        ↓
ProjectLifecycleExecutor.resume()
        ↓
PAUSED / READY / FAILED lifecycle result
        ↓
durable ProjectExecutionState update
        ↓
verification / terminal admission
        ↓
COMPLETED / FAILED / PAUSED persisted state
```

## Canonical Authorities

1. `ProjectExecutionStateStore` is the sole persistence authority for
   `ProjectExecutionState`.
2. `ProjectLifecycleCheckpointStore` is the sole persistence authority for
   lifecycle checkpoints.
3. `ProjectLifecycleExecutor` remains the sole authority that executes the
   bounded lifecycle operation.
4. Existing Action execution remains:
   `ActionExecutor → ProcessAction → ProcessManager`.
5. Existing verification authority remains responsible for verification evidence;
   this batch must not replace it with lifecycle-state heuristics.

No second executor, scheduler, retry engine, provider router, planner, recovery
engine, or verification authority may be introduced.

## Required State Semantics

### Resume admission

Before execution:

- durable `ProjectExecutionState` must be present and internally valid;
- durable lifecycle checkpoint must pass the Phase 23.3 recovery contract;
- project/workspace/plan/task coverage must match;
- the operation ID must match exactly;
- the operation must be one of the currently resumable lifecycle operations;
- the task to associate with the resumed execution must be **explicitly supplied
  or obtained from an existing canonical execution binding**;
- the implementation must never infer a task from ordering, checkpoint step
  index, or arbitrary READY/PENDING task selection.

If the task binding cannot be validated, resume fails closed before process
execution.

### Running transition

Immediately before delegating to the existing lifecycle executor:

- the selected task must be transitioned to the canonical running task state;
- `ProjectExecutionState.status` becomes `RUNNING`;
- `active_task_id` identifies exactly that task;
- the updated state is durably persisted through
  `ProjectExecutionStateStore.save()`;
- persistence failure prevents operation execution.

The lifecycle checkpoint remains independently durable and authoritative for the
operation itself.

### Cancellation / interruption

If lifecycle execution returns a canonical cancellation outcome:

- lifecycle state remains `PAUSED`;
- project execution state becomes `PAUSED`;
- `active_task_id` is cleared;
- task progress is preserved without marking the task completed;
- the paused project state is durably persisted;
- the lifecycle checkpoint remains available for resume.

If execution raises unexpectedly:

- the project execution state must not be falsely marked completed;
- the implementation must preserve a resumable/failed-safe state according to
  the existing execution-state contract;
- if the durable state cannot be persisted, the batch must fail closed rather
  than claim a successful recovery transition.

### Successful bounded operation

A successful lifecycle operation does **not** by itself authorize project
completion.

The integration must:

1. update the associated task only through the existing canonical task
   execution/verification semantics;
2. persist the resulting task/project state;
3. admit `COMPLETED` only when the existing `ProjectExecutionState`
   invariants are satisfied, including every task completed and verified and
   project verification being `VERIFIED`;
4. otherwise preserve a valid non-terminal `ProjectExecutionStatus.READY`
   state for the next canonical execution/verification step. `READY` is an
   execution-idle state: it has no active task and does not imply task or
   project verification/completion.

No completion may be inferred merely from a successful BUILD / TEST / LINT /
FORMAT process exit.

### Terminal failure

A terminal lifecycle failure must result in a durable non-success project state.
It must never leave a stale `RUNNING` state that claims active execution after
the operation has already terminated.

The existing lifecycle checkpoint cleanup semantics from Phase 23.2 remain in
force for terminal failure.

## Persistence Ordering

The implementation must use the existing atomic `ProjectExecutionStateStore`
write boundary for every critical state transition.

This batch does **not** claim a cross-file transactional commit between
`ProjectExecutionStateStore` and `ProjectLifecycleCheckpointStore`. Because
the stores are separate persistence authorities, the integration must instead:

- persist the execution state before starting resumed process execution;
- persist the post-execution execution state before returning a terminal
  project-level result;
- never delete or rewrite the lifecycle checkpoint as a substitute for
  execution-state persistence;
- fail closed on required persistence errors.

The lifecycle checkpoint store retains the Phase 23.2 cleanup rules.

## Identity and Consistency Invariants

The following must remain exact:

- `project_id`
- `workspace_id`
- `plan_id`
- task coverage
- selected task ID
- lifecycle operation
- `operation_id`
- lifecycle resume token

No task progress may be reconstructed from lifecycle checkpoint fields.

A mismatch between project execution state and lifecycle recovery context is a
hard failure before process execution.

## Verification Boundary

This batch integrates with existing verification semantics but does not create
verification logic.

A task may become `COMPLETED` only when its existing verification state allows
it. Project execution may become `COMPLETED` only when the existing domain
invariants permit that state.

A successful process action, including BUILD / TEST / LINT / FORMAT success, is
execution evidence, not by itself project verification evidence.

## Restart / Resume Acceptance

The minimum acceptance path is:

```text
RUNNING execution
    ↓
cancellation / interruption
    ↓
persisted PAUSED ProjectExecutionState
+
persisted PAUSED lifecycle checkpoint
    ↓
process restart
    ↓
Phase 23.3 durable recovery
    ↓
explicitly validated task binding
    ↓
persisted RUNNING ProjectExecutionState
    ↓
existing ProjectLifecycleExecutor.resume()
    ↓
terminal lifecycle result
    ↓
persisted non-stale ProjectExecutionState
    ↓
verification / terminal admission
```

Acceptance must demonstrate at least:

- task progress survives restart;
- resume cannot execute with mismatched task/project/workspace identity;
- RUNNING state is persisted before resumed process execution;
- cancellation persists PAUSED state and keeps the checkpoint;
- terminal lifecycle failure does not leave stale RUNNING state;
- successful execution does not falsely produce project COMPLETED;
- valid verification can admit the existing terminal COMPLETED state;
- required persistence failures fail closed;
- no second execution authority is created.

## Explicit Non-Goals

- step-level process checkpointing;
- reconstructing process execution from stdout/stderr;
- filesystem/artifact reconciliation;
- planner replan;
- autonomous retry;
- provider failover;
- concurrent project resume;
- TaskGraph redesign;
- new verification engine;
- new scheduler;
- new recovery engine;
- Desktop UI;
- `/api/v1/task` changes;
- GitHub Actions as acceptance evidence;
- replacing existing execution, Action, Process, Workspace, or verification
  authorities.
