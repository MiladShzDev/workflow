# Software Factory Recovery Composition

## Scope

Phase 18 Batch 8 composes the existing diagnosis result into the existing bounded RecoveryManager and the existing intent-only RecoveryIntegrationBoundary.

Canonical boundary:

SoftwareFactoryDiagnosisResult → RecoveryInput → RecoveryManager → RecoveryDecision → RecoveryIntegrationBoundary → RecoveryIntegrationDecision → RECOVERY evidence

This batch records one deterministic recovery decision and its already-defined retry/replan dispatch intent. It does not execute the intent.

## Authority

SoftwareFactoryRecoveryBoundary owns only:

- input/type/identity validation;
- composition of existing recovery contracts;
- mapping the existing recovery decision into the canonical RECOVERY stage.

The existing RecoveryManager remains the sole recovery-decision authority.

The existing RecoveryIntegrationBoundary remains the sole translation authority from recovery strategy to Phase 14 retry intent or Phase 13 replan intent.

No provider is selected here and no retry/replan loop is introduced.

## Preconditions

1. Input is SoftwareFactoryDiagnosisResult.
2. Task identity matches the diagnosis result.
3. The run ends at the canonical VERIFICATION stage.
4. A terminal verification run cannot advance into recovery.
5. Diagnosis identity matches the task.
6. Optional RecoveryBudgetConsumption is forwarded unchanged to RecoveryManager.
7. Optional RecoveryPolicy is forwarded unchanged to RecoveryManager.
8. Retry and replan attempt values are explicit integration inputs; this boundary does not invent attempt authority.

## Recovery semantics

The existing RecoveryManager determines:

- NONE for DiagnosisCategory.NONE;
- bounded RETRY when retry budget is available;
- bounded REPLAN after retry budget is exhausted and replan budget is available;
- BLOCKED for unsafe terminal diagnoses or exhausted budgets.

The resulting RecoveryDecision is passed unchanged to RecoveryIntegrationBoundary.

## Integration semantics

The existing integration boundary maps:

- RETRY → ProviderRetryRequest;
- REPLAN → TaskReplanRequest;
- NONE → no dispatch request;
- BLOCKED → no dispatch request.

Retry/replan requests remain provider-neutral and execution-free.

## SoftwareFactory stage semantics

The composition appends exactly one SoftwareFactoryStage.RECOVERY result.

- NONE, RETRY, REPLAN are recorded as successful recovery evaluation/intent evidence.
- BLOCKED is recorded as a terminal blocked recovery stage.

No repeated recovery stage is created and no subsequent execution is performed.

## Non-goals

Batch 8 does not:

- execute provider retry;
- select or replace providers;
- execute a replan;
- mutate TaskGraph or ProjectPlan;
- invoke the planner;
- schedule work;
- execute Actions;
- mutate Workspace;
- persist recovery state;
- add a retry/recovery loop;
- add a second RecoveryManager or integration authority;
- register artifacts;
- append Artifact or Completion stages.

## Acceptance direction

The next bounded composition must be selected from fresh repository/code/contract inspection. Artifact generation/persistence and final completion remain separate concerns from recovery intent execution.
