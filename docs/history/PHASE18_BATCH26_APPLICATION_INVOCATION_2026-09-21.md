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

Local validation was executed against the checked-out Batch 26 branch before merge:

- `python -m unittest tests.test_software_factory_application_invocation tests.test_software_factory_application_use_case tests.test_software_factory_application_caller tests.test_software_factory_application_composition_root`
- Result: **13/13 PASS**.
- `python -m compileall -q agent api core main.py` — **PASS**.
- `git diff --check` — **PASS**.

The local shell was already inside `backend`; an earlier `cd backend` produced a harmless “no such file or directory” message, but the validation commands executed successfully from the correct `backend` working directory.

Generated `backend/data/` runtime changes were preserved and excluded from implementation scope.

## Merge

- PR #159 squash-merged to `main`.
- Merge commit: `06333c18fa9d8bff0576c4311c8b3f3ddf63ddde`.

Status: **PASS — Batch 26 locally validated and merged.**
