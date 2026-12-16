# Phase 10 — Single-Provider Action Input Contract Hardening

## Status
Implementation complete; local validation pending.

## Gap identified
The multi-provider execution path already used `ActionProtocol.normalize_many_strict()`, but the single-provider path used permissive `normalize_many()`.

That allowed a malformed action entry inside an otherwise valid provider `actions` list to be silently dropped while valid sibling actions continued toward execution. This violated the fail-closed Action boundary and could make the executed action set differ from the provider payload without an explicit rejection.

## Implementation
`ExecutionEngine` now uses `ActionProtocol.normalize_many_strict()` for single-provider Bridge results.

Malformed action entries now produce a failed task before `Orchestrator.execute()` is called. Valid action lists retain the existing execution behavior.

## Test coverage
Added:
- malformed action entry is rejected before Orchestrator execution.
- valid single-provider actions continue to execute successfully.

## Validation evidence
Pending local execution of:

```bash
python -m unittest \
  tests/test_execution_engine_single_provider_action_contract.py \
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
