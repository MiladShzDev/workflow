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

**Phase 10 — Desktop Task History & Execution Detail Integration** در وضعیت production hardening قرار دارد. Task History/Execution Detail integration، Desktop selection/lifecycle hardening، Provider/WebView lifecycle hardening، Action execution failure-boundary hardening، RequestWorker response-race/submission hardening، Provider API queue-failure lifecycle hardening و Desktop CI infrastructure پیاده‌سازی شده‌اند.

آخرین repository hardening commit در شاخه Phase 10:
- `9d1306bb5719d8460fa7a1573c06179bf79b1a0a` — حذف helperهای obsolete و بدون call-site از `ResponsePipeline` پس از بررسی contract/testهای موجود؛ بدون تغییر در execution semantics.
- `75902e23baf94896bc492a915e3630b712ef8cca` — synchronization قبلی مستندات Phase 10.
- `6b34f733f14ad1b05b6c546ad88a797cc0935174` — ثبت evidence رسمی برای شکست pre-step/no-log در CI دقیق current head.

### Current Exact-Head CI Evidence

Current Phase 10 head قبل از evidence commit:
- `75902e23baf94896bc492a915e3630b712ef8cca`

Backend CI:
- workflow run `35033487144` / run #747
- job `104598674668` (`backend (3.12)`) — `failure`
- exposed steps: `[]`
- logs: unavailable / `logs_url: null`

Desktop CI:
- workflow run `35033487202` / run #66
- job `104598697604` (`desktop`) — `failure`
- exposed steps: `[]`
- logs: unavailable / `logs_url: null`

هر دو job در سطح job با `failure` خاتمه یافته‌اند، بدون اینکه step یا log اجرایی در connector قابل مشاهده باشد. این jobها پیش از ثبت evidence نیز به‌صورت individual rerun شده‌اند و retryها نیز همان pre-step/no-log failure را نشان داده‌اند.

نتیجه: این evidence هیچ failure در checkout، dependency installation، compile، test، Flutter analyze یا application code execution را ثابت نمی‌کند و مبنای قابل قبولی برای تغییر speculative در source نیست.

Validation record:
- `docs/history/PHASE10_CURRENT_HEAD_CI_BLOCKED_2026-09-15.md`

بنابراین Phase 10 هنوز **closed / CI-validated** اعلام نمی‌شود.

### آخرین Validation Evidence

#### Provider API Queue-Saturation Failure Lifecycle

**Status: PASS — local validation complete**

Implementation/test commits:
- `56f40a1ad4c931ea78445bcd4547d98652543938` — persist provider API submission failures as terminal responses.
- `58836adbc7339513780c621cc8ffc9c01d0bea9f` — initial regression coverage.
- `f37d7ad47daf904e0bf15e2adbfa1f13fbac0841` — finalized regression coverage.

Validated locally on that batch:
- focused lifecycle/provider/request-state tests — **34/34 passed**.
- full Backend suite — **310/310 passed**.
- `python -m compileall -q agent api core main.py` — **passed**.
- `git diff --check` — **passed**.

CI status for the exact test commit was unavailable through the connected GitHub integration; therefore this batch was not claimed as CI-validated.

Validation record:
- `docs/history/PHASE10_PROVIDER_API_QUEUE_SATURATION_2026-09-15.md`

#### RequestWorker Engine-Cancellation Submission Hardening

**Status: Local validation PASS; CI evidence pending**

Implementation commit:
- `3c4069ee424a26b2db76156219530a9a06f3985f`

Regression test commit:
- `cf0ef4d7c81b9b0ac4ac9275512b7f4bb30dcfb3`

Validated locally:
- focused RequestWorker/request-state/queue-saturation tests — **31/31 passed**.
- full Backend suite at that validation point — **308/308 passed**.
- `compileall` — passed.
- `git diff --check` — passed.

#### RequestWorker Timeout / Exception Response-Race Hardening

**Status: Complete and validated**

Implementation commit:
- `2d9fac39fb8457d6f95977c9c4413586f6bc27bd`

Test commit:
- `ae5ca9c11339457b92fe5c6405ea6006a4ae275f`

Validation:
- focused tests — **27/27 passed**.
- full Backend suite — **306/306 passed**.
- `compileall` — passed.
- `git diff --check` — passed.

#### Desktop CI Infrastructure

**Status: Complete and validated**

Implementation commit:
- `2aa00b5e763fdc4bf6256defeb4284b18ac58663`

CI evidence:
- Desktop CI run `34992337081` — **success**.
- Backend CI run `34992337189` — **success**.
- Later Desktop run `34993520270` — **success**.
- Later Backend run `34993520366` — **success**.

Desktop full suite evidence at the validated baseline: **139/139 passed**; `flutter analyze` passed.

#### ActionExecutor Validation Failure Boundary Hardening

**Status: Complete and validated**

Implementation commit:
- `9744f21190f73abadc80d39117839f79c2002edf4`

Test commit:
- `0b9c07162ffba1a3b14c5cc1c71d1d99346f4aab`

Validation:
- focused — **22/22 passed**.
- full Backend suite at validation time — **303/303 passed**.
- `compileall` — passed.
- `git diff --check` — passed.

## Phase 10 Guardrails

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

The documentation-only evidence commit `6b34f733f14ad1b05b6c546ad88a797cc0935174` is now the exact branch head and may trigger fresh CI. Validate that new exact head through executable Backend/Desktop CI. If CI exposes a real failure, inspect the concrete step/log before changing source. If both workflows execute and pass, perform final contract/evidence synchronization and close Phase 10. If CI again fails before steps with no logs, do not modify application code speculatively; preserve the evidence and investigate CI/job infrastructure separately.
