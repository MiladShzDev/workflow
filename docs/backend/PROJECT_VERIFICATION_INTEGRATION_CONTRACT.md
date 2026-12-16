# Phase 16 Batch 4 — Project Verification Integration Contract

## هدف

این boundary، `VerificationEngine` موجود در Phase 15 را به lifecycle پروژه متصل می‌کند؛ بدون ایجاد authority دوم برای اجرای عملیات.

## قرارداد

`ProjectVerificationIntegrator.verify()` فقط زمانی مجاز است که lifecycle پروژه در `READY` باشد و `project_id` وظیفه با هویت پروژه یکسان باشد.

جریان deterministic:

1. `READY → VERIFYING` با operation=`VERIFY`.
2. اجرای `VerificationEngine` روی `Task` و `VerificationInput` از پیش آماده‌شده.
3. نتیجه `VERIFIED`، lifecycle را به `COMPLETED` می‌برد.
4. نتیجه `FAILED` یا `BLOCKED`، lifecycle را به `FAILED` می‌برد.
5. نتیجه شامل `VerificationResult` و lifecycle state نهایی immutable است.

## مرزها و ممنوعیت‌ها

- هیچ command یا process اجرا نمی‌شود.
- هیچ filesystem یا Workspaceای خوانده یا تغییر داده نمی‌شود.
- هیچ Task یا TaskGraphای mutation نمی‌شود.
- provider انتخاب یا فراخوانی نمی‌شود.
- evidence تولید نمی‌شود؛ فقط evidence ارائه‌شده توسط caller مصرف می‌شود.
- persistence، retry، scheduling و autonomous loop خارج از scope هستند.

این integration صرفاً composition قراردادی بین verification موجود و lifecycle پروژه است.
