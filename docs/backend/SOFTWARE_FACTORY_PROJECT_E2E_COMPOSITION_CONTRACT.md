# Phase 18 Batch 20 — Project E2E Composition Contract

## Scope

Batch 20 defines the smallest bounded project-level composition after Batch 19:

`Mission E2E Composition → Project Completion Admission → Project Completion Finalization`

It does not introduce a new execution, verification, recovery, artifact, persistence, scheduler or provider authority.

## Contract

`SoftwareFactoryProjectE2ECompositionBoundary.run_project(...)`:

1. delegates Mission/TaskGraph execution exclusively to the supplied `SoftwareFactoryMissionE2ECompositionBoundary`;
2. consumes the exact returned `SoftwareFactoryMissionE2ECompositionResult`;
3. delegates Project completion admission exclusively to `SoftwareFactoryProjectCompletionAdmissionBoundary`;
4. delegates Project completion finalization exclusively to `SoftwareFactoryProjectCompletionFinalizationBoundary`;
5. returns immutable `SoftwareFactoryProjectE2ECompositionResult`.

The result preserves exact Mission/Project/ProjectPlan evidence identities through admission. For PLANNED or ACTIVE Projects, finalization returns a new immutable COMPLETED Project. For an already COMPLETED Project, finalization is idempotent and returns the same Project value.

## Fail-closed behavior

- A malformed Mission E2E result is rejected by the existing Project Completion Admission contract.
- A stopped or partial TaskGraph result cannot reach successful Project completion because Mission Completion Admission rejects it.
- ARCHIVED Projects are rejected by Project Completion Admission/Finalization.
- Identity substitutions are rejected.
- No Project, Mission, ProjectPlan, TaskGraph or Workspace mutation is performed.

## Non-goals

- no scheduler or parallel execution policy;
- no new provider routing or execution;
- no retry/recovery loop;
- no new verification or artifact authority;
- no ProjectLifecyclePersistence mutation;
- no filesystem inspection or mutation;
- no durable completion store.
