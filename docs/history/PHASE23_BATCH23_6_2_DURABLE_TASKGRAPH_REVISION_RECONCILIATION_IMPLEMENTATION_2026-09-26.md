# Phase 23.6.2 — Durable TaskGraph Revision Reconciliation — Implementation

## Status

**IMPLEMENTED — local developer-machine validation pending.**

## Scope

This batch implements the deterministic, pure reconciliation boundary between the existing canonical old `TaskGraph` and a candidate new `TaskGraph`.

## Repository-grounded implementation

Added:

- `backend/agent/domain/task_graph_revision_reconciliation.py`
- `backend/tests/test_task_graph_revision_reconciliation.py`

The implementation introduces:

- immutable `TaskSemanticFingerprint`;
- `TaskReconciliationClassification` with `UNCHANGED`, `MODIFIED`, `DEPENDENCY_CHANGED`, `REMOVED`, `ADDED`;
- immutable `TaskReconciliation`;
- immutable `TaskGraphReconciliationResult`;
- pure `TaskGraphRevisionReconciliationBoundary.reconcile()`.

## Classification contract

The implementation uses the repository-defined semantic fields: task id for relation identity; mission/project scope; title; description; acceptance criteria; and dependencies.

`Task.status` is intentionally excluded from the semantic fingerprint because it is execution state.

Dependency-only changes are classified as `DEPENDENCY_CHANGED`, not `MODIFIED`.

Classification is deterministic and mutually exclusive.

## Evidence semantics

Only `UNCHANGED` tasks are eligible to preserve existing verification evidence.

`MODIFIED` and `DEPENDENCY_CHANGED` tasks are explicitly marked as evidence-invalidating.

`ADDED` and `REMOVED` tasks do not claim preserved evidence.

The implementation does not mutate durable execution state; later Phase 23.6 batches must materialize the reconciled durable state before resumed execution.

## Safety / authority boundary

The boundary preserves mission/project graph identity and relies on the existing `TaskGraph` constructor for dependency/reference/acyclicity validation.

It performs no planner execution, scheduling, task/provider/process execution, verification, recovery, workspace mutation, UI behavior or API behavior.

## Focused regression coverage

The new tests cover all five classifications, deterministic repeated reconciliation, execution-status exclusion, evidence preservation/invalidation, added/removed evidence behavior, mission identity rejection and project identity rejection.

## Validation

Local validation has not yet been performed by the developer machine for this implementation.

Required commands:

```bash
python -m unittest tests.test_task_graph_revision_reconciliation

python -m compileall agent tests

git diff main...HEAD --check

git status --short
```

GitHub Actions is not acceptance evidence.

## Next step

Run the focused test, compileall and diff-check locally. If they pass, record the exact evidence, then audit whether the implementation satisfies the remaining 23.6.2 boundary requirements before closing the batch.