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
- `MultiProviderExecutor` timeout/cancellation hardening validated با **17/17 OK**.
- `RequestWorker` اکنون cancellation در queued/running را کنترل می‌کند و cancellation را swallow نمی‌کند.
- request-level timeout execution را cancel می‌کند و request را به terminal `failed` می‌رساند.
- terminal request response دیگر توسط response دیررس overwrite نمی‌شود.
- `provider_names` از API/TaskRunner به RequestWorker و سپس ExecutionEngine منتقل می‌شود و مسیر single-provider حفظ شده است.
- regression tests مستقل برای request cancellation، queued cancellation، timeout، request concurrency، multi-provider forwarding و terminal-state integrity اضافه شده‌اند.

### Validation Status
Implementation و test changes در Repository ثبت شده‌اند. Validation محلی تغییرات جدید RequestWorker هنوز باید در محیط کاربر اجرا شود؛ بنابراین Exit Criteria هنوز complete نیست.

### Last Known Evidence
- Multi-Provider regression: **17 tests / 17 OK / 0.080s**
- RequestWorker lifecycle hardening: tests اضافه شده‌اند، execution evidence pending

### Next Step
در محیط محلی ابتدا suite جدید lifecycle و سپس regression قبلی اجرا شود. در صورت سبز بودن، CI/status checks بررسی و Phase 7 بسته شود.
