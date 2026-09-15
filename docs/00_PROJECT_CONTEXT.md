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
├── desktop/
├── protocols/
├── roadmap/
└── history/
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
- تعداد taskهای queued/running در RequestWorker نیز bounded است.
- API نباید rejection یا failure را به‌صورت false success گزارش کند.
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
- Backend CI baseline: Run `34589824690` — **success**
- Phase 8 malformed provider result resilience: Run `34590225994` — **success**
- Phase 8 RequestWorker → ExecutionEngine failure lifecycle: Run `34590322670` — **success**
- Phase 8 Execution Boundary / ActionExecutor failure injection: Run `34590739621` — **success**
- Phase 8 Provider Action Validation E2E: Run `34591178061` — **success**
- Phase 8 Request pending-task resource limit: Run `34591506827` — **success**
- Phase 8 Task API queue-saturation hardening: Run `34592053483` — **success**
- Phase 9 Slice 9.1 Task API contract: **6/6 Flutter tests passed**
- Phase 9 Slice 9.2 Bridge input/contract boundary: **validated**
- Phase 9 Slice 9.3 Bridge lifecycle hardening: **16/16 Flutter tests passed**
- Phase 9 Slice 9.4 Cross-layer lifecycle hardening: **140 backend tests passed in CI; 16/16 Desktop tests passed**
- Phase 10 Slice 10.1 Task History → Execution Detail integration: **2/2 focused tests passed; 17/17 Desktop tests passed**
- Phase 10 Slice 10.2 First-Class Desktop Task History Navigation: **3/3 focused tests passed; 18/18 Desktop tests passed**
- Phase 10 Navigation Integration Validation: **3/3 focused shell-history tests passed; 3/3 Task History tests passed; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 Detail Failure-Semantics Hardening: **5/5 Task History tests; 3/3 shell navigation tests; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 Task Execution Viewer Coverage: **3/3 dedicated tests; 28/28 Desktop tests; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 Task History Viewer Contract Coverage: **12/12 focused tests; 35/35 Desktop tests; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 WorkspaceService / Workspace Explorer contract hardening and consolidation: **2/2 Workspace Explorer tests; 3/3 WorkspaceService tests; 40/40 Desktop tests; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 Task API `provider_names` boundary hardening: **11/11 focused backend tests; 142/142 full backend tests**
- Phase 10 Desktop task-submission rejection hardening: **40/40 Desktop tests; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 ProviderService contract/parsing hardening: **7/7 focused tests; 50/50 Desktop tests; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 AIWebViewManager provider lifecycle hardening: **4/4 focused tests; 139/139 Desktop tests; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 ProviderPanel / WorkspaceExplorer lifecycle hardening: **4/4 focused Workspace Explorer tests; 137/137 Desktop tests; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 ActionExecutor validation-failure boundary hardening: **22/22 focused backend tests; 303/303 full backend tests; `compileall` passed; `git diff --check` passed**

## Current Phase

**Phase 10 — Desktop Task History & Execution Detail Integration: Task History/Execution Detail integration, Desktop lifecycle/selection hardening, Provider/WebView lifecycle hardening, and Action execution failure-boundary hardening complete and validated. Continue evidence-backed repository inspection for the next concrete requirement; do not invent a Slice 10.3.**

### Phase 8 Closure
Phase 8 — Production Hardening is complete. Its backend CI, failure-path, resource-limit, and Task API queue-saturation evidence is recorded in the roadmap and validation history.

### Phase 9 Closure

Phase 9 — Desktop ↔ Backend Integration & E2E Hardening is complete.

Key validated outcomes:
- Task API identity and lifecycle handling validated.
- Desktop bridge input contract validated.
- Desktop bridge lifecycle, timeout and cancellation validated.
- Backend cancellation propagation validated.
- Timeout and failure terminal states remain truthful.
- Backend CI and Desktop local validation passed.

Backend CI Run `34611589485` passed with **140 tests**. Local Desktop validation passed with `flutter analyze` and **16/16 tests**.

### Phase 10 Objective

Connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior. Phase 10 also records evidence-backed Desktop surface hardening discovered through repository inspection without inventing a new backend protocol.

### Latest Validated Phase 10 Batches

#### AIWebViewManager Lifecycle Generation Hardening

**Status:** Complete and validated.

Concrete gap:
- Async controller/provider registration could continue after `disconnect()` or `dispose()` and restore stale runtime state.

Implemented:
- Per-provider lifecycle generations.
- Explicit disposed-state guard.
- Generation checks around asynchronous controller update and provider registration.
- Cleanup of stale controller/bridge state when lifecycle changes.

Implementation commit: `dc07b81b67b33a677786831d9e9f9d0dfe55cad7`.
Test commit: `1d8d7bd53e1956e0a8122880f95c00622d1e7b22`.

Validation:
- `flutter test test/webviews/ai_webview_manager_test.dart` — **4/4 passed**.
- `flutter test` — **139/139 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

#### ProviderPanel / WorkspaceExplorer Lifecycle Hardening

**Status:** Complete and validated.

Concrete gaps:
- `ProviderPanel` did not dispose its owned `AIWebViewManager`.
- `WorkspaceExplorer` lacked a generation guard for asynchronous file-open responses.

Implementation:
- `ProviderPanel.dispose()` now disposes its owned manager.
- `WorkspaceExplorer._openFile()` uses a selection generation so stale file responses cannot replace a newer selection.

Implementation commits: `dc33b1f6b659765d4de27099ac3b501404af913b`, `7901bb9e2d04bf31f52486e92fcbd775affa4c13`.
Test/timing commits: `96a571c2a96dbad5dbd1c1d6150653343297d259`, `196d8b3f03ea7d23b36b77f9666dbfa66778f74e`.

Validation:
- `flutter test test/screens/workspace_explorer_test.dart` — **4/4 passed**.
- `flutter test` — **137/137 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

#### ActionExecutor Validation Failure Boundary Hardening

**Status:** Complete and validated.

Concrete gap:
- `ActionExecutor.execute()` called `ActionValidator.validate()` outside an exception boundary, allowing validator-internal failures to escape the canonical execution boundary.

Implementation:
- Validation exceptions are converted to `ActionResult(success=False, message="Action validation failed")`.
- Existing Action execution and result-contract validation remain unchanged.

Implementation commit: `9744f21190f73abadc80d39117839f79c2002edf`.
Test commit: `0b9c07162ffba1a3b14c5cc1c71d1d99346f4aab`.

Validation:
- Focused ActionExecutor/ActionProtocol/Planner tests — **22/22 passed**.
- Full backend suite — **303/303 passed**.
- `python -m compileall -q agent api core main.py` — **passed**.
- `git diff --check` — **passed**.

### ProviderService Contract / Parsing Hardening

Implemented and validated:
- `ProviderService` uses an injectable HTTP client for deterministic tests.
- Registration, disconnect, controller update and prompt operations catch transport errors, use timeouts and fail closed.
- JSON/object response parsing is type-safe.
- `getProviders()` requires a list-shaped `providers` payload whose entries are maps.
- `getRequestStatus()` requires `success: true` and a map-shaped `request`.
- `sendPromptAndWait()` requires a non-empty string `request_id`.
- Malformed and non-object responses fail closed.
- No Provider API endpoint or response contract was changed.

Implementation/test commits:
- `c002b38a3a8005257d7376836c31b12af5d8eab7`
- `5d7c4057bd895f7bb1b6c5b0a40472ee052a30bb`
- `dea81f3c93242f204c8ce5605df1a4ce12b0eabb`

Validation evidence:
- Focused ProviderService tests — **7/7 passed**.
- Full Desktop suite at validation time — **50/50 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### AIWebViewManager Provider Lifecycle Hardening

Implemented and validated:
- Successful provider disconnect marks the provider disconnected and clears runtime registration/controller/created-provider state.
- `WebViewBridgeService.unregister(provider)` is performed on successful disconnect and during manager disposal.
- A late `onControllerReady` after disconnect is cleaned up instead of recreating bridge state.
- A disconnect race during controller update cannot re-register the provider.
- Failed disconnect preserves runtime state.

Implementation/test commits:
- `3aa95d387946547ebc26704787bdb28045e64dae`
- `d6be5a6674ea01871523c5eca66c2267c1083c51`

Validation evidence:
- `flutter test test/webviews/ai_webview_manager_test.dart` — **2/2 passed**.
- Full Desktop suite — **52/52 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### AIWebView / Bridge Registration Ownership

Implemented and validated:
- Direct `WebViewBridgeService.register()` ownership was removed from `AIWebView`.
- `AIWebView` continues to invoke `onControllerReady` after page load.
- `AIWebViewManager` is the sole owner of provider/controller bridge registration.
- No backend API, provider protocol, request lifecycle state, or execution protocol changed.

Implementation commit:
- `bc0986d671bbd3aab9558f0d9be4c51406be15ee`

Validation evidence:
- `flutter test` — **52/52 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Desktop Task Submission Rejection Hardening

Implemented and validated:
- `AgentShell.sendMessage()` checks `queued['success']` before accepting a request ID or entering `waitForCompletion()` polling.
- Backend application-level rejection messages are surfaced when available.
- A response with `success: false` and an ID cannot become a running Desktop task.
- No backend API, lifecycle state, or execution protocol was changed.

Implementation commit:
- `674f3f6785ca072b7c9d07dde4e56bd33c423540`

Validation evidence:
- `flutter test` — **40/40 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### WorkspaceService / Workspace Explorer Contract Hardening and Consolidation

Implemented and validated:
- Backend `GET /api/v1/workspace/scan` returns entries under `files`; Desktop consumes that actual field.
- Malformed scan/read payloads fail closed.
- Workspace Explorer uses canonical `WorkspaceService` rather than the obsolete duplicate `FileSystemService`.
- No backend Workspace API contract changed.

Validation evidence:
- Workspace Explorer focused tests — **2/2 passed**.
- WorkspaceService focused tests — **3/3 passed**.
- Full Desktop suite — **40/40 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### Task API Provider Selection Boundary Hardening

Implemented and validated:
- `POST /api/v1/task` rejects malformed `provider_names` before entering `TaskRunner`.
- Valid provider-name lists are forwarded unchanged.
- No new lifecycle state or execution protocol was introduced.

Validation evidence:
- Focused backend tests — **11/11 passed**.
- Full backend suite at validation time — **142/142 passed**.

### Phase 10 Guardrails
- Reuse existing Task API and request identity contracts.
- Do not introduce a second history/detail protocol.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- Keep provider/WebView runtime composition separate from shell-level Task navigation.
- Workspace Explorer must consume the actual backend workspace response contract and fail closed on malformed payloads.
- Task API provider selection input must be validated at the API boundary before entering TaskRunner.
- Desktop task submission must not enter polling when the Task API returns an application-level rejection.
- Provider/WebView bridge registration ownership belongs to `AIWebViewManager`, not `AIWebView`.
- Provider lifecycle cleanup must handle disconnect races and late controller-ready callbacks without recreating bridge state.

### Current Next Action
Continue evidence-backed Phase 10 repository inspection. The latest concrete Desktop selection/lifecycle race and Action execution validation boundary are implemented, regression-covered, and validated. Select the next requirement from actual repository code/contracts/tests; do not invent a Slice 10.3 from assumptions.
