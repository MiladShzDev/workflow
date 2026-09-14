# Phase 10 — Partial Action Execution Contract Validation

## Validation target

اعتبارسنجی semantics اجرای چند Action در مسیر:

`ExecutionEngine → Orchestrator → ActionExecutor`

## Contract established

- execution به‌صورت ordered و stop-on-first-failure است.
- `execution.actions` فقط resultهای Actionهایی را نگه می‌دارد که واقعاً اجرا شده‌اند.
- ترتیب resultها همان ترتیب execution است.
- اگر Action قبلی موفق و Action بعدی fail شود، task در وضعیت `failed` می‌ماند اما result موفق قبلی حفظ می‌شود.
- Actionهای بعد از اولین failure executed محسوب نمی‌شوند و در result قرار نمی‌گیرند.
- این semantics rollback یا exactly-once را تضمین نمی‌کند.
- retry/replay برای partial execution در این مرحله تعریف نشده است.

## Regression coverage

`backend/tests/test_execution_engine_partial_execution.py`

سناریوی تست:

1. سه Action وارد Orchestrator می‌شود.
2. Action اول موفق است.
3. Action دوم fail می‌شود.
4. Action سوم باید اجرا نشده باقی بماند.
5. نتیجه نهایی باید `failed` باشد.
6. دو result واقعی اول با ترتیب execution در `execution.actions` حفظ می‌شوند.

## Validation evidence

Branch:
- `phase10/partial-execution-contract`

Commits:
- `e7462d6219488c9e9d6642e8b910812311b336b9` — regression test
- `6ec14cf13bc6ef611dfa816d219082edc7cbed0f` — protocol contract

CI evidence will be recorded after the branch workflow completes.

## Result

Contract و regression coverage اضافه شدند؛ production behavior موجود حفظ شده و برای retry/idempotency بدون contract مستقل تغییری ایجاد نشده است.
