# Roadmap

## Phase 1 — Workspace & Action Foundation
**Status: Complete**
Secure Workspace/FileSystem، ActionRegistry، Validator و Executor.

## Phase 2 — Semantic Layer
**Status: Complete**
SemanticAnalyzer، IntentConverter، ActionMapper و canonical ActionProtocol.

## Phase 3 — Provider Web Architecture
**Status: Complete**
Provider WebView، routing، response parsing و Flutter bridge.

## Phase 4 — Request Control Plane
**Status: Complete**
UUID identity، persistence، lifecycle، RequestWorker، cancellation، concurrency و timeout.

## Phase 5 — Observability & History
**Status: Complete**
Metrics API، desktop metrics، history و hardening.

## Phase 6 — Multi-Provider Decision Pipeline
**Status: Complete**
Bounded execution، Decision/Aggregation، ExecutionEngine integration و contract hardening.

## Phase 7 — Multi-Provider Lifecycle Hardening
**Status: Complete**
Cancellation/timeout/cleanup در provider fan-out و semaphore، orphan/duplicate prevention و interaction با RequestWorker. Validation نهایی: 25/25 OK.

## Phase 8 — Production Hardening
**Status: Complete**
Backend CI، failure-injection/resilience validation، resource limits و truthful Task API queue-saturation behavior validated with real CI evidence.

### Phase 8 Validation Evidence
- CI baseline Run `34589824690` — success
- Malformed provider result Run `34590225994` — success
- RequestWorker → ExecutionEngine failure lifecycle Run `34590322670` — success
- Execution Boundary failure injection Run `34590739621` — success
- Provider Action Validation E2E Run `34591178061` — success
- Request pending-task resource limit Run `34591506827` — success
- Task API queue-saturation hardening Run `34592053483` — success

## Phase 9 — Desktop ↔ Backend Integration & E2E Hardening
**Status: Complete**

### Phase 9 Objective
Validate and harden the production boundary between the Flutter Desktop client, WebView/Provider bridge, FastAPI Task API, and backend request lifecycle without duplicating backend hardening already completed in Phase 8.

### Phase 9 Completed Slices
- Slice 9.1 — Task API contract hardening
- Slice 9.2 — Bridge input / contract hardening
- Slice 9.3 — Bridge lifecycle hardening
- Slice 9.4 — Cross-layer Desktop ↔ Bridge ↔ FastAPI lifecycle hardening

### Phase 9 Validation Evidence
- Backend CI Run `34611589485` — success
- Backend tests — **140 tests passed**
- Local Desktop validation — `flutter analyze` passed
- Local Desktop validation — `flutter test` passed **16/16**

### Phase 9 Guardrails
- Do not invent API fields or status semantics; derive them from repository implementation and existing contracts/tests.
- Do not bypass the canonical execution boundary.
- Do not introduce duplicate concurrency/resource-limit coverage already validated in Phase 8.
- Do not mark a slice complete without reproducible validation evidence.
- Sync roadmap, current-phase, project context, validation log, and changelog after each validated slice.

## Phase 10 — Desktop Task History & Execution Detail Integration
**Status: Slice 10.2 complete and validated; process-restart recovery complete and validated; final Desktop validation green; next requirement inspection pending**

### Phase 10 Objective
Connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving the repository's existing request identity, Task API contract, lifecycle states, and fail-closed behavior.

### Slice 10.1 — Task History → Execution Detail Integration
- Preserve the exact `request_id` selected from Task History.
- Load the corresponding task detail through the existing `GET /api/v1/task/{request_id}` contract.
- Open historical task details in the existing Task Execution Viewer.
- Preserve existing task statuses: `completed`, `failed`, `cancelled`, `queued`, and `running`.
- Do not introduce new backend lifecycle semantics.
- If task-detail loading fails, do not claim successful selection or display false detail state.

### Slice 10.1 Validation Evidence
- Dedicated widget tests: **2/2 passed**
- `flutter analyze`: **passed**
- Full Desktop test suite: **17/17 passed**
- `git diff --check`: **passed**

### Slice 10.2 — First-Class Desktop Task History Navigation
**Status: Complete and validated**

Evidence-backed requirement:
- The main Desktop shell only renders `TaskExecutionViewer` after an execution has already been selected.
- Task History was therefore reachable from the Execution Viewer but had no first-class entry point from the shell before an execution existed.
- The existing `TaskHistoryViewer` supports route-style navigation by returning the exact loaded task detail when no callback is supplied.

Implemented:
- Dedicated Task History navigation control exposed by the Desktop shell runtime.
- Reuse of the existing `TaskHistoryViewer` and `GET /api/v1/task/{request_id}` contract.
- Selected historical detail opens in the existing `TaskExecutionViewer`.
- Existing fail-closed detail lookup behavior preserved.
- Focused route-style navigation coverage added.

Implementation commits:
- `f4ceed87285dad026014ffae7e3df540b3d7fee7` — expose Task History navigation from the Desktop shell
- `36ebfde55b26472df6cb92853683e1fd974be645` — validate route-style Task History navigation

Validation evidence:
- `flutter analyze` — **passed** (`No issues found!`)
- Focused `task_history_viewer_test.dart` — **3/3 passed**
- Full Desktop Flutter suite at slice validation — **18/18 passed**
- Final Desktop suite after subsequent shell repair — **89/89 passed**
- `git diff --check` — **passed**

### Process-Restart Recovery
**Status: Complete and validated**

Evidence-backed requirement:
- Persisted `queued` and `running` requests can remain orphaned when the process terminates before execution completes.
- The existing lifecycle model already provides `failed` as a terminal state, so recovery does not require a new lifecycle state.

Implemented:
- Startup recovery transitions persisted `queued` and `running` requests to terminal `failed`.
- Stable recovery reason: `Execution interrupted by process restart`.
- Existing `completed`, `failed`, and `cancelled` requests remain unchanged.
- Recovery is idempotent.
- Late execution responses cannot overwrite the recovered terminal state.
- Recovered terminal requests do not re-enter `RequestWorker`.
- Startup invokes recovery through the existing `AgentContainer` path.
- No resume, retry, rollback, or exactly-once execution semantics were introduced.

Implementation merge:
- `4356e429b673f80d154f3d3a16eeb78466a681bd` — squash merge of the validated recovery implementation.

Validation evidence:
- Focused recovery suite — **9/9 passed**
- Static validation passed.

### Final Desktop Validation
**Status: Complete and validated**

Validated on the repaired `main` checkout:
- `flutter test test/screens/agent_shell_navigation_test.dart` — **5/5 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **89/89 passed**
- `git diff --check` — **passed**

The Desktop shell restoration commit was:
- `c3b7249255cbc5c808797f30a0f9fee2cf61d25a` — restore complete Desktop main shell while preserving exact request identity validation.

### Phase 10 Guardrails
- Reuse existing Task API and request identity contracts; do not invent a second history/detail protocol.
- Historical task selection must resolve through the exact persisted `request_id`.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- A slice is complete only with reproducible validation evidence.

### Next Planning Gate
Inspect the repository for the next concrete Phase 10 requirement. Review the current Desktop shell, Task History, Task Execution Detail, related contracts/tests, and remaining user-visible gaps before defining a new slice. Do not invent a Slice 10.3 from assumptions.
