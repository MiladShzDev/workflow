# Phase 10 — Task API Task Input Boundary Hardening

**Date:** 2026-09-14

## Status

Implementation complete. Local validation is pending developer execution.

## Concrete repository gap

`POST /api/v1/task` previously defaulted a missing `task` field to an empty string and forwarded non-string values to `TaskRunner.run()`. `TaskRunner.run()` calls `.strip()` on the value, so malformed JSON task inputs could cross the API boundary and produce an unhandled server error instead of a deterministic `invalid_request` response.

## Implementation

The Task API now validates `task` before entering `TaskRunner`:

- `task` must be a string.
- `task.strip()` must be non-empty.
- Invalid input returns `success: false`, `status: invalid_request`, and a deterministic message.
- Existing `provider_names` validation and the existing TaskRunner lifecycle remain unchanged.

Implementation commit:

- `c6e0ec4527970cb5444ba091f5254b70c0a16b92`

Regression test commit:

- `7a098b6295cb88d45209f23a098c35132cc93f3c`

## Validation

Required local validation:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate

python -m unittest tests/test_api_task_request_identity.py
python -m unittest discover -s tests -p 'test_*.py'
python -m py_compile api/task.py
```

Expected evidence must be supplied by developer execution before this slice is marked validated.

## Contract impact

This is an input-boundary hardening change. It does not add lifecycle states, change TaskRunner semantics for valid requests, alter Provider contracts, or change the execution boundary.
