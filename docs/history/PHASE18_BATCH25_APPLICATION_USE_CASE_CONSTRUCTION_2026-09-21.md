# Phase 18 Batch 25 — Application Use-Case Construction Boundary

Date: 2026-09-21
Status: Implementation complete; local validation evidence to be recorded after developer execution.

## Scope

Add the concrete application-level use-case construction boundary above the existing SoftwareFactoryApplicationCaller.

## Canonical path

SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E

## Implementation

- Added backend/agent/runtime/software_factory_application_use_case.py.
- Added backend/tests/test_software_factory_application_use_case.py.
- Added docs/backend/SOFTWARE_FACTORY_APPLICATION_USE_CASE_CONSTRUCTION_CONTRACT.md.
- AgentContainer composes the new use case from the existing canonical caller.
- No new HTTP endpoint was introduced.
- /api/v1/task remains unchanged.
- No planner, routing, provider, action, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence, or Workspace authority was added.

## Acceptance target

The use case validates application-level input, constructs exactly one canonical SoftwareFactoryApplicationRequest, invokes the caller exactly once, and returns the exact SoftwareFactoryApplicationResult.

## Validation

To be populated from real local execution:

- focused use-case tests
- Phase 18 application/runtime/E2E regression
- python -m compileall -q agent api core main.py
- git diff --check
