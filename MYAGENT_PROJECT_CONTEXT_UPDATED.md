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

نتیجه:

```text
Ran 3 tests in 0.050s
OK
```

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

نتیجه:

```json
{
  "success": true,
  "provider": "chatgpt_web",
  "request_id": "webview-capture-e2e-005",
  "response": "WEBVIEW_CAPTURE_OK_FINAL"
}
```

---

# 2026-09-10 — Request Lifecycle و Asynchronous Queue تکمیل شد

چرخه عمر Request transition-controlled است:

```text
created → queued → running → completed
                    └──────→ failed
```

- `RequestStateManager` وضعیت و transitionها را کنترل می‌کند.
- `RequestWorker.submit()` اجرای background را با `asyncio.create_task()` مدیریت می‌کند.
- `POST /api/v1/providers/{provider}/send` Request را queue کرده و سریع `request_id` و `queued` را برمی‌گرداند.
- `GET /api/v1/providers/request/{request_id}` برای polling استفاده می‌شود.
- `set_response()` نتیجه را به وضعیت terminal تبدیل می‌کند.

تست lifecycle:

```text
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
PYTHONPATH=. python tests/test_request_lifecycle.py
```

نتیجه:

```text
Ran 2 tests in 0.004s
OK
```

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

UI اکنون:

- Prompt را برای Provider انتخاب‌شده ارسال می‌کند.
- `request_id` را دریافت و نمایش می‌دهد.
- وضعیت‌های `queued`, `running`, `completed`, `failed` را نمایش می‌دهد.
- در completion پاسخ Provider را نمایش می‌دهد.
- در failure خطا را نمایش می‌دهد.
- هنگام اجرای Request از ارسال همزمان ناخواسته جلوگیری می‌کند.

---

# 2026-09-10 — رفع Regression در Flutter WebView Bridge

`desktop/lib/services/webview_bridge_service.dart` به implementation کامل canonical بازگردانده شد و `provider_panel.dart` نیز از `return` داخل `finally` پاک‌سازی شد.

Commitهای اصلاح کد:

```text
deca0790732b38b484608af520c41f9dbba76ba8
009b548a8bf1374467c90ff82c627f5e5aa5378b
```

اعتبارسنجی:

```text
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
```

نتیجه:

```text
No issues found! (ran in 0.9s)
```

---

# 2026-09-10 — E2E اصلی Task با ChatGPT WebView موفق شد

مسیر اصلی Task با Provider `chatgpt_web` با موفقیت اجرا شد و Task `29` با پاسخ دقیق `TASK_E2E_OK_FINAL` به وضعیت `completed` رسید.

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

endpoint زیر در معماری فعلی وجود ندارد و `404` آن failure محسوب نمی‌شود:

```text
GET /api/v1/providers/chatgpt_web/status
→ 404 Not Found
```

endpoint lifecycle معتبر Provider همان زیر است:

```text
GET /api/v1/providers/request/{request_id}
```

---

# 2026-09-10 — اتصال Main Task Flow به Request Lifecycle

مرحله اتصال lifecycle موفق به جریان اصلی Agent/Desktop UI پیاده‌سازی شد.

## Backend

`backend/agent/task_runner.py` اکنون از `RequestStateManager` استفاده می‌کند و اجرای Task اصلی را از طریق `RequestWorker.submit()` به‌صورت asynchronous queue می‌کند.

رفتار جدید:

```text
POST /api/v1/task
 ↓
TaskRunner.run()
 ↓
RequestStateManager.create()
 ↓
RequestWorker.submit()
 ↓
queued response
```

و وضعیت/نتیجه از مسیر زیر قابل دریافت است:

```text
GET /api/v1/task/{request_id}
```

`TaskRunner.get_status()` وضعیت `queued/running/completed/failed`، پیام، زمان‌ها، نتیجه execution و Actionهای نهایی را ارائه می‌کند.

`backend/api/task.py` endpoint زیر را دارد:

```text
GET /api/v1/task/{request_id}
```

## Desktop

`desktop/lib/services/task_service.dart` به lifecycle جدید متصل شد:

- `POST /api/v1/task` اکنون request اولیه queue را دریافت می‌کند.
- `getTaskStatus(requestId)` وضعیت Task اصلی را از endpoint جدید می‌خواند.
- `waitForCompletion(requestId)` هر 500ms وضعیت را بررسی می‌کند.
- timeout polling برابر 3 دقیقه است.
- timeout هر درخواست HTTP برابر 10 ثانیه است.
- `createTask()` اکنون enqueue و polling را برای UI اصلی ترکیب می‌کند.

در نتیجه Main Agent UI بدون ایجاد polling دوم یا منطق Provider-specific، همان lifecycle مرکزی Backend را مصرف می‌کند.

Commitهای این مرحله:

```text
91adb7b038887038ce3cf01dacac3027b5a7d995
04d4668543d1c705be56764032b98fbf738c420d
422f97ae2cec4b57f093d79aebdfcb5c533e10b3
```

---

# 2026-09-10 — اعتبارسنجی E2E چرخه عمر Main Task تکمیل شد

پس از اجرای مجدد Backend با `uvicorn --reload`، چرخه کامل Main Task با Provider `chatgpt_web` مجدداً به‌صورت واقعی بررسی شد.

Task آزمایشی:

```text
MAIN_TASK_LIFECYCLE_RETEST_OK
```

Request ID:

```text
31
```

نتیجه ثبت‌شده:

```text
POST /api/v1/task
→ status=queued
→ request_id=31

GET /api/v1/task/31
→ status=completed
→ result=MAIN_TASK_LIFECYCLE_RETEST_OK
```

پاسخ نهایی Provider از WebView دریافت و در Main Task state ثبت شد:

```json
{
  "success": true,
  "provider": "chatgpt_web",
  "result": "MAIN_TASK_LIFECYCLE_RETEST_OK",
  "actions": [],
  "semantic": {
    "intent": "explanation_only",
    "requires_execution": false
  }
}
```

این تست تأیید می‌کند که state مربوط به Main Task پس از queue شدن باقی می‌ماند و endpoint `GET /api/v1/task/{request_id}` همان Request را تا وضعیت terminal قابل بازیابی می‌کند.

---

## وضعیت فعلی پروژه

دو جریان lifecycle در Backend/Flutter فعال هستند:

```text
Provider Panel
    ↓
POST /api/v1/providers/{provider}/send
    ↓
RequestWorker
    ↓
Provider WebView
    ↓
GET /api/v1/providers/request/{request_id}
```

و جریان اصلی Agent:

```text
Main Agent UI
    ↓
POST /api/v1/task
    ↓
TaskRunner
    ↓
RequestWorker
    ↓
Agent Core / Provider / Local Agent
    ↓
GET /api/v1/task/{request_id}
    ↓
Main Agent UI
```

چرخه Main Task در E2E واقعی با Task `31` با موفقیت به `completed` رسید.

مسیر اجرای Action همچنان فقط از طریق Local Agent و `ActionValidator` انجام می‌شود.

---

## محیط اجرای پروژه

Backend:

```text
/Users/milad/Documents/Develop/myagent/backend
http://127.0.0.1:8765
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

Flutter Bridge:

```text
127.0.0.1:9876
```

Workspace تست:

```text
/Users/milad/Documents/Develop/test
```

---

## مرحله بعدی

مرحله بعدی باید روی پایدارسازی Request Identity و State Management در سطح Agent Core متمرکز شود؛ به‌خصوص جلوگیری از تولید شناسه‌های وابسته به `len(history) + 1` در `TaskRunner` و یکپارچه‌سازی مالکیت `RequestStateManager` بین Main Task و Provider Request، بدون شکستن lifecycle فعلی.
