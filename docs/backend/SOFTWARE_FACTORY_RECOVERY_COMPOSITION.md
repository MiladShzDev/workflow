# Software Factory Recovery Composition

## Scope

This contract defines the bounded composition:

`SoftwareFactoryDiagnosisResult → RecoveryManager → RecoveryIntegrationBoundary → RECOVERY`

The boundary consumes diagnosis evidence from the existing Verification → Diagnosis composition and produces a canonical `RECOVERY` stage result.

## Preconditions

- The run must end at `VERIFICATION`.
- The latest verification stage must be `success=false`, `recoverable=true`.
- A terminal verification run cannot enter recovery.
- `DiagnosisResult` identity must match Mission / Project / Task identity.
- Successful verification is not a recovery input.

## Authority boundaries

- `RecoveryManager` remains the sole recovery decision authority.
- `RecoveryIntegrationBoundary` remains the sole translation authority for retry/replan intent.
- The composition boundary does not execute retry, replan, provider selection, provider execution, scheduling or Workspace mutation.
- No second recovery policy, retry loop or provider-selection authority is introduced.
- Existing recovery budgets and policy are forwarded unchanged.

## Strategy mapping

| RecoveryManager decision | Integration | RECOVERY stage |
|---|---|---|
| NONE | NONE | not admitted by this boundary |
| RETRY | RETRY + ProviderRetryRequest | successful recovery-intent evidence |
| REPLAN | REPLAN + TaskReplanRequest | successful recovery-intent evidence |
| BLOCKED | BLOCKED | terminal blocked evidence |

The `NONE` strategy is not a recovery admission because the input contract requires a recoverable verification failure.

## Identity and evidence

The result preserves:

- Mission / Project / Task identity;
- diagnosis request identity;
- original diagnosis result;
- RecoveryManager decision;
- RecoveryIntegrationBoundary translation;
- ordered `RECOVERY` stage evidence.

For retry, `next_attempt_index` is required. For replan, `replan_attempt` is required. The composition does not infer or allocate either counter.

## Non-goals

- no retry execution;
- no replan materialization;
- no provider routing or failover;
- no scheduler;
- no persistence;
- no artifact mutation;
- no Workspace mutation;
- no Action-pipeline bypass.

## Relationship to Batch 8A

Batch 8A permits only failed `VERIFICATION` evidence marked `recoverable=true` to advance to `RECOVERY`. Blocked verification remains terminal. This batch consumes that admission contract; it does not broaden it.

## Acceptance

Local validation must prove:

1. recoverable verification failure reaches RecoveryManager;
2. retry intent maps through RecoveryIntegrationBoundary;
3. retry budget exhaustion can map to bounded replan intent;
4. blocked verification cannot enter recovery;
5. exhausted recovery budget becomes terminal `RECOVERY) evidence;
6. successful verification is not admitted as recovery;
7. identity validation occurs before recovery decision;
8. no provider selection or recovery execution occurs in this boundary.
