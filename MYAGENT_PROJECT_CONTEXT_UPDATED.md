# MYAGENT — Project Architecture & Development State

## 1. هدف پروژه

این پروژه یک Coding Agent شبیه Codex است که چند Provider هوش مصنوعی مبتنی بر WebView را در یک Agent Core مرکزی قرار می‌دهد و اجرای واقعی عملیات روی کامپیوتر را به Local Agent واگذار می‌کند.

Providerهای فعلی:

- ChatGPT Web
- Claude Web
- Gemini Web
- GitHub Copilot Web
- Perplexity Web

هدف این است که Providerها نقش «هوش و تصمیم‌گیری» داشته باشند، اما ایجاد/ویرایش فایل، ساخت پوشه، اجرای Command، Git و سایر عملیات واقعی روی Workspace توسط Backend/Local Agent انجام شود.

---

# 2. معماری هدف

```text
User
  │
  ▼
Flutter Desktop UI
  │
  ├── WebView Provider UI
  │      ├── ChatGPT
  │      ├── Claude
  │      ├── Gemini
  │      ├── Copilot
  │      └── Perplexity
  │
  ▼
Flutter Bridge
  │
  ▼
FastAPI Backend
  │
  ▼
Agent Core
  │
  ├── Task Intake
  ├── Task Classification
  ├── Planning
  ├── Provider Routing
  ├── Multi-Provider Execution
  ├── Response Parsing
  ├── Action Extraction
  └── Decision / Aggregation
  │
  ▼
Local Agent
  │
  ├── ActionPlanner
  ├── ActionExecutor
  ├── ActionRegistry
  └── FileSystemManager
  │
  ▼
Workspace
  ├── Files
  ├── Directories
  ├── Terminal
  ├── Git
  └── Project files
```

اصل معماری:

> AI Provider نباید مستقیماً فایل یا پوشه روی سیستم کاربر را تغییر دهد.

Provider فقط نقش هوش، تحلیل، تولید کد و پیشنهاد را دارد.

Provider هیچ عملیات واقعی روی Workspace انجام نمی‌دهد.

Agent Core پاسخ Provider را تحلیل می‌کند و بخش‌های قابل اجرا را استخراج کرده و به Local Agent می‌دهد.

---

# 3. مسیر اصلی اجرای Task

مسیر مطلوب:

```text
User Task
   ↓
Task Intake
   ↓
Task Classification
   ↓
Provider Selection
   ↓
Send Task to Provider WebView
   ↓
Receive Provider Response
   ↓
Response Parsing
   ↓
Extract:
  - explanation
  - code
  - commands
  - file paths
  - structured actions
   ↓
Validate Actions
   ↓
Local Action Execution
   ↓
Workspace
   ↓
Execution Result
   ↓
Provider / User Response
```

برای عملیات Coding، Provider نباید فقط متن آزاد تولید کند.

خروجی نهایی باید قابل تبدیل به Actionهایی مانند:

```text
create_file
write_file
read_file
delete_file
move_file
create_directory
search_files
command
```

باشد.

---

# 4. وضعیت فعلی پروژه

## Backend

Backend با FastAPI ساخته شده و روی این آدرس اجرا می‌شود:

```text
http://127.0.0.1:8765
```

Backend فعلاً شامل موارد زیر است:

- FastAPI
- Workspace Manager
- FileSystemManager
- Action models
- Action Registry
- Action Executor
- Orchestrator
- Action Planner
- Provider Manager
- Provider Registry
- AI Router
- Provider Bridge
- Execution Engine
- Request Worker
- Request State Manager
- Event Manager
- Project Context
- Response Parser

Health endpoint:

```text
GET /health
```

---

# 5. Workspace

Workspace فعلی تست:

```text
/Users/milad/Documents/Develop/test
```

Backend Workspace Manager مسیر Workspace را نگهداری می‌کند.

Endpoint:

```text
POST /api/v1/workspace
```

نمونه:

```json
{
  "path": "/Users/milad/Documents/Develop/test"
}
```

نکته:

Workspace فعلاً در process memory نگهداری می‌شود؛ بنابراین با restart/reload شدن Backend ممکن است نیاز به configure مجدد داشته باشد.

---

# 6. FileSystemManager

فایل:

```text
backend/agent/filesystem.py
```

وظیفه:

- resolve امن مسیر
- جلوگیری از خروج از Workspace
- scan
- search
- read_file
- write_text
- delete_file
- move_file
- create_directory

امنیت مسیر با `Path.resolve()` و `relative_to(workspace)` کنترل می‌شود.

مسیرهای خارج Workspace نباید قابل استفاده باشند.

دایرکتوری‌های ignored فعلی:

```text
.git
.venv
node_modules
.dart_tool
build
.idea
.DS_Store
```

---

# 7. Action Model

فایل:

```text
backend/agent/actions/models.py
```

مدل‌های اصلی:

```python
ActionRequest
ActionResult
Action
```

`ActionRequest`:

```text
name
parameters
```

`ActionResult`:

```text
success
message
data
```

این abstraction پایه Local Agent است.

---

# 8. Action Registry

فایل:

```text
backend/agent/actions/registry.py
```

وظیفه:

ثبت و پیدا کردن Actionها.

ساختار:

```text
ActionRegistry
  ├── register()
  ├── get()
  └── list_actions()
```

---

# 9. Action Executor

فایل:

```text
backend/agent/actions/executor.py
```

وظیفه:

گرفتن `ActionRequest` و اجرای Action ثبت‌شده در Registry.

مسیر:

```text
ActionRequest
   ↓
ActionRegistry
   ↓
Action
   ↓
ActionResult
```

اگر Action پیدا نشود:

```text
Action not found
```

برمی‌گردد.

---

# 10. Orchestrator

فایل:

```text
backend/agent/orchestrator.py
```

وظیفه:

اجرای چند Action به ترتیب.

رفتار فعلی:

```text
Action 1
  ↓
Action 2
  ↓
Action 3
```

اگر یکی از Actionها شکست بخورد، اجرای ادامه Actionها متوقف می‌شود.

---

# 11. Action Planner

فایل:

```text
backend/agent/planner/planner.py
```

Planner فعلی می‌تواند Taskهای متنی مشخص را به ActionRequest تبدیل کند.

نمونه:

```text
create file test.txt
```

تبدیل می‌شود به:

```text
ActionRequest(
    name="create_file",
    parameters={
        "path": "test.txt"
    }
)
```

نمونه:

```text
write file test.txt with content hello
```

تبدیل می‌شود به:

```text
ActionRequest(
    name="write_file",
    parameters={
        "path": "test.txt",
        "content": "hello"
    }
)
```

فرمت‌های write file که Planner فعلی پشتیبانی می‌کند:

```text
write file PATH with content CONTENT
write file PATH content CONTENT
write file PATH CONTENT
```

Planner فعلی برای Actionهای زیر parser دارد:

```text
create file
read file
write file
delete file
move file
create directory
list files
search files
run command
```

---

```md
# (12. تست‌های موفق Local Agent)

مسیر Local Agent پس از دریافت ActionRequest تست شده و موفق بوده است:
```

```text
ActionRequest
 ↓
ActionPlanner
 ↓
ActionValidator
 ↓
ActionExecutor
 ↓
Filesystem
```

تست‌های موفق:

```text
create file
write file
read file
create directory
multi-action
create directory + create file + write file
```

```
توجه:

ActionPlanner در معماری جدید مسئول فهم زبان طبیعی نیست.

وظیفه آن فقط:
```
```text
Action orchestration
Local deterministic planning
Execution ordering
```
است.

فهم درخواست کاربر و تبدیل زبان طبیعی به Intent باید قبل از این مرحله انجام شود.

مسیر کامل:

```text
User Task
 ↓
Semantic Analyzer
 ↓
Structured Intent
 ↓
Action Mapper
 ↓
ActionRequest
 ↓
ActionPlanner
 ↓
ActionValidator
 ↓
ActionExecutor
 ↓
Filesystem
```
---

# 13. Provider Architecture

Providerهای فعلی:

```text
agent/providers/
```

فایل‌ها:

```text
base.py
chatgpt_web.py
claude_web.py
gemini_web.py
copilot_web.py
perplexity_web.py
```

و Core Provider:

```text
agent/providers/core/
```

شامل:

```text
base_provider.py
provider_connection.py
provider_session.py
session_manager.py
webview_controller.py
```

---

# 14. BaseAIProvider

فایل:

```text
backend/agent/providers/core/base_provider.py
```

Provider پایه شامل:

```text
name
connection
session
attach()
detach()
status()
send()
capabilities()
```

ساختار:

```text
BaseAIProvider
   ├── ProviderConnection
   └── ProviderSession
```

---

# 15. Provider Session

فایل:

```text
backend/agent/providers/core/provider_session.py
```

وظیفه:

ارسال Prompt به Controller متصل به WebView.

اگر session متصل نباشد:

```text
Provider session not connected
```

برگردانده می‌شود.

---

# 16. Provider Manager

فایل:

```text
backend/agent/provider_manager.py
```

وظیفه:

- register provider
- list providers
- get provider
- attach
- detach
- پیدا کردن Provider قابل استفاده

Providerهای ثبت‌شده:

```text
chatgpt_web
claude_web
gemini_web
copilot_web
perplexity_web
```

---

# 17. Provider Registry و Router

فایل‌های مرتبط:

```text
backend/agent/router/
```

اجزای اصلی:

```text
provider_registry.py
ai_router.py
provider_ranker.py
provider_health.py
```

Router بر اساس capability و task Provider مناسب را انتخاب می‌کند.

ProviderHealth برای مدیریت availability و rate-limit در نظر گرفته شده است.

هدف:

```text
Provider unavailable / rate limited
        ↓
Remove from available pool
        ↓
Fallback provider
        ↓
Provider recovery
        ↓
Return to pool
```

---

# 18. Capabilityها

Capabilityهای Providerها در دو محل فعلی وجود دارند:

1. خود Provider
2. Provider Registry

این دو مجموعه فعلاً کاملاً یکسان نیستند.

موارد مشاهده‌شده:

```text
ChatGPT:
architecture
coding
reasoning
ui_design

Claude:
architecture
coding
reasoning
research

Gemini:
architecture
multimodal
reasoning
research
search

Copilot:
code_review
coding
debugging
repository_analysis

Perplexity:
fact_checking
research
search
web_analysis
```

Registry فعلی با این موارد اختلاف‌هایی دارد و باید بعداً یک منبع واحد برای capabilityها ایجاد شود.

---

# 19. Flutter Desktop

مسیر:

```text
/Users/milad/Documents/Develop/myagent/desktop
```

Framework:

```text
Flutter
```

WebViewها برای Providerهای AI استفاده می‌شوند.

هدف WebView:

```text
Login
Session
Chat
Provider UI
Send Prompt
Capture Response
```

WebView نباید مسئول اجرای مستقیم عملیات فایل سیستم باشد.

---

# 20. Flutter WebView Bridge

فایل:

```text
desktop/lib/services/webview_bridge_service.dart
```

وظایف فعلی:

- نگهداری WebViewControllerها
- register Provider
- بررسی وجود Controller
- ارسال Prompt به WebView
- مشاهده تغییر Response
- استخراج Response
- ارسال event به Backend

Controllerها در map نگهداری می‌شوند:

```text
provider → WebViewController
```

---

# 21. Flutter Bridge Server

فایل:

```text
desktop/lib/services/bridge_server.dart
```

Bridge روی:

```text
127.0.0.1:9876
```

فعال است.

Endpointهای مهم:

```text
POST /send
GET /response
```

Backend از این Bridge برای ارتباط با WebViewهای Flutter استفاده می‌کند.

---

# 22. ارتباط Backend و Flutter

مسیر ارسال:

```text
Backend
  ↓
http://127.0.0.1:9876/send
  ↓
Flutter Bridge
  ↓
WebViewBridgeService
  ↓
Provider WebView
```

مسیر Response:

```text
Provider WebView
  ↓
Flutter WebViewBridgeService
  ↓
EventClient
  ↓
Backend EventManager
```

---

# 23. Event System

فایل مرتبط:

```text
backend/agent/events/event_manager.py
```

Eventهای مهم فعلی:

```text
execution_started
provider_started
provider_response
execution_completed
execution_result_ready
execution_timeout
provider_error
```

Eventها با `request_id` به Task مربوط می‌شوند.

---

# 24. Request State

فایل:

```text
backend/agent/core/request_state.py
```

برای نگهداری state مربوط به Request استفاده می‌شود.

Endpoint:

```text
GET /api/v1/providers/request/{request_id}
```

---

# 25. Request Worker

فایل:

```text
backend/agent/execution/request_worker.py
```

مسیر:

```text
API
 ↓
RequestWorker
 ↓
ExecutionEngine
```

RequestWorker وضعیت Request را تغییر می‌دهد و نتیجه ExecutionEngine را ذخیره می‌کند.

---

# 26. Execution Engine

فایل:

```text
backend/agent/execution/execution_engine.py
```

وظایف فعلی:

```text
Task
 ↓
AIRouter
 ↓
Provider
 ↓
ProviderBridge
 ↓
EventManager
 ↓
Execution Result
```

همچنین ProjectContext را برای Task نگهداری می‌کند.

---

# 27. Provider Bridge

فایل:

```text
backend/agent/execution/provider_bridge.py
```

وظیفه:

```text
Provider
 ↓
send()
 ↓
Provider Response
 ↓
Event
```

ProviderBridge باید در آینده نقطه استاندارد ارتباط Agent Core با تمام Providerها باشد.

---

# 28. API فعلی

مسیرهای مهم Backend:

```text
GET  /health
GET  /api/v1/info

POST /task
GET  /task/history

GET  /api/v1/workspace
POST /api/v1/workspace
POST /api/v1/workspace/scan
POST /api/v1/workspace/file/read
POST /api/v1/workspace/file/write
POST /api/v1/workspace/search

GET  /api/v1/providers
POST /api/v1/providers/{provider}/register
POST /api/v1/providers/{provider}/controller
POST /api/v1/providers/{provider}/bridge
POST /api/v1/providers/{provider}/send
GET  /api/v1/providers/request/{request_id}
POST /api/v1/providers/{provider}/disconnect

POST /api/v1/events/publish
```

---

# 29. وضعیت ChatGPT WebView

ChatGPT WebView در Flutter قابل اتصال است.

URL اولیه:

```text
https://chat.openai.com
```

در تست، صفحه به:

```text
https://chatgpt.com/
```

redirect می‌شود.

Login/session از WebView استفاده می‌کند.

ارسال Prompt به WebView قبلاً موفق شده است.

---

# 30. مشکل مهم Response Capture

Response فعلی WebView هنوز قابل اعتماد نیست.

نمونه Responseهای قبلی:

```text
Data analysis isn't available right now...
```

```text
I can’t create the file right now because the file-generation tool is unavailable.
```

و یک تست حتی این را برگرداند:

```text
Analyzing
```

این نشان می‌دهد که Response Capture ممکن است قبل از کامل شدن پاسخ، یک متن موقت را به عنوان Response نهایی تشخیص دهد.

بنابراین:

> `execution_completed` نباید صرفاً با اولین تغییر متن صفحه صادر شود.

---

# 31. مشکل مهم Response Parser

فایل:

```text
backend/agent/response_parser.py
```

نسخه فعلی فقط متن را clean/extract می‌کند.

قابلیت فعلی:

```text
dict["response"]
dict["text"]
string
HTML cleanup
```

اما هنوز خروجی Provider را به صورت ساختاری تفکیک نمی‌کند.

---

# 32. نیاز اصلی Response Parser

این بخش یکی از مهم‌ترین کارهای باقی‌مانده است.

Provider ممکن است پاسخی شبیه این بدهد:

```text
حتماً. این فایل را باید ایجاد کنیم.

```python
print("hello")
```

سپس این command را اجرا کن:

```bash
python main.py
```

فایل باید در:
src/main.py
قرار بگیرد.
```
```

برنامه باید تشخیص دهد:

```text
Explanation
↓
نادیده گرفته شود برای execution

Code
↓
استخراج شود

Command
↓
استخراج شود

File Path
↓
تشخیص داده شود

Action
↓
ساخته شود
```

---

بخش ۳۳ فعلی را کامل حذف کن و کل این بخش را جایگزین کن:

```md


# 33. معماری مورد نیاز برای Task Understanding و Response Processing


سیستم دارای دو مسیر اصلی پردازش است:

1. User Task Understanding
2. Provider Response Processing

```
این دو مسیر در نهایت به یک نقطه مشترک می‌رسند:

```text
ActionRequest
        ↓
Action Validator
        ↓
Action Executor
        ↓
Local Agent Execution
```

---

# 33.1 مسیر User Task Understanding

هدف:

تبدیل مستقیم درخواست کاربر به ActionRequest بدون وابستگی به زبان خاص.

هیچ Rule جداگانه برای زبان‌ها نباید وجود داشته باشد:

```text
Persian rules
English rules
French rules
German rules
...
```

تمام زبان‌ها باید از یک Semantic Layer عبور کنند.

معماری:

```text
User Task
        ↓
Semantic Analyzer
        ↓
Structured Intent
        ↓
Action Mapper
        ↓
ActionRequest[]
        ↓
Action Planner
        ↓
Action Validator
        ↓
Action Executor
        ↓
Local Agent
```

## Semantic Analyzer

مسئولیت‌ها:

```text
Language Understanding
Intent Detection
Entity Extraction
Operation Detection
Parameter Extraction
```

ورودی:

```text
Natural Language Task
```

خروجی نمونه:

```json
{
  "intent": "file_operation",
  "requires_execution": true,
  "operations": [
    {
      "type": "create_file",
      "parameters": {
        "path": "test_agent.py",
        "content": "print('Hello Agent')"
      }
    }
  ]
}
```

---

## Action Mapper

مسئولیت:

تبدیل Structured Intent به ActionRequest.

مسیر:

```text
Structured Intent
        ↓
ActionRequest
```

نمونه Actionها:

```text
create_file
write_file
read_file
delete_file
move_file
create_directory
command
```

---

## Action Planner

مسئولیت:

```text
Action orchestration
Local deterministic planning
Execution ordering
```

Action Planner مسئول موارد زیر نیست:

```text
Language parsing
Translation
Intent understanding
Semantic extraction
```

---

## Action Validator

یک مرحله امنیتی مستقل قبل از اجرا است.

مسئولیت‌ها:

```text
Path validation
Workspace boundary check
Allowed action validation
Command policy validation
Parameter validation
```

مسیر اجباری:

```text
ActionRequest
        ↓
ActionValidator
        ↓
ActionExecutor
```

هیچ Action بدون Validation نباید اجرا شود.

---

```md
# 33.2 مسیر Provider Response Processing


هدف:

تبدیل پاسخ خام Provider به ساختار استاندارد قابل پردازش توسط Local Agent.

Provider مسئول اجرای مستقیم Action نیست.

Provider فقط یک پاسخ آزاد تولید می‌کند و Agent Core مسئول تحلیل، استخراج و اجرای Actionها است.

```
معماری:

```text
Raw Provider Response
        ↓
Response Parser
        ↓
Structured Provider Response
        ↓
Semantic Response Analyzer
        ↓
Action Extractor
        ↓
Action Validator
        ↓
ActionRequest[]
        ↓
Orchestrator
        ↓
Action Executor
```

---

## Structured Provider Response

خروجی استاندارد شده از پاسخ Provider:

```text
StructuredProviderResponse

 ├── explanation
 ├── code_blocks[]
 ├── commands[]
 ├── file_operations[]
 ├── suggested_actions[]
 └── metadata
```

توضیح:

```text
explanation
        ↓
توضیح متنی Provider


code_blocks[]
        ↓
قطعه‌های کد استخراج شده


commands[]
        ↓
دستورهای قابل اجرا


file_operations[]
        ↓
عملیات مربوط به فایل‌ها


suggested_actions[]
        ↓
Actionهای پیشنهادی برای بررسی بیشتر
```

---

## Semantic Response Analyzer

هدف:

تحلیل پاسخ Provider بدون وابستگی به زبان خروجی.

نمونه:

````text
Provider Response

"Create a file named app.py with this content:
print('hello')"


یا:

"یک فایل به نام app.py ایجاد کن و این کد را داخل آن قرار بده"

یا:

"Créez un fichier app.py contenant ce code"


همه باید به یک Intent داخلی تبدیل شوند:

```text
Structured Intent

{
    "intent": "file_operation",
    "operations": [
        {
            "type": "create_file",
            "parameters": {
                "path": "app.py",
                "content": "print('hello')"
            }
        }
    ]
}
````

---

## Action Extraction

تبدیل Structured Response و Semantic Intent به ActionRequest:

```text
code_blocks
        ↓
file operation


commands
        ↓
command action


file_operations
        ↓
create/write/delete/move actions


Structured Intent
        ↓
ActionRequest[]
```

---

## Validation Layer

قبل از اجرای هر Action:

```text
ActionRequest
        ↓
ActionValidator
        ↓
Approved Action
        ↓
ActionExecutor
```

Validation مسئول بررسی:

```text
- action type
- required parameters
- filesystem safety
- command safety
- workspace boundaries
```

---

هدف نهایی:

```text
User Request
        ↓
Provider Routing
        ↓
Provider Response
        ↓
Response Processing Layer
        ↓
Structured Intent
        ↓
ActionRequest
        ↓
Validation
        ↓
Local Agent Execution
        ↓
Workspace Change
```


---

# 33.3 مسیر کامل سیستم

```text
User Request
        ↓
Task Understanding
        ↓
Semantic Analysis Layer
        ↓
Structured Intent
        ↓
Action Mapping
        ↓
Provider Routing (در صورت نیاز)
        ↓
Provider Response
        ↓
Response Processing
        ↓
Action Extraction
        ↓
Action Validation
        ↓
Local Agent Execution
        ↓
Workspace / Filesystem
```

اصول معماری:

```text
Semantic Layer
        |
        |  فهم زبان و Intent
        v

Action Layer
        |
        |  اجرای عملیات مشخص
        v

Execution Layer
        |
        |  تغییر واقعی سیستم
        v

Workspace
```

هیچ خروجی از:

```text
Provider
Semantic Analyzer
Action Mapper
```

نباید بدون عبور از:

```text
Action Validator
```

اجرا شود.

```

```


---

# 33.4 Internal Agent Protocol Evolution

Internal Agent Protocol نباید فقط یک فرمت خروجی Provider باشد.

این Protocol باید قرارداد داخلی بین Componentهای Agent باشد:

```text
User Request
        ↓
Task Intent
        ↓
Provider Task
        ↓
Provider Response
        ↓
Semantic Interpretation
        ↓
Executable Actions
```

Provider ممکن است Protocol را رعایت نکند، اما Semantic Analyzer باید بتواند پاسخ آزاد Provider را به Protocol داخلی تبدیل کند.

---

# 33.5 Decision Rules

Semantic Analyzer باید بتواند تشخیص دهد:

## فقط پاسخ متنی:

```text
No Action
```

مثال:

"هوش مصنوعی چیست؟"

نتیجه:

```json
{
 "requires_execution": false
}
```

---

## تولید کد برای فایل:

مثال:

"این کد را در main.py قرار بده"

نتیجه:

```text
write_file
```

---

## دستور Terminal:

مثال:

"npm install اجرا کن"

نتیجه:

```text
command
```

---

## ترکیب چند عملیات:

مثال:

"یک پروژه بساز، فایل‌ها را ایجاد کن و تست اجرا کن"

نتیجه:

```text
create_directory
create_file
write_file
command
```

---

# 33.6 Safety Boundary

حتی Semantic Analyzer اجازه اجرای مستقیم ندارد.

مسیر اجباری:

```text
Semantic Analyzer
        ↓
ActionRequest
        ↓
ActionValidator
        ↓
Policy Check
        ↓
ActionExecutor
```

هیچ خروجی مدل زبانی نباید مستقیماً اجرا شود.

---

# 33.7 Current Development Priority Update

اولویت توسعه تغییر می‌کند:

قبلی:

```text
ResponseParser
        ↓
ActionExtractor
        ↓
ActionValidator
```

جدید:

```text
ResponseParser
        ↓
Semantic Analyzer
        ↓
Structured Provider Intent
        ↓
ActionExtractor
        ↓
ActionValidator
        ↓
ActionExecutor
```

---

# 34. اصل امنیتی Action Extraction

هیچ متن Provider نباید مستقیماً execute شود.

این اشتباه است:

```text
Provider response
 ↓
subprocess.run(...)
```

روش درست:

```text
Provider response
 ↓
Parser
 ↓
Structured output
 ↓
Validator
 ↓
Policy check
 ↓
ActionRequest
 ↓
ActionExecutor
```

برای Commandها باید policy وجود داشته باشد.

---

# 35. Local Agent و AI Provider باید جدا بمانند

مسئولیت‌ها:

### AI Provider

```text
reasoning
planning
coding
research
analysis
decision
```

### Local Agent

```text
filesystem
terminal
git
workspace
process execution
validation
```

این جداسازی باید حفظ شود.

---

# 36. مشکل Routing فعلی

Endpoint:

```text
POST /api/v1/providers/{provider}/send
```

فعلاً Provider موجود در URL را به صورت کامل به Routing منتقل نمی‌کند.

در پیاده‌سازی فعلی، RequestWorker با:

```text
capability = coding
```

اجرا می‌شود و AIRouter ممکن است Provider دیگری را انتخاب کند.

بنابراین:

```text
/providers/chatgpt_web/send
```

نباید باعث شود Router به دلایل دیگر Provider دیگری را انتخاب کند، مگر اینکه endpoint عمداً حالت routing آزاد را درخواست کرده باشد.

---

# 37. مشکل موفقیت کاذب

در API فعلی، دریافت یک Response از WebView لزوماً به معنی موفقیت اجرای Task نیست.

این دو باید از هم جدا باشند:

```text
provider_response_received
```

و:

```text
task_execution_completed
```

مثلاً اگر ChatGPT بگوید:

```text
I can't create the file because the tool is unavailable.
```

این Response دریافت شده است، اما Task موفق نشده است.

پس:

```text
HTTP / Provider success
≠
Task success
```

---

# 38. مشکل Provider send signature

`BaseAIProvider` انتظار دارد:

```python
send(message: str, request_id: str)
```

اما بعضی Providerهای فعلی هنوز امضای متفاوت دارند و فقط:

```python
send(prompt)
```

دارند.

Providerهای زیر باید با interface واحد هماهنگ شوند:

```text
claude_web
gemini_web
copilot_web
perplexity_web
```

ChatGPT در نسخه فعلی با interface جدید هماهنگ‌تر است.

---

# 39. مشکل Capability Source

Capabilityها نباید در چند جای مستقل تعریف شوند.

هدف:

```text
Provider definition
        ↓
Capabilities
        ↓
Registry
        ↓
Router
```

یک source of truth باید ایجاد شود.

---

# 40. Componentهای قدیمی / نیازمند بررسی

در پروژه abstractionهای مختلفی وجود دارد.

از جمله:

```text
agent/providers/base.py
agent/providers/core/base_provider.py
```

همچنین componentهایی مثل:

```text
CapabilityMapper
TaskClassifier
TaskExecutor
ContextRouter
```

وجود دارند اما همه آنها در مسیر اصلی فعلی استفاده نمی‌شوند.

قبل از حذف آنها باید usage آنها بررسی شود.

---

# 41. Project Context

فایل مرتبط:

```text
backend/agent/context/project_context.py
```

برای نگهداری context مربوط به Project استفاده می‌شود.

هدف نهایی:

```text
Project Memory
   ↓
All Providers
   ↓
Shared context
```

یعنی Providerها نباید context کاملاً جدا و بی‌خبر از یکدیگر داشته باشند.

---

# 42. Session Storage

مسیر:

```text
backend/agent/storage/providers/
```

فایل مهم:

```text
session_store.py
```

برای نگهداری اطلاعات session/provider در معماری پروژه در نظر گرفته شده است.

هدف:

```text
Provider
 ↓
WebView Login
 ↓
Session
 ↓
Persistence
```

تا login کاربر تا حد امکان حفظ شود.

---

# 43. کارهای انجام‌شده

تا این مرحله موارد زیر انجام شده‌اند:

```text
[✓] FastAPI backend
[✓] Workspace Manager
[✓] Workspace path configuration
[✓] Secure filesystem paths
[✓] File read
[✓] File write
[✓] File delete
[✓] File move
[✓] Directory creation
[✓] Workspace scan
[✓] Workspace search

[✓] Action model
[✓] Action registry
[✓] Action executor
[✓] Orchestrator
[✓] Action planner component exists

Note:
ActionPlanner has been changed architecturally:
- no natural language understanding
- no language parsing
- only deterministic action orchestration


[✓] Local filesystem pipeline

[✓] Request state
[✓] Request worker
[✓] Execution engine

[✓] Provider manager
[✓] Provider registry
[✓] AI router
[✓] Provider health abstraction
[✓] Provider bridge
[✓] Event manager

[✓] Flutter desktop
[✓] Flutter WebView
[✓] Flutter bridge server
[✓] WebView → Backend communication

[✓] ChatGPT WebView connection
[✓] Prompt injection into ChatGPT
[✓] Response observation prototype
[✓] Basic response event flow

[✓] SemanticAnalyzer component
[✓] ActionMapper component
[✓] ActionRequest model
[✓] Local execution pipeline
```
موارد باقی‌مانده:

```text
[ ] Connect SemanticAnalyzer into ExecutionEngine main flow

[ ] Replace direct natural language processing inside ActionPlanner

[ ] Add ActionValidator as independent security layer

[ ] Complete multilingual task flow

[ ] End-to-end test:

User language
        ↓
Semantic Intent
        ↓
ActionRequest
        ↓
Validation
        ↓
Local Action
        ↓
Filesystem change
```
---

# 44. کارهای باقی‌مانده — ترتیب فعلی

## مرحله 1 — Response Processing

اولین کار اصلی:

```text
ResponseParser
```

باید از text cleaner به structured parser تبدیل شود.

باید بتواند حداقل تشخیص دهد:

```text
explanation
code
command
path
file operation
```

---

## مرحله 2 — Action Extraction

ساخت component:

```text
ActionExtractor
```

ورودی:

```text
StructuredProviderResponse
```

خروجی:

```text
ActionRequest[]
```

---

## مرحله 3 — Action Validation

قبل از اجرا:

```text
ActionValidator
```

باید:

- path را بررسی کند
- Workspace boundary را بررسی کند
- Action مجاز باشد
- command policy را بررسی کند
- parameters معتبر باشند

---

## مرحله 4 — اتصال Provider Response به Local Agent

مسیر باید تبدیل شود به:

```text
Provider
 ↓
ResponseParser
 ↓
ActionExtractor
 ↓
ActionValidator
 ↓
Orchestrator
 ↓
ActionExecutor
 ↓
Filesystem
```

---

## مرحله 5 — اصلاح Response Capture

WebView نباید:

```text
Analyzing
Thinking
Loading
Typing
```

را به عنوان Response نهایی ثبت کند.

باید Response کامل و پایدار تشخیص داده شود.

---

## مرحله 6 — اصلاح Routing

`/{provider}/send` باید Provider مشخص‌شده را واقعاً هدف قرار دهد.

---

## مرحله 7 — اصلاح Provider Interfaces

تمام Providerها باید interface یکسان داشته باشند:

```python
send(message, request_id)
```

---

## مرحله 8 — Capability Source of Truth

Capabilityها باید یک منبع مرکزی داشته باشند.

---

## مرحله 9 — Multi Provider Execution

بعد از پایدار شدن یک Provider:

```text
Task
 ↓
Classification
 ↓
Multiple Providers
 ↓
Responses
 ↓
Aggregation
 ↓
Decision
 ↓
Local Actions
```

---

## مرحله 10 — Provider Fallback

اگر Provider:

```text
rate limited
unavailable
disconnected
error
```

شد:

```text
ProviderHealth
 ↓
remove from pool
 ↓
select fallback
```

و بعد از recovery دوباره وارد Pool شود.

---

## مرحله 11 — Shared Project Memory

تمام Providerها باید به context مشترک Project دسترسی داشته باشند.

---

## مرحله 12 — Git / Terminal

بعد از تثبیت Action pipeline:

```text
run command
git status
git diff
git add
git commit
git branch
```

باید با policy و sandbox مناسب اضافه شوند.

---

# 45. وضعیت فعلی تست Provider

ChatGPT WebView توانسته Prompt را دریافت کند.

اما Response capture هنوز production-ready نیست.

نمونه تست موفق ارتباط:

```text
hello
```

Response از WebView دریافت شده است.

اما متن دریافت‌شده ممکن است شامل UI/history artifact باشد.

---

# 46. چیزی که نباید انجام شود

### نباید:

```text
AI WebView
 ↓
direct filesystem write
```

### نباید:

```text
Raw AI text
 ↓
execute command
```

### نباید:

```text
First changed text
 ↓
execution_completed
```

### نباید:

```text
Provider response received
 ↓
task success = true
```

---

# 47. تعریف موفقیت واقعی Task

Task فقط زمانی موفق است که:

```text
Provider response
        ↓
valid actions extracted
        ↓
actions validated
        ↓
actions executed
        ↓
all required actions successful
```

در غیر این صورت باید وضعیت مناسب برگردد:

```text
failed
partial
blocked
provider_error
validation_error
timeout
no_provider_available
```

---

# 48. وضعیت اجرای دستورات

Backend:

```text
cd /Users/milad/Documents/Develop/myagent/backend
```

اجرای Backend:

```bash
uvicorn main:app --reload --port 8765
```

Flutter:

```text
cd /Users/milad/Documents/Develop/myagent/desktop
```

اجرای Flutter:

```bash
flutter run -d macos
```

Workspace:

```text
/Users/milad/Documents/Develop/test
```

---

# 49. قرارداد کاری برای ادامه توسعه

در ادامه هر مرحله باید به این شکل انجام شود:

```text
1. یک فایل/Component مشخص انتخاب شود.
2. محتوای فعلی آن بررسی شود.
3. تغییر حداقلی انجام شود.
4. py_compile / flutter analyze یا تست مرتبط اجرا شود.
5. تست واقعی انجام شود.
6. فقط بعد از موفقیت مرحله بعد شروع شود.
```

اگر فایلی تغییر می‌کند، نسخه کامل فایل اصلاح‌شده باید قابل ارائه باشد.

---

# 50. قانون تشخیص قدم بعدی

وقتی این Document به عنوان Context پروژه خوانده می‌شود، قدم بعدی باید بر اساس آخرین وضعیت واقعی پروژه انتخاب شود.

اولویت فعلی:

```text
ActionValidator
        ↓
ActionExecutor Integration
        ↓
Provider Response → Local Agent End-to-End Test
```

اما قبل از تغییر هر فایل، باید نسخه فعلی همان فایل بررسی شود.

---

# 51. آخرین نقطه توسعه

آخرین فایل‌های بررسی‌شده:

```text
agent/actions/executor.py
agent/actions/registry.py
agent/actions/create_file.py
agent/actions/write_file.py
agent/filesystem.py
agent/orchestrator.py
api/providers.py
agent/execution/request_worker.py
agent/execution/execution_engine.py
```

آخرین فایل بررسی‌شده از نظر محتوا:

```text
agent/execution/execution_engine.py
```

فایل بعدی که برای ادامه بررسی در صف بود:

```text
agent/execution/provider_bridge.py
```

---

# 52. آخرین تصمیم معماری

تصمیم مهم پروژه:

> ساخت و ویرایش واقعی فایل‌ها و پوشه‌ها باید توسط Local Agent انجام شود، نه WebViewهای هوش مصنوعی.

Provider فقط:

```text
Reason
Plan
Generate code
Generate commands
Return decision
```

و Local Agent:

```text
Validate
Execute
Track
Report
```

را انجام می‌دهد.

---

# 53. معماری نهایی مورد انتظار

```text
                    ┌─────────────────────┐
                    │       User          │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │   Flutter Desktop   │
                    └──────────┬──────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
              ▼                ▼                ▼
          ChatGPT           Claude           Gemini
          WebView            WebView          WebView
              │                │                │
              └────────────────┼────────────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │    Agent Core       │
                    │                     │
                    │ Task Classification │
                    │ Planning            │
                    │ Routing             │
                    │ Scheduling          │
                    │ Aggregation         │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ Response Processing │
                    │                     │
                    │ Parse               │
                    │ Extract             │
                    │ Validate            │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │    Local Agent      │
                    │                     │
                    │ Actions             │
                    │ Filesystem          │
                    │ Terminal            │
                    │ Git                 │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │      Workspace      │
                    └─────────────────────┘
```

---

# 54. خلاصه وضعیت برای شروع Chat جدید

این پروژه یک Coding Agent چند-Provider است.

Backend در:

```text
/Users/milad/Documents/Develop/myagent/backend
```

Flutter در:

```text
/Users/milad/Documents/Develop/myagent/desktop
```

Workspace:

```text
/Users/milad/Documents/Develop/test
```

Backend:

```text
127.0.0.1:8765
```

Flutter Bridge:

```text
127.0.0.1:9876
```

Local filesystem pipeline قبلاً ساخته و تست شده است.

Provider WebView pipeline نیز ساخته شده و ChatGPT WebView قابل ارسال Prompt است.

مشکل اصلی فعلی:

```text
AI Response
 ↓
باید explanation / code / command / file operation تشخیص داده شود
 ↓
به ActionRequest تبدیل شود
 ↓
Validate شود
 ↓
توسط Local Agent اجرا شود
```

اولویت فعلی:

```text
ActionValidator
        ↓
ActionExecutor Integration
        ↓
Provider Response → Local Agent End-to-End Test
```

هیچ Provider نباید مستقیماً فایل سیستم را تغییر دهد.

---

# 55. وضعیت اعتبار Document

این Document باید در هر تغییر معماری مهم به‌روزرسانی شود.

نام پیشنهادی:

```text
MYAGENT_PROJECT_CONTEXT.md
```

این فایل باید مرجع اصلی برای تشخیص:

```text
Project Goal
Architecture
Current State
Completed Work
Known Problems
Remaining Work
Next Development Step
```

باشد.

---

# 2026-09-04 — وضعیت به‌روزشده پیاده‌سازی

## تغییرات انجام‌شده

### 1. ResponseParser
فایل:
`backend/agent/response_parser.py`

به‌روزرسانی شد و اکنون:
- پاسخ خام Provider را استخراج و پاک‌سازی می‌کند.
- خروجی استاندارد شامل `success`, `text`, `actions`, `metadata`, `raw` تولید می‌کند.
- JSON و JSON داخل code fence را تشخیص می‌دهد.
- Actionهای تکی و چندتایی را استخراج می‌کند.

تست Compile با موفقیت انجام شد.

### 2. ActionExtractor
فایل جدید:
`backend/agent/actions/extractor.py`

پیاده‌سازی شد.

وظایف:
- تبدیل پاسخ متنی/ساختاریافته Provider به `ActionRequest`.
- پشتیبانی از یک Action یا چند Action.
- پشتیبانی از `parameters`.
- پشتیبانی از پارامترهای مستقیم داخل Action object.

نمونه تست چند Action با موفقیت انجام شد و خروجی صحیح `ActionRequest` تولید شد.

### 3. ProviderBridge
فایل:
`backend/agent/execution/provider_bridge.py`

بازطراحی شد و اکنون:
- Provider را از `ProviderRegistry` دریافت می‌کند.
- اتصال Provider را بررسی می‌کند.
- Eventهای `provider_started`, `provider_response`, `provider_error` را منتشر می‌کند.
- پاسخ Provider را با `ResponseParser` پردازش می‌کند.
- Actionها را با `ActionExtractor` استخراج می‌کند.
- خروجی استاندارد شامل `result`, `actions`, `metadata` و `raw` برمی‌گرداند.
- خطاهای Provider را به خروجی استاندارد تبدیل می‌کند.

### 4. ExecutionEngine
فایل:
`backend/agent/execution/execution_engine.py`

بازطراحی شد و اکنون:
- دیگر منتظر Event ساختگی/مستقیم `execution_completed` نمی‌ماند.
- نتیجه `ProviderBridge` را مستقیماً مصرف می‌کند.
- امکان مشخص‌کردن Provider با `provider_name` اضافه شده است.
- خروجی موفق و ناموفق استاندارد شده است.
- `actions`, `metadata` و `raw` را حفظ می‌کند.
- Eventهای `execution_started`, `execution_result_ready` و `execution_failed` را مدیریت می‌کند.

### 5. تست Compile
Compile بخش‌های اصلی پروژه بدون خطا انجام شده است:
- `agent/*.py`
- `agent/actions/*.py`
- `agent/execution/*.py`
- `agent/router/*.py`
- `agent/context/*.py`
- `agent/events/*.py`
- `agent/storage/*.py`
- `agent/storage/providers/*.py`
- `agent/providers/*.py`
- `agent/providers/core/*.py`
- `api/*.py`

## وضعیت فعلی معماری اجرایی

```text
User Task
   ↓
Planner / Task Pipeline
   ↓
AIRouter
   ↓
ProviderBridge
   ↓
Provider.send()
   ↓
ResponseParser
   ↓
ActionExtractor
   ↓
ActionRequest
   ↓
[مرحله بعدی]
Action Validation
   ↓
ActionExecutor
   ↓
Filesystem / Terminal / Workspace
```

## مرحله فعلی پروژه

زیرساخت دریافت پاسخ Provider و استخراج Action از آن آماده شده است.

گام بعدی:

`ActionRequest → Validation → ActionExecutor`

هدف این مرحله:
- اعتبارسنجی Actionهای استخراج‌شده قبل از اجرا.
- اطمینان از معتبر بودن نام Action و پارامترهای آن.
- عبور Action معتبر از مسیر موجود `ActionExecutor`.
- اتصال این مسیر به اجرای واقعی روی Workspace.

## نکته مهم

اتصال کامل و نهایی مسیر زیر هنوز به‌صورت End-to-End با پاسخ واقعی Provider تکمیل نشده است:

`Provider Response → ResponseParser → ActionExtractor → ActionValidator → ActionExecutor`

همچنین اصلاحات فعلی باید در ادامه با مسیر واقعی `api/providers.py` یکپارچه شوند تا Provider انتخاب‌شده توسط درخواست، واقعاً همان Provider اجراکننده باشد.


# 2026-09-06 — اصلاح معماری اجرایی

تصمیم نهایی معماری:

Providerهای هوش مصنوعی هیچ عملیات واقعی روی سیستم کاربر انجام نمی‌دهند.

مسیر اجرایی نهایی:

```text
Provider Response
        ↓
Response Analysis
        ↓
Code / Command / File Operation Extraction
        ↓
ActionRequest
        ↓
Action Validation
        ↓
Local Agent Execution
        ↓
Workspace Result
```

مسئولیت‌ها:

```text
AI Provider:
- reasoning
- planning
- coding
- analysis
- response generation

Agent Core:
- response parsing
- action extraction
- validation
- orchestration

Local Agent:
- filesystem
- terminal
- git
- workspace changes
```
بله، باید فایل `MYAGENT_PROJECT_CONTEXT_UPDATED.md` را بروزرسانی کنیم، چون تصمیم معماری جدید یک تغییر مهم است.

طبق سند فعلی، بخش Semantic Analysis Layer از قبل وجود دارد، اما وضعیت فعلی پروژه یک نکته جدید اضافه کرده است:

* `ActionPlanner` فعلی فقط commandهای ساختاریافته انگلیسی را می‌فهمد. 
* تست واقعی نشان داد ورودی طبیعی چندزبانه نباید مستقیم وارد `ActionPlanner` شود.
* معماری صحیح این است که فهم زبان و استخراج intent قبل از Planner انجام شود.
* بنابراین `ActionPlanner` نباید مسئول درک زبان باشد؛ باید فقط یک executor planning داخلی برای ActionRequestهای normalize شده باشد.

این تغییر باید در Document ثبت شود.

محل فایل:

```bash
cd /Users/milad/Documents/Develop/myagent
```

فایل:

```text
MYAGENT_PROJECT_CONTEXT_UPDATED.md
```

من بخش جدید زیر را به انتهای فایل اضافه می‌کنم:

````md

# 56. Semantic Task Understanding Architecture Update

## تصمیم معماری جدید — 2026-09-08

در تست‌های عملی مشخص شد که `ActionPlanner` فعلی فقط commandهای rule-based انگلیسی را پردازش می‌کند.

نمونه:

ورودی:

```text
create file test_agent.py with content print("Hello Agent")
````

تبدیل می‌شود به:

```text
ActionRequest(
    name="create_file",
    parameters={
        "path": "test_agent.py",
        "content": "print('Hello Agent')"
    }
)
```

اما ورودی طبیعی:

```text
فایل test_agent.py را ایجاد کن و این محتوا را داخل آن قرار بده
```

بدون ترجمه یا semantic normalization قابل پردازش نیست.

---

## تصمیم جدید

`ActionPlanner` نباید مسئول فهم زبان طبیعی باشد.

نباید برای هر زبان rule جدا ساخته شود:

```text
Persian rules
English rules
French rules
German rules
...
```

این روش قابل توسعه نیست.

---

## معماری جدید Task Processing

مسیر جدید:

```text
User Task
        |
        v
Semantic Analyzer
        |
        v
Structured Intent
        |
        v
Action Mapper
        |
        v
ActionRequest
        |
        v
Action Planner / Validator
        |
        v
Action Executor
        |
        v
Local Agent
```

---

## مسئولیت Componentها

### Semantic Analyzer

مسئول:

```text
Language Understanding
Intent Detection
Entity Extraction
Operation Detection
Parameter Extraction
```

ورودی:

```text
Natural Language Task
```

خروجی:

```json
{
  "intent": "file_operation",
  "requires_execution": true,
  "operations": [
    {
      "type": "create_file",
      "parameters": {
        "path": "test_agent.py",
        "content": "print('Hello Agent')"
      }
    }
  ]
}
```

---

### ActionMapper

مسئول:

```text
Structured Intent
        |
        v
ActionRequest
```

مثال:

```text
create_file
write_file
delete_file
move_file
command
```

---

### ActionPlanner

از این پس:

مسئول:

```text
Action orchestration
Local deterministic planning
Execution ordering
```

است.

ActionPlanner نباید:

```text
Language parsing
Translation
Intent understanding
```

انجام دهد.

---

## پشتیبانی چندزبانه

پس از این تغییر:

تمام زبان‌ها از یک مسیر عبور می‌کنند:

```text
French
English
Persian
Japanese
German
        |
        v
Semantic Analyzer
        |
        v
Internal Agent Protocol
        |
        v
Local Execution
```

زبان کاربر نباید روی Action Layer تاثیر بگذارد.

---

## تغییر اولویت توسعه

اولویت قبلی:

```text
Improve ActionPlanner rules
```

حذف می‌شود.

اولویت جدید:

```text
Semantic Analyzer
        ↓
Structured Intent
        ↓
ActionMapper
        ↓
ActionValidator
        ↓
ExecutionEngine Integration
```

---

## وضعیت فعلی

پیاده‌سازی‌های موجود:

```text
[✓] SemanticAnalyzer component exists
[✓] ActionMapper component exists
[✓] ActionRequest model exists
[✓] ActionExecutor exists
[✓] Local filesystem execution works
```

نیاز باقی‌مانده:

```text
[ ] Connect SemanticAnalyzer into ExecutionEngine main flow
[ ] Remove dependency on natural language rules inside ActionPlanner
[ ] Validate multilingual task flow
[ ] End-to-end test:
    User language
        ↓
    Semantic Intent
        ↓
    Local Action
        ↓
    Filesystem change
```

---

---

# 2026-09-08 — Provider Response Pipeline Integration Status Update

## تغییرات انجام‌شده

در ادامه اصلاحات معماری Response Processing، مسیر Provider Response تا Local Execution تست و پایدار شد.

### 1. ExecutionEngine اصلاح شد

فایل:

```text
backend/agent/execution/execution_engine.py
```

تغییر معماری:

```python
force_provider_execution = provider_name is not None
```

اگر Provider مشخص باشد، مسیر اجرا مستقیم به Provider انتخاب‌شده منتقل می‌شود و Planner محلی برای انتخاب مسیر اجرا دخالت نمی‌کند.

مسیر:

```text
User Task
    ↓
ExecutionEngine
    ↓
Specified Provider
    ↓
ProviderBridge
```

---

# Provider Response → Action Execution Pipeline

مسیر فعلی:

```text
Provider
    ↓
ProviderBridge
    ↓
ResponseParser
    ↓
SemanticAnalyzer
    ↓
Action Extraction
    ↓
ResponsePipeline
    ↓
ActionRequest
    ↓
ActionExecutor
    ↓
Workspace
```

---

# 2. تست End-to-End موفق Provider Action

تست موفق:

```text
create file provider_pipeline_real_test2.py with content print("REAL PIPELINE OK")
```

نتیجه:

```text
Provider Response
        ↓
create_file Action استخراج شد
        ↓
ActionExecutor
        ↓
Filesystem
        ↓
File Created
```

---

# 3. تست JSON Action موفق

تست JSON action با موفقیت اجرا شد:

```text
create_file
filename
content
```

به ActionRequest تبدیل شد و فایل واقعی ایجاد شد.

---

# 4. ActionExtractor

فایل:

```text
backend/agent/actions/extractor.py
```

پشتیبانی فعلی:

```text
JSON object
JSON array
actions[]
action/name fields
parameters object
direct parameters
```

---

# 5. وضعیت Response Models

فایل:

```text
backend/agent/response/models.py
```

مدل اصلی:

```text
StructuredProviderResponse
```

شامل:

```text
explanation
code_blocks
commands
file_operations
metadata
raw
```

---

# 6. مشکلات کشف‌شده

## JSON بدون escaping صحیح

برخی Providerها JSON با quote داخلی نامعتبر تولید می‌کنند.

نیاز آینده:

```text
JSON repair layer
Validation before extraction
```

## Markdown JSON Response

گاهی WebView response capture پاسخ خالی برمی‌گرداند.

نیاز به اصلاح capture layer دارد.

---

# 7. وضعیت فعلی موفقیت Task

موفقیت واقعی:

```text
Provider Response
        ↓
Action Extraction
        ↓
Action Validation
        ↓
Action Execution
        ↓
Workspace Change
```

---

# 8. مرحله بعدی توسعه

تمرکز بعدی:

```text
Response Normalization Layer
```

کارهای باقی‌مانده:

```text
[ ] کامل کردن StructuredProviderResponse generation
[ ] حذف مسیرهای موازی Action Extraction
[ ] اضافه کردن JSON repair layer
[ ] تست code block extraction
[ ] تست command extraction
[ ] تست multi action response
[ ] استاندارد کردن Provider interface ها
```

---

# Current Development State Summary

```text
Provider WebView
        ✓

Provider Routing
        ✓

ProviderBridge
        ✓

Response Parsing
        ✓

JSON Action Extraction
        ✓

Action Execution
        ✓

Filesystem Integration
        ✓
```

اولویت فعلی توسعه:

```text
Response Normalization Layer
```

---

# 34. آخرین وضعیت توسعه - Response Pipeline و Execution Integration

تاریخ بروزرسانی:

```text
2026-09-08
```

## Response Layer پیاده سازی شده

ماژول‌های زیر ایجاد و تست شده‌اند:

```text
backend/agent/response/

parser.py
models.py
extractor.py
validator.py
pipeline.py
```

مسیر فعلی پردازش Response:

```text
Raw Provider Response
        ↓
ResponseParser
        ↓
StructuredProviderResponse
        ↓
ActionExtractor
        ↓
Response ActionValidator
        ↓
ActionRequest[]
```

---

# 35. StructuredProviderResponse

فایل:

```text
backend/agent/response/models.py
```

مدل استاندارد پاسخ Provider اکنون شامل موارد زیر است:

```text
StructuredProviderResponse

├── explanation
├── code_blocks
├── commands
├── file_operations
├── metadata
└── raw
```

قابلیت‌های اضافه شده:

```text
CodeBlock extraction
Command extraction
FileOperation extraction
Metadata preservation
Raw response preservation
```

---

# 36. ResponseParser

فایل:

```text
backend/agent/response/parser.py
```

قابلیت فعلی:

```text
dict response extraction
text normalization
markdown code block parsing
command parsing
JSON action parsing
```

فرمت JSON پشتیبانی شده:

```json
{
  "actions": [
    {
      "action": "create",
      "path": "test.py",
      "content": "print('hello')"
    }
  ]
}
```

تبدیل به:

```text
FileOperation
        ↓
ActionRequest
```

---

# 37. ActionExtractor

فایل:

```text
backend/agent/response/extractor.py
```

وظیفه:

تبدیل Response ساختاریافته به ActionRequest.

Mapping فعلی:

```text
create  → create_file
write   → write_file
delete  → delete_file
move    → move_file
```

Command:

```text
command string
        ↓
ActionRequest(command)
```

---

# 38. Response Action Validator

فایل:

```text
backend/agent/response/validator.py
```

وظیفه:

فیلتر Actionهای غیرقابل اجرا قبل از ورود به Execution Engine.

Validation فعلی:

```text
action name
required parameters
parameter type
required fields
```

---

# 39. Execution Engine Integration

فایل:

```text
backend/agent/execution/execution_engine.py
```

مسیر فعلی Provider Execution:

```text
Task
 ↓
AIRouter
 ↓
ProviderBridge
 ↓
Provider Response
 ↓
bridge_result.actions
 ↓
ActionRequest
 ↓
ActionExecutor
 ↓
Workspace
```

ExecutionEngine اکنون Actionهای استخراج شده از ProviderBridge را اجرا می‌کند.

خروجی Execution شامل:

```text
provider
result
actions
metadata
raw
semantic
```

---

# 40. ProviderBridge Integration

فایل:

```text
backend/agent/execution/provider_bridge.py
```

مسیر فعلی:

```text
Provider.send()
        ↓
ResponsePipeline
        ↓
Structured Response
        ↓
Extracted Actions
        ↓
Bridge Result
```

Bridge مسئول اجرای Action نیست.

فقط:

```text
Provider Response
        ↓
Normalization
        ↓
Action Preparation
```

را انجام می‌دهد.

---

# 41. تست‌های موفق فعلی

فرمان اجرا شده:

```bash
python -m unittest discover -s tests -v
```

نتیجه:

```text
Ran 15 tests
OK
```

تست‌های موفق:

```text
Action validation
Action execution
Trimmed action names
Unknown actions
Response parser
Code block extraction
Command extraction
Response pipeline structure
```

---

# 42. مشکل فعلی معماری که باید در مرحله بعد اصلاح شود

در حال حاضر دو مسیر Action Generation وجود دارد:

مسیر اول:

```text
Semantic Analyzer
        ↓
Action Mapper
        ↓
ActionRequest
```

مسیر دوم:

```text
Provider Response
        ↓
Response Parser
        ↓
ActionExtractor
        ↓
ActionRequest
```

هدف مرحله بعد:

ایجاد یک مسیر واحد:

```text
Any Source
        ↓
Structured Intent
        ↓
ActionRequest
        ↓
ActionPlanner
        ↓
ActionValidator
        ↓
ActionExecutor
```

---

# 43. مرحله بعدی توسعه

اولویت بعدی:

```text
Action Protocol Normalization
```

کارهای بعدی:

```text
[ ] حذف duplicate action generation
[ ] ایجاد Internal Agent Action Protocol
[ ] اضافه کردن تست multi-action response
[ ] اضافه کردن تست provider response به execution flow
[ ] اضافه کردن JSON repair برای پاسخ‌های خراب Provider
[ ] اتصال کامل Semantic Intent با Response Pipeline
```

---

# Current Development State Summary (Updated)

```text
Provider Architecture
        ✓

Provider Routing
        ✓

ProviderBridge
        ✓

ResponseParser
        ✓

StructuredProviderResponse
        ✓

Action Extraction
        ✓

Action Validation
        ✓

ExecutionEngine Action Integration
        ✓

Unit Tests
        ✓
```

اولویت فعلی توسعه:

```text
Internal Agent Action Protocol
```

---

# 2026-09-08 — Execution Pipeline Validation Update

## تغییرات انجام‌شده در این مرحله

در این مرحله مسیر کامل اجرای Task از API تا Local Agent و همچنین مسیر تحلیل پاسخ Provider تست و تایید شد.

## 1. Local Execution Pipeline

مسیر زیر با تست واقعی موفق شد:

```text
Task API
    ↓
TaskRunner
    ↓
RequestWorker
    ↓
ExecutionEngine
    ↓
ActionPlanner
    ↓
ActionExecutor
    ↓
Filesystem
```

تست موفق:

```text
ایجاد فایل test_agent.txt با محتوای hello
```

نتیجه:

```text
create_file action
        ↓
file created successfully
```

---

## 2. Provider Response Processing Pipeline

مسیر زیر پیاده‌سازی و تست شد:

```text
Provider Response
        ↓
ResponsePipeline
        ↓
SemanticAnalyzer
        ↓
ActionMapper
        ↓
ActionRequest
        ↓
ActionValidator
        ↓
ActionExecutor
```

تست موفق:

```text
فایل provider_flow_test.txt را بساز.
content: hello from provider
```

خروجی:

```text
ActionRequest(
    name="create_file",
    parameters={
        "path": "provider_flow_test.txt"
    }
)
```

---

## 3. ExecutionEngine Provider Flow

تغییر معماری:

اگر `provider_name` مشخص باشد:

```text
User Task
    ↓
ExecutionEngine
    ↓
Specified Provider
    ↓
ProviderBridge
```

و مسیر Local Planner برای انتخاب اجرا دخالت نمی‌کند.

---

## 4. تست‌های نهایی فعلی

تعداد تست‌های موفق:

```text
20 tests

OK
```

شامل:

```text
Action validation
Action execution
Execution engine flow
Pipeline execution flow
Provider response pipeline
Semantic action extraction
Response parsing
```

---

## وضعیت فعلی معماری

هر دو مسیر اصلی پروژه فعال هستند:

```text
                 Task
                  |
                  v
            ExecutionEngine
             /          \
            /            \
           v              v
    Local Actions     AI Provider
           |              |
           |              v
           |       Response Analysis
           |              |
           +-------> ActionRequest
                          |
                          v
                   ActionExecutor
                          |
                          v
                    Workspace
```

---

## کارهای باقی‌مانده اولویت‌دار

```text
[ ] ثبت کامل نتیجه Execution در ProjectContext
[ ] بهبود Response Capture در WebView
[ ] یکسان‌سازی Provider send interface
[ ] Capability source of truth
[ ] Provider fallback
[ ] Command execution policy
[ ] Git integration با sandbox
```
# 2026-09-09 — Internal Agent Action Protocol Completion

## تغییرات انجام‌شده

در این مرحله قرارداد داخلی استاندارد برای Actionهای قابل اجرا ایجاد و به Response Pipeline متصل شد.

فایل جدید:

```text
backend/agent/actions/protocol.py
```

Component جدید:

```text
ActionProtocol
```

وظیفه:

```text
Any Action Representation
        ↓
ActionProtocol
        ↓
Canonical ActionRequest
```

---

## قابلیت‌های ActionProtocol

پشتیبانی از:

```text
ActionRequest
ProviderAction
dict action
object action
```

استانداردسازی نام Actionها:

```text
create       → create_file
createfile   → create_file
write        → write_file
writefile    → write_file
read         → read_file
delete       → delete_file
move         → move_file
mkdir        → create_directory
create_dir   → create_directory
list         → list_files
search       → search_files
run          → command
execute      → command
terminal     → command
```

استانداردسازی پارامترها:

```text
filename → path
file     → path

body     → content
text     → content
```

همچنین Actionهای تکراری با:

```text
ActionProtocol.deduplicate()
```

حذف می‌شوند.

---

## ActionExtractor Integration

فایل:

```text
backend/agent/actions/extractor.py
```

اکنون ActionExtractor از:

```text
ActionProtocol
```

برای normalization استفاده می‌کند.

مسیر:

```text
Raw Action
        ↓
ActionExtractor
        ↓
ActionProtocol
        ↓
ActionRequest
```

---

## ResponsePipeline Integration

فایل:

```text
backend/agent/response/pipeline.py
```

Normalization نهایی Actionها اکنون توسط:

```text
ActionProtocol.normalize_many()
```

انجام می‌شود.

در نتیجه مسیرهای مختلف تولید Action به یک قرارداد داخلی مشترک متصل شده‌اند.

---

## تست‌های این مرحله

محل:

```text
backend/tests/
```

تست جدید:

```text
tests/test_action_protocol.py
```

موارد تست‌شده:

```text
ActionRequest normalization
ProviderAction normalization
dict Action normalization
Action alias normalization
Parameter normalization
Duplicate Action removal
Provider text → Action extraction
ResponsePipeline structure
```

فرمان اجراشده:

```bash
python -m unittest \
  tests.test_action_protocol \
  tests.test_provider_action_extraction \
  tests.test_response.ResponsePipelineTests \
  -v
```

نتیجه:

```text
Ran 6 tests in 0.000s

OK
```

---

## وضعیت معماری فعلی Action Generation

مسیر canonical فعلی:

```text
Provider Response
        ↓
ResponseParser
        ↓
StructuredProviderResponse
        ↓
Action Extraction
        ↓
ActionProtocol
        ↓
ActionRequest[]
        ↓
ActionPlanner
        ↓
ActionValidator
        ↓
ActionExecutor
        ↓
Workspace
```

برای Local Task نیز:

```text
User Task
        ↓
Semantic Analysis
        ↓
Structured Intent
        ↓
ActionMapper
        ↓
ActionProtocol
        ↓
ActionRequest[]
        ↓
ActionPlanner
        ↓
ActionValidator
        ↓
ActionExecutor
```

اصل مهم معماری حفظ می‌شود:

```text
No Action
        ↓
No Execution

Unvalidated Action
        ↓
No Execution
```

---

## وضعیت فعلی پروژه

```text
Provider Architecture              ✓
Provider Routing                   ✓
ProviderBridge                     ✓
ResponseParser                     ✓
StructuredProviderResponse         ✓
ActionExtractor                    ✓
Internal ActionProtocol            ✓
Action normalization               ✓
Action validation                  ✓
ActionPlanner                      ✓
Orchestrator                       ✓
ActionExecutor                     ✓
ExecutionEngine                    ✓
Local filesystem execution         ✓
Provider → Action pipeline         ✓
Unit Tests                         ✓
```

---

## اولویت توسعه بعدی

مرحله بعد:

```text
Semantic Intent → ActionRequest Integration
```

هدف:

```text
Natural Language User Task
        ↓
SemanticAnalyzer
        ↓
StructuredIntent
        ↓
ActionMapper
        ↓
ActionProtocol
        ↓
ActionRequest
        ↓
ActionPlanner
        ↓
ActionValidator
        ↓
ActionExecutor
        ↓
Workspace
```

در این مرحله باید مسیر Semantic Analyzer در جریان اصلی `ExecutionEngine` به صورت canonical تثبیت شود و وابستگی هرگونه Natural Language parsing داخل `ActionPlanner` حذف شود.

موارد بعدی:

```text
[ ] Connect SemanticAnalyzer to canonical ExecutionEngine flow
[ ] Ensure ActionMapper uses ActionProtocol
[ ] End-to-end multilingual task → filesystem test
[ ] JSON repair layer
[ ] Multi-action provider execution test
[ ] Production-grade WebView response capture
```

---

# 2026-09-09 — Semantic Intent → ActionRequest → Filesystem E2E Validation

## وضعیت مرحله

مرحله `Semantic Intent → ActionRequest Integration` و مسیر End-to-End چندزبانه تا Filesystem با موفقیت اعتبارسنجی شد.

در این مرحله ورودی طبیعی فارسی از مسیر Semantic Layer عبور کرده و بدون وابستگی به parser زبان طبیعی در `ActionPlanner` به Action اجرایی تبدیل شد.

---

## تغییرات انجام‌شده

### 1. IntentConverter — استخراج واقعی Content

فایل:

```text
backend/agent/semantic/intent_converter.py
```

استخراج محتوای فایل از حالت markerهای ثابت مانند:

```text
hello
سلام
```

خارج شد.

اکنون `IntentConverter` می‌تواند Content را از markerهای ساختاریافته زیر استخراج کند:

```text
content:
content：
محتوا:
محتوا：
متن:
متن：
```

و خطوط بعدی را نیز به عنوان محتوای فایل حفظ می‌کند.

این تغییر باعث شد Content واقعی Task به `SemanticOperation` منتقل شود.

---

## 2. ActionMapper — اتصال به Internal Action Protocol

فایل:

```text
backend/agent/semantic/action_mapper.py
```

`ActionMapper.map()` اکنون خروجی خود را از طریق:

```text
ActionProtocol.normalize_many()
```

عبور می‌دهد.

همچنین commandهای موجود در `ProviderIntent` به شکل canonical زیر تبدیل می‌شوند:

```text
ProviderIntent.commands
        ↓
ActionRequest(
    name="command",
    parameters={"command": ...}
)
```

---

## 3. SemanticFilesystemE2E Test

فایل:

```text
backend/tests/test_execution_flow.py
```

تست End-to-End زیر اضافه و با موفقیت اجرا شد:

```text
Persian User Task
        ↓
ResponsePipeline
        ↓
SemanticAnalyzer
        ↓
IntentConverter
        ↓
StructuredIntent
        ↓
ActionMapper
        ↓
ActionProtocol
        ↓
ActionRequest
        ↓
Orchestrator
        ↓
CreateFileAction
        ↓
FileSystemManager
        ↓
Workspace File
```

Task تست‌شده:

```text
فایل semantic_e2e.txt را بساز

content:
hello semantic e2e
```

نتیجه واقعی:

```text
semantic_e2e.txt
        ↓
created successfully
```

و Content فایل دقیقاً برابر با:

```text
hello semantic e2e
```

تأیید شد.

---

## 4. تست‌های اعتبارسنجی این مرحله

محل اجرا:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
```

فرمان:

```bash
python -m unittest \
  tests.test_execution_flow.SemanticFilesystemE2ETests \
  tests.test_execution_flow.ExecutionEngineFlowTests \
  tests.test_semantic_pipeline \
  tests.test_action_protocol \
  -v
```

نتیجه نهایی:

```text
Ran 7 tests in 0.009s

OK
```

تست‌های موفق:

```text
[✓] Persian task → filesystem E2E
[✓] ExecutionEngine local pipeline
[✓] Semantic Intent → ActionRequest
[✓] Action deduplication
[✓] ActionRequest normalization
[✓] dict Action normalization
[✓] Provider Action normalization
```

---

## وضعیت معماری فعلی

مسیر Local Task اکنون به صورت عملیاتی و تست‌شده:

```text
User Task
        ↓
SemanticAnalyzer
        ↓
ProviderIntent
        ↓
IntentConverter
        ↓
StructuredIntent
        ↓
ActionMapper
        ↓
ActionProtocol
        ↓
ActionRequest[]
        ↓
ActionPlanner
        ↓
ActionValidator
        ↓
ActionExecutor
        ↓
Workspace
```

مسیر Provider Response:

```text
Provider Response
        ↓
ResponseParser
        ↓
StructuredProviderResponse
        ↓
Response / Semantic Analysis
        ↓
ActionProtocol
        ↓
ActionRequest[]
        ↓
ActionPlanner
        ↓
ActionValidator
        ↓
ActionExecutor
        ↓
Workspace
```

اصل امنیتی همچنان برقرار است:

```text
No Action
        ↓
No Execution

Unvalidated Action
        ↓
No Execution
```

---

## وضعیت فعلی اجزای اصلی

```text
Provider Architecture              ✓
Provider Routing                   ✓
ProviderBridge                     ✓
ResponseParser                     ✓
StructuredProviderResponse         ✓
ActionExtractor                    ✓
Internal ActionProtocol            ✓
Action normalization               ✓
Action validation                  ✓
ActionPlanner                      ✓
Orchestrator                       ✓
ActionExecutor                     ✓
ExecutionEngine                    ✓
SemanticAnalyzer                   ✓
IntentConverter                    ✓
ActionMapper                       ✓
Local filesystem execution         ✓
Provider → Action pipeline         ✓
Semantic Task → Filesystem E2E     ✓
Unit Tests                         ✓
```

---

## نکته معماری مهم

این مرحله اثبات می‌کند که فهم زبان طبیعی می‌تواند قبل از Action Layer انجام شود و Action Layer فقط با قرارداد داخلی زیر کار کند:

```text
Structured Intent
        ↓
ActionRequest
```

بنابراین اضافه کردن زبان‌های جدید نباید باعث ایجاد parser مستقل در `ActionPlanner` شود.

---

## اولویت توسعه بعدی

مرحله بعدی باید روی تکمیل canonical execution path و حذف مسیرهای موازی غیرضروری متمرکز شود.

اولویت‌ها:

```text
[ ] تکمیل اتصال canonical Semantic Layer به ExecutionEngine برای تمام Local Taskها
[ ] اطمینان از عبور تمام Actionهای تولیدشده از ActionValidator
[ ] Multi-action semantic execution test
[ ] JSON repair layer برای پاسخ‌های Provider با JSON نامعتبر
[ ] Production-grade WebView response capture
[ ] یکسان‌سازی کامل Provider send interface
[ ] Capability source of truth
[ ] Provider fallback / health recovery
[ ] Command execution policy
[ ] Git integration با sandbox
```

اولین کار پیشنهادی در مرحله بعد:

```text
Multi-action Semantic Execution
```

سناریوی هدف:

```text
User Task
        ↓
Semantic Intent
        ↓
Multiple ActionRequest[]
        ↓
ActionProtocol
        ↓
ActionPlanner
        ↓
ActionValidator
        ↓
Orchestrator
        ↓
Filesystem / Command Actions
```

# 2026-09-09 — Multi-action Provider Response → Filesystem E2E Validation

## وضعیت مرحله

مسیر کامل چند Action تولیدشده از Provider تا اجرای واقعی روی Filesystem با موفقیت تست و تأیید شد.

## تست انجام‌شده

فایل:

```text
backend/tests/test_execution_flow.py

تست:

ProviderMultiActionExecutionFilesystemE2ETests

سناریو:
```
Provider Response
        ↓
ResponsePipeline
        ↓
Action Extraction
        ↓
ActionProtocol
        ↓
ActionRequest[]
        ↓
ActionPlanner
        ↓
ActionValidator
        ↓
ActionExecutor
        ↓
Filesystem

Provider آزمایشی دو Action از نوع create_file برگرداند.

هر دو Action:

[✓] استخراج شدند
[✓] به ActionRequest تبدیل شدند
[✓] از مسیر Execution عبور کردند
[✓] از Validation عبور کردند
[✓] روی Workspace اجرا شدند
[✓] فایل واقعی ایجاد کردند
[✓] محتوای فایل‌ها با مقدار مورد انتظار تطبیق داشت
تست اجراشده

محل اجرا:

cd /Users/milad/Documents/Develop/myagent/backend

فرمان:

python -m unittest \
  tests.test_execution_flow.ProviderMultiActionExecutionFilesystemE2ETests \
  -v

نتیجه:

Ran 1 test in 0.015s

OK
نتیجه معماری

مسیر Provider → Local Agent برای Multi-Action اکنون به صورت واقعی تأیید شده است:

Provider Response
        ↓
Response Processing
        ↓
ActionProtocol
        ↓
ActionRequest[]
        ↓
ActionPlanner
        ↓
ActionValidator
        ↓
ActionExecutor
        ↓
Multiple Filesystem Changes
اصلاح فهرست کارهای باقی‌مانده

موارد زیر انجام شده‌اند:

[✓] Multi-action semantic execution
[✓] Multi-action provider execution
[✓] Provider Response → ActionRequest[]
[✓] ActionRequest[] → validated local execution

موارد اصلی باقی‌مانده:

[ ] تکمیل اتصال canonical Semantic Layer به ExecutionEngine برای تمام Local Taskها
[ ] Production-grade WebView response capture
[ ] یکسان‌سازی کامل Provider send interface
[ ] Capability source of truth
[ ] Provider fallback / health recovery
[ ] Command execution policy
[ ] Git integration با sandbox
نقطه فعلی توسعه

مسیر Local Agent برای Single-Action و Multi-Action هر دو تست و تأیید شده‌اند.

تمرکز بعدی باید روی حذف مسیرهای موازی غیرضروری، تثبیت canonical execution path و سپس اصلاح Production-grade WebView Response Capture قرار گیرد.

# 2026-09-09 — Provider Fallback / Health Recovery

در این مرحله لایه Health و انتخاب Provider در Router تکمیل شد تا Providerهای rate-limited یا disconnected از انتخاب اصلی کنار گذاشته شوند و Provider بعدی به عنوان fallback در دسترس باشد.

تغییرات انجام‌شده:

- `backend/agent/router/provider_health.py` بازطراحی شد.
- `ProviderHealth` اکنون cooldown برای rate limit دارد.
- `mark_rate_limit(provider, minutes)` وضعیت rate limit را ثبت می‌کند.
- `mark_error(provider)` تعداد خطاهای هر Provider را ثبت می‌کند.
- `clear(provider)` وضعیت health یک Provider را پاک می‌کند.
- `available(provider)` پس از پایان cooldown به صورت خودکار Provider را دوباره available می‌کند.
- `status(provider)` وضعیت availability، زمان پایان rate limit و error count را برمی‌گرداند.
- `backend/agent/router/ai_router.py` به‌روزرسانی شد تا Providerها را بر اساس rank و سپس health/connection بررسی کند.
- Providerهای unavailable یا disconnected از لیست انتخاب حذف می‌شوند.
- بهترین Provider متصل به عنوان `provider` انتخاب می‌شود و سایر Providerهای متصل در `fallback` قرار می‌گیرند.
- در صورت نبود Provider متصل، Router نتیجه `provider=None` و دلیل `No connected provider available` برمی‌گرداند.
- APIهای `mark_rate_limit`, `mark_error`, `clear_health` و `provider_health` به Router اضافه شدند.
- تست مستقل `tests/test_provider_health.py` ایجاد شد.

اعتبارسنجی انجام‌شده:

```text
cd /Users/milad/Documents/Develop/myagent/backend

python -m py_compile \
  agent/router/provider_health.py \
  agent/router/ai_router.py

python -m unittest \
  tests.test_provider_health \
  -v

نتیجه:

Ran 5 tests in 0.000s
OK

تنها خروجی اضافی، DeprecationWarning مربوط به datetime.utcnow() بود؛ تست‌ها با موفقیت کامل شدند.

وضعیت فعلی پروژه:

[✓] Canonical Local Semantic Execution Path
[✓] Multi-action semantic execution
[✓] Multi-action provider execution
[✓] Provider Response → ActionRequest[]
[✓] ActionRequest[] → validated local execution
[✓] Production WebView Response Capture hardening
[✓] Robust ChatGPT WebView DOM selector fallback
[✓] Flutter static analysis
[✓] Canonical Provider send(message, request_id) interface
[✓] Legacy Provider base removed
[✓] Capability source of truth
[✓] Provider fallback / health recovery

موارد اصلی باقی‌مانده:

[ ] تست واقعی End-to-End برای Response Capture در ChatGPT WebView
[ ] Command execution policy
[ ] Git integration با sandbox

نقطه فعلی توسعه:

Health state و fallback selection در Router آماده است. مرحله بعدی باید بر اساس معماری پروژه روی Command execution policy متمرکز شود؛ در کنار آن، تست واقعی ChatGPT WebView همچنان یک validation مستقل و حل‌نشده است.




# 2026-09-09 — Command Execution Policy Hardening

## وضعیت مرحله

سیاست اجرای Command در Local Agent سخت‌سازی و تست شد.

فایل:

```text
backend/agent/command_executor.py

تغییرات:

Commandها ابتدا با shlex.split() تحلیل می‌شوند.
فقط executableهای موجود در ALLOWED_COMMANDS مجاز هستند.
executableهای BLOCKED_COMMANDS رد می‌شوند.
shell metacharacterهای ;, &&, ||, |, >, >>, <, <<, ` مسدود می‌شوند.
command substitution شامل $(...) و ${...} مسدود می‌شود.
گزینه‌های find مانند -exec و -execdir مسدود می‌شوند.
اجرای واقعی از shell=True به shell=False تغییر یافت.
command به صورت argument vector به subprocess.run() ارسال می‌شود.
Validation

تست جدید:

backend/tests/test_command_executor.py

تعداد تست‌ها:

8

فرمان:

cd /Users/milad/Documents/Develop/myagent/backend

python -m unittest tests.test_command_executor -v

نتیجه:

Ran 8 tests in 0.005s

OK
وضعیت فعلی پروژه
[✓] Canonical Local Semantic Execution Path
[✓] Multi-action semantic execution
[✓] Multi-action provider execution
[✓] Provider Response → ActionRequest[]
[✓] ActionRequest[] → validated local execution
[✓] Production WebView Response Capture hardening
[✓] Robust ChatGPT WebView DOM selector fallback
[✓] Flutter static analysis
[✓] Canonical Provider send(message, request_id) interface
[✓] Legacy Provider base removed
[✓] Capability source of truth
[✓] Provider fallback / health recovery
[✓] Command execution policy
[ ] تست واقعی End-to-End برای Response Capture در ChatGPT WebView
[ ] Git integration با sandbox
نقطه فعلی توسعه

Command execution اکنون دارای allowlist، denylist، جلوگیری از shell composition و اجرای بدون shell است.

اولویت اصلی باقی‌مانده:

Git integration با sandbox

در کنار validation مستقل و حل‌نشده Response Capture واقعی ChatGPT WebView.
