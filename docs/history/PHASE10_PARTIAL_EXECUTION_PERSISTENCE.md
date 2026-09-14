# Phase 10 — Partial Execution Persistence Validation

## هدف
اعتبارسنجی اینکه partial action execution که در `ExecutionEngine` تولید می‌شود، هنگام ثبت در `RequestStateManager` و reload از `RequestStore` بدون از دست رفتن semantics باقی می‌ماند.

## Contract
سناریوی مورد انتظار:

```text
Action 1 → success
Action 2 → failure
Action 3 → not executed

request status → failed
persisted response.actions → [Action 1, Action 2]
```

Contract rollback، retry یا exactly-once را ادعا نمی‌کند.

## تغییرات
- regression test جدید: `backend/tests/test_request_state_partial_execution.py`
- contract تکمیلی در `docs/protocols/MULTI_PROVIDER_CONTRACT.md`
- production code تغییر نکرد.

## Validation
- Test هدف: `test_partial_execution_response_survives_reload`
- هدف تست: حفظ status، actionهای موفق/شکست‌خورده، ترتیب و metadata پس از ساخت مجدد `RequestStateManager` از همان `RequestStore`.
- CI: در انتظار اجرای Backend CI روی head نهایی branch.

## نتیجه
تا قبل از اجرای CI نهایی، validation وضعیت `PASS` ندارد.
