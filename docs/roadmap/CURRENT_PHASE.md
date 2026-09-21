# Current Phase — Phase 19

**Status:** Phase 18 is formally closed at Batch 33. Phase 19 is now the active product/UI workstream. The Phase 19 scope is defined by `docs/roadmap/PHASE19_UI_UX.md` and Issue #75.

## Phase 19 — Product UI/UX Design System and Visual Excellence

### Approved architectural boundary

`Stable Backend/API Contracts → Desktop Presentation → Design System / App Shell / Screen Models → User Interaction`

The UI does not own provider authority, Workspace mutation, Action execution, routing, verification/recovery semantics, persistence or backend orchestration.

### Batch 1 — UX Audit + Information Architecture

Status: **Completed.**

- Desktop UX and current presentation surfaces audited.
- Mission / Project / TaskGraph / Task / Execution / Workspace / Provider / Result information architecture defined.
- Prioritized presentation gaps recorded.
- Focused contemporary agent/developer-tool/macOS UX research completed.
- No backend execution semantics or authority changed.

Artifact: `docs/desktop/PHASE19_BATCH1_UX_AUDIT.md`.

History: `docs/history/PHASE19_BATCH1_UX_AUDIT_2026-09-21.md`.

### Batch 2 — Design System Foundation

Status: **Completed.**

- Design tokens, typography, spacing/grid, semantic colors, surfaces, radii/elevation, shared control/feedback states and theme foundation implemented.
- Reusable Flutter presentation primitives and lifecycle vocabulary were introduced without changing backend execution semantics.
- Native macOS minimum window sizing and narrow-width shell behavior were validated.
- No provider authority, Workspace mutation, Action execution, routing, verification/recovery, persistence or backend orchestration authority moved into the UI.

Merge: PR #179, squash-merged at e8467ca91de5c2dd096ab5196cecebdc9acb701a.

History: docs/history/PHASE19_BATCH2_DESIGN_SYSTEM_2026-09-21.md.

### Next batch

**Batch 3 — Application Shell + Core Workflow UX**

Build the product-level application shell and core workflow presentation on top of the Batch 2 design-system foundation, while preserving the approved architectural boundary and existing backend/API contracts.

---

## Phase 18 — Batch 33: Negative-Path Application E2E Acceptance — Completed

Batch 33 closes the negative-path acceptance gap after Batch 32's integrated happy path. The acceptance exercises provider failure, blocked routing and recoverable verification through the real application/runtime/domain composition and verifies that none can produce false artifact or completion success.

Implemented:
- `test_failed_provider_execution_never_reaches_completion`
- `test_blocked_routing_never_reaches_completion`
- `test_recoverable_verification_does_not_false_complete`
- Mission E2E short-circuit for stopped TaskGraph execution.
- Project E2E short-circuit when Mission E2E completion admission is absent.

Validation:
- **34/34 PASS**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**
- PR #175 squash-merged at `ae23386291cab65953dfdd7b8d67cb14c491cc70`
- History: `docs/history/PHASE18_BATCH33_NEGATIVE_PATH_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`

Status: **Phase 18 formally CLOSED. Batch 33 was the final defined implementation/acceptance batch.**

Current state: **Phase 18 is complete and closed.** The Phase 18 roadmap terminates here; no Batch 34 is defined.

Closure record: `docs/history/PHASE18_CLOSURE_2026-09-21.md`.

Any future continuation requires a new bounded roadmap/architecture definition after fresh repository/code/contract inspection.

## Phase 18 — Batch 32: Integrated Application E2E Acceptance — Completed

Batch 32 closes the integrated application acceptance gap by exercising the canonical Software Factory application submission path through the existing runtime/domain E2E composition to terminal completion. This is a test-only acceptance slice; no production authority was introduced.

Implemented:
- `backend/tests/test_software_factory_application_e2e_acceptance.py`
- real application submission/preparation/invocation/use-case/caller/entry-point/runtime composition
- real Project/Mission/TaskGraph E2E composition through routing, provider execution, Action execution, lifecycle, verification, artifact and completion
- deterministic identity and terminal-stage assertions

Validation:
- Local focused integrated application regression: **47/47 PASS**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**

Implementation:
- PR #173 squash-merged at `0750f4fcb6775212effcb687505495176e612047`
- Validated implementation head: `11fc1bbb0f360de35281eccf0126cd32c788f54`
- History: `docs/history/PHASE18_BATCH32_INTEGRATED_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`

The initial acceptance-test field mismatch was corrected from `requirements.capabilities` to the repository's canonical `requirements.required_capabilities`; production code was unchanged.

The acceptance uses test doubles only for external provider transport and deterministic lifecycle execution. No scheduler, retry loop, persistence model, HTTP route, Workspace authority or duplicate completion/verification authority was introduced.

Status: **Batch 32 implementation and local acceptance validation completed. Documentation closure is being recorded separately.**

Current state: Phase 18 remains active. Batch 32 is closed after implementation merge and local validation. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 31: Application TaskGraph Input Binding — Completed

Batch 31 closes the application-to-runtime input binding gap by introducing one bounded Software Factory boundary that deterministically binds admitted TaskGraph tasks to canonical application runtime inputs before the existing submission path.

Implemented:
- `SoftwareFactoryApplicationTaskInputBindingBoundary`
- deterministic TaskGraph topological traversal
- exactly-once invocation of the supplied per-task input factory
- Mission / Project / ProjectPlan / Task identity preservation checks
- exact TaskGraph task-id coverage
- `SoftwareFactoryApplicationSubmissionBoundary.submit_project(...)`
- AgentContainer composition-root wiring
- focused binding, submission, and composition-root regression coverage

Canonical application path:
`Mission / Project / ProjectPlan / TaskGraph → SoftwareFactoryApplicationTaskInputBindingBoundary → SoftwareFactoryApplicationSubmissionBoundary.submit_project(...) → SoftwareFactoryApplicationPreparationInvocationBoundary → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → existing application invocation chain → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 31 + related Phase 18 application regression: **35/35 PASS**
- `python -m compileall -q agent api core main.py`: **PASS; no errors reported**
- `git diff --check`: **PASS; no errors reported**
- GitHub combined status for the implementation head had no registered status checks; local developer validation is the authoritative evidence.

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_TASK_INPUT_BINDING_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH31_APPLICATION_TASK_INPUT_BINDING_2026-09-21.md`

Status: **implementation merged via PR #170 at `33b46435accb7861ad2a71b3fb0d8c93c3acbb79`. Documentation closure follows this implementation merge.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. Batch 31 is closed. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 30: Application Submission Boundary — Completed

Batch 30 closes the remaining application-facing consumer gap by exposing the existing Batch 29 preparation-to-invocation composition through one bounded Software Factory submission boundary.

Implemented:
- `SoftwareFactoryApplicationSubmissionBoundary`
- exactly-once delegation to the existing Batch 29 preparation/invocation composition
- preservation of Mission / Project / ProjectPlan and task-input propagation
- exact `SoftwareFactoryApplicationResult` identity preservation
- AgentContainer composition-root wiring
- focused submission and composition-root regression coverage

Canonical application path:
`Mission / Project / ProjectPlan / TaskGraph evidence → SoftwareFactoryApplicationSubmissionBoundary → SoftwareFactoryApplicationPreparationInvocationBoundary → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → SoftwareFactoryApplicationInvocationAdapter → SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 30 + related Phase 18 regression: **30/30 PASS**
- `python -m compileall -q agent api core main.py`: **no errors reported in supplied local validation output**
- `git diff --check`: **no errors reported in supplied local validation output**
- The supplied shell output included a harmless `cd backend` error because validation was already running from `backend`; the test suite then executed successfully.

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_SUBMISSION_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH30_APPLICATION_SUBMISSION_2026-09-21.md`

Status: **merged via PR #168 at `c87094daad76a80d1156109848e7bc07d82d5d9b`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.
## Phase 18 — Batch 29: Preparation-to-Invocation Composition Boundary — Completed

Batch 29 adds the bounded composition seam that canonically composes Batch 28 evidence preparation with the existing Batch 27 application invocation adapter.

Implemented:
- `SoftwareFactoryApplicationPreparationInvocationBoundary`
- exactly-once preparation delegation
- fail-closed short-circuit when preparation fails
- canonical `SoftwareFactoryApplicationUseCaseInput` type enforcement
- exact prepared-input identity preservation into the invocation adapter
- exact invocation-result identity preservation
- AgentContainer composition-root wiring
- focused composition-boundary and composition-root regression coverage

Canonical path:
`Mission / Project / ProjectPlan / TaskGraph evidence → SoftwareFactoryApplicationPreparationInvocationBoundary → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → SoftwareFactoryApplicationInvocationAdapter → SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Batch 29 focused + composition-root + preparation/invocation regression: **27/27 PASS**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_PREPARATION_INVOCATION_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH29_PREPARATION_INVOCATION_2026-09-21.md`

Status: **merged via PR #166 at `9ac77edf53deb01aaf5ef0103f48a232306543cb`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 28: Application Input Preparation Boundary — Completed

Batch 28 adds the bounded application preparation/admission boundary above the existing Batch 27 invocation chain.

Implemented:
- `SoftwareFactoryApplicationPreparationBoundary`
- Mission / Project / ProjectPlan type and identity validation
- TaskGraph/task-input exact coverage validation
- `run_id_prefix` validation
- canonical `SoftwareFactoryApplicationUseCaseInput` construction with exact evidence identity preservation
- AgentContainer composition of the preparation boundary
- focused preparation and composition-root regression coverage
- explicit non-execution and no-raw-task-interpretation guardrails

Canonical path:
`Mission / Project / ProjectPlan / TaskGraph evidence → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → SoftwareFactoryApplicationInvocationAdapter → SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 28 tests: **7/7 PASS**
- Phase 18 application preparation/invocation regression: **23/23 PASS**
- Compileall: **PASS**
- git diff --check: **PASS**

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_INPUT_PREPARATION_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH28_APPLICATION_INPUT_PREPARATION_2026-09-21.md`

Status: **merged via PR #163 at `ff75d2c1103527b1dfb0bf660d338b46f55ca08d`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 26: Software Factory Application Invocation Boundary — Completed

Batch 26 adds the smallest application-facing invocation boundary above the existing Software Factory application use case.

Implemented:
- `SoftwareFactoryApplicationInvocationBoundary`
- canonical `SoftwareFactoryApplicationUseCase` dependency enforcement
- prepared `SoftwareFactoryApplicationUseCaseInput` type enforcement
- exactly-once delegation and exact result identity preservation
- AgentContainer composition of the invocation boundary
- focused invocation-boundary contract coverage

Canonical path:
`SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 26 tests: **13/13 PASS**
- Compileall: **PASS**
- git diff --check: **PASS**

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_INVOCATION_BOUNDARY_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH26_APPLICATION_INVOCATION_2026-09-21.md`

Status: **merged via PR #159 at `06333c18fa9d8bff0576c4311c8b3f3ddf63ddde`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 25: Software Factory Application Use-Case Construction Boundary — Completed

Batch 25 adds the concrete application-level Software Factory use-case construction boundary above the existing application caller.

Implemented:
- `SoftwareFactoryApplicationUseCaseInput`
- `SoftwareFactoryApplicationUseCase`
- AgentContainer composition of the use case
- exact Mission / Project / ProjectPlan identity validation
- exact TaskGraph-keyed task-input validation
- exactly-once delegation to `SoftwareFactoryApplicationCaller`
- exact `SoftwareFactoryApplicationResult` preservation
- focused use-case and composition-root regression coverage

Canonical path:
`SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 25 tests: **7/7 PASS**
- Phase 18 application/runtime/E2E regression: **27/27 PASS**
- Compileall: **PASS**
- git diff --check: **PASS**

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_USE_CASE_CONSTRUCTION_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH25_APPLICATION_USE_CASE_CONSTRUCTION_2026-09-21.md`

Status: **merged via PR #157 at `6071247da66dfcd885c8894f21edf91d4f0b866d`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, provider, Action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 24: Software Factory Application Use-Case Caller — Completed

Batch 24 adds the concrete application use-case caller above the already-composed Software Factory application entry point.

Implemented:
- `SoftwareFactoryApplicationCaller`
- AgentContainer composition of the caller
- exact request/result identity preservation
- fail-closed invalid request handling
- focused caller and composition-root regression coverage

Canonical path:
`SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 24 tests: **28/28 PASS**
- Full backend: **913 PASS, 2 skipped**
- Compileall: **PASS**
- git diff --check: **PASS**
- One non-fatal Python 3.14 `ResourceWarning` during full-suite discovery.

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_USE_CASE_CALLER_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH24_APPLICATION_USE_CASE_CALLER_2026-09-21.md`

Status: **merged via PR #155 at `9781522fe7ab5a55efd0b26a51642e39994085dd`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path is unchanged. No new planner, provider, Action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 23: Software Factory Application Composition Root Integration — Completed

Batch 23 connects the already-implemented Software Factory application/runtime boundaries to the application composition root without changing the legacy Task API path.

Implemented:
- `SoftwareFactoryApplicationEntryPoint`
- `AgentContainer.software_factory_runtime`
- `AgentContainer.software_factory_application`
- `AgentContainer.software_factory_entry_point`
- request-scoped Project E2E factory built from existing lifecycle/action/artifact/verification/completion authorities
- composition-root regression coverage

Canonical path:
`Application caller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Phase 18 tests: **25/25 PASS**
- Full backend: **910 PASS, 2 skipped**
- Compileall: **PASS**
- git diff --check: **PASS**

History:
- `docs/history/PHASE18_BATCH23_APPLICATION_COMPOSITION_ROOT_INTEGRATION_2026-09-21.md`

Status: **merged via PR #153 at `d51444bd29cf705962072a58360b9d6d0dc005ef`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path is unchanged. No new planner, provider, Action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority was introduced.

Next Phase 18 scope must be selected only after fresh repository/code/contract inspection; Batch 24 is not predefined.

## Phase 18 — Batch 22: Application Integration Boundary — Completed

Batch 22 exposes the already-implemented Software Factory runtime path through the smallest application-facing adapter.

Implemented:
- `SoftwareFactoryApplicationRequest`
- `SoftwareFactoryApplicationResult`
- `SoftwareFactoryApplicationIntegrationBoundary`
- exact Mission / Project / ProjectPlan identity validation
- exact TaskGraph-keyed task-input validation and delegation to `SoftwareFactoryRuntimeBoundary`

Validation:
- Focused application-boundary tests: **3/3 PASS**
- Phase 18 related regression: **21/21 PASS**
- Compileall: **PASS**
- git diff --check: **PASS**

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_INTEGRATION_BOUNDARY_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH22_APPLICATION_INTEGRATION_BOUNDARY_2026-09-21.md`

Status: **merged via PR #151 at `f065c6716d83a1a3e98a110abcc09df19a3f2f01`.**

No endpoint, TaskRunner, RequestWorker, or ExecutionEngine was changed. No new planner, provider, Action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority was introduced.

Next Phase 18 scope must be selected only after fresh repository/code/contract inspection; Batch 23 is not predefined.

## Phase 18 — Batch 21: Runtime Integration Boundary — Completed

Batch 21 exposes the existing Project E2E composition through the smallest runtime-facing adapter.

Implemented:
- `SoftwareFactoryRuntimeBoundary`
- immutable `SoftwareFactoryRuntimeResult`
- exact Mission / Project / ProjectPlan delegation
- runtime-facing application adapter without new orchestration authority

Validation:
- Focused runtime tests: **2/2 PASS**
- Phase 18 related regression: **49/49 PASS**
- Compileall: **PASS**
- git diff --check: **PASS**

Contract:
- `docs/backend/SOFTWARE_FACTORY_RUNTIME_INTEGRATION_BOUNDARY_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH21_RUNTIME_INTEGRATION_BOUNDARY_2026-09-21.md`

Status: **merged via PR #149 at `ed45ae5d23e27789c95bec028b5942735c4f86f7`.**

Next Phase 18 scope must be selected only after fresh repository/code/contract inspection; Batch 22 is not predefined.

## Phase 18 — Batch 21: Runtime Integration Boundary — Implementation

Batch 21 adds the smallest runtime-facing adapter for the already-composed Project E2E path.

Implemented:
- `SoftwareFactoryRuntimeBoundary`
- immutable `SoftwareFactoryRuntimeResult`
- exact delegation to `SoftwareFactoryProjectE2ECompositionBoundary`
- no new planner, provider, Action, scheduler, verification, recovery, artifact, completion or persistence authority

Contract:
- `docs/backend/SOFTWARE_FACTORY_RUNTIME_INTEGRATION_BOUNDARY_CONTRACT.md`

Focused tests:
- `backend/tests/test_software_factory_runtime.py`

Status: implementation complete; local validation required before merge.

## Phase 18 — Batch 20: Project E2E Composition — Completed

Batch 20 composes the completed Mission-level E2E path through Project completion, without introducing a new execution authority.

Implemented:
- `SoftwareFactoryProjectE2ECompositionBoundary`
- immutable `SoftwareFactoryProjectE2ECompositionResult`
- bounded composition:
  `Mission E2E Composition → Project Completion Admission → Project Completion Finalization`
- exact Mission / Project / ProjectPlan evidence linkage
- reuse of existing Mission E2E, Project Completion Admission and Project Completion Finalization authorities
- no scheduler, duplicate execution, verification, recovery, persistence or Workspace mutation

Contract:
- `docs/backend/SOFTWARE_FACTORY_PROJECT_E2E_COMPOSITION_CONTRACT.md`

Validation:
- Focused Batch 20: **5/5 PASS**
- Phase 18 related regression: **45/45 PASS**
- Compileall: **PASS**
- git diff --check: **PASS**

Status: merged via PR #148 at `af3863ed8af2fa386e8d767eabb976d41914d9ba`.

Next Phase 18 scope must be selected only after fresh repository/code/contract inspection; Batch 21 is not predefined.

## Phase 18 — Batch 20: Project E2E Composition — Implementation

Batch 20 composes the completed Mission-level E2E path through Project completion, without introducing a new execution authority.

Implemented:
- `SoftwareFactoryProjectE2ECompositionBoundary`
- immutable `SoftwareFactoryProjectE2ECompositionResult`
- bounded composition:
  `Mission E2E Composition → Project Completion Admission → Project Completion Finalization`
- exact Mission / Project / ProjectPlan evidence linkage
- reuse of existing Mission E2E, Project Completion Admission and Project Completion Finalization authorities
- no scheduler, duplicate execution, verification, recovery, persistence or Workspace mutation

Contract:
- `docs/backend/SOFTWARE_FACTORY_PROJECT_E2E_COMPOSITION_CONTRACT.md`

Focused tests:
- `backend/tests/test_software_factory_project_e2e_composition.py`

Status: implementation complete; local validation required before merge.

## Phase 18 — Batch 19: Project Completion Finalization — Implementation

Batch 19 implements the bounded Project completion finalization boundary after Batch 18 admission.

Implemented:
- `SoftwareFactoryProjectCompletionFinalizationBoundary`
- immutable `SoftwareFactoryProjectCompletionResult`
- `PLANNED → COMPLETED` and `ACTIVE → COMPLETED` as new immutable Project values
- idempotent `COMPLETED → COMPLETED`
- fail-closed rejection of `ARCHIVED`
- no source Project, Mission, ProjectPlan, TaskGraph, Workspace or persistence mutation

Contract:
- `docs/backend/SOFTWARE_FACTORY_PROJECT_COMPLETION_FINALIZATION_CONTRACT.md`

Focused tests:
- `backend/tests/test_software_factory_project_completion_finalization.py`

Status: merged via PR #147 at `9c87c2fc597dd26060e3111c24f55b94857d0e79`.

## Phase 18 — Batch 18: Project Completion Admission — Implementation

Batch 18 adds the bounded Project completion admission boundary after Mission E2E completion.

Implemented:
- `SoftwareFactoryProjectCompletionAdmissionBoundary`
- immutable `SoftwareFactoryProjectCompletionAdmissionResult`
- exact Mission / Project / ProjectPlan / TaskGraph identity validation
- exact Mission completion admission/finalization evidence-chain validation
- fail-closed rejection of non-completed Mission evidence and archived Projects
- no ProjectStatus mutation
- no Project lifecycle persistence
- no scheduler, retry/recovery, execution, Workspace mutation or second completion authority

Contract:
- `docs/backend/SOFTWARE_FACTORY_PROJECT_COMPLETION_ADMISSION_CONTRACT.md`

Focused tests:
- `backend/tests/test_software_factory_project_completion_admission.py`

Status: implementation complete; local validation required before merge.

## Phase 18 — Batch 17: Mission E2E Composition — Locally Validated — 2026-09-20

Batch 17 closes the remaining composition gap from finite TaskGraph E2E execution through Mission completion admission and finalization.

Implemented:
- `SoftwareFactoryMissionE2ECompositionBoundary`
- immutable `SoftwareFactoryMissionE2ECompositionResult`
- bounded composition:
  `TaskGraph E2E → Mission Completion Admission → Mission Completion Finalization`
- strict evidence-envelope and Mission/Project/ProjectPlan identity linkage

Validation:
- Focused Batch 17 + related Mission completion/TaskGraph E2E tests: **23/23 PASS**
- Full backend: **879 PASS, 2 skipped**
- Compileall: **PASS**
- git diff --check: **PASS**
- Non-fatal Python 3.14 `ResourceWarning` observed during TemporaryDirectory cleanup.

Contract:
- `docs/backend/SOFTWARE_FACTORY_MISSION_E2E_COMPOSITION_CONTRACT.md`
- Validation/history: `docs/history/PHASE18_BATCH17_MISSION_E2E_COMPOSITION_2026-09-20.md`

Status: Batch 17 is locally validated and ready for merge.

## Phase 18 — Batch 16: Mission Completion Finalization — Locally Validated — 2026-09-20

Batch 16 closes the bounded boundary from admitted TaskGraph completion evidence to terminal Mission state.

Implemented:
- `SoftwareFactoryMissionCompletionFinalizationBoundary`
- immutable `SoftwareFactoryMissionCompletionResult`
- `ACTIVE → COMPLETED` as a new immutable Mission value
- idempotent `COMPLETED → COMPLETED`
- fail-closed rejection of DRAFT/BLOCKED/FAILED/CANCELLED
- ProjectStatus remains unchanged
- ProjectLifecyclePersistence remains outside this boundary

Validation:
- Focused finalization: **5/5 PASS**
- Mission completion + finalization + TaskGraph/E2E regression: **19/19 PASS**
- Full backend: **871 PASS, 2 skipped**
- Compileall: **PASS**
- git diff --check: **PASS**
- Non-fatal Python 3.14 ResourceWarning observed during TemporaryDirectory cleanup.

Contract:
- `docs/backend/SOFTWARE_FACTORY_MISSION_COMPLETION_FINALIZATION_CONTRACT.md`
- Validation/history: `docs/history/PHASE18_BATCH16_MISSION_COMPLETION_FINALIZATION_2026-09-20.md`

Status: Batch 16 is locally validated and ready for merge.

## Phase 18 — Batch 15: TaskGraph → Mission Completion Admission — Implementation

Batch 15 adds the smallest bounded admission boundary between the validated finite TaskGraph E2E composition and mission-level completion eligibility.

Implemented:
- `SoftwareFactoryMissionCompletionAdmissionBoundary`
- immutable `SoftwareFactoryMissionCompletionAdmissionResult`
- strict Mission / Project / ProjectPlan / TaskGraph identity validation
- fail-closed admission unless every TaskGraph task has its own successful terminal `COMPLETION` stage
- explicit rejection of stopped, partial, substituted-identity and non-completed task evidence
- no Mission/Project/TaskGraph mutation
- no scheduler, parallel execution, retry, recovery restart, persistence or second completion authority

Focused validation is defined in:
- `backend/tests/test_software_factory_mission_completion.py`
- `docs/backend/SOFTWARE_FACTORY_MISSION_COMPLETION_ADMISSION_CONTRACT.md`

Status: implementation complete on `phase18-batch15-mission-completion-admission`; local test execution is required before merge.

## Phase 18 — Batch 14: Integrated Acceptance Evidence — Merged — 2026-09-20

PR #141 is merged into main at 6b90d177675ce955ed3f290e4cf802e0ce493169.

Implemented bounded acceptance-evidence composition:
ProjectLifecycleExecutor / canonical Action result → acceptance-evidence adapter → existing VerificationEngine → ArtifactManager → CompletionBoundary.

- SoftwareFactoryAcceptanceEvidenceBoundary admits only explicitly bound lifecycle-operation evidence or explicit external evidence.
- VerificationEngine remains the sole verification authority.
- No second verifier, executor, scheduler, persistence authority, direct filesystem inspection, automatic recovery restart or duplicate provider/action authority was introduced.
- Integrated one-task E2E now composes the acceptance-evidence adapter before verification.
- Local developer validation: focused acceptance-evidence + E2E + contract 11/11 PASS; focused verification regression 32/32 PASS; full backend 859 PASS, 2 skipped; compileall PASS; git diff --check PASS.
- Non-fatal Python 3.14 ResourceWarning observed during full-suite TemporaryDirectory cleanup.

Status: Batch 14 implementation merged and locally validated.

Next step: fresh repository/code/contract inspection for the smallest remaining Phase 18 architectural E2E gap; no Batch 15 scope is assumed in advance.

docs/backend/SOFTWARE_FACTORY_ACCEPTANCE_EVIDENCE_CONTRACT.md
docs/history/PHASE18_BATCH14_ACCEPTANCE_EVIDENCE_VALIDATION_2026-09-20.md
## Phase 18 — Batch 10: Artifact → Completion Composition — Locally Validated — 2026-09-20

Phase 18 Batch 10 is implemented and locally validated on `phase18-batch10-completion-contract`; PR #133 is open and remains draft pending merge decision.

- Validated implementation head: `24b81cb2cb793a261b5f4ff83f02162a413198e3`.
- Focused completion tests: **8/8 PASS**.
- Artifact + completion regression: **13/13 PASS**.
- Full backend: **840 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_COMPLETION_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH10_COMPLETION_COMPOSITION_VALIDATION_2026-09-20.md`.

Canonical composition:
`SoftwareFactoryArtifactResult → completion admission checks → successful COMPLETION stage → terminal SoftwareFactoryRun`.

The batch does not add a new completion authority, scheduler, executor, recovery loop, persistence layer, filesystem mutation or artifact-discovery path.

**Status:** locally validated; PR #133 is open and draft. Merge only after the documented validation evidence is reviewed and the merge decision is made explicitly.
## Phase 18 — Batch 8B: Diagnosis → Recovery Composition — Locally Validated — 2026-09-20

Phase 18 Batch 8B is implemented and locally validated on `phase18-batch8b-diagnosis-recovery-composition`.

- Validated implementation head before documentation sync: `ee5a5b0d12e3d12e2caad2ba1dfbd1d8b6173f92`.
- Focused Batch 8B: **20/20 PASS**.
- Phase 18 recovery/composition regression: **82/82 PASS**.
- Full backend: **827 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_RECOVERY_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH8B_DIAGNOSIS_RECOVERY_COMPOSITION_VALIDATION_2026-09-20.md`.

Canonical composition:
`SoftwareFactoryDiagnosisResult → RecoveryManager → RecoveryIntegrationBoundary → RECOVERY`.

The boundary admits only failed, recoverable `VERIFICATION` evidence; existing RecoveryManager and RecoveryIntegrationBoundary remain the authorities. No execution loop is introduced.

**Status:** locally validated; ready for PR creation.

## Phase 18 — Batch 8A: Recoverable Verification Admission Contract — Locally Validated — 2026-09-20

Phase 18 Batch 8A is implemented and locally validated on `phase18-batch8a-recoverable-verification-contract`.

- Validated implementation head: `0132e1dbccf0e1939a2c127360041e8b9974b252`.
- Focused contract/verification validation: **20/20 PASS**.
- Recovery-adjacent regression: **81/81 PASS**.
- Full backend: **807 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Non-fatal Python 3.14 `ResourceWarning` observed for implicit `TemporaryDirectory` cleanup.
- Contract: `docs/backend/SOFTWARE_FACTORY_RECOVERABLE_VERIFICATION_CONTRACT.md`.

Canonical contract change: `VERIFICATION_FAILED` caused by an acceptance-criterion failure is recoverable non-terminal evidence and admits `RECOVERY`; `VERIFICATION_BLOCKED` remains terminal `BLOCKED`; all other failed stages remain terminal.

No new retry loop, scheduler, provider-selection authority, duplicate executor, persistence, Workspace mutation or TaskGraph/ProjectPlan mutation was introduced.

**Status:** locally validated; ready for PR creation. Batch 8B must be selected only after fresh repository/code/contract inspection after this batch is merged.

## Phase 18 — Batch 7: Verification → Diagnosis Composition — Locally Validated — 2026-09-20

Phase 18 Batch 7 is implemented and locally validated on `phase18-batch7-diagnosis-composition`.

- Validated implementation head: `5f43a8dcf043f024c2cd27219a43f67755764dcd`.
- Focused Batch 7: **17/17 PASS**.
- Phase 18 composition regression: **53/53 PASS**.
- Full backend: **803 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_DIAGNOSIS_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH7_DIAGNOSIS_COMPOSITION_VALIDATION_2026-09-20.md`.

Canonical composition:
`SoftwareFactoryVerificationResult → DiagnosisInput → DiagnosisEngine → DiagnosisResult`.

Diagnosis remains owned exclusively by the existing `DiagnosisEngine`. No new DIAGNOSIS stage is introduced; the diagnosis result is consumed before the canonical RECOVERY stage.

**Status:** locally validated; ready for PR creation. Next Phase 18 batch must be selected only after fresh repository/code/contract inspection following merge.

## Phase 18 — Batch 6: Project Lifecycle → Verification Composition — Locally Validated — 2026-09-20

Phase 18 Batch 6 is implemented and locally validated on `phase18-batch6-verification-composition`; PR #127 is open and ready for merge.

- Validated implementation head: `3eaa5f6ac19f42edde2acb3d3f48425f62c3b2ae`.
- Focused Batch 6: **9/9 PASS**.
- Phase 18 composition regression: **36/36 PASS**.
- Full backend: **786 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_VERIFICATION_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH6_VERIFICATION_COMPOSITION_VALIDATION_2026-09-20.md`.

Canonical composition:
`SoftwareFactoryProjectLifecycleResult → VerificationInput → VerificationEngine → VerificationResult → VERIFICATION evidence`.

Verification remains owned exclusively by the existing `VerificationEngine`. Recovery, Artifact and Completion are intentionally outside Batch 6.

**Status:** locally validated; PR #127 is ready for merge. Next Phase 18 batch must be selected only after fresh repository/code/contract inspection following merge.

## Phase 18 — Batch 5: Project Lifecycle Composition — Locally Validated — 2026-09-20

Phase 18 Batch 5 is implemented and locally validated on branch `phase18-batch5-project-lifecycle-composition`.

- Validated implementation head: `79c0e46a7f601a8f9b556ab856297f1fc533cff9`.
- Focused Batch 5: **4/4 PASS**.
- Phase 18 composition regression: **27/27 PASS**.
- Full backend: **777 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_PROJECT_LIFECYCLE_COMPOSITION.md`.
- Validation: `docs/history/PHASE18_BATCH5_PROJECT_LIFECYCLE_COMPOSITION_VALIDATION_2026-09-20.md`.

Canonical composition:
`SoftwareFactoryActionExecutionResult → ProjectLifecycleState(READY) → ProjectLifecycleComposer → ProjectLifecycleExecutor → ActionExecutor / ProcessManager → PROJECT_LIFECYCLE evidence`.

The batch introduces no new lifecycle/process/Action execution authority, scheduler, provider retry/failover, verification/recovery loop, persistence, TaskGraph/ProjectPlan mutation or direct Workspace mutation.

**Status:** locally validated and ready for PR creation. The next Phase 18 batch must be selected only after fresh repository/code/contract inspection.

# Phase 18 — Autonomous Software Factory E2E — Batch 4 Completed

**Status:** Batch 4 is locally validated and ready for PR.

- Branch: `phase18-batch4-action-execution-composition`
- Validated implementation head: `80ca1b707f840894eff9c5d52163c133ea8bbd6e`
- Focused validation: **4/4 PASS**
- Full backend: **773 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validation record: `docs/history/PHASE18_BATCH4_ACTION_EXECUTION_COMPOSITION_VALIDATION_2026-09-20.md`
- Contract: `docs/backend/SOFTWARE_FACTORY_ACTION_EXECUTION_COMPOSITION.md`

Implemented boundary:
`Provider Response → ActionExtractor → canonical ActionExecutor → Action Execution evidence`

The batch consumes successful provider execution response data, extracts canonical actions through the existing ActionExtractor, and executes them sequentially through the existing ActionExecutor. No second Action execution authority, scheduler, provider-selection/retry authority, Workspace bypass or persistence layer was introduced.

**Next bounded batch:** select from fresh repository/code/contract inspection; do not assume the next composition boundary.

# Phase 18 — Autonomous Software Factory E2E — Batch 3 Completed

**Status:** Batch 3 is locally validated and ready for PR.

- Branch: `phase18-batch3-provider-execution-composition`
- Validated implementation head: `be63ba0c4ec1798cd83681463e9cffe10056b7f1`
- Focused validation: **41/41 PASS**
- Full backend: **769 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validation record: `docs/history/PHASE18_BATCH3_PROVIDER_EXECUTION_COMPOSITION_VALIDATION_2026-09-20.md`
- Contract: `docs/backend/SOFTWARE_FACTORY_PROVIDER_EXECUTION_COMPOSITION.md`

Implemented boundary:
`SoftwareFactoryRun → Task → SoftwareFactoryRoutingBoundary → ProviderRuntimeCoordinator → ProviderExecutionBridge`

The batch consumes the real routing result and composes provider execution through the existing runtime/failover authority. Terminal execution outcomes are recorded explicitly in the factory run. No second provider-selection/retry authority, scheduler, Action execution, TaskGraph/ProjectPlan mutation, Workspace mutation or persistence was introduced.

**Next bounded batch:** select from fresh repository/code/contract inspection; do not assume the next composition boundary.

# Phase 18 — Autonomous Software Factory E2E — Batch 2 Completed

**Status:** Batch 2 is locally validated and ready for PR #123 closure/merge.

- Branch: `phase18-batch2-routing-composition`
- PR: #123
- Final validated head: `38823d436a3906ac51425f7221c1467e226475c2`
- Focused validation: **37/37 PASS**
- Full backend: **765 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validation record: `docs/history/PHASE18_BATCH2_ROUTING_COMPOSITION_VALIDATION_2026-09-20.md`

Implemented boundary:
`SoftwareFactoryRun → Task → SoftwareFactoryRoutingBoundary → ProviderRoutingCoordinator → TaskRouter → ProviderRoutingOutcome`

The batch preserves identity and records successful/blocked ROUTING evidence without introducing provider execution, scheduling, retry/failover, TaskGraph/ProjectPlan mutation, Workspace mutation or persistence.

**Next bounded batch:** select from fresh repository/code/contract inspection; do not assume Batch 3 scope.

# Phase 17 — General Computer & IDE Agent — Completed

- Closure record: `docs/history/PHASE17_CLOSURE_2026-09-20.md`.
- All planned Phase 17 implementation batches are reconciled on `main`.
- No Batch 8 exists in the current Phase 17 decomposition.
- Final planned implementation merges: PR #120 (Batch 7) and PR #121 (Batch 6).
- Current main at closure preparation: `5c3b244cab48bfae2674e0dd9f9844083f08d7bd`.
- Phase 17 acceptance distinguishes local contract/regression evidence from real macOS OS-level evidence.
- Unsupported capabilities remain fail-closed: FIND_WINDOW, DOUBLE_CLICK, HOTKEY, SCROLL, DRAG, WAIT_FOR.

# Current Phase

## Phase 18 — Ready to Start

**Status:** Phase 17 is closed. Phase 18 is the next implementation phase.

Phase 18 must begin with fresh repository/context inspection and contract-first scope selection from the canonical roadmap and current code/evidence. Do not assume any unsupported Phase 17 Computer Use capability is implemented.

Canonical Phase 17 closure: `docs/history/PHASE17_CLOSURE_2026-09-20.md`.
Canonical Phase 18 handoff: `docs/roadmap/PHASE18_IMPLEMENTATION_HANDOFF.md`.
Canonical roadmap: `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`.

# Current Phase

## Phase 17 — General Computer & IDE Agent — Closure / Acceptance Gate

**Status:** All planned Phase 17 implementation work is reconciled on `main`. There is no Batch 8 in the current Phase 17 decomposition.

PR #120 execution orchestration is already merged; PR #121 is the final planned adapter-hardening batch.

### Next scope

**Phase 17 Closure / Real Acceptance Evidence**: reconcile the complete Computer Use capability matrix on the actual supported host, distinguish mocked contract evidence from OS-level acceptance, verify unsupported capabilities remain fail-closed, synchronize the canonical Phase 17 closure record, and only then open Phase 18.

The canonical path remains:
`LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted platform adapter`.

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