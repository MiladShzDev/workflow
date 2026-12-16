# Phase 18 — Software Factory Bootstrap Composition Contract

## Purpose

This contract closes the first missing composition boundary between the existing Mission/Project/ProjectPlan/TaskGraph domain and the Phase 18 SoftwareFactoryRun evidence envelope.

## Canonical boundary

`Mission + Project + ProjectPlan/TaskGraph → SoftwareFactoryBootstrapBoundary → MISSION + PROJECT + TASK_GRAPH evidence → SoftwareFactoryRun`

The boundary is admission-only. It does not create a Mission, Project, TaskGraph or ProjectPlan; those remain owned by the existing domain/intake/planner authorities.

## Preconditions

- `run_id` is accepted by SoftwareFactoryRun.
- Mission, Project and ProjectPlan are real domain instances.
- `mission.project_id == project.id`.
- `project_plan.mission.id == mission.id`.
- `project_plan.project.id == project.id`.
- The ProjectPlan already contains the canonical TaskGraph.

## Output

A frozen SoftwareFactoryBootstrapResult containing a SoftwareFactoryRun with exactly three successful initial stages: MISSION, PROJECT, TASK_GRAPH. The run remains non-terminal and is ready for the existing Routing composition boundary.

## Non-goals

- no planner or TaskGraph generation;
- no routing or provider selection;
- no provider or Action execution;
- no project lifecycle/process execution;
- no verification/recovery/artifact/completion;
- no scheduler or loop;
- no persistence;
- no Workspace mutation.

## Authority preservation

SoftwareFactoryBootstrapBoundary only composes already-created domain objects into the existing immutable SoftwareFactoryRun. It does not become an authority for Mission, Project, TaskGraph or ProjectPlan creation.
