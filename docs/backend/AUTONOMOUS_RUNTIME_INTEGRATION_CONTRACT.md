# Phase 15 — Runtime Integration Boundary Contract

## Scope

This contract connects a real Phase 14 ProviderOrchestrationResult to the existing Phase 15 one-shot lifecycle.

Canonical flow:

    Phase 14 ProviderRuntimeCoordinator
             ↓
    ProviderOrchestrationResult
             ↓
    AutonomousRuntimeIntegration
             ↓
    AutonomousExecutionLifecycle
             ↓
    Verify → Diagnose → Recover
             ↓
    NONE/BLOCKED | RETRY intent | REPLAN intent

## Rules

- request_id and task_id are preserved exactly across the boundary.
- ProviderOrchestrationStatus maps deterministically to DiagnosisExecutionStatus.
- COMPLETED requires explicit structured VerificationEvidence.
- Non-completed execution rejects verification evidence.
- Verification is performed only by VerificationEngine.
- Recovery is performed only by RecoveryManager.
- RETRY produces a typed Phase 14 retry intent; this boundary does not execute it.
- REPLAN produces a typed Phase 13 replan intent; this boundary does not execute or mutate a plan.
- Provider selection remains exclusively inside Phase 14 TaskRouter.
- The boundary does not select providers, execute providers, retry, replan, schedule, persist, or mutate Workspace/TaskGraph/ProjectPlan.
- Malformed types and identity mismatches fail closed.

## Status Mapping

| Phase 14 | Phase 15 |
|---|---|
| completed | COMPLETED |
| failed | FAILED |
| blocked | BLOCKED |
| cancelled | CANCELLED |

## Validation Target

- completed → verification;
- failed → retry intent;
- retry budget exhaustion → replan intent;
- blocked/cancelled terminal behavior;
- missing/invalid verification evidence;
- identity mismatch;
- explicit retry/replan attempt indexes.
