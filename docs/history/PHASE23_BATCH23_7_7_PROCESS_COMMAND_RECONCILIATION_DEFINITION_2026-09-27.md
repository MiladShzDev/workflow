# Phase 23.7.7 — Command Filesystem-Effect Reconciliation & Production Crash Acceptance

**Status:** CLOSED — implemented and locally validated
**Date:** 2026-09-27
**Issue:** #244

## 1. Audit finding

The implementation audit narrows the original Phase 23.7 gap substantially.

ProcessAction executes only flutter/dart through ProcessManager; after a crash there is no durable historical process identity or repository-owned postcondition that can prove that a prior process invocation completed. PID/process-list state and runtime output are not sufficient historical evidence. Therefore generic process reconciliation remains intentionally EFFECT_UNKNOWN and fail-closed.

CommandAction uses CommandExecutor, whose bounded allow-list contains both observational commands and filesystem-mutating touch/mkdir. The latter have a potentially authoritative filesystem postcondition, but only if the command's target precondition is durably captured before execution. This is the concrete implementable gap.

Therefore this slice is narrowed to filesystem-mutating command effects (touch and mkdir). Generic commands and all process actions remain fail-closed unless a future explicit authoritative postcondition contract is introduced.

## 2. Target

Establish a narrow production reconciliation boundary for explicitly supported command-side filesystem effects:

durable UNKNOWN → authoritative filesystem postcondition evidence + durable precondition → EFFECT_PRESENT / EFFECT_ABSENT / EFFECT_UNKNOWN → existing ProjectExecutionLoop recovery handling

## 3. Supported operations

Only these command forms are candidates:
- command: touch <workspace-relative-target>
- command: mkdir <workspace-relative-target>

The target syntax must be parsed and validated using the existing CommandExecutor/workspace safety rules. No shell composition is introduced.

All other command forms remain fail-closed after crash.
All process actions remain fail-closed after crash because no authoritative historical postcondition exists in the current repository.

## 4. Evidence authority

The observer must:
- use the existing FileSystemManager workspace authority;
- be non-mutating;
- never execute or retry the command;
- never invoke ProcessManager;
- be bound to the same project, workspace, task, plan revision, lineage and operation identity;
- compare observed state against a durable precondition captured before the command.

For touch, presence alone is insufficient when the target already existed before execution; the precondition must establish that the target was absent before the operation for an unambiguous EFFECT_PRESENT result.

For mkdir, the same principle applies: an already-existing directory cannot be attributed to the crashed command without a durable absent precondition.

## 5. Recovery semantics

- EFFECT_PRESENT: preserve the recovered operation identity/attempt and prevent duplicate execution.
- EFFECT_ABSENT: return control to the existing bounded recovery policy.
- EFFECT_UNKNOWN: fail closed; never silently retry.
- Missing, conflicting, stale or malformed evidence remains UNKNOWN or is rejected according to the existing identity-validation contract.

## 6. Canonical ownership

- ActionProtocol → ActionValidator → ActionExecutor remains the only mutation/execution authority.
- CommandExecutor remains the command mutation authority.
- DurableOperationExecutionBoundary remains the durable operation/outcome boundary.
- reconciliation remains evidence-only.
- ProjectExecutionLoop remains the sole project orchestration authority.
- verification remains separate from reconciliation.

No new executor, scheduler, verifier, recovery engine, process manager or execution loop is introduced.

## 7. Scope

1. Capture a durable filesystem precondition for supported command: touch and command: mkdir operations.
2. Define an explicit command-effect evidence contract and identity binding.
3. Integrate it through the existing durable reconciliation boundary.
4. Preserve fail-closed behavior for unsupported commands and all process actions.
5. Add focused positive, absent and ambiguous evidence tests.
6. Add literal production process-crash/recreation acceptance for a supported command mutation.
7. Preserve all 23.7.1–23.7.6 behavior and regression evidence.

## 8. Acceptance path

real production application → durable IN_PROGRESS → real supported command mutation → literal process crash → fresh production application → same unresolved operation → authoritative filesystem evidence → reconciliation classification → canonical ProjectExecutionLoop

Reconciliation itself must not invoke the crashed command or any substitute execution.

## 9. Explicitly unsupported cases

- all process actions;
- command actions other than touch and mkdir;
- PID/process-list inference;
- stdout/stderr as historical evidence;
- generic filesystem changes not bound to the command target and durable precondition.

## 10. Non-goals

- process resurrection;
- replaying commands during reconciliation;
- generic filesystem rollback;
- distributed transactions or locks;
- arbitrary exactly-once semantics;
- concurrent recovery;
- replacing Action/Command/Workspace authorities;
- replacing ProjectExecutionLoop;
- Desktop/API changes unless an existing production contract concretely requires them.

## 11. Entry gate

Before implementation, re-audit the exact touch/mkdir argument grammar and existing FileSystemManager metadata/directory APIs. No implementation is accepted from this definition alone.

Acceptance requires actual developer-machine evidence, focused tests, relevant regression tests, compile/diff checks, clean repository state and documentation synchronization only after actual local evidence.