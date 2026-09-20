# Software Factory Action Execution Composition Contract

## Purpose

This contract defines the bounded Phase 18 Batch 4 composition boundary from a successful provider response into the canonical Action execution pipeline.

Canonical path:

```
SoftwareFactoryProviderExecutionResult
  ↓
Provider response
  ↓
ActionExtractor
  ↓
ActionRequest
  ↓
ActionExecutor
  ↓
Action execution evidence
```

## Authority

- `ProviderRuntimeCoordinator` remains the provider execution/failover authority.
- `ActionExtractor` remains the provider-response-to-`ActionRequest` extraction boundary.
- `ActionExecutor` remains the canonical Action validation/execution authority.
- Provider output is untrusted and cannot directly execute filesystem, process, platform or Workspace operations.
- Workspace mutation remains behind the canonical Action pipeline.

## Preconditions

`SoftwareFactoryActionExecutionBoundary.execute_task(...)` requires:

1. a real `SoftwareFactoryProviderExecutionResult`;
2. matching Task identity;
3. a non-terminal `SoftwareFactoryRun`;
4. the latest factory stage to be `PROVIDER_EXECUTION`;
5. a successful provider-execution stage;
6. a non-null provider response.

A terminal or unsuccessful provider execution cannot advance into Action execution.

## Execution semantics

1. Extract actions from the provider response through the existing `ActionExtractor`.
2. If no actions are extracted, append terminal failed `ACTION_EXECUTION` evidence with reason `no_actions_extracted`.
3. Execute extracted ActionRequests sequentially through the existing `ActionExecutor`.
4. Stop after the first failed Action and append terminal failed `ACTION_EXECUTION` evidence.
5. If every extracted Action succeeds, append successful `ACTION_EXECUTION` evidence with the executed count.
6. Preserve Mission, Project and Task identity in the resulting factory run.

## Non-goals

This boundary does not introduce:

- a second Action execution authority;
- provider selection;
- retry/failover orchestration;
- scheduling;
- TaskGraph or ProjectPlan mutation;
- direct Workspace mutation;
- persistence;
- credential or secret inspection;
- provider-controlled adapter selection;
- direct filesystem/process/platform access outside the canonical Action pipeline.

## Evidence

The composition result is immutable and carries:

- the resulting `SoftwareFactoryRun`;
- the `Task`;
- the originating `SoftwareFactoryProviderExecutionResult`;
- ordered `ActionExecutionResult` evidence.

Local validation is recorded in:

`docs/history/PHASE18_BATCH4_ACTION_EXECUTION_COMPOSITION_VALIDATION_2026-09-20.md`.
