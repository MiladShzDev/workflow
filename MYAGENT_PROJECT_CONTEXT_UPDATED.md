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

`backend/agent/execution/request_worker.py` اکنون اجرای همزمان Requestها را با `asyncio.Semaphore` محدود می‌کند.

- سقف پیش‌فرض اجرای همزمان: `2`
- مقدار سقف از متغیر محیطی `MYAGENT_MAX_CONCURRENT_REQUESTS` قابل تنظیم است.
- مقدار کمتر از `1` با `ValueError` رد می‌شود.
- Request تا زمان دریافت semaphore در وضعیت `queued` باقی می‌ماند و فقط پس از دریافت ظرفیت وارد `running` می‌شود.
- Cancellation برای Request منتظر semaphore نیز معتبر است و با لغو `asyncio.Task` از اجرای آن جلوگیری می‌شود.
- بعد از پایان execution ظرفیت semaphore آزاد می‌شود.
- یک `RequestWorker` مشترک در `AgentContainer` همچنان نقطه کنترل concurrency برای Main Task و Provider API است.

این طراحی از ایجاد اجرای نامحدود Provider/Local Task جلوگیری می‌کند و semantics وضعیت `queued` را با ظرفیت واقعی Worker هم‌راستا نگه می‌دارد.

Commit این مرحله:

```text
a60c7c197800ec8d3ea33381af98537cf5d0eb02
 a4271cc0c707c4ec86fe2bdd44ba321c1877f8de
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

Backend دارای State مرکزی و durable، Worker مشترک، lifecycle کنترل‌شده، cancellation و concurrency limit است:

```text
FastAPI
  ↓
Shared RequestStateManager ↔ RequestStore
  ↓
Shared RequestWorker
  ├── asyncio.Semaphore(max=2)
  └── asyncio.Task per request
  ↓
Agent Core
  ↓
Provider WebView / Local Agent
```

## مرحله بعدی

```text
Timeout Policy و Resource Limits
        ↓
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
