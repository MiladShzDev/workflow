# Phase 10 — ExecutionEngine Provider Request Identity Hardening

## Context
در مسیر single-provider، `ExecutionEngine` هویت provider را validate می‌کرد اما `request_id` بازگشتی از Bridge را بررسی نمی‌کرد. در نتیجه یک پاسخ معتبر از نظر shape اما متعلق به request دیگری می‌توانست با request جاری correlate شود.

## Decision
هویت request در مرز Provider → ExecutionEngine باید صریح و fail-closed باشد:

- `request_id` بازگشتی باید `String` باشد.
- باید دقیقاً با `request_id` ورودی execution برابر باشد.
- mismatch یا type نامعتبر باید قبل از `ActionProtocol` و `Orchestrator` رد شود.
- failure باید request identity ورودی جاری را در payload نهایی حفظ کند.

## Implementation
- `backend/agent/execution/execution_engine.py`
- `backend/tests/test_execution_engine_provider_request_identity_contract.py`
- `docs/protocols/MULTI_PROVIDER_CONTRACT.md`

## Validation
Validation باید شامل regression تست dedicated، compile و `git diff --check` باشد.
