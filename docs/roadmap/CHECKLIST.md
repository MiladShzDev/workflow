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
- [ ] Slice 9.4 — Cross-layer Desktop → Bridge → FastAPI lifecycle validation

**Rule:** `[x]` فقط با evidence واقعی validation مجاز است.

**Current status:** Phase 9 Slices 9.1–9.3 are validated. Latest local Desktop validation: `flutter analyze` passed and `flutter test` passed with 16/16 tests. Next evidence target is the cross-layer Slice 9.4 lifecycle contract.
