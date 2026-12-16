# Phase 18 — Batch 30 Application Submission Boundary — 2026-09-21

## Scope

Batch 30 closes the remaining application-facing consumer gap by exposing the existing Batch 29 preparation-to-invocation composition through one bounded Software Factory submission boundary.

## Implementation

- Added `SoftwareFactoryApplicationSubmissionBoundary`.
- Submission delegates exactly once to the existing `SoftwareFactoryApplicationPreparationInvocationBoundary`.
- Mission / Project / ProjectPlan evidence and task inputs are propagated without reinterpretation.
- The exact `SoftwareFactoryApplicationResult` identity is preserved.
- AgentContainer owns the submission boundary at the composition root.
- Added focused submission tests and composition-root regression coverage.
- Added `docs/backend/SOFTWARE_FACTORY_APPLICATION_SUBMISSION_CONTRACT.md`.
- The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged.

## Validation Evidence

Local developer validation on 2026-09-21:

```text
python -m unittest \
  tests.test_software_factory_application_submission \
  tests.test_software_factory_application_composition_root \
  tests.test_software_factory_application_preparation_invocation \
  tests.test_software_factory_application_preparation \
  tests.test_software_factory_application_adapter \
  tests.test_software_factory_application_invocation \
  tests.test_software_factory_application_use_case \
  tests.test_software_factory_application_caller

Ran 30 tests in 0.010s

OK

python -m compileall -q agent api core main.py
git diff --check
```

Result:
- Focused Batch 30 + related Phase 18 regression: **30/30 PASS**.
- Compileall: no errors reported in the supplied output.
- Git diff check: no errors reported in the supplied output.
- The supplied shell output included `cd: no such file or directory: backend` because the developer was already inside `backend`; this did not prevent the test suite from executing successfully.

## Merge

- PR #168 — `Phase 18 Batch 30: application submission boundary`.
- Implementation branch: `phase18-batch30-application-submission`.
- Squash merge commit: `c87094daad76a80d1156109848e7bc07d82d5d9b`.
- Documentation closure branch: `phase18-batch30-documentation-closure`.

## Architectural Guardrails

Batch 30 is application submission composition only. It does not interpret raw task text, execute tasks, mutate Workspace state, route providers, create planners, or add persistence, scheduling, retry, failover, verification, diagnosis, recovery, artifact, completion, HTTP, or desktop authority.
