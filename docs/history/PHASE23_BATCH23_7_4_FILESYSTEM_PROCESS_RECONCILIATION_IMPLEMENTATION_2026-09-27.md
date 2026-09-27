# Phase 23.7.4 — Filesystem / Process Side-Effect Reconciliation — Implementation

**Status:** CLOSED  
**Date:** 2026-09-27  
**Issue:** #239

## 1. Implemented boundary

Batch 23.7.4 implements:

`Durable UNKNOWN → Operation-specific Evidence → EFFECT_PRESENT / EFFECT_ABSENT / EFFECT_UNKNOWN → existing recovery handling`

The implementation is evidence-only. It does not execute operations, retry them, mutate the workspace, terminate/restart processes, or change `OperationOutcome` directly.

## 2. Implementation

- `backend/agent/domain/side_effect_reconciliation.py`
- `backend/tests/test_side_effect_reconciliation.py`

The domain boundary provides:
- exact operation identity binding across project, workspace, task, plan, revision, execution lineage, operation, action, parameter fingerprint and attempt;
- immutable reconciliation results;
- strict filesystem precondition models;
- filesystem reconciliation for `create_file`, `write_file`, `delete_file` and `move_file`;
- bounded postcondition reconciliation for process/command operations.

## 3. Filesystem semantics

Reconciliation follows actual runtime semantics rather than action names.

For create/write, matching final content is attributable only when the available durable precondition establishes the required transition. Missing precondition evidence fails closed as `EFFECT_UNKNOWN`.

For delete, absence is classified as present only when durable precondition evidence establishes that the target existed before the operation. An unchanged pre-operation target is classified as absent.

For move, source and destination are considered together. A pre-existing identical destination is not treated as proof of a move; ambiguous replacement attribution remains `EFFECT_UNKNOWN`.

## 4. Process / command semantics

A normally returned process/command result is already a known durable execution outcome and is not reconciled as UNKNOWN.

After a crash following durable `IN_PROGRESS`, current PID/process-list observations are not treated as historical proof. Without an explicit authoritative postcondition, reconciliation returns `EFFECT_UNKNOWN`.

## 5. Safety invariants

- no execution or retry from reconciliation;
- no workspace mutation;
- stale/mismatched identity fails closed;
- missing precondition evidence never becomes optimistic success;
- ambiguous filesystem state remains UNKNOWN;
- process observation alone does not prove historical execution;
- verification remains separate;
- no arbitrary exactly-once guarantee is introduced;
- `ProjectExecutionLoop` remains the orchestration authority;
- `ActionProtocol → ActionValidator → ActionExecutor` remains the mutation boundary.

## 6. Validation

Developer-machine validation is authoritative.

Focused:
- `python -m unittest tests.test_side_effect_reconciliation tests.test_operation_outcome` — **15/15 PASS**

Regression:
- `python -m unittest tests.test_side_effect_reconciliation tests.test_operation_outcome tests.test_durable_operation_execution tests.test_project_execution_loop tests.test_durable_operation_intent tests.test_action_side_effect_classification tests.test_project_execution_application` — **51/51 PASS**

Additional:
- `python -m compileall agent tests` — **PASS**
- `git diff --check` — **PASS**
- `git diff main...HEAD --check` — **PASS**
- `git status --short` — **clean**

Validated implementation head: `eaf613ee9b591f25b5bad08e441c0ab2cb306169`.

## 7. Validation-driven hardening

Local validation caught two attribution issues before closure:
1. absent durable filesystem precondition could otherwise allow attribution from final state alone;
2. a move with a pre-existing identical destination could otherwise be misclassified as present.

Both were corrected and covered by regression tests.

## 8. Scope boundary

This batch does not introduce rollback, transactional filesystem semantics, distributed transactions/locks, process resurrection/checkpointing, automatic retry policy, a new recovery engine, scheduler, executor or verifier, concurrent reconciliation, or unrelated Desktop/API changes.

**Status: CLOSED — implementation, local validation and documentation closure complete.**
