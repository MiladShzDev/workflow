# Validation Log

این سند evidence-only است؛ ادعاهای وضعیت باید با command/test واقعی ثبت شوند.

## Phase 8 — Production Hardening

### CI Baseline
- Run ID: `34589824690`
- Commit: `17424828a6ae2907710a50564fd01b73a01025b5`
- Job: `backend (3.12)`
- Conclusion: `success`

### Provider Result Resilience
- Commit: `d8ccbd5ed0fe898b0efa8c1f222de51836f04822`
- Run ID: `34590225994`
- Job: `backend (3.12)`
- Conclusion: `success`
- Contract validated: malformed result from one provider is isolated as provider failure while valid provider results remain successful.

### RequestWorker → ExecutionEngine Failure Lifecycle
- Commit: `e50a7505083facb43afdc6994c437ceb0485e892`
- Run ID: `34590322670`
- Job: `backend (3.12)`
- Conclusion: `success`
- Contract validated: engine exception becomes failed request response, worker stops running, engine executes once, and terminal request cannot be resubmitted.

### Execution Boundary / ActionExecutor Failure Injection
- Test commit: `a3e9e2ff4595c769f75cdc5a805ecc13aa87cbfa`
- CI Run ID: `34590739621`
- Job: `backend (3.12)`
- Conclusion: `success`
- Test file: `backend/tests/test_action_executor_failure.py`
- Contracts validated:
  - ActionExecutor validates the action before dispatch.
  - A real action exception propagates to the lifecycle boundary.
  - The failing action executes exactly once.
  - Orchestrator does not execute the following action after the failure.
  - No workspace artifact is created by the failing fixture.

### Latest CI Result
- Workflow execution: **validated**
- Dependency installation: **passed**
- Backend compilation: **passed**
- Full backend unit-test discovery: **passed**
- Phase 8 execution-boundary failure-injection slice: **validated**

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