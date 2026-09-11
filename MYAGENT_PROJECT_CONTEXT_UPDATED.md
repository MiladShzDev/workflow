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

## وضعیت فعلی

**Phase 7 — Multi-Provider Lifecycle Hardening: Complete**

### تغییرات واقعی Phase 7

`MultiProviderExecutor` برای timeout و cancellation سخت‌گیرانه‌تر شده است:
- `provider_timeout` اختیاری است.
- timeout فقط روی اجرای واقعی provider اعمال می‌شود و انتظار semaphore خارج از timeout است.
- timeout هر candidate را به failure همان provider تبدیل می‌کند و سایر providerها ادامه می‌دهند.
- cancellation خارجی propagate می‌شود و taskهای ایجادشده cancel و await می‌شوند تا orphan task باقی نماند.

`RequestWorker` و request lifecycle نیز harden شده‌اند:
- cancellation در queued/running به‌صورت terminal و بدون ادامه execution انجام می‌شود.
- request-level timeout execution را cancel و request را `failed` می‌کند.
- response دیررس نمی‌تواند terminal request را overwrite کند.
- `provider_names` از API/TaskRunner تا ExecutionEngine قابل انتقال است و مسیر single-provider حفظ شده است.
- regressionهای مستقل برای cancellation، timeout، bounded request concurrency، multi-provider forwarding و terminal-state integrity اضافه شده‌اند.

### Validation Evidence

Regression کامل lifecycle + multi-provider در محیط محلی کاربر با موفقیت اجرا شد:

```text
python -m unittest \
  tests/test_request_worker.py \
  tests/test_request_lifecycle.py \
  tests/test_decision_aggregator.py \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py

.........................
----------------------------------------------------------------------
Ran 25 tests in 0.398s

OK
```

نتیجه: **25/25 OK**.

### Phase 7 Final Status

- Request cancellation: validated
- Queued cancellation: validated
- Request-level timeout: validated
- Terminal-state correctness: validated
- Task/resource cleanup: validated
- Request bounded concurrency: validated
- Provider bounded concurrency interaction: validated
- Multi-provider execution: validated
- Decision/Aggregation integration: validated
- Phase 7 exit criteria: **met**

### Documentation / Validation Commits

- `5a196d9716ad1404c08265b34e577969a55c619e` — close Phase 7 current-phase status
- `4a98166bdd25c39b127e569d1e96ab0fd1982a40` — record Phase 7 validation evidence
- `5bb1f5c0063e8ef674aa44d21194b041885eb6f` — finalize canonical project context

### Next Step

Phase 8 باید با Inspect واقعی Repository، documentation و قراردادهای موجود آغاز شود. قبل از هر implementation جدید، scope و impact مشخص و validation plan تعریف شود.
