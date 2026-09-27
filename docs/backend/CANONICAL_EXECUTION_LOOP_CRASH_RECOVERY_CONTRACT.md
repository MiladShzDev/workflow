# Canonical ExecutionLoop Crash Recovery Contract

## Purpose

این قرارداد مرز composition بین durable unresolved operations، reconciliation موجود در Batch 23.7.4 و تنها orchestration authority یعنی `ProjectExecutionLoop` را تعریف می‌کند.

## Canonical boundary

`OperationOutcome.UNKNOWN → Reconciliation → EffectClassification → ProjectExecutionLoop → existing state/verification/recovery machinery`

- Reconciliation فقط evidence را classify می‌کند.
- `ProjectExecutionLoop` تنها مصرف‌کننده و orchestration authority این recovery transition است.
- Mutation همچنان فقط از مسیر `ActionProtocol → ActionValidator → ActionExecutor` انجام می‌شود.

## Recovery input

در restart/crash، loop باید durable unresolved operationهای متعلق به active project execution را از `OperationOutcomeStore` کشف کند و قبل از هر execution آن‌ها را با active persisted identity تطبیق دهد.

حداقل binding:
`project_id, workspace_id, task_id, plan_id, plan_revision_id, execution_lineage_id, operation_id, action_name, parameters_fingerprint, attempt`

هر mismatch یا stale identity باید fail-closed شود.

## Effect handling

### EFFECT_PRESENT

Side effect با evidence معتبر اثبات شده است.

- همان operation نباید دوباره execute شود.
- task فقط از مسیر موجود state/verification machinery ادامه می‌یابد.
- reconciliation به‌تنهایی verification acceptance نیست.

### EFFECT_ABSENT

Side effect اثبات نشده است.

- اجرای مجدد فقط در صورت مجاز بودن توسط existing canonical policy انجام می‌شود.
- operation identity و attempt نباید به‌صورت ضمنی reset شوند.
- transition به execution باید durable و قابل ردیابی باقی بماند.

### EFFECT_UNKNOWN

Evidence کافی وجود ندارد.

- operation باید BLOCKED/fail-closed باقی بماند.
- retry خودکار ممنوع است.
- هیچ Action/Process نباید برای حدس‌زدن outcome اجرا شود.

## Restart invariants

- `IN_PROGRESS` نباید به `NOT_STARTED` تبدیل شود.
- restart نباید operation identity، revision یا execution lineage را عوض کند.
- unresolved operation نباید با یک operation identity تازه دور زده شود.
- known `SUCCEEDED` نباید duplicate execution شود.

## State / verification separation

- durable operation outcome، execution evidence است.
- `ProjectExecutionState`، lifecycle state authority است.
- reconciliation result، verification result نیست.
- VerificationEngine همچنان verification authority است.
- existing recovery policy و budget semantics حفظ می‌شوند.

## Exactly-once boundary

این contract exactly-once arbitrary external side effects را تضمین نمی‌کند. هدف این batch جلوگیری از duplicate execution در حالت قابل‌اثبات و fail-closed ماندن در حالت ambiguous است.

## Safety

Recovery composition نباید:
- reconciliation را به executor تبدیل کند؛
- shell/command برای evidence اجرا کند؛
- workspace را در reconciliation mutate کند؛
- process را start/stop کند؛
- recovery authority موازی بسازد؛
- budget را دوباره مصرف کند؛
- verification را با reconciliation جایگزین کند.

## Acceptance

Acceptance باید process recreation، discovery واقعی UNKNOWN، filesystem present/absent/unknown، stale identity، revision/lineage preservation، no-duplicate execution، normal known outcome continuity و production canonical-loop integration را پوشش دهد.

Local developer-machine validation authoritative است.
