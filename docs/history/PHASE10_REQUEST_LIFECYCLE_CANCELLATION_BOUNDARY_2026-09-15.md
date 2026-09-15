# Phase 10 — Request Lifecycle Cancellation Boundary

## Scope

Hardening of the existing `RequestStateManager` cancellation boundary.

## Contract

Cancellation is valid only from `queued` and `running` request states. A request in `created` must not transition directly to `cancelled`.

## Implementation

`backend/agent/core/request_state.py` now guards `cancel()` with the same `ALLOWED_TRANSITIONS` state machine used by the rest of the request lifecycle. The effective transition set is:

- `created -> queued | failed`
- `queued -> running | failed | cancelled`
- `running -> completed | failed | cancelled`
- terminal states have no outgoing transitions

Production commit:
`b78c8e7fefd7e5614f55efc6d9e664e990bd2384`

## Regression Coverage

`RequestWorker` lifecycle coverage was executed together with the request lifecycle suite. The relevant existing worker tests cover queued/running cancellation, timeout cleanup, bounded concurrency, pending capacity, provider forwarding, and terminal response integrity.

Test commit:
`8b8d6af2f394dbd518d2e60c8edb67a804dfb3a9`

## User Validation Evidence

Focused lifecycle/worker suites:

```text
Ran 18 tests in 1.402s
OK
```

Backend compilation:

```text
python -m compileall -q agent api core main.py
```

Full backend suite:

```text
Ran 302 tests in 1.729s
OK
```

## Result

The cancellation boundary is implemented and validated against the full backend test suite. No new phase or architectural boundary was introduced.
