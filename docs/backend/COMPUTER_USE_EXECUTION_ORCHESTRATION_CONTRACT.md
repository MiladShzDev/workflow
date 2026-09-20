# Computer-Use Execution Orchestration Contract

## Purpose

Phase 17 Batch 7 adds a bounded orchestration boundary for sequential computer-use workflow execution.

The orchestrator coordinates already-defined workflow steps and delegates every action through the canonical `ActionExecutor`. It is not a platform adapter and does not execute processes, mutate the filesystem, capture screens, or inject input directly.

## Contract

- `WorkflowRequest` and `WorkflowStep` are treated as immutable inputs.
- Steps are validated and translated before the first action is executed.
- Steps execute strictly in declaration order.
- A failed, cancelled, or timed-out workflow does not execute subsequent steps.
- The workflow timeout is a total execution budget; each action receives a bounded remaining timeout.
- Unsupported workflow capabilities fail closed before any action is executed.
- The orchestrator returns deterministic per-step results and a terminal workflow status.
- Cancellation is represented by a trusted cancellation callback. The orchestrator never trusts provider output to cancel or select an adapter.
- Action execution remains exclusively behind `ActionExecutor` and its existing validation/registry boundaries.

## Non-goals

This batch does not add a new platform adapter, a second process authority, direct OS automation, background worker scheduling, or a replacement for `RequestWorker` lifecycle management.

## Acceptance evidence

Local unit and regression validation must be recorded in `docs/history/VALIDATION_LOG.md` before this batch is considered complete.
