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

**Phase 11 — Product E2E Completion and Controlled Computer Use** مرحله جاری پروژه است.

تا این نقطه، Repository شامل این قابلیت‌های Phase 11 است:

- Dynamic Provider Desktop lifecycle
- Web Provider authentication lifecycle
- SecretStore و OS-native credential boundaries
- Runtime Provider credential resolution
- Cross-platform Computer Use execution boundary
- macOS application lifecycle adapter
- macOS screen observation
- bounded process execution برای `flutter` و `dart`
- allowlisted Android Studio project launch
- Workspace Explorer mutation UI برای create/edit/save/delete/rename/move/directory operations
- Task History metadata management بدون حذف execution evidence

### Computer Use Evidence

Merged:
- `c201d296cfca4dbdc7fef18a49e5b7ae39627585` — Computer Use contract/policy/adapter/engine boundary
- `b9009f6103af8ea64450f181879a87fbbb47362a` — macOS application lifecycle adapter
- `8e348645bc7906b209210ad76d08d185d8244882` — macOS screen observation

Pending PR:
- PR #42 — `b4408c14c47905f2e11275798ec7d6bcc0afe3fa` — guarded macOS input automation (`CLICK`, `TYPE_TEXT`, `PRESS_KEY`)

PR #42 local evidence:
- input automation: **5/5 passed**
- screen observer: **2/2 passed**
- macOS application adapter: **4/4 passed**
- `python -m compileall agent`: passed
- `git diff --check`: passed

CI blocker:
- Backend run `35202282791` and Desktop run `35202282913` repeatedly fail before the first executable workflow step.
- Exposed jobs report `steps=[]` and `logs_url=null`.
- Issue #43 tracks the blocker.

این pre-step/no-log evidence failure در حال حاضر failure در application source را ثابت نمی‌کند و نباید مبنای تغییر speculative باشد.

## Phase 10 Release Gate

Phase 10 implementation در main تکمیل شده، اما closure/release gate آن مستقل از Phase 11 باقی مانده است: Backend و Desktop CI باید روی current main واقعاً execute شوند و pass کنند. تا آن زمان Phase 10 را از نظر release closure بسته‌شده اعلام نمی‌کنیم.

## Current Next Action

1. برای PR #42 executable CI evidence به‌دست آورده شود و فقط failureهای واقعی step-level اصلاح شوند.
2. Product E2E bounded project workflow تکمیل شود: create/write project → launch allowlisted IDE → run allowlisted process → observe result → cancellation/failure.
3. پس از هر slice، focused validation و documentation evidence ثبت شود.

## Canonical Phase 11 Documentation

- `docs/roadmap/CURRENT_PHASE.md`
- `docs/roadmap/PHASE11_PROVIDER_DESKTOP_LIFECYCLE.md`
- `docs/roadmap/PHASE11_COMPUTER_USE.md`
- `docs/history/VALIDATION_LOG.md`
