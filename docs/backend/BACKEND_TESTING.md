## 2026-12-15 — Native ComfyUI progress projection local validation PASS

Developer-reported local evidence from `backend/`:
- `python -m pytest tests/test_comfyui_native_workflow_product_api.py` — **33 passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` about the deprecated `CallSpec2` alias.
- `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- `ruff format --check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **2 files already formatted**.

This validates the focused progress API contract and regressions. It does not establish live ComfyUI inference or universal model-family compatibility. Full command evidence: `docs/history/VALIDATION_LOG.md`.

---

## Native ComfyUI execution progress projection

The authenticated progress route must return only the request's task, lifecycle status and phase when both `request_id` and `conversation_id` match the in-memory request ledger. Unknown IDs and conversation-owner mismatches must return the same 404 code; graph content, request fingerprints, cached responses and asset payloads must not be exposed.

Focused API regressions cover the exact owner projection, non-disclosure of internal ledger fields and indistinguishable unknown/wrong-owner responses. Desktop service tests validate the response correlation and lifecycle enums; the workflow screen test holds execution open and verifies the phase label while polling. This projection is phase-only and does not claim node-level or percentage progress.

Required developer-local commands from `backend/`:
- `python -m pytest tests/test_comfyui_native_workflow_product_api.py`
- `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py`
- `ruff format --check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py`

Required developer-local commands from `desktop/`:
- `flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- `flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- `dart format --set-exit-if-changed lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`

From repository root, run `git diff --check`. These checks validate the API phase projection and Desktop display/polling only, not real ComfyUI model inference or node-level progress.

---

## Native ComfyUI workflow API exception and formatting validation — 2026-12-15

The native Product API's focused regression suite was run locally after the exception-handling correction and final Ruff formatting synchronization.

Developer-reported local evidence from `backend/`:
- `python -m pytest tests/test_comfyui_native_workflow_product_api.py` — **31 passed** (2.60 s); one non-failing AnyIO `PytestRemovedIn10Warning` notes the deprecated `CallSpec2` alias.
- `ruff check` across the six targeted manager/API implementation and test files — **All checks passed**.
- `ruff format --check agent/inference/chat_asset_manager.py agent/inference/chat_video_asset_manager.py api/comfyui_native_workflow_product.py tests/test_chat_asset_manager.py tests/test_chat_video_asset_manager.py tests/test_comfyui_native_workflow_product_api.py` — **6 files already formatted**.

This closes local validation for the focused native Product API regression suite and the six-file Ruff lint/format scope. It does not claim a new wildcard ComfyUI suite, compileall, repository-root diff-check, live ComfyUI inference or universal model-family compatibility. Detailed command evidence: `docs/history/VALIDATION_LOG.md`.

---

## Trusted Local ComfyUI stale-process recovery regressions

The native Product API status route must not report a user-owned ComfyUI attachment as available unless the stored process binding still verifies the selected PID incarnation and exact loopback listener. Coverage includes:
- a verified binding reports available=true and binding_state=verified;
- a lost binding reports available=false and binding_state=lost, while preserving the service and never closing its client from the read-only status request;
- explicit attach replaces a stale binding only after confirming no workflow is running, closes only the prior MYAGENT execution client, and binds the newly selected process;
- reattachment is rejected while a workflow execution is running, leaving the current service/client untouched.

Developer-local validation is pending. Required commands from backend/:
python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py" -v
python -m unittest discover -s tests -p "test_comfyui_*.py"
ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py
python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py
ruff format --check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py

From repository root, run git diff --check. The focused API suite is included in the wildcard suite; do not add their counts. These tests validate Backend status/reattachment behavior with fake process bindings and execution clients, not live ComfyUI inference or process termination.

---

## 2026-12-14 — Native ComfyUI partial output registration rollback

Relevant local test coverage for request-scoped transient cleanup:

- `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — 28 tests.
- `python -m unittest discover -s tests -p "test_chat_asset_manager.py"` — 24 tests.
- `python -m unittest discover -s tests -p "test_chat_video_asset_manager.py"` — 13 tests.
- `python -m unittest discover -s tests -p "test_comfyui_*.py"` — 251 tests.

The native Product API tests inject failure during a later Image/Video asset registration and assert that earlier assets created by the same request are removed and the execution record is failed. Asset-manager tests verify exact request/conversation ownership, single-asset release, preservation of unrelated assets and idempotent repeated release.

Developer-reported local static checks for the six implementation/test files: `ruff check`, `python -m compileall -q`, `ruff format --check` and repository-range `git diff --check` passed. The focused test suites are included in the wildcard suite and their counts must not be summed. See `docs/history/VALIDATION_LOG.md`.

## VG-02.5 Video Generation Scheduler regressions

Focused tests cover profile memory-reserve ordering, one-active-process policy, bounded queue/backpressure, duplicate active request rejection, cancellation/slot release, invalid memory telemetry, transient versus sustained thermal signals, Quiet child-process priority, API profile validation/capability disclosure and Chat preflight propagation.

Required local command from backend/:
python -m unittest tests.test_video_generation_scheduler tests.test_system_profiler tests.test_stable_diffusion_cpp_video_adapter tests.test_video_generation_api

Flutter preflight regression:
flutter test test/widgets/video_generation_preflight_dialog_test.dart

These tests have been added to source but have not yet been run in the developer-local environment. Do not mark the batch accepted until the actual output, Ruff, compileall, Dart format/analyzer and diff-check evidence is recorded in docs/history/VALIDATION_LOG.md.

---

# Backend Testing & Validation

## Policy
Validation باید ابتدا مستقیم و کم‌هزینه باشد و فقط در صورت نیاز integration/E2E اضافه شود. هر claim وضعیت باید evidence واقعی داشته باشد.

## Native ComfyUI workflow request-boundary regressions

The `POST /api/v1/comfyui-workflows/execute` boundary must cap request bytes while streaming, before JSON/Pydantic parsing. Coverage includes an oversized declared `Content-Length`, an oversized streamed body without that header, duplicate JSON object keys and a non-JSON content type. Also run the wildcard ComfyUI suite to protect the existing native execution lifecycle.

Developer-reported local evidence on 2026-12-14: focused API suite **26 tests passed**; wildcard ComfyUI suite **249 tests passed**; targeted Ruff and compileall passed; repository-range `git diff --check` emitted no diagnostics. Full command output is recorded in `docs/history/VALIDATION_LOG.md`. These tests validate request parsing and bounded transport admission, not live ComfyUI inference or model-family compatibility.

## Current Regression Evidence
آخرین resilience regressionها:
- malformed provider result isolation
- RequestWorker → ExecutionEngine exception lifecycle
- ActionExecutor execution-boundary failure
- bounded pending-request resource limit

## Required Coverage Areas
- aggregation consensus/no-consensus/partial failure
- provider deduplication و bounded fan-out
- single execution of winner action
- fail-closed malformed action
- explanation-only response
- lifecycle cancellation/timeout/concurrency
- bounded pending-request resource usage
- malformed provider result isolation
- ExecutionEngine failure lifecycle
- ActionExecutor failure propagation و جلوگیری از duplicate/following action execution

## Request Resource Limit Contract
`RequestWorker` علاوه بر `max_concurrent_requests` یک سقف `max_pending_requests` دارد تا تعداد taskهای queued/running در حافظه بدون bound رشد نکند.

- مقدار پیش‌فرض `100` است.
- از `MYAGENT_MAX_PENDING_REQUESTS` قابل تنظیم است.
- مقدار آن باید حداقل `1` و حداقل برابر `max_concurrent_requests` باشد.
- رسیدن به سقف باعث رد شدن submit جدید می‌شود و request در وضعیت `created` باقی می‌ماند.
- cancellation و completion باید task را از ظرفیت pending آزاد کنند.

## Execution Boundary Failure Contract
در failure injection در ActionExecutor:
- action ابتدا از `ActionValidator` عبور می‌کند.
- exception واقعی action به lifecycle boundary propagate می‌شود.
- همان action بیش از یک‌بار اجرا نمی‌شود.
- action بعدی پس از failure اجرا نمی‌شود.
- failure نباید باعث ایجاد workspace artifact در fixture شود.

## Test Discipline
تست تکراری یا بدون ارزش اثباتی اضافه نشود. نام test باید contract مورد نظر را روشن کند.

## Native ComfyUI TCP client-disconnect lifecycle regression

`test_tcp_client_disconnect_cancels_execution_and_marks_terminal` runs the FastAPI application behind a loopback Uvicorn TCP listener, sends a native workflow request over a real socket, waits until the fake execution client begins, then closes the client connection. It must observe cancellation in the execution client and the API progress record must leave `running` within a bounded deadline and become `cancelled` with stage `client_disconnected`.

Developer-reported local evidence (run from `backend/`): focused `test_comfyui_native_workflow_product_api.py` — **28 tests, OK**; wildcard `test_comfyui_*.py` — **251 tests, OK**; targeted Ruff — **All checks passed**; targeted compileall — no diagnostics; Ruff format check — **2 files already formatted**. Repository-root `git diff --check 7ad0b3109bece2cafbb42ef2f5aad8918761be64..HEAD` emitted no diagnostics. The focused API tests overlap the wildcard suite. This validates client disconnect propagation and Backend task cancellation with a fake execution client; it does not establish cancellation of a real ComfyUI process or model inference.

## 2026-12-15 — Native ComfyUI Product API regression validation

Developer-reported local validation from `backend/` passed the focused `tests/test_comfyui_native_workflow_product_api.py` suite: **33/33 tests passed**. Targeted `ruff check` passed, `compileall` completed without diagnostics, `ruff format --check` reported **2 files already formatted**, and `git diff --check` completed without diagnostics. Pytest emitted one non-failing AnyIO plugin deprecation warning for `_pytest.python.CallSpec2`. Exact command and evidence are recorded in `docs/history/VALIDATION_LOG.md`.

This accepts the focused Backend Product API regression boundary only. It does not prove live ComfyUI inference, cancellation/termination of the external ComfyUI process, or universal model-family compatibility. No wildcard ComfyUI suite result is claimed by this run.



## Trusted Local process-binding liveness, stale reattachment and detach

The focused `test_comfyui_native_workflow_product_api.py` suite includes regressions for a verified user-owned binding, a lost PID/listener binding reported as unavailable, explicit reattachment to a replacement PID/port, rejection of replacement while execution is active, detach idempotency, refusal to detach an injected/non-user-owned service, and detach while execution is running. Detach closes only MYAGENT's execution client and never terminates the user-owned ComfyUI process.

Developer-reported local validation passed **33/33** focused Product API tests; targeted Ruff passed, compileall completed without diagnostics, Ruff format check reported **2 files already formatted**, and repository-root `git diff --check` emitted no diagnostics. One non-failing AnyIO pytest-plugin deprecation warning was emitted. See `docs/history/VALIDATION_LOG.md`.
