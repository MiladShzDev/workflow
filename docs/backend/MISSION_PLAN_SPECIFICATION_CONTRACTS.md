# Phase 13.3 — Mission Plan Specification Contracts

## Status

Proposed contract slice. This document defines the implementation boundary for Phase 13.3; it does not introduce NLP, LLM planning, provider calls, execution, scheduling, verification, recovery, persistence, or Workspace mutation.

## Objective

Define a deterministic and bounded boundary between a validated `ProjectPlanRequest` and the structured task specifications consumed by the Phase 13.2 `ProjectPlanBuilder`.

The canonical flow is:

```text
validated ProjectPlanRequest
        ↓
MissionPlanSpecificationCompiler
        ↓
PlannedTaskSpec[]
        ↓
ProjectPlanBuilder
        ↓
ProjectPlan / TaskGraph
```

`ProjectPlanBuilder` remains the only materialization boundary for `ProjectPlan` and `TaskGraph`.

## Contract Components

### `MissionPlanSpecification`

A frozen, provider-independent, bounded input containing an explicit ordered collection of `PlannedTaskSpec` values.

Required invariants:

- the collection is non-empty;
- the collection is normalized to a tuple;
- task specifications are already structured; no natural-language parsing occurs;
- task order is preserved exactly;
- the collection length does not exceed `ProjectPlanRequest.max_tasks`;
- no duplicate task IDs are permitted;
- no hidden state or external data is consulted.

### `MissionPlanSpecificationCompiler`

A pure compiler that validates and returns the specification task tuple for consumption by `ProjectPlanBuilder`.

The initial implementation is intentionally an explicit structured-input boundary, not an intelligent task decomposer. It may normalize immutable container types, but it must not invent task content, infer dependencies, generate random identifiers, or reorder tasks.

Proposed API:

```python
MissionPlanSpecificationCompiler.compile(
    *,
    request: ProjectPlanRequest,
    specification: MissionPlanSpecification,
) -> tuple[PlannedTaskSpec, ...]
```

## Determinism Rules

For identical `ProjectPlanRequest` and identical `MissionPlanSpecification` inputs, the compiler must return identical task specifications in identical order.

The compiler must not:

- call a provider or model;
- read or write Workspace/filesystem state;
- access credentials or secrets;
- use current time, randomness, or global mutable state;
- generate task IDs;
- infer semantic dependencies;
- silently drop or reorder tasks;
- mutate caller-owned objects.

## Scope and Budget Rules

The compiler must validate:

- `request` is a `ProjectPlanRequest`;
- `specification` is a `MissionPlanSpecification`;
- specification task count is within `request.max_tasks`;
- every item is a `PlannedTaskSpec`;
- task IDs are unique;
- task IDs, titles, descriptions, acceptance criteria, and dependencies satisfy the existing domain contracts;
- dependency references are validated by the canonical `ProjectPlanBuilder`/`TaskGraph` boundary rather than duplicated in the compiler.

The compiler must not override request limits.

## Mission Acceptance Criteria

This slice does not perform semantic distribution of mission-level acceptance criteria across tasks. The explicit structured specification is responsible for providing task-level acceptance criteria. Mission acceptance criteria remain preserved on `Mission` and are available to later planner stages.

Any future semantic mapping from mission criteria to task criteria requires a separate contract and tests; it must not be introduced implicitly here.

## Dependency Semantics

Dependencies are explicit IDs supplied in `PlannedTaskSpec.depends_on`.

The compiler must not infer dependencies from titles, descriptions, ordering, or acceptance criteria. Unknown references, cycles, and dependency-count limits remain canonical `TaskGraph` validation responsibilities through `ProjectPlanBuilder`.

## Error Behavior

Invalid input must fail closed with `ValueError` (or a documented domain-specific validation error in a future refinement). Partial output must never be returned.

## Explicit Non-Goals

- NLP or LLM decomposition
- provider routing or provider execution
- scheduling or autonomous loops
- verification or recovery
- persistence or memory mutation
- Workspace or filesystem mutation
- ActionProtocol, ActionValidator, or ActionExecutor invocation
- credential or secret handling
- retry behavior

## Acceptance Criteria

- [ ] immutable `MissionPlanSpecification` contract exists;
- [ ] compiler API and validation behavior are implemented;
- [ ] identical inputs produce identical outputs;
- [ ] task order and task content are preserved;
- [ ] task count is bounded by `request.max_tasks`;
- [ ] duplicate IDs are rejected;
- [ ] invalid item types are rejected;
- [ ] no task IDs are generated;
- [ ] no dependencies are inferred;
- [ ] `ProjectPlanBuilder` remains the canonical downstream boundary;
- [ ] focused tests pass;
- [ ] full backend regression passes;
- [ ] `git diff --check` passes;
- [ ] validation evidence is recorded in `docs/history/VALIDATION_LOG.md` after implementation.
