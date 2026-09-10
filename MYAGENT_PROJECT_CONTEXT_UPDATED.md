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

مسیر canonical اجرای Local Task تکمیل شده است:

```text
Task
 ↓
SemanticAnalyzer
 ↓
IntentConverter
 ↓
ActionMapper
 ↓
ActionProtocol.normalize_many()
 ↓
ActionExecutor
 ↓
ActionValidator
 ↓
Workspace / Local Action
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

تست ثبت‌شده:

```text
cd /Users/milad/Documents/Develop/myagent/backend
python -m py_compile agent/actions/validator.py
python -m unittest tests/test_git_action.py -v
```

نتیجه: `Ran 3 tests ... OK`

---

# 2026-09-10 — ChatGPT WebView Response Capture E2E تکمیل شد

Capture واقعی پاسخ ChatGPT از DOM و انتقال آن از WebView Bridge تکمیل شد.

- Prompt injection به WebView انجام می‌شود.
- Controller مربوط به Provider در Bridge نگهداری می‌شود.
- پاسخ ChatGPT از selectorهای assistant message خوانده می‌شود.
- Observer از چند sample متوالی برای تثبیت پاسخ استفاده می‌کند.
- metadata/UI text شناخته‌شده مانند `ChatGPT said:` رد می‌شود.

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

- `RequestStateManager` وضعیت و transitionها را کنترل می‌کند.
- `RequestWorker.submit()` اجرای background را با `asyncio.create_task()` مدیریت می‌کند.
- Provider API Request را queue کرده و `request_id` و `queued` را سریع برمی‌گرداند.
- endpointهای lifecycle برای polling در دسترس هستند.
- `set_response()` نتیجه را به وضعیت terminal تبدیل می‌کند.

---

# 2026-09-10 — Desktop Provider Request Polling

`desktop/lib/services/provider_service.dart` به lifecycle asynchronous متصل شد.

- `sendPrompt()` پاسخ queue شامل `request_id` را دریافت می‌کند.
- `getRequestStatus(requestId)` endpoint lifecycle را مصرف می‌کند.
- `waitForCompletion(requestId)` هر 500ms تا `completed/failed` polling می‌کند.
- `sendPromptAndWait()` enqueue و polling را ترکیب می‌کند.
- timeout هر درخواست HTTP برابر 10 ثانیه است.

---

# 2026-09-10 — اتصال Request Lifecycle به Desktop Provider UI

`desktop/lib/screens/provider_panel.dart` به `ProviderService` متصل شد.

UI وضعیت‌های `queued`, `running`, `completed`, `failed` را نمایش می‌دهد و هنگام اجرای Request از ارسال همزمان ناخواسته جلوگیری می‌کند.

---

# 2026-09-10 — رفع Regression در Flutter WebView Bridge

`desktop/lib/services/webview_bridge_service.dart` به implementation کامل canonical بازگردانده شد و `provider_panel.dart` نیز از `return` داخل `finally` پاک‌سازی شد.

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
 ↓
Task Intake
 ↓
Provider Selection
 ↓
Request Execution
 ↓
ChatGPT WebView Bridge
 ↓
Response Capture
 ↓
Semantic Analysis
 ↓
Explanation-Only Handling
 ↓
Task completed
```

endpoint lifecycle معتبر Provider:

```text
GET /api/v1/providers/request/{request_id}
```

---

# 2026-09-10 — اتصال Main Task Flow به Request Lifecycle

`backend/agent/task_runner.py` اجرای Task اصلی را از طریق `RequestWorker.submit()` به‌صورت asynchronous queue می‌کند و endpoint زیر برای وضعیت اضافه شده است:

```text
GET /api/v1/task/{request_id}
```

`desktop/lib/services/task_service.dart` نیز enqueue و polling را برای Main Task انجام می‌دهد.

---

# 2026-09-10 — اعتبارسنجی E2E چرخه عمر Main Task تکمیل شد

Task آزمایشی `MAIN_TASK_LIFECYCLE_RETEST_OK` با Request ID `31` موفق شد:

```text
POST /api/v1/task
→ status=queued
→ request_id=31

GET /api/v1/task/31
→ status=completed
→ result=MAIN_TASK_LIFECYCLE_RETEST_OK
```

این تست تأیید کرد state مربوط به Main Task پس از queue شدن باقی می‌ماند و endpoint وضعیت، Request را تا terminal state بازیابی می‌کند.

---

# 2026-09-10 — پایدارسازی Request Identity و یکپارچه‌سازی State Management

مرحله بعدی معماری Request Lifecycle اجرا شد.

## Request Identity

`TaskRunner` دیگر از شمارنده وابسته به `len(history) + 1` استفاده نمی‌کند. هر Request اصلی اکنون با `uuid.uuid4()` شناسه یکتا دریافت می‌کند تا در اجرای همزمان، collision بین Requestها رخ ندهد.

## Shared Request State

`RequestStateManager` اکنون به صورت singleton داخل `AgentContainer` ساخته می‌شود:

```text
AgentContainer
 ├── RequestStateManager
 └── RequestWorker
```

هر دو مسیر Main Task و Provider API از همین state manager مشترک استفاده می‌کنند:

```text
Main Task API ─────┐
                   ├── Shared RequestStateManager
Provider API ──────┘
                   ↓
              RequestWorker
```

در نتیجه دیگر برای Main Task و Provider Panel دو registry مستقل برای Request state وجود ندارد.

## تغییرات Backend

- `backend/core/agent_container.py` یک `RequestStateManager` مرکزی ایجاد می‌کند.
- `backend/agent/task_runner.py` همان manager را از Container دریافت می‌کند.
- `backend/agent/task_runner.py` برای هر Task از UUID استفاده می‌کند.
- `backend/api/task.py` manager مرکزی را به `TaskRunner` تزریق می‌کند.
- `backend/api/providers.py` به جای ساختن manager محلی از `container.request_manager` استفاده می‌کند.

Commitهای این مرحله:

```text
9823c2ce78367a4e5004ae1368196d8a8fc445ba
3cf777822eea430c1d926d740d5e3e36746a1125
4e19e0a552123542a038d95b8ac7c6d8ab9545c8
```

---

# 2026-09-10 — Request Context Persistence

State مربوط به Request Lifecycle اکنون durable شده است و فقط به حافظه فرآیند وابسته نیست.

## RequestStore

فایل `backend/agent/storage/request_store.py` اضافه شد.

ویژگی‌ها:

- هر Request در فایل JSON مستقل در `data/requests` ذخیره می‌شود.
- نوشتن فایل به صورت atomic با temporary file و `os.replace()` انجام می‌شود.
- `RequestStateManager` در startup تمام Requestهای persisted را load می‌کند.
- شناسه Request برای مسیر فایل validate می‌شود تا path traversal ممکن نباشد.

## RequestStateManager

`backend/agent/core/request_state.py` اکنون از `RequestStore` استفاده می‌کند و عملیات زیر را persist می‌کند:

```text
create
 ↓
queued
 ↓
running
 ↓
completed / failed
```

بنابراین بعد از restart شدن Backend، Requestهای قبلی و terminal state آن‌ها قابل بازیابی هستند.

## اعتبارسنجی محدود

تست اختصاصی `backend/tests/test_request_state_persistence.py` اضافه شد که دو مورد را پوشش می‌دهد:

1. باقی‌ماندن Request state پس از ساخت مجدد `RequestStateManager`.
2. جلوگیری از path traversal در RequestStore.

Commitهای این مرحله:

```text
862d3625fad5f00376753b5ea4dcc3095908d157
467db83eaab67507a8abff0eb4a59d6cecbed248
2cfcdc966bb26cd1a25deaaecf0833eba1c2bddc
```

---

## وضعیت فعلی پروژه

Backend اکنون یک Request State مرکزی، durable و یک Request Worker مشترک دارد:

```text
Flutter Desktop
      ↓
FastAPI
      ↓
┌───────────────────────────────┐
│ Shared RequestStateManager    │
│        ↕ RequestStore         │
│ Shared RequestWorker          │
└───────────────────────────────┘
      ↓
   Agent Core
      ↓
Provider WebView / Local Agent
```

Main Task و Provider Request هر دو lifecycle کنترل‌شده دارند. Request identity برای Main Task با UUID ایجاد می‌شود و state مربوط به Request پس از restart فرآیند Backend قابل بازیابی است.

## اعتبارسنجی انجام‌شده

آخرین E2E موفق:

```text
Task 31
MAIN_TASK_LIFECYCLE_RETEST_OK
queued → completed
```

آخرین تغییر معماری نیز تست persistence و path-safety اختصاصی دارد.

## مرحله بعدی

تمرکز بعدی پروژه:

```text
Request Context Persistence
        ↓
Cancellation / Timeout Semantics
        ↓
RequestWorker Concurrency Control
```

گام بعدی باید cancellation و timeout را به صورت explicit و transition-safe به Request Lifecycle اضافه کند؛ سپس concurrency policy در `RequestWorker` تثبیت شود.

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

Flutter Desktop:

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

Bridge:

```text
127.0.0.1:9876
```
