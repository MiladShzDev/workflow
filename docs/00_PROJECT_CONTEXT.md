## Canonical Current State — 2026-09-23

### Phase 21 — Batch 21.5 Current State

- Batch: **21.5 — Persistent Project Execution State**.
- Validated implementation head: `324f0e666d63a5abd62827b6befe9a7eef572ba8`.
- PR #213: `Phase 21.5 — Persistent Project Execution State`.
- Local validation: **28/28 focused PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_EXECUTION_STATE_CONTRACT.md`.
- Next milestone: **Batch 21.6 — Task → Executable Operation Binding**.


Phase 21 — **Autonomous Project Execution & Product Construction** is the active implementation phase.

Current milestone: **Batch 21.5 — Persistent Project Execution State — COMPLETED locally and pending merge.**
- PR #209 (Batch 21.1) merged to `main` at `09e829ab037f4a1604f6658ddb92fe2638fd69bb`.
- PR #210 (Batch 21.2) squash-merged to `main` at `63bd14cd698a6debe83857adb6b4dd8ee4bbc5ab`.
- PR #211 (Batch 21.3) squash-merged to `main` at `d8002d1afdb712b3a23c89b17c2b79dee6713819`.
- PR #212 (Batch 21.4) squash-merged to `main` at `0ff315eef5cccc0c0a49c9e881ea6c9aa72d5d09`.
- Batch 21.4 validated implementation head: `b66693ba97104525d9b9fe8d9b379895903e3930`.
- Batch 21.4 local validation: **14/14 PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_EXECUTION_MODEL_CONTRACT.md`.
- Scope: bounded deterministic Phase/Batch/Task grouping above the canonical TaskGraph; exact task coverage; deterministic ordering; and dependency-order consistency without introducing execution authority.
- No persistent execution state, executable-operation binding, capability routing, provider execution, verification/recovery loop, or Workspace mutation was introduced.
- Next milestone: **Batch 21.5 — Persistent Project Execution State**.
- Canonical roadmap: `docs/roadmap/PHASE21_AUTONOMOUS_PROJECT_EXECUTION.md`.

Phase 20 remains a prior validation/gap-discovery phase. Phase 21 addresses the project-construction execution gap through bounded workspace, planning, task execution, state, routing and verification slices.

## Phase 18 — Batch 33: Negative-Path Application E2E Acceptance — Completed

Batch 33 closed the negative-path acceptance gap after Batch 32 by exercising failure, blocked-routing and recoverable-verification outcomes through the real application/runtime/domain composition without false completion.

Post-merge correction:
- stopped/partial TaskGraph evidence remains outside Mission completion admission;
- direct Mission completion admission remains fail-closed;
- admitted Mission identity is preserved by Project E2E results;
- finalized completion remains separately observable.

Final validation after PR #190:
- **17/17 targeted Mission/Project/application E2E PASS**
- **955/955 full backend PASS, 2 skipped**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**
- PR #175 squash-merged at `ae23386291cab65953dfdd7b8d67cb14c491cc70`
- PR #190 merged at `87b694b9f78e75a7c42c35b4c507dfab8dd3ce73`
- Validation history: `docs/history/PHASE18_BATCH33_NEGATIVE_PATH_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`

No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: **Phase 18 is formally CLOSED. Batch 33 remains the final defined implementation/acceptance batch.**

Closure record: `docs/history/PHASE18_CLOSURE_2026-09-21.md`.
## Phase 18 — Batch 32: Integrated Application E2E Acceptance — Completed

Batch 32 adds the first integrated acceptance evidence that traverses the canonical Software Factory application submission path from admitted Mission / Project / ProjectPlan / TaskGraph through terminal completion using the existing application/runtime/domain E2E composition. The batch is test-only and introduces no new production authority.

Acceptance path:
`Mission / Project / ProjectPlan / TaskGraph → TaskInputBinding → ApplicationSubmission → Preparation / Invocation / UseCase / Caller / EntryPoint → Runtime → Project E2E → Mission E2E → TaskGraph E2E → Routing → Provider Execution → Action Execution → Project Lifecycle → Verification → Artifact → Completion`.

Validation:
- Local integrated application regression: **47/47 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- PR #173 squash-merged at `0750f4fcb6775212effcb687505495176e612047`.
- Validated implementation head: `11fc1bbb0f360de35281eccf0126cd32c788f54`.
- History: `docs/history/PHASE18_BATCH32_INTEGRATED_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`.

The acceptance verifies Mission / ProjectPlan / task identity preservation, the ordered terminal stages, and final `completed` status. External provider transport and deterministic lifecycle execution are test doubles; the application/domain composition remains real.

The initial acceptance-test mismatch against `TaskRoutingRequirements` was corrected from `capabilities` to the actual `required_capabilities` field. No production code changed for the correction.

No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: **Phase 18 remains active; Batch 32 is closed after implementation merge and local validation. The next batch must be selected only after fresh repository/code/contract inspection.**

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

Batch 24 — Software Factory Application Use-Case Caller — is implemented, validated and merged to main.

- PR #155 merged: `9781522fe7ab5a55efd0b26a51642e39994085dd`.
- Focused tests: **28/28 PASS**.
- Full backend: **913 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Canonical path: `SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.
- Existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` remains unchanged.
- No new orchestration authority was introduced.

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

- PR: #149
- Final PR head: `4457fe7bb6726676e49198f3a011de21edbbafaf`
- Merge commit: `ed45ae5d23e27789c95bec028b5942735c4f86f7`
- Focused runtime tests: **2/2 PASS**
- Phase 18 related regression: **49/49 PASS**
- Compileall: **PASS**
- Git diff check: **PASS**
- Contract: `docs/backend/SOFTWARE_FACTORY_RUNTIME_INTEGRATION_BOUNDARY_CONTRACT.md`
- Validation record: `docs/history/PHASE18_BATCH21_RUNTIME_INTEGRATION_BOUNDARY_2026-09-21.md`

Canonical boundary:
`SoftwareFactoryProjectE2ECompositionBoundary → SoftwareFactoryRuntimeBoundary → application caller`.

Batch 21 is an application/runtime adapter only. It preserves the existing Project E2E composition authority and introduces no new planner, provider, Action, scheduler, verification, recovery, artifact, completion, persistence or Workspace mutation authority.

Current state: Phase 18 remains active pending fresh repository/code/contract inspection for the next bounded scope.

## Phase 18 — Batch 20 Current Validated State — 2026-09-21

Phase 18 Batch 20 — Project E2E Composition — is implemented, locally validated and merged to main.

- PR: #148
- Final PR head: `093c238f3a739618df802ed7dd789b65c523f22c`
- Merge commit: `af3863ed8af2fa386e8d767eabb976d41914d9ba`
- Focused Batch 20: **5/5 PASS**
- Phase 18 related regression: **45/45 PASS**
- Compileall: **PASS**
- Git diff check: **PASS**
- Contract: `docs/backend/SOFTWARE_FACTORY_PROJECT_E2E_COMPOSITION_CONTRACT.md`
- Validation record: `docs/history/PHASE18_BATCH20_PROJECT_E2E_COMPOSITION_2026-09-21.md`

Canonical composition:
`Mission E2E Composition → Project Completion Admission → Project Completion Finalization`.

Batch 20 reuses the existing Mission E2E, Project Completion Admission and Project Completion Finalization authorities. It preserves exact Mission / Project / ProjectPlan evidence linkage and introduces no new scheduler, execution, verification, recovery, persistence, provider or Workspace mutation authority.

Current state: Phase 18 remains active pending fresh repository/code/contract inspection for the next bounded scope.

## Phase 18 — Batch 14 Current Validated State — 2026-09-20

Phase 18 Batch 14 — Integrated Acceptance Evidence — is implemented, locally validated and merged to main.

- PR: #141
- Merge commit: 6b90d177675ce955ed3f290e4cf802e0ce493169
- Focused acceptance-evidence + E2E + contract validation: 11/11 PASS
- Focused acceptance/verification regression: 32/32 PASS
- Full backend: 859 PASS, 2 skipped
- Compileall: PASS
- Git diff check: PASS
- Contract: docs/backend/SOFTWARE_FACTORY_ACCEPTANCE_EVIDENCE_CONTRACT.md
- Validation record: docs/history/PHASE18_BATCH14_ACCEPTANCE_EVIDENCE_VALIDATION_2026-09-20.md

Canonical composition:
ProjectLifecycleExecutor / canonical Action result → bounded acceptance-evidence adapter → existing VerificationEngine → existing ArtifactManager → existing CompletionBoundary.

The adapter derives evidence only from explicitly bound operation-result facts or explicit external evidence. Verification, artifact registration and completion remain owned by their existing authorities.

No scheduler, parallel executor, autonomous retry loop, second verifier, second artifact registry, direct filesystem reads by the adapter, persistence authority, TaskGraph/ProjectPlan mutation, automatic recovery restart or duplicate provider/action execution authority was introduced.

Current state: Phase 18 Batch 14 is merged. The next Phase 18 batch must be selected from fresh repository/code/contract inspection rather than assumed from batch numbering.
## Phase 18 — Batch 10 Current Validated State — 2026-09-20

Phase 18 Batch 10 is implemented and locally validated on `phase18-batch10-completion-contract`; PR #133 is open and remains draft pending merge decision.

- Validated implementation head: `24b81cb2cb793a261b5f4ff83f02162a413198e3`.
- Focused completion tests: **8/8 PASS**.
- Artifact + completion regression: **13/13 PASS**.
- Full backend: **840 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_COMPLETION_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH10_COMPLETION_COMPOSITION_VALIDATION_2026-09-20.md`.

Canonical final composition boundary:
`SoftwareFactoryArtifactResult → SoftwareFactoryCompletionBoundary → successful COMPLETION stage → terminal SoftwareFactoryRun`.

The boundary admits only successful artifact evidence and does not introduce a second completion authority. Existing `SoftwareFactoryRun.terminal_status` derives `COMPLETED` from the successful `COMPLETION` stage.

No scheduler, executor, recovery loop, verification authority, persistence, filesystem mutation or artifact-discovery authority is introduced by Batch 10.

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

Canonical composition:
`SoftwareFactoryDiagnosisResult → RecoveryManager → RecoveryIntegrationBoundary → RECOVERY`.

Recovery remains bounded and intent-only at this boundary; actual retry/replan execution is outside Batch 8B.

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

## Phase 18 — Batch 6: Project Lifecycle → Verification Composition — Current Branch Validation — 2026-09-20

Phase 18 Batch 6 is implemented and locally validated on `phase18-batch6-verification-composition`; it is not yet merged to `main`.

- Validated implementation head: `3eaa5f6ac19f42edde2acb3d3f48425f62c3b2ae`.
- Focused Batch 6: **9/9 PASS**.
- Phase 18 composition regression: **36/36 PASS**.
- Full backend: **786 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_VERIFICATION_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH6_VERIFICATION_COMPOSITION_VALIDATION_2026-09-20.md`.

The bounded composition is:
`SoftwareFactoryProjectLifecycleResult → VerificationInput → VerificationEngine → VerificationResult → VERIFICATION evidence`.

The existing `VerificationEngine` remains the sole verification authority. Batch 6 does not execute RecoveryManager, retry/failover, ArtifactManager or Completion.

## Phase 18 — Batch 5: Project Lifecycle Composition — Current Branch Validation — 2026-09-20

Phase 18 Batch 5 is implemented and locally validated on `phase18-batch5-project-lifecycle-composition`; it is not yet merged to `main`.

- Validated implementation head: `79c0e46a7f601a8f9b556ab856297f1fc533cff9`.
- Focused Batch 5: **4/4 PASS**.
- Phase 18 composition regression: **27/27 PASS**.
- Full backend: **777 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_PROJECT_LIFECYCLE_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH5_PROJECT_LIFECYCLE_COMPOSITION_VALIDATION_2026-09-20.md`.

The bounded composition is:
`SoftwareFactoryActionExecutionResult → ProjectLifecycleState(READY) → ProjectLifecycleComposer → ProjectLifecycleExecutor → canonical ActionExecutor / ProcessManager → PROJECT_LIFECYCLE evidence`.

Existing Phase 16 lifecycle and canonical execution authorities remain authoritative. No scheduler, duplicate execution authority, provider retry/failover authority, verification/recovery loop, persistence, TaskGraph/ProjectPlan mutation or direct Workspace mutation was introduced.

This is branch-local validated state pending PR creation/merge; `main` remains the source of the merged project state until closure.

## Phase 18 — Batch 4: Provider Response → Canonical Action Execution Composition — Completed / Locally Validated

Batch 4 is locally validated and ready for PR.

- Branch: `phase18-batch4-action-execution-composition`.
- Validated implementation head: `80ca1b707f840894eff9c5d52163c133ea8bbd6e`.
- Focused validation: **4/4 PASS**.
- Full backend: **773 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE18_BATCH4_ACTION_EXECUTION_COMPOSITION_VALIDATION_2026-09-20.md`.
- Contract: `docs/backend/SOFTWARE_FACTORY_ACTION_EXECUTION_COMPOSITION.md`.

Boundary:
`Provider Response → ActionExtractor → canonical ActionExecutor → Action Execution evidence`

The boundary requires successful provider execution with a structured response, extracts canonical actions through the existing ActionExtractor, and executes them sequentially through the existing ActionExecutor. No second Action execution authority, scheduler, provider-selection/retry authority, Workspace bypass or persistence layer was introduced.

**Next scope:** Phase 18 Batch 5 must be selected from fresh repository/code/contract evidence; do not assume the next composition boundary.

## Phase 18 — Batch 3: Provider Execution Composition — Completed / Locally Validated

Batch 3 is locally validated and ready for PR.

- Branch: `phase18-batch3-provider-execution-composition`.
- Validated implementation head: `be63ba0c4ec1798cd83681463e9cffe10056b7f1`.
- Focused composition/routing/runtime/session validation: **41/41 PASS**.
- Full backend: **769 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE18_BATCH3_PROVIDER_EXECUTION_COMPOSITION_VALIDATION_2026-09-20.md`.

Boundary:
`SoftwareFactoryRun → Task → SoftwareFactoryRoutingBoundary → ProviderRuntimeCoordinator → ProviderExecutionBridge`

The boundary consumes the real Batch 2 routing result, delegates execution to the existing runtime/failover authority, preserves execution identity, and records terminal execution outcomes explicitly. It does not introduce a second provider-selection/retry authority, scheduling, Action execution, TaskGraph/ProjectPlan mutation, Workspace mutation or persistence.

**Next scope:** Phase 18 Batch 4 must be selected from fresh repository/code/contract evidence; do not assume the next composition boundary.

## Phase 18 — Batch 2: Routing Composition — Completed / Locally Validated

PR #123 (`phase18-batch2-routing-composition`) is locally validated and ready for merge.

- Final validated head: `38823d436a3906ac51425f7221c1467e226475c2`.
- Focused composition/routing/runtime/session validation: **37/37 PASS**.
- Full backend: **765 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE18_BATCH2_ROUTING_COMPOSITION_VALIDATION_2026-09-20.md`.

Boundary:
`SoftwareFactoryRun → Task → SoftwareFactoryRoutingBoundary → ProviderRoutingCoordinator → TaskRouter → ProviderRoutingOutcome`

The boundary preserves Mission/Project/Task/request identity, records successful and blocked ROUTING evidence, and leaves provider execution, scheduling, retry/failover, TaskGraph/ProjectPlan mutation, Workspace mutation and persistence outside its authority.

**Next scope:** Phase 18 Batch 3 must be selected from fresh repository/code/contract evidence; do not assume the next composition boundary.

## Phase 17 — Batch 7: Bounded Computer Use Execution Orchestration — Locally Validated

PR #120 (`phase17-batch7-execution-orchestration`) is locally validated and awaiting PR closure/merge.

Evidence:
- Validated implementation/documentation head: `02621c812d92ca13f94e1ddcf43d5384a1130967`
- Focused validation: **37/37 PASS**
- Full backend: **744 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validation record: `docs/history/PHASE17_BATCH7_EXECUTION_ORCHESTRATION_VALIDATION_2026-09-20.md`

Boundary:
`WorkflowRequest → bounded sequential orchestration → ActionProtocol/ActionValidator/ActionExecutor → ComputerUseEngine → trusted platform adapter`

`RUN_PROCESS` remains behind the existing `TerminalProcessBoundary → ProcessManager` authority.

The complete workflow is validated/transformed before any action executes; execution is sequential and bounded by total/remaining timeout budgets; unsuccessful, cancelled and timed-out workflows terminate; unsupported capabilities fail closed. No second execution authority, scheduler, retry/recovery loop, provider-selection authority, Workspace authority or direct platform/process authority was introduced.

## Current Phase

**Phase 17 — General Computer & IDE Agent**

Phase 16 is complete and locally validated. Phase 17 Batches 1–7 are now locally validated; Batches 1–4 are merged to main and Batches 5–7 remain pending PR closure/merge.

Canonical handoff: `docs/roadmap/PHASE17_IMPLEMENTATION_HANDOFF.md`.
Canonical current-phase record: `docs/roadmap/CURRENT_PHASE.md`.

## Phase 17 — Batch 5: IDE-Agnostic Workflow Composition — Locally Validated

PR #119 (`phase17-batch5-ide-workflow-composition`) has passed the authoritative local validation.

Evidence:
- Validated implementation head before documentation sync: `d2700222fa1207d92057a7da287c47ebd5b8ca2c`
- Focused Batch 5 + terminal/process regression: **32/32 PASS**
- Full backend: **739 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validation record: `docs/history/PHASE17_BATCH5_IDE_WORKFLOW_COMPOSITION_VALIDATION_2026-09-19.md`

Boundary:
`Workflow Intent → bounded workflow composition → ActionProtocol/ActionExecutor → ComputerUseEngine → trusted adapter`

Process steps remain:
`Workflow → RUN_PROCESS → TerminalProcessBoundary → ProcessManager`

The composer validates/translates the complete workflow before execution, executes sequentially, stops on failure, bounds effective step timeouts by the remaining workflow budget, and fails closed for unsupported capabilities. It does not introduce a second execution authority, TaskGraph/workflow graph, scheduler, planner, retry/recovery loop, provider selection, Workspace authority or direct platform/process access.

Cancellation remains inherited from the existing request/execution lifecycle; Batch 5 does not add a new cancellation API.

The local validation run modified generated JSON fixtures under `backend/data/`; these are test-run artifacts and are not part of the implementation.

## Current Phase

**Phase 17 — General Computer & IDE Agent**

Phase 16 is complete and locally validated. Phase 17 Batches 1–5 are now locally validated; Batches 1–4 are merged to main and Batch 5 is ready for PR closure/merge.

Canonical handoff: `docs/roadmap/PHASE17_IMPLEMENTATION_HANDOFF.md`.
Canonical current-phase record: `docs/roadmap/CURRENT_PHASE.md`.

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

## Phase 17 — Batch 2: General Screen Observation Boundary — Completed

PR #116 (`phase17-batch2-screen-observation`) Batch 2 is locally validated.

Implemented boundary:
`ScreenObservationRequest → ScreenObservationEngine → trusted MacOSScreenObservationAdapter → existing MacOSScreenObserver`.

Evidence:
- Focused screen observation validation: **6/6 PASS**
- Existing Computer Use regression: **21/21 PASS**
- Combined focused validation: **27/27 PASS**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validation record: `docs/history/PHASE17_BATCH2_SCREEN_OBSERVATION_VALIDATION_2026-09-19.md`

The existing `READ_SCREEN` action now crosses the observation boundary while the existing Computer Use execution authority remains canonical. The boundary is typed, bounded and provider-neutral; no arbitrary command execution, permission escalation, OCR, Workspace mutation or second execution authority was introduced.

## Phase 16 — Batch 7 Completion

PR #114 (`phase16-project-lifecycle-contract`) Batch 7 is locally validated.

Implemented boundary:
`ProjectBootstrapPlan → ProjectBootstrapIntegrator → WorkspaceManager + ProjectManager → ProjectLifecycleComposer → READY / FAILED`.

Evidence:
- Focused bootstrap validation: **8/8 PASS**
- Phase 16 lifecycle/bootstrap regression: **55/55 PASS**
- Full backend: **697 PASS, 2 skipped**
- Compileall: **PASS**
- Git diff check: **PASS**
- Validation record: `docs/history/PHASE16_BATCH7_PROJECT_BOOTSTRAP_INTEGRATION_VALIDATION_2026-09-19.md`

Boundary remains bounded: no automatic resume, process reattachment, scheduling, provider selection, retry/recovery loop, credential recovery, TaskGraph/ProjectPlan mutation, Workspace mutation or second execution/verification authority.

## Phase 17 Batch 1 — Application / Window Discovery Boundary — Completed

- Branch: `phase17-general-computer-ide`.
- PR: #115.
- Validated implementation head: `94f5794cdbe6261f234a8282573e53917398c50d`.
- Focused discovery: **8/8 PASS**.
- Computer Use regression: **20/20 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE17_BATCH1_APPLICATION_WINDOW_DISCOVERY_VALIDATION_2026-09-19.md`.
- Boundary is typed, bounded, deterministic, provider-neutral and fail-closed; Workspace remains outside the discovery authority.

## Current Phase

**Phase 17 — General Computer & IDE Agent**

Phase 16 is complete and locally validated. Batches 1–7 are closed. Phase 17 is the next roadmap phase.

Canonical Phase 16 closure: `docs/history/PHASE16_CLOSURE_2026-09-19.md`.
Canonical roadmap: `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`.

## Current Phase

**Phase 17 — General Computer & IDE Agent**

Phase 16 is complete and locally validated. **Phase 17 is the current implementation phase; Batches 1–3 are implemented and locally validated.**

Next bounded batch: **Terminal / Process Interaction Integration**.

Canonical handoff: `docs/roadmap/PHASE16_IMPLEMENTATION_HANDOFF.md`.

# MYAGENT — Project Context

> **Canonical entrypoint for project documentation.** وضعیت واقعی Repository بر هر مستند یا فرض قبلی اولویت دارد.

## Documentation Architecture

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

## Reading Order

1. `00_PROJECT_CONTEXT.md` — وضعیت، اصول و navigation
2. `01_PRODUCT_VISION.md` — هدف محصول و scope
3. `02_SYSTEM_ARCHITECTURE.md` — معماری canonical
4. `03_ARCHITECTURE_DECISIONS.md` — تصمیمات معماری الزام‌آور
5. Contractهای backend/protocols — interface و invariantها
6. `roadmap/CURRENT_PHASE.md` — کار جاری
7. `history/VALIDATION_LOG.md` — شواهد validation
8. `history/CHANGELOG.md` — تاریخچه تغییرات

## Non-Negotiable Rules

- Provider مستقیماً Workspace را mutate نمی‌کند.
- هیچ خروجی خام LLM مستقیماً اجرا نمی‌شود.
- مسیر execution: `LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace`.
- Workspace boundary، path traversal و symlink escape باید enforce/reject شوند.
- command execution امن و بدون `shell=True` غیرضروری است.
- Actionها whitelist و validate می‌شوند.
- Multi-Provider bounded است و Action فقط یک‌بار و فقط از winner اجرا می‌شود.
- cancellation، timeout و concurrency بخشی از lifecycle contract هستند.
- تعداد taskهای queued/running در RequestWorker نیز bounded است.
- API نباید rejection یا failure را به‌صورت false success گزارش کند.
- هیچ checkbox بدون evidence واقعی تکمیل محسوب نمی‌شود.

## Current State

Phase 16 is complete and locally validated. **Phase 17 is closed on main.**

Phase 17 implementation is reconciled across Batches 1–7. The closure gate is recorded in `docs/history/PHASE17_CLOSURE_2026-09-20.md` and distinguishes local contract/regression evidence from real macOS OS-level evidence.

Current main at closure preparation: `5c3b244cab48bfae2674e0dd9f9844083f08d7bd`.

The next scope is **Phase 18**, not a Phase 17 Batch 8. Unsupported Computer Use actions remain intentionally fail-closed until separately implemented and accepted.


Phase 13 is complete through Slice 13.7. Phase 14.1, Phase 14.2.1, Phase 14.2.2 and bounded multi-attempt provider failover are complete and locally validated. **Phase 15 is complete and Phase 16 is now the current implementation phase.**

## Phase 16 — Current Implementation State

Phase 16 is complete and locally validated. **Phase 17 is now the current implementation phase.**

Canonical handoff: `docs/roadmap/PHASE16_IMPLEMENTATION_HANDOFF.md`.

### Phase 16 — Batch 5 Completed

- PR #114 — `Phase 16: project lifecycle and resumable checkpoint contracts`.
- Branch: `phase16-project-lifecycle-contract`.
- Bounded project operation execution is implemented through the existing Action/Process boundary.
- BUILD/TEST/LINT/FORMAT operation mappings are deterministic and typed.
- Lifecycle success/failure transitions are integrated; cancellation delegates to ProcessManager.
- Focused validation: **31/31 PASS**.
- Full backend: **664 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- No artifact persistence, provider selection, scheduling, retry/recovery loop or second execution authority was introduced.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

## Current Phase

**Phase 15 — Autonomous Execution & Recovery**

Phase 14 is closed and locally validated. Phase 15 Batches 1–4 (Verification, Diagnosis, Recovery and Recovery Integration) are implemented and locally validated.

Canonical handoff: `docs/roadmap/PHASE15_IMPLEMENTATION_HANDOFF.md`.

## Phase 15 — Fourth Bounded Batch Completed

### Recovery Integration Boundary

- PR #111 — `Phase 15: recovery integration boundary`.
- Branch: `phase15-integration-boundary`.
- Validated implementation head: `86b1a155204529a779d11f9ac53add7c7c5dae32`.
- Added explicit `request_id` propagation through Diagnosis/Recovery and typed immutable retry/replan request translation.
- `RecoveryIntegrationBoundary` is intent-only; Phase 14 remains provider-selection authority and Phase 13 remains replan validation/materialization authority.
- Focused integration + recovery + diagnosis + verification validation: **48/48 tests passed**.
- Full backend validation: **621 tests passed, 2 skipped**.
- Compileall: **PASS**.
- `git diff --check`: **PASS**.
- No retry/replan loop, provider selection, TaskGraph/ProjectPlan mutation, persistence, Workspace mutation, credential inspection or Action-pipeline bypass was introduced.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

## Phase 15 — Third Bounded Batch Completed

### Recovery Contract + RecoveryManager Boundary

- PR #110 — `Phase 15: bounded recovery contract`.
- Branch: `phase15-recovery-contract`.
- Implementation head before documentation sync: `099506a51c9e0ab62ec015bcc4d7a07c2b5948f7`.
- Typed immutable contracts: `RecoveryPolicy`, `RecoveryInput`, `RecoveryDecision`, `RecoveryBudgetConsumption`.
- `RecoveryManager` is deterministic, bounded, fail-closed and provider-neutral.
- Explicit recovery/retry/replan/Mission budgets are enforced.
- Focused recovery + diagnosis + verification validation: **41/41 tests passed**.
- Full backend validation: **614 tests passed, 2 skipped**.
- Compileall: **PASS**.
- `git diff --check`: **PASS**.
- No retry loop, TaskRouter invocation, provider selection/replacement, TaskGraph mutation/replan, planner invocation, persistence, Workspace mutation, credential inspection or Action-pipeline bypass was introduced.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

## Phase 15 — Second Bounded Batch Completed

### Diagnosis Contract + DiagnosisEngine Boundary

- PR #109 — `Phase 15: bounded diagnosis contract`.
- Branch: `phase15-diagnosis-contract`.
- Implementation head before documentation sync: `0fb13dc02743f3ba7c5aaa2b71aa96b433e305aa`.
- Typed immutable contracts: `DiagnosisInput`, `DiagnosisResult`, `DiagnosisCategory`, `DiagnosisExecutionStatus`.
- `DiagnosisEngine` is deterministic, identity-preserving and fail-closed.
- Focused diagnosis + verification validation: **24/24 tests passed**.
- Full backend validation: **597 tests passed, 2 skipped**.
- Compileall: **PASS**.
- `git diff --check`: **PASS**.
- No retry/recovery loop, provider selection, TaskGraph mutation/replan, persistence, Workspace mutation, credential inspection or Action-pipeline bypass was introduced.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

## Phase 15 — First Bounded Batch Completed

### Verification Contract + VerificationEngine Boundary

- PR #108 — `Phase 15: bounded verification contract and engine`.
- Branch: `phase15-verification-contract`.
- Implementation head before documentation sync: `3fc8c8bff1fa48488b8c407bf744759aab6df8cb`.
- Typed immutable contracts: `VerificationInput`, `VerificationEvidence`, `VerificationResult`, `VerificationStatus`.
- `VerificationEngine` is deterministic, identity-preserving and fail-closed.
- Task acceptance criteria remain authoritative; evidence is bounded and deterministically ordered.
- Focused validation: **13/13 tests passed**.
- Full backend validation: **586 tests passed, 2 skipped**.
- Compileall: **PASS**.
- `git diff --check`: **PASS**.
- No retry/recovery loop, provider selection, persistence, TaskGraph mutation, Workspace mutation, credential inspection or Action-pipeline bypass was introduced.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

## Previous Phase — Phase 14 — Provider Session and Orchestration Runtime

Phase 12 Slices 12.1 through 12.5 are complete and validated. Phase 13 Slice 13.1 — Planner / Project Plan Contracts — is implemented, merged, and locally validated.

### Phase 13 — Slice 13.1

Implementation:
- `backend/agent/domain/planner.py`
- `backend/tests/test_planner_contracts.py`
- `docs/backend/PLANNER_PROJECT_PLAN_CONTRACTS.md`

Merge commit: `1ee340ed238cd2985fb3f91fc0c94e99cb758693`

Boundary:
- immutable ProjectPlanRequest / ProjectPlan
- bounded architecture rules
- explicit bounded ReplanPolicy
- canonical TaskGraph remains authoritative
- no NLP planner, scheduling, provider execution, verification, recovery, persistence, or Workspace mutation

Status: implementation merged to main and locally validated.

### Phase 8 Closure
Phase 8 — Production Hardening is complete. Its backend CI, failure-path, resource-limit, and Task API queue-saturation evidence is recorded in the roadmap and validation history.

### Phase 9 Closure

Phase 9 — Desktop ↔ Backend Integration & E2E Hardening is complete.

Key validated outcomes:
- Task API identity and lifecycle handling validated.
- Desktop bridge input contract validated.
- Desktop bridge lifecycle, timeout and cancellation validated.
- Backend cancellation propagation validated.
- Timeout and failure terminal states remain truthful.
- Backend CI and Desktop local validation passed.

Backend CI Run `34611589485` passed with **140 tests**. Local Desktop validation passed with `flutter analyze` and **16/16 tests**.

### Phase 10 Objective

Connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior. Phase 10 also records evidence-backed Desktop surface hardening discovered through repository inspection without inventing a new backend protocol.

### Latest Validated Phase 10 Batches

#### AIWebViewManager Lifecycle Generation Hardening

**Status:** Complete and validated.

Concrete gap:
- Async controller/provider registration could continue after `disconnect()` or `dispose()` and restore stale runtime state.

Implemented:
- Per-provider lifecycle generations.
- Explicit disposed-state guard.
- Generation checks around asynchronous controller update and provider registration.
- Cleanup of stale controller/bridge state when lifecycle changes.

Implementation commit: `dc07b81b67b33a677786831d9e9f9d0dfe55cad7`.
Test commit: `1d8d7bd53e1956e0a8122880f95c00622d1e7b22`.

Validation:
- `flutter test test/webviews/ai_webview_manager_test.dart` — **4/4 passed**.
- `flutter test` — **139/139 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

#### ProviderPanel / WorkspaceExplorer Lifecycle Hardening

**Status:** Complete and validated.

Concrete gaps:
- `ProviderPanel` did not dispose its owned `AIWebViewManager`.
- `WorkspaceExplorer` lacked a generation guard for asynchronous file-open responses.

Implementation:
- `ProviderPanel.dispose()` now disposes its owned manager.
- `WorkspaceExplorer._openFile()` uses a selection generation so stale file responses cannot replace a newer selection.

Implementation commits: `dc33b1f6b659765d4de27099ac3b501404af913b`, `7901bb9e2d04bf31f52486e92fcbd775affa4c13`.
Test/timing commits: `96a571c2a96dbad5dbd1c1d6150653343297d259`, `196d8b3f03ea7d23b36b77f9666dbfa66778f74e`.

Validation:
- `flutter test test/screens/workspace_explorer_test.dart` — **4/4 passed**.
- `flutter test` — **137/137 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

#### ActionExecutor Validation Failure Boundary Hardening

**Status:** Complete and validated.

Concrete gap:
- `ActionExecutor.execute()` called `ActionValidator.validate()` outside an exception boundary, allowing validator-internal failures to escape the canonical execution boundary.

Implementation:
- Validation exceptions are converted to `ActionResult(success=False, message="Action validation failed")`.
- Existing Action execution and result-contract validation remain unchanged.

Implementation commit: `9744f21190f73abadc80d39117839f79c2002edf`.
Test commit: `0b9c07162ffba1a3b14c5cc1c71d1d99346f4aab`.

Validation:
- Focused ActionExecutor/ActionProtocol/Planner tests — **22/22 passed**.
- Full backend suite — **303/303 passed**.
- `python -m compileall -q agent api core main.py` — **passed**.
- `git diff --check` — **passed**.



## Phase 14 — Provider Session and Orchestration Runtime

Phase 14.1, Phase 14.2.1, Phase 14.2.2 and the bounded multi-attempt provider failover batch are implemented and locally validated on the current branch.

### Phase 14.1 — Provider Session Domain
- Provider session lifecycle is bounded by the canonical ProviderSessionManager.
- Merge commit: `8f0491babf089f096eca2fc2f65d91e7fcb98ab4`.

### Phase 14.2.1 — Provider Routing Integration
- TaskRouter remains the canonical routing authority.
- Bounded routing exclusions and typed routing outcomes integrate routing with ProviderSession creation.

### Phase 14.2.2 — Provider Orchestration Runtime
- ProviderRuntimeCoordinator composes routing outcomes, ProviderSession lifecycle and ProviderExecutionBridge.
- Success, blocked, failure and cancellation outcomes are bounded and validated.
- Cancellation failure preserves an ACTIVE session and does not falsely report CANCELLED.
- Focused local validation: 16/16 passed; compileall passed; git diff --check passed.
- Validation record: `docs/history/PHASE14_2_2_PROVIDER_ORCHESTRATION_RUNTIME_VALIDATION_2026-09-19.md`.

### Bounded Provider Failover / Multi-Attempt Orchestration
- Added bounded `max_provider_attempts` and `max_failover_transitions` enforcement.
- Each failover creates a fresh ProviderSession with a monotonic attempt index.
- Previously attempted providers are excluded from subsequent routing.
- Failover occurs only after a terminal FAILED attempt; COMPLETED, CANCELLED and BLOCKED outcomes do not trigger another attempt.
- TaskRouter remains the sole provider-selection authority.
- ProviderRuntimeCoordinator aggregates deterministic ordered attempt evidence and fails closed on attempt/failover exhaustion.
- Focused local validation: 22/22 passed; full backend regression: 573 passed, 2 skipped; compileall passed; git diff --check passed.
- Branch: `phase14-bounded-failover-multi-attempt`.
- Implementation head: `8cdbe5fee70a4048e1806b4d5bbff038ea03f5b3`.
- Validation record: `docs/history/PHASE14_BOUNDED_FAILOVER_MULTI_ATTEMPT_VALIDATION_2026-09-19.md`.

### Architectural Boundary
ProviderRuntimeCoordinator may orchestrate bounded failover attempts, but does not perform provider selection itself. It does not mutate TaskGraph or Workspace, inspect credentials, bypass the Action pipeline, introduce autonomous unbounded retry, or change the ExecutionEngine contract.


### ProviderService Contract / Parsing Hardening

Implemented and validated:
- `ProviderService` uses an injectable HTTP client for deterministic tests.
- Registration, disconnect, controller update and prompt operations catch transport errors, use timeouts and fail closed.
- JSON/object response parsing is type-safe.
- `getProviders()` requires a list-shaped `providers` payload whose entries are maps.
- `getRequestStatus()` requires `success: true` and a map-shaped `request`.
- `sendPromptAndWait()` requires a non-empty string `request_id`.
- Malformed and non-object responses fail closed.
- No Provider API endpoint or response contract was changed.

Implementation/test commits:
- `c002b38a3a8005257d7376836c31b12af5d8eab7`
- `5d7c4057bd895f7bb1b6c5b0a40472ee052a30bb`
- `dea81f3c93242f204c8ce5605df1a4ce12b0eabb`

Validation evidence:
- Focused ProviderService tests — **7/7 passed**.
- Full Desktop suite at validation time — **50/50 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### AIWebViewManager Provider Lifecycle Hardening

Implemented and validated:
- Successful provider disconnect marks the provider disconnected and clears runtime registration/controller/created-provider state.
- `WebViewBridgeService.unregister(provider)` is performed on successful disconnect and during manager disposal.
- A late `onControllerReady` after disconnect is cleaned up instead of recreating bridge state.
- A disconnect race during controller update cannot re-register the provider.
- Failed disconnect preserves runtime state.

Implementation/test commits:
- `3aa95d387946547ebc26704787bdb28045e64dae`
- `d6be5a6674ea01871523c5eca66c2267c1083c51`

Validation evidence:
- `flutter test test/webviews/ai_webview_manager_test.dart` — **2/2 passed**.
- Full Desktop suite — **52/52 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### AIWebView / Bridge Registration Ownership

Implemented and validated:
- Direct `WebViewBridgeService.register()` ownership was removed from `AIWebView`.
- `AIWebView` continues to invoke `onControllerReady` after page load.
- `AIWebViewManager` is the sole owner of provider/controller bridge registration.
- No backend API, provider protocol, request lifecycle state, or execution protocol changed.

Implementation commit:
- `bc0986d671bbd3aab9558f0d9be4c51406be15ee`

Validation evidence:
- `flutter test` — **52/52 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed**.

### Desktop Task Submission Rejection Hardening

Implemented and validated:
- `AgentShell.sendMessage()` checks `queued['success']` before accepting a request ID or entering `waitForCompletion()` polling.
- Backend application-level rejection messages are surfaced when available.
- A response with `success: false` and an ID cannot become a running Desktop task.
- No backend API, lifecycle state, or execution protocol was changed.

Implementation commit:
- `674f3f6785ca072b7c9d07dde4e56bd33c423540`

Validation evidence:
- `flutter test` — **40/40 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### WorkspaceService / Workspace Explorer Contract Hardening and Consolidation

Implemented and validated:
- Backend `GET /api/v1/workspace/scan` returns entries under `files`; Desktop consumes that actual field.
- Malformed scan/read payloads fail closed.
- Workspace Explorer uses canonical `WorkspaceService` rather than the obsolete duplicate `FileSystemService`.
- No backend Workspace API contract changed.

Validation evidence:
- Workspace Explorer focused tests — **2/2 passed**.
- WorkspaceService focused tests — **3/3 passed**.
- Full Desktop suite — **40/40 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

### Task API Provider Selection Boundary Hardening

Implemented and validated:
- `POST /api/v1/task` rejects malformed `provider_names` before entering `TaskRunner`.
- Valid provider-name lists are forwarded unchanged.
- No new lifecycle state or execution protocol was introduced.

Validation evidence:
- Focused backend tests — **11/11 passed**.
- Full backend suite at validation time — **142/142 passed**.

### Phase 10 Guardrails
- Reuse existing Task API and request identity contracts.
- Do not introduce a second history/detail protocol.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- Keep provider/WebView runtime composition separate from shell-level Task navigation.
- Workspace Explorer must consume the actual backend workspace response contract and fail closed on malformed payloads.
- Task API provider selection input must be validated at the API boundary before entering TaskRunner.
- Desktop task submission must not enter polling when the Task API returns an application-level rejection.
- Provider/WebView bridge registration ownership belongs to `AIWebViewManager`, not `AIWebView`.
- Provider lifecycle cleanup must handle disconnect races and late controller-ready callbacks without recreating bridge state.

### Current Next Action
Continue evidence-backed Phase 10 repository inspection. The latest concrete Desktop selection/lifecycle race and Action execution validation boundary are implemented, regression-covered, and validated. Select the next requirement from actual repository code/contracts/tests; do not invent a Slice 10.3 from assumptions.

## Phase 15 Direction

Phase 15 introduces bounded Execute → Verify → Diagnose → Recover → Retry/Replan orchestration. ADR-021 is the governing architecture decision: every Task has acceptance/verification criteria, VerificationEngine determines terminal success, and RecoveryManager may retry, replace a provider or replan only within explicit budgets. Unbounded autonomous loops are prohibited.

The first Phase 15 batch is contract-first: typed verification input/evidence/result plus a fail-closed VerificationEngine boundary. Retry, recovery, replan, persistence and Workspace mutation remain outside that first batch.### Phase 16 — Batch 3 Completed

- PR #114 — `Phase 16: project lifecycle and resumable checkpoint contracts`.
- Branch: `phase16-project-lifecycle-contract`.
- Validated implementation head before documentation sync: `95a9adea89399b4671529ac618faa39a83fa0480`.
- Artifact contract and bounded artifact management are implemented behind `FileSystemManager`.
- Focused artifact validation: **7/7 PASS**.
- Lifecycle/execution/process regression: **38/38 PASS**.
- Full backend: **671 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Project verification and durable/resumable lifecycle state remain future Phase 16 batches.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.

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
