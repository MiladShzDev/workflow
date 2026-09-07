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

# 12. تست‌های موفق Local Agent

مسیر اصلی زیر تست شده و موفق بوده است:

```text
Task
 ↓
ActionPlanner
 ↓
ActionRequest
 ↓
Orchestrator
 ↓
ActionExecutor
 ↓
Filesystem
```

تست‌های موفق:

- create file
- write file
- read file
- create directory
- multi-action
- create directory + create file + write file

یک تست موفق قبلی:

```text
/Users/milad/Documents/Develop/test/workflow_test/result.txt
```

محتوا:

```text
pipeline works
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

# 33. معماری مورد نیاز برای Response Processing

هدف:

```text
Raw Provider Response
        ↓
ResponseParser
        ↓
StructuredProviderResponse
        ↓
ActionExtractor
        ↓
ActionValidator
        ↓
ActionRequest[]
        ↓
Orchestrator
        ↓
ActionExecutor
```

ساختار مفهومی:

```text
StructuredProviderResponse
 ├── explanation
 ├── code_blocks[]
 ├── commands[]
 ├── file_operations[]
 └── metadata
```

سپس:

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
[✓] Action planner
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
[✓] Flutter analyze
[✓] Backend pipeline tests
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
ResponseParser
        ↓
ActionExtractor
        ↓
ActionValidator
        ↓
Provider Response → Local Agent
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
