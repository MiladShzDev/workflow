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

**Phase 10 — Desktop Task History & Execution Detail Integration: Slice 10.2 Complete and Navigation Integration Validation Complete; Detail Failure-Semantics Hardening, Task Execution Viewer Coverage and Task History Viewer Contract Coverage Complete and Validated**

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
- `208d885eac3b95404dc5474b0b44df4c236fd3e3` — deduplicate propagated engine cancellation per request ID.
- `d6598caec10e0045354466ffb349a331698d1050` — Task API request identity lifecycle coverage.

Validated contracts:
1. One `request_id` is preserved through Task API submit, status, cancellation and terminal state.
2. Cancellation propagates through RequestWorker → ExecutionEngine → ProviderBridge, with duplicate cancellation suppressed.
3. Desktop Bridge cancellation remains explicit and terminal and cannot become false success.
4. Request timeout becomes terminal `failed`, invokes engine cancellation once and cleans the running task.
5. Engine/provider failures remain terminal `failed` and are not converted into false completion by the Desktop status lifecycle.

Validation evidence:
- Backend CI Run `34611589485` — **success**.
- Backend tests: **140 tests passed**.
- Local Desktop: `flutter analyze` passed; `flutter test` passed **16/16**.

The first identity-test CI attempt exposed an invalid test assumption (`created → running`). The test was aligned with the actual lifecycle contract (`created → queued`), and the subsequent CI run passed.

### Phase 9 Exit Criteria

- Task API identity and lifecycle: validated
- Desktop bridge input contract: validated
- Desktop bridge lifecycle/timeout/cancellation: validated
- Backend cancellation propagation: validated
- Timeout/failure truthful terminal states: validated
- Desktop local validation: validated
- Backend CI validation: validated

**Phase 9 is closed.**

### Phase 10 — Desktop Task History & Execution Detail Integration

**Status:** Slice 10.2 complete and Navigation Integration Validation complete; Detail Failure-Semantics Hardening, Task Execution Viewer Coverage and Task History Viewer Contract Coverage complete and validated.

Objective: connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior.

### Slice 10.1 — Task History → Execution Detail Integration

Implemented and validated:
- Task History preserves the exact `request_id`.
- Historical task detail is loaded through the existing `GET /api/v1/task/{request_id}` contract.
- Historical task detail opens in the existing Task Execution Viewer.
- Existing statuses remain unchanged: `completed`, `failed`, `cancelled`, `queued`, and `running`.
- Failed detail lookup does not invoke the successful selection callback or claim false detail state.

Implementation/test commits:
- `0b084ba` — connect Task History selection to Task Execution Detail.
- `1af7a73` — preserve the task history detail navigation contract.
- `1af6603` — open historical task details from the Execution Viewer.
- `26eddff` — validate Task History detail navigation with focused widget tests.

Validation evidence:
- Dedicated widget tests: **2/2 passed**.
- `flutter analyze`: **passed** (`No issues found!`).
- Full Desktop test suite: **17/17 passed**.
- `git diff --check`: **passed**.

### Slice 10.2 — First-Class Desktop Task History Navigation

Implemented and validated:
- Desktop shell exposes a first-class Task History entry point before an execution is selected.
- Existing `TaskHistoryViewer` route returns the exact historical task detail.
- Historical detail uses the existing `GET /api/v1/task/{request_id}` contract.
- Historical detail opens in the existing `TaskExecutionViewer`.
- Failed detail lookup remains fail-closed.

Implementation commits:
- `f4ceed87285dad026014ffae7e3df540b3d7fee7` — expose Task History navigation from the Desktop shell.
- `36ebfde55b26472df6cb92853683e1fd974be645` — validate route-style Task History navigation.

Validation evidence:
- `flutter analyze`: **passed** (`No issues found!`).
- Focused Task History widget tests: **3/3 passed**.
- Full Desktop Flutter test suite: **18/18 passed**.
- `git diff --check`: **passed**.

### Navigation Integration Validation

The shell-to-detail navigation chain has been validated without changing the backend or Task API contract:

`History button → TaskHistoryViewer → GET /api/v1/task/{request_id} → exact historical detail → TaskExecutionViewer`

Validated behavior:
- Shell History entry point is exercised through the stable `task-history-button` key.
- Historical selection resolves the exact persisted `request_id`.
- Detail lookup uses the exact `/api/v1/task/{request_id}` endpoint.
- Successful detail is propagated to the execution-detail presentation path.
- Failed detail lookup remains fail-closed and does not claim successful selection.

Validation evidence from local Desktop execution:
- `flutter test test/screens/agent_shell_navigation_test.dart` — **3/3 passed**.
- `flutter test test/screens/task_history_viewer_test.dart` — **3/3 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Detail Failure-Semantics Hardening

Repository inspection identified a concrete contract gap in the historical detail path:
- Backend `GET /api/v1/task/{request_id}` can return HTTP 200 with `success: false` for a missing request.
- Desktop `TaskService.getTaskStatus()` previously converted that application-level failure into a synthetic failed task map.
- `TaskHistoryViewer` treated any non-null detail as a successful selection, so an API-level `success: false` response could incorrectly open Task Execution Detail instead of failing closed.
- Returned detail identity was not explicitly checked against the requested `request_id`.

Implemented:
- `TaskService.getTaskStatus()` now returns `null` for application-level `success: false` responses.
- Returned detail is rejected when its `id` is missing or does not exactly match the requested `request_id`.
- Existing HTTP/network/malformed-response failures remain fail-closed.
- No backend or Task API contract was changed.

Implementation commit:
- `8d1dd46e6d47b5ec7e2006c314f1aff40f30bd80` — keep task detail lookup fail-closed.

Regression test commit:
- `008e6d98a13b581b2654c5e8424fc5e233c90dfb` — cover HTTP failure, application-level failure, and request-identity mismatch.

Validation evidence:
- `flutter test test/screens/task_history_viewer_test.dart` — **5/5 passed**.
- `flutter test test/screens/agent_shell_navigation_test.dart` — **3/3 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Task Execution Viewer Coverage

A dedicated widget test suite covers the existing Task Execution Detail presentation path without introducing a second execution protocol. The coverage includes selected execution rendering, action rendering, successful metrics, HTTP-failure metrics handling, empty-action state, and navigation from the Execution Viewer into exact historical task detail.

Implementation/test commits:
- `bcb75a7d22a974246e4877f9ae0d5414025a82b0` — add Task Execution Viewer widget coverage.
- `f256aa06008b699285029ac51e5b1649314daf2f2` — make MetricsService HTTP client injectable for deterministic tests.
- `ea9a9970c04372068098940a4e0024649516a734` — align TaskService status test with the fail-closed application-level failure contract.
- `e6f7ca41fb3ceea552e74bda2312b37a8d58765e` — align execution viewer metrics test with the existing nested `metrics` response contract.
- `f695ee2c6e437c1a3bb533b272d328ec1ab6e049` — fail closed on recent-task request identity and correct sidebar Material context.
- `4eb2dcb657ed12e37b04156ea628883e08d7bc86` — cover execution viewer history navigation.

Validation evidence:
- `flutter test test/screens/task_execution_viewer_test.dart` — **3/3 passed**.
- `flutter test` — **28/28 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

The Desktop execution-detail presentation path now has dedicated coverage for its history navigation path, while the backend, Task API contract, and canonical execution boundary remain unchanged.

### Task History Viewer Contract Coverage

A concrete Desktop test-coverage gap in the existing Task History path was expanded without changing production or API contracts.

Covered existing behavior:
- status filter selection
- paginated history loading with the next offset and page append
- refresh from the initial offset
- empty history state
- history HTTP failure and retry state
- existing historical task selection behavior
- stale initial-response protection
- stale load-more response protection
- duplicate load-more interaction path while pagination is in flight

Test implementation commit:
- `35f206c15bc7487ed948e42abddecc57adb82813` — extend TaskHistoryViewer contract/race coverage and normalize test imports

Validation evidence:
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**
- `flutter test` — **35/35 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed**

The duplicate-load-more test validates the observable UI loading boundary and single observed pagination request; it does not claim direct invocation of the private `_load` method. No backend, Task API, lifecycle, or execution-boundary contract was changed.

### Phase 10 Guardrails
- Reuse existing Task API and request identity contracts.
- Do not introduce a second history/detail protocol.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- Keep provider/WebView runtime composition separate from shell-level Task navigation.
- A slice/refactor is complete only with reproducible validation evidence.

### Current Next Action
Repository inspection for the next evidence-backed Phase 10 requirement. Inspect the Desktop shell, Task History, Task Execution Detail, navigation entry points, related contracts, and tests. Do not invent a Slice 10.3 from assumptions.

هر slice باید قبل از slice بعدی با evidence واقعی بسته و docs آن sync شود.
