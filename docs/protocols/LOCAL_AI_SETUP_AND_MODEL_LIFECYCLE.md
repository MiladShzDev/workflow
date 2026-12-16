## Whisper catalog-to-managed-model handoff — 2026-11-26

The Hugging Face detail endpoint classifies a package as `whisper_cpp` only when the repository is exactly `ggerganov/whisper.cpp` and the pinned model metadata declares `automatic_speech_recognition`. It returns only root-level names matching `ggml-*.bin` in the dedicated `whisper_cpp_files` list, with upstream size and available SHA-256/Git SHA-1. Desktop requires an explicit user choice and submits exactly one artifact to the existing model-package task endpoint.

The task endpoint independently reviews the selected filename at the immutable revision and compares the user-visible catalog digest/size with fresh Hugging Face metadata before starting the existing downloader. The downloader retains its strict one-file official-source rule and writes into the same managed model root. A completed digest-verified package is then surfaced by the existing authenticated Whisper inventory. Catalog discovery alone never starts a download or enables ASR.


## 2026-11-24 — T3 Compatibility-backed Runtime Recommendation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Extended `POST /api/v1/native-inference/models/runtime-compatibility` to accept exact source identity (source kind, model ID, revision and artifact ID) and re-resolve it against the unified model inventory. Legacy managed-model callers remain supported.
- For managed Hugging Face/local-file artifacts, compatibility uses the server-owned inventory path, approved-root bounded model inspection, explicit/canonical task metadata, freshly verified signed Manifest v2 model profiles and measured host target (OS/CPU architecture/backend/ABI).
- Added explicit public recommendation outcomes: `compatible`, `incompatible`, `unknown`, and `requirements_incomplete`. Candidate adapter availability and installability remain independent; compatibility does not imply installability, installation, activation or readiness.
- Ollama payloads remain external-daemon-owned and return `unknown` for UMRP managed-runtime recommendation; task/architecture are not inferred. Missing task or inspectable artifact returns `requirements_incomplete`.
- Desktop now sends source identity for compatibility checks, allows an incomplete-metadata check without inventing a task, displays recommendation status/reason, and preserves the candidate review/install gate.
- Regression coverage added for exact HF source identity, stale revision rejection, Ollama unknown, incomplete task, Desktop request round-trip and UI status rendering.

**Validation:** pending developer-local Backend Ruff/unittest/compileall and Desktop format/Flutter tests/analyzer. No PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-19 — Managed model-folder discovery contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- `GET /api/v1/native-inference/models/local-packages` now returns separate `packages` and `folders` arrays. `packages` retains the digest-verified `.myagent-local-package.json` lifecycle; `folders` describes direct child directories copied into the configured model root without an importer marker.
- Folder entries use `source_kind=managed_model_folder`, `status=discovered_unverified`, `runtime_verified=false`, and `generation_enabled=false`. They include direct path, file count, aggregate regular-file bytes and an `inventory_complete` flag. Symlinks are not followed; scans are capped at 20,000 regular files.
- Desktop displays discovered folders separately from imported packages and does not offer Chat Provider admission or runtime activation for them. The inventory refresh action re-queries both GGUF and generic-folder inventories.
- ADR-088 records this metadata-only discovery boundary. Local Backend/Flutter validation and manual macOS verification remain pending.

---

## 2026-11-19 — Expanded local ZIP failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop now runs non-quiet `unzip -t` before upload and reports both stdout and stderr, exit code, and archive size when integrity validation fails. Captured diagnostic text is bounded to its final 4,000 characters.
- Failed archives remain blocked from Backend upload; temporary archive cleanup and managed-storage security-scope release remain in the existing `finally` lifecycle.
- Source commit: `00eb51aa9d0bbe704fa06e21d277a601469ddc03`. Local validation and real FLUX folder import remain pending.

---

## 2026-11-19 — ZIP diagnostics focused validation

- Developer-local Backend package tests: **8 passed**; targeted Python `compileall` completed without errors.
- Developer-local Desktop focused tests: **78 passed**. Scoped analyzer: 0 errors, 0 warnings and 2 info-level lints.
- This confirms the focused ZIP validation/error-classification paths only. Actual FLUX folder import and runtime compatibility remain pending.

---

## 2026-11-19 — Local model ZIP integrity diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop now runs macOS `/usr/bin/unzip -tqq` against the generated temporary ZIP before uploading it. A local integrity failure stops the upload and surfaces the unzip exit code and diagnostic text; the source model remains untouched.
- Backend keeps `INVALID_MODEL_PACKAGE_ARCHIVE` for data that is not recognized as ZIP, and reports `CORRUPT_MODEL_PACKAGE_ARCHIVE` when ZIP parsing/extraction detects damaged archive data after the initial ZIP check.
- Added an importer regression that corrupts a compressed ZIP payload while retaining its archive structure. Local Backend/Flutter tests, formatting/analyzer and real FLUX folder import remain pending; no end-to-end PASS is claimed.

---

## 2026-11-19 — macOS sandbox boundary for local package staging (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The Desktop importer stages its ZIP in the configured managed model root to avoid internal-disk pressure. Because Runner is App-Sandboxed, Terminal access to an external volume is not evidence that Runner can write there.
- Immediately before staging, the native host presents an `NSOpenPanel` for the configured model root. Only the exact standardized configured folder is accepted. The selected URL is security-scoped before any filesystem probe or write; a wrong selection is released and rejected, and cancellation aborts without creating an archive.
- The temporary security scope spans archive creation, `ditto`, Backend upload and archive cleanup. Flutter releases it in `finally`; the native host also releases outstanding scopes on app termination. Tokens are in-memory only.
- Debug and Release both declare `com.apple.security.files.user-selected.read-write`; App Sandbox remains enabled. No persistent bookmark, Full Disk Access request or broad volume entitlement is introduced.
- This change does not alter Backend package validation, atomic publication, package identity, runtime verification or source-preservation semantics. Developer-local tests and manual macOS import QA remain pending.

## 2026-11-19 — Generic local model import focused validation (PARTIAL PASS; macOS manual QA pending)

- Developer-reported local Backend validation after commit `3cd73baee8fc93a42776594cd043b1ae8740d1f1`: `python -m unittest discover -s tests -p 'test_local_model_package*.py' -v` — **7 tests passed**; targeted `compileall` completed without errors.
- Developer-reported Desktop validation after picker API correction commit `4f15ee09f7737eee9eec3550e88341654a0b9afa`: `flutter test test/native_inference_service_test.dart` — **72 tests passed**; scoped `flutter analyze` reported **0 errors and 0 warnings**, with 29 informational lints.
- The formatter dry-run still reports three files as needing formatting. Backend Ruff reports 24 findings across the requested files. These checks are not recorded as passing.
- macOS visual QA and an actual file/folder import through Downloaded Models remain pending. Generic non-GGUF packages remain runtime-unverified and this validation does not establish inference readiness.
- Picker uses the `file_picker 12.1.2` top-level `FilePicker.getDirectoryPath()` and `FilePicker.pickFile()` APIs; the previous `FilePicker.platform` calls were incompatible.
## 2026-11-19 — Generic local model file/folder import (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The **Load model from this computer** action belongs to **Downloaded Models**, not Model Storage. Model Storage remains responsible for configuring and preparing the private storage root.
- The import flow accepts one arbitrary local model file or a complete model directory. Desktop packages the selected source into a ZIP archive on the managed model volume and streams it to the local Backend. The source file/directory is never moved, renamed or deleted.
- Backend accepts only a bounded ZIP package, rejects traversal, absolute/drive paths, duplicate entries, symbolic links, special files, encrypted entries, excessive file counts, expanded-size overflow and suspicious compression ratios. Files are copied into a staging area, individually SHA-256 hashed, and published under `models/local-packages/<content-derived-id>/`. The completion marker is published last; incomplete packages are not listed.
- `GET /api/v1/native-inference/models/local-packages` lists generic imported packages. `PUT /api/v1/native-inference/models/packages/import?filename=<archive>.zip` streams a package into managed storage. Import status is `imported_digest_verified`; it does not load weights, attest a runtime, or enable generation.
- Generic package entries are retained regardless of model format. A nested GGUF file is added to the runnable GGUF inventory only after the canonical GGUF parser inspects it. Other formats remain visible as imported / runtime not verified until a compatible runtime adapter and task-specific validation exist.
- Local package inventory and model-card status are separate from Hugging Face provenance/completion markers. No Hugging Face repository identity or revision is fabricated for local sources.
- Implementation commits: `e9487ab39dd17a27dd71e0b891b7186cfe85618a`, `33cc57ac0c29a0d1bb4e49de76182b67b7786be5`, `1cdb26c146176e0d589cf78a4188f393daad1e31`, `eee18978ae7aec40c3fe2707d3325092e984caab`, `66a7faf6ed4b8dfd4b9066ae93f60e3aa92418fc`, `ae5f6169de22b0a4900a2c27ef3ff53d5b35fe12`, `71b5cb7b56f33e58ff990303ddeb928586a4e16e`, `75ac2dc8ba8962224d8cb2593cb527a51299c6dc`, `c2f6ec771c4afff8ae1c079ab7ee6b9d22049684`, `ad39626499f8111021887f6f37fdf5f8b75b5dd9`, `839748ee71abe483ce55c57bcd375b416a61a7df`, `67d86338727ab4f6d055347bf19554c59fc4e321`, `8bcf32342c8f8f669293a58db1339e3e64c67fd9`.
- Backend tests and Desktop formatter/analyzer/Widget tests have been added or are pending execution on the developer's Mac. This source change is not locally validated; do not mark model runtime readiness or end-to-end import as PASS.

---
## 2026-11-17 — Managed inventory separates runnable GGUF models from package projectors

- `GET /api/v1/native-inference/models` continues to expose runnable GGUF artifacts in `models`; it additionally exposes verified auxiliary projector files in a separate `projectors` array.
- Projectors are discovered recursively from the managed model directory itself, independent of package manifests, completion markers and manifest size metadata. Every regular `.gguf` file whose filename contains `mmproj` (case-insensitive) or carries the auxiliary `projector` marker is listed, including loose root-level files and files in incomplete/unmanifested subdirectories.
- Symlinks, non-regular files and paths resolving outside the managed root are excluded. A completed package manifest contributes only optional `package_model_ids` association metadata; it is not a prerequisite for discovery.
- Desktop shows each discovered projector in Downloaded Models and in the Add Local AI Providers dialog. In the Provider dialog, a projector is selectable when one or more runnable main GGUFs are associated with its package through the managed inventory; if there are multiple main candidates, Desktop asks the user to choose the compatible one. Multiple projectors in that package are independent choices. Desktop stores the exact selection in `configuration.mmproj_path`, and Backend validates that exact regular, readable, non-empty file within the main model package. Invalid paths fail closed without substitution. Unassociated projectors remain visible but disabled. Projectors are never independent runnable models or standalone Provider candidates. The `text` and `vision` Chat roles remain independently assigned, and the Vision Provider uses its own main GGUF plus projector regardless of the Text Provider.

## 2026-11-16 — Distinguish GGUF model weights from auxiliary projector artifacts

A package can contain a runnable language-model GGUF plus auxiliary files such as `mmproj-model-f16-4B.gguf`. Only the main model artifact is a standalone Local chat Provider. The Backend inventory filters projector sidecars by their delimited `mmproj`/`projector` filename marker, and Desktop applies the same classification when listing downloaded models, choosing a local GGUF file, and building the chat Provider list. Existing projector Provider definitions are preserved but are not selectable in chat. The Backend GGUF generation boundary rejects a projector path explicitly. The downloaded sidecar itself is retained; this change does not implement multimodal `--mmproj` inference or delete package content.

# قرارداد صفحهٔ Local AI Setup و چرخهٔ عمر مدل‌ها

**وضعیت:** PRODUCT/UX CONTRACT RECORDED — IMPLEMENTATION PARTIAL; LOCAL IMPORT FIX APPLIED; VALIDATION PENDING
**تاریخ ثبت:** 2026-10-28
**دامنه:** Flutter Desktop UI، FastAPI Native Inference API، ذخیره‌سازی مدل و چرخهٔ دانلود/لغو
**اصل پذیرش:** این سند قرارداد الزام‌آور پیاده‌سازی است. تغییر یا حذف نیازمندی‌های صریح آن بدون تأیید کاربر مجاز نیست.

## 1. هدف و مسئله‌های فعلی

صفحهٔ فعلی Local AI Setup قابل قبول نیست و باید با ساختار این قرارداد بازطراحی شود. مشکلات فعلی که باید حل شوند:

1. backend گزارش می‌کند موتور `llama.cpp` بررسی یکپارچگی را گذرانده، ولی UI ممکن است «Not bundled/verified» یا «No compatible local engine detected» نشان دهد؛ وضعیت‌ها متناقض‌اند.
2. بررسی امضا/هش موتور به‌تنهایی ثابت نمی‌کند تولید متن واقعی انجام شده است. «موتور شناسایی/اعتبارسنجی شده» و «آمادهٔ تولید» باید جدا باشند.
3. `GET /api/v1/native-inference/models` در وضعیت فعلی فهرست خالی برمی‌گرداند: `models: []`. کاربر باید بتواند فایل مدل محلی را از سیستم انتخاب و به مسیر مدل‌های مدیریت‌شده وارد کند.
4. رابط فعلی بخش‌های متعدد و نامتناسبی دارد و باید فقط به بخش‌های تعریف‌شده در این قرارداد محدود شود.
5. وضعیت فعلی مسیر `/status` در `backend/api/native_inference.py` مقدار `runtime_distribution.setup_reason_code` را همواره `BUNDLED_RUNTIME_NOT_VERIFIED` تنظیم می‌کند، حتی وقتی `bundled_runtime_verified=true` است. این ناسازگاری باید رفع شود؛ reason code فقط در صورت صدق داشتن معنا برگردد و UI نباید از پیام ثابت/قدیمی نتیجه‌گیری کند.

## 2. ساختار اجباری صفحه

صفحه فقط سه بخش سطح‌بالا داشته باشد:

1. **System & Inference Engines**
2. **Model Storage**
3. **Models**

بخش‌های فعلی مانند Readiness، This device، Setup status، BundledInferenceEnginesSection، Online Model Catalog، Ollama Model Pull، Hugging Face Download و Local Prompt نباید به‌صورت بخش‌های مستقل قدیمی باقی بمانند. اطلاعات مفید آن‌ها باید در یکی از سه بخش بالا ادغام شود. بخش اضافهٔ سطح‌بالا بدون تأیید کاربر مجاز نیست.

### 2.1 System & Inference Engines

- اطلاعات سیستم‌عامل، معماری، پردازنده/شتاب‌دهنده و حافظه در کارت مشخصات دستگاه نمایش داده شوند:
  - Operating system
  - Architecture
  - Processor / Accelerator (مثلاً Apple M4)
  - Installed RAM
  - Available RAM
  - Available storage on app volume
  - Reported accelerator memory (total)
  - Available accelerator memory
  - قابلیت‌های مرتبط مانند Metal، فقط وقتی backend دادهٔ معتبر دارد.
- برای هر موتور استنتاج، کارت مستقل نمایش داده شود؛ حداقل موتور داخلی bundled `llama.cpp` و وضعیت Ollama محلی، در صورتی که قابلیت آن در build موجود باشد.
- هر کارت موتور باید نام، توضیح، کاربرد/خانوادهٔ مدل‌های پشتیبانی‌شده، target سیستم‌عامل/معماری/backend، وضعیت واقعی و علت وضعیت را نمایش دهد.
- وضعیت با رنگ و متن روشن نشان داده شود: سبز = فعال/قابل استفاده بر اساس شواهد، قرمز = غیرفعال/ناموجود/ناسازگار، و برای وضعیت واقعاً نامعلوم از حالت خنثی استفاده شود. رنگ به‌تنهایی کافی نیست؛ label متنی و دلیل نیز لازم است.
- برای `llama.cpp` وضعیت‌های مجزا نشان داده شوند: executable کشف شده، bundle/integrity verification، و real generation smoke test. موفقیت integrity نباید به‌عنوان اثبات تولید متن یا readiness نهایی نمایش داده شود.
- وضعیت Ollama از دسترسی واقعی به سرویس محلی به‌دست آید؛ «Not reachable» با «موتور داخلی غیرفعال» یکی نیست.
- اطلاعات سیستم باید از API status و داده‌های واقعی backend بیاید؛ UI نباید اطلاعات سخت‌افزار را حدس بزند.

### 2.2 Model Storage

- مسیر فعلی ذخیره و خواندن مدل‌ها توسط برنامه به‌وضوح نمایش داده شود؛ مسیر مدل‌های مدیریت‌شده و در صورت مرتبط بودن مسیر runtime جداگانه مشخص شوند.
- فضای آزاد قابل استفاده و وضعیت دسترسی مسیر نمایش داده شود، اگر backend آن را ارائه می‌کند.
- دکمهٔ **Edit** برای تغییر مسیر ذخیرهٔ مدل‌ها وجود داشته باشد.
- مسیر جدید پیش از ذخیره باید اعتبارسنجی شود: مسیر امن و قابل دسترسی، عدم خروج از سیاست مسیرهای مجاز، symlink/path traversal، امکان نوشتن، و فضای کافی. خطا باید به زبان قابل فهم نمایش داده شود.
- ذخیرهٔ مسیر باید از طریق قرارداد backend انجام شود؛ صرفاً تغییر local state در Flutter کافی نیست. بعد از ذخیره، UI وضعیت را دوباره بخواند و مسیر مؤثر را نشان دهد.
- یک action مشخص **Load model from this computer** / «بارگذاری مدل از سیستم» وجود داشته باشد تا کاربر فایل محلی GGUF را از file picker انتخاب کند.
- بارگذاری فایل محلی با دانلود از اینترنت یکی نیست: منبع `local_file` حفظ شود، فایل بررسی شود و در صورت نیاز به مخزن مدیریت‌شده به‌صورت امن کپی/انتقال یابد. فایل مبدا بدون رضایت کاربر حذف یا جابه‌جا نشود.
- مدل محلی فقط پس از اعتبارسنجی نوع/اندازه/دسترسی و تکمیل موفق عملیات به Downloaded Models افزوده شود. نام فایل به‌تنهایی اثبات runnable بودن نیست.

### 2.3 Models: layout و رفتار مشترک

- بخش Models دو زیر‌بخش داشته باشد:
  1. **Downloaded Models**
  2. **Discovery Models**
- یک فیلتر/انتخابگر سراسری برای منبع library وجود داشته باشد: **Hugging Face** یا **Ollama**. انتخاب منبع باید واقعی باشد و API، نتایج، اطلاعات و عملیات مناسب همان منبع را تغییر دهد؛ صرفاً تغییر label/ظاهر قابل قبول نیست.
- مدل‌ها در هر دو زیر‌بخش به‌صورت Grid کارت‌های کوچک نمایش داده شوند.
- صفحه‌بندی در هر صفحه دقیقاً حداکثر ۲۰ کارت داشته باشد؛ تعداد صفحه‌ها بر اساس تعداد نتایج واقعی محاسبه شود. جست‌وجو/تغییر منبع باید صفحه را به صفحهٔ اول برگرداند.
- هر کارت باید در حد دادهٔ موجود این اطلاعات را نشان دهد:
  - تصویر خود مدل؛ اگر تصویر اختصاصی وجود ندارد، تصویر جایگزین خانواده/سازندهٔ مدل (مانند Gemma یا Llama)؛ اگر هیچ‌کدام موجود نیست، placeholder بصری عمومی.
  - نام مدل و library/repository یا شناسهٔ آن.
  - توضیح مختصر و کاربرد پیشنهادی (مثلاً general assistant، coding، embedding، vision) بر اساس metadata معتبر؛ اطلاعات غایب باید «نامشخص» باشد، نه حدس.
  - اندازهٔ فایل/مدل در صورت موجود بودن.
  - سیستم‌عامل، معماری و نیازمندی سخت‌افزاری توصیه‌شده در صورت وجود دادهٔ معتبر.
  - نتیجهٔ سازگاری با سیستم جاری و دلیل آن.
- حاشیهٔ کارت سبز باشد اگر مدل طبق داده‌های معتبر و سیاست سازگاری برای دستگاه پشتیبانی می‌شود؛ قرمز باشد اگر ناسازگار است. نبود اطلاعات کافی نباید به‌اشتباه سبز اعلام شود؛ باید حالت خنثی/نامشخص با دلیل نمایش داده شود. تخمین منابع باید صریحاً تخمینی/راهنما باشد، نه تضمین اجرا.
- اطلاعات سازگاری باید دست‌کم OS، architecture، RAM در دسترس/کل، فضای ذخیره و backend مورد نیاز را لحاظ کند؛ برای موتور/مدل‌هایی که سخت‌افزار خاص می‌خواهند، همان شرط نیز بررسی شود.
- کارت‌ها باید در هر دو زیر‌بخش از نظر ساختار و ظاهر هماهنگ باشند؛ تفاوت اصلی Downloaded و Discovery فقط در وضعیت موجود بودن و actionهای مجاز است.

### 2.4 Downloaded Models

- فهرست مدل‌های موجود در مسیر مدیریت‌شده برای Hugging Face/مدل‌های فایل‌محور از inventory واقعی backend بیاید؛ برای Ollama، فهرست مدل‌های نصب‌شده از سرویس محلی Ollama بیاید. این دو storage model نباید به‌اشتباه یک مخزن واحد فرض شوند.
- کارت مدل دانلودشده همان metadata/compatibility card مربوط به Discovery را استفاده کند، با وضعیت Downloaded/Installed و بدون دکمهٔ Download.
- فایل انتخاب‌شده از سیستم پس از واردسازی و اعتبارسنجی موفق در بخش Downloaded Models دیده شود.
- خالی بودن مخزن باید پیام empty-state و action مناسب («Browse discovery models» یا «Load model from this computer») داشته باشد.

### 2.5 Discovery Models

- هر کارت Discovery باید `description` و `size_bytes` را از metadata واقعی provider دریافت کند. در Hugging Face، Backend باید فیلدهای revision/card را صریحاً درخواست کند، در صورت نبودن revision آن را از detail endpoint resolve کند، توضیح را از README همان revision بخواند و اندازهٔ کوچک‌ترین فایل GGUF را از metadata فایل‌ها یا tree API همان revision استخراج کند؛ اندازهٔ quantizationهای جایگزین نباید با هم جمع شود. در Ollama، جست‌وجو از `https://ollama.com/search` و توضیح از متن بخش `Readme` صفحهٔ رسمی مدل استخراج می‌شود؛ حجم کارت، حجم tag پیش‌فرض همان صفحه است. اگر provider مقداری را منتشر نکرده باشد، UI باید unavailable نشان دهد و مقدار تخمینی/ساختگی نسازد. برای نمایش size، `size_label` باید معنای مقدار را مشخص کند.

- نمایش مدل‌ها به‌صورت Grid و صفحه‌بندی حداکثر ۲۰ کارت در هر صفحه.
- برای Hugging Face از کاتالوگ معتبر و metadata مدل/فایل GGUF استفاده شود؛ برای Ollama از کاتالوگ عمومی Ollama استفاده شود. metadata باید منبع و شناسهٔ قابل پیگیری داشته باشد.
- دکمهٔ Download در کارت‌های قابل دریافت وجود داشته باشد. مدل ناسازگار/غیرقابل دریافت باید علت و وضعیت action مشخصی داشته باشد؛ نباید دکمه‌ای نمایش داده شود که عملیات واقعی ندارد.
- قبل از شروع دانلود باید رضایت صریح کاربر برای artifact مشخص گرفته شود. برای Hugging Face قرارداد review/pinned revision/SHA-256 فعلی حفظ شود؛ metadata قابل اعتماد و hash مورد انتظار باید قبل از ذخیره نهایی بررسی شوند.
- پس از تکمیل دانلود و اعتبارسنجی موفق، مدل در Downloaded Models ظاهر شود و در Discovery نیز وضعیت دانلودشده/غیرقابل دانلود مجدد داشته باشد.

### 2.5.1 کاربرد، محبوبیت و اعتبار ناشر در کارت Discovery

- عنوان کاربرد کارت باید از metadata معتبر مدل ساخته شود: در Hugging Face ابتدا pipeline_tag و سپس task tagهای منتشرشده؛ در Ollama فقط اطلاعاتی که از صفحهٔ عمومی همان مدل قابل استخراج است. نمونهٔ labelها شامل Text generation، Code generation، Image generation، Vision & text، Embeddings، Speech recognition و Speech generation است.
- نام provider/library مانند Hugging Face یا Ollama نباید به‌جای کاربرد مدل در بالای توضیح نمایش داده شود. اگر metadata برای تشخیص کاربرد کافی نیست، label باید Task unspecified باشد؛ دسته‌بندی حدسی و تبدیل مدل ناشناخته به Text generation مجاز نیست.
- تعداد دانلود و Like در همان کارت نمایش داده می‌شود. Hugging Face از شمارنده‌های رسمی API مدل استفاده می‌کند؛ Ollama فقط شمارنده‌هایی را نمایش می‌دهد که از صفحهٔ عمومی مدل استخراج شده‌اند. مقدار غایب با خط تیره نمایش داده می‌شود و هرگز صفر یا مقدار تخمینی فرض نمی‌شود.
- نشان طلایی فقط با trust_tier=verified_publisher نمایش داده می‌شود. برای Hugging Face این وضعیت از allowlist صریح ناشران معتبر پروژه می‌آید؛ برای Ollama از allowlist صریح خانواده‌های رسمی شناخته‌شده. Tooltip نام ناشر/خانواده را نشان می‌دهد. ناشر خارج از allowlist نشان طلایی نمی‌گیرد.
- این نشان، طبقه‌بندی curated در برنامه است و ادعای تأیید رمزنگاری‌شده یا endorsement از سوی provider نیست. تغییر allowlist باید همراه با شواهد و regression test باشد.


## 3. قرارداد UX دانلود و لغو

- هنگام hover روی کنترل Stop در progress ring، Tooltip باید درصد واقعی گزارش‌شده توسط backend را نمایش دهد؛ اگر درصد موجود نیست، نباید مقدار ساختگی نشان داده شود.
- پس از تأیید توقف task با وضعیت cancelled/interrupted/failed، action همان مدل باید Resume باشد و نه Download؛ Resume باید از partial bytes امن و revision-pinned موجود در backend ادامه دهد.

- کلیک Download باید عملیات واقعی backend را شروع کند و کارت همان مدل را به حالت در حال دانلود ببرد.
- action دانلود به یک progress ring دایره‌ای تبدیل شود که درصد پیشرفت واقعی را نمایش می‌دهد و در مرکز آن آیکون Stop قرار دارد.
- درصد باید از bytes دریافت‌شده/کل bytes یا منبع پیشرفت معتبر backend محاسبه شود؛ spinner تزئینی یا درصد ساختگی ممنوع است.
- با کلیک Stop، همان download task لغو شود؛ UI باید نتیجهٔ cancellation را از backend تأیید کند و وضعیت را به حالت پایدار برگرداند.
- cancellation باید در backend واقعی باشد، نه فقط مخفی‌کردن progress در Flutter. فایل partial باید به‌صورت امن مدیریت/پاک‌سازی شود و هیچ partial file به‌عنوان مدل دانلودشده فهرست نشود.
- برای جلوگیری از race condition، هر عملیات download شناسهٔ یکتا و lifecycle روشن داشته باشد: queued/running/cancelling/cancelled/failed/completed. دوبار کلیک، درخواست تکراری، قطع اتصال UI، timeout و خطای دیسک باید مدیریت شوند.
- در زمان تکمیل، digest/صحت موردنیاز بررسی و فایل به‌صورت اتمیک از نام موقت به نام نهایی منتقل شود؛ فقط بعد از این مرحله inventory به‌روز شود.
- خطا و لغو باید پیام قابل فهم و امکان retry داشته باشند؛ فایل نهایی معتبر موجود نباید با دانلود ناقص جایگزین شود.
- UI بعد از شروع، دریافت progress، stop و completion باید وضعیت را از backend sync کند؛ progress local-only قابل قبول نیست.

## 4. مرز Ollama و GGUF

- انتخاب Hugging Face معمولاً به دریافت artifactهای GGUF به مخزن مدیریت‌شده مربوط است.
- انتخاب Ollama از مدل‌های موجود/قابل دریافت Ollama و daemon محلی استفاده می‌کند. مدل‌های Ollama الزاماً فایل مستقل `.gguf` در مسیر managed GGUF نیستند.
- UI باید قرارداد هر provider را شفاف کند و نباید مدل Ollama را به‌عنوان فایل GGUF محلی معرفی کند، مگر آنکه backend واقعاً آن artifact را شناسایی کرده باشد.
- موتورهای inference و مدل‌ها دو چرخهٔ جدا هستند: نصب/اعتبارسنجی runtime، دریافت model artifact، و اثبات real generation هر کدام وضعیت مستقل دارند.

## 5. قرارداد API/backend و امنیت

- پیش از پیاده‌سازی، APIهای موجود در `backend/api/native_inference.py` و سرویس‌های مرتبط دوباره از روی Repository بررسی شوند؛ این سند جایگزین بررسی کد واقعی نیست.
- برای دانلود قابل توقف، API باید حداقل شروع دانلود، مشاهدهٔ وضعیت/progress، لغو دانلود و فهرست taskهای فعال/نتیجهٔ نهایی را پوشش دهد یا یک transport معادل با semantics قابل تست ارائه کند.
- برای تغییر مسیر storage، API باید مسیر مؤثر را بخواند، مسیر جدید را اعتبارسنجی/ثبت کند و خطاهای typed برگرداند. تغییر مسیر نباید فایل‌های موجود را بی‌اطلاع جابه‌جا کند.
- برای واردسازی local file، Flutter file picker و backend باید قرارداد امن و قابل تست داشته باشند؛ هر مسیر ارسالی باید در برابر symlink/path traversal و فایل‌های غیرعادی بررسی شود.
- هر درخواست غیرقابل اعتماد validate شود. metadata کاتالوگ، نام فایل و مسیر کاربر trusted فرض نشوند. از path traversal، symlink escape، overwrite ناخواسته، archive/path abuse و disk exhaustion جلوگیری شود.
- دانلود فقط با action صریح کاربر شروع شود؛ هیچ download/install در startup یا صرفاً با نمایش Discovery رخ ندهد.
- شبکه و فایل‌سیستم نباید روی UI thread مسدود شوند. timeout، retry و cancellation باید bounded باشند.
- logging شامل token/secret یا اطلاعات حساس نشود.
- عملیات دانلود، واردسازی و تغییر مسیر idempotency/locking مناسب داشته باشند تا race condition و duplicate work ایجاد نشود.

## 6. قرارداد وضعیت موتور و پیام‌های UI

- API status باید reason code و توضیح سازگار با وضعیت واقعی برگرداند. اگر `bundled_runtime_verified=true` است، نباید هم‌زمان `BUNDLED_RUNTIME_NOT_VERIFIED` گزارش شود.
- حالت‌های حداقل قابل تفکیک:
  - executable/runtime یافت نشد؛
  - runtime یافت شد اما bundle/signature/digest/architecture verification شکست خورد؛
  - runtime از نظر integrity معتبر است ولی real generation هنوز اثبات نشده؛
  - real generation smoke test موفق شده و مدل پاسخ غیرخالی داده است؛
  - موتور Ollama محلی قابل دسترسی است/نیست.
- UI باید «Not verified»، «Verified; generation not yet proven» و «Ready for generation» را از هم جدا کند.
- «Active» فقط وقتی نمایش داده شود که معنای آن روشن است: نصب بودن executable با فعال بودن سرویس و با موفقیت real inference یکسان نیست.
- Phase 25.7 همچنان **OPEN / NOT ACCEPTED** باقی می‌ماند تا native inference واقعی داخل برنامه با یک مدل واقعی روی دستگاه هدف اثبات شود. وجود binary یا پاس شدن hash به‌تنهایی معیار پذیرش نیست.

## 7. Acceptance criteria

این قرارداد زمانی در پیاده‌سازی پذیرفته می‌شود که همهٔ موارد زیر با شواهد واقعی برقرار باشند:

- [ ] صفحه فقط سه بخش سطح‌بالای تعیین‌شده دارد.
- [ ] مشخصات دستگاه و کارت‌های مجزای موتور، با وضعیت رنگی و توضیحات درست نمایش داده می‌شوند.
- [ ] تناقض reason code و runtime status رفع شده و regression test دارد.
- [ ] مسیر مدل‌ها و Edit با validation backend کار می‌کند.
- [ ] انتخاب فایل محلی GGUF واقعاً انجام می‌شود و مدل معتبر پس از واردسازی در Downloaded Models دیده می‌شود.
- [ ] منبع Hugging Face/Ollama واقعاً provider و API نتایج را عوض می‌کند.
- [ ] Discovery و Downloaded به شکل Grid، با تصویر/fallback و metadata/compatibility cards نمایش داده می‌شوند.
- [ ] حداکثر ۲۰ کارت در هر صفحه و pagination واقعی وجود دارد.
- [ ] compatibility با OS/architecture/resources/backend سنجیده می‌شود؛ unknown به‌اشتباه سبز نیست.
- [ ] Download پیشرفت واقعی را در حلقه نشان می‌دهد و Stop همان task را در backend لغو می‌کند.
- [ ] partial download هیچ‌وقت به‌عنوان مدل نهایی نمایش داده نمی‌شود؛ تکمیل فقط بعد از verification و atomic finalize پذیرفته می‌شود.
- [ ] تست‌های unit/service/API برای status mapping، pagination/provider switching، local import/path validation، download progress/cancel/failure/completion و inventory refresh اضافه و اجرا شده‌اند.
- [ ] تست‌های Flutter، backend و integration لازم روی محیط توسعهٔ محلی اجرا و evidence در Validation Log ثبت شده است.
- [ ] `docs/00_PROJECT_CONTEXT.md`, `docs/03_ARCHITECTURE_DECISIONS.md` در صورت نیاز، `docs/history/CHANGELOG.md`, `docs/history/VALIDATION_LOG.md` و این سند با وضعیت واقعی همگام‌اند.

## 8. ترتیب اجرای batch در چت پیاده‌سازی

1. بررسی مجدد canonical context، قراردادها، APIها، سرویس‌ها، مدل‌های داده و تست‌های فعلی.
2. تعریف bounded architectural batch برای backend status/storage/model lifecycle/download tasks.
3. افزودن تست‌های backend برای reason code، storage path contract، local import و lifecycle دانلود/cancel.
4. افزودن API/service لازم با امنیت و cancellation واقعی.
5. بازطراحی صفحه Flutter به دقیقاً سه بخش و ساخت reusable model cards/progress ring/pagination.
6. افزودن تست‌های Flutter برای status mapping، grid/pagination، provider filter، local import و progress/stop states.
7. اجرای validation محلی مستقیم؛ عدم اتکا به GitHub Actions به‌عنوان evidence پذیرش.
8. همگام‌سازی مستندات و changelog/validation log؛ ثبت صادقانهٔ تست‌هایی که هنوز روی Mac نیاز دارند.
9. commit موضوعی مستقیماً روی `main` طبق قوانین پروژه. ایجاد branch جدید ممنوع است.

## 9. وضعیت آغاز

این commit صرفاً نیازمندی و قرارداد محصول را ثبت می‌کند؛ هیچ ادعایی دربارهٔ پیاده‌سازی، دانلود واقعی، اجرای مدل یا پاس شدن تست‌ها ندارد. شروع implementation باید در handoff چت بعدی بر اساس همین قرارداد باشد.


## 7. Implementation progress — local GGUF import slice (2026-10-28)

The local-file import slice is implemented in source: the backend accepts a streamed GGUF upload, enforces a bounded size and safe filename, inspects GGUF metadata before publication, hashes the bytes, publishes without overwriting an existing model, and removes temporary partial files on failure. The Flutter screen uses the native file picker and streams the selected file; it does not move or delete the original. Import success does not enable generation or mark a runtime ready.

Implementation commit: `2fe375dec54bde272ba9f12934512b6ca45f1a49`. Local execution of the new tests, Flutter analyzer/tests, and macOS integration remains required before this slice can be marked validated.

## یادداشت پیاده‌سازی — پسوند فایل موقت در import GGUF (2026-10-29)

- parser متادیتای GGUF عمداً فقط مسیرهایی با پسوند نهایی `.gguf` را می‌پذیرد. فایل موقت واردسازی باید پسوند `.partial.gguf` داشته باشد تا موقت‌بودن آن مشخص بماند و parser فایل را رد نکند؛ نام نهایی و انتشار اتمیک مدل تغییر نمی‌کند.
- برای این رفتار regression assertion اضافه شده است. اجرای تست‌ها روی checkout محلی توسعه‌دهنده هنوز لازم است؛ تا دریافت شواهد واقعی، این اصلاح **VALIDATION PENDING** است و به معنی فعال شدن generation نیست.
\n\n## 2026-10-30 — Hugging Face resumable package acquisition (BACKEND SOURCE UPDATED; UI/VALIDATION PENDING)\n\n- Added a revision-scoped package downloader that stores files under a deterministic per-model directory, validates each filename/digest/optional size, retains `.myagent.partial` bytes after cancellation, resumes with HTTP Range, rejects invalid `Content-Range`, re-hashes the completed file, and publishes without overwriting an existing destination.\n- Added a bounded in-process package task manager and API endpoints to start/retry a reviewed file set, list/get task state, and cancel the active task. One accepted package request represents explicit consent for the complete file list at the pinned revision; each file is re-reviewed by the backend and its SHA-256 is compared before task creation.\n- Added focused contract tests for revision-specific storage paths, symlinked roots, traversal and metadata validation. These tests have NOT been executed in a local backend environment.\n- Important remaining gaps: task history itself is process-local (partial file bytes and the pinned package manifest persist, but task IDs/state do not survive process restart); Flutter Discovery cards are not yet wired to the package endpoints; Downloaded Models inventory/preparation/Ready lifecycle is not yet integrated. No model is marked Ready by this code.\n- Local Python tests, API tests, Flutter tests/analyzer, formatting, macOS build, and real multi-file/resume/cancel/restart tests were not run. Status remains PARTIAL / NOT ACCEPTED.\n\n

## 2026-10-30 — Hugging Face package preparation and task recovery

- The package completion marker is now written only after every downloaded .gguf artifact passes bounded GGUFMetadataParser inspection in addition to SHA-256/size verification. The marker stores inspected metadata and uses status downloaded_digest_verified_and_gguf_validated.
- Managed-model inventory accepts both the prior digest-only marker and the new validated marker for backward compatibility. New package entries expose inspected metadata, but remain ready=false, model_loaded=false, and generation_enabled=false; runtime verification and a real generation smoke test are separate gates.
- Package task snapshots are journaled atomically inside their revision-scoped package directory. On backend restart, queued/running/cancelling tasks are restored as cancelled with PROCESS_RESTARTED_PARTIAL_RETAINED; the same pinned package can be started again and the downloader resumes from retained partial bytes. Task progress is journaled at bounded 8 MiB intervals and on lifecycle transitions.
- The task journal is local state, not a trusted completion marker. Inventory continues to require the separate completion marker and verified file sizes.
- Source commits: fce0591283978dd5557a9e2b962043d4389e7083, 50281b9192db8f2557e758d89c441dae5c29c553, 22f73d7eae8891412d50fce3e37375773bb0292e, d5dec8d64628dd47f102851771e370cf04a37d5f.
- Focused restart-recovery regression source added in b62ff6238808ff5707a3e890b090e271958cd5c6 and cleanup in 666e11bfb933e310ab5c89e1cbcaa5095d1ff1a8. Tests have not been executed locally. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 6. قرارداد صفحه‌بندی Discovery Catalog

- صفحه‌بندی Hugging Face باید از cursor واقعی upstream استفاده کند. پارامتر offset در API عمومی Hub مبنای قابل اتکایی برای صفحه بعد نیست؛ پاسخ Link با رابطه rel="next" مرجع cursor بعدی است.
- Backend فقط مقدار cursor را از URL معتبر https://huggingface.co/api/models استخراج می‌کند و درخواست بعدی را همچنان به endpoint ثابت خودش می‌فرستد؛ cursor ورودی کاربر هرگز به‌عنوان URL یا host درخواست استفاده نمی‌شود.
- پاسخ Discovery مربوط به Hugging Face شامل models و next_cursor است. Flutter cursorهای صفحات بازدیدشده را نگه می‌دارد تا رفت‌وبرگشت Previous/Next بدون تکرار صفحه اول انجام شود. تغییر query یا provider باید cursor stack را reset کند.
- صفحه‌بندی Ollama از پارامتر صفحهٔ ۱-مبنای صفحهٔ جست‌وجوی عمومی استفاده می‌کند. چون UI هشت کارت و یک مورد look-ahead می‌خواهد، Backend باید در مرز صفحه‌های upstream نتایج باقی‌مانده را از صفحهٔ بعد تکمیل کند؛ محدود بودن تعداد لینک‌های HTML یک پاسخ نباید به‌عنوان انتهای کل کاتالوگ تفسیر شود.
- اندازهٔ صفحهٔ upstream Ollama در قرارداد فعلی ۲۰ مدل است؛ هر تغییر در ساختار صفحهٔ سایت باید با fixture و تست رگرسیون به‌روزرسانی شود. این مسیر همچنان discovery-only است و نباید دانلود یا generation را آغاز کند.
- [ ] اعتبارسنجی محلی تست‌های Python و Flutter، formatting، analyzer و بررسی زندهٔ چندین صفحه از هر دو upstream انجام شود.

## 2026-10-30 — Hugging Face catalog API query encoding

- The Hub models endpoint defines `expand` as a multi-value query parameter. Backend requests must encode each requested property as a separate `expand` value (for example, `expand=sha&expand=cardData`), not as one comma-separated value. A comma-separated string is rejected with HTTP 400 (`Invalid option ... at expand[0]`).
- A failure in the catalog's primary search request is surfaced by the Native Inference API as `502 HUGGING_FACE_CATALOG_UNAVAILABLE`; enrichment requests remain best-effort and must not invalidate otherwise valid search results.


## 2026-10-31 — Hugging Face package artifact size boundary

- A single GGUF artifact may be as large as 64 GiB; the earlier 8 GiB per-file cap incorrectly rejected valid large GGUF models with `INVALID_PACKAGE_SIZE`.
- The downloader now aligns its per-file ceiling with the existing 64 GiB aggregate package ceiling. The aggregate limit remains 64 GiB, so a package containing multiple files is still bounded by the same total.
- Actual streamed bytes remain bounded by the configured per-file ceiling and must exactly match reviewed `size_bytes`; SHA-256 verification, pinned revision, resume validation, safe publication, and GGUF parsing remain mandatory.
- Regression coverage accepts a file just above 8 GiB and rejects a file above 64 GiB. Local execution is pending.

## 2026-11-16 — Local GGUF hardware tuning persistence contract

- Hardware tuning controls in Local AI Setup are draft values until the user selects Save Changes. Discard changes restores the last successfully persisted values.
- The saved, schema-versioned settings are read by the local GGUF provider at generation time. The resolved CPU thread count, GPU layer count, context size and response-profile token budget are sent through the existing GGUF generation request and mapped by Backend to the corresponding llama.cpp CLI arguments.
- First-run defaults are CPU-only to avoid silently enabling accelerator offload before the user explicitly chooses and saves a hardware target.
- These options do not configure Ollama; Ollama retains its independent runtime/model options.
- Acceptance evidence still requires local Flutter format/analyzer/tests and a real GGUF generation with captured effective inference settings.


## 2026-11-17 — Shared model package lifecycle for MLX image generation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Image-generation model snapshots use the existing `HuggingFaceModelPackageTaskManager` and `HuggingFaceModelPackageDownloader` under the same managed `models/` directory. There is no second download task manager, credential store, resume journal, cache or model directory.
- The existing `POST /api/v1/native-inference/hugging-face/model-download-tasks` accepts optional `package_type=mlx_image`. Omission/default remains `gguf`; GGUF validation and existing behavior are preserved. The Desktop NativeInferenceService now exposes optional `packageType` for the existing Local AI Setup package task call.
- MLX image packages skip GGUF parsing and publish a separate completion status `downloaded_and_digest_verified`; inventory is exposed by `GET /api/v1/image-generation/models`. Runtime capability probing and successful generation remain separate from download completion.
- Nested model snapshot paths are accepted only as safe relative paths. Hugging Face metadata review now returns both LFS SHA-256 and Git `blobId` where available. Non-LFS files are verified using the Git object header `blob <size>\\0`; the downloader also records the computed SHA-256. Resume, cancellation, bounded package size and atomic completion markers remain shared.
- The MLX-Gen adapter uses only the managed runtime path `runtimes/mlx-gen/bin/mlxgen`, requires release `0.38.0`, and never auto-installs or searches arbitrary PATH. See `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`.
- Local validation and live Apple Silicon generation remain pending; no runtime/model readiness or end-to-end acceptance is claimed.

### Managed GGUF projector-to-model association

- A projector entry may carry `package_model_ids` from the verified managed-package inventory. Desktop resolves those IDs against the runnable `models` inventory and admits selection only when exactly one main model matches.
- Package association takes precedence over same-directory adjacency because valid package layouts may place the projector in a nested directory. If package association metadata is absent or empty, Desktop may use the existing strict adjacent-sidecar lookup for loose files.
- Zero or multiple matching main models remain non-selectable. The projector remains auxiliary inventory and is persisted only as the separate `mmproj_path` of the selected main-model Provider.


**Implementation follow-up (2026-11-19):** Additional hardening added atomic directory publication, per-file extraction off the async event loop, free-space admission, typed insufficient-storage errors, reserved-marker isolation and package-inventory file/size checks. Latest source tip: `5e5320a12028c3e112db2d42569bdccd6aa48745`. Local validation remains pending.

- Local-package GGUF inventory now associates nested projector sidecars with the inspected main GGUF candidates in the same imported package. This preserves explicit projector pairing for local imports. Latest source tip: `d37057a0ea6bc417cc39ae6ae6c72907d0081b64`; local validation remains pending.


## 2026-11-19 — Manually managed MLX image-folder activation

- The image-generation inventory now includes direct child folders of the configured managed model root when they contain a valid JSON-object `config.json` and at least one non-empty `.safetensors` file.
- The candidate is exposed with `source_kind=managed_model_folder`, `status=discovered_unverified`, `runtime_verified=false` and `generation_enabled=false`. It appears in Chat → Add Model → Image generation & editing through the existing image-model inventory.
- Desktop submits only a deterministic folder-derived synthetic repository/revision identity. Backend resolves that identity to one direct child of the canonical managed model root; absolute paths are never accepted from Desktop.
- Activation requires the pinned MLX-Gen runtime and explicit `text-to-image` capability output. Generate and Edit both re-resolve the same folder and reject a changed inventory fingerprint. Existing Hugging Face package activation remains supported.
- Discovery/activation are read-only. Hidden/reserved folders, Hugging Face package folders, symlinks, special files, path escapes and incomplete folders are rejected; recursive inventory is capped at 20,000 files.
- This supports only local folder layouts accepted by MLX-Gen 0.38.0. It does not imply that arbitrary copied formats or all model families are runnable. Local Backend validation and real Apple Silicon FLUX generation/editing remain pending; see ADR-089 and `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`.



## 2026-11-19 — Unified local inventory and automatic Local Provider registration

- Downloaded Models is a single inventory. Managed GGUF artifacts, imported generic packages, manually copied model folders and completed MLX image packages/folders are combined into the same Desktop card list. Image generation is a model specialty shown on the card, not a separate inventory category.
- On refresh, Backend idempotently reconciles safe discovered artifacts into ProviderRegistry. The stable Local Provider identity is derived from the canonical resolved model path, so the same physical model discovered by the generic and MLX image inventories does not create duplicate Providers.
- Managed Provider definitions carry managed_model, model_id, inventory_identity, source_kind, artifact_type, detected_capabilities, capability_state and runtime_state. The initial registry entry is disabled and runtime_state=unverified; architecture metadata can declare a specialty but does not prove runtime compatibility.
- Provider registration never fabricates a generic inference endpoint. The Local Providers panel displays the discovered entry and specialty metadata, but generic enable/edit controls are withheld until a task-specific runtime adapter is verified. Chat continues to receive enabled Providers only.
- Eligible MLX image cards retain the existing explicit Prepare/Activate action. A successful inventory refresh alone does not activate a model or enable generation.
- Both local ZIP import and manual copy into the managed model root converge on the same inventory reconciliation. Payload files remain read-only during discovery and registration.
- Security remains fail-closed: symlinked model roots are rejected, paths must resolve to existing managed artifacts, config metadata is bounded and JSON-object-only, and imported-package traversal/size/integrity checks remain in force.
- Local validation is pending. Required focused checks: tests.test_local_model_provider_sync, tests.test_local_model_package_api, tests.test_local_image_folder, tests.test_image_generation_api, tests.test_native_inference_api; then targeted compileall/Ruff and Desktop formatter/analyzer/widget tests. Real FLUX runtime activation, generation/editing and asset lifecycle remain separate acceptance gates.

- Backend also rejects generic Provider API edit/enable requests for managed definitions whose runtime_state is unverified. This prevents an API caller from bypassing the Desktop guard and attempting to activate a metadata-only entry.


## 2026-11-20 — Explicit Provider registration boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Local model inventory endpoints are read-only with respect to ProviderRegistry. Download, import, direct-folder discovery and inventory refresh must not create Provider definitions.
- Backend annotates discovered artifacts with architecture-derived detected_capabilities, capability_state and runtime_state metadata only. No provider_id is generated by discovery.
- The Provider-definition list filters legacy managed_model metadata entries so old automatic registrations do not appear as user-added Providers. Generic enable/edit protections remain in place for legacy records.
- Providers → Add Local AI Providers merges Ollama, GGUF, imported package/direct-folder and downloaded MLX image inventories. Known specialties are grouped by capability; unknown architecture is shown under Unclassified local models rather than guessed from a filename or extension.
- Inventory-only candidates are visible but non-selectable until a verified task-specific runtime adapter exists. Existing GGUF and Ollama Provider creation remains an explicit user action. MLX image Prepare/Activate remains on its existing image-model lifecycle; it is not represented as a generic Chat Provider.
- This supersedes the automatic ProviderRegistry reconciliation behavior recorded in the 2026-11-19 ADR-090 implementation note. See ADR-091. Local Backend/Flutter tests, formatter/analyzer and macOS visual acceptance are pending.

## 2026-11-20 — Dedicated Image Generation Provider lifecycle (ADR-090; LOCAL VALIDATION PENDING)

- Managed MLX image artifacts remain inventory-only until the user explicitly adds a typed Image Generation Provider. Discovery does not write Provider records.
- The dedicated Provider registry stores stable model/runtime identity and exact fingerprints only; it never stores arbitrary model paths or routes through generic ProviderFactory.
- Provider creation requires an exact downloaded repository/revision and a matching live MLX-Gen activation. New records start disabled.
- Enable is rejected until successful local generation has registered VERIFIED evidence for the same runtime/model fingerprint pair. Disable/remove only update Provider metadata and never delete or mutate model artifacts.
- Per-conversation Image Generation selection remains separate from Active Provider state. Removing a selected model from Chat does not disable the Provider.
- Local Backend and Flutter validation for this lifecycle is pending; no runtime acceptance is claimed.

**Execution-time enforcement:** Generate/Edit re-check the typed Provider registry. If a Provider record exists, execution must match its exact runtime/model fingerprints. A disabled Provider may pass only the declared first-generation verification probe; subsequent generation and all edits are rejected until the Provider is enabled. An enabled Provider with stale fingerprints is rejected rather than silently rebound. The model inventory marks a Provider executable only when its persisted enabled state, current activation fingerprints and VERIFIED capability evidence all match.

## 2026-11-23 — Generic model package handoff hardening (SOURCE COMMITTED; VALIDATION PENDING)

After a verified model-package download, Desktop refreshes the managed inventory and routes the exact repository/revision model identity to Runtime Management when it can be resolved. Pinned source task identifiers are preserved verbatim; the UI does not rewrite hyphenated pipeline tags. Backend compatibility and consent review enforce the pinned task when present.

Inventory does not infer a runnable artifact from file size. Only a bounded-inspector-supported GGUF or Safetensors artifact is selected, with deterministic path ordering and package-root/size checks. Packages with unsupported or ambiguous contents remain visible but cannot enter Runtime installation review or inference.

The only concrete managed inference adapter remains GGUF text generation through llama.cpp-cli. Local Backend/Flutter tests and full Download-to-Inference acceptance remain pending.


## 2026-11-24 — T1 Unified Model Inventory Contract (ACCEPTED; DEVELOPER-LOCAL VALIDATION PASS)

The additive canonical endpoint `GET /api/v1/native-inference/models/inventory` now aggregates:
- Hugging Face-backed model packages already present in the managed model store, keyed by repository, immutable Hub revision and selected package artifact where applicable.
- Models already present in the loopback Ollama daemon, keyed by exact model name/tag and by provider-reported SHA-256 digest only when that digest has valid syntax.
- Legacy/local managed artifacts without Hub provenance, retained as `local_file` rather than relabeled as Hugging Face.

The response separates source identity from storage ownership, exposes provider availability independently, and carries explicit inspection and lifecycle state. Ollama daemon unavailability does not hide managed inventory. Ollama family metadata is not promoted to model architecture; no task is inferred from model names/tags. The endpoint is read-only and never claims compatibility, installability, activation, generation or readiness.

The previous `GET /models` and `GET /ollama/models` routes remain available. The T1 contract and schema are documented in `docs/protocols/UNIFIED_MODEL_INVENTORY_CONTRACT.md`. Existing model handoff and Compatibility consumers have not yet migrated; that work belongs to T2/T3.

**Validation:** developer-local Ruff, focused Backend unittest, compileall and `git diff --check` are pending on the current `main`. This is source implementation, not T1 acceptance.


## 2026-11-24 — T2 Install engine entry flow (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Downloaded Models → Discovery Runtime handoff now carries source-aware identity for Hugging Face and Ollama models. Desktop retains the card's provider model ID, source kind, immutable/provider revision, package-relative artifact ID and canonical task. Ollama's installed-model list is refreshed on screen initialization and on Downloaded Models refresh; the handoff represents the daemon as the storage owner and does not fabricate a managed model path.

The Backend re-resolves the selection through `GET /api/v1/native-inference/models/inventory`, rejects ambiguous or stale references, checks task assertions against canonical inventory metadata, and returns the model's inspection and lifecycle facts with the Runtime Discovery response. An unavailable Ollama daemon has a distinct 503 result. Unknown task/architecture remain unknown and do not block read-only Runtime source search.

This is a discovery handoff only. T2 does not implement Ollama compatibility profiles, install authorization, managed Runtime installation, activation, inference or readiness. T3 owns compatibility-backed recommendation integration.

Focused Backend and Desktop validation is pending developer-local execution; commands are recorded in `docs/history/VALIDATION_LOG.md`.

## whisper.cpp model acquisition and ASR — 2026-11-26

The existing Hugging Face model-package task flow now accepts the dedicated whisper_cpp package type. It is restricted to the official ggerganov/whisper.cpp repository, a pinned revision, one ggml-*.bin artifact, and source metadata tagged automatic_speech_recognition. The normal metadata review, explicit consent, digest/size verification, managed model root and completion marker are reused; no parallel downloader or storage location is introduced.

GET /api/v1/native-inference/whisper/models exposes only completed digest-verified packages. Authenticated POST /api/v1/native-inference/whisper/transcribe-managed accepts a bounded WAV/MP3/FLAC/OGG upload and opaque model ID, then dispatches only through the exact active whisper.cpp Runtime and execution lease. Desktop `NativeInferenceService` exposes inventory and multipart transcription calls. The Native Inference screen now includes a dedicated ASR section with verified-model selection, supported local audio-file selection, active-Runtime gating, bounded transcription dispatch and selectable transcript/error output. The section does not install or activate a Runtime and does not download models; those remain in the existing UMRP and managed model-package flows. Local Flutter formatting, widget tests and analyzer validation for this screen slice are pending, as is real runtime/model-backed transcription smoke.


## 2026-11-29 — Task-aware GGUF Runtime resolution for Wan 2.2

GGUF is a container/weight format, not a sufficient Runtime compatibility key. Desktop Runtime resolution now combines the downloaded artifact format with the model task. The bundled catalog adds `leejet/stable-diffusion.cpp` for `gguf` + `video_generation`; `ggml-org/llama.cpp` remains `gguf` + `text_generation`. Task aliases such as `Text-to-Video` normalize to `video_generation`. When format/task do not identify exactly one Runtime, resolution returns unknown rather than guessing. The catalog contract now contains 31 unique entries. This identifies the correct engine for `off-grid-ai/Wan2.2-TI2V-5B-GGUF:Wan2.2-TI2V-5B-Q4_K_S.gguf`; it now has a managed official-release install path for macOS arm64 with a conservative CPU target; the Runtime is published inactive and no inference adapter or model readiness is implied. The model card also requires `umt5-xxl-encoder-Q4_K_M.gguf` from `off-grid-ai/Video-Companions-GGUF` and `wan2.2_vae.safetensors`. Local validation pending.


### Follow-up clarification — Hugging Face display labels and install boundary

The catalog task normalizer also handles the actual Desktop display label generated by the current model catalog (`Text To Video`, with spaces). For `stable-diffusion.cpp`, Desktop presents a **Requires stable-diffusion.cpp** compatibility badge rather than a misleading Install engine action, because the exact host/release candidate is unavailable or the engine is not yet installed; the separate stable-diffusion.cpp engine card exposes the consented Install flow when an exact official release is available.


## Complete pinned Hugging Face package download contract (2026-12-08)

For Discovery model-package downloads, the client must submit the complete model_files inventory returned for the exact immutable Hugging Face revision. The Backend re-resolves that revision, requires an untruncated inventory of at most 256 files with source-verified digest and size metadata for every entry, and compares the submitted filenames, SHA-256/Git blob digests and sizes against the complete source inventory. Partial weight-only requests are rejected. Whisper's explicit single-artifact selection is the exception; it is not treated as a repository package.

The verified completion marker contains package_complete: true. Legacy markers without this field are treated as requiring completion. Completion may extend an existing package only when the old manifest's file entries are an exact subset of the newly reviewed pinned inventory. Existing files are digest-verified and retained; missing files are downloaded and verified; the completion marker is atomically updated after the package operation succeeds. This flag describes completion of the reviewed repository file set, not model loading, runtime compatibility, readiness, or generation enablement.

Source implementation: fe9a1b4d03bac2957613d7dbf7d0edd3368fe073 and 31b6b7afd9dd27365a2456610b53abe5993c13ae. Local validation pending.


### Gated repository metadata

Pinned repository detail requests may use the locally stored Hugging Face credential. The token is sent only as an Authorization bearer header to the fixed Hugging Face metadata API and is not returned in catalog responses. HTTP 401 and 403 are mapped to authentication-required and access-denied codes respectively; other catalog failures remain unavailable errors. Package file review reuses the bounded metadata response within one request rather than issuing one full metadata fetch per file.

Source correction commits: 7d69563d4ac4a9ccf96a9bca4858283f1f47a964 and 43be53db0b4d1740c6c948c9d5692621ede0e562. Local validation pending.
