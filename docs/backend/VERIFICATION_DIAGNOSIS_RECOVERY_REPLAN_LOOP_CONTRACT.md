# Phase 19 Batch 8 — Verification / Diagnosis / Recovery / Replan Loop Contract

## Scope

Batch 8 composes the existing deterministic verification, diagnosis, bounded recovery, and retry/replan integration contracts into one fail-closed decision boundary.

Canonical flow:

`Task execution outcome → Verification (when execution completed) → Diagnosis → RecoveryManager → RecoveryIntegrationBoundary`

The new `VerificationDiagnosisRecoveryLoop` is a **decision loop boundary**, not an execution engine.

## Responsibilities

The boundary:
- verifies acceptance criteria when execution reaches `COMPLETED`;
- carries failed, blocked, or cancelled execution directly into deterministic diagnosis;
- classifies verification/execution outcomes with `DiagnosisEngine`;
- applies the existing bounded `RecoveryPolicy` and `RecoveryBudgetConsumption`;
- emits provider-neutral retry intent or bounded planner replan intent through `RecoveryIntegrationBoundary`;
- returns a deterministic loop status: `COMPLETED`, `RETRY`, `REPLAN`, or `BLOCKED`.

## Safety and authority

The boundary does **not**:
- execute retry requests;
- execute replan requests;
- select a provider;
- mutate a ProjectPlan or TaskGraph;
- access Workspace/filesystem;
- own scheduler authority;
- bypass ActionProtocol, ActionValidator, or ActionExecutor;
- persist recovery state;
- create an unbounded autonomous loop.

Retry and replan are emitted as immutable integration requests and must be consumed by their existing downstream authorities.

## Bounded semantics

- Verification is performed only for a completed execution outcome.
- A failed verification is classified as recoverable by the existing diagnosis/recovery contracts.
- Recovery budgets remain authoritative and bounded by `RecoveryPolicy`.
- Retry integration receives the next retry attempt from the resulting bounded budget.
- Replan integration receives the next replan attempt from the resulting bounded budget.
- Exhausted or disallowed recovery terminates as `BLOCKED`.
- Successful verification terminates as `COMPLETED`.
- Identity remains anchored to the supplied Task and propagated request/mission/project/task identifiers.

## Composition

`AgentContainer.verification_diagnosis_recovery_loop` exposes the boundary using the existing:
- `VerificationEngine`
- `DiagnosisEngine`
- `RecoveryManager`
- `RecoveryIntegrationBoundary`

No new provider, Workspace, scheduler, or execution dependency is introduced.

## Next boundary

Batch 9 may introduce the concrete Local Intelligence Runtime. It must consume the Batch 8 decision boundary without moving retry/replan/provider/Workspace authority into Intelligence.
