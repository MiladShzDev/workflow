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

## Current Phase

**Phase 10 — Desktop Task History & Execution Detail Integration: Slice 10.2 complete and Navigation Integration Validation complete; Detail Failure-Semantics Hardening, Task Execution Viewer Coverage, and Task History Viewer Contract Coverage complete and validated**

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

Connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior.

### Slice 10.1 — Task History → Execution Detail Integration

Implemented and validated:
- Task History selection preserves the exact `request_id`.
- Historical task detail is loaded through the existing `GET /api/v1/task/{request_id}` contract.
- Historical task details open in the existing Task Execution Viewer.
- Existing statuses remain unchanged: `completed`, `failed`, `cancelled`, `queued`, and `running`.
- Failed detail lookup remains fail-closed and does not invoke successful selection.

Implementation/test commits:
- `0b084ba` — connect Task History selection to Task Execution Detail.
- `1af7a73` — preserve the task history detail navigation contract.
- `1af6603` — open historical task details from the Execution Viewer.
- `26eddff` — validate Task History detail navigation.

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

Implemented and validated the shell-to-detail navigation chain without changing the backend or Task API contract:

`History button → TaskHistoryViewer → GET /api/v1/task/{request_id} → exact historical detail → TaskExecutionViewer`

Coverage includes:
- Shell History entry point is exercised through the existing stable `task-history-button` key.
- Historical selection resolves the exact persisted `request_id`.
- Detail lookup uses the exact `/api/v1/task/{request_id}` endpoint.
- Successful detail is propagated to the execution-detail presentation path.
- Failed detail lookup remains fail-closed and does not claim successful selection.

Validation evidence from local Desktop execution:
- `flutter test test/screens/agent_shell_navigation_test.dart` — **3/3 passed**.
- `flutter test test/screens/task_history_viewer_test.dart` — **3/3 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**

### Detail Failure-Semantics Hardening

Repository inspection identified a concrete contract gap in the historical detail path:
- Backend `GET /api/v1/task/{request_id}` can return HTTP 200 with `success: false` for a missing request.
- Desktop `TaskService.getTaskStatus()` previously converted that application-level failure into a synthetic failed task map.
- `TaskHistoryViewer` treated any non-null detail as a successful selection, so an API-level failure could incorrectly open Task Execution Detail.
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
- `f256aa06008b699285029ac51e5b1649314daf2f2` — make `MetricsService` HTTP client injectable for deterministic tests.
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
- Reuse existing Task API and request identity contracts; do not invent a second history/detail protocol.
- Historical task selection must resolve through the exact persisted `request_id`.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- Keep provider/WebView runtime composition separate from shell-level Task navigation.
- A slice is complete only with reproducible validation evidence.

### Current Next Action
Repository inspection for the next evidence-backed Phase 10 requirement. Inspect the Desktop shell, Task History, Task Execution Detail, navigation entry points, related contracts, and tests. Do not invent a Slice 10.3 from assumptions.

## Documentation Governance

هر مرحله واقعی باید implementation، validation، commit SHA، وضعیت فعلی و next step را در اسناد مرتبط ثبت کند. Changelog مرجع تصمیم معماری نیست؛ ADR و contractها مرجع هستند.
