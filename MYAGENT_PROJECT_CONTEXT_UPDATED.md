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

**Phase 8 — Production Hardening: In Progress**

### Phase 7 Final Status

Phase 7 — Multi-Provider Lifecycle Hardening با validation واقعی کامل شد:
- Request cancellation و queued cancellation
- Request-level timeout و cleanup
- Terminal-state integrity
- Request و provider bounded concurrency
- Multi-provider execution و forwarding
- Decision/Aggregation integration
- جلوگیری از orphan/duplicate execution

Validation:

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

### Phase 8 — Current Slice
اولین slice عملیاتی Phase 8، ایجاد baseline CI برای backend است:
- `.github/workflows/backend-ci.yml` اضافه شده است.
- CI روی push به `main` و pull request اجرا می‌شود.
- Python 3.12 و `backend/requirements.txt` استفاده می‌شود.
- `compileall` برای backend اجرا می‌شود.
- کل backend unit tests با `unittest discover` اجرا می‌شوند.

Implementation commit:
- `21db3b4617ef856e56d9c544da14a7970b3f6ac5` — `ci: add backend GitHub Actions validation`

در زمان آخرین inspect، GitHub هنوز workflow run مربوط به این commit را گزارش نکرده بود؛ بنابراین CI هنوز validated محسوب نمی‌شود.

### Phase 8 Planned Follow-ups
پس از سبز شدن CI baseline:
1. broader integration/E2E coverage
2. failure injection و resilience validation
3. performance/resource limits و stress validation
4. release readiness

هر slice باید قبل از slice بعدی با evidence واقعی بسته و docs آن sync شود.
