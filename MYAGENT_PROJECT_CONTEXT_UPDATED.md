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
- bounded real Product E2E success/failure/cancellation از مسیر `RequestWorker → ExecutionEngine → Orchestrator → ProcessManager`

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

PR #42 remains open because executable GitHub Actions evidence is unavailable. This is treated as a repository-infrastructure/evidence issue, not application-source failure; local executable validation is the project validation criterion.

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

Success slice:
- request status: `completed`
- result status: `completed`
- top-level `success`: `True`
- execution success: `True`
- project directory created
- README file created
- real `flutter --version` executed with `return_code=0`
- `cancelled=False`
- `timed_out=False`

Real failure slice:
- commit `26acd0120ae12236acd4a251650e6dec90ed7b2c`
- `python -m unittest tests.test_request_worker_real_process_failure_e2e -v` — **1/1 passed**
- real allowlisted Flutter process fails naturally;
- request/execution boundary reports failure with `success=False`;
- non-zero process return code is preserved;
- active process cleanup is verified.

Real cancellation slice:
- commit `937eec988e4354c9b629e0ae95d70f1f2c9f2d8a`
- `python -m unittest tests.test_request_worker_real_process_cancellation_e2e -v` — **1/1 passed**
- real long-running allowlisted Dart process is cancelled through `RequestWorker.cancel()`;
- request reaches `cancelled` with `success=False`;
- worker task and active process cleanup are verified.

These three real slices now provide local executable evidence for bounded success, failure and cancellation propagation through the same request/execution boundary.

This evidence exposed and led to the fix merged in PR #49: `ExecutionEngine` previously returned `status=completed` without the top-level `success` field required by the request boundary.

### Remaining Phase 11 Closure Work

The real Product E2E success/failure/cancellation slice is now complete. Remaining closure work is limited to:

1. If Android Studio is available in the controlled macOS environment, capture a real allowlisted IDE launch result separately; the deterministic contract test is not a substitute for that evidence.
2. Review the remaining Phase 11 provider/desktop lifecycle and Product E2E requirements against repository code and local evidence before declaring Phase 11 complete.
3. Preserve validation evidence in `docs/history/VALIDATION_LOG.md`; because the existing log cannot currently be safely reconstructed for a full-content update, do not overwrite it until a safe append/full-content patch path is available.

## Phase 10 Release Gate

Phase 10 implementation در main تکمیل شده، اما closure/release gate آن مستقل از Phase 11 باقی مانده است. GitHub CI evidence is treated as an infrastructure concern and is not used as a substitute for the local executable validation criterion adopted for this project.

## Current Next Action

1. بررسی نهایی repository code + canonical Phase 11 docs برای remaining lifecycle/provider/Product E2E gaps.
2. در صورت وجود Android Studio در محیط controlled macOS، real allowlisted IDE launch را validate و ثبت کن.
3. پس از رفع/تأیید تمام موارد remaining، Phase 11 closure را فقط بر اساس code + local executable evidence + documentation sync اعلام کن.

## Canonical Phase 11 Documentation

- `docs/roadmap/CURRENT_PHASE.md`
- `docs/roadmap/PHASE11_PROVIDER_DESKTOP_LIFECYCLE.md`
- `docs/roadmap/PHASE11_COMPUTER_USE.md`
- `docs/history/VALIDATION_LOG.md`
