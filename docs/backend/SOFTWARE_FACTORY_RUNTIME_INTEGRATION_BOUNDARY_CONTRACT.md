# Phase 18 Batch 21 — Software Factory Runtime Integration Boundary

## Purpose

Batch 21 exposes the existing project-level Software Factory E2E composition through one application/runtime-facing boundary.

The boundary is an adapter only:

SoftwareFactoryProjectE2ECompositionBoundary → SoftwareFactoryRuntimeBoundary → application caller

## Authority

SoftwareFactoryRuntimeBoundary does not become an execution authority.

It delegates the complete project E2E operation to the supplied SoftwareFactoryProjectE2ECompositionBoundary.

The existing Project E2E boundary remains responsible for:

- Mission E2E composition;
- TaskGraph traversal;
- provider routing;
- provider execution and bounded failover;
- canonical Action execution;
- project lifecycle operation;
- verification;
- diagnosis/recovery;
- artifact registration;
- Mission completion;
- Project completion admission/finalization.

## Contract

SoftwareFactoryRuntimeBoundary.run_project(...) requires:

- non-empty run_id_prefix;
- Mission;
- Project;
- ProjectPlan;
- callable task_input_factory.

It passes these exact identity objects to the existing Project E2E composition boundary and returns an immutable SoftwareFactoryRuntimeResult.

The runtime result exposes the existing composition as its sole evidence source and provides convenience accessors for Mission, finalized Project, admitted Project, ProjectPlan, and task IDs.

## Non-goals

This batch does not introduce:

- a planner;
- a provider selector;
- a provider executor;
- an Action executor;
- a scheduler;
- a retry/recovery loop;
- a verification authority;
- an artifact authority;
- a completion authority;
- persistence;
- Workspace mutation;
- a replacement for RequestWorker or ExecutionEngine.

## Validation requirement

Local validation must establish:

1. direct runtime-boundary tests pass;
2. relevant Phase 18 regression tests pass;
3. Python compilation passes;
4. git diff --check passes.

The local developer environment is the acceptance authority.
GitHub Actions is informational only.


## Batch 23 composition-root integration

The runtime boundary also supports a request-scoped project_e2e_factory. The
factory receives the exact Mission, Project and ProjectPlan objects and must
return the existing SoftwareFactoryProjectE2ECompositionBoundary.

This mode exists only because artifact and lifecycle collaborators are
project-identity scoped. The factory composes those existing authorities for
the request; it does not execute work itself and does not add a retry,
recovery, verification, artifact, completion, persistence, Workspace or
provider authority.

The composition root constructs the runtime boundary with this factory and
constructs the application integration boundary above it. The legacy
TaskRunner /api/v1/task path remains unchanged.
