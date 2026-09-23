# Phase 21 — Autonomous Project Execution & Product Construction

## Status

**ACTIVE — Batch 21.1 through Batch 21.5 completed; Batch 21.6 next**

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

**COMPLETED — locally validated on implementation head `324f0e666d63a5abd62827b6befe9a7eef572ba8`; PR #213 pending merge.**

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

### 21.7 Capability-based Task Routing

Routing must occur per Task, using task requirements plus available provider intelligence/capabilities.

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
4. bind to executable operation;
5. execute through canonical authority;
6. verify;
7. persist outcome;
8. release dependent tasks;
9. recover/replan within bounded policy when required;
10. terminate only on verified project completion or explicit terminal failure/blocked state.

Cancellation, timeout, duplicate execution and orphan-task behavior must be explicit.

## Non-goals

Phase 21 does not:
- replace the existing ActionProtocol / Validator / Executor;
- move Workspace authority to providers;
- introduce arbitrary shell execution;
- replace TaskGraph with an unbounded workflow DSL;
- require a specific external LLM;
- turn Computer Use into the universal execution primitive;
- redesign the Flutter UI as part of the runtime implementation.

## Batch plan

1. **Batch 21.1 — Project Mission Initialization — COMPLETED**
2. **Batch 21.2 — Project Workspace Contract & Lifecycle — COMPLETED**
3. **Batch 21.3 — Architecture / Technology Plan Contract — COMPLETED**
4. **Batch 21.4 — Phase / Batch / Task execution model — COMPLETED**
5. **Batch 21.5 — Persistent Project Execution State — NEXT**
6. **Batch 21.6 — Task → Executable Operation Binding**
7. **Batch 21.7 — Capability / Modality Task Routing**
8. **Batch 21.8 — Project Execution Loop**
9. **Batch 21.9 — Verification / Recovery / Replan Integration**
10. **Batch 21.10 — Real Product Construction Acceptance**

## Phase 21 exit criteria

Phase 21 closes only when a supported project-construction request can:

- create and own a dedicated project workspace;
- materialize validated architecture/technology decisions;
- create ordered Phase / Batch / Task execution state;
- route tasks by capability;
- execute supported tasks through typed executable operations;
- use Computer Use where the task requires UI interaction;
- verify each completed unit;
- persist progress and recover/replan within bounded policy;
- resume without losing project execution state;
- reach a verified terminal project result through the real application path.

Phase 22 should then be used for **Full Product Acceptance**, not presentation-only work. Presentation/UI work should follow runtime acceptance rather than precede it.
