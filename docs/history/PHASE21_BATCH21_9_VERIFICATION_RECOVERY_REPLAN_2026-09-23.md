# Phase 21 Batch 21.9 — Verification / Recovery / Replan Integration

Date: 2026-09-23

## Scope

Integrate the existing Verification → Diagnosis → bounded Recovery/Replan contracts into the Phase 21 project execution loop without introducing a new planner, provider, Workspace, scheduler or Action authority.

## Implementation

- Execution and verification failures enter the existing `VerificationDiagnosisRecoveryLoop`.
- Retry is bounded by the existing `RecoveryPolicy` and re-enters the same Task execution boundary.
- Recovery/replan counters are persisted in `ProjectExecutionState`.
- Recovery-budget exhaustion emits the existing immutable `TaskReplanRequest` through `RecoveryIntegrationBoundary`.
- Planner replan is not executed by this batch.
- Terminal `FAILED`/`BLOCKED` outcomes stop downstream scheduler work.
- Completed recovery preserves recovery/replan counters in terminal project state.

## Validation

Command:

```bash
python -m unittest \
  tests.test_project_execution_loop \
  tests.test_verification_diagnosis_recovery_loop \
  tests.test_project_task_routing \
  tests.test_project_executable_operation \
  tests.test_project_execution_model \
  tests.test_project_execution_state

python -m compileall -q agent api core main.py

git diff --check
```

Result:

- **44/44 tests PASS**
- **compileall PASS**
- **git diff-check PASS**

Validated implementation head: `8c42e4726165bcc55d12ae920c9274164b80b5de`.

## Acceptance boundary

Batch 21.9 establishes bounded recovery/replan integration into the execution loop. It does **not** claim planner replan execution. The emitted replan request remains for the existing planner boundary to consume in a later composition/acceptance slice.

Status: **PASS — implementation and local validation complete; merge pending.**
