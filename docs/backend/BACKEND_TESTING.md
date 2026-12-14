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
