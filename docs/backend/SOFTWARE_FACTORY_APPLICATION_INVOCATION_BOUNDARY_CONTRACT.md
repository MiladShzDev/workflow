# Software Factory Application Invocation Boundary Contract

## Purpose

Phase 18 Batch 26 adds the smallest application-facing invocation boundary above the existing SoftwareFactoryApplicationUseCase.

The boundary admits an already-prepared and already-admitted SoftwareFactoryApplicationUseCaseInput and delegates exactly once to the canonical SoftwareFactoryApplicationUseCase.

## Canonical path

Prepared / Admitted Application Inputs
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

## Responsibilities

The boundary:

- requires the canonical SoftwareFactoryApplicationUseCase dependency;
- accepts only SoftwareFactoryApplicationUseCaseInput;
- rejects invalid input before delegation;
- delegates exactly once;
- preserves the exact SoftwareFactoryApplicationResult identity.

The existing use-case remains responsible for constructing the canonical SoftwareFactoryApplicationRequest and delegating to the application caller.

## Non-responsibilities

This boundary does not:

- classify or intake a mission;
- bootstrap or persist a project;
- plan or materialize a ProjectPlan;
- select or route providers;
- execute providers;
- execute Actions;
- schedule, retry, fail over, verify, diagnose, recover, or finalize work;
- mutate Mission, Project, ProjectPlan, TaskGraph, or Workspace;
- add an HTTP endpoint;
- change /api/v1/task, TaskRunner, RequestWorker, or ExecutionEngine;
- connect the legacy Flutter TaskService path.

## Input contract

Input must be a SoftwareFactoryApplicationUseCaseInput whose existing constructor contract enforces:

- non-empty run_id_prefix;
- exact Mission and Project types;
- matching mission.project_id and project.id;
- exact Mission / Project identity in ProjectPlan;
- a Mapping of task inputs keyed exactly by the admitted TaskGraph task IDs.

Batch 26 does not duplicate or weaken those validations.

## Output contract

The boundary returns the exact object produced by SoftwareFactoryApplicationUseCase.run().

No result wrapping, copying, persistence, or transformation is performed.

## Composition

AgentContainer owns the canonical construction:

SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller.

No new global orchestration authority is introduced.

## Validation target

Direct validation should cover:

1. accepted prepared input and exactly-once delegation;
2. fail-closed invalid input before delegation;
3. canonical dependency type enforcement.

The Phase 18 application/runtime/E2E regression suite should remain green.
python -m compileall -q agent api core main.py and git diff --check remain required batch checks.
backend/data/ runtime artifacts are not implementation evidence.
