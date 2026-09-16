# MYAGENT — Project Documentation

این فایل **نقطه ورود رسمی (canonical entrypoint)** مستندات پروژه است و باید به‌صورت index باقی بماند.

## Documentation Architecture

مرجع کامل مستندات در `docs/00_PROJECT_CONTEXT.md` قرار دارد.

```text
docs/
├── 00_PROJECT_CONTEXT.md
├── 01_PRODUCT_VISION.md
├── 02_SYSTEM_ARCHITECTURE.md
├── 03_ARCHITECTURE_DECISIONS.md
├── backend/
├── desktop/
├── protocols/
├── roadmap/
└── history/
```

## Source of Truth

ترتیب مرجع:

`Repository → Context → Architecture/ADR → Contracts → Current Phase → Validation → Changelog`

در صورت اختلاف، Code و Validation Evidence بر documentation قدیمی اولویت دارند؛ هر تغییر معماری/قرارداد/وضعیت باید سپس در documentation canonical sync شود.

## وضعیت فعلی

**Phase 10 — Desktop Task History & Execution Detail Integration** از نظر implementation و merge به `main` تکمیل شده و در مرحله نهایی production hardening قرار دارد؛ تنها closure gate باقی‌مانده، executable CI evidence برای Backend و Desktop است.

آخرین main head:
- `02788a05e9a1dc3e211440b0dbbf9441759e1efb` — merge commit مربوط به PR #11.

PR #11 در `main` merge شده و implementationهای Phase 10 شامل Task History/Execution Detail integration، Desktop lifecycle/selection hardening، Provider/WebView lifecycle hardening، Workspace security/contract hardening، Action execution failure-boundary hardening، RequestWorker lifecycle hardening، Provider API submission-failure persistence، ResponsePipeline dead-path cleanup و Desktop CI infrastructure را دربر می‌گیرد.

### Exact Main-Head CI Evidence — 2026-09-16

Backend CI:
- run `35035229236` / #751
- job `104602739082` (`backend (3.12)`) — `failure`
- exposed steps: `[]`
- logs: unavailable (`logs_url: null`)

Desktop CI:
- run `35035229214` / #70
- job `104602738662` (`desktop`) — `failure`
- exposed steps: `[]`
- logs: unavailable (`logs_url: null`)

هر دو workflow در سطح job قبل از اولین step متوقف شده‌اند و هیچ log اجرایی در connector در دسترس نیست. بنابراین این evidence هیچ failure در Checkout، dependency installation، compile، unit test، Flutter analyze یا application code ثابت نمی‌کند و مبنای تغییر speculative در source نیست.

Validation record:
- `docs/history/PHASE10_MAIN_HEAD_CI_BLOCKED_2026-09-16.md`

### آخرین Validation Evidence

Provider API queue-saturation failure lifecycle:
- focused lifecycle/provider/request-state tests: **34/34 passed**
- full Backend suite: **310/310 passed**
- `python -m compileall -q agent api core main.py`: **passed**
- `git diff --check`: **passed**

RequestWorker engine-cancellation submission hardening:
- focused RequestWorker/request-state/queue-saturation tests: **31/31 passed**
- full Backend suite at validation point: **308/308 passed**
- compileall: **passed**
- git diff --check: **passed**

RequestWorker timeout/exception response-race hardening:
- focused tests: **27/27 passed**
- full Backend suite: **306/306 passed**
- compileall: **passed**
- git diff --check: **passed**

ActionExecutor validation failure boundary:
- focused tests: **22/22 passed**
- full Backend suite at validation time: **303/303 passed**
- compileall: **passed**
- git diff --check: **passed**

Desktop CI infrastructure baseline:
- Desktop runs `34992337081` and `34993520270`: **success**
- Backend runs `34992337189` and `34993520366`: **success**
- Desktop baseline suite: **139/139 passed**
- `flutter analyze`: **passed**

### Phase 10 Guardrails

- Reuse existing Task API and request identity contracts.
- Do not introduce a second history/detail protocol.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Keep the canonical execution boundary unchanged.
- Keep provider/WebView runtime composition separate from shell-level Task navigation.
- Task request identity must remain type-safe and must not be widened through implicit string coercion.
- Desktop asynchronous selection responses must not overwrite newer selections or disposed widget state.
- Provider/WebView lifecycle cleanup must not restore stale runtime registration after disconnect/dispose.
- Action validation failures must remain inside the canonical Action execution failure boundary.
- RequestWorker response persistence must remain consistent with terminal RequestStateManager state under cancellation/timeout/exception races.
- Terminal failed requests created by submission rejection must carry a persisted failure response.
- Backend and Desktop changes must have executable CI coverage where the repository supports it.

## Current Next Action

Phase 10 implementation is merged. Do not modify application source based on the current pre-step/no-log CI failures. Obtain executable Backend and Desktop CI evidence on the current `main` head. If a real step-level failure appears, fix that concrete failure and revalidate. If both workflows execute and pass, perform final documentation/validation synchronization and close Phase 10.
