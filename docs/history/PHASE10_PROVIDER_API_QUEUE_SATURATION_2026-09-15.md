# Phase 10 — Provider API Queue-Saturation Failure Lifecycle

## Validation Target

Ensure `POST /api/v1/providers/chatgpt_web/send` cannot leave a provider request in terminal `failed` state without a persisted terminal failure response when `RequestWorker.submit()` rejects the request before queueing.

## Implementation

- `56f40a1ad4c931ea78445bcd4547d98652543938` — persist provider submission rejection through `RequestStateManager.set_response()` and return the persisted failure response.
- `58836adbc7339513780c621cc8ffc9c01d0bea9f` — add provider API queue-saturation regression coverage.
- `f37d7ad47daf904e0bf15e2adbfa1f13fbac0841` — finalize regression coverage for direct submission failure and status-endpoint visibility.

## Validated Behavior

- A rejected provider submission is persisted as `status: failed`.
- The persisted response contains `success: false` and `status: failed`.
- The persisted failure reason is `Request could not be queued`.
- `GET /api/v1/providers/request/{request_id}` exposes the same terminal failure response.
- The provider API does not report queue rejection as false success.
- No new lifecycle state or provider protocol was introduced.

## Local Backend Validation — 2026-09-15

Focused regression and lifecycle coverage:

```text
python -m unittest \
  tests/test_api_provider_queue_saturation.py \
  tests/test_api_provider_prompt_input_contract.py \
  tests/test_request_worker.py \
  tests/test_request_state_response_contract.py

Ran 34 tests in 1.455s
OK
```

Full backend suite:

```text
python -m unittest discover -s tests -p 'test_*.py'

Ran 310 tests in 1.746s
OK
```

Static/consistency checks:

```text
python -m compileall -q agent api core main.py
# passed; no output

git diff --check
# passed; no output
```

## CI Status

No GitHub Actions workflow run or status check is currently exposed for commit `f37d7ad47daf904e0bf15e2adbfa1f13fbac0841` through the available repository integration. Therefore this record does not claim CI validation.

## Status

**PASS — local validation complete. CI evidence pending/not exposed.**
