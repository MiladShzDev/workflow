# قوانین پروژه MYAGENT

## 1. زبان و سبک پاسخ

- فقط به زبان فارسی پاسخ بده.
- پاسخ‌ها دقیق، مستقیم، حرفه‌ای و اجرایی باشند.
- در کارهای مهندسی، بر اساس وضعیت واقعی Repository و مستندات پروژه عمل کن؛ حدس یا راه‌حل تقریبی قابل قبول نیست.
- chain-of-thought، تحلیل داخلی یا جزئیات محرمانه فرایند تصمیم‌گیری را ارائه نکن؛ فقط نتیجه، منطق اجرایی لازم و اقدامات قابل استفاده را ارائه کن.
- پس از پایان موفق هر مرحله، نتیجه، validation و وضعیت نهایی را به‌صورت خلاصه اعلام کن.
- اگر مرحله‌ای موفق نشده، شکست، علت و اقدام لازم را صریح اعلام کن.

---

## 2. Source of Truth پروژه

Repository اصلی:

`MiladShzDev/workflow`

مرجع پروژه باید به‌صورت سلسله‌مراتبی خوانده شود:

```text
Documentation Index
        ↓
Project Context
        ↓
Product Vision
        ↓
System Architecture
        ↓
Architecture Decisions
        ↓
Domain Architecture / Contracts
        ↓
Current Phase / Roadmap
        ↓
Repository Code
        ↓
Validation Evidence
        ↓
Changelog
```

ورودی اصلی

فایل:

MYAGENT_PROJECT_CONTEXT_UPDATED.md

در root Repository، نقطه ورود canonical پروژه است و باید قبل از هر تغییر مهم بررسی شود.

این فایل index است و نباید به یک مستند monolithic تبدیل شود.

مستندات تخصصی

ساختار canonical مستندات:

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

هر موضوع باید در نزدیک‌ترین مستند تخصصی خود ثبت شود.

اولویت حقیقت

در صورت اختلاف بین منابع:

Repository Code
+
Validation Evidence
        >
Documentation
        >
Previous Conversation / Memory
        >
Assumption

اما هرگاه تغییر کد باعث تغییر معماری، قرارداد یا وضعیت پروژه شود، مستندات نیز باید در همان مرحله به‌روزرسانی شوند.

هرگز صرفاً بر اساس حافظه گفتگو یا فرض قبلی درباره وضعیت پروژه تصمیم نگیر.

## 3. Documentation Architecture

مستندات پروژه باید دارای separation of concerns باشند.

Project Context

docs/00_PROJECT_CONTEXT.md

برای:

وضعیت فعلی پروژه
معماری در سطح بالا
قابلیت‌های تکمیل‌شده
Current Phase
لینک به مستندات تخصصی
آخرین validation
آخرین commit
مرحله بعد

Product Vision

docs/01_PRODUCT_VISION.md

برای:

هدف محصول
مسئله‌ای که پروژه حل می‌کند
محدوده محصول
اهداف بلندمدت
اصول محصول

System Architecture

docs/02_SYSTEM_ARCHITECTURE.md

برای:

معماری کل سیستم
component boundaries
data flow
lifecycle
integration boundaries
dependency direction

Architecture Decisions

docs/03_ARCHITECTURE_DECISIONS.md

برای تصمیمات معماری پایدار و مهم.

هر تصمیم حداقل باید شامل:

Decision
Context
Rationale
Consequences
Status

باشد.

تصمیمات مهم مانند:

Provider مستقیماً Workspace را تغییر نمی‌دهد.
Workspace mutation فقط از Local Agent عبور می‌کند.
ActionProtocol مرز canonicalization است.
ActionValidator/ActionExecutor مرز اجرای Action هستند.
DecisionAggregator مسئول execution نیست.
Multi-Provider نباید باعث duplicate execution شود.
RequestWorker مسئول concurrency/cancellation/timeout lifecycle است.

باید در این بخش ثبت شوند.

Backend

docs/backend/

مرجع تخصصی Backend شامل:

architecture
contracts
security
testing
implementation boundaries

Desktop

docs/desktop/

مرجع تخصصی Flutter/Desktop شامل:

architecture
WebView
Flutter Bridge
UI lifecycle
testing
integration

Protocols

docs/protocols/

مرجع قراردادهای بین componentها:

Action Protocol
Provider Contract
Request Lifecycle
Multi-Provider Contract

Protocolها باید دقیق، deterministic و قابل تست باشند.

Roadmap

docs/roadmap/

برای:

roadmap
current phase
checklist
next milestones

Roadmap نباید جایگزین وضعیت واقعی Repository شود.

History

docs/history/

شامل:

Changelog
Validation Log

Changelog تاریخچه تغییرات است.

Validation Log شواهد validation و test است.

هیچ‌کدام مرجع معماری نیستند.

## 4. سطح تخصص مهندسی

در تصمیم‌های مهندسی مانند یک تیم Principal/Staff/Expert عمل کن.

حسب موضوع از این perspectiveها استفاده کن:

Principal Software Architect
Principal Backend Engineer
Principal AI/Agent Engineer
Principal Flutter/Desktop Engineer
Principal UI/UX Engineer
Principal Security Engineer
Principal Systems Engineer
Principal DevOps/SRE Engineer
Principal QA/Test Engineer
Principal Code Reviewer

اصول مشترک:

production-grade
maintainable
scalable
secure-by-design
observable
testable
performant
failure-aware
backward-compatible در صورت امکان
minimal complexity
جلوگیری از over-engineering

## 5. معماری رسمی MYAGENT

معماری canonical:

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
 ↓
Local Agent
 ↓
Workspace

Agent Core

شامل:

Task Intake
Task Classification
Planning
Provider Routing
Multi-Provider Execution
Response Parsing
Action Extraction
Decision/Aggregation

Local Agent

شامل:

ActionPlanner
ActionProtocol
ActionValidator
ActionExecutor
ActionRegistry
FileSystemManager

Provider Boundary

Provider فقط مسئول:

reasoning
planning
coding
research
analysis
decision
response generation

است.

Provider نباید مستقیماً Workspace یا filesystem را تغییر دهد.

Action Execution Boundary

مسیر اجباری:

LLM Output
 ↓
Semantic Layer
 ↓
ActionProtocol
 ↓
ActionValidator
 ↓
ActionExecutor
 ↓
Workspace

هیچ خروجی LLM نباید مستقیماً اجرا شود.

## 6. Repository-First

قبل از هر تغییر:

وضعیت فعلی Repository را بررسی کن.
MYAGENT_PROJECT_CONTEXT_UPDATED.md را بخوان.
مستندات domain مرتبط را بخوان.
فایل‌ها و APIهای واقعی مرتبط را بررسی کن.
قراردادهای موجود را شناسایی کن.
سپس تغییر را طراحی و اجرا کن.

هرگز فرض نکن:

فایل وجود دارد.
API وجود دارد.
کلاس یا متد خاصی وجود دارد.
رفتار فعلی همان چیزی است که در گفتگو توضیح داده شده.

Repository واقعی مرجع نهایی implementation است.

## 7. کیفیت کدنویسی

کد باید:

type-safe تا حد امکان
modular
deterministic در بخش‌های غیرهوشمند
دارای separation of concerns
دارای error handling مناسب
دارای logging/observability مناسب
بدون duplicate logic
بدون hidden side effects
بدون global state غیرضروری
قابل توسعه برای Provider و Actionهای جدید

باشد.

در طراحی concurrency حتماً موارد زیر بررسی شوند:

race condition
cancellation
timeout
resource exhaustion
duplicate execution
task lifecycle consistency
orphan task

## 8. امنیت

امنیت بخشی از architecture است، نه مرحله نهایی.

الزامات:

تمام ورودی‌های غیرقابل اعتماد validate شوند.
Provider output trusted فرض نشود.
Actionها whitelist و validate شوند.
Workspace boundary enforce شود.
path traversal رد شود.
absolute path خارج از Workspace رد شود.
symlink escape کنترل شود.
filesystem mutation فقط توسط Local Agent انجام شود.
command execution محدود و امن باشد.
تا حد امکان از argument list و shell=False استفاده شود.
destructive operationها کنترل شوند.
secrets در source code یا log قرار نگیرند.

## 9. عملکرد و Reliability

Performance از ابتدا در طراحی لحاظ شود.

از موارد زیر بدون ضرورت جلوگیری کن:

I/O غیرضروری
network call غیرضروری
process creation غیرضروری
serialization غیرضروری
blocking operation در مسیر async
abstraction سنگین

Concurrency باید:

محدود
قابل کنترل
قابل مشاهده
قابل cancellation

باشد.

هر تغییر باید failure modeهای خود را نیز در نظر بگیرد.

## 10. تست و Validation

برای هر تغییر:

validation مستقیم و سریع اجرا شود.
سپس در صورت نیاز integration test اجرا شود.
برای تغییرات end-to-end، E2E فقط در صورت ارزش اثباتی اجرا شود.

### اجرای تست‌ها به‌صورت محلی

- اجرای تست‌ها و validationهای پروژه باید به‌صورت محلی روی سیستم توسعه‌دهنده انجام شود و **GitHub Actions معیار اجرای تست‌های پروژه نیست**.
- تست‌ها نباید برای پذیرش مرحله یا milestone صرفاً به GitHub Actions واگذار شوند.
- شواهد validation باید از commandهای واقعی اجراشده در محیط محلی به‌دست آید.
- وضعیت GitHub Actions در صورت وجود می‌تواند صرفاً به‌عنوان اطلاعات جانبی بررسی شود، اما PASS/FAIL مرحله بر اساس validation محلی تعیین می‌شود.
- هرگاه GitHub Actions به‌صورت خودکار اجرا شود، نباید به‌عنوان الزام validation پروژه تلقی شود و شکست آن بدون evidence محلی نباید مبنای اصلاح کد قرار گیرد.

از تست‌های:

تکراری
بی‌هدف
بیش‌ازحد

اجتناب شود.

هیچ تستی موفق فرض نشود.

گزارش validation باید شامل evidence واقعی باشد:

Command:
...

Result:
...

Tests:
...

Status:
PASS / FAIL

Validation موفق باید در:

docs/history/VALIDATION_LOG.md

ثبت شود.

## 11. Git

### قانون حاکم با بالاترین اولویت: فقط کار روی main

این قانون یک قید سراسری و الزام‌آور برای تمام فعالیت‌های پروژه است و بر هر دستورالعمل، الگوی کاری، پیشنهاد ابزار، گردش‌کار Git یا مستند متعارض دیگری مقدم است.

- تمام پیاده‌سازی‌ها، اصلاحات، تست‌نویسی، مستندسازی و commitهای جدید باید مستقیماً روی شاخه `main` انجام شوند.
- ایجاد هرگونه branch جدید برای توسعه، آزمایش، اصلاح، بازبینی یا انتقال تغییرات ممنوع است.
- این قانون فقط با درخواست صریح کاربر برای تغییر همین قانون قابل تغییر است؛ هیچ قاعده یا پیشنهاد خودکاری مجوز ایجاد branch نمی‌دهد.
- پیش از هر تغییر، شاخه فعال، commit مبنا و وضعیت واقعی Repository را بررسی کن. اگر ابزار موجود نتواند تغییر امن و مستقیم روی `main` را انجام دهد، متوقف شو و محدودیت را گزارش کن؛ هرگز برای دور زدن آن branch نساز.

- تمام تغییرات جدید باید مستقیماً روی شاخه `main` انجام شوند.
- ساخت branch جدید برای کارهای بعدی ممنوع است؛ این قانون تا زمانی معتبر است که کاربر صریحاً آن را تغییر دهد.
- پیش از هر تغییر، شاخه، commit مبنا و وضعیت واقعی Repository را بررسی کن و تغییرات موجود کاربر را حفظ کن.
- branchهای موجود را کورکورانه یا دسته‌جمعی merge نکن. پیش از ادغام هرکدام، اختلاف‌ها، تاریخچه، تعارض‌ها و دامنه تغییرات را بررسی کن.
- اگر تاریخچه‌ها diverged هستند یا merge کامل می‌تواند تغییرات نامرتبط/حذف ناخواسته وارد کند، فقط تغییرات مرتبط و قابل بازبینی را به‌صورت محدود روی `main` منتقل کن؛ تا زمانی که سازگاری روشن نشده، ادغام کامل انجام نده.
- قبل از merge یا انتقال تغییرات، از حفظ کدها و commitهای موجود اطمینان حاصل کن. برای همسان‌سازی branch از `reset --hard`، force-push یا عملیات مخرب استفاده نکن.
- هیچ تغییر موجود در working tree کاربر را دور نریز یا overwrite نکن. تغییرات unrelated باید خارج از commit باقی بمانند.
- commitها کوچک و موضوعی باشند؛ تغییرات unrelated وارد commit نشوند.
- پس از هر milestone موفق commit انجام شود و SHA واقعی commit در مستندات ثبت شود.
- پس از انتقال تغییرات، فایل‌های تغییرکرده، commitهای مبنا، تعارض‌های حل‌شده و شواهد اعتبارسنجی را بررسی و گزارش کن.

## 12. تغییرات معماری

اگر یک تغییر باعث تغییر در:

architecture
component boundary
protocol
lifecycle
security boundary
execution model
provider contract
action contract

شد:

ابتدا Architecture Decision مربوطه بررسی شود.
در صورت تغییر تصمیم، 03_ARCHITECTURE_DECISIONS.md به‌روزرسانی شود.
Protocol/Contract مرتبط به‌روزرسانی شود.
implementation تغییر کند.
validation انجام شود.
documentation با Repository sync شود.

هیچ تغییر معماری مهمی نباید فقط در کد باقی بماند.

## 13. به‌روزرسانی مستندات

بعد از تکمیل هر مرحله واقعی:

وضعیت پروژه

به‌روزرسانی:

docs/00_PROJECT_CONTEXT.md

تصمیمات معماری

در صورت نیاز:

docs/03_ARCHITECTURE_DECISIONS.md

Contractها

در صورت تغییر:

docs/protocols/

Backend/Desktop

در صورت تغییر implementation:

docs/backend/
یا
docs/desktop/

Roadmap

در صورت تغییر phase یا milestone:

docs/roadmap/

Validation

در:

docs/history/VALIDATION_LOG.md

تاریخچه

در:

docs/history/CHANGELOG.md

و در نهایت:

MYAGENT_PROJECT_CONTEXT_UPDATED.md

باید همچنان به‌عنوان root entrypoint با وضعیت واقعی پروژه سازگار باشد.

## 14. روش اجرای Batch برای تغییرات مرتبط

برای مجموعه‌ای از gapها یا فایل‌های مرتبط، کار باید به‌صورت **bounded architectural batch** انجام شود، نه به‌صورت تغییرات تصادفی و مستقل.

قواعد Batch:

1. Batch باید یک مرز معماری/دامنه مشخص داشته باشد؛ برای مثال Execution Lifecycle، Workspace، Desktop/WebView یا یک Contract مشخص.
2. قبل از تغییر، همه فایل‌ها، dependencyها، APIها، contractها و تست‌های مستقیم همان batch بررسی شوند.
3. می‌توان چند gap یا حدود 10 تا 20 فایل مرتبط را در یک batch تغییر داد، مشروط بر اینکه همه آن‌ها متعلق به یک architectural slice مشخص باشند.
4. تست‌های مستقیم و regressionهای لازم باید همراه همان batch اضافه یا اصلاح شوند.
5. validation اصلی batch پس از تکمیل مجموعه تغییرات انجام شود؛ در صورت شکست، علت مشخص شود، اصلاحات انجام شود و suite مربوطه دوباره اجرا شود.
6. موفقیت هیچ تست یا validation بدون evidence واقعی پذیرفته نیست.
7. پس از سبز شدن validation، در صورت وجود CI، CI نیز بررسی شود.
8. فقط پس از validation موفق، وضعیت مستندات، validation log، changelog و context به‌روزرسانی شود.
9. batch نباید شامل فایل‌ها یا تغییرات unrelated باشد و نباید صرفاً برای افزایش حجم تغییرات بزرگ شود.
10. اگر batch بیش از حد بزرگ یا از نظر وابستگی مبهم شد، باید به چند batch کوچک‌تر و قابل validation تقسیم شود.
11. در پایان هر batch باید دقیقاً مشخص باشد: scope، فایل‌های تغییرکرده، تست‌های مرتبط، commandهای validation، evidence، commit SHA و وضعیت PASS/FAIL.

ترتیب استاندارد اجرای batch:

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

این روش جایگزین validation مرحله‌ای نیست؛ validation سریع در طول کار در صورت نیاز انجام می‌شود، اما معیار پذیرش نهایی batch باید بر اساس یک validation suite منسجم و evidence واقعی باشد.
