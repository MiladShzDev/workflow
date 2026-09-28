# Phase 24.5.3.6 — Revision Workspace Mutation / Reconciliation Integration — First Slice — 2026-09-28

## Purpose

این slice مرز admission بین Revision متعهدشده و mutationهای Workspace را تثبیت می‌کند، بدون اینکه authority جدیدی برای اجرای filesystem ایجاد شود.

## Canonical boundary

```text
COMMITTED Revision
      ↓
ProjectRevisionExecutionActivation
      ↓
Revision Workspace Mutation Boundary
      ↓
ActionProtocol
      ↓
(existing ActionValidator)
      ↓
(existing ActionExecutor)
      ↓
Workspace
```

## Implemented

Added:

- `backend/agent/domain/project_revision_workspace_mutation.py`
- `backend/tests/test_project_revision_workspace_mutation.py`

Exported through:

- `backend/agent/domain/__init__.py`

The new boundary:

- accepts only a `COMMITTED` revision;
- requires an exact `ProjectRevisionExecutionActivation`;
- binds project, workspace, revision and resulting project version exactly;
- accepts only workspace-mutation Action types: `create_file`, `write_file`, `delete_file`, `move_file`, `create_directory`;
- canonicalizes actions through `ActionProtocol.normalize_many_strict()`;
- rejects malformed/non-canonical/duplicate actions;
- does not execute actions;
- does not mutate the filesystem;
- does not bypass `ActionValidator` or `ActionExecutor`.

## Security / authority constraints

This slice deliberately does not interpret arbitrary provider output as a mutation command and does not create a second filesystem authority.

Workspace path containment, symlink protection and runtime mutation remain enforced by the existing WorkspaceManager/FileSystemManager + ActionValidator/ActionExecutor chain.

## Acceptance coverage added

- exact committed revision binding;
- rejection of non-COMMITTED revision;
- cross-project target rejection;
- rejection of non-mutating actions;
- rejection of structurally malformed actions during canonical admission, including unexpected action parameters.

Path containment and traversal protection are intentionally not duplicated here; those remain runtime workspace-validation responsibilities of the existing `ActionValidator`/workspace authority.

## Out of scope for this slice

- actual filesystem mutation execution;
- rollback/transactional filesystem semantics;
- automatic regeneration;
- provider-generated mutation planning;
- task execution;
- verification execution;
- new workspace persistence authority.

## Status

Implementation slice complete and developer-machine validated as part of the Phase 24.5.3.6 focused/regression suite.

Validation evidence:

- **120/120 PASS**;
- `python -m compileall agent tests` PASS;
- `git diff --check` PASS;
- `git diff main...HEAD --check` PASS;
- unrelated pre-existing local working-tree changes preserved untouched.

Batch 24.5.3.6 remains **OPEN** because this first slice establishes only the admission boundary; the existing workspace mutation/reconciliation execution path still needs integration proof.
