# Backend Testing & Validation

## Policy
Validation باید ابتدا مستقیم و کم‌هزینه باشد و فقط در صورت نیاز integration/E2E اضافه شود. هر claim وضعیت باید evidence واقعی داشته باشد.

## Current Regression Evidence
آخرین resilience regressionها:
- malformed provider result isolation
- RequestWorker → ExecutionEngine exception lifecycle
- ActionExecutor execution-boundary failure

## Required Coverage Areas
- aggregation consensus/no-consensus/partial failure
- provider deduplication و bounded fan-out
- single execution of winner action
- fail-closed malformed action
- explanation-only response
- lifecycle cancellation/timeout/concurrency
- malformed provider result isolation
- ExecutionEngine failure lifecycle
- ActionExecutor failure propagation و جلوگیری از duplicate/following action execution

## Execution Boundary Failure Contract
در failure injection در ActionExecutor:
- action ابتدا از `ActionValidator` عبور می‌کند.
- exception واقعی action به lifecycle boundary propagate می‌شود.
- همان action بیش از یک‌بار اجرا نمی‌شود.
- action بعدی پس از failure اجرا نمی‌شود.
- failure نباید باعث ایجاد workspace artifact در fixture شود.

## Test Discipline
تست تکراری یا بدون ارزش اثباتی اضافه نشود. نام test باید contract مورد نظر را روشن کند.