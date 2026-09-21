# Software Factory Application Input Preparation Contract

## Purpose

Phase 18 Batch 28 defines the bounded preparation boundary that composes already-admitted Mission, Project, ProjectPlan/TaskGraph and task-input evidence into the canonical SoftwareFactoryApplicationUseCaseInput.

The boundary closes the gap between existing domain/planner evidence and the Batch 27 application invocation path without interpreting raw task text or creating a new planner.

## Canonical flow

    Existing Mission + Project + ProjectPlan/TaskGraph evidence
            ↓
    SoftwareFactoryApplicationPreparationBoundary
            ↓
    SoftwareFactoryApplicationUseCaseInput
            ↓
    SoftwareFactoryApplicationInvocationAdapter
            ↓
    SoftwareFactoryApplicationInvocationBoundary
            ↓
    SoftwareFactoryApplicationUseCase
            ↓
    SoftwareFactoryApplicationCaller
            ↓
    SoftwareFactoryApplicationEntryPoint
            ↓
    SoftwareFactoryApplicationIntegrationBoundary
            ↓
    SoftwareFactoryRuntimeBoundary
            ↓
    Project E2E

## Input contract

prepare(...) accepts only already-created typed domain/application evidence:

- non-empty run_id_prefix;
- Mission;
- Project;
- ProjectPlan;
- TaskGraph-keyed Mapping[str, Mapping[str, object]] task inputs.

The boundary does not accept raw task text.

## Admission rules

The boundary rejects:

1. non-string or blank run_id_prefix;
2. non-Mission mission;
3. non-Project project;
4. non-ProjectPlan project plan;
5. mission.project_id != project.id;
6. a plan referencing a different Mission object;
7. a plan referencing a different Project object;
8. non-mapping task inputs;
9. task-input keys that do not exactly equal the admitted TaskGraph task IDs;
10. non-string/blank task IDs;
11. task-input values that are not mappings.

Successful preparation preserves the exact Mission, Project, ProjectPlan and task-input object identities and returns one SoftwareFactoryApplicationUseCaseInput.

## Non-goals

This boundary does not:

- parse or interpret raw natural-language task text;
- create Mission, Project, Task, TaskGraph or ProjectPlan;
- invoke a planner or replanner;
- bootstrap or mutate a Workspace;
- route to or invoke a provider;
- execute Actions or processes;
- schedule, retry or fail over execution;
- verify, diagnose or recover execution;
- persist runtime state;
- own HTTP/Desktop/API lifecycle;
- replace any existing execution or orchestration authority.

## Determinism and side effects

Preparation is synchronous, deterministic and bounded. It has no injected execution dependency and performs no Workspace, provider, persistence or filesystem mutation.

The returned SoftwareFactoryApplicationUseCaseInput remains subject to its existing canonical validation contract.

## Acceptance evidence

Required local validation:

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

Batch closure requires real local evidence before merge.
