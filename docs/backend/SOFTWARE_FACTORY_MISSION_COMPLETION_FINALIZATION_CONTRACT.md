# Software Factory Mission Completion Finalization Contract

## Purpose

Define the bounded Phase 18 Batch 16 boundary from admitted TaskGraph completion evidence to a terminal Mission value.

Canonical composition:

`TaskGraph E2E → Mission Completion Admission → Mission Completion Finalization`

Finalization materializes Mission completion only. It does not complete the Project and does not own Project lifecycle persistence.

## Input Authority

The boundary accepts only `SoftwareFactoryMissionCompletionAdmissionResult`.

This prevents the finalizer from receiving a second copy of Mission, Project, ProjectPlan or TaskGraph evidence that could diverge from the already-admitted identity envelope.

The admission result remains immutable evidence and is never modified.

## MissionStatus Contract

Finalization has exactly two accepted source states:

- `ACTIVE → COMPLETED`: create a new immutable `Mission` value with the same identity and content and `MissionStatus.COMPLETED`.
- `COMPLETED → COMPLETED`: idempotent replay; return the existing Mission identity.

The following states are rejected:

- `DRAFT`
- `BLOCKED`
- `FAILED`
- `CANCELLED`

The finalizer does not mutate a Mission in place.

## ProjectStatus Contract

Mission completion does **not** imply Project completion.

The finalizer does not inspect or mutate `Project.status`. No repository authority currently defines automatic:

`MissionStatus.COMPLETED → ProjectStatus.COMPLETED`

Therefore ProjectStatus remains owned by the existing Project/lifecycle boundaries.

## Project Lifecycle Persistence Contract

The finalizer does not call, update or depend on `ProjectLifecyclePersistence`.

That persistence boundary stores validated `ProjectLifecycleState` / `ProjectLifecycleCheckpoint`; it is not a Mission state store and has no lifecycle transition authority.

Durable Mission status, if required later, must be introduced through a separate explicit Mission persistence contract.

## Architecture Decision Alignment

- **ADR-020:** Mission remains the high-level orchestration unit; the finalizer is a bounded Mission boundary and does not turn ExecutionEngine into a Mission God Object.
- **ADR-021:** all task completion evidence is already verified/admitted; finalization adds no retry, recovery or autonomous loop.
- **ADR-011:** admission/task execution evidence remains immutable and is not rewritten as part of finalization.
- **ADR-008:** this boundary is documented as a dedicated backend contract rather than hidden in roadmap/history.

## Explicit Non-Goals

This batch does not add:

- ProjectStatus transition
- ProjectLifecycleState transition
- ProjectLifecyclePersistence calls
- Mission persistence
- scheduler or parallelism
- provider selection or execution
- Action execution
- verification or recovery
- retry/replan
- TaskGraph mutation
- Workspace mutation
- credentials or secret handling

## Acceptance Criteria

1. An admitted ACTIVE Mission produces a new immutable COMPLETED Mission value.
2. An already COMPLETED Mission is idempotent.
3. DRAFT/BLOCKED/FAILED/CANCELLED Missions fail closed.
4. Admission evidence remains unchanged.
5. ProjectStatus remains unchanged.
6. No project lifecycle persistence is touched.
7. Result identity remains bound to the admission envelope.
