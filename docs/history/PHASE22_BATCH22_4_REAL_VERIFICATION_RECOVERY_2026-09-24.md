# Phase 22 Batch 22.4 — Real Verification + Failure / Recovery Acceptance — 2026-09-24

## Scope

Batch 22.4 proves the real negative execution path through production ProjectExecutionApplication and ProjectExecutionLoop, including deterministic process failure, bounded retry/replan recovery, verification failure and persisted terminal evidence.

PR: #222
Validated implementation head: `c6e4b7bf8cdbbf23f6fe05deb04704db5e0795a7`
Squash merge to `main`: `cbea06d109f5f7633d2da91eda6b2d882af660ec`

## Acceptance boundary

The acceptance uses production intent integration, project mission initialization, ProjectExecutionApplication, ProjectExecutionLoop, canonical Action/Workspace/Process authorities, real Flutter execution, Diagnosis/Recovery/Replan integration and persisted ProjectExecutionState.

The deterministic failure is induced by creating `counter` as a real file before `flutter create counter`. This removes dependency on external pub.dev authorization state and forces a reproducible workspace conflict.

No mocks or substitutions were used for ProjectExecutionLoop, ActionExecutor, ProcessAction, state persistence or the recovery loop.

## Production contract verified

The repository's recovery contract emits:

1. retry
2. retry
3. replan

When the bounded recovery budget is exhausted, this execution-loop boundary fails closed with project/task status `failed` and verification status `failed`. Replan is emitted as an immutable recovery request; planner replan execution is outside this boundary.

## Local acceptance evidence

Command:

```bash
export MYAGENT_REAL_PRODUCT_ACCEPTANCE=1
python -m unittest tests.test_real_verification_recovery_acceptance
```

Result:

```
.
----------------------------------------------------------------------
Ran 1 test in 1.238s

OK
```

Evidence verifies deterministic real failure, real process execution, three bounded recovery decisions, one replan emission, terminal failed/failed state, diagnostic evidence, persisted counters/state and cleanup.

The scheduler timing diagnostic in the output was informational and did not affect test success.

GitHub Actions is not acceptance evidence.

Status: **PASS — Batch 22.4 validated locally and merged to `main`.**
