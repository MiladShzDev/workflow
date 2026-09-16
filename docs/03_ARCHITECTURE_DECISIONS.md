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

Malformed/unauthorized actions و نبود Provider موفق نباید به execution ناامن یا مبهم منجر شوند.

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

## ADR-011 — Immutable Execution Evidence vs Editable History Metadata
**Status:** Accepted

**Context:**
Task History نیازمند قابلیت‌های کاربرمحور مانند rename، annotation، archive و حذف از نمای History است؛ در حالی که RequestState/RequestStore حاوی execution record و lifecycle evidence هستند و نباید توسط UI history management دستکاری یا حذف شوند.

**Decision:**
Execution Record در `RequestStore` و lifecycle state در `RequestStateManager` immutable نسبت به History Management باقی می‌مانند. Metadata قابل‌ویرایش در `HistoryMetadataStore` و storage مستقل نگهداری می‌شود. History API فقط metadata را تغییر می‌دهد؛ عملیات Remove از History یک deletion tombstone روی metadata ثبت می‌کند و execution evidence را حذف نمی‌کند.

**Consequences:**
- rename و annotation هیچ بخشی از execution evidence را تغییر نمی‌دهند.
- archive فقط visibility در History را تغییر می‌دهد.
- remove از History باعث حذف audit/execution record نمی‌شود.
- Task Detail همچنان با `request_id` و execution record اصلی قابل بازیابی است.
- metadata failure یا corruption نباید به‌عنوان execution success تفسیر شود.

## ADR-012 — Bounded Local Process Execution Boundary
**Status:** Accepted

**Context:**
Computer Use در MYAGENT باید بتواند ابزارهای توسعه محلی مانند Flutter/Dart را اجرا کند، اما اجرای process یک trust boundary متفاوت از Actionهای filesystem است. اجرای synchronous یک process از داخل event loop نیز می‌تواند cancellation و timeout مربوط به RequestWorker را مسدود کند.

**Decision:**
Local process execution از طریق `ProcessManager` و `process` Action انجام می‌شود و مستقیماً shell آزاد در اختیار مدل قرار نمی‌گیرد. Executableها در ActionValidator و ProcessAction allowlist می‌شوند، arguments به‌صورت argv و با `shell=False` اجرا می‌شوند، working directory به Workspace محدود است و concurrency، timeout، خروجی، process-group termination و cancellation bounded هستند. `ExecutionEngine` اجرای synchronous `Orchestrator.execute()` را برای این boundary به worker thread منتقل می‌کند و cancellation را هم‌زمان به `ProcessManager` و `ProviderBridge` propagates می‌کند.

Cancellation قبل از ثبت process نیز به‌عنوان request-level cancellation نگهداری می‌شود تا race بین cancel و process registration نتواند process ناخواسته ایجاد کند.

**Consequences:**
- event loop در زمان اجرای processهای محلی آزاد می‌ماند و RequestWorker می‌تواند cancellation/timeout را اعمال کند.
- processهای محلی قابل‌مشاهده، bounded و قابل terminate هستند و orphan شدن process group کنترل می‌شود.
- provider cancellation و local process cancellation یک lifecycle مشترک در ExecutionEngine دارند.
- `flutter` و `dart` در این مرحله ابزارهای مجاز هستند؛ IDE/UI automation همچنان نیازمند لایه‌های بعدی Process/IDE integration است.
