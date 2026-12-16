# Phase 19 Batch 3 — Mission / Project / ProjectPlan / TaskGraph Materialization

## Scope

Batch 3 establishes an explicit, fail-closed materialization boundary after the structured Intelligence proposal:

`IntelligenceProposal → MissionProjectPlanMaterializationBoundary → ProjectPlan / TaskGraph`

The existing deterministic `SemanticPlannerMaterializer` remains the canonical planner materialization authority. Batch 3 does not create a second planner or graph builder.

## Contract

`MissionProjectPlanMaterializationBoundary.materialize(proposal)` accepts only an `IntelligenceProposal`.

It:
- validates the proposal type;
- delegates exactly through the existing `SemanticPlannerMaterializer`;
- preserves Mission and Project identity;
- verifies the resulting ProjectPlan still carries the exact proposal Mission and Project;
- returns the canonical `ProjectPlan`, whose `TaskGraph` remains the authoritative dependency graph.

Malformed task dependencies and graph cycles therefore remain rejected by the existing deterministic TaskGraph validation.

## Composition

The boundary is exposed through `AgentContainer.mission_project_plan_materialization`.

No concrete Intelligence provider/model is selected by this batch.

## Authority guardrails

This boundary has no:
- provider/model selection;
- provider credentials;
- routing authority;
- scheduler/runtime authority;
- execution authority;
- persistence authority;
- Workspace/filesystem mutation;
- autonomous loop or replan authority.

## Non-goals

- provider/runtime implementation;
- task scheduling;
- autonomous execution;
- semantic-to-action execution;
- verification/recovery loop;
- local LLM selection or installation;
- persistence.

## Validation expectations

Focused contract tests cover:
- canonical Mission/Project/TaskGraph materialization;
- invalid proposal rejection;
- malformed dependency rejection at the canonical TaskGraph boundary;
- clarification/non-proposal exclusion;
- composition-root exposure.
