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
- Product E2E workflow contract برای `create_directory → create_file → ide → process`

### Computer Use Evidence

Merged:
- `c201d296cfca4dbdc7fef18a49e5b7ae39627585` — Computer Use contract/policy/adapter/engine boundary
- `b9009f6103af8ea64450f181879a87fbbb47362a` — macOS application lifecycle adapter
- `8e348645bc7906b209210ad76d08d185d8244882` — macOS screen observation

Pending PR:
- PR #42 — `a440c17b9fb25bde294d6423455ac1128501dcd7` — guarded macOS input automation (`CLICK`, `TYPE_TEXT`, `PRESS_KEY`), synchronized with current `main` at the time of the latest branch sync and currently mergeable.

PR #42 local evidence:
- input automation: **5/5 passed**
- screen observer: **2/2 passed**
- macOS application adapter: **4/4 passed**
- `python -m compileall agent`: passed
- `git diff --check`: passed

Latest CI blocker evidence:
- Backend original run `35213078810`, job `105175005333`: `steps=null`, `logs_url=null`.
- Backend rerun on the same run ID: job `105180034396`, `conclusion=failure`, `steps=null`, `logs_url=null`.
- Desktop original run `35213078814`, job `105175005174`: `steps=null`, `logs_url=null`.
- Desktop rerun on the same run ID: job `105180081777`, `conclusion=failure`, `steps=null`, `logs_url=null`.
- Both reruns again terminate before the first executable workflow step; no step-level application failure evidence exists.
- Issue #43 tracks the blocker.

این pre-step/no-log evidence failure در حال حاضر failure در application source را ثابت نمی‌کند و نباید مبنای تغییر speculative باشد.

### Product E2E Evidence

Merged:
- PR #46 — `1414a5c5d0b8985d2d1c7dd3c7d5a479a09bdbbd` — bounded Product E2E workflow contract.

Contract coverage:
- project creation through `CreateDirectoryAction`
- file creation through `CreateFileAction`
- allowlisted Android Studio launch
- allowlisted Flutter process execution
- workspace containment
- action ordering
- stop-on-failure
- stop-on-cancellation

Local executable validation on PR #46 head `29ac3c5e1d5e065791c2693f14cbba2309692ee4`:
- `python -m unittest tests.test_product_e2e_workflow_contract` — **3/3 passed**

The GitHub Actions runs for that head remained pre-step/no-log failures, so no CI pass is claimed.

## Phase 10 Release Gate

Phase 10 implementation در main تکمیل شده، اما closure/release gate آن مستقل از Phase 11 باقی مانده است: Backend و Desktop CI باید روی current main واقعاً execute شوند و pass کنند. تا آن زمان Phase 10 را از نظر release closure بسته‌شده اعلام نمی‌کنیم.

## Current Next Action

1. برای PR #42 executable CI evidence به‌دست آورده شود؛ latest original and rerun jobs still fail pre-step/no-log, so no source failure is inferred.
2. Bounded real Product E2E workflow تکمیل شود: create/write project → launch allowlisted IDE → run allowlisted process → observe result → cancellation/failure.
3. Observation و cancellation/failure evidence را در مسیر واقعی محصول، بدون bypass امنیتی و بدون arbitrary shell، تکمیل کنیم.
4. پس از هر slice، focused validation و documentation evidence ثبت شود؛ validation log هنوز باید برای evidenceهای جدید Phase 11 append شود.

## Canonical Phase 11 Documentation

- `docs/roadmap/CURRENT_PHASE.md`
- `docs/roadmap/PHASE11_PROVIDER_DESKTOP_LIFECYCLE.md`
- `docs/roadmap/PHASE11_COMPUTER_USE.md`
- `docs/history/VALIDATION_LOG.md`
