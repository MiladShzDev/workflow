# Phase 18 Batch 26 — Application Invocation Boundary

Date: 2026-09-21

## Scope

Add the smallest application-facing invocation boundary above the existing SoftwareFactoryApplicationUseCase.

## Implementation

- Added backend/agent/runtime/software_factory_application_invocation.py.
- Added direct contract coverage in backend/tests/test_software_factory_application_invocation.py.
- Wired the boundary through AgentContainer.
- Added the canonical contract document: docs/backend/SOFTWARE_FACTORY_APPLICATION_INVOCATION_BOUNDARY_CONTRACT.md.

## Architectural constraints

The boundary accepts only already-prepared/admitted application inputs and delegates to the existing use case. It introduces no planning, provider, Action, scheduling, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP, or Desktop authority.

## Validation

Implementation is prepared for local validation.

Required evidence:

- focused invocation-boundary tests;
- Phase 18 application/runtime/E2E regression;
- python -m compileall -q agent api core main.py;
- git diff --check.

No local validation is claimed by this record until those commands are executed against the checked-out branch.
