# Deferred Platform Expansion — Windows Compatibility (NOT NUMBERED / NOT ACTIVE)

**Decision (2026-11-21):** macOS remains the primary implementation and acceptance platform until the planned macOS product scope is implemented and accepted. Windows compatibility is retained as a future platform-expansion candidate; it is not part of the current macOS implementation gate and must not block macOS progress.

- Preserve the committed Windows-specific source and tests, including the UMRMP Windows Job Object probe supervisor. Do not remove or treat this code as production-accepted.
- The Windows probe slice has macOS-local validation for the POSIX path and cross-platform dispatch (**10 passed, 4 skipped**, targeted compileall successful, Ruff clean). The four Windows-native integration tests remain unexecuted because no Windows host is currently available.
- Do not claim Windows runtime-probe acceptance, full Windows compatibility, Windows packaging/release readiness, or OS sandbox/resource-quota support from the macOS evidence.
- After the complete macOS product implementation and its applicable product-acceptance gates are finished, perform a fresh repository, architecture, dependency, contract and test audit. Only then define and number a dedicated Windows compatibility phase with bounded batches and explicit acceptance criteria.
- The future phase should assess the complete Windows product surface, not only process supervision: native OS integrations, filesystem/path/permission semantics, process lifecycle, Desktop packaging/signing/installation/update, inference/runtime backends, security boundaries, and end-to-end behavior. Final scope must be based on that future audit rather than assumed now.

**Status: DEFERRED — awaiting macOS product completion and acceptance. No numbered Windows phase is defined yet.**

---

## Phase 28 — Product Capability Correctness, Request Fidelity & Project Creation Acceptance

**Status: RESERVED / NOT ACTIVE — defined 2026-10-14.** Tracking issue: [#303](https://github.com/MiladShzDev/workflow/issues/303). Contract: [PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md](../protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md). Definition: [PHASE28_PRODUCT_CAPABILITY_CORRECTNESS_DEFINITION_2026-10-14.md](../history/PHASE28_PRODUCT_CAPABILITY_CORRECTNESS_DEFINITION_2026-10-14.md).

Objective: evidence-based correctness assessment for supported request classes and natural-language project creation/modification. HTTP success, a completed task or partial artifacts alone are not sufficient. Acceptance requires independent expected outcomes, artifact/read-back verification, relevant project checks, durable lifecycle evidence and separate Desktop visibility evidence.

Planned batches: 28.1 capability inventory; 28.2 request/answer correctness corpus; 28.3 project-creation E2E; 28.4 existing-project modification; 28.5 failure/lifecycle/security; 28.6 artifact/read-back/UI visibility; 28.7 provider/platform scorecard; 28.8 final audit.

**Gate:** Phase 28 must not become implementation-active until Phase 25 is accepted and merged to `main`, Phase 26 is complete, and Phase 27 is complete. This does not replace Phase 25.7 acceptance.

---

## 2026-09-27 — Phase 23.7.5 Defined

Phase 23.7.5 is the active bounded slice: compose durable unresolved-operation reconciliation into the canonical `ProjectExecutionLoop` recovery path without introducing a parallel recovery authority.

Definition: `docs/history/PHASE23_BATCH23_7_5_CANONICAL_EXECUTION_LOOP_CRASH_RECOVERY_DEFINITION_2026-09-27.md`.
Contract: `docs/backend/CANONICAL_EXECUTION_LOOP_CRASH_RECOVERY_CONTRACT.md`.

---

## 2026-09-27 — Phase 23.7.4 Defined — Filesystem / Process Side-Effect Reconciliation

Fresh repository/code/contract audit after Phase 23.7.3 closure identified the next bounded execution-safety gap.

Target:
`Durable UNKNOWN → Operation-specific Evidence → EFFECT_PRESENT / EFFECT_ABSENT / EFFECT_UNKNOWN → existing recovery handling`

Repository evidence:
- filesystem operations have observable metadata/content evidence, but create/write/delete/move need precondition-aware attribution after a crash;
- `create_file` currently uses `write_text`, so actual runtime semantics are overwrite/create;
- process objects are in-memory only and historical process execution cannot be reconstructed from PID/process-list state alone;
- durable OperationOutcome is the state/evidence authority but is not an evidence collector.

Definition: `docs/history/PHASE23_BATCH23_7_4_FILESYSTEM_PROCESS_RECONCILIATION_DEFINITION_2026-09-27.md`
Contract: `docs/backend/FILESYSTEM_PROCESS_SIDE_EFFECT_RECONCILIATION_CONTRACT.md`

Scope is evidence-only and fail-closed. Reconciliation never executes or mutates and does not own retry/recovery policy.

**Status: DEFINED — implementation pending.**

---
## 2026-09-27 — Phase 23.7.3 Defined

Phase 23.7.3 — **Durable Outcome & Crash Recovery Boundary** is defined after a fresh repository/code/contract audit.

Target:
`OperationIntent + SideEffectClassification → DurableOperationOutcome → RecoveryClassification → ProjectExecutionLoop`

The batch establishes durable operation outcome states `NOT_STARTED / IN_PROGRESS / SUCCEEDED / FAILED / UNKNOWN`, crash-safe ordering before side-effect execution, explicit UNKNOWN semantics, and restart-safe consumption by the canonical ProjectExecutionLoop.

Definition: `docs/history/PHASE23_BATCH23_7_3_DURABLE_OUTCOME_CRASH_RECOVERY_DEFINITION_2026-09-27.md`
Contract: `docs/backend/DURABLE_OPERATION_OUTCOME_CRASH_RECOVERY_CONTRACT.md`

**Status: CLOSED — implementation, local validation and documentation closure complete.**

---
## Phase 23.7.2 — Action Side-Effect Classification — CLOSED

Batch 23.7.2 established and implemented deterministic, execution-free side-effect classification for all current canonical Actions and supported nested computer-use actions.

Validation:
- 10/10 focused classification tests PASS
- 48/48 relevant Action/OperationIntent/ProjectLifecycle regression tests PASS
- compileall PASS
- diff-check PASS
- working tree clean

Implementation: `docs/history/PHASE23_BATCH23_7_2_ACTION_SIDE_EFFECT_CLASSIFICATION_IMPLEMENTATION_2026-09-27.md`.
Contract: `docs/backend/ACTION_SIDE_EFFECT_CLASSIFICATION_CONTRACT.md`.

Status: **CLOSED — Batch 23.7.2 complete.**

Next: fresh repository/code/contract audit before defining Batch 23.7.3.

---

## Phase 23.7.1 — Durable Operation Intent & Identity Contract
**Status: CLOSED — implementation and local validation complete**

Definition: `docs/history/PHASE23_BATCH23_7_1_DURABLE_OPERATION_INTENT_IDENTITY_DEFINITION_2026-09-27.md`
Contract: `docs/backend/DURABLE_OPERATION_INTENT_IDENTITY_CONTRACT.md`

Bounded target: stable operation identity + immutable payload fingerprint + durable `INTENDED` record before side-effect execution, with stale/conflicting identity rejection. Outcome/reconciliation remain later batches.

Validation:
- 6/6 focused tests PASS
- 42/42 relevant ActionProtocol / ActionExecutor / ActionValidator / ProjectLifecycleExecutor regression tests PASS
- compileall PASS
- diff-check PASS
- working tree clean

Implementation: `docs/history/PHASE23_BATCH23_7_1_DURABLE_OPERATION_INTENT_IDENTITY_IMPLEMENTATION_2026-09-27.md`.

---

## Phase 23.7 — Crash-Safe & Side-Effect-Aware Autonomous Execution Recovery
**Status: ACTIVE — Phase 23.7.1 and Batch 23.7.2 closed; Batch 23.7.3 requires fresh audit and definition**

Target:
`Durable Operation Intent → ActionProtocol → ActionValidator → ActionExecutor → Durable Outcome → Reconciliation/Recovery → ProjectExecutionLoop`

Issue: #239
Definition: `docs/history/PHASE23_7_CRASH_SAFE_SIDE_EFFECT_AWARE_EXECUTION_RECOVERY_DEFINITION_2026-09-27.md`
Contract: `docs/backend/CRASH_SAFE_SIDE_EFFECT_AWARE_EXECUTION_RECOVERY_CONTRACT.md`

Batches:
- 23.7.1 — Durable Operation Intent & Identity Contract
- 23.7.2 — Action Side-Effect Classification Contract
- 23.7.3 — Durable Outcome & Crash Recovery Boundary
- 23.7.4 — Filesystem / Process Side-Effect Reconciliation
- 23.7.5 — Canonical ExecutionLoop Crash Recovery
- 23.7.6 — Production Crash Acceptance

Core guarantee boundary: **no unsafe duplicate + explicit UNKNOWN + reconciliation/fail-closed**. Exactly-once for arbitrary external systems is explicitly out of scope.

Phase 23.6.11 is the final closed implementation slice of the previous architectural phase. Phase 23.7.1 is now the first closed implementation slice of this phase.

---

## Phase 23.6.11 Implementation Closure — Production Multi-Generation Revised Execution & Restart-Safe Replan Continuation

Batch 23.6.11 closes the production continuation gap for replanning after process recreation of an already-active revised execution.

Delivered:
- revised production resume rehydrates the durably active plan/model/binding;
- the active revised generation is authoritative for subsequent REPLAN;
- existing planner, admission, reconciliation and activation boundaries create and durably activate Revision N+1;
- canonical ProjectExecutionLoop remains the sole orchestration authority;
- unaffected COMPLETED + VERIFIED work is preserved and newly admitted work follows normal canonical execution/verification;
- stale identity and activation inconsistencies fail closed.

Local validation:
- 9/9 combined Phase 23.6.9 + 23.6.11 acceptance tests PASS
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- `git status --short` — clean

Validated implementation head: `52794a84ce838c366fcc2ebc9f3ec4c1412bdfd1`.

Implementation: `docs/history/PHASE23_BATCH23_6_11_PRODUCTION_MULTI_GENERATION_RESTART_SAFE_REPLAN_IMPLEMENTATION_2026-09-26.md`.

Status: **CLOSED — Phase 23.6.11 complete. Phase 23.6 remains active.**

Next: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.10 Implementation Closure — Production Revised Execution Rehydration & Resume

Batch 23.6.10 closes the production restart gap after 23.6.9.

The production application boundary now restores the durable revised execution model and executable operation binding after process recreation instead of rebuilding the original five-task parent workflow. Explicit persisted ACTION_EXECUTION bindings retain their canonical ActionRequest data, stale parent revision/model substitution fails closed, and fresh initial execution keeps the existing five-task mapping.

Local acceptance:
- 8/8 focused tests PASS
- 38/38 restart/replan regression tests PASS
- 41/41 production/routing/Action regression tests PASS
- compileall PASS
- diff-check PASS
- clean working tree

Implementation: docs/history/PHASE23_BATCH23_6_10_PRODUCTION_REVISED_EXECUTION_REHYDRATION_RESUME_IMPLEMENTATION_2026-09-26.md.

Status: PASS — Batch 23.6.10 closed. Phase 23.6 remains active.

Next: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.10 — Production Revised Execution Rehydration & Resume — DEFINED

Fresh post-23.6.9 audit identified a production-boundary gap: durable revised state can be persisted and the domain loop can resume it, but `ProjectExecutionApplicationBoundary` still rebuilds from the original five-task production plan and does not rehydrate the active revised TaskGraph/model after process recreation.

Target:
`persisted revised execution state + active revision → production rehydration → revised executable context → existing ProjectExecutionLoop`

Scope:
- production rehydration of the active revised execution context;
- exact revision-aware restart/resume identity;
- revised executable binding continuity, including `ACTION_EXECUTION` requests;
- parent-plan/stale-context rejection;
- failure-atomic rehydration;
- no new planner, scheduler, executor, verifier, recovery engine or execution loop.

Definition: `docs/history/PHASE23_BATCH23_6_10_PRODUCTION_REVISED_EXECUTION_REHYDRATION_RESUME_DEFINITION_2026-09-26.md`.

Status: **DEFINED — implementation pending local validation**.

---

## Phase 23.6.9 — Production Revised-Task Execution Binding — CLOSED

Batch 23.6.9 closes the production execution-binding gap for genuinely added or invalidated revised tasks.

Implemented:
- explicit canonical `ActionRequest` binding on revised `ACTION_EXECUTION` operations;
- deterministic resolver wiring through the existing operation composer and production execution boundary;
- fail-closed missing/invalid Action binding behavior;
- verification continuity from actual Action execution results;
- failure-atomic revised-context acceptance;
- restart/resume reconstruction of the same executable binding;
- real production-path acceptance through the canonical `ProjectExecutionLoop` and existing ActionExecutor.

Validation:
- **50/50 focused tests PASS**
- **68/68 regression tests PASS**
- compileall PASS
- diff-check PASS
- clean working tree

Definition: `docs/history/PHASE23_BATCH23_6_9_PRODUCTION_REVISED_TASK_EXECUTION_BINDING_DEFINITION_2026-09-26.md`.
Implementation: `docs/history/PHASE23_BATCH23_6_9_PRODUCTION_REVISED_TASK_EXECUTION_BINDING_IMPLEMENTATION_2026-09-26.md`.

Status: **CLOSED — implementation and local acceptance validated**.

Next: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.8 — Production Replan Composition & Canonical Loop Wiring — CLOSED

The production replan composition is implemented and locally validated. The canonical `TaskReplanRequest` now traverses the existing planner/admission/reconciliation/activation authorities, reaches durable revised execution state before continuation, and returns to the existing `ProjectExecutionLoop`.

Validation: **40/40 focused PASS; 55/55 regression PASS; compileall PASS; diff-check PASS; working tree clean**.

History: `docs/history/PHASE23_BATCH23_6_8_PRODUCTION_REPLAN_COMPOSITION_CANONICAL_LOOP_WIRING_IMPLEMENTATION_2026-09-26.md`.

Next planning gate: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.8 — Production Replan Composition & Canonical Loop Wiring — DEFINED

Target:
`TaskReplanRequest → Production Project Replan Composition Boundary → existing Planner/Admission/Reconciliation/Activation → durable revised state → ProjectExecutionLoop`

Fresh audit established that the remaining bounded gap is production composition, not another domain/persistence invariant.

Scope includes concrete `ProjectExecutionReplanHandler` composition, durable activation ordering, exactly-once composition semantics, canonical loop wiring and production-path acceptance tests.

Status: **CLOSED — implementation and local acceptance validated**.

Definition: `docs/history/PHASE23_BATCH23_6_8_PRODUCTION_REPLAN_COMPOSITION_CANONICAL_LOOP_WIRING_DEFINITION_2026-09-26.md`.

---

## Phase 23.6.7 — Domain Revised-Execution Identity Invariant Hardening — CLOSED

The domain execution-state invariant is now aligned with the durable persistence invariant: revised state requires explicit revision/lineage identity and exact revision-aware model matching, while legacy initial state remains compatible.

Validation: **37/37 focused PASS; 52/52 regression PASS; compileall PASS; diff-check PASS; working tree clean**.

History: docs/history/PHASE23_BATCH23_6_7_DOMAIN_REVISED_EXECUTION_IDENTITY_INVARIANT_IMPLEMENTATION_2026-09-26.md.

Next planning gate: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.6 — Durable Revised Execution-State Schema & Legacy Identity Hardening — CLOSED

The durable revised execution-state schema hardening is complete. Revised persisted state requires explicit revision/lineage identity; missing or malformed revised identity fails closed, while genuine legacy initial state remains compatible.

Validation: **32/32 focused PASS; 47/47 regression PASS; compileall PASS; diff-check PASS; working tree clean**.

History: `docs/history/PHASE23_BATCH23_6_6_DURABLE_REVISED_EXECUTION_STATE_SCHEMA_IMPLEMENTATION_2026-09-26.md`.

Next planning gate: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.5 — Durable Revised Execution Restart/Resume & Revision Identity Hardening
**Status: CLOSED — locally validated and documentation-closed**

Target:
Durable Revised ExecutionState → Revision-aware Restart/Resume Admission → Existing ProjectExecutionLoop

Implemented:
- exact active plan_revision_id admission for revised restart/resume;
- stale and missing revision rejection before execution;
- revised PAUSED resume identity hardening;
- old-plan rejection;
- process-recreation continuation from durable revised state;
- preservation/non-duplication of verified evidence.

Validation:
- **58/58 directly reported tests PASS**
- python -m compileall agent tests — PASS
- git diff main...HEAD --check — PASS
- git status --short — clean in supplied validation output
- local developer-machine validation is authoritative.

History: docs/history/PHASE23_BATCH23_6_5_DURABLE_REVISED_EXECUTION_RESTART_RESUME_IMPLEMENTATION_2026-09-26.md

Next: fresh repository/code/contract audit before defining the next Phase 23.6 batch.
---

## Phase 23.6.4 — Durable Revised Execution-State Activation & Canonical Loop Integration
**Status: CLOSED — locally validated and documentation-closed**

Implemented durable revised execution-state activation, revised execution-context validation and canonical ProjectExecutionLoop re-entry after explicit replan handling.

Validation: **53/53 directly reported tests PASS; compileall PASS; diff-check PASS; working tree clean**.

History: `docs/history/PHASE23_BATCH23_6_4_DURABLE_REVISED_EXECUTION_STATE_ACTIVATION_IMPLEMENTATION_2026-09-26.md`

Next: fresh repository/code/contract audit for the next Phase 23.6 batch.

---

## Phase 23 — Resumable & Revisable Autonomous Project Lifecycle

### Phase 23.6 — Durable Replan & Revisable Project Execution
**Status: ACTIVE — Batch 23.6.1, 23.6.2 and 23.6.3 closed; next batch requires fresh architectural audit**

#### Batch 23.6.3 — Planner Candidate Revision Admission & Replan Composition
**Status: CLOSED — locally validated and documentation-closed**

Target:
`TaskReplanRequest → Existing Planner → Candidate ProjectPlan → Revision Admission → TaskGraph Reconciliation`

Implemented:
- explicit `TaskReplanRequest` admission and active execution-context binding;
- exactly-once delegation to the existing planner authority;
- candidate lineage and bounded-plan validation;
- deterministic candidate plan identity;
- immutable `ProjectPlanRevision` creation with triggering request/task lineage;
- deterministic reconciliation through the existing 23.6.2 boundary;
- fail-closed behavior before durable revised-state activation.

Validation:
- **37/37 regression tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- working tree clean
- local developer-machine validation is authoritative.

History: `docs/history/PHASE23_BATCH23_6_3_PLANNER_CANDIDATE_REVISION_ADMISSION_IMPLEMENTATION_2026-09-26.md`

#### Next Phase 23.6 boundary

The next batch is **not yet defined**. A fresh repository/code/contract audit must first determine the exact bounded slice for durable revised execution-state materialization and canonical `ProjectExecutionLoop` integration.

Non-goals remain: second planner/scheduler/executor/verifier/recovery authority, concurrent replan, filesystem rollback, provider failover, step-level process checkpointing, and Desktop/API changes.

## Phase 23 — Resumable & Revisable Autonomous Project Lifecycle

### Phase 23.6 — Durable Replan & Revisable Project Execution
**Status: ACTIVE — Batch 23.6.1 and 23.6.2 closed; Batch 23.6.3 next**

#### Batch 23.6.1 — Durable Plan Revision Identity & Lineage
**Status: CLOSED — locally validated and documentation-closed**

- Immutable `ProjectPlanRevision` with deterministic revision identity.
- Complete mission/project/workspace/execution lineage.
- Explicit parent revision, previous plan, triggering task/request, revision number and replan attempt.
- Durable `ProjectExecutionState.plan_revision_id` and `execution_lineage_id`.
- Persistence and focused regression coverage.
- Local validation: **17/17 PASS; compileall PASS; diff-check PASS**.
- Implementation head: `8099e707a4314124618d2f82647cecbfcfd30285`.
- History: `docs/history/PHASE23_BATCH23_6_1_DURABLE_PLAN_REVISION_IDENTITY_AND_LINEAGE_2026-09-26.md`.

#### Batch 23.6.2 — Durable TaskGraph Revision Reconciliation
**Status: CLOSED — locally validated and documentation-closed**

Target:
`Old TaskGraph + Candidate New TaskGraph → Deterministic Reconciliation → Evidence Preservation/Invalidation → Revised Canonical TaskGraph`

Repository audit after Batch 23.5 found:
- `TaskReplanRequest` is an intent-only boundary.
- `VerificationDiagnosisRecoveryLoop` can emit REPLAN but does not execute it.
- `ProjectExecutionLoop` currently treats non-RETRY recovery outcomes as terminal failure/blocking.
- `ProjectPlan` / `TaskGraph` are immutable and execution state has no durable plan-revision lineage.
- `ReplanPolicy` exists but production replan composition is absent.

Target boundary:
`Diagnosis/Recovery → TaskReplanRequest → Revision Admission → Durable Reconciliation → ProjectExecutionLoop`

Contract: `docs/backend/PROJECT_REPLAN_REVISION_CONTRACT.md`
ADR: `ADR-035 — Durable Replan & Revisable Project Execution`

Validation: **7/7 PASS; compileall PASS; diff-check PASS; clean working tree**. History: `docs/history/PHASE23_BATCH23_6_2_DURABLE_TASKGRAPH_REVISION_RECONCILIATION_IMPLEMENTATION_2026-09-26.md`.

Next: **Batch 23.6.3 — Planner Candidate Revision Admission & Replan Composition**.

Non-goals include a new planner, scheduler, executor, verifier, recovery engine, concurrent replan, step-level process checkpointing, filesystem rollback and Desktop/API changes.

---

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
**Status: TaskHistoryViewer selection-context race hardening complete and validated; TaskHistoryViewer stale selection hardening complete and validated; TaskExecutionViewer cancellation/refresh/stale-response hardening complete and validated; AgentShell stale Recent Task selection hardening complete and validated; prior Phase 10 recovery, persistence, Task API, ProviderService, WebView lifecycle, and Desktop regression hardening remain complete and validated; next requirement inspection pending**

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
- Task API recovery boundary coverage — **3/3 passed** after adding explicit queued-request exposure coverage.
- Full Backend regression after this coverage — **276/276 passed**.
- Batch process-restart recovery regression — **5/5 passed**.

### Partial Action Execution Persistence
**Status: Complete and validated**

Evidence-backed requirement:
- When a multi-action execution fails after one or more successful actions, the persisted request state must retain the actions that actually executed while not inventing execution for later actions.

Implemented:
- Persisted partial action results survive `RequestStateManager` recreation.
- Previously executed successful actions remain in persisted state after a later action failure.
- Actions that were not reached remain absent.
- Existing ordered execution and stop-on-first-failure semantics remain unchanged.
- No rollback, retry, exactly-once, or new lifecycle state was introduced.

Implementation commits:
- `e4a3d8ccb90fd139e85a2237ad136e00c8472f4d` — validate partial execution persistence.
- `9870703a619ce317b9f05e0ab3b8269aa6c9ce0b` — define the persistence contract.

Validation evidence:
- Focused partial persistence test — **1/1 passed**
- Regression suite — **24/24 passed**
- Full Backend suite at that historical validation point — **274/274 passed**
- Current full Backend regression after subsequent recovery coverage — **276/276 passed**
- `python -m py_compile` — **passed**
- `git diff --check` — **passed**

### Task API Recovery Boundary Coverage
**Status: Complete and validated**

Implemented:
- Explicit Task API regression coverage verifies that a request recovered from the persisted `queued` state is exposed as terminal `failed` detail.
- The existing recovery reason `Execution interrupted by process restart` is preserved through the Task API boundary.
- Existing terminal cancellation protection remains covered.
- No production Task API or lifecycle behavior changed.

Implementation commit:
- `5dd7731dca8d9725716aebdd690299346fd9e8ec`

Documentation commits:
- `54381121e94b0fc98dffbe827ddf6ad1d25ac702` — record the coverage scope.
- `05c864ff76ee78ed358ed6d6ec73f119ac7f88de` — record local validation.
- `6b906c827a34ead3cb50d6bfa660f16e9dc3a365` — record final Backend validation evidence.

Latest validation evidence:
- `python -m unittest tests/test_api_task_recovery.py` — **3/3 passed**
- `python -m unittest tests/test_request_state_recovery.py` — **5/5 passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **276/276 passed**

### TaskExecutionViewer Cancellation
**Status: Complete and validated**

Evidence-backed requirement:
- `TaskExecutionViewer` already rendered `queued` and `running` executions, but did not expose a user control to cancel the selected task even though the existing Task API and `TaskService.cancelTask()` contract already supported cancellation.
- This was a Desktop presentation/control gap, not a backend protocol gap.

Implemented:
- Added `Cancel` control only for valid `queued`/`running` executions.
- Reused the existing `TaskService.cancelTask(requestId)` contract without changing the backend endpoint or lifecycle model.
- Added in-flight cancellation state to prevent duplicate cancellation calls.
- Successful cancellation updates the selected execution to terminal `cancelled`.
- Failed cancellation keeps the existing execution state and surfaces an explicit error.
- Terminal executions do not expose cancellation controls.

Implementation commit:
- `66ffb17a215d42fe8974c9a90075c4f6f4ae1a1e`
Test commit:
- `60c48a66d8d31908f63d4c714f7dfae8394ade9f`

Validation evidence:
- `flutter test test/screens/task_execution_viewer_test.dart` — **4/4 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **90/90 passed**
- `git diff --check` — **passed**
- Full validation details: `docs/history/PHASE10_TASK_EXECUTION_VIEWER_CANCELLATION_2026-09-14.md`

### Final Desktop / Backend Regression Validation
**Status: Complete and validated**

Backend:
- `python -m unittest tests/test_request_state_recovery.py` — **5/5 passed**
- `python -m unittest tests/test_api_task_recovery.py` — **3/3 passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **276/276 passed**

Desktop:
- `flutter test test/screens/task_execution_viewer_test.dart` — **4/4 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **90/90 passed**
- `git diff --check` — **passed**

### TaskExecutionViewer Refresh / Stale Response Hardening
**Status: Complete and validated**

Implemented and validated the selected-task refresh lifecycle, refresh/cancellation serialization, and stale asynchronous detail/refresh/cancellation response protection.

Validation evidence:
- Focused TaskExecutionViewer coverage — **7/7 passed**
- Full Desktop suite — **93/93 passed**
- `flutter analyze` — **passed**
- `git diff --check` — **passed**

### AgentShell Recent-Task Stale Selection Hardening
**Status: Complete and validated**

Concrete gap:
- An older asynchronous Recent Task detail response could overwrite a newer user selection.

Implemented:
- Added a selection-generation guard to `AgentShell.openRecentTask()`.
- New Task and task-completion selection changes invalidate older pending selection responses.
- A detail response is applied only while its generation is current and its returned request identity matches the requested task.
- No backend API, Task API contract, lifecycle state, or execution protocol changed.

Implementation commit:
- `05abcd22fd849a63159c35bdaf35002e4a1168c1`

Regression test commits:
- `9369def2df332ba990f48035140ef97c5a0e545d`
- `b0fba3976c5ef795246114a3a834177abc423338`

Validation evidence:
- `flutter test test/screens/agent_shell_navigation_test.dart` — **6/6 passed**
- `flutter analyze` — **passed**
- `flutter test` — **94/94 passed**
- `git diff --check` — **passed**

### TaskHistoryViewer Stale Selection Race Hardening
**Status: Complete and validated**

Concrete gap:
- `TaskHistoryViewer._openTask()` loaded task detail asynchronously and could apply an older response after a newer task selection had already been made.

Implemented:
- Added a selection-generation guard to `_openTask()`.
- Every task selection advances the generation before starting its detail request.
- A detail response is applied only when its generation is still current, the widget remains mounted, and the returned task identity matches the requested task.
- Existing fail-closed detail semantics remain unchanged.
- No backend API, Task API contract, lifecycle state, or execution protocol changed.

Implementation commit:
- `37fb5f4553bbc7573cba2fe89849a7bec6047dbd`

Regression test commit:
- `2b38d8b3d5b1128057522868718543fe31e62671`

Validation evidence from developer execution on 2026-09-14:
- `flutter test test/screens/task_history_viewer_selection_race_test.dart` — **1/1 passed**
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **95/95 passed**
- `git diff --check` — **passed**

Validation record:
- `docs/history/PHASE10_TASK_HISTORY_VIEWER_STALE_SELECTION_2026-09-14.md`

### TaskHistoryViewer Selection Context Race Hardening
**Status: Complete and validated**

Concrete gap:
- A pending Task History detail response could complete after the user changed the History context (for example, by changing the status filter/resetting the list) and still trigger historical Task Execution navigation.

Implemented:
- A History reset now advances `_selectionGeneration`, invalidating all pending selections from the previous History context.
- Existing selection generation, mounted-state, and request-identity guards remain unchanged.
- No backend API, Task API contract, lifecycle state, or execution protocol changed.

Implementation commit:
- `97618801ebbbb7c184dc8127c138d141f3d07130`

Regression test commit:
- `78c3c273cdff6ab41282bcab8a94ab3995c44609`

Validation evidence from developer execution on 2026-09-14:
- `flutter test test/screens/task_history_viewer_selection_context_race_test.dart` — **1/1 passed**
- `flutter test test/screens/task_history_viewer_selection_race_test.dart` — **1/1 passed**
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **96/96 passed**
- `git diff --check` — **passed**

Validation record:
- `docs/history/PHASE10_TASK_HISTORY_VIEWER_SELECTION_CONTEXT_RACE_2026-09-14.md`

### Phase 10 Guardrails
- Reuse existing Task API and request identity contracts; do not invent a second history/detail protocol.
- Historical task selection must resolve through the exact persisted `request_id`.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- A slice is complete only with reproducible validation evidence.
- Process-restart recovery must use the existing terminal `failed` state; no resume/retry/rollback/exactly-once semantics are implied.
- Partial action persistence records only actions actually executed; it does not imply rollback or exactly-once execution.
- TaskExecutionViewer cancellation must reuse the existing Task API cancellation contract and must not create a parallel cancellation lifecycle.
- TaskExecutionViewer asynchronous refresh/cancellation/detail responses must not mutate a newer selection or disposed widget state.
- AgentShell asynchronous Recent Task detail responses must not overwrite a newer user selection.
- TaskHistoryViewer asynchronous task-detail responses must not overwrite a newer user selection.
- TaskHistoryViewer History-context resets must invalidate pending task-detail selections from the previous context.

### Next Planning Gate
Inspect the repository for the next concrete Phase 10 requirement. Review the current Desktop shell, Task History, Task Execution Detail, backend persistence/recovery boundaries, related contracts/tests, and remaining user-visible gaps before defining a new slice. Do not invent a Slice 10.3 from assumptions.

## Phase 22 — Full Product Acceptance

## Status

**CLOSED — Phase 22 Full Product Acceptance**

Phase 22 established and validated the production path from the canonical task entry point through autonomous project execution, real product construction, verification and deterministic failure/recovery for the supported Flutter + Android Studio counter workflow.

## Completed batches

### Batch 22.1 — Real Product Runtime Probe & Acceptance Boundary Audit
**COMPLETED** — PR #219, merge b9d17a83781d8e02ffebf28cf65ff632db51b6f8.

### Batch 22.2 — Production Composition Gap Closure
**COMPLETED** — PR #220, merge 29913eab669af99e5b4f3c70784fa292557e802f.
Local evidence: 5/5 focused tests PASS, compileall PASS, git diff-check PASS.

### Batch 22.3 — Real Product Construction / Execution Acceptance
**PASS** — PR #221, merge f39a9a015e09b06660995e09cfd6f275dcda78ae.
Real local acceptance traversed the canonical /api/v1/task route and exercised real Flutter and Android Studio processes, artifact inspection, verification and persisted COMPLETED + VERIFIED state.
Acceptance command: python -m unittest tests.test_real_product_construction_acceptance
Result: 1/1 PASS.
History: docs/history/PHASE22_BATCH22_3_REAL_PRODUCT_CONSTRUCTION_2026-09-24.md.

### Batch 22.4 — Real Verification + Failure / Recovery Acceptance
**PASS** — PR #222, merge cbea06d109f5f7633d2da91eda6b2d882af660ec.
Real local acceptance induced a deterministic filesystem conflict before flutter create counter, exercised real process failure, bounded retry/retry/replan recovery, verification failure, persisted diagnostic/recovery evidence and cleanup.
Acceptance command: python -m unittest tests.test_real_verification_recovery_acceptance
Result: 1/1 PASS.
The execution-loop contract terminates the bounded recovery boundary with failed / failed; replan is emitted as an immutable request and planner replan execution remains outside this boundary.
History: docs/history/PHASE22_BATCH22_4_REAL_VERIFICATION_RECOVERY_2026-09-24.md.

## Phase 22 closure criteria

- Production composition reaches the canonical ProjectExecutionLoop: PASS
- Real positive-path project construction: PASS
- Real verification and persisted COMPLETED + VERIFIED: PASS
- Real deterministic failure path: PASS
- Bounded retry/replan and diagnosis evidence: PASS
- Persisted terminal failure/recovery evidence: PASS
- Documentation/context synchronized: PASS

## Acceptance authority

All acceptance evidence is from local developer-machine execution. GitHub Actions is not acceptance evidence.

## Closure record

docs/history/PHASE22_CLOSURE_2026-09-24.md

**Phase 22 is CLOSED.**

## UVG-01 — Universal Video Model-Family and Driver Support

**Status: Batch A UVG-01/02 source-contract validation and Batch B / UVG-03 focused Backend composition validation accepted locally; Batch C / UVG-04 exact model-resolution source committed, local validation pending. UVG-05 onward remain open.**
Normative contract: `docs/protocols/UNIVERSAL_VIDEO_GENERATION_RUNTIME_CONTRACT.md`
Architecture: ADR-144 — `docs/architecture/ADR-144-universal-video-model-family-drivers.md`
Implementation tasks and acceptance criteria: `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`

The work package removes family-name gating from common video model registration/routing and introduces exact model/artifact/capability resolution with application-owned, separately qualified Drivers. It reuses existing Runtime/UMRMP lifecycle authorities. No claim of universal model support is made; each model/mode/Runtime/host tuple requires its own evidence.
