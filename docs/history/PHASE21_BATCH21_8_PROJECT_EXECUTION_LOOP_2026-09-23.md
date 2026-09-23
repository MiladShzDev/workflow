# Phase 21 Batch 21.8 — Project Execution Loop — 2026-09-23

## Scope

Compose the existing deterministic scheduler, Task → Executable Operation binding, capability/modality routing and persistent ProjectExecutionState into one bounded project execution loop with injected execution and verification boundaries.

## Implementation

- `backend/agent/domain/project_execution_loop.py`
- `backend/agent/domain/__init__.py`
- `backend/tests/test_project_execution_loop.py`
- Contract: `docs/backend/PROJECT_EXECUTION_LOOP_CONTRACT.md`

## Validation Evidence

Validated implementation head:

`c290e41fa94d80a2cec612b1a221b5cbfb105c40`

Local commands:

```bash
python -m unittest \
  tests.test_project_execution_loop \
  tests.test_project_task_routing \
  tests.test_project_executable_operation \
  tests.test_project_execution_model \
  tests.test_project_execution_state

python -m compileall -q agent api core main.py

git diff --check
```

Result:

- **32/32 tests PASS**
- **compileall PASS**
- **git diff-check PASS**

The first validation run exposed a test-fixture defect: the negative identity case constructed an equivalent model, so no `ValueError` was expected by the implementation. The fixture was corrected to use a distinct `plan_id`; the final validation then passed without production semantic changes.

## Acceptance

Validated behavior includes:

- deterministic dependency-ordered task dispatch;
- exact executable-operation and routing identity enforcement;
- per-task capability routing;
- injected execution and verification;
- persistent state transitions and verified terminal completion;
- fail-closed routing, execution and verification failure/block paths;
- rejection of `max_parallelism > 1` while the current state contract supports only one active task.

Retry, recovery and replan remain Batch 21.9 scope.

## Status

**PASS — Batch 21.8 validated locally and squash-merged to `main` at `21f535d89f799a88761ec561fe8405509c86bfc1`.**

Local developer validation is the acceptance authority.
