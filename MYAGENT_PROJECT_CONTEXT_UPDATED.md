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

آخرین regression ثبت‌شده پیش از hardening: **14/14 OK**.

### آخرین تغییر واقعی

`MultiProviderExecutor` برای timeout و cancellation سخت‌گیرانه‌تر شد:
- `provider_timeout` اختیاری اضافه شد.
- timeout شامل انتظار semaphore است.
- timeout هر candidate را به failure همان provider تبدیل می‌کند و سایر providerها ادامه می‌دهند.
- cancellation خارجی propagate می‌شود و همه taskهای ایجادشده cancel و await می‌شوند تا orphan task باقی نماند.
- regression testهای timeout/cancellation و validation ورودی timeout اضافه شدند.

این تغییرات در commitهای زیر ثبت شده‌اند:
- `cd770d22ec82da78f3c184bdc6f7e80d39383429` — implementation
- `6f669fb053b4578f67bdd374084145b4e2150102` — tests
- `cde67aec7edc3fba45d7eede9454b43f8e2c8959` — phase documentation
- `f2d1f09b6aa44fd819d2a2c924691af61cf8ec94` — multi-provider contract
- `d93b65f904dfa38a6e5b8e917a5c954f82e98ba8` — project context sync

Validation جدید این hardening هنوز با اجرای واقعی test suite ثبت نشده است؛ بنابراین این مرحله هنوز complete محسوب نمی‌شود.

## Next Step

در محیط محلی Repository اجرا شود:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
python -m unittest \
  tests/test_decision_aggregator.py \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py
```

پس از green شدن regression، interaction بین `ExecutionEngine` و `RequestWorker` برای timeout/cancellation و terminal-state correctness بررسی و harden می‌شود.
