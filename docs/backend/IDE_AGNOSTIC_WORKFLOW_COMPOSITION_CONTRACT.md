# Phase 17 Batch 5 — IDE-Agnostic Workflow Composition Contract

## Status

Validated implementation contract for Phase 17 Batch 5.

Batch 5 extends the existing Computer Use and Process boundaries with a bounded, typed workflow-composition layer. It does not introduce a second execution authority.

## Scope

The batch defines a deterministic composition boundary for short developer workflows that combine already-authorized capabilities:

- application discovery;
- window discovery;
- screen observation;
- guarded pointer/keyboard input;
- bounded terminal/process execution;
- bounded waiting;
- explicit verification.

The composition layer owns sequencing and workflow-level validation only. It does not own operating-system automation, subprocess creation, filesystem access, provider selection, planning, scheduling, or verification implementation.

## Canonical execution path

Workflow intent must remain inside the existing action architecture:

`Workflow Intent → bounded workflow composition → ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted platform adapter`

Process steps continue through the existing Computer Use process boundary:

`Workflow → computer_use/RUN_PROCESS → TerminalProcessBoundary → ProcessManager`

No workflow step may bypass ActionExecutor, ComputerUseEngine, TerminalProcessBoundary, or ProcessManager.

## Typed workflow model

The composition boundary must use immutable records.

### WorkflowRequest

Required fields:

- `workflow_id: str`
- `request_id: str`
- `steps: tuple[WorkflowStep, ...]`
- `max_steps: int`
- `timeout_seconds: int`

Optional:

- `verification_policy`: immutable bounded policy data.

Required invariants:

- `workflow_id` and `request_id` are non-empty canonical strings with no surrounding whitespace.
- `steps` is immutable and non-empty.
- `1 <= len(steps) <= max_steps`.
- `max_steps` has a fixed implementation ceiling.
- `timeout_seconds` is a positive integer and does not exceed the implementation/process timeout ceiling.
- mutable caller-owned collections must not remain aliased into the request.

### WorkflowStep

Each step is immutable and contains:

- stable step identifier;
- typed capability;
- capability parameters;
- optional step timeout.

The step identifier must be unique within a workflow and must be a non-empty canonical string.

The capability is an explicit enum. The initial Batch 5 capability set is:

- `DISCOVER_APPLICATION`
- `DISCOVER_WINDOW`
- `READ_SCREEN`
- `CLICK`
- `DOUBLE_CLICK`
- `TYPE_TEXT`
- `PRESS_KEY`
- `HOTKEY`
- `SCROLL`
- `DRAG`
- `RUN_PROCESS`
- `WAIT`
- `VERIFY`

The composition contract does not add arbitrary action names.

## Capability parameter boundary

Workflow steps carry intent parameters only. They do not carry:

- adapter instances;
- subprocess handles;
- filesystem handles;
- provider credentials;
- shell strings;
- implementation callbacks;
- arbitrary Python objects;
- platform-specific automation objects.

The composer translates a valid workflow step into the existing `ActionRequest` representation. It does not execute the action itself.

Capability-specific parameter validation remains owned by the existing action/computer-use boundaries where applicable.

## Ordering and execution semantics

Execution is deterministic and strictly ordered by the tuple order in `WorkflowRequest.steps`.

For each step:

1. validate workflow and step invariants before execution;
2. translate the step to an existing canonical `ActionRequest`;
3. delegate through `ActionExecutor`;
4. record the bounded result;
5. continue only when the result is successful.

A failed or cancelled step stops the workflow. Later steps must not execute after failure.

The composer must not perform autonomous retry, branching, recovery, replanning, or parallel execution.

## Timeout and cancellation

The workflow has a total bounded timeout.

Each step may have a smaller positive timeout, but no step may exceed the workflow timeout or the underlying authority's configured limit.

Timeout is enforced by the composition layer and bounded against the remaining workflow budget. Cancellation remains inherited from the existing request/execution lifecycle; this Batch 5 composer does not expose a new cancellation API or create an independent cancellation/process lifecycle. When an underlying canonical action returns an unsuccessful/cancelled outcome, the workflow stops without retry.

The implementation must avoid blocking an async event loop if the surrounding runtime invokes workflow execution from an async request path.

## Verification

`VERIFY` is an explicit workflow capability, not an implicit postcondition engine.

Verification input must remain bounded and declarative. The workflow composer may delegate verification to an existing verification/action boundary where repository evidence supports it.

Batch 5 must not introduce OCR, semantic vision planning, autonomous assertions over arbitrary UI state, or a new verification engine.

## Failure and security semantics

The workflow boundary is fail-closed.

Reject:

- malformed workflow records;
- unknown capabilities;
- duplicate step identifiers;
- empty identifiers;
- excessive step count;
- excessive timeout;
- malformed capability parameters;
- unexpected implementation fields;
- unsupported platform capabilities;
- actions rejected by ActionValidator or ComputerUsePolicy.

The composition layer must never weaken an existing security boundary.

In particular:

- no arbitrary shell execution;
- no direct subprocess calls;
- no direct filesystem mutation/read;
- no direct platform API calls;
- no symlink/path policy duplication;
- no provider-controlled adapter selection;
- no secret extraction;
- no destructive-action bypass.

## IDE agnosticism

The contract deliberately avoids IDE vendor names and automation APIs.

An IDE workflow is represented through generic application/window/screen/input/process capabilities. Vendor-specific behavior belongs behind a trusted platform adapter only when a later batch establishes a concrete contract and evidence.

The existing legacy `ide` action remains outside this batch unless repository evidence requires a separate migration contract.

## TaskGraph relationship

The existing `TaskGraph` remains the canonical model for mission/task dependencies and bounded parallelism.

Batch 5 must not introduce a second workflow dependency graph.

A `WorkflowRequest` represents one bounded sequential composition attached to an already-existing task/request identity. It is not a replacement for `TaskGraph`.

## Non-goals

- new scheduler;
- new planner or replanner;
- autonomous agent loop;
- parallel workflow execution;
- dynamic workflow mutation;
- provider selection;
- IDE-vendor-specific automation;
- OCR/vision reasoning;
- arbitrary shell/command execution;
- direct subprocess or filesystem access;
- new ProcessManager;
- new ComputerUseEngine;
- new Workspace authority;
- implicit retries or recovery;
- permission escalation.

## Required validation

The Batch 5 implementation must provide direct tests for:

1. immutable workflow/step records;
2. maximum workflow/step bounds;
3. duplicate/unknown/malformed step rejection;
4. deterministic ordering;
5. translation to canonical `ActionRequest`;
6. stop-after-failure semantics;
7. workflow timeout bounding and inherited cancellation semantics;
8. fail-closed unsupported capabilities;
9. no direct subprocess/filesystem/platform authority;
10. regression of existing Computer Use and Process boundaries.

Required repository validation remains:

- focused Batch 5 test suite;
- relevant Phase 17 Computer Use regression suite;
- backend `compileall`;
- `git diff --check`.

Local developer validation is authoritative.

## Architectural invariant

The Batch 5 composition layer is an orchestration boundary, not an execution authority.

Its only responsibility is to validate a bounded workflow, deterministically translate each step to an existing canonical action, delegate execution, and return bounded results.
