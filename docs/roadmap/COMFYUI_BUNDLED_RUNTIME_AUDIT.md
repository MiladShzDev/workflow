

## 45. Installed entrypoint compatibility (2026-12-19; validation pending)

The offline installer now emits `<runtime-root>/main.py`, a fixed Python shim delegating to `<runtime-root>/ComfyUI/main.py`. This aligns the installed package with `build_comfyui_process_launch_plan`, which passes the root-level entrypoint to the registered `venv/bin/python`. Added an integration regression for the resulting layout and generated Python syntax using a digest-valid fixture bundle and mocked venv/pip subprocess calls. The test is committed but not executed here. Product Driver composition, full runtime qualification and macOS end-to-end validation remain open.
# ممیزی فنی نصب آفلاین ComfyUI — CUI-1

**Contract ID:** `myagent.comfyui-bundled-runtime-installation.v1`  
**Audit scope:** CUI-101 تا CUI-105  
**Branch:** `main`  
**Audit baseline:** `9575ae2b8c0b7dc46c5577be74fee63f520da5be`  
**Upstream ComfyUI:** `Comfy-Org/ComfyUI`  
**Pinned source:** `0.46.4` / `4fcb66254e833ef1f22a81f8bcdd033b57579618`  
**Result:** ممیزی معماری تکمیل شد؛ ساخت dependency closure برای target رسمی هنوز مسدود است. هیچ target یا candidate نصب‌پذیری تأیید نشده است.

## 1. نتیجه اجرایی

در مخزن، چند زیرساخت ComfyUI وجود دارد، اما هیچ مسیر end-to-end برای نصب Runtime پایه ComfyUI از یک بسته آفلاین وجود ندارد. Source acquisition موجود فقط درخت Source را به‌صورت فایل‌های منفرد دریافت و hash آن‌ها را بررسی می‌کند. نصب‌کننده ComfyUI موجود برای Custom Nodeها است و نباید به‌عنوان نصب‌کننده Runtime پایه استفاده شود.

در نتیجه، CUI-1 یک نتیجه fail-closed دارد: **هنوز هیچ target پشتیبانی‌شده upstream یا candidate نصب‌پذیر ComfyUI اثبات نشده است.** تصمیم محصولی بعدی در بخش 10، Target بسته اولیه را macOS 15+ / Apple Silicon (ARM64) تعیین کرده است. این انتخاب صرفاً دامنه build/audit را مشخص می‌کند و به‌تنهایی سازگاری Python/ComfyUI یا قابلیت نصب را اثبات نمی‌کند.

Audit تکمیلی source در sections 36–37 دو ناسازگاری اضافه را ثبت می‌کند: ABI candidateهای CPython 3.13/3.12 با Backend محلی CPython 3.14.6 هم‌خوان نیست و Managed ComfyUI adapter فقط Linux x86_64/CUDA است. همچنین مسیر signed-manifest فعلی فایل‌ها را حین approval آنلاین می‌گیرد؛ portable offline bundle/import برای ComfyUI ندارد.

## 2. CUI-101 — ممیزی وضع موجود

### 2.1 Source acquisition و inventory

فایل‌های مرتبط:
- `backend/agent/inference/comfyui_runtime_source.py`
- `backend/agent/inference/comfyui_source_inventory.json`
- `backend/scripts/generate_comfyui_source_inventory.py`
- `backend/tests/test_comfyui_runtime_source.py`

وضع موجود:
- Source به مخزن `Comfy-Org/ComfyUI`، نسخه `0.46.4` و commit ثابت `4fcb66254e833ef1f22a81f8bcdd033b57579618` pin شده است.
- Inventory دارای 1,032 فایل، مجموع 47,866,802 بایت و fingerprint برابر `0d17f0bd5869c4efbcb0d28ff994d634a27cf3b308bf80fda015d18c7164082c` است.
- Inventory مسیرهای امن و مرتب، کلیدهای JSON یکتا، تعداد/اندازه محدود و SHA-256 هر فایل را بررسی می‌کند.
- Acquirer فایل‌ها را از URL ثابت `raw.githubusercontent.com` دریافت می‌کند، redirect را نمی‌پذیرد، size و digest را کنترل می‌کند، نوشتن no-follow و cancellation/progress دارد و در پایان درخت را دوباره verify می‌کند.
- این ماژول عمداً کد دریافت‌شده را اجرا نمی‌کند، Python package نصب نمی‌کند و Runtime را فعال یا در Registry ثبت نمی‌کند.
- Generator فقط checkout تمیز با HEAD دقیق commit pin‌شده را می‌پذیرد و فایل‌های tracked regular را inventory می‌کند؛ `.github/`، `tests/` و `tests-unit/` حذف می‌شوند.

**شکاف:** این inventory، archive قابل انتقال، wheelhouse، lock وابستگی‌ها، provenance انتشار یا اثبات اصالت ناشر نیست. Acquisition فعلی به شبکه نیاز دارد و جایگزین bundle آفلاین نیست.

### 2.2 تفکیک Custom Node از Runtime پایه

فایل‌های `comfyui_package_installer.py`، `comfyui_package_verifier.py`، `comfyui_catalog.py` و `comfyui_umrp_service.py` برای admission، consent و دریافت/اعتبارسنجی درخت‌های Custom Node هستند. آن‌ها Runtime پایه ComfyUI یا Python dependency environment را نصب نمی‌کنند.

طبق ADR-147، محیط ComfyUI، مدل‌ها، workflowها و Custom Nodeهای انتخابی کاربر user-owned باقی می‌مانند. Trusted Local برای اجرای Custom Nodeهای ثالث opt-in صریح می‌خواهد و sandbox، منع خروج شبکه یا محدودیت فایل‌سیستم فراهم نمی‌کند. نصب Runtime پایه توسط MYAGENT یک مسیر مدیریتی جدا و اختیاری است؛ نباید مسیر user-owned را محدود یا جایگزین کند.

### 2.3 API، Installer، Registry، Consent و عملیات

- `comfyui_execution_api.py` و سرویس‌های Product، اجرای workflow روی process محلیِ verify‌شده را مدیریت می‌کنند؛ endpoint نصب bundle یا ساخت Runtime نیستند.
- در `RuntimeManifestV2Installer` راهبردهای source-specific برای OpenVINO، MLX-LM، Diffusers و stable-diffusion.cpp وجود دارد؛ راهبرد نصب ComfyUI وجود ندارد.
- `ManagedRuntimeRegistry` از source kindهای `signed_manifest_v2`، `direct_upstream_pypi`، `offline_bundle` و `direct_upstream_release` پشتیبانی می‌کند؛ source kind و metadata اختصاصی ComfyUI تعریف نشده است.
- `RuntimeConsentDecisionStore` هویت candidate و تصمیم یک‌باره را برای همین source kindهای موجود bind می‌کند؛ ComfyUI base-runtime identity ندارد.
- `RuntimeInstallOperationManager` عملیات را در SQLite پایدار، قابل مشاهده و قابل لغو می‌کند. پس از restart، عملیات non-terminal قدیمی به failed تبدیل می‌شود؛ این رفتار recovery/reconciliation است، نه resume خودکار اجرای installer.
- قفل نصب، staging خصوصی، publication marker، rename اتمیک و Registry transaction در Installer موجودند و نقاط reuse هستند؛ strategy و metadata ComfyUI هنوز باید به همان lifecycle افزوده شوند.

### 2.4 Desktop و کاتالوگ موتورهای Bundled

- `desktop/assets/inference_engines/runtime_engine_catalog.json` شامل 31 ورودی است. ComfyUI با repository برابر `Comfy-Org/ComfyUI` و runtime ID برابر `comfyui` ثبت شده، اما `install_supported=false` است.
- `desktop/assets/inference_engines/bundled_engines_manifest.json` فقط چهار native engine یعنی llama.cpp، ONNX Runtime، MLC LLM و whisper.cpp را در bundle تعریف می‌کند؛ ComfyUI در آن نیست.
- target این native manifest برابر macOS/arm64، حداقل macOS 15.0 و distribution از نوع application bundle است. Policy آن نیز runtime catalog/download را غیرفعال می‌کند.
- صفحه `bundled_inference_engines_section.dart` کارت‌ها را از catalog می‌سازد و مسیرهای عمومی candidate/install را نمایش می‌دهد؛ ثبت نام ComfyUI در catalog به‌تنهایی آن را قابل نصب نمی‌کند.

**نتیجه CUI-101:** ممیزی Source، API، Installer، Registry، consent، durable operations و Desktop card انجام شد. زیرساخت‌های مشترک قابل استفاده‌اند، اما مسیر ComfyUI base-runtime هنوز وجود ندارد.

## 3. CUI-102 — مقایسه مسیرهای نصب موجود و نقاط reuse

| حوزه | Diffusers | stable-diffusion.cpp | نتیجه برای ComfyUI |
|---|---|---|---|
| ورودی | Python wheelhouse و offline ZIP با manifest مستقل | asset رسمی GitHub Release | ComfyUI به Source pin‌شده و wheelhouse target-specific نیاز دارد؛ ترکیب هر دو الگو لازم است. |
| هویت | bundle fingerprint، target، CPython/ABI و inventory دقیق wheelها | release/tag/asset/target و digest | هویت ComfyUI باید هم Source و هم dependency closure را bind کند. |
| نصب | venv و pip فقط با `--no-index --no-deps`، سپس `pip check` | استخراج archive و executable probe | الگوی wheelhouse از Diffusers مناسب‌تر است؛ native archive installer به‌تنهایی کافی نیست. |
| امنیت archive | verifier با exact member set، duplicate/path/type و digest checks | extractor با سقف entry/size، traversal و link checks | سیاست archive باید طبق قرارداد ComfyUI یکپارچه و صریح باشد؛ extractor فعلی stable-diffusion.cpp بعضی symlinkهای امن TAR را materialize می‌کند، درحالی‌که قرارداد ComfyUI رد همه symlinkها را می‌خواهد. |
| انتشار | staging، marker، lock و Registry موجود | staging، probe و Registry transaction | فقط lifecycle مشترک reuse شود؛ source-specific validation و metadata جدا بماند. |
| محدودیت | target بسیار محدود و macOS sandbox preflight هنوز مانع اجرای package است | binary CPU target؛ بدون Python closure | هیچ‌یک به‌تنهایی target یا سازگاری ComfyUI را اثبات نمی‌کند. |

### الگوهای قابل reuse

1. Diffusers: schema نسخه‌دار manifest، canonical fingerprint، dependency closure صریح، wheel inventory دقیق، builder تکرارپذیر، ZIP round-trip verification و نصب pip آفلاین بدون resolver.
2. stable-diffusion.cpp: acquisition مبتنی بر release allowlist، کنترل redirect/host، digest مقایسه‌شده با publisher digest در صورت وجود، سقف منابع archive، staging و probe محدود shell-free.
3. Managed Runtime مشترک: candidate-bound consent، durable operation، lock، staging ownership، publication marker، atomic rename و Registry transaction.
4. Desktop: مدل کارت و عملیات عمومی موجود؛ پس از افزودن candidate معتبر و API واقعی می‌تواند reuse شود.

### الگوهایی که نباید کورکورانه reuse شوند

- target و root packageهای Diffusers (Torch/Diffusers/Transformers/Accelerate) قرارداد وابستگی ComfyUI نیستند.
- native archive path مربوط به stable-diffusion.cpp، Python runtime و dependency closure را مدیریت نمی‌کند.
- نصب‌کننده Custom Nodeهای ComfyUI برای نصب Core Runtime طراحی نشده است.
- sandbox/macOS-specific assumptions از مسیر Diffusers نباید به ComfyUI یا Trusted Local تعمیم داده شوند.

## 4. CUI-103 — ماتریس target و Python

### شواهد قطعی فعلی

| مشخصه | شواهد مخزن/Upstream | نتیجه |
|---|---|---|
| Desktop native bundle | macOS arm64، حداقل macOS 15.0 | فقط target بسته native موجود؛ تأیید ComfyUI نیست. |
| ComfyUI source | نسخه 0.46.4، commit ثابت فوق | pin منبع تأیید شده است. |
| Python | `pyproject.toml` در commit pin‌شده: `requires-python >=3.10` | حداقل نسخه اعلام شده؛ upper bound یا ABI رسمی ندارد. |
| Python ABI | در source inventory یا runtime catalog برای ComfyUI تعیین نشده | نامشخص؛ CPython 3.14/cp314 را نمی‌توان از Diffusers قرض گرفت. |
| OS/architecture/backend | ComfyUI requirements به‌تنهایی target واحد تعیین نمی‌کند؛ Torch/Torchvision و accelerator stack target-specific هستند | هیچ target رسمی ComfyUI در مخزن اثبات نشده است. |
| Hardware | در کاتالوگ ComfyUI حداقل RAM/VRAM یا accelerator qualification ثبت نشده است | نامشخص؛ از روی نام engine حدس زده نمی‌شود. |

**نتیجه ممیزی upstream:** در Source و اسناد مخزن، target رسمی ComfyUI به‌همراه ABI و hardware floor قابل تأیید نبود. **تصمیم محصول بعدی:** Target اولیه برای ساخت Managed Bundle روی macOS 15+ / Apple Silicon (ARM64) تثبیت شد؛ این تصمیم target upstream را certify نمی‌کند. در زمان این checkpoint، CPython 3.12 نامزد نخست موقت بود؛ بخش 11 candidate جاری را CPython 3.13 و CPython 3.12 را fallback مقایسه‌ای تعیین می‌کند.

## 5. CUI-104 — وضعیت dependency closure و مجوزها

در `requirements.txt` مربوط به commit pin‌شده، چند وابستگی دقیق pin شده‌اند، اما بخش مهمی از زنجیره بازه‌ای یا بدون version است. از جمله:

- بدون pin: `torch`، `torchsde`، `torchvision`، `einops`، `tokenizers`، `sentencepiece`، `pyyaml`، `scipy`، `tqdm`، `psutil`، `alembic`، `filelock`، `requests` و `blake3`.
- دارای range: `numpy>=1.25.0`، `transformers>=4.50.3`، `safetensors>=0.4.2`، `aiohttp>=3.11.8`، `yarl>=1.18.0`، `Pillow>=10.1.0`، `SQLAlchemy>=2.0.0`، `av>=17.0.0` و چند dependency اختیاری.
- pinهای مشخص موجود شامل frontend package، workflow templates، embedded docs، `comfy-aimdo==0.6.0` و `comfy-kitchen==0.2.41` هستند.
- `manager_requirements.txt`، `comfyui_manager==4.2.2` را جداگانه تعریف می‌کند؛ این جزء نباید بدون تصمیم محصولی به Core Runtime bundle اضافه شود.

این فایل‌ها یک lock قابل نصب آفلاین نیستند. تا زمانی که target و CPython/ABI تعیین نشده، resolver نمی‌تواند closure نهایی و reproducible برای هر target تولید کند. باید wheelهای binary/native، markerها، transitive dependencies، مجوز هر distribution، حجم کل و دسترس‌پذیری wheelها روی target واقعی بررسی شوند. نصب با resolver آنلاین یا fallback به PyPI پس از شروع نصب ممنوع است.

فایل `LICENSE` در Source pin‌شده، GNU GPL نسخه 3 را اعلام می‌کند. توزیع bundle باید با تعهدات GPL-3.0، نگهداری متن مجوز و بررسی Corresponding Source/تغییرات احتمالی سازگار باشد. مجوز همه dependencyها نیز باید جداگانه در SBOM و notices بررسی شود؛ این ممیزی جایگزین بررسی حقوقی نیست.

**وضعیت CUI-104: BLOCKED.** dependency closure نهایی ساخته یا تأیید نشده است؛ هیچ wheelhouse یا artifact انتشار در این Batch تولید نشده است.

## 6. CUI-105 — release source، امضا و trust root

- Source acquirer فعلی از URLهای immutable commit در `raw.githubusercontent.com` استفاده می‌کند و SHA-256 فایل‌ها را با inventory داخل Repository مقایسه می‌کند. این integrity check نسبت به inventory است و به‌تنهایی publisher authentication یا امضای release نیست.
- Runtime Manifest v2 موجود، معماری مناسب مخزن برای trust است: manifest امضاشده Ed25519، target دقیق، artifact URL/size/SHA-256، dependency edges، license، source revision و provenance را bind می‌کند.
- با این حال، قرارداد Trusted Runtime Catalog صریحاً می‌گوید production private signing key، artifact host/endpoint تأییدشده، signed release payload، public trust configuration بسته‌بندی‌شده و replay checkpoint تولیدی در Repository موجود نیست.
- مسیر Direct Upstream GitHub Release فقط برای repositoryهای allowlist‌شده موجود طراحی شده و ComfyUI در adapterهای فعلی آن ثبت نشده است.
- SHA-256 محلی یا fingerprint مانیفست جای امضای ناشر/ریشه اعتماد مستقل را نمی‌گیرد.

**تصمیم ممیزی:** برای ComfyUI باید از همان trust architecture مبتنی بر Runtime Manifest v2 استفاده شود، نه کلید یا سازوکار موازی. اما تا زمان تأمین و بازبینی release-owned signing key، public trust configuration، artifact endpoint/host allowlist و replay state واقعی، هیچ candidate نصب‌پذیر نباید ساخته یا نمایش داده شود. منبع upstream Source و محل انتشار bundle نهایی دو مفهوم جدا هستند.

## 7. وضعیت Taskهای CUI-1

| Task | وضعیت | نتیجه |
|---|---|---|
| CUI-101 | تکمیل | ممیزی تمام مرزهای موجود و شکاف‌های base-runtime انجام شد. |
| CUI-102 | تکمیل | reuse points و تفاوت‌های policy دو Installer مستند شد. |
| CUI-103 | تکمیل — تصمیم Target ثبت شد | Target محصول `macOS 15+ / Apple Silicon (ARM64)` تعیین شده است؛ این تصمیم جایگزین شواهد build و اثبات upstream support نیست. CPython 3.13 candidate اول و CPython 3.12 candidate مقایسه‌ای/fallback است؛ هیچ‌کدام lock نشده‌اند. |
| CUI-104 | مسدود | dependency closure به target و Python/ABI تثبیت‌شده نیاز دارد؛ هنوز wheelhouse تولید نشده است. |
| CUI-105 | تکمیل با تصمیم fail-closed | معماری پیشنهادی همان Manifest v2 است؛ مواد trust و endpoint تولیدی موجود نیستند. |

**وضعیت کلی CUI-1: PARTIAL / BLOCKED ON CUI-104.** Target محصول ثبت شده است؛ dependency closure، ABI نهایی و نصب آفلاین روی Target واقعی همچنان شرط ورود به CUI-2 هستند.

## 8. گام بعدی و validation

پیش‌نیاز شروع CUI-2:
1. تثبیت CPython minor/ABI و build قابل‌حمل روی Target مصوب macOS 15+ / Apple Silicon؛
2. تولید و ممیزی dependency closure کامل و hashشده روی همان Target؛
3. اثبات نصب آفلاین، `pip check` و probe محدود MPS/Runtime؛
4. ثبت license/SBOM و تعیین release-owned trust inputs.

این Batch فقط مستندات ممیزی را تغییر می‌دهد؛ کد اجرایی یا test suite تغییر نکرده است. تست محلی جدیدی اجرا نشده و PASS جدیدی ادعا نمی‌شود. پس از commit، validation محلی این Batch به `git diff --check` و تأیید SHA محدود است.


## 9. بازبینی تکمیلی CUI-104 — 2026-12-18

**بازبینی روی HEAD شاخه main:** `98f5a37ee0c43d6da1b027936531f0f5a1b5fca0`  
**Source مورد بررسی:** همان commit ثابت ComfyUI `4fcb66254e833ef1f22a81f8bcdd033b57579618` (نسخه `0.46.4`).

### شواهد upstream در commit ثابت

- `pyproject.toml` مقدار `requires-python = ">=3.10"` را اعلام می‌کند. این فقط حداقل نسخه است و upper bound یا CPython ABI مشخص نمی‌کند.
- مقدار `tool.pylint.master.py-version = "3.12"` در همان فایل، تنظیم ابزار lint است و نباید به‌عنوان اعلام پشتیبانی Runtime از CPython 3.12 تعبیر شود.
- `requirements.txt` شامل سه بسته frontend/workflow/docs با نسخه دقیق، چند package با نسخه دقیق، dependencyهای بدون pin نظیر `torch`، `torchvision`، `torchsde` و dependencyهای دارای range نظیر `numpy>=1.25.0`، `transformers>=4.50.3`، `aiohttp>=3.11.8`، `Pillow>=10.1.0` و `av>=17.0.0` است. این فهرست lock نیست و نسخه‌های transitive، wheel tags، markerهای محیطی و artifactهای native را تثبیت نمی‌کند.
- `manager_requirements.txt` فقط `comfyui_manager==4.2.2` را جداگانه اعلام می‌کند؛ ComfyUI Manager نباید بدون تصمیم محصولی و بررسی dependency/licensing به Base Runtime اضافه شود.
- `requirements.txt` بخشی را با عنوان non-essential dependencies جدا می‌کند؛ در closure پایه نباید این گروه را خودکار required تلقی کرد. انتخاب آن‌ها باید بر اساس قابلیت‌های محصولی مشخص و تست‌شده انجام شود.
- `LICENSE` در همان Source pin، GNU GPL-3.0 است. این موضوع نیازمند طراحی notices و بررسی Corresponding Source برای نحوه توزیع واقعی است؛ بررسی مجوز dependencyها و wheelهای binary/native نیز هنوز انجام نشده است.

### نتیجه CUI-104 پس از بازبینی

در زمان بازبینی اولیه این بخش، target محصول و CPython/ABI هنوز انتخاب نشده بود؛ بنابراین اجرای resolver و اعلام closure کامل در آن مقطع نتیجه‌ای غیرقابل اتکا بود. تصمیم محصولی بعدی در بخش 10، Target را به macOS 15+ / Apple Silicon محدود و CPython 3.12 را به‌عنوان ABI candidate مشخص کرده است. این تصمیم انتخاب wheelهای Torch/Torchvision و accelerator stack را برای audit هدفمند ممکن می‌کند، اما جایگزین closure واقعی نیست.

**CUI-104 همچنان BLOCKED است.** Target محصول در بخش 10 تعیین شده و CPython 3.12 ABI candidate است؛ گام بعدی تثبیت patch/build و توزیع Python با شواهد، سپس ساخت reproducible روی همان Target است که required و optional featureها را جدا کند، closure transitive را lock کند، wheelهای سازگار را دریافت و hash کند، نصب آفلاین و import/probe را بدون شبکه اجرا کند و SBOM/license notices را تولید کند. تا آن زمان CUI-2 و انتشار candidate نصب‌پذیر نباید ادعای تکمیل داشته باشند.

این بازبینی از فایل‌های upstream در commit immutable فوق و اسناد/کد مخزن انجام شد؛ هیچ wheelhouse یا dependency lock ساخته نشده، هیچ target پشتیبانی‌شده‌ای اعلام نشده و هیچ تست محلی اجرا نشده است.


## 10. تصمیم Target اولیه و پیش‌بررسی سازگاری — 2026-12-18

> **وضعیت تاریخی:** انتخاب Target در این بخش همچنان معتبر است؛ پیشنهاد Python 3.12 و تفسیر guidance نصب ComfyUI در این checkpoint با یافته‌های بخش 11 superseded شده‌اند. ABI candidate جاری در بخش 11 ثبت شده است.

**تصمیم صریح محصول:** Target اولیه ComfyUI Managed Bundled Runtime برابر است با:

- OS: macOS 15 یا بالاتر
- Architecture: Apple Silicon / ARM64
- Python ABI candidate: CPython 3.12 (نامزد بررسی؛ هنوز قفل نهایی نیست)

این Target دامنه محصول برای bundle اولیه است، نه ادعای اینکه upstream تمام این ماتریس را رسماً پشتیبانی/تضمین کرده است. حداقل مدل سخت‌افزاری Apple Silicon یا کف RAM/حافظه از این تصمیم استنتاج نمی‌شود. محیط‌های Native و User-Owned همچنان خارج از مالکیت Managed Runtime باقی می‌مانند.

### شواهد عمومی اولیه برای CPython 3.12 / ARM64 — checkpoint اولیه، superseded by section 11

- صفحه PyPI مربوط به torch 2.16.0 artifactهای cp312-cp312-macosx_14_0_arm64 را فهرست می‌کند؛ وجود wheel از نظر tag با CPython 3.12 و ARM64 سازگار است. PyTorch 2.16 release matrix حداقل Python را 3.11 اعلام می‌کند.
- صفحه PyPI مربوط به torchvision 0.29.2 artifact با tag py3-none-macosx_14_0_arm64 را فهرست می‌کند. مستندات Release Engineering مربوط به PyTorch توضیح می‌دهند که TorchVision 0.29 از PyTorch 2.14 به بعد ABI-stable شده است؛ این evidence اولیه برای بررسی زوج نسخه‌هاست، نه جایگزین نصب/تست واقعی.
- این checkpoint، guidance نسخه Python را به‌درستی تفسیر نکرده بود؛ بخش 11 اصلاح می‌کند که مستندات جاری ComfyUI، Python 3.13 را بسیار خوب پشتیبانی‌شده و 3.12 را fallback معرفی می‌کنند. این مستندات جاری به‌تنهایی سازگاری تمام requirements در Source pinشده 0.46.4 را اثبات نمی‌کنند.
- یادداشت انتشار PyTorch 2.15 اعلام می‌کند برای شتاب‌دهی MPS در Apple Silicon، macOS 15 یا جدیدتر لازم است. این موضوع با کف OS انتخاب‌شده هم‌راستاست؛ پیش از قفل نسخه Torch باید همین شرط در نسخه دقیق انتخابی دوباره بررسی شود.

منابع:
- https://pypi.org/project/torch/2.16.0/
- https://pypi.org/project/torchvision/0.29.2/
- https://github.com/pytorch/pytorch/blob/main/RELEASE.md
- https://github.com/Comfy-Org/ComfyUI
- https://pytorch.org/blog/pytorch-2-15-release-blog/

### وضعیت CUI-104 پس از تعیین Target

انتخاب Target، blocker نبود تصمیم پلتفرم را رفع می‌کند؛ اما dependency closure هنوز تولید نشده است. موارد زیر همچنان باید روی macOS 15+ ARM64 واقعی اثبات شوند:

1. تعیین CPython 3.12 patch/build و توزیع قابل‌حمل/قابل‌مدیریت، همراه ABI و deployment compatibility دقیق؛
2. استخراج required feature set از Source pinشده و تفکیک dependencyهای optional/non-essential و ComfyUI Manager؛
3. قفل transitive dependencyها، environment markers و تمام wheel/native artifacts؛ بررسی وجود wheelهای سازگار برای هر dependency، از جمله torchsde, av, comfy-kitchen, comfy-aimdo و سایر موارد؛
4. تعیین و pin زوج Torch/TorchVision و بررسی عملی MPS روی macOS 15+؛
5. ساخت wheelhouse با hash و SBOM، بررسی license و notices/Corresponding Source برای GPL-3.0 و تمام dependencyها؛
6. نصب از bundle در حالت network-disabled، اجرای pip check و import/probeهای محدود، و ثبت خروجی واقعی روی Target.

**نتیجه تاریخی:** Target اولیه مصوب شد و در آن زمان CPython 3.12 به‌عنوان ABI candidate موقت ثبت شد؛ این candidate در بخش 11 به CPython 3.13 تغییر یافته است. CUI-104 همچنان **BLOCKED / IN PROGRESS** است. هنوز bundle، lock، wheelhouse یا SBOM ساخته نشده و نصب آفلاین روی macOS 15+ اجرا نشده است. هیچ ادعای پشتیبانی نهایی یا validation PASS ثبت نمی‌شود.


**یادداشت وضعیت:** بخش 9 وضعیت پیش از تصمیم محصول را ثبت می‌کند. تصمیم Target در بخش 10 این بخش تاریخی را به‌روزرسانی کرده است؛ از این نقطه به بعد نبود انتخاب Target دیگر blocker نیست. blocker جاری CUI-104، تکمیل dependency closure و اثبات آن روی Target مصوب است.


## 11. CUI-104 — بررسی تکمیلی wheel availability و انتخاب ABI candidate

**Target ثابت محصول:** macOS 15+ / Apple Silicon (ARM64).  
**ABI candidate اول:** CPython 3.13 (GIL-enabled؛ free-threaded خارج از scope).  
**ABI candidate جایگزین:** CPython 3.12 (GIL-enabled).  
**وضعیت:** preliminary metadata audit complete؛ full target resolver/build and dependency closure **NOT RUN / BLOCKED**.

### 11.1 اصلاح guidance نسخه Python

بازبینی قبلی در بخش 10 عبارت «مستندات ComfyUI، Python 3.12 را توصیه می‌کنند» را بیش از حد قطعی بیان کرده بود. مستندات جاری نصب ComfyUI، Python 3.13 را «very well supported» معرفی می‌کنند و 3.12 را در صورت بروز مشکل dependency به‌عنوان fallback پیشنهاد می‌دهند؛ Python 3.14 نیز کار می‌کند اما ممکن است برخی Custom Nodeها مشکل داشته باشند. چون Custom Nodeها خارج از Base Runtime Bundle هستند، این هشدار به‌تنهایی 3.14 را رد نمی‌کند؛ بااین‌حال 3.13 انتخاب محافظه‌کارانه‌تر و نزدیک‌تر به guidance جاری است. این صفحه مستندات جاری upstream است و جایگزین تست Source pinشده 0.46.4 نیست.

### 11.2 شواهد metadata برای distributionهای شاخص

| Distribution / release evidence | شواهد artifact برای macOS ARM64 | وضعیت provenance / محدودیت |
|---|---|---|
| torch 2.15.0 | wheelهای cp313-cp313-macosx_14_0_arm64 و cp312-cp312-macosx_14_0_arm64 منتشر شده‌اند؛ نسخه 2.15 از Python 3.11 تا 3.15 پشتیبانی می‌کند. | PyPI release page برای wheelها provenance نشان نمی‌دهد؛ SHA-256 integrity به‌تنهایی publisher identity نیست. |
| torchvision 0.29.2 | wheel py3-none-macosx_14_0_arm64 موجود است؛ metadata نسخه Python 3.14.1 را exclude می‌کند، نه 3.13. | فایل بدون provenance است. upstream اعلام کرده TorchVision 0.29 نسبت به Torch 2.14 ABI-stable است و با Torch 2.15/2.16 سازگار است؛ این جایگزین تست import/ops نیست. |
| av 17.0.0 | wheel cp311-abi3-macosx_14_0_arm64 موجود است و از نظر tag برای CPython 3.13 نیز قابل‌قبول است. | release files بدون provenance؛ wheel، FFmpeg libraries را bundle می‌کند و license/codec configuration باید جداگانه بررسی شود. |
| tokenizers 0.23.3 | wheel cp310-abi3-macosx_11_0_arm64 موجود است؛ برای CPython 3.13 ABI-compatible است. | PyPI publish attestation به repository huggingface/tokenizers ارائه می‌کند؛ هنوز باید با policy و trust root محصول verify شود. |
| numpy 2.5.5 | wheel cp313-cp313-macosx_14_0_arm64 موجود است. | PyPI provenance در release metadata گزارش شده؛ نسخه نهایی resolver هنوز pin نشده است. |
| comfy-kitchen 0.2.41 | wheel py3-none-any موجود است؛ artifact انتخاب‌شده برای macOS مستقل از wheelهای Windows/Linux native است. | release بدون provenance؛ Apache-2.0. CUDA/HIP variantها نباید وارد macOS Base Runtime شوند. |
| comfy-aimdo 0.6.0 | wheel py3-none-any موجود است. | PyPI attestation به Comfy-Org/comfy-aimdo و commit منتشرکننده اشاره می‌کند؛ verify مستقل و policy review لازم است. |

منابع عمومی بررسی‌شده:
- ComfyUI installation guidance: https://github.com/Comfy-Org/ComfyUI/blob/master/docs/installation.md
- PyTorch 2.15.0 release files: https://pypi.org/project/torch/2.15.0/
- PyTorch 2.15 release compatibility/MPS: https://pytorch.org/blog/pytorch-2-15-release-blog/
- TorchVision 0.29.2 release files: https://pypi.org/project/torchvision/0.29.2/
- TorchVision 0.29 ABI statement: https://github.com/pytorch/vision/releases/tag/v0.29.0
- PyAV 17.0.0 files and ABI3 wheel: https://pypi.org/project/av/17.0.0/
- tokenizers 0.23.3 files: https://pypi.org/project/tokenizers/0.23.3/
- NumPy 2.5.5 files: https://pypi.org/project/numpy/2.5.5/
- comfy-kitchen 0.2.41 files/license: https://pypi.org/project/comfy-kitchen/0.2.41/
- comfy-aimdo 0.6.0 files/attestation: https://pypi.org/project/comfy-aimdo/0.6.0/

### 11.3 سازگاری Torch/MPS و تصمیم نسخه

PyTorch 2.15.0 دارای wheel برای CPython 3.13/3.12 روی macOS ARM64 است و release notes اعلام می‌کند MPS به macOS 15+ نیاز دارد؛ این با Target محصول هم‌راستاست. TorchVision 0.29.2 دارای wheel universal برای macOS ARM64 است و upstream سازگاری ABI آن با Torch 2.14 و نسخه‌های بعدی را اعلام کرده است. این دو release فقط artifactهای قابل بررسی در ماتریس resolver هستند؛ به‌ویژه README همان Source پین‌شده برای Apple Silicon، PyTorch nightly را توصیه می‌کند. بنابراین stable torch 2.15.0 منتخب یا تأییدشده تلقی نمی‌شود و هیچ pin نهایی انجام نشده است. ComfyUI source pinشده با این pair هنوز اجرا/آزمون نشده است.

### 11.4 مواردی که همچنان مانع بستن CUI-104 هستند

1. اجرای resolver با PEP 508 markers روی خود macOS 15+ ARM64 و CPython 3.13 واقعی؛ مقایسه نتیجه با CPython 3.12.
2. اثبات وجود wheel سازگار برای تمام required transitive dependencies، نه فقط distributionهای شاخص. هر sdist/build-from-source، wheel tag ناسازگار، dependency بدون digest یا native library نامشخص باید fail-closed شود.
3. pin کردن نسخه patch/build دقیق CPython، pip، setuptools و wheel؛ ثبت ABI و platform tags واقعی میزبان.
4. تعیین feature set پایه ComfyUI و حذف آگاهانه optional dependencies از bundle؛ manager_requirements.txt و non-essential dependencies نباید به‌صورت خودکار نصب شوند.
5. pin کردن Torch/TorchVision با آزمون ComfyUI import/startup و MPS smoke روی host واقعی؛ صرف wheel availability یا torch.backends.mps.is_available() به‌تنهایی صحت تمام operatorها را اثبات نمی‌کند.
6. ساخت lock transitive کامل با wheel filename، size، SHA-256، Requires-Python/Requires-Dist، URL، license expression و source/provenance record.
7. SBOM و license/notice review برای GPL-3.0 ComfyUI و تمام dependencies؛ به‌ویژه PyAV/FFmpeg، Torch، tokenizer، SciPy/NumPy و transitive native libraries. بررسی Corresponding Source/notice obligations باید پیش از انتشار تکمیل شود.
8. اجرای offline install از wheelhouse در network-disabled environment، pip check، import probes محدود، ComfyUI bounded startup/API health probe و MPS probe؛ این کار باید روی Target واقعی انجام شود.

### 11.5 نتیجه CUI-104

**ABI candidate اول به CPython 3.13 تغییر یافت؛ CPython 3.12 به‌عنوان گزینه مقایسه حفظ شد.** این تغییر، انتخاب نهایی Python نیست. شواهد metadata برای چند dependency مهم مثبت‌اند و blocker نامعلوم بودن availability چند بسته کلیدی را کاهش می‌دهند؛ اما full closure، wheelhouse، lock، SBOM، license approval، offline installation و MPS qualification هنوز انجام نشده‌اند.

بنابراین CUI-104 همچنان **BLOCKED / IN PROGRESS** است. هیچ wheelhouse، lockfile یا SBOM ساخته نشده و هیچ نصب یا تست محلی روی macOS اجرا نشده است. CUI-2 نباید به‌عنوان bundle installable شروع/تکمیل‌شده معرفی شود تا این gate با evidence واقعی بسته شود.


## 12. CUI-104 — ممیزی قابلیت استفاده مجدد از ابزارهای Diffusers (2026-12-18)

**HEAD مبنای بازبینی:** `6604535e81f1f70d6534f82af5f7dba59e1341f7`  
**دامنه:** بررسی ابزارهای موجود wheelhouse برای تعیین اینکه آیا می‌توانند بدون تغییر policy یا target به ComfyUI منتقل شوند.

### 12.1 یافته‌های قطعی از پیاده‌سازی موجود

- `backend/scripts/prepare_diffusers_macos_wheelhouse.py` یک builder هدفمند Diffusers است، نه ابزار عمومی Python Runtime. چهار root requirement آن به‌طور ثابت `torch==2.15.0`، `diffusers==0.43.0`، `transformers==5.24.1` و `accelerate==1.16.0` هستند.
- این builder فقط روی macOS/ARM64 و CPython حداقل `3.14.6` اجرا می‌شود؛ schema و نام artifactهای خروجی نیز صریحاً `cp314` هستند. بنابراین برای Target ComfyUI با CPython 3.13 candidate قابل استفاده مستقیم نیست.
- Resolver آن با PEP 508 environment میزبان، `pip install --dry-run --ignore-installed --only-binary=:all:` و PyPI index ثابت اجرا می‌شود؛ سپس گزارش resolver را اعتبارسنجی و wheelها را با `pip download --no-deps --only-binary=:all: --require-hashes` دریافت می‌کند. فایل wheel، metadata داخلی، tag، نسخه، Requires-Python/Requires-Dist و SHA-256 بررسی می‌شوند.
- `backend/agent/inference/diffusers_wheelhouse_contract.py` قرارداد Diffusers-specific دارد: root pinهای ثابت، سقف package/size مختص Diffusers و محدوده Python نسخه‌های 3.11 تا 3.14. این ماژول ComfyUI root requirements یا policy مستقل آن را نمی‌پذیرد.
- `backend/scripts/audit_diffusers_macos_wheelhouse.py` نیز target/schema را به macOS ARM64 و CPython 3.14 مقید می‌کند. خروجی آن SPDX 2.3، inventory مجوزها و بررسی Mach-O است؛ اما خودش صریحاً publisher identity را تأییدنشده، artifact را unsigned، license review را manual و installable را false ثبت می‌کند.

### 12.2 تصمیم reuse

**انتقال مستقیم builder، contract یا audit script مربوط به Diffusers به ComfyUI رد می‌شود.** این کار CPython 3.14 و root dependencies/metadataهای Diffusers را به‌اشتباه به قرارداد ComfyUI تحمیل می‌کند و نتیجه resolver را برای ABI candidate مصوب ComfyUI معتبر جلوه می‌دهد.

الگوهای فنی قابل بررسی برای طراحی ابزار مستقل ComfyUI عبارت‌اند از: اجرای resolver روی خود target host، binary-wheels-only، دریافت مبتنی بر hash، اعتبارسنجی metadata و wheel tags، inventory دقیق، محدودیت منابع، deterministic archive، SPDX SBOM و گزارش native Mach-O. استفاده از هر primitive مشترک فقط پس از بررسی قرارداد ورودی/خروجی و حذف وابستگی‌های Diffusers-specific مجاز است؛ این ممیزی هیچ کد یا ماژول مشترکی را برای ComfyUI تصویب یا متصل نمی‌کند.

### 12.3 گام اجرایی بعدی و gate

برای ادامه CUI-104 باید ابزار target-host مخصوص ComfyUI روی macOS 15+ / ARM64 و CPython 3.13 اجرا شود و نتیجه با CPython 3.12 مقایسه گردد. ورودی‌های root باید از Source pinشده ComfyUI و feature set پایه استخراج شوند؛ ComfyUI Manager و non-essential dependencies نباید بدون تصمیم محصولی وارد closure شوند. خروجی باید dependency graph کامل، wheel filename/tag، URL، size، SHA-256، Requires-Python/Requires-Dist، license/provenance و target interpreter/build دقیق را ثبت کند. سپس audit مستقل SBOM/native libraries، نصب آفلاین، pip check، bounded ComfyUI startup/API probe و MPS smoke لازم است.

این بررسی صرفاً ممیزی source مخزن بود. هیچ resolver مربوط به ComfyUI اجرا نشد، هیچ wheel دانلود یا نصب نشد، هیچ lock/wheelhouse/SBOM ساخته نشد و هیچ تست محلی اجرا نشد. در نتیجه **CUI-104 همچنان BLOCKED / IN PROGRESS** و CUI-1 همچنان PARTIAL است.


## 13. CUI-104 — تطبیق Python و PyTorch با Source پین‌شده و محدودیت MPS qualification (2026-12-18)

**HEAD مبنای بازبینی:** `d1372daeec090a6cca73d0439d8a722c9bd0a4e4`  
**ComfyUI Source:** `0.46.4` / `4fcb66254e833ef1f22a81f8bcdd033b57579618`  
**فایل‌های immutable بررسی‌شده:** `README.md`، `pyproject.toml` و `requirements.txt` در همان commit.

### 13.1 تعیین مجدد جایگاه Python candidateها

- در `README.md` همان commit پین‌شده، بخش Manual install صریحاً Python 3.13 را «very well supported» می‌داند و در صورت مشکل dependencyهای Custom Node، Python 3.12 را fallback معرفی می‌کند. بنابراین ترتیب candidate فعلی حفظ می‌شود: CPython 3.13 (GIL-enabled) نخست، CPython 3.12 دوم؛ هیچ‌کدام هنوز ABI نهایی نیستند.
- همان Source فقط `requires-python >=3.10` را در `pyproject.toml` اعلام می‌کند؛ این metadata حداقل نسخه است، نه تضمین ABI یا تست تمام ترکیب‌های Python/OS.
- مستندات جاری ComfyUI در صفحه System Requirements، Python 3.12 را Recommended و 3.13 را Supported با هشدار احتمال ناسازگاری برخی Custom Nodeها معرفی می‌کند. صفحه Manual Installation در Repository جاری، در مقابل، 3.13 را بسیار خوب پشتیبانی‌شده و 3.12 را fallback می‌خواند. صفحه System Requirements خودش هشدار می‌دهد ممکن است به‌روزرسانی آن با تغییرات مکرر ComfyUI همگام نباشد. برای pin نسخه 0.46.4، README همان commit شاهد version-adjacent قوی‌تری است؛ اختلاف اسناد جاری همچنان یک ریسک اکوسیستم و Custom Node محسوب می‌شود.
- Custom Nodeها در Base Runtime Bundle نصب یا مالکیت‌پذیر نیستند، اما چون محیط نصب‌شده می‌تواند بعداً میزبان Nodeهای user-owned باشد، سازگاری Python 3.13 با Nodeهای کاربر باید در readiness/admission جداگانه بماند و نباید با ادعای سازگاری Base Runtime یکی گرفته شود.

### 13.2 PyTorch روی Apple Silicon: wheel availability با توصیه upstream یکسان نیست

- README همان Source پین‌شده در بخش Apple Mac silicon، نصب PyTorch nightly و سپس نصب ComfyUI dependencies را توصیه می‌کند. این دستور با انتخاب `torch==2.15.0` از PyPI به‌عنوان یک stable release pin‌شده، معادل نیست.
- wheelهای PyPI برای `torch 2.15.0` روی macOS ARM64 و CPython 3.13/3.12 فقط امکان دریافت artifact مطابق tag را نشان می‌دهند. آن‌ها ثابت نمی‌کنند که این stable build همان build توصیه‌شده توسط دستور Apple Silicon در Source پین‌شده است، یا startup و operatorهای موردنیاز ComfyUI را بدون regression اجرا می‌کند.
- بنابراین `torch 2.15.0` و `torchvision 0.29.2` فقط نمونه‌های قابل بررسی برای resolver/compatibility matrix هستند؛ این جفت نباید به‌عنوان نسخه تأییدشده یا candidate منتخب ComfyUI در manifest/runtime catalog ثبت شود تا زمانی که انتخاب stable در برابر nightly با معیارهای محصولی، provenance، MPS و startup واقعی مقایسه شود.
- PyTorch 2.15 اعلام کرده MPS به macOS 15+ نیاز دارد؛ این با حداقل OS محصول هم‌راستاست، اما به‌تنهایی حداقل مدل Apple Silicon، کف RAM، پایداری operatorها یا کارکرد تمام مدل‌ها را اثبات نمی‌کند.

### 13.3 محدودیت شواهد MPS روی محیط مجازی

- گزارش upstream PyTorch برای نسخه 2.15، موردی را ثبت کرده که Apple paravirtual GPU در macOS GitHub-hosted runners توسط MPS شناسایی نمی‌شود، درحالی‌که GPU سخت‌افزاری واقعی Apple Silicon موضوع متفاوتی است. در نتیجه CI macOS یا VM/runner مجازی نمی‌تواند جایگزین MPS smoke روی دستگاه فیزیکی Apple Silicon شود.
- MPS acceptance باید روی دستگاه فیزیکی و Target مصوب انجام شود و حداقل شامل `torch.backends.mps.is_built()`، `torch.backends.mps.is_available()`، allocation و چند operation محدود و مرتبط با stack انتخابی باشد. سپس ComfyUI startup/API health probe و آزمون‌های محدود operator موردنیاز باید اجرا شوند. هیچ‌یک نباید مدل یا workflow کاربر را اجرا کند.
- گزارش‌های CI/VM می‌توانند برای lint، resolver و archive audit مفید باشند، اما برای MPS qualification evidence کافی نیستند.

### 13.4 اصلاح gate اجرایی CUI-104

1. CPython 3.13 همچنان ABI candidate اول و 3.12 candidate مقایسه‌ای است؛ resolver باید هر دو را روی macOS 15+ ARM64 واقعی اجرا کند و نتیجه را با markerها و wheel tags همان interpreter ثبت کند.
2. برای Apple Silicon، stable PyTorch و nightly باید به‌عنوان گزینه‌های مستقل با نسخه/build دقیق، index URL، artifact provenance و hash بررسی شوند. انتخاب نهایی نباید صرفاً از روی بزرگ‌تر بودن شماره نسخه یا وجود wheel انجام شود.
3. Torch/TorchVision باید با Source pinشده ComfyUI و feature set پایه در یک venv تمیز نصب شوند؛ import، startup، API health و MPS smoke روی دستگاه فیزیکی اجرا شوند. اگر nightly انتخاب شود، تاریخ/build identity و artifact immutability نیز باید در lock ثبت شود؛ floating/latest nightly قابل قبول نیست.
4. Python 3.13 user-owned Custom Node compatibility را نباید ضمنی تضمین کند. در صورت انتخاب 3.13، عدم سازگاری Nodeها باید خارج از Base Runtime installer و در admission/readiness مناسب منعکس شود؛ Python 3.12 fallback تنها با closure و تست مستقل قابل انتخاب است.
5. wheelhouse نهایی باید همه artifactهای دقیق را از قبل داشته باشد؛ هیچ دانلود nightly یا resolver در زمان نصب مجاز نیست.

**نتیجه:** ABI candidate ordering فعلی حفظ می‌شود، اما شواهد Torch 2.15.0 از «candidate pair هم‌راستا» به «artifact availability فقط برای مقایسه» محدود می‌شود. انتخاب stable/nightly PyTorch و MPS qualification هنوز باز است. CUI-104 همچنان **BLOCKED / IN PROGRESS**؛ هیچ dependency closure، lock، wheelhouse، SBOM یا تست روی دستگاه فیزیکی در این بازبینی تولید/اجرا نشده است.

منابع upstream:
- Pinned ComfyUI README: https://github.com/Comfy-Org/ComfyUI/blob/4fcb66254e833ef1f22a81f8bcdd033b57579618/README.md
- Pinned ComfyUI pyproject: https://github.com/Comfy-Org/ComfyUI/blob/4fcb66254e833ef1f22a81f8bcdd033b57579618/pyproject.toml
- Current ComfyUI System Requirements: https://docs.comfy.org/installation/system_requirements
- Current ComfyUI Manual Installation: https://github.com/Comfy-Org/ComfyUI/blob/master/docs/installation.md
- PyTorch 2.15 release/MPS requirements: https://pytorch.org/blog/pytorch-2-15-release-blog/
- PyTorch 2.15 virtualized macOS GPU qualification issue: https://github.com/pytorch/pytorch/issues/202529



## 14. CUI-104 — تثبیت دامنه root requirements از Source پین‌شده (2026-12-18)

**Source:** `Comfy-Org/ComfyUI`، نسخه `0.46.4`، commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`، فایل `requirements.txt`.  
**هدف این بازبینی:** تفکیک ورودی‌های مستقیم Core Runtime از dependencyهای صریحاً non-essential و اجزای خارج از Base Runtime؛ این مرحله resolver یا closure تولید نمی‌کند.

### 14.1 فهرست مستقیم Core Runtime در Source

پیش از comment مربوط به `#non essential dependencies:`، Source پین‌شده 28 requirement مستقیم دارد:

| گروه | Requirementهای مستقیم همان Source |
|---|---|
| ComfyUI release components | `comfyui-frontend-package==1.59.6`، `comfyui-workflow-templates==0.11.121`، `comfyui-embedded-docs==0.5.17` |
| ML / tensor stack | `torch`، `torchsde`، `torchvision`، `numpy>=1.25.0`، `einops`، `transformers>=4.50.3`، `tokenizers>=0.13.3`، `sentencepiece`، `safetensors>=0.4.2`، `scipy` |
| Network / serialization / utility | `aiohttp>=3.11.8`، `yarl>=1.18.0`، `pyyaml`، `Pillow>=10.1.0`، `tqdm`، `psutil`، `alembic`، `SQLAlchemy>=2.0.0`، `filelock`، `requests`، `simpleeval>=1.0.0`، `blake3` |
| Media / ComfyUI native-adjacent packages | `av>=17.0.0`، `comfy-aimdo==0.6.0`، `comfy-kitchen==0.2.41` |

این‌ها **direct roots** هستند، نه dependency closure. نسخه‌های بدون pin یا rangeدار باید توسط resolver target-host به نسخه دقیق تبدیل شوند؛ نسخه transitive، wheel tag، marker، native library و digest از این فهرست قابل استنتاج نیست.

### 14.2 گروه non-essential در Source

پس از comment صریح `#non essential dependencies:` شش requirement دیگر آمده‌اند:

- `kornia>=0.7.1`
- `spandrel`
- `pydantic~=2.0`
- `pydantic-settings~=2.0`
- `PyOpenGL>=3.1.8`
- `comfy-angle`

**تصمیم scope ممیزی:** این گروه در Base Runtime minimum bundle به‌صورت پیش‌فرض وارد نمی‌شود. هر capability یا workflow داخلی که به یکی از این موارد نیاز دارد باید در feature/capability profile جداگانه بررسی شود؛ افزودن آن به Base Runtime نیازمند evidence از import/runtime pathهای pinned source و تصمیم صریح درباره bundle scope است. این تصمیم مانع از آن نیست که ComfyUI یا یک Custom Node در آینده به آن‌ها نیاز پیدا کند؛ چنین نیازهایی نباید با نصب پایه یا readiness عمومی پنهان شوند.

### 14.3 موارد خارج از Core Runtime bundle

- `manager_requirements.txt` و `comfyui_manager==4.2.2` خارج از Core roots باقی می‌مانند؛ Manager و extension lifecycle باید مستقل و user-consented بمانند.
- مدل‌ها، workflowهای کاربر، Custom Nodeها و dependencyهای اختصاصی آن‌ها طبق ADR-147 خارج از Base Runtime هستند.
- فهرست non-essential upstream خودبه‌خود مجوز حذف/عدم پشتیبانی تمام قابلیت‌های مرتبط را نمی‌دهد؛ capability-specific dependency admission باید جداگانه ثبت شود.

### 14.4 پیامد برای resolver و release evidence

1. Resolver مستقل ComfyUI باید همین 28 direct roots را از Source pin‌شده بخواند یا ورودی معادل canonical و hash-bound تولید کند؛ hardcode کردن rootهای Diffusers ممنوع است.
2. `torch` و `torchvision` عمداً در Source بدون pin هستند. README همان commit برای Apple Silicon، PyTorch nightly را توصیه می‌کند؛ بنابراین resolver باید stable و nightly را به‌عنوان دو گزینه مجزا بررسی کند و انتخاب را با version/build identity، index/source، exact wheel URL، SHA-256 و provenance ثبت کند. `latest` شناور یا index snapshot بدون artifact immutability برای bundle قابل قبول نیست.
3. برای هر root و dependency فعال، lock باید project/version/filename/tags/Requires-Python/Requires-Dist/URL/size/SHA-256/license و provenance review status را ثبت کند. تمام dependencyهای فعال باید reachable از rootهای مصوب باشند و artifact اضافه رد شود.
4. هر sdist، build محلی، wheel ناسازگار، dependency بدون digest یا نیاز به network در install-time باید gate را fail کند؛ نصب باید فقط از wheelhouse محلی انجام شود.
5. این فهرست به‌تنهایی اثبات نمی‌کند تمام 28 root روی CPython 3.13 یا 3.12 wheel سازگار دارند. resolver واقعی باید روی هر دو interpreter در macOS 15+ ARM64 اجرا شود؛ MPS و startup qualification همچنان به دستگاه فیزیکی نیاز دارند.

**نتیجه CUI-104:** دامنه direct roots و مرز non-essential روشن‌تر شد، اما dependency closure، ABI نهایی، PyTorch build انتخاب‌شده، wheelhouse، lock، SBOM، license/provenance approval، offline install و MPS smoke هنوز تولید/اجرا نشده‌اند. CUI-104 همچنان **BLOCKED / IN PROGRESS** و CUI-1 همچنان **PARTIAL** است.

منبع immutable: https://raw.githubusercontent.com/Comfy-Org/ComfyUI/4fcb66254e833ef1f22a81f8bcdd033b57579618/requirements.txt


## 15. CUI-104 — قرارداد resolver target-host و تفکیک PyTorch macOS candidates (2026-12-18)

**Source ثابت ComfyUI:** `0.46.4` / `4fcb66254e833ef1f22a81f8bcdd033b57579618`. این بخش طراحی شواهد resolver را ثبت می‌کند؛ اجرای resolver یا انتخاب نسخه PyTorch انجام نشده است.

### 15.1 شواهد upstream برای stable در برابر nightly روی macOS

- README پین‌شده ComfyUI برای Apple Mac silicon نصب PyTorch nightly را توصیه می‌کند، اما URL دقیق index یا wheel را در همان دستور تعیین نمی‌کند و به راهنمای Apple Developer ارجاع می‌دهد.
- راهنمای جاری Apple Developer در زمان ممیزی، برای آخرین stable خود (PyTorch 2.11.0) نصب با `pip3 install torch torchvision torchaudio` را نشان می‌دهد و prerequisites آن شامل Apple silicon، macOS 14+، Python 3.10+ و Xcode Command Line Tools است. این راهنما stable عمومی PyTorch را مستند می‌کند؛ جایگزین توصیه مشخص ComfyUI 0.46.4 برای nightly نیست.
- PyTorch selector، Stable را نسخه tested/supported و Preview را buildهای nightly و کمتر آزموده‌شده توصیف می‌کند. بنابراین stable و nightly دو candidate مستقل با سطح ریسک و provenance متفاوت‌اند؛ نباید یکی را با دیگری یا با wheel availability برابر دانست.
- مثال‌های nightly مربوط به CUDA/ROCm در README پین‌شده، برای انتخاب macOS/Apple Silicon قابل استفاده نیستند. هیچ CUDA/ROCm index URL نباید به target macOS نشت کند. URL/index دقیق macOS nightly تا دریافت artifact رسمی قابل بررسی و تثبیت، باز می‌ماند.

### 15.2 الگوی resolver قابل قبول برای ComfyUI

1. Resolution باید روی خود target host یعنی macOS 15+ / ARM64 و interpreter مورد آزمون (CPython 3.13 GIL-enabled یا 3.12) انجام شود؛ گزارش cross-target به‌تنهایی ABI/marker evidence نهایی نیست.
2. Resolver candidate باید با pip install `--dry-run --ignore-installed --report <path>` و `--only-binary=:all:` یا سازوکار معادل اجرا شود. pip مستند کرده است که dry-run به‌همراه report dependency resolution را بدون نصب ثبت می‌کند؛ only-binary باعث fail شدن dependency فاقد wheel به‌جای اجرای sdist/build می‌شود. هیچ package دانلودشده در مرحله resolution نباید import یا اجرا شود.
3. Pip Installation Report یک **resolution evidence** است، نه lockfile استاندارد و نه ورودی مستقیم برای نصب مجدد. بنابراین خروجی باید به schema مستقل و canonical پروژه تبدیل شود و سپس artifactها از URL دقیق report دریافت، اندازه‌گیری و با SHA-256 محلی بررسی شوند. نصب نهایی فقط از wheelhouse آفلاین انجام می‌شود.
4. Resolver باید pip version، Python implementation/full version/SOABI، macOS version، architecture، ordered supported wheel tags، marker environment، root set، index policy، resolver arguments و timestamp/evidence identity را ثبت کند. نسخه دقیق هر artifact، filename، tags، Requires-Python، Requires-Dist، URL، byte size و digest باید از wheel metadata و byteهای دریافت‌شده cross-check شوند.
5. خروجی باید dependency graph فعال را با PEP 508 markers و extras محاسبه کند؛ تمام packageها باید از 28 root مصوب reachable باشند، و orphan/duplicate/missing dependency، direct URL ناشناخته، yanked artifact، wheel tag ناسازگار، Requires-Python ناسازگار یا sdist باعث fail-closed شود.
6. PyTorch stable و nightly باید در دو resolution مستقل انجام شوند. تا زمانی که index policy و source provenance حل نشده، ادغام indexها با `--extra-index-url` یا انتخاب بر اساس latest ممنوع است. Candidate record باید index/source، نسخه، local build identifier، filename، URL، SHA-256، size و evidence provenance را نگه دارد. nightly باید به artifact immutable تبدیل شود؛ شناسه روزانه/نسخه بدون wheel digest کافی نیست.
7. Resolution و wheel acquisition دو فاز مستقل‌اند. در acquisition فقط URLهای دقیق allowlist‌شده و hash-bound از candidate تأییدشده دانلود می‌شوند؛ هیچ resolution مجدد یا index fallback در زمان نصب آفلاین مجاز نیست.

### 15.3 مرز reuse از Diffusers

ابزار Diffusers نشان می‌دهد pip report، binary-only، metadata validation، dependency graph، SPDX و native Mach-O audit الگوهای قابل بررسی‌اند؛ اما host validator آن CPython 3.14.6+، contract آن rootهای ثابت Diffusers و audit آن URLهای `files.pythonhosted.org` را الزام می‌کند. ComfyUI به schema، root set، target validator و source allowlist مستقل نیاز دارد. استفاده مجدد مستقیم از آن‌ها ممنوع باقی می‌ماند.

### 15.4 Gateهای باز

- URL/index رسمی و دقیق PyTorch nightly مناسب macOS ARM64 و provenance آن هنوز انتخاب/تثبیت نشده است.
- stable در برابر nightly برای ComfyUI 0.46.4 روی هر دو ABI باید با wheel closure، startup و MPS مقایسه شود.
- resolver واقعی روی macOS 15+ ARM64 و Python 3.13/3.12، wheelhouse، lock، SBOM، license review، offline install و physical MPS smoke هنوز اجرا نشده‌اند.

**نتیجه:** روش resolver target-host و تفکیک resolution report از lockfile مشخص شد؛ هیچ candidate یا ABI انتخاب نهایی نشده است. CUI-104 همچنان **BLOCKED / IN PROGRESS** و CUI-1 همچنان **PARTIAL** است.

منابع:
- Pinned ComfyUI README: https://github.com/Comfy-Org/ComfyUI/blob/4fcb66254e833ef1f22a81f8bcdd033b57579618/README.md
- Apple Developer — Accelerated PyTorch training on Mac: https://developer.apple.com/metal/pytorch/
- PyTorch install selector: https://pytorch.org/get-started/locally/
- pip installation report: https://pip.pypa.io/en/stable/reference/installation-report/
- pip install CLI: https://pip.pypa.io/en/stable/cli/pip_install/
- pip download CLI: https://pip.pypa.io/en/stable/cli/pip_download/


## 16. CUI-104 — تثبیت منبع requirements و محیط اجرای resolver (2026-12-18)

### 16.1 منبع canonical برای direct roots

بازبینی `pyproject.toml` در همان commit پین‌شده نشان می‌دهد metadata پروژه شامل نام `ComfyUI`، نسخه `0.46.4`، مجوز از فایل LICENSE و `requires-python = ">=3.10"` است؛ اما بخش `[project]` هیچ `dependencies` یا optional-dependencies تعریف نمی‌کند. بنابراین برای این release، فایل `requirements.txt` منبع direct roots عملیاتی است و باید همراه commit hash و SHA-256 خود فایل در evidence ثبت شود.

تنظیم `[tool.pylint].master.py-version = "3.12"` صرفاً پیکربندی linter است و نباید به‌عنوان سقف یا تضمین سازگاری Runtime تفسیر شود. همچنین `requires-python >=3.10` حداقل metadata است، نه تضمین wheel/ABI یا سازگاری عملیاتی روی همه نسخه‌های Python. README پین‌شده، نه این metadata، منبع توصیه 3.13-first و 3.12 fallback در ممیزی فعلی است.

### 16.2 محیط resolver باید خودش reproducible باشد

1. نسخه دقیق CPython، pip، packaging، platform tag set و macOS host باید در خروجی resolution ثبت شوند. نسخه pip نباید از pip پیش‌فرض نصب‌شده روی میزبان استنتاج یا بدون pin تغییر کند.
2. اجرای resolver باید از محیط کنترل‌شده استفاده کند: پاک‌سازی متغیرهای `PIP_*`، غیرفعال‌سازی user site/config، عدم استفاده از installed packages و ثبت کامل آرگومان‌های resolution. proxy/network policy و index configuration باید به‌صورت صریح و قابل ممیزی ارائه شوند.
3. هیچ `--extra-index-url` عمومی و بدون policy مجاز نیست؛ ترکیب indexها می‌تواند انتخاب package هم‌نام از منبع غیرمنتظره را ممکن کند. Stable و Nightly باید profileهای مجزا، index allowlist مجزا و report/fingerprint مستقل داشته باشند. اگر closure نیازمند چند origin است، هر origin و priority باید پیشاپیش تصویب و در lock ثبت شود؛ resolver نباید fallback خاموش داشته باشد.
4. SHA-256 فایل `requirements.txt` پین‌شده باید بخشی از resolver input identity باشد تا تغییر root set بدون تغییر commit یا contract آشکار شود. Source inventory fingerprint فعلی به‌تنهایی جای ثبت صریح root-file digest در resolution record را نمی‌گیرد.
5. خروجی باید `pip --version`، `python -m pip --version` و `packaging` version را ثبت کند؛ خود resolver نباید pip را در حین اجرا upgrade کند یا از network self-bootstrap انجام دهد.

### 16.3 محدودیت نتیجه فعلی

این یافته‌ها قرارداد ورودی و کنترل محیط resolver را دقیق‌تر می‌کنند؛ هنوز نسخه pip مصوب، requirements digest جدید در گزارش، Python ABI نهایی، index policy برای macOS nightly، dependency closure و artifact provenance تعیین نشده‌اند. هیچ resolver target-host اجرا نشده است. CUI-104 همچنان **BLOCKED / IN PROGRESS** و CUI-1 همچنان **PARTIAL** باقی می‌ماند.

منبع immutable:
- https://raw.githubusercontent.com/Comfy-Org/ComfyUI/4fcb66254e833ef1f22a81f8bcdd033b57579618/pyproject.toml
- https://raw.githubusercontent.com/Comfy-Org/ComfyUI/4fcb66254e833ef1f22a81f8bcdd033b57579618/requirements.txt

## 17. CUI-104 — نخستین ابزار resolution روی Target واقعی (2026-12-18)

**Implementation:** `backend/scripts/resolve_comfyui_macos_dependencies.py`  
**Regression tests:** `backend/tests/test_resolve_comfyui_macos_dependencies.py`

این ابزار برای اجرای اکتشافی و جمع‌آوری evidence روی macOS 15+ / Apple Silicon ARM64 اضافه شده است؛ هنوز dependency closure نهایی یا artifact نصب‌پذیر تولید نمی‌کند.

### رفتار و guardها

- فقط CPython 3.12 و 3.13 روی Darwin/ARM64 و macOS 15+ پذیرفته می‌شود؛ هر دو candidate جداگانه باید اجرا شوند.
- Source checkout باید دقیقاً روی commit `4fcb66254e833ef1f22a81f8bcdd033b57579618` باشد. فایل `requirements.txt` با اندازه 529 بایت و SHA-256 برابر `beab5d20e69e5ead8c5fa864bf112c947207d6d370bdddcedc9d492545809a25` تطبیق داده می‌شود.
- فقط 28 direct root قبل از marker `#non essential dependencies:` خوانده می‌شود؛ Manager و non-essentialها وارد resolution پایه نمی‌شوند.
- تنها profile فعال `stable-pypi` است و index آن صریحاً `https://pypi.org/simple` است. پروفایل `nightly` عمداً با `COMFYUI_TORCH_NIGHTLY_SOURCE_NOT_APPROVED` رد می‌شود تا index و provenance رسمی macOS مشخص شوند.
- pip با `install --dry-run --ignore-installed --only-binary=:all: --no-cache-dir --report` اجرا می‌شود؛ user pip config و `PIP_*` environment حذف می‌شوند. pip upgrade/self-bootstrap انجام نمی‌شود.
- گزارش pip از نظر تعداد، URL میزبان wheel، SHA-256 metadata، نام/version و wheel tags بررسی می‌شود. report خام همراه evidence نگه داشته می‌شود.
- evidence شامل host/Python/SOABI/pip/packaging، marker environment، ordered wheel tags، root digest، index policy، resolver args و package metadata است.

### محدودیت‌های صریح

- این مرحله فقط resolution report است؛ byteهای wheel دانلود و SHA-256 واقعی آن‌ها بررسی نمی‌شوند.
- graph به‌صورت مستقل audit نشده و SBOM/license/native Mach-O review تولید نمی‌شود.
- هیچ package نصب یا import نشده؛ offline install، `pip check`، ComfyUI startup/API probe و MPS smoke اجرا نشده‌اند.
- PyPI stable صرفاً candidate مقایسه‌ای است و با توجه به راهنمای Apple Silicon در Source pin‌شده، انتخاب نهایی PyTorch محسوب نمی‌شود.
- pip/packaging نسخه ثابت release نیستند؛ نسخه دقیق در evidence ثبت می‌شود. این ابزار هنوز builder تکرارپذیر release نیست.
- این پیاده‌سازی trust، امضای Runtime Manifest v2 یا مجوز انتشار ایجاد نمی‌کند.

**نتیجه:** ابزار target-host resolver آماده اجرای محلی توسعه‌دهنده است؛ CUI-104 همچنان BLOCKED / IN PROGRESS و CUI-1 همچنان PARTIAL است. اجرای واقعی روی دستگاه، دریافت reportهای CPython 3.13 و 3.12 و بازبینی نتایج گام بعدی است.

### 17.1 تکمیل evidence محیط شبکه

Resolver نام متغیرهای proxy موجود (`HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY`/`NO_PROXY` با هر دو حالت حروف) را ثبت می‌کند، اما مقادیر احتمالا حساس آن‌ها را در evidence ذخیره نمی‌کند. مقادیر `PIP_*` و pip user config همچنان از subprocess حذف/غیرفعال می‌شوند.

### 17.2 عیب‌یابی امن resolver

در صورت شکست subprocess، resolver حداکثر 4,000 نویسه از stderr را برای تشخیص علت چاپ می‌کند و user-info موجود در URLها را redacted می‌کند. Regression test برای عدم افشای credential به مجموعه تست افزوده شده است. این diagnostic در evidence ذخیره نمی‌شود.

### 17.3 بازخورد lint/format توسعه‌دهنده

روی checkout محلی در commit 84479fd53359be4e55b403d024613fe5c580e89e، 10 تست resolver موفق شدند؛ Ruff check پنج ایراد در import ordering و context-managerها گزارش کرد و Ruff format هر دو فایل را نیازمند اصلاح دانست. کد و تست‌ها در commitهای بعدی با اصلاحات lint/format به‌روزرسانی شدند. این اصلاحات هنوز روی میزبان توسعه‌دهنده دوباره اجرا نشده‌اند؛ پذیرش کیفیت کد تا دریافت خروجی rerun باز است. هشدار pytest از anyio با نتیجه 10 passed همراه بود و failure نبود.


### 17.4 بازخورد rerun و اصلاح نهایی import ordering (2026-12-18)

توسعه‌دهنده روی HEAD `bf24375299b67c55c4c3c0a672af6f819edcc781` گزارش کرد: 10 تست موفق، Ruff format برای هر دو فایل موفق، و compileall و `git diff --check` بدون diagnostics. Ruff تنها یک finding از نوع `I001` در import block فایل تست گزارش کرد. ترتیب importها در commit `d04294f566cfc12096b6e23b206bbfbb5abcb372` اصلاح شد. rerun روی HEAD جدید هنوز دریافت نشده است؛ بنابراین lint/format و کل validation روی نسخه اصلاح‌شده پذیرفته‌شده محسوب نمی‌شوند. این تغییر test-only است و وضعیت CUI-104 را از BLOCKED / IN PROGRESS خارج نمی‌کند.


### 17.5 گزارش rerun دوم و بازچینی importها (2026-12-18)

روی HEAD `77710b59bc18962cc337c7b2682f0e81de0c1d74`، 10 تست موفق بود؛ Ruff format موفق بود؛ compileall و `git diff --check` بدون diagnostics اجرا شدند. Ruff همچنان `I001` را در import block تست گزارش کرد. ترتیب importها مجدداً در commit `82c6cd7f1dffc2de3077f2b0cf75bd88b36cf25a` بر اساس نام ماژول تغییر کرد. اعتبارسنجی روی HEAD جدید در انتظار است و هیچ پذیرش lint یا تکمیل CUI-104 ادعا نمی‌شود.

### 17.6 گزارش rerun سوم و اصلاح بر اساس diagnostic صریح Ruff (2026-12-18)

توسعه‌دهنده روی HEAD `a241c9fe74e843e676ce4690c5295162a77e7b3b` گزارش کرد: 10 تست موفق با یک هشدار غیرمسدودکننده AnyIO؛ `ruff format --check` هر دو فایل را formatted اعلام کرد؛ `compileall` و `git diff --check` بدون diagnostic بودند؛ اما `ruff check` همچنان یک finding از نوع `I001` داشت. diagnostic دقیق Ruff ترتیب صحیح را مشخص کرد: importهای مستقیم استاندارد (`json`, `tempfile`, `unittest`) پیش از importهای `from ...` قرار گیرند. این ترتیب در commit test-only `8dca3b29b174f83a82b3cc6921fee0020ebe355e` اعمال شد. rerun روی commit جدید هنوز انجام نشده و lint acceptance همچنان pending است. وضعیت CUI-104 تغییری نکرده و BLOCKED / IN PROGRESS باقی می‌ماند.


### CUI-104 resolver lint follow-up — 2026-12-18

The developer reran the focused resolver checks at `3b6a5914fdee2a578d6397a38257806f9610f6e5`: 10 tests passed, Ruff format passed, compileall and `git diff --check` emitted no diagnostics, while Ruff reported one `I001` import-order finding. The test import block was regrouped following Ruff's emitted correction in commit `24e2cd167b3fc0336c85a755c961399afa0584d4`. Revalidation on the corrected commit is pending. This lint issue does not alter the CUI-104 dependency-closure blocker.


### Resolver lint remediation checkpoint — 2026-12-18

The developer reran checks at `d48f439893c4ddafa0bc4f8da5e39436258ea59e`: 10 tests passed, Ruff format passed, compileall and diff-check emitted no diagnostics, while Ruff still reported `I001`. The standard-library import group was made contiguous in `afed948126efd7d3b27fc7074632b634c4e72cde`; revalidation is pending. No lint PASS is claimed.

## 18. CUI-104 resolver test lint follow-up

The developer's rerun at `6124479603b179a674e95820a34c0662116f8c4a` confirmed 10 focused tests passed, Ruff format passed and diff-check was clean, but Ruff still emitted one `I001`. The exact patch produced by `ruff check --select I001 --fix --diff` was applied: one extra blank line between the test module's resolver import and the `PINNED_REQUIREMENTS` constant was removed. The correction is committed on main as `16a4f5f11f3208299565132a6745371a9214a3d4`. Re-run Ruff on that HEAD is pending; this is a style-only correction and does not change the CUI-104 dependency-closure blocker.

## 19. CUI-104 resolver focused checks locally validated

The developer confirmed local validation at `0b18374875203026778ee1670321867a34a86025`: scoped Ruff passed; Ruff format reported both files already formatted; the focused suite reported 10 passed with one non-failing AnyIO deprecation warning; targeted compileall and repository-root diff-check produced no diagnostics. This closes the resolver's current focused lint/test checkpoint only. It does not establish a complete target-specific dependency closure, immutable lock, wheelhouse, SBOM, offline installation, startup/API probe or physical Apple Silicon MPS qualification. CUI-104 remains BLOCKED / IN PROGRESS.

## 20. CUI-104 — مقایسه واقعی Resolution روی CPython 3.12 و 3.13 (2026-12-18)

توسعه‌دهنده روی دستگاه فیزیکی macOS ARM64 اجرای موفق resolver برای هر دو ABI را گزارش کرد. هر دو اجرا از Source ثابت ComfyUI 0.46.4 با commit 4fcb66254e833ef1f22a81f8bcdd033b57579618 و requirements.txt با SHA-256 برابر beab5d20e69e5ead8c5fa864bf112c947207d6d370bdddcedc9d492545809a25 استفاده کردند.

| Evidence | CPython 3.12 | CPython 3.13 |
|---|---:|---:|
| نسخه CPython | 3.12.16 | 3.13.18 |
| SOABI | cpython-312-darwin | cpython-313-darwin |
| معماری / macOS | arm64 / 27.2.1 | arm64 / 27.2.1 |
| Resolver exit code | 0 | 0 |
| تعداد توزیع‌ها | 87 | 87 |
| Evidence SHA-256 | 12dbd1c3e2bf8b71af5695d92fd0cb90ca472cfc94e49612a2397f62cb81be78 | e6e4e1bb4e6f6f7ec8735ccd6419a7fcf6046252e4b5f88772674ec7096c34b2 |

مقایسه توسعه‌دهنده نشان داد:
- هیچ توزیع اضافه یا مفقودی بین دو ABI وجود ندارد.
- نسخه هر 87 توزیع یکسان است.
- فهرست Requires-Dist برای تمام بسته‌های مشترک یکسان است.
- 16 بسته Wheel filename و SHA-256 متفاوت دارند که با انتخاب artifactهای ABI-specific سازگار است؛ از جمله torch، numpy، scipy، aiohttp، pillow و چند بسته دارای extension باینری.
- نسخه‌های مهم در هر دو resolution یکسان‌اند: torch 2.16.0، torchvision 0.29.2، torchsde 0.2.6، numpy 2.5.5، scipy 1.18.1، transformers 5.27.1، tokenizers 0.23.3، comfy-kitchen 0.2.41، comfy-aimdo 0.6.0، av 19.1.0 و safetensors 0.8.0.

**تفسیر و محدودیت:** این داده‌ها ثابت می‌کنند pip در پروفایل exploratory stable-pypi برای هر دو ABI metadata resolution موفق و از نظر package/version graph یکسانی تولید کرده است؛ آن‌ها dependency closure مستقل، صحت artifact bytes، نصب آفلاین یا Runtime عملیاتی را ثابت نمی‌کنند. PyTorch stable انتخاب‌شده (2.16.0) هنوز با توصیه Apple-Silicon در README پین‌شده برای استفاده از PyTorch nightly تطبیق/توجیه نشده است. پروفایل nightly همچنان fail-closed است تا index مجاز و provenance تغییرناپذیر تصویب شود.

**تصمیم موقت ABI:** CPython 3.13 نامزد اصلی و CPython 3.12 fallback/comparison باقی می‌ماند، بر مبنای راهنمای README پین‌شده؛ هیچ‌یک هنوز ABI نهایی و locked نیست.

**گام‌های باز CUI-104:** تعیین منبع PyTorch مورد تأیید؛ دریافت Wheel bytes و اعتبارسنجی SHA-256 واقعی؛ ساخت lock و wheelhouse کامل target-specific؛ SBOM/license/native binary audit؛ نصب با شبکه غیرفعال؛ pip check، ComfyUI startup/API probe و MPS smoke روی دستگاه واقعی. CUI-104 همچنان **BLOCKED / IN PROGRESS** است.


## 21. CUI-104 — نتیجه اجرای واقعی resolver روی دو ABI (2026-12-18)

**محیط میزبان گزارش‌شده توسط توسعه‌دهنده:** macOS 27.2.1 (Build 26B131)، Apple Silicon ARM64.  
**Source ثابت:** Comfy-Org/ComfyUI 0.46.4، commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`.  
**Direct roots:** 28 ورودی از `requirements.txt` با SHA-256 برابر `beab5d20e69e5ead8c5fa864bf112c947207d6d370bdddcedc9d492545809a25`.

| Evidence | CPython 3.12 | CPython 3.13 |
|---|---:|---:|
| نسخه دقیق | 3.12.16 | 3.13.18 |
| SOABI | cpython-312-darwin | cpython-313-darwin |
| Resolver exit code | 0 | 0 |
| package count در pip report | 87 | 87 |
| Evidence SHA-256 | `12dbd1c3e2bf8b71af5695d92fd0cb90ca472cfc94e49612a2397f62cb81be78` | `e6e4e1bb4e6f6f7ec8735ccd6419a7fcf6046252e4b5f88772674ec7096c34b2` |

مقایسه گزارش‌های pip که توسعه‌دهنده اجرا کرده است:
- مجموعه نام packageها در دو ABI یکسان است؛ هیچ package اضافه/مفقودی گزارش نشده است.
- نسخه‌های 87 توزیع و metadata مربوط به `Requires-Dist` یکسان گزارش شده‌اند.
- 16 فایل Wheel از نظر filename و SHA-256 متفاوت‌اند؛ این اختلاف با artifactهای ABI-specific (برای نمونه `torch`، `numpy`، `scipy`، `aiohttp` و `pillow`) سازگار است.
- نسخه‌های کلیدی مشترک: torch 2.16.0، torchvision 0.29.2، torchsde 0.2.6، numpy 2.5.5، scipy 1.18.1، transformers 5.27.1، tokenizers 0.23.3، comfy-kitchen 0.2.41، comfy-aimdo 0.6.0، av 19.1.0 و safetensors 0.8.0.

**محدوده اثبات:** این اجراها target-host pip metadata resolution را برای هر دو ABI اثبات می‌کنند. آن‌ها ممیزی مستقل گراف dependency، دریافت یا hash verification بایت Wheelها، ثبات reproducible در اجرای مجدد، lockfile، wheelhouse، SBOM، license approval، نصب بدون شبکه، startup/API یا MPS را اثبات نمی‌کنند. `runtime_installable=false` در evidence resolver عمداً باقی می‌ماند.

**ریسک حل‌نشده PyTorch:** هر دو پروفایل از stable PyPI و torch 2.16.0 استفاده کرده‌اند؛ README پین‌شده Apple Silicon را به PyTorch nightly راهنمایی می‌کند. بنابراین این resolution هنوز انتخاب stable را از نظر upstream، provenance و عملکرد ComfyUI/MPS تأیید نمی‌کند. پروفایل nightly همچنان fail-closed است تا منبع macOS مجاز و build identity تغییرناپذیر تأیید شود.

**نتیجه CUI-1:** CUI-101، CUI-102، CUI-103 و CUI-105 از نظر audit تکمیل‌اند. CUI-104 پیشرفت target-host resolution دارد اما dependency closure و artifact qualification آن ناقص است؛ بنابراین وضعیت کلی CUI-1 همچنان **PARTIAL / BLOCKED ON CUI-104** است. CUI-2 تا تکمیل gateهای lock، wheelhouse، trust و offline install نباید به‌عنوان bundle قابل انتشار آغاز/پذیرفته شود.


## 22. CUI-104 — ابزار ممیزی مستقل dependency closure برای evidence دو ABI (2026-12-18)

برای جدا کردن «حل موفق pip» از «کامل بودن گراف وابستگی»، ابزار مستقل backend/scripts/audit_comfyui_macos_resolution.py و تست‌های آن در backend/tests/test_audit_comfyui_macos_resolution.py اضافه شدند.

این ابزار:
- فقط evidence تولیدشده توسط resolver را می‌خواند؛ هیچ wheel یا کد دانلودشده‌ای را اجرا یا دریافت نمی‌کند.
- fingerprint evidence، Source commit و digest و فهرست دقیق 28 root پین‌شده را بررسی می‌کند.
- target واقعی macOS ARM64 و CPython 3.12/3.13، marker environment و wheel tags را با محیط اجرای ممیزی تطبیق می‌دهد.
- هویت نام/نسخه/filename/URL/hash metadata هر Wheel را کنترل می‌کند و PEP 508 markerها، extras، version specifierها و reachability گراف را به‌صورت مستقل از pip ارزیابی می‌کند.
- packageهای orphan، direct-root set ناسازگار، dependency مفقود/ناسازگار و direct URL dependency را fail-closed رد می‌کند.

**مرز اثبات:** این ابزار در بهترین حالت، closure را بر اساس metadata موجود در pip resolution report ممیزی می‌کند. metadata هنوز از بایت Wheel استخراج و تأیید نشده است؛ SHA-256های report نیز publisher authentication نیستند. خروجی عمداً wheel_bytes_downloaded_and_verified=false، canonical_lockfile_created=false، offline_install_tested=false، mps_tested=false و runtime_installable=false را حفظ می‌کند. این ابزار lockfile، wheelhouse، SBOM یا مجوز انتشار تولید نمی‌کند.

فرمان اجرا روی همان target و ABI مربوط به evidence:

python backend/scripts/audit_comfyui_macos_resolution.py --evidence <resolution-evidence.json> --output <closure-audit.json>

تست‌های regression برای closure کامل با extras، dependency مفقود، orphan package، direct-root mismatch، root substitution، fingerprint tampering، target substitution، wheel tag ناسازگار، direct URL و host artifact نامجاز اضافه شده‌اند؛ **این تست‌ها هنوز در محیط محلی توسعه‌دهنده اجرا نشده‌اند**.

وضعیت CUI-104 همچنان **BLOCKED / IN PROGRESS** است. گام بعد: اجرای تست‌ها و ابزار روی هر دو evidence واقعی CPython 3.12 و 3.13، سپس بررسی اختلاف خروجی‌ها. پس از آن نیز acquisition/hash verification بایت Wheel، canonical lock، SBOM/license، نصب network-disabled، startup/API و MPS فیزیکی باز می‌مانند.


### تکمیل گیت target identity

بازبینی ابزار ممیزی، binding صریح SOABI و نسخه packaging را نیز به target gate افزود؛ ممیزی اکنون فقط روی همان CPython ABI قابل قبول است. ورودی malformed در بخش resolver نیز fail-closed رد می‌شود. تست‌های regression برای malformed resolver section و جایگزینی SOABI افزوده شده‌اند. این اصلاحات هنوز validation محلی نشده‌اند.


## 23. CUI-104 — اصلاح fixture ممیزی پس از اجرای محلی ناموفق (2026-12-18)

اجرای توسعه‌دهنده روی checkout محلی با Python 3.14.6، برای `backend/tests/test_audit_comfyui_macos_resolution.py` نتیجه `5 failed, 7 passed` داشت. علت مشترک پنج شکست این بود که fixture تست برای همه 28 ریشه نسخه `1.0` تولید می‌کرد، درحالی‌که ریشه‌های pinned شامل نسخه‌های دقیق و حداقل نسخه‌هایی مانند `comfyui-frontend-package==1.59.6` و `numpy>=1.25.0` هستند. ممیزی قبل از رسیدن به assertionهای سناریوهای منفی، به‌درستی `COMFYUI_ROOT_REQUIREMENT_UNRESOLVED` می‌داد.

Fixture اکنون نسخه Wheelهای ریشه را از Requirement متناظر استخراج می‌کند: pinهای دقیق را رعایت می‌کند و برای lower-boundها نسخه‌ای مطابق حداقل constraint می‌سازد. این کار صرفاً داده تست را اصلاح می‌کند و نسخه واقعی dependencyها را lock یا تأیید نمی‌کند. قالب‌بندی ابزار ممیزی و importهای تست نیز اصلاح شده‌اند.

همان اجرای محلی Ruff یک import-order failure و دو فایل unformatted گزارش کرد؛ اصلاحات متناظر نیز روی `main` ثبت شده‌اند. با این حال **هیچ اجرای پس از اصلاحات هنوز گزارش نشده است**. بنابراین نتیجه جدید PASS نیست و وضعیت validation همچنان PENDING است. هشدار Pytest مربوط به deprecation در AnyIO نیز در اجرای اولیه دیده شد.

این تغییر، CUI-104 را از BLOCKED خارج نمی‌کند: ابتدا باید تست‌ها، Ruff و compileall پس از اصلاحات مجدداً اجرا شوند؛ سپس auditor روی evidence واقعی هر دو ABI اجرا و خروجی‌ها بررسی شوند. Artifact acquisition/hash verification، lock/wheelhouse، SBOM/license، نصب آفلاین و startup/MPS همچنان باز هستند.


## 24. CUI-104 — اصلاح معنای فیلدهای pip report در تشخیص direct roots (2026-12-18)

ممیزی محلی توسعه‌دهنده روی هر دو evidence قبلی CPython 3.12 و 3.13 با `COMFYUI_DIRECT_ROOT_SET_MISMATCH` رد شد و فایل خروجی تولید نشد. بررسی کد نشان داد Auditor فیلد `is_direct` گزارش pip را به‌اشتباه معادل direct root تفسیر می‌کرد. طبق مشخصات رسمی pip، `is_direct` فقط مشخص می‌کند requirement از Direct URL آمده است؛ فیلد `requested` مشخص می‌کند بسته مستقیماً در ورودی کاربر/requirements file درخواست شده یا به‌صورت dependency وارد شده است.

Resolver اکنون هر دو فیلد را از pip report اعتبارسنجی و در evidence حفظ می‌کند و Direct URL requirement را رد می‌کند. Auditor مجموعه ریشه‌ها را از `requested=true` استخراج و با همان 28 root پین‌شده مقایسه می‌کند؛ وجود artifact با `is_direct=true` نیز fail-closed رد می‌شود. Fixtureها و regressionها برای معنای واقعی این دو فیلد اصلاح شده‌اند.

این اصلاح هنوز validation محلی نشده است. Evidence قبلی فاقد فیلد `requested` در projection بسته‌هاست و نباید دوباره به Auditor جدید داده شود. پس از اجرای تست‌ها و static checks، Resolver باید برای هر دو ABI مجدداً اجرا شود و evidence تازه با مسیرهای خروجی جدید تولید کند؛ سپس Auditor روی همان evidenceهای تازه اجرا شود. این خطا به‌تنهایی هیچ نتیجه‌ای درباره کامل بودن dependency closure نمی‌دهد و CUI-104 همچنان BLOCKED است.


## 25. CUI-104 — تفکیک Core Runtime از non-essential requirements (2026-12-18)

اجرای diagnostic روی evidence تازه هر دو ABI نشان داد 28 ریشه Core Runtime مورد انتظار همگی در مجموعه `requested=true` وجود دارند، اما pip در مجموع 34 بسته را requested گزارش کرده است. شش بسته اضافه دقیقاً همان موارد بعد از مرز `#non essential dependencies:` در requirements پین‌شده ComfyUI هستند: `kornia`, `spandrel`, `pydantic`, `pydantic-settings`, `PyOpenGL` و `comfy-angle`. علت این بود که Resolver فایل کامل `requirements.txt` را به pip می‌داد، درحالی‌که `load_roots` عمداً فقط 28 ریشه پیش از مرز non-essential را به‌عنوان Base/Core Runtime انتخاب می‌کند.

Resolver اصلاح شد تا همان 28 requirement استخراج‌شده را به‌صورت آرگومان‌های صریح pip ارسال کند؛ در نتیجه optional/non-essential packages خارج از Base Runtime resolution می‌مانند و مجموعه `requested` باید دقیقاً با 28 root ممیزی برابر باشد. SHA کل requirements فایل همچنان برای pinning منبع و جلوگیری از drift بررسی می‌شود. Regression تست نیز هر شش مورد optional را صریحاً خارج از Core roots می‌سنجد. Ruff formatting auditor نیز اصلاح شد.

این اصلاح هنوز روی دستگاه توسعه‌دهنده validation نشده است. Evidence قبلی هر دو ABI با دامنه 34 root تولید شده و برای ممیزی Core Runtime قابل استفاده نیست؛ پس از pull و پاس شدن lint/format/tests باید Resolver دوباره برای هر دو ABI اجرا شود و سپس Auditor روی evidence تازه اجرا گردد. CUI-104 همچنان BLOCKED است.


## 26. CUI-104 — dual-ABI metadata closure audit evidence (2026-12-18)

Developer validation was supplied against code commit `115c2e291aa63d792201d139414d0a83c439608d`.

Static/test validation on the developer machine (Python 3.14.6): Ruff check passed; Ruff format check passed (4 files already formatted); focused pytest passed **24 tests**, with one existing AnyIO `PytestRemovedIn10Warning`.

Fresh target-host resolution evidence:

| Field | CPython 3.12 | CPython 3.13 |
|---|---|---|
| Python | 3.12.16 | 3.13.18 |
| package count | 80 | 80 |
| resolver evidence SHA-256 | `5f250f2840e0e0dee15bcf6954083014124dac9d47962468362cc637c6f49f78` | `e21528295d9349cf6a60ce984a51da6a1d27e4ba9d589b0e84eb365a8b6eecc4` |
| evidence internal digest | `716a5bd80579e9fe0e83475afcb7a7c9191fd7e2b78c726952f03c042f99babd` | `95d5f0e3997d03a813a2defaeddd63dea474718872a8f11cad5f6e25e831a30a` |
| metadata dependency edges | 94 | 91 |
| closure complete | true | true |
| closure output SHA-256 | `b2963336e0233fd7940c838c5ef6940ec0dd1002c5b9a4fc20fd04c2756900fa` | `280cc9013db27a4dfd5d80153fc21d8d6fa940233110d972ddc6cc23551c89d6` |

The edge-set comparison found 91 common edges, three edges present only in CPython 3.12 (`aiohttp -> typing-extensions`, `aiosignal -> typing-extensions`, `httpx2 -> typing-extensions`), and no CPython-3.13-only edges. The subsequent diagnostic recorded in section 27 inspected the exact `Requires-Dist` marker expressions and confirmed that all three requirements are guarded by `python_version < "3.13"`; the difference is expected PEP 508 behavior.

This establishes successful metadata graph closure auditing for both target ABIs on the supplied evidence. It does **not** establish wheel-byte/hash verification, a canonical lockfile, wheelhouse completeness, offline installation, ComfyUI startup/API behavior, MPS operation, approved PyTorch nightly provenance, or publisher authentication. `runtime_installable` remains false and CUI-104 remains BLOCKED.


## 27. CUI-104 — توضیح قطعی اختلاف markerهای دو ABI (2026-12-18)

توسعه‌دهنده خروجی diagnostic مربوط به metadata دقیق سه package را ارائه کرد و markerهای هر requirement را با محیط Python 3.12.16 و 3.13.18 ارزیابی کرد:

| Package | Requires-Dist | Python 3.12.16 | Python 3.13.18 |
|---|---|---:|---:|
| aiohttp==3.14.5 | typing_extensions>=4.4; python_version < "3.13" | فعال | غیرفعال |
| aiosignal==1.4.0 | typing-extensions>=4.2; python_version < "3.13" | فعال | غیرفعال |
| httpx2==2.18.1 | typing-extensions>=4.5.0; python_version < '3.13' | فعال | غیرفعال |

بنابراین سه یال aiohttp -> typing-extensions، aiosignal -> typing-extensions و httpx2 -> typing-extensions فقط در گراف CPython 3.12 به‌درستی فعال‌اند. در CPython 3.13، شرط python_version < "3.13" برای هر سه بسته false است و حذف این یال‌ها رفتار مورد انتظار PEP 508 است. این diagnostic علت اختلاف سه یال را روشن می‌کند و تغییری در نتیجه metadata closure audit هر دو ABI ایجاد نمی‌کند.

**مرز پذیرش بدون تغییر است:** این نتیجه فقط اختلاف گراف metadata را توضیح می‌دهد. wheel-byte verification، lockfile canonical، wheelhouse کامل، SBOM/license، نصب network-disabled، startup/API، MPS، انتخاب stable/nightly PyTorch و publisher trust همچنان باز هستند. CUI-104 همچنان **BLOCKED**، CUI-1 همچنان **PARTIAL** و runtime_installable=false باقی می‌ماند.


## 28. CUI-104 — پیاده‌سازی مرحلهٔ Wheel Acquisition و byte verification

دو فایل جدید اضافه شدند:

- backend/agent/inference/comfyui_wheelhouse_acquisition.py
- backend/tests/test_comfyui_wheelhouse_acquisition.py

Acquirer ابتدا evidence و خروجی closure audit را می‌خواند و closure را مجدداً با auditor معتبر می‌کند؛ سپس audit fingerprint و binding آن به evidence ورودی را کنترل می‌کند. اجرا فقط روی همان target-host دقیق macOS ARM64 / CPython 3.12 یا 3.13 / macOS 15+ مجاز است. برای هر package، metadata رسمی PyPI در endpoint نسخهٔ دقیق دریافت می‌شود و filename، URL، SHA-256 و wheel type باید با pip resolution evidence برابر باشند. اندازهٔ واقعی از release metadata گرفته می‌شود؛ سقف هر Wheel برابر 2 GiB و سقف کل wheelhouse برابر 12 GiB است.

فایل‌ها با HTTP redirect غیرفعال و trust_env=False در staging خصوصی دانلود می‌شوند. اندازه و SHA-256 بایت دریافت‌شده مستقلاً بررسی می‌شود؛ سپس manifest محلی با inventory، digestها و پیوند به evidence/audit نوشته و staging به‌صورت atomic به wheelhouse fingerprint منتقل می‌شود. consent صریح، cancellation callback، timeout کلی و cleanup در شکست وجود دارد. Wheelها فقط دادهٔ inert باقی می‌مانند؛ هیچ extraction، import، install یا execution انجام نمی‌شود.

فرمان target-host پس از pull و validation:

    python -m agent.inference.comfyui_wheelhouse_acquisition \
      --evidence /path/to/resolution-evidence.json \
      --audit /path/to/closure-audit.json \
      --destination-root /path/to/private-comfyui-wheelhouses \
      --consent \
      --timeout-seconds 300

خروجی موفقیت، فقط byte verification نسبت به metadata رسمی PyPI را اعلام می‌کند؛ publisher identity، signature، provenance، malware safety، license approval، lockfile، bundle، offline install و Runtime installability را تأیید نمی‌کند. installable=false باقی می‌ماند. این پیاده‌سازی و تست‌های جدید هنوز توسط توسعه‌دهنده اجرا نشده‌اند؛ بنابراین هیچ PASS یا wheel acquisition واقعی ثبت نمی‌شود و CUI-104 همچنان BLOCKED است.


## 24. CUI-104 — انتقال تشخیصی Wheel و اصلاح timeout acquisition (2026-12-18)

توسعه‌دهنده یک انتقال مستقل برای artifact زیر روی میزبان macOS ARM64 و CPython 3.13.18 اجرا کرد:

- Distribution: `av==19.1.0`
- Wheel: `av-19.1.0-cp312-abi3-macosx_14_0_arm64.whl`
- HTTP status: `200`
- Content-Length و بایت‌های دریافت‌شده: `20,143,144`
- SHA-256 مورد انتظار و واقعی: `13cc54108dbbc010a15d94692319dd4184ec21cba46616f0517bf589dbdf8143`
- زمان انتقال مشاهده‌شده: `55.7s`
- نتیجه تشخیصی: `AV_WHEEL_VERIFICATION_PASSED`

این Wheel از ABI نوع `abi3` استفاده می‌کند و نام فایل آن حداقل macOS 14 را در tag نشان می‌دهد؛ محصول همچنان target اولیه را macOS 15+ نگه می‌دارد. تست مستقل، بایت‌ها را فقط stream و hash کرد و آن‌ها را در wheelhouse پایدار ذخیره نکرد. بنابراین این شاهد نه acquisition کامل 80 package است، نه canonical lock، نه SBOM/license approval و نه نصب‌پذیری Runtime.

مقدار پیش‌فرض timeout هر درخواست در `ComfyUIWheelhouseAcquirer` از 45 به 300 ثانیه افزایش یافت و بازه مجاز به حداکثر 600 ثانیه توسعه پیدا کرد. CLI گزینه `--timeout-seconds` دارد. این تغییر بر اساس انتقال مشاهده‌شده 55.7 ثانیه‌ای، مانع از رد شدن یک درخواست سالم صرفاً به‌خاطر timeout پیش‌فرض قبلی می‌شود؛ timeout کل acquisition همچنان 3,600 ثانیه است. سقف اندازه، redirect policy، تطبیق metadata و SHA-256 بدون تغییر باقی مانده‌اند.

Regression test برای timeout پیش‌فرض/قابل تنظیم و مقادیر نامعتبر اضافه شده است. کد در commitهای `c9b9a69fffa3c9c81340bd2522cff3dd3212dadc` و `35d9c096762af175c434e92a5ee5a5a00a033b8d` و تست‌ها در commitهای `11e8a674e192c5605f728aeddcba5445bdbf74fb` و `4aad33998e501076dc21d8194e93475a1ee0ee05` ثبت شده‌اند؛ CLI ورودی timeout نامعتبر را نیز پیش از شروع acquisition رد می‌کند. validation محلی روی HEAD جدید هنوز گزارش نشده است. در نتیجه هیچ PASS جدیدی ادعا نمی‌شود. CUI-104 همچنان **BLOCKED** و CUI-1 همچنان **PARTIAL** باقی می‌ماند.

## 29. CUI-104 — حفظ checkpoint و ادامه‌پذیری Wheel acquisition

اجرای acquisition اولیه در صورت لغو دستی یا خطای شبکه، staging را به‌طور کامل حذف می‌کرد؛ در نتیجه Wheelهایی که قبلاً اندازه و SHA-256 آن‌ها تأیید شده بود نیز از دست می‌رفتند. این رفتار برای مجموعه 80 بسته‌ای با artifactهای حجیم، retry پرهزینه و غیرضروری ایجاد می‌کرد.

Acquirer اکنون checkpoint خصوصی را با شناسه مشتق‌شده از evidence digest، audit fingerprint، target و inventory دقیق packageها نگه می‌دارد. قفل انحصاری مبتنی بر file descriptor و flock از دو اجرای هم‌زمان برای یک ورودی جلوگیری می‌کند. فایل هر Wheel ابتدا با پسوند موقت دریافت می‌شود؛ پس از تأیید اندازه و digest به نام نهایی rename و directory sync می‌شود. در اجرای مجدد، metadata تمام releaseها دوباره cross-check می‌شود و هر Wheel موجود نیز از روی بایت‌های ذخیره‌شده دوباره hash می‌شود. فقط regular fileهای دقیقاً منطبق reuse می‌شوند؛ فایل موقت ناقص حذف و دوباره دریافت می‌شود. symlink، special file و inventory اضافی یا ناسازگار fail-closed رد می‌شوند.

Regression جدید سناریوی لغو پس از Wheel اول و اجرای مجدد را پوشش می‌دهد و باید ثابت کند Wheel تأییدشده دوباره دانلود نمی‌شود و Wheel دوم تکمیل می‌شود. تست شکست digest نیز اکنون انتظار حذف فایل موقت را دارد، نه حذف checkpoint خصوصی را. اصلاحات تکمیلی برای عدم شکست import روی hostهای non-POSIX، جلوگیری از symlink روی lock file، و آزادسازی تضمینی lock حتی در صورت شکست cleanup نیز اعمال شده‌اند؛ آخرین اصلاحات کد در commitهای 5ad99e735e462489f6a9d73b9e3fe3c133378b53، 10fef33925bd039dd26bc3fef4bd17ce2d000415 و 3d3c2aeb9b2802a61ae6bc4a73a536a79c73675a ثبت شده‌اند.

**وضعیت:** کد و تست‌ها روی main ثبت شده‌اند، اما هنوز validation محلی این SHA ارائه نشده است. بنابراین این تغییر **PENDING VALIDATION** است. حتی پس از PASS تست‌ها، CUI-104 تا acquisition واقعی همه 80 Wheel، تولید و بررسی canonical lock، SBOM/license، تعیین منبع/نسخه PyTorch قابل اعتماد، نصب network-disabled، startup/API و MPS روی سخت‌افزار فیزیکی همچنان BLOCKED می‌ماند. این checkpoint نه wheelhouse نهایی است و نه مجوز نصب یا publisher authentication.


## 30. CUI-104 — validation محلی implementation مربوط به checkpoint/resume (2026-12-18)

توسعه‌دهنده پس از `git pull --ff-only origin main`، validation را روی HEAD دقیق `be10118b90a47bb416a6d8d5532fc96e6c8e51a4` اجرا کرد:

- Ruff check: موفق، exit code صفر.
- Ruff format check: هر دو فایل از قبل format بودند، exit code صفر.
- Suite متمرکز `test_comfyui_wheelhouse_acquisition.py`، `test_resolve_comfyui_macos_dependencies.py` و `test_audit_comfyui_macos_resolution.py`: **31 passed، 5 subtests passed**؛ یک هشدار deprecation از AnyIO.
- compileall هدفمند برای implementation و تست‌های acquisition/resolver/auditor: موفق، exit code صفر.
- `git diff --check 786574eae4946055ba9c7788efec2871f3f89f2e..HEAD`: موفق، exit code صفر.

**نتیجه محدود:** پیاده‌سازی checkpoint خصوصی، اعتبارسنجی Wheelهای ذخیره‌شده و resume پس از cancellation در سطح suite متمرکز و static validation، در SHA فوق **PASS** است. این نتیجه به معنی تکمیل acquisition واقعی هر 80 Wheel، کامل بودن wheelhouse، تأیید publisher، canonical lock، SBOM/license، نصب بدون شبکه، startup/API یا MPS نیست. هیچ‌یک از این موارد از خروجی validation ارائه‌شده قابل استنتاج نیستند. CUI-104 همچنان **BLOCKED**، CUI-1 همچنان **PARTIAL** و `runtime_installable=false` باقی می‌ماند.


## 31. CUI-104 — canonical lock builder از artifactهای تأییدشده (IMPLEMENTED; FOCUSED TESTS PASS)

دو فایل جدید اضافه شده‌اند:

- `backend/agent/inference/comfyui_canonical_lock.py`
- `backend/tests/test_comfyui_canonical_lock.py`

Builder یک مرحله آفلاین و بدون اجرای کد artifact است. ورودی‌های resolution evidence، closure audit و wheelhouse manifest را به هم bind می‌کند؛ closure audit را دوباره محاسبه می‌کند؛ fingerprintهای evidence، audit و acquisition manifest را بررسی می‌کند؛ سپس inventory دقیق wheelها را با فایل‌های واقعی تطبیق می‌دهد و اندازه/SHA-256 هر Wheel را مجدداً از روی disk می‌خواند. wheelhouse parent و پوشه wheels باید directory واقعی باشند؛ symlink، special file، فایل اضافه/مفقود، manifest rebound، metadata mismatch و byte mismatch رد می‌شوند. خروجی canonical JSON با packageها مرتب‌شده و fingerprint پایدار است و با create-exclusive/no-overwrite نوشته می‌شود.

Lock شامل source/target/profile، root requirements، dependency edges، package/version/filename/URL/size/SHA-256 و fingerprintهای ورودی است. این یک integrity lock است، نه اثبات publisher identity یا provenance. فیلدهای publisher identity، license review، SBOM، offline installation و Runtime installability عمداً false باقی می‌مانند. Builder هیچ شبکه، pip resolver، extraction، import، install یا Registry write انجام نمی‌دهد.

تست‌ها چهار حالت را پوشش می‌دهند: lock موفق، wheel byte tampering، wheel inventory اضافه و manifest متصل به audit دیگر. Commitهای implementation/test: `37afeec7e0807adf01a6f127c43544c7476561cb`, `904ab4ad8d5835fa5c287b28c63d38bf4c8491b9`, `5b8ae0c2e12cecc0a1d8cf1880e6606dc5156552`, `bb53e3d22982c05dd22948acf851805fa07066bc`, `e1f584e120df4bce1a9ceaaf382e13ac79841c7d`.

**وضعیت validation:** در SHA `f5a3db129f8395de1f197bd32940ada9033c9bda`، Ruff check موفق بود؛ Ruff format به‌دلیل دو مورد style شکست خورد؛ suite متمرکز CUI-104 شامل canonical lock، wheelhouse acquisition، resolver و auditor با **35 passed و 5 subtests passed** موفق شد؛ compileall و diff-check نیز exit code صفر داشتند. سپس فقط دو مورد formatting در commit `200a6050d5f5bbc449debf39963c0adfe7a5ee2b` اصلاح شدند. توسعه‌دهنده روی همین HEAD نهایی، Ruff format check برای چهار فایل، Ruff check و diff-check را با موفقیت اجرا کرد. pytest و compileall روی SHA نهایی مجدداً اجرا نشده‌اند؛ تست‌های موفق مربوط به parent قبل از اصلاح formatting هستند.

**مرز پذیرش:** CUI-104 همچنان BLOCKED، CUI-1 PARTIAL و `runtime_installable=false` است. این تست‌ها فقط رفتار builder با fixtureهای تست را می‌سنجند؛ acquisition واقعی 80 Wheel، canonical lock تولیدشده از artifact واقعی، SBOM/license، publisher trust، نصب network-disabled و MPS را اثبات نمی‌کنند.


## 32. CUI-104 — validation محلی canonical lock و اصلاح نهایی formatting (2026-12-18)

توسعه‌دهنده پس از pull روی HEAD `f5a3db129f8395de1f197bd32940ada9033c9bda` اجرا کرد:

- Ruff check: PASS، exit code صفر.
- Ruff format check: FAIL، فقط دو مورد formatting در `comfyui_canonical_lock.py`.
- Suite متمرکز شامل `test_comfyui_canonical_lock.py`، `test_comfyui_wheelhouse_acquisition.py`، `test_resolve_comfyui_macos_dependencies.py` و `test_audit_comfyui_macos_resolution.py`: **35 passed، 5 subtests passed**؛ یک هشدار deprecation غیرمسدودکننده از AnyIO.
- compileall هدفمند: PASS، exit code صفر.
- `git diff --check 786574eae4946055ba9c7788efec2871f3f89f2e..HEAD`: PASS، exit code صفر.

دو مورد formatting در commit `200a6050d5f5bbc449debf39963c0adfe7a5ee2b` اصلاح شدند. توسعه‌دهنده پس از fast-forward به همین SHA نهایی، Ruff format check (چهار فایل)، Ruff check و diff-check را همگی PASS گزارش کرد. pytest و compileall روی SHA نهایی مجدداً اجرا نشده‌اند؛ بنابراین آن نتایج دقیقاً به SHA قبلی تعلق دارند. این validation هیچ wheelhouse واقعی یا lock مبتنی بر artifact واقعی تولید نکرده و CUI-104 را از BLOCKED خارج نمی‌کند.


## 33. CUI-104 — validation محلی canonical lock و suite یکپارچهٔ متمرکز (2026-12-18)

Validation محلی در checkout `main` روی code SHA `92a3ac192b24dc8bb0a4d3fa8a241b8b8c6bc1f2` اجرا شد:

- از مسیر `backend/`، suite متمرکز canonical lock، wheelhouse acquisition، resolver و auditor: **35 passed, 5 subtests passed**.
- Ruff check برای 8 فایل implementation/script/test مرتبط: **PASS**.
- Ruff format check برای همان 8 فایل: **8 files already formatted**.
- compileall هدفمند برای همان implementation/script/testها: **PASS**.
- `git diff --check`: **PASS**.

نتیجه، validation کد و regressionهاست. هیچ acquisition واقعی 80 Wheel، lock متکی بر artifact واقعی، SBOM/license approval، publisher authentication، نصب network-disabled، ComfyUI startup/API یا MPS روی سخت‌افزار Apple Silicon اجرا یا اثبات نشد. در نتیجه CUI-104 همچنان **BLOCKED**، CUI-1 همچنان **PARTIAL** و `runtime_installable=false` باقی می‌ماند.


## 34. CUI-104 — پیاده‌سازی inventory آفلاین License و package-level SPDX (2026-12-18)

روی `main`، commit `8623f221b84e2085f9101ae36db3e2b22baf2ddc` ابزار `backend/scripts/audit_comfyui_wheelhouse.py` و regressionهای آن را اضافه کرد. ابزار lock، resolver evidence، closure audit و acquisition manifest را از نظر fingerprint و binding تطبیق می‌دهد؛ inventory و SHA-256/size Wheelها را مجدداً می‌سنجد، metadata هر wheel را با evidence مقایسه می‌کند و license metadata و فایل‌های license داخل wheel را به‌صورت bounded می‌خواند. سپس SPDX 2.3 package inventory و گزارش audit را بدون extract/import/install/execute می‌نویسد.

Validation محلی روی همان code SHA:

- suite جدید به‌همراه canonical lock، acquisition، resolver و auditor: **44 passed, 5 subtests passed**.
- Ruff check روی 10 فایل مرتبط: **PASS**.
- Ruff format check روی 10 فایل: **10 files already formatted**.
- compileall هدفمند و `git diff --check`: **PASS**.

این increment فقط ابزار/fixtureها را اعتبارسنجی می‌کند؛ هیچ Wheelhouse واقعی ممیزی نشده است. SBOM عمداً `sbom_complete=false` می‌ماند، SPDX license conclusions برابر `NOASSERTION` هستند، بررسی مجوز انسانی/native binary و publisher authentication انجام نشده‌اند و نصب آفلاین/MPS اثبات نشده است. CUI-104 همچنان **BLOCKED** و CUI-1 همچنان **PARTIAL** باقی می‌ماند.


## 35. CUI Desktop — اتصال کارت ComfyUI به signed-candidate review (2026-12-18)

Desktop now offers ComfyUI standalone review for macOS arm64 and filters candidates to the exact `darwin/arm64/metal/macos-arm64` target, `signed_manifest_v2` source and `installable=true`. A single exact candidate flows through the existing candidate-bound approval, durable install operation, generic Runtime installer and Registry; there is no unsigned/PyPI fallback. The card reports the candidate's declared package size and labels ComfyUI separately.

Important boundary: this is a signed-manifest review path, not an offline bundle flow. After approval, Backend refetches the signed manifest and downloads its files from allowlisted hosts; only the subsequent package installation uses local files without online dependency resolution. There is no ComfyUI equivalent of the Diffusers offline-bundle import/review/storage endpoint, so the app cannot yet download a portable bundle for a later no-network install.

Validation: `desktop/flutter test test/bundled_inference_engines_section_test.dart` — **25 passed**; isolated Backend provider regression — **1 passed**; Ruff check and `git diff --check` — **PASS**. The full `test_runtime_consent_provider.py` suite reported **43 passed, 2 failed, 7 subtests passed** in two unrelated Llama.cpp/Diffusers target-revalidation tests; those failures were not modified. Targeted `flutter analyze` returned 10 diagnostics (9 style infos and 1 unused-local warning); no clean analyzer PASS is claimed.

This is Desktop wiring only. No signed ComfyUI release package set is configured, and the CPython/ABI, complete dependency closure, license review, trust and runtime acceptance gates remain open. No actual ComfyUI download or installation was started or proven. CUI-104 remains **BLOCKED**, CUI-1 remains **PARTIAL**, and no installability claim is made.


## 36. CUI-1 audit addendum — Backend ABI gate and ComfyUI adapter target mismatch

Source inspection found that `RuntimeConsentCandidateProvider._candidate_installable` requires a candidate's Python environment minor version to equal the running Backend's `sys.version_info`. The inspected local Backend interpreter is **CPython 3.14.6 / arm64 / macOS 27.2.1**. The CUI target matrix instead considers CPython 3.13 first and 3.12 as fallback. The earlier developer-reported dual-ABI resolver runs (87 distributions each) establish metadata resolution only; they do not make those candidates installable through the current provider/installer path. A separately managed ComfyUI interpreter or a newly qualified ABI matching the Backend is required.

Separately, `backend/agent/inference/comfyui_runtime_adapter.py` declares and enforces **Linux x86_64 / CUDA only**, with executable support restricted to `safetensors` text-to-image. The approved bundled target is macOS ARM64/Metal, and the Desktop catalog describes image and video tasks. The current managed adapter therefore does not provide inference on the approved install target; existing user-owned process/workflow composition is a distinct lifecycle and does not close this gap.

These are source/host audit findings, not new runtime validation. No package download, install, ComfyUI startup or MPS test was run. Before CUI-1 can advance, decide and evidence the ComfyUI interpreter strategy, align a real supported inference adapter with the product target, then complete signed release/closure/license and offline installation gates. CUI-104 remains **BLOCKED** and CUI-1 remains **PARTIAL**.


## 37. CUI-1 audit addendum — current approval path is not a transferable offline bundle

Tracing the card to `RuntimeConsentCandidateProvider._install_approved` shows that `signed_manifest_v2` approval refetches the trusted manifest and downloads each listed artifact through the resumable downloader before handing local files to the generic installer. Pip/package resolution is then offline, but the operation still needs network acquisition and does not create an importable release archive.

The only dedicated offline-bundle review route found is `/runtime-consent/diffusers-offline-bundle-review`; no ComfyUI runtime bundle review, private bundle store, format verifier or offline ComfyUI installer path exists. Existing ComfyUI acquisition utilities cover source inventory and wheelhouse inputs, not the contract's complete release archive. Consequently the UI patch is only candidate-review wiring and does not meet the user requirement to download a ComfyUI bundle now and install it later offline.

This finding is based on source inspection; no network or installation was attempted. CUI-1 remains **PARTIAL** and CUI-104 remains **BLOCKED**.


## 38. CUI-1 audit addendum — packaged trust config is empty; replay state has no app bootstrap

The macOS packaged resource `desktop/macos/Runner/runtime-acquisition-config.json` is checked in as `{}`. `RuntimeAcquisitionConfigResource.read` rejects an empty JSON object, and the Release `AppDelegate` only exports `MYAGENT_RUNTIME_ACQUISITION_CONFIG` when that bounded reader accepts the resource. The provider then requires that config and a valid signed app version before it can load a catalog. Thus the current packaged application cannot fetch/review a signed Runtime catalog; this is not merely absence of a ComfyUI entry in an otherwise active catalog.

The provider opens replay state with `RuntimeManifestReplayStateOwner.open_existing()`. The owner explicitly never creates missing state during startup/review; source search found `provision()` in acceptance/debug tooling but not in packaged app startup. A production release therefore also needs a reviewed, trust-domain-bound first-run provisioning lifecycle for the canonical replay checkpoint. Do not initialize replay state opportunistically during catalog review.

This is a release-input/lifecycle source finding. No configuration, trust key, endpoint, replay checkpoint or network response was created or changed. Together with sections 36–37, it leaves CUI-1 **PARTIAL** and CUI-104 **BLOCKED**.

## 39. ComfyUI unsigned offline-bundle trust decision and Registry increment (2026-12-18)

ADR-148 and contract section 29 approve a ComfyUI-only portable bundle mode that does not require an MYAGENT Ed25519 signature. The mode uses the dedicated `comfyui_offline_bundle` source kind; it does not reuse or broaden Diffusers' existing `offline_bundle` semantics. Registry validation now accepts only the macOS arm64/Metal target, CPython 3.13, bundle fingerprint/SHA/size, and an installed package inventory containing the exact ComfyUI version plus Torch. Synthetic Manifest v2 sequence/digest fields remain absent.

The corresponding Registry round-trip and rejection tests were added. This is only the Registry provenance boundary: no unsigned archive verifier, ComfyUI candidate/consent flow, offline installer, API, Desktop wiring, or package-set evidence has been delivered. The new code/tests have not been run locally by the developer; no PASS is claimed. CUI-104 remains BLOCKED, and ComfyUI is not installable. The prior signed review route is still present and must be replaced or disabled when the complete unsigned route is wired.

## 40. Initial unsigned bundle verifier implementation (2026-12-18)

Added `backend/agent/inference/comfyui_unsigned_offline_bundle.py` as a separate verifier for the ADR-148 trust model; the existing `comfyui_offline_bundle.py` still implements the legacy signed-catalog flow and must not be treated as the new unsigned path. The new verifier defines a strict version-1 manifest schema for ComfyUI 0.46.x-style source identity, macOS arm64/Metal, CPython 3.13, entrypoint and exact artifact inventory. It rejects duplicate JSON keys, archive/member path hazards, symlinks/special/encrypted members, duplicate and unlisted members, unsupported compression, expansion/ratio limits and digest/size mismatches. It performs verification without extraction or execution and returns explicit false publisher/signature-binding flags.

Seven focused regression tests were added for valid verification, archive digest mismatch, duplicate JSON keys, extra archive members, artifact tampering, target mismatch and path traversal. These tests have **not** been run locally in this environment; no PASS is claimed. The verifier is not yet connected to candidate/consent, Runtime Registry, offline installer, API or Desktop. Existing signed ComfyUI review wiring is unchanged and must be removed/replaced as part of the integration batch. CUI-104 remains BLOCKED and the runtime remains non-installable.

## 41. Unsigned verifier ZIP hardening increment (2026-12-18)

Corrected a malformed source newline in the strict unsigned manifest parser and added regression cases for ZIP symlink entries and encrypted-member flags. The focused verifier test file now contains nine cases. This is source-level work only: local test execution, Ruff and compile checks remain pending. No Candidate/Consent, persistent archive store, installer, API or Desktop integration is claimed; CUI-104 remains BLOCKED.


## 42. Unsigned archive persistence and candidate derivation increment (2026-12-18)

Added `comfyui_unsigned_offline_bundle_store.py` for private SHA-256-addressed storage with no-follow source opening, private permissions, size/link checks, capacity bounds and verifier-on-read. Added `comfyui_unsigned_offline_bundle_candidate.py`, which re-verifies the exact archive and derives a deterministic candidate identity bound to upstream version/commit, target, ABI, artifact inventory and archive digest. The candidate explicitly remains non-installable and keeps publisher identity/signature binding false. This is not yet the requested end-to-end installation: consent identity/re-resolution, API route, offline installer, registry publication and Desktop local-archive selection remain outstanding. Local tests and static checks have not been run; CUI-104 remains BLOCKED.


## 43. Unsigned ComfyUI Consent/API integration (2026-12-18)

Added source-specific `comfyui_offline_bundle` identity serialization and strict reconstruction, bound to upstream commit, version, target, CPython 3.13, bundle fingerprint and archive SHA/size. The Runtime Consent provider imports/revalidates the ComfyUI-specific stored archive and builds an explicit integrity-only review. Added the authenticated local API endpoint `POST /comfyui-unsigned-offline-bundle-review`; response trust flags remain false. Consent approval is explicitly rejected with `comfyui_unsigned_bundle_installability_gates_incomplete`. This does not yet complete installation: no ComfyUI offline installer, dependency-closure/license/SBOM evidence, deny-network execution-isolation proof, Desktop ZIP picker, or end-to-end registry publication exists. No local tests, Ruff, compileall or diff-check have been run; CUI-104 remains BLOCKED.


Desktop now routes the ComfyUI card to a local ZIP picker, stages the selected file, computes the detached SHA-256 and calls the unsigned review endpoint. The returned review is displayed as publisher-unverified and non-installable; approval is disabled. The signed online review path is no longer the card's default path. Offline installation and its dependency/security evidence remain outstanding.


## 44. Direct offline installer archive binding increment (2026-12-19; validation pending)

The existing direct upstream acquire/install endpoints and Desktop calls were confirmed in the repository. The install API now requires the exact archive SHA-256 returned by acquisition; the installer checks it before opening the archive and rechecks it before publishing the runtime directory. The outer bundle parser enforces exact member inventory, rejects duplicate/unsafe/encrypted/symlink members and extra files, caps expansion and wheel count, and streams the source archive and wheel payloads with size/digest verification. The staging parent is created before temporary staging. Regression coverage was added for a mismatched bundle digest and the API route/payload contract. This increment has not been run locally: tests, Ruff, compileall and physical macOS installation remain unverified. It does not establish full dependency closure, license/SBOM, startup/API, MPS or publisher identity; CUI-104 remains BLOCKED and `runtime_installable` is not claimed.
\n\n## 46. Core source layout validation before offline installation (2026-12-19; local validation pending)\n\nThe direct offline installer now rejects an extracted upstream source tree unless it contains all required Core entrypoint assets: `requirements.txt`, `main.py`, `nodes.py`, and the `comfy/` directory. Previously the extraction gate checked only `requirements.txt` and `main.py`, allowing a structurally incomplete source archive to progress into environment creation and wheel installation. Added a negative regression for a missing core layout and expanded the valid install fixture with `nodes.py` and `comfy/__init__.py`.\n\nThis is an early structural gate only. It does not prove dependency closure, wheel compatibility, license/SBOM completeness, successful pip installation, ComfyUI startup, MPS inference, or OS-enforced network isolation. Local pytest/Ruff/compileall have not been run in this environment; no PASS is claimed. The prior GitHub Actions run for the previous code revision completed with unit-test failure, while source compilation passed; it is not evidence for this new commit. CUI-104 remains BLOCKED and runtime qualification remains incomplete.\n

## 47. ComfyUI source ZIP extraction hardening (2026-12-19; local validation pending)

The direct offline acquisition path now performs a strict source ZIP preflight and manual streaming extraction instead of calling `ZipFile.extractall()`. The preflight rejects traversal/absolute/backslash paths, encrypted entries, symlinks and special members, duplicate/case-insensitive collisions, file/directory ancestor conflicts and excessive member/aggregate expansion or compression ratios. Extracted regular files are opened with exclusive creation and their streamed byte counts are checked against ZIP metadata. The source layout gate continues to require `requirements.txt`, `main.py`, `nodes.py` and `comfy/`. Regression tests cover symlink entries and case-insensitive collisions, in addition to the missing-Core-layout test.

This increment has not been validated locally. No pytest, Ruff, compileall, or real source download/extraction has been run in the developer checkout for the current HEAD. Do not treat GitHub Actions as the acceptance evidence under the project rules. The previous CI run was still in progress when last inspected and is informational only. CUI-104 remains BLOCKED; dependency closure, wheel provenance, license/SBOM, install/startup, MPS and OS-level deny-network execution remain open.


## 48. Offline install postconditions: pip consistency and MPS probe (2026-12-19; validation pending)

The direct offline installer now runs `python -m pip check` after installing only from the bundled wheelhouse. Before atomic runtime publication, it also imports Torch and TorchVision in the newly created venv and requires an MPS-enabled, available backend. A failed probe aborts publication; the temporary stage is cleaned and no runtime root is published. The install regression asserts that both post-install commands are issued.

No local tests/static checks or real Apple Silicon installation have been run for this HEAD. This code adds a fail-closed target qualification gate but does not prove that an actual acquired wheelhouse satisfies it, that a ComfyUI workflow can execute on MPS, or that license/SBOM and OS-level network isolation requirements are met. CUI-104 remains BLOCKED and runtime readiness is not claimed.


The install regression now also forces the MPS probe to fail and verifies that the installer raises `comfyui_mps_qualification_failed` and leaves the final runtime root unpublished. Test fixture newline escaping was corrected so the generated source/launcher fixtures contain actual line breaks. These cases are still unexecuted locally.

## 49. Official upstream repository migration correction (2026-12-19; local validation pending)

The direct ComfyUI source downloader was still resolving `comfyanonymous/ComfyUI` through the GitHub Commits API and constructing its codeload URL from that legacy owner. The official repository has moved to `Comfy-Org/ComfyUI`; the project discovery catalog, pinned source inventory and runtime adapter already use the organization-owned repository. This mismatch explains why Git access to `https://github.com/Comfy-Org/ComfyUI.git` can succeed while the application-level upstream resolver fails against its stale API endpoint.

The direct acquisition/install implementation now uses `Comfy-Org/ComfyUI` consistently for the Commits API, codeload archive URL and generated bundle manifest. Its install-side manifest check therefore enforces the same official repository identity. A focused regression asserts the repository and API endpoint, and the install fixture now carries the canonical source URL. Implementation commit: `437c0110ff2b027c9fa84f74d24b605bf2bc3618`; regression commit: `829bcbd6c7a41408ddd39bbba5db70f9ca57d663`.

This correction does not claim successful network acquisition, a complete dependency wheelhouse, license/SBOM approval, offline installation, ComfyUI startup or MPS readiness. Developer-local pytest/Ruff/compileall and real Apple Silicon acquisition/install remain pending. The separate legacy unsigned verifier/consent identity retains its explicitly versioned v1 schema and is not silently rewritten by this direct-downloader correction. CUI-104 remains BLOCKED until its remaining qualification gates pass.

## 50. Direct-upstream Ruff cleanup and local interpreter evidence (2026-12-19)

After pulling the official `Comfy-Org/ComfyUI` resolver correction, developer-local focused tests reported **6 passed** and compileall returned successfully. Ruff then identified four style/import findings; the direct acquisition module and focused tests were cleaned up in commits `f8edb344d56afa106074ca66613765c49f87eef9` and `ede1dc15946264bd455bead7dd35e77972f78b84`. Ruff has not yet been rerun after these changes.

The reported local virtualenv is CPython 3.14.6. This is not the ABI selected for the direct ComfyUI path: CUI-1 records CPython 3.13 as the first ABI candidate and 3.12 as comparison/fallback, with neither yet qualified. The direct downloader currently rejects non-3.13 interpreters. Do not relax that gate to 3.14 merely to match the Backend developer venv: the app's managed Backend interpreter and the ComfyUI target runtime are distinct concerns, and dependency wheel compatibility/MPS must be qualified before selecting an ABI. Actual acquisition and offline installation have not been tested. CUI-104 remains BLOCKED.


## 51. Developer-local focused validation and final import-order correction (2026-12-19)

Developer pulled commit `10f140a39ba29cf70b24f0a03afd9f344ac932af` and reported the focused ComfyUI test file at **6 passed**; `compileall` completed without output. Ruff reported one remaining `I001` finding: `collections.abc.Callable` was placed after the `pathlib` import. The import block is corrected on `main`. A fresh Ruff run after this correction is required before recording lint PASS. Pytest's single warning is an AnyIO/pytest deprecation warning, not a test failure.

This local run used CPython 3.14.6 and does not execute the CPython 3.13-gated acquisition/install path. It does not establish successful official-source download, complete wheelhouse, offline install, ComfyUI startup, or Apple Silicon MPS operation. CUI-104 remains BLOCKED.


## 52. Focused developer-local checks PASS (2026-12-19)

After pulling `03a26918ffae39d92ae95f3e9c00d67e9cb792aa`, the developer reported:

- Ruff on the direct-upstream module and focused test: **All checks passed**.
- Focused pytest: **6 passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`.
- compileall on the module and test: success, no output.

This closes the narrow local lint/unit/bytecode-syntax validation loop for these two files. It does not establish behavior under the CPython 3.13 target gate because the reported venv is CPython 3.14.6. Live upstream acquisition, wheelhouse closure/provenance, offline install, ComfyUI startup/API, physical Apple Silicon MPS and deny-network execution remain unqualified. CUI-104 remains BLOCKED.
