# Validation Log

این سند evidence-only است؛ ادعاهای وضعیت باید با command/test واقعی ثبت شوند.

## Phase 8 — Backend CI Baseline

Workflow: `.github/workflows/backend-ci.yml`

Validated GitHub Actions run:
- Run ID: `34589824690`
- Commit: `17424828a6ae2907710a50564fd01b73a01025b5`
- Event: `push` to `main`
- Job: `backend (3.12)`
- Conclusion: `success`

Successful CI steps:
- Set up job
- Checkout
- Set up Python 3.12
- Install dependencies from `backend/requirements.txt`
- Compile backend Python sources with `compileall`
- Run backend unit tests with `unittest discover`
- Complete job

### Phase 8 CI Result
- Workflow execution: **validated**
- Dependency installation: **passed**
- Backend compilation: **passed**
- Full backend unit-test discovery: **passed**
- CI baseline exit criteria: **met**

## Phase 7 — Request Lifecycle + Multi-Provider Regression

Command executed in the user's local backend environment:

```text
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
python -m unittest \
  tests/test_request_worker.py \
  tests/test_request_lifecycle.py \
  tests/test_decision_aggregator.py \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py
```

Result:

```text
.........................
----------------------------------------------------------------------
Ran 25 tests in 0.398s

OK
```

### Covered Contracts
- RequestWorker queued/running cancellation
- request-level timeout and cleanup
- request concurrency bound
- terminal-state integrity
- multi-provider forwarding through TaskRunner/RequestWorker/ExecutionEngine
- provider timeout/cancellation cleanup
- consensus / no-consensus
- partial provider failure
- provider deduplication
- deterministic winner selection
- winner-only action execution
- fail-closed unknown action at execution boundary
- explanation-only semantic response
- aggregation contract fields

### Phase 7 Result
- Request lifecycle hardening: validated
- Multi-provider execution hardening: validated
- Terminal-state correctness: validated
- Resource/task cleanup: validated
- Bounded concurrency: validated
- Phase 7 exit criteria: **met**

## Previous Multi-Provider Regression

```text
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

## Documentation Migration Validation
- ساختار جدید باید شامل تمام domainهای canonical باشد.
- legacy documents به‌عنوان compatibility pointers نگهداری می‌شوند تا اطلاعات تاریخی از دست نرود.
- هیچ تغییر Backend/Desktop در این migration انجام نمی‌شود.