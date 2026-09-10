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

Commit این مرحله:

```text
c6ff4fca8db50420fbd688e8548a26d7f06cb29f
```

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

## وضعیت فعلی

Backend دارای State مرکزی و durable، Worker مشترک، lifecycle کنترل‌شده، cancellation، concurrency limit و timeout policy است:

```text
FastAPI
  ↓
Shared RequestStateManager ↔ RequestStore
  ↓
Shared RequestWorker
  ├── asyncio.Semaphore(max=2)
  ├── asyncio.Task per request
  └── asyncio.wait_for(timeout=180s)
  ↓
Agent Core
  ↓
Provider WebView / Local Agent
```

## مرحله بعدی

```text
Desktop Main Task Cancellation UI
        ↓
Request Observability / Metrics
        ↓
End-to-End Stress Validation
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
