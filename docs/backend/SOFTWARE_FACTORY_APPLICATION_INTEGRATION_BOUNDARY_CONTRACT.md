# Software Factory Application Integration Boundary Contract

## Purpose

Canonical path:

Application Request → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E

## Input

SoftwareFactoryApplicationRequest accepts an already-admitted Mission, Project and ProjectPlan, a non-empty run_id_prefix, and task inputs keyed by the exact admitted TaskGraph task IDs.

The adapter requires exact Mission and Project object identity from ProjectPlan and exact Task identity when task inputs are requested.

## Output

SoftwareFactoryApplicationResult is an immutable envelope around SoftwareFactoryRuntimeResult. It exposes existing runtime evidence and identity without creating a second execution model.

## Authority boundaries

The boundary only validates application request shape, constructs the task-input adapter, delegates to the existing runtime exactly once, and returns the runtime result.

It does not plan, re-plan, route, execute providers or Actions, schedule, retry, verify, diagnose, recover, register artifacts, finalize completion, persist execution state, mutate Workspace, or traverse the TaskGraph itself.

It does not replace TaskRunner, RequestWorker, or ExecutionEngine.

## Endpoint rule

The existing prompt-oriented /api/v1/task endpoint remains unchanged. It does not own the already-admitted Mission/Project/ProjectPlan contract required by this boundary.

## Validation

Focused tests, relevant Phase 18 regression, compileall, and git diff --check are required before merge.

## Batch 23 application entry point

SoftwareFactoryApplicationEntryPoint is the composition-root-facing caller
adapter. It accepts SoftwareFactoryApplicationRequest and delegates exactly
once to SoftwareFactoryApplicationIntegrationBoundary.

The AgentContainer constructs:

SoftwareFactoryApplicationEntryPoint
→ SoftwareFactoryApplicationIntegrationBoundary
→ SoftwareFactoryRuntimeBoundary
→ request-scoped Project E2E composition

The entry point owns no execution, routing, verification, recovery, artifact,
completion, persistence or Workspace authority.
