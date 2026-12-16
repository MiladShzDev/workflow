## ساختار اجرایی داخل app bundle و امضای کد

در مقصد `Contents/Frameworks/InferenceEngines/` فقط فایل‌های اجرایی Mach-O قرار می‌گیرند: `llama-cli`، `llama-server`، `llama-gguf` و `whisper-cli`. پوشه‌های سورس‌مانند `llama.cpp/` و `whisper.cpp/` در این مسیر stage نمی‌شوند؛ این پوشه‌ها bundleهای قابل‌شناسایی macOS نیستند و می‌توانند باعث خطای `bundle format unrecognized` هنگام Code Signing شوند. ساختار سورس candidate در مسیر artifact محلی بدون تغییر می‌ماند. مسیر backend verifier و bootstrap باید با این مقصد flat یکسان باشد. پس از build، امضای nested executables و سپس امضای outer app همچنان الزامی است. Xcode فقط زمانی payload قبلی را کامل تلقی می‌کند که هر چهار executable از جمله `llama-server` و هر دو inventory metadata موجود باشند؛ payload قدیمی فاقد server باید با یک `.app` تمیز دوباره ساخته شود. این تغییر به‌تنهایی موفقیت امضا یا inference را ثابت نمی‌کند.

## اصلاح پیکربندی CMake برای llama.cpp

در revision قفل‌شدهٔ فعلی، target مربوط به tools/cli به llama-server-impl لینک می‌شود و tools/CMakeLists.txt، زیرپروژه‌های CLI و server را فقط وقتی LLAMA_BUILD_SERVER=ON است اضافه می‌کند. هم‌زمان، unified app با LLAMA_BUILD_APP=ON می‌تواند حتی در حالت خاموش‌بودن server به target غایب llama-server-impl لینک کند.

اسکریپت candidate اکنون LLAMA_BUILD_SERVER=ON، LLAMA_BUILD_APP=OFF و LLAMA_OPENSSL=OFF را تنظیم می‌کند: CLI و targetهای وابسته تعریف می‌شوند، unified app اضافی ساخته نمی‌شود و وابستگی OpenSSL/Homebrew که در log قبلی با deployment target ناسازگار گزارش شد، برای این candidate غیرفعال می‌ماند. این تغییر فقط پیکربندی ساخت candidate است؛ موفقیت build، نبود همهٔ وابستگی‌های خارجی یا smoke test را اثبات نمی‌کند.

Build directory قبلی با profile ناسازگار ساخته شده است و اسکریپت عمداً cache آن را overwrite نمی‌کند. برای اجرای مجدد، از یک MYAGENT_ENGINE_ARTIFACT_ROOT جدید و خالی استفاده کنید.

---


## کاندیدای مستقل برای macOS 27

فایل `build-lock.macos-27-candidate.json` یک candidate جداگانه بر اساس محیط گزارش‌شدهٔ توسعه‌دهنده است: Xcode 27.2 (27B52)، macOS SDK 27.2، CMake 3.31.6، Ninja 1.12.1، Git 2.54.0، Python 3.14.6 و LLVM 19.1.7. این فایل **baseline پذیرفته‌شده نیست** و `build-lock.json` اصلی را جایگزین نمی‌کند. وضعیت آن `CANDIDATE_NOT_BUILD_VALIDATED` باقی می‌ماند؛ سازگاری Python 3.14 با ONNX Runtime/MLC-LLM و سایر موتورهای خارج از این ساخت CMake هنوز اثبات نشده است. این lock فقط قرارداد ساخت candidateهای llama.cpp و whisper.cpp را با محیط گزارش‌شده تطبیق می‌دهد.

ابتدا گزارش محیط را در برابر candidate تولید کنید:

```bash
MYAGENT_ENGINE_BUILD_LOCK=desktop/macos/InferenceEngines/build-lock.macos-27-candidate.json \
  bash desktop/macos/InferenceEngines/scripts/evaluate-current-toolchain.sh
```

سپس کنترل سخت‌گیرانهٔ نسخه‌ها را با همان candidate اجرا کنید:

```bash
MYAGENT_ENGINE_BUILD_LOCK=desktop/macos/InferenceEngines/build-lock.macos-27-candidate.json \
  bash desktop/macos/InferenceEngines/scripts/check-toolchain.sh
```

پس از آماده‌بودن سورس‌های دقیق، ساخت candidateهای llama.cpp و whisper.cpp نیز همان lock را دریافت می‌کند:

```bash
MYAGENT_ENGINE_BUILD_LOCK=desktop/macos/InferenceEngines/build-lock.macos-27-candidate.json \
  bash desktop/macos/InferenceEngines/scripts/build-cmake-candidates.sh
```

انتخاب lock از طریق `MYAGENT_ENGINE_BUILD_LOCK` برای هر سه اسکریپت اختیاری است؛ در صورت تنظیم‌نشدن، رفتار پیش‌فرض همچنان به `build-lock.json` اصلی وابسته است. این قابلیت فقط انتخاب قرارداد نسخه‌ها را کنترل می‌کند و سازگاری یا موفقیت ساخت را تضمین نمی‌کند. baseline و manifest فقط پس از build و smoke test واقعی همهٔ موتورها قابل بررسی برای ارتقا هستند.
# منبع نسخه‌بندی‌شدهٔ موتورهای استنتاج macOS ARM64

این پوشه مرجع نسخه‌بندی‌شدهٔ **منبع، قفل نسخه‌ها و ابزارهای ساخت** است؛ خروجی‌های باینری محلی در Git ثبت نمی‌شوند. مدل‌ها/وزن‌ها نیز عمداً خارج از این چرخه هستند.

## قرارداد

- منبع حقیقت نسخه‌ها: `build-lock.json`؛ هر مخزن با SHA کامل ۴۰ کاراکتری مشخص می‌شود.
- دریافت سورس فقط در زمان توسعه/ساخت انجام می‌شود؛ برنامهٔ MYAGENT هنگام اجرا چیزی از اینترنت دریافت نمی‌کند.
- submoduleها با gitlinkهای همان commit و به‌صورت recursive همگام می‌شوند.
- سورس موجود و dirty هرگز پاک یا overwrite نمی‌شود. اگر checkout مدیریت‌شده تغییر محلی داشته باشد، اسکریپت متوقف می‌شود.
- ابزارهای build مانند CMake و Ninja ابزار توسعه‌اند و نباید به `.app` کپی شوند.
- خروجی‌های پذیرفته‌شده باید بعداً در مخزن artifact نسخه‌بندی‌شده منتشر و با SHA-256، معماری، وابستگی‌ها، مجوزها و شواهد smoke test ثبت شوند.
- تا زمانی که build، audit و smoke test واقعی روی Apple Silicon اجرا نشده، وضعیت manifest باید `not_packaged` و همهٔ readiness flagها `false` بمانند.

## آماده‌سازی سورس‌ها

از ریشهٔ repository:

```bash
bash desktop/macos/InferenceEngines/scripts/prepare-sources.sh
```

پیش‌فرض، سورس‌ها در `build/macos-arm64-inference-sources/` قرار می‌گیرند. برای مسیر دیگری، متغیر `MYAGENT_ENGINE_SOURCE_ROOT` را تنظیم کنید.

## کنترل محیط ساخت

```bash
bash desktop/macos/InferenceEngines/scripts/check-toolchain.sh
```

این کنترل برای میزبان Apple Silicon و نسخه‌های قفل‌شده در `build-lock.json` طراحی شده است. نسخهٔ Xcode/SDK باید با baseline قفل‌شده منطبق باشد.

## مرز این مرحله

اسکریپت‌های source/toolchain فقط سورس و محیط را آماده می‌کنند؛ `build-cmake-candidates.sh` فعلاً candidateهای llama.cpp و whisper.cpp را می‌سازد. مرحلهٔ Xcode با شناسهٔ `Stage Inference Engine Candidates`، در صورت وجود candidate، آن‌ها را در `.app` stage می‌کند، باینری‌های تو‌در‌تو را امضا می‌کند و inventory محلی می‌سازد؛ سپس Xcode امضای بیرونی برنامه را انجام می‌دهد. این مسیر هنوز ONNX Runtime/CoreML یا MLC LLM را نمی‌سازد، manifest نهایی چهارموتوره را تأیید نمی‌کند، notarization/Team ID trust pin یا smoke test مدل واقعی را اثبات نمی‌کند. برای Release، نبود candidate موجب fail-closed شدن build می‌شود؛ حتی با وجود candidate نیز release acceptance تا زمان موفقیت `verify-bundle.sh` و تست واقعی مدل باز است.

مسیرهای برنامه‌ریزی‌شده:
- سورس‌های آماده‌شده: `build/macos-arm64-inference-sources/` (محلی، خارج از Git)
- خروجی ساخت و staging: `build/macos-arm64-inference-artifacts/` (محلی، خارج از Git)
- مقصد داخل برنامه: `Contents/Frameworks/InferenceEngines/`
- metadata، SBOM، notices و digestها: `Contents/Resources/InferenceEngines/`

این README یا وجود سورس، شواهد وجود باینری، امضا، CoreML/Metal یا آمادگی inference محسوب نمی‌شود.


## ارزیابی مک فعلی بدون تغییر baseline

برای ثبت نسخه‌های واقعی ابزارهای مک و مقایسه با baseline فعلی، بدون نصب ابزار یا تغییر lock:

```bash
bash desktop/macos/InferenceEngines/scripts/evaluate-current-toolchain.sh
```

گزارش JSON در `build/macos-arm64-inference-evaluation/toolchain-report.json` ساخته می‌شود. این ارزیابی فقط اطلاعات محیط را جمع‌آوری می‌کند؛ نه ابزار نصب می‌کند، نه موتور می‌سازد و نه baseline را ارتقا می‌دهد. پوشهٔ `build/` خروجی محلی است.

نسخه‌هایی که توسعه‌دهنده برای مک فعلی گزارش کرده است: Xcode 27.2 (27B52)، macOS SDK 27.2، CMake 3.31.6، Ninja 1.12.1، Git 2.54.0، Python 3.14.6 و LLVM 19.1.7. این مقادیر اکنون در lock آزمایشی `build-lock.macos-27-candidate.json` ثبت شده‌اند؛ این‌ها داده‌های گزارش‌شده‌اند، نه اجرای مستقل یا اثبات سازگاری build. baseline اصلی Xcode 16.4 / SDK 15.5 بدون تغییر باقی مانده است.

تا زمان build و smoke test واقعی هر چهار موتور، baseline تغییر نمی‌کند و هیچ موتور یا artifact آمادهٔ بسته‌بندی اعلام نمی‌شود. مرحلهٔ بعد باید بر اساس گزارش محیط و خطاهای واقعی build پیش برود؛ به‌ویژه سازگاری وابستگی‌های Python/LLVM در MLC LLM نباید از روی شمارهٔ نسخه حدس زده شود.

## ممیزی ساخت هر موتور

یافته‌های سورس قفل‌شده، محدودیت‌های build، ابهام‌های حل‌نشدهٔ وابستگی‌ها و ترتیب اجرای build در [ممیزی ساخت موتورهای macOS ARM64](../../../docs/protocols/MACOS_INFERENCE_ENGINE_BUILD_AUDIT.md) ثبت شده است. این سند برنامهٔ ساخت تأییدشده یا شاهد build موفق نیست؛ ساخت و تست محلی روی مک هنوز باید اجرا شود.

## آماده‌سازی ابزارهای باینری نسخه‌قفل‌شده

برای آماده‌سازی محلی CMake، Ninja و LLVM بدون تغییر سراسری Homebrew و بدون `sudo`:

```bash
bash desktop/macos/InferenceEngines/scripts/prepare-pinned-tools.sh
source build/macos-arm64-inference-toolchain/activate.sh
cmake --version
ninja --version
llvm-config --version
```

اسکریپت دانلودهای CMake 3.31.6، Ninja 1.12.1 و LLVM 19.1.7 را با SHA-256 بررسی می‌کند و آن‌ها را زیر `build/macos-arm64-inference-toolchain/` نگه می‌دارد. این ابزارها build-only هستند و به bundle برنامه منتقل نمی‌شوند. مسیر خروجی را می‌توان با `MYAGENT_ENGINE_TOOLCHAIN_ROOT` تغییر داد.

این اسکریپت **Xcode/SDK، Git یا خود Python را نصب یا pin نمی‌کند**. گزارش فعلی مک از Xcode 27.1/SDK 27.0، Git 2.54.0 و Python 3.14.6 حکایت دارد؛ این‌ها candidate فعلی هستند و baseline قفل‌شده را تغییر نمی‌دهند. قبل از build، خروجی ارزیابی toolchain را نگه دارید و در صورت خطای سازگاری، نسخهٔ دقیق وابستگی را با شاهد واقعی تعیین کنید. این مرحله به‌تنهایی معادل قبولی `check-toolchain.sh` یا تأیید build نیست.


## ممیزی read-only بستهٔ ساخته‌شده

پس از ساخت یک `.app`، این ممیزی را روی همان artifact اجرا کنید:

```bash
bash desktop/macos/InferenceEngines/scripts/verify-bundle.sh "/absolute/path/to/desktop.app"
```

ممیزی وجود manifest/metadata/SBOM/notices/hash inventory داخل بسته، تطابق inventory و revisionها با قرارداد سورس، پرچم‌های پذیرش صریح، امضای برنامه و کدهای تو‌در‌تو، معماری arm64، وابستگی‌های آشکار Homebrew و SHA-256های اعلام‌شده را بررسی می‌کند. این اسکریپت read-only است و هیچ manifest یا readiness flag را تغییر نمی‌دهد. هر شاهد گمشده یا وضعیت `not_packaged` باعث شکست می‌شود؛ smoke test واقعی همچنان باید جداگانه روی Apple Silicon اجرا و شواهد آن تولید شود.

این ممیزی، **مرحلهٔ build و staging را جایگزین نمی‌کند**. در وضعیت فعلی، چون خروجی‌های چهار موتور، metadata نهایی و hashهای واقعی هنوز تولید نشده‌اند، انتظار می‌رود ممیزی روی بستهٔ فعلی fail شود. این رفتار عمدی است و از پذیرش کاذب جلوگیری می‌کند.

## ساخت candidateهای محلی llama.cpp و whisper.cpp

پس از آماده بودن سورس‌های دقیق و عبور از کنترل toolchain، دو موتور CMake که پروفایل ساخت آن‌ها در manifest مشخص است را می‌توان جدا از بستهٔ برنامه ساخت:

```bash
bash desktop/macos/InferenceEngines/scripts/build-cmake-candidates.sh
```

مسیر سورس را در صورت نیاز با `MYAGENT_ENGINE_SOURCE_ROOT` و مسیر خروجی را با `MYAGENT_ENGINE_ARTIFACT_ROOT` مشخص کنید. خروجی پیش‌فرض زیر `build/macos-arm64-inference-artifacts/candidate/` و logها زیر `build/macos-arm64-inference-artifacts/logs/` هستند. اسکریپت پوشه‌های build موجود را پاک نمی‌کند؛ اگر CMake cache با source یا profile قفل‌شده سازگار نباشد، متوقف می‌شود. برای یک build تازه، مسیر artifact جدید تعیین کنید.

این اسکریپت:
- فقط revisionهای قفل‌شده و checkoutهای clean با submoduleهای همسان را می‌پذیرد؛
- llama.cpp را با Metal و `LLAMA_BUILD_SERVER=ON` (برای تولید `llama-server`) و بدون unified app/tests می‌سازد؛ whisper.cpp را با CoreML/Metal و fallback کنترل‌شده به backendهای ggml، بدون network download، SDL، server یا tests می‌سازد؛
- معماری arm64 و نبودن وابستگی آشکار به Homebrew را روی executableهای خروجی بررسی می‌کند؛
- metadata محلی با SHA-256 تولید می‌کند، اما artifactها را امضا، notarize یا وارد `.app` نمی‌کند.

**رفتار Core ML در Whisper:** پشتیبانی Core ML در باینری کامپایل می‌شود، اما فایل encoder با پسوند `.mlmodelc` یک artifact مدل جداگانه است و این اسکریپت آن را تولید یا بسته‌بندی نمی‌کند. گزینهٔ `WHISPER_COREML_ALLOW_FALLBACK=ON` باعث می‌شود نبودن یا بارگذاری‌نشدن encoder به شکست initialization منجر نشود؛ در این حالت مسیر ggml از backendهای فعال، از جمله Metal یا CPU، استفاده می‌کند. بنابراین fallback موفق، اثبات شتاب‌دهی Core ML نیست. برای پذیرش Core ML باید encoder سازگار جداگانه تهیه/تولید و بارگذاری آن مستقل اثبات شود.

**محدودهٔ فعلی:** این مرحله فقط candidateهای llama.cpp و whisper.cpp را می‌سازد. ONNX Runtime با Core ML Execution Provider و MLC LLM عمداً در این اسکریپت نیستند؛ پیش از اضافه‌کردن آن‌ها باید lock وابستگی‌های انتقالی/پایتون و روش اجرای smoke test تأیید شود. ساخت موفق این دو موتور نیز جایگزین تست مدل واقعی، staging، امضای توزیع یا قبولی Phase 25.7 نیست. `bundled_engines_manifest.json` را بر اساس metadata این candidateها تغییر ندهید و readiness را true نکنید.



## پیش‌ممیزی read-only برای candidateهای CMake

پس از ساخت موفق candidateها، قبل از رفتن به سمت packaging، این پیش‌ممیزی را اجرا کنید:

```bash
MYAGENT_ENGINE_ARTIFACT_ROOT=build/macos-arm64-inference-artifacts-llama-fix \
  bash desktop/macos/InferenceEngines/scripts/verify-cmake-candidates.sh
```

این اسکریپت SHA-256 و اندازهٔ artifactهای ثبت‌شده در metadata را دوباره محاسبه می‌کند، وضعیت candidate و false بودن صریح پرچم‌های پذیرش را بررسی می‌کند، executableهای `llama-cli`، `llama-server`، `llama-gguf` و `whisper-cli` را از نظر Mach-O/arm64 و مسیرهای linkage آشکار Homebrew ممیزی می‌کند و ورودی‌های CLI/server را با help smoke check می‌کند. logهای ممیزی در `logs/candidate-preflight/` کنار artifact root ذخیره می‌شوند.

**این فقط preflight است، نه smoke test موتور:** هیچ مدل واقعی بارگذاری نمی‌شود و اجرای Metal/CoreML، تولید متن GGUF، transcription، بسته‌بندی، امضا یا notarization اثبات نمی‌شود. موفقیت آن به‌تنهایی مجوز تغییر `bundled_engines_manifest.json` یا readiness flags نیست. اجرای محلی این اسکریپت هنوز باید روی مک انجام و خروجی واقعی آن ثبت شود.


## Stageٔ candidateهای CMake در Xcode (پیاده‌سازی‌شده؛ پذیرش نهایی باز است)

پروژهٔ `desktop/macos/Runner.xcodeproj/project.pbxproj` هم‌اکنون build phase با نام `Stage Inference Engine Candidates` دارد. این مرحله پس از بسته‌بندی Backend و پیش از امضای نهایی outer app اجرا می‌شود و در صورت وجود candidate، اسکریپت `stage-cmake-candidates-into-app.sh` را فراخوانی می‌کند. بنابراین اجرای دستی اسکریپت stage روی App موجود لازم نیست و توصیه نمی‌شود.

- در Debug، نبود candidate مجاز است و Native Inference غیرفعال می‌ماند. اگر چند candidate محلی وجود داشته باشد، باید مسیر دقیق را صریح تنظیم کنید.
- در Release، نبود candidate موجب fail-closed شدن build می‌شود.
- برای جلوگیری از انتخاب مبهم candidate، متغیر `MYAGENT_ENGINE_CANDIDATE_ROOT` را به پوشهٔ `candidate` دقیق تنظیم کنید.
- اسکریپت staging hash/size و profile را بررسی می‌کند، executableها را در مسیر flat زیر `Contents/Frameworks/InferenceEngines/` کپی می‌کند، nested executableها را امضا می‌کند و `candidate-build-metadata.json` و `staged-engine-payload.json` را می‌سازد.
- payload inventory عمداً `generation_enabled=false` و readiness تمام engineها را false نگه می‌دارد. Xcode پس از این build phase outer app را امضا می‌کند.
- در صورت وجود payload کامل قبلی، phase آن را حفظ می‌کند؛ payload ناقص یا موجودیت ناسازگار باعث توقف می‌شود. برای آزمون، یک build output تازه و جداگانه استفاده کنید؛ App قدیمی را دستی پاک یا overwrite نکنید.

**مرز این مرحله:** این integration فقط دو candidate فعلی llama.cpp و whisper.cpp را stage می‌کند؛ ONNX Runtime و MLC LLM در آن نیستند. `verify-bundle.sh` ممیزی نهایی قرارداد چهارموتوره و artifactهای انتشار است و تا وقتی آن ورودی‌ها واقعاً تولید نشده‌اند، برای پذیرش این candidate دو‌موتوره ابزار مناسبی نیست. برای آزمون میانی، staged inventory، امضای App و endpoint وضعیت Backend را بررسی کنید؛ سپس تولید واقعی GGUF را از صفحهٔ Native Inference داخل خود App انجام دهید.

مدل‌ها جدا از engineها باقی می‌مانند. صفحهٔ Native Inference امکان Import فایل GGUF موجود را به storage مدیریت‌شدهٔ برنامه دارد؛ import یک کپی امن می‌سازد و فایل مبدأ را جابه‌جا یا حذف نمی‌کند. موفقیت CLI خارج از App به‌تنهایی آزمون packaged runtime یا UI محسوب نمی‌شود.
