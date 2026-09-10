# MYAGENT — Roadmap & Engineering Checklist

> این فایل تنها منبع وضعیت مرحله‌ای پروژه است. هر مرحله فقط وقتی `[x]` می‌شود که validation واقعی انجام شده باشد.

## نحوه استفاده

هر مرحله باید این چرخه را طی کند:

`Repository review → Design/contract review → Minimal implementation → Validation → Commit → Documentation update`

هیچ checkboxی بر اساس فرض یا صرفاً نوشتن کد تیک نمی‌خورد.

---

## Phase 0 — Foundation & Security

- [x] Workspace/FileSystem Manager
- [x] ActionRegistry
- [x] ActionValidator
- [x] ActionExecutor
- [x] ActionPlanner / Orchestrator
- [x] Workspace boundary enforcement
- [x] path traversal protection
- [x] symlink escape protection
- [x] safe command execution

## Phase 1 — Semantic / Action Pipeline

- [x] SemanticAnalyzer
- [x] IntentConverter
- [x] ActionMapper
- [x] Canonical ActionProtocol
- [x] Provider response normalization
- [x] explanation-only semantics
- [x] unknown Action fail-closed at execution boundary
- [x] semantic file-content extraction hardening

## Phase 2 — Provider Web Architecture

- [x] Provider WebView architecture
- [x] ChatGPT integration
- [x] Claude integration
- [x] Gemini integration
- [x] Copilot integration
- [x] Perplexity integration
- [x] Capability Source of Truth
- [x] Provider Router
- [x] ChatGPT DOM response capture
- [x] Flutter Bridge
- [x] real Provider → Workspace E2E

## Phase 3 — Request Lifecycle

- [x] UUID Request Identity
- [x] Durable Request Persistence
- [x] RequestStateManager
- [x] transition-controlled lifecycle
- [x] Async RequestWorker
- [x] status polling
- [x] explicit cancellation
- [x] concurrency semaphore
- [x] execution timeout
- [x] Desktop cancellation UI

## Phase 4 — Observability

- [x] Request Metrics collector
- [x] lifecycle-accurate metrics semantics
- [x] Metrics API
- [x] Desktop Metrics surface
- [x] E2E metrics validation
- [x] Request History API
- [x] Desktop History integration
- [x] History error/empty/pagination hardening

## Phase 5 — Provider Execution Hardening

- [x] Provider response contract validation
- [x] command normalization
- [x] command execution security hardening
- [x] Provider execution integration validation
- [x] Provider Action boundary fail-closed
- [x] Provider Action pipeline regression

## Phase 6 — Multi-Provider Execution

### 6.1 Bounded execution contract

- [x] MultiProviderExecutor
- [x] provider deduplication
- [x] bounded concurrency
- [x] per-provider failure isolation
- [x] cancellation propagation
- [x] no Action execution inside fan-out layer

### 6.2 Decision/Aggregation

- [x] winner selection
- [x] majority support
- [x] deterministic tie-breaking
- [x] explicit consensus/no-consensus
- [x] explicit partial failure
- [x] candidate result preservation
- [x] winner-only Action selection
- [x] fail-closed when all providers fail
- [x] contract versioning

### 6.3 ExecutionEngine integration

- [x] Multi-Provider path integrated
- [x] selected result forwarded to Action execution
- [x] selected semantic state preserved
- [x] explanation-only path preserved
- [x] duplicate provider names execute once
- [x] selected Action executes once
- [x] unknown Action rejected downstream
- [x] regression suite 14/14 PASS

Validation:

```text
Ran 14 tests in 0.056s
OK
```

Commits:

```text
Decision/Aggregation: 8212659bf8e7093f8f97d2018b38430ce32369ba
Tests:               1a11feb018f0fbd9934654780425d806e7fc18e4
```

---

## Phase 7 — Multi-Provider Lifecycle Hardening ← NEXT

### 7.1 Cancellation

- [ ] cancel while providers are running
- [ ] cancel while providers are queued behind semaphore
- [ ] verify `CancelledError` propagation
- [ ] verify no orphan provider task
- [ ] verify no Action executes after cancellation
- [ ] verify terminal state is exactly `cancelled`

### 7.2 Timeout

- [ ] timeout while multiple providers are running
- [ ] timeout while waiting for provider capacity
- [ ] verify provider tasks are cleaned up
- [ ] verify semaphore capacity is released
- [ ] verify terminal state is exactly `failed`
- [ ] verify timeout metadata remains accurate

### 7.3 Partial completion / failure

- [ ] one provider completes while another fails
- [ ] one provider is cancelled while another completes
- [ ] aggregation remains deterministic
- [ ] no duplicate Action execution
- [ ] lifecycle metrics remain accurate

### 7.4 RequestWorker interaction

- [ ] verify RequestWorker semaphore vs provider semaphore semantics
- [ ] verify no accidental multiplicative concurrency
- [ ] verify cancellation reaches nested provider tasks
- [ ] verify timeout does not leak capacity
- [ ] verify repeated requests remain isolated

## Phase 8 — Routing & Production Integration

- [ ] connect Multi-Provider strategy to real Provider Router
- [ ] define explicit routing policy
- [ ] prevent unintended fan-out
- [ ] preserve single-provider backward compatibility
- [ ] add capability-aware routing tests
- [ ] validate provider availability/failure policy
- [ ] validate configuration and environment handling

## Phase 9 — Production Reliability

- [ ] structured logging
- [ ] correlation/request IDs across layers
- [ ] bounded retries where justified
- [ ] backpressure/resource exhaustion policy
- [ ] graceful shutdown
- [ ] crash/restart recovery validation
- [ ] filesystem atomicity/failure recovery audit
- [ ] security regression suite

## Phase 10 — Release Readiness

- [ ] backend full relevant test suite green
- [ ] Flutter analyze green
- [ ] Flutter integration/E2E green
- [ ] real Provider Web E2E green
- [ ] documentation synchronized
- [ ] no unrelated working-tree changes
- [ ] release candidate checklist complete

---

## Current status

**Completed through Phase 6.3.**

**Next execution target: Phase 7 — Multi-Provider Lifecycle Hardening.**

آخرین regression معتبر:

```text
14/14 PASS
```

