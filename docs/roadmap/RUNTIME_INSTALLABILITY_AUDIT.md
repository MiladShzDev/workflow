## به‌روزرسانی 2026-11-28 — OpenVINO wheelhouse acquisition deadline

مهلت کلی دریافت Wheelhouse از ۱۲۰ به ۳۰۰ ثانیه افزایش یافت؛ Timeout هر درخواست HTTP با مقدار پیش‌فرض ۳۰ ثانیه بدون تغییر باقی مانده است. تست متمرکز محلی موفق است (۳۶ تست، Ruff، compileall و diff-check). تلاش واقعی قبلی با مهلت ۱۲۰ ثانیه Timeout شده بود؛ اجرای مجدد Acquisition با مهلت جدید هنوز انجام نشده است. بنابراین این تغییر صرفاً source-validation است و Batch 4B از نظر عملیاتی همچنان OPEN است؛ نصب، readiness، activation و inference تأیید نشده‌اند. شواهد در [VALIDATION_LOG.md](../history/VALIDATION_LOG.md).

## به‌روزرسانی 2026-11-28 — OpenVINO Batch 4B5

مسیر نصب Direct Upstream برای OpenVINO اکنون درون `RuntimeManifestV2Installer` پیاده‌سازی شده است: بازبینی مجدد PyPI و Wheelhouse، ساخت venv مدیریت‌شده CPython، نصب آفلاین Wheelهای دقیق بدون dependency resolution، بررسی وابستگی/نسخه و ثبت اتمیک یک Runtime Record غیرفعال. validation محلی متمرکز Batch 4B5 موفق است (153 تست Backend، Ruff، compileall و diff/show؛ 121 تست Flutter و analyzer با diagnostics سطح info). این وضعیت source-level است؛ نصب واقعی روی سیستم، health/readiness، activation و inference هنوز smoke نشده‌اند. جزئیات در [VALIDATION_LOG.md](../history/VALIDATION_LOG.md) و [ADR-123](../architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md).

---

# ممیزی نصب‌پذیری Runtimeها — Phase II / Batch 1

**تاریخ ممیزی:** 2026-11-27  
**مبنای Repository:** `main` در `03fadb7f7a4ec1df1914d078cf5c9d95f752f803`  
**وضعیت:** ممیزی اولیه در سطح Source/Adapter تکمیل شده است. اعتبارسنجی محلی متمرکز OpenVINO در Batchهای 4A، 4B1، 4B2 و 4B4 موفق است؛ اما publisher identity/signed-candidate authorization، venv مدیریت‌شده و نصب/فعال‌سازی همچنان باز یا مسدود است.
**مرجع معماری:** [ADR-123 — Two-Phase Runtime Adapter and Provisioning Boundary](../architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md)

## 1. هدف و مرز ممیزی

این سند ورودی Phase II را برای هر ۳۰ شناسه Runtime در کاتالوگ تثبیت می‌کند. خروجی ممیزی، مجوز دانلود یا نصب نیست؛ بلکه مشخص می‌کند برای هر Runtime چه منبع رسمی، خانواده توزیع، Target اجرایی فعلی و زنجیره وابستگی باید در Batchهای بعدی به یک Candidate تغییرناپذیر و Install Plan قابل اعتماد تبدیل شود.

سه مفهوم مستقل باقی می‌مانند:

1. **Adapter target:** tuple دقیق اعلام‌شده توسط Adapter فعلی (OS، معماری، ABI، Backend).
2. **Install target:** tupleای که یک Release Resolver و بسته رسمی آن را با شواهد نسخه/Asset/وابستگی تأیید کرده‌اند.
3. **Model compatibility:** سازگاری Artifact مدل با Adapter و Runtime نصب‌شده.

Targetهای جدول زیر فقط Targetهای Adapter فعلی‌اند؛ آن‌ها به‌خودی‌خود Install target تأییدشده نیستند.

## 2. شواهد و محدودیت‌های موجود

بررسی Source در این revision نشان می‌دهد:

- کاتالوگ کشف Runtime در `backend/agent/inference/runtime_discovery_catalog.json` شامل ۳۰ منبع رسمی است. شناسه پایه `llama.cpp-cli` همان پروژه `ggml-org/llama.cpp` است و Runtime سی‌ویکمی محسوب نمی‌شود.
- `runtime_source_catalog.json` فعلاً فقط یک رکورد منبع برای `llama.cpp-cli` دارد و خودش صراحتاً `discovery_only_until_signed_manifest_verification` است.
- مسیر اختصاصی OpenVINO اکنون شامل Resolver وابستگی، دریافت Wheelhouse با رضایت صریح، تطبیق بایت واقعی با Metadata، Direct Upstream consent/review و نصب آفلاین در venv مدیریت‌شده داخل Installer موجود است؛ validation محلی متمرکز Batchهای 4A، 4B1، 4B2، 4B4 و 4B5 موفق است. خروجی نصب یک Runtime Record غیرفعال است؛ publisher identity، health/readiness، activation و inference هنوز اثبات نشده‌اند. مسیر محدود Ollama برای Windows x86_64 مستقل باقی می‌ماند.
- `RuntimeManifestV2Installer` فقط Candidate مبتنی بر Signed Manifest v2 و Dependency Closure تأییدشده را نصب می‌کند؛ خروجی آن Installed-but-inactive است و executable را اجرا، Health Check را اجرا یا Runtime را فعال نمی‌کند.
- Installer عمومی فعلی آرشیوهای ZIP و TAR.GZ را می‌پذیرد. Wheel، DMG، PKG، MSI، EXE، DEB، RPM، Conda و Container image به‌عنوان فرمت قابل نصب عمومی پذیرفته نشده‌اند. ZIP بودن فایل Wheel نیز به معنی نصب صحیح آن در virtualenv نیست.
- طبق قرارداد Batch 05، Release-owned trust configuration در Build فعلی خالی و replay checkpoint تولید/Provision نشده است؛ در نتیجه مسیر Production acquisition همچنان fail-closed است.
- Adapterهای فعلی عمدتاً از Python environment از قبل مدیریت‌شده و Model artifact محلی استفاده می‌کنند. این Adapterها Runtime package یا Model را نصب/دانلود نمی‌کنند.

**نتیجه فعلی:** در این revision هیچ‌یک از ۳۰ Runtime را نباید در UI به‌عنوان «قابل نصب و آماده استفاده» معرفی کرد. برای تعدادی مسیر کشف یا دریافت ناقص وجود دارد؛ اما مسیر Production install نیازمند Candidate معتبر، Trust، Consent، نصب و Activation است.

## 3. ماتریس ۳۰ Runtime

در ستون وابستگی‌ها، مواردی که از قرارداد Adapter و Entry Point فعلی قابل استنتاج‌اند به‌عنوان *وابستگی اجرایی موردنیاز* آمده‌اند، نه نسخه‌های قفل‌شده یا Dependency Closure تأییدشده. نسخه دقیق Python، Wheel، CUDA، Driver، ABI و وابستگی‌های transitive باید در ممیزی Release هر Runtime تعیین و سپس در Manifest ثبت شود.

| Runtime ID | منبع رسمی | Adapter target فعلی | خانواده توزیع و وابستگی‌های اجرایی | وضعیت نصب‌پذیری در این Revision |
|---|---|---|---|---|
| `llama.cpp-cli` | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | **هیچ tuple تأییدشده‌ای در Adapter فعلی اعلام نشده است**؛ legacy resolve همچنان وجود دارد، اما host-gated resolve نباید از Source catalog target استنتاج شود | باینری Native یا Build بازتولیدپذیر؛ executableهای CLI/Server و کتابخانه‌های Backend منطبق با Target باید از build lock استخراج شوند | مسیر Manifest/UMRP وجود دارد؛ Source catalog فقط discovery است و Trust/Replay production هنوز provision نشده است |
| `ollama` | [ollama/ollama](https://github.com/ollama/ollama) | macOS arm64/CPU و Metal؛ macOS x86_64/CPU؛ Windows x86_64/CPU | بسته Native شامل Server و payloadهای مختص سیستم‌عامل؛ سرویس و کتابخانه‌های همراه باید با هم نصب شوند | دریافت مستقیم فقط برای Windows x86_64 standalone ZIP محدود شده؛ استخراج، Registry، Activation و macOS package path کامل نیست |
| `mlx-lm` | [ml-explore/mlx-lm](https://github.com/ml-explore/mlx-lm) | macOS arm64/Metal | Python wheel در virtualenv اختصاصی؛ `mlx`، `mlx-lm` و ABI سازگار Python/macOS | Resolver و نصب‌کننده Wheel/venv وجود ندارد |
| `mlc-llm` | [mlc-ai/mlc-llm](https://github.com/mlc-ai/mlc-llm) | Linux x86_64/CPU | Python distribution و Runtime کتابخانه‌ای؛ `mlc_llm`، TVM/Native runtime وابسته به توزیع و Model-specific precompiled `.so` | نیازمند Wheelhouse/venv و اعتبارسنجی جداگانه Model library؛ نصب عمومی موجود نیست |
| `whisper.cpp` | [ggml-org/whisper.cpp](https://github.com/ggml-org/whisper.cpp) | macOS arm64/CPU | باینری Native یا Build قفل‌شده CMake؛ CLI، اجزای GGML و کتابخانه‌های سیستمی Target | Build lock برای Target محدود وجود دارد؛ Release candidate و UMRP install mapping کامل نیست |
| `vllm` | [vllm-project/vllm](https://github.com/vllm-project/vllm) | Linux x86_64/CUDA | Python wheel/venv؛ vLLM، PyTorch با CUDA سازگار، CUDA runtime/driver و وابستگی‌های باینری Wheel | نسخه‌های سازگار Torch/CUDA و Wheel closure باید قفل شوند؛ Resolver و installer اختصاصی وجود ندارد |
| `openvino` | [openvinotoolkit/openvino](https://github.com/openvinotoolkit/openvino) | macOS arm64/CPU | Python wheels for `openvino`, `openvino-genai`, `openvino-tokenizers` and bounded transitive closure; CPython 3.11–3.14 | Recursive PyPI resolver, verified wheelhouse acquisition, Direct Upstream consent and an offline managed-venv strategy inside the existing installer are source-implemented and focused-local validated (Batch 4B5). The strategy publishes one inactive Registry record. No real install smoke, Adapter health/readiness, activation or inference is claimed; PyPI metadata is not publisher identity verification. |
| `tensorrt-llm` | [NVIDIA/TensorRT-LLM](https://github.com/NVIDIA/TensorRT-LLM) | Linux x86_64/CUDA | Python wheel/venv؛ TensorRT-LLM، PyTorch، CUDA و کتابخانه‌های Native/NVIDIA سازگار | ماتریس نسخه CUDA/TensorRT/PyTorch و Wheel closure باید رسمی و دقیق قفل شود؛ نصب‌کننده وجود ندارد |
| `sglang` | [sgl-project/sglang](https://github.com/sgl-project/sglang) | Linux x86_64/CUDA | Python wheel/venv؛ SGLang، PyTorch/CUDA و وابستگی‌های باینری Attention/Serving | Resolver، Wheelhouse و نصب CUDA-aware وجود ندارد |
| `transformers` | [huggingface/transformers](https://github.com/huggingface/transformers) | Linux x86_64/CPU | Python wheel/venv؛ Transformers، PyTorch، Accelerate، Safetensors و Tokenizers | باید نسخه‌های هماهنگ و وابستگی‌های مدل/Tokenizer در محیط ایزوله قفل شوند؛ نصب‌کننده وجود ندارد |
| `onnxruntime` | [microsoft/onnxruntime](https://github.com/microsoft/onnxruntime) | Linux x86_64/CPU | Python wheel/venv؛ ONNX Runtime CPU، NumPy و Tokenizers | Wheel و Python ABI target-specific؛ Resolver و نصب‌کننده وجود ندارد |
| `diffusers` | [huggingface/diffusers](https://github.com/huggingface/diffusers) | macOS arm64/Metal + Linux x86_64/CUDA | Python wheel/venv؛ Diffusers، PyTorch، Transformers، Accelerate و وابستگی‌های transitve | مسیر Direct Upstream PyPI برای macOS 15+/CPython 3.11–3.14 با pinهای دقیق، resolver، دانلود SHA-256، نصب آفلاین و Registry غیرفعال در Source پیاده‌سازی شده؛ local validation و live install pending، publisher provenance تأیید نشده. Linux/CUDA همچنان مسیر signed Manifest v2 است؛ MPS video inference فعال نیست. |
| `comfyui` | [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI) | Linux x86_64/CUDA | Source tree/بسته برنامه به‌همراه Python environment و PyTorch/CUDA و وابستگی‌های Core ComfyUI | باید Core-only و بدون Custom Node باقی بماند؛ روش Provisioning امن و قفل‌شده تعریف نشده است |
| `faster-whisper` | [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | macOS arm64/CPU | Python wheel/venv؛ faster-whisper، CTranslate2 و کتابخانه‌های Decode صوت سازگار | Wheel/ABI و نسخه CTranslate2 باید قفل شود؛ Resolver و installer وجود ندارد |
| `piper` | [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl) | Linux x86_64/CPU | باینری Native و کتابخانه‌های Runtime؛ CLI به‌همراه وابستگی ONNX Runtime موردنیاز توزیع | منبع رسمی مشخص است؛ Target و Archive باید از Release واقعی ارزیابی شود؛ candidate installer وجود ندارد |
| `pytorch` | [pytorch/pytorch](https://github.com/pytorch/pytorch) | macOS arm64/CPU | Python wheel/venv؛ PyTorch و Tokenizers؛ در این Adapter فقط CPU | Wheel رسمی macOS arm64 و Python ABI باید pin شود؛ Resolver و installer وجود ندارد |
| `tensorflow` | [tensorflow/tensorflow](https://github.com/tensorflow/tensorflow) | macOS arm64/CPU | Python wheel/venv؛ TensorFlow، NumPy و Tokenizers؛ مسیر فعلی TensorFlow Lite | نسخه Wheel و Python ABI باید pin شود؛ Resolver و installer وجود ندارد |
| `executorch` | [pytorch/executorch](https://github.com/pytorch/executorch) | Linux x86_64/CPU | Python/C++ Runtime و LLM Runner bindings؛ ExecuTorch و Backend/Operatorهای موردنیاز PTE | API مربوط به LLM Runner در upstream آزمایشی است؛ نصب و سازگاری operator/delegate هنوز تثبیت نشده است |
| `deepspeed` | [deepspeedai/DeepSpeed](https://github.com/deepspeedai/DeepSpeed) | Linux x86_64/CUDA | Python wheel یا Build کنترل‌شده؛ DeepSpeed، PyTorch، Transformers، CUDA toolkit/runtime و toolchain کامپایل | Wheel سازگار با نسخه Torch/CUDA و معماری مدل باید قفل شود؛ اجرای build/post-install دلخواه ممنوع است |
| `nemo-speech` | [NVIDIA-NeMo/Speech](https://github.com/NVIDIA-NeMo/Speech) | Linux x86_64/CPU | Python distribution با Extraهای Speech/ASR؛ NeMo Toolkit، PyTorch و وابستگی‌های Audio | وابستگی‌های ASR و نسخه‌های Torch/Audio باید از Release رسمی استخراج و قفل شوند؛ نصب‌کننده وجود ندارد |
| `speechbrain` | [speechbrain/speechbrain](https://github.com/speechbrain/speechbrain) | بدون Target؛ Adapter عمداً deferred است | Python package ممکن است قابل دریافت باشد، اما مسیر عمومی مدل از HyperPyYAML و dynamic import استفاده می‌کند | نصب Runtime به‌تنهایی مجوز اجرای مدل نیست؛ تا قرارداد ثابت و امن مدل/پیکربندی، پذیرش نصب اجرایی مسدود است |
| `espnet` | [espnet/espnet](https://github.com/espnet/espnet) | بدون Target؛ Adapter عمداً deferred است | Python package و PyTorch به‌همراه اجزای Speech؛ مدل/Task ممکن است به کلاس‌های قابل import از config وابسته باشد | تا حذف/مهار dynamic model-class loading و تعریف قرارداد ثابت، پذیرش اجرایی مسدود است |
| `paddlepaddle` | [PaddlePaddle/Paddle](https://github.com/PaddlePaddle/Paddle) | Linux x86_64/CPU | Python Wheel یا توزیع Paddle Inference؛ Native inference libraries و ABI سیستمی | باید بین بسته Training و Paddle Inference runtime تفکیک و Wheel/Native closure قفل شود؛ installer وجود ندارد |
| `paddlenlp` | [PaddlePaddle/PaddleNLP](https://github.com/PaddlePaddle/PaddleNLP) | Linux x86_64/CPU | Python wheel/venv؛ PaddleNLP، PaddlePaddle، Tokenizer و وابستگی‌های مدل | نسخه Paddle/PaddleNLP و wheelهای وابسته باید یک مجموعه سازگار باشند؛ installer وجود ندارد |
| `tensorrt` | [NVIDIA/TensorRT](https://github.com/NVIDIA/TensorRT) | Linux x86_64/CUDA | SDK/Python bindings و کتابخانه‌های Native؛ NVIDIA Driver، CUDA و TensorRT runtime | نسخه engine plan به GPU architecture، TensorRT و CUDA وابسته است؛ نصب SDK و پذیرش Plan باید جداگانه انجام شود |
| `onnxruntime-genai` | [microsoft/onnxruntime-genai](https://github.com/microsoft/onnxruntime-genai) | macOS arm64/CPU | Python wheel/venv؛ ONNX Runtime GenAI و وابستگی‌های ONNX Runtime متناسب با Wheel رسمی | Wheel رسمی macOS arm64/Python ABI باید pin و bytes آن تأیید شود؛ installer وجود ندارد |
| `triton-inference-server` | [triton-inference-server/server](https://github.com/triton-inference-server/server) | Linux x86_64/CPU | Server binary یا توزیع کانتینری؛ درایور `tritonserver` و Backend رسمی ONNX Runtime | Adapter فعلی executable محلی را انتظار دارد؛ انتخاب بین archive باینری و container و تأمین Backend هنوز باز است |
| `mediapipe` | [google-ai-edge/mediapipe](https://github.com/google-ai-edge/mediapipe) | macOS arm64/CPU | Python Wheel؛ MediaPipe Tasks و CPU delegate | Wheel/نسخه Python باید با macOS arm64 و API Tasks pin شود؛ installer وجود ندارد |
| `bentoml` | [bentoml/BentoML](https://github.com/bentoml/BentoML) | Linux x86_64/CPU | Python wheel/venv؛ BentoML و PyTorch؛ فقط سرویس ثابت MYAGENT-owned | نصب باید در venv مدیریت‌شده باشد؛ اجرای Service/Plugin کاربر یا نصب وابستگی پویا مجاز نیست |
| `ray` | [ray-project/ray](https://github.com/ray-project/ray) | Linux x86_64/CPU | Python wheel/venv؛ Ray و PyTorch؛ local cluster محدود به loopback | Wheel و نسخه Python باید pin شود؛ نصب/راه‌اندازی remote cluster یا user Worker code مجاز نیست |

## 4. دسته‌بندی مسیرهای Provisioning

برای جلوگیری از Universal Installer، Runtimeها باید به استراتژی‌های صریح و محدود تقسیم شوند:

| استراتژی | Runtimeهای مرتبط | نیاز Phase II |
|---|---|---|
| Native archive / app-owned binary | llama.cpp، whisper.cpp، Piper، Ollama، Triton | Release resolver با asset allowlist، OS/arch/backend probe، archive verification و نصب فایل‌های مجاز؛ installer نباید installer تعاملی یا script ناشناخته را اجرا کند |
| Isolated Python wheelhouse | MLX-LM، OpenVINO، Transformers، ONNX Runtime، Diffusers، faster-whisper، PyTorch، TensorFlow، NeMo، Paddle، PaddleNLP، MediaPipe، BentoML، Ray و موارد مشابه | Python ABI resolver، wheelhouse بسته‌شده، hash تمام Wheelها، dependency closure کامل، ساخت venv توسط Provisioner اختصاصی و نصب بدون network/dependency resolution آزاد |
| CUDA / native compiled stack | vLLM، SGLang، TensorRT، TensorRT-LLM، DeepSpeed، Diffusers، ComfyUI | ارزیابی دقیق NVIDIA driver/CUDA/Torch/Compiler ABI؛ عدم استفاده از یک Wheel عمومی برای تمام Hostها |
| Compiled model/runtime artifacts | MLC-LLM، ExecuTorch، TensorRT | Runtime package و مدل کامپایل‌شده جداگانه نسخه‌بندی شوند؛ معماری، operator/delegate، CUDA و GPU compatibility بخشی از Model Compatibility باشد |
| Server / framework package | Ollama، Triton، ComfyUI، BentoML، Ray | entrypoint و process ownership مشخص، bind پیش‌فرض loopback، سرویس/cluster محدود و Health/Capability probe اختصاصی |
| Deferred / unsafe model-loading path | SpeechBrain، ESPnet | تا پذیرش قرارداد ثابت مدل و حذف مسیرهای dynamic import، فقط discovery metadata؛ بدون نصب اجرایی قابل فعال‌سازی |

این دسته‌بندی، اجازه نمی‌دهد که `pip install`، `curl | sh`، اجرای shell script، اجرای post-install hook ناشناخته، Docker daemon یا package manager سیستم به‌صورت عمومی از Backend فراخوانی شود. هر استراتژی باید یک implementation محدود، قابل تست و قابل ممیزی داشته باشد.

## 5. قرارداد ورودی هر Runtime Candidate

Batchهای بعدی باید برای هر Runtime، قبل از نمایش گزینه Approve، یک Candidate immutable بسازند که حداقل این موارد را bind کند:

- `runtime_id`، نسخه دقیق و شناسه Release؛
- ناشر و Repository/Package namespace رسمی و allowlisted؛
- OS، architecture، ABI، backend/accelerator و minimum OS؛
- نام دقیق Asset/Wheel و URL رسمی HTTPS؛
- اندازه مورد انتظار و SHA-256؛ امضای ناشر در صورت ارائه؛
- license و release/source revision؛
- تمام dependencyهای transitive با نسخه، target و digest؛
- نوع بسته و strategy مجاز نصب؛
- entrypointهای مورد انتظار و مسیرهای مجاز انتشار؛
- capability probe، health probe و مدل/Taskهای قابل پذیرش؛
- fingerprint تغییرناپذیر Candidate و پیوند آن به Signed Manifest v2 و approval.

GitHub Release tag، PyPI version، نام Asset یا digest metadata به‌تنهایی Trust نیست. اگر publisher digest ارائه نکند، SHA-256 محلی باید با همین معنا ثبت شود و نباید به‌عنوان امضای ناشر معرفی شود.

## 6. تصمیمات و موارد مسدودکننده

1. **هیچ Runtime به‌صورت پیش‌فرض installable نیست.** Installable بودن فقط پس از تکمیل Source Resolver، Candidate، Trust/Consent، Dependency Closure، Installer Strategy و Activation/Probe پذیرفته می‌شود.
2. **Runtime package با Model artifact یکی نیست.** نصب Runtime هرگز به معنی دانلود مدل نیست. مدل باید از مسیر Model Source/Artifact Trust خودش دریافت و تأیید شود.
3. **Adapter target را به Install target ارتقا ندهید.** Release asset و Wheel باید جداگانه روی Host واقعی ارزیابی شوند.
4. **Dependencyهای Python باید در محیط مجزا نصب شوند.** محیط Python برنامه و Python سیستم نباید mutate شوند.
5. **CUDA/NVIDIA وابستگی Host است.** Driver و CUDA toolkit/runtime باید detect شوند؛ Runtime installer نباید آن‌ها را بدون قرارداد مستقل و رضایت صریح جایگزین کند.
6. **SpeechBrain و ESPnet فعلاً installable-for-execution نیستند.** نصب package بدون قرارداد مدل امن نباید آن‌ها را Active/Ready کند.
7. **Production trust هنوز مانع سراسری است.** تا زمان provision شدن release-owned trust configuration و replay checkpoint، حتی Candidateهای دارای metadata معتبر نباید از fail-closed خارج شوند.

## 7. خروجی Batch 1 و معیار ورود به Batch 2

Batch 1 این موارد را تثبیت می‌کند: inventory سی‌گانه، منبع رسمی هر Runtime، Targetهای Adapter فعلی، خانواده توزیع، وابستگی‌های اجرایی شناخته‌شده، وضعیت فعلی Release/Install evidence و استراتژی Provisioning موردنیاز.

پیش از Batch 2، برای هر Runtime منتخب باید شواهد رسمی نسخه/Asset/Wheel و ماتریس Python/OS/ABI/Driver از Release جاری جمع‌آوری شود. وابستگی‌هایی که در این ممیزی فقط از import/entrypoint فعلی استنباط شده‌اند، هنوز Dependency Closure قطعی نیستند. Batch 2 باید یک Resolver/Manifest برای یک Runtime مشخص و یک Host tuple مشخص بسازد؛ نه یک Resolver مبهم برای تمام ۳۰ Runtime.

**Validation status:** مستند ممیزی در Source نوشته شده است؛ هنوز command محلی، تست خودکار یا تأیید عملی دانلود/نصب اجرا نشده است. بنابراین این سند، PASS عملیاتی یا مجوز فعال‌سازی هیچ Runtime را اعلام نمی‌کند.
## 2026-11-28 — OpenVINO Batch 4B4 status

Direct Upstream PyPI consent identity, fresh review resolution, exact per-wheel metadata and Desktop multi-wheel review parsing are implemented and have focused local validation evidence: 108 Backend tests and 121 focused Flutter tests passed; targeted Ruff and compileall passed; root diff/show checks completed without diagnostics. Targeted Flutter analyze reported 85 info-level diagnostics (no warning/error diagnostics shown).

This closes source validation for Batch 4B4 only. PyPI metadata and downloaded-wheel digest consistency do not establish publisher identity or signed-candidate authorization. Direct Upstream approval remains fail-closed; the existing manifest-only installer rejects this source. No managed CPython venv, offline wheel installation, Runtime registration, activation or inference exists. Keep OpenVINO `installable=false`. See `docs/history/VALIDATION_LOG.md`.

## Batch 2 — Signed Catalog & Manifest (source contract update; production release blocked)

The canonical install catalog is the multi-package Runtime Manifest v2 payload verified by the existing Ed25519 verifier, release-owned trust store and durable replay checkpoint. The discovery catalogs remain non-authoritative. The signed package record already binds exact version/target, HTTPS artifact URL, ZIP/TAR.GZ metadata and SHA-256, entrypoint, resource limits, dependency versions, capabilities and source/license/provenance; production install review additionally requires signed probe policy. Model-specific candidate review requires signed model compatibility metadata.

Batch 2 source change expands the Manifest v2 target schema to Linux and admits Linux CUDA while preserving Darwin-only Metal and rejecting CUDA on Darwin. Focused regression tests were added for Linux CPU/CUDA and invalid backend/OS combinations.

No production artifact or signed production manifest is claimed. Release signing remains blocked by absent release-owned private key, approved artifact/manifest host, actual measured target archives, bundled public trust config and initialized production replay checkpoint. The generic installer still supports only ZIP/TAR.GZ; other distribution families require their own bounded provisioning strategy before being admitted.


## Batch 2 validation evidence — 2026-11-27

Developer-reported macOS focused validation on `main` at `0a962e63815754006030b5f3567fcfd36320fbf5` passed: 95/95 manifest, package-target, catalog, signature, release-preparation and release-verification tests; targeted Ruff; targeted compileall; `git diff --check`; and `git show --check`. This closes the Batch 2 source-validation gate only. It does not change the audit's installability findings: no production package is approved and production acquisition remains fail-closed pending release-owned trust/signing inputs, immutable artifact hosting, real signed artifacts and durable replay-state provisioning. See [VALIDATION_LOG.md](../history/VALIDATION_LOG.md).
