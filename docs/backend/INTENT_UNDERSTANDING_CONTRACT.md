# Phase 19 Batch 2 — Intent Understanding & Intake

## Scope

This batch adds the bounded understanding step after the existing MissionIntakeRequest contract:

User Intent → Intent Intake → Intent Understanding → Intelligence.

The existing Phase 19 Intelligence boundary remains unchanged. This batch does not materialize Mission/Project/ProjectPlan/TaskGraph and does not select a provider or model.

## IntentUnderstanding contract

IntentUnderstanding is a replaceable, provider-independent contract:
- input: canonical MissionIntakeRequest;
- output: canonical MissionIntakeClassification;
- request identity must be preserved;
- malformed implementation output is rejected at IntentUnderstandingBoundary;
- no Workspace, persistence, provider credential, routing, scheduling or execution authority is exposed.

## Deterministic baseline

DeterministicIntentUnderstanding provides a conservative baseline without external calls:
- whitespace is normalized deterministically;
- explicit mission:, project: and task: prefixes are recognized;
- unmarked natural-language requests remain AMBIGUOUS;
- acceptance: criteria are parsed only when explicitly supplied;
- mission/project requests without explicit acceptance criteria are downgraded to AMBIGUOUS;
- task requests may proceed without acceptance criteria;
- duplicate or over-bounded acceptance criteria fail closed.

This baseline is intentionally not an NLP/LLM implementation. Future Intelligence implementations may replace or augment the understanding contract without changing the admission boundary.

## Composition

AgentContainer exposes:
- intent_intake_boundary;
- intent_understanding_boundary;
- intent_understanding (DeterministicIntentUnderstanding);
- intelligence_boundary.

The concrete deterministic baseline has no provider dependency and no execution side effect.

## Non-goals

- provider/model/local LLM selection;
- NLP or external model integration;
- Mission/Project/ProjectPlan/TaskGraph materialization;
- scheduling or execution;
- Workspace mutation;
- persistence;
- autonomous recovery/replanning.
