# Backend Testing & Validation

## Policy
Validation باید ابتدا مستقیم و کم‌هزینه باشد و فقط در صورت نیاز integration/E2E اضافه شود. هر claim وضعیت باید evidence واقعی داشته باشد.

## Current Regression Evidence
آخرین regression مربوط به Multi-Provider:

```text
python -m unittest \
  tests/test_decision_aggregator.py \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py

Ran 14 tests in 0.056s
OK
```

## Required Coverage Areas
- aggregation consensus/no-consensus/partial failure
- provider deduplication و bounded fan-out
- single execution of winner action
- fail-closed malformed action
- explanation-only response
- lifecycle cancellation/timeout/concurrency

## Test Discipline
تست تکراری یا بدون ارزش اثباتی اضافه نشود. نام test باید contract مورد نظر را روشن کند.
