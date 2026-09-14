# Phase 10 — Task API Recovery Boundary Coverage

## Status

**Implemented; local validation required.**

## Scope

Phase 10 already defines process-restart recovery as a lifecycle contract: persisted `queued` and `running` requests are converted to terminal `failed` requests with the stable reason `Execution interrupted by process restart`.

The repository already covered the recovered `running` task at the Task API boundary and verified that a recovered terminal task cannot be cancelled again. This slice adds explicit API-boundary regression coverage for a request that was originally queued before the process restart.

## Implementation

- `5dd7731dca8d9725716aebdd690299346fd9e8ec` — add `TaskApiRecoveryTests.test_recovered_queued_task_is_exposed_as_terminal_failure`.

No production API, lifecycle state, recovery implementation, or execution semantics changed.

## Validated Contract

At the Task API boundary, a request recovered from the persisted `queued` state is exposed as:

- HTTP `200` with `success: true` for a successful status lookup;
- request status `failed`;
- stable recovery reason `Execution interrupted by process restart`;
- terminal state semantics identical to other recovered requests.

This is regression coverage only; it does not introduce a new lifecycle state or alter recovery behavior.

## Validation

Local validation must be run from `backend/`:

```text
python -m unittest tests/test_api_task_recovery.py
```

Expected result after pulling commit `5dd7731dca8d9725716aebdd690299346fd9e8ec`:

```text
Ran 3 tests
OK
```

Full backend regression should also be run before considering this documentation entry fully validated:

```text
python -m unittest discover -s tests -p 'test_*.py'
```
