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

**Phase 10 — Desktop Task History & Execution Detail Integration: WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Desktop task-submission rejection hardening complete and validated; ProviderService contract/parsing, polling lifecycle, and application-level rejection hardening complete and validated; AIWebViewManager provider lifecycle hardening and AIWebView bridge-registration ownership refactor complete and validated; TaskService request-identity type hardening complete and validated; Slice 10.2 and prior Phase 10 validation slices complete and validated**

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

**Status:** WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Desktop task-submission rejection hardening complete and validated; TaskService Task History contract hardening complete and validated; ProviderService contract/parsing, polling lifecycle, and application-level rejection hardening complete and validated; AIWebViewManager provider lifecycle hardening and AIWebView bridge-registration ownership refactor complete and validated; TaskService request-identity type hardening complete and validated; Slice 10.2 and prior Phase 10 validation slices complete and validated.

Objective: connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior. Phase 10 also records evidence-backed Desktop surface hardening discovered through repository inspection without inventing a new backend protocol.

### ProviderService Application-Level Rejection Hardening

**Status:** Complete and validated

Repository inspection identified a concrete Desktop lifecycle gap: the Provider API can return HTTP 200 with `success: false` when a provider request cannot be queued. `ProviderService.sendPromptAndWait()` previously accepted that payload and could proceed toward request polling instead of failing immediately.

Implemented and validated:
- `sendPromptAndWait()` now requires `queued['success'] == true` before reading `request_id` or entering polling.
- Application-level rejection is propagated as an exception using the backend `reason` when available.
- Existing non-empty string `request_id` validation remains enforced.
- Regression coverage verifies rejection is detected before polling and exactly one HTTP request is made.
- No Provider API endpoint, backend lifecycle state, or execution protocol was changed.

Implementation commit:
- `7394ea6f5136d6d0a5d162f76ecba49f899117d`

Test commits:
- `b33133b3399fc92b061f81fc3470fc01edb2979b` — add application-level rejection regression test.
- `4d2c13493baa9d0f0cb24f5ca587490982fe94e4` — fix the async assertion so the HTTP request count is checked after the awaited rejection.

Validation evidence from local Desktop execution:
- `flutter test test/services/provider_service_test.dart` — **14/14 passed**.
- `flutter test` — **82/82 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed** (no output).

### ProviderService Contract / Parsing Hardening

Implemented and validated:
- `ProviderService` uses an injectable HTTP client for deterministic tests.
- Registration, disconnect, controller update and prompt operations catch transport errors, use timeouts and fail closed.
- JSON/object response parsing is type-safe.
- `getProviders()` requires a list-shaped `providers` payload whose entries are maps.
- `getRequestStatus()` requires `success: true` and a map-shaped `request`.
- `sendPromptAndWait()` requires a non-empty string `request_id`.
- Malformed and non-object responses do not become synthetic success.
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

### ProviderService Polling Lifecycle Hardening

Implemented and validated:
- `waitForCompletion()` treats `completed`, `failed`, and `cancelled` as terminal states.
- Non-terminal provider requests are bounded by an overall polling timeout instead of polling forever.
- Polling interval and timeout are injectable through method parameters for deterministic lifecycle tests.
- `sendPromptAndWait()` preserves request identity validation while using the hardened polling lifecycle.
- No Provider API endpoint or backend request-state contract changed.

Implementation/test commits:
- `1dec73cceac789c6af23706a775ef182200e6145` — add cancelled terminal-state handling and bounded polling lifecycle.
- `331c53321be9cad6917dc07fb76a87ded842e5c5` — fix timeout test import.

Validation evidence:
- Focused ProviderService tests — **9/9 passed**.
- Full Desktop suite — **54/54 passed**.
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
- `flutter analyze` — **passed** (`No issues found!`).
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
- `AgentShell.sendMessage()` now checks `queued['success']` before accepting a request ID or entering `waitForCompletion()` polling.
- Backend application-level rejection messages are surfaced to the user when available.
- A response such as `{success: false, id: rejected-id, status: failed, message: Task could not be queued}` cannot become a running Desktop task.
- The accidental `main.dart` truncation introduced during the hardening edit was restored to the valid shell implementation.
- No backend API, lifecycle state, or execution protocol was changed.

Implementation commit:
- `674f3f6785ca072b7c9d07dde4e56bd33c423540`

Validation evidence:
- `flutter test` — **40/40 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.
- Rejection regression confirmed no polling after application-level failure.

### TaskService Task History Contract Hardening

Implemented and validated:
- `TaskService.getTaskHistory()` now fails closed when the decoded response is not an object.
- `success: false` history responses are treated as failures rather than synthetic empty history.
- `success: true` requires `tasks` to be a list.
- Every history task entry must be a map.
- `count`, `offset`, and `limit` must be integers before the result is accepted.
- Valid task maps and backend pagination metadata are preserved.
- Existing `getTasks()` compatibility delegates to the hardened history path.
- No Task API backend contract, endpoint, or lifecycle state changed.

Implementation/test commits:
- `1cb21e41ceefb95b29f81ef4b96f5fa444e61f42`
- `a3cbef3a4c23f426d106a83c2d54151729b6564a`

Validation evidence:
- `flutter test test/services/task_service_test.dart` — **13/13 passed**.
- `flutter test` — **58/58 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### TaskService Request Identity Type Hardening

Implemented and validated:
- `TaskService.cancelTask()` now requires the returned `request.id` to be a `String` and to exactly match the requested `requestId`.
- `TaskService.getTaskStatus()` now requires the returned `request.id` to be a `String` and to exactly match the requested `requestId`.
- Numeric or otherwise non-string backend IDs are rejected instead of being coerced with `.toString()` into a valid request identity.
- `createTask()` already requires a non-empty string request ID before entering polling; this behavior remains unchanged.
- No backend Task API contract or lifecycle state was changed.

Implementation commit:
- `d0a710d078aea10497cdf6e6b0622a0ffbfbb99e`

Focused regression coverage:
- `desktop/test/services/task_service_identity_contract_test.dart`
- `454723d1812f0b77d740123e673cf57c615ef070`

Validation evidence from local Desktop execution on 2026-09-12:
- `flutter test test/services/task_service_test.dart` — **13/13 passed**.
- `flutter test test/services/task_service_identity_contract_test.dart` — **2/2 passed**.
- `flutter test` — **77/77 passed**.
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
- Valid provider-name lists are forwarded to the existing `TaskRunner.run()` path unchanged.
- No new lifecycle state or execution protocol was introduced.

Implementation/test commits:
- `152ccb6f7f5017dd27958f0a33b1ca704bd5b72d`
- `6da0e43560f6db6045b406226f7fd4539e831db9`

Validation evidence:
- `python -m unittest tests/test_api_task_request_identity.py tests/test_request_worker.py` — **11/11 passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **142/142 passed**

### Slice 10.1 — Task History → Execution Detail Integration

Implemented and validated:
- Task History preserves the exact `request_id`.
- Historical task detail is loaded through the existing `GET /api/v1/task/{request_id}` endpoint.
- The existing Task Execution Viewer can display the selected historical task.
- Existing statuses remain unchanged: `completed`, `failed`, `cancelled`, `queued`, and `running`.
- Failed detail lookup does not produce a false successful selection.

Validation evidence:
- Dedicated widget tests — **2/2 passed**
- `flutter analyze` — **passed**
- Full Desktop suite — **17/17 passed**
- `git diff --check` — **passed**

### Slice 10.2 — First-Class Desktop Task History Navigation

Implemented and validated:
- Desktop shell exposes a first-class Task History entry point before an execution is selected.
- Existing `TaskHistoryViewer` route returns the exact historical task detail.
- Historical detail uses the existing `GET /api/v1/task/{request_id}` contract.
- Historical detail opens in the existing `TaskExecutionViewer`.
- Failed detail lookup remains fail-closed.

Validation evidence:
- `flutter analyze` — **passed**.
- Focused Task History widget tests — **3/3 passed**.
- Full Desktop Flutter test suite — **18/18 passed**.
- `git diff --check` — **passed**.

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
- `git diff --check` — **passed**

### Task Execution Viewer Coverage

Dedicated widget coverage validates execution rendering, actions, successful metrics, metrics HTTP failure handling, empty actions, and history navigation into exact historical task detail.

Validation evidence:
- Dedicated Task Execution Viewer tests — **3/3 passed**.
- Full Desktop suite at that stage — **28/28 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**

### Task History Viewer Contract Coverage

Dedicated coverage validates status filters, pagination, refresh, empty/error/retry behavior, stale-response protection, historical selection, and duplicate load-more interaction while pagination is in flight.

Validation evidence:
- Dedicated Task History Viewer tests — **12/12 passed**.
- Full Desktop suite at that stage — **35/35 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**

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
- ProviderService polling must treat all Request Lifecycle terminal states (`completed`, `failed`, `cancelled`) as terminal and must not poll non-terminal requests indefinitely.
- Task history parsing must fail closed on malformed task lists, task entries, and pagination metadata.
- Task request identity must remain type-safe and must not be widened through implicit string coercion.
- ProviderService must reject application-level prompt failures before attempting request polling.
