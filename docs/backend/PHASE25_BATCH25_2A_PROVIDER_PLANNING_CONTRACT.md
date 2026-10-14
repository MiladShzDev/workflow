# Phase 25 Batch 25.2A — Provider-backed Generic Project Planning Boundary — 2026-09-29

## Status

**CLOSED — LOCALLY VALIDATED**

Batch 25.2 audit found a real implementation gap. The repository has deterministic ProjectPlan/TaskGraph contracts and semantic planner trust-boundary types, but the production generic Project admission path still uses a deterministic local runtime and a domain-specific Flutter/Android Studio/counter recognizer.

This batch is the bounded implementation slice required before Batch 25.2 can become closure-eligible.

## Audit evidence

Current production composition:

`ApplicationIntentIntegrationBoundary.evaluate_async() → IntelligenceBoundary → RuntimeIntelligenceAdapter → DeterministicLocalIntelligenceRuntime`

The local runtime can construct bounded plans, but it is not a provider-backed planning adapter. Its project workflow branch is explicitly tied to Flutter, Android Studio and counter vocabulary.

Existing deterministic planning infrastructure remains reusable and authoritative:

- `ProjectPlanRequest`
- `SemanticPlannerProposal`
- `SemanticPlannerProposalValidator`
- `SemanticPlannerBoundary`
- `SemanticPlannerMaterializer`
- `ProjectPlan`
- `TaskGraph`
- `ProjectArchitecturePlan`

Existing TaskGraph validation already enforces task identity uniqueness, dependency resolution, scope consistency and acyclicity.

## Objective

Establish a production provider-backed planning boundary that converts an admitted canonical PROJECT intent into a bounded, untrusted semantic plan proposal and then into a deterministic validated ProjectPlan.

## Canonical boundary

```
Canonical PROJECT Intent
        ↓
Provider Planning Adapter
        ↓
Untrusted Versioned Planning Response
        ↓
Deterministic Normalization
        ↓
Plan Contract Validation
        ↓
Validated Project Plan
```

Planning stops at the validated plan. It does not materialize durable Project state, route executable Tasks, execute Tasks, mutate Workspace or verify execution.

## Required canonical plan content

The normalized plan must represent, directly or through explicit linked immutable objects:

- Mission objective and acceptance criteria;
- Project identity/intent and workspace identity;
- Architecture intent;
- Phase decomposition;
- Batch decomposition;
- Task identity/title/description/acceptance criteria;
- Task dependencies;
- required task capabilities;
- required task modality;
- bounded execution constraints;
- verification intent;
- explicit plan identity/version.

## Provider contract

Provider output is untrusted semantic data.

The adapter must:

1. send a bounded planning request containing the canonical PROJECT intent and planning constraints;
2. accept only the versioned structured planning response;
3. reject malformed JSON/objects, unsupported schema versions, missing required fields, scope mismatches and invalid bounded values;
4. normalize equivalent valid representations deterministically;
5. pass only the normalized structure to existing deterministic ProjectPlan/TaskGraph validation;
6. never expose Workspace, filesystem, ActionExecutor, scheduler or ProjectExecutionLoop handles to the provider.

Provider generation itself need not be deterministic. The normalization/validation boundary must be deterministic for identical provider output and request state.

## Domain independence

The planner must be generic.

The following are content only:

- Flutter;
- Android Studio;
- counter apps;
- recipes;
- 3D scenes;
- web applications;
- backend services;
- any framework, vendor or IDE.

Adding a new domain must not require modifying a classifier/planner allowlist.

The existing Flutter/counter workflow may remain as historical compatibility/test infrastructure until Batch 25.6 removes its production admission dependency. It must not be the generic planning authority.

## Bounded invalid-response recovery

- The provider planning adapter may make exactly one correction request when the first provider response cannot be normalized because its JSON/schema shape is invalid.
- The correction request repeats the same canonical planning inputs and includes only the bounded validation error category/message; it asks for one fresh object matching `required_shape`.
- The second response passes through the same strict normalization and materialization checks. A second invalid response fails closed.
- Identity, graph, routing, and materialization failures are not retried. This recovery adds no execution, persistence, or Workspace authority and is not acceptance evidence by itself.

## Side-effect boundary

Planning MUST NOT:

- write Workspace files;
- invoke ActionProtocol/ActionValidator/ActionExecutor;
- execute a process;
- persist Project control-plane state;
- instantiate or invoke ProjectExecutionLoop;
- schedule Tasks;
- assign an executable Task to a provider.

## Acceptance

The bounded batch is accepted only when local developer-machine evidence proves:

- valid provider plans across at least two unrelated domains plus the existing Flutter/counter scenario;
- malformed provider responses fail closed;
- unsupported schema versions fail closed;
- project/mission/workspace identity mismatches fail closed;
- duplicate task IDs fail closed;
- missing dependencies fail closed;
- dependency cycles fail closed;
- invalid/empty task capability or modality requirements fail closed;
- execution constraints are bounded;
- verification intent is represented;
- normalization is deterministic;
- planning is side-effect free;
- provider adapter has no Workspace/execution authority;
- existing TASK/CHAT/QUESTION/AMBIGUOUS admission behavior remains unchanged;
- explicit `project:` / `mission:` compatibility remains unchanged.

Required local validation includes focused Batch 25.2A tests, relevant Phase 25.1 regressions, `python -m compileall agent tests`, `git diff --check`, `git diff main...HEAD --check`, and a clean working tree.

GitHub Actions is not acceptance evidence.

## Non-goals

- durable Project materialization — Batch 25.3;
- provider capability/modality assignment/routing — Batch 25.4;
- generic ProjectExecutionLoop composition — Batch 25.5;
- complete removal of legacy domain recognizers — Batch 25.6;
- real Desktop E2E — Batch 25.7;
- Desktop presentation — Batch 25.8.

## Architectural invariants

No second:

- planner authority;
- scheduler;
- ProjectExecutionLoop;
- Task executor;
- Workspace mutation authority;
- verification engine;
- recovery/reconciliation engine;
- Project revision system.

The provider remains reasoning/planning-only.
