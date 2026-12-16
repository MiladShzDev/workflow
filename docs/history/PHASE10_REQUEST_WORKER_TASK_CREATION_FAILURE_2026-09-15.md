# Phase 10 — RequestWorker Task Creation Failure Boundary

**Status:** Complete and validated

## Scope

Hardening of the existing `RequestWorker.submit()` lifecycle when `asyncio.create_task()` fails after the request has entered `queued`.

## Contract

A request must not remain orphaned in `queued` when its execution task cannot be created. The request must transition to a terminal `failed` state and expose a failure response. No new lifecycle state or execution protocol was introduced.

## Implementation

Production file:
- `backend/agent/execution/request_worker.py`

Implementation commit:
- `fd71df97612fd8224b7540b11a2867f3c830cae0`

The implementation catches task-creation failure, records a failed terminal response, and leaves the worker task registry unchanged.

## Regression Coverage

Test file:
- `backend/tests/test_request_worker_task_creation_failure.py`

Test commit:
- `9398f09c7b8436cfe811cbb10f16dc2f24aa8c5e`

Coverage verifies that a forced `asyncio.create_task()` failure:
- returns `False` from submission;
- changes the request from `queued` to `failed`;
- records the failure response;
- leaves no active worker task behind.

## Validation Evidence

Local validation supplied after implementation:

```text
python -m unittest \
  tests/test_request_lifecycle.py \
  tests/test_request_worker.py \
  tests/test_request_worker_reliability.py \
  tests/test_request_worker_engine_failure.py \
  tests/test_request_worker_recovery_boundary.py \
  tests/test_request_worker_task_creation_failure.py

Ran 19 tests in 1.411s
OK
```

```text
python -m compileall -q agent api core main.py
```

```text
python -m unittest discover -s tests -p 'test_*.py'

Ran 303 tests in 1.721s
OK
```

## Result

The RequestWorker task-creation failure boundary is implemented and locally validated. The slice preserves the existing Request Lifecycle and does not introduce a new phase, state, or protocol.
