# MYAGENT — Project Context

> **Canonical entrypoint for project documentation.** وضعیت واقعی Repository بر هر مستند یا فرض قبلی اولویت دارد.

## Documentation Architecture

```text
docs/
├── 00_PROJECT_CONTEXT.md
├── 01_PRODUCT_VISION.md
├── 02_SYSTEM_ARCHITECTURE.md
├── 03_ARCHITECTURE_DECISIONS.md
├── backend/
│   ├── BACKEND_ARCHITECTURE.md
│   ├── BACKEND_CONTRACTS.md
│   ├── BACKEND_SECURITY.md
│   └── BACKEND_TESTING.md
├── desktop/
│   ├── DESKTOP_ARCHITECTURE.md
│   ├── DESKTOP_WEBVIEW_BRIDGE.md
│   └── DESKTOP_TESTING.md
├── protocols/
│   ├── ACTION_PROTOCOL.md
│   ├── PROVIDER_CONTRACT.md
│   ├── REQUEST_LIFECYCLE.md
│   ├── MULTI_PROVIDER_CONTRACT.md
│   └── ...
├── roadmap/
│   ├── ROADMAP.md
│   ├── CURRENT_PHASE.md
│   └── CHECKLIST.md
└── history/
    ├── CHANGELOG.md
    └── VALIDATION_LOG.md
```

## Reading Order

1. `00_PROJECT_CONTEXT.md` — وضعیت، اصول و navigation
2. `01_PRODUCT_VISION.md` — هدف محصول و scope
3. `02_SYSTEM_ARCHITECTURE.md` — معماری canonical
4. `03_ARCHITECTURE_DECISIONS.md` — تصمیمات معماری الزام‌آور
5. Contractهای backend/protocols — interface و invariantها
6. `roadmap/CURRENT_PHASE.md` — کار جاری
7. `history/VALIDATION_LOG.md` — شواهد validation
8. `history/CHANGELOG.md` — تاریخچه تغییرات

## Non-Negotiable Rules

- Provider مستقیماً Workspace را mutate نمی‌کند.
- هیچ خروجی خام LLM مستقیماً اجرا نمی‌شود.
- مسیر execution: `LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace`.
- Workspace boundary، path traversal و symlink escape باید enforce/reject شوند.
- command execution امن و بدون `shell=True` غیرضروری است.
- Actionها whitelist و validate می‌شوند.
- Multi-Provider bounded است و Action فقط یک‌بار و فقط از winner اجرا می‌شود.
- cancellation، timeout و concurrency بخشی از lifecycle contract هستند.
- هیچ checkbox بدون evidence واقعی تکمیل محسوب نمی‌شود.

## Current State

- Secure Workspace/FileSystem و Action execution pipeline: validated
- Semantic/Action pipeline و Provider Web architecture: validated
- Request persistence/lifecycle/worker: validated
- cancellation/concurrency/timeout/metrics/history: validated در lifecycle موجود؛ hardening چند-provider در Phase 7 در حال تکمیل است
- Provider response validation و command security: validated
- Real Provider Web → Flutter → FastAPI → Agent Core → Local Agent → Workspace E2E: validated
- Bounded Multi-Provider Execution: validated
- Decision/Aggregation و integration در ExecutionEngine: validated
- Multi-Provider lifecycle hardening: **17/17 OK** در regression مستقل
- آخرین regression مستقل Multi-Provider پیش از hardening: **14/14 OK**
- `MultiProviderExecutor` اکنون timeout را فقط روی اجرای واقعی provider اعمال می‌کند؛ انتظار semaphore خارج از timeout است و cancellation خارجی cleanup کامل دارد.

## Current Phase

**Phase 7 — Multi-Provider Lifecycle Hardening**

تمرکز: cancellation در fan-out و semaphore، timeout/cleanup، جلوگیری از orphan/duplicate execution و هماهنگی RequestWorker concurrency با Provider concurrency.

## Documentation Governance

هر مرحله واقعی باید implementation، validation، commit SHA، وضعیت فعلی و next step را در اسناد مرتبط ثبت کند. Changelog مرجع تصمیم معماری نیست؛ ADR و contractها مرجع هستند.
