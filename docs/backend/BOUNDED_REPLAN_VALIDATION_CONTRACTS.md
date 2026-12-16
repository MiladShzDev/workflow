# Phase 13 Slice 13.4 — Bounded Replan Validation Contract

## Status

Proposed contract slice. This document defines a bounded, deterministic validation boundary for a future replanning stage. It does not implement replanning intelligence, execution, verification, recovery, or persistence.

## Objective

Validate an explicit replacement task specification against an existing validated `ProjectPlanRequest` and its bounded `ReplanPolicy` before materialization through the canonical `ProjectPlanBuilder`.

Canonical flow:

```
validated ProjectPlanRequest
        ↓
explicit replan proposal
        ↓
BoundedReplanValidator
        ↓
PlannedTaskSpec[]
        ↓
ProjectPlanBuilder
        ↓
ProjectPlan / TaskGraph
```

The validator is a policy/invariant boundary, not a task generator.

## Contract Components

### Replan Proposal

A frozen, provider-independent record containing:

- `attempt`: one-based replan attempt number;
- `tasks`: explicit ordered `PlannedTaskSpec` values representing the complete replacement task specification.

The proposal is structural input only. It does not contain provider output, credentials, execution state, Workspace state, or hidden planner state.

### Validation Result

The validation operation returns the normalized ordered task tuple when all policy and structural checks pass. Invalid input fails closed with `ValueError` (or a future documented domain-specific validation error).

The validator must never return a partial proposal.

## Deterministic Rules

For identical request, policy and proposal inputs:

- output is identical and preserves task order;
- no task IDs are generated;
- no tasks are inferred, dropped, reordered, or rewritten;
- no dependency is inferred from title, description, acceptance criteria, or ordering;
- no provider/model is called;
- no filesystem/Workspace is accessed;
- no credentials or secrets are accessed;
- no current time, randomness, or mutable global state is used;
- caller-owned objects are not mutated.

## Replan Policy Rules

The validator must enforce:

1. `attempt >= 1`;
2. `attempt <= request.replan_policy.max_attempts`;
3. if `max_attempts == 0`, every replan attempt is rejected;
4. replacement task count must remain within `request.max_tasks`;
5. task additions are measured against the current canonical plan task IDs;
6. `new_task_count <= request.replan_policy.max_task_additions`;
7. task IDs must remain unique;
8. every task must be a `PlannedTaskSpec`;
9. existing task IDs must remain structurally valid;
10. dependencies remain explicit and are ultimately validated by `ProjectPlanBuilder` / `TaskGraph`.

A replan proposal is a replacement specification, not a patch operation. The validator therefore compares the proposal task IDs with the current plan and does not implicitly preserve omitted tasks.

## Existing Plan Boundary

The validator consumes the existing `ProjectPlan` only for bounded identity/policy comparison:

- existing task IDs;
- existing mission/project identity;
- request-level replan policy and graph limits.

It must not mutate the existing `ProjectPlan` or its `TaskGraph`.

The canonical materialization of the replacement task set remains `ProjectPlanBuilder`. Graph validation, dependency-reference validation, cycle detection, parallelism limits and final ProjectPlan construction remain downstream responsibilities.

## Acceptance Criteria

- [ ] immutable replan proposal contract exists;
- [ ] deterministic validator API exists;
- [ ] attempt budget is enforced;
- [ ] zero-attempt policy rejects replanning;
- [ ] task-addition budget is enforced against the existing plan;
- [ ] total task budget remains bounded by `ProjectPlanRequest.max_tasks`;
- [ ] task order and task content are preserved;
- [ ] duplicate IDs are rejected;
- [ ] invalid item types are rejected;
- [ ] no IDs are generated;
- [ ] no dependencies are inferred;
- [ ] existing ProjectPlan is not mutated;
- [ ] ProjectPlanBuilder remains the canonical downstream materialization boundary;
- [ ] focused regression tests pass;
- [ ] full backend regression passes;
- [ ] `git diff --check` passes;
- [ ] validation evidence is recorded after implementation.

## Explicit Non-Goals

- NLP or LLM decomposition;
- semantic replanning;
- provider routing or provider execution;
- scheduling;
- execution;
- verification or recovery execution;
- retry loops;
- persistence or memory mutation;
- Workspace/filesystem mutation;
- ActionProtocol, ActionValidator or ActionExecutor invocation;
- credential or secret handling;
- autonomous decision-making.

## Rationale

Phase 13.1 introduced bounded `ReplanPolicy` data, while 13.2 established `ProjectPlanBuilder` as the canonical task-to-plan materialization boundary. Phase 13.3 established an explicit structured specification compiler. The remaining contract gap is a deterministic policy boundary that can reject over-budget replan proposals before they reach materialization.

This slice intentionally keeps replanning non-intelligent: it validates an explicit proposal but does not decide what should change. Any future semantic replanning requires a separate contract that can consume this bounded boundary without bypassing the canonical planner and execution architecture.
