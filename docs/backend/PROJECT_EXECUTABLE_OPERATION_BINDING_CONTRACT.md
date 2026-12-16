# Project Task -> Executable Operation Binding Contract

## Purpose

Batch 21.6 introduces the explicit boundary that resolves every supported project Task to a typed executable operation before runtime execution.

The binding is deterministic, bounded and provider-independent. It is an execution-intent contract, not an execution engine.

## Canonical identity

A binding is scoped to:

- plan_id
- project_id
- workspace_id
- exact TaskGraph task IDs

Every Task in the ProjectExecutionModel must have exactly one operation binding.

## Supported operation kinds

- project_bootstrap
- action_execution
- project_verification
- ide_open
- application_run
- test_verification
- computer_use

`action_execution` is the only operation kind that crosses into the canonical Action pipeline. The binding itself never constructs or executes an ActionRequest.

## Invariants

- operation kind is a closed enum;
- task coverage is exact: no missing or unknown task IDs;
- operation identity matches project/workspace identity;
- bindings are canonicalized by task ID;
- a Task cannot resolve against another project;
- unsupported or untyped operation kinds fail closed;
- no provider output is interpreted as an executable operation;
- no Workspace, filesystem, process, IDE or Computer Use mutation occurs.

## Architectural boundary

ProjectExecutionModel
        -> Task -> Executable Operation Binding
        -> Capability / Modality Routing
        -> Execution adapter
        -> Canonical Action / Lifecycle / Computer Use authority

The binding is intentionally before Batch 21.7 routing and Batch 21.8 execution-loop composition.

## Implementation

- backend/agent/domain/project_executable_operation.py
- backend/tests/test_project_executable_operation.py

## Non-goals

This batch does not execute operations, select providers, mutate Workspace, schedule tasks, verify artifacts, retry/replan, or persist a new binding artifact.

## Validation

Local validation is required before merge. The intended focused suite is:

```bash
python -m unittest \\
  tests.test_project_executable_operation \\
  tests.test_project_execution_model \\
  tests.test_project_execution_state

python -m compileall -q agent api core main.py

git diff --check
```
