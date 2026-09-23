# Phase 21 Batch 21.6 — Task → Executable Operation Binding

## Scope

Batch 21.6 establishes the bounded contract that binds every supported project Task to a typed executable operation before project execution.

## Implemented

- `ProjectExecutableOperationKind` closed operation-kind vocabulary.
- `ProjectExecutableOperation` typed Task/project/workspace operation identity.
- `ProjectExecutableOperationBinding` exact TaskGraph coverage and deterministic canonical ordering.
- Project/workspace/plan identity validation and fail-closed missing/unknown/untyped bindings.
- Focused regression coverage in `tests.test_project_executable_operation`.

## Architectural boundary

The binding is not an execution engine. It does not execute operations, select providers, route capabilities, mutate Workspace/filesystem/process state, schedule tasks, persist a binding artifact, or orchestrate verification/recovery/replan.

The `action_execution` operation kind identifies the canonical Action pipeline as the eventual execution boundary; this batch does not construct or execute an ActionRequest.

## Validation

Validated implementation head: `7b80795662cffac9f21886c61a82bee22d307349`.

```bash
python -m unittest \
  tests.test_project_executable_operation \
  tests.test_project_execution_model \
  tests.test_project_execution_state

python -m compileall -q agent api core main.py

git diff --check
```

Result:

- **21/21 tests PASS**
- **compileall PASS**
- **git diff-check PASS**

## Merge

- PR #214 — Phase 21.6 — Task → Executable Operation Binding
- Squash merge commit: `8bea74b540737a33791d3c7a039a676bda816c44`

Status: **COMPLETED — validated locally and merged to main.**

## Next

Batch 21.7 — Capability-based Task Routing.
