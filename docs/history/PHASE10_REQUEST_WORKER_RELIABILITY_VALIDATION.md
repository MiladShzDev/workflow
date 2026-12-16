# Phase 10 — RequestWorker Cancellation & Duplicate Submission Validation

## Validation target

اعتبارسنجی focused برای چرخه reliability در `RequestWorker` پس از audit مسیر:

`RequestWorker → ExecutionEngine → ProviderBridge`

تمرکز این validation روی cancellation race، timeout terminalization و جلوگیری از duplicate execution است.

## Production contract audited

`RequestWorker` در وضعیت فعلی:

- برای هر `request_id` فعال فقط یک task نگه می‌دارد.
- submission تکراری برای task فعال را رد می‌کند.
- cancellation را از طریق `RequestStateManager` terminal می‌کند و سپس به execution layer propagate می‌کند.
- cancellationهای تکراری را برای همان request از طریق `_engine_cancellations` deduplicate می‌کند.
- timeout را به `failed` terminal تبدیل می‌کند و cancellation execution layer را schedule می‌کند.
- قبل از `set_response()` وضعیت request را دوباره بررسی می‌کند تا response موفق نتواند requestی را که در این فاصله cancelled شده است overwrite کند.
- queued cancellation را پیش از ورود به execution engine متوقف می‌کند.
- pending/concurrent request limits را enforce می‌کند.

## Regression coverage

Test implementation commit:
- `988c4f380ce2d5aa147acf26bddbab616480f9d2` — add focused RequestWorker reliability regression coverage.

Covered cases:

1. duplicate submit برای request فعال execution دوم ایجاد نمی‌کند.
2. cancellation برای request terminal/idempotent است و engine cancellation فقط یک‌بار ارسال می‌شود.
3. cancellation قبل از شروع worker باعث اجرای Engine نمی‌شود.
4. پس از timeout، request در وضعیت terminal `failed` باقی می‌ماند و cancellation مجدد پذیرفته نمی‌شود.

## CI validation

PR:
- `#5` — `test: validate RequestWorker cancellation and duplicate submission`
- head: `988c4f380ce2d5aa147acf26bddbab616480f9d2`

Backend CI:
- Run: `34823636305`
- Run number: `485`
- Job: `backend (3.12)`
- Result: **SUCCESS**
- Compile backend Python sources: **SUCCESS**
- Run backend unit tests: **SUCCESS**

## Result

**PASS** — این audit در سطح regression coverage gap جدیدی در production contract نشان نداد و چهار race/lifecycle case مهم به suite اضافه شد.

این validation هیچ تغییر production code یا تغییر در Backend API / execution protocol ایجاد نمی‌کند.

## Merge status

PR #5 در زمان ثبت این evidence باز است و هنوز merge نشده است. این سند عمداً قبل از merge ثبت شده تا evidence مستقل از merge state باقی بماند.
