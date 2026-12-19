

### 29.11 Installed entrypoint compatibility (2026-12-19; validation pending)

The installer publishes a small root-level `main.py` shim that delegates to `ComfyUI/main.py`. This is required by the existing ComfyUI process launch-plan contract, which launches the root-level `main.py` using the registered `venv/bin/python`. A focused installer regression creates a digest-valid fixture bundle, stubs the venv/pip commands, checks the resulting directory layout and compiles the generated shim. The regression has not yet been executed locally. This filesystem integration does not automatically register a production video Driver, prove process-host composition or qualify runtime behavior.
# قرارداد و برنامه اجرایی نصب آفلاین ComfyUI در Bundled Inference Engines

**Contract ID:** `myagent.comfyui-bundled-runtime-installation.v1`  
**Status:** APPROVED FOR IMPLEMENTATION — CUI-1 audit recorded; dependency closure and runtime target integration blocked
**Target UI:** Local AI Setup → System & Inference Engines → Bundled Inference Engines  
**Implementation branch:** `main`  
**Current baseline:** `1ec3524cd9900b480585a6ca90a2529df0f53b0d`  
**Related decisions:** ADR-147 (user-owned ComfyUI environment, models and workflows)  
**Related contracts:** Runtime Package Installation, Runtime Registry, Runtime Install Consent API, Diffusers Offline Release Bundle, ComfyUI Managed Workflow and Node

## 1. هدف و دامنه

این قرارداد تکمیل قابلیت نصب ComfyUI به‌عنوان یک **Bundled Inference Engine قابل مدیریت توسط MYAGENT** را تعریف می‌کند. کاربر باید بتواند از کارت ComfyUI در صفحه Local AI Setup، بسته انتشار معتبر را دریافت کند و سپس نصب Runtime را بدون دسترسی شبکه و صرفاً از روی بسته محلی انجام دهد.

این قابلیت باید از نظر تجربه کاربری با مسیر نصب موتورهای Bundled موجود هم‌تراز باشد؛ اما نباید فرض کند سازوکار داخلی Diffusers یا stable-diffusion.cpp بدون بررسی برای ComfyUI مناسب است.

این قرارداد فقط درباره Runtime اصلی ComfyUI و وابستگی‌های اجرایی لازم برای اجرای آن است. وزن‌های مدل، workflowهای کاربر، Custom Nodeها و وابستگی‌های اختصاصی آن‌ها جزو بسته پایه نیستند، مگر آنکه یک قابلیت جداگانه و صریحاً اختیاری تعریف و تصویب شود.

## 2. مرزبندی معماری و تصمیم‌های الزام‌آور

1. **یکپارچگی با Managed Runtime:** ComfyUI باید از همان مرزهای معتبر Candidate، Consent، Installer، Registry و عملیات نصب موجود استفاده کند؛ پیاده‌سازی یک Registry یا نصب‌کننده موازی مجاز نیست.
2. **بسته آفلاین واقعی:** پس از دریافت کامل بسته، مرحله نصب نباید به PyPI، GitHub، Hugging Face یا هیچ منبع شبکه‌ای متکی باشد. نصب باید از inventory و artifactهای داخل بسته محلی انجام شود.
3. **منبع ثابت و قابل ممیزی:** نسخه ComfyUI، commit منبع، نسخه Python/ABI، target سیستم‌عامل/معماری و تمام وابستگی‌ها باید pin شوند. دریافت Source فعلی با inventory و SHA-256 موجود حفظ می‌شود، اما به‌تنهایی بسته آفلاین یا اثبات provenance انتشار محسوب نمی‌شود.
4. **صحت artifact:** اندازه و SHA-256 تمام اعضا، fingerprint مانیفست و در صورت وجود امضای انتشار باید پیش از نصب بررسی شوند. SHA-256 خوداظهاری‌شده بدون ریشه اعتماد مستقل، اصالت ناشر را اثبات نمی‌کند.
5. **نصب امن و اتمیک:** استخراج در staging خصوصی، جلوگیری از path traversal و symlink escape، محدودیت اندازه/تعداد فایل، کنترل cancellation و انتشار اتمیک در Registry الزامی است. شکست نباید Runtime ناقص یا فعال‌شده باقی بگذارد.
6. **Fail-closed:** نبود bundle معتبر، manifest/کلید اعتماد، wheelhouse کامل، target سازگار یا capability لازم باید Install را غیرقابل تأیید کند؛ fallback به نصب آنلاین، pip resolver یا اجرای shell آزاد ممنوع است.
7. **عدم اجرای کد هنگام دریافت:** Source و archive هنگام دانلود فقط داده غیرقابل اعتمادند. هیچ کد دانلودشده‌ای در مرحله acquisition اجرا نمی‌شود.
8. **تفکیک Runtime از مدل:** نصب موفق ComfyUI به معنی وجود مدل، workflow، Custom Node، readiness یا موفقیت تولید تصویر/ویدیو نیست. این وضعیت‌ها باید مستقل نمایش داده شوند.
9. **حفظ ADR-147:** MYAGENT نباید نصب پایه را به فهرست مدل‌ها، workflow templateها یا Custom Nodeهای تحت مالکیت برنامه محدود کند. مدل‌ها و workflowها همچنان تحت مالکیت و انتخاب کاربر باقی می‌مانند. Trusted Local و disclosure اجرای Custom Nodeهای ثالث طبق ADR-147 مستقل و اجباری است.
10. **عدم ادعای sandbox:** Runtime نصب‌شده و Custom Nodeهای کاربر نباید ایزوله یا sandboxشده معرفی شوند، مگر آنکه یک مرز امنیتی مستقل واقعاً پیاده‌سازی و اعتبارسنجی شده باشد.

## 3. قرارداد بسته آفلاین

ساختار نهایی archive باید deterministic و دارای allowlist دقیق باشد. طرح اولیه پیشنهادی:

```text
manifest.json
comfyui-source/
  <pinned ComfyUI source inventory>
wheelhouse/
  <exact target-compatible wheels>
runtime-lock.json
provenance/
  <release audit metadata, if applicable>
```

قواعد قطعی:

- مانیفست دارای schema/version مستقل، Runtime ID برابر `comfyui`، نسخه و commit دقیق upstream، target و Python ABI دقیق، inventory مرتب‌شده فایل‌ها و wheelها، اندازه و SHA-256 هر عضو، lock identity و fingerprint است.
- archive فقط اعضای اعلام‌شده را می‌پذیرد؛ فایل اضافه، عضو تکراری، مسیر مبهم، absolute path، `..`، symlink و فایل ویژه رد می‌شود.
- محدودیت اندازه کل دانلود/استخراج، اندازه هر عضو، تعداد فایل و نسبت فشرده‌سازی باید مشخص و تست شود.
- وابستگی‌ها باید closure کامل و قابل نصب از wheelhouse داشته باشند؛ نصب با `pip --no-index --find-links` یا معادل دقیق و محدود آن و با نسخه Python pin‌شده انجام شود. Resolver شبکه‌ای ممنوع است.
- نسخه‌های Python و wheel tagها باید با target واقعی Desktop/Backend سازگار باشند. پشتیبانی از macOS arm64، Linux یا Windows بدون evidence از build و dependency closure اعلام نمی‌شود.
- کلید/امضای انتشار، endpoint و host allowlist فقط از تنظیمات release-owned و بازبینی‌شده تأمین می‌شود؛ هیچ کلید یا digest ساختگی/آزمایشی به trust root محصول تبدیل نمی‌شود.
- مدل‌های ML، cacheهای کاربر، workflowهای شخصی، Custom Nodeها و وزن‌ها در بسته پایه قرار نمی‌گیرند.
- archive محلی پس از دانلود باید قابل انتقال و نصب روی همان target سازگار، بدون شبکه، باشد.

**Target مصوب محصول برای بسته اولیه:** `macOS 15+ / Apple Silicon (arm64)`؛ این انتخاب دامنه ساخت و ممیزی را محدود می‌کند، اما به‌تنهایی ادعای پشتیبانی رسمی ComfyUI، کف سخت‌افزاری یا موفقیت نصب نیست. Target فقط برای Managed Bundled Runtime است و هیچ تغییری در مالکیت یا مدیریت محیط‌های Native/User-Owned ایجاد نمی‌کند. **CPython 3.13** نامزد نخست ABI برای ممیزی هدفمند و **CPython 3.12** گزینه مقایسه/fallback است؛ هیچ‌کدام نسخه نهایی قفل‌شده نیستند. README همان Source pinشده 0.46.4، Python 3.13 را بسیار خوب پشتیبانی‌شده و 3.12 را fallback معرفی می‌کند؛ مستندات جاری System Requirements در مقابل 3.12 را Recommended و 3.13 را Supported با هشدار Custom Node معرفی می‌کنند و احتمالاً با تغییرات upstream کاملاً همگام نیستند. ترتیب candidate بر اساس README نسخه پین‌شده حفظ می‌شود، اما سازگاری Custom Nodeهای user-owned جداگانه باقی می‌ماند. تثبیت ABI منوط به resolver/build واقعی و اثبات closure کامل است.

**موارد باز پیش از ساخت artifact انتشار:** تثبیت CPython minor/ABI پس از build، dependency closure کامل و hashشده، روش امضای انتشار، منبع artifact و ریشه اعتماد باید با شواهد قابل بازتولید تعیین شوند. تا آن زمان candidate نصب‌پذیر نباید منتشر شود.

## 4. قرارداد جریان کاربر و وضعیت‌ها

جریان مورد انتظار:

1. Desktop وضعیت ComfyUI و target میزبان را از Backend دریافت می‌کند.
2. اگر bundle محلی موجود نیست، کاربر می‌تواند Release review را باز کند و نسخه، target، اندازه، منبع، provenance و محدودیت اعتماد را ببیند.
3. فقط پس از تأیید صریح کاربر، دانلود bundle آغاز می‌شود؛ دانلود قابل مشاهده، قابل لغو و قابل بازیابی/ادامه طبق قابلیت‌های موجود خواهد بود.
4. پس از دانلود، صحت archive و manifest بررسی می‌شود و bundle به‌عنوان candidate محلی معتبر ثبت می‌شود.
5. نصب فقط از candidate بررسی‌شده و با Consent یک‌باره و candidate-bound شروع می‌شود.
6. Installer به‌صورت آفلاین staging، نصب وابستگی‌ها، probeهای لازم و انتشار اتمیک را انجام می‌دهد.
7. UI وضعیت نصب‌شده/نسخه/target/خطا را از Registry معتبر نمایش می‌دهد.
8. readiness و اتصال به ComfyUI API مرحله‌ای مستقل هستند؛ نصب به‌تنهایی readiness را فعال نمی‌کند.

وضعیت‌های حداقلی باید معادل قراردادهای موجود باشند و معنای جدید ناسازگار نسازند: `not_available`, `review_required`, `download_pending`, `downloading`, `bundle_verified`, `consent_required`, `installing`, `installed_inactive`, `ready`, `failed`, `cancelled`. نگاشت نهایی باید از وضعیت‌های واقعی Runtime operation و Registry استخراج شود؛ رشته‌های جدید فقط در صورت نیاز و با قرارداد API/Dart هماهنگ اضافه شوند.

## 5. مرزهای Backend و Desktop

### Backend

- انتشار و trust config، manifest و candidate resolver
- دریافت و اعتبارسنجی bundle و نگهداری در محل خصوصی مدیریت‌شده
- عملیات durable نصب، progress، cancellation و recovery
- نصب آفلاین wheelhouse و ComfyUI source در Runtime immutable
- smoke/probe محدود و بدون بارگذاری وزن مدل
- انتشار/ثبت Runtime در Registry
- APIهای review، download، status، install، cancel و recovery بر اساس الگوی موجود

### Desktop

- نمایش کارت ComfyUI در Bundled Inference Engines
- نمایش target، نسخه، حجم، منبع و trust disclosure
- کنترل صریح Review/Download/Cancel/Install و نمایش progress
- نمایش نسخه نصب‌شده، وضعیت Registry، خطاهای پایدار و اقدام retry
- جلوگیری از ادعای مدل آماده یا تولید فعال صرفاً بر اساس نصب Runtime
- استفاده از API client/service و widget state موجود؛ عدم ایجاد منطق نصب مستقل در UI

## 6. برنامه Taskها و معیار پذیرش

### Batch CUI-1 — Repository audit و target/dependency closure

- [x] CUI-101: ممیزی کامل Source acquisition فعلی، inventory generator، API، Installer، Registry، consent، durable operations و Desktop card؛ نتیجه در `docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md` ثبت شد.
- [x] CUI-102: مقایسه دقیق مسیرهای Diffusers و stable-diffusion.cpp و انتخاب نقاط reuse بدون کپی‌کردن policy نامرتبط؛ نتیجه در audit ثبت شد.
- [x] CUI-103: ممیزی targetهای upstream، CPython/ABI، حداقل OS و منابع سخت‌افزاری انجام شد؛ تصمیم محصول، Target اولیه را `macOS 15+ / Apple Silicon (arm64)` تعیین کرد. این تصمیم، target پشتیبانی‌شده upstream یا کف سخت‌افزاری را اثبات نمی‌کند؛ جزئیات شواهد و محدودیت‌ها در گزارش ممیزی ثبت شده است.
- [ ] CUI-104: تولید dependency closure کامل و reproducible برای هر target؛ تعیین wheelهای قابل توزیع و محدودیت‌های مجوز.

**Gate فعلی CUI-104:** Target محصول اکنون به `macOS 15+ / Apple Silicon (arm64)` محدود شده است. شواهد عمومی اولیه، wheelهای macOS ARM64 برای `torch 2.15.0` روی CPython 3.13، wheel سازگار ABI-stable برای `torchvision 0.29.2`، wheelهای macOS ARM64 از نوع `abi3` برای `av 17.0.0` و `tokenizers 0.23.3`، و wheelهای universal برای `comfy-kitchen 0.2.41` و `comfy-aimdo 0.6.0` را نشان می‌دهند. مستندات جاری ComfyUI، Python 3.13 را بسیار خوب پشتیبانی‌شده و 3.12 را fallback معرفی می‌کنند؛ بنابراین CPython 3.13 نامزد نخست ABI و 3.12 گزینه مقایسه است، نه نسخه‌های قفل‌شده. Source pinشده ComfyUI `0.46.4` فقط `requires-python >=3.10` را اعلام می‌کند و `requirements.txt` آن lock یا transitive wheel closure نیست. وجود wheel برای دو بسته اصلی، closure کامل شامل تمام dependencyها، native libraries، markerها و قابلیت‌های انتخاب‌شده را ثابت نمی‌کند. README همان Source پین‌شده برای Apple Silicon، PyTorch nightly را توصیه می‌کند؛ بنابراین wheel پایدار torch 2.15.0 فقط evidence دسترسی artifact است و نه نسخه تأییدشده ComfyUI. انتخاب stable/nightly باید با build identity ثابت، provenance، startup و MPS smoke روی دستگاه فیزیکی Apple Silicon ارزیابی شود. CI/VM macOS جایگزین MPS qualification روی دستگاه فیزیکی نیست. CUI-104 همچنان BLOCKED می‌ماند تا build هدفمند، lock کامل، hash تمام wheelها، SBOM/license review، نصب آفلاین و probe روی macOS 15+ ARM64 انجام شود. جزئیات و منابع در بخش‌های 9 تا 13 گزارش ممیزی ثبت شده‌اند.
- [x] CUI-105: ممیزی روش انتشار، امضا، trust root و endpoint انجام شد؛ معماری موجود Runtime Manifest v2/Ed25519 انتخاب می‌شود، اما تا تأمین مواد trust و endpoint تولیدی، نصب‌پذیری fail-closed می‌ماند.

**خروجی:** audit و target matrix مستند، بدون ادعای پشتیبانی target فاقد artifact واقعی.

### Batch CUI-2 — Offline bundle contract و builder

- [ ] CUI-201: نهایی‌سازی schema مانیفست، fingerprint، archive layout و سقف‌های منابع.
- [ ] CUI-202: توسعه bundle builder تکرارپذیر برای Source pin‌شده و wheelhouse کامل.
- [ ] CUI-203: تولید provenance/audit report و artifact digest؛ جداسازی integrity از publisher authentication.
- [ ] CUI-204: پیاده‌سازی verifier سخت‌گیر archive، inventory، digest، signature و target.
- [ ] CUI-205: تست archiveهای مخرب/نامعتبر، فایل اضافه/تکراری، path traversal، symlink، size bomb، hash mismatch و manifest ambiguity.

**خروجی:** bundle قابل انتقال و قابل اعتبارسنجی، همراه regression tests و مستندات ساخت.

### Batch CUI-3 — Backend acquisition، consent و offline installer

- [ ] CUI-301: مدل Candidate/Runtime مخصوص ComfyUI با اتصال به Trusted Runtime Catalog و قراردادهای موجود.
- [ ] CUI-302: API review و download با user consent، عملیات durable، progress، cancellation و recovery.
- [ ] CUI-303: ذخیره‌سازی خصوصی و مدیریت lifecycle بسته دانلودشده؛ جلوگیری از overwrite و race با lockهای موجود.
- [ ] CUI-304: نصب کاملاً آفلاین wheelhouse در محیط Python مدیریت‌شده و دریافت Source از archive محلی.
- [ ] CUI-305: اجرای validation/probeهای محدود، shell-free و target-specific؛ عدم اجرای مدل یا workflow کاربر در smoke test نصب.
- [ ] CUI-306: انتشار اتمیک Runtime و Registry record؛ شکست/لغو باید staging را پاک‌سازی یا recovery کند.
- [ ] CUI-307: تست consent replay، candidate substitution، archive tampering، cancellation، timeout، crash recovery، concurrent install و no-network guarantee.

**خروجی:** Backend install lifecycle کامل با نصب واقعی از bundle محلی و بدون network access در فاز نصب.

### Batch CUI-4 — Desktop Local AI Setup integration

- [ ] CUI-401: افزودن ComfyUI به مدل داده و نمایش Bundled Inference Engines بر اساس قراردادهای فعلی.
- [ ] CUI-402: اتصال Review/Download/Cancel/Install به APIهای ComfyUI و عملیات durable.
- [ ] CUI-403: نمایش دقیق نسخه، target، progress، trust/provenance disclosure و وضعیت نصب.
- [ ] CUI-404: مدیریت خطا، retry، refresh و وضعیت‌های stale بدون نمایش موفقیت کاذب.
- [ ] CUI-405: regression tests برای widget/service/state و جلوگیری از coupling با انتخاب مدل/Provider.

**خروجی:** تجربه نصب هم‌سطح سایر موتورهای Bundled، با تفکیک نصب Runtime از مدل و readiness.

### Batch CUI-6 — یکپارچه‌سازی Runtime نصب‌شده با معماری ADR-144 و مسیر ComfyUI

این Batch مرز نصب Runtime پایه را به مسیرهای موجود ComfyUI در معماری Universal Video Driver و integrationهای image/video متصل می‌کند. وجود Driver یا Adapter در source به‌تنهایی به معنی composition، registration یا readiness عملیاتی نیست. این Batch باید از همان Managed Runtime Registry، Runtime Resolver، Driver Registry، Host و قراردادهای workflow/node موجود استفاده کند؛ ایجاد installer، registry، trust root یا consent موازی ممنوع است.

- [ ] CUI-601: تعریف و پیاده‌سازی projection هویت Runtime نصب‌شده ComfyUI در Managed Runtime Registry به‌گونه‌ای که version، source commit، target، Python ABI، package-set/fingerprint و install provenance موردنیاز Runtime Resolver و Driverهای ComfyUI را به‌صورت immutable و قابل تطبیق ارائه کند.
- [ ] CUI-602: اتصال Runtime Resolver موجود به `ComfyUIVideoDriverComposition` و compositionهای مرتبط؛ resolver باید فقط Runtime ثبت‌شده و تأییدشده برای target جاری را resolve کند و هیچ مسیر test-only یا caller-injected در production باقی نماند.
- [ ] CUI-603: اتصال `ComfyUIRuntimeAdapter` و ComfyUI Video Driver موجود به همان Runtime نصب‌شده و تأییدشده، با حفظ مرزهای مجزای image و video و بدون ساخت Driver Registry یا Runtime lifecycle موازی.
- [ ] CUI-604: ثبت composition لازم در Application Composition Root واقعی و اثبات startup registration، dependency binding و عدم فعال‌شدن مسیرهای ناقص/غیرمجاز؛ sourceهای composition منفصل یا test-only کافی نیستند.
- [ ] CUI-605: تعریف و اتصال readiness projection تفکیک‌شده برای Runtime، process/host، API, workflow/template، model artifact و admitted node-package closure. نصب Runtime نباید به‌تنهایی image/video capability را ready کند؛ تمام blockerهای امنیتی و عملیاتی باید fail-closed باقی بمانند.
- [ ] CUI-606: افزودن تست‌های integration از Runtime نصب‌شده و Registry تا resolver، composition، Driver/Adapter و dispatch؛ تست مثبت فقط برای capabilityای مجاز است که تمام prerequisiteهای واقعی آن فراهم شده باشد. مسیرهای فاقد Runtime، host، workflow، model یا node admission باید با reason code پایدار رد شوند.
- [ ] CUI-607: اثبات سازگاری با مسیرهای موجود ComfyUI و حفظ محیط‌های user-owned طبق ADR-147؛ نصب/به‌روزرسانی Runtime مدیریت‌شده نباید محیط کاربر، مدل‌ها، workflowها یا Custom Nodeهای او را overwrite یا migrate کند.

**قیود و معیار پذیرش CUI-6:**
- قرارداد Universal Video Driver (ADR-144)، پیاده‌سازی ComfyUI و تصمیم‌های تکمیلی مرتبط از جمله ADR-146، قرارداد Managed Workflow/Node و ADR-147 باید به‌عنوان منابع معماری بررسی شوند؛ این Batch نباید blockerهای ثبت‌شده در آن‌ها را با فرض یا mock دور بزند.
- Native/user-owned ComfyUI execution و Managed Bundled Runtime دو مسیر مالکیتی متفاوت باقی می‌مانند؛ اتصال Driver فقط از طریق Runtime identity و resolver معتبر مجاز است.
- Runtime installed، process running، API reachable، model installed، workflow admitted، node package admitted و capability ready وضعیت‌های مستقل‌اند.
- هیچ Custom Node یا workflow دلخواهی صرفاً به‌دلیل نصب Base Runtime مجاز نمی‌شود؛ sandbox/network/filesystem isolation نیز بدون evidence مستقل ادعا نمی‌شود.
- اگر host isolation، signed runtime trust، release-owned catalog، model/workflow/node admission یا target dependency closure هنوز blocked باشد، تست باید همان وضعیت blocked را اثبات کند و CUI-6 نباید capability را فعال اعلام کند.
- پذیرش نهایی نیازمند validation محلی توسعه‌دهنده روی SHA دقیق، و برای مسیرهای inference نیازمند شواهد runtime/model-backed متناسب با capability است؛ CI به‌تنهایی کافی نیست.

**ترتیب اجرا:** CUI-601 پس از شکل‌گیری قرارداد candidate/installer و Registry در CUI-3؛ CUI-602 تا CUI-605 پس از تثبیت resolver و composition dependencyها؛ CUI-606 و CUI-607 در integration/hardening نهایی. CUI-6 می‌تواند هم‌زمان با بخش‌هایی از CUI-4 پیش برود، اما CUI-5 تا روشن‌شدن اتصال end-to-end بسته نمی‌شود.


### Batch CUI-5 — Integration، hardening و acceptance

- [ ] CUI-501: تست API↔Installer↔Registry و Desktop↔Backend end-to-end.
- [ ] CUI-502: آزمون نصب روی targetهای رسمی از archive از پیش دانلودشده در حالت شبکه قطع.
- [ ] CUI-503: آزمون نصب مجدد، نسخه جدید، rollback/recovery و باقی‌ماندن Runtime قبلی سالم.
- [ ] CUI-504: بررسی privacy، logging، storage quota، permission، symlink و process lifecycle.
- [ ] CUI-505: به‌روزرسانی ADR/contractهای مرتبط فقط در صورت تغییر تصمیم یا مرز معماری.
- [ ] CUI-506: ثبت validation واقعی توسعه‌دهنده در Validation Log و به‌روزرسانی Changelog، Project Context و root context.

**خروجی:** پذیرش محدود به targetهایی که نصب آفلاین و آزمون‌های محلی واقعی را گذرانده‌اند.

## 7. قوانین اجرای پروژه و تقسیم مسئولیت

این بند، روش اجرایی مورد توافق توسعه‌دهنده و دستیار برای این کار است:

1. تمام بررسی Repository، طراحی، ویرایش، پیاده‌سازی کد، تست‌نویسی، اصلاح کد و همگام‌سازی مستندات را دستیار مستقیماً روی شاخه `main` انجام می‌دهد.
2. هیچ پیاده‌سازی یا اصلاح کد به کاربر واگذار نمی‌شود. کاربر مسئول اجرای تست‌ها و validationهای محلی روی سیستم خودش است.
3. دستیار پس از هر Batch، commitهای موضوعی را روی `main` ثبت می‌کند و SHA، فایل‌های تغییرکرده و دستورهای دقیق تست را اعلام می‌کند.
4. دستیار نباید PASS محلی ادعا کند، مگر اینکه خروجی اجرای واقعی همان تست‌ها از کاربر دریافت و با SHA همان commit تطبیق داده شده باشد.
5. کاربر فقط commandهای ارائه‌شده را روی checkout محلی خود اجرا می‌کند و خروجی کامل، exit code و SHA محلی را به دستیار بازمی‌گرداند.
6. دستیار بر اساس evidence دریافتی، شکست را تحلیل می‌کند، اصلاحات لازم را مستقیماً روی `main` انجام می‌دهد و commandهای rerun را ارائه می‌کند.
7. GitHub Actions یا CI جایگزین validation محلی توسعه‌دهنده نیست. CI در صورت وجود فقط اطلاعات جانبی است.
8. پیش از هر commit، HEAD شاخه `main` دوباره بررسی می‌شود؛ تغییرات هم‌زمان یا جابه‌جایی HEAD نباید overwrite شوند. از force push/reset استفاده نمی‌شود.
9. هر Batch فقط پس از دریافت evidence محلی و پذیرش محدوده خودش بسته می‌شود؛ سپس مستندات validation/changelog/context با SHA واقعی به‌روزرسانی می‌شوند.
10. تغییرات مستنداتی این قرارداد، به‌تنهایی به معنی شروع یا پذیرش implementation و نیز به معنی تأیید نصب‌پذیری release نیست.

## 8. دستورهای validation و نحوه ارائه آن‌ها

دستورهای دقیق هر Batch پس از مشاهده فایل‌های تغییرکرده و test suiteهای واقعی در همان commit تعیین می‌شوند؛ هیچ مسیر تستی از پیش حدس زده نمی‌شود.

حداقل validation هر Batch حسب تغییرات شامل موارد لازم از این فهرست خواهد بود:

- Backend: pytest/unittest هدفمند، Ruff lint/format و `python -m compileall` برای فایل‌های تغییرکرده.
- Desktop: `dart format`, Flutter widget/service tests و `flutter analyze` با scope مشخص.
- Security/archive: تست‌های منفی archive/manifest و محدودیت منابع.
- Repository: `git diff --check` و تأیید `git rev-parse HEAD`.
- Integration: نصب از bundle محلی در target پشتیبانی‌شده با شبکه غیرفعال.

پس از هر Batch دستیار یک handoff شامل SHA دقیق، commandهای copy/paste، دایرکتوری اجرای هر command و خروجی مورد انتظار ارائه می‌کند. توسعه‌دهنده نتیجه واقعی را بازمی‌گرداند؛ فقط همان evidence مبنای PASS است.

## 9. وضعیت فعلی و ترتیب شروع

- CUI-1 ممیزی Source، API، Installer، Registry، consent، durable operations، Desktop، target و trust را ثبت کرده است؛ جزئیات در `docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md` است.
- CUI-101، CUI-102، CUI-103 و CUI-105 از منظر ممیزی تکمیل شده‌اند. Target محصول `macOS 15+ / Apple Silicon (ARM64)` تعیین شده و CPython 3.13 نامزد نخست ABI (با CPython 3.12 به‌عنوان fallback مقایسه‌ای) است؛ CUI-104 تا تثبیت ABI و تولید dependency closure کامل BLOCKED است.
- Source pin و hash-verified acquisition موجود در `backend/agent/inference/comfyui_runtime_source.py` زیرساخت اولیه است، نه installer و نه offline release bundle.
- ComfyUI user-owned workflow execution و Trusted Local مطابق ADR-147 مستقل از نصب Bundled Runtime باقی می‌مانند.
- Target محصول برای ممیزی اولیه تعیین شده است، اما هنوز هیچ bundle یا candidate نصب‌پذیری تأیید نشده است؛ تا رفع blockerهای dependency closure و trust، مسیر انتشار باید fail-closed بماند.
- این Batch فقط مستندات را تغییر می‌دهد؛ test یا local validation جدیدی اجرا نشده است.


## 10. CUI-104 — تصمیم scope برای direct requirements

بر اساس `requirements.txt` در Source پین‌شده ComfyUI 0.46.4، Base Runtime resolver باید 28 direct requirement پیش از بخش `#non essential dependencies:` را به‌عنوان root input در نظر بگیرد. پنج requirement گروه non-essential در همان فایل به‌صورت پیش‌فرض وارد Base Runtime bundle نمی‌شوند؛ افزودن هرکدام به یک capability profile مستقل و evidence از نیاز آن capability وابسته است. `manager_requirements.txt`، ComfyUI Manager، مدل‌ها، workflowها، Custom Nodeها و dependencyهای اختصاصی آن‌ها خارج از Core Runtime هستند.

این root list lock یا dependency closure نیست. Resolver باید روی Target واقعی، نسخه دقیق و wheel سازگار تمام transitive dependencies را تعیین و URL/filename/tag/size/SHA-256/Requires-Python/Requires-Dist/license/provenance را ثبت کند. `torch` و `torchvision` در Source بدون pin هستند؛ README همان commit برای Apple Silicon PyTorch nightly را توصیه می‌کند. Stable و nightly باید به‌صورت candidateهای مستقل با build identity ثابت و artifactهای immutable ارزیابی شوند. استفاده از nightly شناور، آنلاین-resolve یا network fallback در زمان نصب ممنوع است.

جزئیات مستقیم roots و فهرست non-essential در بخش 14 گزارش ممیزی ثبت شده است. این تصمیم CUI-104 را نمی‌بندد: closure کامل، ABI نهایی، wheelhouse، lock، SBOM، license/provenance review، offline install و MPS qualification همچنان gateهای باز هستند.


## 11. CUI-104 — قرارداد resolution و evidence برای dependency closure

- Dependency resolution باید روی target واقعی macOS 15+ / ARM64 و CPython candidate جاری انجام شود؛ CPython 3.13 و 3.12 تا تکمیل matrix هر دو باز هستند.
- ابزار resolver باید binary-only باشد و در صورت نبود wheel سازگار fail کند؛ اجرای sdist/build backend در resolution ممنوع است. pip `--dry-run --ignore-installed --report` می‌تواند evidence resolution تولید کند، اما report آن lockfile یا فرمت نصب مجدد نیست.
- Report باید به lock schema مستقل و canonical تبدیل شود. Lock باید هویت دقیق target/interpreter/pip، root requirements، index policy، dependency graph فعال، wheel filename/tags، version، Requires-Python/Requires-Dist، URL، byte size و SHA-256 artifact واقعی را پوشش دهد.
- PyTorch stable و nightly دو candidate مستقل‌اند. README پین‌شده ComfyUI nightly را توصیه می‌کند، ولی index URL دقیق macOS را مشخص نمی‌کند. استفاده از URLهای CUDA/ROCm برای macOS ممنوع است. تا تأیید source/index رسمی و provenance، nightly candidate نباید وارد catalog یا manifest شود.
- Resolution و acquisition جدا هستند. acquisition فقط artifactهای دقیق و hash-bound candidate تصویب‌شده را می‌گیرد؛ نصب نهایی بدون network و فقط از wheelhouse تأییدشده انجام می‌شود.
- هیچ‌یک از این موارد هنوز روی target اجرا نشده‌اند؛ CUI-104 همچنان BLOCKED است. جزئیات و منابع در بخش 15 گزارش ممیزی ثبت شده‌اند.


## 12. CUI-104 — منبع roots و کنترل محیط resolver

- برای ComfyUI 0.46.4، `pyproject.toml` هیچ `project.dependencies` ندارد؛ direct roots از `requirements.txt` در همان commit پین‌شده گرفته می‌شوند. SHA-256 این فایل باید در resolver input identity ثبت شود.
- `requires-python >=3.10` فقط metadata حداقل نسخه است؛ تنظیم Pylint روی 3.12 نیز تضمین Runtime ABI نیست. CPython 3.13/3.12 تا qualification هدف باز می‌مانند.
- نسخه دقیق CPython، pip و packaging، platform tags، macOS host، marker environment، resolver arguments و index policy باید در evidence ثبت شوند. pip نباید حین resolver upgrade یا self-bootstrap شود.
- متغیرهای محیطی `PIP_*` و user pip config باید حذف/غیرفعال شوند. استفاده از installed packages ممنوع است. indexها باید allowlist و policy صریح داشته باشند؛ `--extra-index-url` عمومی و fallback خاموش ممنوع است.
- Stable و Nightly باید profile و fingerprint مستقل داشته باشند. چند origin فقط با allowlist و priority از پیش تصویب‌شده و ثبت‌شده در lock مجاز است.
- این موارد فقط الزامات طراحی هستند؛ resolver روی target اجرا نشده و CUI-104 همچنان BLOCKED است. جزئیات در بخش 16 گزارش ممیزی ثبت شده است.

## 13. CUI-104 — اجرای اکتشافی target-host resolver

- ابزار `backend/scripts/resolve_comfyui_macos_dependencies.py` فقط روی macOS 15+ ARM64 و CPython 3.12 یا 3.13 اجرا می‌شود و Source pin و digest فایل roots را پیش از resolution بررسی می‌کند.
- تنها profile فعال `stable-pypi` با index صریح PyPI است؛ profile nightly تا تعیین index رسمی macOS و provenance immutable fail-closed است.
- Resolution باید با dry-run، ignore-installed و binary-only انجام شود. Source package/build backend اجرا نمی‌شود و packageها نصب یا import نمی‌شوند.
- report خام pip و target/ABI/marker/tags/pip/packaging/index/root evidence نگهداری می‌شوند.
- این مرحله صرفاً evidence اکتشافی است: wheel bytes هنوز دریافت/hash-verify نشده‌اند، dependency graph مستقلاً audit نشده، lock/SBOM/wheelhouse تولید نشده و install آفلاین یا MPS/ComfyUI smoke اجرا نشده است.
- اجرای موفق resolver به‌تنهایی به معنی ABI نهایی، dependency closure تأییدشده، publisher trust یا Runtime installability نیست.


## 14. CUI-104 — نتایج dual-ABI target-host resolution

توسعه‌دهنده اجرای واقعی resolver را روی میزبان فیزیکی macOS 27.2.1 / Apple Silicon ARM64 برای CPython 3.12.16 و 3.13.18 گزارش کرده است. هر دو اجرا از Source ثابت ComfyUI 0.46.4 و همان digest فایل 28 direct roots استفاده کرده‌اند؛ هر دو با exit code صفر و 87 توزیع resolve‌شده پایان یافته‌اند.

مقایسه گزارش‌ها package set، نسخه توزیع‌ها و metadata مربوط به `Requires-Dist` را یکسان نشان می‌دهد. 16 Wheel filename و SHA-256 به دلیل ABI متفاوت‌اند. نسخه‌های شاخص شامل torch 2.16.0 و torchvision 0.29.2 در هر دو محیط هستند. CPython 3.13 همچنان candidate نخست و 3.12 گزینه مقایسه/fallback است؛ هیچ ABI نهایی قفل نشده است.

این evidence فقط موفقیت metadata resolution در پروفایل exploratory `stable-pypi` را اثبات می‌کند. بایت Wheelها دانلود و hash-verify نشده‌اند، dependency closure مستقلاً audit نشده، lock/wheelhouse/SBOM تولید نشده، و نصب آفلاین، ComfyUI startup/API یا MPS آزمایش نشده است. همچنین stable PyTorch 2.16.0 هنوز با توصیه nightly در README پین‌شده برای Apple Silicon تعیین تکلیف نشده است.

در نتیجه CUI-104 همچنان **BLOCKED / IN PROGRESS** و CUI-1 همچنان **PARTIAL** است. این نتیجه هیچ candidate نصب‌پذیر یا مجوزی برای آغاز انتشار Bundle ایجاد نمی‌کند. گزارش تفصیلی و hashهای evidence در بخش 21 گزارش ممیزی ثبت شده‌اند.


## 15. CUI-104 — ممیزی مستقل dependency closure مبتنی بر resolver evidence

ابزار backend/scripts/audit_comfyui_macos_resolution.py یک گیت ممیزی مستقل بعد از target-host resolution است. ورودی آن فایل resolution-evidence.json است و باید روی همان target/ABI اجرا شود که evidence را تولید کرده است. ابزار Source ثابت، digest و 28 root دقیق، evidence fingerprint، target، marker environment، wheel tags، هویت artifact metadata و گراف فعال PEP 508 را بررسی می‌کند. markerهای extra و extras انتقالی در محاسبه closure لحاظ می‌شوند. گراف باید تمام rootها را پوشش دهد و هیچ package حل‌نشده، ناسازگار یا orphan نداشته باشد.

این مرحله صرفاً **metadata dependency-closure audit** است. pip report metadata را ارائه کرده و هنوز بایت Wheelها دانلود، hash-verify و از داخل archive ممیزی نشده‌اند. بنابراین خروجی closure audit به‌تنهایی lockfile، wheelhouse، SBOM، publisher authentication، offline install یا installability ایجاد نمی‌کند. مقادیر این موارد باید false باقی بمانند.

فرمان مرجع:

python backend/scripts/audit_comfyui_macos_resolution.py --evidence <resolution-evidence.json> --output <closure-audit.json>

تست‌های واحد ابزار افزوده شده‌اند اما تا دریافت گزارش اجرای محلی توسعه‌دهنده، هیچ PASS ثبت نمی‌شود. CUI-104 تا تکمیل artifact acquisition، hash verification، lock/wheelhouse، SBOM/license، نصب بدون شبکه و startup/MPS qualification همچنان BLOCKED است.


گیت target علاوه بر CPython full version و wheel tags، SOABI و نسخه packaging را نیز با محیط اجرای ممیزی مقید می‌کند. ساختار resolver malformed و جایگزینی ABI باید fail-closed رد شوند. تست‌های مربوط افزوده شده‌اند؛ اجرای محلی هنوز گزارش نشده است.


## 16. CUI-104 — اصلاح fixture و نتیجه validation محلی

Fixture ممیزی باید برای هر یک از 28 root package نسخه‌ای مطابق Requirement pinned بسازد؛ استفاده از نسخه عمومی `1.0` برای rootهای دارای `==` یا `>=` معتبر نیست. تست‌ساز اکنون نسخه دقیق pinها و حداقل lower-boundها را رعایت می‌کند. این فقط صحت fixture را تضمین می‌کند و نباید به‌عنوان dependency lock یا اثبات انتخاب نسخه‌های Runtime تفسیر شود.

اولین اجرای محلی توسعه‌دهنده با Python 3.14.6 شامل 12 تست بود و با 5 شکست و 7 موفقیت خاتمه یافت؛ همه شکست‌ها پیش از سناریوی هدف در root requirement validation رخ دادند. Ruff نیز import-order و formatting را گزارش کرد. اصلاحات روی `main` انجام شده‌اند اما اجرای پس از اصلاح هنوز دریافت نشده است. تا آن زمان هیچ PASS جدیدی ثبت نمی‌شود و CUI-104 همچنان BLOCKED است.


## 17. CUI-104 — معنای دقیق direct-root در pip installation report

در pip installation report، فیلد `is_direct` به معنای Direct URL requirement است و نباید برای تشخیص rootهای فایل requirements استفاده شود. فیلد `requested` نشان می‌دهد package مستقیماً از ورودی کاربر یا requirements file درخواست شده است. Resolver باید هر دو فیلد را با نوع boolean حفظ کند، Direct URL را برای این پروفایل نام‌محور رد کند، و Auditor فقط از `requested` برای تطبیق مجموعه rootهای پین‌شده استفاده کند. این قاعده بخشی از schema/evidence contract است و تغییر معنای فیلدها بدون نسخه‌بندی قرارداد مجاز نیست.

Evidence تولیدشده پیش از این اصلاح، چون projection آن `requested` را ندارد، برای ممیزی جدید معتبر نیست و باید با Resolver اصلاح‌شده دوباره تولید شود. تا اجرای محلی تست‌ها و ممیزی مجدد هر دو ABI، هیچ dependency closure تأییدشده‌ای ثبت نمی‌شود.


## 18. CUI-104 — دامنه resolution برای Core Runtime و non-essential packages

Source requirements پین‌شده شامل 28 requirement اصلی پیش از مرز `#non essential dependencies:` و شش requirement اختیاری پس از آن است. قرارداد Base/Core Runtime این مرحله فقط 28 مورد نخست را شامل می‌شود؛ شش مورد non-essential بخشی از closure الزامی Base Runtime نیستند و نباید به‌صورت ناخواسته در resolver root set وارد شوند. Resolver باید پس از اعتبارسنجی hash کل فایل upstream، فقط همان 28 requirement استخراج‌شده را به pip به‌عنوان ورودی صریح بدهد. مجموعه packageهای `requested=true` در pip report باید دقیقاً با این 28 root برابر باشد. Optional dependencies در آینده فقط با تصمیم محصول/قرارداد مستقل و profile صریح قابل افزودن‌اند.

Evidence تولیدشده با اجرای pip روی فایل کامل requirements، که شش non-essential root را نیز requested علامت زده، با Core Runtime audit سازگار نیست و باید بازتولید شود.


## 19. CUI-104 — dual-ABI metadata closure evidence (2026-12-18)

Developer evidence against code commit `115c2e291aa63d792201d139414d0a83c439608d` reports metadata dependency closure complete for both target candidates: CPython 3.12.16 (80 packages, 94 edges) and CPython 3.13.18 (80 packages, 91 edges). The two graphs share 91 edges; three edges occur only in the 3.12 graph (`aiohttp`, `aiosignal`, and `httpx2` each to `typing-extensions`). The exact marker expressions were subsequently inspected: all three requirements use `python_version < "3.13"`, active on CPython 3.12.16 and inactive on CPython 3.13.18. The difference is expected PEP 508 marker behavior; see the diagnostic clarification below.

The metadata audit is a successful sub-gate only. It does not authorize a runtime bundle or final ABI selection: wheel bytes and hashes, immutable/canonical lock, complete wheelhouse, license/SBOM, offline install, runtime startup/API, MPS qualification, PyTorch stable-versus-nightly decision and publisher trust remain outstanding. The runtime must continue to be reported non-installable until those gates pass.


### تفسیر markerهای وابستگی اختصاصی Python 3.12

Diagnostic توسعه‌دهنده تأیید کرد که سه edge اختصاصی گراف CPython 3.12 از marker صریح python_version < "3.13" در metadata بسته‌های aiohttp==3.14.5، aiosignal==1.4.0 و httpx2==2.18.1 ناشی می‌شوند. هر سه شرط برای Python 3.12.16 فعال و برای Python 3.13.18 غیرفعال است. پس تفاوت 94 در برابر 91 edge با marker environment دو ABI سازگار است و نقص closure محسوب نمی‌شود. این توضیح صرفاً metadata sub-gate را تکمیل می‌کند؛ هیچ‌یک از شروط artifact، نصب آفلاین یا Runtime qualification را حذف نمی‌کند.


## 20. CUI-104 — Wheel acquisition و quarantine

ComfyUIWheelhouseAcquirer در backend/agent/inference/comfyui_wheelhouse_acquisition.py یک مرحلهٔ acquisition مستقل از installation است. ورودی آن resolution evidence و closure audit همان evidence است. قبل از network access، closure auditor دوباره اجرا می‌شود و خروجی audit ارائه‌شده باید از نظر fingerprint و فیلدهای معنایی با نتیجهٔ ممیزی تازه منطبق باشد. اجرای acquisition به target-host دقیق evidence محدود است.

برای هر توزیع، endpoint رسمی PyPI برای نام و نسخهٔ دقیق query می‌شود. فقط یک فایل wheel با filename، URL و SHA-256 منطبق با pip report پذیرفته می‌شود؛ size از release metadata گرفته می‌شود. سقف هر Wheel دو GiB و سقف aggregate دوازده GiB است. دانلودها بدون redirect، با محیط proxy غیرفعال، در staging خصوصی انجام می‌شوند؛ طول واقعی و SHA-256 محاسبه‌شده باید با metadata منطبق باشند. staging خصوصی با هویت قطعی مشتق‌شده از evidence، audit fingerprint، target و inventory ساخته می‌شود و با lock انحصاری از acquisition هم‌زمان جلوگیری می‌کند. هر Wheel پس از تطبیق metadata، در فایل موقت نوشته، اندازه و SHA-256 آن بررسی و سپس به‌صورت atomic به checkpoint منتقل می‌شود. در اجرای مجدد، metadata دوباره اعتبارسنجی و بایت هر Wheel ذخیره‌شده مجدداً hash می‌شود؛ فقط فایل‌های کامل و منطبق reuse می‌شوند. فایل نیمه‌کاره حذف و دوباره دریافت می‌شود. لغو/قطع فرایند checkpointهای کامل را حفظ می‌کند، اما checkpoint فقط داده quarantine است و تا تکمیل inventory و انتشار نهایی قابل مصرف نیست. consent صریح، timeout کلی، cancellation hook، lock انحصاری و انتشار نهایی atomic الزامی‌اند.

این مرحله فقط Wheelها را به‌عنوان داده نگه می‌دارد؛ archive را extract نمی‌کند، package را import یا اجرا نمی‌کند، pip را فراخوانی نمی‌کند و Runtime Registry را تغییر نمی‌دهد. تطبیق SHA-256 با PyPI metadata صرفاً byte integrity نسبت به همان metadata است و publisher authentication یا provenance نیست. lockfile canonical، release bundle، signature/trust، SBOM/license، offline installation و Runtime activation مراحل مستقل بعدی هستند.

فرمان اجرایی:

    python -m agent.inference.comfyui_wheelhouse_acquisition \
      --evidence <resolution-evidence.json> \
      --audit <closure-audit.json> \
      --destination-root <private-wheelhouse-root> \
      --consent

تست‌های واحد اضافه شده‌اند اما تا validation محلی توسعه‌دهنده، وضعیت implementation و tests برابر PENDING VALIDATION است. موفقیت این مرحله به‌تنهایی Runtime را installable نمی‌کند.


## 21. CUI-104 — timeout عملیاتی acquisition و شواهد انتقال Wheel

پیاده‌سازی ComfyUIWheelhouseAcquirer اکنون timeout هر درخواست HTTP را به‌صورت قابل تنظیم می‌پذیرد: مقدار پیش‌فرض 300 ثانیه و سقف 600 ثانیه است. CLI گزینه `--timeout-seconds` را ارائه می‌کند. این timeout برای هر درخواست شبکه است؛ محدودیت کل عملیات acquisition همچنان 3,600 ثانیه است. مقدار بیشتر جایگزین cancellation، سقف اندازه یا بررسی hash نمی‌شود.

توسعه‌دهنده یک انتقال مستقل برای `av==19.1.0` روی میزبان CPython 3.13.18 / macOS ARM64 اجرا کرد: HTTP 200، حجم 20,143,144 بایت، زمان 55.7 ثانیه و SHA-256 برابر با مقدار resolution evidence. این آزمون stream تشخیصی بود و Wheel را در wheelhouse ذخیره نکرد؛ بنابراین فقط دریافت و تطبیق hash همین artifact را اثبات می‌کند، نه acquisition کامل 80 بسته.

تست‌های regression برای پذیرش timeoutهای 300 و 600 ثانیه و رد مقادیر نامعتبر اضافه شده‌اند. suite متمرکز CUI-104 در SHA `92a3ac192b24dc8bb0a4d3fa8a241b8b8c6bc1f2` این تست‌ها را نیز در کنار acquisition، resolver و auditor با موفقیت اجرا کرد؛ جزئیات در Validation Log است. این validation کدی، acquisition کامل 80 Wheel یا نصب‌پذیری Runtime را اثبات نمی‌کند؛ CUI-104 همچنان BLOCKED و CUI-1 همچنان PARTIAL است.

## 22. CUI-104 — checkpoint امن و ادامه‌پذیری Wheel acquisition

Acquisition برای جلوگیری از حذف بایت‌های سالم در عملیات طولانی، checkpoint خصوصی و قابل ادامه دارد. شناسه checkpoint از evidence digest، audit fingerprint، target و inventory دقیق packageها مشتق می‌شود؛ بنابراین evidence یا audit متفاوت به checkpoint قبلی متصل نمی‌شود. یک قفل انحصاری فایل‌محور از دو acquisition هم‌زمان برای همان ورودی جلوگیری می‌کند و با خروج process آزاد می‌شود.

هر Wheel ابتدا در فایل موقت همان checkpoint نوشته می‌شود. پس از تطبیق اندازه و SHA-256، فایل به نام نهایی خود rename و directory sync می‌شود. در اجرای مجدد، PyPI release metadata برای تمام packageها دوباره دریافت و cross-check می‌شود؛ سپس هر Wheel موجود با اندازه و hash واقعی دوباره بررسی می‌شود. فقط فایل‌های regular و hash-verified قابل reuse هستند. symlink، special file، فایل اضافی و inventory ناسازگار fail-closed رد می‌شوند. فایل نیمه‌کاره از اجرای قطع‌شده حذف و از ابتدا دریافت می‌شود.

لغو، timeout یا خطای شبکه checkpoint خصوصی را نگه می‌دارد تا اجرای بعدی بتواند فقط Wheelهای تأییدشده را reuse کند. این checkpoint، wheelhouse نهایی نیست؛ تا تکمیل تمام packageها، بررسی inventory نهایی و atomic publication، هیچ وضعیت installable یا ready صادر نمی‌شود. این قابلیت هیچ Wheel را extract/import/install/execute نمی‌کند و publisher authentication را نیز ایجاد نمی‌کند.

پیاده‌سازی و regression test ادامه‌پذیری در commitهای 5b030e9a30008caa471e3c2e5e0bc613b4159474، a50acf62fcabffd980f78ee96caee5848541243b، 38e85d9efe1ef0517309f840af5902563f57c2ca، 1efec2e3cc3691d6239b69b4e5e01dc06e086b3e، 5ad99e735e462489f6a9d73b9e3fe3c133378b53، 10fef33925bd039dd26bc3fef4bd17ce2d000415 و 3d3c2aeb9b2802a61ae6bc4a73a536a79c73675a روی main ثبت شده‌اند. Suite متمرکز acquisition در SHA `92a3ac192b24dc8bb0a4d3fa8a241b8b8c6bc1f2` PASS شد؛ این نتیجه فقط رفتار کد و regressionها را پوشش می‌دهد و acquisition واقعی کامل را تأیید نمی‌کند. CUI-104 همچنان **BLOCKED** است.


## 23. CUI-104 — ساخت canonical lock از Wheelhouse تأییدشده (focused local validation PASS)

ماژول `backend/agent/inference/comfyui_canonical_lock.py` مرحله‌ای آفلاین برای تبدیل سه ورودی مقید به یک lock مستقل فراهم می‌کند: resolution evidence، closure audit و خروجی کامل Wheel acquisition. این مرحله closure را دوباره audit می‌کند، fingerprint و binding سه ورودی را کنترل می‌کند، inventory wheelها را با evidence تطبیق می‌دهد و بایت هر فایل را از روی wheelhouse دوباره SHA-256 می‌کند. فایل اضافه، فایل ناقص، symlink، artifact جابه‌جا‌شده، mismatch در manifest یا تغییر بایت باید fail-closed رد شود.

Lock به‌صورت canonical JSON مرتب و با fingerprint deterministic نوشته می‌شود و شامل source/target/profile، rootها، dependency edges، package/version/filename/URL/size/SHA-256 و fingerprintهای evidence/audit/wheelhouse است. ایجاد خروجی به‌صورت exclusive انجام می‌شود و فایل موجود overwrite نمی‌شود. این ابزار هیچ network access، resolver، extraction، import، install یا Runtime Registry mutation ندارد.

این lock صرفاً **artifact integrity lock** است: PyPI release metadata و hash واقعی Wheelها را به هم متصل می‌کند؛ publisher authentication، license approval، SBOM completeness، trust provenance یا installability را اثبات نمی‌کند. خروجی صریحاً `publisher_identity_verified=false`، `license_review_complete=false`، `sbom_complete=false`، `offline_install_tested=false` و `runtime_installable=false` نگه می‌دارد. اجرای واقعی acquisition و lock generation و validation محلی همچنان gateهای باز CUI-104 هستند.

فرمان پس از تکمیل Wheel acquisition:

    python -m agent.inference.comfyui_canonical_lock \\
      --evidence <resolution-evidence.json> \\
      --audit <closure-audit.json> \\
      --wheelhouse <verified-wheelhouse-directory> \\
      --output <new-runtime-lock.json>

Regressionها در `backend/tests/test_comfyui_canonical_lock.py` سناریوی lock موفق، تغییر بایت Wheel، inventory اضافی و audit rebinding را پوشش می‌دهند. در SHA `92a3ac192b24dc8bb0a4d3fa8a241b8b8c6bc1f2` suite متمرکز شامل canonical lock، acquisition، resolver و auditor با 35 تست و 5 subtest موفق شد؛ Ruff check، Ruff format check و compileall هدفمند نیز PASS شدند. جزئیات commandها در `docs/history/VALIDATION_LOG.md` ثبت شده‌اند. این فقط validation کد با fixtureهای تست است: هیچ lock مبتنی بر Wheelhouse واقعی ساخته نشده و publisher trust، SBOM/license، نصب network-disabled، startup/API، MPS یا `runtime_installable=true` اثبات نشده‌اند؛ CUI-104 همچنان BLOCKED است.


## 24. CUI-104 — آفلاین SBOM و inventory فرادادهٔ License برای Wheelhouse (کد اضافه شد)

`backend/scripts/audit_comfyui_wheelhouse.py` ورودی‌های canonical lock، resolution evidence، closure audit و wheelhouse را به هم bind می‌کند؛ fingerprintها و inventory دقیق را می‌سنجد، بایت هر Wheel را از descriptor امن دوباره hash می‌کند و پیش/پس از خواندن metadata پایداری digest را بررسی می‌کند. فایل `METADATA` هر wheel با نام، نسخه، `Requires-Python` و `Requires-Dist` ثبت‌شده در evidence تطبیق داده می‌شود. ZIP memberهای تکراری، مسیرهای نامعتبر، symlink/special file، فایل encrypted، تعداد/اندازهٔ بیش‌ازحد، inventory اضافه و License-Fileهای اعلام‌شده اما مفقود fail-closed رد می‌شوند.

خروجی در یک output directory تازه، شامل `comfyui-wheelhouse.spdx.json` با package inventory و dependency relationships، و `comfyui-wheelhouse-audit.json` با statusهای محدود است. برای هر package، `License`، `License-Expression`، classifiers، `License-File` declarations و SHA-256/size فایل‌های license ثبت می‌شوند. فیلدهای SPDX `licenseDeclared` و `licenseConcluded` عمداً `NOASSERTION` می‌مانند؛ `license_review_complete=false` و `sbom_complete=false` باقی می‌مانند تا بازبینی انسانی و native-binary/supply-chain coverage انجام شود. این ابزار wheel را extract/import/install/execute نمی‌کند و publisher authentication، legal approval، full SBOM completeness یا installability را اثبات نمی‌کند.

فرمان پس از دریافت رضایت لازم و آماده‌شدن wheelhouse معتبر:

    cd backend
    .venv/bin/python scripts/audit_comfyui_wheelhouse.py \
      --lock <runtime-lock.json> \
      --evidence <resolution-evidence.json> \
      --audit <closure-audit.json> \
      --wheelhouse <verified-wheelhouse-directory> \
      --output-dir <new-audit-output-directory>

Implementation commit: `8623f221b84e2085f9101ae36db3e2b22baf2ddc`. Suite متمرکز CUI-104 روی همین code SHA شامل 44 تست و 5 subtest موفق شد و Ruff، format و compileall هدفمند نیز PASS شدند. این فقط validation با fixtureهای تست است؛ Wheelhouse واقعی موجود/ممیزی نشده، licenseها تأیید حقوقی نشده‌اند و CUI-104 همچنان BLOCKED است.


## 25. Desktop — مسیر review مستقل ComfyUI (UI wired; release gate باز)

کارت ComfyUI در `Bundled Inference Engines` روی target macOS arm64 وارد مسیر review مستقل شده است. Desktop فقط یک candidate از Backend را می‌پذیرد که `runtime_id=comfyui`، `source_kind=signed_manifest_v2`، `installable=true` و target دقیق `darwin/arm64/metal/macos-arm64` داشته باشد. Backend review فقط signed runtime catalog را می‌خواند و resolverهای upstream مربوط به موتورهای دیگر را فراخوانی نمی‌کند. Approval به‌جای منطق نصب جدید، از Consent یک‌باره، operation پایدار، `RuntimeManifestV2Installer` و Registry مشترک استفاده می‌کند. با approval، Backend manifest را دوباره از شبکه می‌گیرد و artifactهای امضاشده را دانلود می‌کند؛ سپس نصب wheelها از فایل‌های محلی و بدون online resolver انجام می‌شود. این مسیر هنوز bundle قابل‌انتقالی برای دانلود جداگانه و نصب بعدیِ کاملاً آفلاین تولید/وارد نمی‌کند.

Regressionهای widget در `desktop/test/bundled_inference_engines_section_test.dart` مسیر کارت و نمایش/تأیید candidate را پوشش می‌دهند؛ suite متمرکز **25 تست PASS** شد. Regression مربوط به فیلتر signed candidate در Backend نیز مستقل پاس شد. این فقط wiring و fixture validation است، نه نصب واقعی. هنوز signed ComfyUI package set، trust/release configuration، dependency closure نهایی و Python ABI اجرایی در Backend به هم نرسیده‌اند؛ ازاین‌رو در checkout فعلی candidate نصب‌پذیر/دانلودی وجود ندارد و دکمهٔ review به‌تنهایی نصب را ممکن نمی‌کند. CUI-104 همچنان BLOCKED و CUI-1 PARTIAL است.


## 26. CUI-1 audit addendum — ABI اجرایی و adapter با target مصوب هم‌راستا نیستند

در Backend فعلی، `_candidate_installable` در `runtime_consent_provider.py` نسخهٔ `python_environment` را با minor همان مفسر در حال اجرای Backend مقایسه می‌کند. مفسر محلی بررسی‌شده CPython 3.14.6 است؛ درحالی‌که CUI-104 هنوز CPython 3.13 را candidate نخست و 3.12 را fallback می‌داند. بنابراین closure گزارش‌شده برای CPython 3.12/3.13 به‌تنهایی از این مسیر قابل نصب نیست؛ باید یا مفسر ComfyUI به‌صورت مستقل و مدیریت‌شده provision شود، یا candidate به نسخهٔ Backend تغییر کند و closure، license و آزمون‌های target برای آن از نو تأیید شوند. هیچ‌یک هنوز تصمیم/پیاده‌سازی نشده است.

همچنین `ComfyUIManagedInferenceAdapter` فعلی فقط Linux x86_64/CUDA و `safetensors` + `text_to_image` را پشتیبانی می‌کند. این با target مصوب macOS ARM64/Metal و خواستهٔ تولید تصویر/ویدیو هم‌راستا نیست؛ مسیرهای user-owned ComfyUI/workflow جایگزین adapter مربوط به Managed Runtime نیستند. نصب بسته و آماده‌بودن inference باید جدا بمانند و هیچ‌یک از این قابلیت‌ها برای macOS/MPS ادعا نمی‌شود.

این audit findingها CUI-104 را بازتر و CUI-1 را همچنان **PARTIAL** نگه می‌دارند. تا حل ABI، adapter target، signed release candidate و dependency/license gates، UI review به نصب واقعی منتهی نمی‌شود.


## 27. CUI-1 audit addendum — مسیر فعلی signed candidate با offline bundle قرارداد یکی نیست

مسیر جدید کارت، candidate نوع `signed_manifest_v2` را به `_install_approved` عمومی می‌فرستد. این مسیر در زمان approval مانیفست امضاشده را دوباره fetch می‌کند و `RuntimeV2ResumableDownloader` artifactها را از hostهای مجاز می‌گیرد؛ سپس installer از فایل‌های دریافت‌شده استفاده می‌کند. در مقابل، offline bundle contract نیاز دارد کاربر بتواند بستهٔ کامل را جداگانه download کند و بعد آن را از storage محلی، بدون شبکه، review و نصب کند.

در Backend فقط endpoint/storage مخصوص `diffusers-offline-bundle-review` وجود دارد؛ مسیر معادل ComfyUI، schema/verifier/store برای release ZIP و ComfyUI installer که از آن archive محلی استفاده کند وجود ندارد. بنابراین UI wiring فعلی «signed online acquisition + local artifact installation» است، نه قابلیت مورد درخواست برای portable offline download/install. این مسیر نباید به‌عنوان CUI-1 acceptance یا offline bundle تکمیل‌شده معرفی شود.


## 28. CUI-1 audit addendum — app trust configuration و replay checkpoint در release آماده نیستند

فایل macOS app-bundled `desktop/macos/Runner/runtime-acquisition-config.json` در checkout فعلی دقیقاً `{}` است. `RuntimeAcquisitionConfigResource.read`، برای جلوگیری از trust configuration ناقص، شیء JSON خالی را رد می‌کند؛ `AppDelegate` در این حالت `MYAGENT_RUNTIME_ACQUISITION_CONFIG` را به Backend فرزند نمی‌دهد. Candidate provider علاوه‌براین به نسخهٔ app معتبر و config غیرخالی نیاز دارد.

حتی پس از تأمین config واقعی و بازبینی‌شده، provider فقط checkpoint موجود را با `RuntimeManifestReplayStateOwner.open_existing()` باز می‌کند. این owner صریحاً state را هنگام startup یا review provision نمی‌کند، و در مسیر packaged app ممیزی‌شده فراخوانی productionای برای `provision()` پیدا نشد؛ provisioning فعلی در acceptance/debug tooling است. بنابراین trust root/endpoint و first-run replay-state provisioning باید هر دو در مسیر release-controlled حل شوند. هیچ‌یک نباید با کلید آزمایشی، endpoint حدسی یا auto-initialize در review دور زده شود.

نتیجهٔ فعلی: signed catalog review در packaged app fail-closed است و candidate نصب‌پذیر/قابل‌دریافت ارائه نمی‌کند. این finding به شکاف portable offline bundle (section 27) اضافه می‌شود؛ CUI-1 همچنان **PARTIAL** و CUI-104 **BLOCKED** است.

## 29. تصمیم معماری — Offline Bundle بدون امضای MYAGENT (2026-12-18)

این بخش بندهای قدیمی قرارداد را که برای ComfyUI امضای Runtime Manifest v2 را الزام می‌کردند، برای مسیر portable offline bundle جایگزین می‌کند. این تغییر فقط به ComfyUI و همین source kind محدود است؛ قرارداد trust برای سایر Runtimeها تغییر نمی‌کند.

### 29.1 مدل اعتماد

- بسته ComfyUI می‌تواند بدون Ed25519 signature یا Signed Release متعلق به MYAGENT بررسی و نصب شود.
- `manifest.json` یک سند محلی و **غیرقابل اعتماد** است. هیچ‌یک از فیلدهای آن به‌تنهایی publisher authentication، اصالت upstream، سلامت کد یا بی‌خطر بودن بسته را اثبات نمی‌کند.
- SHA-256 و اندازه هر artifact و خود archive باید قبل از مصرف و دوباره پیش از نصب بررسی شوند. این کنترل‌ها integrity نسبت به manifest انتخاب‌شده را اثبات می‌کنند، نه اصالت manifest یا ناشر را.
- UI و API باید صریحاً `publisher_identity_verified=false` و `signed_candidate_bound=false` را اعلام کنند و هیچ badge یا wording معادل Verified Publisher نمایش ندهند.
- نصب نیازمند review نسخه، commit، target، Python ABI، تعداد/حجم artifactها، fingerprint و هشدار عدم تأیید ناشر، سپس Consent یک‌باره و candidate-bound کاربر است.
- این مسیر هیچ‌گاه به‌طور ضمنی به signed-manifest mode یا online resolver fallback نمی‌کند.

### 29.2 Bundle schema و verifier

- archive فقط شامل `manifest.json` و artifactهای دقیقاً فهرست‌شده زیر `artifacts/` است؛ `manifest-envelope.json` برای این source kind الزامی نیست و در صورت وجود نیز باید رد شود تا دو مدل اعتماد مبهم نشوند.
- Manifest باید schema version، runtime ID، upstream repository/version/commit، target، CPython ABI، entrypoint، source inventory، wheel inventory، package versions، exact member paths، sizes و SHA-256ها را bind کند.
- JSON با duplicate-key rejection، UTF-8 strict، محدودیت اندازه و schema exact parse می‌شود.
- ZIP با allowlist دقیق memberها، منع absolute/traversal/backslash/duplicate/directory/symlink/special/encrypted members، محدودیت تعداد/اندازه/expanded bytes و کنترل نسبت فشرده‌سازی بررسی می‌شود.
- هیچ member پیش از پایان کامل verification استخراج یا اجرا نمی‌شود. پس از verification نیز استخراج فقط در staging خصوصی با no-follow/exclusive writes انجام می‌شود.
- fingerprint قطعی از canonical manifest bytes، inventory مرتب‌شده و archive digest ساخته می‌شود؛ fingerprint هویت بسته است، نه امضای ناشر.

### 29.3 Managed Runtime integration

- source kind اختصاصی `comfyui_offline_bundle` به‌کار می‌رود تا محدودیت‌های فعلی `offline_bundle` مخصوص Diffusers تغییر معنایی پیدا نکنند.
- Registry record باید bundle fingerprint/SHA/size، ComfyUI source commit، Python version و package-set fingerprint را ذخیره کند؛ هیچ manifest sequence یا manifest SHA امضاشده‌ای جعل نمی‌شود.
- Candidate و Consent identity باید دقیقاً runtime/version/target/source kind/bundle fingerprint/archive SHA را bind کنند. هر تغییر در bundle، candidate تازه و consent تازه می‌خواهد.
- Installer فقط از artifactهای verify‌شده داخل همان archive استفاده می‌کند؛ هیچ PyPI/GitHub/Hugging Face access، pip index، dynamic resolver یا shell آزاد در فاز نصب مجاز نیست.
- Runtime تا عبور از dependency closure، ABI، license/SBOM، offline install و probeهای target-specific به‌صورت `installable=false` باقی می‌ماند. تغییر trust model به‌تنهایی این gateها را نمی‌بندد.

### 29.4 مرز امنیت و محصول

این مدل برای کاربری است که آگاهانه یک bundle محلی را وارد می‌کند و به منبع آن اعتماد می‌کند. چون ناشر از طریق ریشه اعتماد مستقل احراز نمی‌شود، محصول نباید این مسیر را در برابر bundle مخرب هم‌سطح release امضاشده معرفی کند. Consent صریح جایگزین sandbox، malware scanning یا publisher authentication نیست. Custom Nodeها، workflowها و مدل‌های کاربر همچنان خارج از Base Runtime و تابع ADR-147 هستند.

### 29.5 وضعیت اجرا

این تصمیم معماری تأیید شده است؛ implementation verifier، candidate/consent، registry، installer، API و Desktop wiring باید در batchهای جداگانه انجام و با تست محلی توسعه‌دهنده اعتبارسنجی شوند. تا آن زمان مسیر ComfyUI همچنان غیرقابل نصب است و هیچ PASS یا installability جدیدی ادعا نمی‌شود.

### 29.6 Initial unsigned verifier schema

The first verifier implementation is `backend/agent/inference/comfyui_unsigned_offline_bundle.py`; it is deliberately separate from the legacy signed-catalog verifier. Its version-1 manifest uses an exact-key schema: `schema_version`, `runtime_id`, `upstream_repository`, `upstream_version`, `upstream_commit`, `target`, `python_abi`, `entrypoint`, and `artifacts`. The only accepted identity is `comfyui`, upstream `comfyanonymous/ComfyUI`, target `{os: darwin, architecture: arm64, accelerator: metal, abi: macos-arm64}`, CPython ABI `cp313`, and entrypoint `main.py`. Each artifact has exactly `path`, `kind`, `package_name`, `package_version`, `size_bytes`, and `sha256`; members are exactly `manifest.json` plus the listed artifact paths.

The verifier rejects duplicate JSON keys, schema extensions, unsupported compression/encryption, duplicate or unsafe ZIP paths, links/special members, unlisted members, oversized expansion and excessive compression ratios. It hashes the archive and each artifact without extracting or executing content. The returned trust flags are always `publisher_identity_verified=false` and `signed_candidate_bound=false`. This schema is an initial code contract and is not yet connected to candidate/consent or installation; changes require a versioned schema decision rather than permissive parsing.

### 29.7 Verifier regression coverage

The focused verifier suite additionally exercises ZIP symlink members and encrypted-member flags. These are rejection tests for the archive boundary, not evidence that a bundle is installable. The verifier remains a pre-extraction integrity gate only; the consent identity, durable archive store, candidate re-resolution and offline installer are separate required controls.


### 29.8 Durable unsigned archive and candidate boundary

`comfyui_unsigned_offline_bundle_store.py` now provides a private content-addressed archive store separate from the Diffusers store. Import copies the selected regular file through no-follow descriptors, verifies its detached SHA-256 and stable file identity, publishes it without overwriting an existing digest entry, enforces bounded store capacity and re-runs the strict ComfyUI verifier on retrieval. `comfyui_unsigned_offline_bundle_candidate.py` re-verifies the stored archive and derives a deterministic candidate fingerprint bound to upstream version/commit, target, Python ABI, artifact inventory, bundle fingerprint and archive digest. It always reports `publisher_identity_verified=false`, `signed_candidate_bound=false` and `installable=false`. This is an initial backend slice only: RuntimeConsentIdentity, review endpoint/session, final offline installer and Desktop wiring are not yet connected; no install action is exposed by these modules.


### 29.9 Consent/API integration for unsigned ComfyUI archives

The unsigned ComfyUI path now has a dedicated local review endpoint, `comfyui-unsigned-offline-bundle-review`, and a source-specific `comfyui_offline_bundle` consent identity. The identity binds the upstream repository, immutable upstream commit, ComfyUI version, macOS arm64/Metal target, CPython 3.13, bundle fingerprint and archive SHA-256/size. It is persisted and reconstructed through an exact schema branch; the Diffusers `offline_bundle` identity remains unchanged. Provider review imports into the ComfyUI-specific content-addressed store and re-resolves the exact stored digest before a decision. Review output explicitly states publisher identity and signed-candidate binding are false. Approval remains rejected until dependency closure, license/SBOM review and OS-enforced offline execution are proven; no ComfyUI installer or Desktop local-ZIP picker is claimed by this increment.


Desktop now exposes a local ZIP picker for this review path and validates the returned unsigned identity before presenting it. The UI keeps the approval/install action disabled while the remaining execution prerequisites are absent. This is intake/review UX, not installation.


### 29.10 Direct offline installer archive binding (2026-12-19; validation pending)

The existing direct upstream Desktop acquisition/install path now carries the acquisition response's archive SHA-256 into the install request. The Backend requires that digest, the installer checks it before parsing the bundle and re-hashes the archive before atomic runtime publication. Outer ZIP processing rejects duplicate, unsafe, encrypted, symlink and unlisted members; enforces bounded expansion and wheel inventory; and streams source/wheel payloads while checking their declared size and SHA-256. This is integrity hardening of the direct offline path, not publisher authentication or a substitute for CUI-104. Local tests/static checks and a physical macOS install have not been run for this increment; no PASS is claimed. Dependency closure, license/SBOM, MPS and runtime readiness remain open.
\n\n### 29.11 Core source layout preflight (2026-12-19; validation pending)\n\nBefore creating the virtual environment or installing any wheel, the direct offline installer requires the extracted pinned ComfyUI source tree to contain regular `requirements.txt`, `main.py`, and `nodes.py` files plus the `comfy/` directory. Missing core layout fails with `comfyui_source_archive_incomplete`. Regression coverage includes a deliberately incomplete source archive. This preflight is not a dependency-closure or runtime-readiness proof; the installer remains subject to all CUI-104 and runtime acceptance gates.\n

### 29.12 Source archive extraction hardening (2026-12-19; local validation pending)

The direct upstream source ZIP extractor no longer delegates extraction to `ZipFile.extractall()`. It preflights the complete member inventory, requires a single top-level source directory, rejects absolute/traversal/backslash paths, duplicate and case-fold-colliding paths, encrypted entries, symlinks and all non-regular/non-directory member types, and enforces per-member/aggregate expansion and compression-ratio bounds. Files are streamed through exclusive-create handles and checked against their declared uncompressed sizes. File/directory ancestor conflicts are rejected before extraction. The extracted tree is then checked for the required Core layout (`requirements.txt`, `main.py`, `nodes.py`, `comfy/`).

This hardens archive parsing and extraction; it does not establish publisher identity, dependency closure, license/SBOM completeness, successful offline install, runtime startup, MPS inference or OS-enforced network isolation. Local tests and static checks are pending.


### 29.13 Post-install dependency and MPS qualification (2026-12-19; local validation pending)

After the offline wheel installation completes and before runtime publication, the installer now runs the venv's `pip check` and a bounded interpreter probe that imports `torch` and `torchvision`, then requires both `torch.backends.mps.is_built()` and `torch.backends.mps.is_available()`. A failed MPS probe aborts publication with `comfyui_mps_qualification_failed`; the stage is removed and no runtime directory is published. Progress phases expose dependency validation and MPS qualification. Regression coverage asserts that both checks are part of the install command sequence.

This is a target-host install-time gate, not evidence that the current bundle passes it. It also does not constitute a real model inference test or establish publisher identity, license/SBOM approval, or OS-enforced deny-network execution. Local validation remains pending.

### 30. Direct official-source bundle acquisition repository identity

The direct ComfyUI offline acquisition path MUST resolve the immutable source commit from the official repository `Comfy-Org/ComfyUI` using its GitHub Commits API endpoint and MUST download the source archive from the matching `codeload.github.com/Comfy-Org/ComfyUI` repository path. The generated `myagent.comfyui.offline-bundle.v1` manifest records `https://github.com/Comfy-Org/ComfyUI`; installation MUST reject a different repository identity. This direct-downloader manifest is distinct from the legacy unsigned-verifier v1 schema in §29.6 and does not mutate that schema or its persisted consent identity.

The source repository owner migration removes the need for an MYAGENT-signed release. It does not make publisher identity authenticated: the application reports that limitation accurately and retains archive SHA-256 binding, exact inventory checks, bounded ZIP extraction, dependency postconditions and target qualification. Installation from the completed bundle performs no network access.

### 31. Direct acquisition interpreter and Ruff follow-up

The direct ComfyUI acquisition/install helper currently requires CPython 3.13 on macOS ARM64. This is a target-runtime constraint, not a requirement that the MYAGENT Backend's developer virtualenv use the same Python version. Do not change the gate to CPython 3.14 solely because the local Backend virtualenv reports 3.14.6. CUI-104 has not yet finalized the ComfyUI ABI or proven complete binary-wheel closure and MPS support; retain the explicit fail-fast gate until target-runtime evidence justifies a version change.

### 32. Durable acquisition progress and Desktop handoff (2026-12-19; validation pending)

The official direct-source acquire endpoint MUST start a durable RuntimeInstallOperationManager operation and return HTTP 202 with an opaque operation ID. Desktop MUST poll the existing authenticated operation status endpoint and MAY use the existing cooperative cancel endpoint. Public operation snapshots MUST NOT expose local filesystem paths.

Progress stages include `validating`, `downloading_source`, `extracting`, `downloading_dependencies` and `staging`. For the source ZIP, Backend reports received bytes and the upstream Content-Length only when the header is a valid bounded integer. Desktop may calculate a percentage only when total is known. The current pip subprocess is non-TTY and does not provide a reliable total transfer size; dependency acquisition therefore reports bounded output activity and uses an indeterminate indicator. It MUST NOT synthesize a percentage from elapsed time, package counts or arbitrary output-line counts.

After the operation reaches completed, Desktop calls the dedicated acquisition-result endpoint. Backend derives the expected bundle path from the managed storage root and immutable revision, verifies that the bundle and parent are not symlinks, checks the declared size bound and re-hashes the complete archive before returning the path to the authenticated local Desktop. The operation's persisted result contains only the revision, digest, wheel count and size, not the local path.

Cooperative cancellation is checked during source streaming and while the pip child runs. The pip process is terminated and then killed after a bounded grace period if necessary. A Backend restart marks the operation interrupted under the existing durable-operation recovery contract; the network transfer is not resumed automatically.

This is progress/reporting and lifecycle integration only. It does not authenticate the upstream publisher or close CUI-104 dependency closure, license/SBOM, offline installation, startup/API or MPS qualification. Local validation is pending.
