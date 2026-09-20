## Phase 17 — Batch 7: Bounded Computer Use Execution Orchestration — Locally Validated

- PR #120 — `Phase 17 Batch 7: bounded execution orchestration`.
- Branch: `phase17-batch7-execution-orchestration`.
- Validated implementation/documentation head: `02621c812d92ca13f94e1ddcf43d5384a1130967`.
- Focused validation: **37/37 PASS**.
- Full backend: **744 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE17_BATCH7_EXECUTION_ORCHESTRATION_VALIDATION_2026-09-20.md`.
- Batches 1–4 are merged to main; Batches 5–7 are locally validated and pending PR closure/merge.
- Next Phase 17 batch must be selected only after fresh repository/contract evidence following Batch 7 closure.

- PR #119 — `Phase 17 Batch 5: bounded IDE-agnostic workflow composition`.
- Branch: `phase17-batch5-ide-workflow-composition`.
- Validated implementation head before documentation sync: `d2700222fa1207d92057a7da287c47ebd5b8ca2c`.
- Focused Batch 5 + terminal/process regression: **32/32 PASS**.
- Full backend: **739 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE17_BATCH5_IDE_WORKFLOW_COMPOSITION_VALIDATION_2026-09-19.md`.
- Batch 5 is locally validated; PR closure/merge is the remaining repository-state step.
- The next Phase 17 batch must be selected from fresh repository and contract evidence after Batch 5 merge.

## Phase 17 — Batch 3: Guarded Pointer / Keyboard Interaction Boundary — Completed

- PR #117 — `Phase 17 Batch 3: guarded pointer and keyboard interaction boundary`.
- Branch: `phase17-batch3-guarded-input`.
- Validated implementation head: `7d082c7328dc350ce81b1deab8865c95562dc473`.
- Focused pointer/keyboard + Computer Use adapter validation: **14/14 PASS**.
- Combined Phase 17 Computer Use regression: **28/28 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Existing `CLICK`, `TYPE_TEXT` and `PRESS_KEY` route through the bounded pointer/keyboard boundary.
- `ComputerUseEngine` remains the canonical execution authority; unsupported input actions remain outside this batch.
- Validation record: `docs/history/PHASE17_BATCH3_GUARDED_INPUT_VALIDATION_2026-09-19.md`.

## Phase 17 — Batch 2: General Screen Observation Boundary — Completed

- PR #116 — `Phase 17 Batch 2: general screen observation boundary`.
- Branch: `phase17-batch2-screen-observation`.
- Validated implementation head: `57e060c30927bc926554040d21ab837e03611637`.
- Validation record: `docs/history/PHASE17_BATCH2_SCREEN_OBSERVATION_VALIDATION_2026-09-19.md`.
- Screen observation focused validation: **6/6 PASS**.
- Existing Computer Use regression: **21/21 PASS**.
- Combined validation: **27/27 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- The batch adds a bounded typed screen-observation boundary and routes existing `READ_SCREEN` through the trusted observation adapter without introducing a second execution authority.

## Phase 17 — Batch 1: Application / Window Discovery Boundary — Completed

- PR #115 — `Phase 17 Batch 1: application and window discovery boundary`.
- Branch: `phase17-general-computer-ide`.
- Validated implementation head: `94f5794cdbe6261f234a8282573e53917398c50d`.
- Focused discovery: **8/8 PASS**.
- Computer Use regression: **20/20 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE17_BATCH1_APPLICATION_WINDOW_DISCOVERY_VALIDATION_2026-09-19.md`.
- Batch 1 establishes the bounded application/window discovery boundary; Batch 2 must begin only after fresh repository and contract review.

# Current Phase

## Phase 17 — General Computer & IDE Agent — Active

- Phase 16 is complete and locally validated.
- Phase 17 is active with Batches 1–3 completed and locally validated.
- Canonical handoff: `docs/roadmap/PHASE17_IMPLEMENTATION_HANDOFF.md`.
- Next bounded batch: **Terminal / Process Interaction Integration**.
- Existing Computer Use and ProcessManager boundaries remain authoritative.

## Phase 16 — Software Project Lifecycle — Completed

- PR #114 — `Phase 16: project lifecycle and resumable checkpoint contracts`.
- Branch: `phase16-project-lifecycle-contract`.
- Batches 1–7 are implemented and locally validated.
- Final Batch 7 validation: **8/8 focused**, **55/55 Phase 16 regression**, **697 passed, 2 skipped full backend**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Closure record: `docs/history/PHASE16_CLOSURE_2026-09-19.md`.

## Current Phase

**Phase 17 — General Computer & IDE Agent**

**Status:** Phase 16 is complete and locally validated. Phase 17 is the next roadmap phase and must begin with fresh repository inspection and contract-first architecture work.

Canonical roadmap: `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`.
Canonical Phase 16 closure: `docs/history/PHASE16_CLOSURE_2026-09-19.md`.

## Phase 15 — Batch 5: Bounded Autonomous Execution Lifecycle — Validated

PR #112 — `Phase 15: bounded autonomous execution lifecycle`

- Branch: `phase15-lifecycle-orchestration`
- Validated implementation head: `fa8d9a5af85129d92b555d4bad5df7ee067fe96d`
- Lifecycle chain: **Execute → Verify → Diagnose → Recover → Retry/Replan intent**
- Focused lifecycle + preceding Phase 15 boundaries: **58/58 PASS**
- Full backend: **631 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- The batch remains a one-shot deterministic evaluation boundary and does not introduce a second provider-selection authority or autonomous loop.

## Phase 16 — Batch 2: Bounded Project Operation Execution — Completed

- PR #114 — `Phase 16: project lifecycle and resumable checkpoint contracts`.
- Branch: `phase16-project-lifecycle-contract`.
- Current implementation head: `ef8bb986b7c2d6bab6430825ea2cd56851275c0a` (documentation sync commits follow).
- Bounded BUILD/TEST/LINT/FORMAT execution is implemented over the existing Action/Process boundary.
- Focused lifecycle/execution/process validation: **31/31 PASS** across the three focused commands.
- Full backend: **664 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- VERIFY, artifact persistence, durable lifecycle persistence and end-to-end lifecycle composition remain future Phase 16 batches.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

# Current Phase

## Phase 16 — Software Project Lifecycle

**Status:** Phase 16 is current. Batches 1–5 are implemented and locally validated; Batch 5 durable lifecycle/checkpoint persistence is complete.

## Phase 16 — Batch 3: Artifact Contract + Bounded Artifact Management — Completed

- PR #114 — `Phase 16: project lifecycle and resumable checkpoint contracts`.
- Branch: `phase16-project-lifecycle-contract`.
- Validated implementation head before documentation sync: `95a9adea89399b4671529ac618faa39a83fa0480`.
- Immutable bounded artifact metadata is implemented behind the existing `FileSystemManager` filesystem boundary.
- Artifact registration is workspace-relative, symlink-safe, directory-safe and SHA-256 evidenced.
- ArtifactManager is bounded and in-memory; durable artifact persistence remains out of scope.
- Focused artifact validation: **7/7 PASS**.
- Lifecycle/execution/process regression: **38/38 PASS**.
- Full backend: **671 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Project verification, durable/resumable lifecycle state and final end-to-end lifecycle composition remain future Phase 16 batches.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

## Phase 15 — Autonomous Execution & Recovery

**Status:** Phase 15 Batches 1–4 (Verification, Diagnosis, Recovery, Recovery Integration) are implemented and locally validated. The next batch must be selected from repository/roadmap evidence.

### Objective

Introduce the bounded autonomous lifecycle:

```
Execute
  ↓
Verify
  ↓
Diagnose
  ↓
Recover
  ↓
Retry / Replan
```

Phase 15 must consume the existing Phase 13 TaskGraph/Task acceptance criteria and Phase 14 execution/orchestration evidence without replacing the canonical ExecutionEngine or allowing unbounded autonomous loops.

### Required architectural components

- **VerificationEngine** — evaluates Task acceptance/verification criteria and determines terminal success from structured verification evidence.
- **RecoveryManager** — consumes failed verification/execution outcomes, diagnoses bounded recovery paths, and may select retry, provider replacement/failover, or bounded replan only under explicit budgets.
- **Explicit budgets** — retry, recovery and Mission-level budgets must be enforced fail-closed.
- **Evidence boundary** — verification and recovery decisions must be deterministic/typed where possible and must preserve Task/Mission identity and ordered evidence.
- **Phase 14 integration** — provider replacement/failover remains behind the existing TaskRouter/ProviderRuntime boundaries; RecoveryManager does not become a second provider-selection authority.

### Fourth bounded batch — Recovery Integration Boundary — Completed

- PR #111 — `Phase 15: recovery integration boundary`.
- Branch: `phase15-integration-boundary`.
- Validated implementation head: `86b1a155204529a779d11f9ac53add7c7c5dae32`.
- Added explicit `request_id` propagation through Diagnosis/Recovery and typed `RecoveryIntegrationBoundary` translation into Phase 14 retry and Phase 13 replan request contracts.
- Focused integration + recovery + diagnosis + verification regression: **48/48 tests passed**.
- Full backend regression: **621 tests passed, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Phase 14 remains provider-selection authority; Phase 13 remains replan validation/materialization authority.
- No retry/replan loop, provider selection, TaskGraph/ProjectPlan mutation, persistence, Workspace mutation, credential inspection or Action-pipeline bypass.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

### Third bounded batch — Recovery Contract + RecoveryManager — Completed

- PR #110 — `Phase 15: bounded recovery contract`.
- Branch: `phase15-recovery-contract`.
- Implementation head before documentation sync: `099506a51c9e0ab62ec015bcc4d7a07c2b5948f7`.
- Added `backend/agent/domain/recovery.py`, `backend/tests/test_recovery.py` and `docs/backend/RECOVERY_CONTRACT.md`.
- Focused recovery + diagnosis + verification regression: **41/41 tests passed**.
- Full backend regression: **614 tests passed, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- RecoveryManager is intent-only and provider-neutral; retry/replan execution remains behind existing Phase 14 / Phase 13 boundaries.
- Explicit recovery/retry/replan/Mission budgets are bounded and fail closed.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

### Second bounded batch — Diagnosis Contract + DiagnosisEngine — Completed

- PR #109 — `Phase 15: bounded diagnosis contract`.
- Branch: `phase15-diagnosis-contract`.
- Implementation head before documentation sync: `0fb13dc02743f3ba7c5aaa2b71aa96b433e305aa`.
- Added `backend/agent/domain/diagnosis.py`, `backend/tests/test_diagnosis.py` and `docs/backend/DIAGNOSIS_CONTRACT.md`.
- Focused diagnosis + verification regression: **24/24 tests passed**.
- Full backend regression: **597 tests passed, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Diagnosis is adapter-neutral and deterministic; recovery/retry/provider-selection authority remains outside this boundary.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

### First bounded batch

The first implementation batch was **Verification Contract + VerificationEngine Boundary** and is now complete and locally validated.

Before implementation, inspect and formalize:
- Task acceptance criteria in `backend/agent/domain/models.py`;
- existing execution/orchestration result contracts in `backend/agent/providers/`;
- Task/TaskGraph lifecycle and current execution boundaries;
- any existing verification/evidence types in the repository;
- ADR-020 and ADR-021.

The first batch should define the typed verification input/evidence/result contract and a fail-closed VerificationEngine boundary. It should not introduce retry loops, RecoveryManager behavior, provider selection, persistence, or Workspace mutation.

### Explicit Phase 15 non-goals for the first batch

- no autonomous retry loop;
- no RecoveryManager implementation;
- no TaskGraph mutation/replan implementation;
- no new provider-selection logic;
- no credential inspection;
- no persistence layer;
- no direct Workspace/filesystem mutation;
- no bypass of `ActionProtocol → ActionValidator → ActionExecutor`;
- no unbounded loop or scheduler.

### Acceptance direction

- Every verified Task outcome is tied to the correct Mission/Project/Task identity.
- Verification evidence is typed, bounded and ordered.
- Acceptance criteria are evaluated fail-closed; malformed verification input cannot produce success.
- Terminal verification status is explicit and deterministic for the contract batch.
- Focused tests and full backend regression passed locally for the first batch.
- Documentation has been synchronized from real local validation evidence.

### First Batch — Verification Contract + VerificationEngine Boundary — Completed

- PR #108 — `Phase 15: bounded verification contract and engine`.
- Branch: `phase15-verification-contract`.
- Implementation head before documentation sync: `3fc8c8bff1fa48488b8c407bf744759aab6df8cb`.
- Added `backend/agent/domain/verification.py`, `backend/tests/test_verification.py` and `docs/backend/VERIFICATION_CONTRACT.md`.
- Focused verification tests: **13/13 passed**.
- Full backend regression: **586 tests passed, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Boundary remains pure/deterministic and does not introduce retry, recovery, provider selection, persistence, TaskGraph mutation or Workspace mutation.

### Canonical references

- `docs/03_ARCHITECTURE_DECISIONS.md` — ADR-020 / ADR-021
- `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`
- `docs/backend/MULTI_PROVIDER_ORCHESTRATION_CONTRACTS.md`
- `backend/agent/domain/models.py`
- `docs/roadmap/PHASE15_IMPLEMENTATION_HANDOFF.md`

## Phase 14 — Provider Session and Orchestration Runtime

**Status:** Phase 14 is complete: Phase 14.1, Phase 14.2.1, Phase 14.2.2 and bounded multi-attempt provider failover are implemented and locally validated. Phase 15 is now the current implementation phase.

### Phase 14.1 — Provider Session Domain
- Merge commit: `8f0491babf089f096eca2fc2f65d91e7fcb98ab4`.
- Bounded ProviderSession lifecycle is owned by ProviderSessionManager.

### Phase 14.2.1 — Provider Routing Integration
- TaskRouter remains canonical routing authority.
- Routing exclusions are bounded and validated.
- Typed routing outcomes feed ProviderSession creation.

### Phase 14.2.2 — Provider Orchestration Runtime
- ProviderRuntimeCoordinator composes routing outcome, session lifecycle and ProviderExecutionBridge.
- Success, blocked, failure and cancellation are bounded.
- Cancellation failure preserves ACTIVE session state.
- Focused local evidence: 16/16 tests, compileall and git diff --check passed.
- Validation record: `docs/history/PHASE14_2_2_PROVIDER_ORCHESTRATION_RUNTIME_VALIDATION_2026-09-19.md`.

### Bounded Provider Failover / Multi-Attempt Orchestration
- Bounded `max_provider_attempts` and `max_failover_transitions`.
- Fresh ProviderSession per attempt with deterministic attempt indices.
- Previously attempted providers excluded from subsequent routing.
- Failover only after terminal FAILED; no failover after COMPLETED, CANCELLED or BLOCKED.
- TaskRouter remains the sole provider-selection authority.
- Deterministic ordered attempt evidence and fail-closed budget exhaustion.
- Focused evidence: 22/22 tests passed; full backend 573 tests passed, 2 skipped; compileall and git diff --check passed.
- Branch: `phase14-bounded-failover-multi-attempt`.
- Implementation head: `8cdbe5fee70a4048e1806b4d5bbff038ea03f5b3`.
- Validation record: `docs/history/PHASE14_BOUNDED_FAILOVER_MULTI_ATTEMPT_VALIDATION_2026-09-19.md`.

### Architectural Boundary

ProviderRuntimeCoordinator may orchestrate bounded failover attempts but does not select providers. It does not perform unbounded retry, fan-out, TaskGraph mutation, Workspace mutation, credential inspection or Action-pipeline bypass.

## Phase 13
## Phase 13 — Autonomous Project Planner

**Status:** Phase 12 is complete and locally validated. Phase 13 is active; Slices 13.1 through 13.7 are implemented, merged to main, and locally validated.

### Objective

Build the first autonomous orchestration layer above the existing deterministic Request/ExecutionEngine boundary.

### Completed Implementation Slices

1. **Slice 12.1 — Mission / Project / Task / TaskGraph contracts**
   - immutable, bounded domain contracts and deterministic TaskGraph validation/order
   - merged and validated

2. **Slice 12.2 — Dynamic Provider Intelligence + Health/Quota lifecycle**
   - evidence-based capability profiles
   - bounded health/quota lifecycle
   - merged and validated

3. **Slice 12.3 — Task-level Dynamic Routing Contract**
   - deterministic candidate eligibility and scoring
   - all required capabilities are hard requirements
   - merged and validated

4. **Slice 12.4 — Bounded Mission / Task / Provider Memory Contracts**
   - immutable non-secret memory entries
   - mission/task/provider scope isolation
   - bounded deterministic query/eviction
   - merged and finally validated on main

5. **Slice 12.5 — Mission Intake / Project Bootstrap Contracts**
   - bounded immutable intake/classification contracts
   - explicit Project bootstrap plan with workspace creation opt-in
   - no NLP implementation or side effects
   - merged and locally validated on main
### Slice 12.5 Validation Evidence

- Final main commit: 9d185bc2da263dd55ecce6ecb1953c1c31311354
- compileall — PASS
- focused mission intake contracts — 9/9 PASS
- full backend — 496/496 PASS, 2 skipped
- git diff --check — PASS

### Slice 12.4 Validation Evidence

- Final main commit: 1cafcc1e52969f69f9dd354aacff7351108fa1b2
- compileall — PASS
- focused memory contracts — 8/8 PASS
- full backend — 487/487 PASS, 2 skipped
- git diff --check — PASS

### Architecture Boundary

```text
Mission
 → Planner
 → TaskGraph
 → Scheduler
 → TaskRouter
 → Provider Session / Intelligence
 → Existing ExecutionEngine
 → Verification / Evidence
```

The existing path remains authoritative:

```text
Provider Output
 → Semantic Layer
 → ActionProtocol
 → ActionValidator
 → ActionExecutor
 → Workspace / Process / Computer Use
```

### Guardrails

- Provider specialization is evidence-based; no vendor receives a permanent architectural role.
- RATE_LIMITED and COOLDOWN providers are excluded from normal routing.
- Compatible failover is bounded and observable.
- Cooldown recovery requires re-probe before re-entry.
- Mission orchestration cannot mutate Workspace directly.
- ExecutionEngine remains a deterministic execution boundary, not a Mission God Object.
- Secrets never enter capability, health, quota or memory records.
- No unbounded retry, fan-out or TaskGraph growth.
- Memory is evidence/history storage only; it does not own execution authority or lifecycle mutation.

### Phase 13 Scope

Phase 13 converts validated Mission/Project intent into bounded Project Plans and TaskGraphs. Slices 13.1 through 13.7 are now completed and locally validated; the next slice must be selected from repository/GitHub evidence rather than assumption.

### Completed Phase 13 Slices

13.1 — Planner / Project Plan Contracts: PR #84, merged as `1ee340ed238cd2985fb3f91fc0c94e99cb758693`.

13.2 — Deterministic Project Plan Builder: PR #85, merged as `4a33ed106646ebb3f5867459731db21d21067364`.

13.3 — Mission Plan Specification Compiler: PR #88, merged as `4a33ed106646ebb3f5867459731db21d21067364`.

13.4 — Bounded Replan Validation: PR #91, merged as `0af19438c0ffcf03fa80f13acbd4a9f0cfc55bc6`.

13.5 — Bounded Semantic Planner Proposal: PR #95, merged as `506509459f66ebda5425ac0ea19214590135915b`.

13.6 — Semantic Planner Orchestration Boundary: PR #100, merged as `84c877926bf02df26a67e6e68dc96dd44f9e6fb4`.

13.7 — Semantic Planner Plan Materialization: PR #102, merged as `a5d47ba345e36977d4536c652c188f246dc2185f`.

Final validation evidence for the completed Phase 13 slices is recorded in `docs/history/VALIDATION_LOG.md`.

Phase 13.5 final evidence:
- compileall — PASS
- focused proposal tests — **10/10 PASS**
- planner regression — **39/39 PASS**
- full backend — **535/535 PASS, 2 skipped**
- git diff --check — PASS
- validation log merge: `803aec103f9eb4cb3785cb5370e5a416ec571e74`

Phase 13.6 final evidence:
- PR #100 merge: `84c877926bf02df26a67e6e68dc96dd44f9e6fb4`
- focused semantic-planner + planner regression set — **38/38 PASS**
- full backend — **541/541 PASS, 2 skipped**
- compileall — PASS
- git diff --check — PASS

Phase 13.7 final evidence:
- PR #102 merge: `a5d47ba345e36977d4536c652c188f246dc2185f`
- focused materialization + planner regression set — **47/47 PASS**
- full backend — **550/550 PASS, 2 skipped**
- compileall — PASS
- git diff --check — PASS
- validation log: `e5e4189b1f58d8aafe1e576a495e0388145aa95e`

Phase 13.6 introduced the provider-independent semantic planner orchestration boundary, and Phase 13.7 materializes validated semantic planner proposals through the existing specification compiler and ProjectPlanBuilder. The completed slices remain contract/boundary work. No natural-language planner, scheduling loop, provider execution, verification, recovery, persistence, or Workspace mutation has been introduced.


## Phase 13 Implementation Handoff

- `docs/roadmap/PHASE13_IMPLEMENTATION_HANDOFF.md` is the canonical handoff for starting Phase 13 work in a new implementation session.

## Phase 15 Implementation Handoff

- `docs/roadmap/PHASE15_IMPLEMENTATION_HANDOFF.md` is the canonical handoff for starting Phase 15 in a new implementation session.