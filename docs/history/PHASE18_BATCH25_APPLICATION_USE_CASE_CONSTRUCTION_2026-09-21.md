# Phase 18 Batch 25 — Application Use-Case Construction Boundary

Date: 2026-09-21
Status: Implemented, locally validated, merged.

## Scope

Add the concrete application-level use-case construction boundary above the existing Software Factory application caller.

## Canonical path

`SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`

## Implementation

- Added `backend/agent/runtime/software_factory_application_use_case.py`.
- Added focused tests in `backend/tests/test_software_factory_application_use_case.py`.
- Added `docs/backend/SOFTWARE_FACTORY_APPLICATION_USE_CASE_CONSTRUCTION_CONTRACT.md`.
- Composed the use case in `AgentContainer`.
- Preserved the existing `/api/v1/task` path unchanged.
- Added no new HTTP endpoint or orchestration authority.

## Validation evidence

- Focused Batch 25 tests: **7/7 PASS**.
- Phase 18 application/runtime/E2E regression: **27/27 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.

## Merge

- PR: #157
- Merge commit: `6071247da66dfcd885c8894f21edf91d4f0b866d`

Generated `backend/data/` changes observed during local test execution are runtime artifacts and are not implementation changes.

## Architectural boundary

The use case validates application-level inputs, constructs exactly one canonical `SoftwareFactoryApplicationRequest`, invokes `SoftwareFactoryApplicationCaller` exactly once, and returns the exact `SoftwareFactoryApplicationResult`.

It does not create or replan Mission / Project / ProjectPlan / TaskGraph state and owns no planner, provider-routing, provider-execution, Action-execution, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence or Workspace authority.

Phase 18 remains active. The next batch must be selected from fresh repository/code/contract inspection.
