# MYAGENT — Project Documentation

این فایل **نقطه ورود رسمی (canonical entrypoint)** مستندات پروژه است.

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

## قانون استفاده

برای هر کار مهندسی ابتدا `docs/00_PROJECT_CONTEXT.md`، سپس سند domain مربوطه و در نهایت Repository واقعی بررسی شود.

ترتیب مرجع:

`Repository → Context → Architecture/ADR → Contracts → Current Phase → Validation → Changelog`

## وضعیت فعلی

**Phase 10 — Desktop Task History & Execution Detail Integration: ProviderBridge status-contract hardening complete and validated; WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Desktop task-submission rejection hardening complete and validated; ProviderService contract/parsing, polling lifecycle, application-level rejection, and request-identity hardening complete and validated; AIWebViewManager provider lifecycle hardening and AIWebView bridge-registration ownership refactor complete and validated; TaskService request-identity type and history hardening complete and validated; TaskExecutionViewer lifecycle hardening complete and validated; RequestState response-state fail-closed hardening complete and validated; RequestStore atomic persistence and directory durability hardening complete and validated; Slice 10.2 and prior Phase 10 validation slices complete and validated; TaskExecutionViewer cancellation/refresh/stale-response hardening complete and validated; AgentShell stale Recent Task selection hardening complete and validated; TaskHistoryViewer stale Task History selection and History-context selection hardening complete and validated**

### Phase 7 Final Status

Phase 7 — Multi-Provider Lifecycle Hardening با validation واقعی کامل شد:
- Request cancellation و queued cancellation
- Request-level timeout و cleanup
- Terminal-state integrity
- Request و provider bounded concurrency
- Multi-provider execution و forwarding
- Decision/Aggregation integration
- جلوگیری از orphan/duplicate execution

Validation: **25/25 OK**.

### Phase 8 — Production Hardening — Final

Phase 8 با validation واقعی کامل شد:
1. CI Baseline — Run `34589824690` — success
2. Malformed Provider Result Resilience — Run `34590225994` — success
3. RequestWorker → ExecutionEngine Failure Lifecycle — Run `34590322670` — success
4. Execution Boundary / ActionExecutor Failure Injection — Run `34590739621` — success
5. Provider Action Validation E2E — Run `34591178061` — success
6. Request pending-task resource limit — Run `34591506827` — success
7. Task API queue-saturation hardening — Run `34592053483` — success

### Phase 9 Objective

Validate and harden the production boundary between Flutter Desktop, WebView/Provider Bridge, FastAPI Task API, and backend request lifecycle without duplicating backend hardening already completed in Phase 8.

### Slice 9.1 — Task API Contract Hardening — Complete

Desktop `TaskService` now enforces the actual Task API submit/status contract and does not enter polling on rejected, malformed, or request-ID-missing submissions.

Validation: `flutter analyze` passed; `flutter test` passed **6/6**.

### Slice 9.2 — Bridge Input / Contract Hardening — Complete

The Flutter bridge boundary validates JSON/object shape, provider, prompt and request identity, returns client errors for malformed JSON/request payloads, and preserves application-level provider failures as `success: false` responses.

### Slice 9.3 — Bridge Lifecycle Hardening — Complete

The Provider WebView bridge lifecycle has explicit request tracking, cancellation, cleanup, JavaScript timeout, response timeout, provider-disconnect detection, unregister support, and cancellation endpoint handling.

Local validation:
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **passed** (`16/16`)

### Slice 9.4 — Cross-Layer Lifecycle Hardening — Complete

Implementation:
- `3709deb00ea266bc69a44ff861bee05715562220` — propagate cancellation from backend ProviderBridge to Desktop Bridge.
- `208d885eac3b95404dc5474b0b44df4c236fd3e3` — deduplicate engine cancellation per request ID.
- `d6598caec10e0045354466ffb349a331698d1050` — Task API request identity lifecycle coverage.

Validation evidence:
- Backend CI Run `34611589485` — **success**.
- Backend tests: **140 tests passed**.
- Local Desktop: `flutter analyze` passed; `flutter test` passed **16/16**.

**Phase 9 is closed.**

### Phase 10 — Desktop Task History & Execution Detail Integration

**Status:** ProviderBridge status-contract hardening complete and validated; WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Desktop task-submission rejection hardening complete and validated; TaskService Task History contract hardening complete and validated; ProviderService contract/parsing, polling lifecycle, application-level rejection, and request-identity hardening complete and validated; AIWebViewManager provider lifecycle hardening and AIWebView bridge-registration ownership refactor complete and validated; TaskService request-identity type hardening complete and validated; TaskExecutionViewer lifecycle hardening complete and validated; RequestState response-state fail-closed hardening complete and validated; RequestStore atomic persistence and directory durability hardening complete and validated; Slice 10.2 and prior Phase 10 validation slices complete and validated; TaskExecutionViewer cancellation/refresh/stale-response hardening complete and validated; AgentShell stale Recent Task selection hardening complete and validated; TaskHistoryViewer stale Task History selection and History-context selection hardening complete and validated.

Objective: connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior. Phase 10 also records evidence-backed Desktop surface hardening discovered through repository inspection without inventing a new backend protocol.

### TaskExecutionViewer Cancellation / Refresh / Stale Response Hardening

**Status:** Complete and validated

Implementation commits:
- `66ffb17a215d42fe8974c9a90075c4f6f4ae1a1e` — execution-viewer cancellation.
- `26c5fe5b775d6b98baf455c5570210e845aef1a3` — selected-task execution refresh.
- `3f51d02a39845cdd05f9cde23a6a09b428375514` — refresh/cancellation lifecycle serialization.
- `fbad8b0b9a6647e31bb4345bdeabb2defc3936f1` — stale response protection.

Regression test commits:
- `60c48a66d8d31908f63d4c714f7dfae8394ade9f`
- `2554809ec7b9418ec9b32a600a7d661df2cf01df`
- `2f142ac7f990c3e275f03ceda384318b47a7c227`

Validation evidence:
- Focused TaskExecutionViewer suite — **7/7 passed**.
- Full Desktop suite at validation time — **93/93 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### AgentShell Recent-Task Stale Selection Hardening

**Status:** Complete and validated

Concrete gap:
- An older asynchronous Recent Task detail response could overwrite a newer user selection.

Implemented:
- Added a selection-generation guard to `AgentShell.openRecentTask()`.
- New Task and task-completion selection changes invalidate older pending selection responses.
- A detail response is applied only while its generation is current and its returned request identity matches the requested task.
- No backend API, Task API contract, lifecycle state, or execution protocol changed.

Implementation commit:
- `05abcd22fd849a63159c35bdaf35002e4a1168c1`

Regression test commits:
- `9369def2df332ba990f48035140ef97c5a0e545d`
- `b0fba3976c5ef795246114a3a834177abc423338`

Validation evidence from developer execution on 2026-09-14:
- `flutter test test/screens/agent_shell_navigation_test.dart` — **6/6 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `flutter test` — **94/94 passed**.
- `git diff --check` — **passed**.

Validation record:
- `docs/history/PHASE10_AGENT_SHELL_STALE_SELECTION_2026-09-14.md`

### TaskHistoryViewer Stale Selection Race Hardening

**Status:** Complete and validated

Concrete gap:
- `TaskHistoryViewer._openTask()` loaded task detail asynchronously and could apply an older response after a newer user selection had already been made.

Implemented:
- Added a selection-generation guard to `_openTask()`.
- Every task selection advances the generation before starting its detail request.
- A detail response is applied only when its generation is still current, the widget remains mounted, and the returned task identity matches the requested task.
- Existing fail-closed detail semantics remain unchanged.
- No backend API, Task API contract, lifecycle state, or execution protocol changed.

Implementation commit:
- `37fb5f4553bbc7573cba2fe89849a7bec6047dbd`

Regression test commit:
- `2b38d8b3d5b1128057522868718543fe31e62671`

Validation evidence from developer execution on 2026-09-14:
- `flutter test test/screens/task_history_viewer_selection_race_test.dart` — **1/1 passed**.
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `flutter test` — **95/95 passed**.
- `git diff --check` — **passed**.

Validation record:
- `docs/history/PHASE10_TASK_HISTORY_VIEWER_STALE_SELECTION_2026-09-14.md`

### TaskHistoryViewer Selection Context Race Hardening

**Status:** Complete and validated

Concrete gap:
- A pending Task History detail response could complete after the user changed the History context, such as changing the status filter/resetting the list, and still trigger historical Task Execution navigation.

Implemented:
- A History reset now advances `_selectionGeneration`, invalidating all pending selections from the previous History context.
- Existing selection-generation, mounted-state, and request-identity guards remain in force.
- No backend API, Task API contract, lifecycle state, or execution protocol changed.

Implementation commit:
- `97618801ebbbb7c184dc8127c138d141f3d07130`

Regression test commit:
- `78c3c273cdff6ab41282bcab8a94ab3995c44609`

Validation evidence from developer execution on 2026-09-14:
- `flutter test test/screens/task_history_viewer_selection_context_race_test.dart` — **1/1 passed**.
- `flutter test test/screens/task_history_viewer_selection_race_test.dart` — **1/1 passed**.
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `flutter test` — **96/96 passed**.
- `git diff --check` — **passed**.

Validation record:
- `docs/history/PHASE10_TASK_HISTORY_VIEWER_SELECTION_CONTEXT_RACE_2026-09-14.md`

### RequestStore Atomic Persistence & Directory Durability Hardening

**Status:** Complete and validated

Concrete repository gap:
- `RequestStore.save()` previously used a fixed `.tmp` path, which could collide under concurrent saves for the same request.
- Temporary-file cleanup was not guaranteed when `os.replace()` failed.
- File contents were not explicitly flushed/synced before replacement, and the containing directory was not synced after the atomic rename.

Implemented:
- Each save uses a unique temporary file in the same storage directory.
- JSON data is flushed and `fsync()` is applied to the temporary file before replacement.
- Final persistence uses atomic `os.replace()`.
- Temporary files are cleaned up if replacement fails.
- The containing directory is synced after successful replacement to persist rename metadata.
- No RequestStore API, Task API, request lifecycle, or execution protocol contract changed.

Implementation commits:
- `0eb257b929dd1e52091e22a2ea09ced9f464a8fb`
- `c7e2cddd738478b72073b20a6fbbea5fc648afab`

Test commits:
- `e5dcff13e48d21adc87ddaa5907051705df8e388`
- `9b7312a5ca0a53daeee41f94bcf900296bacff9`

Validation evidence:
- `python -m unittest tests/test_request_state_response_contract.py tests/test_request_worker.py` — **14/14 passed**.
- Full backend suite at validation time — **199/199 passed**.

### RequestState Response-State Fail-Closed Hardening

**Status:** Complete and validated

Concrete repository gap:
- `RequestState.set_response()` previously treated malformed or unrecognized responses as `completed`.

Implemented:
- Explicit terminal statuses map deterministically.
- Boolean `success` maps to `completed`/`failed`.
- Malformed/non-dict responses fail closed as `success: false`, `status: failed`, with reason `Invalid execution response`.
- Normalized response is stored before lifecycle status update.

Implementation commit:
- `99928301b07b1143c9c39193fdf5e570eedcd697`

Test commit:
- `2a8f48358704c5b122f29119e943b801b538e62b`

Validation evidence:
- Focused RequestState/RequestWorker — **12/12 passed**.
- Full backend suite — **197/197 passed**.

No Provider API, Task API, or execution protocol changed.

### ProviderBridge Status Contract Hardening

**Status:** Complete and validated

Implemented:
- Provider status exceptions fail closed.
- Non-dict status payloads fail closed.
- `connected` requires exact boolean `True`.
- Status-boundary failures preserve provider/request identity and publish `provider_error`.

Implementation commit:
- `271d10df294b927bc7e34786db58d8a743592528`

Test commit:
- `51ab7c3be84d9458df6ca1a0c92e63ab23c3926e`

Validation evidence:
- Focused ProviderBridge + ExecutionEngine + MultiProviderExecutor — **41/41 passed**.
- `py_compile` — **passed**.
- `git diff --check` — **passed**.

### Phase 10 Backend Recovery Final Validation

**Status:** Complete and validated

Implementation/test commit:
- `d36e7b639bf6e681aef45bb2f6819f2074354aa3` — batch process-restart recovery coverage.

Validation documentation:
- `ca1a1535c5df1f28efadc8889def24806cb8b8d1`

Validation evidence:
- Recovery — **5/5 passed**.
- Task API recovery boundary — **3/3 passed**.
- Full backend — **276/276 passed**.

### Phase 10 Guardrails

- Reuse existing Task API and request identity contracts.
- Do not introduce a second history/detail protocol.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- Keep provider/WebView runtime composition separate from shell-level Task navigation.
- Task request identity must remain type-safe and must not be widened through implicit string coercion.
- TaskExecutionViewer asynchronous refresh/cancellation/detail responses must not mutate a newer selection or disposed widget state.
- AgentShell asynchronous Recent Task detail responses must not overwrite a newer user selection.
- TaskHistoryViewer asynchronous task-detail responses must not overwrite a newer user selection.
- TaskHistoryViewer History-context resets must invalidate pending task-detail selections from the previous context.

### Current Next Action
Continue evidence-backed Phase 10 repository inspection. The latest concrete Desktop selection/lifecycle race is now implemented, regression-covered, and validated. Select the next requirement from actual repository code/contracts/tests; do not invent a Slice 10.3 from assumptions.
