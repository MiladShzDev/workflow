# Phase 10 — Provider Failure Terminal Event Hardening

## Context
در مسیر single-provider، `ExecutionEngine` پس از دریافت Bridge result معتبر اما با `success=False`، task را به `failed` منتقل می‌کرد و execution failure را برمی‌گرداند؛ اما `execution_result_ready` منتشر نمی‌شد.

این باعث می‌شد task lifecycle و event lifecycle برای یک terminal failure همگام نباشند.

## Decision
هر terminal provider execution failure باید:

1. یک execution failure canonical بسازد؛
2. task را به `failed` منتقل کند؛
3. `execution_result_ready` را با همان failure منتشر کند؛
4. سپس response نهایی failure را برگرداند.

## Implementation
- `backend/agent/execution/execution_engine.py`
- `backend/tests/test_execution_engine_provider_failure_lifecycle.py`
- `docs/protocols/ACTION_PROTOCOL.md`

Failure payload اکنون `reason`، `metadata`، `raw` و `semantic` را نیز به‌صورت JSON-safe حفظ می‌کند.

## Validation
Validation واقعی با دستور زیر انجام شد:

```bash
python -m unittest \
  tests/test_execution_engine_provider_failure_lifecycle.py \
  tests/test_execution_engine_multi_provider.py \
  tests/test_execution_engine_action_results_contract.py

python -m py_compile \
  agent/execution/execution_engine.py

git diff --check
```

Evidence:

```text
Ran 15 tests in 0.013s
OK
```

`py_compile` و `git diff --check` نیز بدون خطا اجرا شدند.

بنابراین این milestone **validated** است.
