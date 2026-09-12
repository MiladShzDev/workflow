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

## Current Phase

**Phase 10 — Desktop Task History & Execution Detail Integration: WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Slice 10.2, Navigation Integration Validation, Detail Failure-Semantics Hardening, Task Execution Viewer Coverage, and Task History Viewer Contract Coverage complete and validated**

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

### WorkspaceService / Workspace Explorer Contract Hardening and Consolidation

Implemented and validated:
- Backend `GET /api/v1/workspace/scan` returns entries under `files`; Desktop `WorkspaceService.scanWorkspace()` now consumes that actual field instead of `entries`.
- Malformed/non-map scan payloads and non-list `files` payloads fail closed to `[]`.
- `readFile()` rejects malformed payloads and non-string `content`.
- `WorkspaceService` supports an injectable HTTP client for deterministic tests.
- `WorkspaceExplorer` now uses the canonical `WorkspaceService` for scan and file-open operations.
- `main.dart` now opens workspace files through `WorkspaceService` instead of the obsolete duplicate `FileSystemService`.
- The obsolete duplicate `desktop/lib/services/filesystem_service.dart` has been removed after tracing its remaining consumer.
- No backend API contract was changed.

Implementation/test commits:
- `854efd514fa8b0e2f9085fb953dc90c1a621082b` — align WorkspaceService with the backend `files` contract and harden parsing.
- `83615b7d4d9f7f2da182d53bfeff5fff985cfce9` — add focused WorkspaceService contract tests.
- `564d95b632427976e1680eb4b13ed4191d8bd6d9` — route Workspace Explorer through the canonical WorkspaceService.
- `61a5c2b0c43aef6e307510e6010273580f0a3897` — add focused Workspace Explorer widget coverage.
- `225b948098ce4fe804bf20e07eef13b4dea42f51` — route the remaining main-shell workspace file-open consumer through WorkspaceService.
- `4eea0455b0631f7a394c2efa2c85da7a7a3b7e94` — remove the obsolete duplicate FileSystemService.

Validation evidence:
- `flutter test test/screens/workspace_explorer_test.dart` — **2/2 passed**.
- `flutter test test/services/workspace_service_test.dart` — **3/3 passed**.
- `flutter test` — **40/40 passed**.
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
- `152ccb6f7f5017dd27958f0a33b1ca704bd5b72d` — harden Task API `provider_names` input validation.
- `6da0e43560f6db6045b406226f7fd4539e831db9` — add regression coverage for malformed and valid provider-name payloads.

Validation evidence:
- `python -m unittest tests/test_api_task_request_identity.py tests/test_request_worker.py` — **11/11 passed**.
- `python -m unittest discover -s tests -p 'test_*.py'` — **142/142 passed**.
- Existing `datetime.utcnow()` deprecation warnings were emitted; the full suite exited successfully.

### Slice 10.1 — Task History → Execution Detail Integration

Implemented and validated:
- Task History selection preserves the exact `request_id`.
- Historical task detail is loaded through the existing `GET /api/v1/task/{request_id}` contract.
- Historical task detail opens in the existing Task Execution Viewer.
- Existing statuses remain unchanged: `completed`, `failed`, `cancelled`, `queued`, and `running`.
- Failed detail lookup remains fail-closed and does not invoke successful selection.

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

Validation evidence:
- `flutter test test/screens/agent_shell_navigation_test.dart` — **3/3 passed**.
- `flutter test test/screens/task_history_viewer_test.dart` — **3/3 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Detail Failure-Semantics Hardening

Implemented and validated:
- `TaskService.getTaskStatus()` returns `null` for application-level `success: false` responses.
- Returned detail is rejected when its `id` is missing or does not exactly match the requested `request_id`.
- Existing HTTP/network/malformed-response failures remain fail-closed.
- No backend or Task API contract was changed.

Validation evidence:
- `flutter test test/screens/task_history_viewer_test.dart` — **5/5 passed**.
- `flutter test test/screens/agent_shell_navigation_test.dart` — **3/3 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Task Execution Viewer Coverage

Validation evidence:
- `flutter test test/screens/task_execution_viewer_test.dart` — **3/3 passed**.
- `flutter test` — **28/28 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Task History Viewer Contract Coverage

Validation evidence:
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**.
- `flutter test` — **35/35 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Phase 10 Guardrails
- Reuse existing Task API and request identity contracts; do not invent a second history/detail protocol.
- Historical task selection must resolve through the exact persisted `request_id`.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- Keep provider/WebView runtime composition separate from shell-level Task navigation.
- Workspace Explorer must consume the actual backend workspace response contract and fail closed on malformed payloads.
- A slice/refactor is complete only with reproducible validation evidence.
- Task API provider selection input must be validated at the API boundary before entering TaskRunner.

### Current Next Action
Repository inspection for the next evidence-backed Phase 10 requirement. Do not invent a Slice 10.3 from assumptions; inspect the current Desktop/backend contracts and tests before selecting the next concrete gap.
