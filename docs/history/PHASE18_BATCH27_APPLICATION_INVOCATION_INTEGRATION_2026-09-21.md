# Phase 18 Batch 27 — Application Invocation Integration — 2026-09-21

## Scope

Introduced the bounded application-facing integration adapter above the existing canonical invocation boundary.

## Implementation

- Added backend/agent/runtime/software_factory_application_adapter.py.
- Added focused adapter tests.
- Wired the adapter in AgentContainer.
- Added the Batch 27 integration contract.
- Kept /api/v1/task and the legacy TaskRunner path unchanged.
- The adapter accepts only prepared canonical SoftwareFactoryApplicationUseCaseInput; it does not construct Mission/Project/ProjectPlan from raw task text.

## Validation

Local validation must be run from backend:

python -m unittest tests.test_software_factory_application_adapter tests.test_software_factory_application_invocation tests.test_software_factory_application_use_case tests.test_software_factory_application_caller tests.test_software_factory_application_composition_root
python -m compileall -q agent api core main.py
git diff --check

No local validation result is recorded here until executed against this branch.

## Architectural guardrail

The adapter is an integration seam, not an orchestration authority. It cannot plan, bootstrap, route, execute Actions, retry, fail over, verify, diagnose, recover, persist, or mutate Workspace state.