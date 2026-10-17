## 2026-10-17 — ADR-049 capability matrix baseline

The current support target spans Linux, Windows, macOS and arbitrary filesystem/deployment configurations, while direct external Workspace editing remains permitted. Since the repository has no per-environment evidence proving atomic digest-conditioned replacement against competing writers, all OS/storage classes remain unverified and disabled for existing-target CAS by default. Unknown targets return `UNSUPPORTED_ATOMIC_CAS`; new-file no-replace is a separate capability. This table is a conservative enablement status, not a claim that every environment is inherently incapable. See ADR-049 and Issue #311.

---

## 2026-10-17 — Workspace conditional replacement operating boundary

The product requires Linux/Windows/macOS and arbitrary filesystem/deployment compatibility while allowing direct external Workspace edits. This does not prove universal CAS. Existing-target conditional replacement may be enabled only where a specific target's atomic expected-state primitive is proven against all relevant writers; otherwise return `UNSUPPORTED_ATOMIC_CAS` and preserve the current file. No fallback to hash-then-replace, advisory locks, staging, or read-back. Runtime unchanged; ADR-049 remains BLOCKED / NOT ACCEPTED pending per-environment evidence.

---

## 2026-10-17 — Workspace CAS guarantee boundary (DESIGN ONLY; OWNER DECISION REQUIRED)

The canonical Local Agent Action path is not equivalent to exclusive physical write authority over Workspace. WorkspaceManager lifecycle/config writes, child processes, IDE/Computer Use, and external editors can mutate local files outside FileSystemManager. Therefore a FileSystemManager lock or an object-storage conditional-write adapter alone cannot guarantee expected-content CAS over arbitrary shared local files.

Before changing runtime behavior, the product owner must define whether CAS applies only to a separately managed target with mediated/synchronized writes, or is required despite unrestricted direct edits to the same target. The latter remains unsupported unless a concrete primitive is evidenced for every supported OS/filesystem/deployment and concurrent-writer model. See Issue #311 and ADR-049. No runtime code changed.

---
## 2026-10-17 — Workspace mutation invariant qualification (DESIGN ONLY)

The invariant that Local Agent is the canonical Workspace mutation authority describes the in-product Action path; it does not prove that every physical write (WorkspaceManager lifecycle/configuration writes, child processes, IDEs, or external editors) is mediated by FileSystemManager or excluded by OS permissions. Expected-state replacement remains blocked until the product/deployment ownership contract and supported backend OS/filesystem matrix are explicit. See ADR-049.

---
## 2026-09-27 — Phase 23.7.3 Durable Outcome & Crash Recovery Boundary

Batch 23.7.3 defines the operation-level crash recovery boundary:

`OperationIntent + SideEffectClassification → DurableOperationOutcome → RecoveryClassification → ProjectExecutionLoop`

The durable outcome lifecycle is `NOT_STARTED → IN_PROGRESS → SUCCEEDED | FAILED | UNKNOWN`. `IN_PROGRESS` must be persisted before external side-effect execution. After restart, unresolved `IN_PROGRESS` is not reset to `NOT_STARTED`; it becomes `UNKNOWN` unless authoritative terminal evidence exists. `UNKNOWN` cannot be silently retried and is handed to the later reconciliation boundary or fail-closed handling.

The outcome ledger is evidence/state authority only. Mutation remains `ActionProtocol → ActionValidator → ActionExecutor`, and `ProjectExecutionLoop` remains the sole orchestration authority. Execution success is distinct from verification success. Exactly-once execution of arbitrary external systems is not claimed.

---


## Crash-Safe Side-Effect Recovery

Phase 23.7 extends the existing execution architecture with a narrow durable operation-recovery boundary:

```text
Task / Revision / Lineage
 → Durable Operation Intent + Identity
 → ActionProtocol
 → ActionValidator
 → ActionExecutor
 → External Side Effect
 → Durable Outcome / Evidence
 → Verification / Reconciliation
 → Recovery Classification
 → ProjectExecutionLoop
```

The operation record is state/evidence authority, not an execution authority. Recovery must distinguish `NOT_STARTED`, `IN_PROGRESS`, `SUCCEEDED`, `FAILED` and `UNKNOWN`. `UNKNOWN` cannot silently become retry. Supported side effects require evidence-based classification and bounded reconciliation. Exactly-once for arbitrary external systems is not claimed.
# MYAGENT — System Architecture

## Canonical Flow

```text
User
 → Flutter Desktop UI
 → WebView Provider UI
 → Flutter Bridge
 → FastAPI Backend
 → Agent Core
 → Local Agent
 → Workspace
```

## Agent Core
Task Intake → Classification → Planning → Provider Routing → Multi-Provider Execution → Response Parsing → Action Extraction → Decision/Aggregation.

## Local Agent
ActionPlanner → ActionProtocol → ActionValidator → ActionExecutor → Workspace/FileSystemManager. ActionRegistry منبع Actionهای مجاز است.

## Trust Boundary
Provider output untrusted است. Semantic Layer آن را به intent/action canonical تبدیل می‌کند. فقط validator/executor اجازه mutation دارند.

## Request Control Plane
RequestStateManager و RequestStore هویت/persistence/lifecycle را کنترل می‌کنند. RequestWorker اجرای asynchronous، concurrency، cancellation و timeout را کنترل می‌کند. علاوه بر سقف execution concurrency، تعداد taskهای queued/running نیز با `max_pending_requests` محدود می‌شود تا backlog حافظه بدون bound رشد نکند.

## Multi-Provider Plane
MultiProviderExecutor fan-out محدود و جمع‌آوری result را انجام می‌دهد. DecisionAggregator winner را deterministic انتخاب می‌کند. ExecutionEngine فقط Actionهای winner را downstream اجرا می‌کند.

## Invariants
1. Provider → Workspace مستقیم ممنوع.
2. Raw LLM output → Executor مستقیم ممنوع.
3. Action execution بیش از یک‌بار برای winner ممنوع.
4. Failure یک Provider نباید بدون contract semantics کل aggregation را مبهم کند.
5. همه filesystem mutationها داخل Workspace boundary هستند.
6. Request backlog نباید بدون resource bound رشد کند.

## Autonomous Orchestration Architecture

The existing deterministic execution boundary remains authoritative. A new bounded orchestration layer sits above it:

```text
Mission
 → Mission Analyzer
 → Project Manager
 → Mission Planner
 → TaskGraph / Scheduler
 → Task Router
 → Provider Intelligence / Session
 → Existing ExecutionEngine
 → Verification
 → Recovery / Replan
 → Artifact / Completion
```

The orchestration components are MissionIntake, MissionAnalyzer, ProjectManager, MissionPlanner, TaskGraph, TaskScheduler, TaskRouter, ProviderIntelligence, ProviderSessionManager, AutonomousExecutor, VerificationEngine, RecoveryManager and ArtifactManager. ExecutionEngine remains the deterministic execution boundary and must not become a God Object.

### Mission, Project and Task

Mission is the user-level objective. Project is the workspace-scoped software/product state. Task is the smallest independently verifiable unit. TaskGraph records dependencies and bounded parallelism.

### Dynamic Provider Intelligence

Provider specialization is evidence-based and non-exclusive. CapabilityProfile is built from provider metadata, standardized probes, real outcomes, verification and history. Routing considers capability match, complexity, context, modality, health, quota/rate-limit state, historical success and resource policy.

### Provider Availability

Operational states include ACTIVE, DEGRADED, RATE_LIMITED, COOLDOWN, AUTH_REQUIRED, UNAVAILABLE and DISABLED. RATE_LIMITED/COOLDOWN providers leave normal routing; compatible providers may be selected with bounded failover. Re-entry requires cooldown followed by probe.

### Verification and Recovery

Task success requires verification evidence. On failure: Diagnose → Recovery Strategy → Retry/Replan → Execute → Verify. Retry, recovery and Mission budgets are explicit and bounded.

### Memory

Mission Memory, Task Memory and Provider Session Memory are separate, bounded and provenance-aware. Secrets/credential values are never stored in these records.


## Phase 24 — Project Revision Control Plane

Project revision is a control-plane concern above task-level replan:

```
User Change
 → ProjectChangeRequest
 → Target Resolution
 → ProjectDependencyGraph
 → Impact Analysis
 → Revision Plan / Preview
 → Conflict Detection / Resolution
 → Transactional Revision
 → Selective Invalidation / Regeneration
 → Existing TaskGraph Replan
 → Revision-aware Verification
 → Version / Audit History
 → Existing ProjectExecutionLoop
```

ProjectDependencyGraph is independent from TaskGraph. It models cross-level dependencies from Mission through Verification; TaskGraph remains the executable task dependency graph.

The Revision Control Plane does not execute Actions, mutate Workspace directly, replace the Planner, or create a second ProjectExecutionLoop. All mutation continues through the canonical ActionProtocol → ActionValidator → ActionExecutor boundary.

Revision activation is versioned and transactional. A failed revision leaves the previous active project version authoritative. Restart/resume requires the exact durable active revision identity.

User-owned artifacts are protected by explicit ownership metadata and conflict checks. Silent overwrite is prohibited.

Existing task-level selective invalidation, replanning and verification are integrated into this control plane rather than duplicated.
\n\n\n## Phase 25 — Generic Autonomous Project Orchestration\n\nPhase 25 adds a bounded generic intake/orchestration layer above the existing Project execution and revision authorities:\n\n```\nUser Request\n → Generic Intent Resolution\n → PROJECT / TASK / CHAT / QUESTION / AMBIGUOUS\n → Provider-backed Project Planning\n → Plan Normalization / Validation\n → Durable Project Control Plane\n → Capability / Modality-aware Task Routing\n → Existing ProjectExecutionLoop\n → ActionProtocol → ActionValidator → ActionExecutor\n → Workspace\n → Existing Verification / Recovery / Revision Control Plane\n```\n\nIntent resolution and Project planning are semantic/provider-backed boundaries. They have no Workspace mutation authority. Project control-plane materialization persists validated state but does not execute Actions. Task routing assigns compatible Provider capacity but does not execute Tasks.\n\nGeneric admission must not depend on hard-coded Flutter, Android Studio, counter-app, vendor, framework or domain recognizers. Explicit `project:` / `mission:` inputs remain compatible.\n\nThe existing ProjectExecutionLoop remains the sole Project-level execution authority, and `ActionProtocol → ActionValidator → ActionExecutor` remains the sole Workspace mutation boundary. Verification, recovery/reconciliation and Project Revision Control Plane remain existing authorities.\n\nPhase 25 architecture details: `docs/backend/GENERIC_PROJECT_ORCHESTRATION_ARCHITECTURE.md`.\n