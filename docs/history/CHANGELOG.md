## 2026-09-23 — Phase 21 Batch 21.5: Persistent Project Execution State

- Added bounded immutable `ProjectExecutionState` and `ProjectTaskExecutionState` contracts.
- Bound execution state to project/workspace/plan identity and exact TaskGraph task coverage.
- Added current phase/batch/active-task tracking, verification state and bounded recovery/replan counters.
- Added atomic persistent state at `.myagent/state/project-execution-state.json` with schema, corruption, identity, containment and symlink validation.
- Kept `ProjectLifecycleCheckpointStore` separate from project execution-state persistence.
- Local validation: **28/28 PASS; compileall PASS; git diff-check PASS**.
- Validated implementation head: `324f0e666d63a5abd62827b6befe9a7eef572ba8`.
- PR #213 remains open pending merge closure.
- Contract: `docs/backend/PROJECT_EXECUTION_STATE_CONTRACT.md`.
- Validation history: `docs/history/PHASE21_BATCH21_5_PERSISTENT_PROJECT_EXECUTION_STATE_2026-09-23.md`.
- Status: **PASS — Batch 21.5 validated locally.**

## 2026-09-23 — Phase 21 Batch 21.4: Project Phase / Batch / Task Execution Model

- Added bounded `ProjectPhase`, `ProjectBatch` and `ProjectExecutionModel` contracts above the canonical TaskGraph.
- Enforced exact TaskGraph task coverage, unique phase/batch ownership and deterministic ordering.
- Rejected phase/batch ordering that contradicts canonical task dependencies while allowing same-batch dependencies to remain governed by TaskGraph.
- Preserved `ProjectPlan` and canonical `TaskGraph` identity through `ProjectExecutionModel.from_project_plan(...)`.
- Added focused regression coverage in `tests.test_project_execution_model`.
- Local validation: **14/14 PASS; compileall PASS; git diff-check PASS**.
- Validated implementation head: `b66693ba97104525d9b9fe8d9b379895903e3930`.
- PR #212 squash-merged to `main` at `0ff315eef5cccc0c0a49c9e881ea6c9aa72d5d09`.
- Contract: `docs/backend/PROJECT_EXECUTION_MODEL_CONTRACT.md`.
- Validation history: `docs/history/PHASE21_BATCH21_4_PROJECT_PHASE_BATCH_TASK_MODEL_2026-09-23.md`.
- Status: **PASS — Batch 21.4 validated locally and merged to main.**

## 2026-09-23 — Phase 21 Batch 21.3: Architecture / Technology Plan Contract

- Added bounded immutable ProjectArchitecturePlan and TechnologySelection contracts with deterministic canonical ordering and size limits.
- Integrated the architecture plan into ProjectPlanRequest, ProjectPlan and ProjectPlanBuilder while preserving project/workspace identity and architecture-rule consistency.
- Added planning-only durable persistence at .myagent/planning/architecture-plan.json with schema validation and workspace/symlink boundary checks.
- Added focused architecture-plan contract and persistence regression coverage.
- Local validation: **36/36 PASS; compileall PASS; git diff-check PASS**.
- Validated implementation head: `8298650615279d4be0b7818f80e958ec67354cd6`.
- PR #211 squash-merged to `main` at `d8002d1afdb712b3a23c89b17c2b79dee6713819`.
- PR #211: Phase 21.3 — Architecture / Technology Plan Contract.
- Validation history: `docs/history/PHASE21_BATCH21_3_ARCHITECTURE_TECHNOLOGY_PLAN_2026-09-23.md`.
- Status: **PASS — Batch 21.3 validated locally.**

## 2026-09-23 — Phase 21 Batch 21.2: Project Workspace Contract & Lifecycle

- Added first-class `ProjectWorkspace` and `ProjectWorkspaceLifecycle` contracts.
- Added deterministic project-scoped workspace layout with `.myagent/project.json`, architecture, planning, rules and state directories.
- Added project/workspace identity validation, collision rejection, path traversal protection and symlink-boundary enforcement.
- Preserved legacy `WorkspaceManager` current-workspace behavior and ensured project workspace creation does not mutate it.
- Connected `ProjectBootstrapIntegrator.initialize_project()` to dedicated workspace creation when `create_workspace=True`, while preserving the false-flag path.
- Persisted the dedicated workspace path in project metadata.
- Added direct workspace/security and bootstrap regression tests.
- Local validation: **25/25 PASS; compileall PASS; git diff-check PASS**.
- Final validated head: `a3277b5a5c28d25016805162117c99a083b2dd46`.
- PR #210 squash-merged as `63bd14cd698a6debe83857adb6b4dd8ee4bbc5ab`.
- Contract: `docs/backend/PROJECT_WORKSPACE_CONTRACT.md`.

## 2026-09-23 — Phase 21 Batch 21.1: Project Mission Initialization

- Added `ProjectMissionInitializationBoundary` for admitted Mission / Project / ProjectPlan / TaskGraph materialization.
- Initialized durable project bootstrap metadata through `ProjectBootstrapIntegrator` + `ProjectManager` without selecting or mutating the current Workspace.
- Preserved Mission / Project / TaskGraph identity invariants and fail-closed initialization semantics.
- Wired the production Task API composition so admitted project intent initializes project metadata before execution remains pending.
- Added `docs/backend/PROJECT_MISSION_INITIALIZATION_CONTRACT.md` and focused regression coverage, including metadata-idempotent repeated initialization.
- Local validation: **18/18 focused PASS; compileall PASS; git diff-check PASS**.
- Final validated PR head: `86f2ab5bba947f97869e6d03a7621d0d3e372e40`.
- PR #209 remains open pending merge.
- Dedicated project Workspace lifecycle is deferred to Batch 21.2.

## 2026-09-22 — Phase 19 Batch 6: Provider / Intelligence Assignment & Structured Results

- Added immutable `IntelligenceAssignment` bound to an existing `RoutingDecision`; assignment never re-routes or changes provider-selection authority.
- Added `StructuredIntelligenceResult` as a bounded, typed, non-executable result envelope with provider/request identity and failure-shape validation.
- Kept structured actions as data only; canonical Semantic → ActionProtocol → ActionValidator → ActionExecutor execution remains deferred to Batch 7.
- Exposed the assignment/result boundaries from the composition root and added direct contract/composition regression coverage.
- Added `docs/backend/PROVIDER_INTELLIGENCE_ASSIGNMENT_CONTRACT.md`.
- Local validation: **20/20 focused PASS; 1004/1004 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.
- PR #196 merged as `f74b97476f9527836feec9fd4eeeaa03694726e9`.
- Final validated PR head: `ca98bdb5f8f092879e476ee10f61fae6ba1c10b7`.
- Validation history: `docs/history/PHASE19_BATCH6_PROVIDER_INTELLIGENCE_ASSIGNMENT_2026-09-22.md`.

## 2026-09-22 — Phase 19 Batch 5: Autonomous Task Scheduling & Orchestration

- Added the replaceable `TaskScheduler` and `TaskDispatcher` contracts.
- Added deterministic dependency-aware scheduling in bounded waves using canonical `TaskGraph` readiness and `max_parallelism`.
- Enforced exact task identity across dispatch/results and fail-closed terminal outcome validation.
- Added downstream dispatch suppression after failed/blocked/cancelled outcomes and scheduler cancellation propagation.
- Exposed the scheduler in the composition root without adding provider, credential, Workspace, Action, persistence or autonomous retry/replan authority.
- Added `docs/backend/TASK_SCHEDULING_CONTRACT.md` and direct scheduler/composition/E2E coverage.
- Local validation: **16/16 focused PASS; 997/997 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.
- PR #195 merged as `7f542c316eeb019d27fe91c2bfd8c918176f069f`.
- Final validated PR head: `32c7c3b964f86ffcbbca4a30a2edad91028ec162`.
- Validation history: `docs/history/PHASE19_BATCH5_AUTONOMOUS_TASK_SCHEDULING_2026-09-22.md`.

## 2026-09-22 — Phase 19 Batch 4: Intelligence Runtime Provider Boundary

- Added the replaceable `IntelligenceRuntime` contract and fail-closed `IntelligenceRuntimeBoundary`.
- Added `RuntimeIntelligenceAdapter` behind the canonical `Intelligence` contract.
- Preserved request identity and rejected malformed/untrusted runtime decisions before acceptance.
- Exposed only the runtime boundary slot in the composition root; no concrete provider/runtime was selected.
- Added direct negative-path and composition-root coverage plus `docs/backend/INTELLIGENCE_RUNTIME_PROVIDER_CONTRACT.md`.
- Local validation: **45/45 focused PASS; 988/988 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.
- PR #194 merged as `0012c85731e276a310c7f617dc2b335bb21ca6ef`.
- No provider/model/local LLM, routing, credential, Workspace, scheduler, execution, persistence, or autonomous-loop authority introduced.

## 2026-09-22 — Phase 19 Batch 2: Intent Understanding & Intake

- Added the replaceable `IntentUnderstanding` contract and fail-closed `IntentUnderstandingBoundary` between Mission Intake and Intelligence.
- Added the conservative deterministic `DeterministicIntentUnderstanding` baseline with explicit mission/project/task markers and conservative `AMBIGUOUS` handling for unmarked natural language.
- Added bounded, case-insensitive `acceptance:` parsing with duplicate and size guards; mission/project requests without explicit acceptance criteria remain ambiguous.
- Added request identity and malformed-output negative-path coverage and composition-root wiring.
- Added `docs/backend/INTENT_UNDERSTANDING_CONTRACT.md`.
- Local validation: **34/34 focused PASS; 977/977 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.
- PR #192 merged as `34cbc070317ce72c8b4ccc84759e48d77950eb35`.
- No provider/model/local LLM, NLP/external model, Mission/Project/ProjectPlan/TaskGraph materialization, Workspace, credential, routing, scheduler/runtime, execution, or persistence authority introduced.

## 2026-09-22 — Phase 19 Batch 1: Intelligence Architecture & Contract Boundary

- Added the provider/model-independent `IntentIntake` and `Intelligence` contract boundaries.
- Added immutable `IntelligenceRequest`, `IntelligenceProposal`, and fail-closed `IntelligenceDecision` models.
- Preserved Mission / Project / ProjectPlan / TaskGraph as canonical downstream contracts and delegated materialization to the existing `SemanticPlannerMaterializer`.
- Added composition-root contract slots without selecting a concrete Intelligence implementation or provider.
- Added direct contract and negative-path coverage plus `docs/backend/INTELLIGENCE_CONTRACTS.md`.
- Local validation: **37/37 focused PASS; 967/967 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.
- PR #191 merged as `8ad1a1b80c443b24c51356ea8fece962e92d3384`.
- No provider/model/local LLM, Workspace, credential, provider-routing, scheduler/runtime, execution, or persistence authority introduced.

## 2026-09-22 — Phase 18 Batch 33 Post-merge Regression Correction (PR #190)

- Corrected Mission/Project E2E composition admission semantics discovered during final Phase 18 validation.
- Kept stopped/partial TaskGraph outcomes outside completion admission while preserving fail-closed direct Mission completion admission.
- Preserved admitted Mission identity in Project E2E results and kept finalized completion evidence separately observable.
- Local validation: **17/17 targeted Mission/Project/application E2E; 955/955 full backend, 2 skipped; compileall PASS; git diff-check PASS**.
- PR #190 merged as `87b694b9f78e75a7c42c35b4c507dfab8dd3ce73`.
- No new planner, provider, Action, scheduler, verification, recovery, persistence or Workspace authority introduced.

## 2026-09-21 — Phase 18 Batch 33: Negative-Path Application E2E Acceptance

- Added integrated negative-path acceptance coverage for provider execution failure, blocked routing and recoverable verification.
- Corrected Mission/Project E2E composition so stopped TaskGraph outcomes do not incorrectly enter completion admission/finalization.
- Preserved existing completed-path semantics and Mission identity evidence.
- Local validation: **34/34 PASS; compileall PASS; git diff-check PASS**.
- PR #175 squash-merged as `ae23386291cab65953dfdd7b8d67cb14c491cc70`.
- Validation record: `docs/history/PHASE18_BATCH33_NEGATIVE_PATH_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`.
- No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority introduced.

## 2026-09-21 — Phase 18 Batch 32: Integrated Application E2E Acceptance

- Added the first integrated acceptance slice that traverses the canonical Software Factory application submission path through terminal completion using the existing application/runtime/domain E2E composition.
- Acceptance path: Mission / Project / ProjectPlan / TaskGraph → TaskInputBinding → ApplicationSubmission → Preparation / Invocation / UseCase / Caller / EntryPoint → Runtime → Project E2E → Mission E2E → TaskGraph E2E → Routing → Provider Execution → Action Execution → Project Lifecycle → Verification → Artifact → Completion.
- External provider transport and deterministic lifecycle execution are test doubles; application/domain composition boundaries remain real.
- Added backend/tests/test_software_factory_application_e2e_acceptance.py; no production authority was introduced.
- Local validation on 2026-09-21: 47/47 PASS; compileall PASS; git diff-check PASS.
- PR #173 squash-merged as 0750f4fcb6775212effcb687505495176e612047.
- The Batch 32 routing-field correction changed only the acceptance test from requirements.capabilities to the actual requirements.required_capabilities contract.
- No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority introduced.

## 2026-09-21 — Phase 18 Batch 31: Application TaskGraph Input Binding

- Added `SoftwareFactoryApplicationTaskInputBindingBoundary` as the bounded application-to-runtime input binding seam over an already-admitted ProjectPlan / TaskGraph.
- Enforced deterministic topological traversal, exactly-once per-task input-factory invocation, Mission / Project / ProjectPlan / Task identity preservation, and exact TaskGraph coverage.
- Extended `SoftwareFactoryApplicationSubmissionBoundary` with `submit_project(...)` so the admitted TaskGraph is bound before entering the existing submission/preparation/invocation chain.
- Composed the binding boundary in `AgentContainer` and added focused binding, submission, and composition-root regression coverage.
- Added `docs/backend/SOFTWARE_FACTORY_APPLICATION_TASK_INPUT_BINDING_CONTRACT.md`.
- Kept the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path unchanged.
- Local validation: **35/35 PASS; compileall PASS; git diff-check PASS**.
- PR #170 squash-merged as `33b46435accb7861ad2a71b3fb0d8c93c3acbb79`.
- No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority introduced.

## 2026-09-21 — Phase 18 Batch 30: Application Submission Boundary

- Added `SoftwareFactoryApplicationSubmissionBoundary` as the bounded application-facing consumer over the existing Batch 29 preparation-to-invocation composition.
- Preserved exactly-once delegation, Mission / Project / ProjectPlan and task-input propagation, and exact application-result identity.
- Composed the submission boundary in `AgentContainer` and added focused submission/composition-root regression coverage.
- Added `docs/backend/SOFTWARE_FACTORY_APPLICATION_SUBMISSION_CONTRACT.md`.
- Kept the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path unchanged.
- Local validation: **30/30 PASS; compileall reported no errors; git diff-check reported no errors** in the supplied output.
- PR #168 squash-merged as `c87094daad76a80d1156109848e7bc07d82d5d9b`.
- No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority introduced.
## 2026-09-21 — Phase 18 Batch 29: Preparation-to-Invocation Composition Boundary

- Added `SoftwareFactoryApplicationPreparationInvocationBoundary` as the canonical composition seam from Batch 28 evidence preparation to the Batch 27 invocation adapter.
- Enforced exactly-once preparation, fail-closed preparation failure propagation, canonical prepared-input typing, exact input identity preservation and exact result identity preservation.
- Composed the new boundary in `AgentContainer`.
- Kept the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path unchanged.
- Local validation: **27/27 PASS; compileall PASS; git diff-check PASS**.
- PR #166 squash-merged as `9ac77edf53deb01aaf5ef0103f48a232306543cb`.
- No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority introduced.

## 2026-09-21 — Phase 18 Batch 28: Application Input Preparation Boundary

- Added `SoftwareFactoryApplicationPreparationBoundary` above the canonical application invocation chain.
- Validated Mission / Project / ProjectPlan types and identity relationships.
- Enforced exact TaskGraph/task-input coverage and `run_id_prefix` admission.
- Produced canonical `SoftwareFactoryApplicationUseCaseInput` while preserving supplied evidence identity.
- Composed the preparation boundary in `AgentContainer`.
- Kept raw-task interpretation, execution, Workspace mutation, provider routing/execution, persistence and new orchestration authority out of the boundary.
- Kept the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path unchanged.
- Local validation: **7/7 focused; 23/23 Phase 18 application preparation/invocation regression; compileall PASS; git diff-check PASS**.
- PR #163 squash-merged as `ff75d2c1103527b1dfb0bf660d338b46f55ca08d`.
- No new planner, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority introduced.

## 2026-09-21 — Phase 18 Batch 27: Application Invocation Integration

- Added `SoftwareFactoryApplicationInvocationAdapter` above the canonical application invocation boundary.
- Enforced prepared `SoftwareFactoryApplicationUseCaseInput` and canonical invocation-boundary dependency types.
- Preserved exactly-once delegation and exact application result identity.
- Composed the adapter in `AgentContainer`.
- Explicitly kept raw task → Mission / Project / ProjectPlan synthesis out of the adapter.
- Kept the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path unchanged.
- Local validation: **16/16 focused; compileall PASS; git diff-check PASS**.
- PR #161 squash-merged as `9714f703c5d1ef2e46c03901b7ac9d48ca1da36f`.
- No new planner, bootstrap, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority introduced.

## 2026-09-21 — Phase 18 Batch 26: Software Factory Application Invocation Boundary

- Added `SoftwareFactoryApplicationInvocationBoundary` above the existing Software Factory application use case.
- Enforced canonical use-case and prepared-input type boundaries.
- Preserved exactly-once delegation and exact application result identity.
- Composed the invocation boundary in `AgentContainer`.
- Kept the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path unchanged.
- Local validation: **13/13 focused; compileall PASS; git diff-check PASS**.
- PR #159 squash-merged as `06333c18fa9d8bff0576c4311c8b3f3ddf63ddde`.
- No new planner, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority introduced.

## 2026-09-21 — Phase 18 Batch 25: Software Factory Application Use-Case Construction Boundary

- Added `SoftwareFactoryApplicationUseCaseInput` and `SoftwareFactoryApplicationUseCase` above the existing application caller.
- Validated application-level Mission / Project / ProjectPlan identity and exact TaskGraph task-input coverage.
- Preserved exactly-once delegation through `SoftwareFactoryApplicationCaller` and exact application result identity.
- Composed the use case in `AgentContainer`.
- Kept the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path unchanged.
- Local validation: **7/7 focused; 27/27 Phase 18 application/runtime/E2E regression; compileall PASS; git diff-check PASS**.
- PR #157 squash-merged as `6071247da66dfcd885c8894f21edf91d4f0b866d`.
- No new planner, provider, Action, scheduler, retry/recovery, verification, diagnosis, artifact, completion, persistence or Workspace authority introduced.

## 2026-09-21 — Phase 18 Batch 24: Software Factory Application Use-Case Caller

- Added `SoftwareFactoryApplicationCaller` above the existing Software Factory application entry point.
- Composed the caller in `AgentContainer`.
- Preserved exact request/result identity and fail-closed invalid request handling.
- Kept the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path unchanged.
- Local validation: **28/28 focused; 913 full backend, 2 skipped; compileall PASS; git diff-check PASS**.
- One non-fatal Python 3.14 `ResourceWarning` occurred during full unittest discovery.
- PR #155 squash-merged as `9781522fe7ab5a55efd0b26a51642e39994085dd`.
- No new planner, provider, Action, scheduler, retry/recovery, verification, diagnosis, artifact, completion, persistence or Workspace authority introduced.

## 2026-09-21 — Phase 18 Batch 23: Software Factory Application Composition Root Integration

- Integrated `SoftwareFactoryApplicationEntryPoint`, `SoftwareFactoryApplicationIntegrationBoundary` and `SoftwareFactoryRuntimeBoundary` into `AgentContainer`.
- Added request-scoped Project E2E composition wiring over existing lifecycle, Action, artifact, verification and completion authorities.
- Added composition-root regression coverage and runtime factory coverage.
- Preserved the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path unchanged.
- Local validation: **25/25 focused Phase 18; 910 full backend, 2 skipped; compileall PASS; git diff-check PASS**.
- PR #153 squash-merged as `d51444bd29cf705962072a58360b9d6d0dc005ef`.
- No new planner, provider, Action, scheduler, retry/recovery, verification, artifact, completion, persistence or Workspace authority introduced.

## 2026-09-21 — Phase 18 Batch 22: Application Integration Boundary

- Added the bounded `SoftwareFactoryApplicationIntegrationBoundary` over the existing runtime boundary.
- Added immutable application request/result contracts with exact Mission / Project / ProjectPlan and TaskGraph identity validation.
- Delegated application execution to `SoftwareFactoryRuntimeBoundary` without changing endpoint, TaskRunner, RequestWorker or ExecutionEngine behavior.
- Added focused application integration tests and the backend contract.
- Local validation: **3/3 focused; 21/21 Phase 18 related regression; compileall PASS; git diff-check PASS**.
- PR #151 squash-merged as `f065c6716d83a1a3e98a110abcc09df19a3f2f01`.
- No new planner, provider, Action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority introduced.

## 2026-09-21 — Phase 18 Batch 21

- Added the Software Factory runtime integration boundary as a thin application-facing adapter over the existing Project E2E composition.
- Added immutable runtime result evidence with exact Mission / Project / ProjectPlan linkage.
- Added focused runtime validation and recorded the Phase 18 regression evidence.
- Preserved existing orchestration, execution, verification, recovery, artifact, completion, persistence and Workspace authorities.
- Merged via PR #149 at `ed45ae5d23e27789c95bec028b5942735c4f86f7`.

## 2026-09-21 — Phase 18 Batch 20: Project E2E Composition

- Added bounded `SoftwareFactoryProjectE2ECompositionBoundary` and immutable `SoftwareFactoryProjectE2ECompositionResult`.
- Composed Mission E2E evidence through Project Completion Admission and Project Completion Finalization.
- Preserved exact Mission / Project / ProjectPlan evidence linkage and existing authority boundaries.
- Added focused project E2E composition tests and backend contract documentation.
- Local validation: **5/5 focused; 45/45 Phase 18 related regression; compileall PASS; git diff-check PASS**.
- PR #148 squash-merged as `af3863ed8af2fa386e8d767eabb976d41914d9ba`.
- No new scheduler, execution, verification, recovery, persistence, provider or Workspace mutation authority introduced.

## 2026-09-20 — Phase 18 Batch 14: Integrated Acceptance Evidence

- Added bounded SoftwareFactoryAcceptanceEvidenceBoundary and immutable acceptance-evidence result composition.
- Integrated the adapter into SoftwareFactoryE2ECompositionBoundary immediately before the existing VerificationEngine boundary.
- Derived acceptance evidence only from explicitly bound project-lifecycle operation results or explicit external evidence.
- Preserved deterministic Task acceptance-criterion ordering and fail-closed handling of invalid evidence criteria.
- Preserved existing VerificationEngine, ArtifactManager and CompletionBoundary authorities.
- Local validation: 11/11 focused acceptance-evidence + E2E + contract; 32/32 acceptance/verification regression; 859 full backend, 2 skipped; compileall PASS; git diff-check PASS.
- Merge commit: 6b90d177675ce955ed3f290e4cf802e0ce493169.
- No new scheduler, executor, retry loop, second verifier, persistence authority, direct filesystem inspection or duplicate provider/action authority introduced.
## 2026-09-20 — Phase 18 Batch 10: Artifact → Completion Composition

- Added bounded `SoftwareFactoryCompletionBoundary` and immutable `SoftwareFactoryCompletionResult`.
- Admitted only successful artifact evidence into the existing `COMPLETION` stage.
- Preserved `SoftwareFactoryRun.terminal_status` as the existing completion/terminal-status derivation authority.
- Added completion precondition checks for terminality, artifact presence/identity, task identity and verification/run consistency.
- Added focused completion tests and `docs/backend/SOFTWARE_FACTORY_COMPLETION_COMPOSITION.md`.
- Added validation record: `docs/history/PHASE18_BATCH10_COMPLETION_COMPOSITION_VALIDATION_2026-09-20.md`.
- Local validation: **8/8 focused; 13/13 artifact+completion regression; 840 full backend, 2 skipped; compileall PASS; git diff-check PASS**.
- Non-fatal Python 3.14 `ResourceWarning` observed during full unittest discovery.
- No new scheduler, executor, recovery loop, verification authority, persistence, filesystem mutation or artifact-discovery authority introduced.

## 2026-09-20 — Phase 18 Batch 8B: Diagnosis → Recovery Composition

- Added `SoftwareFactoryRecoveryBoundary` and immutable `SoftwareFactoryRecoveryResult`.
- Composed `SoftwareFactoryDiagnosisResult` into existing `RecoveryManager` and `RecoveryIntegrationBoundary`.
- Admission requires failed, recoverable `VERIFICATION`; blocked/successful verification and terminal runs fail closed.
- Preserved RecoveryManager as sole recovery-decision authority and RecoveryIntegrationBoundary as sole retry/replan intent translation authority.
- Added focused tests and the backend composition contract.
- Local validation: **20/20 focused; 82/82 recovery/composition regression; 827 full backend, 2 skipped; compileall PASS; git diff-check PASS**.
- Non-fatal Python 3.14 `ResourceWarning` observed during full unittest discovery.
- No retry/replan execution loop, scheduler, provider selection, duplicate execution authority, persistence or Workspace mutation introduced.

## 2026-09-20 — Phase 18 Batch 8A: Recoverable Verification Admission Contract

- Added explicit `recoverable` stage evidence to the Software Factory stage contract, restricted exclusively to `VERIFICATION`.
- Changed acceptance-criterion verification failures from terminal factory failure to recoverable non-terminal evidence, allowing the canonical `RECOVERY` stage.
- Preserved blocked verification as terminal `BLOCKED` evidence and preserved terminal semantics for all other failed stages.
- Added contract/regression coverage and `docs/backend/SOFTWARE_FACTORY_RECOVERABLE_VERIFICATION_CONTRACT.md`.
- Local validation: **20/20 focused**, **81/81 recovery-adjacent regression**, **807 PASS / 2 skipped full backend**, compileall PASS, git diff-check PASS.

## 2026-09-20 — Phase 18 Batch 7: Verification → Diagnosis Composition

- Added `SoftwareFactoryDiagnosisBoundary` as a bounded composition boundary from `SoftwareFactoryVerificationResult` into the existing deterministic `DiagnosisEngine`.
- Preserved the existing `DiagnosisEngine` as the sole diagnosis authority.
- Propagated the lifecycle operation's `operation_id` as the diagnosis `request_id`.
- Kept diagnosis as an evaluation result without introducing a new `DIAGNOSIS` stage.
- Added focused composition tests and contract documentation.
- Local validation: **17/17 focused**, **53/53 Phase 18 composition regression**, **803 PASS / 2 skipped full backend**, compileall PASS, git diff --check PASS.

## 2026-09-20 — Phase 18 Batch 6: Project Lifecycle → Verification Composition

- Added bounded `SoftwareFactoryVerificationBoundary` and immutable verification composition result.
- Composed successful Project Lifecycle evidence into the existing deterministic `VerificationEngine`.
- Preserved Mission / Project / Task identity and acceptance criteria.
- Mapped VERIFIED / FAILED / BLOCKED to canonical Phase 18 verification-stage semantics.
- Added focused composition coverage and backend contract documentation.
- Local validation: **9/9 focused; 36/36 Phase 18 composition regression; 786 full backend, 2 skipped; compileall PASS; git diff-check PASS**.
- Validation record: `docs/history/PHASE18_BATCH6_VERIFICATION_COMPOSITION_VALIDATION_2026-09-20.md`.

## 2026-09-20 — Phase 18 Batch 5: Project Lifecycle Composition

Implemented the bounded `SoftwareFactoryProjectLifecycleBoundary` that composes successful canonical Action execution into one existing Phase 16 project lifecycle operation.

- Added immutable `SoftwareFactoryProjectLifecycleResult`.
- Preserved `ProjectLifecycleComposer` / `ProjectLifecycleExecutor` / `ActionExecutor` / `ProcessManager` as existing authorities.
- Added identity, terminality and READY-state preconditions.
- Added terminal failure mapping to `PROJECT_LIFECYCLE` evidence.
- Added focused regression coverage for success, failure, non-READY rejection and failed-Action rejection.
- Added the Batch 5 backend composition contract and validation record.
- Local validation: **4/4 focused, 27/27 Phase 18 composition regression, 777/777 full backend; 2 skipped; compileall PASS; git diff --check PASS**.

No scheduler, duplicate execution authority, provider retry/failover authority, verification/recovery loop, persistence, TaskGraph/ProjectPlan mutation or direct Workspace mutation was introduced.

## 2026-09-20 — Phase 18 Batch 4: Provider Response → Canonical Action Execution Composition

- Added bounded `SoftwareFactoryActionExecutionBoundary` over the existing `ActionExtractor` and canonical `ActionExecutor` authorities.
- Propagated successful provider execution responses without introducing a new provider execution or retry/failover authority.
- Added fail-closed no-action and terminal-provider semantics plus stop-after-first-action-failure coverage.
- Local backend validation: **4/4 focused tests passed; 773 full backend tests passed, 2 skipped; compileall passed; git diff --check passed**.
- Validation record: `docs/history/PHASE18_BATCH4_ACTION_EXECUTION_COMPOSITION_VALIDATION_2026-09-20.md`.
- Contract: `docs/backend/SOFTWARE_FACTORY_ACTION_EXECUTION_COMPOSITION.md`.

## 2026-09-20 — Phase 18 Batch 3: Provider Execution Composition

- Added the bounded `SoftwareFactoryProviderExecutionBoundary` over the existing `ProviderRuntimeCoordinator` / `ProviderExecutionBridge` authority.
- Preserved routing as the provider-selection boundary and existing runtime failover as the execution/failover authority.
- Added focused provider-execution composition regression coverage.
- Local Backend validation: **41/41 focused tests passed; 769 full backend tests passed, 2 skipped; compileall passed; git diff --check passed**.
- Validation record: `docs/history/PHASE18_BATCH3_PROVIDER_EXECUTION_COMPOSITION_VALIDATION_2026-09-20.md`.
- Contract: `docs/backend/SOFTWARE_FACTORY_PROVIDER_EXECUTION_COMPOSITION.md`.

## 2026-09-20 — Phase 18 Batch 2 Routing Composition

- PR #123 — `Phase 18 Batch 2: software factory routing composition`.
- Final validated head: `38823d436a3906ac51425f7221c1467e226475c2`.
- Added bounded `SoftwareFactoryRoutingBoundary` and immutable routing composition result over the existing ProviderRoutingCoordinator / TaskRouter authorities.
- Preserved Mission / Project / Task / request identity and recorded explicit ROUTING evidence in `SoftwareFactoryRun`.
- No provider execution, scheduling, retry/failover loop, TaskGraph/ProjectPlan mutation, Workspace mutation, persistence or credential inspection was introduced.
- Local validation: focused composition/routing/runtime/session set **37/37 passed**; full backend **765 passed, 2 skipped**; compileall **PASS**; git diff --check **PASS**.
- Validation record: `docs/history/PHASE18_BATCH2_ROUTING_COMPOSITION_VALIDATION_2026-09-20.md`.

## 2026-09-20 — Phase 17 Closure

- Closed Phase 17 General Computer & IDE Agent after reconciling Batches 1–7.
- Added `docs/history/PHASE17_CLOSURE_2026-09-20.md` with the final capability acceptance matrix and evidence boundaries.
- Confirmed the canonical Computer Use execution path and ProcessManager authority remain intact.
- Recorded that unsupported capabilities remain fail-closed.
- Prepared the roadmap/context for Phase 18.

## 2026-09-20 — Phase 17 Batch 6 merged

- PR #121 — cross-platform Computer Use adapter hardening.
- Added bounded macOS adapter input validation and deterministic capability/fail-closed regression coverage.
- Merge commit: `24032fe992c2fc4a8f7e0ae6863c43d43c7bf3cc`.
- Local validation: 38/38 focused, 745 backend tests passed with 2 skipped, compileall PASS, git diff --check PASS.

## 2026-09-20 — Phase 17 Batch 7: Bounded Computer Use Execution Orchestration

- Phase 17 Batch 7 — **Bounded Computer Use Execution Orchestration** — implemented on `phase17-batch7-execution-orchestration`.
- PR #120 — `Phase 17 Batch 7: bounded execution orchestration`.
- Validated implementation/documentation head: `02621c812d92ca13f94e1ddcf43d5384a1130967`.
- Focused Batch 7 + Computer Use regression: **37/37 PASS**.
- Full backend regression: **744 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Complete workflow validation/translation precedes execution; steps execute sequentially through the canonical `ActionExecutor` authority.
- Workflow timeout budgets are bounded; execution stops on failure/cancellation/timeout; unsupported capabilities fail closed.
- No second execution authority, scheduler, retry/recovery loop, provider-selection authority, Workspace authority, or direct platform/process authority was introduced.
- Validation record: `docs/history/PHASE17_BATCH7_EXECUTION_ORCHESTRATION_VALIDATION_2026-09-20.md`.

## 2026-09-19 — Phase 17 Batch 5: IDE-Agnostic Workflow Composition

- Batch 5 — **IDE-Agnostic Workflow Composition** — implemented on `phase17-batch5-ide-workflow-composition`.
- PR #119 — `Phase 17 Batch 5: bounded IDE-agnostic workflow composition`.
- Validated implementation head before documentation sync: `d2700222fa1207d92057a7da287c47ebd5b8ca2c`.
- Focused Batch 5 + Phase 17 terminal/process regression: **32/32 PASS**.
- Full backend regression: **739 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Workflow composition remains a bounded sequential orchestration layer over the canonical ActionExecutor; it does not become a second execution authority.
- Later unsupported capabilities fail closed before any workflow step executes.
- Workflow timeout is bounded against remaining workflow budget; cancellation remains inherited from the existing request/execution lifecycle.
- `RUN_PROCESS` continues through the existing Computer Use terminal boundary and ProcessManager.
- Validation record: `docs/history/PHASE17_BATCH5_IDE_WORKFLOW_COMPOSITION_VALIDATION_2026-09-19.md`.

## 2026-09-19 — Phase 17 Batch 4 Complete

- Phase 17 Batch 4 — **Terminal / Process Interaction Integration** — implemented on `phase17-batch4-terminal-process`.
- Final branch head before merge: `8995dbc3e591b1718bdece46f834420766a3b2ed`.
- PR #118 — `Phase 17 Batch 4: terminal and process interaction integration`.
- Merge commit: `91fa37a5ea4852da0792848a9b26e2cfe5164f64`.
- Focused terminal/process + Computer Use regression: **42/42 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Process execution remains behind the existing ProcessManager authority; no second raw-process authority was introduced.
- Terminal execution remains bounded by executable allowlisting, argv semantics, workspace confinement/symlink rejection and the existing ProcessManager timeout/resource lifecycle.
- Validation record: `docs/history/PHASE17_BATCH4_TERMINAL_PROCESS_VALIDATION_2026-09-19.md`.

## 2026-09-19 — Phase 17 Batch 3 Complete

- Phase 17 Batch 3 — **Guarded Pointer / Keyboard Interaction Boundary** — implemented on `phase17-batch3-guarded-input`.
- Validated implementation head: `7d082c7328dc350ce81b1deab8865c95562dc473`.
- PR #117 — `Phase 17 Batch 3: guarded pointer and keyboard interaction boundary`.
- Focused pointer/keyboard + Computer Use adapter validation: **14/14 PASS**.
- Combined Phase 17 Computer Use regression (screen observation, discovery, macOS adapter): **28/28 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Existing `CLICK`, `TYPE_TEXT` and `PRESS_KEY` now route through the bounded input boundary; `ComputerUseEngine` remains the canonical execution authority.
- macOS input execution uses fixed AppleScript templates with argv execution and `shell=False`; coordinate, text, key and timeout bounds are enforced.
- Validation record: `docs/history/PHASE17_BATCH3_GUARDED_INPUT_VALIDATION_2026-09-19.md`.

## 2026-09-19 — Phase 17 Batch 2 Complete

- Phase 17 Batch 2 — **General Screen Observation Boundary** — implemented on `phase17-batch2-screen-observation`.
- Validated implementation head: `57e060c30927bc926554040d21ab837e03611637`.
- Screen observation focused validation: **6/6 PASS**.
- Computer Use regression: **21/21 PASS**.
- Combined validation: **27/27 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE17_BATCH2_SCREEN_OBSERVATION_VALIDATION_2026-09-19.md`.
- Existing `READ_SCREEN` now routes through the bounded trusted screen-observation boundary; no second execution authority, arbitrary command path, permission escalation, OCR or Workspace mutation was introduced.

## 2026-09-19 — Phase 17 Batch 1 Complete

- Phase 17 Batch 1 — **Application / Window Discovery Boundary** — implemented on `phase17-general-computer-ide`.
- Validated implementation head: `94f5794cdbe6261f234a8282573e53917398c50d`.
- Focused discovery validation: **8/8 PASS**.
- Computer Use regression validation: **20/20 PASS**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE17_BATCH1_APPLICATION_WINDOW_DISCOVERY_VALIDATION_2026-09-19.md`.
- Discovery remains bounded, deterministic, fail-closed and provider-neutral; no arbitrary command/AppleScript passthrough or implicit focus/launch side effect was introduced.

# Phase 17 — General Computer & IDE Agent — Phase Start — 2026-09-19

- Started Phase 17 from fresh main inspection at `63992a080bfd4b0789309fd16b5c3572227e0c2c`.
- Created implementation branch `phase17-general-computer-ide`.
- Added canonical handoff: `docs/roadmap/PHASE17_IMPLEMENTATION_HANDOFF.md`.
- First bounded batch: Application / Window Discovery Boundary.
- No Phase 17 implementation validation is claimed at phase start.

## 2026-09-19 — Phase 16 Batch 7: Project Bootstrap Integration

- Closed the Phase 16 bootstrap integration boundary from `ProjectBootstrapPlan` through `ProjectBootstrapIntegrator`, `WorkspaceManager`, `ProjectManager` and `ProjectLifecycleComposer`.
- Preserved opaque `workspace_id` identity and explicit caller-supplied filesystem paths.
- Kept workspace creation and project metadata initialization behind their existing authorities.
- Added bounded bootstrap integration validation and documented the macOS platform-alias handling required for temporary workspace paths.
- Local validation: focused bootstrap **8/8 passed**; Phase 16 lifecycle/bootstrap regression **55/55 passed**; full backend **697 passed, 2 skipped**; compileall passed; git diff --check passed.
- No retry/resume loop, scheduling, provider selection, command execution, verification loop or TaskGraph mutation was introduced.
- Validation record: `docs/history/PHASE16_BATCH7_PROJECT_BOOTSTRAP_INTEGRATION_VALIDATION_2026-09-19.md`.

## 2026-09-19 — Phase 16 Batch 6: Bounded Project Lifecycle Composition

- Added the bounded `ProjectLifecycleComposer` composition boundary over the existing lifecycle executor, checkpoint persistence, artifact manager and verification integrator.
- Kept bootstrap explicit: the composer enters `BOOTSTRAPPING`, while external bootstrap success/failure controls the transition to `READY` or `FAILED`; no Workspace mutation was added.
- Preserved exact `(project_id, workspace_id)` identity isolation and delegation to existing authorities.
- Added focused composition regression coverage.
- Local validation: focused composer **8/8 passed**; Phase 16 lifecycle/composition regression **47/47 passed**; full backend **689 passed, 2 skipped**; compileall passed; git diff --check passed.
- Validation record: `docs/history/PHASE16_BATCH6_PROJECT_LIFECYCLE_COMPOSITION_VALIDATION_2026-09-19.md`.
- No scheduler, retry/recovery loop, process reattachment, provider/session restoration, credential handling, TaskGraph/ProjectPlan mutation, Workspace mutation or second execution/verification authority was introduced.

## 2026-09-19 — Phase 16 Batch 5: Durable Lifecycle and Checkpoint Persistence

- Added bounded file-backed `ProjectLifecycleCheckpointStore` with typed checkpoint round-trip, exact project/workspace isolation, deterministic JSON serialization, fail-closed corruption handling, bounded storage and atomic replacement.
- Added focused persistence regression coverage for round-trip, identity isolation, replacement, deletion/absence and malformed/corrupt records.
- Local validation: persistence **6/6 passed**; lifecycle/execution/verification regression **32/32 passed**; full backend **681 passed, 2 skipped**; compileall passed; git diff --check passed.
- Validation record: `docs/history/PHASE16_BATCH5_PROJECT_LIFECYCLE_PERSISTENCE_VALIDATION_2026-09-19.md`.
- Durable persistence remains a storage boundary only; automatic resume, scheduling, provider selection, execution, Workspace mutation and retry/recovery loops remain out of scope.

## Phase 16 — Batch 3: Artifact Contract + Bounded Artifact Management

- `df6c7a72994d263803e67815f7691b63eaac252c` — add the Phase 16 artifact contract.
- `9a0bf01fd93724e256ae49e57eeee6fc27d35f1d` — add bounded in-memory ArtifactManager.
- `320fc42e9e36c266dd41746d97ff680e0fb59aec` — add focused artifact contract tests.
- `688f9646b30af49bfac5c4939666cdc4a85176dd` — export artifact domain contracts.
- `48ce74c39876bfbeabf99d571288b7c0d1b9b00e` — add secure artifact file metadata boundary.
- `95a9adea89399b4671529ac618faa39a83fa0480` — harden artifact file metadata type checking.
- Local backend validation on 2026-09-19 — focused artifact **7/7 passed**; lifecycle/execution/process regression **38/38 passed**; full backend **671 passed, 2 skipped**; compileall **PASS**; git diff --check **PASS**.
- Documentation sync records the validated batch in the canonical Phase 16 handoff, Current Phase, project context and validation log.

## Phase 16 — Batch 2: Bounded Project Operation Execution

- `8591326d41389f89e645542a5a3b4079fe42ca70` — add bounded BUILD/TEST/LINT/FORMAT project lifecycle operation executor over the existing Action/Process boundary.
- `ef8bb986b7c2d6bab6430825ea2cd56851275c0a` — add focused lifecycle operation executor regression coverage.
- Local backend validation on 2026-09-19 — focused execution/lifecycle/process set **31/31 passed**; full backend **664 passed, 2 skipped**; compileall **PASS**; git diff --check **PASS**.
- Documentation sync records the batch in `docs/history/VALIDATION_LOG.md`, `docs/roadmap/CURRENT_PHASE.md`, `docs/roadmap/PHASE16_IMPLEMENTATION_HANDOFF.md`, `docs/00_PROJECT_CONTEXT.md` and the canonical project entrypoint.

## Phase 15 — Bounded Autonomous Execution Lifecycle

- PR #112 — `Phase 15: bounded autonomous execution lifecycle`.
- Branch: `phase15-lifecycle-orchestration`.
- Validated head: `fa8d9a5af85129d92b555d4bad5df7ee067fe96d`.
- Added the bounded `AutonomousExecutionLifecycle` composition boundary over VerificationEngine, DiagnosisEngine, RecoveryManager and RecoveryIntegrationBoundary.
- The lifecycle performs one deterministic evaluation only; it does not own provider selection, execution, retry/replan loops, persistence, scheduling or Workspace/TaskGraph mutation.
- Local focused Phase 15 lifecycle regression: **58/58 PASS**.
- Full backend regression: **631 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.

## 2026-09-19 — Phase 15 Recovery Integration Boundary

- Implemented explicit `request_id` propagation across Diagnosis and Recovery contracts.
- Added typed, immutable `ProviderRetryRequest` and `TaskReplanRequest` translation at the RecoveryIntegrationBoundary.
- Preserved Phase 14 as the provider-selection authority and Phase 13 as the replan validation/materialization authority.
- Focused recovery integration + recovery + diagnosis + verification regression: **48/48 tests passed**.
- Full backend validation on `phase15-integration-boundary`: **621 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — PASS.
- `git diff --check` — PASS.
- Validated implementation head: `86b1a155204529a779d11f9ac53add7c7c5dae32`.
- Validation record: `docs/history/VALIDATION_LOG.md`.

## 2026-09-19 — Phase 15 Recovery Contract + RecoveryManager Boundary

- Implemented bounded typed RecoveryPolicy / RecoveryInput / RecoveryDecision contracts and deterministic RecoveryManager.
- Added explicit recovery, retry, replan and Mission-level budgets with fail-closed exhaustion behavior.
- Enforced deterministic `RETRY → REPLAN → BLOCKED` strategy order.
- Kept RecoveryManager provider-neutral; TaskRouter remains the sole provider-selection authority.
- Added focused recovery + diagnosis + verification regression coverage: **41/41 tests passed**.
- Full backend validation on `phase15-recovery-contract`: **614 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — PASS.
- `git diff --check` — PASS.
- Implementation head before documentation sync: `099506a51c9e0ab62ec015bcc4d7a07c2b5948f7`.
- Validation record: `docs/history/VALIDATION_LOG.md`.

## 2026-09-19 — Phase 15 Diagnosis Contract + DiagnosisEngine Boundary

- Implemented the bounded typed DiagnosisInput / DiagnosisResult contract and deterministic DiagnosisEngine.
- Preserved Mission/Project/Task identity across execution and verification diagnosis.
- Added fail-closed classification for missing verification and verification identity mismatch.
- Kept diagnosis separate from retry/recovery decisions, provider selection, TaskGraph mutation/replan, persistence, Workspace mutation, credential inspection and Action-pipeline bypass.
- Focused diagnosis + verification regression: **24/24 tests passed**.
- Full backend validation on `phase15-diagnosis-contract`: **597 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — PASS.
- `git diff --check` — PASS.
- Implementation head before documentation sync: `0fb13dc02743f3ba7c5aaa2b71aa96b433e305aa`.
- Validation record: `docs/history/VALIDATION_LOG.md`.

## 2026-09-19 — Phase 15 Verification Contract + VerificationEngine Boundary

- Implemented the bounded typed VerificationInput / VerificationEvidence / VerificationResult contract and deterministic VerificationEngine.
- Preserved Mission/Project/Task identity and Task acceptance criteria as the authoritative verification scope.
- Enforced bounded, immutable evidence with deterministic criterion ordering and fail-closed handling of duplicate, unknown and incomplete evidence.
- Added focused regression coverage: **13/13 tests passed**.
- Full backend validation on `phase15-verification-contract`: **586 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — PASS.
- `git diff --check` — PASS.
- Validation record: `docs/history/VALIDATION_LOG.md`.
- Implementation head before documentation sync: `3fc8c8bff1fa48488b8c407bf744759aab6df8cb`.

## 2026-09-19 — Phase 14 Closure / Phase 15 Handoff

- Closed Phase 14 after implementation of Provider Session Domain, routing integration, orchestration runtime and bounded multi-attempt provider failover.
- Final Phase 14 failover PR #107 merge commit: `140f90f0412e549f3be4e3b576b1064dfb51c64e`.
- Phase 14 local evidence remains: focused 22/22 passed; full backend 573 passed, 2 skipped; compileall passed; git diff --check passed.
- Promoted Phase 15 to the current implementation phase in canonical project context/roadmap.
- Added the Phase 15 implementation handoff with a contract-first first batch: Verification Contract + VerificationEngine Boundary.

## 2026-09-19 — Phase 14 Bounded Provider Failover / Multi-Attempt Orchestration

- Added bounded multi-attempt provider failover over the existing TaskRouter / ProviderSession / ProviderExecutionBridge boundary.
- Enforced `max_provider_attempts` and `max_failover_transitions`.
- Created a fresh ProviderSession per attempt with deterministic attempt indices and excluded previously attempted providers.
- Failover occurs only after terminal FAILED attempts; COMPLETED, CANCELLED and BLOCKED outcomes remain terminal.
- Added regression coverage for successful failover, no eligible provider, and fail-closed budget exhaustion.
- Local validation: focused Phase 14 routing/runtime/session set **22/22 passed**; full backend **573 passed, 2 skipped**; compileall passed; git diff --check passed.
- Validation record: `docs/history/PHASE14_BOUNDED_FAILOVER_MULTI_ATTEMPT_VALIDATION_2026-09-19.md`.
## 2026-09-19 — Phase 14.2.2 Provider Orchestration Runtime

- Added bounded ProviderRuntimeCoordinator over canonical routing, ProviderSession lifecycle and ProviderExecutionBridge.
- Added success, blocked, failure and cancellation result handling with strict session lifecycle semantics.
- Preserved ACTIVE session state when provider cancellation fails.
- Added routing integration and runtime regression coverage.
- Local validation: focused runtime/routing/session set **16/16 passed**; compileall passed; git diff --check passed.
- Validation record: `docs/history/PHASE14_2_2_PROVIDER_ORCHESTRATION_RUNTIME_VALIDATION_2026-09-19.md`.

## 2026-09-19 — Phase 14.1 Provider Session Domain

- Phase 14.1 Provider Session Domain merged to main at `8f0491babf089f096eca2fc2f65d91e7fcb98ab4`.

## 2026-09-18 — Phase 13 implementation handoff

- Added `docs/roadmap/PHASE13_IMPLEMENTATION_HANDOFF.md` as the canonical new-session handoff for Phase 13.
- Recorded that Slice 13.1 is complete and that the next slice must be selected from repository/issue evidence rather than assumed.
- Linked the handoff from `docs/roadmap/CURRENT_PHASE.md`.

## Phase 13 — Slice 13.1 Planner / Project Plan Contracts
- `1ee340ed238cd2985fb3f91fc0c94e99cb758693` — merge Slice 13.1 bounded planner/project-plan contracts
- Local Backend validation on 2026-09-18 — compileall passed; focused planner contracts 7/7 passed; full backend 503/503 passed, 2 skipped; git diff --check passed
- Contract documentation: docs/backend/PLANNER_PROJECT_PLAN_CONTRACTS.md

## Phase 12 — Slice 12.5 Mission Intake / Project Bootstrap Contracts
- 9d185bc2da263dd55ecce6ecb1953c1c31311354 — merge Slice 12.5 mission intake and project bootstrap contracts
- Local Backend validation on 2026-09-18 — compileall passed; focused mission intake contracts 9/9 passed; full backend 496/496 passed, 2 skipped; git diff --check passed
- Contract documentation: docs/backend/MISSION_INTAKE_BOOTSTRAP_CONTRACTS.md

## Phase 12 — Slice 12.4 Bounded Mission / Task / Provider Memory Contracts
- 3069f10fb92339cec89812eb1677dc81ffcaf732 — merge Slice 12.4 bounded memory contracts
- 1cafcc1e52969f69f9dd354aacff7351108fa1b2 — correct independent global/per-scope capacity validation
- Local Backend validation on 2026-09-18 — compileall passed; focused memory contracts 8/8 passed; full backend 487/487 passed, 2 skipped; git diff --check passed
- Validation evidence: docs/history/VALIDATION_LOG.md
- Contract documentation: docs/backend/BOUNDED_MEMORY_CONTRACTS.md

## 2026-09-21 — Phase 18 Closure

- Formally closed the final roadmap phase after completing Batch 32 integrated application E2E acceptance and Batch 33 negative-path application E2E acceptance.
- Final Phase 18 evidence: Batch 32 **47/47 PASS** and Batch 33 **34/34 PASS**, with compileall and git diff --check passing for both batches.
- Batch 33 implementation PR #175 merged at `ae23386291cab65953dfdd7b8d67cb14c491cc70`; documentation closure follows in this bounded documentation batch.
- Added canonical closure record: `docs/history/PHASE18_CLOSURE_2026-09-21.md`.
- The Phase 12–18 roadmap now explicitly marks Phase 18 closed. No Batch 34 or Phase 19 is predefined.

# Engineering Changelog

## Phase 19 — Batch 7
- `5d89c38a98dd9bb4408d2509c4a02285f603aa57` — merge Phase 19 Batch 7: Semantic-to-Action Autonomous Execution (PR #197).
- Connected `StructuredIntelligenceResult` to the canonical Semantic → ActionProtocol → ActionValidator → ActionExecutor path while preserving ActionExecutor as the sole execution authority.
- Added fail-closed task/request identity checks, strict action canonicalization, malformed-action rejection, and full pre-execution validation to prevent partial execution from later validation failures.
- Local validation: focused **36/36 passed**; full backend **1012/1012 passed, 2 skipped**; compileall passed; git diff-check passed.
- Validation record: `docs/history/PHASE19_BATCH7_SEMANTIC_TO_ACTION_EXECUTION_2026-09-22.md`.

این سند فقط تاریخچه است؛ مرجع تصمیم معماری یا وضعیت فعلی نیست.

## Phase 10 — TaskService `provider_names` Input Boundary Hardening
- `e78515318188ccfabc70e458a9a32748c8c675a7` — reject empty/blank `providerNames` values at the Desktop `TaskService.queueTask()` input boundary before any HTTP request
- `985e563dbcc84580e8cdd107f62492bbb91a885b` — add focused regression coverage for empty/blank provider names and preservation of valid provider-name lists
- `f472fb7177002cc3b927a091e02389b8f57dc0db` — preserve established TaskService history/status failure semantics while retaining strict response validation
- `c874ba86a69385389934f47d7fb28aac428e2ad1` — preserve canonical malformed-history task failure ordering
- `2e505ebf9fca8d0cbb2f1f92351b0409e0196cdd` — align `main.dart` with the `TaskHistoryResult` return contract
- `3b0c3e6b8c92197ce2e857d558d8ce1cf254f45e` — align recent-task loading with the strict history pagination response contract
- `8ae05dc26974797e02358d8ac381591723023e73` — harden AgentShell sidebar `ListTile` material context and remove the unused `ProviderPanel` import
- Local Desktop validation on 2026-09-14 — focused TaskService **39/39 passed**; AgentShell navigation **6/6 passed**; full `flutter test` **125/125 passed**; `flutter analyze` passed; `git diff --check` passed
- Validation record: `docs/history/PHASE10_TASKSERVICE_PROVIDER_NAMES_INPUT_BOUNDARY_2026-09-14.md`

## Phase 10 — TaskHistoryViewer Selection Context Race Hardening
- `97618801ebbbb7c184dc8127c138d141f3d07130` — invalidate pending Task History detail selections when the History context is reset or the status filter changes
- `78c3c273cdff6ab41282bcab8a94ab3995c44609` — add deterministic regression coverage for stale task-detail response after History context change
- `0373d9efa2c4a5d014150c0691c72351ccf0905e` — record focused and full Desktop validation evidence
- Local Desktop validation on 2026-09-14 — context-race **1/1 passed**; stale-selection **1/1 passed**; TaskHistoryViewer **12/12 passed**; full `flutter test` **96/96 passed**; `flutter analyze` passed; `git diff --check` passed
- Validation record: `docs/history/PHASE10_TASK_HISTORY_VIEWER_SELECTION_CONTEXT_RACE_2026-09-14.md`

## Phase 10 — TaskHistoryViewer Stale Selection Hardening
- `37fb5f4553bbc7573cba2fe89849a7bec6047dbd` — guard stale asynchronous Task History detail responses with a selection generation
- `2b38d8b3d5b1128057522868718543fe31e62671` — add stale Task History selection regression coverage
- `3d0c19594003cfd90c2da36717418ea63f1a2cd3` — record focused and full Desktop validation evidence
- Local Desktop validation on 2026-09-14 — focused race **1/1 passed**; TaskHistoryViewer **12/12 passed**; full `flutter test` **95/95 passed**; `flutter analyze` passed; `git diff --check` passed
- Validation record: `docs/history/PHASE10_TASK_HISTORY_VIEWER_STALE_SELECTION_2026-09-14.md`

## Phase 10 — AgentShell Recent-Task Stale Selection Hardening
- `05abcd22fd849a63159c35bdaf35002e4a1168c1` — guard stale asynchronous Recent Task detail responses with a selection generation
- `9369def2df332ba990f48035140ef97c5a0e545d` — add stale Recent Task selection regression coverage
- `b0fba3976c5ef795246114a3a834177abc423338` — harden regression assertions and deterministic test viewport
- `5cb0290d1fb97958c04b472cdfcd3b2115fb8820` — record validation evidence
- Local Desktop validation on 2026-09-14 — AgentShell focused **6/6 passed**; full `flutter test` **94/94 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — TaskExecutionViewer Stale Response Hardening
- `fbad8b0b9a6647e31bb4345bdeabb2defc3936f1` — ignore stale refresh/cancellation/detail responses after selection changes or disposal
- `2f142ac7f990c3e275f03ceda384318b47a7c227` — add stale task detail response race regression coverage
- `87ee4167804ef7a7b10314c376316b5edb59faaf` — record validation evidence
- Local Desktop validation on 2026-09-14 — focused TaskExecutionViewer **7/7 passed**; full `flutter test` **93/93 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — TaskExecutionViewer Refresh / Cancellation Lifecycle Hardening
- `26c5fe5b775d6b98baf455c5570210e845aef1a3` — expose selected-task execution refresh
- `648317353e771620c6c44a42bdd39fabb0a99203` — add refresh regression coverage
- `3f51d02a39845cdd05f9cde23a6a09b428375514` — serialize refresh and cancellation lifecycle
- `2554809ec7b9418ec9b32a600a7d661df2cf01df` — assert cancellation action is hidden during refresh
- Local Desktop validation — focused refresh/cancellation coverage **6/6 passed**; full `flutter test` **92/92 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — TaskExecutionViewer Cancellation
- `66ffb17a215d42fe8974c9a90075c4f6f4ae1a1e` — expose task cancellation in `TaskExecutionViewer` using the existing `TaskService.cancelTask()` contract; no backend protocol or lifecycle state changed
- `60c48a66d8d31908f63d4c714f7dfae8394ade9f` — add execution-viewer cancellation regression coverage
- Local Desktop validation on 2026-09-14 — focused TaskExecutionViewer **4/4 passed**; full `flutter test` **90/90 passed**; `flutter analyze` passed; `git diff --check` passed
- Validation record: `docs/history/PHASE10_TASK_EXECUTION_VIEWER_CANCELLATION_2026-09-14.md`

## Phase 10 — Backend Process-Restart Recovery Batch Coverage
- `d36e7b639bf6e681aef45bb2f6819f2074354aa3` — add batch process-restart recovery regression coverage for queued/running/completed requests
- `d45ad33516f00b7fea5c00509c3de6d88745a85a` — record validation evidence
- Local Backend validation on 2026-09-14 — focused recovery **5/5 passed**; Task API recovery boundary **3/3 passed**; full backend **276/276 passed**

## Phase 10 — Backend Final Validation Documentation
- `ca1a1535c5df1f28efadc8889def24806cb8b8d1` — update final Backend validation record from 275 to 276 tests and record batch process-restart recovery evidence

## Phase 10 — TaskService Cancellation Response Contract Hardening
- `72c3f7bc8e89e2640f0036b3b9d7237fedc71eb1` — harden Desktop `TaskService.cancelTask()` request identity validation and require a confirmed `cancelled` terminal state before reporting successful cancellation
- `25523fa5fdcb0fe128f8c8522d1c6e308d239ebb1` — add focused cancellation response contract regression coverage
- Local Desktop validation — focused cancellation **6/6 passed**; TaskService **13/13 passed**; full `flutter test` **70/70 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — MetricsService Contract Hardening
- `8388982c7ca9178ea1dee228ff4f0faaada5c10c` — harden Desktop `MetricsService` response parsing, status handling, timeout behavior, and required metric type validation
- `6d6447bc0e4b6e795851724c9d1ee25762c22238` — add focused MetricsService malformed-contract regression coverage
- `44b0b6630b33dc2e86ea93132b4fbb546f2f9dfb` — align TaskExecutionViewer metrics fixture with the actual backend seven-key metrics contract
- Local Desktop validation — focused MetricsService **4/4 passed**; TaskExecutionViewer **3/3 passed**; full `flutter test` **64/64 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — BridgeServer Response Failure Semantics
- `23624b1e5677062ac3f334aa40d404857d2917ac` — prevent `GET /response` from reporting `success: true` when no provider response is available
- `7119876f6e9027a78673c9153f8a9a4cb7074621` — add regression coverage for unavailable provider responses
- Validation pending local Desktop test execution

## Phase 10 — TaskHistoryViewer Pagination Lifecycle Hardening
- `804e1ebea44837d97bee1f39f8a6dd134747ffe8` — harden `TaskHistoryViewer` pagination lifecycle: clear in-flight pagination state on filter reset and preserve pagination state on load-more failure while exposing retry
- `edf312455698c1cf7b1a12d02181f1cca94841fa` — add focused regression coverage for load-more failure/retry and filter-reset race behavior
- `7abd308053d85ec360ccb1d25e35a2e6e16e2a4b` — correct pagination lifecycle regression assertion so it validates state/retry behavior without relying on an off-screen list item
- Local Desktop validation — pagination lifecycle focused **2/2 passed**; TaskHistoryViewer focused **12/12 passed**; full `flutter test` **60/60 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — ProviderService Polling Lifecycle Hardening
- `1dec73cceac789c6af23706a775ef182200e6145` — treat `cancelled` as terminal in Desktop `ProviderService` polling and add bounded polling timeout/interval controls
- `331c53321be9cad6917dc07fb76a87ded842e5c5` — fix ProviderService timeout test import for `TimeoutException`
- Local Desktop validation — focused ProviderService **9/9 passed**; full `flutter test` **54/54 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — AIWebView / Provider Lifecycle Hardening
- `c002b38a3a8005257d7376836c31b12af5d8eab7` — harden Desktop `ProviderService` response parsing, timeout/error handling, injectable HTTP client, and request identity validation
- `5d7c4057bd895f7bb1b6c5b0a40472ee052a30bb` — fix ProviderService test/import integration
- `dea81f3c93242f204c8ce5605df1a4ce12b0eabb` — add focused ProviderService malformed-response regression coverage
- `3aa95d387946547ebc26704787bdb28045e64dae9` — harden `AIWebViewManager` provider lifecycle against disconnect/controller-ready races and clean bridge registration state
- `d6be5a6674ea01871523c5eca66c2267c1083c51` — add focused AIWebViewManager lifecycle regression coverage
- `bc0986d671bbd3aab9558f0d9be4c51406be15ee` — remove direct `WebViewBridgeService.register()` ownership from `AIWebView`; bridge registration remains owned by `AIWebViewManager`
- Local Desktop validation — ProviderService focused **7/7 passed**; full suite **52/52 passed** after lifecycle hardening; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — Desktop Task Provider Selection Contract
- `36441c957b8b01d56dcf37630c898353bd652415` — expose optional `providerNames` through Desktop `TaskService.createTask()` and `queueTask()` and serialize it as the existing `provider_names` Task API field
- `7e5c3a42636faf2891d208a21fc6888a5f06f308` — add regression coverage for selected-provider payloads and legacy payload compatibility
- Local Desktop validation — focused `task_service_test.dart` passed; full `flutter test` **43/43 passed**, `flutter analyze` passed, `git diff --check` passed

## Phase 10 — Desktop Task Submission Rejection Hardening
- `674f3f6785ca072b7c9d07dde4e56bd33c423540` — restore `desktop/lib/main.dart` after accidental truncation and preserve the `queued['success']` rejection guard
- Local Desktop validation — `flutter test` **40/40 passed**, `flutter analyze` passed, `git diff --check` passed

## Phase 10 — Task API Provider Selection Boundary Hardening
- `152ccb6f7f5017dd27958f0a33b1ca704bd5b72d` — harden `POST /api/v1/task` `provider_names` validation to a non-empty list of non-empty strings
- `6da0e43560f6db6045b406226f7fd4539e831db9` — add regression coverage for malformed and valid `provider_names` payloads
- Local backend validation — focused `11/11` tests passed; full backend suite `142/142` tests passed

## Phase 10 — Desktop Task History & Execution Detail Integration
- `225b948098ce4fe804bf20e07eef13b4dea42f51` — route the remaining `main.dart` workspace file-open consumer through canonical `WorkspaceService`
- `4eea0455b0631f7a394c2efa2c85da7a7a3b7e94` — remove obsolete duplicate `desktop/lib/services/filesystem_service.dart` after consumer tracing
- `854efd514fa8b0e2f9085fb953dc90c1a621082b` — align Desktop `WorkspaceService.scanWorkspace()` with the backend `files` response contract and harden malformed payload parsing
- `83615b7d4d9f7f2da182d53bfeff5fff985cfce9` — add focused `WorkspaceService` contract tests
- `564d95b632427976e1680eb4b13ed4191d8bd6d9` — route Workspace Explorer through the canonical `WorkspaceService`
- `61a5c2b0c43aef6e307510e6010273580f0a3897` — add focused Workspace Explorer widget coverage
- `4d00e36569de000278179cf95e98eb40d4345916` — record Workspace Explorer → WorkspaceService consolidation validation evidence
- `dd77b4e5d6e16b6de269e8242cc38b4f4d4fc166` — sync canonical project context with final Workspace Explorer consolidation validation
- `64db8d5a09659e61e5c19a02fc5f95f8fcde9463` — sync project context with final Workspace Explorer consolidation validation
- `0b084ba` — connect Task History selection to Task Execution Detail
- `1af7a73` — preserve the task history detail navigation contract
- `1af6603` — open historical task details from the Execution Viewer
- `26eddff` — validate Task History detail navigation with focused widget tests
- `f4ceed87285dad026014ffae7e3df540b3d7fee7` — expose Task History navigation from the Desktop shell
- `36ebfde55b26472df6cb92853683e1fd974be645` — validate route-style Task History navigation

## Phase 9 — Desktop ↔ Backend Integration & E2E Hardening
- `4a8706a6759d5f0fcc240d3b5d8ac3636fe69ef9` — inject HTTP client into `TaskService` for deterministic contract tests
- `842744ffbd68495349f89c16562601b80540a36b` — add six Desktop Task API contract tests
- `c2edf95326a709bb51b0d2258909810a07265160` — record Slice 9.1 validation evidence
- `56f0229b7f50f0ed15bccad07a31e21ed1b2cdc7` — close Slice 9.1 and define Slice 9.2
- `134cea882f26fb9769418b391d9f216d1a0ef5e9` — harden WebView bridge request validation
- `dc96bff40cc907807e56df31072a257ae4ca212f` — classify malformed bridge JSON as client error
- `42ad6cd040870827ea5143eda45d288de31386cc` — add WebView bridge boundary coverage
- `7354d40b366616899866257a3a17de08289eed6e` — align malformed payload expectation
- `faff53f2f07a1f6ec9dba5c36a790884aa72235b` — harden bridge lifecycle, timeout, cancellation and cleanup
- `a906c9674facaa6231305d54a3404a47f935d4fe` — add bridge cancellation endpoint
- `6173051ee0213688fa13c2e728773cb71db44fd8` — add bridge cancellation contract tests
- `3709deb00ea266bc69a44ff861bee05715562220` — propagate cancellation from ProviderBridge to Desktop Bridge
- `208d885eac3b95404dc5474b0b44df4c236fd3e3` — deduplicate propagated request cancellation
- `d6598caec10e0045354466ffb349a331698d1050` — add Task API request identity lifecycle coverage and align it with the actual state machine
- `490d0b76ae0a6be131c28c306fddffa790b7748f` — close Slice 9.4 in the current phase roadmap
- `caf048509c63013d7c9b38f7e1af69c2f2492271` — record final Slice 9.4 validation evidence
- `e4a96c8a65b27a15554d658f011209f2bccc24c7` — sync canonical project context after Phase 9 closure

## Phase 19 — Batch 3
- `59fec06cbebdfed559d898588cbc0f0cf946edf3` — merge Phase 19 Batch 3: explicit Mission / Project / ProjectPlan / TaskGraph materialization boundary
- Added `MissionProjectPlanMaterializationBoundary` with fail-closed proposal validation, canonical SemanticPlannerMaterializer delegation, Mission/Project identity preservation, and TaskGraph authority preservation
- Added direct materialization and composition-root regression coverage and backend contract documentation
- Local validation — focused **38/38 passed**; full backend **981/981 passed, 2 skipped**; compileall passed; git diff-check passed


## Phase 19 — Batch 8
- `c450aaeb969deca5a7727444eed52c6f8b23b546` — merge Phase 19 Batch 8: Verification / Diagnosis / Recovery / Replan Loop (PR #198).
- Composed canonical Verification → Diagnosis → bounded Recovery → Retry/Replan Integration into a deterministic decision boundary.
- Retry and replan remain emitted intents rather than locally executed operations; recovery remains budgeted and fail-closed.
- Local validation: focused **69/69 passed**; full backend **1021/1021 passed, 2 skipped**; compileall and git diff-check passed.


## Phase 19 — Batch 9
- `d11fd0f51bf28ba9323bc85f5a19acdbec0a54ad` — merge Phase 19 Batch 9: Local Intelligence Runtime (PR #199).
- Added the deterministic local implementation behind the replaceable `IntelligenceRuntime` contract.
- Explicit mission intent with acceptance criteria produces a bounded proposal; ambiguous/project/task intent fails closed to `CLARIFY`.
- Local validation: focused **42/42 passed**; full backend **1031/1031 passed, 2 skipped**; compileall and git diff-check passed.


## 2026-09-22 — Phase 19 Batch 10
- Merged PR #200: Autonomous Product E2E Acceptance.
- Added the bounded autonomous product acceptance composition from MissionIntakeRequest through terminal Mission completion evidence.
- Local validation: 19/19 focused PASS; 1033/1033 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS.
- Phase 19 is now closed; Phase 20 may be planned.
