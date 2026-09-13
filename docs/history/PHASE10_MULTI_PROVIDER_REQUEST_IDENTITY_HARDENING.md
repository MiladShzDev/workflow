# Phase 10 — Multi-Provider Request Identity Hardening

## Gap
`MultiProviderExecutor` validated provider identity, success type, result text, and actions shape, but did not validate the `request_id` returned by the Bridge. It then overwrote the returned request identity with the executor's local `request_id`, which could mask a cross-request response.

## Implementation
`MultiProviderExecutor` now:
- requires `request_id` to be present, a non-empty string, and exactly equal to the execution request ID;
- converts missing/malformed request identity into `Invalid provider result`;
- converts mismatched request identity into `Request identity mismatch`;
- preserves the validated Bridge result instead of overwriting `provider` or `request_id`.

## Tests
Added dedicated coverage for:
- request identity mismatch isolation;
- missing request identity rejection;
- preservation of request identity in normalized results.

## Validation Evidence
Pending local validation by the project owner.

Expected validation:

```bash
python -m unittest \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py \
  tests/test_execution_engine_provider_request_identity_contract.py \
  tests/test_execution_engine_provider_failure_lifecycle.py

python -m py_compile \
  agent/execution/multi_provider_executor.py \
  agent/execution/execution_engine.py

git diff --check
```
