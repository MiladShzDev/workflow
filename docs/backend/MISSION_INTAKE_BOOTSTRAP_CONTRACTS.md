# Phase 12 Slice 12.5 — Mission Intake / Project Bootstrap Contracts

## Scope
This slice defines the pure contract boundary between raw user intent and later Mission/Project orchestration.

It does not implement natural-language understanding, persistence, workspace creation, planning, scheduling, provider execution, retry/recovery, or autonomous loops.

## Contracts
### MissionIntakeRequest
Bounded immutable user intent input. Text is limited to 8000 characters and optional locale is bounded.

### MissionIntakeClassification
Represents output from a future classifier/intent interpreter.
Kinds are TASK, PROJECT, MISSION, and AMBIGUOUS. Confidence is bounded to 0..1. Project and Mission classifications require acceptance criteria.

This is a data contract, not a classifier. No language-specific or vendor-specific behavior is introduced.

### ProjectBootstrapRequest / ProjectBootstrapPlan
Describes inputs and explicit intent for a future project bootstrap operation. create_workspace defaults to false and is only a plan signal; this slice performs no workspace mutation.

## Boundaries
No Workspace mutation, persistence, TaskGraph generation, Provider calls, routing, execution, retry/recovery, replan, credential inspection, or Action-pipeline bypass.
