# MYAGENT — Project Architecture & Development State

## هدف و معماری

این پروژه یک Coding Agent شبیه Codex است که Providerهای هوش مصنوعی مبتنی بر WebView را در Agent Core مرکزی قرار می‌دهد و اجرای واقعی عملیات Workspace را فقط به Local Agent واگذار می‌کند.

```text
User → Flutter Desktop UI → WebView Provider UI → Flutter Bridge
→ FastAPI → Agent Core → Local Agent → Workspace
```

اصل امنیتی: هیچ خروجی مدل زبانی بدون `ActionProtocol` و `ActionValidator` نباید اجرا شود.

## قابلیت‌های تکمیل‌شده

- Secure Workspace/FileSystem Manager
- ActionRegistry / ActionExecutor / ActionValidator
- ActionPlanner و Orchestrator
- SemanticAnalyzer / IntentConverter / ActionMapper
- Canonical `ActionProtocol`
- Provider Web architecture برای ChatGPT, Claude, Gemini, Copilot و Perplexity
- Capability Source of Truth و Provider Router
- ChatGPT WebView DOM Response Capture و E2E
- Git Sandbox با عملیات محدود `status`, `diff`, `log`, `branch`
- Shared `RequestStateManager`
- UUID-based Request Identity
- Durable Request Persistence در `data/requests`
- Transition-controlled Request Lifecycle
- Async `RequestWorker`
- Status Polling برای Main Task و Provider API
- Explicit Request Cancellation
- RequestWorker Concurrency Control
- Request Execution Timeout Policy
- Desktop Main Task Cancellation UI
- Request Observability / Metrics پایه
- Request Observability Metrics API
- Metrics API Validation پایه
- Desktop Request Metrics Surface
- Observability Lifecycle Accuracy & Metrics Semantics
- E2E Metrics Accuracy برای Requestهای واقعی API

## Request Lifecycle

```text
created → queued → running → completed
          │          │
          └──────────┴────→ cancelled
                     │
                     └────→ failed
```

وضعیت‌های `completed`, `failed`, `cancelled` terminal هستند.

## RequestWorker Concurrency Control — 2026-09-10

`backend/agent/execution/request_worker.py` اجرای همزمان Requestها را با `asyncio.Semaphore` محدود می‌کند.

- سقف پیش‌فرض اجرای همزمان: `2`
- مقدار سقف از `MYAGENT_MAX_CONCURRENT_REQUESTS` قابل تنظیم است.
- مقدار کمتر از `1` با `ValueError` رد می‌شود.
- Request تا دریافت semaphore در `queued` باقی می‌ماند و فقط پس از دریافت ظرفیت وارد `running` می‌شود.
- Cancellation برای Request منتظر semaphore نیز معتبر است.
- بعد از پایان execution ظرفیت semaphore آزاد می‌شود.
- یک `RequestWorker` مشترک در `AgentContainer` نقطه کنترل concurrency برای Main Task و Provider API است.

اعتبارسنجی Stress:

```text
Stress concurrency: OK
requests=5
max_concurrent_observed=2
```

## Request Execution Timeout Policy — 2026-09-10

`RequestWorker` اکنون برای کل اجرای `ExecutionEngine` محدودیت زمانی دارد و timeout با `asyncio.wait_for` اعمال می‌شود.

- timeout پیش‌فرض: `180` ثانیه.
- مقدار timeout از `MYAGENT_REQUEST_TIMEOUT_SECONDS` قابل تنظیم است.
- مقدار timeout کمتر یا مساوی صفر با `ValueError` رد می‌شود.
- timeout شامل زمان واقعی اجرای `ExecutionEngine` پس از ورود Request به `running` است و انتظار برای semaphore را شامل نمی‌شود.
- در timeout، coroutine اجرای Engine لغو می‌شود و Request به وضعیت terminal `failed` منتقل می‌شود.
- پاسخ timeout شامل `status=failed`، دلیل `Request execution timed out` و مقدار `timeout_seconds` است.
- semantics موجود Cancellation حفظ شده و `CancelledError` همچنان مسیر مستقل cancellation را طی می‌کند.
- semaphore در همه مسیرها با context manager آزاد می‌شود و timeout باعث اشغال دائمی ظرفیت Worker نمی‌شود.

اعتبارسنجی Stress:

```text
Stress timeout: OK
requests=3
terminal_status=failed
timeout_policy=0.1s
```

Commit این مرحله:

```text
c6ff4fca8db50420fbd688e8548a26d7f06cb29f
```

## Desktop Main Task Cancellation UI — 2026-09-10

لایه Flutter برای lifecycle واقعی Main Task به cancellation متصل شد.

- `TaskService.queueTask()` ایجاد Request را بدون polling فوری انجام می‌دهد و Request ID را در اختیار UI قرار می‌دهد.
- `TaskService.cancelTask(requestId)` به endpoint اختصاصی cancellation متصل است.
- `TaskService.waitForCompletion()` وضعیت `cancelled` را به‌عنوان terminal state تشخیص می‌دهد.
- `AgentShell` Request فعال را با `activeRequestId` نگهداری می‌کند.
- هنگام اجرای Task، اجرای Task جدید مسدود می‌شود و UI وضعیت `Running...` را نمایش می‌دهد.
- دکمه `Cancel task` برای Request فعال در UI اضافه شده است.
- cancellation پس از موفقیت، state محلی UI را آزاد می‌کند و نتیجه از backend lifecycle مستقل باقی می‌ماند.
- nullability مربوط به `WorkspaceService.pickFolder()` اصلاح شد تا مسیر انتخاب Workspace فقط پس از دریافت مقدار non-null مصرف شود.
- `flutter analyze` پس از اصلاحات با نتیجه `No issues found!` اجرا شد.

Commit سرویس Task:

```text
66b787e9c5c8d27fee25718045a3c62d1a120f65
```

## Request Observability / Metrics — 2026-09-10

برای ثبت حداقل متریک‌های lifecycle، `backend/agent/core/request_metrics.py` اضافه شد و `RequestWorker` به آن متصل شد.

- `RequestMetrics` یک collector مستقل و thread-safe است.
- زمان شروع واقعی execution پس از ورود Request به `running` ثبت می‌شود.
- در پایان execution، duration ثبت می‌شود.
- شمارنده‌های `total_requests`, `completed_requests`, `failed_requests`, `cancelled_requests`, `queued_requests` و `running_requests` ارائه می‌شوند.
- `average_duration_seconds` از executionهای دارای duration محاسبه می‌شود.
- timeout، failure و cancellation از طریق وضعیت نهایی Request در metrics منعکس می‌شوند.
- متریک‌ها در Worker قرار گرفته‌اند و منطق اصلی ExecutionEngine یا Action execution را تغییر نمی‌دهند.
- collector یک instance مشترک `request_metrics` در سطح process دارد و snapshot/reset ارائه می‌کند.

اعتبارسنجی اولیه:

```text
RequestMetrics validation: OK
```

Commits این مرحله:

```text
75d0508328c5a696ef99fa0fd34d8f54a235c405
3d4f6413c9e88a6753dedba32418787cb308495a
```

## End-to-End Stress Validation — 2026-09-10

اعتبارسنجی Stress مربوط به سه مسیر حیاتی `RequestWorker` انجام شد:

### Concurrency

```text
Stress concurrency: OK
requests=5
max_concurrent_observed=2
```

### Timeout

```text
Stress timeout: OK
requests=3
terminal_status=failed
timeout_policy=0.1s
```

### Cancellation

```text
Stress cancellation: OK
running_request=cancelled
queued_request=cancelled
```

نتیجه: مرحله `End-to-End Stress Validation` برای مسیرهای اصلی concurrency، timeout و cancellation با موفقیت تکمیل شد.

## Request Observability Integration / Metrics API — 2026-09-10

متریک‌های lifecycle از collector داخلی به API رسمی FastAPI متصل شدند.

- فایل `backend/api/metrics.py` اضافه شد.
- endpoint `GET /api/v1/metrics/requests` یک snapshot از `request_metrics` مشترک process را برمی‌گرداند.
- پاسخ API شامل `success=true` و شیء `metrics` است.
- این API فقط read-only است و state یا lifecycle Requestها را تغییر نمی‌دهد.
- Router جدید در `backend/main.py` ثبت شد.
- API مستقیماً از collector موجود استفاده می‌کند و collector یا Worker جدیدی ایجاد نمی‌کند.

Commits این مرحله:

```text
721647546e183a20f8ecf7b13702af82b19f337b
ce5a36fadd78fc30d1f68f93fe0d4f4dd6575755
```

## Metrics API Validation — 2026-09-10

Endpoint متریک‌ها روی Backend در حال اجرا به‌صورت مستقیم اعتبارسنجی شد.

دستور اجراشده:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
curl -s http://127.0.0.1:8765/api/v1/metrics/requests
```

نتیجه:

```text
{"success":true,"metrics":{"total_requests":0,"completed_requests":0,"failed_requests":0,"cancelled_requests":0,"queued_requests":0,"running_requests":0,"average_duration_seconds":0.0}}
```

نتیجه اعتبارسنجی: endpoint با موفقیت در دسترس است، پاسخ ساختاری صحیح دارد و collector خالی را بدون خطا snapshot می‌کند.

## Desktop Observability Surface — 2026-09-10

سطح مشاهده‌پذیری متریک‌های Request به Desktop متصل شد.

- `desktop/lib/services/metrics_service.dart` به endpoint رسمی `GET /api/v1/metrics/requests` متصل شد.
- `desktop/lib/screens/task_execution_viewer.dart` به‌صورت read-only متریک‌های lifecycle را در کنار جزئیات execution نمایش می‌دهد.
- متریک‌های نمایش‌داده‌شده شامل Total، Completed، Failed، Cancelled، Running و Average duration هستند.
- Refresh متریک‌ها از همان execution viewer انجام می‌شود و state Backend تغییر نمی‌کند.
- `TaskExecutionViewer` هنگام نبودن task از دسترسی ناامن به `task!` جلوگیری می‌کند و از `task` یا `execution` به‌صورت ایمن source می‌گیرد.

Commits این مرحله:

```text
36f9c24d16759693aa2c49a7965c561e60957544
b625199913490dabcbaf82d2bf079444ba16df7c
```

Validation:

```bash
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
```

نتیجه: `No issues found!`

## Observability Lifecycle Accuracy & Metrics Semantics — 2026-09-11

semantics متریک‌ها برای هم‌ترازی دقیق با lifecycle واقعی Request اصلاح و اعتبارسنجی شد.

- `RequestMetrics.request_created()` اکنون `total_requests` را در لحظه ایجاد Request افزایش می‌دهد.
- شمارنده‌های status بر اساس transitionهای واقعی lifecycle مدیریت می‌شوند.
- `RequestStateManager.create()` و `update_status()` متریک مشترک را به‌صورت مستقیم به lifecycle متصل می‌کنند.
- `request_finished()` فقط duration execution را ثبت می‌کند و دیگر terminal counter را دوباره افزایش نمی‌دهد.
- duration فقط از زمان شروع واقعی execution محاسبه می‌شود؛ Requestهایی که قبل از execution terminate می‌شوند duration مصنوعی دریافت نمی‌کنند.
- Requestهای queued/cancelled بدون execution نیز در شمارنده‌های lifecycle منعکس می‌شوند.

Commits:

```text
2f824b2a30bc976a90cf2e1dfe511e0f4d58d12b
80fa4969153824d4d51a4bf29e3d1fce300c2ee3
7ed75387bf3df68d7a9b385452b857844f40c97e
```

Validation:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
python -m unittest tests.test_request_metrics_lifecycle -v
```

نتیجه:

```text
Ran 3 tests
OK
```

و discovery همان تست نیز با نتیجه `Ran 3 tests ... OK` اجرا شد.

## E2E Metrics Accuracy — 2026-09-11

اعتبارسنجی lifecycle metrics با API واقعی Backend انجام شد.

ابتدا snapshot اولیه:

```text
{"total_requests":0,"completed_requests":0,"failed_requests":0,"cancelled_requests":0,"queued_requests":0,"running_requests":0,"average_duration_seconds":0.0}
```

یک Request واقعی Provider نیز ایجاد شد و به دلیل نبود Provider متصل، مطابق lifecycle واقعی به `failed` رسید:

```text
status=no_provider_available
route.provider=null
reason=No connected provider available
```

Snapshot پس از آن:

```text
{"total_requests":1,"completed_requests":0,"failed_requests":1,"cancelled_requests":0,"queued_requests":0,"running_requests":0,"average_duration_seconds":0.000695}
```

این نتیجه تأیید کرد که Request واقعی ایجادشده، failure lifecycle و duration execution در Metrics API منعکس می‌شوند.

سپس یک Request واقعی Local برای مسیر موفق ایجاد شد:

```text
یک فایل به نام metrics_e2e_test.txt بساز و داخل آن METRICS_E2E_LOCAL_OK بنویس
```

Snapshot قبل از آن:

```text
{"total_requests":1,"completed_requests":0,"failed_requests":1,"cancelled_requests":0,"queued_requests":0,"running_requests":0,"average_duration_seconds":0.000695}
```

Snapshot پس از اجرای موفق Local Task:

```text
{"total_requests":2,"completed_requests":1,"failed_requests":1,"cancelled_requests":0,"queued_requests":0,"running_requests":0,"average_duration_seconds":0.0013815}
```

نتیجه قطعی: `total_requests` از 1 به 2 و `completed_requests` از 0 به 1 افزایش یافت و `failed_requests=1` قبلی بدون تغییر باقی ماند؛ بنابراین Metrics API با lifecycle واقعی Requestهای failed و completed هم‌تراز است.

## E2Eهای ثبت‌شده

ChatGPT WebView:

```text
WEBVIEW_CAPTURE_OK_FINAL
```

Main Task lifecycle:

```text
MAIN_TASK_LIFECYCLE_RETEST_OK
queued → completed
```

Desktop static validation:

```text
flutter analyze
No issues found!
```

Request Metrics validation:

```text
RequestMetrics validation: OK
```

End-to-End Stress Validation:

```text
Stress concurrency: OK
Stress timeout: OK
Stress cancellation: OK
```

Metrics API validation:

```text
GET /api/v1/metrics/requests
success=true
```

Metrics E2E Accuracy:

```text
failed Request → failed_requests +1
successful Local Request → completed_requests +1
total_requests → +1 per created Request
```

## وضعیت فعلی

Backend دارای State مرکزی و durable، Worker مشترک، lifecycle کنترل‌شده، cancellation، concurrency limit، timeout policy، metrics lifecycle-accurate و API read-only برای metrics است و Desktop نیز کنترل cancellation و مشاهده متریک‌های Request را در execution viewer دارد:

```text
FastAPI
  ├── /api/v1/task
  ├── /api/v1/providers
  └── /api/v1/metrics/requests
       ↓
Shared RequestStateManager ↔ RequestStore
  ↓
Shared RequestWorker
  ├── asyncio.Semaphore(max=2)
  ├── asyncio.Task per request
  ├── asyncio.wait_for(timeout=180s)
  └── RequestMetrics
  ↓
Agent Core
  ↓
Provider WebView / Local Agent
  ↓
Flutter Desktop
  ├── queueTask()
  ├── waitForCompletion()
  ├── cancelTask()
  └── TaskExecutionViewer → Request Metrics
```

## مرحله بعدی

```text
Request History / Observability Hardening
```

## محیط اجرا

Backend:

```text
/Users/milad/Documents/Develop/myagent/backend
```

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
uvicorn main:app --reload --port 8765
```

Flutter:

```text
/Users/milad/Documents/Develop/myagent/desktop
```

```bash
cd /Users/milad/Documents/Develop/myagent/desktop
flutter run -d macos
```

Workspace تست:

```text
/Users/milad/Documents/Develop/test
```