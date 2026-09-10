# Validation Log

این سند evidence-only است؛ ادعاهای وضعیت باید با command/test واقعی ثبت شوند.

## Current Multi-Provider Regression

```text
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
python -m unittest \
  tests/test_decision_aggregator.py \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py
```

Result:

```text
..............
----------------------------------------------------------------------
Ran 14 tests in 0.056s

OK
```

### Covered Contracts
- consensus / no-consensus
- partial provider failure
- provider deduplication
- deterministic winner selection
- winner-only action execution
- fail-closed unknown action at execution boundary
- explanation-only semantic response
- aggregation contract fields

## Documentation Migration Validation
- ساختار جدید باید شامل تمام domainهای canonical باشد.
- legacy documents به‌عنوان compatibility pointers نگهداری می‌شوند تا اطلاعات تاریخی از دست نرود.
- هیچ تغییر Backend/Desktop در این migration انجام نمی‌شود.
