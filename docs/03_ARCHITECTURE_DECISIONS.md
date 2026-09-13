# MYAGENT — Architecture Decision Records

این فایل مرجع تصمیمات معماری الزام‌آور است. تصمیمات جدید باید با وضعیت واقعی Repository و contractها سازگار باشند.

## ADR-001 — Provider بدون Workspace Mutation
**Status:** Accepted

Provider فقط reasoning/generation/planning انجام می‌دهد و مستقیماً filesystem/workspace را تغییر نمی‌دهد.

**Rationale:** کاهش trust boundary، کنترل امنیت و auditability.

## ADR-002 — Canonical Action Pipeline
**Status:** Accepted

تمام mutationها از مسیر `Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor` عبور می‌کنند.

**Rationale:** raw model output قابل اعتماد نیست و باید canonicalize و validate شود.

## ADR-003 — ActionExecutor Execution Boundary
**Status:** Accepted

ActionExecutor مرز نهایی اجرای Action است و ActionRegistry منبع Actionهای مجاز است.

## ADR-004 — Multi-Provider Selection Before Execution
**Status:** Accepted

Providerها می‌توانند parallel و bounded اجرا شوند، اما Actionهای آن‌ها merge نمی‌شوند؛ فقط winner پس از Decision/Aggregation وارد execution می‌شود.

## ADR-005 — Deterministic Aggregation
**Status:** Accepted

Selection بر اساس `majority_support_then_input_order` است. Tie بر اساس input order حل می‌شود.

## ADR-006 — RequestWorker Lifecycle Ownership
**Status:** Accepted

RequestWorker کنترل concurrency، cancellation و timeout execution را بر عهده دارد و terminal lifecycle باید consistent باقی بماند. تعداد taskهای queued/running نیز باید bounded باشد؛ این سقف با `max_pending_requests` و تنظیم `MYAGENT_MAX_PENDING_REQUESTS` اعمال می‌شود.

**Rationale:** محدود کردن execution concurrency به‌تنهایی از رشد نامحدود backlog و مصرف منابع حافظه جلوگیری نمی‌کند.

## ADR-007 — Fail-Closed at Execution Boundaries
**Status:** Accepted

Malformed/unauthorized actions و نبود Provider موفق نباید به execution ناامن یا مبهم منجر شود.

## ADR-008 — Documentation as Architecture
**Status:** Accepted

Architecture، contracts، current phase، validation و history از هم تفکیک می‌شوند. Changelog فقط history است و مرجع تصمیم‌گیری نیست.

## ADR-009 — Orchestrator Result Boundary
**Status:** Accepted

`ExecutionEngine` باید خروجی `Orchestrator.execute()` را قبل از مصرف یا انتشار event به‌عنوان یک runtime contract مستقل validate کند. خروجی باید collection معتبر از execution results باشد؛ exception، collection نامعتبر، count mismatch یا malformed result باید fail-closed شود و task را به وضعیت `failed` ببرد.

**Rationale:** `ActionExecutor` قرارداد خروجی Action را enforce می‌کند، اما `Orchestrator` یک integration boundary بالاتر است. بنابراین ExecutionEngine نباید به type hint یا رفتار فعلی Orchestrator اعتماد کند. Validation پیش از per-action event publication مانع از گزارش execution جزئی یا ناسازگار و حفظ lifecycle مبهم می‌شود.

**Consequences:**
- exception از Orchestrator به failure terminal تبدیل می‌شود.
- نتیجه غیر-list، count mismatch و malformed execution result بدون اجرای/انتشار event جزئی رد می‌شوند.
- رفتار معتبر قبلی حفظ می‌شود.

## ADR-010 — Explicit Action Identity Across Orchestrator Boundary
**Status:** Accepted

`Orchestrator.execute()` باید identity مربوط به `ActionRequest` اجراشده را همراه با `ActionResult` برگرداند. خروجی canonical این boundary، `ActionExecutionResult(request, result)` است.

**Context:**
`ActionPlanner` برای execution ordering، Actionها را بر اساس priority مرتب می‌کند. بنابراین ترتیب خروجی Orchestrator الزاماً با ترتیب Actionهای ورودی یکسان نیست. در fail-fast نیز collection می‌تواند کوتاه‌تر از ورودی باشد.

**Decision:**
ExecutionEngine نباید با positional correlation مانند `zip(input_actions, results)` هویت Action را حدس بزند. Orchestrator باید هر نتیجه را با همان `ActionRequest` واقعی pair کند و ExecutionEngine نیز همین identity صریح را مصرف و validate کند.

**Consequences:**
- planner reordering دیگر باعث attribution اشتباه نمی‌شود.
- file-change tracking و action events بر اساس Action واقعاً اجراشده ثبت می‌شوند.
- fail-fast semantics بدون از دست رفتن identity حفظ می‌شود.
- قرارداد داخلی Orchestrator از positional coupling مستقل می‌شود.

## ADR Process
هر ADR باید شامل Context، Decision، Consequences و Status باشد. تغییر تصمیم پذیرفته‌شده باید ADR جدید یا superseding record داشته باشد؛ تاریخچه قبلی حذف نمی‌شود.
