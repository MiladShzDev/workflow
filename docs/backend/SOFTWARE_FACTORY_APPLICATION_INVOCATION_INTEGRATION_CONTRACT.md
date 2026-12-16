# Software Factory Application Invocation Integration Contract

## Purpose

Phase 18 Batch 27 introduces the application-facing integration adapter immediately above the canonical SoftwareFactoryApplicationInvocationBoundary.
The adapter accepts only an already prepared SoftwareFactoryApplicationUseCaseInput and delegates exactly once into the existing canonical invocation path.

## Canonical path

Prepared application input
    ↓
SoftwareFactoryApplicationInvocationAdapter
    ↓
SoftwareFactoryApplicationInvocationBoundary
    ↓
SoftwareFactoryApplicationUseCase
    ↓
SoftwareFactoryApplicationCaller
    ↓
SoftwareFactoryApplicationEntryPoint
    ↓
SoftwareFactoryApplicationIntegrationBoundary
    ↓
SoftwareFactoryRuntimeBoundary
    ↓
Project E2E

## Contract

- requires the canonical invocation boundary;
- requires the canonical application use-case input;
- delegates exactly once;
- preserves the exact result object;
- has no planning, bootstrap, routing, provider, Action, scheduling, retry, failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP, or Desktop policy authority.

## Application source boundary

The Desktop TaskService remains an existing legacy client of /api/v1/task. Batch 27 does not migrate or reinterpret that endpoint, and does not manufacture Mission, Project, ProjectPlan, or task_inputs from a raw task string.
The adapter establishes the application integration seam without assigning planning or bootstrap authority to the invocation layer. A future application-facing source may call it only after canonical application inputs have already been prepared by the appropriate upstream authorities.

## Composition

AgentContainer owns the adapter instance as composition-root wiring. The adapter owns no application state and has no persistence or execution authority.

## Explicit non-goals

- no change to /api/v1/task;
- no replacement of TaskRunner;
- no Desktop API migration;
- no new planner or bootstrap implementation;
- no raw LLM output execution;
- no new retry/failover loop;
- no verification/recovery authority;
- no Workspace mutation outside the existing canonical execution pipeline.