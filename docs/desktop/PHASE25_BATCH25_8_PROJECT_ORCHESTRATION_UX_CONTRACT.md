# Batch 25.8 Desktop Project-Orchestration Presentation Contract

## 1. Purpose

This contract defines how the Desktop presents existing Phase 25 Project orchestration and lifecycle state.

It is a presentation contract. It does not define new backend lifecycle semantics.

## 2. Canonical Presentation Model

The Project surface consumes:

- request/intent identity;
- Mission identity/objective;
- Project identity/version/revision;
- Workspace identity;
- Phase/Batch/TaskGraph state;
- Task execution state;
- provider assignment/session evidence;
- verification evidence;
- result/artifact references;
- supported resume/revision/conflict state.

When a field is unavailable, the UI must represent it as unavailable/unknown rather than infer it.

## 3. State Mapping

Presentation state is a deterministic mapping from canonical backend state to labels, icons and visual semantics.

The UI MUST NOT create a new execution lifecycle state merely to simplify presentation.

Execution terminal state and verification admission are separate:

`execution = completed` does not imply `verification = passed`.

## 4. Project Navigation

For an admitted Project, the Desktop SHALL provide access to:

1. Overview
2. Plan / TaskGraph
3. Execution
4. Verification / Result
5. Workspace
6. Activity / History

Provider/session diagnostics are secondary detail.

## API Payload Preservation

The Project detail service MUST preserve the complete successful API payload. Project metadata is nested under `payload.project`, while canonical `plan`, `task_graph`, `tasks`, `execution`, `lifecycle`, `verification`, provider history, routing decisions, and activity are top-level response fields. A service adapter must not flatten the Project context in a way that drops those sibling fields.

A Desktop projection test MUST use the actual API response shape and verify that a `planning_review_required` Project exposes its plan, lifecycle, tasks, and Resume Build action without inferring unavailable verification evidence.

## 5. Read-Only Projection Rules

Presentation adapters MAY reshape backend payloads for rendering, but:

- they must preserve canonical IDs;
- they must preserve canonical state;
- they must not change lifecycle meaning;
- they must not execute operations;
- they must not mutate Workspace or Project state;
- they must not persist inferred state.

## 6. Interaction Rules

Allowed UI interactions are limited to existing supported operations, for example:

- submit request;
- cancel supported request;
- refresh/reload;
- select Project/Task;
- open Workspace/file through existing Workspace service;
- invoke an existing supported resume/revision action when its backend contract is available.

The UI must not directly call ActionExecutor, ProcessManager or filesystem mutation APIs.

## 7. Provider Evidence

Provider information is observational:

- provider/session identity;
- capability/modality requirements;
- routing decision/reason when exposed;
- availability/health evidence when exposed.

Provider evidence must not be presented as proof of execution or verification.

## 8. Failure Semantics

- loading → explicit loading state;
- unavailable API → explicit unavailable/error state;
- missing Project evidence → empty/unknown state;
- cancellation → canonical cancellation state;
- failed execution → canonical failed state;
- recovery/revision → canonical state/evidence where available.

No fallback may silently convert unknown into completed, verified or healthy.

## 9. Accessibility

Primary navigation and actions must have semantic labels and keyboard focus.

Disabled/loading controls must not accept repeated submission.

Responsive layouts must preserve the Project context and primary action visibility at supported desktop widths.

## 10. Authority Invariant

`Desktop Presentation ≠ Execution Authority`

The only Workspace mutation boundary remains:

`ActionProtocol → ActionValidator → ActionExecutor → Workspace`

The only Project execution authority remains the existing `ProjectExecutionLoop`.
