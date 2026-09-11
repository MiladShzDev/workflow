# Validation Log

این سند evidence-only است؛ ادعاهای وضعیت باید با command/test واقعی ثبت شوند.

## Phase 9 — Desktop ↔ Backend Integration & E2E Hardening

### Slice 9.4 — Cross-Layer Lifecycle Hardening

- Implementation commit: `208d885eac3b95404dc5474b0b44df4c236fd3e3`
- Change: deduplicate propagated request cancellation in `RequestWorker` so one active request cancellation schedules at most one Engine cancellation at a time.
- Backend CI Run ID: `34611043628`
- Job: `backend (3.12)`
- Conclusion: **success**
- CI steps validated:
  - dependency installation — passed
  - backend compilation — passed
  - full backend unittest discovery — passed

Contracts validated by this change:
- Request cancellation reaches the execution layer.
- Execution-layer cancellation can propagate toward the Provider Bridge.
- Provider Bridge cancellation targets the Desktop Bridge with the same `request_id`.
- Repeated cancellation signals do not schedule duplicate Engine cancellation operations while the first cancellation is active.

Not yet validated by repository CI/local evidence:
- Desktop `flutter analyze` / `flutter test` after this latest backend change.
- A single cross-layer E2E test spanning Desktop TaskService through the live Bridge boundary.
- Complete timeout and success/failure propagation across all runtime layers.

### Slice 9.3 — Bridge Lifecycle Hardening

- Lifecycle implementation commit: `faff53f2f07a1f6ec9dba5c36a790884aa72235b`
- Cancellation endpoint commit: `a906c9674facaa6231305d54a3404a47f935d4fe`
- Cancellation contract test commit: `6173051ee0213688fa13c2e728773cb71db44fd8`
- Validation environment: local Flutter Desktop
- Commands executed:

```text
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
flutter test
```

- `flutter analyze` result: `No issues found!`
- `flutter test` result: `00:00 +15: All tests passed!`
- Tests: **16/16 passed**

Contracts validated by the Slice 9.3 implementation/tests:
- Active bridge requests are tracked by `request_id` and cleaned up after completion/failure/cancellation.
- Cancellation is represented explicitly and stops response polling.
- JavaScript execution timeout is bounded at 10 seconds and produces `javascript_timeout`.
- Response observation timeout is bounded at 60 seconds and produces `response_timeout`.
- Provider controller replacement/unregister is detected and produces `provider_disconnected`.
- `POST /cancel` validates its payload and returns `request_not_active` when the request is not active.
- Lifecycle failure paths do not produce false success.

### Slice 9.2 — Bridge Input / Contract Hardening

- Implementation commits: `134cea882f26fb9769418b391d9f216d1a0ef5e9`, `dc96bff40cc907807e56df31072a257ae4ca212f`, `42ad6cd040870827ea5143eda45d288de31386cc`, `7354d40b366616899866257a3a17de08289eed6e`
- Validation environment: local Flutter Desktop
- Contracts validated: malformed JSON/object, missing/blank request ID, unknown provider application failure, invalid provider response query.
- Local `flutter analyze` passed and the bridge contract tests passed before Slice 9.3 lifecycle additions.

### Slice 9.1 — Task API Contract Hardening

- Implementation commit: `4a8706a6759d5f0fcc240d3b5d8ac3636fe69ef9`
- Test commit: `842744ffbd68495349f89c16562601b80540a36b`
- Validation environment: local Flutter Desktop
- Commands executed:

```text
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
flutter test
```

- `flutter analyze` result: `No issues found!`
- `flutter test` result: `00:07 +6: All tests passed!`
- Tests: **6/6 passed**

Contracts validated:
- Backend task rejection (`success: false`) is returned directly and does not enter the polling lifecycle.
- Accepted task with a valid request ID enters status polling and reaches terminal completion.
- Accepted task without a request ID does not start polling.
- Malformed submit payload does not enter the polling lifecycle.
- Status response with `success: false` is converted into a failed request state without false completion.
- Malformed status payload does not produce a false completion state.
- `TaskService` HTTP access is injectable for deterministic contract tests while production behavior remains unchanged.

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

### Provider Action Validation E2E
- Test commit: `b51a0c3657b440eb2656fd78f6f0287cbba17133`
- CI Run ID: `34591178061`
- Job: `backend (3.12)`
- Conclusion: `success`
- Contract validated: provider-originated action crosses the canonical ActionProtocol/ActionValidator/ActionExecutor boundary and workspace path traversal is rejected without mutation.

### Request Pending-Task Resource Limit
- Implementation commit: `73cf42e4125500429bc8b56955a981a86bfc0b89`
- Test commit: `a71730b6f78e303b187e1479655eaef8efbe45c6`
- CI Run ID: `34591506827`
- Job: `backend (3.12)`
- Conclusion: `success`
- Contract validated: RequestWorker rejects new submissions once the configured pending-task bound is reached, while existing running/queued requests remain bounded and cancellation frees the slot.
- Configuration: `MYAGENT_MAX_PENDING_REQUESTS`, default `100`; value must be at least `1` and at least `max_concurrent_requests`.

### Task API Queue Saturation
- Test commit: `04bd4c94a16d735c15ccff673af4b265cd424256`
- Initial CI Run ID: `34592019190`
- Initial conclusion: `failure` — the integration test exposed that queue rejection did not include an explicit `success: false` response field.
- Test file: `backend/tests/test_api_task_queue_saturation.py`
- Fix commit: `719198b4d7faa831d5626e792cf9873ac84c8ed2`
- Validation CI Run ID: `34592053483`
- Job: `backend (3.12)`
- Final conclusion: `success`
- Contracts validated:
  - `POST /api/v1/task` does not report queue rejection as success.
  - Queue rejection returns `status: failed` and `message: Task could not be queued`.
  - A rejected request retains a coherent terminal `failed` state in `RequestStateManager`.
  - Full backend compilation and unittest discovery pass in CI.

### Latest CI Result
- Workflow execution: **validated**
- Dependency installation: **passed**
- Backend compilation: **passed**
- Full backend unit-test discovery: **passed**
- Phase 8 resource-limit slice: **validated**
- Phase 8 API queue-saturation boundary: **validated**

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
