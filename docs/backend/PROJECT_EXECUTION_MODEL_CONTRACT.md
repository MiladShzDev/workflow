# Project Phase / Batch / Task Execution Model Contract

## Purpose

Batch 21.4 introduces the project-domain execution grouping contract above the canonical `TaskGraph`.

The model distinguishes:

- **Project Phase** — a coarse project milestone.
- **Project Batch** — a bounded ordered execution slice within a Phase.
- **Task** — an independently executable/verifiable unit represented by the canonical `TaskGraph`.

This contract groups work for future execution. It does not execute tasks and does not replace the canonical dependency model.

## Canonical authority

`TaskGraph` remains the authoritative source for:

- task identity;
- task dependencies;
- task-level execution semantics;
- task count and parallelism constraints.

`ProjectExecutionModel` adds project-level phase/batch grouping and validates that grouping does not contradict the TaskGraph dependency order.

## Contract

`ProjectPhase` contains:

- `id`
- `order`
- `batch_ids`

`ProjectBatch` contains:

- `id`
- `phase_id`
- `order`
- `task_ids`

`ProjectExecutionModel` contains:

- `plan_id`
- `project_id`
- canonical `TaskGraph`
- ordered phases
- ordered batches

The model requires:

1. project identity is non-empty and matches the canonical TaskGraph;
2. phase and batch identifiers are non-empty and unique;
3. phase and batch ordering is deterministic and unique within its scope;
4. every referenced batch belongs to its declared phase;
5. every canonical TaskGraph task is assigned exactly once;
6. no task is assigned to multiple batches;
7. task dependencies cannot point from an earlier phase/batch to a later phase/batch;
8. dependencies within the same batch remain valid because TaskGraph remains the dependency authority;
9. the model is bounded and deterministically ordered.

The model is immutable and provider-independent.

## Construction

`ProjectExecutionModel.from_project_plan(...)` materializes the grouping from an existing `ProjectPlan` while preserving the existing `ProjectPlan.task_graph` identity and project identity.

No alternate TaskGraph is created.

## Durable plan and execution-model fidelity

For provider-backed generic Project planning, the validated ProjectExecutionModel is part of the durable control-plane plan. Resume Build passes that model into ProjectExecutionApplicationBoundary rather than reconstructing Phase/Batch grouping from task order.

The application boundary validates that a supplied model matches the requested plan identity, project identity, and canonical TaskGraph. For a durable revised-execution resume, the existing persisted active revision model remains authoritative and is not replaced by the base planning model.

This preserves the reviewed Phase → Batch → Task hierarchy while leaving task dependencies and actual scheduling authority with the canonical TaskGraph and existing ProjectExecutionLoop.

## Explicit non-goals

Batch 21.4 does not introduce:

- persistent project execution state;
- Task → executable operation binding;
- capability/modality routing;
- task execution;
- provider invocation;
- Workspace mutation;
- verification or recovery orchestration;
- a replacement workflow DSL.

Those concerns remain subsequent Phase 21 batches.

## Implementation

- `backend/agent/domain/project_execution_model.py`
- `backend/tests/test_project_execution_model.py`
- exported through `backend/agent/domain/__init__.py`

## Validation

Local developer validation for Batch 21.4:

```bash
python -m unittest \
  tests.test_project_execution_model \
  tests.test_planner_builder

python -m compileall -q agent api core main.py

git diff --check
```

Result:

- **14/14 tests PASS**
- **compileall PASS**
- **git diff --check PASS**

Validated implementation head: `b66693ba97104525d9b9fe8d9b379895903e3930`.

PR #212 was squash-merged to `main` at `0ff315eef5cccc0c0a49c9e881ea6c9aa72d5d09`.
