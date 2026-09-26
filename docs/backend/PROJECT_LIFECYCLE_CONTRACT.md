# Phase 16 — Project Lifecycle Contract

## Scope

این batch اولین مرز Phase 16 است و فقط قرارداد deterministic برای lifecycle پروژه و checkpoint قابل resume را تعریف می‌کند.

Phase 16 در roadmap مسئول lifecycle پروژه از bootstrap تا build/test/lint/format، artifact management، project verification و resumable state است. در این batch هنوز هیچ process، Workspace mutation، artifact persistence یا orchestration loop اجرا نمی‌شود.

## Lifecycle

Canonical lifecycle stages:

`PLANNED → BOOTSTRAPPING → READY`

از `READY` یک operation پروژه‌ای می‌تواند وارد یکی از stageهای bounded زیر شود:

- `BUILDING`
- `TESTING`
- `LINTING`
- `FORMATTING`
- `VERIFYING`

هر operation موفق به `READY` برمی‌گردد، مگر اینکه operation از نوع verification با نتیجه terminal completion باشد که به `COMPLETED` می‌رسد.

Failure هر operation به `FAILED` می‌رود. توقف قابل resume به `PAUSED` می‌رود. `PAUSED` فقط به `READY` resume می‌شود.

`COMPLETED`, `FAILED` و `ARCHIVED` terminal هستند و transition implicit ندارند. `ARCHIVED` برای این batch فقط به‌عنوان state پایدار مدل می‌شود و mutation آن خارج از lifecycle executor است.

## Contract invariants

- Project identity شامل `project_id` و `workspace_id` است و در تمام state/checkpointها حفظ می‌شود.
- Lifecycle state immutable و bounded است.
- Operation name فقط یکی از build/test/lint/format/verify است.
- هر checkpoint متعلق به یک operation مشخص و یک project مشخص است.
- checkpoint برای resume باید stage قابل resume و operation index معتبر داشته باشد.
- checkpoint شامل secret، provider credential، raw LLM output یا filesystem content نیست.
- transition validation fail-closed است؛ transition نامعتبر exception می‌دهد.
- قرارداد lifecycle به‌تنهایی execution authority، scheduling، Workspace mutation یا artifact mutation ایجاد نمی‌کند؛ Phase 23.2 اجرای bounded operation را فقط از طریق executor و Action pipeline موجود compose می‌کند.

## Resume semantics

`ProjectLifecycleCheckpoint` فقط یک snapshot قابل اعتبارسنجی از نقطه‌ای است که اجرای بیرونی می‌تواند از آن ادامه دهد. خود checkpoint مسئول resume کردن execution نیست.

Checkpoint باید شامل:

- project identity
- operation
- lifecycle stage
- bounded step index
- total steps
- opaque bounded resume token

باشد.

`step_index` از صفر تا `total_steps` معتبر است و `total_steps` bounded است. token فقط opaque metadata است و نباید secret یا credential باشد.

## Phase 23.2 — Resumable Operation Execution Extension

اجرای bounded build/test/lint/format اکنون باید از `ProjectLifecycleExecutor` عبور کند و پیش از شروع process یک checkpoint برای همان `ProjectLifecycleIdentity` و `operation_id` ذخیره کند. اجرای process همچنان فقط از `ActionExecutor` → `ProcessAction` → `ProcessManager` عبور می‌کند.

در cancellation یا interruption، executor وضعیت را به `PAUSED` تبدیل و checkpoint را persist می‌کند. Resume فقط زمانی مجاز است که lifecycle state، checkpoint identity، `operation_id` و bounded resume token با یکدیگر منطبق باشند. Checkpoint معتبر پس از موفقیت یا terminal failure حذف می‌شود.

Resume هیچ operation جدیدی ایجاد نمی‌کند و authority جدیدی برای execution، scheduling، provider routing یا recovery اضافه نمی‌کند. Checkpoint persistence صرفاً snapshot execution state است و خود checkpoint process اجرا نمی‌کند.

Malformed, missing, mismatched یا corrupt checkpoint باید fail-closed باشد و هرگز به اجرای حدسی منجر نشود.

## Next batch

Batch بعدی باید بر اساس repository evidence، interruption/resume در سطح process واقعی، restart persistence و composition با ProjectExecutionState را بررسی کند؛ هیچ authority موازی برای execution یا scheduling ایجاد نشود.
