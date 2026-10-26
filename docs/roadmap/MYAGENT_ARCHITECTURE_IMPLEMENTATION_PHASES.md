# قرارداد فازهای اجرایی انطباق با معماری MYAGENT

**وضعیت سند:** برنامه اجرایی پیشنهادی؛ همه فازها تا زمان پذیرش با شواهد واقعی باز هستند.  
**مرجع Repository:** `MiladShzDev/workflow`، شاخه `main`  
**مرجع تصویری:** `myagent_architecture.png` ارائه‌شده در گفت‌وگو  
**اصل اجرای تغییرات:** Repository-first، عدم بازسازی قابلیت موجود، تغییر مستقیم روی `main`، validation محلی و ثبت شواهد.

## 1. هدف و دامنه

این سند قرارداد اجرایی مرحله‌بندی‌شده برای رساندن کد موجود به معماری تصویر است. این سند به معنی ادعای تکمیل بلوک‌های تصویر نیست. ابتدا هر بلوک باید با کد، قرارداد، تست و شواهد جاری تطبیق داده شود؛ سپس فقط شکاف واقعی اجرا شود.

معماری مرجع سطح بالا شامل Desktop UI، WebView Provider UI و Flutter Bridge، FastAPI، Agent Core، Local Agent و Workspace، Native Inference/مدیریت مدل و منابع، Providerهای آنلاین، مدیریت پروژه/تسک، Context/Memory، امنیت، تنظیمات و پایش است. مرزهای canonical موجود در `docs/02_SYSTEM_ARCHITECTURE.md` و `docs/03_ARCHITECTURE_DECISIONS.md` همچنان حاکم‌اند.

## 2. اصول الزام‌آور

1. **ممیزی قبل از پیاده‌سازی:** پیش از هر فاز، کد، مستندات تخصصی، APIها، قراردادها، تست‌ها و سابقه commitهای مرتبط بررسی شوند. قابلیت موجود بازنویسی یا تکثیر نشود؛ به‌جای آن gap و integration واقعی ثبت شود.
2. **نصب کاملاً درون‌برنامه‌ای برای Native Inference:** کاربر نباید هیچ Runtime، موتور استنتاج، کتابخانه بومی، toolchain، package manager، driver اختیاری، سرویس محلی یا برنامه جانبی را دستی نصب یا پیکربندی کند. هر جزء قابل توزیع که از نظر مجوز و پلتفرم مجاز است باید توسط خود MYAGENT دریافت، اعتبارسنجی، نصب، به‌روزرسانی و مدیریت شود.
3. **عدم وابستگی به برنامه جانبی:** مسیر پیش‌فرض و مسیر پذیرفته‌شده Native Inference نباید به Ollama daemon، executable نصب‌شده در PATH، سرویس شخص ثالث محلی، ترمینال، Docker یا برنامه جداگانه‌ای متکی باشد. وجود اتصال فعلی به Ollama باید به‌عنوان شکاف انطباق ثبت شود؛ نباید آن را پیش‌نیاز نهایی کاربر قرار داد. اگر پیاده‌سازی Ollama حفظ شود، تنها در صورتی قابل قبول است که تمام runtime/service لازم را خود برنامه مدیریت و راه‌اندازی کند، بدون نصب یا پیکربندی خارجی و با lifecycle و مجوزهای شفاف؛ در غیر این صورت مسیر باید به backend استنتاج درون‌برنامه‌ای منتقل شود.
4. **شبکه فقط برای دریافت محتوا/سرویس‌های صریح:** دانلود Runtime، مدل، به‌روزرسانی و درخواست اختیاری به Provider آنلاین ممکن است به شبکه نیاز داشته باشد. این مجوز به معنی وابستگی به برنامه جانبی نصب‌شده نیست. Provider آنلاین باید اختیاری و جدا از قابلیت local-first باشد.
5. **عدم ساخت اطلاعات اعتماد جعلی:** کلید عمومی، key ID، URL انتشار، allowlist، digest، امضا، provenance، مجوز و artifact واقعی فقط از فرایند انتشار بررسی‌شده تأمین شوند. در نبود ورودی معتبر، acquisition باید fail-closed بماند.
6. **مرز امنیت اجرای Action:** خروجی مدل یا Provider مستقیماً Workspace یا فایل‌سیستم را تغییر نمی‌دهد. مسیر اجباری همچنان Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace است.
7. **شواهد محلی:** تست‌ها و validation باید واقعاً در محیط توسعه اجرا شوند. گزارش توسعه‌دهنده باید صریحاً user-reported باشد؛ تست اجرا‌نشده PASS نیست.
8. **عدم حذف داده کاربر:** نصب، ارتقا، rollback و پاک‌سازی فقط روی دایرکتوری‌های مدیریت‌شده برنامه عمل کنند؛ حذف داده کاربر یا دستکاری PATH/دایرکتوری سیستمی مجاز نیست.
9. **پشتیبانی پلتفرم مبتنی بر شواهد:** هدفی فقط وقتی supported است که artifact معتبر، ABI/معماری سازگار، مجوزها و تست clean-machine واقعی برای همان هدف وجود داشته باشد.
10. **مستندات در همان batch:** هر تغییر در architecture/contract/protocol باید مستند تخصصی، roadmap، context، changelog و validation log مرتبط را همگام کند.

## 3. ثبت وضعیت موجود؛ مواردی که نباید دوباره ساخته شوند

بر اساس مستندات فعلی Repository در تاریخ 2026-10-25، موارد زیر قبلاً به‌صورت کامل یا جزئی پیاده‌سازی شده‌اند؛ پیش از تغییر مجدد باید آخرین کد و commit بررسی شود:

- Native Inference API، پروفایل سیستم، catalog discovery و پیشنهاد مدل مبتنی بر RAM/storage.
- مسیرهای مدل GGUF و Ollama موجود؛ با این تفاوت که استفاده از Ollama daemon نصب‌شده بیرونی با الزام این سند سازگار نیست و باید حذف یا به اجرای کاملاً مدیریت‌شده داخل برنامه تبدیل شود.
- قرارداد Runtime Manifest v2، loader/trust/signature/replay primitives و dependency-closure resolver.
- installer coordinator شامل بررسی اعتماد، consent متصل به manifest/closure، دانلود محدودشده، بررسی اندازه/digest، استخراج امن، health-check و فعال‌سازی اتمی، همراه با API/UIهای در حال تکمیل.
- مدیریت operation، وضعیت پایدار SQLite، progress/cancellation primitives و بازیابی وضعیت عملیات؛ این موارد به‌تنهایی به معنی resume امن نصب پس از crash نیستند.
- ابزارهای release-side برای بررسی artifact، ساخت draft manifest و امضای manifest با کلید اپراتور.
- storage root و registry برای Runtime مدیریت‌شده، با برخی مسیرهای پلتفرمی و E2E همچنان باز.

موانع شناخته‌شده فعلی از مستندات: `desktop/macos/Runner/runtime-acquisition-config.json` خالی است؛ trust/release inputs واقعی تأمین نشده‌اند؛ تست‌های پس از آخرین اصلاح fixture هنوز نیازمند اجرا هستند؛ نصب پاک تا استنتاج واقعی ثابت نشده؛ پشتیبانی یکسان Windows/macOS/Linux اثبات نشده؛ برخی مسیرها هنوز به Ollama یا executable از قبل قابل دسترس وابسته‌اند. این وضعیت باید با source فعلی دوباره تأیید شود؛ این فهرست جایگزین ممیزی نیست.

## 4. قرارداد مشترک پذیرش فاز

هر فاز باید این خروجی‌ها را داشته باشد:

- [ ] Scope و معیار پذیرش روشن، مبتنی بر بلوک/جریان معماری.
- [ ] فهرست فایل‌ها، کلاس‌ها، endpointها، contractها و تست‌های موجود که استفاده مجدد می‌شوند.
- [ ] Gap list با وضعیت `EXISTS`، `PARTIAL`، `MISSING`، `BLOCKED` یا `NEEDS_EVIDENCE`.
- [ ] تغییرات محدود به یک architectural slice و بدون کد تکراری.
- [ ] تست مستقیم و regressionهای مرتبط.
- [ ] commandهای validation محلی و خروجی واقعی؛ شکست‌ها صریح ثبت شوند.
- [ ] به‌روزرسانی مستندات تخصصی، `docs/00_PROJECT_CONTEXT.md`، `MYAGENT_PROJECT_CONTEXT_UPDATED.md`، `docs/history/CHANGELOG.md` و `docs/history/VALIDATION_LOG.md`.
- [ ] commit کوچک و موضوعی مستقیماً روی `main` و ثبت SHA واقعی.
- [ ] وضعیت نهایی `PASS` فقط با شواهد؛ در غیر این صورت `OPEN`، `BLOCKED` یا `FAIL`.

## 5. فازهای اجرایی

### فاز 0 — ممیزی انطباق معماری و ثبت baseline

**هدف:** اتصال هر بلوک تصویر به کد و شواهد فعلی، بدون تغییر رفتاری غیرضروری.

کارها:
- [ ] خواندن context canonical، product vision، system architecture، ADRها، roadmap، قراردادهای domain و تاریخچه validation.
- [ ] بررسی وضعیت شاخه `main`، commit مبنا و تغییرات موجود؛ حفظ همه تغییرات کاربر.
- [ ] ترسیم ماتریس بلوک تصویر → فایل/کلاس/API/contract/test/commit.
- [ ] برای Native Inference، inventory دقیق قابلیت‌های موجود و وابستگی‌های خارجی فعلی تهیه شود.
- [ ] تناقض‌های مستندات با source مشخص شوند؛ source و validation از مستندات قدیمی مقدم‌اند.
- [ ] مشخص کردن blocked itemهایی که به تأیید مالک انتشار، artifact واقعی یا تصمیم معماری نیاز دارند.

**پذیرش:** تمام بلوک‌های تصویر دارای وضعیت و شواهد یا شکاف مشخص باشند؛ هیچ پیاده‌سازی جدید صرفاً بر اساس فرض انجام نشود.

### فاز 1 — تثبیت قراردادهای معماری و dependency direction

**هدف:** جلوگیری از مرزهای موازی و یکپارچه‌سازی ناسازگار.

کارها:
- [ ] بررسی/به‌روزرسانی System Architecture و ADRها بر اساس gapهای واقعی.
- [ ] تعیین مرزهای رسمی Agent Core، Local Agent، Provider Router، Native Inference, Model Manager, Resource Manager, Project/Task, Context/Memory و UI.
- [ ] تثبیت contractهای status/readiness، runtime acquisition، model lifecycle، provider request lifecycle، task lifecycle و error taxonomy در مستندات تخصصی.
- [ ] تعریف ownership داده و عملیات؛ مشخص شود کدام جزء state را نگه می‌دارد و کدام جزء فقط مشاهده‌گر است.
- [ ] اطمینان از این‌که Providerها Workspace را تغییر نمی‌دهند و multi-provider باعث اجرای تکراری Action نمی‌شود.

**پذیرش:** dependency direction و قراردادهای بین‌کامپوننتی deterministic و قابل تست باشند؛ هیچ contract جدیدی قابلیت موجود را بدون دلیل تکرار نکند.

### فاز 2 — تکمیل Native Inference: dependency inventory و سیاست self-contained

**هدف:** تعریف دقیق تمام اجزایی که باید توسط خود برنامه مدیریت شوند.

کارها:
- [ ] استخراج زنجیره واقعی وابستگی‌های موتور منتخب: executable/library، backendهای CPU/GPU، کتابخانه‌های بومی runtime، tokenizer/format support، ابزارهای لازم هنگام اجرا و نیازمندی‌های سیستم‌عامل.
- [ ] جداسازی build-time toolchain از runtime dependency؛ CMake/Ninja/compiler نباید روی دستگاه کاربر پیش‌نیاز باشند.
- [ ] تصمیم‌گیری مبتنی بر evidence درباره backendهای قابل توزیع و مجوز؛ برای هر OS/CPU architecture/GPU backend ماتریس جداگانه ثبت شود.
- [ ] شناسایی و حذف الزام به executable از PATH، نصب دستی Ollama، سرویس محلی بیرونی، environment variables و تنظیم مسیر دستی از تجربه کاربر.
- [ ] طراحی app-managed private storage، download/cache/version/rollback/garbage-collection policy بدون دست زدن به داده کاربر.
- [ ] مستندسازی offline behavior: اولین دریافت به شبکه نیاز دارد، اما پس از نصب موفق، استنتاج محلی نباید به سرویس جانبی یا شبکه نیاز داشته باشد.

**پذیرش:** dependency bill of materials و ماتریس پلتفرم/مجوز/منبع/نسخه/اندازه/digest/provenance برای تمام بسته‌های لازم تعریف شده باشد؛ هیچ dependency خارجی نامشخص به کاربر واگذار نشود.

### فاز 3 — Native Inference: انتشار مورداعتماد و بسته‌های واقعی

**هدف:** آماده‌سازی artifactهای قابل نصب درون برنامه.

کارها:
- [ ] استفاده از release pipeline و ابزارهای audit/draft/signing موجود؛ آن‌ها را دوباره نساز.
- [ ] تهیه artifactهای واقعی از منبع رسمی و ثبت revision دقیق، build configuration/toolchain، مجوز، provenance و metadata اندازه/digest.
- [ ] تولید و بررسی manifest امضاشده با کلید خصوصی تحت حفاظت release؛ کلید خصوصی هرگز وارد Repository یا برنامه نشود.
- [ ] قراردادن trust root عمومی، key ID، endpoint و allowlist فقط از طریق release configuration بازبینی‌شده.
- [ ] اتصال پیکربندی معتبر به app bundle؛ در صورت فقدان یا خرابی پیکربندی، قابلیت نصب باید fail-closed بماند.
- [ ] بررسی محدودیت‌های حجم دانلود/حافظه coordinator؛ مسیرهای حجیم باید streaming و bounded باشند.
- [ ] آزمون بسته‌ها در محیط پاک برای هر هدف پشتیبانی‌شده.

**پذیرش:** artifact و manifest واقعی و مورد اعتماد برای هر هدف وجود داشته باشد؛ هیچ کلید، URL، digest یا provenance فرضی استفاده نشده باشد. نبود artifact معتبر، blocker است نه مجوز دور زدن trust.

### فاز 4 — Native Inference: نصب/ارتقا/rollback درون‌برنامه‌ای

**هدف:** رساندن زیرساخت installer موجود به lifecycle قابل اتکا و کاربرمحور.

کارها:
- [ ] ممیزی installer coordinator و API/UI فعلی؛ فقط gapها تکمیل شوند.
- [ ] اتصال consent به candidate، manifest معتبر و dependency closure دقیق.
- [ ] دانلود جریانی با محدودیت زمان/حجم، رد redirect و host نامجاز، digest/size verification و پاک‌سازی فایل ناقص.
- [ ] preflight فضای دیسک و منابع؛ بررسی safe extraction، entrypoint، مجوز اجرا و health-check برای همان OS.
- [ ] stage کردن نسخه immutable، فعال‌سازی اتمی، rollback به نسخه سالم و پاک‌سازی فقط نسخه‌های غیرفعال مدیریت‌شده.
- [ ] تکمیل progress/cancel/retry و وضعیت پایدار عملیات؛ لغو و فعال‌سازی باید race-safe باشند.
- [ ] تعیین رفتار قطعی پس از crash/restart؛ نصب نیمه‌تمام نباید خودکار و بدون revalidation ادامه یابد.
- [ ] فراهم کردن نصب و راه‌اندازی Runtime بدون PATH، shell، ابزار build یا برنامه جانبی.

**پذیرش:** نصب/لغو/شکست/ارتقا/rollback با تست‌های failure-injection و فایل‌های واقعی اثبات شود؛ نسخه فعال پس از شکست دست‌نخورده بماند.

### فاز 5 — تشخیص سیستم و Resource Manager

**هدف:** پیشنهاد Runtime/model با داده‌های قابل اتکا.

کارها:
- [ ] ممیزی SystemProfiler موجود و تست‌های آن؛ از بازنویسی مسیرهای معتبر خودداری شود.
- [ ] شناسایی OS، version، CPU architecture/features، RAM کل/آزاد، فضای app-managed storage و قابلیت‌های واقعی backend.
- [ ] GPU/VRAM فقط وقتی گزارش شود که منبع معتبر و قابل تست وجود دارد؛ unknown را به تخمین قطعی تبدیل نکن.
- [ ] تفکیک measured/estimated/unknown در API و UI.
- [ ] انتخاب Runtime بر اساس compatibility matrix واقعی، نه صرفاً نام GPU/OS.
- [ ] Resource preflight قبل از دانلود و بارگذاری مدل؛ reserve حافظه و دیسک و handling شرایط کمبود.
- [ ] تست host profile در محیط‌های mock شده deterministic و روی هر OS هدف.

**پذیرش:** توصیه‌ها دلیل، سطح اطمینان و محدودیت را نمایش دهند؛ هیچ هدفی بدون artifact و تست سازگار پیشنهاد نشود.

### فاز 6 — Model Manager و چرخه عمر مدل

**هدف:** دریافت، اعتبارسنجی، نگهداری، انتخاب و حذف امن مدل.

کارها:
- [ ] ممیزی catalog و model discovery فعلی؛ منطق موجود حفظ و فقط gapهای لازم اضافه شود.
- [ ] تعریف مدل قابل نصب: منبع، revision immutable، مجوز، فرمت، digest/اندازه مورد انتظار، context limits و سازگاری Runtime.
- [ ] مدل‌های user-supplied و نتایج catalog ناشناخته را trusted فرض نکن.
- [ ] دانلود درون‌برنامه‌ای با consent، progress، cancellation، resume امن، فضای کافی و بررسی digest/size.
- [ ] نگهداری در model store مدیریت‌شده، inventory پایدار، حذف/پاک‌سازی کنترل‌شده و بازیابی پس از restart.
- [ ] انتخاب مدل بر اساس حافظه، فضای دیسک، context length، فرمت و قابلیت واقعی backend؛ تخمین‌ها برچسب داشته باشند.
- [ ] پس از دریافت، verify و load/smoke test واقعی اجرا شود؛ دانلود موفق مساوی قابلیت استنتاج نیست.

**پذیرش:** مدل ناسازگار/خراب/ناقص قابل فعال‌سازی نباشد؛ انتخاب مدل تا اولین generation واقعی در محیط پاک اثبات شود.

### فاز 7 — Native Inference end-to-end و Chat handoff

**هدف:** از اجرای اولیه برنامه تا اولین پاسخ، بدون وابستگی جانبی.

جریان اجباری:
`first launch → system profile → engine recommendation → consent → app-managed runtime acquisition → verify/install/health-check → model recommendation → model acquisition/verification → model load smoke test → chat prompt → real local response`

کارها:
- [ ] تکمیل readiness contract بر اساس قابلیت‌های واقعی؛ حذف وضعیت‌های hardcoded که آمادگی واقعی را مخفی می‌کنند.
- [ ] یکپارچه‌سازی Native Inference با مسیر اصلی Chat و Provider Router بدون مسیر موازی و ناسازگار.
- [ ] مدیریت progress، cancellation، timeout، error/retry و عملیات تکراری.
- [ ] اطمینان از حفظ مدل/Runtime انتخابی پس از restart و مدیریت نسخه‌های فعال.
- [ ] اثبات اجرای GGUF یا backend نهایی بدون Ollama daemon/executable بیرونی یا برنامه جانبی نصب‌شده.
- [ ] ثبت latency، خطای بارگذاری، حافظه مصرفی و نتیجه smoke generation بدون افشای prompt/secret در log.
- [ ] تعریف fallback واضح: خطای local inference نباید بی‌اطلاع کاربر به Provider آنلاین ارسال شود.

**پذیرش:** clean-machine E2E به اولین پاسخ واقعی در هر هدف پشتیبانی‌شده برسد؛ در حالت local-only شبکه/سرویس جانبی پس از دریافت لازم نباشد.

### فاز 8 — Provider Router و سرویس‌های آنلاین

**هدف:** انطباق Providerهای معماری با مرز امنیتی و lifecycle یکسان.

کارها:
- [ ] ممیزی Provider Contract و Router موجود؛ از ایجاد Router موازی خودداری شود.
- [ ] تطبیق Providerهای آنلاین نشان‌داده‌شده در تصویر با implementation و مستندات واقعی؛ وجود نام سرویس در UI به معنی اتصال معتبر نیست.
- [ ] مدیریت امن API keys در storage امن سیستم‌عامل و UI؛ هرگز در source/log/Workspace غیرمجاز ذخیره نشوند.
- [ ] timeout، retry budget، cancellation، rate limits، provider health و خطاهای قابل مشاهده.
- [ ] جداسازی سیاست local-only از online-enabled؛ ارسال prompt به سرویس آنلاین باید روشن و قابل کنترل باشد.
- [ ] تضمین عدم اجرای تکراری Action در Multi-Provider و حفظ canonical Action boundary.

**پذیرش:** قرارداد هر Provider و failure behavior تست شود؛ Native Inference بدون Provider آنلاین کار کند.

### فاز 9 — Agent Core، Local Agent و Action Protocol

**هدف:** اطمینان از تطبیق جریان تصمیم‌گیری و اجرای Action با معماری رسمی.

کارها:
- [ ] ممیزی Task Intake, Classification, Planning, Provider Routing, Multi-Provider Execution, Response Parsing, Action Extraction و Decision/Aggregation.
- [ ] تطبیق Local Agent، ActionPlanner، ActionProtocol، ActionValidator، ActionExecutor، ActionRegistry و FileSystemManager با کد واقعی.
- [ ] حفظ RequestWorker lifecycle برای concurrency/cancellation/timeout و جلوگیری از duplicate/orphan task.
- [ ] تست خروجی نامعتبر یا مخرب Provider، path traversal، symlink escape، دسترسی خارج Workspace و عملیات destructive.
- [ ] اطمینان از این‌که مدل محلی و آنلاین هر دو از یک execution boundary استفاده می‌کنند.

**پذیرش:** هیچ خروجی مدل مستقیماً اجرا یا Workspace را تغییر ندهد؛ مسیرهای مجاز/غیرمجاز و lifecycle با تست اثبات شوند.

### فاز 10 — Project & Task Management

**هدف:** پوشش چرخه عمر پروژه و کارهای چندمرحله‌ای مطابق تصویر.

کارها:
- [ ] ممیزی مدل‌های domain، persistence، API و UI موجود قبل از افزودن entity جدید.
- [ ] تعریف وضعیت‌های task، dependency، retry/cancel، نتیجه، خطا و recovery.
- [ ] پیوند Task به Context و Agent Core با شناسه‌های پایدار و ownership روشن.
- [ ] جلوگیری از taskهای orphan، اجرای تکراری و ناسازگاری وضعیت بین UI/backend.
- [ ] ارائه UI برای مشاهده، توقف و بازیابی وضعیت بدون دور زدن executor.

**پذیرش:** lifecycle و state transitions مستند و تست شوند؛ داده task پس از restart به‌صورت سازگار بازیابی شود.

### فاز 11 — Context و Memory

**هدف:** تکمیل context assembly و حافظه با کنترل دسترسی و حریم خصوصی.

کارها:
- [ ] ممیزی context/history/memory فعلی و جلوگیری از ساخت سیستم حافظه موازی.
- [ ] تعریف scope حافظه (مکالمه/پروژه/کاربر)، retention، حذف، provenance و policy بازیابی.
- [ ] محدودسازی اندازه context، مدیریت token budget و جلوگیری از درج داده نامرتبط/غیرمجاز.
- [ ] جداسازی داده‌های کاربر از telemetry و log؛ secrets نباید وارد حافظه یا promptهای غیرمجاز شوند.
- [ ] تست retrieval، حذف، isolation بین پروژه‌ها و رفتار در نبود داده.

**پذیرش:** داده بازیابی‌شده قابل ردیابی به منبع باشد؛ scope، retention و حذف قابل آزمون باشند.

### فاز 12 — Flutter Desktop، WebView Bridge و UI یکپارچه

**هدف:** اتصال یکپارچه صفحات معماری به API و lifecycle backend.

کارها:
- [ ] ممیزی Chat UI، Native Inference/Model Manager، Project & Task UI، Settings و Monitoring؛ صفحات موجود بازنویسی نشوند.
- [ ] بررسی Flutter Bridge و WebView Provider UI، قرارداد پیام، origin validation و lifecycle.
- [ ] یکپارچه‌سازی وضعیت setup، model/runtime operations، خطا، progress و cancellation.
- [ ] دسترس‌پذیری، loading/empty/error states، localization و حفظ state در navigation/restart.
- [ ] تست service/widget/bridge و تحلیل static برای پلتفرم‌های پشتیبانی‌شده.

**پذیرش:** UI از contractهای canonical استفاده کند؛ پیام نامعتبر WebView/Bridge رد شود؛ مسیرهای خطا قابل فهم باشند.

### فاز 13 — Security، observability و reliability

**هدف:** امنیت و پایش سرتاسری، نه صرفاً log کردن خطا.

کارها:
- [ ] threat-model جریان دانلود Runtime/model، archive extraction، secrets، provider output، WebView bridge و Workspace.
- [ ] ثبت operation IDs، مرحله، مدت، نتیجه و error code بدون secret یا محتوای خصوصی غیرضروری.
- [ ] تست network loss، timeout، disk full، cancellation race، process restart، corrupt artifact، invalid signature/replay و health-check failure.
- [ ] تست permission/storage isolation و جلوگیری از path traversal و symlink escape.
- [ ] تعریف telemetry opt-in/حداقلی و عدم ارسال داده محلی بدون سیاست روشن.
- [ ] افزودن تشخیص health/readiness برای UI و پشتیبانی کاربر.

**پذیرش:** failure modeها مستند و قابل بازتولید باشند؛ حالت fail-closed و عدم تخریب داده حفظ شود.

### فاز 14 — انطباق نهایی و release acceptance

**هدف:** پذیرش کل معماری تصویر با شواهد end-to-end.

کارها:
- [ ] اجرای test suites محلی مرتبط و ثبت دقیق command/output؛ رفع regressionهای قبلی به‌جای نادیده‌گرفتن آن‌ها.
- [ ] اجرای clean install و smoke/E2E برای هر OS/architecture/backend/model format اعلام‌شده.
- [ ] اجرای سناریوهای upgrade، rollback، restart، offline inference، low disk/RAM، cancellation و provider outage.
- [ ] مقایسه نهایی تمام بلوک‌های تصویر با ماتریس فاز 0.
- [ ] sync کردن architecture/ADR/protocol/domain docs، context، roadmap، changelog و validation log.
- [ ] فقط capabilityهای اثبات‌شده به‌عنوان supported/complete علامت بخورند؛ بقیه OPEN/BLOCKED بمانند.

**پذیرش:** همه بلوک‌های لازم تصویر یا شواهد پذیرش داشته باشند یا به‌طور شفاف به‌عنوان gap/محدودیت ثبت شوند. هیچ ادعای E2E یا platform support بدون اجرای واقعی پذیرفته نیست.

## 6. ترتیب و وابستگی فازها

فاز 0 پیش‌نیاز همه فازهاست. فاز 1 قراردادهای مشترک را تثبیت می‌کند. فازهای 2 تا 7 مسیر بحرانی Native Inference هستند و باید به‌ترتیب dependency inventory → trust/artifacts → installer → profiling → model lifecycle → first response تکمیل شوند؛ کارهای فاز 5 و 6 می‌توانند با مرزبندی روشن موازی شوند، اما پذیرش فاز 7 به هر دو وابسته است. فازهای 8 تا 13 با ممیزی مستقل می‌توانند به‌صورت bounded batches پیش بروند. فاز 14 آخرین gate پذیرش است.

## 7. موارد مسدودکننده و ممنوعیت دور زدن

- trust configuration خالی یا نامعتبر → acquisition غیرفعال بماند.
- artifact، digest، provenance یا مجوز تأییدنشده → نصب/پذیرش انجام نشود.
- نیاز به نصب Ollama یا Runtime از بیرون برنامه → فاز Native Inference پذیرفته نشود.
- نیاز به terminal/toolchain/package manager برای کاربر نهایی → فاز Native Inference پذیرفته نشود.
- پلتفرم بدون artifact و تست واقعی → supported اعلام نشود.
- failure در validation → وضعیت FAIL/OPEN و اقدام اصلاحی ثبت شود؛ به‌جای آن تست یا قاعده امنیتی حذف نشود.
- نبود امکان اجرای validation محلی → limitation گزارش شود و PASS ادعا نشود.

## 8. اسناد مرتبط

- `docs/02_SYSTEM_ARCHITECTURE.md`
- `docs/03_ARCHITECTURE_DECISIONS.md`
- `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`
- `docs/protocols/APP_MANAGED_DEPENDENCY_SETUP.md`
- `docs/protocols/RUNTIME_DEPENDENCY_LIFECYCLE.md`
- `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`
- `docs/protocols/LOCAL_GGUF_INFERENCE.md`
- `docs/history/VALIDATION_LOG.md`

این سند نقشه اجرایی است؛ وضعیت واقعی هر قابلیت فقط از source و validation جاری تعیین می‌شود.
