# Phase 13 Slice 13.6 — Semantic Planner Contract

## Status

Proposed contract slice. This document defines the provider-independent orchestration contract for a future semantic planner implementation. It does not implement NLP/LLM calls, provider routing, execution, scheduling, verification, recovery, persistence, or Workspace mutation.

## Objective

Define the smallest bounded boundary that converts validated Mission/Project planning inputs into an explicit `SemanticPlannerProposal`, while preserving the existing deterministic downstream pipeline.

Canonical flow:

```text
validated Mission / ProjectPlanRequest
        ↓
SemanticPlanner
        ↓
SemanticPlannerProposal (untrusted)
        ↓
SemanticPlannerProposalValidator
        ↓
MissionPlanSpecificationCompiler
        ↓
ProjectPlanBuilder
        ↓
ProjectPlan / TaskGraph
```

For replanning, a future semantic replanner must produce an explicit `ReplanProposal` and remain subject to `BoundedReplanValidator`.

## Contract Components

### SemanticPlanner

A provider-independent orchestration interface whose input is already validated structured planning state and whose output is an immutable `SemanticPlannerProposal`.

The interface is an orchestration boundary, not an execution authority.

Conceptual API:

```python
SemanticPlanner.plan(
    *,
    request: ProjectPlanRequest,
) -> SemanticPlannerProposal
```

The concrete implementation may later use an explicitly selected reasoning/provider adapter, but this contract must not hard-code a vendor, model, WebView, credential mechanism, or transport.

## Input Scope

The planner receives only the information required to construct a bounded project plan:

- validated `ProjectPlanRequest`;
- Mission identity, objective and acceptance criteria through `request.mission`;
- Project identity and workspace identity through `request.project`;
- bounded architecture rules;
- task/dependency/parallelism budgets;
- bounded replan policy data when relevant to a future replan operation.

The planner must not receive raw credential values, secret material, arbitrary filesystem contents, unrestricted process state, or mutable execution authority.

## Output Scope

The planner returns `SemanticPlannerProposal`.

The proposal must:

- preserve Mission/Project identity;
- contain explicit ordered `PlannedTaskSpec` values;
- preserve task acceptance criteria;
- preserve explicit dependency IDs;
- remain within the request task budget;
- carry architecture-rule scope only within the request contract;
- contain no executable Action, shell command, process instruction, credential, secret, execution result, or Workspace mutation instruction.

The proposal remains untrusted until validated by `SemanticPlannerProposalValidator`.

## Determinism and Resource Rules

The contract itself must be deterministic and bounded.

The semantic planner boundary must:

- produce exactly one bounded proposal or a documented failure;
- never return partial task sets;
- never bypass proposal validation;
- never mutate Mission, Project, ProjectPlanRequest or Workspace;
- never mutate existing TaskGraph state;
- never generate an unbounded number of tasks;
- respect `request.max_tasks`;
- preserve explicit dependency semantics;
- fail closed on malformed or over-budget output.

If a concrete provider/model implementation is introduced later, provider calls must occur behind a separately defined adapter/selection contract and must not weaken these guarantees.

## Trust Boundary

Provider/model output is untrusted.

Therefore:

```text
Provider / model output
        ↓
structured SemanticPlannerProposal
        ↓
SemanticPlannerProposalValidator
        ↓
MissionPlanSpecificationCompiler
        ↓
ProjectPlanBuilder / TaskGraph
```

No raw provider/model response may reach `ProjectPlanBuilder`, Scheduler, ExecutionEngine, ActionExecutor or Workspace.

## Failure Semantics

The planner must fail closed when:

- the input request is invalid;
- proposal scope does not match the request;
- task budget is exceeded;
- task IDs are duplicated;
- task specifications are malformed;
- architecture-rule scope is invalid;
- a concrete provider/model cannot produce a valid structured proposal.

A failed planning operation must not mutate an existing plan or TaskGraph.

## Replanning Relationship

This slice does not introduce an autonomous replan loop.

A future semantic replanner must:

1. receive an explicitly bounded replanning context;
2. produce a complete explicit `ReplanProposal`;
3. pass it through `BoundedReplanValidator`;
4. materialize only through `ProjectPlanBuilder`.

Attempt and task-addition budgets remain owned by `ReplanPolicy` and `BoundedReplanValidator`.

## Architectural Non-Goals

- NLP/LLM implementation;
- provider discovery or routing;
- WebView interaction or credential handling;
- scheduling;
- task execution;
- ActionProtocol / ActionValidator / ActionExecutor;
- Workspace/filesystem mutation;
- process execution;
- verification;
- recovery;
- autonomous retry loops;
- persistence or memory mutation;
- autonomous replan decisions.

## Acceptance Criteria

- [ ] provider-independent `SemanticPlanner` contract is explicit;
- [ ] input is a validated `ProjectPlanRequest`;
- [ ] output is `SemanticPlannerProposal`;
- [ ] output is explicitly untrusted;
- [ ] proposal validation remains mandatory;
- [ ] downstream compiler and ProjectPlanBuilder remain authoritative;
- [ ] task/dependency/resource budgets remain bounded;
- [ ] no Workspace or execution side effects occur at this boundary;
- [ ] no credential/secret values cross the contract;
- [ ] malformed provider/model output fails closed;
- [ ] focused contract tests cover valid, malformed and over-budget planner outputs;
- [ ] full backend regression passes;
- [ ] validation evidence is recorded after implementation.

## Rationale

Phase 13.1 established bounded planner requests and ProjectPlan/TaskGraph contracts. Phase 13.2 established canonical materialization. Phase 13.3 established deterministic specification compilation. Phase 13.4 established bounded replan validation. Phase 13.5 established the explicit untrusted semantic-planner proposal boundary.

The remaining architectural gap before any real semantic planning implementation is the planner orchestration contract itself: what validated structured input it may consume, what bounded proposal it must return, and where provider/model-specific behavior must terminate.

This slice therefore defines the interface before implementing intelligence. A later slice may add a concrete semantic planner/provider adapter only after this boundary is validated.
