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
- timeout با `asyncio.wait_for` روی کل مسیر provider اعمال می‌شود؛ بنابراین انتظار semaphore نیز timeout-aware است.
- timeout یک provider به failure همان candidate تبدیل می‌شود و سایر providerها ادامه می‌دهند.
- cancellation خارجی به `MultiProviderExecutor` propagate می‌شود و تمام taskهای ایجادشده به‌صورت صریح cancel و await می‌شوند تا orphan task باقی نماند.
- `CancelledError` از failure عادی تفکیک شده و swallow نمی‌شود.
- regression testهای timeout/cancellation و invalid timeout به suite اضافه شده‌اند.

### Validation Status
کد و test changes در Repository ثبت شده‌اند، اما اجرای محلی test suite از طریق محیط کاربر هنوز برای این مرحله evidence تولید نکرده است. بنابراین exit criteria این مرحله هنوز تکمیل نشده است.

### Last Known Evidence
Multi-Provider regression قبل از hardening: **14 tests / 14 OK / 0.056s**.

### Next Step
اجرای regression کامل شامل `tests/test_decision_aggregator.py`، `tests/test_multi_provider_executor.py` و `tests/test_execution_engine_multi_provider.py`. سپس در صورت سبز بودن، interaction مربوط به `ExecutionEngine` و `RequestWorker` با timeout/cancellation را با evidence مستقل بررسی کن.
