# MYAGENT Project Context — Canonical Entry Point

## Current Project State — Phase 21 Batch 21.5

Batch 21.5 — Persistent Project Execution State is **locally validated** on implementation head `324f0e666d63a5abd62827b6befe9a7eef572ba8`.

- PR #213: Phase 21.5 — Persistent Project Execution State.
- Validation: **28/28 focused tests PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_EXECUTION_STATE_CONTRACT.md`.
- History: `docs/history/PHASE21_BATCH21_5_PERSISTENT_PROJECT_EXECUTION_STATE_2026-09-23.md`.
- Next: **Batch 21.6 — Task → Executable Operation Binding**.


## Canonical Current State — 2026-09-23

Phase 21 — **Autonomous Project Execution & Product Construction** is the active implementation phase.

Current milestone: **Batch 21.5 — Persistent Project Execution State — locally validated and pending merge.**

- Batch 21.1 merged to `main` via PR #209 at `09e829ab037f4a1604f6658ddb92fe2638fd69bb`.
- Batch 21.2 squash-merged to `main` at `63bd14cd698a6debe83857adb6b4dd8ee4bbc5ab`.
- Batch 21.3 squash-merged to `main` at `d8002d1afdb712b3a23c89b17c2b79dee6713819`.
- Batch 21.4 squash-merged to `main` at `0ff315eef5cccc0c0a49c9e881ea6c9aa72d5d09`.
- Batch 21.5 validated implementation head: `324f0e666d63a5abd62827b6befe9a7eef572ba8`.
- Batch 21.5 local validation: **28/28 PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_EXECUTION_STATE_CONTRACT.md`.
- Next milestone: **Batch 21.6 — Task → Executable Operation Binding**.
- Roadmap: `docs/roadmap/PHASE21_AUTONOMOUS_PROJECT_EXECUTION.md`.
- Batch 21.1 merged to `main` via PR #209 at `09e829ab037f4a1604f6658ddb92fe2638fd69bb`.
- Batch 21.2 validated head: `a3277b5a5c28d25016805162117c99a083b2dd46`.
- Batch 21.2 squash-merge commit: `63bd14cd698a6debe83857adb6b4dd8ee4bbc5ab`.
- Local validation: **25/25 PASS; compileall PASS; git diff-check PASS**.
- One non-fatal Python 3.14 `ResourceWarning` occurred during temporary-directory cleanup.
- Contract: `docs/backend/PROJECT_WORKSPACE_CONTRACT.md`.
- Next milestone: **Batch 21.3 — Architecture / Technology Plan Contract**.
- Roadmap: `docs/roadmap/PHASE21_AUTONOMOUS_PROJECT_EXECUTION.md`.

Batch 21.2 introduces an explicit project-scoped `ProjectWorkspace` with deterministic layout, project/workspace identity binding, collision-safe idempotent creation, path/symlink boundary enforcement, bootstrap integration, and durable workspace-path metadata. The legacy current-workspace API remains intact.

## Phase 18 — Batch 33: Negative-Path Application E2E Acceptance — Completed

Batch 33 closes the negative-path acceptance gap left after Batch 32's happy-path integrated application E2E.

Acceptance coverage:
- provider execution failure remains terminal `failed` at `PROVIDER_EXECUTION` and produces no artifact/completion;
- blocked routing remains terminal `blocked` at `ROUTING` and does not enter provider/action/lifecycle/artifact/completion;
- recoverable verification enters bounded `RECOVERY` with diagnosis/recovery evidence and produces no artifact/completion.

Production composition was corrected only where negative TaskGraph outcomes were incorrectly forced into Mission/Project completion admission. Mission and Project E2E composition now short-circuit completion admission/finalization when the TaskGraph path is stopped, while completed-path semantics remain intact.

Validation:
- **34/34 PASS**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**
- PR #175 squash-merged at `ae23386291cab65953dfdd7b8d67cb14c491cc70`
- History: `docs/history/PHASE18_BATCH33_NEGATIVE_PATH_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`

No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: **Phase 18 is formally CLOSED. Batch 33 was the final defined implementation/acceptance batch.**

Closure record: `docs/history/PHASE18_CLOSURE_2026-09-21.md`.

The Phase 18 roadmap terminated at Batch 33. Phase 19 was subsequently established as the bounded product/UI workstream under docs/roadmap/PHASE19_UI_UX.md and Issue #75.

## Phase 18 Closure — Completed

Phase 18 is formally closed after Batch 32 happy-path and Batch 33 negative-path integrated application E2E acceptance. Final closure evidence is recorded in `docs/history/PHASE18_CLOSURE_2026-09-21.md`.

## Phase 18 — Batch 32: Integrated Application E2E Acceptance — Completed

Batch 32 closes the integrated application acceptance gap with a test-only acceptance slice that traverses the canonical Software Factory application submission path from admitted Mission / Project / ProjectPlan / TaskGraph through terminal completion.

Acceptance path:
`Mission / Project / ProjectPlan / TaskGraph → TaskInputBinding → ApplicationSubmission → Preparation / Invocation / UseCase / Caller / EntryPoint → Runtime → Project E2E → Mission E2E → TaskGraph E2E → Routing → Provider Execution → Action Execution → Project Lifecycle → Verification → Artifact → Completion`.

Validation:
- **47/47 tests PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- PR #173 squash-merged at `0750f4fcb6775212effcb687505495176e612047`.
- Validated implementation head: `11fc1bbb0f360de35281eccf0126cd32c788f54`.
- History: `docs/history/PHASE18_BATCH32_INTEGRATED_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`.

The acceptance preserves Mission / ProjectPlan / task identity, verifies the ordered terminal stage sequence, and reaches terminal `completed`. External provider transport and deterministic lifecycle execution are test doubles; application/domain composition boundaries are real.

The initial test-only routing field mismatch was corrected from `capabilities` to the repository's canonical `required_capabilities`. No production code changed for the correction.

No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: **Phase 18 remains active; Batch 32 is closed. The next batch must be selected only after fresh repository/code/contract inspection.**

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

## Phase 18 — Batch 28 Current Validated State — 2026-09-21

Phase 18 Batch 28 — Application Input Preparation Boundary — is implemented, locally validated and merged to main.

- PR #163 squash-merged as `ff75d2c1103527b1dfb0bf660d338b46f55ca08d`.
- Focused Batch 28 tests: **7/7 PASS**.
- Phase 18 application preparation/invocation regression: **23/23 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_INPUT_PREPARATION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH28_APPLICATION_INPUT_PREPARATION_2026-09-21.md`.

Canonical application preparation path:
`Mission / Project / ProjectPlan / TaskGraph evidence → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → SoftwareFactoryApplicationInvocationAdapter → SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Batch 28 adds only the bounded preparation/admission boundary. It validates Mission, Project, ProjectPlan, their identity relationships, TaskGraph/task-input coherence and `run_id_prefix`, then constructs the canonical `SoftwareFactoryApplicationUseCaseInput` while preserving the supplied evidence identities. It performs no execution, planning, raw-task interpretation, Workspace mutation, provider routing/execution, persistence or new orchestration authority.

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. Generated `backend/data/` runtime changes are not implementation artifacts.

Current state: Phase 18 remains active. The next batch is not predefined and must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 26 Current Validated State — 2026-09-21

Phase 18 Batch 26 — Software Factory Application Invocation Boundary — is implemented, locally validated and merged to main.

- PR #159 squash-merged as `06333c18fa9d8bff0576c4311c8b3f3ddf63ddde`.
- Focused Batch 26 tests: **13/13 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_INVOCATION_BOUNDARY_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH26_APPLICATION_INVOCATION_2026-09-21.md`.

Canonical path:
`SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Batch 26 adds only the application-facing invocation boundary. It accepts already-prepared/admitted `SoftwareFactoryApplicationUseCaseInput`, validates the canonical use-case dependency and input type, delegates exactly once, and preserves the exact application result. AgentContainer remains the composition root. The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged.

No new planner, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Generated `backend/data/` runtime changes were not implementation artifacts.

Current state: Phase 18 remains active. The next batch is not predefined and must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 25 Current Validated State — 2026-09-21

Phase 18 Batch 25 — Software Factory Application Use-Case Construction Boundary — is implemented, locally validated and merged to main.

- PR #157 merged as `6071247da66dfcd885c8894f21edf91d4f0b866d`.
- Focused Batch 25 tests: **7/7 PASS**.
- Phase 18 application/runtime/E2E regression: **27/27 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_USE_CASE_CONSTRUCTION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH25_APPLICATION_USE_CASE_CONSTRUCTION_2026-09-21.md`.

Canonical path:
`SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Batch 25 adds only the application-level construction/use-case boundary. It validates application-level input, constructs the canonical application request, delegates exactly once through the existing caller, and preserves the exact application result. AgentContainer remains the composition root. The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged.

No new planner, provider, Action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority was introduced.

Current state: Phase 18 remains active. The next batch is not predefined and must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 24 Current Validated State — 2026-09-21

Phase 18 Batch 24 — Software Factory Application Use-Case Caller — is implemented, locally validated and merged to main.

- PR #155 merged as `9781522fe7ab5a55efd0b26a51642e39994085dd`.
- Final PR head: `8c8654a4ec6c9d38d767c75833c078d6ebd702c5`.
- Focused Batch 24 tests: **28/28 PASS**.
- Full backend: **913 PASS, 2 skipped**.
- Compileall: **PASS**.
- `git diff --check`: **PASS**.
- One non-fatal Python 3.14 `ResourceWarning` occurred during full-suite discovery.
- Validation record: `docs/history/PHASE18_BATCH24_APPLICATION_USE_CASE_CALLER_2026-09-21.md`.

Canonical path:
`SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Batch 24 adds only the concrete application use-case caller and its composition-root wiring. It validates the request type, invokes the existing entry point exactly once, and preserves the exact application result identity. The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, provider, Action, scheduler, retry, recovery, verification, diagnosis, artifact, completion, persistence or Workspace authority was introduced.

Current state: Phase 18 remains active. The next batch is not predefined and must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 23 Current Validated State — 2026-09-21

Phase 18 Batch 23 — Software Factory Application Composition Root Integration — is implemented, locally validated and merged to main.

- PR #153 merged as `d51444bd29cf705962072a58360b9d6d0dc005ef`.
- Final PR head: `49ecf5f4cae0dad0547b25b2d95788d800699ad6`.
- Focused Phase 18 tests: **25/25 PASS**.
- Full backend: **910 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Validation record: `docs/history/PHASE18_BATCH23_APPLICATION_COMPOSITION_ROOT_INTEGRATION_2026-09-21.md`.

Canonical application path:
`Application caller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Batch 23 wires the existing Software Factory application/runtime boundaries into `AgentContainer` and builds the request-scoped Project E2E composition from existing lifecycle, Action, artifact, verification, completion and recovery authorities. The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, provider, Action, scheduler, retry, recovery, verification, artifact, completion, persistence or Workspace authority was introduced.

Current state: Phase 18 remains active. The next batch is not predefined and must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 22 Current Validated State — 2026-09-21

Phase 18 Batch 22 — Application Integration Boundary — is implemented, locally validated and merged to main.

- PR #151 merged as `f065c6716d83a1a3e98a110abcc09df19a3f2f01`.
- Final PR head: `79e1370772431d81809c66a48217e0e50e6ee485`.
- Focused application-boundary tests: **3/3 PASS**.
- Phase 18 related regression: **21/21 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_INTEGRATION_BOUNDARY_CONTRACT.md`.
- Implementation: `backend/agent/runtime/software_factory_application.py`.
- Validation record: `docs/history/PHASE18_BATCH22_APPLICATION_INTEGRATION_BOUNDARY_2026-09-21.md`.

Canonical boundary:
`Application Request → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

The application boundary accepts already-admitted Mission / Project / ProjectPlan objects and complete TaskGraph-keyed task inputs, preserves exact identity, and delegates execution to the existing runtime boundary. It introduces no new planner, provider, Action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority.

Current state: Phase 18 remains active. The next batch is not predefined and must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 21 Current Validated State — 2026-09-21

Phase 18 Batch 21 — Runtime Integration Boundary — is implemented, locally validated and merged to main.

- PR #149 merged as `ed45ae5d23e27789c95bec028b5942735c4f86f7`.
- Final PR head: `4457fe7bb6726676e49198f3a011de21edbbafaf`.
- Focused runtime tests: **2/2 PASS**.
- Phase 18 related regression: **49/49 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_RUNTIME_INTEGRATION_BOUNDARY_CONTRACT.md`.
- Implementation: `backend/agent/runtime/software_factory_runtime.py`.
- Validation record: `docs/history/PHASE18_BATCH21_RUNTIME_INTEGRATION_BOUNDARY_2026-09-21.md`.

Canonical boundary:
`SoftwareFactoryProjectE2ECompositionBoundary → SoftwareFactoryRuntimeBoundary → application caller`.

The runtime boundary is adapter-only. It preserves exact Mission / Project / ProjectPlan delegation and introduces no new planning, provider, Action, scheduler, verification, recovery, artifact, completion, persistence or Workspace authority.

Current state: Phase 18 remains active. The next batch is not predefined and must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 20 Current Validated State — 2026-09-21

Phase 18 Batch 20 — Project E2E Composition — is implemented, locally validated and merged to main.

- PR #148 merged as `af3863ed8af2fa386e8d767eabb976d41914d9ba`.
- Final PR head: `093c238f3a739618df802ed7dd789b65c523f22c`.
- Focused Batch 20: **5/5 PASS**.
- Phase 18 related regression: **45/45 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_PROJECT_E2E_COMPOSITION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH20_PROJECT_E2E_COMPOSITION_2026-09-21.md`.

Canonical composition:
`Mission E2E Composition → Project Completion Admission → Project Completion Finalization`.

Batch 20 preserves the existing execution, verification, recovery, persistence, provider and Workspace boundaries. No new scheduler or duplicate execution authority was introduced.

Current state: Phase 18 remains active. The next batch is not predefined and must be selected from fresh repository/code/contract inspection.

## Phase 18 — Batch 14 Current Validated State — 2026-09-20

Phase 18 Batch 14 — Integrated Acceptance Evidence — is implemented, locally validated and merged to main.

- PR #141 merged at 6b90d177675ce955ed3f290e4cf802e0ce493169.
- Focused acceptance-evidence + E2E + contract validation: 11/11 PASS.
- Focused acceptance/verification regression: 32/32 PASS.
- Full backend: 859 PASS, 2 skipped.
- Compileall: PASS.
- Git diff check: PASS.
- Contract: docs/backend/SOFTWARE_FACTORY_ACCEPTANCE_EVIDENCE_CONTRACT.md.
- Validation record: docs/history/PHASE18_BATCH14_ACCEPTANCE_EVIDENCE_VALIDATION_2026-09-20.md.

Canonical boundary:
ProjectLifecycleExecutor / canonical Action result → bounded acceptance-evidence adapter → existing VerificationEngine → existing ArtifactManager → existing CompletionBoundary.

Batch 14 closes the explicit acceptance-evidence admission gap without adding another verification/execution authority, scheduler, persistence authority, direct filesystem inspection or automatic recovery restart.

Current Phase: Phase 18 remains active. Batch 15 is not predefined; it must be selected after fresh repository/code/contract inspection.
## Phase 18 — Batch 8B Current Validated State — 2026-09-20

Phase 18 Batch 8B is implemented and locally validated on `phase18-batch8b-diagnosis-recovery-composition`.

- Validated implementation head before documentation sync: `ee5a5b0d12e3d12e2caad2ba1dfbd1d8b6173f92`.
- Focused Batch 8B: **20/20 PASS**.
- Phase 18 recovery/composition regression: **82/82 PASS**.
- Full backend: **827 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_RECOVERY_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH8B_DIAGNOSIS_RECOVERY_COMPOSITION_VALIDATION_2026-09-20.md`.

Canonical boundary:
`SoftwareFactoryDiagnosisResult → RecoveryManager → RecoveryIntegrationBoundary → RECOVERY`.

The boundary admits only failed, recoverable `VERIFICATION` evidence and does not introduce a new recovery authority or execution loop.

## Phase 18 — Batch 8A Current Validated State — 2026-09-20

Phase 18 Batch 8A is implemented and locally validated on `phase18-batch8a-recoverable-verification-contract`.

- Validated head: `0132e1dbccf0e1939a2c127360041e8b9974b252`.
- Focused contract/verification validation: **20/20 PASS**.
- Recovery-adjacent regression: **81/81 PASS**.
- Full backend: **807 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_RECOVERABLE_VERIFICATION_CONTRACT.md`.

Canonical change: `VERIFICATION_FAILED` (actionable acceptance criterion failure) → recoverable evidence → `RECOVERY` admission. `VERIFICATION_BLOCKED` → terminal `BLOCKED`. Other failed stages remain terminal.

No new retry loop, scheduler, provider-selection authority, duplicate executor, persistence, Workspace mutation or TaskGraph/ProjectPlan mutation was introduced.

## Phase 18 — Batch 7 Current Validated State — 2026-09-20

Phase 18 Batch 7 is implemented and locally validated on `phase18-batch7-diagnosis-composition`.

- Validated head: `5f43a8dcf043f024c2cd27219a43f67755764dcd`.
- Focused diagnosis composition: **17/17 PASS**.
- Phase 18 composition regression: **53/53 PASS**.
- Full backend: **803 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_DIAGNOSIS_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH7_DIAGNOSIS_COMPOSITION_VALIDATION_2026-09-20.md`.

Canonical boundary:
`SoftwareFactoryVerificationResult → DiagnosisInput → DiagnosisEngine → DiagnosisResult`.

The existing `DiagnosisEngine` remains the sole diagnosis authority. Diagnosis is an evaluation result and does not add a new `SoftwareFactoryStage`; the canonical sequence continues from `VERIFICATION` toward `RECOVERY`.

# MYAGENT — Phase 18 Batch 6 Current Branch State — 2026-09-20

Phase 18 Batch 6 — Project Lifecycle → Verification Composition is implemented and locally validated.

- Branch: `phase18-batch6-verification-composition`
- PR: #127
- Validated implementation head: `3eaa5f6ac19f42edde2acb3d3f48425f62c3b2ae`
- Focused Batch 6: **9/9 PASS**
- Phase 18 composition regression: **36/36 PASS**
- Full backend: **786 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Contract: `docs/backend/SOFTWARE_FACTORY_VERIFICATION_COMPOSITION.md`
- Validation record: `docs/history/PHASE18_BATCH6_VERIFICATION_COMPOSITION_VALIDATION_2026-09-20.md`

Canonical composition:
`SoftwareFactoryProjectLifecycleResult → VerificationInput → VerificationEngine → VerificationResult → VERIFICATION evidence`.

Verification remains exclusively owned by the existing `VerificationEngine`. Batch 6 adds no recovery loop, scheduler, provider selection, duplicate execution authority, Artifact integration or Completion stage.

**Status:** locally validated; PR #127 is ready for merge. Next scope must be selected from fresh repository/code/contract inspection after merge.

---

# MYAGENT — Phase 18 Batch 5 Current Branch State — 2026-09-20

Phase 18 Batch 5 — Project Lifecycle Composition is implemented and locally validated.

- Branch: `phase18-batch5-project-lifecycle-composition`
- Validated implementation head: `79c0e46a7f601a8f9b556ab856297f1fc533cff9`
- Focused Batch 5: **4/4 PASS**
- Phase 18 composition regression: **27/27 PASS**
- Full backend: **777 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Contract: `docs/backend/SOFTWARE_FACTORY_PROJECT_LIFECYCLE_COMPOSITION.md`
- Validation record: `docs/history/PHASE18_BATCH5_PROJECT_LIFECYCLE_COMPOSITION_VALIDATION_2026-09-20.md`

Canonical composition:
`SoftwareFactoryActionExecutionResult → ProjectLifecycleState(READY) → ProjectLifecycleComposer → ProjectLifecycleExecutor → ActionExecutor / ProcessManager → PROJECT_LIFECYCLE evidence`.

Batch 5 preserves existing execution authorities and does not introduce a scheduler, duplicate execution authority, provider retry/failover authority, verification/recovery loop, persistence, TaskGraph/ProjectPlan mutation or direct Workspace mutation.

**Status:** locally validated; documentation synchronized on the branch; ready for PR creation. The next Phase 18 scope remains subject to fresh repository/code/contract inspection after this batch is closed.

---

# MYAGENT — Current Project State — Phase 18 Batch 4

## Phase 18 — Batch 4: Provider Response → Canonical Action Execution Composition

Phase 18 Batch 4 is implemented and locally validated.

- Branch: `phase18-batch4-action-execution-composition`.
- Validated implementation head before documentation sync: `80ca1b707f840894eff9c5d52163c133ea8bbd6e`.
- Focused validation: **4/4 PASS**.
- Full backend: **773 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE18_BATCH4_ACTION_EXECUTION_COMPOSITION_VALIDATION_2026-09-20.md`.
- Contract: `docs/backend/SOFTWARE_FACTORY_ACTION_EXECUTION_COMPOSITION.md`.

Canonical composition:
`Provider Response → ActionExtractor → canonical ActionExecutor → Action Execution evidence`

The batch consumes successful provider execution response data, uses the existing ActionExtractor, and executes extracted actions sequentially through the existing ActionExecutor. No second Action execution authority, provider-selection/retry/failover authority, scheduler, Workspace bypass or persistence layer was introduced.

**Next scope:** select Phase 18 Batch 5 only after fresh repository/code/contract inspection.

---

# MYAGENT — Current Project State — Phase 18 Batch 3

## Current Phase

**Phase 18 — Autonomous Software Factory E2E**

Phase 18 Batch 3 is implemented and locally validated.

### Phase 18 Batch 3 — Provider Execution Composition

- Branch: `phase18-batch3-provider-execution-composition`.
- Validated implementation head: `be63ba0c4ec1798cd83681463e9cffe10056b7f1`.
- Focused validation: **41/41 PASS**.
- Full backend: **769 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_PROVIDER_EXECUTION_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH3_PROVIDER_EXECUTION_COMPOSITION_VALIDATION_2026-09-20.md`.

Canonical composition:
`SoftwareFactoryRun → Task → SoftwareFactoryRoutingBoundary → ProviderRuntimeCoordinator → ProviderExecutionBridge`

Provider selection remains owned by the existing routing authority. Provider execution and bounded failover remain owned by the existing runtime/bridge authority. Batch 3 introduces no second scheduler, provider-selection authority, retry/failover authority, Action execution authority, Workspace authority or persistence layer.

**Next scope:** select Phase 18 Batch 4 only after fresh repository/code/contract inspection.

Canonical detailed context: `docs/00_PROJECT_CONTEXT.md`.
Canonical current-phase record: `docs/roadmap/CURRENT_PHASE.md`.

---

## Phase 18 — Batch 2: Routing Composition — Completed

PR #123 is locally validated and ready for merge.

- Final validated head: `38823d436a3906ac51425f7221c1467e226475c2`.
- Focused validation: **37/37 PASS**.
- Full backend: **765 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE18_BATCH2_ROUTING_COMPOSITION_VALIDATION_2026-09-20.md`.
- Boundary: `SoftwareFactoryRun → Task → ProviderRoutingCoordinator → TaskRouter → ProviderRoutingOutcome`.
- Provider execution, scheduling, retry/failover, TaskGraph/ProjectPlan mutation, Workspace mutation and persistence remain outside this batch.

**Next:** select Phase 18 Batch 3 only after fresh repository/code/contract inspection.

## Phase 18 — Ready to Start

Phase 18 is the next implementation phase: **Autonomous Software Factory E2E**.

Canonical handoff: `docs/roadmap/PHASE18_IMPLEMENTATION_HANDOFF.md`.
Canonical roadmap: `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`.

The first Phase 18 batch must be selected after fresh repository/context/code/test inspection. The handoff defines the E2E target and guardrails but intentionally does not assume a pre-existing implementation boundary.

## Phase 17 — Closure / Acceptance — Completed

Phase 17 is closed and the repository is ready for Phase 18.

- Closure record: `docs/history/PHASE17_CLOSURE_2026-09-20.md`.
- Batches 1–7 are reconciled on `main`; no Batch 8 is defined.
- Current main at closure preparation: `5c3b244cab48bfae2674e0dd9f9844083f08d7bd`.
- Real macOS smoke evidence is distinguished from local contract/regression validation.
- Unsupported capabilities remain fail-closed: FIND_WINDOW, DOUBLE_CLICK, HOTKEY, SCROLL, DRAG, WAIT_FOR.
- Next phase: Phase 18.

# MYAGENT — Current Project State — 2026-09-20

## Phase 17 — Batch 7 Locally Validated

Phase 16 is complete. Phase 17 Batches 1–7 have been implemented and locally validated; Batches 1–4 are merged to main, while Batches 5–7 remain pending PR closure/merge.

Batch 7:
- Branch: `phase17-batch7-execution-orchestration`
- PR: #120
- Validated implementation/documentation head: `02621c812d92ca13f94e1ddcf43d5384a1130967`
- Focused validation: **37/37 PASS**
- Full backend: **744 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validation record: `docs/history/PHASE17_BATCH7_EXECUTION_ORCHESTRATION_VALIDATION_2026-09-20.md`

Batch 7 architecture:
- immutable, bounded `WorkflowRequest` / `WorkflowStep`;
- complete prevalidation/pretranslation before execution;
- sequential declaration-order execution through canonical `ActionExecutor`;
- total and remaining workflow timeout budgets;
- terminal stop semantics for failure/cancellation/timeout;
- fail-closed unsupported capabilities;
- `RUN_PROCESS` remains behind `TerminalProcessBoundary → ProcessManager`;
- no second execution authority, scheduler, retry/recovery loop, provider-selection authority, Workspace authority or direct platform/process authority.

# MYAGENT — Current Project State — 2026-09-19

## Phase 17 — Batch 5 Locally Validated

Phase 16 is complete. Phase 17 Batches 1–5 have been implemented and locally validated; Batches 1–4 are merged to main and Batch 5 PR #119 is ready for closure/merge.

Batch 5:
- Branch: `phase17-batch5-ide-workflow-composition`
- PR: #119
- Validated implementation head before documentation sync: `d2700222fa1207d92057a7da287c47ebd5b8ca2c`
- Focused validation: **32/32 PASS**
- Full backend: **739 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validation record: `docs/history/PHASE17_BATCH5_IDE_WORKFLOW_COMPOSITION_VALIDATION_2026-09-19.md`

Batch 5 architecture:
- bounded immutable `WorkflowRequest` / `WorkflowStep`;
- deterministic translation into canonical `ActionRequest`;
- complete prevalidation/pretranslation before execution;
- sequential stop-after-failure semantics;
- workflow-budget-bounded step timeouts;
- fail-closed unsupported capabilities;
- `RUN_PROCESS` remains behind `TerminalProcessBoundary → ProcessManager`;
- no second execution authority, workflow dependency graph, scheduler, planner, retry/recovery loop, provider-selection authority, Workspace authority or direct platform/process authority.

Cancellation is inherited from the existing request/execution lifecycle. Batch 5 does not introduce a new cancellation API.

## Phase 17 — Batch 4: Terminal / Process Interaction Integration — Completed

PR #118 (`phase17-batch4-terminal-process`) Batch 4 is locally validated and merged.

Implemented boundary:
`ComputerUseAction.RUN_PROCESS → TerminalProcessBoundary → ProcessManager`, exposed through the trusted macOS Computer Use adapter.

Evidence:
- Focused terminal/process + Computer Use regression: **42/42 PASS**
- Compileall: **PASS**
- Git diff check: **PASS**
- Final branch head before merge: `8995dbc3e591b1718bdece46f834420766a3b2ed`
- Merge commit: `91fa37a5ea4852da0792848a9b26e2cfe5164f64`
- Validation record: `docs/history/PHASE17_BATCH4_TERMINAL_PROCESS_VALIDATION_2026-09-19.md`

The boundary preserves ProcessManager as the sole local-process authority, uses bounded argv execution, allowlisted executables, workspace confinement and symlink rejection, and fails closed when the trusted terminal boundary is not configured.

## Phase 17 — Batch 3: Guarded Pointer / Keyboard Interaction Boundary — Completed

PR #117 (`phase17-batch3-guarded-input`) Batch 3 is locally validated.

Implemented boundary:
`PointerKeyboardRequest → PointerKeyboardBoundary → trusted MacOSPointerKeyboardAdapter`.

Evidence:
- Focused pointer/keyboard + Computer Use adapter validation: **14/14 PASS**
- Combined Phase 17 Computer Use regression: **28/28 PASS**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validated implementation head: `7d082c7328dc350ce81b1deab8865c95562dc473`
- Validation record: `docs/history/PHASE17_BATCH3_GUARDED_INPUT_VALIDATION_2026-09-19.md`

The boundary enforces bounded coordinates, text length, key allowlisting and timeout values. Existing CLICK/TYPE_TEXT/PRESS_KEY execution crosses this boundary while ComputerUseEngine remains the canonical execution authority. No arbitrary shell passthrough, permission escalation or Workspace mutation was introduced.

## Phase 17 Batch 2 — General Screen Observation Boundary — Completed

- Branch: `phase17-batch2-screen-observation`.
- PR #116.
- Validated head: `57e060c30927bc926554040d21ab837e03611637`.
- Focused screen observation validation: **6/6 PASS**.
- Computer Use regression: **21/21 PASS**.
- Combined focused validation: **27/27 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE17_BATCH2_SCREEN_OBSERVATION_VALIDATION_2026-09-19.md`.
- Existing `READ_SCREEN` now crosses the typed screen-observation boundary without creating a second execution authority.

## Phase 17 Batch 1 — Application / Window Discovery Boundary — Completed

- Branch: `phase17-general-computer-ide`.
- PR #115.
- Validated head: `94f5794cdbe6261f234a8282573e53917398c50d`.
- Focused discovery tests: **8/8 PASS**.
- Computer Use regression: **20/20 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE17_BATCH1_APPLICATION_WINDOW_DISCOVERY_VALIDATION_2026-09-19.md`.
- Phase 17 Batch 1 is locally validated and the next batch must be selected from fresh repository/contract evidence.

## Phase 17 — General Computer & IDE Agent — Started

Phase 16 is complete and locally validated. Phase 17 is now the current implementation phase; Batches 1–3 are locally validated.

Next bounded batch: **Terminal / Process Interaction Integration**.

Canonical handoff:
`docs/roadmap/PHASE17_IMPLEMENTATION_HANDOFF.md`

Baseline main commit:
`63992a080bfd4b0789309fd16b5c3572227e0c2c`

Canonical handoff:
`docs/roadmap/PHASE17_IMPLEMENTATION_HANDOFF.md`

First bounded batch:
**Application / Window Discovery Boundary**

The batch is contract-first and must preserve the existing ComputerUseEngine, trusted platform adapter, ActionProtocol/ActionValidator/ActionExecutor and ProcessManager boundaries.

No Phase 17 implementation batch has been validated yet; therefore no PASS evidence is claimed at phase start.

## Phase 16 — Batch 3 Completion

PR #114 (`phase16-project-lifecycle-contract`) Batch 3 is locally validated.

Implemented boundary:
`Project Artifact metadata → FileSystemManager secure metadata → bounded ArtifactManager registry`.

Implementation head:
`95a9adea89399b4671529ac618faa39a83fa0480`.

Evidence:
- Focused artifact validation: **7/7 PASS**
- Lifecycle/execution/process regression: **38/38 PASS**
- Full backend: **671 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**

Artifact persistence, project verification, durable lifecycle persistence and final E2E composition remain later Phase 16 batches.

## Phase 16 — Batch 2 Completion

PR #114 (`phase16-project-lifecycle-contract`) Batch 2 is locally validated.

Implemented boundary:
`Project Lifecycle State → bounded BUILD/TEST/LINT/FORMAT Action → ProcessManager → lifecycle result`.

Implementation head:
`ef8bb986b7c2d6bab6430825ea2cd56851275c0a`.

Evidence:
- Focused lifecycle/execution/process validation: **31/31 PASS**
- Full backend: **664 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**

VERIFY, artifact management, durable lifecycle persistence and final E2E composition remain later Phase 16 batches.

## Phase 15 — Batch 5 Completion

PR #112 (`phase15-lifecycle-orchestration`) is locally validated.

Implemented boundary:
`Execution Outcome → Verify → Diagnose → Recover → Retry/Replan intent`.

Validated implementation head:
`fa8d9a5af85129d92b555d4bad5df7ee067fe96d`

Evidence:
- Focused lifecycle + Phase 15 regression: **58/58 PASS**
- Full backend: **631 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**

Authority boundaries remain intact: TaskRouter/Phase 14 remains the provider-selection authority; Phase 13 remains the replan validation/materialization boundary; the new lifecycle is one-shot and intent-only.

# MYAGENT — Project Documentation

این فایل **نقطه ورود رسمی (canonical entrypoint)** مستندات پروژه است و باید به‌صورت index باقی بماند.

## Documentation Architecture

مرجع کامل مستندات در `docs/00_PROJECT_CONTEXT.md` قرار دارد.

```text
docs/
├── 00_PROJECT_CONTEXT.md
├── 01_PRODUCT_VISION.md
├── 02_SYSTEM_ARCHITECTURE.md
├── 03_ARCHITECTURE_DECISIONS.md
├── backend/
├── desktop/
├── protocols/
├── roadmap/
└── history/
```

## Source of Truth

ترتیب مرجع:

`Repository → Context → Architecture/ADR → Contracts → Current Phase → Validation → Changelog`

در صورت اختلاف، Code و Validation Evidence بر documentation قدیمی اولویت دارند؛ هر تغییر معماری/قرارداد/وضعیت باید سپس در documentation canonical sync شود.

## Phase 17 — Current Implementation State

Phase 17 implementation is reconciled on `main` through Batch 6 adapter hardening; PR #120 execution orchestration is also merged.

Current main: `24032fe992c2fc4a8f7e0ae6863c43d43c7bf3cc`.

- PR #119 Batch 5 merged: `6be61d612c2cca86c7a0a0ab80eb20087f53a47c`.
- PR #120 execution orchestration merged: `b047345813d8d7407dab280085d0f097f42bcb31`.
- PR #121 Batch 6 merged: `24032fe992c2fc4a8f7e0ae6863c43d43c7bf3cc`.
- Batch 6 validation: **38/38 PASS**, full backend **745 PASS, 2 skipped**, compileall PASS, git diff-check PASS.

**Next scope:** Phase 17 Closure / Real Acceptance Evidence. No Batch 8 is defined by the current Phase 17 decomposition.

## Phase 16 — Current Implementation State

Phase 14 and Phase 15 are complete and locally validated. Phase 16 is now the current implementation phase.

Canonical handoff: `docs/roadmap/PHASE16_IMPLEMENTATION_HANDOFF.md`.

First four bounded batches are implemented and locally validated: Verification Contract + VerificationEngine Boundary, Diagnosis Contract + DiagnosisEngine Boundary, Recovery Contract + RecoveryManager Boundary, followed by the Recovery Integration Boundary.

### Phase 15 — Fourth Bounded Batch: Recovery Integration Boundary

- PR #111 — `Phase 15: recovery integration boundary`.
- Branch: `phase15-integration-boundary`.
- Validated implementation head: `86b1a155204529a779d11f9ac53add7c7c5dae32`.
- Explicit `request_id` propagation now closes the Phase 14 request-identity gap across Diagnosis and Recovery.
- `RecoveryIntegrationBoundary` maps RETRY to immutable Phase 14 retry intent and REPLAN to immutable Phase 13 replan intent without selecting providers or mutating plans.
- Focused integration + recovery + diagnosis + verification validation: **48/48 PASS**.
- Full backend validation: **621 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

### Phase 15 — Third Bounded Batch: Recovery Contract + RecoveryManager Boundary

- PR #110 — `Phase 15: bounded recovery contract`.
- Branch: `phase15-recovery-contract`.
- Implementation head before documentation sync: `099506a51c9e0ab62ec015bcc4d7a07c2b5948f7`.
- Recovery contracts and deterministic RecoveryManager are implemented under `backend/agent/domain/recovery.py`.
- Focused recovery + diagnosis + verification tests: **41/41 PASS**.
- Full backend: **614 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- The batch remains bounded: explicit recovery/retry/replan/Mission budgets, provider-neutral decisions, no retry loop, provider selection, TaskGraph mutation/replan, persistence, Workspace mutation, credential inspection or Action-pipeline bypass.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

### Phase 15 — Second Bounded Batch: Diagnosis Contract + DiagnosisEngine Boundary

- PR #109 — `Phase 15: bounded diagnosis contract`.
- Branch: `phase15-diagnosis-contract`.
- Implementation head before documentation sync: `0fb13dc02743f3ba7c5aaa2b71aa96b433e305aa`.
- Diagnosis contracts and deterministic DiagnosisEngine are implemented under `backend/agent/domain/diagnosis.py`.
- Focused diagnosis + verification tests: **24/24 PASS**.
- Full backend: **597 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- The batch remains bounded: no retry/recovery loop, provider selection, persistence, TaskGraph mutation/replan, Workspace mutation, credential inspection or Action-pipeline bypass.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

### Phase 15 — First Bounded Batch: Verification Contract + VerificationEngine Boundary

- PR #108 — `Phase 15: bounded verification contract and engine`.
- Branch: `phase15-verification-contract`.
- Implementation head before documentation sync: `3fc8c8bff1fa48488b8c407bf744759aab6df8cb`.
- Verification contracts and deterministic VerificationEngine are implemented under `backend/agent/domain/verification.py`.
- Focused tests: **13/13 PASS**.
- Full backend: **586 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- The batch remains bounded: no retry/recovery loop, provider selection, persistence, TaskGraph mutation, Workspace mutation, credential inspection or Action-pipeline bypass.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

### Phase 14 — Previous Validated State

Phase 13 is complete through Slice 13.7. Phase 14.1, 14.2.1, 14.2.2 and the bounded multi-attempt provider failover batch are implemented and locally validated on the current branch.

### Phase 14.1 — Provider Session Domain
- Merge commit: `8f0491babf089f096eca2fc2f65d91e7fcb98ab4`.
- ProviderSession lifecycle is bounded by ProviderSessionManager.

### Phase 14.2.1 — Provider Routing Integration
- TaskRouter remains canonical routing authority.
- Bounded routing exclusions and typed routing outcomes integrate routing with ProviderSession creation.

### Phase 14.2.2 — Provider Orchestration Runtime
- ProviderRuntimeCoordinator composes routing outcomes, ProviderSession lifecycle and ProviderExecutionBridge.
- Focused local validation: 16/16 passed; compileall PASS; git diff --check PASS.
- Cancellation failure preserves ACTIVE session state.
- Validation record: `docs/history/PHASE14_2_2_PROVIDER_ORCHESTRATION_RUNTIME_VALIDATION_2026-09-19.md`.

### Bounded Provider Failover / Multi-Attempt Orchestration
- Bounded `max_provider_attempts` and `max_failover_transitions`.
- Fresh ProviderSession per attempt with deterministic attempt indices.
- Previously attempted providers excluded from later routing.
- Failover only after terminal FAILED; COMPLETED, CANCELLED and BLOCKED do not trigger another attempt.
- TaskRouter remains the sole provider-selection authority.
- Focused validation: 22/22 passed; full backend 573 passed, 2 skipped; compileall PASS; git diff --check PASS.
- Implementation commit before documentation sync: `aeb6c98bb041e044974cadbfe0aac46611341895`.
- PR #107 merge commit: `140f90f0412e549f3be4e3b576b1064dfb51c64e`.
- Validation record: `docs/history/PHASE14_BOUNDED_FAILOVER_MULTI_ATTEMPT_VALIDATION_2026-09-19.md`.

### Slice 12.4 — Bounded Mission / Task / Provider Memory Contracts

Implementation:
- backend/agent/memory.py
- backend/tests/test_memory_contracts.py
- docs/backend/BOUNDED_MEMORY_CONTRACTS.md

Final merge/fix state:
- PR #80 implementation merge: 3069f10fb92339cec89812eb1677dc81ffcaf732
- PR #82 capacity-validation fix merge: 1cafcc1e52969f69f9dd354aacff7351108fa1b2

Validated evidence on local main:
- compileall — PASS
- focused memory contracts — 8/8 PASS
- full backend — 487/487 PASS, 2 skipped
- git diff --check — PASS

Memory boundary:
- immutable, bounded, timezone-aware, non-secret entries
- isolated Mission / Task / Provider scopes
- deterministic query and eviction
- bounded global and per-scope retention
- no execution, retry/recovery, workspace mutation, credential inspection or ExecutionEngine bypass

### Slice 12.5 — Mission Intake / Project Bootstrap Contracts

Implementation:
- backend/agent/domain/intake.py
- backend/tests/test_mission_intake_contracts.py
- docs/backend/MISSION_INTAKE_BOOTSTRAP_CONTRACTS.md

Validated evidence on local main:
- merge commit: 9d185bc2da263dd55ecce6ecb1953c1c31311354
- compileall — PASS
- focused mission intake contracts — 9/9 PASS
- full backend — 496/496 PASS, 2 skipped
- git diff --check — PASS

Boundary:
- bounded immutable intake/classification records
- explicit Project bootstrap plan
- workspace creation is only a plan signal and defaults to false
- no NLP implementation, persistence, workspace mutation, planning, routing, provider execution, retry/recovery, replan, credential inspection, or Action-pipeline bypass

## Phase 13 — Slice 13.1 Planner / Project Plan Contracts

Implementation:
- backend/agent/domain/planner.py
- backend/tests/test_planner_contracts.py
- docs/backend/PLANNER_PROJECT_PLAN_CONTRACTS.md

Merge commit: `1ee340ed238cd2985fb3f91fc0c94e99cb758693`

Status: implementation merged to main and locally validated.

Boundary:
- immutable ProjectPlanRequest / ProjectPlan
- bounded architecture rules
- explicit bounded ReplanPolicy
- canonical TaskGraph remains authoritative
- no NLP planner, scheduling, provider execution, verification, recovery, persistence, or Workspace mutation

The completed Phase 13 implementation chain is now:
- 13.1 Planner / Project Plan Contracts
- 13.2 Deterministic Project Plan Builder
- 13.3 Mission Plan Specification Compiler
- 13.4 Bounded Replan Validation
- 13.5 Bounded Semantic Planner Proposal
- 13.6 Semantic Planner Orchestration Boundary
- 13.7 Semantic Planner Plan Materialization

Final Phase 13.5 validation evidence:
- PR #95 merge: `506509459f66ebda5425ac0ea19214590135915b`
- validation-log merge: `803aec103f9eb4cb3785cb5370e5a416ec571e74`
- focused proposal tests: 10/10 PASS
- planner regression: 39/39 PASS
- full backend: 535/535 PASS, 2 skipped
- compileall: PASS
- git diff --check: PASS



### Slice 13.6 — Semantic Planner Orchestration Boundary

Implementation:
- backend/agent/domain/semantic_planner.py
- backend/tests/test_semantic_planner.py
- docs/backend/SEMANTIC_PLANNER_CONTRACTS.md

Merge commit: `84c877926bf02df26a67e6e68dc96dd44f9e6fb4` (PR #100)

Validated evidence:
- focused semantic-planner/planner regression: 38/38 PASS
- full backend: 541/541 PASS, 2 skipped
- compileall: PASS
- git diff --check: PASS

Boundary:
- validated ProjectPlanRequest enters a provider-independent SemanticPlanner protocol
- planner output is an immutable, untrusted SemanticPlannerProposal
- proposal is validated before conversion to MissionPlanSpecification
- no provider/model, execution, scheduling, persistence, credential, or Workspace side effects

### Slice 13.7 — Semantic Planner Plan Materialization

Implementation:
- backend/agent/domain/semantic_planner_materializer.py
- backend/tests/test_semantic_planner_materializer.py
- docs/backend/SEMANTIC_PLANNER_MATERIALIZATION_CONTRACTS.md

Merge commit: `a5d47ba345e36977d4536c652c188f246dc2185f` (PR #102)

Validated evidence:
- focused materialization/planner regression: 47/47 PASS
- full backend: 550/550 PASS, 2 skipped
- compileall: PASS
- git diff --check: PASS
- validation log commit: `e5e4189b1f58d8aafe1e576a495e0388145aa95e`

Boundary:
- deterministic composition: SemanticPlannerProposalValidator → MissionPlanSpecificationCompiler → ProjectPlanBuilder
- preserves Mission/Project identity, task order, acceptance criteria, explicit dependencies, architecture rules and replan policy
- fail-closed on malformed input, identity/scope mismatch, budget violation and invalid TaskGraph dependencies/cycles
- no provider/execution/scheduling/persistence/credential/Workspace side effects

The Phase 13 planner chain now terminates at a materialized ProjectPlan/TaskGraph without introducing a natural-language planner, provider execution, scheduler, recovery loop, persistence side effects, or Workspace mutation.

The next Phase 13 slice must be selected from canonical roadmap/repository/GitHub evidence rather than assumption. Implementation handoff: `docs/roadmap/PHASE13_IMPLEMENTATION_HANDOFF.md`.

## Recent Merged Changes

- PR #52 — `f8f12b313acb9c17698dd05c797626a8dd5de8` — Persian file-content parsing regression fix در `action_mapper.py`.
- PR #53 — `636c6c0ee5761e495f48bea2a44a195457a16ca` — automatic provider runtime restoration at Desktop startup.
- PR #54 — `d56283cf407b1036d031917d6ea889bcdb9acc` — Workspace Explorer responsive layout.
- PR #55 — `b0d33295d10e5688d3be59e0517e849e2d9b3c3a` — narrow Workspace Explorer header.
- PR #56 — `9e4d8813010fe7e55ba0986501311af8548d4696` — Flutter build/lifecycle layout hardening and narrow-layout regression coverage.
- PR #57 — `d6cb1bb846d744757150b4365f5006c9109061f9` — very-narrow Workspace Explorer overflow fix.
- PR #58 — `1d5ae65fed4f5558b604f1b53f8e91079e89dc68` — `LayoutBuilder`/`ParentDataWidget` misuse fix.
- PR #59 — `9d228300f931fb931d143eb498699279cb75dafc` — TaskExecutionViewer vertical-overflow fix.
- PR #60 — `1b5eb5f9ffec65e277259416012eb6f9f796bede` — **semantic IntentConverter fix for the exact Persian real-product file-content syntax**, with regression test.
- PR #63 — `8f4e7c7e7b0cfb14e938cb29d4eadd47a75e60` — opt-in real macOS Computer Use smoke test.
- PR #64 — `9c28ea359415da01a71b037cb94502d5439bdfab` — fix real smoke test PNG signature assertion.

## Real macOS Computer Use Validation — Current Evidence

On the clean local validation worktree `/Users/milad/Documents/Develop/myagent-e2e-validation`, after `git pull --ff-only origin main`, the opt-in real Computer Use smoke test was executed with the project virtual environment active:

```bash
MYAGENT_REAL_COMPUTER_USE=1 \
python3 -m unittest tests/test_macos_computer_use_real_smoke.py -v
```

Observed result:

```text
test_real_screen_and_application_lifecycle (...) ... ok

----------------------------------------------------------------------
Ran 1 test in 1.575s

OK
```

The real smoke test exercised Calculator launch, focus, screen capture, PNG signature validation, Escape key input and application cleanup. This is executable local evidence for the macOS Computer Use OS boundary, not merely mocked unit coverage.

Detailed evidence:
- `docs/history/PHASE11_MACOS_COMPUTER_USE_REAL_SMOKE_2026-09-18.md`
- PR #63 merged as `8f4e7c7e7b0cfb14e938cb29d4eadd47a75e60`
- PR #64 merged as `9c28ea359415da01a71b037cb94502d5439bdfab`

## Real Product E2E Validation — Current Evidence

On the clean local validation worktree `/Users/milad/Documents/Develop/myagent-e2e-validation`, after `git pull --ff-only origin main`, the real macOS Desktop was launched with `flutter run -d macos`.

Observed runtime evidence:

- macOS Desktop built and launched successfully.
- `AIWebView initState: https://chatgpt.com/`
- provider WebView page started and finished loading.
- the exact natural-language task was submitted:
  `یک فایل به نام MYAGENT_REAL_TEST.md در workspace فعلی ایجاد کن و داخل آن بنویس: MyAgent real product test passed.`
- Backend task history contains the latest observed request `3e092c1c-0983-4b20-b31e-6b593a9f00c5` with `status: completed` and message `Task completed successfully`.
- The default workspace resolved by `backend/agent/workspace.py` is `/Users/milad/Documents/Develop/test`.
- Physical verification confirmed `/Users/milad/Documents/Develop/test/MYAGENT_REAL_TEST.md` exists.
- `cat /Users/milad/Documents/Develop/test/MYAGENT_REAL_TEST.md` returned exactly `MyAgent real product test passed.`.
- The previous identical requests that failed before PR #60 remain historical failures and are not overwritten.

The real Product E2E success slice is now verified at both task-lifecycle and physical-artifact levels.

## Known Separate Runtime Observation

`Failed to foreground app; open returned 1` still appears during `flutter run -d macos`. It is treated as a separate macOS foregrounding/runtime observation and has not been shown to block the successful task execution or the real Computer Use smoke test.

## Phase 12 — Completed Slices

### Slice 12.1 — Mission / Project / Task / TaskGraph

Slice 12.1 با contractهای immutable و bounded برای Project، Mission، Task و TaskGraph تکمیل و validation شد.

Validation evidence:
- 16 focused tests passed.
- Full backend regression at that milestone: 454 tests passed, 2 skipped.
- docs/backend/MISSION_TASK_DOMAIN_CONTRACTS.md

### Slice 12.2 — Dynamic Provider Intelligence + Health/Quota Lifecycle

Slice 12.2 نیز تکمیل و validation شد.

پیاده‌سازی:
- CapabilityEvidence
- CapabilityProfile
- CapabilityProfileBuilder
- ProviderCapabilityRegistry
- ProviderHealth / ProviderHealthTracker
- ProviderQuota / ProviderQuotaTracker

Contract boundaries:
- evidence و registry bounded هستند.
- profile generation deterministic و evidence-based است.
- secrets/tokens/cookies در این records ذخیره نمی‌شوند.
- RATE_LIMITED / COOLDOWN تا probe موفق routable نیستند.
- authentication recovery explicit است.
- quota exhausted تا reset routable نیست.
- public exports قبلی agent.providers حفظ شده‌اند.

Validation evidence روی سیستم محلی:
- python -m compileall -q agent api core main.py — PASS
- python -m unittest tests.test_provider_intelligence_health_quota -v — 17/17 PASS
- python -m unittest discover -s tests -p 'test_*.py' — 471/471 PASS, 2 skipped
- git diff --check — PASS

جزئیات کامل در:
- docs/backend/PROVIDER_INTELLIGENCE_HEALTH_QUOTA.md
- docs/history/VALIDATION_LOG.md

## Phase 12 — Slice 12.3 Implementation Merged

Slice 12.3 — Task-level Dynamic Routing Contract — implementation و focused regression coverage در **PR #79** به main merge شده است.

پیاده‌سازی:
- TaskRoutingRequirements
- RoutingPolicy
- RoutingCandidate
- RoutingDecision
- TaskRouter
- deterministic capability/reliability/latency scoring

### Phase 19 — Batch 8 Completed

- PR #198 merged as `c450aaeb969deca5a7727444eed52c6f8b23b546`.
- Validated head: `ec414073a8e1ac4af08cd6481dfb01359ec1d887`.
- Verification → Diagnosis → bounded Recovery → Retry/Replan Integration is now composed through `VerificationDiagnosisRecoveryLoop`.
- Local validation: **69/69 focused PASS; 1021/1021 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.
- Retry/replan remain bounded integration decisions and are not executed by the loop.
- Contract: `docs/backend/VERIFICATION_DIAGNOSIS_RECOVERY_REPLAN_LOOP_CONTRACT.md`.
- Validation history: `docs/history/PHASE19_BATCH8_VERIFICATION_DIAGNOSIS_RECOVERY_REPLAN_2026-09-22.md`.
- **Next: Batch 9 — Local Intelligence Runtime.**


### Phase 19 — Batch 9 Completed

- PR #199 merged as `d11fd0f51bf28ba9323bc85f5a19acdbec0a54ad`.
- Validated head: `1849278022c87fec27c7f58cf92eb5da00b6609d`.
- `DeterministicLocalIntelligenceRuntime` is now the first concrete implementation behind the replaceable `IntelligenceRuntime` contract.
- Explicit mission intent with acceptance criteria produces a bounded proposal; unsupported ambiguity and project/task scope return `CLARIFY`.
- Local validation: **42/42 focused PASS; 1031/1031 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/LOCAL_INTELLIGENCE_RUNTIME_CONTRACT.md`.
- ADR: **ADR-027 — Deterministic Local Intelligence Runtime**.
- **Next: Batch 10 — Autonomous Product E2E Acceptance.**


### Phase 19 — Batch 10 Completed / Phase 19 Closed

- PR #200 merged as `4cfa94c0a2be7051a32cfc7aeaa813e3bb95b3df`.
- Validated implementation head: `204a4606acf1a85a71a56ba7e0f816e14d9cc947`.
- `AutonomousProductE2EAcceptanceBoundary` composes the representative path from bounded `MissionIntakeRequest` through deterministic local Intelligence, canonical Mission/Project/ProjectPlan/TaskGraph materialization, existing Software Factory Mission/TaskGraph E2E, and terminal Mission completion acceptance.
- The deterministic local runtime emits `MissionStatus.ACTIVE`, satisfying the existing completion-finalization precondition; finalization produces terminal `COMPLETED` evidence.
- Local validation: **19/19 focused PASS; 1033/1033 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.
- One non-fatal Python 3.14 `ResourceWarning` from implicit `TemporaryDirectory` cleanup was observed.
- Contract: `docs/backend/AUTONOMOUS_PRODUCT_E2E_ACCEPTANCE_CONTRACT.md`.
- ADR: **ADR-028 — Autonomous Product E2E Acceptance Composition**.
- History: `docs/history/PHASE19_BATCH10_AUTONOMOUS_PRODUCT_E2E_ACCEPTANCE_2026-09-22.md`.
- **Phase 19 is closed. Phase 20 is the next phase.**
