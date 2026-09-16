# MYAGENT — Project Documentation

این فایل **نقطه ورود رسمی (canonical entrypoint)** مستندات پروژه است و باید به‌صورت index باقی بماند.

## Documentation Architecture

مرجع کامل مستندات در `docs/00_PROJECT_CONTEXT.md` قرار دارد.

```text
docs/
├── 00_PROJECT_CONTEXT.md
├── 01_PRODUCT_VISION.md
├── 02_SYSTEM_ARCHITECTURE.md
├── 03_ARCHITECTURE_DECISIONS.md
├── backend/
├── desktop/
├── protocols/
├── roadmap/
└── history/
```

## Source of Truth

ترتیب مرجع:

`Repository → Context → Architecture/ADR → Contracts → Current Phase → Validation → Changelog`

در صورت اختلاف، Code و Validation Evidence بر documentation قدیمی اولویت دارند؛ هر تغییر معماری/قرارداد/وضعیت باید سپس در documentation canonical sync شود.

## وضعیت فعلی

**Phase 10 — Desktop Task History & Execution Detail Integration** در وضعیت **production hardening** قرار دارد. Task History/Execution Detail integration، Desktop selection/lifecycle hardening، Provider/WebView lifecycle hardening، Action execution failure-boundary hardening، RequestWorker response-race/submission hardening، Provider API queue-failure lifecycle hardening، Workspace security hardening، Multi-provider execution hardening و Desktop CI infrastructure پیاده‌سازی شده‌اند.

آخرین head شاخه `phase10-workspace-contract-hardening`:

- `8afb4a60d952ac889cdcbd9df21bce02e58e16b6` — اصلاح regression test مربوط به عدم نرمال‌سازی تکراری mapped actions و اصلاح fixture قراردادی `StructuredIntent`.

## آخرین Validation Evidence

### Local validation — 2026-09-16

**Status: PASS — local validation complete; CI pending**

Backend:

- focused contract tests — **3/3 passed**
- full Backend suite — **326/326 passed**
- `python -m compileall -q agent api core main.py` — **passed**
- `git diff --check` — **passed**

Desktop:

- Flutter `3.47.4`, Dart `3.13.3`
- `flutter pub get` — **passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **passed**؛ حداقل **153** تست با موفقیت گزارش شد.

نکته: اجرای اولیه از مسیر `/tmp/myagent-phase10/desktop` به دلیل نبودن این مسیر انجام نشد؛ نتایج Desktop مربوط به checkout محلی واقعی پروژه است که دستورات بعدی در آن اجرا شدند.

Validation record:
- `docs/history/PHASE10_LOCAL_VALIDATION_2026-09-16.md`

### CI وضعیت

برای head دقیق `8afb4a60d952ac889cdcbd9df21bce02e58e16b6`، GitHub combined status خالی است و evidence اجرایی CI در دسترس نیست. بنابراین Phase 10 هنوز **CI-validated** یا **closed** اعلام نمی‌شود.

قاعده ادامه:

- اگر CI failure واقعی با step/log قابل مشاهده ارائه کرد، ابتدا همان failure concrete بررسی شود.
- اگر CI دوباره pre-step/no-log شکست خورد، در source application تغییر speculative ایجاد نشود و موضوع به‌عنوان CI/job infrastructure بررسی شود.

## Guardrails

- Provider نباید مستقیماً Workspace یا filesystem را mutate کند.
- مسیر canonical اجرا: `LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace`.
- تمام provider outputهای untrusted، path traversal، absolute path خارج workspace، symlink escape و TOCTOU باید fail-closed باشند.
- Request identity باید type-safe و دقیق باقی بماند.
- concurrency، cancellation، timeout، duplicate execution و lifecycle consistency باید با تست اجرایی پوشش داده شوند.
- هر ادعای PASS/VALIDATED/CLOSED باید evidence واقعی داشته باشد.

## Current Next Action

گام بعدی، اجرای/بررسی CI برای head دقیق `8afb4a60d952ac889cdcbd9df21bce02e58e16b6` است. تا زمان مشاهده workflow run و step/log معتبر، وضعیت پروژه فقط **local validation PASS / CI pending** باقی می‌ماند.
