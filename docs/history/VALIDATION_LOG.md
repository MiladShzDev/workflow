## 2026-10-28 — Storage path canonicalization regression (VALIDATION PENDING)

- Developer-reported command: `python -m unittest tests.test_native_inference_api tests.test_native_inference_storage_api tests.test_managed_inference_storage -v`.
- Result before fix: 36 tests ran; 35 passed and `test_storage_path_update_persists_and_does_not_move_files` failed with HTTP 422 `UNSAFE_STORAGE_PATH` on macOS.
- Root cause identified by inspection: strict equality between the resolved path and `abspath(requested)` rejects legitimate macOS filesystem aliases (for example, `/var` resolving to `/private/var`). The fix removes only that equality condition; strict resolution, directory check, final-path symlink rejection, writability probe, and managed-child checks remain.
- Post-fix test rerun, `compileall`, and `git diff --check` are pending. No validation PASS is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Local AI Setup Batch 1: runtime status and storage path API (VALIDATION PENDING)

- Main commit: `1a372e00870ec9723f40240692ca7d1ed803cfbb`; follow-up portability/test assertion correction is included in the next commit.

- Source changes prepared directly on `main`: the runtime setup reason code is now absent when bundled runtime verification succeeds; storage path can be read through the existing status API and updated through `POST /api/v1/native-inference/storage/path`.
- Storage path update validates an existing absolute writable directory, rejects traversal/symlink and unsafe managed child paths, persists the selection in the platform user config location, respects an explicit `MYAGENT_APP_STATE_ROOT` override, and never moves or deletes existing model files.
- Regression tests added for verified-runtime reason-code consistency, storage-path persistence/no-move, invalid path rejection, and environment override handling.
- Validation commands have **not** been run in this environment: `python -m unittest tests.test_native_inference_api tests.test_native_inference_storage_api tests.test_managed_inference_storage -v`, `python -m compileall -q api agent/inference tests`, and `git diff --check`.
- Result: source/test edits only; no test pass is claimed. Packaged macOS validation and real model inference remain outstanding.
- Status: SOURCE UPDATED; LOCAL VALIDATION REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — Debug backend lifecycle جداگانه (SOURCE UPDATED; VALIDATION PENDING)

- تغییرات: supervisor در Debug دیگر `getAppBundlePath` یا `startBackend` را فراخوانی نمی‌کند؛ health سرویس MyAgent را تشخیص می‌دهد و در صورت نبود آن `backend_not_running` می‌دهد. AppDelegate نیز شروع backend در Debug را رد می‌کند. تست‌های regression برای پذیرش backend دستی و عدم فراخوانی channel به‌روزرسانی شدند.
- Command: Flutter tests، `flutter analyze`، `flutter run -d macos` و اجرای backend دستی در این محیط اجرا نشده‌اند.
- Result: فقط source/docs به‌روزرسانی شده‌اند؛ رفتار روی مک هنوز اثبات نشده است.
- Status: SOURCE UPDATED; LOCAL VALIDATION REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — تشخیص و اصلاح symlink در Python virtualenv برای macOS Debug (VALIDATION PENDING)

- بررسی سورس desktop/macos/Runner/AppDelegate.swift نشان داد locator مسیر backend/.venv/bin/python را با تابعی بررسی می‌کرد که symlink را صریحاً رد می‌کرد. این با چیدمان متداول virtualenv سازگار نیست و توضیحی مستقیم برای development_backend_not_found فراهم می‌کند.
- اصلاح: برای interpreter، symlink پذیرفته می‌شود فقط اگر مقصد resolve‌شده فایل عادی و executable باشد. backend/main.py همچنان non-symlink می‌ماند؛ هیچ fallback به Release اضافه نشده است.
- Command: تست Swift، flutter run -d macos، بررسی endpoint /health و prompt/inference در این محیط اجرا نشده‌اند.
- Result: علت سورسی اصلاح شد؛ رفتار روی مک هنوز اثبات نشده است.
- Status: SOURCE UPDATED; LOCAL MAC VALIDATION REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.
- Commit: 08bd5a0ed2e66edc0866caef432d547abd98742e.

---

## 2026-10-28 — مسیر توسعهٔ macOS Debug (VALIDATION PENDING)

- تغییر سورس: Debug فقط backend موجود در checkout و virtualenv آن را اجرا می‌کند؛ اگر locator نتواند آن‌ها را بیابد، با `development_backend_not_found` متوقف می‌شود و به executable Release fallback نمی‌کند.
- stdout/stderr backend در Debug به ترمینال `flutter run -d macos` متصل شده‌اند.
- Command: هنوز روی macOS اجرا نشده است.
- Result: هنوز build، backend readiness، ارسال prompt یا پاسخ واقعی اعتبارسنجی نشده‌اند.
- Status: SOURCE UPDATED; LOCAL MAC DEBUG BUILD/INFERENCE REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.
- Commit کد: `3f80e9656f5f8f036bf57dcd7d1ad20e9afee140`.

---
## 2026-10-28 — ثبت لاگ startup backend (VALIDATION PENDING)

- stdout و stderr backend در مسیرهای Debug و Release به `~/Library/Application Support/MyAgent/logs/backend.stdout.log` و `backend.stderr.log` منتقل شدند؛ قبلاً هر دو به null device می‌رفتند و خطای واقعی پنهان بود.
- مسیر log با مجوزهای محدود و بررسی symlink ساخته/باز می‌شود. بررسی کامپایل Swift و اجرای اپ روی macOS در این محیط انجام نشده است.
- Status: SOURCE UPDATED; LOCAL MAC BUILD/LOG REVIEW REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — اصلاح نقطهٔ ورود backend بسته‌بندی‌شده (VALIDATION PENDING)

- علت از سورس مشخص شد: اسکریپت PyInstaller، `backend/main.py` را اجرا می‌کرد که فقط FastAPI app را تعریف می‌کند؛ بنابراین executable می‌توانست بدون اجرای HTTP server با کد خروج صفر تمام شود.
- نقطهٔ ورود اختصاصی `backend/packaged_entrypoint.py` اضافه شد تا Uvicorn را روی `127.0.0.1:8765` اجرا کند؛ اسکریپت بسته‌بندی و ورودی build phase در Xcode به‌روزرسانی شدند.
- Validation: فقط تغییرات سورس در GitHub ثبت شده‌اند. Build، آزمون process، readiness endpoint و inference روی macOS هنوز اجرا نشده‌اند.
- Status: SOURCE UPDATED; LOCAL MAC BUILD/TEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — افزودن مرحلهٔ بسته‌بندی backend به Xcode (VALIDATION PENDING)

- سورس فعلی نشان داد `AppDelegate` فایل `Contents/Resources/backend/myagent-backend` را اجرا می‌کند اما `Runner.xcodeproj/project.pbxproj` مرحلهٔ تولید/کپی این executable را نداشت.
- یک build phase پیش از مرحلهٔ stage موتور inference اضافه شد. اسکریپت با PyInstaller خروجی onedir می‌سازد، در مسیر مورد انتظار کپی می‌کند و خطاهای پیش‌نیاز را صریح گزارش می‌دهد.
- Validation در این محیط: تغییرات منبع آماده شده‌اند؛ هنوز Xcode/macOS build، PyInstaller packaging، signing، XCTest/Pytest یا اجرای backend داخل app انجام نشده است. قبل از پذیرش، `bash -n backend/scripts/package_macos_backend.sh`، نصب وابستگی بسته‌بندی، `flutter build macos` و بررسی وجود executable در `Contents/Resources/backend/` باید روی Mac اجرا شوند.
- Status: SOURCE UPDATED; LOCAL MAC VALIDATION REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — نمایش علت واقعی شکست راه‌اندازی backend

- startup دیگر در صورت شکست supervisor بی‌صدا وارد رابط اصلی نمی‌شود. صفحهٔ خطا اکنون کد نتیجه و راهنمای وابسته به علت (backend executable missing، launch failure، readiness timeout، bundle mismatch و موارد دیگر) را نمایش می‌دهد.
- این تغییر تشخیص خطای اتصال را به UI می‌رساند؛ به‌تنهایی علت اجرا نشدن backend روی دستگاه را مشخص یا inference را تأیید نمی‌کند. اجرای build و تست macOS لازم است.
- Status: SOURCE UPDATED; LOCAL MAC BUILD/TEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — شناسایی backend متعلق به app bundle فعلی

- پاسخ `/health` مسیر app bundle را گزارش می‌کند؛ supervisor آن را با bundle اجرای فعلی مقایسه می‌کند. backend سالمی که خارج از bundle فعلی اجرا شده باشد، دیگر `already_running` نمی‌گیرد و با `backend_identity_mismatch` مشخص می‌شود. برنامه نیز در این حالت به‌جای ادامه با backend اشتباه، پیام توقف backend متعارض را نمایش می‌دهد.
- آزمون supervisor برای backend منطبق، سرویس نامرتبط و backend بدون هویت bundle گسترش یافت. آزمون‌های Flutter/Python و تست macOS در این محیط اجرا نشده‌اند؛ assertionهای متنی سورس بررسی شده‌اند.
- Status: SOURCE UPDATED; LOCAL TESTS REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — جلوگیری از پذیرش payload ناقص موتور در app bundle (SOURCE UPDATED; MAC VALIDATION REQUIRED)

- مرحلهٔ Xcode دیگر با دیدن صرفِ `llama-cli` payload را کامل فرض نمی‌کند؛ وجود `llama-gguf`، `whisper-cli`، metadata و inventory نیز بررسی می‌شود. payload ناقص با خطای روشن متوقف می‌شود تا app ظاهراً ساخته‌شده اما فاقد اجزای لازم باقی نماند. payload کامل حفظ می‌شود و staging برای app تمیز همچنان از مسیر candidate عبور می‌کند.
- اعتبارسنجی این تغییر فقط با بررسی سورس و assertionهای متنی انجام شده است؛ Xcode build، staging، code signing و inference واقعی روی macOS اجرا نشده‌اند.
- Status: SOURCE UPDATED; LOCAL MAC BUILD/TEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — پوشش مسیرهای نام‌گذاری‌شدهٔ candidate در Debug macOS

- علت: الگوی کشف قبلی فقط `build/macos-arm64-inference-artifacts-candidate-*/candidate` را می‌پذیرفت و candidate گزارش‌شده در `build/macos-arm64-inference-artifacts-llama-fix/candidate` را پیدا نمی‌کرد؛ در نتیجه موتور سالم در Terminal می‌توانست از app bundle جا بماند.
- اصلاح: الگو به `build/macos-arm64-inference-artifacts-*/candidate` گسترش یافت. کنترل ایمنی انتخاب بدون تغییر است: تنها یک candidate دارای metadata به‌طور خودکار انتخاب می‌شود؛ در حالت چندگانه انتخاب صریح لازم است و Release auto-discovery ندارد.
- Validation انجام‌شده: بررسی سورس روی شاخهٔ `main` و کنترل وجود الگوی جدید و حفظ guardهای metadata/تعداد candidateها در متن Xcode build phase. Xcode build، staging، code signing و inference واقعی در macOS از این محیط اجرا نشده‌اند.
- Status: SOURCE UPDATED; LOCAL MAC BUILD/TEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — fallback کشف candidate در Debug هنگام وجود پوشهٔ پیش‌فرض ناقص

- علت سورسی مشخص شد: مرحلهٔ Xcode فقط وقتی پوشهٔ پیش‌فرض candidate وجود نداشت، candidateهای versioned را جست‌وجو می‌کرد. وجود یک پوشهٔ قدیمی/ناقص بدون `candidate-build-metadata.json` مانع کشف candidate معتبر می‌شد.
- اصلاح شد: در Debug، پوشهٔ پیش‌فرض فقط در صورت وجود metadata معتبرِ مورد انتظار انتخاب می‌شود؛ در غیر این صورت کشف versioned candidateها انجام می‌شود. انتخاب خودکار فقط برای یک candidate دارای metadata انجام می‌شود؛ چند candidate همچنان به انتخاب صریح نیاز دارند. Release همچنان auto-discovery ندارد.
- Validation در این محیط: سورس `project.pbxproj` از GitHub خوانده و تغییر هدفمند ثبت شد؛ Xcode build، shell phase واقعی، staging، signing و inference روی macOS اجرا نشده‌اند.
- Status: SOURCE UPDATED; LOCAL MAC BUILD/TEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.
- Commit: `9b9a1ef3b8020518c171d1c3710d574117bad58c`.

---

## 2026-10-28 — اصلاح کشف candidate محلی در Debug macOS (SOURCE UPDATED; MAC VALIDATION REQUIRED)

- علت محتمل از مسیرهای build مشخص شد: Xcode به‌طور پیش‌فرض فقط `build/macos-arm64-inference-artifacts/candidate` را بررسی می‌کرد، درحالی‌که خروجی محلی گزارش‌شده در پوشهٔ versioned با الگوی `build/macos-arm64-inference-artifacts-candidate-*/candidate` قرار دارد.
- در buildهای Debug، اگر مسیر پیش‌فرض وجود نداشته باشد، Xcode اکنون فقط وقتی دقیقاً یک candidate دارای `candidate-build-metadata.json` پیدا کند، آن را انتخاب می‌کند. اگر چند candidate باشد، انتخاب خودکار انجام نمی‌شود و باید `MYAGENT_ENGINE_CANDIDATE_ROOT` صریح تنظیم شود.
- Release همچنان auto-discovery ندارد و fail-closed باقی می‌ماند. اعتبارسنجی metadata/hash و مرحلهٔ staging موجود بدون تغییر اجرا می‌شوند؛ readiness یا موفقیت inference فعال/ادعا نشده است.
- Validation: تغییر سورس روی GitHub ثبت شد؛ اجرای Xcode build، staging، امضا و تست مدل روی Mac در این محیط انجام نشده است.
- Status: SOURCE UPDATED; LOCAL MAC VALIDATION REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.
- Commit: `427b763055829545e0bbfa7b66d22f4482559233`.

---

## 2026-10-28 — اصلاح مسیر staging برای Code Signing macOS (SOURCE UPDATED; LOCAL BUILD REQUIRED)

- خروجی مک نشان داد `whisper.cpp` به‌صورت یک پوشهٔ غیر-bundle داخل `Contents/Frameworks/InferenceEngines/` stage شده و Xcode در Code Signing خطای `bundle format unrecognized` داده است.
- مقصد باینری‌های stageشده به فایل‌های مستقیم `llama-cli`، `llama-gguf` و `whisper-cli` تغییر کرد؛ مسیر verifier، runtime bootstrap و شرط build phase با مقصد جدید هماهنگ شدند. ساختار candidate ورودی تغییر نکرده و readiness همچنان fail-closed است.
- تست رگرسیون مسیر app bundle اضافه/به‌روز شد. تست‌ها، build و codesign واقعی روی مک هنوز اجرا نشده‌اند.
- وضعیت: SOURCE UPDATED; MACOS RETEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — GGUF runtime verification test failures triaged (FIXES COMMITTED; RETEST REQUIRED)

- Developer-reported local result for the focused pytest run: 33 passed, 4 failed. Two failures were stale API test setup (missing `app.state.native_runtime_registry`); two were verifier-test issues around digest-vs-size failure classification and lipo mock matching.
- Corrected verifier behavior to report a real hash mismatch before reporting a separate size mismatch; corrected API tests to configure the registry; made the lipo mock path matching robust and included the verifier reason code in assertion failures.
- Fix commits: `eeba45752f125f347987320490d82d2cef4908cc`, `e4220a1c41337241a0510e9db31e6f50e67a0702`, `bdf3cc00ea67181c725bbbcd95319c1c01da9606`, `bd06caa904a394ae83fbd128543acc0df23e719a`.
- The fixes have NOT been run locally by the assistant or developer yet. Re-run the same focused pytest command and compileall on the Mac. No real model inference, Xcode build, app signing, or readiness acceptance is established by this test correction.
- Status: SOURCE UPDATED; RETEST REQUIRED; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Bundle-to-GGUF prompt path wired; target-Mac validation required

- Added a macOS-only verifier for the staged llama.cpp payload: app-bundle path, pinned source revision metadata, inventory path/size/SHA-256, nested and outer code signatures, symlink/path containment, and arm64 architecture.
- Xcode now stages available candidates before signing the outer app; nested executables are signed first. Debug builds without a candidate remain buildable but Native Inference stays disabled; Release builds fail closed if no candidate payload exists.
- Backend resolves only the executable inside the app bundle when launched by Desktop, verifies it before generation, invokes the no-shell GGUF service only after verification, and records generation verification only after a non-empty response.
- Added focused API and bundle-verifier regression tests. No local Python tests, Xcode build, signature verification, or model-backed generation were run in this environment. Current candidates include llama.cpp and whisper.cpp only; ONNX Runtime/MLC LLM and the all-engine release gate remain open. A production Developer ID Team ID trust pin/notarization is not provisioned by this change.
- Status: SOURCE UPDATED; LOCAL VALIDATION REQUIRED; no real inference success is claimed until target-Mac checks pass.
- Source commits: verifier `0e3f63f4a433f4cf85bf1a201ac6219f5737ace9`; bootstrap `be3f25866e0e657ba22cb39e20223feec5e07386`; API `45c3092007b84065c7b7309bd74fb81966c93948` / readiness `b5d9abe19afbba97518f0ca85107df7709b50b7c`; macOS environment `41b93cfa031be2eaecbcbf6edf6988f1ac736b89`; staging `fb133269e9dc88e8a9581cde8036fa2728a55a7b` / comment correction `91f2aa6a9780c92242eba051dcf41eceb14bb03c`; Xcode phase `35ece55fc238fead930f2cf14fdc0baad57747d6`; tests `5cf7732e0dea59615c18d98fe67f1a55dd1b50a7`, `6b15c69c1c2b8b71c789e0f27fac11693ca5a191`, `3c756f2fa5bcc6642930f40fd1e1c591abf4eb77`.

---

## 2026-10-27 — Backend startup and OpenAPI warning fixes (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Replaced deprecated `@app.on_event("startup")` with FastAPI's lifespan context while preserving recovered Task transcript reconciliation before requests are served.
- Removed the duplicate `POST /api/v1/native-inference/ollama/pull` handler; retained the first handler's explicit storage-boundary response and tested error mapping.
- Added regression coverage for duplicate HTTP method/path pairs and the app lifespan startup reconciliation. Removed one redundant GGUF fail-closed test; the dedicated generation-gate test remains.
- User-reported validation of the previous commit: 29 passed, 3 warnings. This change is not yet locally validated; rerun the focused tests and then the broader Backend suite.
- GGUF generation remains blocked with `BUNDLED_RUNTIME_NOT_VERIFIED`; no engine readiness or inference success is claimed.

---

## 2026-10-27 — GGUF API regression tests aligned with fail-closed bundle gate (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Replaced stale mocked-success expectations with assertions that GGUF generation returns HTTP 503 / `BUNDLED_RUNTIME_NOT_VERIFIED` until bundle provenance and runtime acceptance are implemented; the inference service must not be invoked.
- Updated the retired-route regression test to inspect `app.openapi()["paths"]`, avoiding assumptions that every FastAPI internal route wrapper has a `.path` attribute.
- User-reported baseline before this change: focused Backend suite had 26 passed / 3 failed under FastAPI 0.141.1, Starlette 1.6.0 and pytest 9.1.1. The changed tests have NOT been run against this commit by the assistant.
- No inference readiness or generation behavior was enabled. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; run the focused Backend tests on the target checkout.

---


## 2026-10-27 — اسکریپت stage کردن candidateها داخل بستهٔ macOS (SOURCE ADDED; LOCAL VALIDATION NOT RUN)

**Scope:** افزودن `desktop/macos/InferenceEngines/scripts/stage-cmake-candidates-into-app.sh` برای کپی guarded دو موتور CMake ساخته‌شده به یک `.app` موجود.

**Source checks implemented:** بررسی metadata کاندیدا و hash/size، رد مسیرهای unsafe، جلوگیری از overwrite payload موجود، کپی llama.cpp/whisper.cpp، محاسبهٔ SHA-256 واقعی artifactهای stage‌شده، بررسی Mach-O/arm64 و تولید inventory که readiness را false نگه می‌دارد.

**Command / Result:** اسکریپت فقط در Repository ثبت شده؛ در این نشست روی macOS اجرا نشده است. هیچ ادعایی دربارهٔ stage موفق، امضا، notarization یا اجرای موتور داخل app وجود ندارد.

**Not run:** اجرای script روی .app واقعی، signing nested code، signing outer app، codesign verification، model-backed generation/transcription، اتصال endpoint Backend به executable داخل bundle، Flutter integration test و macOS release validation.

**Status:** SOURCE ADDED; LOCAL EXECUTION NOT RUN; GENERATION DISABLED; Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-27 — اصلاح پیکربندی CMake در candidate مربوط به llama.cpp (validation محلی باز)

**Scope:** اصلاح profile در desktop/macos/InferenceEngines/scripts/build-cmake-candidates.sh برای جلوگیری از ساخت unified app ناسازگار و تعریف target لازم برای CLI.

**شواهد محلی گزارش‌شده توسط توسعه‌دهنده:** source preparation و بررسی toolchain candidate موفق بوده‌اند. ساخت llama.cpp در لینک target مربوط به bin/llama شکست خورده است: ld: library 'llama-server-impl' not found. cache گزارش‌شده شامل LLAMA_BUILD_APP=ON و LLAMA_BUILD_SERVER=OFF بود. بررسی source گزارش‌شده نشان داد tools/CMakeLists.txt، زیرپروژه‌های cli و server را فقط داخل شرط LLAMA_BUILD_SERVER اضافه می‌کند، در حالی که app/CMakeLists.txt به llama-server-impl لینک می‌دهد. همچنین log هشدار وابستگی‌های OpenSSL ساخته‌شده برای macOS 26 در حالی که target ساخت macOS 15 بود را نشان داد.

**تغییر:** profile اکنون LLAMA_BUILD_SERVER=ON، LLAMA_BUILD_APP=OFF و LLAMA_OPENSSL=OFF را برای candidate تنظیم و در cache consistency check الزام می‌کند. build directory قبلی عمداً دست‌نخورده می‌ماند؛ اجرای مجدد باید از artifact root جدید استفاده کند. پیاده‌سازی در commit `ae65935eeba8c494a06087b860f05cbb5e86a215` ثبت شده است.

**Command / Result:** اصلاح منبع در GitHub ثبت شده است. این محیط اسکریپت را روی مک اجرا نکرده است. build مجدد، اعتبار target llama-gguf، audit وابستگی‌های runtime و smoke test هنوز اجرا نشده‌اند.

**Status:** SOURCE UPDATED; LOCAL REBUILD REQUIRED; CANDIDATE NOT ACCEPTED; bundled manifest unchanged.

---

## 2026-10-27 — کاندیدای جداگانهٔ toolchain برای macOS 27 (پیاده‌سازی ثبت شد؛ validation محلی لازم است)

**Scope:** افزودن `desktop/macos/InferenceEngines/build-lock.macos-27-candidate.json` بر اساس نسخه‌های گزارش‌شدهٔ مک فعلی، بدون تغییر `build-lock.json` اصلی؛ افزودن انتخاب lock صریح با متغیر `MYAGENT_ENGINE_BUILD_LOCK` در اسکریپت ارزیابی، کنترل و ساخت دو موتور CMake.

**تغییرات:** candidate وضعیت `CANDIDATE_NOT_BUILD_VALIDATED` دارد. مسیر پیش‌فرض اسکریپت‌ها همچنان lock اصلی است. ساخت CMake فقط با lock انتخاب‌شده کار می‌کند و readiness manifest را تغییر نمی‌دهد.

**Command / Result:** هیچ فرمانی روی مک توسعه‌دهنده از این محیط اجرا نشده است. GitHub API نوشتن فایل‌ها را تأیید کرد، اما این نتیجه validation محلی نیست. Syntax check، JSON parse، toolchain evaluation با candidate، configure/build، CoreML/Metal verification و smoke test هنوز اجرا نشده‌اند.

**محدودیت‌ها:** سازگاری Python 3.14.6 با MLC-LLM و سازگاری candidate با هر چهار موتور اثبات نشده است. `build-lock.json` اصلی و `bundled_engines_manifest.json` نباید تا پس از evidence واقعی تغییر وضعیت دهند.

**Status:** SOURCE UPDATED; LOCAL VALIDATION NOT RUN; ENGINES NOT PACKAGED.

---

## 2026-10-27 — اسکریپت آماده‌سازی محلی CMake/Ninja/LLVM (کد ثبت شد؛ اجرا نشده)

**فایل:** `desktop/macos/InferenceEngines/scripts/prepare-pinned-tools.sh`

**رفتار پیاده‌سازی‌شده:**
- CMake 3.31.6 از wheel universal2 نسخهٔ قفل‌شدهٔ PyPI با SHA-256 ثابت دریافت و بررسی می‌شود.
- Ninja 1.12.1 از release رسمی با SHA-256 ثابت دریافت و بررسی می‌شود.
- LLVM 19.1.7 برای macOS ARM64 از release رسمی با SHA-256 ثابت دریافت و بررسی می‌شود.
- فایل‌ها و محیط مجزای CMake زیر `build/macos-arm64-inference-toolchain/` نگهداری می‌شوند؛ تغییر سراسری Homebrew و `sudo` انجام نمی‌شود.
- فایل `activate.sh` برای افزودن ابزارهای محلی به PATH تولید می‌شود.

**Command / Result:** اسکریپت روی مک کاربر اجرا نشده است؛ دانلودها، checksumها، معماری باینری‌ها و اجرای نسخه‌ها هنوز در محیط هدف تأیید نشده‌اند.

**محدودیت روشن:** Xcode/SDK، Git و خود Python توسط این اسکریپت نصب یا قفل نمی‌شوند. baseline در `build-lock.json` تغییر نکرده است.

**Status:** SCRIPT ADDED; LOCAL EXECUTION NOT RUN. هیچ build یا smoke test موتور استنتاج اجرا نشده؛ تمام وضعیت‌های `not_packaged` و readiness flagها حفظ می‌شوند.

---

## 2026-10-27 — ممیزی سورس ساخت موتورهای macOS ARM64 (بررسی سورس؛ build محلی اجرا نشده)

**محدوده:** بررسی فایل‌های ساخت در commitهای قفل‌شده برای llama.cpp، ONNX Runtime، MLC LLM و whisper.cpp.

**شواهد بررسی سورس:**
- llama.cpp و whisper.cpp پروژه‌های مستقل CMake هستند؛ گزینهٔ CoreML در whisper.cpp پیش‌فرض خاموش است و باید صریحاً فعال و در build اثبات شود.
- اسکریپت macOS در ONNX Runtime به `tools/ci_build/build.py` واگذار می‌شود؛ مسیر manifest از `--use_coreml` استفاده می‌کند. وجود CoreML EP باید از runtime واقعی ساخته‌شده و inference نمونه اثبات شود.
- MLC LLM در CMake، TVM، tokenizers-cpp و XGrammar را به‌عنوان subproject وارد می‌کند؛ `pyproject.toml` به‌تنهایی lock نسخه/hash وابستگی‌های Python نیست. هیچ model profile پذیرفته‌شده‌ای هنوز تعیین نشده است.
- وزن‌های مدل خارج از بستهٔ موتور باقی می‌مانند؛ تست‌های inference باید از fixture/model جداگانهٔ مجاز استفاده کنند.

**فایل اضافه‌شده:** `docs/protocols/MACOS_INFERENCE_ENGINE_BUILD_AUDIT.md`

**Command / Result:** هیچ فرمان build یا تستی روی مک کاربر از این محیط اجرا نشده است. این مرحله فقط بررسی سورس از commitهای مشخص و ثبت یافته‌هاست.

**Not run:** نصب ابزارهای قفل‌شده، CMake configure/build، ONNX CoreML provider smoke test، MLC dependency lock/build/model generation، whisper transcription، arm64/linkage audit، امضا و بسته‌بندی.

**Status:** SOURCE AUDIT RECORDED; LOCAL BUILD VALIDATION NOT RUN. تمام موتورها همچنان `not_packaged` و readiness flagها `false` باقی می‌مانند.

---

## 2026-10-27 — Pinned source bootstrap scripts (SOURCE ADDED; LOCAL VALIDATION NOT RUN)

**Scope:** Add versioned source bootstrap and local toolchain gate for the four pinned macOS arm64 inference engines.

**Files added:**
- `desktop/macos/InferenceEngines/README.md`
- `desktop/macos/InferenceEngines/scripts/prepare-sources.sh`
- `desktop/macos/InferenceEngines/scripts/check-toolchain.sh`

**Source review checks:**
- Scripts read upstream URLs and full source SHAs from `build-lock.json`; no floating branch/tag is used for checkout.
- Existing dirty source trees and mismatched origin URLs are rejected; scripts do not delete or reset user changes.
- Recursive submodule status is checked against locked gitlink SHAs.
- Build-only tools remain host prerequisites and are not added to the app bundle.

**Commands:** Not run. The GitHub connector can edit repository content but cannot execute these scripts on the user's Apple Silicon Mac.

**Not run:** shellcheck, source acquisition, exact toolchain check, engine builds, arm64/linkage audit, signing/notarization, and real engine smoke tests.

**Status:** SOURCE BOOTSTRAP DEFINED; BUILD/ARTIFACT PIPELINE AND LOCAL VALIDATION OPEN. All engines remain `not_packaged`; no readiness is claimed.

---

## 2026-10-27 — Fixed macOS arm64 engine packaging contract (SOURCE UPDATED; BUILD VALIDATION NOT RUN)

**Scope:** Pin four engine source revisions and licenses; specify ARM64/Metal/CoreML build settings, toolchain baseline, dependency locking, final .app paths, integrity checks and MLC model compatibility.

**Files committed on main:**
- `desktop/assets/inference_engines/bundled_engines_manifest.json`: schema v2; immutable source revisions, SPDX licenses, build flags, expected output paths, integrity checks and MLC model profile contract.
- `desktop/macos/InferenceEngines/build-lock.json`: candidate toolchain and source lock.
- `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md`: complete packaging protocol.
- `docs/03_ARCHITECTURE_DECISIONS.md`: ADR-066 pin decision.
- `backend/tests/test_bundled_engine_manifest_contract.py`: four regression tests for manifest/lock consistency, target/no-download policy, fail-closed readiness and MLC compatibility.

**Pinned source revisions:**
- llama.cpp v0.7.0 — `620d2225cc436ab0b001e3200e590e3b286ef9ab`, MIT.
- ONNX Runtime v1.31.1 — `6af1a932e2286d5c58166085d24c68783033edee`, MIT; CoreML EP required.
- MLC LLM immutable commit `8978ea9aec626d64096aaa92fbc89bda2e3ea802` (no stable release tag returned by upstream release lookup), Apache-2.0.
- whisper.cpp v1.9.5 — `d1be6fde11ac6e0407606b4e42fe72d34add8037`, MIT.

**Source-side structural checks (not local test execution):**
- JSON parsing for manifest and build lock: PASS.
- Four engine IDs and matching source revision/version/SPDX license across manifest and lock: PASS.
- Every engine remains `not_packaged`; artifact SHA-256 is null; signature/digest/smoke/readiness flags remain false: PASS.
- MLC required compatibility fields include compiled-library/config hashes and the model profile list is empty: PASS.
- Four focused Python unittest methods are present; they were **not executed**.

**Not run:** Backend unittest suite, Python compilation, `git diff --check`, Flutter analyze/tests, actual Xcode/CMake builds, `lipo`/linkage audit, code signing/notarization, and Apple Silicon inference/transcription smoke tests. The selected toolchain is a pinned candidate baseline and is not build-validated.

**Status:** CONTRACT SPECIFIED; BINARY PACKAGING AND LOCAL VALIDATION OPEN. No engine is claimed bundled or ready. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Runtime engine acquisition route retirement (SOURCE UPDATED; LOCAL VALIDATION BLOCKED)

**Scope:** Remove legacy runtime catalog/install endpoints from the native-inference API, retire the source-build fallback router, remove corresponding Desktop service/UI methods, and preserve model-weight/Ollama workflows.

**Source changes on main:**
- `backend/main.py`: unregistered `runtime_setup_router`.
- `backend/api/runtime_setup.py`: deleted source-build/tool-install router.
- `backend/api/native_inference.py`: removed runtime-catalog, runtime-install operation, runtime-security setup endpoints and their exclusive HTTP artifact download/target-rejection helpers.
- `desktop/lib/screens/native_inference_screen.dart`: removed runtime catalog/source links, runtime installation/cancellation/recovery UI, and runtime security-state action; retained model catalog, model downloads, Ollama, managed model inventory and fail-closed readiness UI.
- `desktop/lib/services/native_inference_service.dart`: removed runtime catalog/install/security client methods.
- Deleted `desktop/lib/services/runtime_setup_service.dart` and `desktop/lib/screens/runtime_setup_fallback_section.dart`.
- Removed API tests for deleted routes and obsolete Desktop tests for removed service methods. Added regression tests asserting the retired routes are absent.
- Updated bundled-engine protocol and marked source-build setup protocol documents as historical/retired.

**Commits (main):**
- `48a311459f8c9bcff3c1d3a825b16611f44510ba` — unregister runtime setup router.
- `97b8a9854595ed9f873dd2bee6eec3ac134bb7cf` — remove runtime catalog/install/security routes.
- `2ff6a51a4a91bc5a322acf45ad34471c1ebdcda6` — remove Desktop runtime acquisition UI.
- `df8b1bf7e2cd48b17c7b8ae2ebf89e66d81c549b` — remove Desktop runtime acquisition client APIs.
- `e68fb10e96b40460def323969e5b77611340ee2d`, `5d823a28c5960f0c8c256b6886230e5addaceecb`, `a287a3b9a9d0fb8f71d28f2f0c0a0cc833427f99`, `39d6d4dd65800107774b61ca29bb2111b2b4e54d`, `071e8c2cadff5ee6caa895eb348b252f62f1bc6b`, `fb3067f75d1299045a487eff767decf3f5673125` — delete obsolete router, focused endpoint tests, Desktop setup service and fallback screen.
- `f4eeb0e16ef87849104ee5a13fb8c1a461a64c05`, `b0ca0943e4d35d8d2cf791d0ce6e89c012826a5b`, `47b2664e8d044f8f3d22041fbbd83653d90e344e`, `fc430891cf06088eb1e19f2fd11ac5e975153140`, `7fe2567db51bc68868008106e336ca67b372967c` — remove stale test cases and add route-retirement regression assertions.
- `89279c4b3642d40e3d5974185b1d8b06eb3fefde` — remove runtime-only artifact downloader helpers.
- `776ed306cb31b037c9c34a972f55d0b8233bfe25`, `ea6fce62f6600ba69e0b321150cd39c048769447`, `c40eaff25bb84c80a8d78de4fc46ed626210625d` — update protocol status.

**Follow-up commits (main):**
- `27670a7fc01f922f7516299673ef3295c716c3f4`, `3fc0b4b1b8bb48c87bd120c9869656777b23fd69`, `9f822b957f5cbd8a63a17e523b27e769acefe6c2`, `9b47753c07812ef50ca0238042ee01e1cf4152d7`: bundled-only runtime distribution status and fail-closed contract test.
- `ea01533550574c8bf017145e96be887fce4c24bf`, `aeedcb9e991f4558fdde0dc64e6f5ea3d05a685e`: remove obsolete downloader tests and restore still-used test fixture import.
- `aa1e2cb605b868ca845e5cfb4c65a3f4f10557ab`, `65f8cdedfe338d2a146a9f8168088b9a83c4ee06`, `51108ad529f7e411e862f06a11fc9844ebcf8e72`: clarify the no-acquisition contract and make storage UI model-only.
- Audit record: `218a1d41c4a3c2713a8ab0f841d587b271710a21`, `be21985a26c09961b079819992bb3562d8f8206c`, `6cb91c40088f7479c0acc85b4f3a1456497bee9d`.

**Validation evidence:**
- Repository source inspection through GitHub Contents confirmed the active Backend router and Desktop service/screen no longer contain the retired endpoint method names/routes.
- Attempted local checkout: `git clone --depth 1 https://github.com/MiladShzDev/workflow.git /tmp/workflow-validation` — **FAILED**, environment could not resolve `github.com` (`Could not resolve host: github.com`).
- Not run: Backend unittest suite, Python compile checks, `git diff --check`, Flutter analyzer/tests, macOS build/signing, and Apple Silicon engine smoke tests. No PASS is claimed.
- **Status: SOURCE CHANGES RECORDED; VALIDATION BLOCKED / NOT RUN.** This batch does not prove any engine binary is bundled or ready. The current runtime readiness gate remains fail-closed.

---

## 2026-10-27 — Bundled engine inventory/UI (SOURCE UPDATED; VALIDATION PENDING)


- Added ADR-066 and docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md for the requested macOS arm64 bundle strategy covering llama.cpp, ONNX Runtime/CoreML, MLC LLM, and whisper.cpp.
- Added desktop/assets/inference_engines/bundled_engines_manifest.json and desktop/lib/screens/bundled_inference_engines_section.dart; registered the local asset in pubspec.yaml. Replaced the visible runtime catalog/source-build UI with local inventory, removed startup _checkCatalog() and runtime-install resumption, and forced runtime readiness/local prompt availability false until bundled engine proof exists.
- Relevant commits: inventory protocol `629e806266ce3fb660a9945f014785940feacea4`; manifest `cf62ace8f6debcf37e5179b5bd0effdc0f069549`; UI `89f0e41fd4bd9ddd9fd70842404cb5096496bd4f`; pubspec `2c7acf19bacec5bbd75b775e9725c6e939b7c2f2`; screen integration `43da8f48486dd6dab30e507f46cab3568ca700e6`; fail-closed UI `265e02f42b79a4d48eb549647291cb9eaf53cd31`, `b634e0e478a5e50b1c888a790217b7027b024be9`; ADR `fe7c2a71d5c6bd11854ac947dfaae61ee46a4948`.
- Validation is pending. Run `flutter pub get`, `flutter analyze --no-pub`, focused widget tests and `flutter test` from desktop/. Build and inspect the macOS .app on Apple Silicon; verify all native libraries are arm64, nested code is signed, and real model inference/transcription smoke tests pass.
- Important: the inventory currently marks all engines `not_packaged`. This is deliberately honest; no native engine binaries or build pipeline have yet been accepted. Engine runtime catalog UI is removed from the active screen, but legacy Backend API/installer code still exists in source and should be retired in a dedicated cleanup. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-27 — Runtime readiness and source checkout hardening (SOURCE UPDATED; VALIDATION PENDING)


- Added explicit false-by-default `signature_verified`, `artifact_digest_verified`, `verified_for_generation`, and `ready_for_generation` fields to Native Inference status. Desktop now labels a configured executable as unverified and permits an explicit prompt attempt without claiming readiness.
- The source-build endpoint now clones only `https://github.com/ggml-org/llama.cpp.git` when a configured checkout is absent, checks exact immutable HEAD and clean Git status, and stages output in app-managed storage. CMake/Ninja installation is exposed only on macOS when those tools are missing; it never silently installs Apple's Command Line Tools.
- Latest related commits: backend status `fa5d4c9b5b316c79ace63785f48b4e679ea24f3f`, app-managed build storage `b3c47166101dab0d80f62e68ef0733601db1b0cd`, Desktop readiness `dac6cd119eede789c07d0c0b18bc28cdea31244c`, status labels `1fd33b8380bb6d3039c051b0de4d0a5be758ff29`, build-tool action gating `b11b3e57e7adb50f72541f9ec9681c326b398d20`, protocol clarification `793946eb552b2e7ec6d073dc5f7c32a3180d190b`.
- Run the Backend and Flutter commands in the preceding validation entry. These source updates were committed through the repository connector; no local command was executed by the assistant and no PASS is claimed.
- The production signed manifest/trust root and real GGUF generation verification path are still not provisioned. Readiness remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-27 — Runtime setup/source-build fallback (SOURCE UPDATED; VALIDATION PENDING)


- Added `backend/api/runtime_setup.py` with read-only diagnostics, consent-required macOS Homebrew installation of CMake/Ninja, and a source-build fallback that checks immutable revision, clean checkout and target/backend constraints. The source-build output remains `built_untrusted_candidate`, not installable or ready.
- Registered the router in `backend/main.py`; added `backend/tests/test_runtime_setup.py`; added Desktop service calls and UI for upstream asset discovery, toolchain status, explicit tool installation and source-build consent.
- Related commits: API router `57f4978501dcf289ed4f24bed3599be7e51dd173`; router registration `214c8bce52b52303e0ff5aa9e0b6b19060e549ba`; API tests `8e8537bb08b0d5b41d4c2d16be376099b3a2b3f7`; Desktop service `470bae2c022fbd229f30e63b89a8d259d58ad41c`, official discovery service `fc83c9ca56fe28e1a99615ef7d362ba6c8771b09`; Desktop UI `ef89564350ac6a80241ad1da4fb98c49e288ab73`, official asset view `b4a8db97765188b3a09f3ca768dddcb30e7e4060`; pinned upstream checkout `929b845be8b1ad94b424a08cb5c13a1d71214a67`; precise config state `43fb9160d240aa55a4ded71eb9e0fc3aa74e394c`; protocol `d79226b465894b92435f3c6ec09a47ce476ad533`.
- Validation commands to run locally from `backend/`: `python -m unittest tests.test_runtime_setup tests.test_official_runtime_catalog tests.test_official_runtime_discovery_api tests.test_runtime_catalog_check_api tests.test_runtime_install_operations tests.test_runtime_release tests.test_verify_runtime_release -v`; `python -m compileall -q api/runtime_setup.py main.py tests/test_runtime_setup.py`; `git diff --check`. From `desktop/`: run focused tests for `NativeInferenceService` and Native Inference screen, then `flutter analyze --no-pub` and `flutter test`.
- **Evidence:** the repository connector committed source but did not execute local commands. No test PASS is claimed.
- **Security/release boundary:** automatic build-tool installation is currently macOS + preinstalled Homebrew only. Windows toolchain provisioning remains incomplete. The official feed remains discovery-only; no production signing key, signed manifest, approved trust config, or artifact was invented. A built archive is not installable/ready. Real packaged llama.cpp + pinned GGUF generation E2E is not evidenced. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-27 — Offline runtime release-candidate verification gate (DEVELOPER-REPORTED FOCUSED PASS)

- Developer-provided local output from `backend/`: `python -m unittest tests.test_runtime_release tests.test_verify_runtime_release -v` — **9/9 tests passed**, unittest reported `OK` (0.010s).
- The output shows `python -m compileall -q scripts/verify_runtime_release.py tests/test_verify_runtime_release.py` and `git diff --check` both returned to the shell without reported errors.
- **Evidence attribution:** this is developer-provided terminal output; the assistant did not independently execute the commands.
- **Result:** focused tests cover public-only trust-config rendering, allowed-host rejection, manifest signing and artifact digest validation, future-issued manifest rejection, candidate verification, artifact tampering, exact manifest/envelope mismatch, and wrong public trust key.
- **Evidence boundary:** this does not prove production key custody, approved publication infrastructure, a reviewed immutable runtime build, packaged app trust-config inclusion, production replay-state behavior, actual llama.cpp Metal inference, or install-to-real-generation E2E. No production trust inputs were added; runtime acquisition remains fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Offline runtime release-candidate verification gate (IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added `backend/scripts/verify_runtime_release.py` to independently verify the release-owned public config, exact signed manifest payload bytes, Ed25519 signature/freshness, Runtime Manifest v2 contract and host allowlist, complete source/license/provenance metadata, and local archive size/SHA-256.
- Added `backend/tests/test_verify_runtime_release.py` for valid-candidate verification, post-signing artifact tampering, manifest/envelope byte mismatch, and wrong public trust key.
- Updated `docs/protocols/RUNTIME_RELEASE_SIGNING.md` with the offline candidate-verification command and explicit scope limits.
- **Validation:** the assistant did not execute tests, compile checks, or `git diff --check`. Run from `backend/`: `python -m unittest tests.test_runtime_release tests.test_verify_runtime_release -v`; `python -m compileall -q scripts/verify_runtime_release.py tests/test_verify_runtime_release.py`; `git diff --check`.
- **Evidence boundary:** source and regression tests are committed; no local PASS is claimed. This gate uses a sequence-zero state for staged-candidate verification and does not replace production replay-checkpoint testing, real package build/provenance review, publication, packaged app configuration, or install-to-generation E2E.
- **Security status:** no production key, endpoint, artifact, or bundled trust config was introduced. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — GitHub Actions result for Metal detection change (FAILURE; CAUSE UNRESOLVED)

- GitHub Actions reports Backend CI and Desktop CI failures on source-change head `dcf7a740d98a65dedb8904b17b5b6184cafd5743` (and the earlier source snapshot `6441512a25b9131fc13992f809ba17bdce2b1227`). The exposed job metadata contains no step details; retrieving the job log returned NOT_FOUND, so the failure cause and whether test steps began could not be established.
- This is not a test pass and does not validate the Metal detection changes. Re-run/inspect CI with accessible job logs, then run the focused backend tests and compile checks listed below. No local tests were executed by the assistant.
- Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Explicit Metal backend/ABI detection (SOURCE UPDATED; VALIDATION PENDING)

- `SystemProfiler._metal_support()` now reads the macOS `system_profiler SPDisplaysDataType` report and returns positive/negative/unknown evidence; unknown or failed probes do not select Metal.
- `PlatformCapabilityDetector.detect_profile()` selects `darwin/arm64/metal/macos-arm64` only when explicit positive Metal evidence is passed for Apple Silicon. Otherwise it retains `cpu/generic`. Native-inference status, v2 catalog compatibility, and install preflight now use the same evidence-based target rule; status exposes the probe result and selected target.
- Added regression test sources for positive, negative, unknown, timeout, non-Apple-Silicon, and explicit-target cases. The ABI label is MYAGENT's target-contract identifier; this is not proof of packaged binary compatibility.
- The assistant did not execute tests, compile checks, or a macOS build. Run from `backend/`: `python -m unittest tests.test_runtime_packages tests.test_system_profiler tests.test_runtime_catalog_check_api tests.test_native_inference_api -v`, `python -m compileall -q agent/inference/runtime_packages.py agent/inference/system_profiler.py api/native_inference.py tests/test_runtime_packages.py tests/test_system_profiler.py`, and `git diff --check`.
- A real packaged llama.cpp Metal inference smoke test, reviewed immutable source/build, production trust inputs, signed manifest, and artifact remain unavailable. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — llama.cpp adapter contract audit (SOURCE REVIEW + UPSTREAM DOC REVIEW; E2E PENDING)

- Source reviewed: `backend/agent/inference/gguf_inference.py`, `backend/agent/inference/runtime.py`, `backend/api/native_inference.py`, v2 manifest contract/update path, and `backend/tests/test_gguf_inference.py`.
- Adapter contract found: runtime ID `llama.cpp-cli`; native executable entrypoint; no-shell subprocess invocation with `--model`, `--prompt`, `--n-predict`, `--no-display-prompt`, and `--simple-io`; stdout is treated as generated response. Installer health check only executes `--version`.
- Official upstream CLI README lists those flags: https://github.com/ggml-org/llama.cpp/blob/master/tools/cli/README.md. This is documentation-level compatibility evidence; no immutable upstream commit or actual binary was built/run in this audit.
- Important target mismatch: `PlatformCapabilityDetector.detect_profile(profile)` defaults to `backend=cpu` and `abi=generic`; a `metal/macos-arm64` manifest will not match the current detected target. Runbook now selects `darwin/arm64/cpu/generic` unless explicit Metal/backend/ABI detection is implemented and tested.
- No tests were executed by this change. Real packaged-binary `--version` + GGUF inference smoke test on macOS Apple Silicon remains required. No runtime/trust config/artifact was changed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — llama.cpp macOS Apple Silicon release runbook (DOCUMENTATION ONLY)

- Added docs/protocols/LLAMA_CPP_MACOS_ARM64_RELEASE_RUNBOOK.md on main (commit 6acc3f8a1f2e00c0ccab254d61da9fefef04576c).
- Inspected the current release signing tool, Runtime Manifest v2 contract/fetcher/trust code, release-signing protocol, current phase checklist, and latest focused runtime-catalog test evidence. Upstream llama.cpp build guidance was checked; it states Metal is enabled by default on macOS.
- No local build, test command, artifact audit, signing, publication, packaged-app validation, or inference E2E was run. This entry is not a test PASS.
- Release remains blocked until adapter compatibility is proven and the reviewed source commit, artifact, production trust inputs, approved hosts, and replay-state provisioning are supplied. Empty bundled config and fail-closed behavior remain unchanged; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

---

## 2026-10-27 — Runtime Manifest v2 catalog fixture regression (DEVELOPER-REPORTED PASS)

- **Command run by the developer from `backend/`:** `python -m unittest tests.test_runtime_catalog_check_api -v`.
- **Reported result:** all **13 tests passed** in 0.046s; unittest concluded `OK`. This includes the corrected `test_v2_catalog_preserves_dependencies_but_never_marks_candidate_installable` regression and the target/capability rejection tests.
- **Evidence boundary:** terminal output was supplied by the developer; the assistant did not independently execute the test suite.
- **Scope limits:** this validates the focused runtime-catalog API suite only. It does not establish full backend, Desktop, packaged runtime installation, or real inference E2E acceptance. The production runtime acquisition configuration remains empty/fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Correct Runtime Manifest v2 catalog test fixture (VALIDATION PENDING)

- Replaced the v2 catalog test's permissive `SimpleNamespace` package/contract stubs with a parsed `RuntimeManifestContract` containing a real required dependency edge. The test explicitly checks dependency-first closure resolution and retains checks that unsupported adapters and unverified capabilities are rejected, without enabling installation.
- Updated the device-profile mocks to match the current `SystemProfiler.profile_system()` and `PlatformCapabilityDetector.detect_profile()` path.
- Test fixture commit on `main`: `7166bf8c6eb47b61523da233dc26913df09f805d`.
- Validation remains pending; this connector did not execute the Python test suite. Run `python -m unittest tests.test_runtime_catalog_check_api -v` from `backend/` and report the actual result before marking this change validated.

---

## 2026-10-26 — Include OS-reported CPU model in host profile (VALIDATION PENDING)

The Native Inference status response now exposes `platform.processor()` when the OS/runtime reports a non-empty value, and the runtime catalog shows it alongside CPU architecture, RAM, accelerator identity/memory, and storage. Empty processor strings are reported as unavailable rather than inferred. Commits: backend `09e5d6dd26e1511d03354e3ba63d91295929d964`; Desktop UI `b3c9a1d67cb0c22168d5fc9619d1eb5d308d9db2`. Local validation remains pending.

---

## 2026-10-26 — Exclude runtimes unsupported by the current app integration (VALIDATION PENDING)

- The compatible list now excludes packages with incomplete required release-review metadata, unsupported entrypoint kinds, unresolved dependency closure, or no MYAGENT inference adapter, and reports those as rejected entries with explicit reasons.
- Backend commit: `e05cd1b9dfbf2072b5e6f8c5f7012320755e1913`; Desktop reason-label commit: `1ec0373b143c38d17cd050d0728e279adf6ada4c`.
- Local validation remains pending. This keeps the compatible list actionable rather than merely host-matching; production acquisition remains blocked by the empty release configuration.

---

## 2026-10-26 — Explain missing trusted runtime catalog in the UI (VALIDATION PENDING)

- Native Inference now explains that an empty/invalid release configuration prevents safe candidate discovery, and that trust/replay verification failures never result in candidates being treated as compatible.
- Latest UI commit: `b9ec1a6a829732be031ccbe3371429d8fabfc69a`. Latest source/test commits for this batch also include `5718a6914968efcc1170245d11138237610a28c9`, `57658545b1bd4f904c1e8dafc12f7d570ae84d43`, `8fdc2e8f05c9f2b2b8c226679849049ea0f20f3a`, and `c08b4afa01eb89816e104fec43f1dd4aedee2e49`.
- Local validation remains pending; no tests or analyzer are claimed as passing.

---

## 2026-10-26 — Fail-closed CPU/GPU capability matching follow-up (VALIDATION PENDING)

- Runtime Manifest v2 entries with required host capabilities that the current profile does not prove are now rejected with `required_capability_unverified`; an accelerator name alone does not activate Metal/CUDA/Vulkan or CPU instruction-set requirements.
- Added unit tests for unknown GPU/CPU feature requirements and the explicitly known CPU capability. Desktop rejection cards now show required capabilities and explain the unverified-capability reason.
- Additional commits on `main`: backend `5718a6914968efcc1170245d11138237610a28c9`; Backend tests `57658545b1bd4f904c1e8dafc12f7d570ae84d43`; Desktop UI `8fdc2e8f05c9f2b2b8c226679849049ea0f20f3a`; Desktop service tests `c08b4afa01eb89816e104fec43f1dd4aedee2e49`.
- Validation is still pending. Run `python -m unittest tests.test_runtime_catalog_check_api -v` and the targeted `compileall`/diff checks from `backend/`, plus `flutter test test/native_inference_service_test.dart`, `flutter analyze --no-pub`, and `flutter test` from `desktop/`. No PASS is claimed.

---

## 2026-10-26 — Device-aware runtime compatibility and exclusion reasons (VALIDATION PENDING)

- Backend runtime-catalog responses now separate signed-manifest packages that match the exact OS/architecture/backend/ABI and pass declared RAM/storage preflight from signed packages rejected for target or resource reasons.
- Rejection entries contain package identity, target, measured/required RAM and disk where applicable, and stable reason codes. The Desktop service validates the rejection-entry contract; the screen displays detected target/profile and translated exclusion reasons.
- Added unit regressions for OS, CPU architecture, execution backend, ABI, and unavailable-target rejection codes.
- Commits on `main`: backend implementation `f9c1ca54a806dcf5beed2ddf87483a3c934a49ba`; tests `f99816bf0467c1792cb05cc916d2bb696e6984ab`; Desktop UI `ebe8f6897e8385ed2427e3c9ebb79d0703c8a808`; Desktop response validation `eda7047a978e81ae93e035a4006188f8fefb7f7e`.
- Required local validation from `backend/`: `python -m unittest tests.test_runtime_catalog_check_api -v`; `python -m compileall -q api/native_inference.py tests/test_runtime_catalog_check_api.py`; `git diff --check`.
- Required local validation from `desktop/`: `flutter analyze --no-pub`; `flutter test`.
- The assistant cannot execute the repository's local Flutter/Python project toolchains through the GitHub editing connector. No test or analyzer PASS is claimed. The packaged runtime acquisition config remains empty/fail-closed; with no trusted signed manifest, the UI cannot enumerate actual compatible/incompatible release packages. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Official runtime source catalog UI (VALIDATION PENDING)

- Added a source-discovery section to `desktop/lib/screens/native_inference_screen.dart` with four fixed official HTTPS references and external-browser actions: llama.cpp, ONNX Runtime, MLC LLM, and whisper.cpp.
- The UI labels these as source references, not installable packages; runtime installation continues to require the separate signed manifest and existing trust/consent gates.
- Source commits: `453fe6a11ea273cf8258abf3f6a5781bfb065c95` (UI implementation), `02aa74bd6092b2f1b411bc21d31c70f202cb5ed2` (formatting).
- Validation commands required from `desktop/`: `flutter analyze --no-pub` and `flutter test`. The assistant cannot execute the repository's local Flutter toolchain through the available GitHub editing tools; no PASS is claimed.
- Status: IMPLEMENTED IN SOURCE / VALIDATION PENDING. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Runtime release signing scaffold (VALIDATION PENDING)

- Added `backend/scripts/runtime_release.py` and focused tests in `backend/tests/test_runtime_release.py`. The tool validates the Runtime Manifest v2 contract and release metadata, verifies local artifact byte size and SHA-256 before signing exact manifest bytes with Ed25519, and can render the release-owned public trust config from the signing key's public component.
- Added `docs/protocols/RUNTIME_RELEASE_SIGNING.md` documenting the release trust boundary and required publication, replay-state, packaging and clean-machine gates.
- Commits: `0fadbda568dc17d08c7f2f87c59309b30619b6fe`, `4ea3850ad0150bd9c800814ffc4a5f29f4051355`, `1ffd5bab252cbeca1e224294d1fae0638bc4853b`, `8edfef90cba6e83de5b105639b2f141bbca487fb`, `0e082baafeaa5079c94379b547b97fab5de8d324`, `23cb18ac84847df7347e5b7b0a9c590ec4b146af`, `e7027d593a8a1dd675661d71eb1167b12f4c727e`, `b80eead419b8da3bb4e9cc8e27c5ca78979f7d54`.
- Validation status: NOT RUN by the assistant. Required local checks from `backend/`: `python -m unittest tests.test_runtime_release tests.test_runtime_manifest_contract tests.test_runtime_manifest_signatures tests.test_runtime_catalog_check_api -v`; `python -m compileall -q scripts/runtime_release.py tests/test_runtime_release.py`; and `git diff --check`.
- This is release tooling, not a production release. No production signing key, approved host/endpoint, reviewed immutable runtime build, or real target-specific artifacts were supplied. Do not replace the empty bundled config or enable installation until release/security review and packaged macOS/Windows tests pass.

---

## 2026-10-26 — Startup inference runtime catalog UI (VALIDATION PENDING)

- Scope: Native Inference now checks the signed runtime catalog automatically after the device status/profile request succeeds, and presents the runtime catalog before the model catalog. Verified host-compatible candidates remain subject to existing backend trust and installability checks.
- Source commits on `main`: `6113a5709d8a31eacdeb1f28e8fc88e5efeb6388`, `cf00756d0c4baf740ea917323833f5388f21132a`, `4038a85c5cecbab4cb8b438b4f57446b3f522b29`.
- Validation status: NOT RUN by the assistant. The available GitHub editing tools do not execute the repository's local Flutter commands; no test/analyzer PASS is claimed.
- Required local checks from `desktop/`: `flutter analyze --no-pub`, `flutter test`. Also verify the UI against both an explicitly configured signed catalog (showing only exact-target candidates) and the checked-in empty runtime config (clear warning, no candidate install action). Backend acquisition must continue to fail closed until release trust inputs are reviewed and supplied.
- Acceptance remains OPEN; this change only wires the existing signed-catalog check into page entry and repositions its UI. It does not provide production release metadata or prove runtime installation.

---


## 2026-10-26 — Independent model source/storage lifecycle API (VALIDATION PENDING)

- Scope: explicit Ollama model-pull API and source/storage ownership contract.
- Source changes: `backend/api/native_inference.py`; regression tests in `backend/tests/test_native_inference_api.py`.
- Documentation: ADR-064, `docs/protocols/MODEL_SOURCE_LIFECYCLES.md`, Native Inference contract, project context and changelog.
- Expected local command from `backend/`: `python -m unittest tests.test_native_inference_api tests.test_ollama_model_pull tests.test_model_catalog tests.test_model_artifact_downloader -v`.
- Additional checks: `python -m compileall -q api/native_inference.py tests/test_native_inference_api.py` and `git diff --check`.
- Result: NOT RUN by the assistant; no PASS is claimed. Execute these commands locally and record actual output before accepting this batch.
- Open gates: real local Ollama pull, Desktop source-selection/progress UI, independent source inventory/cleanup, and model generation E2E. Runtime package acquisition remains fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Runtime install config preflight regression (VALIDATION PENDING)

- Source change: async runtime-install operation startup now validates the release acquisition config, managed runtime directory, and provisioned trust-domain replay checkpoint before queueing.
- Added a regression for the checked-in empty `{}` config, expecting 503 / `RUNTIME_INSTALL_CONFIGURATION_INVALID` and no persisted operation.
- Commits: `0b9bd1db7bfb8eb7afebd1d50b3f5911b7430491`, `534e9dc9832132ea57dc3de559279fb2e01dd2b3`, `bd6539943ef67734b1a7dabea14bde570b95260f`.
- No test, compile, or diff-check output was executed or supplied for this change. Validation remains pending; this does not enable production acquisition or establish Phase 25.7 acceptance.

---

## 2026-10-26 — Additional WebView semantic-test lint cleanup (VALIDATION PENDING)

- Updated `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart` with three narrowly scoped style-only changes: simplified newline composition, interpolated SSE event composition in two cases, and interpolated the fragment SSE prefix.
- No local analyzer or Flutter test run is available after this commit. The previous developer-reported result was 23 info-level findings and 414/414 tests passed before this batch; latest status must be rechecked.
- Embedded-JavaScript string escapes were not changed because their effect on runtime payload values requires focused validation.

---

## 2026-10-26 — Developer-reported Flutter validation after semantic-test cleanup

- Developer-reported `flutter analyze --no-pub`: **23 info-level findings** remain (four `unnecessary_string_escapes` in `desktop/lib/services/webview_bridge_service.dart`, two `prefer_interpolation_to_compose_strings` in `desktop/test/services/webview_bridge_service_test.dart`, 15 `prefer_interpolation_to_compose_strings` and two `prefer_adjacent_string_concatenation` in `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart`). Analyzer is not clean.
- Developer-reported `flutter test`: **414/414 tests passed** after the latest changes.
- The same terminal excerpt includes `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false`; these messages are not explained by the Flutter test summary and are not classified as a test-suite failure based on this output alone.
- Evidence is supplied by the developer; the assistant did not run Flutter locally. Runtime JavaScript escaping findings remain intentionally unresolved pending string-value/behavior review.

---

## 2026-10-26 — WebView semantic test interpolation batch (VALIDATION PENDING)

- Changed `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart`: 43 concatenations of the `data: ` prefix with a variable or `jsonEncode(...)` call were expressed using interpolation.
- No local `flutter analyze --no-pub` or `flutter test` output is available for this change. Do not infer a reduced analyzer count or passing tests until the developer reruns both commands from `desktop/`.
- Previous developer-reported baseline remains 95 info-level findings and 414/414 tests passed before this edit. Embedded-JavaScript escaping remains untouched.

---

## 2026-10-26 — Follow-up analyzer result and targeted test-lint cleanup (VALIDATION PENDING)

- Developer-reported `flutter analyze --no-pub`: **95 info-level findings** remain, down from 96. The supplied output contains info-level lint diagnostics only; analysis is not clean.
- Developer-reported `flutter test`: **414/414 tests passed**. The same terminal excerpt also includes `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false`; this is an application/runtime outcome distinct from the Flutter test-suite result and has not been diagnosed by the supplied evidence.
- After this validation, removed unnecessary interpolation braces in three test files and converted one workspace test error message to interpolation. These latest edits are unvalidated. Four `unnecessary_string_escapes` findings in embedded JavaScript and many `prefer_interpolation_to_compose_strings` findings remain; do not change embedded escaping without verifying the generated JavaScript semantics.
- The assistant did not execute local Flutter commands. Rerun analyzer and tests from `desktop/` before considering the latest commits validated.

---

## 2026-10-26 — Follow-up Flutter validation and null-aware assignment (VALIDATION PENDING)

- Developer-reported `flutter analyze --no-pub`: 96 info-level findings remain, down from 100 in the preceding run and 115 at the initial baseline.
- Developer-reported `flutter test`: all 414 tests passed. The supplied analyzer output contains info-level lints only.
- After that run, one further style-only change replaced a conditional assignment of `semantic_frame_missing` with `??=` in `desktop/lib/services/webview_bridge_service.dart` (commit `46e9468c33eda221e9e5319f311ba43ead1eef6e`). The latest validation therefore predates that edit; rerun analyzer and tests before calling the latest commit validated. The assistant did not execute local commands.

---

## 2026-10-26 — WebView bridge interpolation cleanup (VALIDATION PENDING)

- Applied two behavior-preserving interpolation simplifications in `desktop/lib/services/webview_bridge_service.dart` (semantic frame construction and extraction-failure logging) and removed unnecessary braces from one interpolation in `desktop/lib/widgets/rich_response_renderer.dart`.
- The prior developer-reported validation remains: `flutter analyze --no-pub` reported 100 info-level issues and `flutter test` passed 414 tests. Those results predate this second source batch and do **not** validate these latest edits.
- Rerun `flutter analyze --no-pub` and `flutter test` from `desktop/` before considering this batch validated. The assistant did not run local Flutter commands.

---

## 2026-10-26 — Initial Dart interpolation lint cleanup (DEVELOPER-REPORTED VALIDATION)

- Applied narrowly scoped string-interpolation/style-only edits in `desktop/lib/main.dart`, `desktop/lib/services/task_service.dart`, `desktop/lib/screens/provider_panel.dart`, `desktop/lib/screens/native_inference_screen.dart`, and `desktop/lib/widgets/rich_response_renderer.dart`.
- Developer reran `flutter analyze --no-pub`: **100 info-level issues remain**, down from the prior reported 115. The remaining displayed findings are in the WebView bridge service, rich response renderer, and test files.
- Developer reran `flutter test`: **All tests passed (414)**.
- The commands were run locally by the developer; the assistant did not execute them. Analyzer is not clean, but the supplied output shows no errors or warnings.

---

## 2026-10-26 — Flutter analyzer baseline (DEVELOPER-REPORTED; INFO FINDINGS)

- **Command:** `flutter analyze` from `desktop/`.
- **Developer-provided result:** analyzer completed in 0.7 seconds and reported **115 info-level issues**. The shown diagnostics are lint/style findings, including string interpolation composition, unnecessary interpolation braces, conditional assignment, and unnecessary string escapes.
- The supplied output shows no errors or warnings; however, analysis is **not clean** because 115 informational diagnostics remain.
- No analyzer findings were fixed as part of this validation-record update. These diagnostics are not evidence of test failures; `flutter test` was separately reported as passing 414/414 tests.
- **Evidence boundary:** output supplied by the developer; the assistant did not independently run Flutter.

---

## 2026-10-26 — macOS 15 deployment target validation (DEVELOPER-REPORTED PASS)

- **Build-setting verification:** From `desktop/`, `xcodebuild -showBuildSettings -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS' | grep MACOSX_DEPLOYMENT_TARGET` reported `MACOSX_DEPLOYMENT_TARGET = 15.0`.
- Xcode also reported `RECOMMENDED_MACOSX_DEPLOYMENT_TARGET = 14.0`; this is a recommendation, not the configured deployment target. The destination warning reflects multiple matching architecture destinations (`arm64` and `x86_64`).
- **Native tests:** The developer reports `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'` completed with `** TEST SUCCEEDED **`, without the previous temporary `MACOSX_DEPLOYMENT_TARGET=12.0` override.
- **Flutter tests:** Developer-provided output reports `flutter test` passed **414/414 tests**.
- **Evidence boundary:** These are developer-supplied local terminal results; the assistant did not independently run Xcode or Flutter. Flutter analyzer output and inspection of the built app's `LSMinimumSystemVersion` were not included in this evidence.
- **Status:** macOS deployment target setting and the reported Xcode/Flutter test runs PASS. This does not establish clean-machine release validation or unblock Native Inference runtime acquisition, which remains fail-closed pending reviewed production trust inputs.

---

## 2026-10-26 — macOS config parser boundary tests (DEVELOPER-REPORTED PASS)

- **Command:** `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS' MACOSX_DEPLOYMENT_TARGET=12.0` (run from `desktop/`).
- **Result:** Xcode output reports `** TEST SUCCEEDED **`; **12/12 RunnerTests passed**.
- New cases `testNonObjectJsonRootsFailClosed` and `testResourceAtMaximumAllowedSizeIsRead` passed. Existing missing/malformed/empty, invalid UTF-8, symlink, directory, and oversized-resource tests also passed.
- The first run failed before tests because project deployment target 10.15 is below this installed Xcode's supported minimum of 12.0. The successful run supplied `MACOSX_DEPLOYMENT_TARGET=12.0` as a per-command override; permanent project settings have not been changed.
- **Evidence boundary:** output supplied by the developer; the assistant did not independently execute Xcode. Separate developer-supplied Flutter output reported **414/414 tests passed**.
- **Working tree note:** developer reports uncommitted changes to `desktop/analysis_options.yaml` and `desktop/macos/Flutter/GeneratedPluginRegistrant.swift`; this validation record does not include or commit those generated/local changes.

---

## 2026-10-26 — Focused runtime and native inference validation (DEVELOPER-REPORTED PASS)

- **Developer-provided macOS output:** `python -m unittest tests.test_runtime_packages tests.test_runtime_catalog_check_api tests.test_native_inference_api -v` passed **64/64 tests** in 1.005s; unittest reported `OK`.
- Coverage includes target/manifest validation, empty and missing catalog config fail-closed behavior, native inference API, artifact transport protections, and runtime install/security gates.
- **Developer-reported checks:** `python -m compileall -q .` and `git diff --check` completed without reported errors.
- No claim is made about production catalog access, runtime installation, or end-to-end inference.

---

## 2026-10-26 — Empty bundled runtime config regression (DEVELOPER-REPORTED PASS)

- **Developer-provided macOS output:** `python -m unittest tests.test_runtime_catalog_check_api -v` passed **8/8 tests** in 0.180s; unittest reported `OK`, including `test_check_fails_closed_when_bundled_config_is_empty`.
- **Developer-reported checks:** `python -m compileall -q api/native_inference.py tests/test_runtime_catalog_check_api.py` and `git diff --check` completed without reported errors.
- Scope: focused API/config fail-closed regression only. No claim is made about production catalog access, runtime installation, or native inference end-to-end.

---

## 2026-10-26 — Empty bundled runtime config regression (VALIDATION PENDING)

- Added `backend/tests/test_runtime_catalog_check_api.py::RuntimeCatalogCheckEndpointTests.test_check_fails_closed_when_bundled_config_is_empty`.
- The test sets `MYAGENT_RUNTIME_ACQUISITION_CONFIG` to the current bundled value `{}` and a valid temporary `MYAGENT_APP_STATE_ROOT`; expected behavior is HTTP 503 with `RUNTIME_CATALOG_CONFIGURATION_INVALID`.
- The request must fail during configuration validation, before manifest retrieval. This protects the fail-closed boundary without fabricating endpoint, allowlist, or trust-root values.
- Local validation is pending. The assistant did not execute this test; no PASS is claimed.

---

## 2026-10-26 — Startup reconciliation for all terminal Task states (DEVELOPER-REPORTED PASS)

- **Developer-supplied local output:** `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` passed **12/12 tests** in 0.744s; unittest reported `OK`.
- The passing suite includes `test_startup_reconciles_completed_task_without_client_polling` and the real Backend subprocess startup/recovery regression.
- `python -m compileall -q api/task.py main.py tests/test_conversation_terminal_persistence.py tests/test_api_task_recovery.py` and `git diff --check` returned to the shell without reported errors.
- **Evidence boundary:** this is developer-reported local validation; the assistant did not execute the commands. It validates this focused regression batch only, not full Project/Task lifecycle acceptance.
- **Status:** terminal transcript startup reconciliation regression PASS. Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E.

---
---

## 2026-10-26 — Startup transcript reconciliation regression validation (DEVELOPER-REPORTED PASS)

- **Environment/evidence:** developer-supplied macOS terminal output from the local backend virtual environment; Python 3.14.6 appears in the environment used earlier in this work. The assistant did not execute these commands.
- **Command:** `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` — **11/11 tests passed** in 0.744s; unittest reported `OK`.
- **Compile:** `python -m compileall -q api/task.py main.py tests/test_conversation_terminal_persistence.py` — returned to the shell without reported errors.
- **Diff check:** `git diff --check c4f327be44c3d62b5fce5daee0547d4f404a6e04..HEAD` — returned to the shell without reported errors.
- **Coverage:** real Backend subprocess startup recovery and terminal transcript persistence/idempotency, plus recovered Task terminal-state and cancellation behavior.
- **Evidence boundary:** this is developer-reported local validation of the startup transcript reconciliation batch, not full Project/Task lifecycle acceptance.
- **Status:** this regression batch is locally validated. Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E.

---## 2026-10-26 — Project/Task admission and lifecycle regression suite (DEVELOPER-REPORTED PASS)

- **Environment:** Developer's local macOS backend virtual environment; terminal output supplied in the conversation. Python runtime shown in traceback: 3.14.6.
- **Focused command:** `python -m unittest tests.test_project_creation_admission -v` — **7/7 tests passed**. Includes corrupt projection repair from durable Control Plane state and symlink rejection without modifying the symlink target.
- **Six-module regression command:** `python -m unittest tests.test_provider_api_admission tests.test_project_creation_admission tests.test_project_api tests.test_api_task_request_identity tests.test_api_task_recovery tests.test_conversation_terminal_persistence -v` — **34/34 tests passed** in 0.832s; unittest reported `OK`. The output includes expected injected-error logging/tracebacks from fail-closed and corrupt-record tests; all corresponding tests reported `ok`.
- **Compile command:** `python -m compileall -q agent/workspace.py agent/project/project_control_plane_materializer.py agent/project/project_creation_admission.py tests/test_project_creation_admission.py` — returned to the shell without reported errors.
- **Diff check:** `git diff --check` — returned to the shell without reported errors.
- **Evidence boundary:** All results above are developer-supplied local output; the assistant did not independently execute these commands. Focused backend regression validation is PASS. This does not establish full Project/Task lifecycle acceptance or Native Inference production readiness.
- **Source revision under test:** `cd58bf58263e818f70d7ecf5b01045200d9d7058` (symlink regression; associated atomic repair implementation is already committed on `main`).
- **Status:** Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E.

---
## 2026-10-26 — Cross-endpoint terminal transcript idempotency regression (VALIDATION PENDING)

- Extended backend/tests/test_conversation_terminal_persistence.py::test_restart_recovery_persists_terminal_conversation_turn_idempotently to call the Task status endpoint twice and then retry cancellation against the same recovered terminal Task.
- It uses the real temporary ConversationStore and asserts terminal cancellation remains rejected while the transcript has only one correlated assistant message.
- Test commit: ae2f8ad47c922c50e2dd0cd5abfd41c2c7af9890.
- Required local validation from backend/: python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v; python -m compileall -q agent/core/request_state.py agent/storage/request_store.py agent/storage/conversation_store.py api/task.py tests/test_conversation_terminal_persistence.py tests/test_api_task_recovery.py; git diff --check.
- The assistant did not execute local tests. Status: NEEDS-LOCAL-VALIDATION; and Task/conversation lifecycle acceptance remains OPEN.

---

## 2026-10-26 — Terminal Task cancel transcript reconciliation (DEVELOPER-REPORTED PASS)

- Source change: the already-terminal branch of `POST /api/v1/task/{request_id}/cancel` now invokes the existing idempotent transcript persistence helper without calling `runner.cancel` again.
- Regression: `backend/tests/test_api_task_recovery.py::test_recovered_failed_task_cannot_be_cancelled_again` now also asserts that terminal transcript reconciliation is requested.
- **Developer-reported local validation:** from `backend/`, `python -m unittest tests.test_api_task_recovery tests.test_conversation_terminal_persistence -v` passed **11/11 tests** in 0.725s, `OK`. The output includes the terminal-cancel regression and real FastAPI subprocess restart recovery test. `python -m compileall -q api/task.py tests/test_api_task_recovery.py tests/test_conversation_terminal_persistence.py` and `git diff --check` both returned without errors.
- Evidence is the developer-provided terminal output; the assistant did not execute these commands independently.
- **Status:** focused tests PASS; compile PASS (no errors reported); diff check PASS (no errors reported). and lifecycle acceptance remains OPEN.
- Commits: implementation `b8bdd781e7ef8c6e84136337bcfa6a047154bd09`; test `c52b0e1f2ef64b64a8d872ee9e255045ad18f7b9`.

---

## 2026-10-26 — Full backend subprocess restart regression locally validated (developer-reported PASS)

- Developer ran from `backend/`: `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` — **11 tests passed** in 0.737s, `OK`.
- The passing output includes `test_backend_restart_recovers_task_and_transcript_in_subprocess`, which starts a fresh OS process, imports the real FastAPI app, and checks startup recovery, Task terminal status, and correlated transcript persistence.
- Developer then ran `python -m compileall -q agent/core/request_state.py agent/storage/request_store.py agent/storage/conversation_store.py api/task.py tests/test_conversation_terminal_persistence.py tests/test_api_task_recovery.py` and `git diff --check`; both returned to the shell without errors.
- Evidence is developer-supplied terminal output; the assistant did not execute these commands independently.
- **Validation:** focused tests PASS; compile PASS (no errors reported); diff check PASS (no errors reported). Task/conversation lifecycle acceptance remains OPEN.
- Test commit: `68626c8e0f1be987433d5881afcb69e40feb5e0c`.

---

## 2026-10-26 — Full backend subprocess restart regression added (VALIDATION PENDING)

- Added `test_backend_restart_recovers_task_and_transcript_in_subprocess` to `backend/tests/test_conversation_terminal_persistence.py`.
- The test seeds a queued request and pending user transcript in one Python process, then imports the actual `main.app` in a separate process. Import-time `AgentContainer` startup recovery should mark the request failed; the Task status endpoint should then persist the terminal assistant transcript.
- This exercises a real OS process boundary and the application startup path. It is not yet validated locally; startup/import side effects and test runtime must be confirmed by running it.
- Required from `backend/`: `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v`; the documented `compileall` command; `git diff --check`.
- **Status:** implementation committed; validation pending developer-local execution. Task/conversation lifecycle acceptance remains OPEN.
- Commit: `68626c8e0f1be987433d5881afcb69e40feb5e0c`.

---

## 2026-10-26 — Durable Task restart/transcript regression: local validation passed (DEVELOPER-REPORTED PASS)

- Developer ran from `backend/`: `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` — **9 tests passed**, 0.019s, `OK`.
- Developer reports `python -m compileall -q agent/core/request_state.py agent/storage/request_store.py agent/storage/conversation_store.py api/task.py tests/test_conversation_terminal_persistence.py tests/test_api_task_recovery.py` and `git diff --check` completed with no reported errors.
- Evidence was supplied in the conversation by the developer; it was not executed independently by the assistant.
- Test commit: `2c2d7dc9f7c86241bc301215e40a60ff819964b8`. Regression simulates a relaunch by reconstructing managers over durable temporary stores; it does not yet test killing and relaunching an actual OS process.
- Focused validation is PASS based on developer-provided evidence. full Task/conversation lifecycle acceptance remains OPEN pending broader restart/relaunch coverage.

---

## 2026-10-26 — Durable Task restart recovery / conversation transcript regression (VALIDATION PENDING)

- Added `test_restart_recovery_persists_terminal_conversation_turn_idempotently` in `backend/tests/test_conversation_terminal_persistence.py`, commit `2c2d7dc9f7c86241bc301215e40a60ff819964b8`.
- The test uses temporary durable RequestStore and ConversationStore directories, reconstructs RequestStateManager as a relaunch would, recovers a queued request to terminal `failed`, then calls the Task status API twice and asserts exactly one correlated assistant transcript message and a failed user-message status.
- This is a same-process reconstruction/integration test across durable stores, **not** a real OS subprocess kill/relaunch test. No production behavior changed.
- **Validation:** Not run by the assistant; local execution is required. From `backend/`, run `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v`, then `python -m compileall -q agent/core/request_state.py agent/storage/request_store.py agent/storage/conversation_store.py api/task.py tests/test_conversation_terminal_persistence.py tests/test_api_task_recovery.py` and `git diff --check`.
- Task/conversation lifecycle acceptance remains OPEN until local evidence and true process-relaunch coverage are assessed.

---

## 2026-10-26 — Local Project/Task admission validation (DEVELOPER-REPORTED PASS)

- **Environment:** Developer's local macOS backend/.venv; output pasted in conversation.
- **Command:** `python -m unittest tests.test_project_creation_admission -v`
- **Result:** **PASS — 5 tests, 0.024s, OK.** Includes test_existing_control_plane_projection_failure_preserves_state_and_reconciles and the new-admission compensation regression.
- **Command:** `python -m unittest tests.test_provider_api_admission tests.test_project_creation_admission tests.test_project_api tests.test_api_task_request_identity tests.test_api_task_recovery tests.test_conversation_terminal_persistence -v`
- **Result:** **PASS — 29 tests, 0.118s, OK.** Expected injected-error log/traceback output appeared in fail-closed and corrupt-record tests; all corresponding tests reported `ok`.
- **Commands:** `python -m compileall -q api/providers.py api/project.py api/task.py agent/project/project_creation_admission.py agent/project/project_control_plane_materializer.py tests/test_project_creation_admission.py` and `git diff --check`
- **Result:** Both commands returned to the shell without reported errors (developer-provided output).
- **Evidence boundary:** These are developer-reported local results, not tests executed by the assistant. They validate the focused suite only; they do not prove process restart/relaunch recovery or clean-machine end-to-end lifecycle acceptance.
- **Status:** Focused Project/Task regression validation PASS (developer-reported). Overall Project/Task lifecycle acceptance remains OPEN; .
- **Source commit under test:** `3bc5b498a30f2bf1184de1fa56dc14f625307be4`

---
## 2026-10-26 — Existing-plan projection retry/reconciliation regression (VALIDATION PENDING)

- Added `backend/tests/test_project_creation_admission.py::test_existing_control_plane_projection_failure_preserves_state_and_reconciles` in commit `3bc5b498a30f2bf1184de1fa56dc14f625307be4`.
- The test deletes `project-plan.json` after a successful admission, injects a workspace projection failure on retry, asserts the existing Control Plane plan and workspace remain, calls the existing `reconcile_workspace_files` method to restore the projection, and verifies a subsequent admission retry is idempotent.
- **Prior local evidence (developer-reported):** `python -m unittest tests.test_project_creation_admission -v` passed 4 tests before this new test was added. That result does not validate this new test.
- **Required local validation from `backend/`:**
  `python -m unittest tests.test_project_creation_admission -v`
  `python -m unittest tests.test_provider_api_admission tests.test_project_creation_admission tests.test_project_api tests.test_api_task_request_identity tests.test_api_task_recovery tests.test_conversation_terminal_persistence -v`
  `python -m compileall -q api/providers.py api/project.py api/task.py agent/project/project_creation_admission.py agent/project/project_control_plane_materializer.py tests/test_project_creation_admission.py`
  `git diff --check`
- **Assistant execution:** No local repository checkout is available in this session; these commands were not run by the assistant.
- **Status:** NEEDS-LOCAL-VALIDATION. Project/Task lifecycle acceptance remains OPEN; .

---

## 2026-10-26 — Admission compensation regression added (VALIDATION PENDING)

- Added `backend/tests/test_project_creation_admission.py::test_workspace_projection_failure_after_control_plane_persist_compensates_new_admission`.
- The regression injects a workspace projection error after the materializer's Control Plane persistence call and asserts admission removes the newly created project state and workspace.
- Commit: `d779670abb9dab64f6317ac504f3ce20b3835ed0`.
- **Validation:** The new test has not been run locally by the assistant. The developer's prior 27-test result predates this test and does not validate it. Run from `backend/`: `python -m unittest tests.test_project_creation_admission -v`, then rerun the previously shared focused suite, `python -m compileall -q agent/project/project_creation_admission.py agent/project/project_control_plane_materializer.py tests/test_project_creation_admission.py`, and `git diff --check`.
- **Status:** Regression coverage added; acceptance remains NEEDS-LOCAL-VALIDATION. No production behavior was changed.

---

## 2026-10-26 — Project/Task admission source audit (NO LOCAL TESTS RUN)

**Baseline:** `main` HEAD before this documentation batch: `b975694bc095a5e9c730ae4cb2b67f9d3eddfeb5`.

**Inspected:** `backend/api/providers.py::send_prompt`, `backend/api/task.py`, `backend/api/project.py`, `backend/agent/project/project_creation_admission.py`, `backend/agent/project/project_control_plane_materializer.py`, and direct admission/API test modules.

**Source observations:** Validated project plans use the dedicated admission boundary; a successful response stops at `planning_review_required` with `execution_queued: false`. Materialization writes the canonical control-plane plan and workspace projection, while admission has a compensation path for newly admitted state. Task status reads/cancel requests may persist terminal conversation turns.

**Commands / result:** No local command executed. GitHub source inspection only. Tests are not PASS. Focused local validation still required, at minimum:
```bash
python -m unittest tests.test_provider_api_admission tests.test_project_creation_admission tests.test_project_api tests.test_api_task_request_identity tests.test_api_task_recovery tests.test_conversation_terminal_persistence -v
python -m compileall -q api/providers.py api/project.py api/task.py agent/project/project_creation_admission.py agent/project/project_control_plane_materializer.py
git diff --check
```

**Open risks:** Control-plane JSON persistence and workspace plan-file projection may fail at different points; local failure/retry tests and process restart evidence are needed to establish reconciliation and lifecycle guarantees. Full Project/Task acceptance remains OPEN; .

---

## 2026-10-26 — Provider credential error-chain suppression (VALIDATION PENDING)

**Code commits:** `8f67c043873e9aeeed9cc961a937860f0b4bcee7` (implementation), `b20821949b24f037387a9238d2769078b9b455ff` and `61665bfadb0992943d86f9b59e8123403fe87c08` (regression tests).

**Changes:** Lookup and cleanup failures suppress SecretStore exception chaining with `from None`. Tests assert generic public errors and that `__cause__` is `None` and `__suppress_context__` is true for both failure paths.

**Validation:** No local test or compile command was executed by the assistant. Required from `backend/`: `python -m unittest tests.test_provider_credential_resolver tests.test_provider_secrets -v`, then `python -m compileall -q agent/providers tests/test_provider_credential_resolver.py` and `git diff --check`. Record actual output before marking PASS.

**Limit:** Narrow traceback hardening only; application-wide log redaction is not proven. Status remains VALIDATION PENDING.

---

## 2026-10-25 — Expired manifest signing test fixture correction (RETEST REQUIRED)

The developer reran the focused suite after the source-revision fixture fix. Reported result: 12/13 passed; `test_rejects_expired_payload` still failed because the test set `expires_at` one second before `now`, while `issued_at` remained equal to `now`. That creates an invalid validity interval (`expires_at <= issued_at`), so the verifier correctly returned `invalid_manifest_validity_window` before the expiry check. The separate signature/contract/fetcher suite again passed **48 tests**.

Corrected only the test fixture helper to accept `issued_delta`; the expired-manifest case now uses an issued time two seconds before `now` and an expiry one second before `now`. This creates a well-formed but expired validity interval and exercises the intended `manifest_expired` branch. Commit: `06ad93c98dd1f23548b74f3a07e6aefb3dff186c`. No production verification logic was changed. The focused suite must be rerun; no post-fix PASS is claimed.

Rerun from `backend/`:
```bash
python -m unittest tests.test_audit_llama_cpp_build tests.test_inspect_runtime_artifact tests.test_prepare_runtime_manifest_v2 tests.test_sign_runtime_manifest_v2 -v
python -m unittest tests.test_runtime_manifest_signatures tests.test_runtime_manifest_contract tests.test_runtime_manifest_fetcher -v
python -m compileall -q scripts/audit_llama_cpp_build.py scripts/inspect_runtime_artifact.py scripts/prepare_runtime_manifest_v2.py scripts/sign_runtime_manifest_v2.py tests/test_audit_llama_cpp_build.py tests/test_inspect_runtime_artifact.py tests/test_prepare_runtime_manifest_v2.py tests/test_sign_runtime_manifest_v2.py
git diff --check
```

---

## 2026-10-25 — Runtime manifest signing fixture correction (RETEST REQUIRED)

Developer-provided local output from `backend/` reports the first focused command ran 13 tests: 11 passed, with one failure and one error in `tests.test_sign_runtime_manifest_v2`. Both failures originated from the test payload's 16-character `source_revision`, which violates the contract's immutable Git object ID shape (40 or 64 lowercase hexadecimal characters) before expiry/signature behavior is reached. The separate runtime signature/contract/fetcher command passed **48 tests**. The developer also issued the listed `compileall` and `git diff --check` commands without error output in the pasted session.

Fixed the signing test fixture to use a 40-character lowercase hexadecimal revision-shaped value; commit: `4d65c9212764ce83eb31285bc666daa931e0e764`. This is a test-fixture correction, not a production source revision or provenance claim. The focused signing/tool suite has **not yet been rerun after the fix**; no post-fix PASS is claimed. Rerun:
```bash
python -m unittest tests.test_audit_llama_cpp_build tests.test_inspect_runtime_artifact tests.test_prepare_runtime_manifest_v2 tests.test_sign_runtime_manifest_v2 -v
python -m unittest tests.test_runtime_manifest_signatures tests.test_runtime_manifest_contract tests.test_runtime_manifest_fetcher -v
python -m compileall -q scripts/audit_llama_cpp_build.py scripts/inspect_runtime_artifact.py scripts/prepare_runtime_manifest_v2.py scripts/sign_runtime_manifest_v2.py tests/test_audit_llama_cpp_build.py tests/test_inspect_runtime_artifact.py tests/test_prepare_runtime_manifest_v2.py tests/test_sign_runtime_manifest_v2.py
git diff --check
```

---

## 2026-10-25 — Developer-provided full backend test log (FAIL; not independently reproduced)

The developer-provided `log.txt` records a macOS run from `backend/` with this summary:

- Command initially attempted: `python -m unittest discover -s tests -v`; the recorded interpreter emitted `unrecognized arguments: -s tests`.
- The subsequent test output reports **1,947 tests run, 3 failures, 1 import error, and 6 skipped**.
- `test_native_inference_api` failed to import because a nested `unittest.main()` was invoked while the test module was being imported.
- `test_profiler_reports_memory_and_optional_storage_without_guessing_accelerator` failed because the local host reported `Apple M4` rather than `None`.
- `test_digest_mismatch_does_not_activate` received `runtime_package_size_mismatch` before the expected `runtime_package_digest_mismatch`.
- `test_reports_gpu_identity_and_explicit_vram_only` expected subprocess timeout 8 but observed 1.5.

This is user-supplied terminal evidence, not independently executed by the assistant, and it predates the newly added llama.cpp audit tests. It is **FAIL**, not a passing full-suite validation. Fix the nested test entrypoint/import side effect, make hardware-dependent tests deterministic, and align the digest-mismatch fixture with the implementation's validation order before rerunning the affected tests and suite.

---

## 2026-10-25 — llama.cpp pinned source/build audit tool (VALIDATION PENDING)

Implementation commits:
- `83f40eb082ecef8a2f22f48758a39e632aba2d65` — add source/artifact audit report CLI.
- `20879072ca83a0d56f0fac25397765a1c8c64675` — correct official-origin URL matching and remove an unused import.
- `9b163729258bcba54a0e2ecdb45447644065dc8d` — add focused audit tests.

Tests were not run by the assistant; the GitHub connector can commit source but does not provide the repository's local Python environment. Run from `backend/`:
```bash
python -m unittest tests.test_audit_llama_cpp_build tests.test_inspect_runtime_artifact tests.test_prepare_runtime_manifest_v2 tests.test_sign_runtime_manifest_v2 -v
python -m unittest tests.test_runtime_manifest_signatures tests.test_runtime_manifest_contract tests.test_runtime_manifest_fetcher -v
python -m compileall -q scripts/audit_llama_cpp_build.py scripts/inspect_runtime_artifact.py scripts/prepare_runtime_manifest_v2.py scripts/sign_runtime_manifest_v2.py tests/test_audit_llama_cpp_build.py tests/test_inspect_runtime_artifact.py tests/test_prepare_runtime_manifest_v2.py tests/test_sign_runtime_manifest_v2.py
git diff --check
```

The audit requires an exact Git object ID, official upstream origin, clean checkout, and locally available archive. It measures archive metadata but explicitly leaves source-to-artifact linkage, upstream provenance, toolchain reproducibility, signing trust, and runtime activation unverified. The production acquisition config remains empty/fail-closed; no real artifact or trust root was invented.

---

## 2026-10-25 — Runtime manifest signing CLI (VALIDATION PENDING)

Commits:
- `7b584f68d995100a274b7bfb17050830a7831a2e` — add Ed25519 v2 manifest signing CLI.
- `cc1906a36643c8b5ad1475de4e9b0632c4461af9` — add focused signing tests.

The CLI validates v2 package metadata against the supplied artifact host allowlist, signs exact payload bytes using a supplied Ed25519 private key, verifies its own signature/freshness against the derived public key, and emits the transport envelope expected by the existing fetcher. It rejects non-Ed25519 keys and insecure POSIX key-file permissions, and writes output atomically with restrictive permissions.

**Tests not run by the assistant.** From `backend/`, run:
```bash
python -m unittest tests.test_sign_runtime_manifest_v2 -v
python -m unittest tests.test_runtime_manifest_signatures tests.test_runtime_manifest_contract tests.test_runtime_manifest_fetcher -v
python -m compileall -q scripts/sign_runtime_manifest_v2.py tests/test_sign_runtime_manifest_v2.py
git diff --check
```

This tool does not provision the production public key, endpoint, allowed hosts, or verified llama.cpp artifacts. Runtime acquisition remains disabled.

---

## 2026-10-25 — Debug/package runtime trust-config parity (VALIDATION PENDING)

Implementation commit: `11c3eda30005aaf17468ba27e6c14632ef7b2d99`.

The macOS debug backend now reads the bounded bundle resource `runtime-acquisition-config.json` and sets `MYAGENT_RUNTIME_ACQUISITION_CONFIG` only when the resource passes the existing resource checks. It does not inherit this variable from the developer environment. The bundled file remains `{}`, so the feature stays fail-closed.

**Validation not run by the assistant.** Run on macOS:
```bash
cd desktop/macos
xcodebuild test -project Runner.xcodeproj -scheme Runner
cd ../..
cd backend
python -m unittest tests.test_runtime_catalog_check_api -v
```
This is an integration-parity fix only; it does not validate production trust inputs, runtime download/activation, or actual GGUF generation.

---

## 2026-10-25 — Native inference startup/storage recommendation integration (VALIDATION PENDING)

Source changes committed directly to `main`:
- Device status now includes available storage on the app-managed volume when measurable.
- Startup status refresh triggers device-aware Hugging Face model recommendations and local Ollama discovery; Ollama inventory refreshes after a successful model pull.
- Recommendation ranking now marks a model as fitting only when advisory RAM and estimated storage requirements both fit (storage is treated as unknown, not guessed, if it cannot be measured).
- Added backend regression tests for insufficient/invalid storage and API propagation of available storage, plus Desktop service tests for local Ollama discovery and consent-gated model pull.

**No validation pass is claimed.** Run locally from `backend/`:
```bash
python -m unittest tests.test_model_catalog -v
python -m unittest tests.test_native_inference_api -v
python -m compileall -q api agent/inference tests
git diff --check
```
Run locally from `desktop/`:
```bash
flutter test test/native_inference_service_test.dart
flutter test
flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
git diff --check
```
Real clean-machine runtime installation and model inference remain unverified. The bundled runtime acquisition config is still empty and fail-closed; Ollama model pull still requires a running local Ollama service.

---

## 2026-10-25 — Ollama model pull API/UI slice (VALIDATION PENDING)

- Added `backend/agent/inference/ollama_model_pull.py`, an explicit-consent model pull adapter using the already-running loopback Ollama service.
- Added `POST /api/v1/native-inference/ollama/pull`, Desktop service integration, a Native Inference screen action, and focused backend unit tests.
- Validation commands still required locally: `python -m unittest tests.test_ollama_model_pull -v`, relevant native-inference API tests, `flutter test` for Native Inference service/screen coverage, targeted `flutter analyze`, and `git diff --check`.
- No tests were executed by the assistant. The new path downloads Ollama models only if an Ollama daemon is already running; installing Ollama/llama.cpp and clean-machine end-to-end inference remain unresolved. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Desktop focused tests and analyzer pass after style cleanup (USER-REPORTED PASS; E2E OPEN)

**Developer-reported local evidence from `desktop/`:**
- `flutter test test/native_inference_service_test.dart` — all 29 tests passed after the string-interpolation cleanup.
- `flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart` — `No issues found!`.
- `git diff --check` — no error output was reported.

The style cleanup was committed in `f748aca36696f8a6e32bd65addbad31ea7e46f4a` and `891b8676f6402feb5ba691628d0bdef1841c2eef`. This evidence was supplied by the developer; the assistant did not execute these commands independently.

**Scope limits / next validation:** This focused Flutter service test does not prove full Flutter-suite coverage, backend/Desktop end-to-end runtime installation, trusted release acquisition configuration, clean-machine runtime-to-generation behavior, or Phase 25.7 acceptance. Next run the focused backend operation/API suites and compile checks, then proceed to packaged app restart and clean-machine E2E only with approved trust inputs. Runtime acquisition remains fail-closed and Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED**.

---

## 2026-10-25 — Desktop service compile failure reported; source repaired (RETEST REQUIRED)

Developer-provided macOS output reported that `flutter test test/native_inference_service_test.dart` failed to compile and the targeted `flutter analyze` reported 107 issues. The primary syntax failure was an unterminated SHA-256 regular-expression literal at the top of `desktop/lib/services/native_inference_service.dart`; the file also contained a stray class terminator and duplicated method block, which caused cascading missing-member diagnostics.

Repair commit: `9424e3136256189d3dbd529bc73c62049f7f0c17` ([commit](https://github.com/MiladShzDev/workflow/commit/9424e3136256189d3dbd529bc73c62049f7f0c17)) restores the regex declaration and retains one service class/method set, with runtime-operation recovery methods placed inside the class.

**No post-fix Flutter PASS is claimed.** Rerun from `desktop/`:

```bash
flutter test test/native_inference_service_test.dart
flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
```

The developer also reported backend results in the same message: `tests.test_runtime_install_operations` — 10 passed; `tests.test_native_inference_api` — 35 passed; `compileall` and `git diff --check` completed without reported errors. These are user-provided results, not independently executed here. Runtime acquisition remains fail-closed and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Cross-worker runtime cancellation (VALIDATION PENDING)

Implementation commit: `d32b89853288d6a40eee3f1b7f8df60b2ea2f884`  
Regression-test commit: `713b0f92cd2c8500da1ff58c204eae4fc52d9339`

Added a persisted cancellation-signal adapter and a regression test with two manager instances sharing one SQLite operation database. The active runner checks the persisted cancellation intent through its existing cooperative `is_set()` checkpoints.

**Not executed by the assistant. No PASS is claimed.** Run from `backend/`:

```bash
python -m unittest tests.test_runtime_install_operations -v
python -m unittest tests.test_native_inference_api -v
python -m compileall -q api agent/inference tests
git diff --check
```

This change does not establish crash recovery or clean-machine inference E2E. The acquisition config remains intentionally empty and fail-closed.

---

## 2026-10-25 — Runtime operation persistence revalidated (USER-REPORTED PASS; E2E OPEN)

Developer-provided local macOS output reports:
- `python -m unittest tests.test_runtime_install_operations -v` — 8 tests passed.
- `python -m unittest tests.test_native_inference_api -v` — 35 tests passed.
- `python -m compileall -q api agent/inference tests` and `git diff --check` were run in the same command sequence; no error output was included.

This is user-reported evidence; the assistant did not execute these commands independently. The focused regression suites pass according to the report. Full backend-suite validation, Desktop/backend integration and clean-machine runtime-download-to-real-generation E2E remain open. The bundled `runtime-acquisition-config.json` remains intentionally empty (`{}`), so runtime acquisition must remain fail-closed and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime operation persistence revalidated (USER-REPORTED PASS; E2E OPEN)

Developer-provided local macOS output reports:
- `python -m unittest tests.test_runtime_install_operations -v` — 8 tests passed.
- `python -m unittest tests.test_native_inference_api -v` — 35 tests passed.
- `python -m compileall -q api agent/inference tests` and `git diff --check` were run in the same command sequence; no error output was included.

This is user-reported evidence; the assistant did not execute these commands independently. The focused regression suites pass according to the report. Full backend-suite validation, Desktop/backend integration and clean-machine runtime-download-to-real-generation E2E remain open. The bundled `runtime-acquisition-config.json` remains intentionally empty (`{}`), so runtime acquisition must remain fail-closed and Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-25 — Durable runtime-install operation persistence (VALIDATION PENDING)

Developer-provided macOS backend output reports:
- `tests.test_runtime_install_operations`: 6 tests passed and 2 errored because `_connect()` rejected the temporary state directory when `parent.resolve()` differed from its lexical path. On macOS, this can happen because an ancestor such as `/var` is a symlink.
- `tests.test_native_inference_api`: 35 tests passed.
- `compileall` and `git diff --check` were included in the submitted command sequence, but no distinct output was provided for them.

Fix committed as `4b0124c0b12f01328ff6aa8332d9f7051ead9d17`: retain checks against a symlink at the configured state directory itself and require the parent to resolve, but do not reject valid paths solely because an ancestor is canonicalized. The two persistence tests and the complete backend validation sequence must be rerun after this fix. These are user-reported results; no backend test was independently executed here. Runtime acquisition remains fail-closed.

## 2026-10-25 — Desktop analyzer cleanup revalidated (USER-REPORTED PASS)

Developer-provided macOS terminal output from `desktop/` reports the following post-cleanup validation:

- `flutter test test/native_inference_service_test.dart` — **27 tests passed** (`+27: All tests passed!`).
- `flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart` — **No issues found!** (ran in 0.8s).

This is user-reported local evidence; the assistant did not independently execute the commands. Scope is limited to the named service test file and three analyzed Dart files; it does not establish a full Flutter suite pass, backend restart recovery, or clean-machine end-to-end runtime installation. Runtime acquisition remains fail-closed, backend operation state remains process-local, and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Desktop analyzer-info cleanup (RE-VALIDATION PENDING)

Committed follow-up cleanup in `desktop/lib/screens/native_inference_screen.dart` and `desktop/lib/services/native_inference_service.dart`: replaced the 16 reported string-concatenation style patterns with interpolation and replaced deprecated `DropdownButtonFormField.value` with `initialValue`. The developer's previous run reported 27 passing tests, but that run predates this cleanup. The assistant has not run Flutter commands after the change; no post-change PASS is claimed.

Required from `desktop/`:

- `flutter test test/native_inference_service_test.dart`
- `flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart`

Runtime acquisition remains fail-closed, backend operation state is process-local, restart recovery and clean-machine end-to-end validation remain open, and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Desktop runtime operation consumer (USER-REPORTED PASS; analyzer INFO only)

Developer-provided macOS terminal output from `desktop/` reports:

- `flutter test test/native_inference_service_test.dart` — **27 tests passed** (`+27: All tests passed!`).
- `flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart` — completed in 0.8s with **17 info-level findings** and no reported errors or warnings. Sixteen findings are `prefer_interpolation_to_compose_strings`; one is `deprecated_member_use` for `DropdownButtonFormField.value` at `native_inference_screen.dart:650`, where the analyzer recommends `initialValue`.

This is user-reported local evidence; the assistant did not independently execute these commands. The test result is a PASS for the named service test file only, not the full Flutter suite or runtime install end-to-end flow. The analyzer findings remain cleanup items. Backend operation state is still process-local, restart recovery and clean-machine E2E remain unvalidated, `desktop/macos/Runner/runtime-acquisition-config.json` remains `{}`, runtime acquisition remains fail-closed, and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## CI status observed — 2026-10-25 (NOT VALIDATED)

GitHub Actions check-runs for commit `67ebe565fd0e36f765765fb426fe331eb7414352` reported `failure` for both `backend (3.12)` and `desktop`. The corresponding job records had `runner_id: 0`, empty `steps`, and no downloadable job log (the log endpoint returned `BlobNotFound`), so the available evidence does not show that either test suite actually started. Do not interpret this as a source-test failure or a pass; re-run CI when a runner is available and inspect its annotations/logs.

---

## 2026-10-25 — Desktop runtime install operation consumer (VALIDATION PENDING)

Added Flutter service methods for operation start/status/cancel, Native Inference UI polling/progress/cancel controls, and service tests covering the new API calls and malformed IDs. **Not executed by the assistant:** `flutter test test/native_inference_service_test.dart` and `flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart` from `desktop/`. A prior local checkout attempt was blocked by DNS resolution failure for `github.com`; no Flutter PASS is claimed. Process-restart recovery, app/navigation recovery, trusted release configuration and clean-machine E2E remain outstanding. Runtime acquisition stays fail-closed; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## Validation environment note — runtime operation batch

Attempted to obtain a fresh local checkout with `git clone --depth 1 --branch main https://github.com/MiladShzDev/workflow.git /tmp/myagent-workflow-validation`; the environment failed before checkout because DNS resolution for `github.com` was unavailable (`Could not resolve host: github.com`). Consequently the new unittest modules, compileall, and diff-check were not run here. This is an environment limitation, not a passing validation result.

---

## 2026-10-25 — Runtime install operation lifecycle (VALIDATION PENDING)

**Implementation:** Added `backend/agent/inference/runtime_install_operations.py`, operation endpoints in `backend/api/native_inference.py`, manager tests in `backend/tests/test_runtime_install_operations.py`, and API gate tests in `backend/tests/test_native_inference_api.py`.

**Validation:** Not executed by the assistant. Required from `backend/`:
```bash
python -m unittest tests.test_runtime_install_operations tests.test_native_inference_api -v
python -m compileall -q api agent/inference tests
git diff --check
```

The operation manager is process-scoped, not restart-durable. Desktop polling/cancellation integration, trusted release configuration, verified artifacts, cross-platform validation, and clean-machine end-to-end inference remain outstanding. Runtime acquisition stays fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime manifest/security and system-profiler regression batch (USER-REPORTED PASS)

**Environment:** Developer-reported local macOS run from `backend/`; the assistant did not independently execute these commands.

**Observed result:** `python -m unittest tests.test_runtime_manifest_fetcher tests.test_runtime_manifest_trust tests.test_runtime_manifest_signatures tests.test_runtime_catalog_check_api tests.test_runtime_manifest_v2_update tests.test_native_inference_foundation tests.test_system_profiler -v` — **82 tests passed in 0.395s** (`OK`). Coverage includes manifest fetching/schema limits, signature and replay protection, fail-closed catalog behavior, updater consent/cancellation/stream-size checks, managed runtime/model path safety, resource planning, and system-profiler behavior.

The developer also ran `python -m compileall -q api agent/inference tests` and `git diff --check`; the supplied terminal output shows no reported errors from either command.

**Scope limits:** This is user-reported local evidence, not independent execution. It does not establish Windows/Linux behavior, production release trust inputs, verified runtime artifacts, Desktop progress/cancellation integration, or clean-machine runtime + model end-to-end inference. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED**.

---

## 2026-10-25 — Live-socket redirect test (USER-REPORTED PASS)

Commit `20391d177d47fe982ec538ccbe7034962ef24926` adds `test_real_socket_redirect_is_not_followed` inside `RuntimeArtifactTransportTests`. Developer-provided macOS output reports `python -m unittest tests.test_native_inference_api -v` passed **31 tests** (`OK`), including the loopback HTTP redirect test. After commit `71b50caf3b5943ea7c4f8dca58a0f1f39b042c2e` explicitly closed the captured HTTP 302 exception, the developer reran the test and reports all 31 tests passed in 0.804s (`OK`) with no `ResourceWarning`. `python -m compileall -q api agent/inference tests` and `git diff --check` produced no reported errors. This is HTTP socket coverage, not HTTPS/TLS validation. Runtime acquisition remains fail-closed and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime artifact opener and redirect-handler tests (USER-REPORTED PASS)

Developer-provided macOS output reports `python -m unittest tests.test_native_inference_api -v` passed **30 tests in 0.218s** (`OK`). The output includes the new opener-failure cleanup and direct redirect-handler refusal tests, alongside timeout, changed-final-URL, mid-stream read failure, and Content-Length tests. `python -m compileall -q api agent/inference tests` and `git diff --check` produced no reported errors.

`git status --short` also showed many modified and untracked files under `backend/data/projects`, `backend/data/requests`, `backend/data/conversations`, plus desktop generated/configuration files. These are user-worktree changes and must not be blindly reverted, staged, or committed. The supplied output does not establish the cause or whether they are expected.

This is user-reported local evidence, not independently executed by the assistant. It does not prove socket-level HTTPS redirect behavior, Windows/Linux compatibility, desktop progress/cancellation integration, clean-machine runtime/model E2E, approved trust inputs, or verified release artifacts. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED**.

---

## 2026-10-25 — Runtime artifact opener and redirect-handler coverage (VALIDATION PENDING)

**Status:** CODE COMMITTED; TEST EXECUTION PENDING. No PASS is claimed.

**Scope:** Added focused unit coverage for an opener-level network failure removing an incomplete destination and for the configured redirect handler refusing a redirect. These tests complement the existing mocked timeout, changed-final-URL, and mid-stream read-failure cases. They do not establish real socket-level HTTPS redirect behavior.

**Commit:** `20cad6f45c8603c20b2c9118a8eaa7056c925016`.

**Required validation from `backend/`:**
```bash
python -m unittest tests.test_native_inference_api -v
python -m compileall -q api agent/inference tests
git diff --check
git status --short
```

Runtime acquisition remains fail-closed without approved trust inputs and verified artifacts. Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED**.

---

## 2026-10-25 — Native inference API transport tests (USER-REPORTED PASS)

Developer ran from `backend/`:
- `python -m unittest tests.test_native_inference_api -v` — **28 tests passed in 0.221s** (`OK`), including Content-Length parsing, read-timeout cleanup, redirect URL rejection, and mid-stream I/O cleanup.
- `python -m compileall -q api agent/inference tests` — no output or reported error.
- `git diff --check` — no output or reported error.

This is user-reported local macOS evidence, not independently executed by the assistant. It validates the current unit tests but not socket-level redirects, Windows/Linux, Desktop progress/cancellation, clean-machine runtime/model E2E, or production trust configuration. Runtime acquisition remains fail-closed pending approved trust inputs and verified release artifacts. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime artifact transport failure handling (VALIDATION PENDING)

**Code:** `backend/api/native_inference.py`; **tests:** `backend/tests/test_native_inference_api.py`.

Factored the runtime artifact HTTP stream into a module-level helper so failure paths can be tested directly. Added cleanup of an incomplete destination when response reading, validation, or checkpointing fails. Added focused regressions for read timeout, redirected response URL, and mid-stream I/O failure. The redirect test supplies a mocked response with a changed final URL; it does not exercise a real HTTP redirect handler on a socket.

**Validation:** Not run by the assistant. From `backend/`, run `python -m unittest tests.test_native_inference_api -v`, `python -m compileall -q api agent/inference tests`, and `git diff --check`. Do not claim PASS until actual local output is reviewed. Runtime acquisition remains fail-closed pending approved trust inputs and verified artifacts; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Native inference API tests after HTTP header hardening (USER-REPORTED PASS)

**Commands:** From `backend/`, the developer ran `python -m unittest tests.test_native_inference_api -v` and `python -m compileall -q api agent/inference tests`.

**Observed output supplied by developer:** All 25 API tests passed in 0.213s, including four new runtime Content-Length validation tests (missing, malformed, mismatched, exact). The compile check emitted no output and the user reported no error.

**Scope:** User-reported local macOS evidence, not independently executed by the assistant. This validates unit-level header parsing, not live HTTP read timeout, redirect handling, partial-download cleanup, Windows/Linux, desktop progress/cancellation wiring, or clean-machine runtime/model inference. Runtime acquisition remains fail-closed pending approved trust inputs and verified release artifacts. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime HTTP Content-Length parsing hardened (VALIDATION PENDING)

**Code:** `backend/api/native_inference.py`; **tests:** `backend/tests/test_native_inference_api.py`.

Added strict validation for a present HTTP Content-Length: it must be unsigned ASCII decimal and match the manifest-declared exact size. Malformed values now produce a deterministic installer error instead of leaking an integer-conversion exception. A missing header remains allowed because streamed byte count and SHA-256/size verification remain authoritative. Added focused tests for missing, malformed, mismatched, and exact values.

**Validation:** Not executed by the assistant. Run `python -m unittest tests.test_native_inference_api -v` and `python -m compileall -q api agent/inference tests` from `backend/`. These unit tests do not prove live HTTP timeout, redirect, or partial-file cleanup behavior. Runtime acquisition remains fail-closed pending approved trust inputs and verified artifacts; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime Manifest v2 updater regressions (USER-REPORTED PASS)

**Commands:** From `backend/`, the developer ran `python -m unittest tests.test_runtime_manifest_v2_update -v` and `python -m compileall -q api agent/inference tests`.

**Observed output:** All 12 updater tests passed in 0.011s, including streamed download success, cancellation during transfer, digest mismatch, and the newly added short/oversized streamed-artifact rejection tests. The compile check completed without output and no reported errors.

**Scope:** User-provided execution evidence from the developer's macOS environment; not independently executed by the assistant. This does not validate production trust configuration, real downloadable runtime artifacts, Windows/Linux behavior, desktop progress/cancel wiring, or clean-machine end-to-end inference. Runtime acquisition remains fail-closed pending approved trust inputs and verified release artifacts. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Streamed runtime download size-boundary regressions added (VALIDATION PENDING)

**Code:** `backend/tests/test_runtime_manifest_v2_update.py`

Added focused regressions asserting that streamed artifacts shorter or larger than the manifest-declared exact size are rejected and do not activate a runtime. These tests have been committed but have **not** been executed by the assistant; no PASS is claimed.

**Required local validation:** from `backend/`, run `python -m unittest tests.test_runtime_manifest_v2_update -v`, then `python -m compileall -q api agent/inference tests`. Review the actual output before marking the tests passed. Runtime acquisition remains fail-closed without approved trust inputs and verified release artifacts; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Native inference API tests and Python compile check (USER-REPORTED PASS)

**Commands:** From `backend/`, the developer ran `python -m unittest tests.test_native_inference_api -v` and `python -m compileall -q api agent/inference tests`.

**Observed output:** All 21 native inference API tests passed in 0.219s; `compileall` exited without output, indicating no reported compile errors.

**Scope:** User-provided execution evidence from the developer's macOS environment. This does not establish Windows/Linux behavior, production trust configuration, real runtime artifact acquisition, Desktop progress/cancellation integration, or clean-machine end-to-end model generation. Runtime acquisition remains fail-closed until approved trust inputs and verified artifacts are supplied; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Managed inference storage safety tests (USER-REPORTED PASS)

**Command:** `python -m unittest tests.test_managed_storage -v` from `backend/` on the developer's MacBook Air.

**Observed output:** 4 tests passed in 0.001s: explicit provisioning/private permissions, relative-root rejection, symlink-root rejection, and read-only status.

**Scope:** User-provided execution evidence for this focused test module on the reported macOS environment only. It does not validate Windows/Linux, broader API/backend tests, production trust configuration, runtime artifact acquisition, or clean-machine model generation. Runtime acquisition remains disabled until approved release trust inputs and verified artifacts are supplied; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Managed inference storage safety tests added (VALIDATION PENDING)

**Test file:** `backend/tests/test_managed_storage.py`

Added focused unit coverage for read-only status before setup, explicit private-directory provisioning, rejection of a symlink storage root, and rejection of a relative explicit root. These tests have been committed but were **not executed in this environment**; no PASS is claimed.

**Required local command:** from `backend/`, run `python -m unittest tests.test_managed_storage -v`, then run the relevant native-inference API tests and `python -m compileall -q api agent/inference tests`. Record actual output before changing this status.

Runtime acquisition remains disabled without approved release trust inputs. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Default per-user managed storage root (VALIDATION PENDING)

**Code:** `backend/agent/inference/managed_storage.py`  
**Regression coverage:** `backend/tests/test_native_inference_api.py` — default storage resolution without `MYAGENT_APP_STATE_ROOT`.  
**Commands executed:** None; tests have not been run in this environment.  
**Result:** PENDING. Cross-platform behavior and explicit provisioning need runtime test execution. Do not claim PASS.

Runtime acquisition remains disabled while approved release trust inputs are absent. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — App-managed runtime completion tracking (VALIDATION PENDING)

**Command:** Not run in this environment.  
**Result:** No validation claim is made for the registry mismatch guard change.  
**Tests:** Pending local focused backend tests and regression validation.  
**Status:** PENDING — do not accept Phase 25.7 from this change alone.

The completion checklist is in `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`. Release trust configuration remains empty and clean-machine runtime+model E2E remains unproven.

---

## 2026-10-25 — Runtime manifest v2 streaming acquisition (VALIDATION PENDING)

**Status:** Source and regression tests updated; validation has not been executed in this environment.

- Runtime artifacts stream to private temporary files in bounded chunks. The coordinator checks cancellation at chunk boundaries and verifies exact size and SHA-256 before extraction.
- ZIP/TAR.GZ extraction opens the verified archive path directly instead of buffering the complete archive payload in memory.
- The API downloader streams HTTPS responses to a temporary destination while retaining host allowlisting, redirect rejection, timeout, content-length, and exact-size checks. The aggregate 512 MiB buffering cap is removed; manifest per-package limits and available-disk checks remain.
- Added coordinator regressions for streamed success, cancellation during transfer, and digest mismatch.
- Required validation: run focused updater and API install tests, the backend suite, compileall, and git diff check. No PASS is claimed until logs are reviewed. Production trust configuration and real runtime/model E2E remain outstanding; Phase 25.7 stays OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime installer lifecycle focused tests (USER-REPORTED PASS)

**Status:** PASS for the focused test module based on the developer-provided local output; the assistant did not execute these tests.

**Command:** `python -m unittest tests.test_runtime_manifest_v2_update -v` from `backend/`.

**Result:** 7 tests passed in 0.005s, including cancellation before installation work, changed-manifest rejection after consent, declined-consent behavior, digest mismatch protection, successful stage/health-check/activation, failed health-check non-activation, and progress/completion reporting.

**Scope limit:** This does not validate the full backend suite, streaming downloads, cancellation during a blocking download, API/UI wiring, production trust configuration, or real runtime/model end-to-end inference. The 512 MiB guard remains and Phase 25.7 stays OPEN / NOT ACCEPTED pending accepted trust inputs and end-to-end evidence.

---

## 2026-10-25 — Runtime installer lifecycle focused tests (USER-REPORTED PASS)

**Status:** PASS for the focused test module based on the developer-provided local output; the assistant did not execute these tests.

**Command:** `python -m unittest tests.test_runtime_manifest_v2_update -v` from `backend/`.

**Result:** 7 tests passed in 0.005s, including cancellation before installation work, changed-manifest rejection after consent, declined-consent behavior, digest mismatch protection, successful stage/health-check/activation, failed health-check non-activation, and progress/completion reporting.

**Scope limit:** This does not validate the full backend suite, streaming downloads, cancellation during a blocking download, API/UI wiring, production trust configuration, or real runtime/model end-to-end inference. The 512 MiB guard remains and Phase 25.7 stays OPEN / NOT ACCEPTED pending accepted trust inputs and end-to-end evidence.

---

## 2026-10-25 — Runtime install cancellation/progress hooks

**Status:** VALIDATION PENDING. The assistant did not execute local tests.

**Code commit:** `69358ac961a9f76c328eb39c819d5ab64139b02e`
**Test commit:** `b142e5fcf86dc53ac408f04f8071b8074b8edec5`

**Added tests:** `test_cancellation_before_consent_work_does_not_create_install_root`, `test_progress_reports_stages_and_completion` in `backend/tests/test_runtime_manifest_v2_update.py`.

**Required local command:** from `backend/`, run `python -m unittest tests.test_runtime_manifest_v2_update -v`, then the documented backend regression suite and `git diff --check`. Do not mark PASS until actual local output is reviewed.

**Limitations:** This adds coordinator callbacks only; it does not provide cancellation during a single blocking download, streaming I/O, API/UI wiring, or real runtime/model E2E. The 512 MiB guard remains. Packaged trust configuration remains empty; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

# Validation Log

## 2026-10-25 — Backend test-suite regression repairs (RETEST REQUIRED)

**Status:** FIXED — VALIDATION PENDING. No local test execution by the assistant is claimed.

**Scope:** Test harness and test fixtures only; production runtime behavior and security gates were not relaxed.

- `329df2f76bb1bebe4323f20dae787b9295de9eae` — moved `unittest.main()` under the `if __name__ == "__main__":` guard in `backend/tests/test_native_inference_api.py`, preventing test discovery from triggering argument parsing on import.
- `43b1ab2427ee910f677d5af92366cae6ca3f2867` — mocked `SystemProfiler._accelerator_info` in the accelerator-unknown foundation test so the assertion is independent of host GPU hardware; production GPU discovery remains covered separately.
- `278e1dba315f2c15c6e4cb1b8061ed8bbc01fee9` — changed the digest-mismatch download fixture to different bytes with the expected payload length, so size validation passes and digest validation is exercised. The size-before-digest validation order is unchanged.
- `2b6edb0a870d643e4c58ed6f60cd9ce50ef19374` — aligned the GPU probe test with the implementation's bounded 1.5-second subprocess timeout; production timeout was not increased.

**Validation evidence currently available:**
- Developer-provided log reports `python -m compileall -q api agent tests` without a visible compile error, but the surrounding full-suite command output is internally inconsistent and must be rerun cleanly.
- The uploaded log includes an `unrecognized arguments: -s tests` error associated with `python -m unittest discover -s tests -v`; the large subsequent test output cannot safely be treated as a clean run of that command.
- No post-fix targeted test results or clean full-suite summary have been provided.

**Required local validation from `backend/`:**

```bash
python -m compileall -q api agent tests
python -m unittest \
  tests.test_native_inference_api \
  tests.test_native_inference_foundation \
  tests.test_runtime_manifest_v2_update \
  tests.test_system_profiler -v
python -m unittest \
  tests.test_runtime_manifest_fetcher \
  tests.test_runtime_manifest_trust \
  tests.test_runtime_manifest_signatures \
  tests.test_runtime_catalog_check_api -v
git diff --check
git status --short
```

For full discovery, first investigate the reported CLI inconsistency and verify the active Python executable and unittest module (for example, inspect `python -m unittest -h` and `python -c "import unittest,sys; print(sys.executable); print(unittest.__file__)"`). Do not treat a run with the argument error as a full-suite pass. Inspect modified `backend/data/projects/*.json` and `backend/data/requests/*.json` individually; do not blindly revert or commit generated/user data.

Runtime acquisition remains disabled while approved release trust inputs are absent. Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED**; these unit-test repairs do not establish end-to-end runtime download, install, activation, health check, or model generation.

## 2026-10-25 — Full backend suite after test-harness repairs (USER-REPORTED PASS)

**Commands:** From `backend/`, the developer reports running:
- `python -m unittest discover -s tests -v` — **2,000 tests passed in 8.886s; 6 skipped; overall `OK`**.
- `python -m compileall -q api agent/inference tests` — completed without output or reported errors.
- `git diff --check` — completed without output or reported errors.

**Evidence status:** This is developer-provided local terminal output, not independently executed by the assistant. The clean full-suite summary supersedes the earlier uncertainty about the discovery command for this run. Skipped tests remain skipped; their reasons are not included in the supplied summary.

**Scope limits:** This establishes the reported backend unit-test suite and compile/diff checks only. It does not prove production release trust configuration, actual runtime artifact download and installation, activation/rollback on a clean machine, Desktop UI progress/cancellation wiring, or real GGUF generation through the Provider Router. The packaged runtime acquisition trust configuration remains empty/fail-closed; Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED** pending approved trust inputs and genuine end-to-end evidence.

## 2026-10-25 — Runtime install operation persistence/cancellation regression (USER-REPORTED PASS)

**Commands:** The developer reports running these from `backend/`:
- `python -m unittest tests.test_runtime_install_operations -v` — **9 tests passed in 0.030s**. This includes `test_cancel_from_second_manager_is_observed_by_active_worker`, confirming the cross-manager persisted-cancellation regression in the reported local run.
- `python -m unittest tests.test_native_inference_api -v` — **35 tests passed in 0.761s**, including operation API fail-closed gates and artifact transport/redirect protections.
- `python -m compileall -q api agent/inference tests` — command was issued; the pasted terminal transcript shows no reported error.
- `git diff --check` — command was issued; the pasted terminal transcript shows no reported error.

**Evidence status:** Developer-provided local terminal output; these commands were not independently executed by the assistant.

**Scope limits:** This is focused backend unit/regression validation plus the reported compile/diff checks. It does not prove crash-safe continuation/resumption, UI operation-state restoration after navigation/relaunch, trusted production acquisition configuration, packaged runtime install/activation/rollback, clean-machine E2E, or real GGUF generation through the Provider Router. The packaged runtime acquisition configuration remains empty/fail-closed; Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED**.

## 2026-10-25 — Desktop runtime operation observer recovery (VALIDATION PENDING)

**Status:** IMPLEMENTED ON `main`; local Flutter validation pending. The assistant did not execute Flutter tests or analyzer.

**Code commits:**
- `8d1af7e8143cf62e47847afddfcf9e29cdec7339` — retain the active runtime operation UUID in the service for the current app process; clear it after a terminal status is observed.
- `900a78437c26f221e92794a9bb7f9cbdbde9d16b` — resume status/progress polling when the Native Inference screen is recreated.
- `2070add0ecbd8982d7bbae5aec1e2349dbec93b5` — guard against duplicate operation observers.
- `5ed9b342bebb22a7c98787eaed404ed0bf652e4a` — add a service regression for remembering the operation ID and clearing it after a terminal response.

**Scope:** Screen-navigation recovery within the same running app process. The operation ID is not durably persisted across full app restart; the backend's documented restart behavior still marks active operations interrupted rather than resuming them. This change does not enable acquisition or change trust gates.

**Required local validation from `desktop/`:**
```bash
flutter test test/native_inference_service_test.dart
flutter analyze
git diff --check
```

Do not mark this change PASS until actual local output is reviewed. Packaged runtime install/activation/rollback and real GGUF generation remain unvalidated; runtime acquisition config remains empty/fail-closed and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-25 — Runtime artifact inspector (VALIDATION PENDING)

Implementation commits:
- `8cf8b957645b9d3471036908d2e567091dd0ee84` — add ZIP/TAR.GZ artifact inspection CLI.
- `6695d1a4ae4d8fbe1a4d486ded0fb6e5452c3d73` — add focused inspection tests.

The inspector computes SHA-256 and archive size from the local file, validates archive member paths/types, enforces entry-count and declared unpacked-size limits, checks the requested entrypoint is a regular archive file, and emits metadata only. It does not extract or execute the artifact and explicitly reports that trust/provenance are not established.

**Tests not run by the assistant** (the connected repository tools can commit source but do not provide a local project runtime). Run from `backend/`:
```bash
python -m unittest tests.test_inspect_runtime_artifact -v
python -m unittest tests.test_sign_runtime_manifest_v2 tests.test_runtime_manifest_signatures tests.test_runtime_manifest_contract tests.test_runtime_manifest_fetcher -v
python -m compileall -q scripts/inspect_runtime_artifact.py tests/test_inspect_runtime_artifact.py
git diff --check
```

## 2026-10-25 — Unsigned Runtime Manifest v2 draft generator (VALIDATION PENDING)

Commits: `3d5ff0f029926362969cfa21ab08849bdf931e63` (draft generator), `052914e06be93ed9fe071b887a7d77b3fced96fe` (focused tests), `c440a13d7ead5bc211743787328f391eccd23381` and `8ca8e92a93bef69326fb64005dd0d5da6d86aac9` (entry-count metadata correction and assertions).

The generator uses measured digest/size metadata, requires explicit target and review metadata, validates the v2 contract against the provided host allowlist, and emits an unsigned draft. It does not download, extract, execute, sign, or trust an artifact.

Local validation has not been run by the assistant. Run from `backend/`: `python -m unittest tests.test_prepare_runtime_manifest_v2 tests.test_inspect_runtime_artifact tests.test_sign_runtime_manifest_v2 -v`, then the manifest signature/contract/fetcher tests, `python -m compileall` on the new script/tests, and `git diff --check`.

## 2026-10-25 — llama.cpp artifact tooling focused tests (USER-REPORTED PASS)

**Command (run by the developer from `backend/`):**
```bash
python -m unittest tests.test_audit_llama_cpp_build tests.test_inspect_runtime_artifact tests.test_prepare_runtime_manifest_v2 tests.test_sign_runtime_manifest_v2 -v
```

**Reported result:** 13 tests in 0.337s — `OK`. Coverage includes pinned/clean upstream source audit, rejection of dirty or non-upstream checkouts and revision mismatch, safe archive inspection and measured metadata, unsigned manifest draft validation, host allowlist rejection, expired-payload rejection, and Ed25519 signing/verification of a valid v2 payload.

**Evidence status:** Exact terminal output was supplied by the developer; the assistant did not independently execute this command.

**Scope limits:** This validates focused unit tests for the release-side tooling only. It does not prove a reproducible `llama.cpp` build, binary-to-source linkage, upstream artifact provenance, real GGUF inference, packaged runtime installation/activation/rollback, or Desktop/Provider E2E. The audit intentionally reports source linkage and upstream provenance as unverified. Production runtime trust configuration remains empty/fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-25 — llama.cpp runtime build packager added (VALIDATION PENDING)

**Implementation commits:**
- `cb3fa5c78b78398cc52e1ca0d7b44479dd3e83df` — add native pinned-source CMake/Ninja build and normalized archive packager.
- `5946815b41ebbda6e16cd7b6b3ebeb9588b4de09`, `106aab5bef763158500c32cd987381d95e1f5da2`, `e93e9c9e3cdd2dca4c78948c5a37c61c899dbb52`, `29cf13bbf1251d415831e52a3c4e74d3f17ced01` — source-origin regex, path validation, and build/output path corrections.
- `51a3b8dee52948a4dfaa89740243386724515e77`, `1998a981128b6ec1566692665cad9ea2e97682c8` — focused build-packager tests and host-independent test setup.

**Tests added, not yet run:** `backend/tests/test_build_llama_cpp_runtime.py` covers normalized package creation, stable archive bytes for identical staged files, rejection of wrong/dirty source before invoking build commands, and refusal to overwrite existing output. No local build or test result is claimed by the assistant.

**Required local validation from `backend/`:**
```bash
python -m unittest tests.test_build_llama_cpp_runtime tests.test_audit_llama_cpp_build tests.test_inspect_runtime_artifact tests.test_prepare_runtime_manifest_v2 tests.test_sign_runtime_manifest_v2 -v
python -m compileall -q scripts/build_llama_cpp_runtime.py tests/test_build_llama_cpp_runtime.py
git diff --check
```

**Scope limits:** This first version only builds natively on macOS/Windows; it does not cross-compile or target Linux. CMake/Ninja/compiler/SDK versions are not pinned, so it normalizes archive metadata but does not claim bit-for-bit reproducible binaries. The generated archive report leaves source/artifact linkage, upstream provenance, and runtime trust false. Acquisition remains disabled; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-25 — llama.cpp runtime packager focused validation (USER-REPORTED PASS)

**Command (run locally by the developer from `backend/`):**
```bash
python -m unittest tests.test_build_llama_cpp_runtime tests.test_audit_llama_cpp_build tests.test_inspect_runtime_artifact tests.test_prepare_runtime_manifest_v2 tests.test_sign_runtime_manifest_v2 -v
python -m compileall -q scripts/build_llama_cpp_runtime.py tests/test_build_llama_cpp_runtime.py
git diff --check
```

**Reported result:** 18 tests in 0.928s — `OK`. The developer also reports that `compileall` and `git diff --check` completed without errors. The 18 tests cover normalized archive packaging and byte stability for identical staged files, refusal to overwrite output, pre-build rejection of dirty/mismatched source, source audit, archive safety/measurement, unsigned manifest draft validation, and v2 signing checks.

**Evidence status:** This is exact local terminal output supplied by the developer. The assistant did not independently execute these commands. The output demonstrates mocked build-command tests; it is not evidence that a native CMake/Ninja build completed.

**Remaining limits:** No actual native build, real GGUF inference, packaged install/activation/rollback, or clean-machine E2E has been demonstrated. Toolchain versions remain unpinned; archive metadata normalization does not establish bit-for-bit reproducible binaries. Source/artifact linkage, upstream artifact provenance, and runtime trust remain unverified. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-26 — Provider credential exception-chain regression tests (USER-REPORTED PASS)

**Implementation commits:** `8f67c043873e9aeeed9cc961a937860f0b4bcee7` (suppress credential lookup/cleanup exception chains), `b20821949b24f037387a9238d2769078b9b455ff` and `61665bfadb0992943d86f9b59e8123403fe87c08` (regression assertions/tests).

**Commands (reported by the developer from `backend/`):**
```bash
python -m unittest tests.test_provider_credential_resolver tests.test_provider_secrets -v
python -m compileall -q agent/providers tests/test_provider_credential_resolver.py
git diff --check
```

**Reported result:** 14 tests ran and passed (`OK`). The developer reports `compileall` and `git diff --check` completed without output/errors.

**Evidence status:** User-reported local terminal result; the assistant did not independently execute these commands.

**Scope limits:** Regression coverage checks that lookup/cleanup failures raise generic resolver errors without chained underlying exceptions. This is a narrow traceback-disclosure mitigation; it does not establish that all application logs, telemetry, crash reports, or provider error paths are free of secrets. Broader logging review remains open.

## 2026-10-26 — Project restart recovery assertion correction (VALIDATION PENDING)

**Change:** Commit `d65f3b2d83d41858a2831f4c6fe7c171bb6e37bc` replaces a tautological self-comparison in `backend/tests/test_project_execution_restart_resume.py::test_recover_composes_exact_persisted_state_and_checkpoint` with an assertion against the expected initial persisted execution state.

**Validation status:** The assistant did not run tests. Required local validation from `backend/`:
```bash
python -m unittest tests.test_project_execution_restart_resume tests.test_project_lifecycle_persistence -v
python -m compileall -q agent/project/project_execution_restart_resume.py tests/test_project_execution_restart_resume.py
git diff --check
```

**Status:** NEEDS-LOCAL-VALIDATION. This is a regression-test assertion correction, not evidence that restart/resume works end-to-end.

## 2026-10-26 — Project restart recovery and lifecycle persistence tests (USER-REPORTED PASS)

**Change under validation:** `d65f3b2d83d41858a2831f4c6fe7c171bb6e37bc` strengthens the expected-state assertion in `test_recover_composes_exact_persisted_state_and_checkpoint`.

**Commands (run locally by the developer from `backend/`):**
```bash
python -m unittest tests.test_project_execution_restart_resume tests.test_project_lifecycle_persistence -v
python -m compileall -q agent/project/project_execution_restart_resume.py tests/test_project_execution_restart_resume.py
git diff --check
```

**Reported result:** 24 tests ran in 0.041s — `OK`. The pasted terminal output shows `compileall` and `git diff --check` returned without errors/output.

**Evidence status:** Exact local terminal output supplied by the developer; the assistant did not independently execute these commands.

**Scope limits:** This is focused unit-test evidence for restart/resume composition and lifecycle checkpoint persistence. It does not demonstrate full Project/Task API integration, real process termination/relaunch E2E, or clean-machine recovery acceptance.

## 2026-10-26 — Corrupt Workspace plan projection recovery regression (NEEDS-LOCAL-VALIDATION)

- Added `test_reconciliation_replaces_corrupt_plan_projection_from_durable_control_plane` in `backend/tests/test_project_creation_admission.py`. It injects invalid JSON into the projected plan file, calls the existing reconciliation method, and verifies exact projection restoration and unchanged durable Control Plane state.
- Test commit: c1b10b2b2b189c1ddb86011df9bbdfaec88cffa5.
- Required local validation from `backend/`: `python -m unittest tests.test_project_creation_admission -v`; `python -m compileall -q agent/project/project_control_plane_materializer.py agent/project/project_creation_admission.py workspace.py tests/test_project_creation_admission.py`; `git diff --check`.
- The assistant did not execute local tests. Status: NEEDS-LOCAL-VALIDATION; and Project/Task lifecycle acceptance remains OPEN.

## 2026-10-26 — Corrupt project-plan projection recovery — DEVELOPER-REPORTED PASS

- **Focused admission suite:** `python -m unittest tests.test_project_creation_admission -v` — 6 tests in 0.028s, `OK`.
- **Project/Task regression suite:** `python -m unittest tests.test_provider_api_admission tests.test_project_creation_admission tests.test_project_api tests.test_api_task_request_identity tests.test_api_task_recovery tests.test_conversation_terminal_persistence -v` — 33 tests in 0.818s, `OK`.
- **Static checks:** `python -m compileall -q agent/workspace.py agent/project/project_control_plane_materializer.py agent/project/project_creation_admission.py tests/test_project_creation_admission.py` and `git diff --check HEAD~8..HEAD` both returned to the shell without reported errors.
- **Evidence attribution:** terminal output was supplied by the developer; the assistant did not independently run these commands. Expected error logs/tracebacks from fail-closed tests ended in `ok`; the complete suite result was `OK`.
- **Result:** the corrupt `project-plan.json` reconciliation regression is locally validated. This is focused backend evidence only; it does not complete the broader Project/Task lifecycle acceptance.
- **Status remains:** Project/Task lifecycle acceptance OPEN; Native Inference production install-to-generation OPEN / BLOCKED.

## 2026-10-26 — Reconciliation rejects symlinked project-plan projection (FOCUSED TEST PASS)

- Added `backend/tests/test_project_creation_admission.py::test_reconciliation_rejects_symlinked_plan_projection_without_touching_target`.
- Developer-provided local output from `backend/`: `python -m unittest tests.test_project_creation_admission -v` passed **7/7 tests** in 0.033s, `OK`. The new symlink regression passed, as did the corrupt JSON projection repair regression.
- **Evidence attribution:** this terminal output was supplied by the developer; the assistant did not independently execute the test.
- **Still pending:** rerun the focused six-module Project/Task suite, the targeted `compileall` command, and `git diff --check` for the current `main` revision. The earlier 33/33 suite result predates this additional test and is not validation of the current revision.
- Commit: `cd58bf58263e818f70d7ecf5b01045200d9d7058`. Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED.

- Added `backend/tests/test_project_creation_admission.py::test_reconciliation_rejects_symlinked_plan_projection_without_touching_target`.
- The regression admits a real plan, replaces its canonical `project-plan.json` projection with a symlink to an outside sentinel file, and asserts reconciliation fails closed without changing the symlink or target bytes.
- This protects the reconciliation-only atomic repair path; normal admission conflict behavior is unchanged.
- **Validation:** not run by the assistant. Required from `backend/`: `python -m unittest tests.test_project_creation_admission -v`, the focused six-module Project/Task suite, targeted `compileall`, and `git diff --check`.
- Commit: `cd58bf58263e818f70d7ecf5b01045200d9d7058`. Project/Task lifecycle acceptance remains OPEN.

## 2026-10-26 — Native runtime target profile integration (SOURCE COMMITTED; VALIDATION NOT RUN)

- **Changes:** `PlatformCapabilityDetector.detect_profile` maps the unified profile's OS/CPU fields to the existing exact target contract. The v2 catalog route now uses the profile as its target source, and `GET /api/v1/native-inference/status` reports normalized target dimensions when supported.
- **Tests added/adjusted:** Apple Silicon macOS, Intel macOS, Windows AMD64, incomplete profile, no GPU inference from accelerator label, and v2 catalog test mock.
- **Commands:** not executed in this session; no local validation result is available. Recommended: `python -m unittest tests.test_runtime_packages tests.test_runtime_catalog_check_api tests.test_native_inference_api`; `python -m compileall agent api tests`; `git diff --check`.
- **Evidence boundary:** source changes are committed, but the runtime download/install path is not enabled. Bundled acquisition config is empty and production trust inputs are absent; this does not satisfy full automatic installation acceptance.


## 2026-10-26 — macOS 15 Sequoia minimum deployment target (VALIDATION REQUIRED)

- Product decision: MYAGENT Desktop supports macOS 15 Sequoia and newer.
- Updated all explicit Xcode build-configuration deployment target settings (12 occurrences across project/targets/configurations) from 10.15 to 15.0. The application Info.plist derives `LSMinimumSystemVersion` from `MACOSX_DEPLOYMENT_TARGET`, so the packaged minimum follows the build setting.
- Validation is not yet run for this change. From `desktop/`, run `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'` without a deployment-target override, then `flutter test` and `flutter analyze`. Confirm `xcodebuild -showBuildSettings` reports 15.0 for the Runner target and inspect the built app's `LSMinimumSystemVersion`.
- Previous developer-reported XCTest result (12/12) used an explicit 12.0 override and is not evidence for this new 15.0 configuration. The assistant did not execute local validation.


## 2026-10-26 — Desktop WebView string-lint cleanup (VALIDATION PENDING)

- Developer-reported baseline before the latest source edits: `flutter analyze --no-pub` reported 23 info-level issues and `flutter test` passed 414/414 tests. The output also contained `TASK QUEUED: success=false status=invalid_request` / `TASK REJECTED: success=false`; their cause is undetermined.
- Test-string interpolation cleanup was committed to `main`: `c95052bcc032c70e71de93c6acee3cd351f93cae` and `da55c0271acda6d1b53359c6f4e897006632e989`. These edits have not been validated locally after the commits; do not treat the earlier 414-test pass as evidence for the latest revision.
- Required local validation from `desktop/`: `flutter analyze --no-pub` and `flutter test`. Review any remaining analyzer findings before considering the lint-cleanup slice complete. Four embedded-JavaScript `unnecessary_string_escapes` findings remain intentionally untouched pending careful inspection.


## 2026-10-26 — Developer-reported validation after WebView test string edits

- Latest user-provided `flutter analyze --no-pub`: 17 info-level findings (down from 23): 4 `unnecessary_string_escapes` in `lib/services/webview_bridge_service.dart` and 13 string-composition findings in `test/webviews/webview_bridge_service_semantic_extraction_test.dart`.
- Latest user-provided test output: `00:08 +414: All tests passed!` This confirms 414 tests passed in the user's local run after the latest test edits. The assistant did not execute Flutter locally.
- The terminal also printed `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false`; the cause is still undetermined and should be investigated separately if those messages are unexpected.
- Remaining test-string lints are not yet resolved. Four JavaScript embedded-string escape findings remain intentionally untouched pending review of Dart string delimiters and resulting JavaScript.

## 2026-10-26 — Native Inference runtime-install focused validation (DEVELOPER-REPORTED PASS)

- **Commands run by the developer from `backend/`:**
  - `python -m unittest tests.test_native_inference_api tests.test_runtime_catalog_check_api tests.test_runtime_install_operations -v` — **56/56 tests passed**; unittest reported `OK` (0.985s).
  - `python -m compileall -q api agent/inference tests` — returned to the shell without reported errors.
  - `git diff --check` — returned to the shell without reported errors.
- The passing API tests include `test_operation_start_rejects_empty_release_configuration_before_queueing`, which asserts that empty release configuration is rejected before an operation is queued.
- **Evidence boundary:** results are from terminal output supplied by the developer; the assistant did not independently execute the commands.
- **Scope limits/status:** focused backend tests and static checks PASS. The bundled runtime acquisition configuration remains empty/fail-closed; trusted release inputs and macOS 15+ install-to-real-generation E2E evidence are still missing. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-27 — Metal fixture and status-response contract correction (IMPLEMENTED; DEVELOPER LOCAL VALIDATION REQUIRED)

- Corrected the three Metal probe test fixtures to use actual Python newline escapes (`\\n` in source) rather than literal backslash-plus-`n`, which prevented the parser regex from seeing line-oriented `Metal Support` records.
- Added the explicit `metal_supported` probe result to the top level of the native-inference `system` status payload while preserving the same value in `runtime_target`. Unknown probe results remain `None`; this does not enable runtime acquisition or generation.
- Change was made from source inspection and the developer-provided local test output. The assistant did not execute the repository test suite, compileall, or `git diff --check`.
- Developer's supplied run reported 88 tests with 3 failures and 1 error. Required next local gate from `backend/`: rerun the four focused unittest modules, targeted `compileall`, and `git diff --check`; report actual results before treating this slice as validated.
- A passing unit suite would not establish a signed runtime release, real packaged llama.cpp Metal inference, or Native Inference / Phase 25.7 acceptance. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — Local-only Runtime distribution status (SOURCE UPDATED; VALIDATION PENDING)

- Correction: `runtime_distribution.mode` is `catalog_download_local_install`, with `install_scope=user_device`. The earlier `local_only` wording incorrectly conflated the local install destination with network acquisition policy.
- The catalog/download/install path is intended product behavior, but runtime acquisition remains fail-closed until the trusted catalog endpoint/configuration is provisioned. No target-machine E2E generation was validated.
- **Validation:** the assistant did not run backend tests, compile checks, or `git diff --check` after this correction. Run from `backend/`: `python -m unittest tests.test_native_inference_api tests.test_native_inference_dependencies -v`; `python -m compileall -q api/native_inference.py`; then `git diff --check`.



## 2026-10-27 — Embedded llama.cpp official-source discovery (IMPLEMENTED; VALIDATION PENDING)

- Added `backend/agent/inference/runtime_source_catalog.json`, pinning discovery to the official `ggml-org/llama.cpp` release API and declaring supported target tuples without inventing Linux support.
- Added `backend/agent/inference/official_runtime_catalog.py` and `GET /api/v1/native-inference/runtime-catalog/official-sources`. The path performs bounded, read-only upstream metadata discovery, rejects redirects and unexpected URLs, and labels all assets non-installable.
- Added focused tests in `backend/tests/test_official_runtime_catalog.py` and documented the source-discovery/trust boundary in `docs/protocols/LLAMA_CPP_OFFICIAL_DISCOVERY.md` and `docs/protocols/LOCAL_RUNTIME_SETUP.md`.
- **Validation status:** the assistant did not run tests, compile checks, or `git diff --check`. Developer local validation is required for the new discovery module and route.
- **Security boundary:** this is discovery only, not direct asset download/install. The trusted signed runtime manifest remains the only install authorization path. Runtime acquisition remains disabled without provisioned trust inputs; no real install-to-generation evidence exists. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — Official runtime discovery test gate prepared (VALIDATION NOT RUN)

- Added API contract tests in `backend/tests/test_official_runtime_discovery_api.py` for target detection, discovery-only response semantics, and upstream failure mapping.
- Added a reproducible local test/compile/diff-check command set and target-device release-to-GGUF-inference acceptance gate to `docs/protocols/LLAMA_CPP_OFFICIAL_DISCOVERY.md`.
- The assistant could not run the repository tests in its execution environment: a shallow clone from GitHub failed because the environment could not resolve `github.com`. No test pass is claimed. Developer-run validation from `backend/` is required.
- Required commands are listed in the protocol. Even a passing unit suite does not prove a real package install, Apple Silicon Metal support, or generation through MYAGENT; those require the actual target device. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.
- Follow-up source review corrected the discovery unit test's mocked async HTTP context manager before developer execution; validation remains pending.


## 2026-10-27 — Developer-reported validation passed for discovery/release unit slice

- The developer reported that the focused unittest command completed successfully: **38 tests passed in 0.241 seconds** across official source discovery, discovery API, signed-catalog API fail-closed behavior, install-operation manager, release preparation/signing, and release verification.
- The developer also reported `compileall` completed with no output and `git diff --check` completed with no output.
- Provenance: results were run by the developer on a MacBook Air in the local `.venv`; they were not executed by the assistant. This validates the covered unit/API contracts only.
- Not validated: real upstream release availability, building a real llama.cpp native package, production signing/provisioned trust config, downloading and installing a package on a clean target app, Apple Silicon Metal execution, or real GGUF generation through MYAGENT.
- Next gate: connect reviewed source/release selection to the existing release-manifest preparation flow without allowing discovery metadata to authorize installation; then perform target-device E2E. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — Read-only evaluation for the developer's current macOS toolchain (SCRIPT ADDED; LOCAL RUN PENDING)

**Scope:** Add a non-mutating environment inventory to compare the current Apple Silicon Mac with the pinned candidate baseline before attempting builds.

**File added:** `desktop/macos/InferenceEngines/scripts/evaluate-current-toolchain.sh`.

**Behavior reviewed from source:**
- Collects macOS/architecture, selected Xcode, SDK, Clang path and CMake/Ninja/Git/Python/LLVM versions.
- Writes a JSON report under the local ignored `build/macos-arm64-inference-evaluation/` directory.
- Does not install tools, modify `build-lock.json`, fetch source, compile artifacts, or change readiness flags.

**Developer-reported environment (not independently executed here):** macOS 27.0; Xcode 27.1; SDK 27.0; arm64; CMake and Ninja absent; Git 2.54.0; Python 3.14.6; LLVM 22.1.8. These differ from the pinned Xcode 16.4 / SDK 15.5 / CMake 3.31.6 / Ninja 1.12.1 / Git 2.49.0 / Python 3.12.9 / LLVM 19.1.7 baseline.

**Command:** `bash desktop/macos/InferenceEngines/scripts/evaluate-current-toolchain.sh` — NOT RUN by the assistant; developer should run it locally and inspect the JSON report.

**Not run:** CMake/Ninja installation, any of the four native builds, CoreML/Metal provider checks, model-backed generation/transcription smoke tests, app staging, architecture/linkage audit, signing or notarization.

**Status:** EVALUATION SCRIPT ADDED; CURRENT ENVIRONMENT DIFFS KNOWN FROM DEVELOPER REPORT; REAL BUILDS NOT STARTED. Baseline remains unchanged; all engines remain `not_packaged`; readiness flags remain false; Phase 25.7 remains OPEN / NOT ACCEPTED.


## 2026-10-27 — GGUF generation fail-closed gate

**Scope:** Prevent configured external llama.cpp executables from bypassing the bundled-engine verification gate.

**Changes:** `backend/api/native_inference.py` returns HTTP 503 / `BUNDLED_RUNTIME_NOT_VERIFIED` before creating the GGUF inference service. `backend/tests/test_native_inference_api.py` adds regression assertions for the blocked adapter call and request validation. The bundled-engine protocol and changelog record the behavior. Ollama generation was not changed.

**Command / Result:** No local repository checkout/test runner was available through the GitHub connector workflow used for these edits. Python unit tests, Flutter tests/analyzer, macOS packaging/signature checks, and Apple Silicon inference were **NOT RUN**. Source-added tests must not be reported as passing.

**Status:** SOURCE UPDATED; VALIDATION PENDING. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — Read-only macOS app-bundle acceptance audit (SCRIPT ADDED; NOT EXECUTED)

**Scope:** Add a fail-closed audit entrypoint for a built `.app` before any engine is accepted as bundled.

**Files added/updated:**
- `desktop/macos/InferenceEngines/scripts/verify-bundle.sh`
- `desktop/macos/InferenceEngines/README.md`

**Checks encoded in script:** required in-bundle evidence files; exact engine inventory and pinned source revisions; explicit packaged/signature/digest/smoke/readiness flags; concrete artifact SHA-256 values; macOS arm64 build metadata; outer and nested code signatures; arm64 slices for Mach-O files; rejection of visible Homebrew linkage; and artifact checksum verification.

**Command / Result:** Not executed. The GitHub repository connector can commit source changes but cannot run this script against the user's local macOS `.app`. The script requires a real built bundle and will intentionally fail while the manifest/artifacts remain `not_packaged`.

**Not run:** source preparation, pinned toolchain setup, any engine build, app staging, script execution, CoreML/Metal checks, model-backed inference/transcription, signing/notarization, or local backend/Flutter tests.

**Status:** BUNDLE AUDIT SCRIPT ADDED; BUILD/STAGING/LOCAL VALIDATION STILL BLOCKED. No runtime is claimed installed or ready. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-27 — اسکریپت candidate ساخت CMake برای llama.cpp و whisper.cpp (کد ثبت شد؛ اجرا نشده)

**فایل:** `desktop/macos/InferenceEngines/scripts/build-cmake-candidates.sh`

**رفتار پیاده‌سازی‌شده:**
- کنترل سخت‌گیرانهٔ toolchain قفل‌شده و بررسی origin، commit دقیق، clean بودن checkout و وضعیت recursive submoduleها.
- ساخت Release/arm64 با deployment target برابر 15.0؛ llama.cpp با Metal و whisper.cpp با CoreML/Metal و بدون fallback یا قابلیت دریافت شبکه‌ای.
- بررسی executableهای Mach-O، وجود معماری arm64 و نبودن وابستگی آشکار به مسیرهای Homebrew.
- تولید metadata محلی candidate شامل SHA-256 واقعی؛ بدون تغییر manifest آمادگی، staging داخل .app، امضا یا notarization.
- cache ناسازگار CMake باعث توقف می‌شود؛ اسکریپت پوشه‌های build موجود را حذف نمی‌کند.

**محدودیت‌ها:** این مرحله فقط llama.cpp و whisper.cpp را می‌سازد. ONNX Runtime/CoreML و MLC LLM به دلیل lock ناکامل وابستگی‌ها و نیاز به تعیین/اعتبارسنجی روش smoke test هنوز اضافه نشده‌اند. اسکریپت روی مک کاربر اجرا نشده و هیچ ادعایی دربارهٔ build موفق یا runtime آماده وجود ندارد.

**Not run:** shellcheck، اجرای اسکریپت، buildهای CMake، smoke test مدل واقعی، staging، بررسی امضا/notarization، تست Backend/Flutter.

**Status:** CANDIDATE BUILD SCRIPT ADDED; LOCAL EXECUTION AND FOUR-ENGINE PACKAGING OPEN. تمام موتورهای manifest باید `not_packaged` و readiness flagها `false` باقی بمانند؛ Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED.



## 2026-10-27 — CMake candidate binaries built; read-only preflight added

- **Evidence source:** developer-provided `log.txt` from `MYAGENT_ENGINE_ARTIFACT_ROOT=build/macos-arm64-inference-artifacts-llama-fix`.
- **Build result reported by the log:** llama.cpp completed 408/408 Ninja tasks and produced `llama-cli` and `llama-gguf`; whisper.cpp completed 143/143 tasks and produced `whisper-cli`. The three expected executables passed the script's arm64 candidate checks. The script wrote `candidate-build-metadata.json` and reported three candidate binaries.
- **Implementation follow-up:** added `desktop/macos/InferenceEngines/scripts/verify-cmake-candidates.sh` to re-check metadata SHA-256/size, explicit unaccepted status, Mach-O arm64 slices, visible Homebrew linkage, and CLI `--help` startup. It is read-only and does not modify app packaging or readiness.
- **Source commit:** `0402f14f0e26414b9e62543873076b44bf27723a` (preflight script); documentation follow-ups are on `main`.
- **Validation boundary:** the build result and preflight output below were provided by the developer from the target Mac; neither was executed by the assistant. On 2026-10-27 the developer ran `verify-cmake-candidates.sh`: metadata/hash check passed for 3 artifacts; `llama-cli`, `llama-gguf`, and `whisper-cli` passed arm64 Mach-O and visible Homebrew-linkage checks; `llama-cli --help` and `whisper-cli --help` both passed. Final script status: `CANDIDATE PREFLIGHT PASS (NOT ENGINE ACCEPTANCE)`.
- **Not proven:** model-backed GGUF generation, actual Metal execution, whisper transcription/CoreML execution, complete runtime dependency closure, ONNX Runtime/CoreML build, MLC LLM build, app staging, signing/notarization, or release readiness.
- **Status:** llama.cpp and whisper.cpp local build candidates exist; candidate preflight pending; all bundled manifest engines remain `not_packaged`; readiness flags remain false; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-28 — ثبت قرارداد Local AI Setup (DOCUMENTATION ONLY)

- Command: تست یا build اجرا نشد؛ این تغییر فقط قرارداد محصول/مهندسی را در `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md` و ارجاعات مستندات ثبت می‌کند.
- Result: قرارداد به Repository اضافه شد؛ implementation و validation رفتاری انجام نشده‌اند.
- Evidence: commit مستندات در main؛ هیچ ادعایی دربارهٔ موفقیت inference، دانلود، UI یا تست‌ها وجود ندارد.
- Status: DOCUMENTATION RECORDED; IMPLEMENTATION NOT STARTED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

