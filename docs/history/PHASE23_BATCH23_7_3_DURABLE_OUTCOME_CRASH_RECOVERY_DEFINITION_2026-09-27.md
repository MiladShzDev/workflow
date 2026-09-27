# Phase 23.7.3 — Durable Outcome & Crash Recovery Boundary
## Definition — 2026-09-27

**Status:** IMPLEMENTED — locally validated and documentation-closed.

## 1. هدف

Batch 23.7.3 مرز durable outcome را بین durable Operation Intent، side-effect classification و canonical `ProjectExecutionLoop` تعریف می‌کند تا crash window فعلی به یک وضعیت صریح و قابل بازیابی تبدیل شود.

هدف bounded این Batch:

`OperationIntent + SideEffectClassification → DurableOperationOutcome → RecoveryClassification → ProjectExecutionLoop`

این Batch باید ثابت کند که اجرای یک operation بدون ثبت durable وضعیت اجرای آن آغاز نمی‌شود و پس از restart، وضعیت `IN_PROGRESS` هرگز به‌صورت ضمنی `NOT_STARTED` فرض نمی‌شود.

## 2. مبنای Audit

Audit واقعی repository روی `ProjectExecutionLoop`, `_ProjectTaskDispatcher`, `ProjectExecutionStateStore`, `OperationIntentStore`, `ActionProtocol`, `ActionValidator`, `ActionExecutor` و `ProcessManager` انجام شد.

شکاف تأییدشده:

`durable RUNNING task state → external side effect → process crash → no durable operation outcome → re-execution risk`

`operation_id` فعلی correlation/request identity است و durable outcome یا idempotency authority نیست.

## 3. مرز معماری

مسیر canonical:

`Task + Plan Revision + Execution Lineage`
→ `OperationIntent`
→ `SideEffectClassification`
→ **Durable Operation Outcome**
→ `Recovery Classification`
→ `ProjectExecutionLoop`
→ `ActionProtocol → ActionValidator → ActionExecutor`

Durable outcome فقط state/evidence authority است و هرگز executor یا orchestration authority جدید نیست.

## 4. Outcome State Machine

Outcome vocabulary:

- `NOT_STARTED`
- `IN_PROGRESS`
- `SUCCEEDED`
- `FAILED`
- `UNKNOWN`

چرخه مجاز:

`NOT_STARTED → IN_PROGRESS → SUCCEEDED | FAILED | UNKNOWN`

قواعد:

1. Intent معتبر باید پیش از اجرای واقعی وجود داشته باشد.
2. `IN_PROGRESS` باید **قبل از external side effect** به‌صورت durable ثبت شود.
3. `IN_PROGRESS` پس از restart هرگز به `NOT_STARTED` reset نمی‌شود.
4. اگر side effect ممکن است رخ داده باشد ولی نتیجه قابل اثبات نباشد، outcome باید `UNKNOWN` شود.
5. `UNKNOWN` هرگز به‌صورت silent retry اجرا نمی‌شود.
6. `SUCCEEDED` نباید دوباره execute شود.
7. `FAILED` فقط برای failure قابل اثبات ثبت می‌شود؛ failure مبهم پس از شروع operation، در صورت نبود evidence کافی، `UNKNOWN` است.
8. `SUCCEEDED` در این Batch به معنی execution outcome است، نه verification acceptance؛ verification همچنان authority مستقل خود را دارد.
9. transitionهای نامعتبر، identity mismatch و conflicting writes باید fail-closed شوند.

## 5. Crash Semantics

حداقل ordering مورد نیاز:

`persist intent`
→ `persist NOT_STARTED`
→ `persist IN_PROGRESS`
→ `execute through canonical Action boundary`
→ `persist SUCCEEDED/FAILED`

اگر crash بعد از `IN_PROGRESS` و قبل از outcome terminal رخ دهد، restart باید operation را ambiguous تلقی کند و آن را به `UNKNOWN`/reconciliation path یا fail-closed pause بسپارد؛ هرگز مستقیماً دوباره اجرا نکند.

اگر crash پیش از durable `IN_PROGRESS` رخ دهد، canonical executor نباید هنوز side effect را آغاز کرده باشد.

## 6. Outcome Record

Outcome باید حداقل به این identity متصل باشد:

- `project_id`
- `workspace_id`
- `task_id`
- `plan_id`
- `plan_revision_id`
- `execution_lineage_id`
- `operation_id`
- `attempt`
- canonical `action_name`
- `parameters_fingerprint`
- `side_effect_classification`
- `status`
- bounded outcome reason/evidence

Outcome نباید با Task lifecycle state ادغام شود؛ operation outcome یک evidence/state ledger مستقل است.

## 7. Recovery Classification

Recovery classification در این Batch فقط باید تصمیم deterministic و bounded تولید کند:

- `NOT_STARTED` → execution may proceed through canonical loop.
- `IN_PROGRESS` after restart → `UNKNOWN` unless durable evidence proves a terminal outcome.
- `SUCCEEDED` → do not re-execute; continue to verification/terminal handling as appropriate.
- `FAILED` → delegate to existing recovery policy according to side-effect classification.
- `UNKNOWN` → reconciliation boundary (Batch 23.7.4) or explicit fail-closed/paused state; no silent retry.

هیچ recovery engine جدیدی در این Batch ساخته نمی‌شود.

## 8. Persistence Requirements

Durable outcome store باید:

- atomic باشد؛
- corruption/schema mismatch را fail-closed تشخیص دهد؛
- bounded باشد؛
- operation identity را دقیق validate کند؛
- conflicting outcome/intent binding را رد کند؛
- restart rehydration را deterministic انجام دهد؛
- با checkpoint deletion یا task-state persistence شرط ضمنی نداشته باشد؛
- absence را با یک state نامعلوم اشتباه نگیرد: absence پیش از شروع می‌تواند `NOT_STARTED` باشد، اما وجود `IN_PROGRESS` authoritative است.

Cross-store distributed transaction با external side effect در scope نیست.

## 9. تعامل با Batches قبلی

### 23.7.1
`OperationIntent` و stable identity منبع binding این outcome است و نباید تغییر کند.

### 23.7.2
classification تعیین می‌کند recovery چگونه با failure/unknown برخورد کند؛ classification نباید توسط outcome store تغییر داده شود.

### 23.7.4
reconciliation واقعی filesystem/process برای `UNKNOWN` بعداً انجام می‌شود.

### Canonical Loop
`ProjectExecutionLoop` تنها orchestration authority باقی می‌ماند و باید outcome را مصرف کند، نه اینکه outcome store به‌تنهایی execution را orchestrate کند.

## 10. Invariants

1. هر outcome معتبر به یک OperationIntent معتبر bind است.
2. identity در restart ثابت می‌ماند.
3. `IN_PROGRESS` به `NOT_STARTED` regression ندارد.
4. `SUCCEEDED` re-execution ندارد.
5. `UNKNOWN` silent retry ندارد.
6. `FAILED` و `UNKNOWN` از نظر semantics متمایزند.
7. stale project/workspace/task/revision/lineage/operation identity fail-closed است.
8. conflicting duplicate outcome با همان operation identity fail-closed است.
9. mutation فقط از ActionProtocol → Validator → Executor عبور می‌کند.
10. ProjectExecutionLoop تنها orchestration authority است.
11. verification evidence با execution outcome اشتباه گرفته نمی‌شود.
12. exactly-once برای arbitrary external systems claim نمی‌شود.

## 11. Acceptance

Acceptance مستقیم باید حداقل این موارد را پوشش دهد:

1. ایجاد outcome `NOT_STARTED` برای intent معتبر.
2. transition معتبر به `IN_PROGRESS`.
3. restart rehydration بدون reset.
4. terminal `SUCCEEDED` مانع اجرای دوباره شود.
5. terminal `FAILED` قابل تشخیص از `UNKNOWN` باشد.
6. crash/restart simulation در پنجره `IN_PROGRESS` به retry مستقیم منجر نشود.
7. identity mismatch و stale binding fail-closed شود.
8. conflicting writes و malformed/corrupt records fail-closed شوند.
9. side-effect classification در recovery decision حفظ شود.
10. integration با canonical ProjectExecutionLoop بدون ایجاد loop/recovery authority دوم.
11. regression برای ActionProtocol/Validator/Executor، OperationIntent و Project lifecycle حفظ شود.

## 12. Non-Goals

- filesystem/process reconciliation واقعی؛
- provider idempotency یا distributed transaction؛
- rollback یا transactional filesystem؛
- exactly-once arbitrary external systems؛
- distributed locks/2PC؛
- parallel execution؛
- step-level checkpointing؛
- ساخت executor/scheduler/verifier/recovery engine جدید؛
- جایگزینی ProjectExecutionLoop؛
- تغییر Desktop/API مگر ضرورت اثبات‌شده.

## 13. Entry / Exit Gate

**Entry:** این Definition پس از audit واقعی repository و contractهای 23.7.1/23.7.2 ایجاد شده است.

**Exit برای implementation:** focused tests + relevant regression + compileall + diff-check + clean working tree + validation log + implementation/history documentation + architecture/roadmap/context sync.

## 14. نتیجه

Batch 23.7.3 باید operation outcome را از یک مفهوم implicit در Task lifecycle به یک durable, explicit, restart-safe evidence boundary تبدیل کند، بدون ادعای exactly-once و بدون ایجاد authority جدید.
