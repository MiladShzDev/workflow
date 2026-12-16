# Phase 13 Slice 13.1 — Planner / Project Plan Contracts

## Scope

This slice defines the pure contract boundary from a validated Mission/Project into a bounded ProjectPlan and canonical TaskGraph.

It does not implement natural-language planning, provider calls, execution, scheduling, verification, recovery, persistence, or workspace mutation.

## Contracts

- `ReplanPolicy` — explicit bounded budget data for a future replanner.
- `ProjectPlanRequest` — validated Mission/Project scope plus bounded architecture rules and graph limits.
- `ProjectPlan` — immutable planner output containing the canonical `TaskGraph`.

## Boundaries

- TaskGraph remains the canonical dependency representation.
- Mission and Project scope must match across the plan and graph.
- Architecture rules are bounded and deterministic.
- Replanning is represented only as bounded policy data; no loop or mutation is performed.
- No Provider/Workspace/ExecutionEngine side effects are introduced.
