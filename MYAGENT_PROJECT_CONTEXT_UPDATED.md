# MYAGENT — Project Architecture & Development State

## هدف و معماری

این پروژه یک Coding Agent شبیه Codex است که Providerهای هوش مصنوعی مبتنی بر WebView را در Agent Core مرکزی قرار می‌دهد و اجرای واقعی عملیات Workspace را فقط به Local Agent واگذار می‌کند.

```text
User → Flutter Desktop UI → WebView Provider UI → Flutter Bridge
→ FastAPI → Agent Core → Local Agent → Workspace
```

اصل امنیتی: هیچ خروجی مدل زبانی بدون عبور از مسیر زیر نباید اجرا شود:

```text
LLM Output
→ Semantic Layer
→ ActionProtocol
→ ActionValidator
→ ActionExecutor
→ Workspace
```

Provider فقط reasoning/planning/coding/research/analysis/decision/response generation انجام می‌دهد و مستقیماً filesystem/workspace را تغییر نمی‌دهد.

## اجزای معماری

### Agent Core

- Task Intake
- Task Classification
- Planning
- Provider Routing
- Multi-Provider Execution
- Response Parsing
- Action Extraction
- Decision/Aggregation

### Local Agent

- ActionPlanner
- ActionExecutor
- ActionRegistry
- FileSystemManager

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
- Metrics API Validation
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
- Semantic file-content extraction hardening
- Real Provider Web → Flutter Bridge → FastAPI → Agent Core → Local Agent → Workspace E2E
- Desktop UI lifecycle overflow hardening
- Desktop ListTile Material isolation hardening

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

Validation:

```text
Stress concurrency: OK
requests=5
max_concurrent_observed=2
```

## Request Execution Timeout Policy — 2026-09-10

`RequestWorker` برای کل اجرای `ExecutionEngine` محدودیت زمانی دارد و timeout با `asyncio.wait_for` اعمال می‌شود.

- timeout پیش‌فرض: `180` ثانیه.
- مقدار timeout از `MYAGENT_REQUEST_TIMEOUT_SECONDS` قابل تنظیم است.
- مقدار timeout کمتر یا مساوی صفر با `ValueError` رد می‌شود.
- timeout شامل execution واقعی پس از ورود Request به `running` است و انتظار برای semaphore را شامل نمی‌شود.
- timeout باعث انتقال Request به `failed` می‌شود و پاسخ شامل `Request execution timed out` و `timeout_seconds` است.
- semantics موجود Cancellation حفظ شده و `CancelledError` مسیر مستقل خود را دارد.
- semaphore در همه مسیرها آزاد می‌شود.

Commit:

```text
c6ff4fca8db50420fbd688e8548a26d7f06cb29f
```

Validation:

```text
Stress timeout: OK
requests=3
terminal_status=failed
timeout_policy=0.1s
```

## Desktop Main Task Cancellation UI — 2026-09-10

لایه Flutter برای lifecycle واقعی Main Task به cancellation متصل شد.

- `TaskService.queueTask()` Request ID را در اختیار UI قرار می‌دهد.
- `TaskService.cancelTask(requestId)` به endpoint اختصاصی cancellation متصل است.
- `TaskService.waitForCompletion()` وضعیت `cancelled` را terminal state تشخیص می‌دهد.
- `AgentShell` Request فعال را با `activeRequestId` نگهداری می‌کند.
- اجرای Task جدید هنگام Task فعال مسدود است.
- دکمه `Cancel task` اضافه شده است.
- `WorkspaceService.pickFolder()` از نظر nullability اصلاح شد.

Commit:

```text
66b787e9c5c8d27fee25718045a3c62d1a120f65
```

Validation:

```text
flutter analyze → No issues found!
```

## Request Observability / Metrics — 2026-09-10

`backend/agent/core/request_metrics.py` اضافه و به `RequestWorker` متصل شد.

- collector مستقل و thread-safe است.
- شروع execution و duration ثبت می‌شود.
- `total_requests`, `completed_requests`, `failed_requests`, `cancelled_requests`, `queued_requests`, `running_requests` ارائه می‌شوند.
- `average_duration_seconds` از executionهای دارای duration محاسبه می‌شود.
- collector مشترک process-level است.

Commits:

```text
75d0508328c5a696ef99fa0fd34d8f54a235c405
3d4f6413c9e88a6753dedba32418787cb308495a
```

## End-to-End Stress Validation — 2026-09-10

```text
Stress concurrency: OK
requests=5
max_concurrent_observed=2

Stress timeout: OK
requests=3
terminal_status=failed
timeout_policy=0.1s

Stress cancellation: OK
running_request=cancelled
queued_request=cancelled
```

نتیجه: مسیرهای اصلی concurrency، timeout و cancellation با موفقیت اعتبارسنجی شدند.

## Request Observability Integration / Metrics API — 2026-09-10

- `backend/api/metrics.py` اضافه شد.
- `GET /api/v1/metrics/requests` snapshot از collector مشترک را ارائه می‌کند.
- API فقط read-only است.
- Router در `backend/main.py` ثبت شده است.

Commits:

```text
721647546e183a20f8ecf7b13702af82b19f337b
ce5a36fadd78fc30d1f68f93fe0d4f4dd6575755
```

Metrics API با Backend واقعی اعتبارسنجی شده و پاسخ ساختاری صحیح ارائه کرده است.

## Desktop Observability Surface — 2026-09-10

- `desktop/lib/services/metrics_service.dart` به Metrics API متصل شد.
- `desktop/lib/screens/task_execution_viewer.dart` metrics را به‌صورت read-only نمایش می‌دهد.
- Total، Completed، Failed، Cancelled، Running و Average duration نمایش داده می‌شوند.

Commits:

```text
36f9c24d16759693aa2c49a7965c561e60957544
b625199913490dabcbaf82d2bf079444ba16df7c
```

Validation:

```text
flutter analyze → No issues found!
```

## Observability Lifecycle Accuracy & Metrics Semantics — 2026-09-11

- `RequestMetrics.request_created()` در لحظه ایجاد Request `total_requests` را افزایش می‌دهد.
- status counters بر اساس transition واقعی lifecycle مدیریت می‌شوند.
- `request_finished()` فقط duration execution را ثبت می‌کند.
- duration فقط از execution واقعی محاسبه می‌شود.
- queued/cancelled قبل از execution duration مصنوعی دریافت نمی‌کنند.

Commits:

```text
2f824b2a30bc976a90cf2e1dfe511e0f4d58d12b
80fa4969153824d4d51a4bf29e3d1fce300c2ee3
7ed75387bf3df68d7a9b385452b857844f40c97e
```

Validation:

```text
Ran 3 tests
OK
```

## E2E Metrics Accuracy — 2026-09-11

یک Main Task واقعی بدون Provider متصل به‌درستی `failed` شد و یک Local Task واقعی برای ایجاد فایل `metrics_e2e_test.txt` با محتوای `METRICS_E2E_LOCAL_OK` با موفقیت `completed` شد. Metrics نهایی افزایش `total_requests` و ثبت failure/completion را مطابق lifecycle واقعی نشان دادند.

## Request History / Observability Hardening — 2026-09-11

- `RequestStateManager.list_requests()` به‌عنوان منبع مرکزی History اضافه شد.
- filtering با `status` و pagination با `limit/offset` اضافه شد.
- `GET /api/v1/task` History واقعی Requestها را ارائه می‌کند.
- persistence در `RequestStore` حفظ شده است.

Commits:

```text
d4a43999038539ab14147117b5f28c2a5b95ba49
852aee025ff4bea7b245241266b3e6951e7d9300
7567dff99f065dbff41cf2813b6573bf58c0ed7c
c314e3359502a96804f058f737c0cd8560789a53
```

Validation:

```text
Ran 4 tests
OK
GET /api/v1/task?limit=5 → count=2
GET /api/v1/task?status=completed&limit=5 → count=1
```

## Desktop Request History Integration — 2026-09-11

- `desktop/lib/services/task_service.dart` به `GET /api/v1/task` متصل شد.
- `desktop/lib/screens/task_history_viewer.dart` History واقعی را نمایش می‌دهد.
- statusهای lifecycle و pagination پشتیبانی می‌شوند.

Commits:

```text
202e6b17ad0ffee81bbecd51d8883165eefe1ea0
7aa06df742399f3279906d14679454e729c35d7f
f8968f61dfc20e5a9b0e5819cff89c65f2f2c9b4
```

## Desktop Request History Error/Empty/Pagination Hardening — 2026-09-11

- Error State از Empty State جدا شد.
- Retry اضافه شد.
- pagination بر اساس response واقعی backend انجام می‌شود.
- lintهای `unnecessary_underscores` اصلاح شدند.

Commits:

```text
1b317efbb83c4f07c0ddd8b49d55147291d59a3d
fc97fcadfee0007387748ce45e3827b1ed92f0a4
ea712c4d17faecb035f80a8185063b5d68db08ee
```

Validation:

```text
flutter analyze → No issues found! (ran in 1.0s)
```

## Provider Response Contract Validation & Command Normalization — 2026-09-11

- `backend/tests/test_provider_response_contract.py` قرارداد response pipeline را پوشش می‌دهد.
- structured actionها و `ProviderAction` از canonicalization عبور می‌کنند.
- command text با `$ ` بدون prefix وارد ActionProtocol می‌شود.
- explanation-only response بدون action باقی می‌ماند.
- unknown action قبل از execution توسط `ActionExecutor` رد می‌شود.
- `SemanticAnalyzer._extract_command()` prefix `$ ` را deterministic حذف می‌کند.

Commits:

```text
3cd3387cba2229ad83a5458ae7468b8b8d1b2b25
1959f07e8878b01a9597f4e57f162d21f6e2c415
```

Validation:

```text
Ran 5 tests
OK
```

## Command Execution Security Hardening — 2026-09-11

- destructive `find` options شامل `-delete`, `-ok`, `-okdir` و `-exec`/`-execdir` مسدود شدند.
- absolute path، parent traversal و symlink escape از Workspace reject می‌شوند.
- `shell=False` و argument-list execution حفظ شده‌اند.

Commits:

```text
e717b9ed28414ca62b1f0f68b2be6c824120916c
941a7de16d87a130062b917c8c103f481d7746e1
4cdc51fcf5ce706eec59567215a8dc3fabea0b05
```

Validation:

```text
Ran 15 tests
OK
```

## Provider Execution Integration Validation — 2026-09-11

مسیر Provider تا Workspace با integration test اعتبارسنجی شد.

- Provider فیک از طریق `ProviderBridge` وارد `ExecutionEngine` می‌شود.
- response از `ResponsePipeline` / Semantic Layer / `ActionProtocol` عبور می‌کند.
- `create` با alias `file` به `create_file` تبدیل می‌شود.
- ایجاد فایل واقعی در Workspace موقت بررسی می‌شود.
- `find . -delete` از مسیر Provider تا execution رد می‌شود.

Commits:

```text
b0daab38c81c8deaf052c0d56cf491f49e5f61a6
f5f119375723fff827a1fb9d48f2192f9641099a
f5d2e805e138a3101d37f068b1db512a5aba9560
```

Validation:

```text
Ran 7 tests
OK
```

## Provider Action Boundary Fail-Closed Hardening — 2026-09-11

- `ActionProtocol.normalize_many_strict(values)` اضافه شد.
- non-list با `Actions must be a list` رد می‌شود.
- malformed action با `Invalid action at index {index}` رد می‌شود و silently حذف نمی‌شود.
- valid actions canonicalize و deduplicate می‌شوند.
- `ProviderBridge` قبل از execution از strict normalization استفاده می‌کند.

Commits:

```text
024a530db5f5c2ccd3eec5484c61ded6182cadf3
9a3b5d2c074b1203935489a560378c9f56f3e3a5
57ee8fe6653e5a139e1f7eb255bc1876baf2e792
```

Validation:

```text
test_action_protocol: Ran 7 tests — OK
test_action_pipeline: Ran 8 tests — OK
test_actions: Ran 20 tests — OK
Total: 35 tests — OK
```

## Semantic File Content Preservation — 2026-09-10

در E2E اولیه مشخص شد Provider response حاوی محتوای مورد درخواست است، اما مسیر Semantic Conversion آن را قبل از execution حذف می‌کند و `write_file` با خطای `File content is required` fail-closed می‌شود.

اصلاحات:

- `backend/agent/semantic/action_mapper.py` در extraction محتوای طبیعی فارسی/انگلیسی سخت‌سازی شد.
- `backend/agent/semantic/intent_converter.py` نیز برای حفظ محتوای استخراج‌شده در تبدیل `ProviderIntent → StructuredIntent` اصلاح شد.
- `backend/tests/test_semantic_pipeline.py` پوشش regression برای درخواست فارسی، محتوای `محتوا:` و تبدیل صحیح action اضافه کرد.

Commits:

```text
84393c6c08199a8d955b09c5e600765dfae47aef
6c036ab3610317d237093421b2396a81a1c3fbd6
650dfd6912c288aa24f5b4edd22ae14e0f13e5d3

d98ae724442bbc43c5f66f60dcbe7ace98132e4a
6d56279475a543d774831e65179ee6d71ee94bf5
```

Validation مستقیم Semantic Mapper:

```text
ActionRequest(name='create_file', parameters={'path': 'e2e_provider_test.txt', 'content': 'PROVIDER_E2E_OK'})
```

Validation تست:

```text
Ran 3 tests
OK
```

## Real Provider Web → Workspace E2E — 2026-09-10

پس از اصلاح Semantic Conversion، مسیر واقعی با `claude_web` و Workspace واقعی اعتبارسنجی شد.

Task:

```text
یک فایل به نام e2e_provider_test.txt بساز و داخل آن PROVIDER_E2E_OK بنویس
```

Request ID:

```text
a6921f0e-40d2-483d-8c9f-c01118a0d63d
```

مشاهدات واقعی Desktop/Backend:

```text
SEND RESULT: success=true
OBSERVER STARTED FOR claude_web
RESPONSE STABILITY: 3/3
EXECUTION COMPLETED EVENT SENT
POST /send → 200
```

فایل واقعی Workspace:

```text
/Users/milad/Documents/Develop/test/e2e_provider_test.txt
```

محتوای نهایی اعتبارسنجی‌شده:

```text
PROVIDER_E2E_OK
```

نتیجه: مسیر کامل زیر با Provider واقعی و عملیات filesystem واقعی با موفقیت اثبات شد:

```text
User
→ Flutter Desktop UI
→ Claude WebView
→ Flutter Bridge
→ FastAPI
→ Agent Core
→ Provider Response/Semantic Layer
→ ActionProtocol
→ ActionValidator
→ ActionExecutor
→ Workspace
```

این مرحله همچنین نشان داد که Provider Web response capture در Claude با موفقیت پاسخ را دریافت و پایدار می‌کند و Local Agent عملیات فایل را انجام می‌دهد.

## Desktop UI Hardening — 2026-09-10

### Lifecycle panel overflow

در `desktop/lib/screens/provider_panel.dart` یک `RenderFlex overflowed by 44589 pixels on the bottom` مشاهده شد. علت، رشد نامحدود متن response/error در `_RequestLifecyclePanel` داخل `Column` بود.

اصلاح:

- lifecycle panel با `ConstrainedBox(maxHeight: 320)` محدود شد.
- متن‌های طولانی با `SingleChildScrollView` و سقف `140px` نمایش داده می‌شوند.
- این تغییر فقط layout Desktop را سخت‌سازی کرد و lifecycle/backend contract را تغییر نداد.

Commit:

```text
d192de0d376b9799aef16b0e2de55329fa1fa7d6
```

### ListTile Material isolation

Flutter runtime warning زیر مشاهده شد:

```text
ListTile background color or ink splashes may be invisible.
```

ابتدا `ListTile`های موجود در `task_execution_viewer.dart` و `task_history_viewer.dart` با `Material(color: Colors.transparent)` ایزوله شدند.

Commits:

```text
9159cc65442bb3f7d16b2c09a44be84fbd3d0416
a1eb3211d20b8e437b065136fb324ffe5bfb3e658
```

در بررسی runtime مشخص شد warning باقی‌مانده از `desktop/lib/screens/workspace_explorer.dart` می‌آید؛ `ListTile` داخل `Container` رنگ‌دار قرار داشت و Material محلی نداشت.

اصلاح نهایی:

- `WorkspaceExplorer` برای هر `ListTile` از `Material(color: Colors.transparent)` استفاده می‌کند.
- رفتار `onTap`، خواندن فایل و `onFileOpen` بدون تغییر حفظ شده است.

Commit:

```text
6542359a58532f6798056a3efda41db8e017fe01
```

## Validation نهایی فعلی Desktop — 2026-09-10

پس از commit `6542359a58532f6798056a3efda41db8e017fe01` کاربر روی macOS اجرای واقعی را انجام داد:

```text
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
```

نتیجه:

```text
No issues found! (ran in 1.1s)
```

سپس:

```text
flutter run -d macos
```

نتیجه واقعی:

```text
✓ Built build/macos/Build/Products/Debug/desktop.app
Syncing files to device macOS... 39ms
```

هر پنج WebView provider نیز initialize/start شدند:

```text
https://chat.openai.com
https://claude.ai
https://gemini.google.com
https://copilot.microsoft.com
https://www.perplexity.ai
```

در خروجی ارائه‌شده پس از این fix:

- `RenderFlex overflowed by 44589 pixels` مشاهده نشد.
- `ListTile background color or ink splashes may be invisible` مشاهده نشد.
- WebViewهای Provider بدون crash اولیه load شدند.
- `Failed to foreground app; open returned 1` توسط macOS در شروع اجرا گزارش شد، اما application build و device sync با موفقیت انجام شد.

نکته: این validation فقط startup/runtime UI را پوشش می‌دهد. E2E واقعی Provider پس از commit `6542359a...` در همین اجرای ارائه‌شده مجدداً انجام نشده است؛ بنابراین E2E قبلی همچنان معتبر است، اما به‌عنوان regression بعد از آخرین UI fix هنوز ثبت نمی‌شود.

## وضعیت فعلی — 2026-09-10

مسیر اصلی Request Lifecycle دارای identity پایدار، persistence، transition control، cancellation، concurrency control، timeout، metrics، Metrics API و History hardened است.

Desktop دارای Request cancellation، metrics surface، Request History با Error/Empty/Pagination hardening و UI hardening برای overflow و Material/ListTile warning است.

Provider Response Contract، command normalization، command security و Provider action boundary به‌صورت regression/integration تست شده‌اند.

Semantic file-content preservation اکنون در `ActionMapper` و `IntentConverter` پوشش داده شده و تست واحد آن موفق است.

E2E واقعی Provider Web تا Workspace با `claude_web` و فایل واقعی `e2e_provider_test.txt` با محتوای دقیق `PROVIDER_E2E_OK` موفق شده است؛ این E2E قبل از آخرین fix `WorkspaceExplorer` اجرا شده و باید یک بار دیگر به‌عنوان regression اجرا شود.

## Commitهای آخرین مرحله UI

```text
d192de0d376b9799aef16b0e2de55329fa1fa7d6  fix provider lifecycle panel overflow
9159cc65442bb3f7d16b2c09a44be84fbd3d0416  harden task execution ListTile Material
1eb3211d20b8e437b065136fb324ffe5bfb3e658  harden task history ListTile Material
6542359a58532f6798056a3efda41db8e017fe01  fix workspace ListTile Material isolation
```

## وضعیت فعلی Repository

- آخرین تغییر کد ثبت‌شده: `6542359a58532f6798056a3efda41db8e017fe01`
- آخرین validation ارائه‌شده: `flutter analyze` موفق و `flutter run -d macos` موفق تا مرحله build/sync
- warningهای UI و overflow در اجرای ارائه‌شده پس از fix مشاهده نشدند.
- E2E regression بعد از آخرین UI commit هنوز انجام نشده است.

## مرحله بعد

1. اجرای مجدد E2E واقعی `claude_web` بعد از commit `6542359a58532f6798056a3efda41db8e017fe01` و تأیید دوباره ایجاد/محتوای فایل Workspace.
2. اجرای regression suite متناسب Backend در صورت تغییرات بعدی integration.
3. گسترش E2E واقعی از `claude_web` به سایر Providerهای Web در صورت آماده بودن session/login و selectors پایدار.
4. بررسی دقیق persistence response/action برای Requestهای موفق Provider و failure handling.
5. سپس hardening بیشتر برای multi-provider execution و aggregation/decision layer.

اصل اجباری همچنان این است که هیچ خروجی LLM مستقیماً اجرا نشود و تمام actionها از `ActionProtocol` و `ActionValidator` عبور کنند.
