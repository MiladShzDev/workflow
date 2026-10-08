# Phase 25 — Batched Autonomous Project Execution Implementation — 2026-10-07

## 2026-10-08 follow-up — durable planning intent

The existing Project control-plane materializer now serializes and restores structured Documentation Intent and the structured architecture plan. Restored documentation bindings are checked against the canonical Phase/Batch/Task grouping and complete-file Task output contract. Focused round-trip assertions were added; local execution has not been performed, and this does not constitute Phase 25.7 acceptance.

## Status

**IMPLEMENTED — VALIDATION PENDING**

This implementation is the first code slice of the batched autonomous Project orchestration extension contract:

`docs/backend/BATCHED_AUTONOMOUS_PROJECT_ORCHESTRATION_EXTENSION_CONTRACT.md`

It extends the existing TaskGraph, deterministic scheduler, ProjectExecutionState, ProjectExecutionLoop, durable state persistence, routing and GenericProjectExecutionComposition boundaries. It does not introduce a second scheduler or execution engine.

## Implemented boundary

The generic Project composition now invokes the existing ProjectExecutionLoop in bounded batch-checkpoint mode.

The execution semantics are:

`INITIALIZED → execute current Batch → verify Tasks → PAUSED_AT_BATCH_CHECKPOINT`

and on the next explicit execution/resume invocation:

`PAUSED_AT_BATCH_CHECKPOINT → select next Batch → execute → verify → checkpoint`

When the final Batch completes and all Tasks are verified, the existing terminal state remains:

`COMPLETED + VERIFIED`

## Code changes

- `TaskScheduler`
  - added `CHECKPOINTED` as a non-terminal scheduling outcome;
  - accepts durable already-completed Task identities;
  - accepts a bounded set of Task identities at which scheduling must stop.
- `ProjectExecutionState`
  - added `PAUSED_AT_BATCH_CHECKPOINT`;
  - preserved the existing single active-task and verification invariants.
- `ProjectExecutionLoop`
  - added opt-in `stop_at_batch_checkpoint`;
  - selects the persisted current Batch on first execution;
  - selects the next Batch after a durable batch checkpoint;
  - passes verified prior Tasks as scheduler prerequisites;
  - converts a reached checkpoint into durable `PAUSED_AT_BATCH_CHECKPOINT`;
  - still converts a fully verified final Batch into the existing `COMPLETED` state.
- `GenericProjectExecutionComposition`
  - enables batch checkpoint mode for generic Project execution.
- Regression coverage
  - added a two-Batch execution test proving first-run stop and second-run advancement without duplicate execution.

## Next implementation slice — Task output contract execution binding

The provider-planned `TaskOutputContract` is now carried by `ProjectPlan` and durably persisted by the existing Project control-plane materializer. Production provider execution resolves the contract by `task_id`, converts the provider text response into a canonical `ActionRequest`, and delegates the resulting mutation through the existing `ActionExecutor` path. No provider receives Workspace access and no second mutation authority is introduced.

Whole-file modes are executable today:

- `CREATE_FILE` → canonical `create_file` ActionRequest.
- `REPLACE_FILE` / `UPDATE_FILE` → canonical `write_file` ActionRequest.

`UPDATE_SECTION` and `UPDATE_SYMBOL` remain fail-closed because the current canonical ActionProtocol has no partial-file mutation operation.

Regression coverage now includes the production executor boundary: a provider response is bound to the planned target path and written only through the existing ActionExecutor.

## Follow-up implementation slice — provider-backed structured architecture plan

- Extended `ProviderProjectPlanningAdapter` to accept optional structured `architecture_plan` data.
- Normalizes technology selections and bounded architecture fields through the existing `ProjectArchitecturePlan` domain model/builder.
- Attaches the resulting plan to the canonical `ProjectPlan`; project/workspace identity mismatch and conflicts with caller-supplied architecture constraints fail closed.
- Added contract tests for structured materialization, malformed architecture payloads, preservation of a supplied plan, and prompt schema visibility.
- The existing architecture-plan persistence contract remains the durable persistence authority; this adapter change itself does not add a new persistence path.
- Structured Documentation Intent is still not modeled or durably bound. Checkpoint/resume acceptance and real Desktop E2E remain pending.

## Architectural invariants

- TaskGraph remains the dependency authority.
- DeterministicTaskScheduler remains the scheduling authority.
- ProjectExecutionLoop remains the Project execution authority.
- Provider routing remains delegated to the existing routing boundary.
- Workspace mutation remains outside this slice and continues through the existing canonical Action boundary.
- Verification and recovery remain the existing authorities.
- No provider receives direct Workspace access.
- No parallel ProjectExecutionLoop or second scheduler is introduced.

## Validation state

Developer-machine validation has not been executed in this environment, so this document does not claim local PASS or Phase 25.7 acceptance.

The implementation commits in this slice are source changes only; no Desktop E2E evidence is being inferred from repository state.

GitHub Actions results are informational only and are not treated as acceptance evidence under the project rules.

The required next validation is the developer-machine focused backend test/compile/diff-check suite, followed by the real Desktop E2E acceptance defined by Phase 25.7.


## Follow-up — Structured Documentation Intent (2026-10-08)

The provider planning adapter now requires bounded documentation intent entries identifying artifact path, purpose, owning Phase/Batch/Task, content responsibility, and verification expectation. Materialization checks ownership against the canonical Phase/Batch model and requires the documentation artifact path to match the owning Task's complete-file output contract. Focused tests were added but have not been run locally. This slice does not yet serialize Documentation Intent into durable Project control-plane state; Phase 25.7 remains open.
