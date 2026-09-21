# Phase 18 Batch 28 — Application Input Preparation — 2026-09-21

## Scope

Introduce a bounded preparation boundary from existing typed Mission/Project/ProjectPlan/TaskGraph evidence to the canonical SoftwareFactoryApplicationUseCaseInput.

## Implementation

- Added backend/agent/runtime/software_factory_application_preparation.py.
- Added backend/tests/test_software_factory_application_preparation.py.
- Added docs/backend/SOFTWARE_FACTORY_APPLICATION_INPUT_PREPARATION_CONTRACT.md.
- No planner, raw-task interpreter, Workspace mutation, provider execution, persistence, retry/failover, verification, diagnosis, recovery or new API authority was introduced.
- Batch 27 invocation path remains unchanged.

## Validation

Local validation is required before merge and must be recorded from the developer environment.

Commands:

    python -m unittest tests.test_software_factory_application_preparation
    python -m unittest \
      tests.test_software_factory_application_preparation \
      tests.test_software_factory_application_adapter \
      tests.test_software_factory_application_invocation \
      tests.test_software_factory_application_use_case \
      tests.test_software_factory_application_caller \
      tests.test_software_factory_application_composition_root
    python -m compileall -q agent api core main.py
    git diff --check

No validation result is claimed until executed locally.
