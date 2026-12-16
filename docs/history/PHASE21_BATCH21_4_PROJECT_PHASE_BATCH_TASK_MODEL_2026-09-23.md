# Phase 21 Batch 21.4 — Project Phase / Batch / Task Execution Model

## Scope

Batch 21.4 formalizes project-domain execution grouping above the canonical `TaskGraph`.

Implemented:

- `ProjectPhase` for coarse project milestones.
- `ProjectBatch` for bounded ordered execution slices within a phase.
- `ProjectExecutionModel` for complete task-to-batch coverage and phase/batch ordering validation.
- `ProjectExecutionModel.from_project_plan(...)` preserving the existing `ProjectPlan` and canonical `TaskGraph` identities.
- Focused regression coverage for ordering, dependency contradictions, same-batch dependencies, coverage, ownership and identity preservation.

## Architectural boundary

The canonical `TaskGraph` remains the dependency authority.

A dependency within the same batch is allowed and remains governed by `TaskGraph`. A dependency that would require a later phase or later batch is rejected.

Batch 21.4 is a planning/grouping contract only. It does not execute tasks, mutate Workspace, invoke providers, persist execution state, bind tasks to executable operations, route capabilities, verify outcomes, or recover/replan.

## Validation evidence

Branch:

`phase21-batch21-4-project-phase-batch-task-model`

Validated implementation head:

`b66693ba97104525d9b9fe8d9b379895903e3930`

Commands:

```bash
python -m unittest \
  tests.test_project_execution_model \
  tests.test_planner_builder

python -m compileall -q agent api core main.py

git diff --check
```

Results:

- **14/14 tests PASS**
- **compileall PASS**
- **git diff --check PASS**

The validation was rerun after correcting the test helper so a one-task TaskGraph receives `max_parallelism=1` rather than an invalid value of 2.

## Merge evidence

- PR #212 — Phase 21.4 — Project Phase / Batch / Task execution model.
- PR status before merge: ready for review and mergeable.
- Squash merge commit on `main`: `0ff315eef5cccc0c0a49c9e881ea6c9aa72d5d09`.
- Local developer validation is the acceptance authority.

## Status

**PASS — Batch 21.4 validated locally, documentation synchronized, and merged to `main`.**

Next milestone: **Batch 21.5 — Persistent Project Execution State**.
