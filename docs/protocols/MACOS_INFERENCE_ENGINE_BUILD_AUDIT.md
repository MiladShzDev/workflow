
## Candidate toolchain جداگانه برای مک فعلی (2026-10-27)

فایل `desktop/macos/InferenceEngines/build-lock.macos-27-candidate.json` نسخه‌های گزارش‌شدهٔ Xcode 27.1 (27A9275)، SDK 27.0، CMake 3.31.6، Ninja 1.12.1، Git 2.54.0، Python 3.14.6 و LLVM 19.1.7 را ثبت می‌کند. این فایل صرفاً candidate آزمایشی است؛ `build-lock.json` اصلی دست‌نخورده می‌ماند و candidate وضعیت `CANDIDATE_NOT_BUILD_VALIDATED` دارد.

اسکریپت‌های `check-toolchain.sh`، `evaluate-current-toolchain.sh` و `build-cmake-candidates.sh` اکنون می‌توانند مسیر lock را از متغیر `MYAGENT_ENGINE_BUILD_LOCK` دریافت کنند. اگر متغیر تنظیم نشود، lock اصلی استفاده می‌شود. اجرای واقعی ارزیابی، کنترل toolchain، build و smoke test هنوز باید روی مک انجام شود. نسخهٔ Python 3.14.6 به‌خصوص برای MLC-LLM تأییدشده نیست؛ این candidate به‌تنهایی مبنای پذیرش یا تغییر manifest نیست.
# ممیزی ساخت موتورهای استنتاج macOS ARM64

**وضعیت:** ممیزی سورس انجام شد؛ فرمان‌های ساخت هنوز روی مک هدف اجرا و تأیید نشده‌اند.  
**مرجع نسخه‌ها:** `build-lock.json` و commitهای immutable آن.  
**محدوده:** runtime موتورهای native؛ وزن‌های مدل عمداً خارج از بستهٔ برنامه‌اند.

## یافته‌های مبتنی بر سورس قفل‌شده

### llama.cpp — `620d2225cc436ab0b001e3200e590e3b286ef9ab`

- پروژهٔ مستقل CMake است و زیرساخت Metal در سورس ggml قرار دارد.
- تنظیمات manifest شامل `GGML_METAL=ON`، `GGML_METAL_EMBED_LIBRARY=ON`، `GGML_NATIVE=OFF` و `BUILD_SHARED_LIBS=OFF` است.
- خروجی هدف فعلی `llama-cli` و `llama-gguf` است؛ وجود و نام واقعی خروجی‌ها باید بعد از build بررسی شود.
- تست پذیرش باید یک GGUF جداگانهٔ تست را بارگذاری کند و تولید توکن غیرخالی را اثبات کند. وزن مدل داخل bundle موتور قرار نمی‌گیرد.

### ONNX Runtime — `6af1a932e2286d5c58166085d24c68783033edee`

- `build.sh` در macOS، `tools/ci_build/build.py` را اجرا می‌کند.
- دستور ثبت‌شده در manifest از `--config Release --build_shared_lib --parallel --use_coreml --compile_no_warning_as_error --skip_submodule_sync` استفاده می‌کند.
- `--skip_submodule_sync` فقط زمانی قابل قبول است که سورس و تمام submoduleها از قبل آماده و با gitlinkهای commit قفل‌شده تطبیق داده شده باشند؛ اسکریپت آماده‌سازی فعلی این شرط را بررسی می‌کند.
- build موفق به‌تنهایی اثبات CoreML نیست. باید فهرست Execution Providerهای runtime ساخته‌شده و اجرای inference روی یک ONNX نمونهٔ مجاز بررسی شود.
- وابستگی‌های واقعی build، از جمله protobuf و ابزارهای تولیدشده، باید با سورس قفل‌شده و شواهد build ثبت شوند؛ نسخهٔ آن‌ها در این مرحله به‌صورت حدسی تثبیت نمی‌شود.

### MLC LLM — `8978ea9aec626d64096aaa92fbc89bda2e3ea802`

- `CMakeLists.txt` وابستگی‌های C++ زیر را مستقیماً به‌عنوان subproject می‌سازد: TVM، tokenizers-cpp و XGrammar؛ همچنین از stb و picojson استفاده می‌شود.
- `pyproject.toml` نسخهٔ پروژه را `0.20.0.dev0` نشان می‌دهد و وابستگی‌هایی نظیر `apache-tvm-ffi`، `torch`، `transformers` و `sentencepiece` دارد. این فهرست، lock کامل نسخه و hash پکیج‌ها نیست.
- هنوز مدل هدف و model profile پذیرفته‌شده‌ای در manifest انتخاب نشده است. بنابراین انتخاب نسخه‌های Python یا ادعای آمادگی generation پیش از تعیین مسیر ساخت و پروفایل مدل معتبر نیست.
- باید ابتدا روشن شود که مسیر نهایی بسته‌بندی از runtime بومی C++ استفاده می‌کند یا Python؛ بسته‌بندی Python runtime بدون فهرست وابستگی‌های دقیق و hash-locked قابل پذیرش نیست.
- پذیرش نهایی به سازگاری دقیق runtime، پیکربندی مدل، tokenizer، کتابخانهٔ کامپایل‌شده و target/backend و تست generation نیاز دارد. فایل وزن مدل در این فرایند به‌عنوان artifact جداگانهٔ مدل باقی می‌ماند.

### whisper.cpp — `d1be6fde11ac6e0407606b4e42fe72d34add8037`

- پروژهٔ مستقل CMake است و گزینهٔ `WHISPER_COREML` در CMake وجود دارد؛ مقدار پیش‌فرض آن `OFF` است.
- manifest فعلی نیازمند تنظیم صریح CoreML است. پروفایل candidate، `WHISPER_COREML=ON` و `WHISPER_COREML_ALLOW_FALLBACK=ON` را اعمال می‌کند: چارچوب Core ML در باینری موجود است، اما نبود encoder جداگانهٔ `.mlmodelc` نباید initialization را متوقف کند.
- در صورت نبود encoder یا شکست بارگذاری آن، کد pinned در `whisper.cpp` با فعال‌بودن fallback از مسیر encoder خارجی صرف‌نظر می‌کند و به مسیر ggml ادامه می‌دهد؛ با `GGML_METAL=ON` امکان استفاده از Metal باقی می‌ماند. این حالت **اثبات Core ML acceleration نیست**.
- smoke test باید با فایل صوتی کوچک و وزن Whisper که جداگانه تأمین شده اجرا شود و متن رونویسی‌شدهٔ غیرخالی را بررسی کند؛ تست Core ML فقط وقتی معتبر است که encoder `.mlmodelc` واقعاً بارگذاری شود.

## سیاست toolchain در این مرحله

- مک گزارش‌شده Apple Silicon با معماری `arm64` است، اما Xcode/SDK و نسخه‌های ابزار با baseline فعلی برابر نیستند.
- baseline قفل‌شده تغییر نمی‌کند تا همهٔ موتورهای موردنیاز با یک candidate toolchain ساخته شوند و تست‌های واقعی را بگذرانند.
- از نصب نسخه‌های شناور یا اجرای `brew install` بدون قفل و بررسی دقیق نسخه/منبع خودداری شود. ابتدا باید archive یا package دقیق، checksum و روش نصب قابل‌تکرار برای ابزارهای موردنیاز ثبت شود.
- `cmake`، `ninja`، `git`، Python، LLVM، protobuf و model compiler tooling وابستگی‌های زمان ساخت‌اند؛ نباید صرفاً به‌دلیل نیاز build داخل `.app` کپی شوند.
- تا زمان تأیید محلی، هیچ فرمانی در این سند «ساخت موفق» تلقی نمی‌شود و manifest باید `not_packaged` و تمام readiness flagها `false` بمانند.

## ترتیب اجرایی

1. نصب/آماده‌سازی toolchain نسخه‌قفل‌شده در محیط مجزا و ثبت checksumها؛ بدون تغییر baseline پروژه.
2. اجرای `check-toolchain.sh` و ثبت خروجی واقعی.
3. ساخت مستقل llama.cpp و whisper.cpp با گزینه‌های manifest؛ ذخیرهٔ logهای configure/build و ثبت دقیق artifactها.
4. ساخت ONNX Runtime با CoreML EP و اثبات provider از runtime ساخته‌شده، سپس inference روی مدل نمونهٔ جداگانه.
5. تعیین تصمیم بسته‌بندی MLC (native C++ یا Python)؛ تهیهٔ lock کامل وابستگی‌ها؛ ساخت runtime و انتخاب model profile مجاز قبل از smoke test generation.
6. برای هر خروجی، بررسی `lipo -archs`، زنجیرهٔ `otool -L`، وابستگی‌های غیرسیستمی، SHA-256، مجوزها و امضا.
7. فقط پس از عبور تست‌های واقعی، staging در مسیرهای برنامه، تولید SBOM/notices/metadata و به‌روزرسانی manifest.
8. اجرای تست‌های محلی روی مک توسعه‌دهنده؛ GitHub Actions به‌تنهایی evidence پذیرش محسوب نمی‌شود.

## وضعیت شواهد

این ممیزی از سورس‌های قابل‌مشاهده در commitهای قفل‌شده و فایل‌های repository تهیه شده است. فرمان ساخت روی مک کاربر اجرا نشده است. نسخه‌های دقیق وابستگی‌های انتقالی، صحت ساخت، خروجی‌های باینری، CoreML/Metal فعال، امضا و smoke test همچنان **تأییدنشده** هستند.


## 2026-11-02 — Developer-reported llama.cpp model-backed smoke evidence (candidate only)

- On the developer's Apple M4, the pinned candidate `llama-cli` loaded `~/.myagent/models/dolphin3-ollama.gguf` (GGUF v3; 292 tensors; 77 metadata entries; runtime quantization label `Q4_K - Medium`; 4.58 GiB) and generated non-empty text. The model remains outside the application/candidate payload.
- The supplied verbose runtime excerpt reports KV-cache layers 19–31 on `MTL0`, a 64 MiB MTL0 KV buffer, a 116.51 MiB MTL0 compute buffer, a 32.52 MiB CPU compute buffer, and multiple compiled/loaded Metal kernels. This supports that Metal compute was active during model-backed generation.
- The excerpt does not show the summary count for model weight layers offloaded to GPU. KV-cache placement must not be represented as weight-layer offload. Capture the explicit offload summary from the start of the verbose log before claiming a layer count or complete GPU residency.
- Developer-reported throughput was approximately 19.9–20.2 generated tokens/s, with prompt processing approximately 73–89 tokens/s across the supplied runs. The verbose run was capped at 64 generated tokens and context 512; this is a smoke test, not a benchmark or quality evaluation.
- The separately downloaded Qwen 27B NVFP4 GGUF has not been tested for format/backend compatibility or execution. Its 15.95 GiB weight file exceeds the host's 16 GiB unified-memory capacity by itself; do not attempt execution on this host without a separately reviewed memory/compatibility plan.
- This evidence is user-reported and does not establish packaged runtime acceptance, signing/notarization, or readiness. Candidate and all readiness flags remain not accepted/false.


### 2026-11-02 supplemental evidence — explicit 33/33 Dolphin layer offload (USER-REPORTED)

- The developer subsequently extracted the explicit model weight-layer placement summary from the verbose log: `offloading 31 repeating layers to GPU`, `offloading output layer to GPU`, and `offloaded 33/33 layers to GPU` (reported twice in the log).
- The associated buffer report shows `CPU_Mapped model buffer size = 281.82 MiB` and `MTL0_Mapped model buffer size = 4403.50 MiB`. Together with the previously supplied Metal kernel and MTL0 compute/KV evidence and successful text generation, this establishes full 33/33 layer offload for the tested Dolphin run on the Apple M4 candidate.
- Scope limitation: this does not establish that every runtime allocation is GPU-resident, nor does it validate Qwen NVFP4, other architectures, packaged-app runtime, signing/notarization, or full product acceptance. Candidate remains NOT ACCEPTED.
