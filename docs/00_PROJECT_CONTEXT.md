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
- cancellation/concurrency/timeout/metrics/history: validated
- Provider response validation و command security: validated
- Real Provider Web → Flutter → FastAPI → Agent Core → Local Agent → Workspace E2E: validated
- Bounded Multi-Provider Execution: validated
- Decision/Aggregation و integration در ExecutionEngine: validated
- Phase 7 lifecycle + multi-provider regression: **25/25 OK**
- Backend CI baseline: **GitHub Actions run 34589824690 — success**
- CI validation includes dependency installation, compileall and full backend unittest discovery

## Current Phase

**Phase 8 — Production Hardening: In Progress**

### Completed Phase 8 Slice
**CI Baseline** — Complete.

Evidence:
- Implementation commit: `21db3b4617ef856e56d9c544da14a7970b3f6ac5`
- Follow-up fixes: `a11d1f29345aee5ca90c42457137a07e3834287c`, `17424828a6ae2907710a50564fd01b73a01025b5`
- GitHub Actions Run: `34589824690`
- Job: `backend (3.12)`
- Result: **success**
- Validation log: `docs/history/VALIDATION_LOG.md`

### Next Slice
Inspect existing integration/E2E coverage and contracts, then implement a minimal deterministic failure-injection/resilience slice covering provider failure, timeout/cancellation and execution-boundary failures without duplicating existing tests.

## Documentation Governance

هر مرحله واقعی باید implementation، validation، commit SHA، وضعیت فعلی و next step را در اسناد مرتبط ثبت کند. Changelog مرجع تصمیم معماری نیست؛ ADR و contractها مرجع هستند.