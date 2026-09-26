# Phase 23.5 — Resumable Project Execution Loop Composition

## Status

**PASS — Batch 23.5 locally validated, squash-merged, and documentation closed.**

- PR: #236
- Branch: `phase23-batch23-5-resumable-project-execution-loop`
- Validated implementation head: `8ca686622c4a66148b62ea92d0863e519b85a5a9`
- Local validation: **92/92 tests PASS; compileall PASS; git diff-check PASS**
- Contract: `docs/backend/PROJECT_EXECUTION_LOOP_RESUME_CONTRACT.md`
- ADR: **ADR-034 — Resumable Project Execution Loop Composition**

## Scope

Batch 23.5 composes the durable Phase 23.3/23.4 resume path into the canonical `ProjectExecutionLoop` without introducing a second execution authority.

For a durable paused execution, the loop requires an explicit `resume_task_id` and only admits the next canonical runnable task. The selected task is adapted through the non-authoritative `ProjectLifecycleResumeTaskExecutor` to the existing durable resume composition.

## Implemented invariants

- Fresh `INITIALIZED` execution remains unchanged.
- `PAUSED` resume requires an explicit non-empty `resume_task_id`.
- The selected task must be `READY`, not already verified, and must equal the first task returned by the canonical `TaskGraph.ready_task_ids(...)` calculation.
- Already `COMPLETED + VERIFIED` tasks are admitted as already completed and are not re-executed.
- Resume binding is explicit across task, project, workspace, lifecycle operation, operation id and resume token.
- Lifecycle operation and resume token are validated against the durable checkpoint before resumed process execution.
- Actual bounded execution remains owned by `ProjectLifecycleExecutor` and its existing `ActionExecutor → ProcessAction → ProcessManager` path.
- Successful resumed execution returns to the existing verification/recovery/terminal-admission path.
- Cancellation preserves durable `PAUSED` semantics and the lifecycle checkpoint.
- No new scheduler, executor, verifier, recovery, retry, provider, planner or process authority was introduced.

## Validation

Executed on the real developer machine from `backend/`:

```bash
python -m unittest \
  tests.test_project_execution_loop_resume \
  tests.test_project_execution_loop \
  tests.test_project_execution_restart_resume \
  tests.test_project_execution_state \
  tests.test_project_lifecycle_executor \
  tests.test_project_lifecycle_composer \
  tests.test_project_lifecycle_persistence \
  tests.test_project_lifecycle \
  tests.test_project_workspace_contract \
  tests.test_project_preparation_transaction

python -m compileall -q agent api core main.py

git diff --check
```

Result:

- **92/92 tests PASS**
- **compileall PASS**
- **git diff-check PASS**
- GitHub Actions was not used as acceptance evidence.

## Audit finding resolved before closure

The final architecture audit identified that the initial adapter did not validate lifecycle operation and resume token against the durable checkpoint before execution.

The implementation was corrected so:

1. `ProjectLifecycleResumeTaskExecutor` receives an explicit `resume_token`.
2. `ProjectExecutionRestartResumeComposer.resume(...)` accepts explicit `expected_operation` and `resume_token`.
3. Both are validated against the recovered checkpoint before durable `RUNNING` transition and before process execution.
4. Focused tests assert the explicit binding.

This is a fail-closed correction and does not introduce a second execution authority.

## Non-goals

This batch does not introduce step-level process checkpointing, stdout/raw-output reconstruction, artifact reconciliation, planner replan, autonomous retry, provider failover, concurrent resume, TaskGraph redesign, a new verification engine, scheduler, recovery engine, Desktop UI changes, `/api/v1/task` changes, or GitHub Actions acceptance.

## Closure

The implementation, Contract, ADR-034, validation evidence and history are synchronized.

**Phase 23 remains active. Batch 23.5 is closed.**


## Merge Closure

- PR #236 squash-merged to `main` at `e685fa8c04b8ead35c26947c4b6f48a787cd857f`.
- The final PR head before merge was `ef16d8054ecb54f4300491a2ff479f07128b3d8a`.
- Documentation closure was synchronized with the merged implementation.
