# Roadmap Checklist

## Phase 1
- [x] Workspace boundary
- [x] ActionRegistry / Validator / Executor

## Phase 2
- [x] SemanticAnalyzer
- [x] IntentConverter
- [x] ActionMapper
- [x] Canonical ActionProtocol

## Phase 3
- [x] Provider Web architecture
- [x] Flutter Bridge
- [x] Provider response parsing
- [x] Real Provider → Workspace E2E

## Phase 4
- [x] UUID request identity
- [x] Persistence
- [x] Lifecycle transitions
- [x] RequestWorker
- [x] Cancellation
- [x] Bounded concurrency
- [x] Timeout

## Phase 5
- [x] Request metrics
- [x] Metrics API
- [x] Desktop metrics
- [x] History
- [x] History/UI hardening

## Phase 6
- [x] Bounded Multi-Provider execution
- [x] Decision/Aggregation
- [x] Deterministic winner selection
- [x] Partial failure semantics
- [x] ExecutionEngine integration
- [x] 14/14 Multi-Provider regression

## Phase 7
- [x] Provider task cancellation
- [x] Semaphore cancellation behavior
- [x] Timeout cleanup
- [x] Orphan task prevention
- [x] Duplicate execution prevention
- [x] Partial completion/failure lifecycle tests
- [x] RequestWorker ↔ Provider concurrency interaction tests
- [x] 25/25 lifecycle + multi-provider regression

## Phase 8 — Production Hardening
- [x] Backend CI workflow
- [x] Backend compile validation in CI
- [x] Full backend unit-test discovery in CI
- [x] CI evidence recorded
- [x] Malformed provider result resilience
- [x] RequestWorker → ExecutionEngine failure lifecycle
- [x] Execution Boundary / ActionExecutor failure injection
- [x] Broader integration/E2E coverage
- [x] Pending request resource-limit validation
- [x] Task API queue-saturation behavior
- [x] API response truthfulness for queue rejection
- [x] Release readiness validation

## Phase 9 — Desktop ↔ Backend Integration & E2E Hardening
- [x] Slice 9.1 — Task API contract hardening
- [x] Slice 9.1 — 6/6 Desktop Task API contract tests
- [x] Slice 9.2 — Bridge input/contract hardening
- [x] Slice 9.2 — malformed JSON/request boundary coverage
- [x] Slice 9.3 — Bridge lifecycle tracking and cleanup
- [x] Slice 9.3 — JavaScript/response timeout handling
- [x] Slice 9.3 — provider disconnect/unregister handling
- [x] Slice 9.3 — bridge cancellation endpoint and inactive-request semantics
- [x] Slice 9.3 — 16/16 Desktop Flutter tests
- [x] Slice 9.4 — Cross-layer Desktop → Bridge → FastAPI lifecycle validation
- [x] Slice 9.4 — 140/140 backend tests in CI

## Phase 10 — Desktop Task History & Execution Detail Integration
- [x] Slice 10.1 — Task History → Execution Detail integration
- [x] Slice 10.1 — exact `request_id` preservation
- [x] Slice 10.1 — historical detail lookup through existing Task API
- [x] Slice 10.1 — execution viewer historical-task navigation
- [x] Slice 10.1 — detail lookup failure remains fail-closed
- [x] Slice 10.1 — 2/2 focused widget tests
- [x] Slice 10.1 — 17/17 full Desktop Flutter tests
- [x] Slice 10.2 — first-class Desktop Task History navigation
- [x] Slice 10.2 — route returns exact historical task detail
- [x] Slice 10.2 — historical detail opens in existing Task Execution Viewer
- [x] Slice 10.2 — focused route/navigation test — 3/3
- [x] Slice 10.2 — `flutter analyze`
- [x] Slice 10.2 — full Desktop Flutter test suite — 18/18
- [x] Slice 10.2 — `git diff --check`
- [x] Shell navigation separation — `AgentShellNavigation` owns Task History navigation
- [x] Shell navigation separation — `ProviderRuntime` remains provider/WebView focused
- [x] Shell navigation refactor — `flutter analyze`
- [x] Shell navigation refactor — `git diff --check`
- [x] Shell navigation affected tests — 1/1 + 3/3
- [x] Shell navigation full Desktop Flutter suite — 19/19

**Rule:** `[x]` فقط با evidence واقعی validation مجاز است.

**Current status:** Phase 9 is complete. Phase 10 Slice 10.1 and Slice 10.2 are validated, and the shell navigation separation refactor is validated. The next slice must be defined from repository evidence.
