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
- Phase 10 AIWebViewManager provider lifecycle hardening: **2/2 focused tests; 52/52 Desktop tests; `flutter analyze` passed; `git diff --check` passed**
- Phase 10 AIWebView bridge-registration ownership refactor: **52/52 Desktop tests; `flutter analyze` passed; `git diff --check` passed**

## Current Phase

**Phase 10 — Desktop Task History & Execution Detail Integration: WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Desktop task-submission rejection hardening complete and validated; ProviderService contract/parsing hardening complete and validated; AIWebViewManager provider lifecycle hardening and AIWebView bridge-registration ownership refactor complete and validated; Slice 10.2 and prior Phase 10 validation slices complete and validated**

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
- No backend API, provider protocol, request lifecycle state, or Workspace contract changed.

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
- The accidentally truncated `desktop/lib/main.dart` was restored to the valid shell implementation.
- No backend API, lifecycle state, or execution protocol was changed.

Implementation commit:
- `674f3f6785ca072b7c9d07dde4e56bd33c423540`

Validation evidence:
- `flutter test` — **40/40 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### WorkspaceService / Workspace Explorer Contract Hardening and Consolidation

Implemented and validated:
- Backend `GET /api/v1/workspace/scan` returns entries under `files`; Desktop `WorkspaceService.scanWorkspace()` consumes that actual field instead of `entries`.
- Malformed/non-map scan payloads and non-list `files` payloads fail closed to `[]`.
- `readFile()` rejects malformed payloads and non-string `content`.
- `WorkspaceService` supports an injectable HTTP client for deterministic tests.
- `WorkspaceExplorer` uses the canonical `WorkspaceService` for scan and file-open operations.
- `main.dart` opens workspace files through `WorkspaceService` instead of the obsolete duplicate `FileSystemService`.
- The obsolete duplicate `desktop/lib/services/filesystem_service.dart` has been removed after tracing its remaining consumer.
- No backend API contract was changed.

Validation evidence:
- Workspace Explorer focused tests — **2/2 passed**.
- WorkspaceService focused tests — **3/3 passed**.
- Full Desktop Flutter suite — **40/40 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Task API Provider Selection Boundary Hardening

Implemented and validated:
- `POST /api/v1/task` rejects non-list `provider_names` as `invalid_request`.
- Empty `provider_names` lists are rejected.
- Provider names must be non-empty strings; malformed values are rejected before entering `TaskRunner`.
- Valid provider-name lists are forwarded unchanged to the existing `TaskRunner.run()` path.
- No new lifecycle state or execution protocol was introduced.

Implementation/test commits:
- `152ccb6f7f5017dd27958f0a33b1ca704bd5b72d`
- `6da0e43560f6db6045b406226f7fd4539e831db9`

Validation evidence:
- Focused backend tests — **11/11 passed**.
- Full backend suite — **142/142 passed**.

### Slice 10.1 — Task History → Execution Detail Integration

Implemented and validated:
- Task History preserves the exact `request_id`.
- Historical task detail is loaded through the existing `GET /api/v1/task/{request_id}` contract.
- Historical task details open in the existing Task Execution Viewer.
- Existing statuses remain unchanged: `completed`, `failed`, `cancelled`, `queued`, and `running`.
- Failed detail lookup does not invoke the successful selection callback or claim false detail state.

Validation evidence:
- Dedicated widget tests: **2/2 passed**.
- `flutter analyze`: **passed**.
- Full Desktop test suite: **17/17 passed**.
- `git diff --check`: **passed**.

### Slice 10.2 — First-Class Desktop Task History Navigation

Implemented and validated:
- Desktop shell exposes a first-class Task History entry point before an execution is selected.
- Existing `TaskHistoryViewer` route returns the exact historical task detail.
- Historical detail uses the existing `GET /api/v1/task/{request_id}` contract.
- Historical detail opens in the existing `TaskExecutionViewer`.
- Failed detail lookup remains fail-closed.

Validation evidence:
- `flutter analyze`: **passed**.
- Focused Task History widget tests: **3/3 passed**.
- Full Desktop Flutter test suite: **18/18 passed**.
- `git diff --check`: **passed**.

### Navigation Integration Validation

Validated chain:

`History button → TaskHistoryViewer → GET /api/v1/task/{request_id} → exact historical detail → TaskExecutionViewer`

Validation evidence:
- Shell navigation tests — **3/3 passed**.
- Task History focused tests — **3/3 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### Detail Failure-Semantics Hardening

Implemented and validated:
- `TaskService.getTaskStatus()` returns `null` for application-level `success: false` detail responses.
- Missing/mismatched detail identity is rejected.
- HTTP/network/malformed-response failures remain fail-closed.
- No backend or Task API contract was changed.

Validation evidence:
- Task History focused tests — **5/5 passed**.
- Shell navigation focused tests — **3/3 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### Task Execution Viewer Coverage

Validation evidence:
- Dedicated Task Execution Viewer tests — **3/3 passed**.
- Full Desktop suite at that stage — **28/28 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### Task History Viewer Contract Coverage

Validation evidence:
- Dedicated Task History Viewer tests — **12/12 passed**.
- Full Desktop suite at that stage — **35/35 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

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
Repository inspection for the next evidence-backed Phase 10 requirement. Do not invent a Slice 10.3 from assumptions; inspect the current Desktop/backend contracts and tests before selecting the next concrete gap.
