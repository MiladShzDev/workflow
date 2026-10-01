# Phase 25 — Generic Autonomous Project Orchestration & Provider-Backed Project Intake

## Status

**OPEN — Batch 25.7 READY TO START**

Phase 25 implementation is not being reopened or replaced. Batch 25.8 is closed and merged to `main`. Final Phase 25 closure remains blocked until the earlier batches have independently auditable closure evidence and the required real unprefixed Desktop PROJECT E2E is executed and recorded locally.

- Batch 25.8 merge: `98db2e8e68e2ab6ba12fc7368806b9c80a9bccf5`.
- Batch 25.8 implementation head before merge: `e51eda88b217c20438d44fe9b973529ffcff54c7`.
- Batch 25.8 recorded local targeted validation: **53/53 backend + 11/11 Desktop PASS (64/64)**.
- Canonical final-acceptance audit: `docs/history/PHASE25_FINAL_ACCEPTANCE_AUDIT_2026-09-29.md`.
- Batch 25.1 is **CLOSED**. Batch 25.1A established the canonical five-class intent contract; Batch 25.1B closed the live production-admission gaps. Evidence: `docs/history/PHASE25_BATCH25_1A_VALIDATION_2026-09-29.md` and `docs/history/PHASE25_BATCH25_1B_VALIDATION_2026-09-29.md`.
- Batch 25.2 is **CLOSED — LOCALLY VALIDATED** through 25.2A + 25.2B. PR #264 (25.2A) and PR #265 (25.2B) are both merged to `main`; 25.2B composes the provider-backed planner into generic PROJECT admission.
- Batch 25.3 is **CLOSED — LOCALLY VALIDATED** through PR #268.
- Batch 25.4 is **CLOSED — LOCALLY VALIDATED** through PR #269; evidence: `docs/history/PHASE25_BATCH25_4_VALIDATION_2026-09-29.md`.
- Batch 25.5 is **CLOSED — LOCALLY VALIDATED** through PR #274.\n- Batch 25.6 is **CLOSED — LOCALLY VALIDATED** through PR #276, squash-merged at `1526409d31e6b2ca701b002e74a48ce1239ec062`.\n- Batch 25.7 is the next bounded acceptance slice. Batch 25.8 is already closed and merged.
- No Phase 26 is defined until Phase 25 closure is actually proven.

Phase 25 is the next bounded architectural phase after the completed revision/execution foundation of Phases 23, 24 and 24.5.

Phase 25 addresses the remaining product-level gap: converting a generic natural-language user request into a provider-backed Project control-plane plan and then entering the already-existing canonical Project execution lifecycle.

This document is the canonical Phase 25 roadmap and acceptance contract.

## Problem Statement

The repository already has:

- durable Project preparation and execution lifecycle;
- resumable and revisable Project execution;
- Project Revision Control Plane;
- TaskGraph reconciliation and replanning;
- canonical ActionProtocol → ActionValidator → ActionExecutor mutation;
- provider health/capability infrastructure;
- verification and crash/recovery boundaries.

The remaining gap is the generic intake/orchestration composition above those authorities.

The system must accept a natural-language request without requiring `project:` or `mission:`, determine whether it is a PROJECT, TASK, CHAT, QUESTION or AMBIGUOUS request, and only for PROJECT requests construct a generic Mission → Project → Architecture → Phase/Batch → TaskGraph plan. The resulting Project must enter the existing execution authorities without creating a second scheduler, executor, mutation engine or verifier.

## Architectural Goal

Canonical Phase 25 flow:

```
User Request
    ↓
Generic Intent Resolution
    ↓
PROJECT / TASK / CHAT / QUESTION / AMBIGUOUS
    ↓
Provider-backed Project Planning
    ↓
Mission → Project → Architecture → Phase/Batch → TaskGraph
    ↓
Capability / Modality-aware Task Routing
    ↓
Existing Project Execution State / Control Plane
    ↓
Existing ProjectExecutionLoop
    ↓
ActionProtocol → ActionValidator → ActionExecutor
    ↓
Workspace
    ↓
Verification / Recovery / Revision Control Plane
```

### Mandatory boundaries

1. Provider reasoning/planning is non-mutating.
2. Intent classification is a semantic admission decision, not a filesystem/execution authority.
3. Project materialization is performed through existing canonical persistence/control-plane seams.
4. Task routing selects providers but never executes Tasks directly.
5. ProjectExecutionLoop remains the sole Project execution authority.
6. ActionProtocol → ActionValidator → ActionExecutor remains the sole Workspace mutation boundary.
7. Verification remains owned by the existing verification authority.
8. Revision remains owned by the existing Project Revision Control Plane.
9. No domain-specific recognizer may be required for generic Project admission.
10. Android Studio/Flutter/counter is an acceptance scenario, never the architecture.

### Batch 25.7.0.13 — Provider Capability Profile Lifecycle Initialization

**Status: IMPLEMENTED — FOCUSED VALIDATION PASS; DIFF RECHECK PENDING**

Issue: #283

This bounded slice closes the Provider capability-profile lifecycle gap exposed after a new user-managed Provider was added with an empty persisted profile. Provider creation/update/enable now materializes the profile record immediately and schedules bounded discovery asynchronously; authenticated Web runtime registration and the existing Desktop authentication confirmation re-trigger discovery without blocking Provider CRUD. A transient empty retry preserves an existing valid non-empty profile.

---

## Phase 25 Contract

### C1 — Generic Natural-Language Intake

The system SHALL accept a natural-language request without requiring a domain-specific or Project-specific prefix.

### C2 — Generic Intent Classification

The system SHALL classify requests into exactly one of:

- PROJECT
- TASK
- CHAT
- QUESTION
- AMBIGUOUS

The classifier SHALL fail closed to AMBIGUOUS when confidence or required semantic evidence is insufficient.

### C3 — Provider-backed Semantic Resolution

Provider-backed reasoning MAY classify and plan. Provider output SHALL be normalized into a deterministic internal contract before downstream admission.

Provider output SHALL NOT directly execute Actions or mutate Workspace.

### C4 — Generic Project Planning

For an admitted PROJECT request, the planner SHALL produce a provider-backed plan containing, at minimum:

- Mission objective;
- Project identity/intent;
- Architecture-level intent;
- Phase/Batch decomposition;
- TaskGraph;
- task dependencies;
- required task capabilities;
- required modality;
- bounded execution constraints;
- expected verification intent.

### C5 — Generic Domain Independence

Project admission/planning SHALL NOT depend on hard-coded recognition of:

- Flutter;
- Android Studio;
- counter apps;
- recipes;
- 3D scenes;
- any specific vendor/framework/IDE/domain.

These may appear as ordinary user-request content but SHALL not be privileged by production routing logic.

### C6 — Capability / Modality-aware Routing

Each executable Task SHALL be routable using its declared capability/modality requirements plus the existing Provider Intelligence / health / quota / availability signals.

Routing SHALL remain bounded and deterministic for identical inputs and provider state.

### C7 — Project Materialization

An admitted Project SHALL materialize the durable Project control-plane state required by existing execution authorities, including the canonical Project/Mission/TaskGraph/Phase/Batch and execution-state identity where applicable.

Materialization SHALL be idempotent for the same admitted Project identity and SHALL fail closed on conflicting identity.

### C8 — Generic TaskGraph Execution

The resulting TaskGraph SHALL enter the existing Project execution composition without a second ProjectExecutionLoop or parallel scheduler/executor.

### C9 — Canonical Mutation Boundary

Every Workspace mutation resulting from Project execution SHALL continue through:

`Semantic/Action Normalization → ActionProtocol → ActionValidator → ActionExecutor → Workspace`.

### C10 — Durable Lifecycle Continuity

Project state, TaskGraph identity, execution state and terminal evidence SHALL remain compatible with existing persistence, resume, recovery and revision boundaries.

### C11 — No Duplicate Authority

Phase 25 SHALL NOT introduce:

- a second scheduler;
- a second ProjectExecutionLoop;
- a second Task executor;
- a second Workspace mutation authority;
- a second verification engine;
- a second recovery/reconciliation engine;
- provider filesystem access;
- a parallel Project revision system.

### C12 — Real Product Acceptance

The phase SHALL be accepted only after at least one real Desktop E2E run proves that an unprefixed generic PROJECT request crosses the complete composition into a real Project workspace and reaches observable execution/verification evidence.

## Batch Plan

### Batch 25.1 — Generic Intent Resolution Contract & Admission

**Scope**

- Define immutable generic intent-resolution contract.
- Normalize provider classification output.
- Implement PROJECT/TASK/CHAT/QUESTION/AMBIGUOUS semantics.
- Define confidence/evidence/fail-closed rules.
- Preserve existing explicit Project/Mission prefixes as compatible inputs.
- Remove production dependence on domain-specific recognizers at the admission boundary.

**Boundary**

`User Request → Provider-backed Semantic Resolution → Canonical Intent`

**Must not include**

Project execution, Workspace mutation, TaskGraph execution, or new scheduler.

**Acceptance**

- All five intent classes have positive and negative tests.
- Ambiguous/low-confidence inputs fail closed.
- Provider malformed output is rejected deterministically.
- Generic requests are not classified by domain allowlists.
- Existing explicit-prefix behavior regresses cleanly.

---

### Batch 25.1 — Generic Intent Resolution Contract & Admission

**Status: CLOSED — locally validated and documentation-closed**

Batch 25.1 is closed through the combined 25.1A + 25.1B bounded slices. The canonical five-class contract is enforced on the production admission path, with fail-closed confidence/evidence semantics and no domain-specific recognizer dependency for generic Project admission.

- 25.1A validated the canonical semantic boundary.
- 25.1B validated live `TaskRunner` admission through the async boundary and preserved explicit empty evidence as fail-closed.
- Final 25.1B head: `2627c54b831547e27e00cbe06e3ad7b944298ecf`.
- Local validation: **23/23 PASS; compileall PASS; diff checks PASS; clean working tree**.
- History: `docs/history/PHASE25_BATCH25_1B_VALIDATION_2026-09-29.md`.

---

### Batch 25.2A — Provider-backed Generic Project Planning Boundary

**Status: CLOSED — LOCALLY VALIDATED**

The Batch 25.2 audit identified a real production gap: deterministic planning contracts existed, but the generic Project admission path was still backed by `DeterministicLocalIntelligenceRuntime` and its Flutter/Android Studio/counter-specific workflow recognizer. Batch 25.2A now establishes the provider-backed, versioned, fail-closed planning boundary required before the remaining Batch 25.2 production-composition work.

- Issue: #263
- Branch: `phase25-batch25-2a-provider-backed-project-planning`
- Definition: `docs/history/PHASE25_BATCH25_2A_DEFINITION_2026-09-29.md`
- Contract: `docs/backend/PHASE25_BATCH25_2A_PROVIDER_PLANNING_CONTRACT.md`
- Validation evidence: `docs/history/PHASE25_BATCH25_2A_VALIDATION_2026-09-29.md`
- Boundary: `Canonical PROJECT Intent → Provider Planning Adapter → Untrusted Plan → Deterministic Normalization/Validation → Validated Project Plan`
- Local evidence: **48/48 PASS; compileall PASS; diff checks PASS; clean working tree**
- No Workspace mutation, durable materialization, Task routing or Project execution is included.

---


### Batch 25.2B — Provider Planner Production Composition

**Status: CLOSED — LOCALLY VALIDATED**

The 25.2 reconciliation audit confirmed that Batch 25.2A establishes the provider-planning trust boundary but the production generic PROJECT path still defaults to `DeterministicLocalIntelligenceRuntime`. Batch 25.2B now wires the existing provider planner into that production composition without absorbing materialization, routing, execution, or domain-recognizer removal.

- Issue: #265
- Definition: `docs/history/PHASE25_BATCH25_2B_DEFINITION_2026-09-29.md`
- Reconciliation audit: `docs/history/PHASE25_BATCH25_2_RECONCILIATION_AUDIT_2026-09-29.md`
- Boundary: `Canonical PROJECT Intent → Canonical Planning Request → ProviderProjectPlanningAdapter → Deterministic Normalization/Validation → Validated ProjectPlan`
- Validation evidence: `docs/history/PHASE25_BATCH25_2B_VALIDATION_2026-09-29.md`
- Local evidence: **50/50 PASS; compileall PASS; diff checks PASS; clean working tree**
- Generic PROJECT production admission now uses provider-backed planning; provider failure remains fail-closed.
- Non-goals: durable materialization (25.3), routing integration (25.4), generic execution composition (25.5), recognizer removal (25.6), Desktop E2E (25.7).

---

### Batch 25.2 — Provider-backed Generic Project Planning

**Status: CLOSED — LOCALLY VALIDATED**

Batch 25.2 is closed through the combined 25.2A + 25.2B slices. Provider-backed planning is now composed into the generic natural-language PROJECT admission path. PR #264 and PR #265 are merged to `main`; 25.2A must not be treated as a separate pending merge.

**Scope**

- Define generic Project Planning contract.
- Compose Mission → Project → Architecture → Phase/Batch → TaskGraph.
- Validate DAG/dependency invariants using existing TaskGraph contracts.
- Attach task capability/modality requirements.
- Produce deterministic normalized plan objects from provider output.
- Preserve provider as reasoning/planning authority only.

**Boundary**

`Canonical PROJECT Intent → Provider Planning → Validated Project Plan`

**Acceptance**

- Generic examples across multiple unrelated domains produce valid plans.
- Invalid/malformed provider plans fail closed.
- Cycles, missing dependencies and invalid task identities are rejected.
- No Workspace mutation occurs during planning.
- No execution is triggered by planning.

---

### Batch 25.3 — Generic Project Materialization & Durable Control Plane

**Status: CLOSED — LOCALLY VALIDATED**

Issue: #266
Definition: `docs/history/PHASE25_BATCH25_3_MATERIALIZATION_DEFINITION_2026-09-29.md`
Validation: `docs/history/PHASE25_BATCH25_3_VALIDATION_2026-09-29.md`

**Scope**

- Materialize validated Project/Mission/Architecture/Phase/Batch/TaskGraph into existing Project control-plane persistence.
- Persist exact project/workspace/plan identities.
- Integrate existing execution-state persistence where applicable without creating Workspace side effects.
- Ensure idempotent admission and conflict-safe retry.
- Expose durable Project state to downstream execution.

**Boundary**

`Validated Project Plan → Existing Project Control Plane → Durable Project State`

**Acceptance**

- Fresh materialization persists all required identities.
- Exact retry is idempotent.
- Conflicting identity/version retry fails closed.
- Restart/reload reconstructs the same canonical state.
- Materialization itself has no Workspace side effect.

**Developer-machine evidence**

- focused Batch 25.3: **5/5 PASS**;
- Project lifecycle/preparation/restart-resume regressions: **36/36 PASS**;
- `python -m compileall agent tests`: PASS;
- `git diff --check`: PASS;
- `git diff main...HEAD --check`: PASS;
- working tree: clean.

---

### Batch 25.4 — Capability / Modality-aware Task Routing Integration

**Status: CLOSED — LOCALLY VALIDATED**

Issue: #269
Definition: `docs/history/PHASE25_BATCH25_4_ROUTING_DEFINITION_2026-09-29.md`
Validation: `docs/history/PHASE25_BATCH25_4_VALIDATION_2026-09-29.md`

**Scope**

- Integrate task-scoped capability and modality requirements with existing Provider Intelligence.
- Integrate health, quota/rate-limit and availability signals.
- Preserve bounded failover/cooldown semantics.
- Make routing decisions explicit and auditable.
- Ensure provider routing does not become execution authority.

**Boundary**

`Validated TaskGraph → Task Routing → Provider Assignment`

**Developer-machine evidence**

- **91/91 tests PASS** across focused Batch 25.4 routing and relevant provider/project execution regressions;
- `python -m compileall agent tests`: PASS;
- `git diff --check`: PASS;
- `git diff main...HEAD --check`: PASS;
- working tree: clean.

**Acceptance**

- Capability mismatch prevents invalid provider selection — PASS.
- Modality mismatch prevents invalid provider selection — PASS.
- unavailable/rate-limited providers leave normal routing — PASS.
- bounded failover works when a compatible provider exists — PASS.
- routing produces no duplicate Task execution — PASS.

---

### Batch 25.5 — Generic Project Execution Composition

**Status: CLOSED — LOCALLY VALIDATED**

Issue: #273
Definition: `docs/history/PHASE25_BATCH25_5_EXECUTION_COMPOSITION_DEFINITION_2026-09-29.md`
Validation: `docs/history/PHASE25_BATCH25_5_VALIDATION_2026-09-29.md`

Developer-machine evidence: **91/91 PASS; compileall PASS; diff checks PASS; clean working tree**

Implementation: `backend/agent/project/generic_project_execution_composition.py`
Focused tests: `backend/tests/test_generic_project_execution_composition.py`

**Scope**

- Connect materialized generic Project TaskGraph to the existing ProjectExecutionLoop.
- Preserve existing scheduler/recovery/replan/verification authorities.
- Ensure task execution uses existing canonical Action boundary.
- Persist terminal execution state and evidence.
- Cover restart/resume where applicable.

**Boundary**

`Durable Generic Project → Existing ProjectExecutionLoop → Existing Action Boundary → Verification`

**Acceptance**

- Generic Project TaskGraph executes through the existing loop.
- No second execution authority is instantiated.
- successful Tasks produce durable progress/evidence.
- failed/cancelled execution follows existing bounded recovery semantics.
- Workspace mutations are visible only through canonical Action execution.
- already terminal verified Tasks are not duplicated on resume.

---

### Batch 25.6 — Removal of Domain-specific Production Admission Dependencies

**Status: CLOSED — LOCALLY VALIDATED**

Issue: #275
Definition: `docs/history/PHASE25_BATCH25_6_DOMAIN_ADMISSION_DEFINITION_2026-09-29.md`
Implementation: `backend/agent/runtime/application_intent_integration.py`
Focused tests: `backend/tests/test_phase25_batch25_6_domain_admission.py`

**Scope**

- Audit production intake/orchestration for hard-coded Flutter/counter/Android Studio or other domain-specific Project recognizers.
- Remove or isolate such recognizers from generic Project admission.
- Preserve domain-specific acceptance fixtures only as ordinary content.
- Add regression tests proving domain independence.

**Boundary**

`Generic Intake → Generic Orchestration`

**Acceptance**

- No domain-specific recognizer is required for generic PROJECT admission.
- Existing domain-specific acceptance scenarios still work through generic semantics.
- Adding a new domain does not require modifying the classifier allowlist.

---

### Phase 25.7 prerequisite remediation — Definition-driven Provider Runtime

**Status: IN PROGRESS — blocks Phase 25.7 real Desktop acceptance**

Issue #279 addresses a concrete architecture gap discovered before the first real E2E run:

- `AgentContainer` must not seed vendor-specific Provider instances.
- A fresh installation must expose zero runtime Providers until the user creates one.
- Runtime adapters must be created from user-managed `ProviderDefinition` records through a vendor-neutral factory.
- Web uses the existing generic Web adapter.
- API/Local use the bounded generic HTTP adapter.
- Custom runtime is fail-closed unless a supported trusted adapter manifest is selected.
- Provider CRUD must synchronize runtime state immediately and idempotently.

Definition: `docs/history/PHASE25_7_PROVIDER_RUNTIME_PREREQUISITE_DEFINITION_2026-09-29.md`.

Phase 25.7 remains open. After this remediation is locally validated and merged, the existing Phase 25.7 Desktop acceptance contract resumes unchanged.

### Batch 25.7 — Real Desktop E2E & Product Acceptance

**Status: OPEN — READY TO START**

Issue: #277
Definition: `docs/history/PHASE25_BATCH25_7_REAL_DESKTOP_E2E_DEFINITION_2026-09-29.md`

**Scope**

- Execute a real Desktop request without `project:` or `mission:`.
- Inspect generated Project workspace.
- Inspect `.myagent` control-plane artifacts.
- Verify TaskGraph, execution state, terminal result and verification evidence.
- Verify provider routing evidence and absence of direct provider mutation.
- Record exact local evidence.

**Boundary**

`Desktop UI → Backend → Generic Intake → Planning → Materialization → Existing Execution → Workspace → Verification`

**Acceptance**

At least one real unprefixed PROJECT request MUST demonstrate:

1. Desktop submission;
2. generic PROJECT classification;
3. provider-backed Project planning;
4. durable Project materialization;
5. TaskGraph creation;
6. capability/modality-aware routing;
7. canonical ProjectExecutionLoop execution;
8. canonical Action mutation;
9. real Workspace artifact(s);
10. durable terminal execution state;
11. verification evidence;
12. no duplicate execution;
13. no direct Provider Workspace mutation.

A second unrelated domain request SHOULD be used to demonstrate domain independence.


### Batch 25.8 — Desktop Project-Orchestration UX & Lifecycle Observability

**Scope**

- Expose Mission → Project → Plan/TaskGraph → Execution → Verification → Result as the primary Project presentation model.
- Add Project-aware overview, plan/TaskGraph, execution, verification/result and activity presentation using existing canonical backend state.
- Present provider routing/session evidence as progressive disclosure.
- Add explicit loading/empty/error/offline/cancellation presentation states.
- Reuse the existing Desktop design-system foundation and adaptive/accessibility conventions.
- Use read-only presentation projections/adapters where required; no new execution or mutation authority.

**Boundary**

`Stable Backend/API Contracts → Read-only Presentation Projection → Desktop Screen Models → Design System → User Interaction`

**Acceptance**

- Project/Mission is first-class in the Desktop workflow.
- TaskGraph and lifecycle state are inspectable without UI-owned execution logic.
- Execution and verification are visibly distinct.
- Provider routing evidence is observable without becoming execution authority.
- Existing task/chat/question workflows remain usable.
- No second scheduler, executor, verifier, recovery engine or Workspace mutation path is introduced.
- Focused Flutter tests, relevant regressions, `flutter analyze`, `flutter test`, `git diff --check` and real Desktop acceptance pass locally.

`docs/history/PHASE25_BATCH25_8_DEFINITION_2026-09-28.md` is the canonical batch definition and `docs/desktop/PHASE25_BATCH25_8_PROJECT_ORCHESTRATION_UX_CONTRACT.md` is the presentation contract.

## Final Phase Acceptance

Phase 25 is CLOSED only when all of the following are true:

- Batches 25.1–25.8 are individually closed with local evidence.
- Generic intent resolution is proven for PROJECT/TASK/CHAT/QUESTION/AMBIGUOUS.
- Generic Project planning is provider-backed and domain-independent.
- Project state is durably materialized.
- capability/modality routing is integrated with existing Provider Intelligence.
- generic TaskGraph execution uses the existing ProjectExecutionLoop.
- Workspace mutation remains exclusively canonical.
- verification/recovery/revision authorities remain unchanged.
- no duplicate scheduler/executor/mutation/verifier/recovery authority exists.
- real Desktop E2E passes for an unprefixed PROJECT request.
- repository documentation is synchronized with actual implementation and validation.
- final acceptance evidence is recorded in `docs/history/`.
- Phase 25 changes are merged to `main`.

## Explicit Non-Goals

- Rewriting ProjectExecutionLoop.
- Creating a new scheduler.
- Creating a new Task executor.
- Replacing ActionProtocol/ActionValidator/ActionExecutor.
- Replacing VerificationEngine.
- Replacing Project Revision Control Plane.
- Giving Provider direct filesystem access.
- Introducing arbitrary exactly-once semantics.
- Building a vendor-specific classifier.
- Making Flutter/Android Studio the architecture.
- Reopening or blindly merging PR #230.

## Source Evidence

PR #230 is treated as historical implementation evidence only. Its branch is not the Phase 25 base and SHALL NOT be merged blindly because it predates the current `main` architecture and is materially behind current main.



### Batch 25.7.x — Evidence-Based Provider Capability Discovery & Routing Readiness

**Status: CLOSED — REAL DESKTOP CAPABILITY DISCOVERY ACCEPTED**

Batch 25.7.x is a bounded prerequisite slice for the real Desktop acceptance of Batch 25.7. It closes the gap between dynamic Provider registration and the existing evidence-based capability/routing architecture.

- Definition: `docs/history/PHASE25_BATCH25_7X_CAPABILITY_DISCOVERY_DEFINITION_2026-09-30.md`
- Contract: `docs/backend/PHASE25_BATCH25_7X_CAPABILITY_DISCOVERY_CONTRACT.md`
- Boundary: Provider Registration → Capability Discovery → CapabilityEvidence → CapabilityProfileBuilder → persisted profile → existing TaskRouter.
- Discovery sources: provider-native metadata/self-description, trusted official provider metadata, bounded controlled runtime probe.
- No manual capability entry is required for routing readiness.
- Provider definition capabilities are supplemental metadata, not unconditional runtime truth.
- Unknown/no-trusted-evidence providers fail closed for capability-constrained routing.
- No new scheduler, router, executor, verifier, recovery engine or Workspace mutation authority.
- AC-3 trusted official metadata adapter is implemented and locally validated.
- Local evidence: **51/51 PASS**; compileall PASS; diff checks PASS.
- Provider-definition API discovery composition regression fixed at `ccefe8166ddf9eae821c39e9d0a8172af90c2014` and covered by the green suite.
- Batch 25.7 real Desktop acceptance remains OPEN and is not satisfied by AC-3 alone.

Real Desktop acceptance evidence is recorded in `docs/history/PHASE25_BATCH25_7X_REAL_DESKTOP_CAPABILITY_DISCOVERY_VALIDATION_2026-10-01.md`.

- Local Desktop validation: **192/192 PASS; flutter analyze PASS; diff checks PASS**.
- Real Claude macOS E2E: **PASS**.
- Generic semantic submit control selected without provider-specific selectors.
- Persisted capability profile: **14 evidence records / 14 capabilities**.

This closes the bounded 25.7.x capability-discovery prerequisite. The separate Issue #277 full Project E2E acceptance remains open; Phase 26 is reserved/pre-registered but remains non-active until Phase 25 is fully closed and merged to main.
