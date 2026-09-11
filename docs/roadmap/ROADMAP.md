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
**Status: In Progress**

### Phase 8 Scope — Slice 1
- Backend CI روی push به `main` و pull request
- اجرای `compileall` برای backend
- اجرای کامل backend unit-test discovery در CI
- ثبت evidence واقعی CI قبل از بستن این slice

### Phase 8 Planned Follow-ups
- broader integration/E2E coverage
- failure injection و resilience validation
- performance/resource limits و stress validation
- release/readiness hardening

Scopeهای بعدی Phase 8 فقط پس از validation هر slice تثبیت و مستندسازی می‌شوند.
