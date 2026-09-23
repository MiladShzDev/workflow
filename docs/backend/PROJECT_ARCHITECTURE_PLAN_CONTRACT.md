# Project Architecture / Technology Plan Contract — Phase 21.3

## Purpose

Batch 21.3 introduces a bounded, deterministic architecture/technology planning artifact above the existing ProjectPlanBuilder.

The architecture plan records project construction constraints without becoming an execution authority.

## Contract

ProjectArchitecturePlan carries:

- stable plan identity;
- project/workspace identity;
- technology/framework selections;
- project structure constraints;
- architecture rules;
- required project phases as planning declarations;
- required execution capabilities/modalities as planning declarations;
- verification expectations.

All collections are immutable, bounded and duplicate-free. Textual collections are canonicalized deterministically. Technology selections are canonicalized by category/name/version.

## ProjectPlan integration

ProjectPlanRequest.architecture_plan and ProjectPlan.architecture_plan carry the validated architecture artifact as optional planning evidence.

The integration:

- validates project/workspace identity;
- preserves the exact architecture-plan object;
- synchronizes architecture_rules from the architecture plan when not separately supplied;
- rejects conflicting architecture rules;
- leaves TaskGraph as the canonical task dependency model.

Existing callers that do not provide an architecture plan remain compatible.

## Persistence

ProjectArchitecturePlanPersistence stores the canonical artifact at:

    <project-workspace>/.myagent/planning/architecture-plan.json

Persistence validates workspace containment, rejects symlinked workspace/planning paths, and verifies persisted project/workspace identity on load.

The persistence boundary writes planning data only. It does not create Tasks, execute Actions, invoke providers, mutate the legacy current workspace, or advance project lifecycle.

## Intelligence / planner boundary

A future Intelligence implementation may supply architecture-plan input through a replaceable planning boundary, but provider/model output is never treated as execution authority.

Materialization is deterministic and fail-closed. No provider, model, Workspace mutation, Action execution, scheduler, routing or autonomous loop is introduced by this contract.

## Non-goals

Batch 21.3 does not introduce:

- project Phase/Batch/Task execution entities;
- persistent project execution state;
- Task → Executable Operation binding;
- capability routing;
- autonomous execution loop;
- verification/recovery execution;
- provider-specific architecture decisions;
- arbitrary shell/process execution.

## Validation target

Direct contract tests must cover:

- deterministic/canonical materialization;
- bounded collection validation;
- project/workspace identity binding;
- ProjectPlan identity preservation;
- persistence round-trip;
- persistence identity mismatch rejection;
- no execution side effects.
