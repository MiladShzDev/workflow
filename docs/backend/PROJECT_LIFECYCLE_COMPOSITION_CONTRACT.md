# Phase 16 — Batch 6: Project Lifecycle Composition Contract

## Status

Batch 6 defines the bounded composition boundary across the lifecycle contracts delivered by Batches 1–5.

The composer coordinates existing authorities; it does not replace any of them.

## Scope

The composition boundary connects:
- validated `ProjectLifecycleState` / `ProjectLifecycleCheckpoint`;
- the bounded `ProjectLifecycleExecutor`;
- `ProjectLifecycleCheckpointStore`;
- the bounded `ArtifactManager`;
- the existing `ProjectVerificationIntegrator`;
- the Phase 12 `ProjectBootstrapPlan` as an explicit external bootstrap intent.

Canonical flow:

ProjectBootstrapPlan → external bootstrap authority → BOOTSTRAPPING → READY → bounded project operation → READY / FAILED → optional artifact metadata registration → verification → COMPLETED / FAILED, with explicit checkpoint persistence.

## Composition API

The composer is a deterministic, synchronous boundary with these responsibilities:
1. Validate project/workspace identity consistency.
2. Accept an explicit bootstrap plan and expose the lifecycle transition to `BOOTSTRAPPING`.
3. Accept an explicit external bootstrap completion and transition `BOOTSTRAPPING → READY`.
4. Delegate BUILD/TEST/LINT/FORMAT to `ProjectLifecycleExecutor`.
5. Persist checkpoints only when the caller explicitly supplies a checkpoint; persistence never resumes work automatically.
6. Register artifact metadata only through the existing `ArtifactManager`.
7. Delegate verification to `ProjectVerificationIntegrator`.
8. Return immutable composition results without introducing a second execution or verification authority.

## Bootstrap boundary

Phase 12.5 provides `ProjectBootstrapPlan`, but repository evidence shows that it is a pure contract and does not implement workspace creation.

Therefore Batch 6 must not invent a bootstrap executor.

The composer may validate and transition the lifecycle to `BOOTSTRAPPING`, but `READY` is reachable only after the caller explicitly reports that the external bootstrap authority completed successfully. No Workspace mutation is performed by the composer.

`create_workspace=True` remains an intent signal; it is not interpreted as permission to create a Workspace.

## Checkpoint boundary

Checkpoint persistence is explicit:
- callers may persist a validated checkpoint;
- callers may load/delete checkpoints through the composition boundary;
- loading a checkpoint never executes or resumes an operation;
- the composer never reconstructs provider sessions, credentials, processes, TaskGraph state or filesystem content from a checkpoint.

## Artifact boundary

Artifact registration remains owned by `ArtifactManager`.

The composer may expose registration for the current project identity, but it must not:
- read artifact content itself;
- create a second filesystem authority;
- persist artifact content;
- treat a digest as execution authorization.

## Verification boundary

Verification remains owned by `ProjectVerificationIntegrator`.

The composer only supplies the existing `Task` and `VerificationInput`; it does not produce evidence, execute verification commands, select providers or mutate tasks.

## Identity invariants

Every composed operation must preserve the exact `(project_id, workspace_id)` identity.

Reject:
- mismatched lifecycle identity;
- mismatched artifact manager identity;
- mismatched bootstrap plan identity;
- mismatched verification task project identity.

## Explicit non-goals

Batch 6 does not introduce:
- automatic resume;
- scheduling/background workers;
- retry/recovery loops;
- process reattachment;
- provider selection or session restoration;
- credential handling;
- TaskGraph or ProjectPlan mutation;
- Workspace creation or mutation;
- a second execution engine;
- a second verification engine;
- artifact content persistence;
- autonomous lifecycle loops.

## Acceptance criteria

- [ ] composition boundary exists with focused tests;
- [ ] bootstrap is represented only as an external authority boundary;
- [ ] operation execution delegates to `ProjectLifecycleExecutor`;
- [ ] checkpoint persistence delegates to `ProjectLifecycleCheckpointStore`;
- [ ] artifact metadata delegates to `ArtifactManager`;
- [ ] verification delegates to `ProjectVerificationIntegrator`;
- [ ] identity mismatches fail closed;
- [ ] no automatic resume or hidden side effects are introduced;
- [ ] focused tests pass;
- [ ] full backend regression passes;
- [ ] compileall passes;
- [ ] `git diff --check` passes;
- [ ] validation evidence is recorded after user-local validation.