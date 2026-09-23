# Phase 21.1 — Project Mission Initialization Contract

## Scope

Batch 21.1 establishes the application-to-project initialization seam for an admitted `ProjectPlan`.

It owns:
- stable Mission / Project / TaskGraph identity validation;
- durable project bootstrap metadata initialization;
- lifecycle transition `PLANNED → BOOTSTRAPPING → READY`;
- fail-closed initialization failure reporting.

It does not own:
- dedicated project workspace creation or selection;
- architecture/technology planning;
- Phase / Batch / Task execution state;
- task scheduling or capability routing;
- Task → Executable Operation binding;
- provider execution;
- Action execution;
- verification/recovery/replan.

Those responsibilities remain in later Phase 21 batches.

## Canonical flow

`Intent Intake → Intelligence → Mission / Project / ProjectPlan / TaskGraph → ProjectMissionInitializationBoundary → ProjectBootstrapIntegrator → ProjectManager + ProjectLifecycleComposer`

## Contract

For an admitted `ProjectPlan`:

1. `mission.project_id == project.id` is required.
2. `task_graph.mission_id == mission.id` is required.
3. `task_graph.project_id == project.id` is required.
4. `ProjectBootstrapPlan` is derived only from the admitted Mission / Project identity and objective.
5. `ProjectBootstrapIntegrator.initialize_project(...)` persists bootstrap metadata through `ProjectManager`.
6. Initialization does not mutate or select the current Workspace.
7. Successful initialization reaches lifecycle `READY`.
8. Initialization failure is fail-closed and must not continue to task execution.
9. Repeating initialization for the same project is metadata-idempotent; it does not create a second project record.
10. Unsupported intent remains outside this boundary because no admitted `ProjectPlan` is materialized for it.

## Phase boundary

Dedicated project Workspace ownership is intentionally deferred to **Batch 21.2**.