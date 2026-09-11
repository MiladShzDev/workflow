# MYAGENT — Project Documentation

این فایل **نقطه ورود رسمی (canonical entrypoint)** مستندات پروژه است.

## Documentation Architecture

مرجع کامل مستندات در `docs/00_PROJECT_CONTEXT.md` قرار دارد.

```text
docs/
├── 00_PROJECT_CONTEXT.md
├── 01_PRODUCT_VISION.md
├── 02_SYSTEM_ARCHITECTURE.md
├── 03_ARCHITECTURE_DECISIONS.md
├── backend/
├── desktop/
├── protocols/
├── roadmap/
└── history/
```

## قانون استفاده

برای هر کار مهندسی ابتدا `docs/00_PROJECT_CONTEXT.md`، سپس سند domain مربوطه و در نهایت Repository واقعی بررسی شود.

ترتیب مرجع:

`Repository → Context → Architecture/ADR → Contracts → Current Phase → Validation → Changelog`

وضعیت فعلی: **Phase 7 — Multi-Provider Lifecycle Hardening**.

### آخرین تغییر واقعی

`MultiProviderExecutor` برای timeout و cancellation سخت‌گیرانه‌تر شد:
- `provider_timeout` اختیاری اضافه شد.
- timeout فقط روی اجرای واقعی provider اعمال می‌شود و انتظار برای semaphore خارج از timeout است.
- timeout هر candidate را به failure همان provider تبدیل می‌کند و سایر providerها ادامه می‌دهند.
- cancellation خارجی propagate می‌شود و همه taskهای ایجادشده cancel و await می‌شوند تا orphan task باقی نماند.
- regression testهای timeout/cancellation و validation ورودی timeout اضافه شدند.

Implementation در commit زیر ثبت شده است:
- `aa6d8fbf654902ab45afab6625ebe8c458200184` — `fix: apply provider timeout to execution only`

### Validation جدید

Regression مستقل Multi-Provider پس از hardening با اجرای واقعی در محیط محلی کاربر موفق شد:

```text
python -m unittest \
  tests/test_decision_aggregator.py \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py

.................
----------------------------------------------------------------------
Ran 17 tests in 0.080s

OK
```

بنابراین Multi-Provider regression فعلی **17/17 OK** است. مستندات contract و phase نیز با semantics واقعی timeout و این evidence همگام شده‌اند.

### وضعیت فعلی

- Multi-Provider execution: validated
- Decision/Aggregation و ExecutionEngine integration: validated
- Provider timeout/cancellation cleanup: validated با regression 17/17
- Phase 7 هنوز کامل نشده است؛ request-level cancellation/timeout، terminal-state correctness و interaction بین `RequestWorker` و provider concurrency باید بررسی و validate شوند.

## Next Step

در Repository واقعی، `RequestWorker`، request state/lifecycle manager و `ExecutionEngine` بررسی شوند و سناریوهای زیر به‌صورت مستقل validate شوند:

1. request cancellation هنگام اجرای providerها
2. cancellation هنگام انتظار semaphore
3. request-level timeout و propagation آن
4. terminal state دقیق و deterministic (`cancelled` / `timed_out` / سایر terminal stateها)
5. عدم باقی‌ماندن orphan task و active provider بعد از terminal شدن request
6. جلوگیری از duplicate execution

سپس regression مرتبط اجرا و در صورت سبز بودن، Phase 7 و مستندات lifecycle نهایی شوند.
