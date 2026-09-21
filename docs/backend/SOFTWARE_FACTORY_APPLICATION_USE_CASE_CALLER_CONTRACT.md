# Software Factory Application Use-Case Caller Contract

## Purpose

Phase 18 Batch 24 adds a concrete application use-case caller above the existing SoftwareFactoryApplicationEntryPoint.

Canonical path:

SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E Composition → Mission E2E → TaskGraph E2E → Task E2E

## Behavior

The caller accepts exactly one SoftwareFactoryApplicationRequest, validates its type, invokes SoftwareFactoryApplicationEntryPoint.run(request) exactly once, and returns the exact SoftwareFactoryApplicationResult produced by the entry point.

It owns no planning, routing, execution, scheduling, retry, verification, diagnosis, recovery, artifact, completion, persistence, or Workspace authority. It does not mutate or reinterpret the request/result and does not introduce a new orchestration loop.

## Integration boundaries

AgentContainer remains the composition root. The caller consumes the already-composed application entry point; it does not create a second composition root. The existing /api/v1/task path, TaskRunner, RequestWorker, ExecutionEngine, and Orchestrator remain unchanged. No new HTTP endpoint is introduced.

## Fail-closed

An invalid request type is rejected before the entry point is invoked. Mission/Project/ProjectPlan/TaskGraph identity and task-input validation remain owned by SoftwareFactoryApplicationRequest.

## Validation

Before merge, run focused caller tests, relevant Phase 18 regression, compileall, and git diff --check. Generated backend/data runtime changes are not implementation artifacts.
