# Phase 24.5.3.5 — Durable Revision Activation Integration with Existing Execution Persistence / ProjectExecutionLoop — 2026-09-28

## Scope

Integrate an already committed project revision with the existing durable project execution-state persistence and `ProjectExecutionLoop` without introducing a parallel execution authority.

## Implementation

Added:

- `backend/agent/project/project_revision_execution_activation.py`
- `backend/tests/test_project_revision_execution_activation.py`
- integration coverage in `backend/tests/test_project_execution_loop.py`

Extended:

- `backend/agent/domain/project_revision_execution_orchestration.py`
- `backend/agent/domain/project_execution_loop.py`

The durable activation boundary:

- requires an exact committed-revision activation contract;
- requires the current durable execution state to be `PAUSED`;
- enforces exact project/workspace/plan/model/version/revision/lineage and operation binding;
- persists activation through the existing pending-activation state mechanism;
- activates the pending revision through the existing execution-state persistence path;
- treats an exact already-active retry as idempotent;
- rejects conflicting pending activation and stale parent-version activation fail-closed;
- supports recovery of an exact pending activation after a fresh persistence-store instance.

The existing `ProjectExecutionLoop` remains the sole execution authority. It consumes the durable activation and continues scheduling/execution against the committed revision. No new scheduler, task executor, verification executor or workspace mutation authority was introduced.

## Canonical boundary

```text
COMMITTED Revision
      ↓
Revision Execution Orchestration Contract
      ↓
Durable Revision Activation Boundary
      ↓
Existing Execution-State Persistence
      ↓
Existing ProjectExecutionLoop
      ↓
Task Scheduling / Execution / Verification
```

## Failure and recovery semantics

- Exact activation retry after durable activation is idempotent.
- A pending activation with a mismatched operation/model/identity is rejected.
- A stale current project version is rejected before activation.
- A pending activation can be recovered using a fresh execution-state store instance.
- The loop consumes the activated version/revision and leaves no pending activation after successful execution.

## Validation

Developer-machine validation supplied for this batch:

- **115/115 tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff --check` — PASS
- `git diff main...HEAD --check` — PASS
- `git status --short` showed only unrelated pre-existing developer changes.

## Commit

Validated implementation/test head:

`0518c67a7b311bf0fe632899f085b516bfd53282`

## Status

**PASS — Batch 24.5.3.5 accepted locally and documentation-closed.**

## Next bounded slice

**Batch 24.5.3.6 — Revision Workspace Mutation / Reconciliation Integration.**

This next slice must connect the committed revision state snapshot to the existing workspace mutation/reconciliation authority while preserving the canonical Action/Workspace boundaries and avoiding a second execution or filesystem mutation authority.