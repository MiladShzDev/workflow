# Generic Project Orchestration Architecture — Phase 25

## Purpose

This document defines the implementation architecture for generic autonomous Project intake and orchestration.

It is subordinate to the canonical system architecture and Phase 25 roadmap.

## Layered Architecture

```
Desktop natural-language request
        ↓
Generic Intent Resolver + Intent Admission
        ↓
Provider-backed Project Planner
        ↓
Plan Normalizer / Validator
        ↓
Project / Mission / TaskGraph / Phase / Batch persistence
        ↓
Review-file projection + implementation-root scaffolding
        ↓
planning_review_required (terminal for this submission)
        ↓
Desktop presents canonical plan; user reviews
        ↓
Explicit Resume Build command
        ↓
Reload + reconcile durable plan and exact Phase/Batch model
        ↓
Existing ProjectExecutionApplication
        ↓
Capability / Modality-aware Task routing
        ↓
Existing ProjectExecutionLoop
        ↓
ActionProtocol → ActionValidator → ActionExecutor
        ↓
Implementation Workspace
        ↓
Existing Verification / Recovery / Revision Authorities
```

## Responsibility Matrix

| Component | Responsibility | May mutate Workspace? | May execute Tasks? |
|---|---|---:|---:|
| Generic Intent Resolver | classify semantic request | No | No |
| Provider-backed Planner | generate Mission/Project/TaskGraph plan | No | No |
| Plan Normalizer/Validator | validate canonical plan | No | No |
| Project Control-Plane Materializer | persist canonical Project state and deterministic review-only planning projections | Limited to review-file projection through the existing WorkspaceManager boundary; no implementation artifacts | No |
| Desktop Project Overview | present canonical plan/lifecycle and submit explicit Resume Build | No | No |
| Resume Build composition | reload/reconcile the durable plan and delegate to ProjectExecutionApplication | No | No |
| Task Router | assign compatible Provider/session | No | No |
| ProjectExecutionLoop | orchestrate executable Project Tasks | No direct filesystem mutation | **Yes — sole Project execution authority** |
| ActionProtocol | canonicalize/represent authorized Action | No | No |
| ActionValidator | authorize/validate Action | No | No |
| ActionExecutor | execute validated Action | **Yes — sole Workspace mutation boundary** | Bounded Action execution only |
| Verification | produce/assess evidence | No | No |
| Revision Control Plane | admit/reconcile/version Project changes | No | No |

## Plan Review and Resume Contract

A generic natural-language Project submission is a two-stage operation:

1. **Plan stage:** validate provider output, persist the canonical plan, write reviewable planning files, and return planning_review_required. No implementation Task starts in this request.
2. **Build stage:** only an explicit Resume Build command may reload/reconcile the plan and enter the existing ProjectExecutionApplication / ProjectExecutionLoop.

Resume MUST preserve the durable validated ProjectExecutionModel's Phase/Batch grouping. The application boundary validates plan ID, project ID, and TaskGraph identity before accepting a supplied model. When durable revised execution exists, its persisted active model remains authoritative.

The Desktop adapter MUST preserve the complete Project detail API payload, including top-level plan, TaskGraph, tasks, execution, lifecycle, verification, routing, and activity fields. Missing evidence remains unknown rather than inferred.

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
- project deterministic review-only planning files and technology-specific implementation-root directories through the existing WorkspaceManager boundary;
- persist execution identity/state through existing stores.

The review-file projection is bounded to plan, requirements, architecture/technology decisions, phases, batches, tasks/dependencies, routing, and verification expectations. It must be idempotent, reject conflicting existing files and symlinks, and must not write implementation source artifacts or execute Tasks. Implementation artifacts remain behind the canonical ActionProtocol → ActionValidator → ActionExecutor boundary.

It may not:

- execute Tasks;
- generate or mutate implementation artifacts;
- route a provider;
- verify Task completion by itself.

### ProjectExecutionLoop

The existing ProjectExecutionLoop is the only Project-level orchestration authority.

Phase 25 composes with it. It does not replace it.

### Workspace

All implementation-artifact filesystem mutation remains behind:

`ActionProtocol → ActionValidator → ActionExecutor → Workspace`.

The only bounded pre-build exception is deterministic review-only planning projection (plan, requirements, architecture/technology decisions, phases, batches, tasks/dependencies, routing, verification expectations, and implementation-root directories) through the existing WorkspaceManager API. This projection is control-plane materialization, not provider execution: it accepts only the validated canonical plan, rejects symlinks/conflicting files, is idempotent for exact content, and cannot write implementation source artifacts. Providers cannot call this projection or mutate Workspace directly.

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
