# Phase 19 Batch 1 — Intelligence Architecture & Contract Boundary

## Scope

This contract defines the upstream boundary:

`User Intent → Intent Intake → Intelligence → Mission → Project → ProjectPlan → TaskGraph`

The downstream scheduler/runtime, provider routing, semantic/action execution, verification and recovery boundaries remain unchanged.

## Intent Intake

`MissionIntakeRequest` remains the canonical bounded input model from Phase 12.5.

`IntentIntake` is the replaceable acceptance contract. `IntentIntakeBoundary` validates both the input and returned contract and preserves `request_id`.

No classifier, NLP, persistence, Workspace mutation or provider call is introduced.

## Intelligence

`Intelligence` is the replaceable application-level reasoning contract. Implementations are provider/model/runtime independent. A future implementation may use local, external, Web or hybrid reasoning, but this batch selects none of them.

## Contracts

### IntelligenceRequest

Immutable, bounded request envelope containing `request_id` and the canonical `MissionIntakeRequest`. Request identity remains stable across the Intelligence boundary.

### IntelligenceProposal

Immutable, untrusted structured proposal containing `Mission`, `Project`, `ProjectPlanRequest`, `SemanticPlannerProposal`, and an explicit `plan_id`. It is the materialization seam into the existing deterministic planning pipeline and grants no Workspace or execution authority.

### IntelligenceDecision

Decision kinds are `PROPOSE`, `CLARIFY`, and `REJECT`. `PROPOSE` carries exactly one valid proposal. `CLARIFY` and `REJECT` carry no proposal and require a non-empty reason. Only `PROPOSE` may enter materialization.

## Fail-closed rules

- wrong input/output types are rejected;
- request identity cannot change at the Intent Intake boundary;
- Intelligence decisions are structurally validated before acceptance;
- `PROPOSE` requires a complete proposal;
- `CLARIFY`/`REJECT` cannot carry a proposal;
- Mission/Project/ProjectPlan request identities must agree;
- planner proposal Mission/Project scope must agree;
- materialization delegates only to `SemanticPlannerMaterializer`;
- non-proposal decisions cannot materialize.

## Authority boundaries

Intelligence does not receive Workspace/filesystem authority, ActionExecutor authority, provider credentials, provider-routing authority, scheduler/runtime authority, or persistence authority.

The existing `SemanticPlannerMaterializer` remains responsible for deterministic proposal validation, compilation and ProjectPlan/TaskGraph materialization.

## Non-goals

- local LLM/Ollama/llama.cpp/MLX selection or installation;
- provider adapter implementation;
- NLP implementation;
- scheduling;
- execution;
- verification/recovery loop;
- persistence;
- Workspace mutation.


## Batch 2 — Intent Understanding

The upstream intake boundary is now followed by the replaceable IntentUnderstanding contract. It accepts the canonical MissionIntakeRequest and returns a validated MissionIntakeClassification while preserving request identity.

The bundled DeterministicIntentUnderstanding implementation is deliberately conservative: explicit mission/project/task prefixes are recognized; unmarked natural-language input remains AMBIGUOUS. Mission/project classification requires explicitly supplied acceptance criteria. No external provider/model call is performed.

Detailed contract: docs/backend/INTENT_UNDERSTANDING_CONTRACT.md.


## Batch 3 — Mission / Project / ProjectPlan / TaskGraph Materialization

Batch 3 adds the explicit `MissionProjectPlanMaterializationBoundary` after a validated `IntelligenceProposal`.

The boundary delegates to the existing `SemanticPlannerMaterializer`; it does not introduce a second planner, proposal compiler, or graph builder. The canonical `TaskGraph` remains the dependency authority, including cycle and unknown-dependency rejection.

The materialization boundary preserves and verifies the exact Mission and Project identities carried by the Intelligence proposal. It has no provider/model, routing, scheduler/runtime, execution, persistence, or Workspace authority.

Detailed contract: `docs/backend/MISSION_PROJECT_PLAN_MATERIALIZATION_CONTRACT.md`.


## Batch 4 — Intelligence Runtime Provider Boundary

Batch 4 adds the replaceable `IntelligenceRuntime` contract between assigned runtime implementations and the canonical `Intelligence` boundary.

`IntelligenceRuntimeBoundary` validates the `IntelligenceRequest`, runtime protocol conformance, returned `IntelligenceDecision`, immutable reconstruction, and proposal request identity. `RuntimeIntelligenceAdapter` exposes an assigned runtime through the canonical `Intelligence` contract without selecting a provider or moving routing authority into Intelligence.

The composition root exposes the runtime boundary only; no concrete provider/runtime is installed or selected.

Detailed contract: `docs/backend/INTELLIGENCE_RUNTIME_PROVIDER_CONTRACT.md`.

Validated locally in Phase 19 Batch 4: **45/45 focused PASS; 988/988 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.


## Batch 6 — Provider / Intelligence Assignment & Structured Results

Batch 6 adds the explicit `IntelligenceAssignment` boundary over an already-selected `RoutingDecision` and the `StructuredIntelligenceResult` boundary for typed, non-executable provider/runtime output.

Assignment never re-routes and preserves the provider selected by `TaskRouter`. Structured results validate provider/request identity, bounded success/failure shape and action mappings. Actions remain data only and must continue through the canonical Semantic → ActionProtocol → ActionValidator → ActionExecutor path.

Detailed contract: `docs/backend/PROVIDER_INTELLIGENCE_ASSIGNMENT_CONTRACT.md`.

Validated locally in Phase 19 Batch 6: **20/20 focused PASS; 1004/1004 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.


## Batch 7 — Semantic-to-Action Autonomous Execution

Batch 7 connects a successful `StructuredIntelligenceResult` to the canonical Semantic → ActionProtocol → ActionValidator → ActionExecutor path through `StructuredIntelligenceActionExecutionBoundary`.

The boundary validates task/request identity, maps structured actions through the existing Semantic Layer, canonicalizes them with `ActionProtocol.normalize_many_strict()`, and validates the complete action set before the first execution. `ActionExecutor` remains the only execution authority.

Detailed contract: `docs/backend/SEMANTIC_TO_ACTION_EXECUTION_CONTRACT.md`.

Validated locally in Phase 19 Batch 7: **36/36 focused PASS; 1012/1012 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.


## Batch 9 — Local Intelligence Runtime

Batch 9 adds `DeterministicLocalIntelligenceRuntime` as the first concrete implementation behind the replaceable `IntelligenceRuntime` contract. It delegates classification to the existing conservative `DeterministicIntentUnderstanding` boundary and emits a bounded `IntelligenceProposal` only for explicit mission intent with acceptance criteria. Ambiguous, project-scoped, and task-scoped input returns `CLARIFY` rather than inventing scope.

The runtime is deterministic and side-effect free. It does not access Workspace/filesystem, provider credentials or routing, scheduling, execution, persistence, verification, recovery, or replan. Generated proposal identities are deterministic from `request_id`, and the proposal remains subject to the existing Intelligence and materialization boundaries.

Detailed contract: `docs/backend/LOCAL_INTELLIGENCE_RUNTIME_CONTRACT.md`.

Validated locally in Phase 19 Batch 9: **42/42 focused PASS; 1031/1031 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.


## Batch 10 — Autonomous Product E2E Acceptance

Batch 10 composes the upstream Intelligence and materialization boundaries with the existing canonical Software Factory Mission/TaskGraph E2E composition. The `AutonomousProductE2EAcceptanceBoundary` accepts a bounded `MissionIntakeRequest`, requires a `PROPOSE` decision from the deterministic local runtime, materializes through `MissionProjectPlanMaterializationBoundary`, delegates execution to the existing Mission E2E boundary, and requires terminal mission finalization before returning acceptance evidence.

The boundary owns no provider selection, Workspace mutation, Action execution, scheduling, persistence, verification, or retry/replan execution authority. Existing downstream boundaries remain authoritative.

Validated locally in Phase 19 Batch 10: **19/19 focused PASS; 1033/1033 full backend PASS, 2 skipped; compileall PASS; git diff-check PASS**.
