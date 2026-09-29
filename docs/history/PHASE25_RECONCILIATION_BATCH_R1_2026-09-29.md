# Phase 25 Reconciliation — Batch R1 Architecture Reconciliation Record

Date: 2026-09-29

## Purpose

Reconcile the Phase 25.7 local generic Project production composition with the
Phase 25.8/provider-runtime baseline on `main` without creating a second
execution authority or discarding either capability set.

## Verified preservation points

- Local preservation snapshot: `b4539887e1eebb5b94986c42a5ee3becd3c89a7d`.
- Provider-runtime baseline remains on `main`.
- This reconciliation branch is based on `main`.
- No reset, rebase, force-push, or mutation of `main` is part of this batch.

## Architectural finding

The local Phase 25.7 composition currently introduces:

`GenericProjectOrchestrationBoundary`
→ `GenericProjectExecutionComposer`
→ `ProjectExecutionApplicationBoundary`

The local orchestration boundary also constructs executable operation bindings
and canonical ActionRequests before delegating execution.

The `main` baseline retains the earlier:

`GenericProjectExecutionComposition`
→ `ProjectExecutionLoop`

composition.

These must not coexist as independent production execution authorities.

## Reconciliation decision

1. Preserve the local generic intake/planning/materialization/orchestration
   capability.
2. Preserve the `main` provider-runtime generalization and its security/fail-
   closed behavior.
3. Keep `ProjectExecutionLoop` as the sole Project execution authority.
4. Keep ActionProtocol → ActionValidator → ActionExecutor as the sole
   Workspace mutation boundary.
5. Convert generic orchestration into a composition adapter over existing
   execution authority; it must not become a scheduler, executor, verifier,
   recovery engine, or second execution loop.
6. Do not retain two production generic Project execution composition modules
   with overlapping authority.
7. Do not change the established Phase 25.1–25.6 contracts merely to resolve
   the Git lineage divergence.
8. Desktop E2E remains acceptance work only after the reconciled composition
   passes focused local validation.

## Current incompatibility requiring implementation

The local orchestration implementation constructs
`GenericProjectExecutionComposer(project_execution_application)`, while the
canonical baseline exposes the older
`agent.project.generic_project_execution_composition` composition.

The reconciliation implementation must introduce one canonical adapter boundary
whose dependency is an explicit execution service/interface rather than private
state such as `ProjectExecutionApplicationBoundary._workspace_manager`.

## Acceptance criteria for R1

- Exactly one production Project execution authority remains.
- No direct provider → Workspace mutation path is introduced.
- Generic unprefixed PROJECT intake remains domain-independent.
- Provider-backed planning remains non-mutating and fail-closed.
- Durable materialization remains idempotent/conflict-safe.
- Existing verification/recovery/revision authorities remain reused.
- Existing provider-runtime generalization remains intact.
- Focused reconciliation tests cover authority uniqueness and delegation.
- No changes are made to `main` until the branch is locally validated.

## Explicit non-goals

- No Phase 25.7 E2E claim.
- No Phase 26 definition.
- No deletion of preserved local capabilities.
- No blind cherry-pick of the local Phase 25.7 commit sequence.
## Local validation — 2026-09-29

Focused R1 reconciliation validation completed on the developer machine.

- Focused suite: **50/50 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**.
- `git diff main...HEAD --check`: **PASS**.
- Validation covered generic intent resolution, provider-backed planning, durable materialization, capability/modality routing, generic execution composition, production Project execution application/recovery, TaskRunner composition and R1 authority reconciliation.
- The final recovery test correction aligned the second-process recovery fixture with the existing legacy compatibility resolver; production fail-closed recovery behavior was preserved.
- No local validation result was claimed before this developer-machine run.

Status: **R1 implementation validated locally; documentation closure pending final commit.**
