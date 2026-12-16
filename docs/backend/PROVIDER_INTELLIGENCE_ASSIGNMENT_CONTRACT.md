# Phase 19 Batch 6 — Provider / Intelligence Assignment & Structured Results

## Scope

این boundary بین Task-level Provider Routing و Intelligence Runtime قرار می‌گیرد. TaskRouter همچنان تنها مرجع انتخاب Provider است؛ Batch 6 فقط selection موجود را به یک assignment immutable bind می‌کند و نتیجه untrusted را به یک envelope typed و غیرقابل‌اجرا canonicalize می‌کند.

## Assignment

IntelligenceAssignmentBoundary.assign() فقط یک RoutingDecision معتبر و routable را می‌پذیرد و task_id / request_id / provider_id را به آن bind می‌کند.

قواعد:

- assignment فقط از RoutingDecision.selected_provider_id استفاده می‌کند؛ provider را دوباره انتخاب یا score نمی‌کند.
- decision بدون provider انتخاب‌شده fail-closed رد می‌شود.
- task_id و provider_id باید دقیقاً با routing decision منطبق باشند.
- assignment هیچ credential، provider runtime، Workspace، Action، scheduler یا persistence authority ندارد.

## StructuredIntelligenceResult

StructuredIntelligenceResultBoundary.from_mapping() خروجی untrusted Provider/Runtime را با assignment canonicalize می‌کند.

حداقل envelope:

- provider: identity دقیق Provider
- request_id: identity دقیق execution/request
- success: Boolean واقعی
- result: متن bounded
- actions: sequence از mappings، صرفاً داده؛ execution در Batch 7 است
- semantic: metadata معنایی اختیاری
- metadata: metadata غیر اجرایی اختیاری
- reason: دلیل bounded برای failure

Provider و request identity mismatch، shape ناقص، success غیر Boolean، action envelope غیر mapping و failure بدون reason باید fail-closed رد شوند.

## Downstream Boundary

Structured result به‌تنهایی Action اجرا نمی‌کند و actionهای آن مستقیماً executable نیستند. مسیر canonical بعدی:

StructuredIntelligenceResult → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor

Batch 6 عمداً این مسیر را اجرا نمی‌کند.

## Provider Routing Relationship

ورودی assignment باید از TaskRouter بیاید و CapabilityProfile، Health و Quota همان routing contracts قبلی باقی می‌مانند. Batch 6 هیچ provider-specific preference یا fallback/retry اضافه نمی‌کند.

## Validation Requirements

- direct contract tests for assignment and structured-result validation
- focused routing regression
- full backend suite
- python -m compileall -q agent api core main.py
- git diff --check

GitHub Actions معیار acceptance نیست؛ validation اصلی باید به‌صورت local اجرا شود.
