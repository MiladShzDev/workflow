# Phase 13 Slice 13.7 — Semantic Planner Plan Materialization Contract

## Status

Proposed contract slice. This document defines the deterministic downstream boundary that converts a validated semantic planner proposal into the canonical `ProjectPlan / TaskGraph`. It does not implement NLP/LLM calls, provider routing, execution, scheduling, verification, recovery, persistence, or Workspace mutation.

## Objective

Close the deterministic materialization gap after the Phase 13.6 semantic planner boundary.

Canonical flow:

```text
validated ProjectPlanRequest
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

## Contract API

The materialization boundary exposes one deterministic operation:

```python
SemanticPlannerMaterializer.materialize(
    *,
    request: ProjectPlanRequest,
    proposal: SemanticPlannerProposal,
    plan_id: str,
) -> ProjectPlan
```

The materializer is not a planner and does not generate tasks. It only composes the already-authoritative validation/compiler/builder boundaries.

## Required Ordering

The operation must execute in this order:

1. validate the `ProjectPlanRequest` type;
2. validate the `SemanticPlannerProposal` through `SemanticPlannerProposalValidator`;
3. compile the resulting `MissionPlanSpecification` through `MissionPlanSpecificationCompiler`;
4. materialize through `ProjectPlanBuilder`;
5. return the resulting `ProjectPlan`.

No downstream materialization may occur when an upstream boundary fails.

## Identity and Scope

The request remains authoritative for:

- Mission identity;
- Project identity;
- architecture rules;
- maximum task count;
- maximum dependencies per task;
- maximum parallelism;
- replan policy.

The proposal cannot widen these bounds.

The materializer must require a non-empty explicit `plan_id`. It must not derive an ID from provider/model output or generate an unbounded/random identifier.

The resulting `ProjectPlan` and `TaskGraph` must preserve the Mission/Project identity from the request.

## Task Semantics

The materializer must preserve:

- explicit task ordering;
- task IDs;
- titles and descriptions;
- acceptance criteria;
- explicit dependency IDs.

It must not infer, reorder, merge, or synthesize dependencies.

Final dependency, cycle, task-count and parallelism validation remains owned by `ProjectPlanBuilder` and `TaskGraph`.

## Failure Semantics

The boundary fails closed for:

- invalid request type;
- invalid proposal type;
- proposal/request Mission mismatch;
- proposal/request Project mismatch;
- proposal budget violation;
- architecture-rule scope mismatch;
- malformed task specification;
- duplicate task IDs;
- invalid dependency references;
- dependency cycles;
- invalid `plan_id`;
- any downstream compiler or builder validation failure.

A failed materialization must not expose a partial `ProjectPlan` or `TaskGraph`.

No existing `ProjectPlan` or `TaskGraph` may be mutated.

## Trust Boundary

The proposal remains untrusted until `SemanticPlannerProposalValidator` accepts it.

Raw provider/model output is never accepted by this boundary.

```text
raw provider/model response
        ↓
SemanticPlannerProposal
        ↓
SemanticPlannerProposalValidator
        ↓
MissionPlanSpecificationCompiler
        ↓
ProjectPlanBuilder
        ↓
TaskGraph
```

## Architectural Non-Goals

- NLP/LLM implementation;
- provider discovery, selection or routing;
- credentials or WebView;
- scheduling;
- task execution;
- ActionProtocol / ActionValidator / ActionExecutor;
- Workspace/filesystem mutation;
- process execution;
- verification;
- recovery;
- autonomous retry/replan loops;
- persistence or memory mutation.

## Acceptance Criteria

- [ ] deterministic materialization API is explicit;
- [ ] planner proposal validation remains mandatory;
- [ ] MissionPlanSpecificationCompiler remains authoritative;
- [ ] ProjectPlanBuilder remains the only ProjectPlan materialization boundary;
- [ ] TaskGraph remains the canonical dependency model;
- [ ] request budgets remain authoritative;
- [ ] explicit task/dependency semantics are preserved;
- [ ] malformed/invalid plans fail closed;
- [ ] no partial plan is exposed on failure;
- [ ] no external side effects occur;
- [ ] focused tests cover success and failure paths;
- [ ] full backend regression passes;
- [ ] validation evidence is recorded after implementation.

## Rationale

Phase 13.1 established bounded planner request and ProjectPlan contracts. Phase 13.2 established deterministic ProjectPlanBuilder materialization. Phase 13.3 established deterministic MissionPlanSpecification compilation. Phase 13.4 established bounded replan validation. Phase 13.5 established the untrusted semantic planner proposal. Phase 13.6 established the provider-independent planner boundary.

The repository therefore has all individual deterministic boundaries but, after 13.6, the semantic planner orchestration terminates at `MissionPlanSpecification`. Slice 13.7 composes those existing boundaries without introducing new intelligence or execution authority.

This keeps Phase 13 internally complete as a bounded planning pipeline before any later concrete semantic planner/provider implementation is considered.
