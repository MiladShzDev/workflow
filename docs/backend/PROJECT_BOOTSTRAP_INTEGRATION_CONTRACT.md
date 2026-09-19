# Phase 16 — Batch 7: Project Bootstrap Integration Contract

## Status

Batch 7 defines the bounded integration boundary that turns the Phase 12 `ProjectBootstrapPlan` into an explicit project/workspace bootstrap result.

This contract closes the remaining Phase 16 gap without turning the lifecycle composer, ProjectManager, or WorkspaceManager into a God Object.

## Scope

The integration boundary coordinates only existing project/workspace authorities:

- Phase 12 `ProjectBootstrapPlan` / `ProjectBootstrapRequest`;
- `ProjectLifecycleComposer` for lifecycle transitions;
- `WorkspaceManager` for workspace creation/configuration;
- `ProjectManager` / `ProjectContext` for project metadata initialization.

Canonical flow:

```text
ProjectBootstrapPlan
        ↓
ProjectBootstrapIntegration
        ↓
WorkspaceManager + ProjectManager
        ↓
explicit BootstrapResult
        ↓
ProjectLifecycleComposer.complete_bootstrap(...)
        ↓
READY / FAILED
```

The integration boundary is synchronous, deterministic and explicitly invoked by its caller.

## Identity

The lifecycle identity remains exactly:

```text
(project_id, workspace_id)
```

The `workspace_id` is an opaque stable identity. It is **not** interpreted as a filesystem path.

Because the existing Phase 12 `ProjectBootstrapPlan` contains no filesystem path, a caller that requests workspace creation must explicitly provide the intended `workspace_path` to the integration boundary. The plan itself remains unchanged.

The integration boundary must reject:

- empty or invalid workspace paths;
- lifecycle/project identity mismatch;
- bootstrap plans whose project identity does not match the lifecycle state;
- attempts to bootstrap a lifecycle state other than `PLANNED`.

## Workspace authority

Workspace creation belongs to `WorkspaceManager`, not to the lifecycle composer or ProjectManager.

The creation operation must:

1. validate the requested path using the same workspace security boundary used by `set_workspace`;
2. reject the workspace path itself or any non-platform-alias parent component that is a symlink;
3. reject an existing path rather than silently reusing or replacing it;
4. create only the requested workspace directory;
5. configure the created workspace through the existing WorkspaceManager boundary;
6. return the canonical resolved workspace path.

No provider, lifecycle object, project context, or API handler may create the workspace directly.

If `create_workspace=False`, the integration boundary must not create a directory. It may validate/configure a caller-supplied existing workspace through `WorkspaceManager`.

## Project initialization authority

Project metadata initialization remains owned by `ProjectManager` / `ProjectContext`.

The bootstrap integration may initialize only bounded project metadata required by the bootstrap request:

- project name;
- workspace identity;
- mission identity;
- normalized objective.

It must not create tasks, mutate TaskGraph/ProjectPlan state, select providers, execute commands, generate code, or persist raw provider output.

Project identity must remain isolated from filesystem paths; project IDs must not be used as unvalidated filesystem paths.

## Lifecycle composition

The integration boundary does not own the lifecycle state machine.

On successful bootstrap preparation:

```text
PLANNED → BOOTSTRAPPING → READY
```

On an explicit bootstrap failure:

```text
PLANNED → BOOTSTRAPPING → FAILED
```

The transition to `BOOTSTRAPPING` remains owned by `ProjectLifecycleComposer.bootstrap(...)`.

The final transition is delegated to `ProjectLifecycleComposer.complete_bootstrap(...)` after the integration authority has a concrete result.

The integration boundary must not retry, auto-resume, schedule, or run a recovery loop.

## Result contract

A bootstrap result must contain only bounded metadata:

- project_id;
- workspace_id;
- workspace_path (canonical resolved path when available);
- whether workspace creation was requested;
- whether workspace creation occurred;
- project metadata initialization status;
- success/failure status;
- a bounded non-secret failure reason when unsuccessful.

It must not contain:

- credentials;
- access tokens;
- cookies;
- provider session data;
- raw LLM output;
- source-file contents;
- arbitrary filesystem listings;
- command output;
- secrets.

## Idempotency and failure behavior

The integration boundary must fail closed on invalid identity or invalid filesystem state.

A second bootstrap attempt must not silently replace an existing workspace.

An already initialized project/workspace pair must not be silently rebound to a different workspace identity.

No automatic retry or compensation loop is introduced by Batch 7. If a multi-step bootstrap operation fails after a partial mutation, the caller receives an explicit failure result and the integration must not conceal the partial state.

## Explicit non-goals

Batch 7 does not introduce:

- automatic resume;
- background scheduling;
- retry/recovery loops;
- provider selection or session restoration;
- credential handling;
- TaskGraph/ProjectPlan mutation;
- build/test/lint/format execution;
- verification;
- artifact content persistence;
- a second lifecycle authority;
- direct provider/filesystem mutation;
- autonomous loops;
- new API endpoints unless a later integration requirement proves one necessary.

## Acceptance criteria

- [ ] Bootstrap integration contract exists.
- [ ] Workspace creation remains owned by WorkspaceManager.
- [ ] Project metadata initialization remains owned by ProjectManager/ProjectContext.
- [ ] `workspace_id` remains distinct from filesystem path.
- [ ] Workspace creation requires an explicit caller-supplied path.
- [ ] Lifecycle transitions remain delegated to ProjectLifecycleComposer.
- [ ] Identity mismatches fail closed.
- [ ] Existing workspace paths are not silently replaced.
- [ ] No retry, scheduling, provider selection, command execution, verification, or autonomous loop is introduced.
- [x] Focused tests cover creation, reuse, identity mismatch, failure, and no-mutation paths.
- [x] Full backend regression passes.
- [x] Compileall passes.
- [x] `git diff --check` passes.
- [x] Validation evidence is recorded after user-local validation.


## Validation Status

Batch 7 was locally validated on 2026-09-19. See `docs/history/PHASE16_BATCH7_PROJECT_BOOTSTRAP_INTEGRATION_VALIDATION_2026-09-19.md`.
