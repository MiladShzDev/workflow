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

**Phase 11 — Product E2E Completion and Controlled Computer Use** مرحله جاری پروژه است و implementation/closure evidence پایه آن تکمیل شده است. پروژه اکنون وارد **Manual Real Product E2E Validation** شده است.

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
- automatic restoration of enabled Web provider runtimes at Desktop startup در PR #53

### Computer Use Evidence

Merged:
- `c201d296cfca4dbdc7fef18a49e5b7ae39627585` — Computer Use contract/policy/adapter/engine boundary
- `b9009f6103af8ea64450f181879a87fbbb47362a` — macOS application lifecycle adapter
- `8e348645bc7906b209210ad76d08d185d8244882` — macOS screen observation
- `ac8225d30e6dab1078ad8bd8958872ce97883e577` — PR #42 squash merge: guarded macOS input automation

PR #42 local evidence:
- input automation: **5/5 passed**
- screen observer: **2/2 passed**
- macOS application adapter: **4/4 passed**
- `python -m compileall agent`: passed
- `git diff --check`: passed

GitHub Actions evidence برای PR #42 قابل اتکا نبود و پروژه تصمیم گرفته است closure/validation را بر اساس local executable evidence انجام دهد.

### Product E2E Evidence

Merged:
- PR #46 — `1414a5c5d0b8985d2d1c7dd3c7d5a479a09bdbbd` — bounded Product E2E workflow contract.
- PR #49 — `4acf9d2ea78bf81543214172f07ec6e64a271678` — execution success propagation at the request boundary.
- PR #50 — `0bbd3d8963cb0873029fe1dbe26f8e7d55e561b1` — Phase 11 real E2E documentation sync.
- PR #51 — `9eb0bc9258e8b3d2016956279742a2c9d757f7bb` — Phase 11 closure evidence.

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

A controlled local macOS run exercised the real execution path:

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

These three real slices provide local executable evidence for bounded success, failure and cancellation propagation through the same request/execution boundary.

### Manual Real Product E2E — Current Checkpoint

Smoke test on the real macOS Desktop + Backend passed:
- Desktop application launches.
- Backend is reachable on `127.0.0.1:8765`.
- Agent reports online.
- Workspace can be selected.
- Workspace Explorer loads/scans the workspace.
- Task submission reaches `POST /api/v1/task` and the task can be queried afterward.

The first manual natural-language file task exposed a real semantic parsing bug:

> `یک فایل به نام MYAGENT_REAL_TEST.md در workspace فعلی ایجاد کن و داخل آن بنویس: MyAgent real product test passed.`

Root cause:
- the request reached the semantic/action layer and was recognized as a file operation;
- `backend/agent/semantic/action_mapper.py` did not support the valid Persian syntax `داخل آن بنویس: <content>`;
- content extraction therefore produced no usable content and the create-file action could not execute successfully.

Fix prepared in PR #52:
- PR #52 — `fix: parse Persian file content in real product tasks`
- head: `4217980dd9be507eab5254ae8345d68b61704194`
- adds support for the exact manual-test syntax and regression coverage.
- **PR #52 is not merged yet; local executable validation is required before merge.**

### Provider Runtime Restore — PR #53

PR #53:
- `fix: restore enabled provider runtime after desktop restart`
- head: `fb9854f9bc13407326c5024f0b1400f7328fbeda`
- target: `main`
- status at this checkpoint: open, not merged.

Implementation behavior:
- `ProviderRuntime` preloads enabled Web providers during Desktop startup.
- persisted `configuration.authenticated=true` is used only as explicit non-secret authentication confirmation.
- no credentials, cookies, tokens, or passwords are persisted.
- the provider WebView is mounted as a hidden 1×1 view so the startup lifecycle can establish the controller/bridge/backend registration without opening Provider Panel.
- `AIWebViewManager` reuses the startup-created controller when the Provider Panel is later opened.

Focused local validation on the PR branch:
- `flutter test test/services/provider_definition_service_test.dart test/screens/provider_panel_dynamic_test.dart test/webviews/ai_webview_manager_test.dart` — **15/15 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed**

Real local macOS startup validation:
- clean validation worktree: `/Users/milad/Documents/Develop/myagent-provider-restore`
- branch: `fix/provider-runtime-restore`
- head: `fb9854f9bc13407326c5024f0b1400f7328fbeda`
- Desktop launched successfully with `flutter run -d macos`.
- without opening Provider Panel, startup emitted:
  - `AIWebView initState: https://chatgpt.com/`
  - `AIWebView page started: https://chatgpt.com/`
  - `AIWebView page finished: https://chatgpt.com/`
- backend runtime verification through `curl -s http://127.0.0.1:8765/api/v1/providers` reported:
  - `openai.connected=true`
  - `openai.login_time=2026-09-18T05:14:45.104166`
  - other listed Web providers remained `connected=false`

This establishes the required startup behavior: after a previous authenticated/enabled provider configuration, the provider runtime is restored and connected in the backend on Desktop startup without requiring the user to open Provider Panel.

Separate runtime UI observations during the same launch:
- `RenderFlex overflowed by 21 pixels on the right` at `desktop/lib/screens/workspace_explorer.dart:199:22`, with available width `99.5`.
- `setState() or markNeedsBuild() called during build` was also observed.
- These observations did not prevent the provider startup restoration from reaching `openai.connected=true` and remain separate UI issues requiring independent reproduction/fix.

### Current UI Issue Observed During Manual Test

The Desktop also reports a real Flutter layout issue:

- `RenderFlex overflowed by 21 pixels on the right`
- widget: `Row`
- file: `desktop/lib/screens/workspace_explorer.dart:199:22`
- available width reported by Flutter: `99.5`

This is a genuine Desktop UI bug, but it is independent of the Provider authentication path and was not the root cause of the failed Persian file task.

`Failed to foreground app; open returned 1` was also observed during `flutter run -d macos`; it is currently treated as a separate macOS foregrounding/runtime issue until reproduced as a functional blocker.

### Current Next Action

1. Complete and commit the PR #53 validation evidence/documentation sync.
2. Perform final PR #53 review and merge only after the documented local acceptance evidence is present.
3. Validate PR #52 locally and merge it if the regression and focused tests pass.
4. Re-run the exact real manual file task and verify `MYAGENT_REAL_TEST.md` is physically created in the selected workspace with the expected content.
5. Address the observed `WorkspaceExplorer` `RenderFlex` overflow as a separate Desktop UI fix.
6. Continue real failure/cancellation UI tests and, if available, real allowlisted Android Studio launch evidence.
7. Keep GitHub Actions informational; local executable evidence remains the project validation criterion.

## Phase 10 Release Gate

Phase 10 implementation در main تکمیل شده، اما closure/release gate آن مستقل از Phase 11 باقی مانده است. GitHub CI evidence is treated as an infrastructure concern and is not used as a substitute for the local executable validation criterion adopted for this project.

## Canonical Phase 11 Documentation

- `docs/roadmap/CURRENT_PHASE.md`
- `docs/roadmap/PHASE11_PROVIDER_DESKTOP_LIFECYCLE.md`
- `docs/roadmap/PHASE11_COMPUTER_USE.md`
- `docs/history/PHASE11_CLOSURE.md`
- `docs/history/VALIDATION_LOG.md`
