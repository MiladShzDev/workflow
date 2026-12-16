# Software Factory Diagnosis Composition

## Scope

Phase 18 Batch 7 composes the existing verification result into the existing deterministic DiagnosisEngine.

Canonical boundary:

SoftwareFactoryVerificationResult → DiagnosisInput → DiagnosisEngine → DiagnosisResult

Diagnosis is an evaluation boundary only. It does not execute recovery, retry, replan, provider failover, scheduling, artifact registration, or workspace mutation.

## Authority

SoftwareFactoryDiagnosisBoundary owns only composition and identity checks.

The existing DiagnosisEngine remains the sole diagnosis authority.

The lifecycle operation's existing operation_id is propagated as DiagnosisInput.request_id; no new request identity is created.

Execution status is derived only from the existing ProjectOperationResult.action_result.success:

- success → DiagnosisExecutionStatus.COMPLETED
- failure → DiagnosisExecutionStatus.FAILED

The boundary also passes the existing VerificationResult unchanged to DiagnosisEngine.

## Preconditions

1. Input is SoftwareFactoryVerificationResult.
2. Task identity matches the verification result.
3. The run ends at the canonical VERIFICATION stage.
4. Lifecycle task/project/workspace identities remain aligned.
5. Diagnosis input uses the lifecycle operation's existing operation_id.
6. Diagnosis is delegated to DiagnosisEngine.

## Semantics

DiagnosisEngine determines the category:

- verified execution → DiagnosisCategory.NONE
- failed verification → DiagnosisCategory.VERIFICATION_FAILED
- blocked verification → DiagnosisCategory.VERIFICATION_BLOCKED
- execution failures remain classified by the existing engine before verification classification.

Diagnosis does not append a new SoftwareFactoryStage. The current canonical stage sequence has VERIFICATION followed by RECOVERY; diagnosis is an evaluation result consumed by the bounded recovery boundary.

## Non-goals

Batch 7 does not:

- execute RecoveryManager;
- create retry or replan loops;
- select providers or perform failover;
- mutate TaskGraph or ProjectPlan;
- schedule work;
- register artifacts;
- add a Completion stage;
- mutate Workspace directly;
- introduce a second diagnosis authority;
- introduce persistence.

## Acceptance direction

The next bounded composition can consume SoftwareFactoryDiagnosisResult through the existing RecoveryManager and RecoveryIntegrationBoundary, without making this boundary an execution loop.
