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

**Phase 11 — Product E2E Completion and Controlled Computer Use** به‌عنوان foundation محصول تکمیل شده و معماری پروژه اکنون وارد **Phase 12 — Autonomous Mission Foundation + Dynamic Provider Intelligence** شده است. Implementation و focused executable evidence تکمیل شده، یک **Real Product E2E success slice** روی Desktop واقعی macOS + Backend محلی با موفقیت اجرا شده، **فیزیکی بودن artifact خروجی و محتوای دقیق آن نیز verify شده** و **Real macOS Computer Use smoke validation** نیز با موفقیت کامل شده است.

قابلیت‌های مهم Phase 11 که در `main` موجود و merge شده‌اند:

- Dynamic Provider Desktop lifecycle
- Web Provider authentication lifecycle
- SecretStore و OS-native credential boundaries
- Runtime Provider credential resolution
- Cross-platform Computer Use execution boundary
- macOS application lifecycle adapter
- macOS screen observation
- guarded macOS input automation (`CLICK`, `TYPE_TEXT`, `PRESS_KEY`)
- real opt-in macOS Computer Use smoke coverage for application lifecycle, screen capture and key input
- bounded process execution برای `flutter` و `dart`
- allowlisted Android Studio project launch
- Workspace Explorer mutation UI
- Task History metadata و Execution Viewer
- Product E2E workflow contract برای `create_directory → create_file → ide → process`
- bounded real Product E2E success/failure/cancellation از مسیر `RequestWorker → ExecutionEngine → Orchestrator → ProcessManager`
- automatic restoration of enabled Web provider runtimes at Desktop startup
- Persian natural-language file-content parsing برای syntax واقعی `داخل آن بنویس: <content>`

## Current Next Action

1. اجرای Phase 12 Slice 12.1: تعریف contractهای Mission/Project/Task/TaskGraph و invariantهای TaskGraph.
2. سپس پیاده‌سازی Dynamic Provider Intelligence و health/quota lifecycle طبق ADR-017 تا ADR-021.
3. Flutter/Android Studio autonomous workflow در Issue #71 به‌عنوان acceptance scenario فازهای بعدی باقی می‌ماند و تعریف Phase 12 نیست.

## Autonomous Architecture Baseline

معماری جدید در مستندات canonical ثبت شده است:
- `docs/02_SYSTEM_ARCHITECTURE.md` — Mission/Task orchestration و Dynamic Provider Intelligence.
- `docs/03_ARCHITECTURE_DECISIONS.md` — ADR-017 تا ADR-021.
- `docs/roadmap/CURRENT_PHASE.md` — Phase 12.
- `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md` — roadmap رسمی Phase 12 تا 18.
- `docs/01_PRODUCT_VISION.md` — autonomous software agent direction.

Issue #72 مرجع اجرای Phase 12 است و Issue #71 صرفاً acceptance scenario برای autonomous Flutter/Android Studio workflow است.

## Product UI/UX Roadmap

برای رفع نیاز محصول به یک تجربه بصری حرفه‌ای و یکپارچه، **Phase 19 — Product UI/UX Design System and Visual Excellence** به roadmap رسمی اضافه شده است.

این Phase یک cosmetic cleanup ساده نیست؛ یک workstream مستقل برای UX audit، information architecture، design system، reusable Flutter components، بازطراحی سطوح اصلی Desktop، lifecycle feedback، responsive/adaptive behavior، accessibility، motion و real desktop validation است.

طراحی باید با research روز روی محصولات AI-agent، developer tools و productivity desktop هدایت شود و در عین استفاده از الگوهای اثبات‌شده، visual language متمایز MYAGENT را ایجاد کند.

مرجع اجرایی:
- `docs/roadmap/PHASE19_UI_UX.md`
- Issue #75

Phase 19 وضعیت فعلی را تغییر نمی‌دهد؛ **Phase 12 همچنان Current Phase** است و Phase 19 به‌عنوان workstream محصولی roadmap آینده ثبت شده است.
