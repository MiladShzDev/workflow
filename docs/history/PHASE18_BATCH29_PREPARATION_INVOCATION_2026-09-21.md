# Phase 18 — Batch 29 Preparation-to-Invocation Composition — 2026-09-21

## Scope

Batch 29 closes the composition gap between the canonical Batch 28 application input preparation boundary and the existing Batch 27 invocation adapter.

## Implementation

- Added `SoftwareFactoryApplicationPreparationInvocationBoundary`.
- Preparation is invoked exactly once.
- Preparation failures short-circuit invocation.
- The preparation result is required to be `SoftwareFactoryApplicationUseCaseInput`.
- The exact prepared object is passed unchanged to the invocation adapter.
- The exact invocation result is returned unchanged.
- AgentContainer now owns the preparation-to-invocation composition seam.
- Legacy `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` remains unchanged.

## Validation Evidence

Local developer validation on 2026-09-21:

```text
python -m unittest \
  tests.test_software_factory_application_preparation_invocation \
  tests.test_software_factory_application_composition_root \
  tests.test_software_factory_application_preparation \
  tests.test_software_factory_application_adapter \
  tests.test_software_factory_application_invocation \
  tests.test_software_factory_application_use_case \
  tests.test_software_factory_application_caller

Ran 27 tests in 0.011s

OK

python -m compileall -q agent api core main.py
git diff --check
```

Result:
- Focused Batch 29 + related Phase 18 regression: **27/27 PASS**
- Compileall: **PASS**
- Git diff check: **PASS**

## Contract

`docs/backend/SOFTWARE_FACTORY_APPLICATION_PREPARATION_INVOCATION_CONTRACT.md`

## Merge

- PR #166
- Squash merge commit: `9ac77edf53deb01aaf5ef0103f48a232306543cb`
- Base: `main`
- Branch: `phase18-batch29-preparation-invocation-v2`

## Architectural Guardrails

Batch 29 is composition-only. It does not interpret raw task text, execute tasks, mutate Workspace state, route providers, create planners, or add persistence, scheduling, retry, failover, verification, diagnosis, recovery, artifact, completion, HTTP, or desktop authority.

