# Phase 18 — Project Lifecycle → Verification Composition Contract

## Scope

This batch composes the completed project lifecycle boundary into the existing deterministic VerificationEngine.

Canonical composition:

```
SoftwareFactoryProjectLifecycleResult
        ↓
Task acceptance criteria + verification evidence
        ↓
VerificationInput.from_task(...)
        ↓
VerificationEngine.verify(...)
        ↓
VerificationResult
        ↓
SoftwareFactoryRun.VERIFICATION evidence
```

## Authority

The batch does not create a second verification authority.

- VerificationEngine remains the sole verification authority.
- VerificationInput remains the typed verification input contract.
- VerificationResult remains the deterministic verification outcome.
- SoftwareFactoryVerificationBoundary only validates the Phase 18 lifecycle preconditions, translates bounded evidence into VerificationInput, delegates verification, and records the result in the immutable run envelope.

## Preconditions

Verification may start only when:

1. the input is a SoftwareFactoryProjectLifecycleResult;
2. the supplied Task matches the lifecycle task;
3. the run is not terminal;
4. the latest Phase 18 stage is successful PROJECT_LIFECYCLE;
5. lifecycle project identity matches the Task;
6. lifecycle workspace identity matches the run Project workspace;
7. acceptance criteria are taken from the authoritative Task;
8. verification is delegated to the existing VerificationEngine.

## Semantics

VerificationEngine.verify(...) remains responsible for all verification decisions.

- VERIFIED → successful VERIFICATION stage with no terminal status.
- FAILED → failed terminal VERIFICATION stage with FAILED.
- BLOCKED → failed terminal VERIFICATION stage with BLOCKED.

The boundary does not diagnose failures, retry execution, select providers, mutate the TaskGraph/ProjectPlan, persist artifacts, or execute Workspace operations.

## Evidence and identity

The composition preserves:

- Mission identity;
- Project identity;
- Task identity;
- Task acceptance criteria;
- deterministic evidence ordering performed by VerificationEngine.

Malformed evidence is rejected by the existing verification contract. Incomplete evidence is fail-closed as BLOCKED.

## Non-goals

This batch does not introduce:

- DiagnosisEngine execution;
- RecoveryManager execution;
- retry/failover loops;
- provider selection;
- scheduler;
- TaskGraph/ProjectPlan mutation;
- ArtifactManager integration;
- Completion stage;
- persistence;
- direct Workspace/filesystem mutation;
- a new verification engine.

## Acceptance direction

Developer-local validation must demonstrate:

- successful project lifecycle can advance into verification;
- all acceptance criteria satisfied produces VERIFIED;
- an unsatisfied criterion produces terminal FAILED;
- incomplete evidence produces terminal BLOCKED;
- failed lifecycle cannot advance;
- terminal runs cannot be verified;
- identity mismatch is rejected before verification;
- the existing VerificationEngine is the only verification authority;
- full backend regression, compileall and git diff checks remain clean.

The next Phase 18 boundary must be selected from fresh repository/code/contract inspection after this batch is locally validated.