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
- Request History / Observability Hardening
- Desktop Request History Integration
- Desktop Request History Error/Empty/Pagination Hardening
- Provider Response Contract Validation و Command Normalization
- Command Execution Security Hardening
- Provider Execution Integration Validation
- Provider Action Boundary Fail-Closed Hardening
- Provider Action Pipeline Regression Validation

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
{\"success\":true,\"metrics\":{\"total_requests\":0,\"completed_requests\":0,\"failed_requests\":0,\"cancelled_requests\":0,\"queued_requests\":0,\"running_requests\":0,\"average_duration_seconds\":0.0}}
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

Baseline:

```text
{\"total_requests\":1,\"completed_requests\":0,\"failed_requests\":1,\"cancelled_requests\":0,\"queued_requests\":0,\"running_requests\":0,\"average_duration_seconds\":0.000695}
```

یک Main Task واقعی بدون Provider متصل ایجاد شد و به‌درستی با `failed` خاتمه یافت؛ این failure ناشی از نبود Provider متصل بود و correctness metrics را تأیید کرد.

سپس یک Local Task واقعی اجرا شد:

```text
یک فایل به نام metrics_e2e_test.txt بساز و داخل آن METRICS_E2E_LOCAL_OK بنویس
```

Request با موفقیت `completed` شد.

Metrics نهایی:

```text
{\"total_requests\":2,\"completed_requests\":1,\"failed_requests\":1,\"cancelled_requests\":0,\"queued_requests\":0,\"running_requests\":0,\"average_duration_seconds\":0.0013815}
```

نتیجه: افزایش `total_requests`، ثبت failure و ثبت completion مطابق lifecycle واقعی تأیید شد.

## Request History / Observability Hardening — 2026-09-11

History Requestها از state پایدار Requestها استخراج و از وابستگی به task list موقت جدا شد.

- `RequestStateManager.list_requests()` برای ارائه History مرکزی اضافه شد.
- History با ترتیب جدیدترین Request به قدیمی‌ترین Request ارائه می‌شود.
- فیلتر `status` پشتیبانی می‌شود.
- `limit` و `offset` برای pagination محدود و قابل‌کنترل اضافه شده‌اند.
- پارامترهای query نامعتبر reject می‌شوند.
- `TaskRunner.get_history()` از `RequestStateManager` استفاده می‌کند و منبع History واحد با lifecycle/persistence دارد.
- `GET /api/v1/task` اکنون History واقعی Requestها را با `id`, `task`, `status`, `message`, `created_at`, `updated_at` ارائه می‌کند.
- Persistence موجود در `RequestStore` حفظ شده و History پس از restart از state پایدار قابل بازیابی است.

Commits:

```text
d4a43999038539ab14147117b5f28c2a5b95ba49
852aee025ff4bea7b245241266b3e6951e7d9300
7567dff99f065dbff41cf2813b6573bf58c0ed7c
c314e3359502a96804f058f737c0cd8560789a53
```

Validation:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate

python -m py_compile \\
  agent/core/request_state.py \\
  agent/task_runner.py \\
  api/task.py

python -m unittest tests.test_request_history_hardening -v
```

نتیجه:

```text
Ran 4 tests
OK
```

API واقعی نیز اعتبارسنجی شد:

```text
GET /api/v1/task?limit=5
→ count=2
→ newest completed request first
→ older failed request second

GET /api/v1/task?status=completed&limit=5
→ count=1
→ only completed request returned
```

نتیجه: مرحله `Request History / Observability Hardening` با موفقیت تکمیل شد و History، filtering و pagination در سطح تست واحد و API واقعی تأیید شدند.

## Desktop Request History Integration — 2026-09-11

Request History از Backend به Desktop متصل شد.

- `desktop/lib/services/task_service.dart` متد `getTasks()` را به `GET /api/v1/task` با `status`, `limit` و `offset` متصل می‌کند.
- `desktop/lib/screens/task_history_viewer.dart` برای نمایش History واقعی Requestها اضافه شد.
- History در وضعیت‌های `completed`, `failed`, `cancelled`, `running` و `queued` نمایش داده می‌شود.
- Refresh و pagination با `offset/limit` پشتیبانی می‌شوند.
- History از state واقعی Backend مصرف می‌شود و lifecycle را در Desktop تغییر نمی‌دهد.
- History Viewer از داخل Execution Viewer قابل دسترسی است.

Commits:

```text
202e6b17ad0ffee81bbecd51d8883165eefe1ea0
7aa06df742399f3279906d14679454e729c35d7f
f8968f61dfc20e5a9b0e5819cff89c65f2f2c9b4
```

Validation:

```bash
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
```

نتیجه اولیه پس از Integration دو lint از نوع `info` درباره `unnecessary_underscores` داشت.

## Desktop Request History Error/Empty/Pagination Hardening — 2026-09-11

لایه History برای تفکیک failure واقعی از History خالی و مدیریت بهتر pagination سخت‌سازی شد.

- `TaskService` نتیجه History را به قرارداد ساختاریافته‌تری تبدیل کرد تا `success`, `count`, `offset`, `limit` و خطا قابل تشخیص باشند.
- خطای network/API دیگر به‌عنوان Empty History تفسیر نمی‌شود.
- `TaskHistoryViewer` دارای Error State و Retry است.
- Empty State از Error State جدا شده است.
- pagination بر اساس نتیجه واقعی backend مدیریت می‌شود.
- نمایش statusهای `running` و `queued` با وضعیت‌های مجزا انجام می‌شود.
- دو lint `unnecessary_underscores` در `task_history_viewer.dart` اصلاح شدند.

Commits:

```text
1b317efbb83c4f07c0ddd8b49d55147291d59a3d
fc97fcadfee0007387748ce45e3827b1ed92f0a4
ea712c4d17faecb035f80a8185063b5d68db08ee
```

Validation نهایی:

```bash
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
```

نتیجه:

```text
No issues found! (ran in 1.0s)
```

API واقعی History نیز با موفقیت پاسخ داده و دو Request موجود را بر اساس `created_at` از جدیدترین به قدیمی‌ترین برگردانده است:

```text
completed → Local Task
failed    → Provider Task
```

نتیجه: مرحله Desktop Request History از نظر سرویس، UI، Error/Empty State، pagination و static analysis با موفقیت تکمیل شد.

## Provider Response Contract Validation & Command Normalization — 2026-09-11

قرارداد خروجی Provider در مسیر Semantic Layer تا ActionProtocol با تست اختصاصی اعتبارسنجی شد و یک ناسازگاری در normalization دستورات shell اصلاح شد.

- فایل `backend/tests/test_provider_response_contract.py` اضافه شد و قرارداد response pipeline را برای structured action، ProviderAction alias، command text، explanation-only و unknown action پوشش می‌دهد.
- Structured actionها از طریق `ActionProtocol` به action canonical تبدیل می‌شوند؛ برای نمونه `write` به `write_file` و aliasهای پارامتری `filename/body` به `path/content` تبدیل می‌شوند.
- `ProviderAction` نیز از همان مسیر canonicalization عبور می‌کند.
- command text با الگوی shell prompt مانند `$ python ...` باید بدون prefix `$ ` به action canonical `command` تبدیل شود.
- explanation-only response بدون action باقی می‌ماند و `requires_execution=False` حفظ می‌شود.
- unknown action در Semantic/Protocol pipeline باقی می‌ماند اما `ActionExecutor` آن را قبل از execution با خطای `Action not found` رد می‌کند.
- ریشه bug در `SemanticAnalyzer._extract_command()` بود؛ parser قبلاً `$ ` را حذف می‌کرد اما مسیر semantic متن خام را دوباره به command تبدیل می‌کرد و prefix را برمی‌گرداند.
- `backend/agent/semantic/analyzer.py` اکنون قبل از بازگرداندن command، prefix `$ ` را به‌صورت deterministic حذف می‌کند.

Commits:

```text
3cd3387cba2229ad83a5458ae7468b8b8d1b2b25
1959f07e8878b01a9597f4e57f162d21f6e2c415
```

Validation: 

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate

python - <<'PY'
from agent.response.pipeline import ResponsePipeline

pipeline = ResponsePipeline()

text = "$ python -m unittest tests.test_provider_response_contract"

print("EXTRACTED:", pipeline.parser._extract_commands(text))
print("SEMANTIC:", pipeline.semantic_analyzer._extract_command(text))
print("PROCESSED:", pipeline.process({"response": text})["actions"])
PY

python -m unittest tests.test_provider_response_contract -v
```

نتیجه بررسی مستقیم pipeline:

```text
EXTRACTED: ['python -m unittest tests.test_provider_response_contract']
SEMANTIC: python -m unittest tests.test_provider_response_contract
PROCESSED: [ActionRequest(name='command', parameters={'command': 'python -m unittest tests.test_provider_response_contract'})]
```

نتیجه تست:

```text
Ran 5 tests in 0.000s
OK
```

نتیجه: قرارداد Provider Response و مسیر normalization دستورات با موفقیت اعتبارسنجی شد و shell prompt اضافی دیگر وارد `ActionRequest.command` نمی‌شود.

## Command Execution Security Hardening — 2026-09-11

مسیر اجرای command برای رعایت کامل‌تر Workspace Boundary و جلوگیری از commandهای destructive سخت‌سازی شد.

- `backend/agent/command_executor.py` گزینه‌های destructive مربوط به `find` شامل `-delete`, `-ok` و `-okdir` را مسدود می‌کند و `-exec`/`-execdir` همچنان blocked هستند.
- اعتبارسنجی argumentهای command از allowlist خود command جدا شده و Workspace Boundary را در runtime بررسی می‌کند.
- مسیرهای absolute و parent traversal که از Workspace خارج می‌شوند reject می‌شوند.
- symlink escape نیز با resolve کردن مسیر واقعی reject می‌شود.
- `ActionValidator` اکنون argumentهای command را با Workspace فعال validate می‌کند و در صورت نبود Workspace، command execution را متوقف می‌کند.
- `shell=False` و اجرای command به‌صورت argument list حفظ شده‌اند.
- فایل `backend/tests/test_command_security.py` regressionهای امنیتی برای `find -delete`, `find -execdir`, `find -ok`, absolute path، parent traversal، symlink escape و مسیرهای مجاز اضافه می‌کند.

Commits:

```text
e717b9ed28414ca62b1f0f68b2be6c824120916c
941a7de16d87a130062b917c8c103f481d7746e1
4cdc51fcf5ce706eec59567215a8dc3fabea0b05
```

Validation واقعی:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
python -m unittest tests.test_command_executor tests.test_command_security
```

نتیجه:

```text
...............
----------------------------------------------------------------------
Ran 15 tests in 0.007s

OK
```

نتیجه: مرحله `Command Execution Security Hardening` با موفقیت تکمیل و regressionهای command execution و Workspace Boundary تأیید شدند.

## Provider Execution Integration Validation — 2026-09-11

مسیر واقعی اجرای action برگرفته از خروجی Provider تا Workspace با یک integration test اختصاصی اعتبارسنجی شد.

- فایل `backend/tests/test_provider_execution_integration.py` اضافه شد.
- Provider فیک از طریق `ProviderBridge` وارد `ExecutionEngine` می‌شود و خروجی آن به مسیر canonical `ResponsePipeline` / Semantic Layer / `ActionProtocol` می‌رسد.
- `create` با alias پارامتری `file` به `create_file` canonical تبدیل و سپس از `ActionExecutor` عبور می‌کند.
- تست موفقیت ایجاد واقعی فایل در یک Workspace موقت را بررسی می‌کند و ثابت می‌کند عملیات Workspace توسط Local Agent انجام می‌شود، نه مستقیماً توسط Provider.
- یک تست امنیتی نیز `find . -delete` را از مسیر Provider تا execution بررسی می‌کند و rejection آن قبل از تغییر Workspace را تأیید می‌کند.
- fixture تست با قرارداد واقعی `ContextTracker` و ثبت Actionهای موردنیاز هم‌تراز شد؛ خطاهای اولیه ناشی از fixture ناقص و Registry ناقص تست بودند و در کد production تغییری ایجاد نکردند.

Commitهای تست:

```text
b0daab38c81c8deaf052c0d56cf491f49e5f61a6
f5f119375723fff827a1fb9d48f2192f9641099a
f5d2e805e138a3101d37f068b1db512a5aba9560
```

Validation واقعی:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
python -m unittest tests.test_provider_execution_integration tests.test_provider_response_contract -v
```

نتیجه:

```text
Ran 7 tests in 0.004s
OK
```

نتیجه: مرحله `Provider Execution Integration Validation` با موفقیت تکمیل شد. مسیر Provider → ResponsePipeline/Semantic Layer → ActionProtocol → ActionValidator/ActionExecutor → Workspace و rejection امنیتی command به‌صورت integration test تأیید شدند.

## Provider Action Boundary Fail-Closed Hardening — 2026-09-11

مرز امنیتی Provider → Local Agent برای جلوگیری از عبور silent malformed actionها سخت‌سازی شد.

- `backend/agent/actions/protocol.py` متد `ActionProtocol.normalize_many_strict(values)` اضافه شد.
- در حالت strict، ورودی غیر-list با `ValueError("Actions must be a list")` رد می‌شود.
- هر action که قابل normalize نباشد با `ValueError("Invalid action at index {index}")` رد می‌شود؛ action نامعتبر silently حذف نمی‌شود.
- valid actionها همچنان canonicalize و deduplicate می‌شوند.
- رفتار legacy `normalize_many()` بدون تغییر باقی مانده تا قراردادهای موجود شکسته نشود.
- `backend/agent/execution/provider_bridge.py` خروجی `pipeline_result["actions"]` را پیش از تبدیل به action dict از `normalize_many_strict()` عبور می‌دهد.
- malformed provider response باعث شکست Provider result با `success=False` و `actions=[]` می‌شود و وارد execution pipeline نمی‌شود.
- این تغییر fail-closed بودن مرز Provider را تثبیت می‌کند و تضمین می‌کند actionهای malformed با حذف بی‌صدا به execution راه پیدا نکنند.

Commits:

```text
024a530db5f5c2ccd3eec5484c61ded6182cadf3
9a3b5d2c074b1203935489a560378c9f56f3e3a5
57ee8fe6653e5a139e1f7eb255bc1876baf2e792
```

Validation واقعی:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate

python -m unittest tests.test_action_protocol -v
python -m unittest tests.test_action_pipeline -v
python -m unittest tests.test_actions -v
```

نتیجه:

```text
test_action_protocol: Ran 7 tests — OK
test_action_pipeline: Ran 8 tests — OK
test_actions: Ran 20 tests — OK
```

مجموعاً 35 تست مربوط به Protocol، Pipeline و Action execution/validation با موفقیت اجرا شدند.

نتیجه: مرحله `Provider Action Boundary Fail-Closed Hardening` با موفقیت تکمیل شد و malformed/non-list provider actions، canonicalization، deduplication، validation و execution boundary به‌صورت regression تست شدند.

## وضعیت فعلی — 2026-09-11

مسیر Request Lifecycle اکنون دارای identity پایدار، persistence، transition control، cancellation، concurrency control، timeout، metrics، API metrics و History hardened است.

در Desktop نیز Request History به API متصل شده و Error/Empty/Pagination hardening آن با `flutter analyze` موفق اعتبارسنجی شده است.

Provider Response Contract با تست اختصاصی پوشش داده شده، command normalization اصلاح شده و مسیر Provider تا Workspace با integration test واقعی برای action execution و security rejection پوشش داده شده است.

Command Execution علاوه بر allowlist و `shell=False`، نسبت به destructive `find` options و خروج از Workspace در argumentهای filesystem-sensitive نیز سخت‌گیری می‌کند و regressionهای امنیتی آن با ۱۵ تست موفق اعتبارسنجی شده‌اند.

مرز Provider → Local Agent اکنون در برابر malformed action نیز fail-closed است؛ actionهای malformed یا non-list در ProviderBridge قبل از execution رد می‌شوند و silent dropping دیگر در این boundary رخ نمی‌دهد.

وضعیت Provider Web همچنان وابسته به اتصال واقعی WebView Provider است؛ WebView capture برای ChatGPT قبلاً E2E شده، اما E2E کامل Provider-to-Workspace با Provider واقعی هنوز باید با اتصال واقعی Provider اجرا شود.

## مرحله بعد

مرحله بعدی باید روی **E2E واقعی Provider Web → Flutter Bridge → FastAPI → Agent Core → Local Agent → Workspace** متمرکز شود؛ ابتدا با یک Provider واقعی و یک action کم‌ریسک مانند `create_file` یا `write_file`، سپس بررسی response/action persistence و failure handling. اصل اجباری همچنان این است که هیچ خروجی LLM مستقیماً اجرا نشود و تمام actionها از `ActionProtocol` و `ActionValidator` عبور کنند.
