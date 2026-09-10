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

### Last Known Evidence
Multi-Provider regression: **14 tests / 14 OK / 0.056s**.

### Next Step
ابتدا قرارداد cancellation/timeout برای `MultiProviderExecutor` و `ExecutionEngine` را از کد واقعی بررسی و سپس کمترین تغییر لازم را پیاده‌سازی کن.
