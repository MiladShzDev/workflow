# Autonomous Product E2E Acceptance Contract

## Scope

Phase 19 Batch 10 defines the composition boundary that proves a representative user mission can traverse the established autonomous product architecture from bounded intent through terminal mission acceptance.

Canonical path:

User Intent → Local Intelligence → IntelligenceProposal → Mission/Project/ProjectPlan/TaskGraph → Software Factory Mission/TaskGraph E2E → Provider Routing/Execution → Semantic/Action Execution → Project Lifecycle → Verification → Artifact → Completion Admission/Finalization.

## Boundary

AutonomousProductE2EAcceptanceBoundary:

1. accepts a bounded MissionIntakeRequest;
2. creates an IntelligenceRequest;
3. obtains a decision from DeterministicLocalIntelligenceRuntime through the canonical IntelligenceBoundary;
4. accepts only PROPOSE;
5. materializes through MissionProjectPlanMaterializationBoundary;
6. delegates execution to the existing SoftwareFactoryMissionE2ECompositionBoundary;
7. requires terminal mission finalization;
8. returns immutable acceptance evidence.

The deterministic local runtime creates an executable mission in MissionStatus.ACTIVE; canonical completion finalization then produces terminal COMPLETED evidence.

## Authority preservation

This boundary is composition-only. It does not own provider selection or credentials, TaskGraph scheduling, Workspace mutation, Action execution, lifecycle execution, verification, diagnosis/retry/replan execution, or persistence. Existing downstream authorities remain canonical.

## Fail-closed behavior

- malformed intake requests are rejected;
- non-callable task input factories are rejected;
- CLARIFY and REJECT decisions cannot enter E2E execution;
- materialization remains delegated to the canonical materialization boundary;
- invalid mission execution factory results are rejected;
- a run without terminal finalization is rejected;
- terminal acceptance is returned only with finalization evidence.

## Validation

- focused E2E/composition suite: 19/19 PASS;
- full backend suite: 1033/1033 PASS, 2 skipped;
- compileall: PASS;
- git diff-check: PASS;
- one non-fatal Python 3.14 ResourceWarning from implicit TemporaryDirectory cleanup.

## Non-goals

No new provider, model, scheduler, execution engine, persistence mechanism, verification engine, or autonomous retry/replan executor is introduced.
