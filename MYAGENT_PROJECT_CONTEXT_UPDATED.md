# MYAGENT — Project Documentation Index

> این فایل نقطه ورود canonical پروژه است. مستندات از یک فایل monolithic به چند سند تخصصی تفکیک شده‌اند تا هدف، معماری، implementation rules، وضعیت و roadmap همیشه قابل مرور باشند.

## 1. هدف و معماری در یک نگاه

ساخت یک Coding Agent حرفه‌ای شبیه Codex با Flutter Desktop UI و Providerهای AI مبتنی بر WebView.

```text
User
→ Flutter Desktop UI
→ WebView Provider UI
→ Flutter Bridge
→ FastAPI Backend
→ Agent Core
→ Local Agent
→ Workspace
```

Provider فقط reasoning/planning/coding/research/analysis/decision/response generation انجام می‌دهد و مستقیماً Workspace را تغییر نمی‌دهد.

مسیر اجباری عملیات:

```text
LLM Output
→ Semantic Layer
→ ActionProtocol
→ ActionValidator
→ ActionExecutor
→ Workspace
```

## 2. اسناد رسمی

| سند | نقش |
|---|---|
| `docs/MYAGENT_VISION_AND_ARCHITECTURE.md` | هدف محصول، معماری canonical، مرزهای اعتماد و اصول تغییر |
| `docs/MYAGENT_BACKEND_ARCHITECTURE.md` | معماری و روش پیاده‌سازی Backend، Agent Core، Local Agent و security |
| `docs/MYAGENT_DESKTOP_ARCHITECTURE.md` | معماری و روش پیاده‌سازی Flutter/Desktop، WebView، Bridge و UI lifecycle |
| `docs/MYAGENT_ROADMAP_CHECKLIST.md` | Phaseها، checklist مرحله‌ای، validation و مرحله بعد |
| `docs/MYAGENT_CHANGELOG.md` | تاریخچه فشرده milestoneها و commitهای مهم |

## 3. منبع حقیقت

ترتیب اولویت:

```text
Repository واقعی
→ قراردادهای موجود
→ Vision & Architecture
→ Backend/Desktop technical docs
→ Roadmap/Checklist
→ Changelog
```

اگر مستندات با Repository واقعی مغایرت داشتند، Repository وضعیت واقعی را مشخص می‌کند و مستندات باید اصلاح شوند.

## 4. معماری غیرقابل نقض

- Provider مستقیماً Workspace را تغییر نمی‌دهد.
- هیچ خروجی خام LLM مستقیماً اجرا نمی‌شود.
- Action فقط از مسیر Semantic → ActionProtocol → Validator → Executor اجرا می‌شود.
- Workspace boundary باید همیشه enforce شود.
- path traversal و symlink escape باید reject شوند.
- command execution باید امن و بدون `shell=True` غیرضروری باشد.
- cancellation، timeout و concurrency بخشی از contract هستند.
- Multi-Provider fan-out باید bounded و policy-driven باشد.
- Actionهای Providerهای غیر برنده merge یا اجرا نمی‌شوند.
- single-provider backward compatibility باید حفظ شود مگر تغییر معماری آگاهانه ثبت شود.

## 5. فرآیند اجباری هر مرحله

```text
1. Review Repository
2. Review relevant documentation
3. Inspect actual files/contracts
4. Design smallest compatible change
5. Implement
6. Validate with real evidence
7. Commit focused changes
8. Update documentation/checklist
9. Record commit + validation + current status + next step
```

هیچ checkboxی بدون validation واقعی تیک نمی‌خورد.

## 6. وضعیت فعلی

تا این نقطه این حوزه‌ها پیاده‌سازی و اعتبارسنجی شده‌اند:

- Secure Workspace/FileSystem
- ActionRegistry / Validator / Executor
- SemanticAnalyzer / IntentConverter / ActionMapper
- Canonical ActionProtocol
- Provider Web architecture و Router
- Request UUID / persistence / lifecycle
- RequestWorker
- cancellation / concurrency / timeout
- metrics / observability / history
- Provider response contract و command security
- Provider Web → Flutter → FastAPI → Agent Core → Local Agent → Workspace E2E
- Bounded Multi-Provider Execution
- Decision/Aggregation
- Multi-Provider integration در ExecutionEngine
- Decision/Aggregation contract hardening

آخرین regression معتبر Multi-Provider:

```text
Ran 14 tests in 0.056s
OK
```

## 7. مرحله بعد

**Phase 7 — Multi-Provider Lifecycle Hardening**

تمرکز:

- cancellation در اجرای چند Provider
- cancellation در صف semaphore
- timeout و cleanup Provider taskها
- جلوگیری از orphan/duplicate execution
- صحت lifecycle در partial completion/failure
- interaction بین RequestWorker concurrency و Provider concurrency

جزئیات checkboxها در `docs/MYAGENT_ROADMAP_CHECKLIST.md` است.

## 8. قانون به‌روزرسانی مستندات

بعد از هر مرحله واقعی، حداقل موارد زیر ثبت شوند:

- کار انجام‌شده
- فایل‌های تغییرکرده
- تصمیمات معماری مهم
- validation/test واقعی
- commit SHA
- وضعیت فعلی
- مرحله بعد

این فایل فقط Index/State Summary است؛ جزئیات تخصصی در سند تخصصی خود نگهداری می‌شوند.
