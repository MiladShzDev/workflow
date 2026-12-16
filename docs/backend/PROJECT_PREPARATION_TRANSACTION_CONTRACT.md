# Project Preparation Transaction Contract

## Status

Phase 23 — Batch 23.1

## Purpose

ProjectPreparationTransaction is the atomic preparation boundary between an admitted ProjectBootstrapPlan and a project lifecycle state that is READY for downstream execution.

It composes existing authorities only:

- WorkspaceManager owns project workspace creation/removal and workspace identity checks.
- ProjectManager owns durable project metadata.
- ProjectLifecycleComposer owns lifecycle transitions.

The transaction does not own planning, TaskGraph construction, provider routing, Action execution, verification, recovery, replan or application execution.

## Input

The transaction accepts:

- ProjectBootstrapPlan
- ProjectLifecycleState whose stage is PLANNED
- matching project_id and workspace_id

Identity mismatch fails before mutation.

## Commit semantics

For create_workspace=True, preparation performs:

1. capture the existing project metadata snapshot;
2. determine whether the project workspace already exists;
3. create or reuse the identity-validated project workspace;
4. write canonical bootstrap metadata;
5. transition lifecycle PLANNED → BOOTSTRAPPING → READY.

A successful result reports the workspace path, whether the workspace was newly created, project initialization, and READY lifecycle state.

## Rollback semantics

If any preparation mutation fails:

- project metadata is restored to its exact pre-transaction snapshot;
- a workspace created by this transaction is removed;
- a pre-existing workspace is never removed;
- lifecycle is returned as FAILED from the transaction's bootstrapping state.

If rollback itself fails, ProjectPreparationTransactionError is raised. The transaction never reports success after an incomplete rollback.

## Idempotency / collision behavior

Existing project workspaces are identity-checked by WorkspaceManager. A path collision with a different project/workspace identity fails closed.

Existing project metadata is snapshotted before mutation and restored on failure.

## Security

Rollback deletion is permitted only through WorkspaceManager.delete_project_workspace(), which:

- validates project/workspace identifiers;
- rejects unsafe workspace roots and symlink roots;
- reads and verifies .myagent/project.json;
- deletes only the validated project workspace root.

The transaction does not perform arbitrary filesystem deletion.

## Compatibility

ProjectBootstrapIntegrator.initialize_project() remains the public preparation integration boundary and now delegates its mutation sequence to ProjectPreparationTransaction.

The existing ProjectBootstrapIntegrator.bootstrap() explicit-workspace compatibility path is unchanged in Batch 23.1.

## Validation contract

Minimum direct validation:

- successful preparation commits workspace + metadata + READY;
- metadata failure rolls back newly created workspace and metadata;
- rollback failure is fail-closed and never returned as a successful preparation.

Local developer-machine validation is authoritative.
