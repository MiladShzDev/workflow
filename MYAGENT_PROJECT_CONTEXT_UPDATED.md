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

# 2026-09-10 — اتصال Request Lifecycle به Desktop UI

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

در `flutter analyze` مشخص شد `desktop/lib/services/webview_bridge_service.dart` به‌صورت ناقص باقی مانده بود و در نتیجه `WebViewBridgeService`، `_normalize` و سایر اعضای مورد استفاده تعریف نمی‌شدند. همچنین `provider_panel.dart` دارای lint مربوط به `return` داخل `finally` بود.

اصلاح انجام‌شده:

- `desktop/lib/services/webview_bridge_service.dart` به implementation کامل canonical بازگردانده شد.
- `register`, `exists`, `send`, `observeResponse`, `readLastResponse` و helperهای JavaScript decoding/normalization برقرار شدند.
- filtering مربوط به `chatgpt said:` حفظ شد.
- `provider_panel.dart` طوری اصلاح شد که `finally` فقط در صورت `mounted` بودن `setState` کند و `return` داخل `finally` نداشته باشد.

Commitهای اصلاح کد:

```text
deca0790732b38b484608af520c41f9dbba76ba8
009b548a8bf1374467c90ff82c627f5e5aa5378b
```

اعتبارسنجی نهایی Flutter:

```text
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
```

نتیجه:

```text
No issues found! (ran in 0.9s)
```

بنابراین وضعیت فعلی Desktop از نظر `flutter analyze` بدون issue است.

---

# 2026-09-10 — اصلاح Provider Explanation-Only در ExecutionEngine

در اعتبارسنجی E2E مسیر اصلی مشخص شد که پاسخ موفق Provider با `actions=[]` به‌اشتباه failure می‌شد، حتی زمانی که Semantic Layer پاسخ را `explanation_only` و `requires_execution=False` تشخیص داده بود.

اصلاح در `backend/agent/execution/execution_engine.py` انجام شد:

- وقتی Provider پاسخ موفقی دارد و Semantic نتیجه `requires_execution=False` است، نبود Action به معنی failure نیست.
- پاسخ reasoning/explanation بدون عملیات Workspace به‌صورت `completed` ثبت می‌شود.
- `execution.result`, `semantic`, `raw` و `metadata` همچنان در نتیجه حفظ می‌شوند.
- فقط پاسخ‌هایی که Action لازم دارند ولی Action معتبر استخراج نشده است، همچنان failure می‌شوند.
- هیچ bypassای برای `ActionValidator` یا اجرای Workspace ایجاد نشده است.

Commit کد:

```text
96bcc87339706ec1bca442268c08b4653e860c0e
```

---

# 2026-09-10 — E2E اصلی Task با ChatGPT WebView موفق شد

پس از اصلاح Explanation-Only و راه‌اندازی مجدد Backend، مسیر اصلی Task با Provider `chatgpt_web` با موفقیت اجرا شد.

دستور اجراشده در Backend:

```text
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
curl -s -X POST 'http://127.0.0.1:8765/api/v1/task' \
  -H 'Content-Type: application/json' \
  -d '{
    "task": "فقط این متن را دقیقاً پاسخ بده: TASK_E2E_OK_FINAL",
    "provider_name": "chatgpt_web"
  }'
```

نتیجه نهایی Task `29`:

```json
{
  "id": 29,
  "status": "completed",
  "message": "Task completed successfully",
  "data": {
    "provider": "chatgpt_web",
    "status": "completed",
    "execution": {
      "success": true,
      "provider": "chatgpt_web",
      "result": "TASK_E2E_OK_FINAL",
      "actions": [],
      "semantic": {
        "intent": "explanation_only",
        "requires_execution": false,
        "operations": [],
        "explanation": "TASK_E2E_OK_FINAL"
      }
    }
  },
  "actions": []
}
```

بنابراین زنجیره زیر اکنون در Backend به‌صورت E2E موفق ثبت شده است:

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

همچنین endpoint آزمایشی زیر وجود ندارد و پاسخ `404 Not Found` برای آن مشاهده شد؛ این موضوع failure محسوب نمی‌شود چون در معماری فعلی status از مسیر lifecycle request ارائه می‌شود:

```text
GET /api/v1/providers/chatgpt_web/status
→ 404 Not Found
```

---

## وضعیت Git محلی

در پایان اجرای E2E، شاخه محلی `main` با `origin/main` همگام گزارش شد. چند تغییر runtime محلی در Backend وجود دارد که شامل فایل‌های `__pycache__` و `data/projects/default.json` هستند:

```text
agent/__pycache__/task_runner.cpython-314.pyc
agent/__pycache__/workspace.cpython-314.pyc
api/__pycache__/task.cpython-314.pyc
api/__pycache__/workspace.cpython-314.pyc
data/projects/default.json
```

این تغییرات runtime در این مرحله commit یا push نشده‌اند.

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

Bridge:

```text
127.0.0.1:9876
```

Workspace تست:

```text
/Users/milad/Documents/Develop/test
```

---

## نقطه فعلی توسعه

تا این مرحله، Capture واقعی ChatGPT WebView، Request Lifecycle، Queue، Provider Polling، اتصال Desktop UI، Semantic Layer، ActionProtocol، Action Validation، Git Sandbox و E2E اصلی `POST /api/v1/task` با `chatgpt_web` تکمیل و اعتبارسنجی شده‌اند.

آخرین E2E موفق با Task `29` نشان داد پاسخ واقعی ChatGPT می‌تواند از WebView عبور کند، در Semantic Layer به `explanation_only` تبدیل شود و بدون نیاز به Action با وضعیت `completed` به Task اصلی بازگردد.

مرحله بعد باید روی اتصال همین lifecycle موفق به جریان اصلی Agent/Desktop UI و سپس پوشش کنترل‌شده Action execution در E2E تمرکز کند؛ بدون ایجاد polling یا منطق موازی و تکراری جدید.
