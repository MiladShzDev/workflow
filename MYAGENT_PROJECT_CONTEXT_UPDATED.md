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

**Phase 10 — Desktop Task History & Execution Detail Integration: ProviderBridge status-contract hardening complete and validated; WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Desktop task-submission rejection hardening complete and validated; ProviderService contract/parsing, polling lifecycle, application-level rejection, and request-identity hardening complete and validated; AIWebViewManager provider lifecycle hardening and AIWebView bridge-registration ownership refactor complete and validated; TaskService request-identity type and history hardening complete and validated; TaskExecutionViewer lifecycle hardening complete and validated; RequestState response-state fail-closed hardening complete and validated; RequestStore atomic persistence and directory durability hardening complete and validated; Slice 10.2 and prior Phase 10 validation slices complete and validated**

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

**Status:** ProviderBridge status-contract hardening complete and validated; WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Desktop task-submission rejection hardening complete and validated; TaskService Task History contract hardening complete and validated; ProviderService contract/parsing, polling lifecycle, application-level rejection, and request-identity hardening complete and validated; AIWebViewManager provider lifecycle hardening and AIWebView bridge-registration ownership refactor complete and validated; TaskService request-identity type hardening complete and validated; TaskExecutionViewer lifecycle hardening complete and validated; RequestState response-state fail-closed hardening complete and validated; RequestStore atomic persistence and directory durability hardening complete and validated; Slice 10.2 and prior Phase 10 validation slices complete and validated.

Objective: connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior. Phase 10 also records evidence-backed Desktop surface hardening discovered through repository inspection without inventing a new backend protocol.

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
- `0eb257b929dd1e52091e22a2ea09ced9f464a8fb` — unique temporary file, file sync, atomic replacement and cleanup.
- `c7e2cddd738478b72073b20a6fbbea5fc648afab` — directory `fsync()` durability hardening.

Test commits:
- `e5dcff13e48d21adc87ddaa5907051705df8e388` — regression coverage for temporary-file cleanup on replacement failure.
- `9b7312a5ca0a53daeee41f94bcf900296bacffb9` — regression coverage for file/directory sync and persisted state.

Validation evidence from local Backend execution:
- `python -m unittest tests/test_request_state_response_contract.py tests/test_request_worker.py` — **14/14 passed**.
- `python -m unittest discover -s tests -p 'test_*.py'` — **199/199 passed**.
- No test failures or errors were reported.

Validation history:
- `docs/history/VALIDATION_LOG.md`
- Documentation validation commit: `a822c35f17752cfef3e244705688b24f68552ad5`

### RequestState Response-State Fail-Closed Hardening

**Status:** Complete and validated

Concrete repository gap:
- `RequestState.set_response()` previously had a fallback that treated malformed or unrecognized responses as `completed`.
- This could convert malformed execution output into a false terminal success state.

Implemented:
- Explicit `completed`, `failed`, `no_provider_available`, and `cancelled` statuses now map to their corresponding lifecycle states.
- Boolean `success` maps to `completed`/`failed`.
- Malformed dicts and non-dict responses fail closed as `success: false`, `status: failed`, with reason `Invalid execution response`.
- Normalized response is stored before lifecycle status update.

Implementation commit:
- `99928301b07b1143c9c39193fdf5e570eedcd697`

Test commit:
- `2a8f48358704c5b122f29119e943b801b538e62b`

Validation evidence from local Backend execution:
- `python -m unittest tests/test_request_state_response_contract.py tests/test_request_worker.py` — **12/12 passed**.
- `python -m unittest discover -s tests -p 'test_*.py'` — **197/197 passed**.

No Provider API, Task API, or execution protocol changed.

### ProviderBridge Status Contract Hardening

**Status:** Complete and validated

Concrete repository gap:
- `ProviderBridge.execute()` previously called `provider.status().get("connected", False)` outside the protected execution boundary.
- A provider status exception could escape as an uncontrolled exception.
- A non-dict status payload could fail on `.get()`.
- Non-boolean truthy values such as `"true"` could be accepted as connected.

Implemented:
- `provider.status()` exceptions now fail closed with reason `Provider status check failed: ...`.
- Non-dict status payloads fail closed with reason `Invalid provider status`.
- `connected` must be the exact boolean `True`; otherwise the result is `Provider not connected`.
- All status-boundary failures preserve `provider` and `request_id` and publish `provider_error`.

Implementation commit:
- `271d10df294b927bc7e34786db58d8a743592528`

Test commit:
- `51ab7c3be84d9458df6ca1a0c92e63ab23c3926e`

Validation evidence from local Backend execution on 2026-09-12:
- Focused ProviderBridge + ExecutionEngine + MultiProviderExecutor regression suite — **41/41 passed**.
- `python -m py_compile agent/execution/provider_bridge.py agent/execution/multi_provider_executor.py agent/execution/execution_engine.py` — **passed**.
- `git diff --check` — **passed** (no output).

Validation history:
- `docs/history/PHASE10_PROVIDER_BRIDGE_STATUS_CONTRACT_HARDENING.md`
- Documentation validation commit: `14a68081c5bd8185298c32702934a4dcb55d62f8`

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
- `1dec73cceac789c6af23706a775ef182200e6145`
- `331c53321be9cad6917dc07fb76a87ded842e5c5`

Validation evidence:
- Focused ProviderService tests — **9/9 passed**.
- Full Desktop suite — **54/54 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### ProviderService Request Identity Hardening

**Status:** Complete and validated

Implemented and validated:
- `getRequestStatus(requestId)` requires the returned `request.id` to be a `String`.
- The returned request ID must exactly equal the requested `requestId`.
- Identity mismatch fails closed instead of allowing another request's status into the polling lifecycle.
- Provider contract documentation explicitly records this Desktop identity boundary.
- No backend Provider API endpoint or lifecycle state changed.

Implementation commit:
- `acd95f64f6c8a432354dbd61882eb2e5cdf48cd1`

Test commit:
- `47c3c2be455ea56992a084dcac756eacbea56a49`

Contract commit:
- `f781d47570cea8bfcc2fb9a7b2ac091c5eaba630`

Validation evidence:
- `flutter test test/services/provider_service_test.dart` — **15/15 passed**.
- `flutter test` — **85/85 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed** (no output).

### TaskService Request Identity / History Hardening

**Status:** Complete and validated

Implemented and validated:
- `getTaskHistory()` requires every history task entry to contain a non-empty `String` `id`.
- Missing, blank, numeric, or otherwise non-string task IDs cause the history response to fail closed.
- Task History UI coverage rejects malformed history before an invalid task can enter the detail-navigation path.
- No backend Task API endpoint or lifecycle state changed.

Implementation commit:
- `5c89bb04237ebd119e5e4c32c4068dceb5da7bf1`

Test commits:
- `835da25e162e82523f76e372494943d946f9e7dc7`
- `5d472f722f0abecace45e45837649d7ce33437c5`

Validation evidence:
- `flutter test test/services/task_service_identity_contract_test.dart` — **6/6 passed**.
- `flutter test test/services/task_service_test.dart` — **13/13 passed**.
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**.
- `flutter test test/services/bridge_server_test.dart` — **10/10 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed** (no output).

### TaskExecutionViewer Lifecycle Hardening

**Status:** Complete and validated

Concrete gap:
- `TaskExecutionViewer` initialized `selectedExecution` only in `initState()`. Reusing the same widget State while the parent supplied a different task/execution could leave the viewer displaying the previous selection.

Implemented:
- Added `didUpdateWidget()` to synchronize `selectedExecution` with the effective incoming task/execution when the selected object changes.
- No backend API, Task lifecycle, Provider protocol, or Workspace contract changed.

Implementation commit:
- `16302a6b2065c25ef27e809fd4c8406d18485caa`

Test commit:
- `3cbb60aa54386940947fa1642dc1673a220c52`

Validation evidence:
- `flutter test test/screens/task_execution_viewer_lifecycle_test.dart` — **1/1 passed**.
- `flutter test test/screens/task_execution_viewer_test.dart` — **3/3 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed** (no output).

### Current Next Action
Continue evidence-backed Phase 10 inspection from the current repository state. The ProviderBridge status contract, RequestState response-state contract, and RequestStore persistence/durability hardening are now validated; select the next concrete gap from repository code/contracts/tests rather than inventing a Slice 10.3.
