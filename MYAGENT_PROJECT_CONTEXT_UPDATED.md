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

**Phase 11 — Product E2E Completion and Controlled Computer Use** در مرحله نهایی validation محصول است. Implementation و focused executable evidence تکمیل شده و اکنون یک **Real Product E2E success slice** نیز روی Desktop واقعی macOS + Backend محلی با موفقیت اجرا شده است.

قابلیت‌های مهم Phase 11 که در `main` موجود و merge شده‌اند:

- Dynamic Provider Desktop lifecycle
- Web Provider authentication lifecycle
- SecretStore و OS-native credential boundaries
- Runtime Provider credential resolution
- Cross-platform Computer Use execution boundary
- macOS application lifecycle adapter
- macOS screen observation
- guarded macOS input automation (`CLICK`, `TYPE_TEXT`, `PRESS_KEY`)
- bounded process execution برای `flutter` و `dart`
- allowlisted Android Studio project launch
- Workspace Explorer mutation UI
- Task History metadata و Execution Viewer
- Product E2E workflow contract برای `create_directory → create_file → ide → process`
- bounded real Product E2E success/failure/cancellation از مسیر `RequestWorker → ExecutionEngine → Orchestrator → ProcessManager`
- automatic restoration of enabled Web provider runtimes at Desktop startup
- Persian natural-language file-content parsing برای syntax واقعی `داخل آن بنویس: <content>`

## Recent Merged Changes

- PR #52 — `f8f12b313acb9c17698dddb05c797626a8dd5de8` — Persian file-content parsing regression fix در `action_mapper.py`.
- PR #53 — `636c6c0ee5761e495f48bea2a44a195457a16cae` — automatic provider runtime restoration at Desktop startup.
- PR #54 — `d56283cf407b1036e031917d6ea889bcdb9acc` — Workspace Explorer responsive layout.
- PR #55 — `b0d33295d10e5688d3be59e0517e849e2d9b3c3a` — narrow Workspace Explorer header.
- PR #56 — `9e4d8813010fe7e55ba0986501311af8548d4696` — Flutter build/lifecycle layout hardening and narrow-layout regression coverage.
- PR #57 — `d6cb1bb846d744757150b4365f5006c9109061f9` — very-narrow Workspace Explorer overflow fix.
- PR #58 — `1d5ae65fed4f5558b604f1b53f8e91079e89dc68` — `LayoutBuilder`/`ParentDataWidget` misuse fix.
- PR #59 — `9d228300f931fb931d143eb498699279cb75dafc` — TaskExecutionViewer vertical-overflow fix.
- PR #60 — `1b5eb5f9ffec65e277259416012eb6f9f796bede` — **semantic IntentConverter fix for the exact Persian real-product file-content syntax**, with regression test.

## Real Product E2E Validation — Current Evidence

On the clean local validation worktree `/Users/milad/Documents/Develop/myagent-e2e-validation`, after `git pull --ff-only origin main`, the real macOS Desktop was launched with `flutter run -d macos`.

Observed runtime evidence:

- macOS Desktop built and launched successfully.
- `AIWebView initState: https://chatgpt.com/`
- provider WebView page started and finished loading.
- the exact natural-language task was submitted:
  `یک فایل به نام MYAGENT_REAL_TEST.md در workspace فعلی ایجاد کن و داخل آن بنویس: MyAgent real product test passed.`
- Backend task history now contains the newest request `edb0a6a7-61e3-4428-971d-b5a7626c76f8` with `status: completed` and message `Task completed successfully`.
- The previous identical requests that failed before PR #60 remain historical failures and are not overwritten.
- The observed successful task was created at `2026-09-18T08:02:51.914952+00:00` and reached `completed` at `2026-09-18T08:02:51.927959+00:00`.

The `cat/find` verification command produced no file path/content in the submitted terminal output, so the **task lifecycle is proven successful, but physical file-content verification is not yet recorded as evidence**.

The shell also printed `zsh: command not found: #` because the user pasted a comment line beginning with `#` into an interactive shell; this is unrelated to the MYAGENT task execution and has no project impact.

## Known Separate Runtime Observation

`Failed to foreground app; open returned 1` still appears during `flutter run -d macos`. It is treated as a separate macOS foregrounding/runtime observation and has not been shown to block the successful task execution.

## Current Next Action

1. Verify physically that `MYAGENT_REAL_TEST.md` exists in the selected workspace and contains exactly `MyAgent real product test passed.`.
2. Record the successful real Product E2E task lifecycle plus physical file verification in the validation history.
3. After that evidence is recorded, review remaining Phase 11 closure requirements and determine whether any environment-dependent evidence is still optional versus required.
4. Keep GitHub Actions informational; local executable evidence remains the project validation criterion.

## Canonical Phase 11 Documentation

- `docs/roadmap/CURRENT_PHASE.md`
- `docs/roadmap/PHASE11_PROVIDER_DESKTOP_LIFECYCLE.md`
- `docs/roadmap/PHASE11_COMPUTER_USE.md`
- `docs/history/PHASE11_CLOSURE.md`
- `docs/history/VALIDATION_LOG.md`
- `docs/history/PHASE11_REAL_PRODUCT_E2E_2026-09-18.md`
