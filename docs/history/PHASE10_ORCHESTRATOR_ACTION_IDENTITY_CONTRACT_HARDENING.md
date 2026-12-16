# Phase 10 — Orchestrator Action Identity Contract Hardening

## Problem
`ActionPlanner` intentionally sorts actions by execution priority. `Orchestrator` therefore executes actions in planner order, which can differ from the original Action list order.

The previous `Orchestrator.execute()` contract returned only `ActionResult` objects. `ExecutionEngine` correlated those results with the original `actions` list using `zip(actions, action_results_raw)`. This created a semantic mismatch: a result for one executed action could be reported, persisted, and attributed to another action.

The risk was especially important under fail-fast execution. If a higher-priority action failed after a lower-priority action had already executed, the returned result collection could be shorter than the original input and index-based correlation could associate the failure with an action that never ran.

## Implementation
Added `ActionExecutionResult` to `backend/agent/actions/models.py`:

- `request: ActionRequest`
- `result: ActionResult`

`Orchestrator.execute()` now returns `list[ActionExecutionResult]` and explicitly pairs every runtime result with the exact `ActionRequest` that was executed.

`ExecutionEngine` now validates the wrapper and nested result contract before processing. It consumes `executed.request` and `executed.result` directly rather than correlating by list index.

This preserves planner ordering, fail-fast semantics, action events, file-change tracking, and task lifecycle semantics without duplicating planner logic inside `ExecutionEngine`.

## Validation
Focused regression coverage includes:

- Orchestrator preserves identity after planner reordering.
- Orchestrator preserves identity for fail-fast failure.
- ExecutionEngine rejects malformed orchestrator result entries.
- ExecutionEngine preserves the exact action identity when orchestrator results are reordered.
- File-change tracking uses the actually executed action name.

Validation command:

```bash
python -m unittest \
  tests/test_orchestrator_action_identity_contract.py \
  tests/test_execution_engine_action_results_contract.py

python -m py_compile \
  agent/actions/models.py \
  agent/orchestrator.py \
  agent/execution/execution_engine.py

git diff --check
```

## Architectural Result
The execution boundary now carries action identity explicitly:

`ActionRequest → ActionPlanner → Orchestrator → ActionExecutionResult(request, result) → ExecutionEngine`

This removes an implicit positional contract between planner output and execution reporting.
