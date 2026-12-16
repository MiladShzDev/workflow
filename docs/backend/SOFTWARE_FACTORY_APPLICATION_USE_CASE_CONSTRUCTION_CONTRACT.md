# Software Factory Application Use-Case Construction Contract

## Purpose

Phase 18 Batch 25 adds the concrete application-level construction boundary above the existing Software Factory application caller.

## Canonical path

SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E Composition → Mission E2E → TaskGraph E2E → Task E2E

## Responsibilities

SoftwareFactoryApplicationUseCaseInput is the application-level input contract. It validates the required Mission, Project, ProjectPlan/TaskGraph identities and the exact TaskGraph-keyed task input set.

SoftwareFactoryApplicationUseCase converts that validated input into exactly one SoftwareFactoryApplicationRequest, invokes SoftwareFactoryApplicationCaller.run(request) exactly once, and returns the exact SoftwareFactoryApplicationResult.

The use case does not create, mutate, replan, or schedule Mission, Project, ProjectPlan, or TaskGraph state.

## Non-goals and authority boundaries

This boundary owns no planner, provider-routing, provider-execution, action-execution, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence, or Workspace authority. It does not add an HTTP endpoint and does not replace TaskRunner, RequestWorker, ExecutionEngine, or Orchestrator.

AgentContainer remains the composition root. The legacy /api/v1/task path remains unchanged.

## Identity and fail-closed behavior

The use-case input must reference the exact Mission and Project objects admitted by ProjectPlan, and its task-input keys must equal the exact admitted TaskGraph task IDs. Invalid use-case input is rejected before the Software Factory caller is invoked.

The constructed application request preserves the exact Mission, Project, ProjectPlan, and task-input mapping objects supplied by the application caller.

## Acceptance gate

- A real application use case exists above SoftwareFactoryApplicationCaller.
- The only downstream Software Factory execution entry is SoftwareFactoryApplicationCaller.
- The caller is invoked exactly once per valid use-case execution.
- The exact SoftwareFactoryApplicationResult is returned.
- Invalid input fails closed before execution.
- No new orchestration authority is introduced.
- AgentContainer remains the composition root.
- /api/v1/task remains unchanged.
- Focused and Phase 18 regression validation, compileall, and git diff --check must pass locally.
- Generated backend/data/... changes are not implementation artifacts.
