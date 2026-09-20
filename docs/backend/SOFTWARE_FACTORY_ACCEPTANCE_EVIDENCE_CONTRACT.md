# Phase 18 Batch 14 — Integrated Acceptance Evidence Contract

## Status

Contract-first scope for the next bounded Phase 18 slice.

Base: Phase 18 Batch 13, merge commit `fe7afb9dff9f6f488c59c97d0f13f26507c8559c`.

## Problem

The existing TaskGraph E2E composition can traverse an admitted task through:

`ROUTING → PROVIDER_EXECUTION → ACTION_EXECUTION → PROJECT_LIFECYCLE → VERIFICATION → ARTIFACT → COMPLETION`

but the current E2E boundary receives `VerificationEvidence` from its caller. Therefore the composition contract does not yet define a bounded admission point for evidence produced by the already-existing project lifecycle/action execution path.

Batch 14 must close only this evidence-admission boundary. It must not introduce a new executor, verifier, scheduler, retry loop, persistence authority, or filesystem authority.

## Canonical Boundary

`ProjectLifecycleExecutor / canonical Action result → bounded acceptance-evidence adapter → existing VerificationEngine → existing ArtifactManager → existing Completion boundary`

The adapter is an evidence composition boundary only. It does not execute commands or inspect the filesystem itself.

## Inputs

The boundary may accept only already-produced evidence from existing authorities, including:

- the admitted `Task`;
- the existing `ProjectOperationResult` / canonical Action result;
- explicit externally supplied evidence when a criterion cannot be derived from the operation result;
- existing lifecycle identity and operation identity.

All identities must match the Task and Project lifecycle identity.

## Evidence Rules

1. Evidence remains `VerificationEvidence`.
2. Evidence criteria must correspond exactly to the Task acceptance criteria.
3. No criterion may be silently invented.
4. Missing evidence remains a fail-closed condition through the existing `VerificationEngine`.
5. The adapter must preserve deterministic criterion ordering.
6. The adapter must not claim filesystem facts that it did not receive from an existing authority.
7. Process/action success alone is not equivalent to satisfying every acceptance criterion.
8. Existing `VerificationEngine` remains the sole verification authority.
9. Existing `ArtifactManager` remains the sole artifact metadata authority.
10. Existing `CompletionBoundary` remains the sole completion-stage authority.

## Allowed Derivation

A criterion may be derived from an existing operation result only when the source explicitly represents that fact. For example, a successful lifecycle operation can support an evidence item whose criterion is explicitly bound to that operation's success.

The adapter must not infer semantic acceptance from arbitrary stdout/stderr text, provider responses, or filenames.

## Failure Semantics

- identity mismatch: reject at the boundary;
- missing criterion evidence: pass the incomplete evidence to the existing verifier or reject only when the contract requires structural completeness;
- failed verification: preserve the existing `VERIFICATION(recoverable) → DIAGNOSIS → RECOVERY → STOP` path;
- blocked verification: preserve existing terminal blocked semantics;
- successful verification: continue to the existing artifact and completion boundaries.

No automatic retry/restart is introduced.

## Architectural Exclusions

Batch 14 must not add:

- scheduler or worker pool;
- parallel execution;
- autonomous loop/polling;
- new command/process executor;
- second verification engine;
- second artifact registry;
- direct filesystem reads by the new adapter;
- TaskGraph or ProjectPlan mutation;
- persistence/checkpoint authority;
- automatic recovery restart;
- duplicate provider/action execution authority.

## Required Validation

Focused tests must prove at minimum:

1. operation success can be admitted as explicit evidence for a matching criterion;
2. operation failure is not converted into acceptance success;
3. task/lifecycle identity mismatch is rejected;
4. acceptance criteria are neither invented nor silently renamed;
5. evidence ordering is deterministic;
6. existing `VerificationEngine` remains authoritative;
7. successful verification composes with existing artifact and completion boundaries without a second authority.

Local full-suite validation remains the developer's final acceptance step.

## Non-goal

This batch does **not** attempt to prove arbitrary software correctness. It establishes only a bounded, explicit bridge from already-produced execution/lifecycle evidence into the canonical verification contract.
