# Current Phase

## Phase 7 — Multi-Provider Lifecycle Hardening
**Status:** In Progress

### Objectives
- cancellation در provider tasks
- cancellation هنگام انتظار semaphore
- timeout و cleanup کامل provider tasks
- جلوگیری از orphan/duplicate execution
- حفظ lifecycle correctness در partial completion/failure
- تعریف interaction روشن بین RequestWorker concurrency و Provider concurrency

### Entry Criteria
Multi-Provider execution و Decision/Aggregation contract در Repository موجود و regression-tested است.

### Exit Criteria
برای سناریوهای بالا test evidence واقعی وجود داشته باشد و lifecycle terminal state، resource cleanup و bounded concurrency اثبات شوند.

### Implemented in Current Step
- `MultiProviderExecutor` اکنون `provider_timeout` اختیاری و مثبت می‌پذیرد.
- timeout با `asyncio.wait_for` فقط روی اجرای واقعی provider اعمال می‌شود؛ انتظار برای semaphore خارج از timeout است تا ظرفیت‌بندی concurrency با timeout قاطی نشود.
- timeout یک provider به failure همان candidate تبدیل می‌شود و سایر providerها ادامه می‌دهند.
- cancellation خارجی به `MultiProviderExecutor` propagate می‌شود و تمام taskهای ایجادشده به‌صورت صریح cancel و await می‌شوند تا orphan task باقی نماند.
- `CancelledError` از failure عادی تفکیک شده و swallow نمی‌شود.
- regression testهای timeout/cancellation و invalid timeout به suite اضافه شده‌اند.

### Validation Status
Regression واقعی محلی پس از اصلاح timeout با موفقیت اجرا شد:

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

این evidence نشان می‌دهد regression مستقل Multi-Provider پس از hardening سبز است. Exit criteria کل Phase 7 هنوز تکمیل نشده، چون interaction بین `ExecutionEngine`/`RequestWorker` و request-level timeout/cancellation و terminal-state correctness باید جداگانه بررسی و validate شود.

### Last Known Evidence
- پس از hardening: **17 tests / 17 OK / 0.080s**
- پیش از hardening: **14 tests / 14 OK / 0.056s**

### Next Step
بررسی Repository واقعی برای `RequestWorker`، request state/lifecycle manager و `ExecutionEngine` و افزودن/اعتبارسنجی سناریوهای request-level cancellation، timeout، terminal-state correctness و جلوگیری از orphan task. سپس regression مرتبط اجرا و در صورت نیاز contract/documentation تکمیل شود.
