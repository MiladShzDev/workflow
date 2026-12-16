# Phase 12 Slice 12.1 — Mission / Project / Task / TaskGraph Contracts

## Scope

Slice 12.1 establishes pure domain contracts for the autonomous orchestration layer. These contracts sit above the existing deterministic ExecutionEngine and do not perform Workspace, Provider, filesystem, process, or Computer Use operations.

## Domain model

### Project

A Project is workspace-scoped software/product state.

Required invariants:
- id, name, and workspace_id are non-empty.
- status is one of the declared ProjectStatus values.

### Mission

A Mission is the user-level objective within a Project.

Required invariants:
- id, project_id, title, and objective are non-empty.
- at least one acceptance criterion is required.
- status is one of the declared MissionStatus values.

### Task

A Task is the smallest independently verifiable unit.

Required invariants:
- identity and project/mission scope are non-empty.
- title and description are non-empty.
- at least one acceptance criterion is required.
- dependency IDs are unique and cannot contain the task itself.
- status is one of the declared TaskStatus values.

### TaskGraph

A TaskGraph is the bounded DAG used by later scheduling/planning layers.

Required invariants:
- graph identity and mission/project scope are non-empty.
- graph contains at least one Task.
- task IDs are unique.
- every Task belongs to the graph mission and project.
- every dependency references a Task in the same graph.
- self-dependencies are rejected.
- cycles are rejected.
- max_parallelism is at least 1.
- task count and per-task dependency count are explicitly bounded.
- topological ordering is deterministic.

## Boundary rules

These contracts deliberately do not:
- select or score Providers;
- execute Tasks;
- retry or recover Tasks;
- mutate Workspace;
- persist credentials/secrets;
- define Provider health or quota semantics.

Those concerns belong to later Phase 12 slices and later phases.

## Deterministic graph semantics

TaskGraph.topological_order() returns a stable order by sorting the currently-ready task IDs at each step.

TaskGraph.ready_task_ids(completed_task_ids) returns pending/ready tasks whose dependencies are all completed. It rejects unknown completed task IDs so scheduler input cannot silently refer to another graph.

## Resource bounds

The default graph limits are:
- maximum Tasks: 256
- maximum dependencies per Task: 64

These are domain-level safety bounds, while max_parallelism controls the maximum intended scheduler concurrency for a graph. Later scheduling layers must enforce actual runtime concurrency separately.

## Security and trust boundary

The domain contracts contain no execution authority. Provider output remains untrusted and must continue through the canonical semantic/action validation/execution pipeline before any mutation can occur.
