# Phase 18 — Batch 32: Integrated Application E2E Acceptance

## Scope

Batch 32 closes the integrated application acceptance gap by exercising the canonical Software Factory application submission path through the existing runtime and domain E2E composition to terminal completion.

This is an acceptance-test-only batch. It introduces no new production authority.

## Canonical acceptance path

Mission / Project / ProjectPlan / TaskGraph
→ TaskGraph input binding
→ Application submission
→ Preparation / Invocation / UseCase / Caller / EntryPoint
→ Runtime
→ Project E2E
→ Mission E2E
→ TaskGraph E2E
→ Routing
→ Provider execution
→ Action execution
→ Project lifecycle
→ Verification
→ Artifact
→ Completion

The external provider transport and deterministic project lifecycle execution are test doubles. The application and domain composition boundaries remain real.

## Implementation

Added:

- `backend/tests/test_software_factory_application_e2e_acceptance.py`

The acceptance test composes the existing:

- `SoftwareFactoryApplicationTaskInputBindingBoundary`
- `SoftwareFactoryApplicationSubmissionBoundary`
- `SoftwareFactoryApplicationPreparationInvocationBoundary`
- `SoftwareFactoryApplicationPreparationBoundary`
- `SoftwareFactoryApplicationInvocationAdapter`
- `SoftwareFactoryApplicationInvocationBoundary`
- `SoftwareFactoryApplicationUseCase`
- `SoftwareFactoryApplicationCaller`
- `SoftwareFactoryApplicationEntryPoint`
- `SoftwareFactoryApplicationIntegrationBoundary`
- `SoftwareFactoryRuntimeBoundary`
- `SoftwareFactoryE2ECompositionBoundary`
- `SoftwareFactoryTaskGraphE2ECompositionBoundary`
- `SoftwareFactoryMissionE2ECompositionBoundary`
- `SoftwareFactoryProjectE2ECompositionBoundary`

No new scheduler, retry/failover loop, persistence model, HTTP route, Workspace authority, planner, raw-task interpreter, provider authority, Action authority, verification authority, artifact authority or completion authority was introduced.

## Validation

Local validation was executed from the `backend` directory on 2026-09-21.

Command set:

```bash
python -m unittest \
  tests.test_software_factory_application_e2e_acceptance \
  tests.test_software_factory_application_task_input_binding \
  tests.test_software_factory_application_submission \
  tests.test_software_factory_application_preparation_invocation \
  tests.test_software_factory_application_adapter \
  tests.test_software_factory_application_invocation \
  tests.test_software_factory_application_use_case \
  tests.test_software_factory_application_caller \
  tests.test_software_factory_application \
  tests.test_software_factory_e2e_composition \
  tests.test_software_factory_taskgraph_e2e_composition \
  tests.test_software_factory_mission_e2e_composition \
  tests.test_software_factory_project_e2e_composition

python -m compileall -q agent api core main.py
git diff --check
```

Evidence:

- **47/47 tests PASS**
- compileall: **PASS**
- git diff --check: **PASS**

An initial acceptance-test failure referenced `TaskRoutingRequirements.capabilities`. Repository inspection showed the canonical field is `required_capabilities`; the acceptance test was corrected accordingly. No production code was changed for this correction.

## Result

The acceptance test reaches terminal `completed` and verifies the expected ordered stages:

`MISSION → PROJECT → TASK_GRAPH → ROUTING → PROVIDER_EXECUTION → ACTION_EXECUTION → PROJECT_LIFECYCLE → VERIFICATION → ARTIFACT → COMPLETION`

Mission, ProjectPlan and task identity preservation are asserted.

## Git

- Implementation PR: #173
- Squash merge commit: `0750f4fcb6775212effcb687505495176e612047`
- Validated implementation head: `11fc1bbb0f360de35281eccfc0126cd32c788f54`

## Status

**PASS — Batch 32 implementation is merged and locally validated. Documentation closure is recorded by the corresponding documentation commit/PR.**

Phase 18 remains active. Batch 33 must be selected only after fresh repository, code, contract and acceptance-evidence inspection.
