# Phase 23.7.1 — Durable Operation Intent & Identity Contract — Definition

**Status:** CLOSED — implementation and local validation complete

**Date:** 2026-09-27

**Parent:** Phase 23.7 — Crash-Safe & Side-Effect-Aware Autonomous Execution Recovery

## Architectural boundary

این Batch فقط مرز **identity و durable intent** را ایجاد می‌کند. تشخیص outcome، reconciliation، retry policy و integration کامل crash recovery در Batchهای بعدی است.

هدف:

`Task + Plan Revision + Execution Lineage + Action → Stable Operation Identity → Durable Intent`

## Repository audit result

Audit مجدد روی branch فعلی تأیید کرد:

- `ActionRequest` فقط `name` و `parameters` دارد و operation identity durable ندارد.
- `ActionExecutionResult.request_id` وجود دارد، اما identity را به یک durable operation record تبدیل نمی‌کند.
- `ProjectLifecycleState.operation_id` و `ProjectLifecycleCheckpoint.operation_id` موجودند، ولی checkpoint فقط resume position را نگهداری می‌کند.
- `ProjectLifecycleCheckpointStore` atomic persistence دارد، اما operation intent/outcome ledger نیست.
- `ProjectExecutionState` دارای task/revision/lineage identity است، اما operation-level intent ندارد.
- `ActionExecutor` پیش از اجرای action، durable operation intent را ثبت نمی‌کند.
- بنابراین `operation_id` فعلی نباید بدون contract جدید به‌عنوان idempotency authority تلقی شود.

## Contract target

یک durable operation record باید حداقل این identity را bind کند:

- project_id
- workspace_id
- task_id
- plan_id
- plan_revision_id
- execution_lineage_id
- operation_id
- canonical action name
- immutable operation parameters/fingerprint
- bounded attempt

### Identity rules

1. `operation_id` باید برای یک operation مشخص stable باشد.
2. تغییر action parameters باید identity متفاوت یا mismatch صریح ایجاد کند.
3. project/workspace/task/plan revision/lineage mismatch باید fail closed شود.
4. operation record نباید با restart identity جدید بگیرد.
5. یک operation identity نباید هم‌زمان به دو intent ناسازگار bind شود.
6. record باید canonical و deterministic قابل مقایسه باشد.
7. operation identity نباید execution authority جدید ایجاد کند.

## Intent lifecycle

این Batch فقط intent persistence را تعریف می‌کند:

`INTENDED`

در این Batch هنوز `IN_PROGRESS`, `SUCCEEDED`, `FAILED`, `UNKNOWN` به‌عنوان outcome authority پیاده‌سازی نمی‌شوند؛ آن‌ها در Batch 23.7.3 تکمیل می‌شوند.

Intent باید **قبل از ورود به side effect boundary** durable شود.

## Persistence requirements

- persistence باید atomic و corruption-detectable باشد؛
- identity mismatch باید fail closed شود؛
- malformed records باید reject شوند؛
- bounded size/count لازم است؛
- restart باید همان record را rehydrate کند؛
- intent نباید با حذف lifecycle checkpoint به‌صورت ضمنی حذف شود.

## Authority constraints

- `ActionProtocol → ActionValidator → ActionExecutor` همچنان تنها mutation boundary است.
- `ProjectExecutionLoop` همچنان تنها orchestration authority است.
- operation store فقط durable identity/intent evidence است.
- هیچ scheduler/executor/recovery engine جدیدی ساخته نمی‌شود.

## Direct acceptance

Batch فقط وقتی بسته می‌شود که تست مستقیم ثابت کند:

1. intent معتبر قبل از execution قابل persist است؛
2. identity کامل round-trip می‌شود؛
3. restart همان identity/intent را rehydrate می‌کند؛
4. duplicate identity با parameters یا binding متفاوت reject می‌شود؛
5. stale project/workspace/task/revision/lineage reject می‌شود؛
6. malformed/corrupt records fail closed هستند؛
7. existing lifecycle checkpoint behavior regression ندارد؛
8. existing ActionProtocol/Validator/Executor regression ندارد.

## Non-goals

- outcome persistence
- idempotency guarantee
- retry classification
- reconciliation
- crash injection
- filesystem/process recovery
- ProjectExecutionLoop recovery integration
- exactly-once semantics
- distributed transactions

## Entry/exit gate

قبل از implementation، contract باید با implementation واقعی Action/Project lifecycle و persistence دوباره cross-check شود. پس از implementation: focused tests + relevant regression + compileall + diff-check + clean working tree + validation log + documentation sync الزامی است.
