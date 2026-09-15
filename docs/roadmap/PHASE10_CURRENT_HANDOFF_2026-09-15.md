# MYAGENT — Phase 10 Current Handoff

تاریخ: 2026-09-15

## هدف این فایل

این فایل handoff رسمی برای شروع ادامه پروژه در یک Chat جدید است. Source of truth همچنان Repository، `docs/00_PROJECT_CONTEXT.md`، قراردادهای `docs/protocols/` و کد/تست واقعی هستند.

## وضعیت کلی

**Phase 10 — Desktop Task History & Execution Detail Integration** همچنان Phase جاری است.

بخش‌های زیر تا این نقطه با evidence واقعی پیاده‌سازی و validated شده‌اند:

- Task History → Execution Detail integration
- First-class Desktop Task History navigation
- Navigation integration validation
- Detail failure semantics hardening
- TaskExecutionViewer lifecycle hardening
- TaskExecutionViewer cancellation / refresh / stale-response hardening
- AgentShell stale Recent Task selection hardening
- TaskHistoryViewer stale selection hardening
- TaskHistoryViewer History-context selection race hardening
- RequestStore atomic persistence and directory durability
- RequestState response-state fail-closed behavior
- ProviderBridge status contract hardening
- WorkspaceService / Workspace Explorer contract hardening and consolidation
- Task API `provider_names` input boundary hardening
- Desktop task-submission rejection hardening
- ProviderService contract/parsing hardening
- ProviderService polling lifecycle hardening
- ProviderService application-level rejection hardening
- ProviderService request-identity hardening
- AIWebViewManager provider lifecycle hardening
- AIWebView / bridge registration ownership refactor
- TaskService request-identity and history hardening
- Event API input boundary hardening
- Event WebSocket request-id boundary hardening
- EventManager global-listener failure isolation
- EventManager subscription lifecycle hardening
- EventManager global-listener lifecycle hardening
- EventManager publish input boundary hardening
- Request lifecycle cancellation boundary hardening
- RequestWorker task-creation failure boundary hardening
- RequestWorker cancellation regression correction

## Latest validated RequestWorker work

### 1. Task creation failure boundary

Production commit:
`fd71df97612fd8224b7540b11a2867f3c830cae0`

Test commit:
`9398f09c7b8436cfe811cbb10f16dc2f24aa8c5e`

Contract:
اگر `asyncio.create_task()` پس از transition به `queued` شکست بخورد، request نباید orphan بماند. باید به `failed` برسد، failure response داشته باشد و task فعال در worker باقی نماند.

Validation:
- focused RequestWorker/Lifecycle suite: **19/19 PASS**
- compileall: **PASS**
- full backend: **303/303 PASS**

Validation record:
`docs/history/PHASE10_REQUEST_WORKER_TASK_CREATION_FAILURE_2026-09-15.md`

### 2. RequestWorker cancellation regression correction

یک تغییر آزمایشی برای تفکیک cancellation در `queued` و `running` باعث conflict با reliability contract موجود شد. Repository evidence نشان داد cleanup از طریق `ExecutionEngine.cancel(request_id)` حتی برای cancellation قبل از شروع execution نیز بخشی از قرارداد موجود است؛ در عین حال `execute()` نباید برای queued cancellation شروع شود.

Production contract تغییر نکرد.

Regression test expectation اصلاح شد.

Correction commit:
`fa174880b8c4cb0ccc018de5cf88aa18f2f1b251`

Validation:
- focused RequestWorker/Lifecycle suite: **18/18 PASS**
- compileall: **PASS**
- full backend: **302/302 PASS**

Validation record:
`docs/history/PHASE10_REQUESTWORKER_CANCELLATION_REGRESSION_CORRECTION_2026-09-15.md`

## قرارداد نهایی cancellation در RequestWorker

### queued cancellation

```text
queued
  └─ cancel
      ├─ execution engine execute() شروع نمی‌شود
      ├─ request state → cancelled
      ├─ worker task لغو می‌شود
      └─ engine.cancel(request_id) برای cleanup lifecycle فراخوانی می‌شود
```

### running cancellation

```text
running
  └─ cancel
      ├─ request state → cancelled
      ├─ worker task لغو می‌شود
      └─ engine.cancel(request_id) فراخوانی می‌شود
```

این distinction باید در ادامه حفظ شود: «engine cancellation» با «execution شروع شدن» یکی نیست.

## آخرین validation baseline

آخرین validation کامل backend که کاربر محلی اجرا کرده:

```text
python -m unittest \
  tests/test_request_lifecycle.py \
  tests/test_request_worker.py \
  tests/test_request_worker_reliability.py \
  tests/test_request_worker_engine_failure.py \
  tests/test_request_worker_recovery_boundary.py

Ran 18 tests in 1.393s
OK
```

```text
python -m compileall -q agent api core main.py
```

```text
python -m unittest discover -s tests -p 'test_*.py'

Ran 302 tests in 1.710s
OK
```

بنابراین backend فعلی در این نقطه **validated baseline = 302/302** است.

## Current next action

بعد از ثبت این handoff، نباید Slice جدید از روی حدس ساخته شود.

قدم بعدی باید از repository evidence استخراج شود:

1. `docs/protocols/ACTION_PROTOCOL.md`
2. execution boundary فعلی:
   `LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace`
3. `backend/agent/execution/`
4. `backend/agent/actions/`
5. focused tests موجود برای ActionProtocol / ActionValidator / ActionExecutor / ExecutionEngine
6. سپس یک gap مشخص و قابل regression-test شناسایی شود.

هدف: یک تغییر کوچک، contract-driven و evidence-backed؛ بدون ایجاد lifecycle state یا protocol جدید مگر اینکه قرارداد repository واقعاً آن را الزام کند.

## Rules for the next chat

- فقط بر اساس Repository/Context/Protocol/Tests تصمیم بگیر.
- validation را تا دریافت خروجی local کاربر PASS اعلام نکن.
- بعد از هر slice validated، یک `docs/history/...` record با SHA واقعی production/test و evidence دقیق ایجاد کن.
- تغییرات architecture/protocol/lifecycle/security/execution boundary باید مستند contract/ADR متناظر داشته باشند.
- unrelated local changes کاربر را commit نکن.
- canonical execution boundary را تغییر نده مگر repository evidence و contract آن را الزام کند.
- از ایجاد Slice 10.3 صرفاً به‌عنوان نام فرضی خودداری کن؛ requirement واقعی را از کد/contract استخراج کن.
