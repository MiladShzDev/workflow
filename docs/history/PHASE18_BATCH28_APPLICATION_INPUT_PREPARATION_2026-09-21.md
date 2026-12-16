# Phase 18 Batch 28 — Application Input Preparation — 2026-09-21

## Scope

Introduce a bounded preparation boundary from existing typed Mission/Project/ProjectPlan/TaskGraph evidence to the canonical SoftwareFactoryApplicationUseCaseInput.

## Implementation

- Added `backend/agent/runtime/software_factory_application_preparation.py`.
- Added `backend/tests/test_software_factory_application_preparation.py`.
- Added `docs/backend/SOFTWARE_FACTORY_APPLICATION_INPUT_PREPARATION_CONTRACT.md`.
- Wired `SoftwareFactoryApplicationPreparationBoundary` into `AgentContainer`.
- No planner, raw-task interpreter, Workspace mutation, provider execution, persistence, retry/failover, verification, diagnosis, recovery or new API authority was introduced.
- Batch 27 invocation path remains unchanged.

## Validation

Executed locally from `backend`:

    python -m unittest tests.test_software_factory_application_preparation

Result: **7/7 PASS**

    python -m unittest \
      tests.test_software_factory_application_preparation \
      tests.test_software_factory_application_adapter \
      tests.test_software_factory_application_invocation \
      tests.test_software_factory_application_use_case \
      tests.test_software_factory_application_caller \
      tests.test_software_factory_application_composition_root

Result: **23/23 PASS**

    python -m compileall -q agent api core main.py

Result: **PASS**

    git diff --check

Result: **PASS**

## Closure

PR #163 was marked ready for review and squash-merged to `main` as:

`ff75d2c1103527b1dfb0bf660d338b46f55ca08d`

Batch 28 is therefore locally validated, documented and merged. Phase 18 remains active; the next batch must be selected only after fresh repository/code/contract inspection.
