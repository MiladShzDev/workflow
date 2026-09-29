## Batch 23.6.10 — Production Revised Execution Rehydration & Resume — DEFINED

The post-23.6.9 production audit identifies a bounded restart gap: the durable revised execution state and canonical loop are revision-aware, but the production application boundary still reconstructs its execution model from the original five-task caller plan. It therefore does not yet provide a production process-recreation seam that rehydrates the active revised TaskGraph/model and executable binding from durable revised state.

Required path:
`persisted revised execution state + active revision → production rehydration → revised executable binding → existing ProjectExecutionLoop`

Required invariants:
- durable revised state remains the source of truth;
- exact active `plan_revision_id` is required for revised restart/resume;
- stale parent plan/model cannot replace the active revised graph;
- preserved verified work is not re-executed;
- revised `ACTION_EXECUTION` binding remains on the existing Action boundary;
- rehydration failure is fail-closed and does not mutate durable revision identity.

Definition: `docs/history/PHASE23_BATCH23_6_10_PRODUCTION_REVISED_EXECUTION_REHYDRATION_RESUME_DEFINITION_2026-09-26.md`.

Status: **DEFINED — implementation pending local validation**.

---

## Batch 23.6.8 Definition — Production Replan Composition & Canonical Loop Wiring

The fresh audit after Batch 23.6.7 identifies the next bounded architectural gap as production composition of the existing replan authorities.

The concrete production composition must consume the canonical `TaskReplanRequest`, delegate exactly once to the existing planner and revision-admission/reconciliation authorities, durably activate the revised execution state through the existing materializer/context boundary, and return control to the existing `ProjectExecutionLoop`.

No new planner, scheduler, executor, verifier, recovery engine or execution loop may be introduced.

Definition: `docs/history/PHASE23_BATCH23_6_8_PRODUCTION_REPLAN_COMPOSITION_CANONICAL_LOOP_WIRING_DEFINITION_2026-09-26.md`.

Status: **CLOSED — implementation and local acceptance validated**.

## Batch 23.6.8 Implementation Closure

The production replan composition is now wired through the existing authority graph without introducing a second execution authority. The concrete composition consumes `TaskReplanRequest`, delegates to the existing planner/admission/reconciliation authorities, materializes and activates revised execution state, persists it before continuation, and returns control to the canonical `ProjectExecutionLoop`.

The durable execution-state persistence boundary now round-trips the complete active-revision lineage required to reconstruct the immutable `ProjectPlanRevision` after process recreation while preserving genuine legacy initial payload compatibility. Malformed revised identity remains fail-closed.

Local acceptance: **40/40 focused PASS; 55/55 regression PASS; compileall PASS; diff-check PASS; clean working tree**.

History: `docs/history/PHASE23_BATCH23_6_8_PRODUCTION_REPLAN_COMPOSITION_CANONICAL_LOOP_WIRING_IMPLEMENTATION_2026-09-26.md`.

Status: **PASS — Batch 23.6.8 closed. Phase 23.6 remains active.**


---

## Batch 23.6.9 Implementation Closure — Production Revised-Task Execution Binding

Batch 23.6.9 closes the production execution-binding gap for tasks introduced or invalidated by a durable revision.

The existing `ProjectExecutableOperationBinding` now carries an explicit canonical `ActionRequest` for `ACTION_EXECUTION` operations. `ExistingOperationBindingComposer` and the production application boundary resolve and normalize revised-task Action requests through the existing Action protocol. Missing or invalid bindings fail closed before a revised task can be reported as completed.

The production verifier derives `ACTION_EXECUTION` evidence from the actual `ActionResult.success` result. Failure-atomic acceptance proves that an unsupported revised binding does not corrupt the parent durable state, and restart/resume acceptance reconstructs the same executable binding from persisted revised execution state.

Required path remains:

`Revised TaskGraph → ProjectExecutableOperationBinding → existing ActionExecutor → registered Action → existing verification/recovery → ProjectExecutionLoop`

Local acceptance:
- **50/50 focused PASS**
- **68/68 regression PASS**
- compileall PASS
- diff-check PASS
- clean working tree

Definition: `docs/history/PHASE23_BATCH23_6_9_PRODUCTION_REVISED_TASK_EXECUTION_BINDING_DEFINITION_2026-09-26.md`.
Implementation: `docs/history/PHASE23_BATCH23_6_9_PRODUCTION_REVISED_TASK_EXECUTION_BINDING_IMPLEMENTATION_2026-09-26.md`.

Status: **PASS — Batch 23.6.9 closed. Phase 23.6 remains active.**


# Phase 23.6 — Durable Replan & Revisable Project Execution Contract

## Scope

Batch 23.6 closes the remaining architectural gap between the existing bounded **replan intent** and an actual durable, resumable, revisable project execution lifecycle.

Phase 23.1–23.5 established durable preparation, lifecycle checkpoints, restart/resume composition, durable execution-state integration and canonical paused-loop resume. The repository still does not have a bounded authority that can consume a `TaskReplanRequest`, produce a validated new project-plan revision, reconcile that revision with durable execution state, and continue execution without corrupting completed evidence or creating a second planner/execution authority.

## Repository Evidence

Current repository truth establishes:

- `RecoveryIntegrationBoundary` emits `TaskReplanRequest` as a bounded **intent** and explicitly does not execute it.
- `VerificationDiagnosisRecoveryLoop` can return `REPLAN`, but it remains a decision boundary.
- `ProjectExecutionLoop._recover_or_stop()` currently treats non-`RETRY` recovery outcomes as terminal failure/blocking; a `REPLAN` decision is therefore not yet executed by the canonical loop.
- `ProjectPlan` and `ProjectExecutionModel` are immutable plan/model contracts.
- `ProjectExecutionState` persists a fixed `plan_id` and exact task coverage but has no plan-revision identity or durable revision lineage.
- `TaskGraph` is immutable and validates identity, dependencies, acyclicity and bounded task count.
- `ReplanPolicy` exists, but its default is `max_attempts=0` and `max_task_additions=0`; no production replan executor is currently composed.
- Existing Phase 23 resume semantics require exact project/workspace/plan/task identity and fail closed on mismatches.

These facts define the gap; this batch must not reinterpret an emitted replan request as if it were already an implemented replan engine.

## Problem

The lifecycle can currently:

`execute → verify → diagnose → emit REPLAN intent → terminal failure`

but cannot yet:

`diagnose → durable replan request → validated new plan revision → reconcile durable execution state → resume canonical execution`

Without this boundary, the **Revisable** half of Phase 23 remains incomplete.

## Decision

Introduce one bounded **Project Execution Revision / Replan Composition Boundary** that:

1. consumes only an explicit canonical `TaskReplanRequest`;
2. delegates plan generation to the existing planner/intelligence authority rather than creating a second planner;
3. creates an immutable, identity-bound plan revision;
4. validates the new TaskGraph before admission;
5. reconciles old and new task coverage explicitly;
6. preserves completed and verified evidence unless an explicit revision invalidation rule says that evidence is no longer applicable;
7. invalidates only the affected unfinished/invalidated task state;
8. durably records revision lineage and replan budget consumption;
9. returns the project to the existing canonical `ProjectExecutionLoop` for routing, execution, verification and recovery;
10. remains bounded by the existing replan policy and never performs provider/process/Action execution itself.

## Required Revision Identity

Every admitted revision must preserve:

- mission_id;
- project_id;
- workspace_id;
- execution lineage;
- previous plan identity;
- new plan identity;
- replan attempt;
- triggering task_id;
- triggering request_id.

A revision must be immutable after admission. The prior plan remains historical evidence; it must not be overwritten in place.

## Task Reconciliation Contract

Reconciliation must be deterministic and fail closed.

The implementation must classify every old/new task relation explicitly, including:

- unchanged task;
- modified task;
- removed task;
- newly added task;
- dependency-changed task.

No task may silently change identity or meaning.

Rules:

- completed + verified tasks remain admitted when their identity and acceptance semantics remain valid;
- a completed task may be invalidated only by an explicit, deterministic revision-impact rule;
- invalidated completed evidence must never remain marked VERIFIED;
- new tasks start from the canonical nonterminal state;
- removed tasks must not remain executable or active;
- dependency changes must be revalidated against the complete new TaskGraph;
- the resulting task coverage must be persisted before execution continues.

## Repository-Grounded Task Reconciliation Key

For the current repository contract, a task's semantic identity is its immutable `Task.id` together with the project/mission scope. The fields that define the task meaning for deterministic reconciliation are:

- `id`
- `mission_id`
- `project_id`
- `title`
- `description`
- `acceptance_criteria`
- `depends_on`

The current `Task.status` is execution state and is therefore **not** part of the semantic task fingerprint.

For reconciliation:

- **UNCHANGED**: same task id and identical semantic fingerprint, including dependencies.
- **MODIFIED**: same task id but at least one non-dependency semantic field changed.
- **DEPENDENCY_CHANGED**: same task id and all non-dependency semantic fields unchanged, but `depends_on` changed.
- **REMOVED**: old task id absent from the candidate graph.
- **ADDED**: candidate task id absent from the old graph.

Classification must be mutually exclusive and deterministic. A dependency change must not also be reported as MODIFIED.

The current `TaskGraph` contract independently validates mission/project scope, unique task IDs, dependency references, dependency limits and acyclicity. Reconciliation must rely on that canonical validation rather than duplicating graph-validity rules.

## Batch 23.6.2 Implementation — Deterministic TaskGraph Reconciliation

The first implementation slice introduces one pure `TaskGraphRevisionReconciliationBoundary` with:

- immutable `TaskSemanticFingerprint` over the repository-defined semantic fields;
- mutually exclusive deterministic `UNCHANGED`, `MODIFIED`, `DEPENDENCY_CHANGED`, `REMOVED` and `ADDED` classification;
- explicit evidence-preservation eligibility for unchanged tasks only;
- explicit evidence-invalidation eligibility for modified/dependency-changed tasks;
- no execution-state mutation, planner invocation, scheduler behavior or workspace mutation;
- mission/project identity preservation and delegation of graph validity to the existing `TaskGraph` constructor.

The boundary is intentionally narrower than the complete Phase 23.6 acceptance path. Durable revised execution-state materialization, planner composition, replan-budget consumption and canonical-loop integration remain pending later 23.6 batches.

## Durable State Ordering

The required order is:

`existing durable execution state`
→ `validated replan intent`
→ `validated new immutable plan revision`
→ `deterministic task reconciliation`
→ `durable revised execution state`
→ `canonical ProjectExecutionLoop`
→ `existing routing/execution/verification/recovery`

A revision persistence failure must prevent resumed execution against the uncommitted revision.

This batch does **not** claim a cross-file transaction between all existing stores. It must instead fail closed at each required persistence boundary.

## Plan / Model Authority

The revision boundary may adapt the existing planning contract, but it must not introduce:

- a second planner;
- a second TaskGraph authority;
- a second scheduler;
- a second execution loop;
- a second verification engine;
- a second recovery engine;
- provider selection;
- Action execution;
- Workspace mutation.

The canonical planner remains responsible for plan generation. The revision boundary is responsible only for admission, validation, reconciliation and durable lineage.

## Resume Interaction

A revision is not itself execution.

After a revision is durably admitted, the canonical ProjectExecutionLoop remains the sole orchestration authority. The next runnable task must be derived from the **new canonical TaskGraph plus reconciled durable state**, never from checkpoint step indexes or stale task ordering.

Existing Phase 23 resume invariants remain in force:

- explicit task identity;
- exact project/workspace/plan identity;
- no inference from checkpoint metadata;
- bounded execution through existing authorities;
- cancellation remains PAUSED;
- successful execution returns through existing verification/recovery/terminal admission.

## Replan Budget

The existing `ReplanPolicy` and durable replan counters remain the budget authority.

No revision may be admitted when the configured replan budget is exhausted.

A successful revision must consume exactly one bounded replan attempt and persist that consumption before resumed execution.

Recovery budget is generation-local: successful durable activation of a new revision resets `recovery_attempts` to zero before canonical execution resumes. The monotonic `replan_attempts` counter is preserved, so revision admission remains globally bounded while each active revision receives its own bounded retry/recovery window. This reset is performed only after the new revision is validated and durably materialized; it does not erase historical recovery events.

## Failure Semantics

The boundary must fail closed for:

- invalid or missing replan intent;
- mission/project/workspace identity mismatch;
- unknown triggering task;
- stale plan identity;
- malformed planner output;
- duplicate or mutated task identities;
- dependency cycles;
- task-count or dependency-limit violations;
- invalid revision lineage;
- ambiguous old/new task reconciliation;
- persistence failure.

A failed replan must never claim the new plan was admitted and must never leave an execution state that falsely claims the revised plan is active.

## Acceptance Path

The minimum architectural acceptance path is:

`RUNNING task`
→ `verification failure`
→ `Diagnosis`
→ `REPLAN decision`
→ explicit `TaskReplanRequest`
→ existing planner produces candidate revision
→ revision validation
→ deterministic old/new TaskGraph reconciliation
→ durable revision + execution-state update
→ canonical next-task admission
→ existing routing
→ existing bounded execution
→ existing verification
→ existing recovery/terminal admission.

Acceptance must also prove:

- unchanged completed+verified tasks are not re-executed;
- invalidated evidence is removed from verified admission;
- new tasks are executable through the existing loop;
- removed tasks are never dispatched;
- dependency changes are validated;
- replan budget is durable and bounded;
- restart/resume after revision uses the revised plan;
- stale old-plan resume fails closed;
- no second execution/planner authority is introduced.

## Explicit Non-Goals

- step-level process checkpointing;
- byte/offset process continuation;
- stdout/stderr reconstruction;
- automatic filesystem rollback;
- artifact reconciliation beyond the existing verification contracts;
- provider failover;
- concurrent replanning;
- multi-task concurrent resume;
- replacing the existing planner;
- introducing a new verification engine;
- introducing a new scheduler;
- introducing a new recovery engine;
- Desktop UI;
- `/api/v1/task` changes unless a later bounded composition requires them;
- cross-file distributed transactions;
- GitHub Actions as acceptance evidence.

## Authority Boundary

`Recovery/Diagnosis → TaskReplanRequest → Revision Admission → ProjectExecutionLoop`

The revision boundary owns **revision admission and durable reconciliation only**.

The planner owns plan generation.

`ProjectExecutionLoop` owns orchestration.

Existing routing owns provider/task routing.

Existing lifecycle/Action/Process authorities own bounded execution.

Existing verification/recovery authorities remain responsible for verification and subsequent recovery decisions.

No second authority may be introduced.


## Batch 23.6.3 Implementation — Planner Candidate Revision Admission

The active branch now contains `ProjectReplanAdmissionBoundary` at
`backend/agent/domain/project_replan_admission.py`.

The boundary is intentionally composition-only:

- consumes only `TaskReplanRequest`;
- binds request mission/project/task/attempt to the active `ProjectExecutionState` and current `ProjectPlan`;
- requires the durable execution revision and execution-lineage identities to match the supplied parent revision;
- delegates candidate generation once through the existing `SemanticPlanner` / `SemanticPlannerBoundary`;
- validates candidate task additions and replan budget through the existing `BoundedReplanValidator`;
- materializes the candidate through the existing `ProjectPlanBuilder`;
- creates `ProjectPlanRevision.replan(...)` with triggering task/request identity;
- invokes the existing deterministic `TaskGraphRevisionReconciliationBoundary`;
- performs no durable state mutation and no task/provider/process execution.

Focused regression coverage is in
`backend/tests/test_project_replan_admission.py`.

Local developer-machine validation is the remaining acceptance gate for Batch 23.6.3.


## Batch 23.6.4 Implementation Closure

Batch 23.6.4 implements durable revised execution-state activation and canonical loop re-entry within the authority boundary defined above. The implementation materializes the admitted revision and reconciliation result, preserves execution lineage, activates the new plan/revision identity, applies deterministic task-state/evidence semantics, validates the revised execution context, persists revised state before continued execution, and hands control back to the existing ProjectExecutionLoop.

Local acceptance evidence: **53/53 directly reported tests PASS; compileall PASS; diff-check PASS; clean working tree**.

History: `docs/history/PHASE23_BATCH23_6_4_DURABLE_REVISED_EXECUTION_STATE_ACTIVATION_IMPLEMENTATION_2026-09-26.md`.


## Batch 23.6.5 Implementation Closure — Restart/Resume & Revision Identity Hardening

Batch 23.6.5 closes the restart/resume acceptance boundary for durably activated revised execution state.

The canonical ProjectExecutionLoop now requires the exact active plan_revision_id when replan_attempts > 0. Revised restart/resume therefore fails closed for missing revision identity, stale or incorrect revision identity, and an old plan bound against the persisted revised state.

Fresh initial execution remains backward-compatible when no replan has occurred.

Revised PAUSED resume also requires the exact active revision identity together with the existing canonical resume_task_id binding.

Process-recreation regression coverage proves that restart/resume consumes the persisted revised state, preserves execution lineage, does not re-execute preserved COMPLETED + VERIFIED work, and rejects stale/missing revision identity before executor/verifier invocation.

Local acceptance evidence: **58/58 directly reported tests PASS; compileall PASS; diff-check PASS; clean working tree in the supplied validation output**.

History: docs/history/PHASE23_BATCH23_6_5_DURABLE_REVISED_EXECUTION_RESTART_RESUME_IMPLEMENTATION_2026-09-26.md.

No second planner, scheduler, executor, verifier, recovery engine or execution loop was introduced.
## Batch 23.6.6 Implementation Closure — Durable Revised Execution-State Schema & Legacy Identity Hardening

Batch 23.6.6 closes the persistence/schema gap identified by the post-23.6.5 audit.

Revised persisted execution state now requires explicit non-empty `plan_revision_id` and `execution_lineage_id` whenever `replan_attempts > 0`. Missing, null or malformed revised identity fails closed before `ProjectExecutionState` construction can synthesize identity. Legacy initial payloads with `replan_attempts == 0` remain backward-compatible.

The implementation also rejects boolean `replan_attempts`, preserves existing persistence protections, and removes the bounded duplicate decorator/documentation hygiene issues.

Local acceptance evidence: **32/32 focused tests PASS; 47/47 regression tests PASS; compileall PASS; diff-check PASS; final working tree clean**.

History: `docs/history/PHASE23_BATCH23_6_6_DURABLE_REVISED_EXECUTION_STATE_SCHEMA_IMPLEMENTATION_2026-09-26.md`.

No second planner, scheduler, executor, verifier, recovery engine or execution loop was introduced.

## Batch 23.6.7 Implementation Closure — Domain Revised-Execution Identity Invariant Hardening

Batch 23.6.7 closes the remaining domain-model consistency gap identified after the persistence/schema hardening of Batch 23.6.6.

When replan_attempts > 0, ProjectExecutionState now requires explicit non-empty plan_revision_id and execution_lineage_id and never synthesizes revised identity. Legacy initial state with replan_attempts == 0 remains backward-compatible.

ProjectExecutionState.matches_model() now requires an explicit requested revision for revised state and rejects omitted or stale revision identity while preserving initial-state compatibility.

Local acceptance evidence: **37/37 focused tests PASS; 52/52 regression tests PASS; compileall PASS; diff-check PASS; final working tree clean**.

History: docs/history/PHASE23_BATCH23_6_7_DOMAIN_REVISED_EXECUTION_IDENTITY_INVARIANT_IMPLEMENTATION_2026-09-26.md.

No second planner, scheduler, executor, verifier, recovery engine, persistence protocol or restart/resume authority was introduced.


## Batch 23.6.10 — Production Revised Execution Rehydration Closure

Batch 23.6.10 establishes the production restart/resume continuation required by this contract. When a revised execution is active, the durable execution-state artifact is authoritative for the active revision and revised executable context. Production rehydration must restore the persisted revised model and operation binding, including explicit ActionRequest data for ACTION_EXECUTION operations, and must not silently substitute the original parent five-task model.

Fresh initial execution remains backward-compatible with the existing five-task production operation mapping. Revised execution continues through the existing ProjectExecutionLoop and Action execution authorities; no second orchestration or execution authority is introduced.

Local acceptance for Batch 23.6.10: 8/8 focused tests, 38/38 restart/replan regression tests, 41/41 production/routing/Action regression tests, compileall PASS, diff-check PASS and clean working tree.
