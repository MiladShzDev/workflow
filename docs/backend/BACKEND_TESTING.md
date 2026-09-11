# Backend Testing & Validation

## Policy
Validation باید ابتدا مستقیم و کم‌هزینه باشد و فقط در صورت نیاز integration/E2E اضافه شود. هر claim وضعیت باید evidence واقعی داشته باشد.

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
