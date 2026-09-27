# Phase 23.7.6 — Production Crash Acceptance

**Date:** 2026-09-27
**Issue:** #243
**Status:** IMPLEMENTATION IN PROGRESS — local production acceptance pending

## 1. Purpose

این Batch مرز acceptance واقعی Phase 23.7 را می‌بندد: اثبات اینکه production composition موجود در یک crash واقعی، operation را پیش از side effect به‌صورت durable در `IN_PROGRESS` ثبت می‌کند، پس از crash/recreation همان operation را به `UNKNOWN` می‌رساند، evidence واقعی را بدون اجرای مجدد reconcile می‌کند و نتیجه را از مسیر canonical `ProjectExecutionLoop` ادامه می‌دهد یا fail-closed متوقف می‌کند.

## 2. Canonical acceptance path

`real production application → DurableOperationExecutionBoundary → ActionProtocol/Validator/Executor → real side effect → process crash → process recreation → durable UNKNOWN → real operation-specific evidence reconciliation → ProjectExecutionLoop → verification/recovery/terminal handling`

## 3. Required evidence

### Positive filesystem path
- real production composition;
- real file mutation;
- durable `IN_PROGRESS` before mutation;
- induced process crash after the mutation and before terminal outcome;
- recreated process discovers the same durable operation as `UNKNOWN`;
- authoritative filesystem precondition/postcondition proves `EFFECT_PRESENT`;
- canonical loop does not execute the operation again;
- existing verification/terminal handling completes.

### Negative / absent path
- real production composition;
- crash window with no established side effect;
- recreated process reaches the same durable operation;
- evidence proves `EFFECT_ABSENT`;
- continuation uses existing bounded recovery policy;
- operation identity/attempt is preserved and no unsafe reset occurs.

### Ambiguous path
- evidence cannot prove whether the side effect occurred;
- result is `EFFECT_UNKNOWN`;
- canonical loop remains BLOCKED/fail-closed;
- no Action/Process is re-executed.

## 4. Production composition requirement

The acceptance must exercise the real `ProjectExecutionApplication` / composition root and canonical `ProjectExecutionLoop`. Test doubles may be used only where required to deterministically induce the crash boundary; they must not replace the durable stores, reconciliation evidence boundary, lifecycle state or canonical orchestration path being accepted.

A synthetic reconciler that always returns a chosen effect is not acceptance evidence.

## 5. Identity and lineage

The accepted operation must preserve:
`project_id, workspace_id, task_id, plan_id, plan_revision_id, execution_lineage_id, operation_id, action_name, parameters_fingerprint, attempt`.

Stale or mismatched evidence must fail closed.

## 6. Safety invariants

- no duplicate execution after authoritative `EFFECT_PRESENT`;
- no automatic retry for `EFFECT_UNKNOWN`;
- no reconciliation mutation;
- no shell/process execution merely to inspect evidence;
- ActionProtocol/Validator/Executor remain mutation authority;
- ProjectExecutionLoop remains orchestration authority;
- verification remains distinct from reconciliation;
- no claim of exactly-once arbitrary external execution.

## 7. Non-goals

Distributed transactions/2PC, distributed locks, provider failover, concurrent crash recovery, process resurrection, generic filesystem rollback, step-level checkpointing, new executor/scheduler/verifier/recovery engine, Desktop/API changes unless concretely required.

## 8. Implementation status

Slices A–C are implemented. Slice D real production filesystem crash acceptance is implemented and awaiting local validation; batch closure remains pending.

## 8. Acceptance authority

Local developer-machine execution is authoritative. GitHub Actions is not acceptance evidence.

## 9. Closure

Batch closes only after reproducible local production crash evidence, focused and relevant regression tests, compile validation, diff validation, documentation sync and clean repository state are recorded.
