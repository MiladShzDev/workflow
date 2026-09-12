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

**Phase 10 — Desktop Task History & Execution Detail Integration: WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Slice 10.2 and prior Phase 10 validation slices complete and validated**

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

**Status:** WorkspaceService / Workspace Explorer contract hardening and consolidation complete and validated; Task API `provider_names` boundary hardening complete and validated; Slice 10.2 and prior Phase 10 validation slices complete and validated.

Objective: connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior. Phase 10 also records evidence-backed Desktop surface hardening discovered through repository inspection without inventing a new backend protocol.

### WorkspaceService / Workspace Explorer Contract Hardening and Consolidation

Implemented and validated:
- Backend `GET /api/v1/workspace/scan` returns entries under `files`; Desktop `WorkspaceService.scanWorkspace()` consumes that actual field instead of `entries`.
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
- Valid provider-name lists are forwarded to the existing `TaskRunner.run()` path unchanged.
- No new lifecycle state or execution protocol was introduced.

Implementation/test commits:
- `152ccb6f7f5017dd27958f0a33b1ca704bd5b72d` — harden `provider_names` input validation at the Task API boundary.
- `6da0e43560f6db6045b406226f7fd4539e831db9` — add regression coverage for malformed and valid `provider_names` payloads.

Validation evidence:
- `python -m unittest tests/test_api_task_request_identity.py tests/test_request_worker.py` — **11/11 passed**.
- `python -m unittest discover -s tests -p 'test_*.py'` — **142/142 passed**.
- Full backend suite emitted only existing `datetime.utcnow()` deprecation warnings and exited successfully.

### Slice 10.1 — Task History → Execution Detail Integration

Implemented and validated:
- Task History preserves the exact `request_id`.
- Historical task detail is loaded through the existing `GET /api/v1/task/{request_id}` contract.
- Historical task details open in the existing Task Execution Viewer.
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
- `TaskHistoryViewer` treated any non-null detail as a successful selection, so an API-level `success: false` response could incorrectly open Task Execution Detail.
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

Dedicated widget coverage validates selected execution rendering, action rendering, successful metrics, metrics HTTP failure handling, empty actions, and history navigation into exact historical task detail.

Validation evidence:
- `flutter test test/screens/task_execution_viewer_test.dart` — **3/3 passed**.
- `flutter test` — **28/28 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Task History Viewer Contract Coverage

Dedicated coverage validates status filters, pagination, refresh, empty/error/retry behavior, stale-response protection, historical selection, and duplicate load-more interaction while pagination is in flight.

Test implementation commits:
- `35f206c15bc7487ed948e42abddecc57adb82813` — extend TaskHistoryViewer contract/race coverage and normalize test imports.
- `bd94de9dce15a2092d38d0c3b95459e839c91083` — strengthen duplicate load-more interaction coverage against the same pre-rebuild button target.

Validation evidence:
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**.
- `flutter test` — **35/35 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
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

### Current Next Action
Repository inspection for the next evidence-backed Phase 10 requirement. Do not invent a Slice 10.3 from assumptions; inspect the current Desktop/backend contracts and tests before selecting the next concrete gap.
