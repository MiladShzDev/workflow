# Phase 15 — Diagnosis Contract

## Scope

This is the second bounded Phase 15 boundary after VerificationEngine. It classifies an already-structured execution/verification outcome without deciding how recovery should occur.

The boundary does **not** retry, replace providers, mutate TaskGraph, persist state, inspect credentials, mutate Workspace/filesystem, or bypass the canonical Action pipeline.

## Contract

`Execution outcome + optional VerificationResult → DiagnosisEngine → DiagnosisResult`

### Identity

DiagnosisInput carries `mission_id`, `project_id`, and `task_id`. If a supplied VerificationResult has a different identity, DiagnosisEngine returns `DIAGNOSIS_BLOCKED`.

### Execution status

The adapter-neutral execution status is one of:

- `COMPLETED`
- `BLOCKED`
- `FAILED`
- `CANCELLED`

Provider-specific orchestration types are intentionally not imported into the domain contract. A later integration adapter can translate existing Phase 14 outcomes into this boundary without creating a second provider-selection authority.

### Classification

- `NONE` — execution completed and verification succeeded.
- `EXECUTION_FAILED` — execution reached terminal failure.
- `EXECUTION_BLOCKED` — execution could not proceed safely.
- `CANCELLED` — execution was cancelled.
- `VERIFICATION_FAILED` — execution completed but acceptance verification failed.
- `VERIFICATION_BLOCKED` — execution completed but verification could not safely decide.
- `DIAGNOSIS_BLOCKED` — diagnosis input is incomplete or inconsistent.

The classifier is deterministic and intentionally does **not** emit retryability, provider-selection, recovery action, or replan decisions. Those decisions belong to a later bounded RecoveryManager contract.

### Fail-closed rules

A completed execution without a VerificationResult is `DIAGNOSIS_BLOCKED`. Identity mismatch between DiagnosisInput and VerificationResult is `DIAGNOSIS_BLOCKED`. Malformed enum/type input is rejected during contract construction.

## Explicit non-responsibilities

DiagnosisEngine must not:

- select or replace providers;
- execute provider requests;
- retry or recover;
- mutate TaskGraph;
- persist results;
- mutate Workspace/filesystem state;
- inspect credentials/secrets;
- bypass `ActionProtocol → ActionValidator → ActionExecutor`;
- introduce unbounded loops or scheduling.
