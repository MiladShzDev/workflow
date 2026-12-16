# Extension Contract — Batched Autonomous Project Orchestration on the Existing Architecture

## Status

**IMPLEMENTATION IN PROGRESS — PARTIAL — VALIDATION PENDING**

The provider-planning adapter accepts and validates structured `architecture_plan` data and requires structured `documentation_intent` entries bound to the canonical Phase/Batch/Task grouping and complete-file Task output path. The existing `ProjectControlPlaneMaterializer` persists/restores Documentation Intent and architecture-plan data through `ProjectManager`. The new `TaskOutputContractExecutor` adapter asks the selected content provider for a Task's content, binds that content to the admitted `TaskOutputContract`, and delegates mutation to the injected canonical `ActionExecutor` (which performs ActionValidator validation); it does not mutate Workspace directly. `GenericProjectExecutionComposition` now optionally wires this adapter into the existing `ProjectExecutionLoop` when both `content_provider` and canonical `action_executor` are supplied; it resolves the output contracts from the durable validated plan and fails closed if they are absent. A focused integration test now asserts the admitted README path receives provider content. The adapter also checks Task, operation, routing-result, and project identity before invoking the content provider or mutation boundary; conflicting prebound action names or paths are rejected before requesting provider content. Local test execution, checkpoint/resume acceptance, and real Desktop E2E remain open. No acceptance or closure is implied.

This contract defines the minimum architectural extension required to support large autonomous Projects that are planned into Phases/Batches/Tasks, intentionally stop after a completed Batch, and resume from the next durable Batch checkpoint.

It does **not** define a second orchestration architecture.

---

## 1. Purpose

The system MUST support this canonical product flow:

```
Ordinary Natural-Language Request
  → Generic Intent Resolution
  → PROJECT Admission
  → Provider-backed Project Planning
  → Documentation / Architecture / Technology Selection
  → Project Phase / Batch / Task Plan
  → Durable Project Materialization
  → Capability / Modality-aware Task Routing
  → Existing ProjectExecutionLoop
  → Canonical Semantic → ActionProtocol → ActionValidator → ActionExecutor
  → Workspace
  → Verification
  → Durable Batch Checkpoint
  → INTENTIONAL STOP
  → Explicit Next Execution / Resume
  → Next Batch
  → ...
  → Final Project Verification
```

The intentional stop after a completed Batch is a **successful durable checkpoint**, not a failure, cancellation, crash, or recovery condition.

---

## 2. Existing Authorities Remain the Authorities

The extension MUST reuse the existing authorities:

| Concern | Existing authority | Extension rule |
|---|---|---|
| Generic admission | Generic Intent / Semantic boundary | Extend; do not add domain recognizers |
| Project planning | Provider-backed planning | Extend structured plan output |
| Architecture | `ProjectArchitecturePlan` | Reuse and populate it |
| Phase/Batch/Task grouping | `ProjectExecutionModel` | Preserve provider-planned grouping |
| Dependencies | canonical `TaskGraph` | Remains sole dependency authority |
| Scheduling | existing deterministic scheduler | Reuse |
| Task routing | `ProjectTaskCapabilityRoutingBoundary` | Reuse |
| Project execution | `ProjectExecutionLoop` | Extend with bounded Batch scope |
| Durable progress | `ProjectExecutionState` / Store | Extend state semantics |
| Provider reasoning | Provider boundary | Providers never mutate Workspace |
| Semantic normalization | existing Semantic Layer | Remains before execution |
| Action execution | `ActionProtocol → ActionValidator → ActionExecutor` | Sole Workspace mutation authority |
| Verification | existing verification authority | Reuse |
| Recovery / replan | existing bounded recovery boundary | Reuse; must not become Batch control |
| Revision / resume | existing durable revision/resume authorities | Reuse |
| Artifact evidence | existing artifact/lifecycle evidence | Extend bindings only where necessary |

No new scheduler, executor, verifier, recovery engine, Workspace mutation engine, or second ProjectExecutionLoop may be introduced.

---

## 3. Product Semantics

### 3.1 Ordinary request

A request MAY be an ordinary natural-language request and MUST NOT require a `project:` or `mission:` prefix.

### 3.2 PROJECT classification

The existing generic intent boundary MUST classify the request as PROJECT before project planning/execution.

### 3.3 Autonomous planning

For an admitted PROJECT request, provider-backed planning MAY determine:

- project identity/name;
- project purpose and constraints;
- project documentation requirements;
- architecture;
- technology stack;
- project structure;
- phases;
- batches within phases;
- tasks within batches;
- task dependencies;
- required capabilities/modalities;
- verification expectations;
- task output contracts and target locations.

Provider reasoning is planning data only. Provider output is never directly executable and never directly mutates Workspace.

### 3.4 Batch checkpoint semantics

A Batch is an intentional execution boundary.

After every Task belonging to the current Batch has reached its required successful/verified state, the system MUST:

1. mark the Batch complete;
2. persist the durable execution checkpoint;
3. expose the completed Batch and next eligible Batch;
4. transition the Project into a durable paused/checkpoint state;
5. stop scheduling further Batches.

The system MUST NOT automatically continue into the next Batch as part of that execution invocation.

A Batch checkpoint MUST NOT be represented as Project completion.

---

## 4. Planning Contract Extension

The existing generic Project plan MUST be extended so that provider planning can express structured execution intent without creating a new planning architecture.

### 4.1 Architecture

The existing `ProjectArchitecturePlan` remains the canonical architecture representation.

Provider-backed planning MUST be able to populate, validate, and persist its existing concepts, including:

- technology selections;
- structure constraints;
- architecture rules;
- required phases;
- required capabilities;
- verification expectations.

A free-form `architecture_intent` list alone is insufficient for the final materialized architecture contract.

### 4.2 Documentation

The Project plan MUST contain a structured documentation intent sufficient to determine which project documentation is required and where it belongs.

At minimum the documentation intent MUST be able to identify:

- documentation artifact/path;
- purpose;
- owning phase/batch/task;
- expected content responsibility;
- verification expectation.

Documentation remains Project content. It is not a new documentation execution engine.

### 4.3 Phase / Batch / Task

The provider plan MUST preserve:

- deterministic Phase identity and order;
- deterministic Batch identity and order within Phase;
- Task identity;
- TaskGraph dependency identity;
- exact Task-to-Batch assignment.

A later application boundary MUST NOT flatten provider-planned Batches into one-task Batches or otherwise replace their grouping.

The materialized `ProjectExecutionModel` MUST preserve the validated Phase/Batch structure.

---

## 5. Task Output Contract

Each executable Task that produces project content MUST have a durable output contract.

The output contract is planning metadata. It is not a Workspace mutation authority.

### 5.1 Required concepts

A Task output contract MUST identify:

- `task_id`;
- project/workspace identity;
- output mode;
- target relative path;
- optional target section;
- optional target symbol;
- expected artifact/file kind;
- ownership/binding identity;
- verification expectation.

### 5.2 Output modes

The contract MUST support at least:

- `CREATE_FILE` — create a complete new file;
- `REPLACE_FILE` — replace the planned complete file;
- `UPDATE_FILE` — update an existing file;
- `UPDATE_SECTION` — produce content for a defined section;
- `UPDATE_SYMBOL` — produce content for a defined symbol/class/function/widget or equivalent code unit.

The exact mutation operation remains the responsibility of canonical Action construction and validation.

### 5.3 Assembly

A provider MAY return:

- a complete file;
- a file fragment;
- a section;
- a symbol/class/function/widget implementation;
- documentation content.

The orchestration layer MUST associate the result with the Task output contract and convert it into canonical executable actions.

Providers MUST NOT choose filesystem APIs, write files, or bypass Action validation.

### 5.4 Binding invariant

No provider response may become a Workspace mutation without:

```
Provider Result
  → Semantic / canonical output normalization
  → Task Output Contract binding
  → ActionRequest
  → ActionValidator
  → ActionExecutor
  → Workspace
```

---

## 6. Production Composition Contract

The production path MUST use the durable materialized Project as the source of truth.

The required composition is:

```
Generic Provider Project Plan
  → validated ProjectExecutionModel
  → durable Project / Mission / TaskGraph / Phase / Batch state
  → existing GenericProjectExecutionComposition
  → existing ProjectExecutionLoop
```

Any application boundary that reconstructs an execution model from the plan MUST preserve the canonical provider-planned Phase/Batch identity.

It MUST NOT silently create a replacement grouping model.

The execution model used for a run MUST be identity-compatible with:

- project;
- workspace;
- plan;
- TaskGraph;
- phase;
- batch;
- task coverage.

---

## 7. Batch-Scoped Execution Extension

The existing `ProjectExecutionLoop` MUST be extended rather than replaced.

### 7.1 New execution capability

The loop MUST support a bounded invocation equivalent to:

```
run_current_batch(project_id)
```

or an equivalent existing-boundary API.

This operation MUST:

1. load the durable ProjectExecutionState;
2. resolve the current Batch from the canonical ProjectExecutionModel;
3. schedule only tasks belonging to that Batch;
4. preserve canonical TaskGraph dependency semantics;
5. route each eligible Task through the existing routing boundary;
6. execute through the existing canonical execution path;
7. verify each successful Task;
8. stop when the current Batch is complete;
9. persist the Batch checkpoint;
10. return a durable checkpoint outcome.

It MUST NOT execute tasks from later Batches.

### 7.2 Batch dependency invariant

The existing ProjectExecutionModel validation MUST continue to enforce:

```
Task in Batch N
  may depend on:
    - earlier Batch
    - same Batch
  MUST NOT depend on:
    - later Batch
```

A Batch cannot be declared executable if its prerequisite work is not durably complete.

### 7.3 Within-Batch dependencies

Tasks within a Batch remain governed by the canonical TaskGraph.

The Batch boundary does not introduce a second dependency graph.

### 7.4 Failure inside a Batch

A Task failure or blocked verification follows the existing bounded recovery/replan contract.

If the Batch cannot reach its successful checkpoint:

- the Batch MUST NOT be marked completed;
- the Project MUST NOT advance to the next Batch;
- existing recovery/replan semantics remain authoritative;
- no new Batch-specific recovery engine may be introduced.

---

## 8. Durable Batch Checkpoint Contract

The existing `ProjectExecutionState` MUST be extended to distinguish:

1. Task progress;
2. Batch checkpoint;
3. Project completion.

### 8.1 Required project-level states

The existing state vocabulary MUST be extended only as necessary to express the new semantic distinction.

At minimum the durable state MUST be able to represent:

- `INITIALIZED`;
- `RUNNING`;
- `PAUSED_AT_BATCH_CHECKPOINT`;
- `COMPLETED`;
- `FAILED`;
- `BLOCKED`.

If compatibility requires retaining the existing `PAUSED` value, it MUST carry an explicit durable checkpoint reason/type so that ordinary task pause and intentional Batch checkpoint cannot be confused.

### 8.2 Checkpoint data

The durable state MUST identify:

- project identity;
- workspace identity;
- plan identity;
- current phase;
- completed batch;
- next eligible batch, when one exists;
- per-task terminal/verification state;
- execution/recovery counters;
- checkpoint reason;
- verification state;
- state schema version.

### 8.3 Completion invariant

```
Batch completed
  ≠
Project completed
```

The Project MAY be `COMPLETED` only when all planned Tasks/Batches have completed and the existing final verification contract is satisfied.

### 8.4 Intentional stop invariant

A successful Batch checkpoint MUST be:

- durable;
- resumable;
- idempotent;
- observable;
- non-error;
- non-retry;
- non-replan.

The system MUST NOT interpret the intentional stop as a failure or automatically retry it.

---

## 9. Explicit Resume / Next Batch Contract

A subsequent explicit execution request MUST resume from durable state.

The resume path MUST:

1. load ProjectExecutionState;
2. validate state/model identity;
3. identify the next eligible Batch;
4. skip already completed/verified Batches;
5. preserve existing Task execution evidence;
6. route only eligible Tasks;
7. execute only the selected next Batch;
8. stop again at the next successful Batch checkpoint.

If no Batch remains, the existing Project completion/verification path is used.

Resume MUST NOT create:

- a second ProjectExecutionLoop;
- a second TaskGraph;
- duplicate Tasks;
- duplicate execution state;
- duplicate Workspace mutation.

Crash recovery and ordinary Batch resume remain distinct semantics:

```
Crash / uncertain effect
  → existing reconciliation/effect classification
  → existing recovery/resume authority

Successful Batch checkpoint
  → explicit next Batch invocation
  → existing ProjectExecutionLoop
```

---

## 10. Routing and Provider Utilization

The existing `ProjectTaskCapabilityRoutingBoundary` remains the provider-selection authority.

For every executable Task, routing MUST consider the already-established capability/modality and provider availability contracts.

The routing result MUST remain auditable through durable execution evidence.

The Batch extension MUST NOT introduce provider selection logic.

### Concurrency

The current state contract supports one active Task and the existing execution loop currently requires `max_parallelism == 1`.

Therefore this contract does **not** require multi-provider parallel execution.

If future work introduces bounded parallelism, it MUST first extend the existing execution-state and scheduler contracts consistently; it MUST NOT be implemented by adding an independent parallel executor.

---

## 11. Workspace and Artifact Contract

All generated project files MUST become visible in the real Project Workspace through the existing canonical mutation path.

The required authority chain remains:

```
Provider
  → reasoning/content
  → canonical semantic/output binding
  → ActionProtocol
  → ActionValidator
  → ActionExecutor
  → Workspace
```

The extension MUST NOT permit:

- provider filesystem access;
- provider direct file writes;
- direct Workspace mutation from routing;
- direct Workspace mutation from scheduler;
- direct Workspace mutation from ProjectExecutionLoop;
- a second artifact writer.

Existing artifact metadata/evidence MUST remain associated with:

- project;
- workspace;
- task/operation where available;
- relative path;
- verification/evidence identity.

---

## 12. Verification Contract

Batch completion requires successful Task-level verification according to the existing verification authority.

Batch-level checkpointing MUST record enough evidence to prove:

- all Tasks in the Batch reached required terminal success;
- generated artifacts exist where expected;
- expected output bindings were satisfied;
- no later Batch was executed;
- the checkpoint was durably persisted.

Final Project completion remains subject to the existing Project verification contract.

No Batch-specific verifier may be introduced.

---

## 13. Exactly-Once / Idempotency Contract

Re-executing an already checkpointed Batch MUST NOT execute its completed Tasks again.

The implementation MUST use the existing durable state and operation/effect evidence.

For a completed Task:

```
Task already verified
  → do not invoke provider/executor again
```

For uncertain execution effects, existing Phase 23 crash-recovery/effect-classification semantics remain authoritative.

No new exactly-once engine is permitted.

---

## 14. Large-Project / 10,000+ Task Contract

The architecture MUST support Projects whose TaskGraph is too large to execute in one invocation.

The system therefore treats a Batch as the bounded execution unit while preserving the full Project plan durably.

Planning MAY create the complete Project plan up front.

Execution MUST materialize and execute only the current Batch's eligible work.

The system MUST NOT require:

- all 10,000+ Tasks to execute in one process;
- one provider invocation for the whole Project;
- one in-memory execution transaction for the whole Project;
- automatic traversal of all future Batches after a successful checkpoint.

The full plan remains durable control-plane data; Workspace mutation remains bounded to the current Batch execution.

---

## 15. Observability / Evidence Contract

Every Batch execution MUST emit enough durable evidence to reconstruct:

- project/plan identity;
- phase/batch identity;
- task identity;
- routing/provider assignment;
- execution operation identity;
- output binding identity;
- generated artifact path(s);
- verification result;
- checkpoint state;
- next eligible Batch.

Evidence MUST be sufficient to distinguish:

- successful Batch checkpoint;
- failure;
- blocked state;
- crash recovery;
- final Project completion.

Provider raw content MUST NOT be written into diagnostic logs where the existing diagnostics contract forbids it.

---

## 16. Fail-Closed Rules

The extension MUST fail closed when:

- Project/Workspace/Plan identities mismatch;
- Phase/Batch/Task identity is inconsistent;
- a Task has no valid output contract when one is required;
- a Task targets an invalid/non-contained path;
- a Task depends on a later Batch;
- the durable checkpoint is malformed or incompatible;
- routing is unavailable/non-routable;
- execution enters an invalid canonical state;
- verification cannot establish required success;
- a provider result cannot be safely bound to the planned output;
- the application layer attempts to replace the canonical materialized ProjectExecutionModel.

Fail-closed behavior MUST use existing failure/recovery authorities where applicable.

---

## 17. Explicit Non-Goals

This extension MUST NOT introduce:

- a second Project architecture;
- a second ProjectExecutionLoop;
- a second scheduler;
- a second Task executor;
- a second provider-selection engine;
- a second Workspace mutation authority;
- a second verification engine;
- a second recovery/reconciliation engine;
- a provider-owned filesystem writer;
- a new workflow DSL;
- automatic execution of every future Batch;
- automatic resume after a successful Batch checkpoint;
- autonomous unbounded loops;
- a domain-specific PROJECT recognizer.

---

## 18. Minimum Implementation Surface

The implementation MUST prefer modification of existing boundaries.

Expected change areas are:

1. **Provider Project Planning**
   - structured architecture/documentation planning;
   - Phase/Batch/Task preservation;
   - Task output contracts.

2. **Project Execution Model**
   - preserve and validate output bindings;
   - preserve provider-planned Batch identity.

3. **Project Execution State**
   - durable Batch checkpoint semantics;
   - explicit checkpoint reason/next Batch;
   - compatibility with existing resume/recovery.

4. **Project Execution Loop**
   - bounded current-Batch execution;
   - intentional successful stop;
   - no later-Batch scheduling.

5. **Generic Project Execution Composition**
   - consume the durable materialized execution model;
   - stop reconstructing/flattening provider-planned Batches.

6. **Canonical output-to-action binding**
   - bind provider/task results to planned target file/section/symbol;
   - continue through ActionProtocol → ActionValidator → ActionExecutor.

7. **Tests / acceptance evidence**
   - contract tests;
   - regression tests;
   - local developer-machine E2E.

No new architectural authority should be created in any of these areas.

---

## 19. Acceptance Criteria

The extension is accepted only when all of the following are demonstrated.

### AC-1 — Generic PROJECT admission

An ordinary natural-language request is classified as PROJECT without a domain-specific prefix.

### AC-2 — Autonomous plan

The provider-backed plan contains structured documentation, architecture/technology, phases, batches, tasks, dependencies, capabilities/modalities, verification expectations, and output bindings.

### AC-3 — Durable materialization

The complete Project control plane is persisted with stable Project/Plan/TaskGraph/Phase/Batch identities.

### AC-4 — Batch preservation

The execution model used by production preserves the planned Phase/Batch grouping exactly.

### AC-5 — Output binding

A Task can produce a complete file or a bounded fragment/section/symbol and the result is mapped to the planned target.

### AC-6 — Canonical execution

All executable work enters the existing ProjectExecutionLoop.

### AC-7 — Canonical mutation

All Workspace mutation enters ActionProtocol → ActionValidator → ActionExecutor.

### AC-8 — Routing

Each executable Task receives auditable provider assignment through the existing routing boundary.

### AC-9 — Intentional Batch stop

After the current Batch is successfully completed and verified, execution stops intentionally and durably.

### AC-10 — No false completion

The Project is not marked COMPLETED merely because one Batch completed.

### AC-11 — Resume next Batch

An explicit subsequent execution resumes from the next eligible Batch without replaying completed work.

### AC-12 — Crash/recovery compatibility

Existing crash/effect/recovery semantics remain intact and are not replaced by Batch logic.

### AC-13 — Final Project completion

Only the existing full-project completion and verification path may mark the Project COMPLETED.

### AC-14 — Large-project boundedness

A Project with many thousands of Tasks can be planned durably and executed Batch-by-Batch without requiring one invocation to traverse the entire graph.

### AC-15 — Provider isolation

No provider directly mutates Workspace.

### AC-16 — Domain independence

The same path works for unrelated Project domains without hard-coded domain admission.

### AC-17 — No duplicate authority

Architecture review and tests demonstrate that no second scheduler, executor, verifier, recovery engine, routing authority, or Workspace mutation authority exists.

---

## 20. Required Test Matrix

At minimum, implementation must add or extend tests for:

1. structured architecture plan materialization;
2. documentation plan materialization;
3. Phase/Batch/Task identity preservation;
4. Task output contract validation;
5. whole-file output binding;
6. section/symbol output binding;
7. invalid output target rejection;
8. cross-Batch dependency rejection;
9. current-Batch-only scheduler execution;
10. successful Batch checkpoint;
11. Batch checkpoint is not Project completion;
12. explicit resume starts next Batch;
13. completed Batch is not replayed;
14. failure inside Batch does not advance checkpoint;
15. existing bounded retry/recovery compatibility;
16. existing crash/effect classification compatibility;
17. provider isolation;
18. canonical Action execution path;
19. final Project completion only after all Batches;
20. generic unrelated-domain regression;
21. real Desktop E2E on developer machine.

---

## 21. Architectural Invariant

The decisive invariant is:

> **This feature extends the existing Project planning, ProjectExecutionModel, TaskGraph, routing, ProjectExecutionState, ProjectExecutionLoop, canonical Action execution, verification, recovery and resume authorities. It does not create a second architecture for autonomous project execution.**

The Batch is a **bounded checkpointing semantic added to the existing execution model**, not a new execution engine.

The Task Output Contract is a **binding contract between planned work and canonical Action execution**, not a new mutation authority.

The Architecture/Documentation planning data is an **extension of the existing Project plan and ProjectArchitecturePlan**, not a second planning system.

The explicit next-Batch invocation is a **resume mode of the existing ProjectExecutionLoop**, not a new scheduler.

---

## 22. Closure Condition

This contract is considered implemented only when the real production path demonstrates:

```
Natural Language
→ PROJECT
→ Structured Project Plan
→ Architecture + Documentation + Technology
→ Phase / Batch / TaskGraph
→ Durable Materialization
→ Batch 1 Execution
→ Canonical Workspace Mutation
→ Verification
→ Durable Batch 1 Checkpoint
→ Intentional Stop
→ Explicit Resume
→ Batch 2 Execution
→ ...
→ Final Batch
→ Existing Final Project Verification
→ COMPLETED
```

with durable evidence proving that all mutation and execution authorities remained the existing canonical authorities.
