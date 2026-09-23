# Phase 21 — Autonomous Project Execution & Product Construction

## Status

**CLOSED — Phase 21.1 through Batch 21.10 completed and merged; Phase 21 closure recorded after PR #218 merge `cb2d20e9ece46d278c697199bd459385db7118c5`.**

Phase 20 remains the active validation phase. Phase 21 is established as the next implementation phase because Batch 2 Slice 2.3 exposed an architectural integration gap: the existing Mission / Project / ProjectPlan / TaskGraph reaches the Software Factory boundary, but project tasks are not yet bound to deterministic executable operations and a first-class project execution state.

Phase 21 is not a rebuild of Phase 19. It composes and extends the existing Mission, Project, TaskGraph, Scheduler, Router, Provider Intelligence, Project Lifecycle, ActionProtocol, ActionValidator, ActionExecutor, Workspace, Verification, Recovery and Computer Use boundaries.

## Product objective

A supported project-construction request must be able to progress through:

```text
User Request
  ↓
Intent Intake
  ↓
Mission Analysis / Project Initialization
  ↓
Project Workspace
  ↓
Architecture + Technology Plan
  ↓
Project Phases / Batches / TaskGraph
  ↓
Persistent Project Execution State
  ↓
Task Scheduler
  ↓
Task Capability / Modality Routing
  ↓
Local Intelligence / External Provider
  ↓
Task → Executable Operation
  ↓
Semantic Layer
  ↓
ActionProtocol
  ↓
ActionValidator
  ↓
ActionExecutor
  ↓
Project Workspace
  ↓
Verification / Computer Use
  ↓
State Update
  ↓
Next eligible task
  ↓
Bounded Recovery / Replan when required
  ↓
Verified Project Completion
```

The provider remains a reasoning/planning/coding capability. It does not receive direct Workspace mutation authority.

## Architectural gaps to implement

### 21.1 Project Mission Initialization

Extend the existing Intent Intake → Mission / Project materialization seam so an admitted project request initializes a durable project execution context without bypassing existing contracts.

Acceptance:
- project identity is stable;
- mission/project identity remains consistent;
- bootstrap metadata is created through the existing ProjectBootstrapIntegrator / ProjectManager boundaries;
- unsupported project requests fail closed.

### 21.2 First-class Project Workspace

Promote project workspace from the current single-current-workspace model into an explicit project-scoped lifecycle.

The workspace contract must carry at least:
- project identity;
- workspace identity/path;
- lifecycle ownership;
- containment/security boundary;
- project metadata location;
- architecture/planning/rules/state locations.

Implemented contract: `docs/backend/PROJECT_WORKSPACE_CONTRACT.md`.

Acceptance:
- a project gets a dedicated workspace;
- workspace creation is deterministic and idempotent for matching identity, with collisions rejected;
- path traversal, symlink escape and out-of-bound paths remain rejected;
- project workspace identity is persisted and validated;
- dedicated project workspace state is independent from the legacy current workspace.

Status: **COMPLETED — Batch 21.2 validated locally and merged via PR #210.**

### 21.3 Architecture & Technology Planning

Introduce a bounded project architecture/technology planning contract above ProjectPlanBuilder.

The planner may consume replaceable Intelligence output, but the materialized architecture plan must be deterministic, validated and bounded before execution.

Minimum information:
- framework/technology selection;
- project structure constraints;
- architecture rules;
- required project phases;
- required execution capabilities/modalities;
- verification expectations.

The planner must not execute Actions or mutate Workspace.

Status: **COMPLETED — Batch 21.3 validated locally and squash-merged via PR #211 at `d8002d1afdb712b3a23c89b17c2b79dee6713819`.**

Implemented contract: `docs/backend/PROJECT_ARCHITECTURE_PLAN_CONTRACT.md`.

### 21.4 Project Phase / Batch / Task model

Extend the existing TaskGraph with explicit project execution grouping.

Required semantics:
- Phase: coarse project milestone;
- Batch: bounded ordered execution slice inside a Phase;
- Task: independently executable/verifiable unit;
- dependencies remain canonical at TaskGraph level;
- phase/batch ordering cannot contradict task dependencies.

This is project-domain terminology and must remain distinct from MYAGENT development phases and implementation batches.

Status: **COMPLETED — Batch 21.4 validated locally and squash-merged via PR #212 at `0ff315eef5cccc0c0a49c9e881ea6c9aa72d5d09`.**

Implemented contract: `docs/backend/PROJECT_EXECUTION_MODEL_CONTRACT.md`.

Validation history: `docs/history/PHASE21_BATCH21_4_PROJECT_PHASE_BATCH_TASK_MODEL_2026-09-23.md`.

### 21.5 Persistent Project Execution State

**COMPLETED — validated locally on implementation head `324f0e666d63a5abd62827b6befe9a7eef572ba8`; PR #213 squash-merged to `main` at `d1643a4fae80bead26e535dc6df40420993772d6`.**

Implemented a durable, bounded project execution state above lifecycle checkpointing.

The state represents:
- current phase;
- current batch;
- task status;
- completed/failed/blocked task state;
- active task;
- verification result/status;
- bounded recovery/replan counters;
- terminal project state.

Persistence is atomic under `.myagent/state/project-execution-state.json` with schema, identity, containment and symlink validation.

The existing ProjectLifecycleCheckpointStore remains a lifecycle resume/checkpoint mechanism; it is not replaced or overloaded into the full project state model.

Contract: `docs/backend/PROJECT_EXECUTION_STATE_CONTRACT.md`.
Validation history: `docs/history/PHASE21_BATCH21_5_PERSISTENT_PROJECT_EXECUTION_STATE_2026-09-23.md`.

### 21.6 Task → Executable Operation Binding

This is the primary gap demonstrated by Phase 20 Batch 2 Slice 2.3.

Each supported project Task must resolve to a typed executable operation before entering execution.

Examples include:
- project bootstrap/create;
- project verification;
- IDE open;
- application run;
- test/verification;
- file/code mutation through canonical Action execution;
- Computer Use for UI-only verification/interactions.

The binding must be deterministic for supported task types, fail closed for unsupported types, and must not rely on provider text such as “please run this locally” as the execution primitive.

All filesystem/process/IDE mutations continue through canonical ActionProtocol → ActionValidator → ActionExecutor and existing project lifecycle/computer-use boundaries.

Status: **COMPLETED — Batch 21.6 validated locally and squash-merged via PR #214 at `8bea74b540737a33791d3c7a039a676bda816c44`.**

Implemented contract: `docs/backend/PROJECT_EXECUTABLE_OPERATION_BINDING_CONTRACT.md`.

Validation history: `docs/history/PHASE21_BATCH21_6_TASK_EXECUTABLE_OPERATION_BINDING_2026-09-23.md`.

### 21.7 Capability-based Task Routing

Routing must occur per Task, using task requirements plus available provider intelligence/capabilities.

Status: **COMPLETED — Batch 21.7 validated locally and squash-merged via PR #215.**

Implemented contract: `docs/backend/PROJECT_TASK_CAPABILITY_ROUTING_CONTRACT.md`.

Validation history: `docs/history/PHASE21_BATCH21_7_CAPABILITY_TASK_ROUTING_2026-09-23.md`.

A project must not be hard-bound to one provider.

Routing inputs may include:
- task type;
- coding/reasoning/research capability;
- complexity;
- modality;
- provider health;
- quota/rate limits;
- evidence/history.

The selected provider remains an intelligence source; executable local operations remain under MYAGENT authority.

### 21.8 Project Execution Loop

Compose Scheduler + Router + executable-operation binding + execution + verification + state persistence into a bounded loop:

1. select eligible task;
2. resolve capability/modality;
3. obtain required intelligence;
4. execute the task through an injected execution boundary;
5. verify the task through an injected verification boundary;
6. persist task/project execution state after each terminal transition;
7. continue only while the deterministic scheduler has eligible work;
8. fail closed on routing, execution or verification failure/blocking.

The loop is orchestration-only: provider execution, Action execution, Workspace mutation and verification implementations remain injected behind explicit contracts. Until ProjectExecutionState supports multiple active tasks, the loop requires canonical TaskGraph `max_parallelism=1`.

Status: **COMPLETED — Batch 21.8 validated locally and squash-merged via PR #216 at `21f535d89f799a88761ec561fe8405509c86bfc1`.**

Implemented contract: `docs/backend/PROJECT_EXECUTION_LOOP_CONTRACT.md`.

Validation history: `docs/history/PHASE21_BATCH21_8_PROJECT_EXECUTION_LOOP_2026-09-23.md`.

### 21.9 Verification / Recovery / Replan Integration

Integrate the existing Verification → Diagnosis → bounded Recovery/Replan contracts into the project execution loop.

Required semantics:
- execution failures and verification failures enter the existing recovery decision boundary;
- retry re-enters the same Task execution boundary only while the existing RecoveryPolicy budget allows;
- recovery/retry and replan counters persist in ProjectExecutionState;
- recovery-budget exhaustion may emit the existing immutable `TaskReplanRequest` through `RecoveryIntegrationBoundary`;
- this batch does not execute planner replan or mutate the TaskGraph locally;
- terminal blocked/failed outcomes stop downstream scheduler work;
- successful recovery remains a verified terminal task result.

Status: **COMPLETED — Batch 21.9 validated locally on implementation head `8c42e4726165bcc55d12ae920c9274164b80b5de`; PR #217 squash-merged to `main` at `f376d0108612d03b66f16044d394f964ef287d7a`.**

Implemented contract: `docs/backend/PROJECT_EXECUTION_LOOP_CONTRACT.md`.

Validation history: `docs/history/PHASE21_BATCH21_9_VERIFICATION_RECOVERY_REPLAN_2026-09-23.md`.

### 21.10 Real Product Construction Acceptance

Status: **COMPLETED — validated on implementation head `8de72cbc5e7cd1951cb66aaef75f30a0398effa9`; PR #218 merged to `main` at `cb2d20e9ece46d278c697199bd459385db7118c5`.**

Acceptance evidence:
- real supported project-construction operation executes through canonical `ProjectExecutionLoop`;
- canonical `WriteFileAction` + `FileSystemManager` mutate a temporary project workspace;
- verification reads the actual workspace artifact and produces `VerificationEvidence`;
- persisted `ProjectExecutionState` reaches `COMPLETED + VERIFIED`;
- task/project/plan/workspace identities remain consistent;
- provider selection is deterministic/test-controlled and provider text is never executed;
- no new scheduler, retry, provider router, Workspace mutator, Action authority or planner was introduced.

Validation history: `docs/history/PHASE21_BATCH21_10_REAL_PRODUCT_CONSTRUCTION_ACCEPTANCE_2026-09-23.md`.

Local validation:
- **45/45 tests PASS**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**

Next milestone: **Phase 22 planning / next bounded architectural gap after Batch 21.10 merge closure.**
