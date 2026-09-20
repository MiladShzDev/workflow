# Phase 18 — Software Factory E2E Composition Contract

## Purpose

This contract defines the bounded evidence envelope for composing the Phase 18 lifecycle:

Mission → Project → TaskGraph → dynamic routing → provider execution → canonical action execution → project lifecycle → verification/recovery → artifact evidence → completion.

It is an evidence/composition boundary, not a new execution authority.

## Contract

`SoftwareFactoryRun` preserves the identity chain:

- Mission
- Project
- ProjectPlan
- TaskGraph
- optional Task identity on stage evidence
- ProjectArtifact identity

Stage evidence is represented by `SoftwareFactoryStageResult` and follows this canonical order:

1. Mission
2. Project
3. TaskGraph
4. Routing
5. Provider execution
6. Action execution
7. Project lifecycle
8. Verification
9. Recovery
10. Artifact
11. Completion

A failed, blocked or cancelled stage is terminal for the run. No later stage may be appended.

Successful execution is not equivalent to completed factory status. Completion requires an explicit successful `COMPLETION` stage.

## Security and authority boundaries

This contract:

- does not execute providers;
- does not select providers;
- does not execute Actions;
- does not execute local processes;
- does not mutate Workspace;
- does not verify Tasks;
- does not perform recovery/retry;
- does not persist execution state.

Those responsibilities remain with their existing authorities.

## Phase 18 batch boundary

Batch 1 establishes the canonical identity, ordering and terminal-semantics envelope required by later runtime composition. It deliberately avoids introducing a scheduler or an E2E executor before the actual existing authorities have been wired and locally validated.

## Acceptance direction

Later Phase 18 batches will use this envelope to prove that real runtime evidence crosses the existing boundaries without creating a second planner, scheduler, provider selector, executor, verification authority or recovery loop.
