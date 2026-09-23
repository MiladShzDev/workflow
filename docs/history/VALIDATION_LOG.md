## 2026-09-23 — Phase 21 Batch 21.5 — Persistent Project Execution State

Branch: `phase21-batch21-5-persistent-project-execution-state`

Validated implementation head: `324f0e666d63a5abd62827b6befe9a7eef572ba8`

Commands:

```bash
python -m unittest \
  tests.test_project_execution_state \
  tests.test_project_execution_model \
  tests.test_project_lifecycle_persistence \
  tests.test_project_workspace_contract

python -m compileall -q agent api core main.py

git diff --check
```

Result:

- **28/28 tests PASS**
- **compileall PASS**
- **git diff --check PASS**
- No test failure or compiler error observed in the final validation run.

PR #213: `Phase 21.5 — Persistent Project Execution State`.

Status: **PASS — local validation complete; documentation synchronized; merge pending.**

## 2026-09-23 — Phase 21 Batch 21.4: Project Phase / Batch / Task Execution Model — Final Local Validation

- Branch: `phase21-batch21-4-project-phase-batch-task-model`.
- Validated implementation head: `b66693ba97104525d9b9fe8d9b379895903e3930`.
- Command:
  `python -m unittest tests.test_project_execution_model tests.test_planner_builder`
- Result: **14/14 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Validation was rerun after the test-helper correction so one-task TaskGraphs use a valid `max_parallelism=1`.
- Evidence covers deterministic phase/batch ordering, exact task coverage, dependency-order contradiction rejection, same-batch dependency acceptance, batch ownership validation, and ProjectPlan/TaskGraph identity preservation.
- Contract: `docs/backend/PROJECT_EXECUTION_MODEL_CONTRACT.md`.
- Local developer validation is the acceptance authority.

Status: **PASS — Batch 21.4 validated locally, documentation synchronized and squash-merged to `main` at `0ff315eef5cccc0c0a49c9e881ea6c9aa72d5d09`.**

## 2026-09-23 — Phase 21 Batch 21.3: Architecture / Technology Plan Contract — Final Local Validation

- Branch: `phase21-batch21-3-architecture-technology-plan-contract`.
- Validated implementation head: `8298650615279d4be0b7818f80e958ec67354cd6`.
- Command:
  `python -m unittest tests.test_project_architecture_plan_contract tests.test_planner_builder tests.test_planner_proposal tests.test_planner_specification tests.test_project_workspace_contract`
- Result: **36/36 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Evidence covers deterministic architecture-plan materialization, ProjectPlan integration and identity preservation, bounded-field rejection, planning-directory persistence round-trip, persisted identity mismatch rejection, and regression coverage for the first-class project workspace contract.
- Contract: `docs/backend/PROJECT_ARCHITECTURE_PLAN_CONTRACT.md`.
- Local developer validation is the acceptance authority.

Status: **PASS — Batch 21.3 implementation validated locally and squash-merged to `main` at `d8002d1afdb712b3a23c89b17c2b79dee6713819`.**

## 2026-09-23 — Phase 21 Batch 21.2: Project Workspace Contract & Lifecycle — Final Local Validation

- Branch: `phase21-batch21-2-project-workspace-contract-lifecycle`.
- Final validated implementation head: `a3277b5a5c28d25016805162117c99a083b2dd46`.
- Command:
  `python -m unittest tests.test_project_workspace_contract tests.test_phase21_batch21_1_project_mission_initialization tests.test_project_bootstrap_integrator tests.test_application_intent_integration`
- Result: **25/25 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- One non-fatal Python 3.14 `ResourceWarning` was emitted for implicit `TemporaryDirectory` cleanup.
- Evidence covers deterministic/idempotent project workspace creation, identity collision rejection, traversal rejection, symlink rejection, legacy-workspace isolation, project bootstrap integration, optional workspace-creation semantics and application-intent regression.
- Contract: `docs/backend/PROJECT_WORKSPACE_CONTRACT.md`.
- Local developer validation is the acceptance authority.

Status: **PASS — Batch 21.2 implementation validated locally, documentation synchronized and merged to `main`.**

## 2026-09-23 — Phase 21 Batch 21.1: Project Mission Initialization — Final Local Validation

- Branch: `phase21-batch21-1-project-mission-initialization`.
- Final validated implementation head: `86f2ab5bba947f97869e6d03a7621d0d3e372e40`.
- Focused command:
  `python -m unittest tests.test_phase21_batch21_1_project_mission_initialization tests.test_project_bootstrap_integrator tests.test_application_intent_integration`
- Result: **18/18 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- One non-fatal Python 3.14 `ResourceWarning` was emitted for implicit `TemporaryDirectory` cleanup; it did not affect test success.
- Acceptance evidence covers project metadata initialization without Workspace mutation, Mission / Project / TaskGraph identity rejection, metadata-idempotent repeated initialization, TaskRunner admission before execution, and fail-closed initialization failure.
- Contract: `docs/backend/PROJECT_MISSION_INITIALIZATION_CONTRACT.md`.
- PR #209: open, mergeable, draft; local validation is the acceptance authority.

Status: **PASS — Batch 21.1 implementation and local validation completed. Documentation synchronized; merge remains pending.**

## 2026-09-23 — Phase 20 Batch 1: Production Autonomous Runtime & Real-World Execution Gap Audit — Final Validation

- PR #202 — Phase 20 Batch 1 coding-intent routing fix; squash-merged to main.
- Merge commit: `d9d1534d2074ba159312cd55dd10997b84caba78`.
- Focused coding routing/execution/decomposer validation: **13/13 PASS**.
- Phase 19 regression suite: **7/7 PASS**.
- Backend `python -m compileall -q agent api core main.py`: **PASS**.
- Desktop `flutter analyze`: **PASS — No issues found!**
- Desktop `flutter test`: **173/173 PASS**.
- `git diff --check`: **PASS**.
- Real production task request `3ce13a2f-f38e-4391-bc12-78f8575044d6`: terminal **completed**.
- Real terminal action: `create_file`, `success: true`, `path: test09.dart`.
- Physical artifact verified at `/Users/milad/Documents/Develop/test/test09.dart`; verified source contains `CounterTest` Flutter widget implementation.
- Backend `127.0.0.1:8765` and `/health` HTTP 200 evidence verified.
- Desktop provider WebViews restored; direct Bridge `127.0.0.1:9876` availability verified.
- ChatGPT response extraction reached 3/3 stable samples and returned actual Dart source.
- Runtime/generated `backend/data/` files are classified as execution residue, not implementation artifacts; they are excluded from the acceptance implementation scope.
- History: `docs/history/PHASE20_BATCH1_PRODUCTION_RUNTIME_VALIDATION_2026-09-23.md`.

Status: **PASS — Phase 20 Batch 1 validated and closed. Batch 2 is next.**

## 2026-09-22 — Phase 19 Batch 7: Semantic-to-Action Autonomous Execution — Final Local Validation

- PR #197 — Phase 19 Batch 7: Semantic-to-Action Autonomous Execution.
- Final validated PR head: `af682ac043c3fbc3b1e5c1f3a0a57f4455c5e1a8`.
- Merge commit: `5d89c38a98dd9bb4408d2509c4a02285f603aa57`.
- Focused Semantic-to-Action + ActionProtocol + ActionValidator + composition-root suite: **36/36 PASS**.
- Full backend unittest discovery: **1012/1012 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- The first focused command referenced nonexistent `tests.test_action_validator`; the repository's actual validator modules were then used and the corrected focused suite passed 36/36.
- Full-suite output included one non-fatal Python 3.14 `ResourceWarning` for implicit `TemporaryDirectory` cleanup; the suite still completed successfully.
- Validated scope: structured Intelligence results cross the existing Semantic Layer, ActionProtocol and ActionValidator boundaries before ActionExecutor execution; all actions are validated before the first execution to prevent partial execution from later validation rejection.
- No provider/routing, credential, scheduler, persistence, retry/replan, verification/recovery or new Workspace execution authority was introduced.
- History: `docs/history/PHASE19_BATCH7_SEMANTIC_TO_ACTION_EXECUTION_2026-09-22.md`.

Status: **PASS — Batch 7 implementation validated locally and merged to main. Batch 8 is next.**

## 2026-09-22 — Phase 19 Batch 6: Provider / Intelligence Assignment & Structured Results — Final Local Validation

- PR #196 — Phase 19 Batch 6: Provider / Intelligence Assignment & Structured Results.
- Final validated PR head: `ca98bdb5f8f092879e476ee10f61fae6ba1c10b7`.
- Merge commit: `f74b97476f9527836feec9fd4eeeaa03694726e9`.
- Focused Batch 6 + provider routing + composition-root suite: **20/20 PASS**.
- Full backend unittest discovery: **1004/1004 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Full-suite output included one non-fatal Python 3.14 `ResourceWarning` for implicit `TemporaryDirectory` cleanup; the suite still completed successfully.
- Validated scope: immutable provider assignment bound to an existing `RoutingDecision`, fail-closed provider/request identity validation, typed non-executable structured results, composition-root exposure, and direct negative-path coverage.
- `TaskRouter` remains the sole provider-selection authority; no provider credential, Workspace, Action execution, scheduler, persistence, retry/failover or autonomous recovery/replan authority was introduced.
- History: `docs/history/PHASE19_BATCH6_PROVIDER_INTELLIGENCE_ASSIGNMENT_2026-09-22.md`.

Status: **PASS — Batch 6 implementation validated locally and merged to main. Batch 7 is next.**

## 2026-09-22 — Phase 19 Batch 5: Autonomous Task Scheduling & Orchestration — Final Local Validation

- PR #195 — Phase 19 Batch 5: Autonomous Task Scheduling & Orchestration.
- Final validated PR head: `32c7c3b964f86ffcbbca4a30a2edad91028ec162`.
- Merge commit: `7f542c316eeb019d27fe91c2bfd8c918176f069f`.
- Focused scheduler/composition/E2E suite: **16/16 PASS**.
- Full backend unittest discovery: **997/997 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Full-suite output included one non-fatal Python 3.14 `ResourceWarning` for implicit `TemporaryDirectory` cleanup; the suite still completed successfully.
- The initial focused failure was a test expectation mismatch for a parallel wave: an independent task can complete in the same wave as a failed task. The test expectation was corrected without changing production scheduler semantics, then the full validation set was rerun successfully.
- Validated scope: replaceable TaskScheduler/TaskDispatcher contracts, deterministic dependency-aware bounded waves, max-parallelism enforcement, exact task identity, terminal stop semantics, cancellation propagation, and composition-root exposure.
- No Intelligence reasoning, provider/model selection, credential, Workspace, Action execution, persistence, or autonomous retry/replan authority was introduced.
- History: `docs/history/PHASE19_BATCH5_AUTONOMOUS_TASK_SCHEDULING_2026-09-22.md`.

Status: **PASS — Batch 5 implementation validated locally and merged to main. Batch 6 is next.**

## 2026-09-22 — Phase 19 Batch 4: Intelligence Runtime Provider Boundary — Final Local Validation

- PR #194 — Phase 19 Batch 4: Intelligence Runtime Provider Boundary.
- Validated implementation head: `ee99f274f7a246a6d03494dd6777f2bceea34b8b`.
- Merge commit: `0012c85731e276a310c7f617dc2b335bb21ca6ef`.
- Focused runtime/Intelligence/composition suite: **45/45 PASS**.
- Full backend unittest discovery: **988/988 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- The supplied shell emitted `cd: no such file or directory: backend` because the developer was already in `backend`; the validation commands then ran successfully from the correct directory.
- Full-suite output included one non-fatal Python 3.14 `ResourceWarning` for implicit TemporaryDirectory cleanup; the suite still completed successfully.
- Validated scope: replaceable IntelligenceRuntime contract, fail-closed runtime boundary, RuntimeIntelligenceAdapter, request identity preservation, malformed runtime-output rejection, proposal identity validation, and composition-root exposure.
- No provider/model/local LLM, provider-routing, credential, Workspace, scheduler/runtime execution, persistence, or autonomous-loop authority was introduced.
- History: `docs/history/PHASE19_BATCH4_INTELLIGENCE_RUNTIME_PROVIDER_BOUNDARY_2026-09-22.md`.

Status: **PASS — Batch 4 implementation validated locally and merged to main. Batch 5 is next.**

## 2026-09-22 — Phase 19 Batch 2: Intent Understanding & Intake — Final Local Validation

- PR #192 — Phase 19 Batch 2: Intent Understanding & Intake.
- Validated implementation head: `b4f558dae4e3a830b21f595b7576c5a16094098c`.
- Merge commit: `34cbc070317ce72c8b4ccc84759e48d77950eb35`.
- Focused Intent Understanding / Mission Intake / Intelligence / composition-root suite: **34/34 PASS**.
- Full backend unittest discovery: **977/977 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Full-suite output included one non-fatal Python 3.14 `ResourceWarning` for implicit TemporaryDirectory cleanup; the suite still completed successfully.
- Validated scope: replaceable IntentUnderstanding contract, fail-closed boundary, conservative deterministic classification, explicit acceptance-criteria parsing, request identity preservation, malformed-output rejection, and composition-root exposure.
- No provider/model/local LLM, NLP/external model dependency, Mission/Project/ProjectPlan/TaskGraph materialization, Workspace, credential, provider-routing, scheduler/runtime, execution, or persistence authority was introduced.
- History: `docs/history/PHASE19_BATCH2_INTENT_UNDERSTANDING_INTAKE_2026-09-22.md`.

Status: **PASS — Batch 2 implementation validated locally and merged to main. Batch 3 is next.**

## 2026-09-22 — Phase 19 Batch 1: Intelligence Architecture & Contract Boundary — Final Local Validation

- PR #191 — Phase 19 Batch 1, rebased onto current main after Phase 18 PR #190 closure.
- Merge commit: `8ad1a1b80c443b24c51356ea8fece962e92d3384`.
- Validated implementation head before merge: `82d5482913d0fca9e923d73bb49f08fe453a9789`.
- Focused contract/regression suite: **37/37 PASS**.
- Full backend unittest discovery: **967/967 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Full-suite output included non-fatal Python 3.14 `ResourceWarning` messages for implicit TemporaryDirectory cleanup; the suite still completed successfully.
- Validated scope: replaceable Intent Intake and Intelligence contracts, immutable request/proposal/decision envelopes, fail-closed validation, deterministic materialization through the existing `SemanticPlannerMaterializer`, composition-root contract slots, and direct negative-path coverage.
- No provider/model/local LLM was selected; no Workspace, credential, provider-routing, scheduler/runtime, execution, or persistence authority was introduced.
- History: `docs/history/PHASE19_BATCH1_INTELLIGENCE_CONTRACT_BOUNDARY_2026-09-22.md`.

Status: **PASS — Batch 1 implementation validated locally and merged to main. Batch 2 is next.**

## 2026-09-22 — Phase 18 Batch 33 Post-merge Regression Correction (PR #190)

- Targeted Mission/Project/application E2E validation: **17/17 PASS**.
- Full backend unittest discovery: **955/955 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- PR #190 merge commit: `87b694b9f78e75a7c42c35b4c507dfab8dd3ce73`.
- Validated PR head before merge: `231be0ce014725231bcf3a716ef3860920e6ebfa`.
- Corrected stopped/partial TaskGraph admission semantics and preserved admitted Mission identity in Project E2E results.
- Phase 18 remains formally CLOSED; this entry records closure validation after the post-merge regression correction.

## 2026-09-21 — Phase 19 Batch 2: Design System Foundation — Final Local Validation

- PR #179 — Phase 19 Batch 2: Design System Foundation.
- Squash merge commit: e8467ca91de5c2dd096ab5196cecebdc9acb701a.
- Validation history: docs/history/PHASE19_BATCH2_DESIGN_SYSTEM_2026-09-21.md.
- cd desktop && flutter analyze — **PASS** (No issues found!).
- cd desktop && flutter test — **PASS; 173 tests passed**.
- cd desktop && flutter test test/design_system/myagent_theme_test.dart — **PASS; 3 tests passed**.
- git diff --check — **PASS**.
- Real macOS normal-size rendering — **PASS**; no clipping/overflow observed in the validated shell surfaces.
- Real macOS minimum-size rendering — **PASS** at the enforced native minimum of 1180×720.
- Attempt to resize below 1180×720 — **PASS**; minimum native window constraint prevented undersized rendering.
- Resize above the minimum — **PASS**.

Validated scope:
- Design tokens, theme foundation, reusable presentation primitives and lifecycle presentation vocabulary were added.
- StatusCard narrow-width behavior was hardened with a compact layout path.
- Native macOS window initialization enforces the product minimum while preserving larger resize behavior.
- Existing execution/submission/cancellation/workspace semantics remain outside the presentation layer.

Status: **PASS — Batch 2 implementation and acceptance validated locally and merged to main.**

### Documentation sync note

Batch 2 is now reflected in the canonical project-state, current-phase and validation-history records. The next defined workstream is Phase 19 Batch 3: Application Shell + Core Workflow UX.

## 2026-09-21 — Phase 18 Closure

- Formally closed Phase 18 after Batch 32 integrated happy-path application E2E acceptance and Batch 33 negative-path application E2E acceptance.
- Batch 32 evidence: **47/47 PASS**; compileall **PASS**; git diff --check **PASS**; PR #173 merged at `0750f4fcb6775212effcb687505495176e612047`.
- Batch 33 evidence: **34/34 PASS**; compileall **PASS**; git diff --check **PASS**; PR #175 merged at `ae23386291cab65953dfdd7b8d67cb14c491cc70`; final validated implementation head `6b0d0c904cd01bca2f8d65981b50d1f4ff463d63`.
- Closure record: `docs/history/PHASE18_CLOSURE_2026-09-21.md`.
- Final state at Phase 18 closure: **Phase 18 CLOSED**. Batch 33 was the final Phase 18 batch; Phase 19 was subsequently established as the next bounded product/UI workstream.

## Phase 18 — Batch 33: Negative-Path Application E2E Acceptance — Final Local Validation — 2026-09-21

- PR #175 — Phase 18 Batch 33: negative-path application E2E acceptance.
- Squash merge commit: `ae23386291cab65953dfdd7b8d67cb14c491cc70`.
- Implementation head validated before merge: `6b0d0c904cd01bca2f8d65981b50d1f4ff463d63`.
- Local validation from `backend`: **34/34 tests PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- History: `docs/history/PHASE18_BATCH33_NEGATIVE_PATH_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`.

Validated behavior:
- provider execution failure remains terminal `failed` at `PROVIDER_EXECUTION` with no artifact/completion;
- blocked routing remains terminal `blocked` at `ROUTING` with no provider/action/lifecycle/artifact/completion;
- recoverable verification enters bounded `RECOVERY` with diagnosis/recovery evidence and no artifact/completion;
- stopped TaskGraph outcomes propagate through Mission/Project E2E without incorrectly invoking completion admission/finalization;
- completed-path Mission semantics remain intact: terminal result is `COMPLETED`, while original Mission identity remains available through TaskGraph bootstrap evidence.

Status: **PASS — Batch 33 implementation validated locally and merged to main; documentation closure recorded.**

## Phase 18 — Batch 32: Integrated Application E2E Acceptance — Final Local Validation — 2026-09-21

- PR #173 — Phase 18 Batch 32: integrated application E2E acceptance.
- Squash merge commit: 0750f4fcb6775212effcb687505495176e612047.
- Implementation head validated locally: 11fc1bbb0f360de35281eccf0126cd32c788f54.
- Local validation command set completed from backend: 47/47 tests PASS; python -m compileall -q agent api core main.py PASS; git diff --check PASS.
- The initial Batch 32 test failure was corrected against the repository's actual TaskRoutingRequirements contract: required_capabilities, not capabilities. The correction was test-only.

Validated behavior:
- real application submission boundary is exercised from admitted Mission / Project / ProjectPlan / TaskGraph input;
- TaskGraph task inputs are bound through the existing Batch 31 boundary before application submission;
- preparation, invocation, use-case, caller, entry point, integration and runtime boundaries are traversed in the real composition;
- Project E2E, Mission E2E and TaskGraph E2E composition reaches routing, provider execution, Action execution, project lifecycle, verification, artifact and terminal completion;
- Mission / ProjectPlan / Task identity is preserved and the terminal result is completed with the expected stage sequence;
- external provider transport and deterministic lifecycle execution are test doubles, while application/domain composition boundaries remain real;
- no production authority, scheduler, retry loop, persistence model, HTTP route, Workspace authority or duplicate completion/verification authority was introduced.

Status: PASS — Batch 32 implementation validated locally and merged to main; documentation closure follows in the bounded documentation batch.

## Phase 18 — Batch 31: Application TaskGraph Input Binding — Final Local Validation — 2026-09-21

- PR #170 — `Phase 18 Batch 31: application TaskGraph input binding`.
- Squash merge commit: `33b46435accb7861ad2a71b3fb0d8c93c3acbb79`.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_TASK_INPUT_BINDING_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH31_APPLICATION_TASK_INPUT_BINDING_2026-09-21.md`.
- Focused Batch 31 + related Phase 18 application tests: **35/35 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS; no errors reported**.
- `git diff --check` — **PASS; no errors reported**.
- GitHub combined status for the implementation head had no registered status checks; local developer validation is authoritative.

Validated behavior:
- the binding boundary consumes an already-admitted Mission / Project / ProjectPlan / TaskGraph and a callable task-input factory;
- TaskGraph traversal follows deterministic topological order;
- the factory is invoked exactly once per admitted task;
- task, mission, project and project_plan identity substitutions are rejected;
- bound inputs cover exactly the admitted TaskGraph task IDs;
- `submit_project(...)` binds once, delegates once through the canonical submission path, and preserves the existing application result identity;
- AgentContainer remains the composition root;
- the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged;
- no new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Status: **PASS — Batch 31 implementation validated locally and merged to main; documentation closure recorded separately.**

## Phase 18 — Batch 30: Application Submission Boundary — Final Local Validation — 2026-09-21

- PR #168 — `Phase 18 Batch 30: application submission boundary`.
- Squash merge commit: `c87094daad76a80d1156109848e7bc07d82d5d9b`.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_SUBMISSION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH30_APPLICATION_SUBMISSION_2026-09-21.md`.
- Focused Batch 30 + related Phase 18 tests: **30/30 PASS**.
- `python -m compileall -q agent api core main.py` — **no errors reported in supplied local validation output**.
- `git diff --check` — **no errors reported in supplied local validation output**.

Validated behavior:
- submission delegates exactly once to the existing Batch 29 preparation/invocation composition;
- Mission / Project / ProjectPlan evidence and task inputs are propagated unchanged;
- exact `SoftwareFactoryApplicationResult` identity is preserved;
- AgentContainer remains the composition root;
- the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged;
- no new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Status: **PASS — Batch 30 locally validated and merged to main.**

`cd backend` in the supplied shell output returned a harmless path error because the developer was already in `backend`; the validation suite then ran and passed 30/30.

## Phase 18 — Batch 29: Preparation-to-Invocation Composition Boundary — Final Local Validation — 2026-09-21

- PR #166 — `Phase 18 Batch 29: preparation-invocation composition`.
- Squash merge commit: `9ac77edf53deb01aaf5ef0103f48a232306543cb`.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_PREPARATION_INVOCATION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH29_PREPARATION_INVOCATION_2026-09-21.md`.
- Focused Batch 29 + related Phase 18 tests: **27/27 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

Validated behavior:
- preparation is invoked exactly once;
- preparation failures prevent invocation;
- preparation output must be canonical `SoftwareFactoryApplicationUseCaseInput`;
- the exact prepared input is passed unchanged to the invocation adapter;
- the exact invocation result is returned unchanged;
- AgentContainer remains the composition root;
- the legacy `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged;
- no new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Status: **PASS — Batch 29 locally validated and merged to main.**

## Phase 18 — Batch 28: Application Input Preparation Boundary — Final Local Validation — 2026-09-21

- PR #163 — `Phase 18 Batch 28: application input preparation boundary`.
- Squash merge commit: `ff75d2c1103527b1dfb0bf660d338b46f55ca08d`.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_INPUT_PREPARATION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH28_APPLICATION_INPUT_PREPARATION_2026-09-21.md`.
- Focused Batch 28 tests: **7/7 PASS**.
- Phase 18 application preparation/invocation regression: **23/23 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

Validated behavior:
- the preparation boundary accepts the canonical Mission, Project, ProjectPlan and TaskGraph-keyed task-input evidence types;
- Mission ↔ Project and ProjectPlan ↔ Mission / Project identity relationships are enforced;
- TaskGraph task IDs and supplied task-input keys must match exactly;
- `run_id_prefix` is required to be a non-empty string;
- canonical `SoftwareFactoryApplicationUseCaseInput` is produced while preserving exact supplied evidence identities;
- invalid types, identity mismatches and malformed task mappings fail closed;
- the preparation boundary performs no execution, raw-task interpretation, planning, Workspace mutation, provider routing/execution or new persistence/orchestration authority;
- AgentContainer remains the composition root;
- the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged;
- generated `backend/data/` runtime changes were not implementation artifacts.

Status: **PASS — Batch 28 locally validated and merged to main.**

## Phase 18 — Batch 27: Application Invocation Integration — Final Local Validation — 2026-09-21

- PR #161 — `Phase 18 Batch 27: application invocation integration`.
- Squash merge commit: `9714f703c5d1ef2e46c03901b7ac9d48ca1da36f`.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_INVOCATION_INTEGRATION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH27_APPLICATION_INVOCATION_INTEGRATION_2026-09-21.md`.
- Focused Batch 27 tests: **16/16 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

Validated behavior:
- the adapter accepts only prepared `SoftwareFactoryApplicationUseCaseInput`;
- canonical `SoftwareFactoryApplicationInvocationBoundary` dependency type is enforced;
- valid invocation delegates exactly once;
- exact `SoftwareFactoryApplicationResult` identity is preserved;
- AgentContainer remains the composition root;
- raw task text is not transformed into Mission / Project / ProjectPlan;
- the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged;
- no new planner, bootstrap, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced;
- generated `backend/data/` runtime changes were not implementation artifacts.

Status: **PASS — Batch 27 locally validated and merged to main.**

## Phase 18 — Batch 26: Software Factory Application Invocation Boundary — Final Local Validation — 2026-09-21

- PR #159 — `Phase 18 Batch 26: Application Invocation Boundary`.
- Squash merge commit: `06333c18fa9d8bff0576c4311c8b3f3ddf63ddde`.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_INVOCATION_BOUNDARY_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH26_APPLICATION_INVOCATION_2026-09-21.md`.
- Focused Batch 26 tests: **13/13 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

Validated behavior:
- the invocation boundary accepts only `SoftwareFactoryApplicationUseCaseInput`;
- canonical `SoftwareFactoryApplicationUseCase` dependency type is enforced;
- valid invocation delegates to the existing use case exactly once;
- exact `SoftwareFactoryApplicationResult` identity is preserved;
- AgentContainer remains the composition root;
- the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged;
- no new planner, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced;
- generated `backend/data/` runtime changes were not implementation artifacts.

Status: **PASS — Batch 26 locally validated and merged to main.**

## Phase 18 — Batch 25: Software Factory Application Use-Case Construction Boundary — Final Local Validation — 2026-09-21

- PR #157 — `Phase 18 Batch 25 — Application Use-Case Construction Boundary`.
- Merge commit: `6071247da66dfcd885c8894f21edf91d4f0b866d`.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_USE_CASE_CONSTRUCTION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH25_APPLICATION_USE_CASE_CONSTRUCTION_2026-09-21.md`.
- Focused Batch 25 tests: **7/7 PASS**.
- Phase 18 application/runtime/E2E regression: **27/27 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

Validated behavior:
- application-level input is validated fail-closed before execution;
- the canonical `SoftwareFactoryApplicationRequest` is constructed once;
- `SoftwareFactoryApplicationCaller` is the only downstream Software Factory execution entry;
- caller invocation occurs exactly once for valid input;
- exact Mission / Project / ProjectPlan and TaskGraph-keyed task-input identity is preserved;
- exact `SoftwareFactoryApplicationResult` identity is returned;
- AgentContainer remains the composition root;
- the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged;
- no new orchestration authority was introduced;
- generated `backend/data/` changes are not implementation artifacts.

Status: **PASS — Batch 25 locally validated and merged to main.**

## Phase 18 — Batch 24: Software Factory Application Use-Case Caller — Final Local Validation — 2026-09-21

- PR #155 — `Phase 18 Batch 24 — Application Use-Case Caller`.
- Final PR head: `8c8654a4ec6c9d38d767c75833c078d6ebd702c5`.
- Merge commit: `9781522fe7ab5a55efd0b26a51642e39994085dd`.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_USE_CASE_CALLER_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH24_APPLICATION_USE_CASE_CALLER_2026-09-21.md`.
- Focused Batch 24 tests: **28/28 PASS**.
- Full backend: **913 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- One non-fatal Python 3.14 `ResourceWarning` occurred during full unittest discovery.

Validated behavior:
- caller validates request type before delegation;
- existing application entry point is invoked exactly once;
- exact application result identity is preserved;
- AgentContainer composes the caller over the existing entry point;
- existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` remains unchanged;
- no new planner, provider, Action, scheduler, retry/recovery, verification, diagnosis, artifact, completion, persistence or Workspace authority was introduced;
- generated `backend/data/` changes are not implementation artifacts.

Status: **PASS — Batch 24 locally validated and merged to main.**

## Phase 18 — Batch 23: Software Factory Application Composition Root Integration — Final Local Validation — 2026-09-21

- PR #153 — `Phase 18 Batch 23 — Software Factory Application Composition Root Integration`.
- Final PR head: `49ecf5f4cae0dad0547b25b2d95788d800699ad6`.
- Merge commit: `d51444bd29cf705962072a58360b9d6d0dc005ef`.
- Validation record: `docs/history/PHASE18_BATCH23_APPLICATION_COMPOSITION_ROOT_INTEGRATION_2026-09-21.md`.
- Focused Phase 18 tests: **25/25 PASS**.
- Full backend: **910 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- A non-fatal Python 3.14 `ResourceWarning` was observed during full unittest discovery.

Validated behavior:
- AgentContainer constructs the Software Factory runtime, application boundary and typed application entry point;
- request-scoped Project E2E composition reuses existing lifecycle, Action, artifact, verification, mission completion and project completion authorities;
- exact Mission / Project / ProjectPlan identity is preserved through the application/runtime boundaries;
- the existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged;
- no new planner, provider, Action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority was introduced;
- generated runtime changes under `backend/data/` are not part of the implementation.

Status: **PASS — Batch 23 locally validated and merged to main.**

## Phase 18 — Batch 22: Application Integration Boundary — Final Local Validation — 2026-09-21

- PR #151 — `Phase 18 Batch 22 — Application Integration Boundary`.
- Final PR head: `79e1370772431d81809c66a48217e0e50e6ee485`.
- Merge commit: `f065c6716d83a1a3e98a110abcc09df19a3f2f01`.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_INTEGRATION_BOUNDARY_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH22_APPLICATION_INTEGRATION_BOUNDARY_2026-09-21.md`.
- Focused application-boundary tests: **3/3 PASS**.
- Phase 18 related regression: **21/21 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

Validated behavior:
- application boundary accepts already-admitted Mission / Project / ProjectPlan objects and complete TaskGraph-keyed task inputs;
- exact Mission / Project / ProjectPlan identity is preserved;
- exact TaskGraph task identity is enforced when task inputs are requested;
- execution delegates exclusively to the existing `SoftwareFactoryRuntimeBoundary`;
- no endpoint, TaskRunner, RequestWorker or ExecutionEngine wiring was introduced;
- no new planner, provider, Action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority was introduced.

Status: **PASS — Batch 22 locally validated and merged to main.**

## Phase 18 — Batch 21: Runtime Integration Boundary — Final Local Validation — 2026-09-21

- PR #149 — `Phase 18 Batch 21 — Runtime Integration Boundary`.
- Final PR head: `4457fe7bb6726676e49198f3a011de21edbbafaf`.
- Merge commit: `ed45ae5d23e27789c95bec028b5942735c4f86f7`.
- Contract: `docs/backend/SOFTWARE_FACTORY_RUNTIME_INTEGRATION_BOUNDARY_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH21_RUNTIME_INTEGRATION_BOUNDARY_2026-09-21.md`.
- Focused runtime tests: **2/2 PASS**.
- Phase 18 related regression: **49/49 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

Validated behavior:
- runtime boundary delegates the complete project E2E operation to the existing Project E2E composition boundary;
- exact Mission / Project / ProjectPlan objects are passed through unchanged;
- immutable runtime result exposes the existing composition as its sole evidence source;
- no new planner, provider, Action, scheduler, verification, recovery, artifact, completion, persistence or Workspace authority was introduced;
- the boundary does not replace RequestWorker or ExecutionEngine.

Status: **PASS — Batch 21 locally validated and merged to main.**

## Phase 18 — Batch 20: Project E2E Composition — Final Local Validation — 2026-09-21

- PR #148 — `Phase 18 Batch 20 — Project E2E Composition`.
- Final PR head: `093c238f3a739618df802ed7dd789b65c523f22c`.
- Merge commit: `af3863ed8af2fa386e8d767eabb976d41914d9ba`.
- Contract: `docs/backend/SOFTWARE_FACTORY_PROJECT_E2E_COMPOSITION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH20_PROJECT_E2E_COMPOSITION_2026-09-21.md`.
- Focused Batch 20 tests: **5/5 PASS**.
- Phase 18 related regression: **45/45 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- Initial test invocation from repository root failed with `ModuleNotFoundError: No module named 'tests'`; rerunning from `backend/` exposed a test-file indentation defect, fixed in commit `093c238f3a739618df802ed7dd789b65c523f22c`.
- Generated `backend/data/` changes are test-run artifacts and are not part of the batch.

Validated behavior:
- project-level composition delegates Mission E2E execution exclusively to the existing Mission E2E boundary;
- Project Completion Admission consumes the exact Mission E2E result;
- Project Completion Finalization consumes the exact Project Completion Admission result;
- exact Mission / Project / ProjectPlan evidence linkage is preserved;
- PLANNED/ACTIVE projects finalize to new immutable COMPLETED values; COMPLETED projects remain idempotent;
- no new scheduler, execution, verification, recovery, persistence, provider or Workspace mutation authority was introduced.

Status: **PASS — Batch 20 locally validated and merged to main.**

## Phase 18 — Batch 14: Integrated Acceptance Evidence — Final Local Validation — 2026-09-20

- PR #141 — feat(phase18): implement bounded acceptance evidence adapter.
- Merge commit: 6b90d177675ce955ed3f290e4cf802e0ce493169.
- Contract: docs/backend/SOFTWARE_FACTORY_ACCEPTANCE_EVIDENCE_CONTRACT.md.
- Validation record: docs/history/PHASE18_BATCH14_ACCEPTANCE_EVIDENCE_VALIDATION_2026-09-20.md.
- Focused acceptance-evidence + E2E + contract tests: 11/11 PASS.
- Focused acceptance/verification regression: 32/32 PASS.
- Full backend: 859 PASS, 2 skipped.
- python -m compileall -q agent api core main.py — PASS.
- git diff --check — PASS.
- Non-fatal Python 3.14 ResourceWarning observed during full-suite TemporaryDirectory cleanup.

Validated behavior:
- acceptance evidence is derived only from explicitly bound project-lifecycle operation facts or explicit external evidence;
- deterministic Task acceptance-criterion ordering is preserved;
- unknown, duplicate and overlapping evidence criteria are rejected;
- existing VerificationEngine remains the sole verification authority;
- the integrated one-task E2E path now passes the admitted evidence through the canonical verification boundary;
- recoverable verification still terminates the bounded composition at RECOVERY without automatic restart;
- successful verification continues to the existing artifact and completion boundaries.

Status: PASS — Batch 14 locally validated and merged to main.
## Phase 18 — Batch 10: Artifact → Completion Composition — Final Local Validation — 2026-09-20

- Branch: `phase18-batch10-completion-contract`.
- Validated implementation head: `24b81cb2cb793a261b5f4ff83f02162a413198e3`.
- PR #133 — `feat(phase18): add bounded completion composition`.
- Contract: `docs/backend/SOFTWARE_FACTORY_COMPLETION_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH10_COMPLETION_COMPOSITION_VALIDATION_2026-09-20.md`.
- Focused completion tests: **8/8 PASS**.
- Artifact + completion regression: **13/13 PASS**.
- Full backend: **840 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Non-fatal Python 3.14 `ResourceWarning` observed for implicit `TemporaryDirectory` cleanup.
- Successful artifact evidence is admitted to the existing `COMPLETION` stage; existing `SoftwareFactoryRun.terminal_status` derives terminal `COMPLETED` from that stage.
- No new scheduler, executor, recovery, verification, persistence, filesystem or artifact-discovery authority was introduced.

Status: **PASS — Batch 10 locally validated; PR #133 remains open pending merge decision.**

## Phase 18 — Batch 8B: Diagnosis → Recovery Composition — Final Local Validation — 2026-09-20

- Branch: `phase18-batch8b-diagnosis-recovery-composition`.
- Validated implementation head before documentation sync: `ee5a5b0d12e3d12e2caad2ba1dfbd1d8b6173f92`.
- Contract: `docs/backend/SOFTWARE_FACTORY_RECOVERY_COMPOSITION.md`.
- Focused Batch 8B: **20/20 PASS**.
- Phase 18 recovery/composition regression: **82/82 PASS**.
- Full backend: **827 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Full unittest discovery emitted only a non-fatal Python 3.14 `ResourceWarning` for implicit `TemporaryDirectory` cleanup.

Validated behavior:
- Failed, recoverable `VERIFICATION` is the only admitted entry into this recovery boundary.
- Existing `RecoveryManager` remains the sole recovery-decision authority.
- Existing `RecoveryIntegrationBoundary` remains the sole retry/replan intent translation authority.
- `RETRY` / `REPLAN` produce bounded successful `RECOVERY` intent evidence; `BLOCKED` produces terminal blocked recovery evidence.
- Blocked/successful verification, terminal runs and identity mismatches fail closed.
- No retry/replan execution loop, provider selection, scheduler, Workspace mutation, persistence, credential inspection or second execution authority was introduced.

Status: **PASS — Batch 8B locally validated and ready for PR creation.**

## Phase 18 — Batch 8A: Recoverable Verification Admission Contract — Final Local Validation — 2026-09-20

- Branch: `phase18-batch8a-recoverable-verification-contract`.
- Validated implementation head: `0132e1dbccf0e1939a2c127360041e8b9974b252`.
- Contract: `docs/backend/SOFTWARE_FACTORY_RECOVERABLE_VERIFICATION_CONTRACT.md`.
- Focused contract/verification validation: **20/20 PASS**.
- Recovery-adjacent regression: **81/81 PASS**.
- Full backend: **807 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- Non-fatal Python 3.14 `ResourceWarning` observed for implicit `TemporaryDirectory` cleanup.
- Acceptance: failed acceptance criterion is recoverable and admits canonical RECOVERY; blocked verification remains terminal; non-VERIFICATION recoverable stages are rejected; existing terminal failures remain terminal.

Status: **PASS — Batch 8A locally validated and ready for PR creation.**

## Phase 18 — Batch 7: Verification → Diagnosis Composition — Final Local Validation — 2026-09-20

- Branch: `phase18-batch7-diagnosis-composition`.
- Validated implementation head: `5f43a8dcf043f024c2cd27219a43f67755764dcd`.
- Contract: `docs/backend/SOFTWARE_FACTORY_DIAGNOSIS_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH7_DIAGNOSIS_COMPOSITION_VALIDATION_2026-09-20.md`.
- Focused Batch 7: **17/17 PASS**.
- Phase 18 composition regression: **53/53 PASS**.
- Full backend: **803 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Existing `DiagnosisEngine` remains the sole diagnosis authority; diagnosis does not add a new factory stage.
- Non-fatal Python 3.14 `ResourceWarning` observed for implicit `TemporaryDirectory` cleanup.

Status: **PASS — Batch 7 locally validated and ready for PR creation.**

## Phase 18 — Batch 6: Project Lifecycle → Verification Composition — Final Local Validation — 2026-09-20

- Branch: `phase18-batch6-verification-composition`.
- Validated implementation head: `3eaa5f6ac19f42edde2acb3d3f48425f62c3b2ae`.
- Contract: `docs/backend/SOFTWARE_FACTORY_VERIFICATION_COMPOSITION.md`.
- Focused verification composition: **9/9 PASS**.
- Phase 18 composition regression: **36/36 PASS**.
- Full backend: **786 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Existing `VerificationEngine` remains the sole verification authority; FAILED/BLOCKED are terminal factory evidence.
- Non-fatal Python 3.14 `ResourceWarning` observed for implicit `TemporaryDirectory` cleanup.
- Generated JSON changes under `backend/data/` are test-run artifacts.

Status: **PASS — Batch 6 locally validated and ready for PR merge.**

## Phase 18 — Batch 5: Project Lifecycle Composition — Final Local Validation — 2026-09-20

Implementation:
- Branch: `phase18-batch5-project-lifecycle-composition`.
- Validated implementation head: `79c0e46a7f601a8f9b556ab856297f1fc533cff9`.
- Contract: `docs/backend/SOFTWARE_FACTORY_PROJECT_LIFECYCLE_COMPOSITION.md`.
- Validation record: `docs/history/PHASE18_BATCH5_PROJECT_LIFECYCLE_COMPOSITION_VALIDATION_2026-09-20.md`.
- Scope: bounded Action Execution → existing Project Lifecycle composition.

Validated behavior:
- Successful Action execution advances into one existing project lifecycle operation.
- The boundary requires non-terminal successful `ACTION_EXECUTION` evidence and validates project/workspace identity.
- Non-`READY` lifecycle state and failed Action execution fail closed.
- Successful lifecycle operations append `PROJECT_LIFECYCLE`; failed operations become terminal `FAILED` evidence.
- Existing `ProjectLifecycleComposer`, `ProjectLifecycleExecutor`, `ActionExecutor` and `ProcessManager` remain the execution authorities.
- No scheduler, second execution authority, provider retry/failover, verification/recovery loop, persistence, TaskGraph/ProjectPlan mutation or direct Workspace mutation was introduced.

Local backend validation performed by the developer on 2026-09-20:
- Focused Batch 5 — **4/4 tests passed**.
- Phase 18 composition regression — **27/27 tests passed**.
- Full backend — **777 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- Non-fatal Python 3.14 `ResourceWarning` observed for implicit `TemporaryDirectory` cleanup; the test process completed successfully.
- Generated JSON fixture/request changes under `backend/data/projects/` and `backend/data/requests/` are test-run artifacts and are not part of the batch.

Status: **PASS — Phase 18 Batch 5 is locally validated and ready for PR.**

## Phase 18 — Batch 4: Provider Response → Canonical Action Execution Composition — Final Local Validation — 2026-09-20

Implementation:
- Branch: `phase18-batch4-action-execution-composition`.
- Validated implementation head: `80ca1b707f840894eff9c5d52163c133ea8bbd6e`.
- Contract: `docs/backend/SOFTWARE_FACTORY_ACTION_EXECUTION_COMPOSITION.md`.
- Scope: bounded provider-response extraction into the existing canonical ActionExecutor authority.

Validated behavior:
- Successful provider execution exposes its structured response to the composition boundary.
- `SoftwareFactoryActionExecutionBoundary` requires successful, non-blocked `PROVIDER_EXECUTION` evidence and a non-null provider response.
- Provider response is passed through the existing `ActionExtractor`; extracted actions execute sequentially through the existing `ActionExecutor`.
- No actions extracted fails closed with terminal `ACTION_EXECUTION` evidence.
- The first failed action stops subsequent action execution and records terminal failure.
- Terminal provider execution cannot advance into Action execution.
- No second Action execution authority, provider-selection/retry/failover authority, scheduler, TaskGraph/ProjectPlan mutation, Workspace bypass, persistence layer or credential inspection was introduced.

Local backend validation performed by the developer on 2026-09-20:
- Focused `tests.test_software_factory_action_execution` — **4/4 tests passed**.
- Full backend — **773 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- The full unittest run emitted a non-fatal Python 3.14 `ResourceWarning` for implicit `TemporaryDirectory` cleanup; the process completed successfully.
- Generated JSON fixture changes under `backend/data/projects/` and `backend/data/requests/` were test-run artifacts and are not part of this architectural batch.

Status: **PASS — Phase 18 Batch 4 is locally validated and ready for PR.**

## Phase 18 — Batch 3: Provider Execution Composition — Final Local Validation — 2026-09-20

Implementation:
- Branch: `phase18-batch3-provider-execution-composition`.
- Validated head before documentation sync: `be63ba0c4ec1798cd83681463e9cffe10056b7f1`.
- Contract: `docs/backend/SOFTWARE_FACTORY_PROVIDER_EXECUTION_COMPOSITION.md`.
- Scope: bounded `SoftwareFactoryRun → Task → SoftwareFactoryRoutingBoundary → ProviderRuntimeCoordinator → ProviderExecutionBridge` composition.

Validated behavior:
- Preserves Mission / Project / Task / request identity across routing and execution composition.
- Consumes the real Batch 2 routing result and rejects blocked routing from advancing.
- Delegates provider execution and existing bounded failover to `ProviderRuntimeCoordinator`.
- Records `COMPLETED`, `FAILED`, `BLOCKED` and `CANCELLED` execution as explicit factory-stage outcomes.
- Does not introduce provider selection, a second retry/failover authority, scheduling, Action execution, TaskGraph/ProjectPlan mutation, Workspace mutation, persistence or credential inspection.

Local backend validation performed by the developer on 2026-09-20:
- Focused composition/routing/runtime/session set — **41/41 tests passed**.
- Full backend — **769 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- The full unittest run emitted a non-fatal Python `ResourceWarning` for implicit `TemporaryDirectory` cleanup; the process completed successfully.

Status: **PASS — Phase 18 Batch 3 is locally validated and ready for PR.**

## Phase 18 — Batch 3: Provider Execution Composition — Final Local Validation — 2026-09-20

Implementation:
- Branch: `phase18-batch3-provider-execution-composition`.
- Validated head before documentation sync: `be63ba0c4ec1798cd83681463e9cffe10056b7f1`.
- Contract: `docs/backend/SOFTWARE_FACTORY_PROVIDER_EXECUTION_COMPOSITION.md`.
- Scope: bounded `SoftwareFactoryRun → Task → SoftwareFactoryRoutingBoundary → ProviderRuntimeCoordinator → ProviderExecutionBridge` composition.

Validated behavior:
- Preserves Mission / Project / Task / request identity across routing and execution composition.
- Consumes the real Batch 2 routing result and rejects blocked routing from advancing.
- Delegates provider execution and existing bounded failover to `ProviderRuntimeCoordinator`.
- Records `COMPLETED`, `FAILED`, `BLOCKED` and `CANCELLED` execution as explicit factory-stage outcomes.
- Does not introduce provider selection, a second retry/failover authority, scheduling, Action execution, TaskGraph/ProjectPlan mutation, Workspace mutation, persistence or credential inspection.

Local backend validation performed by the developer on 2026-09-20:
- Focused composition/routing/runtime/session set — **41/41 tests passed**.
- Full backend — **769 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- The full unittest run emitted a non-fatal Python `ResourceWarning` for implicit `TemporaryDirectory` cleanup; the process completed successfully.

Status: **PASS — Phase 18 Batch 3 is locally validated and ready for PR.**

## Phase 18 — Batch 2: Routing Composition — Final Local Validation — 2026-09-20

Implementation:
- Branch: `phase18-batch2-routing-composition`.
- PR #123 — `Phase 18 Batch 2: software factory routing composition`.
- Final validated head: `38823d436a3906ac51425f7221c1467e226475c2`.
- Contract: `docs/backend/SOFTWARE_FACTORY_ROUTING_COMPOSITION.md`.
- Scope: bounded `SoftwareFactoryRun → Task → ProviderRoutingCoordinator → TaskRouter → ProviderRoutingOutcome` composition.

Validated behavior:
- Preserves Mission / Project / Task / request identity across the routing boundary.
- Rejects terminal runs and tasks outside the canonical TaskGraph.
- Records successful ROUTING evidence in `SoftwareFactoryRun`.
- Records no-eligible-provider as explicit terminal BLOCKED routing evidence.
- Preserves TaskRouter / existing provider orchestration as the routing authority.
- Does not execute providers, schedule work, retry/fail over, mutate TaskGraph/ProjectPlan, mutate Workspace, persist state or inspect credentials.

Local backend validation performed by the developer on 2026-09-20:
- `python -m unittest tests.test_software_factory_contract tests.test_software_factory_routing tests.test_provider_routing_integration tests.test_provider_runtime tests.test_provider_session_orchestration` — **37/37 tests passed**.
- `python -m unittest discover -s tests -p 'test_*.py'` — **765 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.
- The full unittest run emitted a non-fatal Python `ResourceWarning` for implicit `TemporaryDirectory` cleanup; the process completed successfully.

The focused routing test fixture was corrected to use the repository's actual `ProviderRegistry.add()` API rather than the nonexistent `register()` API. No production implementation change was required for that fix.

Status: **PASS — Phase 18 Batch 2 is locally validated and ready for merge.**

## Phase 17 — Closure / Acceptance — 2026-09-20

Closure record: `docs/history/PHASE17_CLOSURE_2026-09-20.md`.

Status: **PASS**.

- Phase 17 Batches 1–7 are reconciled on `main`.
- No Batch 8 is defined.
- Batch-local validation is recorded for all implementation batches.
- Existing real macOS Computer Use smoke evidence is acknowledged separately from mocked/contract validation.
- Unsupported actions remain fail-closed: FIND_WINDOW, DOUBLE_CLICK, HOTKEY, SCROLL, DRAG, WAIT_FOR.
- Current main at closure preparation: `5c3b244cab48bfae2674e0dd9f9844083f08d7bd`.
- Phase 18 is the next implementation phase.

## 2026-09-20 — Phase 17 Batch 6 Adapter Hardening Closure

- PR #121 merged as `24032fe992c2fc4a8f7e0ae6863c43d43c7bf3cc`.
- Validated head: `2cc468d381dc17b6d962e9cf577ccfd2720ff426`.
- Focused Batch 6 + Computer Use regression: **38/38 PASS**.
- Full backend: **745 PASS, 2 skipped**.
- compileall: PASS.
- git diff --check: PASS.
- Unsupported Computer Use capabilities remain fail-closed; RUN_PROCESS remains behind TerminalProcessBoundary → ProcessManager.
- No second execution authority or unsafe platform fallback introduced.
- Validation record: `docs/history/PHASE17_BATCH6_ADAPTER_HARDENING_VALIDATION_2026-09-20.md`.

## Phase 17 — Batch 7: Bounded Computer Use Execution Orchestration — Final Local Validation

Implementation:
- Branch: `phase17-batch7-execution-orchestration`.
- PR #120 — `Phase 17 Batch 7: bounded execution orchestration`.
- Validated implementation/documentation head: `02621c812d92ca13f94e1ddcf43d5384a1130967`.
- Contract: `docs/backend/COMPUTER_USE_EXECUTION_ORCHESTRATION_CONTRACT.md`.
- Validation record: `docs/history/PHASE17_BATCH7_EXECUTION_ORCHESTRATION_VALIDATION_2026-09-20.md`.

Validated behavior:
- Immutable, bounded `WorkflowRequest` / `WorkflowStep` contracts.
- Complete workflow validation/translation occurs before the first action executes.
- Steps execute sequentially in declaration order through the existing `ActionExecutor` authority.
- Total workflow timeout and remaining per-step timeout budgets are enforced.
- Execution stops after failed, cancelled or timed-out workflow steps.
- Unsupported capabilities fail closed before execution.
- Deterministic per-step results and terminal workflow status are preserved.
- Cancellation is supplied through the trusted execution boundary; provider output cannot select adapters or cancel execution.
- No second execution authority, scheduler, retry/recovery loop, provider-selection authority, Workspace authority, or direct platform/process authority was introduced.

Local backend validation performed by the developer on 2026-09-20:
- Focused Batch 7 + Computer Use regression: **37/37 tests passed**.
- Full backend unittest discovery: **744 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

The full unittest run emitted a non-fatal Python `ResourceWarning` for implicit temporary-directory cleanup. Generated JSON fixture/request artifacts were restored/removed after validation.

Status: **PASS — Batch 7 implementation is locally validated and ready for PR closure after documentation synchronization.**

## Phase 17 — Batch 5: IDE-Agnostic Workflow Composition — Final Local Validation

Implementation:
- Branch: `phase17-batch5-ide-workflow-composition`.
- PR #119 — `Phase 17 Batch 5: bounded IDE-agnostic workflow composition`.
- Validated implementation head before documentation sync: `d2700222fa1207d92057a7da287c47ebd5b8ca2c`.
- Validation record: `docs/history/PHASE17_BATCH5_IDE_WORKFLOW_COMPOSITION_VALIDATION_2026-09-19.md`.

Validated behavior:
- Immutable, bounded `WorkflowRequest` / `WorkflowStep` records.
- Deterministic translation to the canonical `ActionRequest` path through `ActionExecutor`.
- Complete workflow validation/translation occurs before any step executes, preventing partial execution when a later step is unsupported.
- Sequential execution stops after the first unsuccessful action result.
- Workflow timeout is bounded by the remaining workflow budget and step timeouts cannot exceed that remaining budget.
- Unsupported `VERIFY` and currently unsupported discovery capabilities fail closed without execution.
- `RUN_PROCESS` remains behind the existing Computer Use terminal boundary and `ProcessManager`.
- No second execution authority, TaskGraph/workflow dependency graph, scheduler, planner, retry/recovery loop, provider-selection authority, Workspace authority or direct platform/process authority was introduced.
- Cancellation semantics remain inherited from the existing request/execution lifecycle; Batch 5 does not introduce a new cancellation API.

Local backend validation performed by the developer on 2026-09-19:
- Focused Batch 5 + Phase 17 terminal/process regression: **32/32 tests passed**.
- Full backend unittest discovery: **739 tests passed, 2 skipped**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

The full unittest run emitted a Python `ResourceWarning` for implicit cleanup of a temporary directory; the test process completed successfully.

The local run modified generated JSON fixtures under `backend/data/projects/` and `backend/data/requests/`; these are test-run artifacts and are not part of the Batch 5 implementation.

Status: **PASS — Batch 5 implementation is locally validated and ready for PR closure after documentation synchronization.**

## Phase 17 — Batch 2: General Screen Observation Boundary — Final Local Validation

Implementation:
- Branch: `phase17-batch2-screen-observation`.
- Validated implementation head: `57e060c30927bc926554040d21ab837e03611637`.
- PR #116 — `Phase 17 Batch 2: general screen observation boundary`.
- Validation record: `docs/history/PHASE17_BATCH2_SCREEN_OBSERVATION_VALIDATION_2026-09-19.md`.

Validated behavior:
- Immutable, bounded screen-observation request/response contracts.
- Screenshot payload is restricted to PNG and bounded to 8 MiB.
- macOS observation delegates to the existing trusted `MacOSScreenObserver` through a typed adapter.
- Existing `READ_SCREEN` execution now crosses the observation boundary while preserving the existing Computer Use execution authority.
- No provider-controlled adapter selection, arbitrary shell/command execution, permission escalation, OCR, Workspace mutation or second execution authority was introduced.

Local backend validation performed by the developer on 2026-09-19:
- Focused screen observation: **6/6 tests passed**
- Existing Computer Use regression: **21/21 tests passed**
- Combined focused validation: **27/27 tests passed**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — Phase 17 Batch 2 implementation and Computer Use regression locally validated.**

## Phase 17 — Batch 1: Application / Window Discovery Boundary — Final Local Validation

Implementation:
- Branch: `phase17-general-computer-ide`.
- Validated implementation head: `94f5794cdbe6261f234a8282573e53917398c50d`.
- PR #115 — `Phase 17 Batch 1: application and window discovery boundary`.
- Validation record: `docs/history/PHASE17_BATCH1_APPLICATION_WINDOW_DISCOVERY_VALIDATION_2026-09-19.md`.

Validated behavior:
- Immutable, bounded application/window discovery records with adapter-local stable window identity.
- Deterministic ordering with bounded result selection.
- Provider-controlled adapter selection and arbitrary AppleScript/shell passthrough are not permitted.
- No credential extraction, implicit focus/launch side effect or Workspace mutation was introduced.
- Explicit permission/error semantics and timeout/cancellation-aware discovery behavior are enforced.
- Focused malicious-selector coverage confirms selectors are passed as argv data rather than interpolated into AppleScript.

Local backend validation performed by the developer on 2026-09-19:
- `python -m unittest tests.test_computer_use_discovery -v` — **8/8 tests passed**
- `python -m unittest tests.test_computer_use_contract tests.test_computer_use_action_integration tests.test_computer_use_semantic_contract tests.test_macos_computer_use_adapter -v` — **20/20 tests passed**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — Phase 17 Batch 1 implementation and focused Computer Use regression locally validated.**

## Phase 16 — Batch 7: Project Bootstrap Integration — Final Local Validation

Implementation:
- Branch: `phase16-project-lifecycle-contract`.
- Bootstrap contract: `docs/backend/PROJECT_BOOTSTRAP_INTEGRATION_CONTRACT.md`.
- Bootstrap integrator and workspace/project integration are implemented behind existing authorities.
- Validation record: `docs/history/PHASE16_BATCH7_PROJECT_BOOTSTRAP_INTEGRATION_VALIDATION_2026-09-19.md`.

Validated behavior:
- `ProjectBootstrapPlan` integrates through `ProjectBootstrapIntegrator`.
- `WorkspaceManager` remains the workspace creation/configuration authority.
- `ProjectManager` / `ProjectContext` remain the project metadata authority.
- `ProjectLifecycleComposer` remains the lifecycle transition authority.
- `workspace_id` remains an opaque identity distinct from filesystem paths.
- Explicit caller-supplied `workspace_path` is required for bootstrap integration.
- Existing workspace paths are not silently replaced.
- Identity mismatches and invalid filesystem state fail closed.
- Standard macOS platform aliases (`/var`, `/tmp`, `/etc`) are accepted while arbitrary symlink components remain rejected.
- No retry/resume loop, scheduling, provider selection, command execution, verification loop or TaskGraph mutation was introduced.

Local backend validation performed by the developer on 2026-09-19:
- `python -m unittest tests.test_project_bootstrap_integrator` — **8/8 tests passed**
- `python -m unittest tests.test_project_bootstrap_integrator tests.test_project_lifecycle_composer tests.test_project_lifecycle tests.test_project_lifecycle_executor tests.test_project_verification_integrator tests.test_project_lifecycle_persistence tests.test_project_artifact` — **55/55 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **697 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

The test process emitted a Python `ResourceWarning` for implicit cleanup of a `TemporaryDirectory`; all validation commands completed successfully.

Status: **PASS — Batch 7 implementation and full backend regression locally validated.**

## Phase 16 — Batch 6: Bounded Project Lifecycle Composition — Final Local Validation

Implementation:
- Branch: `phase16-project-lifecycle-contract`.
- Composition contract: `42ee08256432ce1380cdff19efece11d939a2afd`.
- Composer implementation: `9bd5408e7f7a560035be557c8ed594724b3311d`.
- Focused tests: `2697b3af5a535471250dbe62b6282a3c60df64ed`.
- Project export: `587ac68ef3f8108500647236fb67bde207789cbf`.
- Validation record: `docs/history/PHASE16_BATCH6_PROJECT_LIFECYCLE_COMPOSITION_VALIDATION_2026-09-19.md`.

Validated behavior:
- Explicit bootstrap boundary: `PLANNED → BOOTSTRAPPING`, with caller-controlled completion to `READY` or `FAILED`.
- Project operation execution delegates to the existing bounded lifecycle executor.
- Checkpoint persistence remains explicit and identity-scoped; no automatic resume is introduced.
- Artifact registration delegates to the bounded `ArtifactManager`.
- Verification delegates to the existing `ProjectVerificationIntegrator`.
- Exact `(project_id, workspace_id)` identity mismatches are rejected.
- No scheduler, retry/recovery loop, process reattachment, provider/session restoration, credential handling, TaskGraph/ProjectPlan mutation, Workspace mutation, second execution authority or second verification engine was introduced.

Local backend validation performed by the developer on 2026-09-19:
- `python -m unittest tests.test_project_lifecycle_composer` — **8/8 tests passed**
- `python -m unittest tests.test_project_lifecycle_composer tests.test_project_lifecycle tests.test_project_lifecycle_executor tests.test_project_verification_integrator tests.test_project_lifecycle_persistence tests.test_project_artifact` — **47/47 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **689 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — Batch 6 implementation and full backend regression locally validated.**

## Phase 16 — Batch 5: Durable Lifecycle and Checkpoint Persistence — Final Local Validation

Implementation:
- Branch: `phase16-project-lifecycle-contract`
- Implementation commits: `b7e0d56922267ca11e8f86b9babd04d558653191` (persistence implementation), `4b22db88c725f62180f782c015dd3eefbd617612` (focused tests).
- Validation record: `docs/history/PHASE16_BATCH5_PROJECT_LIFECYCLE_PERSISTENCE_VALIDATION_2026-09-19.md`.

Validated behavior:
- Typed checkpoint round-trip through deterministic JSON serialization/deserialization.
- Exact `(project_id, workspace_id)` identity isolation.
- Replacement semantics preserve one checkpoint per exact identity.
- Explicit delete/absence behavior.
- Corrupt and malformed persisted records fail closed.
- Record count and serialized-record size remain bounded.
- Atomic replacement uses temporary-file flush/fsync followed by `os.replace`.
- Persistence does not execute commands, resume processes, schedule work, select providers, mutate Workspace, inspect credentials or become a second lifecycle authority.

Local backend validation performed by the developer on 2026-09-19:
- `python -m unittest tests.test_project_lifecycle_persistence` — **6/6 tests passed**
- `python -m unittest tests.test_project_lifecycle_persistence tests.test_project_lifecycle tests.test_project_lifecycle_executor tests.test_project_verification_integrator` — **32/32 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **681 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

The shell output also contained `cd: no such file or directory: backend` because the developer was already inside `backend`; all requested validation commands completed successfully afterward.

Status: **PASS — Batch 5 implementation and full backend regression locally validated.**

## Phase 16 — Batch 3: Artifact Contract + Bounded Artifact Management — Final Local Validation

Implementation:
- Branch: `phase16-project-lifecycle-contract`
- Implementation head before documentation sync: `95a9adea89399b4671529ac618faa39a83fa0480`
- Scope: immutable bounded artifact metadata and secure workspace-relative file metadata through the existing `FileSystemManager` boundary.

Validated behavior:
- Artifact identity preserves project/workspace identity, artifact id, operation id and relative workspace path.
- Artifact kinds are bounded to source, binary, test-report, log and other.
- Artifact metadata contains only identity, operation association, kind, relative path, byte size and SHA-256 digest.
- Artifact content, credentials, tokens, cookies, raw provider output and secrets are excluded from metadata.
- Absolute paths, parent traversal, symlinks and directories are rejected.
- SHA-256 metadata is computed through `FileSystemManager.file_metadata()` using a bounded streaming read and secure no-follow file opening.
- ArtifactManager is bounded to 256 in-memory artifacts and does not become a second filesystem authority.
- Duplicate artifact IDs are idempotent only when metadata is identical.
- No artifact persistence, verification, durable lifecycle state, scheduling, retry/recovery loop, provider selection or second execution authority was introduced.

Local backend validation performed by the developer on 2026-09-19:
- `python -m unittest tests.test_project_artifact` — **7/7 tests passed**
- `python -m unittest tests.test_project_artifact tests.test_project_lifecycle tests.test_project_lifecycle_executor tests.test_process_action tests.test_process_manager` — **38/38 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **671 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — Batch 3 implementation and full backend regression locally validated.**

Note: the validation run generated mutable fixture/request data under `backend/data`; these are test-run artifacts and are not part of the Phase 16 implementation.

## Phase 16 — Batch 2: Bounded Project Operation Execution — Final Local Validation

Implementation:
- Branch: `phase16-project-lifecycle-contract`
- Implementation head: `ef8bb986b7c2d6bab6430825ea2cd56851275c0a`
- Scope: bounded BUILD/TEST/LINT/FORMAT operation execution over the existing Action/Process boundary with lifecycle state integration and cancellation delegation.

Validated behavior:
- BUILD maps to `flutter build`.
- TEST maps to `flutter test`.
- LINT maps to `flutter analyze`.
- FORMAT maps to the bounded Dart formatting check command.
- Successful execution returns the project lifecycle to READY.
- Action/process failure transitions the active operation to FAILED.
- ProcessManager request identity is bound to the lifecycle operation id for cancellation.
- Workspace execution remains scoped through the canonical action boundary using workspace-relative cwd.
- VERIFY remains outside the batch.
- No artifact persistence, scheduling, provider selection, retry/recovery loop, durable lifecycle persistence or parallel execution authority was introduced.

Local backend validation performed by the developer on 2026-09-19:
- `python -m unittest tests.test_project_lifecycle_executor` — **7/7 tests passed**
- `python -m unittest tests.test_project_lifecycle tests.test_process_action tests.test_process_manager` — **24/24 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **664 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — Batch 2 implementation and full backend regression locally validated.**

Note: the validation run generated mutable fixture/request data under `backend/data`; these are test-run artifacts and are not part of the Phase 16 implementation.

## Phase 15 — Bounded Autonomous Execution Lifecycle — Final Local Validation

Implementation:
- PR #112 — `Phase 15: bounded autonomous execution lifecycle`
- Branch: `phase15-lifecycle-orchestration`
- Validated implementation head: `fa8d9a5af85129d92b555d4bad5df7ee067fe96d`
- Scope: one deterministic bounded composition of Execution Outcome → Verification → Diagnosis → Recovery → Retry/Replan intent.

Validated behavior:
- COMPLETED execution invokes the typed VerificationEngine boundary.
- Diagnosis consumes the execution outcome and typed verification result.
- Recovery consumes diagnosis plus explicit bounded recovery/retry/replan/Mission budgets.
- RecoveryIntegrationBoundary translates RETRY/REPLAN into typed Phase 14/Phase 13 intents without provider selection or execution.
- request/mission/project/task identity is preserved across all lifecycle boundaries.
- Terminal NONE/BLOCKED outcomes produce no dispatch request.
- No internal retry/replan loop, provider selection, ProviderRuntimeCoordinator invocation, Action execution, TaskGraph/ProjectPlan mutation, planner invocation, persistence, scheduling, Workspace mutation, credential inspection or canonical Action-pipeline bypass was introduced.

Local backend validation performed by the developer:
- `python -m unittest tests.test_autonomous_lifecycle tests.test_recovery_integration tests.test_recovery tests.test_diagnosis tests.test_verification` — **58/58 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **631 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — implementation and full backend regression locally validated.**

## Phase 15 — Recovery Integration Boundary — Final Local Validation

Implementation:
- PR #111 — `Phase 15: recovery integration boundary`
- Branch: `phase15-integration-boundary`
- Validated implementation head: `86b1a155204529a779d11f9ac53add7c7c5dae32`
- Scope: explicit `request_id` propagation and typed translation of Phase 15 recovery intent into the existing Phase 14 retry and Phase 13 replan boundaries.

Validated behavior:
- `DiagnosisInput`, `DiagnosisResult` and `RecoveryDecision` preserve bounded `request_id` identity.
- `RecoveryIntegrationBoundary` maps RETRY only to an immutable `ProviderRetryRequest` and REPLAN only to an immutable `TaskReplanRequest`.
- Retry requests deliberately contain no provider-selection field; Phase 14 remains the provider-selection authority.
- Replan requests contain no plan mutation; Phase 13 remains the replan validation/materialization authority.
- NONE and BLOCKED decisions produce no dispatch request.
- Integration requires explicit bounded retry/replan attempt indices and preserves Mission/Project/Task/request identity.
- No retry/replan loop, TaskRouter invocation, provider selection, TaskGraph/ProjectPlan mutation, persistence, Workspace mutation, credential inspection or Action-pipeline bypass was introduced.

Local backend validation performed by the developer:
- `python -m unittest tests.test_recovery_integration tests.test_recovery tests.test_diagnosis tests.test_verification` — **48/48 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **621 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — implementation and full backend regression locally validated.**

## Phase 15 — Recovery Contract + RecoveryManager Boundary — Final Local Validation

Implementation:
- PR #110 — `Phase 15: bounded recovery contract`
- Branch: `phase15-recovery-contract`
- Implementation head before documentation sync: `099506a51c9e0ab62ec015bcc4d7a07c2b5948f7`
- Scope: bounded, deterministic, provider-neutral recovery decision boundary over Phase 15 DiagnosisResult.

Validated behavior:
- RecoveryPolicy enforces explicit bounded recovery, retry, replan and Mission-level budgets.
- RecoveryManager deterministically follows `RETRY → REPLAN → BLOCKED` and consumes at most one bounded budget unit per decision.
- Execution blocked, cancelled, verification blocked and diagnosis blocked outcomes fail closed to `BLOCKED`.
- RecoveryDecision contains no provider-selection authority and rejects any provider ID.
- RecoveryManager performs no retry loop, TaskRouter invocation, provider selection/replacement, TaskGraph/ProjectPlan mutation, planner invocation, persistence, Workspace mutation, credential inspection or Action-pipeline bypass.

Local backend validation performed by the developer:
- `python -m unittest tests.test_recovery tests.test_diagnosis tests.test_verification` — **41/41 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **614 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — implementation and full backend regression locally validated.**

## Phase 15 — Diagnosis Contract + DiagnosisEngine Boundary — Final Local Validation

Implementation:
- PR #109 — `Phase 15: bounded diagnosis contract`
- Branch: `phase15-diagnosis-contract`
- Implementation head before documentation sync: `0fb13dc02743f3ba7c5aaa2b71aa96b433e305aa`
- Scope: typed, deterministic, fail-closed diagnosis classification above Phase 14 execution/orchestration outcomes and Phase 15 VerificationResult.

Validated behavior:
- Diagnosis preserves Mission/Project/Task identity.
- Execution terminal outcomes are adapter-neutral and deterministically classified.
- COMPLETED without verification fails closed as `DIAGNOSIS_BLOCKED`.
- Verification identity mismatch fails closed as `DIAGNOSIS_BLOCKED`.
- VERIFIED maps to `NONE`; FAILED and BLOCKED verification map to explicit verification diagnosis categories.
- Execution FAILED, BLOCKED and CANCELLED map to explicit execution diagnosis categories.
- Diagnosis remains bounded, immutable and free of retry/recovery decisions, provider selection, TaskGraph mutation/replan, persistence, Workspace/filesystem mutation, credential inspection or Action-pipeline bypass.

Local backend validation performed by the developer:
- `python -m unittest tests.test_diagnosis tests.test_verification` — **24/24 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **597 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — implementation and full backend regression locally validated.**

## Phase 15 — Diagnosis Contract + DiagnosisEngine Boundary — Final Local Validation

Implementation:
- PR #109 — `Phase 15: bounded diagnosis contract`
- Branch: `phase15-diagnosis-contract`
- Implementation head before documentation sync: `0fb13dc02743f3ba7c5aaa2b71aa96b433e305aa`
- Scope: typed, deterministic, fail-closed diagnosis classification above Phase 14 execution/orchestration outcomes and Phase 15 VerificationResult.

Validated behavior:
- Diagnosis preserves Mission/Project/Task identity.
- Execution terminal outcomes are adapter-neutral and deterministically classified.
- COMPLETED without verification fails closed as `DIAGNOSIS_BLOCKED`.
- Verification identity mismatch fails closed as `DIAGNOSIS_BLOCKED`.
- VERIFIED maps to `NONE`; FAILED and BLOCKED verification map to explicit verification diagnosis categories.
- Execution FAILED, BLOCKED and CANCELLED map to explicit execution diagnosis categories.
- Diagnosis remains bounded, immutable and free of retry/recovery decisions, provider selection, TaskGraph mutation/replan, persistence, Workspace/filesystem mutation, credential inspection or Action-pipeline bypass.

Local backend validation performed by the developer:
- `python -m unittest tests.test_diagnosis tests.test_verification` — **24/24 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **597 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — implementation and full backend regression locally validated.**

## Phase 15 — Verification Contract + VerificationEngine Boundary — Final Local Validation

Implementation:
- PR #108 — `Phase 15: bounded verification contract and engine`
- Branch: `phase15-verification-contract`
- Implementation head before documentation sync: `3fc8c8bff1fa48488b8c407bf744759aab6df8cb`
- Scope: typed, deterministic, fail-closed Task verification boundary only.

Validated behavior:
- Verification outcomes preserve Mission/Project/Task identity.
- Task acceptance criteria remain authoritative.
- Evidence is typed, immutable, bounded and deterministically ordered by Task acceptance-criteria order.
- Duplicate and unknown criterion evidence is rejected fail-closed.
- Incomplete evidence, identity mismatch and acceptance-criteria mismatch produce explicit `BLOCKED` results.
- Any failed acceptance criterion produces explicit `FAILED`; all criteria satisfied produces `VERIFIED`.
- Malformed verification records cannot produce `VERIFIED`.
- No retry loop, RecoveryManager, provider selection, persistence, TaskGraph mutation, Workspace mutation, credential inspection or Action-pipeline bypass was introduced.

Local backend validation performed by the developer:
- `python -m unittest tests.test_verification` — **13/13 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **586 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — implementation and full backend regression locally validated.**

## Phase 14 — Bounded Provider Failover / Multi-Attempt Orchestration — Final Local Validation

Implementation:
- Branch: `phase14-bounded-failover-multi-attempt`
- Final implementation head before documentation sync: `8cdbe5fee70a4048e1806b4d5bbff038ea03f5b3`
- Final PR #107 merge commit: `140f90f0412e549f3be4e3b576b1064dfb51c64e`
- Scope: bounded multi-attempt provider failover over the canonical TaskRouter / ProviderSession / ProviderExecutionBridge boundaries.

Validated behavior:
- `max_provider_attempts` and `max_failover_transitions` are enforced.
- Each attempt receives a fresh ProviderSession and deterministic attempt index.
- Previously attempted providers are excluded from later routing.
- Only terminal FAILED attempts may transition to another provider.
- COMPLETED, CANCELLED and BLOCKED outcomes do not trigger a subsequent attempt.
- No eligible provider and exhausted budgets fail closed.
- TaskRouter remains the sole provider-selection authority.
- Attempt evidence remains ordered and aggregated without changing the ExecutionEngine contract.
- No Workspace mutation, TaskGraph mutation, credential inspection or Action-pipeline bypass was introduced.

Local backend validation performed by the developer:
- `python -m unittest tests.test_provider_routing_integration tests.test_provider_runtime tests.test_provider_session_orchestration` — **22/22 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **573 tests passed, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Status: **PASS — implementation and full backend regression locally validated.**
## Phase 14.2.2 — Provider Orchestration Runtime — Final Local Validation

Implementation:
- PR #106 — Phase 14.2.2 — Provider Orchestration Runtime
- Pre-documentation-sync implementation head: `a6122358cd4139311c712c1523f6db72e966a141`
- Validation record: `docs/history/PHASE14_2_2_PROVIDER_ORCHESTRATION_RUNTIME_VALIDATION_2026-09-19.md`

Local validation performed by the developer on `phase14.2.2-provider-orchestration-runtime`:
- `python -m unittest tests.test_provider_routing_integration tests.test_provider_runtime tests.test_provider_session_orchestration` — **16/16 tests passed**
- `python -m compileall -q agent api core main.py` — PASS
- `git diff --check` — PASS

Validated boundaries:
- TaskRouter remains canonical routing authority.
- ProviderRuntimeCoordinator is bounded to orchestration over routing outcome, ProviderSession lifecycle and ProviderExecutionBridge.
- Cancellation failure returns FAILED and preserves an ACTIVE session.
- No routing ownership, retry/failover, fan-out, TaskGraph mutation, Workspace mutation, credential inspection or Action-pipeline bypass was introduced.

Status: **validated; merge decision pending final repository state check**.

## Phase 13.7 — Semantic Planner Plan Materialization — Final Validation

Implementation:
- PR #102 — `feat: implement Phase 13.7 semantic planner materialization`
- Merge commit: `a5d47ba345e36977d4536c652c188f246dc2185f`
- Contract documentation: `docs/backend/SEMANTIC_PLANNER_MATERIALIZATION_CONTRACTS.md`

Validated implementation:
- deterministic `SemanticPlannerMaterializer.materialize(...)` boundary;
- validates `ProjectPlanRequest` and `SemanticPlannerProposal` before materialization;
- composes `SemanticPlannerProposalValidator` → `MissionPlanSpecificationCompiler` → `ProjectPlanBuilder`;
- preserves Mission/Project identity, task order, acceptance criteria, explicit dependencies, architecture rules and replan policy;
- enforces bounded `plan_id` and existing `max_tasks`/TaskGraph validation;
- fails closed on identity/scope mismatch, malformed input, over-budget proposals, invalid dependency references and dependency cycles;
- no provider/model calls, execution, scheduling, persistence, credential handling or Workspace mutation.

Local backend validation performed by the developer on `phase13-7-materialization-contract`:
- `python -m compileall -q agent api core main.py` — PASS;
- focused planner/materialization regression set — **47/47 tests passed**;
- full backend unittest discovery — **550 tests passed, 2 skipped**;
- `git diff --check` — PASS;
- Python environment: **Python 3.14.6**;
- final validated implementation commit before merge: `744aebe6c73fa1d52af0ccaa6a432c4861cdd1b2`.

Validation note:
- The first test attempt exposed a malformed test fixture containing literal `\\n` sequences; that test file was corrected, then the repository domain invariant requiring non-empty `Mission.acceptance_criteria` was satisfied in the fixture. The final validation above passed without production-code changes.

Status: **validated and merged**.

## Phase 13.5 — Bounded Semantic Planner Proposal — Final Validation

Implementation:
- PR #95 — `feat: implement Phase 13.5 semantic planner proposal boundary`
- Merge commit: `506509459f66ebda5425ac0ea19214590135915b`
- Contract documentation was merged first in PR #94 at `a45e72b504e967da221498d2c146b20213fdb38c`.

Validated implementation:
- immutable, provider-independent `SemanticPlannerProposal` boundary;
- deterministic `SemanticPlannerProposalValidator` trust-boundary validation;
- Mission/Project scope preservation;
- `ProjectPlanRequest.max_tasks` budget enforcement;
- architecture-rule scope preservation;
- duplicate task ID and invalid task-type rejection;
- exact conversion to the existing `MissionPlanSpecification` downstream boundary;
- no provider/model calls, Workspace/filesystem mutation, credential handling, or execution-path bypass.

Local backend validation performed by the developer on `phase13-5-planner-proposal`:
- `python -m compileall -q agent api core main.py` — PASS;
- focused `tests.test_planner_proposal`: **10/10 passed**;
- planner regression set (`planner_contracts`, `planner_builder`, `planner_specification`, `planner_replan`, `planner_proposal`): **39/39 passed**;
- full backend unittest discovery: **535 tests passed, 2 skipped**;
- `git diff --check` produced no error output;
- Python environment: **Python 3.14.6**.

Validation was executed from a dedicated worktree at `origin/phase13-5-planner-proposal`, preserving unrelated changes in the primary worktree.

Status: **validated and merged**.

## Phase 13 — Slice 13.1 Planner / Project Plan Contracts — Final Validation

- Implementation merge: PR #84, `1ee340ed238cd2985fb3f91fc0c94e99cb758693`
- Validation main state: `2679bd0bca191d68922ff56cba5346478d18fe6a`
- `python -m compileall -q agent api core main.py` — PASS
- `python -m unittest tests.test_planner_contracts -v` — **7/7 PASS**
- `python -m unittest discover -s tests -p 'test_*.py'` — **503/503 PASS, 2 skipped**
- `git diff --check` — PASS
- Boundary confirmed: planner contracts only; no NLP planning, scheduling loop, provider execution, verification, recovery, persistence, or Workspace mutation.

## Phase 12 — Slice 12.4 Bounded Mission / Task / Provider Memory Contracts — Final Validation

Validation target:

تکمیل memory boundaryهای bounded، deterministic، immutable و non-secret برای Mission / Task / Provider بدون persistence دائمی، semantic retrieval، planner، scheduler، retry/recovery یا execution orchestration.

Implementation / merge:
- PR #80 — Slice 12.4 bounded memory contracts — merged to main
- Implementation merge commit: 3069f10fb92339cec89812eb1677dc81ffcaf732
- PR #82 — correct bounded memory capacity validation — merged to main
- Final validation target commit: 1cafcc1e52969f69f9dd354aacff7351108fa1b2

Validated behavior:
- MemoryEntry immutable، bounded، timezone-aware و بدون credential/token/cookie/provider-session fields است.
- Mission / Task / Provider scopes از یکدیگر جدا هستند و typed wrappers scope را enforce می‌کنند.
- query limit، summary، tags و store capacities bounded هستند.
- eviction بر اساس (created_at, entry_id) deterministic است.
- duplicate entry IDs رد می‌شوند.
- global capacity مستقل از per-scope capacity enforce می‌شود؛ max_total_entries < max_entries_per_scope به‌اشتباه ممنوع نیست.
- memory store هیچ execution، retry/recovery، workspace mutation، credential inspection یا ExecutionEngine bypass انجام نمی‌دهد.
- regression coverage برای focused contractها و ظرفیت global وجود دارد.

Backend validation performed locally from main:
- python -m compileall -q agent api core main.py — passed
- python -m unittest tests.test_memory_contracts -v — 8/8 tests passed
- python -m unittest discover -s tests -p 'test_*.py' — 487/487 tests passed, 2 skipped
- git diff --check — passed

Validation environment:
- Local main HEAD: 1cafcc1e52969f69f9dd354aacff7351108fa1b2
- main was updated with git pull --ff-only origin main before validation.
- Existing unrelated working-tree changes were preserved and were not part of this validation.

CI policy:
- GitHub Actions remains informational/non-blocking for this cycle because the observed workflow failures occur before execution steps; local executable validation is the acceptance evidence.

Status: **PASS**

## Phase 12 — Slice 12.3 Task-Level Dynamic Routing Contract — Final Validation

Validation target:

تکمیل routing contract در سطح Task با candidate eligibility مبتنی بر CapabilityProfile و Health/Quota، deterministic scoring، tie-break پایدار، و fail-closed بودن در نبود provider مناسب؛ بدون ورود execution، retry، autonomous recovery، credential inspection یا workspace mutation.

Implementation / merge:
- PR #79 — merged to `main`
- Merge commit: `60903ef0f57f8b30cc1a4068ca3c9ff766b8ef7d`

Validated behavior:
- `TaskRoutingRequirements` bounded و type-validated است.
- Provider فقط در صورت enabled بودن، داشتن CapabilityProfile، health/quota eligibility و عبور از modality/context/reliability/latency requirements وارد candidate set می‌شود.
- تمام required capabilities به‌عنوان hard requirement بررسی می‌شوند.
- capability/reliability/latency score deterministic است.
- tie با `provider_id` حل می‌شود.
- decision در نبود candidate با `no_eligible_provider` fail closed می‌شود.
- Router execution، retry، health/quota mutation، credential inspection و workspace mutation انجام نمی‌دهد.
- regression coverage برای multi-capability hard requirement اضافه شده است.

Backend validation performed locally from `main`:
- `python -m compileall -q agent api core main.py` — **passed**
- `python -m unittest tests.test_provider_routing -v` — **8/8 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **479/479 tests passed**, **2 skipped**
- `git diff --check` — **passed**

Validation environment:
- Local `main` HEAD: `0fcfa67a8e6810ea3c7dde074bd598802178335f`
- `main` was up to date with `origin/main` before validation.
- Existing unrelated working-tree changes were preserved and were not part of this validation.

CI policy:
- GitHub Actions remains informational/non-blocking for this cycle because the observed workflow failures occur before execution steps; local executable validation is the acceptance evidence.

Status: **PASS**

## Phase 12 — Slice 12.2 Dynamic Provider Intelligence + Health/Quota Lifecycle — Final Validation

Validation target:

تکمیل contractهای bounded و deterministic برای Dynamic Provider Intelligence و lifecycleهای health/quota، بدون ورود به Task Router، execution retry، autonomous recovery یا credential inspection.

Implementation commits:
- `5ce6c59407dabe5120d5863fba904d05be8e57ee` — initial Slice 12.2 provider intelligence, health and quota contracts.
- `81db8d8ea11fc213cc9bdd9a48ee98801e5c1e08` — restore existing `agent.providers` public exports while retaining Slice 12.2 exports.
- `53a7f5192bb92a83494e2eb1ef099b74a5f0414e` — import `ProviderCapabilityRegistry` in the focused regression test.

Validated behavior:
- Capability evidence is provenance-aware, bounded, timezone-aware and secret-free.
- Capability profiles are built deterministically from evidence rather than provider naming.
- Provider capability evidence is bounded per provider and duplicate evidence IDs are rejected.
- RATE_LIMITED / COOLDOWN providers remain outside routing until successful probe recovery.
- Authentication recovery is explicit.
- DISABLED and UNAVAILABLE providers are not routable.
- Quota exhaustion excludes a provider until reset.
- Existing provider package exports remain compatible with pre-Slice 12.2 tests.
- No Task Router, autonomous retry/recovery, workspace mutation, credential inspection or provider execution changes were introduced.

Backend validation performed locally:
- `python -m compileall -q agent api core main.py` — **passed**
- `python -m unittest tests.test_provider_intelligence_health_quota -v` — **17/17 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **471/471 tests passed**, **2 skipped**
- `git diff --check` — **passed** (no output)

CI policy:
- GitHub Actions remains informational/non-blocking for this cycle because the observed workflow failures occur before execution steps; local executable validation is the acceptance evidence.

Status: **PASS**

# Validation Log

## Phase 12 — Slice 12.5 Mission Intake / Project Bootstrap Contracts — Final Validation

- Main merge commit: `9d185bc2da263dd55ecce6ecb1953c1c31311354`
- Scope: bounded immutable mission-intake/classification and explicit project-bootstrap contracts only.
- `python -m compileall -q agent api core main.py` — PASS
- `python -m unittest tests.test_mission_intake_contracts -v` — **9/9 PASS**
- `python -m unittest discover -s tests -p 'test_*.py'` — **496/496 PASS, 2 skipped**
- `git diff --check` — PASS
- No NLP implementation, persistence, workspace mutation, planning, scheduling, provider execution, retry/recovery, replan, credential inspection, or Action-pipeline bypass introduced.
- Validation was performed on local `main` at the merge commit above; unrelated working-tree modifications were preserved.


این سند evidence-only است؛ ادعاهای وضعیت باید با command/test واقعی ثبت شوند.

## Phase 10 — ActionExecutor Validation Failure Boundary — Final Validation

Validation target:

fail-closed کردن مرز `ActionExecutor.execute()` در برابر exception داخل `ActionValidator.validate()`، تا خطای داخلی validation از execution boundary خارج نشود.

Implementation commit:
- `9744f21190f73abadc80d39117839f79c2002edf` — catch validation exceptions and return a failed `ActionResult`.

Test implementation commit:
- `0b9c07162ffba1a3b14c5cc1c71d1d99346f4aab` — add regression coverage for an exploding action registry during validation.

Validated behavior:
- Exceptions raised by action validation are converted to `success: false`.
- Validation failures do not escape `ActionExecutor.execute()` as uncaught exceptions.
- Existing action-execution and result-contract behavior remains unchanged.
- No Task API, Provider API, lifecycle state, or execution protocol changed.

Backend validation performed locally:
- `python -m unittest tests/test_action_executor_failure.py tests/test_action_executor_contract.py tests/test_action_protocol.py tests/test_action_planner_contract.py` — **22/22 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **303/303 tests passed**
- `python -m compileall -q agent api core main.py` — **passed**
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — AIWebViewManager Lifecycle Generation Hardening — Final Validation

Validation target:

تثبیت lifecycle `AIWebViewManager` در برابر continuationهای async قدیمی پس از `disconnect()`/`dispose()` و جلوگیری از re-register شدن provider در lifecycle منقضی‌شده.

Implementation commit:
- `dc07b81b67b33a677786831d9e9f9d0dfe55cad7` — add lifecycle generations, disposed-state guards, stale controller cleanup, and async registration checks.

Test implementation commit:
- `1d8d7bd53e1956e0a8122880f95c00622d1e7b22` — add disposed-manager and idempotent-dispose regression coverage.

Validated behavior:
- Disposed managers ignore later provider creation.
- Disposal is idempotent and removes provider bridge state.
- Provider/controller registration is guarded by lifecycle generation and disposed state.
- Stale async controller-registration continuations cannot restore an invalid provider lifecycle.
- No backend API, provider protocol, request lifecycle state, or Workspace contract changed.

Desktop validation performed locally:
- `flutter test test/webviews/ai_webview_manager_test.dart` — **4/4 tests passed**
- `flutter test` — **139/139 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — ProviderPanel / WorkspaceExplorer Desktop Lifecycle Hardening — Final Validation

Validation target:

مالکیت lifecycle `AIWebViewManager` در `ProviderPanel` و جلوگیری از اعمال پاسخ دیررس `WorkspaceService.readFile()` برای انتخاب قدیمی در `WorkspaceExplorer`.

Implementation commits:
- `dc33b1f6b659765d4de27099ac3b501404af913b` — dispose the owned `AIWebViewManager` from `ProviderPanel`.
- `7901bb9e2d04bf31f52486e92fcbd775affa4c13` — add file-open selection generation protection in `WorkspaceExplorer`.
- `96a571c2a96dbad5dbd1c1d6150653343297d259` — finalize stale-selection regression coverage.
- `196d8b3f03ea7d23b36b77f9666dbfa66778f74e` — stabilize widget timing with `pumpAndSettle()` and explicit file assertions.

Validated behavior:
- `ProviderPanel` disposes its owned `AIWebViewManager`.
- `WorkspaceExplorer` ignores stale file-open responses after a newer selection.
- Existing workspace scan generation protection remains intact.
- No backend API or Workspace protocol contract changed.

Desktop validation performed locally:
- `flutter test test/screens/workspace_explorer_test.dart` — **4/4 tests passed**
- `flutter test` — **137/137 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — RequestStore Atomic Persistence & Directory Durability Hardening — Final Validation

Validation target:

سخت‌گیری در `RequestStore.save()` برای جلوگیری از collision در temporary file، حفظ atomic replacement، پاک‌سازی temporary file در failure و durable کردن metadata مربوط به rename با sync کردن directory.

Implementation commit:
- `c7e2cddd738478b72073b20a6fbbea5fc648afab` — harden RequestStore persistence with unique temporary files, file `fsync`, atomic replacement, temporary-file cleanup, and directory `fsync` after replacement.

Test implementation commit:
- `9b7312a5ca0a53daeee41f94bcf900296bacff9` — add regression coverage for file/directory sync and persisted request state.

Previous RequestStore cleanup implementation:
- `0eb257b929dd1e52091e22a2ea09ced9f464a8fb`

Validated behavior:
- Each save uses a unique temporary file in the same storage directory.
- JSON content is flushed and file-backed data is synced before replacement.
- Final persistence uses atomic `os.replace()`.
- Temporary files are cleaned up when replacement fails.
- The containing directory is synced after successful replacement.
- Request persistence API and request lifecycle contracts are unchanged.

Backend validation performed locally:
- `python -m unittest tests/test_request_state_response_contract.py tests/test_request_worker.py` — **14/14 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **199/199 tests passed**
- No test failures or errors were reported.

Status: **PASS**

## Phase 10 — RequestState Response-State Fail-Closed Hardening — Final Validation

Validation target:

سخت‌گیری در `RequestState.set_response()` تا responseهای malformed یا بدون state/success معتبر، به‌عنوان `completed` تفسیر نشوند و lifecycle در این حالت fail closed شود.

Implementation commit:
- `99928301b07b1143c9c39193fdf5e570eedcd697` — harden response-to-state mapping in RequestState and preserve explicit `cancelled` terminal state.

Test implementation commit:
- `2a8f48358704c5b122f29119e943b801b538e62b` — add regression coverage for malformed/non-dict responses, explicit failure, and explicit cancellation.

Validated behavior:
- `status: completed` maps to `completed`.
- `status: failed` and `status: no_provider_available` map to `failed`.
- `status: cancelled` maps to `cancelled`.
- Boolean `success` responses map to `completed`/`failed`.
- Malformed dict responses and non-dict responses fail closed with `success: false`, `status: failed`, and reason `Invalid execution response`.
- The normalized response is stored before the lifecycle status is updated.
- No Provider API endpoint, Task API contract, or execution protocol was changed.

Backend validation performed locally:
- `python -m unittest tests/test_request_state_response_contract.py tests/test_request_worker.py` — **12/12 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **197/197 tests passed**
- No test failures or errors were reported.

Status: **PASS**

## Phase 10 — ProviderHealth Timezone-Aware UTC Hardening — Final Validation

Validation target:

حذف استفاده از `datetime.utcnow()` در `ProviderHealth` و استفاده از datetime timezone-aware برای جلوگیری از deprecated naive UTC timestamps، بدون تغییر در rate-limit lifecycle semantics.

Implementation commit:
- `6e3e17bd3384e52adfe85f30cd13137eb64cf37e` — replace naive UTC datetime handling with timezone-aware UTC in ProviderHealth.

Test update commit:
- `a18332f85fedbe74e00392487b91b4a71177bd05` — align ProviderHealth regression test with timezone-aware UTC.

Validated behavior:
- Rate-limit expiry still uses the same UTC cooldown semantics.
- `available()` compares compatible timezone-aware datetime values.
- ProviderHealth public behavior and rate-limit lifecycle semantics are unchanged.
- No Provider API, routing, request lifecycle, or execution contract changed.

Backend validation performed locally:
- `python -m unittest discover -s tests -p 'test_*.py'` — **193/193 tests passed**
- No `DeprecationWarning` from `datetime.utcnow()` remained in the full backend test output.

Status: **PASS**

## Phase 10 — ProviderService Application-Level Rejection Hardening — Final Validation

Validation target:

سخت‌گیری در `ProviderService.sendPromptAndWait()` تا پاسخ HTTP 200 با `success: false` که نشان‌دهنده rejection در سطح application است، به‌عنوان queue موفق تفسیر نشود و قبل از polling fail closed شود.

Implementation commit:
- `7394ea6f5136d6d0a5d162f76ecba49f899117d` — reject application-level Provider prompt failures before polling.

Test implementation commit:
- `b33133b3399fc92b061f81fc3470fc01edb2979b` — add regression coverage for application-level prompt rejection before polling.

Test fix commit:
- `4d2c13493baa9d0f0cb24f5ca587490982fe94e4` — await the asynchronous rejection assertion so the HTTP request count is checked after failure completion.

Validated behavior:
- HTTP 200 + `success: false` is rejected immediately.
- Backend `reason` is propagated through the thrown exception when available.
- `request_id` is not accepted and `waitForCompletion()` is not entered after application-level rejection.
- Regression verifies exactly one HTTP request is made, proving no status-polling request is issued after rejection.
- Existing non-empty string request identity validation remains enforced.
- No Provider API endpoint, backend lifecycle state, or execution protocol was changed.

Desktop validation performed locally:
- `flutter test test/services/provider_service_test.dart` — **14/14 tests passed**
- `flutter test` — **82/82 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — TaskService Request Identity Type Hardening — Final Validation

Validation target:

سخت‌گیری در `TaskService.getTaskStatus()` و `TaskService.cancelTask()` تا request identity فقط در صورت وجود `id` رشته‌ای و تطابق دقیق با `requestId` معتبر شناخته شود و numeric/non-string ID با `.toString()` به identity معتبر تبدیل نشود.

Implementation commit:
- `d0a710d078aea10497cdf6e6b0622a0ffbfbb99e` — enforce string request identity in TaskService cancellation/status responses.

Focused regression coverage:
- `desktop/test/services/task_service_identity_contract_test.dart`
- `454723d1812f0b77d740123e673cf57c615ef070` — add dedicated request-identity type regression coverage.

Validated behavior:
- `getTaskStatus()` rejects a successful response whose `request.id` is non-string.
- `getTaskStatus()` accepts identity only when the returned string exactly matches the requested `requestId`.
- `cancelTask()` rejects a successful cancellation response whose `request.id` is non-string.
- `cancelTask()` continues to require the exact requested identity and `cancelled` terminal status.
- `createTask()` continues to require a non-empty string request ID before entering polling.
- No backend Task API contract or lifecycle state was changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/task_service_test.dart` — **13/13 tests passed**
- `flutter test test/services/task_service_identity_contract_test.dart` — **2/2 tests passed**
- `flutter test` — **77/77 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — BridgeServer Response Failure Semantics — Final Validation

Validation target:

`BridgeServer` نباید در نبود response واقعی provider، `success: true` گزارش کند.

Implementation commit:
- `23624b1e5677062ac3f334aa40d404857d2917ac` — harden `GET /response` to fail closed with `success: false` when no provider response is available.

Test implementation commit:
- `7119876f6e9027a78673c9153f8a9a4cb7074621` — add regression coverage for unavailable provider responses.

Validated behavior:
- Provider response موجود، همچنان با `success: true` برگردانده می‌شود.
- نبود controller/provider response دیگر به‌صورت false success گزارش نمی‌شود.
- Failure response شامل `success: false` و reason صریح `response_not_available` است.
- Request validation و cancellation contractهای موجود تغییر نکرده‌اند.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/bridge_server_test.dart` — **10/10 tests passed**
- `flutter test test/services/task_service_cancel_contract_test.dart` — **6/6 tests passed**
- `flutter test test/services/metrics_service_test.dart` — **4/4 tests passed**
- `flutter test` — **71/71 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — TaskService Cancellation Response Contract Hardening — Final Validation

Validation target:

سخت‌گیری در `TaskService.cancelTask()` تا فقط cancellationای که واقعاً با `success: true`، همان `request_id` و وضعیت terminal برابر `cancelled` تأیید شده است، به‌عنوان موفق گزارش شود.

Implementation commit:
- `72c3f7bc8e89e2640f0036b3b9d7237fedc71eb1` — harden `TaskService.cancelTask()` request identity validation and require confirmed `cancelled` terminal state.

Test implementation commit:
- `25523fa5fdcb0fe128f8c8522d1c6e308d239ebb` — add focused cancellation response contract regression coverage.

Validated behavior:
- Empty/whitespace-only request IDs are rejected without an HTTP call.
- Non-200 cancellation responses fail closed.
- `success: false` responses fail closed.
- Missing or malformed `request` payload fails closed.
- Mismatched returned request identity fails closed.
- A non-`cancelled` returned status fails closed.
- Only a matching request with status `cancelled` is accepted as successful cancellation.
- No backend Task API lifecycle state was changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/task_service_cancel_contract_test.dart` — **6/6 tests passed**
- `flutter test test/services/task_service_test.dart` — **13/13 tests passed**
- `flutter test` — **70/70 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — MetricsService Contract Hardening — Final Validation

Validation target:

fail-closed کردن parsing در `MetricsService` مطابق response contract واقعی backend و جلوگیری از نمایش malformed metrics به‌عنوان داده معتبر.

Implementation commit:
- `8388982c7ca9178ea1dee228ff4f0faaada5c10c` — harden `MetricsService` response parsing, status handling, timeout behavior, and required metric type validation.

Test implementation commit:
- `6d6447bc0e4b6e795851724c9d1ee25762c22238` — add focused malformed-contract regression coverage.

Fixture alignment commit:
- `44b0b6630b33dc2e86ea93132b4fbb546f2f9dfb` — align TaskExecutionViewer fixture with the actual seven-key backend metrics contract.

Validated behavior:
- HTTP status must be 200.
- Response must be a map with `success: true`.
- `metrics` must be a map.
- All seven required metric keys must exist.
- Six count metrics must be integers.
- `average_duration_seconds` must be numeric.
- Malformed metrics fail closed.
- Backend metrics endpoint contract was not changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/metrics_service_test.dart` — **4/4 tests passed**
- `flutter test test/screens/task_execution_viewer_test.dart` — **3/3 tests passed**
- `flutter test` — **64/64 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — TaskService Task History Contract Hardening — Final Validation

Validation target:

fail-closed کردن parsing در `TaskService.getTaskHistory()` تا پاسخ‌های malformed که با HTTP 200 و `success: true` برمی‌گردند، به‌عنوان history موفق و خالی تفسیر نشوند.

Implementation commit:
- `1cb21e41ceefb95b29f81ef4b96f5fa444e61f42` — harden `TaskService.getTaskHistory()` with type-safe response, task-list, task-entry, and pagination validation.

Test implementation commit:
- `a3cbef3a4c23f426d106a83c2d54151729b6564a` — add regression coverage for malformed history payloads and valid pagination/task preservation.

Validated behavior:
- Non-object history responses fail closed.
- `success: false` history responses fail closed.
- `success: true` with non-list `tasks` fails closed.
- `success: true` with a non-map task entry fails closed.
- Malformed `count`, `offset`, or `limit` pagination values fail closed.
- Valid history preserves backend pagination metadata and task maps.
- Existing `getTasks()` compatibility surface remains delegated to the hardened history path.
- No Task API backend contract or lifecycle state was changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/task_service_test.dart` — **13/13 tests passed**
- `flutter test` — **58/58 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — ProviderService Polling Lifecycle Hardening — Final Validation

Validation target:

هم‌ترازی polling سمت Desktop با Request Lifecycle Contract، به‌خصوص terminal بودن `cancelled` و جلوگیری از polling نامحدود روی request غیرterminal.

Implementation commits:
- `1dec73cceac789c6af23706a775ef182200e6145` — treat `cancelled` as a terminal ProviderService status and add bounded polling timeout/interval controls.
- `331c53321be9cad6917dc07fb76a87ded842e5c5` — fix the ProviderService timeout regression test by importing `dart:async` for `TimeoutException`.

Validated behavior:
- `waitForCompletion()` returns immediately for `completed`, `failed`, and `cancelled`.
- Non-terminal requests are bounded by an overall polling timeout instead of polling indefinitely.
- Polling interval is controllable for deterministic lifecycle tests.
- `sendPromptAndWait()` preserves request identity validation and uses the hardened polling lifecycle.
- Existing Provider API endpoints and backend request-state contracts were not changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/services/provider_service_test.dart` — **9/9 tests passed**
- `flutter test` — **54/54 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — AIWebView / Bridge Registration Ownership — Final Validation

Validation target:

حذف coupling مستقیم `AIWebView` با `WebViewBridgeService` و تثبیت ownership ثبت controller در `AIWebViewManager`، بدون تغییر در provider lifecycle یا bridge contract.

Implementation commit:
- `bc0986d671bbd3aab9558f0d9be4c51406be15ee` — remove direct `WebViewBridgeService.register()` ownership from `AIWebView`; controller registration remains managed by `AIWebViewManager`.

Validated behavior:
- `AIWebView` no longer directly registers its controller in `WebViewBridgeService`.
- `AIWebView` still invokes `onControllerReady` after page load so `AIWebViewManager` can own provider/controller registration.
- Existing bridge lifecycle behavior remains covered by the manager and bridge tests.
- No backend API, provider protocol, request lifecycle state, or Workspace contract changed.

Desktop validation performed locally on 2026-09-12:
- `flutter test` — **52/52 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — AIWebViewManager Provider Lifecycle Hardening — Final Validation

Validation target:

تثبیت lifecycle provider در `AIWebViewManager` در برابر disconnect هم‌زمان با controller-ready و جلوگیری از باقی‌ماندن یا بازسازی state در `WebViewBridgeService` پس از disconnect موفق.

Implementation commit:
- `3aa95d387946547ebc26704787bdb28045e64dae` — harden provider/controller lifecycle around disconnect races and bridge registration cleanup.

Validated behavior:
- `disconnect()` موفق، provider را در مجموعه disconnected قرار می‌دهد و `_registered`، `_controllers` و `_createdProviders` را پاک می‌کند.
- registration مربوط به همان provider از `WebViewBridgeService` حذف می‌شود.
- controller-ready دیررس پس از disconnect، state جدید را باقی نمی‌گذارد و registration را بلافاصله cleanup می‌کند.
- race بین `updateController` و disconnect باعث ثبت مجدد provider در bridge نمی‌شود.
- disconnect ناموفق state runtime را حفظ می‌کند.
- `dispose()` نیز registrationهای controller را از bridge پاک می‌کند.

Test implementation commit:
- `d6be5a6674ea01871523c5eca66c2267c1083c51` — add focused lifecycle regression coverage.

Desktop validation performed locally on 2026-09-12:
- `flutter test test/webviews/ai_webview_manager_test.dart` — **2/2 tests passed**
- `flutter test` — **52/52 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — ProviderService Contract / Parsing Hardening — Final Validation

Validation target:

fail-closed کردن parsing و lifecycle HTTP در `ProviderService` Desktop، با client قابل تزریق برای deterministic tests و بدون تغییر در endpointهای Provider API.

Implementation commit:
- `c002b38a3a8005257d7376836c31b12af5d8eab7` — harden ProviderService response parsing, injectable HTTP client, timeout/error handling, and request identity validation.
- `5d7c4057bd895f7bb1b6c5b0a40472ee052a30bb` — fix test/import integration for the ProviderService hardening.

Test implementation commit:
- `dea81f3c93242f204c8ce5605df1a4ce12b0eabb` — add focused malformed/success response coverage.

Validated behavior:
- Malformed JSON and non-object responses fail closed.
- `getProviders()` rejects malformed `providers` payloads and non-map provider entries.
- `getRequestStatus()` requires `success: true` and a map-shaped `request`.
- `sendPromptAndWait()` rejects missing/invalid/non-string `request_id`.
- Registration, disconnect, controller update, and prompt operations catch transport failures, time out, and fail closed.
- Production Provider API endpoints and response contracts were not changed.

Desktop validation performed locally on 2026-09-12:
- focused ProviderService tests — **7/7 tests passed**
- `flutter test` — **50/50 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

## Phase 10 — Desktop Task Submission Rejection Hardening — Final Validation

Validation target:

Desktop باید failure واقعی `TaskService.createTask()` / queue را truthful به UI منتقل کند و در صورت `success: false` وارد polling نشود.

Implementation commits:
- `674f3f6785ca072b7c9d07dde4e56bd33c423540` — restore Desktop shell and preserve task submission rejection guard after accidental truncation.

Validated behavior:
- `TaskService` rejection remains `success: false`.
- Desktop `main.dart` rejection guard displays the backend failure message and returns before polling.
- A rejected task is not presented as a running task.

Desktop validation performed locally on 2026-09-12:
- `flutter test` — **40/40 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)
- Manual rejection output confirmed `TASK REJECTED: Task could not be queued` and no polling occurred.

Status: **PASS**

## Phase 10 — Task API Provider Selection Boundary Hardening — Final Validation

Validation target:

سخت‌گیری boundary در `POST /api/v1/task` برای `provider_names` تا payloadهای malformed قبل از ورود به `TaskRunner` رد شوند و API failure به‌صورت truthful و `invalid_request` گزارش شود.

Implementation/test commits:
- `152ccb6f7f5017dd27958f0a33b1ca704bd5b72d` — validate `provider_names` as a non-empty list of non-empty strings at the Task API boundary.
- `6da0e43560f6db6045b406226f7fd4539e831db9` — add regression coverage for malformed and valid provider-name payloads.

Validated behavior:
- Non-list `provider_names` is rejected with `success: false` and `status: invalid_request`.
- Empty `provider_names` is rejected.
- Non-string provider names are rejected.
- Empty/whitespace-only provider names are rejected.
- Valid provider-name lists reach the existing `TaskRunner.run()` path unchanged.
- No new lifecycle state or execution protocol was introduced.

Backend validation performed locally:
- `python -m unittest tests/test_api_task_request_identity.py tests/test_request_worker.py` — **11/11 tests passed**
- `python -m unittest discover -s tests -p 'test_*.py'` — **142/142 tests passed**

The full backend run emitted only existing `DeprecationWarning` diagnostics for `datetime.utcnow()` in `agent/router/provider_health.py` and `tests/test_provider_health.py`; the test process exited successfully.

Status: **PASS**

## Phase 10 — Desktop Task History & Execution Detail Integration

### Workspace Explorer → WorkspaceService Consolidation — Final Validation

Validation target:

یکپارچه‌سازی مسیر Desktop Workspace Explorer با `WorkspaceService` موجود، به‌جای abstraction موازی `FileSystemService` برای همان Workspace API.

Concrete repository gap identified:
- `WorkspaceExplorer` از `FileSystemService` استفاده می‌کرد، در حالی که `WorkspaceService` همان endpointهای Workspace را با parsing type-safe و HTTP client قابل تزریق پوشش می‌داد.
- این دو abstraction موازی، hardening انجام‌شده در `WorkspaceService` را از مسیر واقعی Workspace Explorer جدا می‌کردند.

Implementation/test commits:
- `564d95b632427976e1680eb4b13ed4191d8bd6d9` — route Workspace Explorer through the canonical `WorkspaceService`.
- `61a5c2b0c43aef6e307510e6010273580f0a3897` — add focused Workspace Explorer widget coverage.

Validated behavior:
- Workspace Explorer scan از `WorkspaceService.scanWorkspace()` استفاده می‌کند.
- File open از `WorkspaceService.readFile()` استفاده می‌کند.
- Directory selection برای read-file درخواست اضافی ایجاد نمی‌کند.
- Workspace API contract همان endpointهای موجود باقی مانده و backend تغییر نکرده است.

Desktop validation performed locally:
- `flutter test test/screens/workspace_explorer_test.dart` — **2/2 tests passed**
- `flutter test test/services/workspace_service_test.dart` — **3/3 tests passed**
- `flutter test` — **40/40 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

### WorkspaceService / Workspace Explorer Contract Hardening — Final Validation

Validation target:

هم‌ترازی Desktop `WorkspaceService.scanWorkspace()` با response contract واقعی Backend `GET /api/v1/workspace/scan` و fail-closed بودن parsing برای payloadهای malformed.

Concrete repository gap identified:
- Backend endpoint `GET /api/v1/workspace/scan` response field واقعی `files` است.
- Desktop `WorkspaceService.scanWorkspace()` قبلاً `entries` را می‌خواند و در نتیجه می‌توانست با یک پاسخ معتبر backend، لیست workspace را خالی برگرداند.
- `readFile()` نیز در برابر payload با `content` غیررشته‌ای parsing type-safe نداشت.

Implementation/test commits:
- `854efd514fa8b0e2f9085fb953dc90c1a621082b` — align `WorkspaceService` with backend `files` response contract, add injectable HTTP client, and harden malformed payload handling.
- `83615b7d4d9f7f2da182d53bfeff5fff985cfce9` — add focused `WorkspaceService` contract tests.

Validated behavior:
- `scanWorkspace()` consumes the backend `files` field and preserves returned entries.
- A payload containing only the obsolete/wrong `entries` field fails closed to an empty list.
- `readFile()` rejects non-string `content` instead of performing an unsafe cast.
- Production endpoint remains `GET /api/v1/workspace/scan`; no backend API contract was changed.

Desktop validation performed locally:
- `flutter test test/services/workspace_service_test.dart` — **3/3 tests passed**
- `flutter test` — **38/38 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**

### Task History Viewer Contract Coverage — Final Validation

Validation target:

`TaskHistoryViewer` production contracts for status filtering, pagination, refresh, empty state, error/retry handling, stale-response protection, and historical task selection.

Validated behavior:
- Status filters render and can be selected.
- Paginated history loads the next page using the next offset and appends the returned tasks.
- Refresh reloads history from the initial offset.
- Empty history renders the empty state.
- HTTP history failure renders the actual fail-closed error returned by `TaskService`.
- Retry remains available after history loading failure.
- Historical task selection preserves the exact task/request identity and uses the existing detail lookup contract.
- A stale initial history response cannot overwrite a newer filter response.
- A stale load-more response cannot overwrite a newer filter response.
- Two load-more interactions dispatched against the same button before rebuild result in only one pagination request, validating the production `loadingMore` guard at the widget interaction boundary.

Desktop validation performed locally:
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 tests passed`
- `flutter test` — **35/35 tests passed`
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed**

Test implementation commits:
- `35f206c15bc7487ed948e42abddecc57adb82813` — extend TaskHistoryViewer contract/race coverage and normalize test imports
- `bd94de9dce15a2092d38d0c3b95459e839c91083` — strengthen duplicate load-more interaction coverage against the same pre-rebuild button target

No backend or Task API contract change was introduced. This validation closes the previously identified Desktop test-coverage gap for concurrent duplicate load-more interaction. The strengthened test validates the production `loadingMore` guard through two interactions dispatched before widget rebuild; it does not invoke the private `_load` method directly.

### Task Execution Viewer Coverage — Final Validation

Validation target:

`TaskExecutionViewer` as the existing execution-detail presentation path used by historical task navigation.

Coverage:
- Selected execution title and terminal status render correctly.
- Action list renders selected actions.
- Successful request metrics render from the existing nested `metrics` response contract.
- Metrics HTTP failure remains fail-closed and renders `Metrics unavailable`.
- Empty action list renders `No actions`.
- `MetricsService` uses an injectable HTTP client only for deterministic tests; production endpoint/response contract is unchanged.
- Execution Viewer history navigation loads the exact historical task detail through the existing Task API and returns to execution detail presentation.

Desktop validation performed locally:
- `flutter test test/screens/task_execution_viewer_test.dart` — **3/3 tests passed**
- `flutter test` — **28/28 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed**

Related implementation/test commits:
- `bcb75a7d22a974246e4877f9ae0d5414025a82b0` — add Task Execution Viewer widget coverage
- `f256aa06008b699285029ac51e5b1649314daf2f2` — make MetricsService HTTP client injectable for deterministic tests
- `ea9a9970c04372068098940a4e0024649516a734` — align TaskService status test with fail-closed application-level failure behavior
- `e6f7ca41fb3ceea552e74bda2312b37a8d58765e` — align execution viewer metrics test with the existing nested metrics response contract
- `f695ee2c6e437c1a3bb533b272d328ec1ab6e049` — fail closed on recent-task request identity and correct sidebar Material context
- `4eb2dcb657ed12e37b04156ea628883e08d7bc86` — cover execution viewer history navigation

No backend or Task API contract change was introduced.

### Navigation Integration Validation — Final Validation

Validation target:

`History button → TaskHistoryViewer → GET /api/v1/task/{request_id} → exact historical detail → TaskExecutionViewer`

Validated behavior:
- Shell History entry point is exercised through `task-history-button`.
- Historical selection resolves the exact persisted `request_id`.
- Detail lookup uses the exact `/api/v1/task/{request_id}` endpoint.
- Successful detail reaches the execution-detail presentation path.
- Failed detail lookup remains fail-closed.

Desktop validation performed locally:
- `flutter test test/screens/task_history_viewer_test.dart` — **5/5 tests passed**
- `flutter test test/screens/agent_shell_navigation_test.dart` — **3/3 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed**

### Task Detail Identity / Fail-Closed Hardening — Final Validation

Implementation:
- `8d1dd46e6d47b5ec7e2006c314f1aff40f30bd80` — harden `TaskService.getTaskStatus()` detail acceptance.
- `008e6d98a13b581b2654c5e8424fc5e233c90dfb` — add regression coverage.

Validated contract:
- HTTP failure returns no usable task detail.
- `success: false` responses do not become synthetic `failed` task details.
- Missing/invalid `request` payload is rejected.
- Returned task identity must match the requested `request_id` exactly.
- Existing History → Execution Detail flow remains fail-closed.

Validation evidence:
- `flutter test test/screens/task_history_viewer_test.dart` — **5/5 tests passed**
- `flutter test test/screens/agent_shell_navigation_test.dart` — **3/3 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed**

No backend or Task API contract change was introduced.

### Slice 10.2 — First-Class Desktop Task History Navigation — Final Validation

Implementation commits:
- `f4ceed87285dad026014ffae7e3df540b3d7fee7` — expose Task History navigation from the Desktop shell
- `36ebfde55b26472df6cb92853683e1fd974be645` — validate route-style Task History navigation

Validated behavior:
- Task History is reachable from the Desktop shell before an execution is selected.
- Route-style Task History navigation returns the exact loaded historical task detail.
- Historical detail resolves through the existing `GET /api/v1/task/{request_id}` contract.
- Historical detail opens in the existing Task Execution Viewer.
- Failed detail lookup remains fail-closed.

Desktop validation:
- `flutter analyze` — `No issues found!`
- `flutter test test/screens/task_history_viewer_test.dart` — **3/3 passed**
- `flutter test` — **18/18 tests passed**
- `git diff --check` — `passed`

### Slice 10.1 — Task History → Execution Detail Integration

- Implementation commit: `0b084ba`
- Contract-preservation fix: `1af7a73`
- Execution viewer integration: `1af6603`
- Focused widget test commit: `26eddff`

Validated behavior:
- Task History preserves the exact `request_id`.
- Historical task detail is loaded through the existing `GET /api/v1/task/{request_id}` contract.
- Historical task detail opens in the existing Task Execution Viewer.
- Existing statuses remain unchanged: `completed`, `failed`, `cancelled`, `queued`, and `running`.
- Failed detail lookup does not invoke the successful selection callback or claim false detail state.

Desktop validation:
- `flutter test test/screens/task_history_viewer_test.dart` — **2/2 passed`
- `flutter analyze` — `No issues found!`
- `flutter test` — **17/17 passed`
- `git diff --check` — **passed**

## Phase 9 — Desktop ↔ Backend Integration & E2E Hardening

### Slice 9.4 — Cross-Layer Lifecycle Hardening — Final Validation

- Cancellation implementation: `3709deb00ea266bc69a44ff861bee05715562220`
- Cancellation deduplication: `208d885eac3b95404dc5474b0b44df4c236fd3e3`
- Request identity integration test: `d6598caec10e0045354466ffb349a331698d1050`
- Backend CI Run ID: `34611589485`
- Job: `backend (3.12)` / `103303150159`
- Conclusion: **success**
- Full backend unittest discovery: **140 tests passed**
- Backend compilation: passed

Validated contracts:
- One `request_id` is preserved through Task API submit, status lookup, cancellation and terminal status.
- Cancellation reaches the execution layer and propagates toward the Provider Bridge.
- Duplicate cancellation signals are suppressed per active request.
- Provider Bridge cancellation targets the Desktop Bridge with the same `request_id`.
- Running request timeout becomes terminal `failed`, triggers one engine cancellation, cleans the task and does not report completion.
- Engine/provider failure paths remain terminal `failed`.
- Desktop bridge cancellation/timeout/disconnect paths remain fail-closed and do not produce false success.

The first CI attempt for the identity test failed because the test assumed an invalid `created → running` transition. The test was corrected to the actual lifecycle contract `created → queued`; the subsequent CI run passed with all 140 backend tests green.

Local Desktop validation after the Slice 9.4 backend changes:
- `flutter analyze`: `No issues found!`
- `flutter test`: **16/16 tests passed**

### Slice 9.3 — Bridge Lifecycle Hardening

- Lifecycle implementation commit: `faff53f2f07a1f6ec9dba5c36a790884aa72235b`
- Cancellation endpoint commit: `a906c9674facaa6231305d54a3404a47f935d4fe`
- Cancellation contract test commit: `6173051ee0213688fa13c2e728773cb71db44fd8`

### Slice 9.2 — Bridge Input / Contract Hardening

- Implementation commits: `134cea882f26fb9769418b391d9f216d1a0ef5e9`, `dc96bff40cc907807e56df31072a257ae4ca212f`, `42ad6cd040870827ea5143eda45d288de31386cc`, `7354d40b366616899866257a3a17de08289eed6e`

### Slice 9.1 — Task API Contract Hardening

- Implementation commit: `4a8706a6759d5f0fcc240d3b5d8ac3636fe69ef9`
- Test commit: `842744ffbd68495349f89c16562601b80540a36b`
- Local Desktop validation: `flutter analyze` passed; `flutter test` passed **6/6**.

## Phase 8 — Production Hardening

### CI Baseline
- Run ID: `34589824690`
- Commit: `17424828a6ae2907710a50564fd01b73a01025b5`
- Job: `backend (3.12)`
- Conclusion: `success`

### Provider Result Resilience
- Commit: `d8ccbd5ed0fe898b0efa8c1f222de51836f04822`
- Run ID: `34590225994`
- Conclusion: `success`

### RequestWorker → ExecutionEngine Failure Lifecycle
- Commit: `e50a7505083facb43afdc6994c437ceb0485e892`
- Run ID: `34590322670`
- Conclusion: `success`

### Execution Boundary / ActionExecutor Failure Injection
- Test commit: `a3e9e2ff4595c769f75cdc5a805ecc13aa87cbfa`
- CI Run ID: `34590739621`
- Conclusion: `success`

### Provider Action Validation E2E
- Test commit: `b51a0c3657b440eb2656fd78f6f0287cbba17133`
- CI Run ID: `34591178061`
- Conclusion: `success`

### Request Pending-Task Resource Limit
- Implementation commit: `73cf42e4125500429bc8b56955a981a86bfc0b89`
- Test commit: `a71730b6f78e303b187e1479655eaef8efbe45c6`
- CI Run ID: `34591506827`
- Conclusion: `success`

### Task API Queue Saturation
- Test commit: `04bd4c94a16d735c15ccff673af4b265cd424256`
- Fix commit: `719198b4d7faa831d5626e792cf9873ac84c8ed2`
- Validation CI Run ID: `34592053483`
- Conclusion: `success`

## Phase 7 — Request Lifecycle + Multi-Provider Regression

- Local backend validation: **25 tests passed**
- Phase 7 exit criteria: **met**



## Phase 13.4 — Bounded Replan Validation — Final Validation

Implementation:
- PR #91 — `feat: implement Phase 13.4 bounded replan validation`
- Merge commit: `0af19438c0ffcf03fa80f13acbd4a9f0cfc55bc6`
- Contract documentation was merged first in PR #90 at `0cc8763377dbf4b0829c268136db64398a211fba`.

Validated implementation:
- immutable `ReplanProposal` contract;
- deterministic `BoundedReplanValidator`;
- bounded replan attempt enforcement;
- bounded task-addition enforcement;
- `ProjectPlanRequest.max_tasks` enforcement;
- Mission/Project scope preservation;
- no mutation of the existing `ProjectPlan`;
- explicit task order/content preservation.

Local backend validation performed by the developer on `phase13-4-replan-validation`:
- focused replan tests: **8/8 passed**;
- planner regression set (`planner_contracts`, `planner_builder`, `planner_specification`, `planner_replan`): **29/29 passed**;
- full backend unittest discovery: **525 tests passed, 2 skipped**;
- activation command initially reported that `backend/.venv/bin/activate` did not exist, but the shell already had an active `.venv`; subsequent Python validation completed successfully;
- `git diff --check` produced no error output.

Status: **validated and merged**.

## Phase 19 — Batch 3: Mission / Project / ProjectPlan / TaskGraph Materialization — Final Validation

- PR #193 — `Phase 19 Batch 3: Mission / Project / ProjectPlan / TaskGraph Materialization`
- Validated PR head: `ecd538d0e3602a2c41456b1ea0153e23f6896a9c`
- Merge commit: `59fec06cbebdfed559d898588cbc0f0cf946edf3`
- Focused contract/composition validation: **38/38 PASS**
- Full backend unittest discovery: **981/981 PASS, 2 skipped**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**
- Python 3.14 emitted a non-fatal `ResourceWarning` for implicit `TemporaryDirectory` cleanup during the full suite; no tests failed.
- Status: **validated and merged**.


## Phase 19 — Batch 8: Verification / Diagnosis / Recovery / Replan Loop — Final Validation

- PR #198 — `Phase 19 Batch 8: Verification / Diagnosis / Recovery / Replan Loop`.
- Validated head: `ec414073a8e1ac4af08cd6481dfb01359ec1d887`.
- Merge commit: `c450aaeb969deca5a7727444eed52c6f8b23b546`.
- Focused validation: **69/69 PASS**.
- Full backend unittest discovery: **1021/1021 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- One non-fatal Python 3.14 `ResourceWarning` for implicit `TemporaryDirectory` cleanup occurred during the full suite.
- Batch 8 composes Verification → Diagnosis → bounded Recovery → Retry/Replan Integration without executing retry/replan or adding provider, Workspace, scheduler, persistence, or Action execution authority.
- Detailed history: `docs/history/PHASE19_BATCH8_VERIFICATION_DIAGNOSIS_RECOVERY_REPLAN_2026-09-22.md`.

Status: **PASS — Batch 8 validated locally and merged. Batch 9 is next.**


## Phase 19 — Batch 9: Local Intelligence Runtime — Final Validation

- PR #199 — `Phase 19 Batch 9: Local Intelligence Runtime`.
- Validated head: `1849278022c87fec27c7f58cf92eb5da00b6609d`.
- Merge commit: `d11fd0f51bf28ba9323bc85f5a19acdbec0a54ad`.
- Focused validation: **42/42 PASS**.
- Full backend unittest discovery: **1031/1031 PASS, 2 skipped**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- One non-fatal Python 3.14 `ResourceWarning` for implicit `TemporaryDirectory` cleanup occurred during the full suite.
- The local runtime is deterministic, bounded, provider/model-independent and side-effect free; it does not add Workspace, provider-routing, credential, scheduler, execution, persistence, verification, recovery, or replan authority.
- Detailed contract: `docs/backend/LOCAL_INTELLIGENCE_RUNTIME_CONTRACT.md`.

Status: **PASS — Batch 9 validated locally and merged. Batch 10 is next.**


## Phase 19 — Batch 10
- 4cfa94c0a2be7051a32cfc7aeaa813e3bb95b3df — merge Phase 19 Batch 10: Autonomous Product E2E Acceptance (PR #200).
- Composed User Intent → Local Intelligence → Mission/Project/ProjectPlan/TaskGraph → canonical Software Factory Mission/TaskGraph E2E → terminal Mission completion acceptance.
- Local validation: focused 19/19 passed; full backend 1033/1033 passed, 2 skipped; compileall and git diff-check passed.
- One non-fatal Python 3.14 ResourceWarning from implicit TemporaryDirectory cleanup.
