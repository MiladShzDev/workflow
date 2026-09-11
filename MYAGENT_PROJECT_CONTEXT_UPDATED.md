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

### آخرین تغییرات واقعی

`MultiProviderExecutor` برای timeout و cancellation سخت‌گیرانه‌تر شده است:
- `provider_timeout` اختیاری است.
- timeout فقط روی اجرای واقعی provider اعمال می‌شود و انتظار semaphore خارج از timeout است.
- timeout هر candidate را به failure همان provider تبدیل می‌کند و سایر providerها ادامه می‌دهند.
- cancellation خارجی propagate می‌شود و همه taskهای ایجادشده cancel و await می‌شوند تا orphan task باقی نماند.

`RequestWorker` و request lifecycle نیز harden شده‌اند:
- cancellation در queued/running به‌صورت terminal و بدون ادامه execution انجام می‌شود.
- request-level timeout execution را cancel و request را `failed` می‌کند.
- response دیررس نمی‌تواند terminal request را overwrite کند.
- `provider_names` از API/TaskRunner تا ExecutionEngine قابل انتقال است و مسیر single-provider حفظ شده است.
- regressionهای مستقل برای cancellation، timeout، bounded request concurrency، multi-provider forwarding و terminal-state integrity اضافه شده‌اند.

### Validation موجود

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

بنابراین Multi-Provider regression فعلی **17/17 OK** است.

### وضعیت فعلی

- Multi-Provider execution: validated
- Decision/Aggregation و ExecutionEngine integration: validated
- Provider timeout/cancellation cleanup: validated با regression 17/17
- RequestWorker lifecycle hardening: implementation و regression tests در Repository ثبت شده‌اند؛ validation محلی این تغییرات هنوز pending است.
- Phase 7 هنوز complete محسوب نمی‌شود تا evidence واقعی RequestWorker lifecycle ثبت شود.

## Next Step

در محیط محلی Repository، ابتدا تست‌های جدید RequestWorker و سپس regression کامل اجرا شوند:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate

python -m unittest \
  tests/test_request_worker.py \
  tests/test_request_lifecycle.py \
  tests/test_decision_aggregator.py \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py
```

در صورت سبز بودن، validation log و Phase 7 نهایی شوند و CI/status checks نیز بررسی شوند.
