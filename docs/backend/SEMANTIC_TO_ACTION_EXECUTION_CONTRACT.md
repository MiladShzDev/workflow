# Phase 19 Batch 7 — Semantic-to-Action Autonomous Execution

## Scope

این batch مرز اجرایی بین خروجی canonical شده Intelligence و مسیر موجود Action را تثبیت می‌کند:

`StructuredIntelligenceResult → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor`

هدف، اتصال upstream Intelligence به execution architecture موجود است؛ نه ایجاد execution authority جدید.

## Boundary

`StructuredIntelligenceActionExecutionBoundary`:

- فقط `StructuredIntelligenceResult` موفق را می‌پذیرد.
- task/request identity را در صورت ارائه expected identity دوباره کنترل می‌کند.
- actionهای structured را به `StructuredIntent` تبدیل و از `ActionMapper` عبور می‌دهد.
- برای actionهای malformed، ناشناخته یا با cardinality متفاوت fail-closed عمل می‌کند.
- canonicalization نهایی را با `ActionProtocol.normalize_many_strict()` انجام می‌دهد.
- همه Actionها را قبل از شروع اولین execution با `ActionValidator` اعتبارسنجی می‌کند.
- فقط پس از validation کامل، execution را به `ActionExecutor` واگذار می‌کند.
- request identity را روی `ActionExecutionResult` حفظ می‌کند.

## Authority Preservation

- `StructuredIntelligenceResult` همچنان data-only است.
- `ActionMapper` / Semantic Layer مسئول interpretation و mapping است، نه Workspace mutation.
- `ActionProtocol` مرز canonical executable Action است.
- `ActionValidator` مرجع validation/policy gate باقی می‌ماند.
- `ActionExecutor` تنها مرجع اجرای Action باقی می‌ماند.
- Boundary جدید provider selection، credentials، scheduler، persistence، retry/replan یا Workspace API مستقل اضافه نمی‌کند.
- برای جلوگیری از partial execution، validation کل batch پیش از اجرای اولین action انجام می‌شود.

## Failure Semantics

این boundary در موارد زیر fail-closed است:

- Intelligence result ناموفق باشد؛
- task/request identity با identity مورد انتظار منطبق نباشد؛
- action mapping malformed باشد؛
- action ناشناخته یا دارای پارامتر غیرمجاز باشد؛
- semantic metadata مقدار نامعتبر داشته باشد؛
- semantic `requires_execution=false` با actionهای non-empty همراه باشد؛
- ActionValidator هر action را رد کند.

در validation rejection هیچ Actionای به `ActionExecutor` ارسال نمی‌شود.

## Out of Scope

این batch شامل موارد زیر نیست:

- provider/runtime implementation؛
- provider routing یا rerouting؛
- scheduler؛
- Workspace authority جدید؛
- verification؛
- diagnosis/recovery/replan؛
- local LLM/model installation؛
- persistence یا retry policy.

## Next Boundary

Batch 8 مسئول اتصال execution outcome به Verification / Diagnosis / Recovery / Replan خواهد بود.

## Validation

Phase 19 Batch 7 local validation:
- focused Semantic-to-Action + ActionProtocol + ActionValidator + composition-root suite: **36/36 PASS**;
- full backend unittest discovery: **1012/1012 PASS, 2 skipped**;
- compileall: **PASS**;
- git diff-check: **PASS**.

Merge: PR #197 at `5d89c38a98dd9bb4408d2509c4a02285f603aa57`.
