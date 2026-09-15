# Phase 10 — RequestWorker Cancellation Regression Correction

**Status:** Complete and validated

## Scope

Correction of a conflicting RequestWorker cancellation test expectation. The existing lifecycle/reliability contract requires engine cancellation cleanup when a worker request is cancelled, while still guaranteeing that a queued request never enters `ExecutionEngine.execute()`.

## Contract Clarification

For cancellation of a non-terminal RequestWorker task:

- the request transitions to `cancelled` through `RequestStateManager`;
- the worker task is cancelled;
- engine cancellation cleanup is scheduled;
- a queued request must not enter engine execution;
- a running request must also receive engine cancellation cleanup.

The regression was caused by a test expecting `engine.cancel_calls == []` for a queued request. The repository's existing reliability test for cancellation-before-worker-start requires `engine.cancel(request_id)` even though `engine.execute()` must not run.

## Implementation

Production behavior was restored without introducing a new lifecycle state or protocol.

Production correction commit:
- `e9cd20da4ceb60fcbb6ec89d19cbc14a86b16246`

The contradictory temporary regression test was removed:
- `d3922f271f79870992923c4678c88b6918b9d021`

The queued cancellation expectation was corrected in the existing worker test suite:
- `fa174880b8c4cb0ccc018de5cf88aa18f2f1b251`

## Validation Evidence

Local validation supplied after the correction:

```text
python -m unittest \
  tests/test_request_lifecycle.py \
  tests/test_request_worker.py \
  tests/test_request_worker_reliability.py \
  tests/test_request_worker_engine_failure.py \
  tests/test_request_worker_recovery_boundary.py

Ran 18 tests in 1.393s
OK
```

```text
python -m compileall -q agent api core main.py
```

```text
python -m unittest discover -s tests -p 'test_*.py'

Ran 302 tests in 1.710s
OK
```

## Result

The RequestWorker cancellation behavior is locally validated. Queued requests remain protected from execution while cancellation cleanup remains consistent with the established RequestWorker reliability contract.
