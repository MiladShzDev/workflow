# Phase 18 Batch 8A — Recoverable Verification Admission Contract

## Purpose

This batch resolves the contract conflict between deterministic verification failure and the Phase 18 recovery path.

The existing Phase 18 chain requires:

`Project Lifecycle → Verification → Diagnosis → Recovery`

A verification failure caused by an unsatisfied acceptance criterion is actionable failure evidence and must therefore remain observable without making the immutable run terminal.

## Contract

### Recoverable verification failure

When `VerificationEngine` returns `VerificationStatus.FAILED`:

- `SoftwareFactoryStageResult.success = false`
- `terminal_status = None`
- `recoverable = true`
- the canonical next stage is `RECOVERY`

This is deliberately distinct from a blocked verification.

### Blocked verification

When `VerificationEngine` returns `VerificationStatus.BLOCKED`:

- `success = false`
- `terminal_status = BLOCKED`
- `recoverable = false`
- no later stage may be appended

### Scope of the exception

Only the `VERIFICATION` stage may be marked recoverable. Routing, provider execution, action execution, project lifecycle, recovery, artifact, and completion failures remain governed by the existing terminal semantics.

A recoverable verification failure does not itself retry, replan, schedule, select a provider, execute an action, mutate the workspace, or change TaskGraph/ProjectPlan state.

## Authority boundaries

The contract only admits the next existing authorities:

`SoftwareFactoryVerificationBoundary → DiagnosisEngine → RecoveryManager → RecoveryIntegrationBoundary`

- `VerificationEngine` remains the sole verification authority.
- `DiagnosisEngine` remains the sole diagnosis authority.
- `RecoveryManager` remains the sole recovery-decision authority.
- `RecoveryIntegrationBoundary` remains the sole retry/replan intent translation boundary.

No second recovery loop or execution authority is introduced.

## Acceptance

The contract is accepted only after local validation proves:

1. a failed acceptance criterion produces recoverable, non-terminal verification evidence;
2. the next canonical stage may be `RECOVERY`;
3. blocked verification remains terminal;
4. non-verification recoverable failures are rejected;
5. existing terminal failures still reject later stages;
6. the broader backend regression suite remains green.
