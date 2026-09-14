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
- This policy does not add resume, retry, rollback, or exactly-once execution semantics.

The lifecycle contract is also recorded in `docs/protocols/REQUEST_LIFECYCLE.md`.

## Implementation

- Recovery is implemented by `RequestStateManager.recover_interrupted_requests()`.
- Backend startup invokes recovery through `AgentContainer` before normal request processing continues.
- Existing request persistence and lifecycle APIs remain unchanged.

Relevant commits on this branch:

- `9b9021655c9c2f2ec31a7517dd7513a32ade7b5f` — document process-restart recovery in the request lifecycle contract.
- `707ec26f4154525bcdb3afcedb6b63f2cda3cb78` — restore workspace-boundary symlink handling without rejecting platform aliases such as macOS `/var` → `/private/var`.
- `b8b21ecce8c6eecf87a08d4c45ae5558f0b73b1e` — restore canonical workspace handling in `ActionValidator` and preserve existing validation behavior.

## Validation Evidence

### Focused recovery suite

Command:

```text
python -m unittest \
  tests/test_request_state_recovery.py \
  tests/test_request_recovery_late_response.py \
  tests/test_api_task_recovery.py
```

Result:

```text
Ran 7 tests in 0.010s
OK
```

Status: **PASS**

### Full backend suite

Command:

```text
python -m unittest discover -s tests -p 'test_*.py'
```

Result:

```text
Ran 266 tests in 1.628s
OK
```

Status: **PASS**

### Static validation

Command:

```text
python -m py_compile \
  agent/core/request_state.py \
  core/agent_container.py \
  agent/workspace.py \
  agent/actions/validator.py

git diff --check
```

Result: no output / exit success.

Status: **PASS**

## Recovery Slice Conclusion

The process-restart recovery policy is now implementation-complete and backed by focused regression tests plus the full backend suite. The workspace and action-validation canonicalization regressions discovered during full-suite validation were corrected on the same branch and are included in the final validation evidence.
