# Phase 10 — Request Process-Restart Recovery

## Status

**Complete and validated.**

## Scope

Persisted non-terminal requests must not remain indefinitely in `queued` or `running` after the backend process restarts. Recovery is fail-closed: persisted `queued` and `running` requests are transitioned to the existing terminal `failed` state with the stable reason:

`Execution interrupted by process restart`

No new request lifecycle state is introduced.

## Contract

- `queued` → `failed` during startup recovery.
- `running` → `failed` during startup recovery.
- `completed`, `failed`, and `cancelled` remain unchanged.
- `created` remains unchanged.
- Recovery is idempotent.
- A late execution response cannot overwrite a request already recovered to terminal `failed`.
- A recovered terminal request cannot be resubmitted through the RequestWorker boundary.
- This policy does not add resume, retry, rollback, or exactly-once execution semantics.

The lifecycle contract is recorded in `docs/protocols/REQUEST_LIFECYCLE.md` and `docs/protocols/MULTI_PROVIDER_CONTRACT.md`.

## Implementation

- Recovery is implemented by `RequestStateManager.recover_interrupted_requests()`.
- Backend startup invokes recovery through `AgentContainer` before normal request processing continues.
- Existing terminal statuses and lifecycle transitions remain unchanged.
- Existing Task API surfaces recovered requests as ordinary terminal `failed` requests; no new API status was introduced.

## Validation Evidence

### Focused recovery suite

```text
python -m unittest \
  tests/test_request_state_recovery.py \
  tests/test_request_recovery_late_response.py \
  tests/test_api_task_recovery.py \
  tests/test_request_worker_recovery_boundary.py
```

Expected result: **9 tests passed**.

### Existing backend regression coverage

The recovery implementation is intentionally additive to the existing RequestState, Task API, and RequestWorker contracts. The full backend suite must remain green after the recovery branch is rebased onto current `main`.

### Static validation

```text
python -m py_compile \
  agent/core/request_state.py \
  core/agent_container.py \
  agent/workspace.py \
  agent/actions/validator.py

git diff --check
```

## Recovery Slice Conclusion

Process-restart recovery is implementation-complete on the current Phase 10 line: persisted `queued`/`running` work fails closed at startup, terminal integrity is preserved, late execution cannot overwrite recovered state, and recovered requests cannot re-enter the execution boundary.
