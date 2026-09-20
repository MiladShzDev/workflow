# Phase 18 — Batch 18: Project Completion Admission Contract

## Purpose

Define the smallest bounded boundary that determines whether an already completed Mission-level E2E result is admissible as **Project-level completion evidence**.

This boundary is evidence/admission only. It MUST NOT mutate `Project.status`, `ProjectLifecycleState`, Mission, TaskGraph, Workspace, artifacts, or persistence.

## Architectural Position

Batch 17 establishes:

`TaskGraph E2E → Mission Completion Admission → Mission Completion Finalization`

Batch 18 begins the separate Project-level admission boundary:

`Mission E2E Completion → Project Completion Admission`

Project completion is intentionally **not** inferred merely from `MissionStatus.COMPLETED`.

The admission boundary must prove that the Project-level completion evidence is complete and identity-consistent before any later Project finalization boundary is introduced.

## Canonical Input

The boundary accepts:

- the exact `SoftwareFactoryMissionE2ECompositionResult` produced by the Mission E2E composition;
- the exact `Mission` identity used by that composition;
- the exact `Project` identity used by that composition;
- the exact `ProjectPlan` identity used by that composition.

No reconstruction from IDs is permitted.

## Admission Invariants

Admission succeeds only when all of the following hold:

1. The supplied composition result is a `SoftwareFactoryMissionE2ECompositionResult`.
2. Its Mission is the exact supplied Mission object.
3. Its Project is the exact supplied Project object.
4. Its ProjectPlan is the exact supplied ProjectPlan object.
5. The Mission belongs to the supplied Project.
6. The ProjectPlan belongs to the supplied Mission and Project.
7. The ProjectPlan carries the canonical TaskGraph for that Mission and Project.
8. The embedded Mission completion admission is the exact admission produced from the embedded TaskGraph E2E result.
9. The embedded Mission finalization is the exact finalization produced from that admission.
10. The finalized Mission has `MissionStatus.COMPLETED`.
11. The Mission E2E composition contains the complete TaskGraph task set admitted by Mission completion admission.
12. The composition's Project identity is unchanged from bootstrap through finalization.
13. No evidence indicates a stopped, failed, blocked, cancelled, partial, or recoverable TaskGraph completion.
14. The Project itself is not already `ARCHIVED`.

The boundary MUST validate the evidence envelope rather than infer success from a single status field.

## Project Completion Semantics

Batch 18 admission means:

> "The supplied immutable Mission E2E evidence is sufficient to permit a separate Project completion finalization boundary."

It does **not** mean:

- `ProjectStatus.COMPLETED` has already been materialized;
- `ProjectLifecycleStage.COMPLETED` has been persisted;
- a workspace is finalized;
- an artifact is published;
- a Project checkpoint is deleted;
- Mission persistence has occurred.

Therefore:

`Project completion admission ≠ Project completion finalization`

## Failure Semantics

Admission MUST reject, fail-closed:

- Mission identity substitution;
- Project identity substitution;
- ProjectPlan identity substitution;
- broken Mission → Project identity;
- broken ProjectPlan identity;
- broken TaskGraph identity;
- Mission E2E composition whose admission/finalization evidence links are inconsistent;
- Mission not finalized as `COMPLETED`;
- partial or stopped Mission E2E evidence;
- archived Project;
- malformed/non-canonical evidence envelopes.

No rejection may trigger retry, recovery, replanning, scheduler activity, or execution.

## Authority Rules

The boundary MUST:

- consume existing immutable Mission E2E evidence;
- preserve exact object identity;
- validate the complete bounded evidence chain;
- return immutable Project completion eligibility evidence.

The boundary MUST NOT:

- mutate `Project.status`;
- mutate `ProjectLifecycleState`;
- execute provider or Action work;
- execute verification;
- schedule or retry;
- invoke recovery;
- mutate TaskGraph or Tasks;
- mutate Workspace;
- persist Project lifecycle state;
- persist Mission state;
- create/delete checkpoints;
- publish artifacts;
- introduce Project finalization;
- introduce a second Mission completion authority.

## Explicit Separation From Project Lifecycle

Existing `ProjectLifecycleStage.COMPLETED` is lifecycle-state evidence and is not by itself the authority for `Project.status == COMPLETED`.

Batch 18 therefore does not modify `ProjectLifecycleComposer`, `ProjectVerificationIntegrator`, or `ProjectLifecyclePersistence`.

A later Project finalization contract may explicitly define how admitted evidence becomes a new immutable Project with `ProjectStatus.COMPLETED`. That is outside this admission boundary.

## Boundedness

The admission result MUST be immutable and bounded.

It should retain only references to the already bounded Mission E2E evidence and canonical identities required by the contract. It MUST NOT copy raw workspace content, command output, provider responses, secrets, credentials, cookies, access tokens, or unbounded logs.

## Focused Acceptance Tests

The focused test suite MUST prove at minimum:

1. a fully completed Mission E2E result is admitted;
2. Mission identity substitution is rejected;
3. Project identity substitution is rejected;
4. ProjectPlan identity substitution is rejected;
5. a non-completed Mission is rejected;
6. a broken composition evidence link is rejected;
7. a partial/stopped TaskGraph evidence chain is rejected;
8. an archived Project is rejected;
9. admission does not mutate Project or Mission;
10. the admission result is immutable;
11. ProjectStatus remains unchanged after admission.

## Non-Goals

- Project completion finalization
- ProjectStatus mutation
- Project lifecycle persistence
- Mission persistence
- scheduler
- retry/restart
- recovery
- replan
- provider execution
- Action execution
- verification execution
- Workspace mutation
- artifact publication
- checkpoint management
- second completion authority
