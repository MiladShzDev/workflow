# Phase 18 — Batch 17: Mission E2E Composition Contract

## Purpose

Define the smallest bounded Mission-level composition that connects the already-validated TaskGraph E2E traversal to Mission completion admission and immutable Mission completion finalization.

## Canonical composition

`Mission + Project + ProjectPlan`
→ `SoftwareFactoryTaskGraphE2ECompositionBoundary`
→ `SoftwareFactoryMissionCompletionAdmissionBoundary`
→ `SoftwareFactoryMissionCompletionFinalizationBoundary`

The Batch 17 boundary is an adapter. It owns no execution, scheduling, verification, recovery, persistence, or lifecycle authority.

## Input and output authority

The boundary delegates TaskGraph traversal entirely to the existing Batch 13 boundary, admission entirely to Batch 15, and finalization entirely to Batch 16.

Its immutable result contains exactly the evidence needed to preserve that composition:
- TaskGraph E2E result;
- Mission completion admission result;
- Mission completion finalization result.

The result rejects broken evidence links and identity substitutions.

## Semantics

1. TaskGraph traversal executes through the existing finite sequential boundary.
2. Partial or stopped TaskGraph evidence is rejected by the existing completion admission boundary.
3. Fully completed TaskGraph evidence is admitted without mutation.
4. Mission finalization changes only the Mission value:
   - ACTIVE → a new immutable COMPLETED Mission;
   - COMPLETED → the existing Mission, idempotently.
5. DRAFT, BLOCKED, FAILED and CANCELLED missions remain rejected by the existing finalization boundary.
6. ProjectStatus is never changed.
7. ProjectLifecyclePersistence is never invoked.
8. No retry/restart follows recovery evidence.
9. No TaskGraph, ProjectPlan, Project, Mission or evidence object is mutated.

## Identity invariants

Mission, Project and ProjectPlan must remain the exact objects admitted by the TaskGraph bootstrap and completion admission boundaries. The result also requires its admission to consume the exact TaskGraph result and its finalization to consume the exact admission result.

## Non-goals

- scheduler or parallel execution;
- retry/restart or recovery loop;
- provider selection/execution;
- Action execution;
- verification/diagnosis/recovery implementation;
- ProjectStatus transition;
- Mission persistence;
- Project lifecycle persistence;
- Workspace mutation;
- second completion authority.

## Acceptance gate

Implementation is admitted only as a thin composition adapter over the three existing authorities, with focused tests proving successful composition, identity preservation, stopped/partial rejection, idempotent completed missions, ProjectStatus preservation, and no duplicated completion authority.
