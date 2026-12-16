# Project Task Capability / Modality Routing Contract

## Purpose

Batch 21.7 introduces the project-scoped routing boundary that resolves one Task through the existing capability-aware TaskRouter using explicit task requirements and available provider intelligence.

The boundary is deterministic and bounded. It does not execute a provider or mutate the project workspace.

## Canonical inputs

Routing requires:

- ProjectExecutionModel;
- matching ProjectExecutableOperationBinding;
- exact project-scoped ProjectTaskRoutingRequirements;
- the target Task;
- provider registry;
- capability profiles;
- health and quota state.

The task requirements are explicit data. This batch does not infer provider-specific preferences from provider names.

## Task requirements

Each Task has exactly one TaskRoutingRequirements entry containing:

- required capabilities;
- optional modality;
- optional context capacity;
- complexity;
- minimum reliability;
- optional latency budget.

Coverage must be exact against the ProjectExecutionModel task graph.

## Routing authority

ProjectTaskCapabilityRoutingBoundary delegates provider selection to the existing:

ProviderRoutingCoordinator -> TaskRouter

The existing router remains authoritative for:

- capability matching;
- modality compatibility;
- context capacity;
- reliability threshold;
- latency constraint;
- health availability;
- quota availability;
- deterministic candidate ordering.

No second provider-selection algorithm is introduced.

## Executable-operation boundary

The boundary requires the Batch 21.6 operation binding and resolves the target Task to its typed executable operation before routing.

The selected provider remains an intelligence source. The executable operation remains MYAGENT-owned and is not delegated to the provider.

## Fail-closed behavior

The boundary rejects:

- mismatched project/plan/workspace identity;
- incomplete or unknown task requirements;
- task identity not present in the canonical TaskGraph;
- operation binding that does not match the model;
- missing task routing requirements.

If no provider satisfies the explicit requirements, the canonical router returns a blocked routing decision rather than selecting an incompatible provider.

## Non-goals

This batch does not:

- execute providers;
- execute Actions;
- mutate Workspace/filesystem;
- schedule a TaskGraph;
- persist routing state;
- retry/fail over providers;
- verify artifacts;
- replan the project.

Those responsibilities remain in later execution/lifecycle boundaries.

## Implementation

- backend/agent/domain/project_task_routing.py
- backend/tests/test_project_task_routing.py

## Intended local validation

    python -m unittest \
      tests.test_project_task_routing \
      tests.test_project_executable_operation \
      tests.test_project_execution_model \
      tests.test_project_execution_state

    python -m compileall -q agent api core main.py

    git diff --check
