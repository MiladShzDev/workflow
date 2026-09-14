# Phase 10 — Task API Provider Selection Boundary Hardening — 2026-09-14

## Concrete Repository Gap

`POST /api/v1/task` already validated the newer `provider_names` field, but the legacy `provider_name` field was not validated at the API boundary. Invalid values could therefore cross the API boundary and rely on `TaskRunner` behavior. Supplying both provider-selection fields was also rejected only inside `TaskRunner`, producing a task-runner failure shape rather than a truthful `invalid_request` boundary response.

## Implementation

Implementation commit:
- `615d14aecf3b3f7d92efa54dcc36d4584a325895` — validate `provider_name` as a non-empty string and reject simultaneous `provider_name` + `provider_names` at the Task API boundary.

Regression test commit:
- `9b7da3bbd7cbc00954142b666a1adb35eea9e20c` — add coverage for malformed `provider_name` values and conflicting provider-selection fields.

## Resulting Contract

- `provider_name`, when supplied, must be a non-empty string.
- `provider_names`, when supplied, must remain a non-empty list of non-empty strings.
- `provider_name` and `provider_names` cannot be supplied together.
- Invalid provider-selection input returns `success: false` with `status: invalid_request` before entering `TaskRunner`.
- Valid provider selection continues through the existing `TaskRunner.run()` path unchanged.
- No new lifecycle state was introduced.
- No execution protocol or provider execution semantics were changed.

## Validation

User-provided local validation after the preceding Task API input-boundary slice:
- `python -m unittest tests/test_api_task_request_identity.py` — **4/4 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **277/277 tests passed**
- `python -m py_compile api/task.py` — **passed**
- `git diff --check` — **passed**

The new regression tests added by this slice must be included in the next local validation run before this slice is marked PASS.

## Status

**IMPLEMENTED — PENDING LOCAL VALIDATION**
