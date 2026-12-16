# Phase 10 — Multi-Provider Executable Action Consensus Validation

## Validation target

اعتبارسنجی boundary بین `DecisionAggregator` و executable action selection در مسیر:

`MultiProviderExecutor → DecisionAggregator → ExecutionEngine → ActionProtocol → Orchestrator`

## Gap identified

پیش از این hardening، aggregation فقط متن `result` را canonical می‌کرد. بنابراین دو provider می‌توانستند متن یکسان ولی action plan متفاوت برگردانند و اولین candidate در گروه متنی winner شود؛ در نتیجه executable action یک provider بدون consensus روی action plan وارد downstream execution می‌شد.

## Hardening

- selection بر اساس canonical executable plan یعنی `result + actions` انجام می‌شود.
- dataclass action objects برای canonicalization به ساختار داده‌ای deterministic تبدیل می‌شوند.
- تفاوت صرفاً در ترتیب keyهای JSON باعث اختلاف plan نمی‌شود.
- اگر چند provider موفق executable action متفاوت داشته باشند و plan consensus وجود نداشته باشد، aggregation با `No executable action consensus` fail-closed می‌شود.
- پاسخ‌های بدون action همچنان می‌توانند deterministic tie را با input order حل کنند.
- actionهای providerهای دیگر همچنان merge نمی‌شوند.

## Regression coverage

- اختلاف action plan با متن یکسان → fail-closed.
- action planهای معادل با ترتیب متفاوت keyها → consensus.
- majority selection قبلی برای پاسخ‌های بدون action حفظ شده است.

## Validation evidence

PR:
- `#6` — `test: harden multi-provider executable action consensus`
- head at validation: `75cd87c471016216e80faa47fbad9107dcab8dbe`

Backend CI:
- Run: `34824337579`
- Run number: `488`
- Job: `backend (3.12)`
- Compile backend Python sources: **SUCCESS**
- Run backend unit tests: **SUCCESS**

## Result

**PASS** — executable action selection اکنون بدون consensus روی action plan متفاوت، downstream execution را انتخاب نمی‌کند.

این hardening یک تغییر production در `DecisionAggregator`، regression tests و protocol documentation ایجاد می‌کند.

## Merge status

PR #6 در زمان ثبت این evidence باز و merge نشده است. Merge خودکار انجام نشده است.
