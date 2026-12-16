# Production Crash Acceptance Contract

**Phase:** 23.7.6
**Status:** Accepted — Batch 23.7.6 production crash acceptance passed locally
**Issue:** #243

## Canonical boundary

`Real production composition → durable operation execution → real side effect → crash/recreation → durable UNKNOWN → evidence reconciliation → canonical ProjectExecutionLoop`

## Acceptance rules

1. Durable `IN_PROGRESS` must exist before the accepted side effect begins.
2. Crash after `IN_PROGRESS` and before terminal outcome must not create a fresh operation identity.
3. Recreated production runtime must discover the same unresolved operation.
4. Filesystem evidence must use the real operation precondition/postcondition contract and classify only `EFFECT_PRESENT`, `EFFECT_ABSENT` or `EFFECT_UNKNOWN`.
5. `EFFECT_PRESENT` must prevent duplicate execution and continue through existing verification/state machinery.
6. `EFFECT_ABSENT` may continue only through existing canonical recovery policy.
7. `EFFECT_UNKNOWN` must remain BLOCKED/fail-closed.
8. Reconciliation must not execute or mutate.
9. Identity/lineage mismatch must fail closed.
10. The accepted path must traverse the real production composition and canonical ProjectExecutionLoop.

## Evidence requirements

Acceptance evidence must identify the operation, durable outcome state before crash, process recreation, observed side-effect evidence, reconciliation classification, canonical loop result and final lifecycle/verification state.

A test that directly injects `EFFECT_PRESENT`/`EFFECT_ABSENT` without exercising real production evidence is regression coverage, not production acceptance.

## Boundary

This contract does not provide distributed atomicity or exactly-once arbitrary external effects. It does not introduce a new recovery engine or replace existing mutation, verification or orchestration authorities.

## Validation

Local developer-machine validation is authoritative.
