# Phase 18 Batch 2 — Software Factory Routing Composition

## Scope

Batch 2 crosses the Phase 18 `SoftwareFactoryRun` envelope into the **existing** task-level routing authority.

The bounded path is:

`SoftwareFactoryRun → Task → ProviderRoutingCoordinator → TaskRouter → ProviderRoutingOutcome`

The batch records the routing result back into the immutable Phase 18 run envelope as the `ROUTING` stage.

## Contract

`SoftwareFactoryRoutingBoundary.route_task(...)`:

- accepts only a Task already contained in the run's canonical TaskGraph;
- preserves `request_id`, Mission, Project and Task identity;
- delegates provider selection to `ProviderRoutingCoordinator` / `TaskRouter`;
- creates the existing bounded ProviderSession only as the routing boundary's established behavior requires;
- records a successful `ROUTING` stage when a provider is selected;
- records a terminal `BLOCKED` routing stage when no eligible provider exists.

A routing failure is therefore not treated as successful composition.

## Authority preservation

Batch 2 does **not**:

- execute a provider;
- call `ProviderRuntimeCoordinator`;
- perform retry or failover;
- schedule tasks;
- mutate TaskGraph or ProjectPlan;
- mutate Workspace;
- inspect credentials;
- persist the factory run.

Provider selection remains exclusively owned by `TaskRouter`.

## Acceptance direction

The output is a real `ProviderRoutingOutcome`, not synthetic routing evidence. Later batches can consume this outcome for bounded provider execution without introducing another routing authority.
