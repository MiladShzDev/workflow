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
**Status: Planning / Contract Validation**

### Phase 9 Objective
Validate and harden the production boundary between the Flutter Desktop client, WebView/Provider bridge, FastAPI Task API, and backend request lifecycle without duplicating backend hardening already completed in Phase 8.

### Phase 9 First Slice — Contract Inventory & Request Lifecycle E2E
- Inspect the actual Desktop ↔ Bridge ↔ FastAPI request/response contracts.
- Verify request identity is preserved across submit, status, completion, failure, cancellation, and timeout paths.
- Validate truthful propagation of backend success/failure states into Desktop state handling.
- Validate disconnect, malformed payload, timeout, and cancellation behavior at the bridge boundary where applicable.
- Add the minimum integration/E2E tests required by the discovered contract gaps.
- Run backend CI plus Flutter analysis/relevant desktop validation and record exact evidence.

### Phase 9 Guardrails
- Do not invent API fields or status semantics; derive them from repository implementation and existing contracts/tests.
- Do not bypass the canonical execution boundary.
- Do not introduce duplicate concurrency/resource-limit coverage already validated in Phase 8.
- Do not mark a slice complete without reproducible validation evidence.
- Sync roadmap, current-phase, project context, validation log, and changelog after each validated slice.
