# Project Execution State Contract

## Purpose

Batch 21.5 introduces a first-class, bounded, persistent execution-state contract for a project after Mission / Project / ProjectPlan / TaskGraph and Project Phase / Batch / Task grouping have been materialized.

The contract records the durable execution position of one project without becoming an execution engine.

## Canonical identity

A persisted state is bound to:

- `project_id`
- `workspace_id`
- `plan_id`
- exact TaskGraph task-id coverage from `ProjectExecutionModel`

`ProjectExecutionState.matches_model(...)` is the explicit compatibility check between execution state and the current execution model.

## State model

### Project status

`ProjectExecutionStatus`:

- `INITIALIZED`
- `RUNNING`
- `PAUSED`
- `COMPLETED`
- `FAILED`
- `BLOCKED`

### Verification status

`ProjectExecutionVerificationStatus`:

- `NOT_STARTED`
- `VERIFIED`
- `FAILED`
- `BLOCKED`

### Per-task state

`ProjectTaskExecutionState` records:

- task identity;
- canonical `TaskStatus`;
- bounded attempt count;
- bounded last-error text;
- verification status/reason.

The project state records current phase, current batch and active task, plus bounded recovery/replan counters.

## Invariants

The state is immutable and fail-closed.

Key invariants include:

1. task records are non-empty, bounded and uniquely identified;
2. task records are canonically ordered by task id;
3. at most one task can be `RUNNING`;
4. the active task must exist and be `RUNNING`;
5. `RUNNING` project state requires an active task;
6. `PAUSED`, `FAILED`, `BLOCKED` and `COMPLETED` states cannot retain an active task;
7. `COMPLETED` requires every task to be completed and verified and the project verification state to be `VERIFIED`;
8. failed/blocked project state cannot be marked verified;
9. attempt and recovery/replan counters are bounded;
10. project/workspace/plan identity remains explicit.

The canonical TaskGraph remains the dependency authority. This contract does not introduce a second dependency model.

## Persistence

`ProjectExecutionStateStore` persists exactly one project's execution state at:

```text
<project-workspace>/.myagent/state/project-execution-state.json
```

Persistence uses:

- schema version `1`;
- exact JSON field validation;
- bounded serialized size;
- atomic temporary-file write + fsync + `os.replace`;
- workspace containment validation;
- symlink rejection for the state boundary and artifact;
- fail-closed handling of malformed, corrupt or incompatible state.

The existing `ProjectLifecycleCheckpointStore` remains separate. Lifecycle checkpoints are for lifecycle resume semantics; project execution state is the durable project/task progress record.

## Initial state

`ProjectExecutionState.initial(model, workspace_id=...)` creates:

- `INITIALIZED` project status;
- the first canonical phase and batch;
- all TaskGraph tasks as `PENDING`;
- project verification `NOT_STARTED`;
- zero recovery/replan attempts;
- explicit project/workspace/plan identity.

## Architectural boundary

This batch intentionally does **not** provide:

- Task → executable operation binding;
- capability/modality routing;
- provider execution;
- Workspace mutation;
- autonomous execution loop;
- recovery/replan orchestration;
- scheduler authority.

Those responsibilities remain subsequent Phase 21 batches.

## Implementation

- `backend/agent/domain/project_execution_state.py`
- `backend/agent/project/project_execution_state_persistence.py`
- `backend/tests/test_project_execution_state.py`

## Validation

Validated locally on implementation head `324f0e666d63a5abd62827b6befe9a7eef572ba8`:

```text
28/28 focused tests PASS
compileall PASS
git diff --check PASS
```

PR: #213 — Phase 21.5 — Persistent Project Execution State.
