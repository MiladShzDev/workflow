# Generic Project Orchestration Architecture — Phase 25

## Purpose

This document defines the implementation architecture for generic autonomous Project intake and orchestration.

It is subordinate to the canonical system architecture and Phase 25 roadmap.

## Layered Architecture

```
Desktop / API Request
        ↓
Generic Intent Resolver
        ↓
Intent Admission Contract
        ↓
Provider-backed Project Planner
        ↓
Plan Normalizer / Validator
        ↓
Project Control-Plane Materializer
        ↓
Task Capability / Modality Router
        ↓
Existing ProjectExecutionLoop
        ↓
ActionProtocol
        ↓
ActionValidator
        ↓
ActionExecutor
        ↓
Workspace
        ↓
Existing Verification / Recovery / Revision Authorities
```

## Responsibility Matrix

| Component | Responsibility | May mutate Workspace? | May execute Tasks? |
|---|---|---:|---:|
| Generic Intent Resolver | classify semantic request | No | No |
| Provider-backed Planner | generate Mission/Project/TaskGraph plan | No | No |
| Plan Normalizer/Validator | validate canonical plan | No | No |
| Project Control-Plane Materializer | persist canonical Project state | No | No |
| Task Router | assign compatible Provider/session | No | No |
| ProjectExecutionLoop | orchestrate executable Project Tasks | No direct filesystem mutation | **Yes — sole Project execution authority** |
| ActionProtocol | canonicalize/represent authorized Action | No | No |
| ActionValidator | authorize/validate Action | No | No |
| ActionExecutor | execute validated Action | **Yes — sole Workspace mutation boundary** | Bounded Action execution only |
| Verification | produce/assess evidence | No | No |
| Revision Control Plane | admit/reconcile/version Project changes | No | No |

## Trust Boundaries

### Provider

Provider output is untrusted semantic input.

Provider MAY:

- classify;
- reason;
- plan;
- generate normalized candidate project plans;
- provide capability/modality reasoning.

Provider MUST NOT:

- write files;
- delete files;
- execute shell/process actions;
- mutate Project persistence directly;
- bypass validators.

### Semantic Normalization

All provider output enters a deterministic internal contract before it can affect control-plane state or execution.

Malformed, incomplete, contradictory or ambiguous provider output fails closed.

### Project Control Plane

The control plane persists identity and planning state. Persistence is not execution authority.

It may:

- admit a validated Project plan;
- persist Project/Mission/Architecture/Phase/Batch/TaskGraph state;
- persist execution identity/state through existing stores.

It may not:

- execute Tasks;
- mutate Workspace;
- verify Task completion by itself.

### ProjectExecutionLoop

The existing ProjectExecutionLoop is the only Project-level orchestration authority.

Phase 25 composes with it. It does not replace it.

### Workspace

All filesystem mutation remains behind:

`ActionProtocol → ActionValidator → ActionExecutor → Workspace`.

## Data Contracts

Minimum canonical Project intake object:

- `request_id`
- `intent_kind`
- `intent_confidence`
- `intent_evidence`
- `project_id` when PROJECT
- `workspace_id` when PROJECT
- `plan_id` when PROJECT
- `provider_session_id` when provider planning is used
- immutable normalized plan reference

Minimum Task routing object:

- `project_id`
- `task_id`
- `task_capabilities`
- `required_modality`
- provider assignment identity
- routing reason/evidence
- provider availability snapshot

## Failure Semantics

| Condition | Required result |
|---|---|
| malformed intent response | reject/fail closed |
| low-confidence classification | AMBIGUOUS |
| malformed Project plan | reject |
| TaskGraph cycle | reject |
| missing Task dependency | reject |
| provider capability mismatch | provider not eligible |
| provider modality mismatch | provider not eligible |
| provider unavailable/rate-limited | provider not eligible for normal routing |
| materialization identity conflict | reject/idempotent exact retry only |
| execution failure | existing ProjectExecutionLoop recovery |
| verification failure | existing verification/recovery path |
| Project revision | existing Revision Control Plane |

## Determinism

For identical:

- normalized user request;
- provider response;
- available provider state;
- Project/control-plane state;

the semantic normalization, plan validation and routing decision SHALL be deterministic.

Provider generation itself is not required to be deterministic. The boundary after provider generation is.

## Security

- Provider output is untrusted.
- Workspace paths are validated by existing Workspace/Action boundaries.
- No provider credential or secret is persisted in Mission/Project/TaskGraph artifacts.
- Generic intent classification must not grant mutation capability.
- Control-plane materialization must not implicitly execute Actions.
- Domain-specific allowlists must not become hidden authorization mechanisms.

## Observability

Each admitted Project should be traceable across:

`request_id → intent_id → project_id → plan_id → task_id → provider assignment → execution operation → artifact/evidence`.

The evidence must distinguish planning success, execution success and verification success.

## Compatibility

Explicit `project:` / `mission:` requests remain valid.

Generic natural-language PROJECT admission is additive and must not break existing TASK/CHAT/QUESTION request paths.



## Runtime Routing Preservation

ProviderProjectPlanningAdapter already normalizes per-task routing requirements into ProjectTaskRoutingRequirements. The production ProjectExecutionApplicationBoundary must consume that object unchanged rather than reconstructing every task as coding. Capability profiles used by project execution are read through the durable CapabilityProfile service.

For provider-planned project execution, each Task is now bound to a typed PROVIDER_EXECUTION operation. The selected provider runs through ProviderRuntimeCoordinator/ProviderBridge, returns executable actions, and those actions are normalized and executed only through the canonical Action boundary. A provider response without executable actions is treated as a failed project task rather than a synthetic success.

## Capability Profile Bootstrap

Project and generic Task routing consume durable CapabilityProfile state. A newly configured supported text Provider is bootstrapped with the `text-generation` capability and `text` modality from the runtime adapter contract before TaskRouter evaluates eligibility. Provider-specific declared capabilities remain specialization metadata; later probe/task/verification/history evidence can refine those values.

This bootstrap is intentionally provider-name agnostic and does not create implicit multi-provider execution.


## Batch 25.8 — General Artifact Production Capability (DEFINED; implementation pending)

Artifact production is a capability selected for a Task, not a special case embedded in Agent Core. The normalized artifact requirement identifies format/media type, destination, constraints, dependencies, and verification predicates. An explicit registry maps eligible producer adapters and validators to those requirements.

Target flow:

```
Task artifact requirements
 → normalized artifact contract
 → producer/validator registry + dependency eligibility
 → provider/library/approved tool adapter
 → format-specific validation
 → ActionProtocol → ActionValidator → ActionExecutor
 → Workspace read-back
 → format-aware Verification evidence
 → existing ProjectExecutionLoop terminal decision
```

The registry and adapters do not execute Tasks or mutate Workspace. Existing ProjectExecutionLoop remains the sole Project execution authority; ActionExecutor remains the sole Workspace mutation boundary. Verification evidence must distinguish file existence, byte/content integrity, format structure, requirement-specific semantics, and downstream usability as applicable.

A format is supported only when a producer, dependency policy, validator, and tests are registered. Unknown formats or missing dependencies fail explicitly; extensions and MIME labels alone are not evidence of validity. This is an extensibility contract, not a claim of native support for every format. See `docs/history/PHASE25_BATCH25_8_GENERAL_ARTIFACT_PRODUCTION_CAPABILITY_DEFINITION_2026-10-15.md`.


## Artifact Capability Extension Point — Batch 25.8

Artifact format metadata and deterministic candidate validation live in `agent.domain.artifact_capability`, separate from the existing executable `ActionRegistry`. A `TaskOutputContract` may opt into a declared `format_id`; `TaskOutputContractExecutor` validates that candidate before binding it to the existing canonical Action path. Contracts without `format_id` retain legacy behavior during migration.

The initial registry provides validators for UTF-8 text, Markdown, JSON, CSV and ZIP container structure, and supports explicit required-module checks, side-effect-free availability probes, duplicate registration rejection, extension/format matching, and bounded payload size. The ZIP capability is validation-only. The current provider content interface is still text-only, so this does not yet establish binary artifact creation.

The registry does not write Workspace, run producers, install dependencies, or decide Task terminal state. Workspace mutation remains `ActionProtocol → ActionValidator → ActionExecutor`; format-aware read-back evidence must be collected by an authorized verifier and passed to existing Verification / ProjectExecutionLoop. Local tests/static checks and end-to-end integration remain pending.
