# Phase 10 — ExecutionEngine Orchestrator Result Contract Hardening

## Scope
ExecutionEngine previously consumed `Orchestrator.execute()` output directly and iterated over it before validating its runtime shape. This allowed an unexpected Orchestrator exception, non-list output, or malformed result object to escape or produce unsafe downstream processing.

## Implementation
`ExecutionEngine._execute_actions()` now:

- catches unexpected exceptions from `Orchestrator.execute()` and converts them to a terminal execution failure;
- requires the Orchestrator output to be a `list`;
- requires at least one result for a non-empty action collection and rejects output longer than the requested action collection;
- requires every returned result to be a valid `ActionResult` with boolean `success`, string `message`, and dict `data`;
- validates the collection before publishing per-action events;
- preserves fail-fast Orchestrator semantics: a shorter result list is valid when Orchestrator stops after an Action failure, and the returned failure result remains visible in `execution.actions`;
- preserves valid execution and action/file-change tracking;
- aligns the single-provider Bridge provider identity check with the exact identity contract used by MultiProviderExecutor.

## Regression Correction
The initial implementation incorrectly required the Orchestrator result count to exactly match the input action count. The real Orchestrator intentionally stops after the first failed Action, so this would incorrectly turn legitimate partial execution into a contract failure. The guard was corrected to reject only empty collections and collections longer than the input.

An existing Multi-Provider test also used a duck-typed ActionResult object. The test was aligned with the actual runtime contract by using the canonical `ActionResult` type.

## Architecture Impact
This reinforces ADR-007 (`Fail-Closed at Execution Boundaries`) and ADR-009 (`Orchestrator Result Boundary`). No new lifecycle state or backend API contract was introduced.

## Validation
Initial validation after the first implementation found two regressions:
- fail-fast partial provider execution incorrectly returned `failed` because the result count was shorter than the action count;
- an existing test fixture used a duck-typed result and was rejected by the new canonical `ActionResult` contract.

Both issues were corrected. Final validation is pending.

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
