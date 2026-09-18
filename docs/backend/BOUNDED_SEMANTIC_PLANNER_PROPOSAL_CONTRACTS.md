# Phase 13 Slice 13.5 — Bounded Semantic Planner Proposal Contract

## Status

Proposed contract slice. This document defines the bounded boundary between validated Mission/Project intent and a future semantic planner output. It does not implement NLP/LLM planning or any execution behavior.

## Objective

Create an explicit, immutable, provider-independent proposal contract that a future semantic planner can populate from validated mission/project intent, while keeping all downstream canonical validation and materialization deterministic.

Canonical flow:

```
validated Mission / ProjectPlanRequest
        ↓
semantic planner (future, untrusted output)
        ↓
Bounded Planner Proposal
        ↓
MissionPlanSpecificationCompiler
        ↓
PlannedTaskSpec[]
        ↓
ProjectPlanBuilder
        ↓
ProjectPlan / TaskGraph
```

For replanning, an explicit proposal remains subject to the existing `BoundedReplanValidator` before materialization.

## Contract Boundary

The proposal is a structured carrier only. It must contain no executable command, provider credential, Workspace path mutation instruction, execution result, or hidden planner state.

The proposal must preserve:

- mission identity;
- project identity;
- ordered task specifications;
- architecture-rule scope;
- explicit task acceptance criteria;
- explicit dependency IDs.

The proposal does not infer or validate graph semantics beyond bounded structural checks. Canonical dependency, cycle, parallelism and final graph validation remain downstream responsibilities.

## Deterministic Invariants

For identical structured proposal inputs:

- normalization produces identical output;
- task order is preserved exactly;
- task content is not rewritten semantically;
- task IDs are never generated;
- dependencies are never inferred;
- tasks are never silently dropped;
- no provider/model is called by the contract layer;
- no Workspace/filesystem access occurs;
- no credentials/secrets are accessed;
- no time, randomness or mutable global state is consulted;
- caller-owned objects are not mutated.

## Scope and Budget

The proposal must be checked against a validated `ProjectPlanRequest`:

1. mission ID must match the request mission;
2. project ID must match the request project;
3. task count must be non-empty and <= `request.max_tasks`;
4. task IDs must be unique;
5. every task must be a `PlannedTaskSpec`;
6. architecture rules, when carried by the proposal, must remain within the request's bounded architecture-rule contract;
7. explicit dependencies remain IDs only and are validated by `ProjectPlanBuilder` / `TaskGraph`;
8. no proposal operation may mutate the request, project, mission or existing plan.

## Trust Boundary

Semantic planner output is untrusted data.

The proposal contract therefore must not:

- execute commands;
- call Provider APIs;
- mutate Workspace;
- inspect credentials;
- invoke `ActionProtocol`, `ActionValidator` or `ActionExecutor`;
- alter Task lifecycle state;
- persist planner state;
- perform retries;
- autonomously choose a replacement plan after failure.

A future LLM/provider adapter must terminate at this structured proposal boundary. It must not bypass the compiler, replan validator, builder or TaskGraph.

## Failure Semantics

Invalid input fails closed with `ValueError` or a future documented domain-specific validation error.

The contract must never return a partially normalized proposal.

Typical rejection cases include:

- wrong request/proposal type;
- mission/project identity mismatch;
- empty task set;
- task-count budget overflow;
- duplicate task IDs;
- invalid task specification type;
- invalid bounded architecture-rule data.

## Relationship to Existing Phase 13 Contracts

### 13.1 — Planner / Project Plan Contracts

`ProjectPlanRequest` remains the authoritative source of mission/project scope and graph budgets.

### 13.2 — Deterministic Project Plan Builder

`ProjectPlanBuilder` remains the canonical materialization boundary from `PlannedTaskSpec[]` to `ProjectPlan / TaskGraph`.

### 13.3 — Mission Plan Specification Compiler

`MissionPlanSpecificationCompiler` remains the deterministic structured-specification validation/normalization boundary. This slice defines the upstream proposal boundary and does not replace the compiler.

### 13.4 — Bounded Replan Validation

Replan proposals continue through `BoundedReplanValidator` when replacing an existing plan. This slice does not introduce a second replan policy or retry loop.

## Acceptance Criteria

- [ ] immutable provider-independent planner proposal contract is defined;
- [ ] Mission/Project identity is preserved;
- [ ] ordered `PlannedTaskSpec` values are preserved;
- [ ] task count and identity budgets are enforced;
- [ ] architecture-rule scope remains bounded;
- [ ] dependency semantics remain explicit;
- [ ] no task IDs are generated;
- [ ] no semantic dependency inference occurs;
- [ ] no provider/Workspace/execution side effects occur;
- [ ] semantic planner output is explicitly treated as untrusted data;
- [ ] downstream compiler and ProjectPlanBuilder remain authoritative;
- [ ] focused regression tests cover valid and invalid proposal inputs;
- [ ] full backend regression passes;
- [ ] `git diff --check` passes;
- [ ] validation evidence is recorded after implementation.

## Explicit Non-Goals

- NLP or LLM implementation;
- provider selection/routing;
- provider execution;
- scheduling;
- execution;
- verification;
- recovery;
- retry loops;
- persistence or memory mutation;
- Workspace/filesystem mutation;
- ActionProtocol/ActionValidator/ActionExecutor invocation;
- credential or secret handling;
- autonomous replan decisions.

## Rationale

Slices 13.1–13.4 established bounded planner requests, deterministic task materialization, structured specification compilation and replan-policy validation. The remaining architectural gap is the trust boundary immediately before structured specification compilation: future semantic planner output must enter the deterministic planner pipeline as explicit data rather than becoming an execution authority.

This slice therefore establishes the smallest useful boundary for future NLP/LLM integration without coupling Phase 13 to a provider, model, execution engine or Workspace.
