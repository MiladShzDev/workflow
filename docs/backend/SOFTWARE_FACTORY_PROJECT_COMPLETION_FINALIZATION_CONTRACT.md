# Phase 18 — Batch 19: Project Completion Finalization Contract

## Purpose
Define the smallest bounded boundary that materializes Project-level completion from already-admitted Mission E2E completion evidence.

Canonical composition:
Mission E2E Completion → Project Completion Admission → Project Completion Finalization

Admission proves eligibility; finalization creates a new immutable Project value with ProjectStatus.COMPLETED.

## Input Authority
The boundary accepts only SoftwareFactoryProjectCompletionAdmissionResult.
It does not accept separately supplied Mission, Project, ProjectPlan or TaskGraph values.

## Project Status Contract
Accepted source states:
- PLANNED → COMPLETED: create a new immutable Project value.
- ACTIVE → COMPLETED: create a new immutable Project value.
- COMPLETED → COMPLETED: idempotent replay; return the existing Project identity.

ARCHIVED is rejected.
The source Project is never mutated in place.

## Authority Rules
The finalizer consumes only admitted Project completion evidence and preserves Project id, name and workspace identity.
It MUST NOT mutate Mission, ProjectPlan, TaskGraph, Tasks, Workspace or persistence, and MUST NOT invoke scheduler, execution, verification, recovery, provider work, artifact publication or checkpoint management.

## Persistence Separation
This boundary materializes an immutable domain value only. Durable Project status persistence remains outside this batch.

## Failure Semantics
Malformed/non-admission input and archived Projects fail closed. No rejection triggers retry, recovery, replanning, scheduler activity or execution.

## Boundedness
The result retains only the admission reference and immutable completed Project value; it does not copy workspace contents, command output, provider responses, credentials, secrets or logs.

## Acceptance Criteria
1. Valid PLANNED Project admission produces a new immutable COMPLETED Project.
2. Valid ACTIVE Project admission produces a new immutable COMPLETED Project.
3. Already COMPLETED Project is idempotent.
4. ARCHIVED Project is rejected.
5. Source Project and admission evidence remain unchanged.
6. Result is immutable and identity-bound.
7. No persistence, execution, verification, recovery or Workspace mutation is introduced.
