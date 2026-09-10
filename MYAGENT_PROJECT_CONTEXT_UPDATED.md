# MYAGENT — Project Architecture & Development State

## 1. هدف پروژه

این پروژه یک Coding Agent شبیه Codex است که چند Provider هوش مصنوعی مبتنی بر WebView را در یک Agent Core مرکزی قرار می‌دهد و اجرای واقعی عملیات روی کامپیوتر را به Local Agent واگذار می‌کند.

Providerهای فعلی:

- ChatGPT Web
- Claude Web
- Gemini Web
- GitHub Copilot Web
- Perplexity Web

اصل معماری:

```text
User
 ↓
Flutter Desktop UI
 ↓
WebView Provider UI
 ↓
Flutter Bridge
 ↓
FastAPI Backend
 ↓
Agent Core
 ├── Task Intake
 ├── Task Classification
 ├── Planning
 ├── Provider Routing
 ├── Multi-Provider Execution
 ├── Response Parsing
 ├── Action Extraction
 └── Decision/Aggregation
 ↓
Local Agent
 ├── ActionPlanner
 ├── ActionExecutor
 ├── ActionRegistry
 └── FileSystemManager
 ↓
Workspace
```

Provider فقط reasoning/planning/coding/research/analysis/decision/response generation را انجام می‌دهد. عملیات واقعی Workspace فقط توسط Local Agent و پس از Validation انجام می‌شود.

---

# 2026-09-10 — Local Semantic Execution و Action Architecture

مسیر canonical اجرای Local Task:

```text
Task → SemanticAnalyzer → IntentConverter → ActionMapper
→ ActionProtocol.normalize_many() → ActionExecutor
→ ActionValidator → Workspace / Local Action
```

قابلیت‌های Local Agent شامل secure workspace boundary، filesystem actions، ActionRegistry، ActionExecutor، ActionValidator، Orchestrator و ActionPlanner است. هیچ خروجی مدل بدون عبور از ActionValidator نباید اجرا شود.

`ActionPlanner` مسئول orchestration و ordering عملیات است و NLU را انجام نمی‌دهد.

---

# 2026-09-10 — Provider Architecture و Routing

Provider architecture به لایه‌های مستقل Web Provider و Core Provider متصل شده است.

Providerهای Web:

- `chatgpt_web`
- `claude_web`
- `gemini_web`
- `copilot_web`
- `perplexity_web`

Coreهای Provider شامل `base_provider.py`, `provider_connection.py`, `provider_session.py`, `session_manager.py` و `webview_controller.py` هستند.

Capabilityها از `backend/agent/providers/capabilities.py` به عنوان Source of Truth خوانده می‌شوند و Router/Registry مستقیماً از آن استفاده می‌کنند.

---

# 2026-09-10 — ActionProtocol و ExecutionEngine

`ActionProtocol` قرارداد canonical برای تبدیل خروجی‌های مختلف Provider به `ActionRequest` است. Aliasهای Action و پارامترهای متداول normalize می‌شوند و Actionهای تکراری حذف می‌شوند.

`ExecutionEngine` برای Local Task مستقیماً از Semantic Layer به ActionProtocol و سپس Execution عبور می‌کند و برای Provider Task مسیر Provider/WebView/ResponsePipeline را حفظ می‌کند.

پاسخ Provider که `explanation_only` و `requires_execution=False` باشد بدون Action نیز به‌درستی `completed` می‌شود؛ این مسیر هیچ bypassای برای `ActionValidator` ایجاد نمی‌کند.

---

# 2026-09-10 — Git Integration با Sandbox

Git به عنوان Action کنترل‌شده به Local Agent متصل شد.

- Repository root با `git rev-parse --show-toplevel` اعتبارسنجی می‌شود.
- اجرای Git با `shell=False` انجام می‌شود.
- فقط `status`, `diff`, `log`, `branch` مجاز هستند.
- `GitAction` در ActionRegistry ثبت شده و به WorkspaceManager متصل است.
- `ActionProtocol` و `ActionValidator` برای Git به‌روزرسانی شده‌اند.

تست ثبت‌شده: `python -m unittest tests/test_git_action.py -v` با نتیجه `Ran 3 tests ... OK`.

---

# 2026-09-10 — ChatGPT WebView Response Capture E2E تکمیل شد

Capture واقعی پاسخ ChatGPT از DOM و انتقال آن از WebView Bridge تکمیل شد. Prompt injection، Controller، selectorهای assistant message، تثبیت پاسخ با چند sample متوالی و حذف metadata/UI text شناخته‌شده پیاده‌سازی شده‌اند.

تست ثبت‌شده:

```text
POST http://127.0.0.1:9876/send
provider=chatgpt_web
request_id=webview-capture-e2e-005
```

نتیجه: `WEBVIEW_CAPTURE_OK_FINAL`

---

# 2026-09-10 — Request Lifecycle و Asynchronous Queue

چرخه عمر Request transition-controlled است:

```text
created → queued → running → completed
                    └──────→ failed
```

`RequestStateManager` transitionها را کنترل می‌کند و `RequestWorker.submit()` اجرای background را با `asyncio.create_task()` مدیریت می‌کند. Provider API Request را queue کرده و status lifecycle برای polling در دسترس است.

---

# 2026-09-10 — Desktop Provider Request Polling و UI

`desktop/lib/services/provider_service.dart` به lifecycle asynchronous متصل شد؛ enqueue، status polling هر 500ms و timeout سه‌دقیقه‌ای پیاده‌سازی شد.

`desktop/lib/screens/provider_panel.dart` وضعیت‌های `queued`, `running`, `completed`, `failed` را نمایش می‌دهد و از ارسال همزمان ناخواسته جلوگیری می‌کند.

`desktop/lib/services/webview_bridge_service.dart` به implementation canonical بازگردانده شد و `provider_panel.dart` نیز از `return` داخل `finally` پاک‌سازی شد.

اعتبارسنجی Flutter:

```text
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
```

نتیجه: `No issues found!`

---

# 2026-09-10 — E2E اصلی Task با ChatGPT WebView موفق شد

Task `29` با پاسخ دقیق `TASK_E2E_OK_FINAL` به وضعیت `completed` رسید.

زنجیره موفق:

```text
POST /api/v1/task
→ Task Intake
→ Provider Selection
→ Request Execution
→ ChatGPT WebView Bridge
→ Response Capture
→ Semantic Analysis
→ Explanation-Only Handling
→ Task completed
```

endpoint lifecycle معتبر Provider:

```text
GET /api/v1/providers/request/{request_id}
```

---

# 2026-09-10 — اتصال Main Task Flow به Request Lifecycle

`backend/agent/task_runner.py` اجرای Task اصلی را از طریق `RequestWorker.submit()` به‌صورت asynchronous queue می‌کند و endpoint زیر برای وضعیت اضافه شد:

```text
GET /api/v1/task/{request_id}
```

`desktop/lib/services/task_service.dart` نیز enqueue و polling را برای Main Task انجام می‌دهد.

Task آزمایشی `MAIN_TASK_LIFECYCLE_RETEST_OK` با Request ID `31` با مسیر `queued → completed` موفق شد و `GET /api/v1/task/31` state را صحیح بازیابی کرد.

---

# 2026-09-10 — پایدارسازی Request Identity و Shared State

`TaskRunner` دیگر از `len(history) + 1` استفاده نمی‌کند و هر Request اصلی با `uuid.uuid4()` شناسه یکتا می‌گیرد.

`RequestStateManager` به صورت singleton داخل `AgentContainer` ساخته شده و Main Task و Provider API از state manager مشترک استفاده می‌کنند:

```text
AgentContainer
 ├── RequestStateManager
 └── RequestWorker
```

Commitهای این مرحله:

```text
9823c2ce78367a4e5004ae1368196d8a8fc445ba
3cf777822eea430c1d926d740d5e3e36746a1125
4e19e0a552123542a038d95b8ac7c6d8ab9545c8
```

---

# 2026-09-10 — Request Context Persistence

`backend/agent/storage/request_store.py` اضافه شد و Request state به‌صورت durable ذخیره می‌شود.

- هر Request در JSON مستقل در `data/requests` ذخیره می‌شود.
- نوشتن با temporary file و `os.replace()` به‌صورت atomic انجام می‌شود.
- `RequestStateManager` در startup stateهای persisted را load می‌کند.
- شناسه Request برای جلوگیری از path traversal validate می‌شود.

تست اختصاصی `backend/tests/test_request_state_persistence.py` persistence پس از ساخت مجدد manager و path traversal protection را پوشش می‌دهد.

Commitهای این مرحله:

```text
862d3625fad5f00376753b5ea4dcc3095908d157
467db83eaab67507a8abff0eb4a59d6cecbed248
2cfcdc966bb26cd1a25deaaecf0833eba1c2bddc
```

---

# 2026-09-10 — Cancellation Semantics

Cancellation به صورت explicit و transition-safe به Request Lifecycle اضافه شد.

چرخه عمر جدید:

```text
created → queued → running → completed
          │          │
          └──────────┴────→ cancelled
                     │
                     └────→ failed
```

## RequestStateManager

`cancel(request_id)` فقط Requestهای غیرterminal را به `cancelled` منتقل می‌کند. `cancelled` یک terminal state است و پس از آن transition دیگری مجاز نیست. cancellation در `RequestStore` نیز persist می‌شود.

## RequestWorker

`RequestWorker.cancel()` state را به `cancelled` منتقل و asyncio Task مربوط به Request را cancel می‌کند.

`process()` در صورت cancellation قبل از execution، از اجرای آن جلوگیری می‌کند؛ `asyncio.CancelledError` را به cancellation state تبدیل می‌کند؛ و نتیجه execution پس از cancellation نمی‌تواند Request cancelled را به completion تبدیل کند.

## Main Task API

endpoint زیر اضافه شد:

```text
POST /api/v1/task/{request_id}/cancel
```

Requestهای `completed`, `failed` و `cancelled` دوباره قابل cancellation نیستند.

Commitهای این مرحله:

```text
f04b122e59f65f74ca463831e5914a51854fe7ba
b3b947df2a519c63826495e2211ce9d2e36773bf
0f70575d50e635cf4aed19668c599925f3b843a6
d1e4213e7a423e83ca46e8c866fd15ae02267050
```

---

## وضعیت فعلی پروژه

Backend اکنون یک Request State مرکزی، durable و transition-controlled و یک Request Worker مشترک دارد:

```text
Flutter Desktop
      ↓
FastAPI
      ↓
┌────────────────────────────────┐
│ Shared RequestStateManager     │
│        ↕ RequestStore          │
│ Shared RequestWorker           │
│        ↕ asyncio.Task          │
└────────────────────────────────┘
      ↓
   Agent Core
      ↓
Provider WebView / Local Agent
```

قابلیت‌های Request Lifecycle در وضعیت فعلی:

- UUID-based Request Identity
- Shared State Manager
- Durable Request Persistence
- Transition Validation
- Async Background Execution
- Status Polling
- Explicit Cancellation
- Terminal `completed`, `failed`, `cancelled` states

آخرین E2E موفق:

```text
Task 31
MAIN_TASK_LIFECYCLE_RETEST_OK
queued → completed
```

## مرحله بعدی

```text
Cancellation / Timeout Semantics
        ↓
RequestWorker Concurrency Control
        ↓
Timeout Policy و Resource Limits
        ↓
Desktop Main Task Cancellation UI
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
