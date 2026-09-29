> Historical evidence preserved from `phase25-generic-autonomous-project-orchestration`. This artifact is retained for auditability and does not override the current R1 contracts or implementation.

# Phase 25 — Batch 25.7 — Real Desktop E2E & Product Acceptance

## Status

**IMPLEMENTATION IN PROGRESS**

## 1. Purpose

Batch 25.7 is the final Phase 25 product-acceptance batch. It must prove the complete generic Project path from a real Desktop natural-language request, without `project:` or `mission:` prefixes, through the provider-backed generic Project control plane and the already-existing canonical execution lifecycle.

This batch is an acceptance/evidence slice first. It MUST NOT introduce a second scheduler, Project execution loop, Task executor, Workspace mutation boundary, verification engine, recovery engine or revision system.

## 2. Repository / Contract Inspection

Verified current production boundaries:

```
Desktop AgentShell
  → TaskService
  → POST /api/v1/task
  → TaskRunner / existing application composition
  → Generic Intent Resolution
  → Provider-backed Generic Project Planning
  → Generic Project Materialization
  → Capability / Modality-aware Routing
  → GenericProjectExecutionComposition
  → ProjectExecutionApplicationBoundary
  → ProjectExecutionLoop
  → ActionProtocol / ActionValidator / ActionExecutor
  → Workspace
  → Verification / durable execution state
```

Relevant repository seams:

- Desktop request submission: `desktop/lib/main.dart` and `desktop/lib/services/task_service.dart`.
- Backend request admission: `backend/api/task.py`.
- Generic intent: `backend/agent/domain/generic_intent.py`.
- Generic planning: `backend/agent/domain/generic_project_plan.py`.
- Generic materialization/control plane: `backend/agent/domain/generic_project_materialization.py`.
- Capability/modality routing: `backend/agent/domain/generic_project_task_routing.py`.
- Generic execution composition: `backend/agent/runtime/generic_project_execution_composition.py`.
- Production execution boundary: `backend/agent/runtime/project_execution_application.py`.
- Explicit legacy domain adapter: `backend/agent/runtime/project_execution_legacy_compatibility.py`.

## 3. Canonical Acceptance Request

The primary acceptance request SHALL:

1. be entered through the real Desktop UI;
2. contain no `project:` prefix;
3. contain no `mission:` prefix;
4. describe a generic software Project;
5. require at least one observable Workspace artifact;
6. be unrelated to Flutter, Android Studio or the legacy `counter` workflow.

The request text itself must be recorded verbatim in the final acceptance evidence.

A second unrelated generic domain request SHOULD be executed if the first acceptance does not sufficiently demonstrate domain independence.

## 4. Acceptance Criteria

### AC-25.7.1 — Real Desktop Submission

The request originates from the actual Desktop UI and reaches the backend through the production request path.

### AC-25.7.2 — Generic Intent

The request is admitted as `PROJECT` without a domain-specific prefix.

### AC-25.7.3 — Provider-backed Planning

A provider-backed generic Project plan is produced and normalized through the Phase 25 planning contract.

### AC-25.7.4 — Durable Materialization

A durable Project, Mission, ProjectPlan, TaskGraph and initial execution state are materialized through canonical persistence/control-plane seams.

### AC-25.7.5 — Capability / Modality Routing

Task routing evidence shows required capability/modality requirements and compatible provider selection through the existing routing authorities.

### AC-25.7.6 — Canonical Project Execution

The Project reaches the existing `ProjectExecutionLoop`; no parallel execution loop is involved.

### AC-25.7.7 — Canonical Workspace Mutation

The observable artifact is created through `ActionProtocol → ActionValidator → ActionExecutor → Workspace`.

### AC-25.7.8 — Durable Terminal Evidence

Project/task execution state reaches a terminal state and the corresponding durable evidence is observable.

### AC-25.7.9 — Verification Evidence

Verification evidence is present and bound to the actual Project Workspace / execution state.

### AC-25.7.10 — No Duplicate Execution

The evidence shows exactly one accepted terminal execution for the submitted request and no duplicate Task execution.

### AC-25.7.11 — Provider Mutation Isolation

Provider execution/planning does not directly mutate the Workspace.

### AC-25.7.12 — Domain Independence

The accepted request succeeds without requiring Flutter, Android Studio or the legacy `counter` adapter.

## 5. Required Evidence

For the final acceptance record capture:

- exact Desktop request text;
- request ID;
- intent resolution;
- provider planning evidence;
- Project ID / workspace ID;
- Mission ID;
- ProjectPlan ID;
- TaskGraph task IDs and dependencies;
- capability/modality routing evidence;
- ProjectExecutionLoop execution evidence;
- operation binding / Action kind;
- Workspace path;
- created artifact path and exact content/hash where applicable;
- durable execution terminal state;
- verification status/evidence;
- absence of duplicate execution;
- provider/direct-filesystem mutation boundary evidence;
- screenshots or equivalent Desktop evidence where useful;
- exact commands used to inspect backend durable state;
- final local validation output.

## 6. Manual Execution Procedure

### Phase A — Environment

Start the backend and Desktop using the repository's existing development procedure. Do not change unrelated local working-tree files.

### Phase B — Submit

Use the actual Desktop input surface and submit the unprefixed generic Project request.

### Phase C — Observe

Record the returned request ID and observe the Desktop execution status until terminal.

### Phase D — Inspect

Using the existing backend/status and Workspace inspection paths, verify:

- request record;
- Project identity;
- Mission / ProjectPlan / TaskGraph;
- routing requirements;
- execution state;
- operation binding;
- Workspace artifact;
- verification evidence.

### Phase E — Reconciliation

Cross-check the Desktop-observed terminal state against the durable backend state and actual Workspace contents.

### Phase F — Regression

Run the required local acceptance/regression suite after the real Desktop execution. The final command set and result must be recorded in `docs/history/VALIDATION_LOG.md`.

## 7. Non-goals

- No new Desktop architecture.
- No new backend endpoint solely for acceptance.
- No new scheduler.
- No new execution loop.
- No provider filesystem access.
- No replacement of ActionProtocol/ActionValidator/ActionExecutor.
- No replacement of ProjectExecutionLoop.
- No new verification/recovery/revision authority.
- No hard-coded domain-specific acceptance adapter in the generic path.

## 8. Closure Rule

Batch 25.7 is CLOSED only when:

1. AC-25.7.1 through AC-25.7.12 have concrete evidence;
2. the real Desktop request is unprefixed and generic;
3. the request reaches provider-backed generic planning and durable Project materialization;
4. routing and canonical ProjectExecutionLoop execution are evidenced;
5. a real Workspace artifact and verification evidence are observed;
6. duplicate execution is ruled out;
7. provider direct mutation is ruled out;
8. required local validation passes;
9. Validation Log, Changelog, roadmap, Project Context and this history are synchronized;
10. a real validated commit SHA is recorded.

## 9. Current State

Batch 25.6 is CLOSED — PASS.

Batch 25.7 is now **IMPLEMENTATION IN PROGRESS**.

Production generic intake composition has been added at `backend/agent/runtime/generic_project_orchestration.py` and wired through `TaskRunner`, `backend/api/task.py` and `core.agent_container`. A regression test covers the TaskRunner composition seam.

This does **not** constitute Desktop E2E acceptance. The real Desktop request, provider-backed plan, durable Project materialization, Workspace artifact, verification evidence and final local validation are still required.

**Next action:** perform the real Desktop E2E acceptance using the production request path and record concrete evidence before making any closure claim.

## 10.1 Implementation Checkpoint — 2026-09-28

Implemented production composition for unprefixed generic PROJECT requests:

- `GenericIntentResolver` performs generic PROJECT admission.
- `ProviderBackedGenericProjectPlanner` produces the validated domain-neutral plan.
- `GenericProjectControlPlane` performs durable Project materialization through existing ProjectManager / Workspace / bootstrap authorities.
- `ProviderBackedGenericProjectActionResolver` translates each planned executable Task into one canonical `ActionRequest` through the existing semantic ActionMapper + ActionProtocol boundary; it does not execute actions.
- `GenericProjectExecutionComposer` delegates execution to the existing `ProjectExecutionApplicationBoundary` and therefore the existing `ProjectExecutionLoop`.
- Production request path wiring: `backend/api/task.py` → `TaskRunner` → generic Project orchestration.
- Non-PROJECT requests remain available to the existing request/intent paths.

**Important:** local validation and real Desktop E2E evidence are still pending. Batch 25.7 MUST NOT be marked CLOSED until AC-25.7.1 through AC-25.7.12 are evidenced.

## 10.2 Execution-binding correction — 2026-09-28

The first real Desktop E2E reached provider-backed intent and planning but failed before Workspace execution because the provider plan represented planning/verification stages as Tasks without executable Action semantics. The generic execution composition had attempted to resolve every Task independently from its description, which could not preserve the original request's concrete operation parameters and incorrectly treated non-executable planning/verification work as executable Tasks.

The correction makes executable operation intent an explicit, untrusted field of each planned Task. The planning boundary validates that field through ActionProtocol without executing it; the execution composition then binds the validated canonical operation to the corresponding Task. The planning prompt explicitly requires executable Tasks only and keeps verification in verification_intent, preserving the existing VerificationEngine as verification authority.

This correction does not add a scheduler, execution loop, executor, Workspace mutation authority, or verification engine. Real Desktop E2E remains pending until local validation and an end-to-end successful artifact-producing execution are observed.

## 10.3 Runtime capability-catalog correction — 2026-09-28

The latest real Desktop attempt reached provider-backed intent and planning but produced Task requirements (`file_creation`, `workspace`) that had no eligible runtime Provider profile. The failure occurred at capability/modality routing before Action execution, so no Workspace artifact was created.

The correction introduces a bounded runtime planning capability catalog. Connected Provider capabilities are exposed to the planning prompt, the current production execution profile's supported modality is exposed as runtime metadata, and validated Task requirements are rejected when they fall outside that catalog. This preserves the existing capability-aware router rather than adding a routing fallback or domain-specific mapping.

Real Desktop E2E remains pending until the branch passes local validation and the canonical acceptance request produces the Workspace artifact with durable execution and verification evidence.
