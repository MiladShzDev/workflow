# Phase 18 Batch 3 — Software Factory Provider Execution Composition

## Scope

Batch 3 composes the existing provider execution runtime into the Phase 18 software-factory envelope.

The bounded path is:

`SoftwareFactoryRun → Task → SoftwareFactoryRoutingBoundary → ProviderRuntimeCoordinator → ProviderExecutionBridge`

The boundary consumes the real `SoftwareFactoryRoutingResult` produced by Batch 2 and records the resulting provider execution as `PROVIDER_EXECUTION` evidence in the immutable factory run.

## Contract

`SoftwareFactoryProviderExecutionBoundary.execute_task(...)`:

- accepts only a routing result whose run is the current non-terminal factory state;
- requires the routed task to remain the task associated with the routing result;
- delegates provider execution and existing bounded failover behavior to `ProviderRuntimeCoordinator`;
- preserves the existing `ProviderExecutionBridge` as the actual provider execution authority;
- records `COMPLETED`, `FAILED`, `BLOCKED` or `CANCELLED` execution as the corresponding factory stage outcome;
- returns the real `ProviderOrchestrationResult`, not synthetic execution evidence.

## Authority preservation

Batch 3 does **not**:

- select a provider;
- introduce another retry/failover authority;
- schedule work;
- execute Actions;
- mutate Workspace or filesystem;
- mutate TaskGraph or ProjectPlan;
- persist the factory run;
- inspect provider credentials.

Provider selection remains owned by the existing routing boundary. Provider execution and bounded failover remain owned by `ProviderRuntimeCoordinator` / `ProviderExecutionBridge`.

## Failure semantics

A terminal provider execution result is represented explicitly in the factory run:

- `COMPLETED` → successful `PROVIDER_EXECUTION` stage;
- `FAILED` → terminal failed factory run;
- `BLOCKED` → terminal blocked factory run;
- `CANCELLED` → terminal cancelled factory run.

The batch does not convert provider failure into success and does not create a new autonomous loop.

## Validation target

The composition is accepted only when:

1. the routed task identity is preserved;
2. provider execution uses the existing runtime authority;
3. execution evidence is appended exactly once;
4. terminal execution outcomes are reflected in the factory lifecycle;
5. blocked routing cannot advance into provider execution;
6. existing routing/runtime/session regression suites remain green.
