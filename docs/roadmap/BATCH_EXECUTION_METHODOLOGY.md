# MYAGENT — Batch Execution Methodology

## هدف

برای تغییرات مهندسی مرتبط، امکان انجام چند gap یا چند فایل در یک نوبت وجود دارد؛ اما batch باید یک **bounded architectural slice** باشد و نه مجموعه‌ای از تغییرات نامرتبط.

این سند روش استاندارد تعریف، اجرا، validation و ثبت یک batch را مشخص می‌کند.

## چه زمانی Batch مناسب است؟

Batch مناسب است وقتی چند تغییر:

- به یک domain یا architectural boundary مشترک تعلق دارند؛
- dependency یا contract مشترک دارند؛
- تست‌های مرتبط و قابل اجرای مشترک دارند؛
- و می‌توان برای آن‌ها یک معیار پذیرش روشن تعریف کرد.

نمونه scopeهای مناسب:

- Execution lifecycle
- Workspace و filesystem boundary
- Desktop/WebView lifecycle
- یک Provider/Task contract
- یک مجموعه race/cancellation hardening در یک surface مشخص

حدود **10 تا 20 فایل مرتبط** می‌تواند یک اندازه عملی باشد، اما این عدد سقف معماری نیست. cohesion و قابلیت validation معیار اصلی هستند.

## Workflow استاندارد

```text
Repository / Context Inspection
        ↓
Batch Scope Definition
        ↓
Dependency / Contract Review
        ↓
Implementation
        ↓
Direct + Regression Tests
        ↓
Batch Validation
        ↓
CI Validation (if available)
        ↓
Documentation Sync
        ↓
Commit / Evidence Record
```

### 1. Inspection

ابتدا وضعیت واقعی Repository، `MYAGENT_PROJECT_CONTEXT_UPDATED.md`، Current Phase، مستندات domain، implementation واقعی، APIها، contractها و تست‌های مرتبط بررسی می‌شوند.

هیچ فایل، API، behavior یا completion status نباید صرفاً از روی گفتگو یا حافظه فرض شود.

### 2. Scope Definition

قبل از implementation باید مشخص باشد:

- هدف batch چیست؛
- concrete gapهای مورد بررسی چیست؛
- چه فایل‌هایی در scope هستند؛
- چه فایل‌هایی عمداً خارج از scope هستند؛
- معیار پذیرش چیست.

### 3. Dependency / Contract Review

dependency graph و boundaryهای مرتبط باید قبل از تغییر بررسی شوند تا batch باعث duplicate protocol، شکستن request identity، تغییر ناخواسته lifecycle یا عبور از security boundary نشود.

### 4. Implementation

تغییرات batch باید cohesive باشند. فایل‌های unrelated نباید صرفاً برای افزایش حجم batch وارد شوند.

### 5. Tests

برای هر gap، direct test و در صورت نیاز regression/integration coverage اضافه یا اصلاح می‌شود. تست‌ها باید behavior مورد نظر و failure modeهای مهم را پوشش دهند.

### 6. Batch Validation

پس از تکمیل batch، validation suite منسجم اجرا می‌شود. در صورت failure:

1. failure دقیقاً شناسایی می‌شود؛
2. علت مشخص می‌شود؛
3. اصلاح انجام می‌شود؛
4. suite مربوطه دوباره اجرا می‌شود.

هیچ test result بدون evidence واقعی معتبر نیست.

### 7. CI

اگر CI مرتبط وجود داشته باشد، پس از local/focused validation وضعیت CI بررسی می‌شود.

### 8. Documentation Sync

فقط بعد از validation موفق، مستندات وضعیت، validation log، changelog و context در صورت نیاز sync می‌شوند. نتیجه‌ای که هنوز local validation نشده نباید به‌عنوان validated ثبت شود.

### 9. Commit / Evidence

در پایان batch باید این موارد قابل گزارش باشند:

- Batch scope
- Concrete gaps
- Changed files
- Direct/regression tests
- Validation commands
- Actual results/evidence
- CI result در صورت وجود
- Commit SHA
- PASS / FAIL
- Remaining follow-up

## قواعد اندازه Batch

Batch را می‌توان در صورت نیاز بزرگ‌تر از 20 فایل تعریف کرد، اما اگر یکی از موارد زیر رخ دهد باید به چند batch تقسیم شود:

- dependencyها بیش از حد گسترده شوند؛
- چند architectural boundary مستقل وارد scope شوند؛
- validation suite دیگر قابل تشخیص یا قابل تفسیر نباشد؛
- failure isolation دشوار شود؛
- تغییرات unrelated وارد شوند؛
- review یا rollback منطقی نباشد.

بنابراین **10–20 فایل یک راهنمای عملی است، نه یک الزام عددی**.

## اصل پذیرش

Batch زمانی complete محسوب می‌شود که:

```text
Cohesive Scope
+ Implementation
+ Required Tests
+ Real Validation Evidence
+ Documentation Sync
+ Commit
= Complete Batch
```

اگر implementation انجام شده ولی validation واقعی انجام نشده باشد، وضعیت باید صریحاً **implemented / awaiting validation** باقی بماند و نباید **complete and validated** اعلام شود.

## ارتباط با قوانین پروژه

قواعد الزام‌آور این روش در `MYAGENT_PROJECT_RULES.md` بخش **14. روش اجرای Batch برای تغییرات مرتبط** ثبت شده‌اند. این سند توضیح اجرایی و مرجع عملیاتی آن workflow است.
