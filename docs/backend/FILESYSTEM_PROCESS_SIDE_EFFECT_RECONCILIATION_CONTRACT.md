# Filesystem / Process Side-Effect Reconciliation Contract

## Purpose

این قرارداد تعیین می‌کند که یک `UNKNOWN` durable operation چگونه فقط با evidence قابل مشاهده به یکی از سه وضعیت bounded تبدیل شود:

`EFFECT_PRESENT | EFFECT_ABSENT | EFFECT_UNKNOWN`

این boundary فقط evidence/reconciliation است و execution یا retry authority نیست.

## Canonical authority

- Mutation: `ActionProtocol → ActionValidator → ActionExecutor`
- Durable operation state: `OperationIntentStore + OperationOutcomeStore`
- Project orchestration: `ProjectExecutionLoop`
- Reconciliation: یک boundary مستقل و غیر اجرایی که فقط evidence را می‌خواند.

## Operation identity

هر reconciliation باید همان identity کامل operation را مصرف کند:

`project_id, workspace_id, task_id, plan_id, plan_revision_id, execution_lineage_id, operation_id, action_name, parameters_fingerprint, attempt`

هر mismatch یا stale identity باید fail-closed شود.

## Result contract

Reconciliation result باید immutable و bounded باشد و شامل:

- operation identity؛
- `EFFECT_PRESENT`, `EFFECT_ABSENT` یا `EFFECT_UNKNOWN`؛
- reason/evidence محدود و غیر اجرایی.

Reconciliation result نباید شامل retry command، executable callback یا mutation instruction باشد.

## Filesystem contract

### create_file / write_file

با توجه به repository فعلی، هر دو در runtime در نهایت به نوشتن/ایجاد محتوای فایل منتهی می‌شوند؛ `create_file` در implementation فعلی exclusive-create نیست و به `write_text` delegate می‌کند.

Evidence معتبر:

- فایل هدف absent قبل از operation و exact expected content بعد از آن → `EFFECT_PRESENT`.
- فایل هدف absent و همچنان absent → `EFFECT_ABSENT`.
- فایل از قبل وجود داشته و precondition معتبر برای تشخیص تغییر invocation در دسترس نیست → `EFFECT_UNKNOWN`.
- exact content/hash فقط زمانی evidence کافی برای attribution است که precondition ambiguity را رفع کرده باشد.

### delete_file

- فایل مورد انتظار برای حذف، با precondition معتبر موجود بوده و اکنون absent است → `EFFECT_PRESENT`.
- فایل همچنان موجود و identity/content آن با precondition سازگار است → `EFFECT_ABSENT`.
- شواهد متناقض یا ناقص → `EFFECT_UNKNOWN`.

### move_file

- source با precondition معتبر object مورد نظر بوده، source اکنون absent و destination همان object را نشان می‌دهد → `EFFECT_PRESENT`.
- source هنوز همان object است و destination اثر جدیدی ندارد → `EFFECT_ABSENT`.
- هر وضعیت متناقض یا بدون precondition کافی → `EFFECT_UNKNOWN`.

وجود قبلی destination باید در precondition/evidence مدل شود، زیرا `os.rename` می‌تواند رفتار replacement داشته باشد.

## Process / command contract

وقتی process یا command بدون crash نتیجه می‌دهد، `SUCCEEDED` یا `FAILED` موجود در durable outcome authoritative است و reconciliation برای تعیین execution outcome لازم نیست.

پس از crash در `IN_PROGRESS`:

- process identity فعلی durable نیست؛
- PID یا process-list فعلی به‌تنهایی evidence تاریخی معتبر نیست؛
- اگر operation postcondition صریح و قابل مشاهده داشته باشد، همان postcondition می‌تواند evidence بدهد؛
- در غیر این صورت نتیجه `EFFECT_UNKNOWN` است و operation باید fail-closed باقی بماند.

## Evidence safety

Reconciliation:

- نباید Action/Process را دوباره اجرا کند؛
- نباید workspace را mutate کند؛
- نباید process را terminate/start کند؛
- نباید OperationOutcome را مستقیماً تغییر دهد؛
- نباید از shell یا command برای تولید evidence استفاده کند؛
- باید فقط evidence موجود را observe و classify کند.

## Integration

`OperationOutcome.UNKNOWN → Reconciliation → EffectClassification → existing recovery handling`

خود Batch 23.7.4 retry، recovery policy یا ProjectExecutionLoop mutation را مالک نمی‌شود.

## Fail-closed rules

- stale/mismatched identity → fail-closed؛
- malformed evidence → fail-closed؛
- missing precondition برای حالت ambiguous → `EFFECT_UNKNOWN`؛
- conflicting filesystem evidence → `EFFECT_UNKNOWN`؛
- unsupported process postcondition → `EFFECT_UNKNOWN`.

## Non-goals

transactional filesystem، rollback، distributed transaction/lock، process resurrection/checkpointing، exactly-once arbitrary external systems، new recovery/execution authority و automatic retry خارج از این قرارداد هستند.

## Acceptance

Focused tests باید present/absent/unknown را برای filesystem، ambiguity ناشی از pre-existing destination/source، process/command unknown after crash، identity mismatch و عدم mutation/execution reconciliation اثبات کنند.

Local developer-machine validation authoritative است و GitHub Actions acceptance evidence نیست.
