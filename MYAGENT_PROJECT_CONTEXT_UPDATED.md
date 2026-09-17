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
- guarded macOS input automation (`CLICK`, `TYPE_TEXT`, `PRESS_KEY`) در PR #42
- bounded process execution برای `flutter` و `dart`
- allowlisted Android Studio project launch
- Workspace Explorer mutation UI برای create/edit/save/delete/rename/move/directory operations
- Task History metadata management بدون حذف execution evidence
- Product E2E workflow contract برای `create_directory → create_file → ide → process`
- bounded real Product E2E از مسیر `RequestWorker → ExecutionEngine → Orchestrator → ProcessManager`

### Computer Use Evidence

Merged:
- `c201d296cfca4dbdc7fef18a49e5b7ae39627585` — Computer Use contract/policy/adapter/engine boundary
- `b9009f6103af8ea64450f181879a87fbbb47362a` — macOS application lifecycle adapter
- `8e348645bc7906b209210ad76d08d185d8244882` — macOS screen observation

Pending PR:
- PR #42 — head `c7dcb975e6419933f7bc91dadde7ad3c6e417169` — guarded macOS input automation (`CLICK`, `TYPE_TEXT`, `PRESS_KEY`).

PR #42 local evidence:
- input automation: **5/5 passed**
- screen observer: **2/2 passed**
- macOS application adapter: **4/4 passed**
- `python -m compileall agent`: passed
- `git diff --check`: passed

Latest known CI evidence on the current PR #42 head remains non-executable: the Backend/Desktop jobs terminate before executable steps with no exposed step/log evidence. Issue #43 tracks this repository-level blocker. No application-source failure is inferred from those runs.

### Product E2E Evidence

Merged:
- PR #46 — `1414a5c5d0b8985d2d1c7dd3c7d5a479a09bdbbd` — bounded Product E2E workflow contract.
- PR #49 — `4acf9d2ea78bf81543214172f07ec6e64a271678` — execution success propagation at the request boundary.

Contract coverage:
- project creation through `CreateDirectoryAction`
- file creation through `CreateFileAction`
- allowlisted Android Studio launch
- allowlisted Flutter process execution
- workspace containment
- action ordering
- stop-on-failure
- stop-on-cancellation

Local executable validation:
- `python -m unittest tests.test_product_e2e_workflow_contract` — **3/3 passed** on PR #46 head `29ac3c5e1d5e065791c2693f14cbba2309692ee4`.
- `python -m unittest tests.test_execution_engine_action_results_contract tests.test_request_worker tests.test_execution_engine_process_lifecycle tests.test_product_e2e_workflow_contract -v` — **28/28 passed** on the PR #49 validation branch.

### Bounded Real Product E2E

A controlled local macOS run has now exercised the real execution path:

`RequestWorker → ExecutionEngine → Orchestrator → ProcessManager`

Observed evidence:
- request status: `completed`
- result status: `completed`
- top-level `success`: `True`
- execution success: `True`
- project directory created
- README file created
- real `flutter --version` executed with `return_code=0`
- `cancelled=False`
- `timed_out=False`

This evidence exposed and led to the fix merged in PR #49: `ExecutionEngine` previously returned `status=completed` without the top-level `success` field required by the request boundary.

The real run proves the create/write/process path and request-boundary success propagation. It does **not** by itself prove a real Android Studio launch or a separate real cancellation/failure run; those remain explicit validation slices.

## Phase 10 Release Gate

Phase 10 implementation در main تکمیل شده، اما closure/release gate آن مستقل از Phase 11 باقی مانده است: Backend و Desktop CI باید روی current main واقعاً execute شوند و pass کنند. تا آن زمان Phase 10 را از نظر release closure بسته‌شده اعلام نمی‌کنیم.

## Current Next Action

1. PR #42 executable CI evidence هنوز blocker مستقل است و نباید از pre-step/no-log failureها source failure استنباط شود.
2. Real Product E2E را با دو slice کنترل‌شده تکمیل کنیم: یک failure واقعی و یک cancellation واقعی از مسیر `RequestWorker → ExecutionEngine → Orchestrator → ProcessManager`.
3. در صورت فراهم بودن محیط macOS و Android Studio، launch واقعی IDE را نیز جداگانه ثبت کنیم؛ contract test جای evidence واقعی را نمی‌گیرد.
4. پس از هر slice، focused validation و documentation evidence ثبت شود.
5. `docs/history/VALIDATION_LOG.md` باید با evidenceهای جدید append شود؛ تا وقتی کل محتوای آن به‌صورت امن قابل بازسازی/patch نباشد، نباید overwrite شود.

## Canonical Phase 11 Documentation

- `docs/roadmap/CURRENT_PHASE.md`
- `docs/roadmap/PHASE11_PROVIDER_DESKTOP_LIFECYCLE.md`
- `docs/roadmap/PHASE11_COMPUTER_USE.md`
- `docs/history/VALIDATION_LOG.md`
