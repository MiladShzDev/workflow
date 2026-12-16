# Multi-Provider Contract

## Execution
`MultiProviderExecutor` providerها را deduplicate و bounded fan-out می‌کند، resultها را جمع می‌کند و action اجرا نمی‌کند.

### Input Boundary
`MultiProviderExecutor` باید ورودی execution را قبل از هرگونه fan-out به‌صورت fail-closed اعتبارسنجی کند:
- `providers` باید list باشد.
- هر provider باید string غیرخالی باشد.
- providerهای خالی/whitespace-only یا non-string نباید به Bridge برسند.
- `prompt` باید string باشد.
- `request_id` باید string غیرخالی باشد.
- ورودی نامعتبر باید failure deterministic برگرداند و هیچ provider call ایجاد نکند.

### Provider Result Boundary
هر result موفقی که از Bridge برمی‌گردد باید قرارداد identity کامل execution را حفظ کند:
- `provider` باید string غیرخالی و دقیقاً برابر provider مورد درخواست باشد.
- `request_id` باید string غیرخالی و دقیقاً برابر `request_id` همان execution باشد.
- `success` باید Boolean واقعی باشد.
- `result` باید string باشد.
- `actions` باید list باشد.

provider identity mismatch، حتی whitespace mismatch، به failure همان candidate تبدیل می‌شود. request identity mismatch یا missing request identity نیز باید fail-closed رد شود و به failure همان candidate تبدیل گردد. Executor نباید `provider` یا `request_id` برگشتی را با مقادیر محلی overwrite کند تا mismatch پنهان شود.

## Single-Provider Execution Boundary
`ExecutionEngine` در مسیر single-provider نیز قبل از تبدیل result به executable actions باید Bridge result را fail-closed اعتبارسنجی کند:
- result باید object معتبر باشد.
- `provider` باید string غیرخالی و دقیقاً برابر provider مورد درخواست باشد.
- `request_id` باید string باشد و دقیقاً برابر `request_id` ورودی همان execution باشد.
- `success` باید Boolean واقعی باشد.
- `result` باید string باشد.
- `actions` باید list باشد.
- malformed result، provider identity mismatch یا request identity mismatch نباید به ActionProtocol یا Orchestrator برسد.

## Aggregation Contract v1
DecisionAggregator:
- `execution` باید object معتبر باشد.
- `execution.request_id` باید string غیرخالی باشد.
- اگر `execution.providers` ارائه شود، باید list معتبر، بدون duplicate و متشکل از providerهای غیرخالی باشد.
- اگر `execution.providers` ارائه شود، مجموعه providerهای موجود در `results` باید دقیقاً با آن منطبق باشد؛ mismatch fail-closed است.
- envelopeهای legacy که `providers` ندارند برای backward compatibility قابل aggregation هستند.
- هر result باید `request_id` داشته باشد و دقیقاً با `execution.request_id` برابر باشد.
- هر provider باید در یک aggregation فقط یک result داشته باشد؛ duplicate provider result fail-closed است تا support جعلی وارد رأی‌گیری نشود.
- successful/failed provider counts را ثبت می‌کند.
- `consensus` و `no_consensus` را explicit می‌کند.
- `partial_failure` را explicit می‌کند.
- `candidate_results` و selection metadata تولید می‌کند.
- strategy: `majority_executable_plan_then_input_order`.
- executable plan بر اساس نتیجه canonical و action list canonical تعیین می‌شود؛ ترتیب keyهای JSON در actionها روی consensus اثر ندارد.
- اگر چند provider نتیجه متنی مشابه ولی actionهای متفاوت ارائه کنند، executable action consensus وجود ندارد و aggregation باید fail-closed شود تا action یک provider صرفاً به دلیل شباهت متن انتخاب نشود.
- tie را deterministic و input-order based حل می‌کند؛ این tie برای پاسخ‌های بدون action قابل قبول است، اما tie یا عدم consensus میان executable action planها مجاز نیست.
- در نبود Provider موفق fail-closed است.
- malformed result shape، provider identity نامعتبر یا request identity mismatch را fail-closed رد می‌کند.

## Executable Action Consensus
در صورت وجود executable action plan، selection فقط زمانی معتبر است که action plan انتخاب‌شده دارای consensus معتبر باشد. متن مشابه با actionهای متفاوت نباید به‌تنهایی باعث انتخاب executable work شود. actionهای سایر Providerها merge نمی‌شوند.

## Partial Action Execution
`ExecutionEngine` و `Orchestrator` اجرای چند Action را به‌صورت ordered و stop-on-first-failure انجام می‌دهند:
- `execution.actions` فقط شامل Actionهایی است که واقعاً تا نقطه failure اجرا و برای آن‌ها result دریافت شده است.
- ترتیب `execution.actions` باید ترتیب واقعی execution را حفظ کند.
- اگر یک Action موفق و Action بعدی شکست بخورد، execution باید `success=false` و task status=`failed` داشته باشد، در حالی که result موفق قبلی همچنان در `execution.actions` و task action history حفظ می‌شود.
- Actionهای بعد از اولین failure نباید در `execution.actions` ظاهر شوند و نباید به‌عنوان executed گزارش شوند.
- این قرارداد به معنی rollback یا exactly-once نیست؛ mutationهای موفق قبلی rollback نمی‌شوند مگر Action/Workspace contract مشخصاً چنین قابلیتی داشته باشد.
- retry/replay policy برای partial execution در این قرارداد تعریف نشده و نباید بدون contract مستقل اضافه شود.

### Partial Action Execution Persistence
لایه `RequestStateManager` / `RequestStore` باید execution response مربوط به partial execution را بدون حذف یا خلاصه‌سازی destructive persist کند:
- اگر sequence شامل Action موفق، سپس Action شکست‌خورده و سپس Actionهای اجرا‌نشده باشد، request status باید `failed` باقی بماند.
- `response.actions` باید فقط Actionهای واقعاً اجراشده را با همان ترتیب و success/failure result حفظ کند.
- metadata مرتبط با execution progress، در صورت وجود، باید بدون تغییر معنایی persist شود.
- reload یک `RequestStateManager` از همان `RequestStore` نباید distinction بین Actionهای موفق اجراشده، Action شکست‌خورده و Actionهای اجرا‌نشده را از بین ببرد.
- این persistence contract rollback، retry/replay یا exactly-once semantics اضافه نمی‌کند.

## Execution Boundary
فقط winner وارد downstream Action execution می‌شود؛ actionهای سایر Providerها merge نمی‌شوند. برای executable work، winner باید executable action consensus معتبر داشته باشد.

## Request Recovery After Process Restart
RequestState persistence باید recovery را fail-closed تعریف کند:
- requestهای `queued` و `running` که هنگام ایجاد مجدد `RequestStateManager` در storage باقی مانده‌اند، orphaned/interrupted در نظر گرفته می‌شوند.
- این requestها قابل resume تلقی نمی‌شوند؛ زیرا contract فعلی persistence، execution intent/progress قابل resume، retry یا exactly-once را ذخیره و تضمین نمی‌کند.
- هر request orphaned باید به `failed` transition شود.
- response recovery باید شامل `success=false`، `status=failed` و reason ثابت `Execution interrupted by process restart` باشد.
- requestهای terminal (`completed`، `failed`، `cancelled`) نباید در recovery تغییر کنند.
- recovery باید idempotent باشد؛ اجرای مجدد recovery نباید request terminal را دوباره تغییر دهد.
- `created` request که هنوز وارد queue نشده است orphaned execution محسوب نمی‌شود و نباید صرفاً به دلیل restart تغییر کند.

این policy عمداً resume، retry، rollback و exactly-once را ادعا نمی‌کند.

## Lifecycle Contract
- `max_concurrency >= 1` اجباری است و fan-out از این سقف عبور نمی‌کند.
- `provider_timeout` اختیاری است و در صورت وجود باید `> 0` باشد.
- timeout فقط روی اجرای واقعی candidate/provider اعمال می‌شود؛ انتظار برای semaphore خارج از محدوده timeout است تا provider منتظر بتواند پس از آزاد شدن ظرفیت اجرا و timeout مستقل خود را دریافت کند.
- timeout یک candidate را به failure همان candidate تبدیل می‌کند و سایر candidateها را cancel نمی‌کند.
- `CancelledError` نباید به failure عادی تبدیل یا swallow شود؛ cancellation باید به caller propagate شود.
- در cancellation خارجی، تمام provider taskهای ایجادشده cancel و await می‌شوند تا orphan task باقی نماند.
- semaphore باید پس از timeout/cancellation آزاد شود و provider task نباید بعد از terminal شدن executor ادامه پیدا کند.

## Reliability
Concurrency bounded، cancellation-safe و timeout-aware باید باشد. اجرای duplicate یا orphan task مجاز نیست.
