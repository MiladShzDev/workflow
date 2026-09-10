# MYAGENT — Vision, Goals & Canonical Architecture

> این فایل مرجع بالادستی پروژه است. اگر بین مستندات تعارضی وجود داشت، این فایل مرجع اصول معماری است و وضعیت واقعی Repository بر هر فرضی اولویت دارد.

## 1. هدف پروژه

ساخت یک Coding Agent حرفه‌ای شبیه Codex با Flutter Desktop UI و Providerهای AI مبتنی بر WebView، در حالی که مدل‌ها فقط reasoning/planning/generation انجام می‌دهند و هیچ Provider مستقیماً Workspace را تغییر نمی‌دهد.

اهداف غیرقابل مذاکره:

- production-grade
- secure-by-design
- maintainable و modular
- deterministic در بخش‌های غیرهوشمند
- observable و testable
- قابل توسعه برای Provider و Action جدید
- حفظ backward compatibility تا حد امکان

## 2. معماری رسمی

```text
User
  ↓
Flutter Desktop UI
  ↓
WebView Provider UI
  ↓
Flutter Bridge
  ↓
FastAPI Backend
  ↓
Agent Core
  ├─ Task Intake
  ├─ Task Classification
  ├─ Planning
  ├─ Provider Routing
  ├─ Multi-Provider Execution
  ├─ Response Parsing
  ├─ Action Extraction
  └─ Decision/Aggregation
  ↓
Local Agent
  ├─ ActionPlanner
  ├─ ActionExecutor
  ├─ ActionRegistry
  └─ FileSystemManager
  ↓
Workspace
```

## 3. مرز اعتماد Provider

Provider فقط می‌تواند پاسخ، reasoning، plan، code، analysis و semantic intent تولید کند.

Provider حق ندارد مستقیماً filesystem/workspace را تغییر دهد.

مسیر اجباری هر عملیات:

```text
LLM Output
 → Semantic Layer
 → ActionProtocol
 → ActionValidator
 → ActionExecutor
 → Workspace
```

هیچ خروجی خام LLM مستقیماً executable نیست.

## 4. اصول معماری

1. Repository-first: قبل از تغییر، وضعیت واقعی Repository بررسی شود.
2. کوچک‌ترین تغییر لازم با بالاترین کیفیت.
3. Actionها whitelist و validate شوند.
4. Workspace boundary همیشه enforce شود.
5. path traversal و symlink escape رد شوند.
6. command execution با argument list و `shell=False` باشد مگر ضرورت مستندشده.
7. عملیات destructive کنترل شوند.
8. cancellation، timeout، concurrency و lifecycle consistency بخشی از طراحی هستند.
9. Provider failure نباید به‌صورت ضمنی کل pipeline را خراب کند؛ semantics باید explicit باشد.
10. Multi-Provider نباید بدون routing policy باعث fan-out ناخواسته شود.
11. اجرای Action فقط یک‌بار و فقط پس از انتخاب/اعتبارسنجی انجام شود.
12. هیچ global state غیرضروری و hidden side effect ایجاد نشود.

## 5. Request Lifecycle

```text
created → queued → running → completed
                     │
                     ├→ failed
                     └→ cancelled
```

`completed`, `failed`, `cancelled` terminal هستند.

`RequestWorker` نقطه کنترل concurrency، cancellation و timeout برای execution است.

## 6. Multi-Provider Contract

Multi-Provider Execution مسئول fan-out محدود و جمع‌آوری result است؛ اجرای Action انجام نمی‌دهد.

Decision/Aggregation:

- نتیجه موفق را انتخاب می‌کند.
- majority support را ترجیح می‌دهد.
- tie را deterministic و input-order based حل می‌کند.
- partial failure را explicit گزارش می‌کند.
- actionهای Providerهای غیر برنده را merge نمی‌کند.
- فقط actionهای winner وارد downstream execution می‌شوند.
- اگر هیچ Provider موفق نباشد، fail-closed است.

## 7. Contractهای کلیدی

### Request

UUID-based identity، persistence، transition-controlled lifecycle، cancellation و timeout.

### Provider Result

نتیجه Provider باید به contract canonical وارد شود و trusted فرض نشود.

### Action

فقط Actionهای ثبت‌شده و validate‌شده قابل اجرا هستند.

### Workspace

تمام filesystem access باید داخل Workspace مجاز باقی بماند.

## 8. وضعیت فعلی

قابلیت‌های اصلی زیر در Repository پیاده و regression-tested شده‌اند:

- Secure Workspace/FileSystem Manager
- ActionRegistry / ActionExecutor / ActionValidator
- SemanticAnalyzer / IntentConverter / ActionMapper
- Canonical ActionProtocol
- Provider Web architecture
- Provider Router / Capability Source of Truth
- Request persistence و lifecycle
- RequestWorker
- cancellation / concurrency / timeout
- metrics / observability / history
- provider response validation و command security
- real Provider Web → Flutter → FastAPI → Agent Core → Local Agent → Workspace E2E
- bounded Multi-Provider Execution
- Decision/Aggregation
- Multi-Provider integration در ExecutionEngine

جزئیات فنی Backend و Flutter در فایل‌های تخصصی همین پوشه نگهداری می‌شوند.

## 9. قانون تغییر معماری

هر تغییر معماری باید:

1. با این فایل و قراردادهای موجود سازگار باشد.
2. ابتدا در مستندات/Design Decision مشخص شود.
3. با کمترین تغییر کد پیاده شود.
4. validation متناسب داشته باشد.
5. commit مستقل و قابل ردیابی داشته باشد.
6. checklist و changelog به‌روزرسانی شوند.
