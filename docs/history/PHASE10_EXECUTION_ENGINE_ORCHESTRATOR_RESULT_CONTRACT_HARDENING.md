# Phase 10 — ExecutionEngine Orchestrator Result Contract Hardening

## Scope
ExecutionEngine previously consumed `Orchestrator.execute()` output directly and iterated over it before checking result count. This allowed an unexpected Orchestrator exception, non-list output, count mismatch, or malformed result object to escape or produce partial per-action events.

## Implementation
`ExecutionEngine._execute_actions()` now:

- catches unexpected exceptions from `Orchestrator.execute()` and converts them to a terminal execution failure;
- requires the Orchestrator output to be a `list`;
- requires the result count to exactly match the input action count before per-action processing;
- requires every result to be a valid `ActionResult` with boolean `success`, string `message`, and dict `data`;
- fails closed before publishing per-action events when the collection is malformed or inconsistent;
- preserves the existing valid execution path and action/file-change tracking;
- aligns the single-provider Bridge provider identity check with the exact identity contract used by MultiProviderExecutor.

## Architecture Impact
This reinforces ADR-007 (`Fail-Closed at Execution Boundaries`) and adds ADR-009 (`Orchestrator Result Boundary`). No new lifecycle state or backend API contract was introduced.

## Validation
Pending local validation after implementation.

Expected commands:

```bash
python -m unittest \
  tests/test_execution_engine_action_results_contract.py \
  tests/test_action_executor_contract.py \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py \
  tests/test_decision_aggregator.py

python -m py_compile \
  agent/actions/executor.py \
  agent/execution/multi_provider_executor.py \
  agent/execution/execution_engine.py \
  agent/core/decision_aggregator.py

git diff --check
```
