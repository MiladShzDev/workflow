## 2026-12-19 — Execution Engine context/action contract regression (FOCUSED LOCAL PASS)

Developer reported the focused Execution Engine/context/action regression command passing: **30 passed**, with one existing AnyIO `PytestRemovedIn10Warning`. The batch covers context projection, request identity, action result identity/failure preservation, partial execution, single-provider action execution, coding routing, local actions and provider integration. The output did not include the exact local Git HEAD, so the tested SHA is not recorded. This is not a full Backend suite PASS; unrelated failures from the earlier full-suite report remain open.

## 2026-12-19 — Desktop Dart source recovery (VALIDATION PENDING)

گزارش جدید Flutter Analyze نشان داد فایل `desktop/lib/services/native_inference_service.dart` در main به 17,079 خط رسیده و پس از انتهای کلاس، قطعه ناقص و کدهای تکرارشده داشته است؛ در نتیجه خطاهای parser و زنجیره بزرگی از خطاهای `static` ایجاد شده بود. فایل به وضعیت کامل و قابل‌ردیابی revision `5e02c37c42bb490c97ae14d4d8bacaccd0c20780` (5,956 خط) بازگردانده شد و الگوی مشترک SHA-256 با طول 64 کاراکتر به‌صورت مستقل اضافه شد. بررسی مجدد محتوای شاخه main، پایان صحیح کلاس، 5,957 خط و وجود declaration را تأیید می‌کند. این بررسی منبع جایگزین Dart analyzer نیست؛ اجرای محلی Flutter Analyze، تست‌ها و macOS build همچنان pending است و هیچ PASS ادعا نمی‌شود.

## 2026-12-19 — ComfyUI direct offline install hardening (VALIDATION PENDING)

مسیر فعلی Desktop برای دریافت Source رسمی ComfyUI و نصب از wheelhouse محلی حفظ شد. درخواست نصب اکنون به SHA-256 همان بسته‌ای متصل است که acquisition برگردانده؛ Backend digest را پیش از پردازش و دوباره پیش از انتشار اتمیک Runtime کنترل می‌کند. پردازش ZIP بیرونی inventory دقیق، رد عضو تکراری/ناامن/encrypted/symlink، رد فایل اضافه، سقف expansion و تعداد wheel را اعمال می‌کند و source/wheelها را chunked همراه با کنترل digest می‌خواند. مسیر staging نیز پیش از ایجاد temporary directory آماده می‌شود. تست‌های regression برای mismatch digest و قرارداد route/payload اضافه شدند. تست محلی، Ruff، compileall یا نصب واقعی روی macOS در این محیط اجرا نشده؛ PASS ادعا نمی‌شود. dependency closure، license/SBOM، startup، MPS و runtime readiness هنوز اثبات نشده‌اند و CUI-104 همچنان BLOCKED است.

## 2026-12-18 — ComfyUI unsigned verifier ZIP hardening (PENDING VALIDATION)

The dedicated unsigned ComfyUI verifier source was repaired and its regression suite expanded to nine cases, including ZIP symlink and encrypted-member rejection. A test-fixture ZIP signature literal was corrected. No local tests or static checks have been executed. This work does not implement the durable bundle store, Candidate/Consent integration, offline installer, API or Desktop flow. ComfyUI remains non-installable and CUI-104 remains BLOCKED.

---

## 2026-12-18 — ComfyUI unsigned offline bundle trust decision and Registry increment (PENDING VALIDATION)

ADR-148 and contract section 29 now allow ComfyUI portable offline bundles without MYAGENT Ed25519 signing. The new `comfyui_offline_bundle` Registry source kind is isolated from Diffusers' existing `offline_bundle` mode and validates the approved macOS arm64/Metal target, CPython 3.13, bundle fingerprint/SHA/size and ComfyUI/Torch package inventory. Registry regression tests were added but have not been run locally. This is only the first provenance increment: no unsigned bundle verifier, candidate/consent, offline installer, API or Desktop integration is complete; ComfyUI remains non-installable and CUI-104 remains BLOCKED. See ADR-148, contract section 29, audit section 39 and Validation Log.

---

## 2026-12-18 — CUI-1 ABI/adapter target mismatch (AUDIT BLOCKER)

Backend candidate installability requires `python_environment.version` to match the Backend's running CPython minor. Current local Backend is CPython 3.14.6, while the ComfyUI closure candidate matrix is CPython 3.13/3.12; prior resolver reports do not remove this install gate. Separately, the current managed ComfyUI adapter is Linux x86_64/CUDA text-to-image only, not macOS ARM64/Metal image/video. No download or inference test was run. CUI-104 BLOCKED; CUI-1 PARTIAL. See contract section 26 and audit section 36.

---

## 2026-12-18 — CUI-1 packaged trust/replay bootstrap blocker

The checked-in macOS runtime acquisition resource is `{}`; the launcher rejects it and does not pass trust configuration to the Backend. Candidate review also requires a replay checkpoint that `open_existing()` will not create, and no packaged-app provisioning path was found. Consequently the packaged signed-catalog review is unavailable before any ComfyUI-specific candidate check. No config, key, checkpoint or network operation was created. See contract section 28 and audit section 38.

---

## 2026-12-18 — ComfyUI standalone signed-package review UI (FOCUSED WIDGET PASS)

کارت ComfyUI در `Bundled Inference Engines` اکنون روی macOS arm64 مسیر review مستقل دارد؛ فقط candidate امضاشدهٔ Manifest v2 با target دقیق Apple Silicon Metal و `installable=true` قابل approval است. Backend review فقط signed catalog را می‌خواند و resolverهای upstream موتورهای دیگر را فراخوانی نمی‌کند. مسیر عمومی بعد از approval manifest و artifactها را از شبکه می‌گیرد و فقط مرحلهٔ نصب از فایل محلی/بدون online resolver است؛ هنوز portable offline bundle/import نیست. Suite متمرکز widget: **25 PASS** و regression مجزای Backend: **1 PASS**؛ `flutter analyze` هنوز 9 style info و یک unused-local warning می‌دهد. Signed bundle، trust config، ABI، dependency closure و validation واقعی نصب موجود نیستند؛ CUI-104 BLOCKED و CUI-1 PARTIAL می‌مانند. جزئیات در contract sections 25–27 و audit sections 35–37.

---

## 2026-12-18 — ComfyUI CUI-104 offline wheel metadata/SBOM audit (FOCUSED VALIDATION PASS)

ابزار `backend/scripts/audit_comfyui_wheelhouse.py` و regressionها افزوده شد. ابزار ورودی lock/evidence/audit/manifest را bind، byte hash Wheelها را مجدداً بررسی، METADATA را با evidence تطبیق و SPDX 2.3 package inventory همراه inventory metadata/license-file hash تولید می‌کند. Wheelها extract یا اجرا نمی‌شوند. Validation روی code commit `8623f221b84e2085f9101ae36db3e2b22baf2ddc`: suite متمرکز **44 تست و 5 subtest PASS**؛ Ruff check/format، compileall و diff-check نیز PASS. این فقط fixture/code validation است: license review و SBOM کامل، native binary analysis، publisher trust، real wheelhouse، offline install و MPS همچنان بازند؛ CUI-104 BLOCKED و CUI-1 PARTIAL می‌مانند. جزئیات: section 34 ممیزی و Validation Log.

---

## 2026-12-18 — ComfyUI CUI-104 canonical lock builder (FOCUSED LOCAL VALIDATION PASS)

یک Builder آفلاین برای ساخت canonical integrity lock از resolution evidence، closure audit و wheelhouse تأییدشده اضافه شد. Builder closure و fingerprintهای ورودی را دوباره کنترل می‌کند، inventory را تطبیق می‌دهد و SHA-256/size هر Wheel را از روی بایت‌های واقعی دیسک مجدداً بررسی می‌کند؛ سپس lock مرتب و fingerprintدار را بدون overwrite خروجی موجود می‌نویسد. این مرحله network، pip، extraction، import، install یا Registry mutation ندارد. Publisher authentication، license review، SBOM، offline install و runtime_installable عمداً false باقی می‌مانند. تست‌های منفی tampered wheel، extra inventory و audit substitution اضافه شده‌اند. روی code SHA `92a3ac192b24dc8bb0a4d3fa8a241b8b8c6bc1f2`، suite متمرکز چهارگانه **35 تست و 5 subtest** را با موفقیت گذراند و Ruff check/format و compileall هدفمند نیز PASS شدند. این فقط validation کد است؛ CUI-104 همچنان BLOCKED و CUI-1 PARTIAL می‌مانند. شواهد کامل در `docs/history/VALIDATION_LOG.md` و `docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md` ثبت شده‌اند.

---

## 2026-12-18 — ComfyUI CUI-104 resumable acquisition focused validation PASS

توسعه‌دهنده validation محلی را روی HEAD دقیق `be10118b90a47bb416a6d8d5532fc96e6c8e51a4` اجرا کرد. Ruff check و format، compileall هدفمند و `git diff --check 786574eae4946055ba9c7788efec2871f3f89f2e..HEAD` همگی با exit code صفر تمام شدند. Suite متمرکز acquisition/resolver/auditor شامل **31 تست و 5 subtest موفق** بود؛ یک هشدار deprecation موجود از AnyIO باقی ماند. بنابراین implementation مربوط به checkpoint/resume در سطح تست و static validation، در این SHA دارای PASS است. این نتیجه acquisition واقعی 80 Wheel، wheelhouse کامل، lock/SBOM/license، نصب network-disabled، startup/API، MPS یا publisher trust را اثبات نمی‌کند. CUI-104 همچنان BLOCKED و CUI-1 همچنان PARTIAL است.

---

## 2026-12-18 — ComfyUI CUI-104 acquisition checkpoint/resume implementation

پس از اجرای طولانی Wheel acquisition، قطع یا لغو عملیات می‌توانست staging را حذف و Wheelهای قبلاً تأییدشده را از بین ببرد. ComfyUIWheelhouseAcquirer اکنون checkpoint خصوصی با identity مشتق‌شده از evidence digest، audit fingerprint، target و inventory می‌سازد؛ flock انحصاری از اجرای موازی برای همان ورودی جلوگیری می‌کند. هر Wheel ابتدا در فایل موقت نوشته و پس از تطبیق اندازه/SHA-256 به checkpoint منتقل می‌شود. در اجرای مجدد metadata دوباره cross-check و بایت Wheel ذخیره‌شده دوباره hash می‌شود؛ فقط فایل سالم و منطبق reuse خواهد شد. فایل ناقص حذف و دوباره دانلود می‌شود؛ symlink، special file و inventory اضافی رد می‌شوند. checkpoint فقط quarantine است و wheelhouse نهایی یا Runtime قابل نصب محسوب نمی‌شود.

Regression test برای لغو پس از Wheel اول و resume با دانلود صرفاً Wheel دوم اضافه شده است. تست digest mismatch نیز با حفظ checkpoint و حذف فایل نیمه‌کاره هم‌راستا شد. تغییرات کد/تست در commitهای 5b030e9a30008caa471e3c2e5e0bc613b4159474، a50acf62fcabffd980f78ee96caee5848541243b، 38e85d9efe1ef0517309f840af5902563f57c2ca، 1efec2e3cc3691d6239b69b4e5e01dc06e086b3e، 5ad99e735e462489f6a9d73b9e3fe3c133378b53، 10fef33925bd039dd26bc3fef4bd17ce2d000415 و 3d3c2aeb9b2802a61ae6bc4a73a536a79c73675a ثبت شده‌اند؛ قرارداد و ممیزی در aebb5737b5059fd8442c9b527bd4d2da00e61ba3، 1a27d2c38ad5d4b6912bc83acd9aae5b6bdd516c و 56fcbfa4e5db4dcee575fc4d73c6864427f26c7e به‌روزرسانی شده‌اند. این تغییر جدید هنوز validation محلی نشده است؛ آخرین PASS محلی acquisition مربوط به کد SHA 094d09d42df12f28f0644dca954c2c78347930e8 و ۶ تست قبلی است. CUI-104 همچنان BLOCKED و CUI-1 همچنان PARTIAL است.

---

## 2026-12-18 — ComfyUI CUI-104 acquisition timeout diagnostic

در ComfyUIWheelhouseAcquirer، timeout هر درخواست از 45 به 300 ثانیه تغییر کرده، حداکثر مجاز 600 ثانیه شده و CLI گزینه `--timeout-seconds` گرفته است؛ timeout کلی acquisition همچنان 3,600 ثانیه است. توسعه‌دهنده انتقال مستقل `av==19.1.0` را با HTTP 200، 20,143,144 بایت، SHA-256 دقیق و زمان 55.7 ثانیه تأیید کرد. این انتقال فقط diagnostic stream بود و artifact را در wheelhouse ذخیره نکرد. تست‌های timeout اضافه شده‌اند اما validation محلی روی HEAD جدید pending است؛ acquisition کامل، lock، SBOM، offline install و Runtime qualification باز هستند. CUI-104 BLOCKED و CUI-1 PARTIAL باقی می‌مانند.

---


## 2026-12-18 — ComfyUI CUI-104 dual-ABI metadata closure checkpoint

توسعه‌دهنده روی commit `115c2e291aa63d792201d139414d0a83c439608d`، Ruff check/format و ۲۴ تست متمرکز را با موفقیت اجرا کرد (یک هشدار deprecation از AnyIO). Resolver روی CPython 3.12.16 و 3.13.18 برای هرکدام ۸۰ بسته گزارش کرد؛ Auditor در هر دو ABI گراف metadata را کامل تشخیص داد: ۹۴ یال برای 3.12 و ۹۱ یال برای 3.13. ۹۱ یال مشترک‌اند و سه یال فقط در 3.12 دیده شدند (`aiohttp`, `aiosignal`, `httpx2` به `typing-extensions`). markerهای دقیق هنوز بررسی نشده‌اند. این PASS فقط مربوط به metadata closure است؛ wheel bytes/hash، lockfile، wheelhouse، نصب آفلاین، startup/API، MPS و trust همچنان باز هستند و CUI-104 BLOCKED باقی می‌ماند.

---

## 2026-12-18 — ComfyUI CUI-104 تفکیک Core و non-essential requirements

Diagnostic نشان داد هر 28 ریشه Core در evidence هر دو ABI موجودند، اما pip شش مورد پس از مرز `#non essential dependencies:` را نیز `requested` می‌دانست. Resolver فایل کامل را به pip می‌داد، با اینکه قرارداد Core فقط 28 مورد پیش از آن مرز را می‌خواهد. Resolver اکنون پس از verify hash فایل کامل upstream، فقط 28 requirement اصلی را به pip می‌دهد. تست صریح برای حذف شش optional افزوده و Ruff formatting اصلاح شده است. اجرای محلی و تولید evidence تازه هنوز pending است؛ evidence قبلی را دوباره ممیزی نکن. CUI-104 همچنان BLOCKED است.

---

## 2026-12-18 — ComfyUI CUI-104 اصلاح root classification در pip report

ممیزی evidence قبلی هر دو ABI با `COMFYUI_DIRECT_ROOT_SET_MISMATCH` رد شد. علت، استفاده نادرست از `is_direct` به‌جای `requested` برای تشخیص rootهای مستقیم بود. طبق قرارداد pip، `is_direct` فقط Direct URL را مشخص می‌کند و `requested` نشان‌دهنده ورودی صریح requirements است. Resolver و Auditor و regressionها اصلاح شده‌اند؛ evidence قبلی به علت نداشتن فیلد `requested` قابل استفاده مجدد نیست. اجرای محلی تست‌ها، تولید evidence تازه برای CPython 3.12/3.13 و ممیزی مجدد هنوز pending است. CUI-104 همچنان BLOCKED است.

---
## 2026-12-18 — ComfyUI CUI-104 checkpoint ورودی resolver

در ComfyUI 0.46.4 پین‌شده، `pyproject.toml` وابستگی‌های PEP 621 را تعریف نمی‌کند؛ بنابراین `requirements.txt` منبع عملیاتی direct roots است و SHA-256 آن باید هویت ورودی resolver را مقید کند. شرط عمومی `requires-python >=3.10` و تنظیم Pylint روی Python 3.12، qualification مربوط به ABI نیستند. شواهد resolver باید CPython، pip، packaging، target tags، digest فایل roots، محیط پاک PIP و index policy صریح را ثبت کند؛ stable و nightly profile مستقل دارند و fallback ضمنی بین indexها ممنوع است. هنوز resolver روی target، lock، wheelhouse، SBOM، نصب آفلاین یا MPS qualification اجرا نشده است. CUI-104 همچنان BLOCKED است؛ جزئیات در بخش 16 گزارش ممیزی و بخش 12 قرارداد آمده است.

---

## 2026-12-18 — ComfyUI CUI-104 checkpoint قرارداد resolver

گیت بعدی CUI-104 اکنون resolution روی target واقعی و binary-only را الزام می‌کند. گزارش pip در حالت dry-run صرفاً evidence حل وابستگی است و lockfile محسوب نمی‌شود؛ lock مستقل canonical و مرحله acquisition با hash واقعی لازم است. README پین‌شده ComfyUI برای Apple Silicon، PyTorch nightly را توصیه می‌کند اما URL مربوط به index مخصوص macOS را تعیین نمی‌کند. راهنمای stable فعلی Apple و تفکیک Stable/Preview در PyTorch به‌تنهایی هیچ build را برای این نسخه ComfyUI تأیید نمی‌کنند. indexهای CUDA/ROCm برای macOS ممنوع‌اند. CPython 3.13/3.12 و stable/nightly تا اجرای resolver روی target و MPS روی سخت‌افزار فیزیکی باز هستند. هیچ resolver، wheelhouse، lock، SBOM یا نصبی اجرا نشده است. CUI-104 همچنان BLOCKED است؛ جزئیات در بخش 15 گزارش ممیزی و بخش 11 قرارداد آمده است.

---

## 2026-12-18 — ComfyUI CUI-104 direct dependency scope checkpoint

ممیزی Source پین‌شده ComfyUI 0.46.4، تعداد 28 direct requirement را پیش از بخش صریح non-essential شناسایی کرد؛ شش requirement بعد از آن marker به‌صورت پیش‌فرض وارد Base Runtime نمی‌شوند و نیازمند evidence در سطح capability هستند. Manager، مدل‌ها، workflowها و Custom Nodeهای کاربر خارج از Base Runtime باقی می‌مانند. `torch` و `torchvision` در Source بدون pin هستند و README پین‌شده برای Apple Silicon، PyTorch nightly را توصیه می‌کند؛ انتخاب stable/nightly باز است و باید build identity و artifact hash تغییرناپذیر داشته باشد. این فقط ممیزی دامنه Source است؛ resolver، دانلود wheel، lock، wheelhouse، SBOM، نصب آفلاین یا MPS روی سخت‌افزار فیزیکی اجرا نشده است. CUI-104 همچنان BLOCKED است؛ جزئیات در بخش 14 گزارش ممیزی و قرارداد نصب آمده است.

---

## 2026-12-18 — ComfyUI Bundled Runtime CUI-1 audit (PARTIAL; CUI-104 BLOCKED)

Target محصول اولیه `macOS 15+ / Apple Silicon (ARM64)` است. ABI candidate نخست CPython 3.13 (GIL-enabled) و candidate مقایسه‌ای/fallback، CPython 3.12 است؛ هیچ‌کدام هنوز lock نشده‌اند. README همان Source پین‌شده 0.46.4 این ترتیب را تأیید می‌کند، هرچند System Requirements جاری 3.12 را توصیه می‌کند و برای برخی Custom Nodeهای 3.13 هشدار می‌دهد. README پین‌شده برای Apple Silicon، PyTorch nightly را توصیه می‌کند؛ بنابراین wheel پایدار torch 2.15.0 فقط شواهد artifact availability است، نه نسخه تأییدشده ComfyUI. انتخاب stable/nightly و MPS باید روی دستگاه فیزیکی Apple Silicon ارزیابی شود؛ macOS VM/CI کافی نیست. ممیزی CUI-101/102/103/105 ثبت شده و بخش 12 گزارش ممیزی، reuse مستقیم ابزارهای Diffusers را رد می‌کند: builder و contract فعلی Diffusers به root requirements خودش و CPython 3.14.6+/cp314 مقیدند. فقط الگوهای عمومی آن‌ها می‌توانند در طراحی ابزار مستقل ComfyUI بررسی شوند. CUI-104 همچنان BLOCKED است تا resolver واقعی روی Target، closure کامل wheel-only، hash/provenance/license/SBOM، نصب network-disabled و startup/MPS probeهای محدود با شواهد سخت‌افزار واقعی انجام شوند. هیچ ComfyUI wheelhouse/lock/SBOM یا validation محلی تولید نشده است. منبع جزئیات: [گزارش ممیزی](roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md) و [قرارداد](protocols/COMFYUI_BUNDLED_RUNTIME_INSTALLATION_CONTRACT.md).

---

## 2026-12-18 — ComfyUI Bundled Runtime CUI-1 audit

The CUI-1 audit is documented in [docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md](roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md). Source acquisition is only an inert pinned-source downloader; Custom Node package acquisition is not Core Runtime installation. The existing managed Runtime lifecycle is reusable, but no ComfyUI installer/candidate/source-kind or installable Desktop catalog entry exists. No official ComfyUI OS/architecture/Python ABI target is established. CUI-104 dependency closure remains BLOCKED until a target is selected and its complete wheelhouse is resolved and audited. Runtime Manifest v2/Ed25519 is the intended trust architecture, but production key/configuration/endpoint inputs are not present; ComfyUI remains fail-closed. No new local validation is claimed. See the audit report and normative ComfyUI installation contract.

---

## 2026-12-18 — ComfyUI Bundled Offline Runtime contract registered

Registered `docs/protocols/COMFYUI_BUNDLED_RUNTIME_INSTALLATION_CONTRACT.md` as the normative contract and task plan for ComfyUI installation in Local AI Setup → Bundled Inference Engines. CUI-1 through CUI-5 cover target/dependency audit, offline bundle, Backend install lifecycle, Desktop integration and final acceptance. Implementation has not started; no local validation is claimed. Agreed execution model: assistant performs all repository inspection, code/documentation changes and commits directly on `main`; developer runs tests/validation locally and returns evidence tied to the exact SHA. Next task: CUI-1. See the contract for requirements and task IDs.

---

## 2026-12-17 — Batch H Reliability: strict Driver progress telemetry schema validated

The bounded Video Runtime observability contract now enforces an exact `driver_progress` projection: Driver component and identity, progress outcome, no reason code or duration, and exactly `progress_percent` plus normalized `progress_stage`. Percentages must be exact integers in 0–100; stages must be allowlisted. The original Driver callback remains unchanged, and invalid percentages are omitted from telemetry only. Source commit: `134c17c0e5d363fa266b9dcdb5f62eede67d3bc6`; regression commit: `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`. Developer-local validation at exact HEAD `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`: 65 tests and 23 subtests passed; Ruff, targeted compileall and repository-root diff-check passed. One non-failing AnyIO `CallSpec2` deprecation warning remains. This is a focused schema-validation PASS; Batch H / ADR-144 remains PARTIAL.

---

### Batch H Reliability checkpoint — readiness event contract alignment (2026-12-17)

- Synchronized the normative Video Runtime Observability Contract and ADR-144 with the existing strict `driver_readiness_resolved` schema.
- The contract now records the ready/blocked status, resolver outcome distinction, exact Driver/model/Runtime correlation, synthetic model-scoped request key, duration and privacy rules.
- Documentation-only correction; no production code or readiness behavior changed. Existing implementation validation: 65 passed, 17 subtests at `de140cc4f13f634d80a4bc1e73b58e453e0facd1`; the later formatter-only commit was not fully rerun at its own SHA.
- Batch H / ADR-144 remains PARTIAL.

### Batch H Reliability checkpoint — Driver readiness telemetry (2026-12-17)

- Added strict `driver_readiness_resolved` telemetry at the registered Driver readiness boundary, including Driver/model/runtime correlation, measured duration and bounded ready/blocked status.
- Readiness inspection does not dispatch inference; private exception details are not emitted.
- Developer-local focused validation after formatting: **65 passed, 17 subtests passed**; Ruff format/lint, targeted compileall and root `git diff --check HEAD~2..HEAD` passed at local HEAD `de140cc4f13f634d80a4bc1e73b58e453e0facd1`.
- Formatter-only commit `dd6d418370be25771295bab8ed0f6d6418259cd4` was pushed afterwards; no full rerun at that exact SHA is claimed. One non-failing AnyIO deprecation warning remains.
- Batch H / ADR-144 remains PARTIAL; model-backed inference, production Runtime/hardware qualification, external process/accelerator termination and universal model-family qualification remain unaccepted.

### Batch H Reliability checkpoint — Observer exception isolation (2026-12-17)

- Added focused execution-registry regressions for a telemetry Observer that raises during both successful and failing Driver executions.
- Developer-local validation at exact HEAD `3ec3fe4d54a19e69bdd026b6bee946ef8e983a5d`: 62 passed, 17 subtests; scoped Ruff/format, targeted compileall and repository-root `git diff --check` passed.
- The Observer contract is still synchronous. Exception isolation does not guarantee latency isolation or protect inference from a slow/blocking Observer.
- Batch H / ADR-144 remains PARTIAL; real model-backed inference, external process/accelerator termination and universal model-family qualification remain unaccepted.
## 2026-12-17 — Batch H Reliability validation checkpoint

Latest increment: timeout and external cancellation terminal telemetry regressions in the Video Generation execution registry. Source/test commit: `fa3fc7db0f6e7fabfd3e4c3fbaf8c7c8be1c504d`. Developer-local focused validation: **60 passed, 17 subtests passed**; scoped Ruff lint passed; two target files already formatted; targeted compileall completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. The supplied terminal output omitted both the exact local HEAD and repository-root `git diff --check`; neither is asserted. Acceptance is limited to Python timeout/cancellation classification and bounded telemetry. Batch H / ADR-144 remains PARTIAL.

## 2026-12-17 — Batch H Driver output-inspection identity propagation validation checkpoint

The registry now emits the strict driver_output_inspected event using the Driver ID already present in its request-correlated context; the redundant keyword that caused a duplicate-argument TypeError was removed. The Product-generation integration regression asserts the retained ID is engine-a-driver. Developer-local macOS validation after fast-forward to source commit 27f2a02cc1882602041da5be186e7404919537ee: 59 tests passed, 17 subtests passed; scoped Ruff passed; two files already formatted; targeted compileall and root diff-check completed without diagnostics. One non-failing AnyIO deprecation warning remains. Exact local checkout SHA was not printed. This is telemetry correlation validation only; Batch H / ADR-144 remains PARTIAL.

---

## 2026-12-17 — Batch H Driver output-inspection identity propagation checkpoint

The registry now passes the exact registered Driver ID into the strict `driver_output_inspected` event. A focused Product-generation regression asserts that identity is retained. Source/test commit: `00afcd050107b0522fcd20d5e5ad61064f443093`; duplicate-keyword correction: `27f2a02cc1882602041da5be186e7404919537ee`. Developer-local focused validation passed: 59 tests and 17 subtests; scoped Ruff and format checks passed; targeted compileall and root diff-check completed without diagnostics. One non-failing AnyIO deprecation warning remains. This is telemetry correlation repair only, not video-quality or model-family qualification. Batch H / ADR-144 remains PARTIAL.

---

## 2026-12-17 — Batch H Driver model/Runtime resolution event-schema validation checkpoint

The strict `driver_model_resolved` and `driver_runtime_resolved` projections are developer-locally validated: 23 focused tests and 17 subtests passed; scoped Ruff and the two-file format check passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. The exact local checkout SHA was not supplied, so no local SHA is asserted. This accepts the event-schema admission slice only; Batch H / ADR-144 remains PARTIAL and no Runtime readiness, real model inference, external process cancellation or universal family qualification is implied.

---

## 2026-12-17 — Batch H Driver output-inspection contract checkpoint

The observability schema now requires an exact, Driver-correlated inspection event projection. Decoded-frame events carry a positive exact-integer frame count; metadata-only events explicitly report decoder unavailability and cannot claim decoded frames. Local validation is pending. Source/test commits: 2efb12b9d3c68d53b0d74aa19b23d28578850fce, d5d78c50cc4611f0d03512b643f00b29e11eb321. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H ComfyUI process-host formatting checkpoint

The ComfyUI local process-host formatting correction is now present at `8c2fab762bee915285440b2d993acdfc709783eb`. Developer-local checks on the two process-host files passed: Ruff format (2 files already formatted), scoped Ruff (all checks passed) and `git diff --check` (no diagnostics). This checkpoint records static validation only; pytest and compileall were not rerun in this increment. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H execution lifecycle schema validation checkpoint

The four execution-registry lifecycle events now enforce strict projections for dispatch, completion, failure and cancellation, including exact attribute allowlists, bounded numeric values, event-specific outcomes/reason codes and Driver identity rules. The regression suite also confirms exact-integer semantics (booleans are not integers for this contract) and shared rejection of non-finite telemetry. Developer-local focused validation at `a76fb457b6cbd56be0b463468c7bd14c95a91363`: 105 tests passed, 19 subtests passed; one non-failing AnyIO deprecation warning; scoped Ruff, two-file format check, targeted compileall and diff-check passed. This is a focused observability/schema checkpoint; Batch H remains PARTIAL and no real model inference or universal family qualification is implied.

---

## 2026-12-17 — Batch H asset lifecycle schema validation checkpoint

The three transient asset lifecycle event types now enforce a complete, exact projection: asset-manager component, mandatory Driver identity, only an exact integer output byte count (>=16), and event-specific outcome/reason-code combinations. The publication-failure event preserves its dedicated schema error classification. Developer-local focused validation at `0c33502a6cfd78642b5f4f932f02fcd6cba2efa8`: 101 tests passed, 19 subtests passed, one non-failing AnyIO deprecation warning; scoped Ruff, two-file Ruff format check, targeted compileall and diff-check passed. Batch H remains PARTIAL; this is not evidence of real model inference or universal family qualification.

---

## 2026-12-17 — Batch H strict observability event-schema validation checkpoint

The runtime event schema now rejects incomplete or contradictory `driver_output_finalized` projections and requires stable failure-only payloads. Failed asset-publication events require a stable reason code and valid output byte count. Developer-local focused validation passed: 100 tests, 19 subtests; scoped Ruff, targeted compileall, final Ruff format check and diff-check passed. The test/static run preceded a formatting-only correction; the final format check was performed at `0c3fc97a696e9047b6f3fa97a787393b3cc36a3b`. Batch H remains PARTIAL; this does not establish process termination, real model inference or universal family qualification.

---

## 2026-12-17 — Batch H output inspection and asset lifecycle checkpoint

The execution registry observes accepted Driver inspection metadata while keeping AVI decoded-frame evidence distinct from MP4 container/timing-only inspection. The application-scoped Product service records transient asset registration, rollback and failure outcomes using request/runtime/model/Driver correlation. Source and regressions are committed; developer-local validation is pending. No perceptual-quality or full MP4 decode claim is made. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Reliability checkpoint

The sole VideoGenerationExecutionRegistry now emits bounded model-package and Runtime resolution events after valid projections from the exact registered Driver hooks. Events carry measured duration and explicit ready/blocked status. The event request_id field uses a synthetic model-scoped correlation key, not a generation Request ID. Focused regressions are committed; developer-local validation is pending. Output inspection and transient asset lifecycle remain open. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Driver Product-finalization observability checkpoint

The sole execution registry now records bounded, request-correlated Driver Product-finalization success/failure events. Success events include measured finalization duration and allowlisted output metadata; failure events contain stable reason categories only. The event records Product projection, not decoded-frame quality inspection. Source and regressions are committed; developer-local validation is pending. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H measured progress observability checkpoint

The execution registry records bounded progress events from existing Driver callback values without changing the original callback. Only measured integer percentages in 0..100 are emitted; stage labels are allowlisted and unknown labels are normalized to `other`. Regression source is committed and developer-local validation is pending. Resolve/readiness, output-inspection and transient asset lifecycle events remain outside this increment. Batch H remains PARTIAL. See ADR-144, UVG-01 and docs/protocols/VIDEO_RUNTIME_OBSERVABILITY_CONTRACT.md.

---

## 2026-12-17 — Batch H Reliability implementation checkpoint

The production FastAPI composition now wires one bounded in-memory Video Runtime event recorder into the existing sole Driver execution registry. Dispatch/completion/failure/cancellation events are therefore collected in-process without adding persistence or a public telemetry API. Composition regressions and invalid-event-payload failure-isolation coverage are added. Invalid telemetry is dropped without changing inference outcomes. Developer-local validation is pending; Batch H remains PARTIAL. See ADR-144, docs/protocols/VIDEO_RUNTIME_OBSERVABILITY_CONTRACT.md, UVG-01 and docs/history/VALIDATION_LOG.md.

---

## 2026-12-17 — Batch G Desktop Provider panel source repair: macOS validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `b453740` (source repair `cbbacf7`): `flutter analyze` reported **no errors**, 179 issues in total including one `unused_local_variable` warning (`lib/screens/native_inference_screen.dart:5211`), so the analyzer is not clean. The Provider panel, Driver policy, native inference service, preflight dialog and Conversation Timeline test files passed (**211 tests, All tests passed**). This supersedes the earlier "local validation pending" status. It is not an end-to-end Chat generation run; Desktop Chat acceptance and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Desktop Provider panel source repair (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`desktop/lib/screens/provider_panel.dart` had not parsed since `a8271d0e0` (2026-12-13): a patch step expanded `$'` inside a regular expression and pasted a second copy of the file tail there. Developer-reported `flutter analyze` showed the resulting errors. Commit `cbbacf736783a620c6d22c79a37268afdfef129c` removes the duplicate and restores the two hunks (ComfyUI video Provider registration, Active Provider `driver_id`) that had landed only inside it. No Dart toolchain was available to Claude, so `flutter analyze` and `flutter test` are pending. Earlier Desktop PASS entries covered other files and did not show that the application compiled. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G process-group termination: macOS focused validation PASS

Developer-reported macOS validation (Python 3.14.6, pytest 9.2.0) after fast-forwarding `main` to `f17bd63`: the process-group, Diffusers adapter, stable-diffusion.cpp adapter and transcoder test modules passed **29/29**, with one non-failing AnyIO `CallSpec2` deprecation warning. Source commit `fb9dfb7`. This supersedes the earlier "macOS pending" status. Accelerator-kernel release, descendants that create their own session, Desktop Chat acceptance and real model-backed qualification remain unproven. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G managed Wan/CogVideoX process-group termination

Cancellation or timeout of Wan (stable-diffusion.cpp), CogVideoX (Diffusers) and output transcoding now terminates the whole request-owned POSIX process group through `agent/inference/video_process_group.py`: SIGTERM, a bounded wait for every member (not only the leader), SIGKILL escalation, and leader reaping that a repeated cancellation cannot interrupt. Source commit `fb9dfb7a0ccdfa3b8d8629857db9cc7772560932`; focused tests passed on Linux, macOS validation is pending (see `docs/history/VALIDATION_LOG.md`). A descendant that creates its own session escapes the group. Release of accelerator kernels, ComfyUI-side execution, Desktop Chat acceptance and real model-backed qualification are not established. Batch G remains **PARTIAL**.

---

## 2026-12-16 — Batch G Product lifecycle integration status

The managed Wan, CogVideoX and ComfyUI Product lifecycle implementations are now split into family-specific Driver integration modules. Shared Product orchestration is transport-neutral and family-neutral; application-scoped `VideoGenerationProductService` owns bounded progress admission, Product dispatch/task waiting and transient Chat asset publication/rollback. Developer-reported macOS Backend validation at source commit `d54110a`: **561 passed, 216 subtests passed**, one non-failing AnyIO warning. Batch G remains **PARTIAL**: external inference-process termination, Desktop Chat acceptance, real model-backed outputs and production Runtime/model/accelerator qualification are not established. Details: ADR-144, UVG-01 roadmap and Validation Log.

---

## 2026-12-16 — Batch G Product progress admission ownership (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The application-scoped VideoGenerationProductService now owns the bounded progress-record admission policy, including its synchronization lock, 64-record capacity, terminal-only retention/eviction, duplicate Request ID protection and malformed-state fail-closed behavior. It reports a transport-neutral VideoGenerationProgressReservationError; the family orchestration adapter maps that domain failure to VideoGenerationProductError without introducing FastAPI dependencies. Wan and CogVideoX use the same service-owned admission path. Native ComfyUI's independent progress lifecycle is unchanged.

Added service-level regressions for invalid reservation bindings and retained active/unknown records, plus a mapping regression proving the typed service failure is translated without mutating the prior record. Existing capacity and terminal-eviction cases now exercise the application service directly.

Implementation commit: `bbdcf5847f1160191cdc82057c8241d26acb9dc7`. This is an ownership/lifecycle boundary increment, not a claim that the full family orchestration has moved into Driver implementations. Local pytest, Ruff, targeted compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No validation PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G bounded Product progress reservation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Wan and CogVideoX now share a bounded progress-record reservation helper. Duplicate active request IDs are rejected before any eviction; expired terminal records are pruned; capacity pressure evicts only terminal records. If all 64 slots are occupied by active or non-terminal records, the request fails closed with HTTP-mappable 429 VIDEO_PROGRESS_CAPACITY_REACHED. Malformed status values are never treated as evictable terminal state. Added regressions for full-active capacity, terminal-only eviction and duplicate preservation.

Source commits: 11d26c802f64c9dffea2411c238cad1ad32e34fa, 11965961517e3c3a0fd5cb082e36b5d2b3a762c6, 0df018420192d6c92596d38c775d729deb732e32. Test commit: 5588a086ad026ba5aec61141b3f00ca4b865a8e8.

This is source/static-review evidence only. Local pytest, Ruff, compileall and git diff --check have not been run for these commits. No validation PASS or real inference/runtime qualification is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G explicit Product request capabilities (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Removed the managed Product orchestration escape hatch to FastAPI/application state. `VideoGenerationProductRequestContext` now carries the validated execution registry, the application-owned progress-record mapping and the disconnect capability explicitly; Wan/CogVideoX orchestration reads those capabilities directly and no longer accesses `request.app.state`. Module-global default Product dependencies were removed, and both family orchestration entrypoints require the explicitly composed dependency bundle. The API adapter now captures application-scoped Product service and transient-asset adapters in the dependency closures while constructing the transport-neutral context.

Added context regressions for explicit registry/progress capabilities, missing or untyped capabilities, absence of an `app_state` escape hatch, and explicit dependency injection. Existing cancellation, progress, model/Runtime resolution, Wan transcoding, transient asset registration and Native ComfyUI paths were intentionally left behaviorally unchanged. Static source review confirms no `request.app_state`/`context.app_state` access or module-global default dependency remains in the managed orchestration module. This is not local test evidence: pytest, Ruff, compileall and `git diff --check` have not been run here. Developer-local validation is required; Batch G remains PARTIAL.

## 2026-12-16 — CU-J.4 operation target-binding reference hardening

The `operation_binding_v1` validator now enforces canonical 64-character lowercase SHA-256 reference suffixes, exact semantic/visual target-kind pairing, and bounded bundle-style application identifiers. Negative regressions cover malformed digests, mismatched kinds and invalid application IDs. Source/test commits: `ae5123b01cf1f154d7e63149c696af29cce4a47c`, `d2abee5ab4f398783d46014fa8777d82813e75b0`. Latest local validation is pending; production remains Launch/Focus only. CU-J.4 remains PARTIAL.

## 2026-12-16 — CU-J.4 developer-local validation at `e4a60a49424d045471b4b4db97497b7140b2b447`

Developer-reported: scoped Ruff passed; focused six-module pytest suite **128 passed, 49 subtests passed**, one non-failing AnyIO deprecation warning; targeted compileall had no diagnostics. The supplied command did not run `git diff --check` or print `git rev-parse HEAD`. Evidence applies to the pre-reference-hardening checkout. Live macOS/TCC and full Desktop↔Backend E2E remain open.

---
## 2026-12-16 — CU-J.4 latest implementation checkpoint

The ActionDescriptorSpec registration boundary has been hardened and regression cases committed: recognized risk classes only, non-empty exact parameter schemas, target parameter/schema consistency, and fail-closed validation of malformed tuple members before uniqueness checks. Production catalogue remains Launch/Focus only; candidate interactive Actions are not promoted. Source/test commits: `c315133b3c9dbf771cf61ef61e5e58a41d432914`, `a08e760bde8255494109911d03f883938400b221`, `95dceab7f5d14dd838d9964fb67f64250eef08b4`, `1990f7c85c15ea1fcff2972cf6f1db3181e7793a`. Local validation is pending. CU-J.4 remains PARTIAL pending local regression checks and live macOS/TCC plus Desktop↔Backend acceptance.
## 2026-12-16 — CU-J.4 validation checkpoint at `2f5092879f221b7c05a71e43184bd99f3171eadf`

Developer-reported local validation:
- Ruff: one remaining `TRY004` finding at the approved-text resolver guard (`ValueError`).
- Pytest across descriptor builder, Operation action admission, Operation action execution and macOS native input: **99 passed, 1 warning, 7 subtests passed** in 0.34s.
- `compileall`: no diagnostics.
- `git diff --check`: no diagnostics.

The resolver's unavailable state is a trusted dependency/configuration failure, not invalid caller input. Preserved the established `ValueError("approved_operation_text_resolver_unavailable")` contract and added a narrowly scoped `noqa: TRY004` rationale. Source commit: `d1c63fa37c3445b30e8e7405f571de12cede105d`. The updated Ruff result and current-checkout validation are pending; the 99-test result applies to the preceding checkout. CU-J.4 remains PARTIAL pending clean revalidation and live macOS/TCC plus full Desktop↔Backend E2E.

---

## 2026-12-16 — CU-J.4 validation regression and targeted correction (LOCAL RE-RUN REQUIRED)

Developer-reported validation at local HEAD `dcba5d2fc5a6399458add19e1b14fb91013a5dfb` found four Ruff F821/F841 findings in the execution test and two pytest failures: the semantic verifier test had lost its local `locator` fixture, and the approved-text resolver guard raised `TypeError` where the established test/API contract requires `ValueError`. The run otherwise reported **97 passed, 2 failed, 1 warning, 7 subtests passed**. `compileall` and `git diff --check` emitted no diagnostics; the supplied output ended at the expected checkout SHA.

Corrected the test fixture placement (restore the locator in the semantic verifier test; remove only the genuinely unused duplicate from the pre-dispatch test) and restored the resolver guard's `ValueError` contract. Source commits: `2d9c686379253612741c458c3fbda97ca3d97d52`, `912a4aee8ddc98d4ba395b4e8c0ee371bcfed6b9`, `6a3f849db16b4c6d2441761f4eeb600cc826e499`. Corrected-checkout Ruff and pytest have not yet been rerun. CU-J.4 remains **PARTIAL**.

---

## 2026-12-16 — CU-J.4 lint remediation status

The developer's broader Ruff run on local HEAD `70a376841621e690ddf64c819a1208c8ee182f32` reported 41 findings across the descriptor builder, admission, execution and execution-test files. Focused source/test cleanup is now on `main` (latest source commit `e93c5b2636e0088b5c7e6516df13f956a558d29f`): import and typing modernization, `datetime.UTC`, exception-type corrections, unused test-code removal and explicit rationale for fail-closed broad catches. Corrected-checkout local validation is pending. The 99-test integration result predates these edits. CU-J.4 remains PARTIAL; live macOS/TCC and full Desktop↔Backend acceptance are still open.

---

## 2026-12-16 — CU-J.4 broader integration test update

Developer-reported Backend pytest for the four CU-J.4 integration suites (descriptor builder, action admission, action execution, macOS native input): **99 passed, 1 AnyIO deprecation warning, 7 subtests passed** in 0.31s. Local checkout SHA was not provided. This adds local regression evidence beyond the previously recorded 28-test catalogue slice. Ruff, compileall, diff-check, live macOS/TCC and full Desktop↔Backend acceptance are not established by this run; CU-J.4 remains PARTIAL.

---

## CU-J.4 focused validation update — 2026-12-16

At local HEAD `508bdd04bfdb4ee14bbc23e0dfcb4af7055cc444`, developer-reported Ruff passed all four targeted files; focused pytest passed **28 tests, 1 AnyIO deprecation warning, 36 subtests**; targeted compileall and `git diff --check` were clean. This closes the immediate Ruff/style correction loop for the focused catalogue contract tests, but does not complete CU-J.4. Broader integration and live macOS/TCC plus Desktop↔Backend acceptance remain required.

---

## CU-J.4 exact Ruff whitespace correction — 2026-12-16

The remaining developer-reported Ruff I001 was traced to one excess blank line after the final stdlib import, not import ordering. Removed exactly that line in `02259ab9a8b8f43f32a5ecf9c3928c72d3166398`. Local revalidation is pending; CU-J.4 remains PARTIAL.

---

## CU-J.4 latest source correction — 2026-12-16

Two Ruff I001 findings reported by the developer were corrected on `main` in `8edb4d35f56f6dad3f4798d2e5e1fb1a2d432f05` and `a2b8c3d03312e00f804b86dfededa84e8e464c12`. The prior local run at `f1b7f8b66e7a1d737cb8f7f15e7faa3a52859c4c` had 78 focused tests passing, but Ruff failed on those two findings. Local validation of the corrected commits is pending; CU-J.4 remains PARTIAL.

---

## 2026-12-16 — CU-J.4 validation follow-up correction (LOCAL RE-RUN REQUIRED)

User reran Ruff after pulling `8939a7e`. It exposed two remaining import-order findings and a syntax regression in `test_computer_use_operation_action_runtime.py`: a prior automated formatting edit converted keyword arguments in a `_spec(...)` call into dictionary-style string keys. Corrected by restoring ordinary keyword argument syntax and fixing import grouping/order. Correction commit: `2e8c6558499ae032cbcb88933a298bdb40f6c3dc`. Previous 78 pytest passes remain valid for the pre-style-fix source only; the corrected checkout must rerun pytest, Ruff, and compileall before a pass can be recorded. CU-J.4 remains PARTIAL; interactive production actions remain gated.

---

## 2026-12-16 — CU-J.4 local validation feedback and Ruff follow-up (PARTIAL)

User-reported validation at local checkout of the preceding CU-J.4 descriptor-hardening commit: focused pytest suite completed with **78 passed, 1 warning, 42 subtests passed**; `compileall` completed without diagnostics. Ruff reported 11 findings across import ordering, a deprecated `typing.Mapping` import, two broad callback exception handlers, nested context managers, and fixture dictionary construction. The callback handlers intentionally remain fail-closed for backend-owned but potentially failing strategy callbacks; they now carry narrow BLE001 rationale suppressions rather than allowing callback exceptions to escape. Style fixes were committed in `2c4b4f11d9effbac0b013d50ac2753bbe8a4f843`, followed by a fixture syntax/format correction in `0909a1e8da4a5bf79f2c7004b03fdcae1ca3cf2c` and `c8b9a972876fa2f1d7f2d26fee0691b55747c0fb`. These follow-up changes have **not yet been locally revalidated**; do not record Ruff or post-fix pytest as passing. CU-J.4 remains PARTIAL and interactive production actions remain gated.

---

## 2026-12-16 — CU-J.4 reviewed semantic input descriptor hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The candidate semantic-input catalogue now declares fixed parameter values and enforces them during descriptor resolution. `PRESS_KEY` is constrained to the only implemented key, `tab`; unsupported keys fail before durable Action admission. The Operation proposal validator now limits semantic `CLICK` targets to `AXCheckBox`, matching the current native dispatcher and independent verifier rather than admitting `AXButton` targets that cannot be verified. The catalogue contract version is now v3. Production authorization remains launch/focus only; semantic click/key/text and visual click remain disabled pending the complete local and live macOS/TCC acceptance gates. Source commit: `a00634bcf8f6552c67f23d55eb6d52ff964c7b3f`. Local pytest/Ruff/compile validation is pending; no PASS is claimed.

---

## 2026-12-16 — CU-J.3 visual target geometry revalidation hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The resolver now rejects malformed nested capture geometry and invalid image/pixel dimensions before performing coordinate-scale calculations. Regression coverage includes zero-width, missing-key, NaN-origin and non-numeric-width frames and asserts no live-window callback occurs. Source/test commits: `22c30438daae9621179b322f276afc5e7f517aeb`, `4d4d50801d2b6bfa3fded2a8398202ac1ff879eb`. Local validation pending; CU-J.3 remains PARTIAL pending local checks and live macOS Retina/multi-display acceptance.

---

## 2026-12-16 — CU-J.3 focused local validation PASS (HOST ACCEPTANCE OPEN)

Developer-reported local validation at source HEAD `1bcd74e9ec1804b1eca3a5e160ad7b332cc5d59e`: focused pytest passed **47 tests / 7 subtests** with one non-failing AnyIO deprecation warning; scoped Ruff passed; targeted Python compileall, Swift type-check and repository-root `git diff --check` completed without diagnostics. This validates the focused source/regression slice only. Live macOS Retina/multi-display acceptance remains open; CU-J.3 remains **PARTIAL**.

---

## 2026-12-16 — CU-J.3 local validation status

Focused local pytest passed **47 tests / 7 subtests** on source HEAD `b68b8c0...`; targeted compileall and `git diff --check` completed without diagnostics. Scoped Ruff failed with 45 findings on that same HEAD. Follow-up lint cleanup is committed on `main` through `b60caef56a3d2a505bc6d9b4c78a886e777a181a`, preserving Python 3.10 compatibility; post-cleanup Ruff/pytest rerun is pending. CU-J.3 remains partial pending rerun, Swift type-check and live Retina/multi-display acceptance. See the CU-J roadmap and Validation Log.

---

## 2026-12-16 — Batch G exact Product builder ownership validation PASS

At source HEAD `b68b8c0bfde5ed3f781ad31af7e8f708c7ffd72c`, developer-reported focused Video Backend validation passed **131 tests**, scoped Ruff, targeted compileall and repository-root `git diff --check`. Product composition now rejects a payload builder unless it is bound to the exact registered Driver instance; regressions cover foreign-instance and free-standing callables. CU-J changes in the same pulled HEAD were not covered by this Video validation. The change tightens composition identity but does not complete Driver-owned lifecycle orchestration or qualify real model inference, production Runtime/model/accelerator combinations, underlying inference cancellation or universal compatibility. Batch G remains open; see ADR-144, UVG-01 and Validation Log.

## 2026-12-16 — CU-J.3 local test feedback correction (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

Developer-local focused pytest on the previous CU-J.3 commit reported 7 failures and 40 passes. Six failures were test-fixture contract drift: the tests uploaded visual evidence without first claiming the required one-shot capture attempt, despite the production VisualEvidenceStore correctly rejecting uploads without that owner-bound claim. The resolver test fixture now performs the exact claim before each intended successful upload. The remaining failure was a stale native-helper payload assertion; it now expects the coordinate-space version, display origin, per-axis backing scales and normalized pixel-center coordinates emitted by the adapter. No production authorization or evidence-store guard was weakened.

The failed run is recorded as **FAIL (developer-local)**. The corrected focused tests have not yet been rerun. Ruff, compileall, Swift type-check and live Retina/multi-display acceptance remain pending; no PASS is claimed.

---

## 2026-12-16 — Batch G managed Product composition validation PASS

At source HEAD `eadddd63d6976cd1ce42c8cafc4d7441fb641afa`, developer-local focused Backend validation passed **137 tests**, scoped Ruff, targeted compileall and repository-root `git diff --check`. Wan/CogVideoX strict Product payload builders are composed with trusted API lifecycle callbacks through the execution composition; the common managed route remains registry-dispatched and Native ComfyUI remains separate. This does not complete Driver-owned lifecycle orchestration or qualify real model inference, production Runtime/model/accelerator combinations, underlying inference cancellation or universal compatibility. CU-J changes in the same pulled HEAD were not covered by this validation. See ADR-144, UVG-01 and Validation Log.

## 2026-12-16 — CU-J.3 explicit coordinate-space binding (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The existing OperationTargetResolver now derives a versioned macOS Quartz global top-left coordinate transform from the exact capture evidence: display origin, independent per-axis backing scale, and pixel-center normalized coordinates. These fields are included in the visual target digest and revalidated before native dispatch. The existing Swift helper requires the complete transform, checks it against the captured frame/image dimensions, projects the normalized point into global display points, then retains its live window identity/topmost-window and unique AX checkbox checks. Negative display origins and independent X/Y scale are covered by a resolver regression. This does not promote arbitrary coordinate-only clicks or change the production Action catalogue.

Local pytest/Ruff/compile validation and live macOS Retina/multi-display acceptance are pending. No PASS is claimed. CU-J.3 remains partial until developer-local tests and host evidence are supplied.

---

## 2026-12-16 — Batch G registry-owned Product response identity validated

The managed Product execution registry now owns response `driver_id` binding: it validates any executor-supplied identity and attaches the exact registered Driver ID before returning. The API no longer mutates Product responses. A regression verifies identity binding when an executor omits the field. Developer-reported local validation at source HEAD `ee29001dd7f9427c0596f450f0a90e678299dd0c`: **125/125** focused Backend tests passed, scoped Ruff passed, targeted compileall completed, and repository-root `git diff --check` completed without diagnostics. This is response-contract validation only; API-level Wan/CogVideoX orchestration callbacks remain, and real inference/universal compatibility are not qualified. Batch G remains open.

## 2026-12-16 — Batch G Driver-owned Product request adapters validated

Wan and CogVideoX strict Product request payload schemas and their async Product adapter entrypoints now live in their Driver modules. Trusted Backend composition injects the existing family orchestration functions into those Drivers. The API no longer owns the family-specific payload model definitions or separate Product executor wrappers; generic registry dispatch remains, and Native ComfyUI stays separate. Developer-reported local validation at source HEAD `0201172a4c8233c4f33d63d77ad360d6064dcc36`: 124/124 focused Backend tests passed, scoped Ruff passed, targeted compileall completed, and repository-root `git diff --check` completed without diagnostics. The orchestration functions themselves remain API-level callbacks, so full Driver-owned orchestration is not yet achieved. Real inference and universal compatibility remain unqualified; Batch G remains open. See ADR-144, UVG-01 and `docs/history/VALIDATION_LOG.md`.

## 2026-12-16 — Batch G generic managed Driver Product dispatch

The managed Product route now delegates to the registered Product executor through `VideoGenerationExecutionRegistry`; it no longer contains Wan/CogVideoX Driver-ID dispatch branches. The registry enforces exact registered Driver binding, immutable adapter inputs, async execution and response binding. Composition binds executors before sealing. Wan/CogVideoX strict family adapters and legacy orchestration remain behind those executor bindings, while Native ComfyUI stays separate. Developer-reported local validation at `f4423ed4c7ae12d529b5b8444914e94360f904b1`: 124/124 focused Backend tests passed, scoped Ruff passed, targeted compileall completed, and root `git diff --check` completed without diagnostics. This is focused dispatch evidence only; real inference and universal compatibility remain unqualified. Batch G remains open.

## 2026-12-15 — Batch G Desktop inline-video initialization-error fallback (DEVELOPER LOCAL VALIDATION PASS)

The inline Conversation Timeline player now detects a controller-reported initialization error after `initialize()` and enters the existing preview-unavailable path, preserving Save / Open and cleaning staged resources. Developer-local validation passed **36/36** focused widget tests; targeted Flutter analysis reported **No issues found**; Desktop `git diff --check` emitted no diagnostics. No formatter run is claimed. Source/test commits: `13ebdde9ce87a4298470ba152c5ba14261fda7ed`, `eb009a10a6a213a4e4fc7df17f78d0ca4dce455a`. This does not establish native codec playback, live ComfyUI inference or universal model-family compatibility. See ADR-144 Product protocol and Validation Log.

---

## 2026-12-15 — Native ComfyUI phase visibility and polling lifecycle (DEVELOPER LOCAL VALIDATION PASS)

The conversation-bound native workflow progress projection and Desktop phase display are locally validated. Backend focused API tests passed **33/33**, targeted Ruff lint passed, and Ruff format check reported **2 files already formatted**. Desktop focused service/screen tests passed **40/40**, targeted Flutter analysis reported **No issues found** across four files, and `git diff --check` emitted no diagnostics. Dart formatter was run and changed three of the four target files; no separate formatter-stability check is claimed. The follow-up Timer lifecycle correction is commit `321d3ef857b7c1a50a4400f1b24e87564f68e3cf`. The initial two-test pending-Timer failure and its correction are documented in Validation Log. These tests do not establish live ComfyUI inference, percentage/node-level progress or universal model-family compatibility.

---

## 2026-12-15 — Native ComfyUI execution phase visibility (DEVELOPER LOCAL VALIDATION PASS)

The user-owned Native Product API exposes an authenticated, conversation-bound read-only progress projection for each request. It reports lifecycle status and coarse phase without exposing graph data, request fingerprints, cached response payloads or asset bytes. Desktop polls through its screen-owned HTTP client; polling failure does not fail execution. Backend focused API tests passed **33/33**, targeted Ruff lint passed and Ruff format check reported **2 files already formatted**. Desktop focused service/screen tests passed **40/40**, targeted Flutter analysis reported no issues, and repository diff-check emitted no diagnostics. The polling Timer correction and formatter details are recorded in Validation Log. This is phase visibility only, not node-level or percentage progress, and does not establish live ComfyUI inference or universal model-family compatibility. See ADR-144 and Backend Testing.

---

## 2026-12-15 — Native ComfyUI workflow API validation PASS

The native Product API exception-handling correction and final Ruff formatting synchronization are now developer-locally validated: focused API tests **31/31 passed**, targeted Ruff lint passed, and all six targeted files are Ruff-formatted. Pytest emitted one non-failing AnyIO `CallSpec2` deprecation warning. Relevant commits: `4d31775ce42d2505b8119c51b81691354eaeb4a6`, `e6c7234ade5f39be2f294bb39af0d1c47789899a`, `1c6c2e81eaba5852ec064d041c91ed0c0dbc21f9`, `235a7c534a0d5935c018a234abee92884a3be12d`. This focused API validation does not establish live ComfyUI inference or universal model-family compatibility. See Backend Testing and Validation Log.

---

## 2026-12-15 — Batch G Desktop stale ComfyUI binding recovery (DEVELOPER LOCAL VALIDATION PASS)

Desktop now consumes the Native Product binding_state enum, differentiates a lost Trusted Local process from an unconfigured Product, and clears prior consent after a verified-to-lost transition. Reattachment requires a fresh explicit Trusted Local acknowledgement. Service and screen regressions cover lost/unknown status and the reattach consent cycle. Commits: `5c6e7b04c835f40a7ca5dd7ce70fb0cbad54a265`, `f1a9bbe113d6306b30b7ac3514c0bdc8e178b9d2`, `d5ddc52764e7dda7b578ecbf1d05cdb0a6b5ff3b`, `8165e8782f2480e351165696774170cc12916e39`. Developer-reported validation passed 37/37 focused service/screen tests; targeted Flutter analysis reported no issues, formatter check reported 4 files / 0 changed, and repository-root diff-check emitted no diagnostics. See ADR-144 Product protocol, Desktop Testing and Validation Log.

---

## 2026-12-15 — Batch G Trusted Local ComfyUI stale-binding recovery (DEVELOPER LOCAL VALIDATION PASS)

Native ComfyUI Product status now revalidates the user-owned PID/listener binding and reports stale bindings as unavailable. Explicit reattachment can replace a stale binding only when no workflow is running; the previous MYAGENT HTTP client is closed without stopping the user-owned ComfyUI process. Regression tests cover lost/verified status, stale reattachment and the running-execution guard. Source: 2172793cb3f184e1c051f3432a83d0170e0cbbb4; tests: 188f0253d2418f9fb902e78a6124cbea52afee64, 10111aa724bd6640de409ddc1a50b59b62af8479. Developer-reported Backend validation passed 33/33 focused Product API tests, including stale-binding and detach regressions; targeted Ruff, compileall, format check and repository diff-check passed. See ADR-144 Product protocol and Backend Testing.

---

## 2026-12-15 — Inline Conversation video playback controls (DEVELOPER LOCAL VALIDATION PASS)

The inline video playback control regression passed all **35/35** focused Conversation Timeline widget tests after replacing the scrubber with a keyed Material Slider. Targeted analysis reported no issues; formatter dry-run reported 0 changed after formatting. Coverage includes Play/Pause callbacks, 75% seek callback and time-label update, long-duration formatting and resource cleanup. The callback-level test does not establish physical pointer dispatch or native codec playback. The two target Dart files were modified by local formatting and their commit status is unconfirmed. See Desktop Testing and Validation Log.

---

## 2026-12-15 — Inline video seek control correction (LOCAL REVALIDATION PENDING)

A local run found that the VideoProgressIndicator scrub gesture was not dispatched in the current widget-test surface (34 tests passed, one seek assertion failed). The control now uses a keyed Material Slider wired to VideoPlayerController.seekTo; the regression invokes the Slider callback and verifies the updated elapsed-time label. Source/test commits: 5bbe0402eb6e59f3417e771b70ab891ed1ff5349, be196609714543592723a20998d7ac5f967035b8. Focused Flutter test, targeted analysis, formatter stability and root diff-check on the correction remain pending. This is callback-level widget evidence, not physical pointer or native codec validation.

---

## 2026-12-15 — Inline video playback regression harness follow-up (REVALIDATION PENDING)

The second local run showed pointer hit-testing still failed for the Play/Pause control despite using its stable key. The widget regression now invokes the rendered `IconButton.onPressed` callback directly to test UI-to-controller behavior without relying on pointer hit testing. The fake controller's `dispose` calls `super.dispose()` to satisfy notifier lifecycle semantics. Correction commit: `c12023d3a759ca6a8be4dd5b7f2bd679ff3112d0`. Local focused test/analyze/format/diff-check remain pending.

## 2026-12-15 — Inline Conversation video playback test correction (REVALIDATION PENDING)

The developer-local run exposed a test-harness issue: tooltip-based taps did not hit the Play/Pause button and the fake controller's `dispose` override triggered a targeted analyzer lint. The regression now taps the button's stable key and narrowly suppresses `must_call_super` on the fake's intentionally non-native disposal override. Test correction commit: `24f2d8449f3b4dab1b79264711d2b7c75f425d32`. Re-run local focused tests/analyze/format/diff-check before acceptance; no PASS is claimed.

## 2026-12-15 — Inline Conversation video playback controls (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

Conversation Timeline now displays elapsed and total video duration, including HH:MM:SS formatting for clips at least one hour long. Widget coverage was added for Play/Pause, timeline seeking, duration formatting and resource cleanup using an injected fake controller. Commits: source `30b982a0ae34cf6486779d74803689b65d9451f1`, tests `5552fa8845d070dbf6458d660e71abbe8b503381`. Local Flutter test/analyze/format/diff-check remain pending. This is Desktop control-surface evidence only, not native codec or model-family runtime qualification.

## 2026-12-15 — Inline video staging fallback regression (DEVELOPER LOCAL VALIDATION PASS)

The optional `videoFileWriter` test seam now propagates through the conversation timeline and intermediate video asset card into the inline player. Production retains the default flushed file write. Developer-reported local validation on the corrected working tree: focused conversation timeline widget tests **33/33 passed** and targeted Flutter analyze reported **No issues found**. Dart format ran and changed two targeted files; root `git diff --check` showed no diagnostics. The formatter changes' final working-tree/commit status is not confirmed. Source correction commit: `25a9dc310ca84367aa87c5b6c16dbb845e5fb81e`. See Desktop Testing and Validation Log.

---

## 2026-12-15 — Inline video staging writer dependency propagation correction (LOCAL REVALIDATION PENDING)

The first local validation of the inline video staging fallback regression exposed a compile-time gap: `_ConversationVideoAssetCard` did not receive the optional `videoFileWriter` passed by `ConversationTimeline`. The dependency is now forwarded through the intermediate card to the inline player (source commit `25a9dc310ca84367aa87c5b6c16dbb845e5fb81e`). Production's default file-write behavior is unchanged. The reported revision failed focused Flutter test and analyze; corrected-revision local rerun is pending. See `docs/desktop/DESKTOP_TESTING.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-14 — Batch G native ComfyUI output registration rollback

The user-owned native ComfyUI Product API now removes transient Image/Video assets already registered by a request when a later output registration fails. Rollback is request-scoped, ownership-checked per asset, reverse-ordered and best-effort without masking the primary failure. Image and Video asset managers expose exact-owner single-asset release operations. Developer-reported local validation: focused API 28/28, image manager 24/24, video manager 13/13, wildcard ComfyUI 251/251; targeted Ruff, compileall, formatter check and diff-check passed. The focused suites overlap with the wildcard suite. This does not establish live ComfyUI inference or universal model-family compatibility. Details: `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md`, `docs/backend/BACKEND_TESTING.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G native ComfyUI request-body boundary hardening (LOCAL VALIDATION PASS)

The native workflow execute endpoint now bounds the HTTP request body before JSON/Pydantic parsing, including streamed bodies without a declared length. It validates JSON content type and length syntax and rejects oversized bodies, duplicate JSON keys and non-standard JSON constants with stable API errors. The change hardens transport parsing without constraining user-owned native graphs, models, nodes or dependencies. Developer-reported local validation passed 26 focused API tests and 249 ComfyUI tests; targeted Ruff, compileall and repository diff-check passed. This does not establish live inference or universal model-family compatibility. Details: ADR-144 protocol and `docs/history/VALIDATION_LOG.md`.



## 2026-12-14 — ComfyUI video output lazy retrieval

The Desktop native ComfyUI output card defers video asset-byte retrieval until explicit Export; image retrieval remains eager for preview. Video export has preparing and retryable error states, and the screen checks liveness after retrieval before opening the save flow. Developer-reported validation passed all 15 focused workflow-screen tests; formatting and repository diff-check were clean. Targeted analysis reported three informational control-flow-brace lints and no errors or warnings. This does not establish live ComfyUI inference or universal model-family compatibility. Detailed evidence: `docs/history/VALIDATION_LOG.md`.
## 2026-12-14 — Batch G ComfyUI transcript publication recovery (DEVELOPER LOCAL TEST PASS; FORMAT COMMIT PENDING)

Desktop distinguishes failed transcript append from failed Conversation refresh after a successful append. Publication retries preserve the completed execution and reuse its Request ID; concurrent attempts are guarded. Refresh-only retry does not append another marker or re-execute ComfyUI. Developer-reported validation: 15/15 focused Widget tests passed; analyzer reported zero errors/warnings and five info-level lints; formatter dry-run and root diff-check were clean. The formatter changed `comfyui_workflows_screen.dart` locally; that formatting delta still needs a dedicated commit. See ADR-144 Product protocol, Desktop Testing and Validation Log.

## 2026-12-14 — Batch G User-owned ComfyUI process detach lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A detach action now releases MYAGENT's binding to a user-owned Trusted Local ComfyUI process without stopping that process. Backend serializes detach with execution admission, refuses while a workflow is running, closes only its execution client, clears the binding and reports Product unavailable. Desktop exposes detach only for the user-owned Trusted Local mode, clears the previous Trusted Local acknowledgement and returns to the attach flow after status refresh. Injected/non-user-owned Product services cannot be detached through this endpoint. Local validation is pending; see the ADR-144 Product protocol and Validation Log.

## 2026-12-14 — Batch G Desktop native ComfyUI workflow cancellation control (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop adds an explicit Cancel workflow action during native execution. It closes the active request HTTP client to propagate a disconnect to the Backend cancellation path, then replaces the client for future asset retrieval and requests. It does not terminate the user-owned ComfyUI process. Late results are suppressed from Chat publication. Focused widget regression added; local Flutter validation pending. See ADR-144 Product protocol and Validation Log.

## 2026-12-14 — Batch G Desktop task-bound ComfyUI asset validation (FOCUSED LOCAL VALIDATION PASS)

The Desktop service rejects native ComfyUI output metadata when its media type does not match the requested task: image permits PNG/JPEG/WebP; video permits MP4/AVI. Developer-reported post-format validation passed 15 focused Flutter tests and targeted analysis reported no issues. Both changed Dart files were formatted and committed as `5b71398c3489602a9a2c0e5e2e0891394f7460d6`. No post-format diff-check result was supplied. This is response-contract validation, not live inference or model-family qualification. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G Desktop task-bound ComfyUI asset validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop now rejects a native ComfyUI execution response when an asset's declared media type does not match the requested task: image permits PNG/JPEG/WebP; video permits MP4/AVI. Added cross-task mismatch regressions. Source commit `5ca7f976af702601e6fca840d182b18ec5c85997`; test commit `c7b022c829018de1bddc3c36100308d24b0eaf92`. The protocol, Validation Log and Changelog are synchronized. Developer-local Flutter test/analyze/format and repository diff-check are pending. This is Desktop response-contract validation, not model-backed inference or model-family qualification.

## 2026-12-14 — Batch G TCP disconnect regression synchronization correction (VALIDATION PENDING)

Initial developer-local validation found a test race (18 focused tests/1 failure; 241 ComfyUI tests/1 same failure) and Ruff I001. The fake child cancellation event can precede the parent's terminal progress update. The regression now waits with a bounded deadline for the terminal record; imports are regrouped. Compileall and root diff-check were clean in the initial run. Corrected rerun is pending; production API unchanged.

## 2026-12-14 — Batch G Uvicorn TCP disconnect integration regression (SOURCE COMMITTED; VALIDATION PENDING)

Added a real loopback TCP → Uvicorn → FastAPI regression for the native ComfyUI workflow endpoint. It closes the client connection while fake execution is blocked and checks child-task cancellation plus terminal `client_disconnected` state. Source commit: `0ee7730f89f36c7d74f465337c7dbcdc1186ea75`. Developer-local Backend tests, Ruff, compileall and diff-check remain pending. This is not Flutter-to-Backend E2E, live ComfyUI inference cancellation or model-family qualification. See ADR-144 and Validation Log.

## 2026-12-14 — Batch G ASGI disconnect propagation regression PASS

Developer-reported local validation passed 17 focused native workflow API tests and 240 ComfyUI Python regression tests; targeted Ruff passed and compileall/root diff-check emitted no diagnostics. The in-process ASGI 3 regression delivers `http.disconnect` during blocked fake execution and verifies HTTP 499, child-task cancellation and terminal `client_disconnected` state. Source commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`. Real Desktop TCP disconnect and live ComfyUI cancellation remain unverified.

## 2026-12-14 — Batch G ASGI disconnect propagation regression (SOURCE COMMITTED; VALIDATION PENDING)

Added a FastAPI ASGI-stack regression that emits `http.disconnect` while fake ComfyUI execution is blocked and checks HTTP 499, child-task cancellation and terminal `client_disconnected` state. Commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`. Local Python validation pending. This is in-process ASGI protocol coverage, not live Desktop TCP propagation or real ComfyUI runtime cancellation.

## 2026-12-14 — Batch G Backend disconnect-branch regression PASS

Developer-reported local validation passed 16 focused native workflow API tests and 239 ComfyUI Python regression tests; targeted Ruff passed and compileall/root diff-check emitted no diagnostics. The direct `Request.is_disconnected()` regression verifies cancellation of the blocked execution child task, HTTP 499 and terminal `client_disconnected` state. Test commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`. This is controlled endpoint-level disconnect evidence only; live Desktop-to-ASGI socket propagation and real ComfyUI inference cancellation remain unverified.

## 2026-12-14 — Batch G Backend disconnect-branch regression (VALIDATED PASS BELOW)

Added a deterministic route-level regression for the Backend's explicit `Request.is_disconnected()` branch. It triggers disconnect while the ComfyUI execution child task is blocked and checks child cancellation, HTTP 499 and terminal `client_disconnected` state. Commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`. Python focused/regression validation is pending. This is not a real socket-level Desktop-to-ASGI test or proof of stopping a live ComfyUI inference.

## 2026-12-14 — Batch G Desktop ComfyUI asset transport lifecycle PASS

Developer-reported local validation passed all 11 focused ComfyUI workflow-screen widget tests, including pending image asset GET, video asset GET and workflow POST client closure on screen disposal. Targeted Flutter analysis reported no issues and repository-root diff-check emitted no diagnostics. Video disposal regression commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. Exact local HEAD SHA was not supplied. Acceptance is limited to Desktop widget-level client ownership/disposal; live Backend disconnect-to-ASGI cancellation and ComfyUI runtime interruption remain unverified.

## 2026-12-14 — Batch G ComfyUI video asset-disposal regression (VALIDATED PASS BELOW)

Added a direct Desktop widget regression for disposing the ComfyUI Workflows screen while a native video asset GET is pending. The test selects Video and verifies closure of the screen-owned client used for `/api/v1/video-generation/assets/{asset_id}`. Test commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. Focused Flutter test/analyze and root diff-check are pending; the preceding 10-test PASS does not include this newly added test.

## 2026-12-14 — Batch G Desktop ComfyUI transport lifecycle validation PASS

The ComfyUI Workflows screen now uses its screen-owned HTTP client for both default native workflow dispatch and default output image/video asset-byte retrieval. Disposing the screen closes the client while either request is pending. Developer-reported local validation passed all 10 focused workflow-screen widget tests, targeted Flutter analysis reported no issues, and repository-root diff-check was clean. Implementation/test commits: `42bf4f79186cc05d6d072cdd20f0050c49beff0f`, `cea72f5f0756b193975e5dec3f5f14d647650936`. Exact local HEAD SHA was not supplied. This is Desktop widget-level transport lifecycle evidence only; live Backend disconnect-to-ComfyUI cancellation and model-backed inference remain unverified. Next inspection candidate: add direct screen-disposal coverage for the video asset route; current pending-asset screen regression uses the image route.

## 2026-12-14 — Desktop ComfyUI output-asset transport lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Default native output asset-byte retrieval now uses the screen-owned HTTP client, so disposal closes in-flight asset GET requests. Added a widget regression for this lifecycle boundary. Source/test commits: `42bf4f79186cc05d6d072cdd20f0050c49beff0f`, `cea72f5f0756b193975e5dec3f5f14d647650936`. Local Flutter validation pending; see Validation Log and Desktop Testing.

## 2026-12-14 — Desktop ComfyUI disposal regression (LOCAL VALIDATION PASS)

Developer-reported post-cleanup validation: 9/9 focused Flutter widget tests passed, targeted analyze reported no issues, and repository-root diff-check was clean. The screen-owned HTTP client disposal regression is accepted at the focused widget/static validation level; live Backend disconnect cancellation and model-backed ComfyUI execution remain unverified. See Validation Log and Desktop Testing.

## 2026-12-14 — Desktop ComfyUI disposal regression (WIDGET PASS; POST-CLEANUP VALIDATION PENDING)

Developer-reported focused Flutter suite passed 9/9, including the disposal regression. Analyzer reported one redundant `dart:typed_data` import, removed in `e2a059d66ffadff4cb53d339f8a1eae8255ed45e`; post-cleanup test/analyzer/diff-check rerun remains pending. See Validation Log and Desktop Testing.

## 2026-12-14 — Desktop ComfyUI disposal regression: initialize local auth in test (REVALIDATION PENDING)

The fourth local run failed at the five-second request-start wait; analyzer and root diff-check passed. The test already supplied a conversation ID. The actual missing precondition was local backend authentication: `LocalBackendAuth.headers()` throws before MockClient dispatch if the native-host token is uninitialized. Test commit `2c7b955e107ac761905fd6f2327201d4f0492d4b` mocks the MethodChannel token and initializes auth. Local Flutter rerun is pending; disposal behavior is not yet accepted.

## 2026-12-14 — Desktop ComfyUI disposal regression: real-time wait correction (REVALIDATION PENDING)

The third local widget-test run again timed out after ten minutes; targeted analyzer passed. The five-second future timeout was ineffective under Flutter fake async because its clock was not advanced while awaiting the request-start signal. Test commit `de58577f482512c4b41d437eb629a000cb5c447d` moves that wait into `tester.runAsync` for a real-time bound. Whether the HTTP request starts and whether disposal closes the active client remain unverified; local rerun is required.

## 2026-12-14 — Desktop ComfyUI disposal regression: second timeout correction (REVALIDATION PENDING)

The second local rerun timed out waiting for the mock request-start signal. The regression now ensures the Execute action is visible after scrolling, asserts it is enabled and bounds the start wait to five seconds. Source test commit: `6eccc34047b33b835f653a94662a1ec5cf29a0e7`. Flutter rerun pending; prior failures retained in Validation Log.

## 2026-12-14 — Desktop ComfyUI disposal regression timeout diagnosis (REVALIDATION PENDING)

The local widget-test rerun exposed a test-harness deadlock: `pumpAndSettle()` waited on the indeterminate progress animation while the test intentionally held the execution HTTP response open. The regression now uses a single frame pump and an explicit request-start signal before disposing the screen. Test correction: `5b390f0eea7ece2961157e74e26a943667c8308c`. Developer-reported analyzer passed with no issues and diff-check was clean; the corrected Flutter test has not yet been rerun. See Validation Log, Changelog and ADR-144.

## 2026-12-14 — Batch G native ComfyUI execution idempotency (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The user-owned native workflow execute API now fingerprints task, canonical graph, ordered output-node IDs, conversation and timeout under each request ID. Successful exact retries replay cached asset metadata without duplicate inference or asset registration; conflicting reuse and duplicate active/terminal attempts fail closed. The in-memory ledger is capped at 64 entries, with request-ID tombstones retained up to six hours and successful response replay limited to the shortest transient Chat asset TTL (currently 15 minutes). It is process-local and not durable across Backend restart. Source commits: `50dde4488ce93a1d00d0cb97452a3f613f276d3c`, `e725076df633117833ed885a42f04fce3adc177c`, `2c56492b5a492d2c466801ea25000fa706812305`, `f703df1846a0df0f28c8f96ae2a0ec05d27b9ad1`. Desktop accepts HTTP 200 replay responses. Local validation pending; see `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-13 — ADR-147 user-owned ComfyUI architecture (APPROVED; IMPLEMENTATION IN PROGRESS)

ComfyUI is the shared execution engine for user-selected image and video workflows across model families. Model weights, model/catalog selection, workflow graphs, Nodes/Custom Nodes and their dependencies are user-owned choices; MYAGENT must not impose an app-owned model-family/template/node allowlist on this path. MYAGENT remains responsible for bounded local API transport, lifecycle/cancellation, output integrity and its own Workspace boundary. Trusted Local Custom Node execution is explicit opt-in and runs with the user's local privileges without OS sandbox, egress denial or filesystem confinement.

The first implementation increment enables the Trusted Local Custom Node opt-in through the launch plan and local Driver composition. Developer-local validation passed: 6 launch-plan tests, 8 local-host tests, 15 process-supervisor tests and 201 ComfyUI wildcard tests; targeted Ruff, compileall and root diff-check also passed. The focused test suites overlap with the wildcard suite. The existing app-owned workflow-template execution gate and T2V-only product API remain transitional and are the next migration targets. Canonical decision: docs/03_ARCHITECTURE_DECISIONS.md ADR-147; ADR-144 amendment: docs/architecture/ADR-144-universal-video-model-family-drivers.md.

## 2026-12-13 — Batch G / ADR-144 workflow-catalog ownership gate — ACCEPTED

Source: `a63d82196809be689a36815c183c2ab2a0e2c03b`. Developer-reported local validation: 9 lifecycle tests and 201 ComfyUI tests passed; targeted Ruff passed; compileall and root diff-check completed without diagnostics. Runtime Extension state-store and Managed Runtime release-composition warnings appeared, but the lifecycle suite exited successfully. Exact local HEAD SHA was not supplied; see `docs/history/VALIDATION_LOG.md`.

The ComfyUI workflow-template catalog is now registered once before lifecycle startup, and both composition paths require object identity with that registered catalog. Missing, duplicate, late, or mismatched registration fails closed. This is a composition-ownership gate only: production Release catalogs, Runtime activation, model/artifact inventory, model-backed inference and native OS isolation remain open.

## 2026-12-13 — Batch G / ADR-144 workflow-template admission gate — ACCEPTED

The ComfyUI Product Composition gate now requires an eligible versioned `video` / `text_to_video` workflow template and successful resolution of its required node-package closure before building/registering the Driver. An empty or unusable template catalog remains fail-closed. Developer-local validation was reported on `dec3aceeb31bd36918ce275b0c63f45f648b5e2b`: 7 lifecycle tests and 201 ComfyUI tests passed; targeted Ruff, compileall and diff-check passed. Exact commands and warning context are recorded in `docs/history/VALIDATION_LOG.md`.

This increment does not establish populated production workflow/package catalogs, real Runtime registration, managed model/artifact inventory, model-backed inference or native OS isolation. The broader ADR-144 integration remains incomplete.

## 2026-12-13 — Batch G / ADR-144 ComfyUI Product Integration — ACCEPTED

The product-composition integrity increment is developer-validated on `9ac492007f2288942e94f4867c324c86200a6a01`: 6 lifecycle tests, 3 ComfyUI API tests and 201 ComfyUI wildcard tests passed; targeted Ruff, compileall and diff-check passed. See `docs/history/VALIDATION_LOG.md` for exact commands and scope.

Acceptance is limited to the atomic Driver + request/readiness resolver composition gate. It does not mean full ADR-144 production integration is complete: real Runtime configuration/registration, model/artifact inventory, versioned workflow and node-package catalogs, model-backed inference and native OS isolation remain outstanding. Keep generation fail-closed until those capabilities are implemented and qualified.
## 2026-12-13 — Batch G / ADR-144 ComfyUI Product Integration — ACCEPTED

The Backend release-composition boundary now treats ComfyUI Driver registration and its Provider/API bridge as one product capability. Both supported ComfyUI composition hooks require an application-owned model/Runtime request factory and readiness resolver before registering the Driver; the hooks publish those callbacks only after successful Driver registration. The generic video Driver registration hook rejects direct ComfyUI registration so it cannot bypass the complete product composition. This does not invent or populate Runtime identities, model records, workflow templates or node-package catalogs, and it does not enable generation by default.
## 2026-12-13 — Current Batch F / ADR-144 checkpoint

The universal ComfyUI video Driver, opt-in composition seam and direct Trusted Local Python process host are source-implemented. The developer has now reported local validation on `831e8a743fb32e176bb6ebd895e45592850afc0a`: 5 local-host tests, 15 process-supervisor tests and all 192 ComfyUI tests passed; targeted Ruff passed; targeted compileall completed without diagnostics. See `docs/history/VALIDATION_LOG.md`.

**Current implementation boundary:** the local Python host can launch and own a configured ComfyUI process in Trusted Local mode, but it is not automatically composed into Backend startup. The native XPC service remains fail-closed. Production model/template/node-package catalogs are not populated, so the universal Driver is not registered by default and model-backed ComfyUI image/video generation is not yet available. Trusted Local makes no OS sandbox, network-egress or filesystem-isolation claim.

**Next bounded work:** wire an explicit local ComfyUI Runtime configuration into Backend startup and the existing Driver registry, then add a real, versioned core-node workflow/template and managed model record for a locally supplied compatible model. Do not invent local paths, weights or model availability; keep generation unavailable until those exact inputs are configured and validated.


## 2026-12-13 — ADR-144 ComfyUI video Driver production composition seam (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the release-owned Backend composition bridge for the universal ComfyUI video Driver. It binds workflow execution to the exact process supervisor, validates Runtime launch identity and loopback endpoint provenance, requires the release node-admission catalog, and closes the supervisor on shutdown. The registration hook is opt-in and does not run by default because the native XPC Host and production model/template/package catalogs are not yet qualified. Source commit: `2acb927045c63b5af4505c487e990ff2defd9e19`. Local validation is pending.

## 2026-12-13 — XPC peer PID cross-check added; local rerun pending

The test-only XPC client now captures the peer PID from the same `NSXPCConnection` that returned probe evidence and requires it to match the service-reported PID before Security.framework code-signature validation. This uses public Foundation PID metadata, not an audit token and not a PID-reuse-proof process-incarnation binding. The prior developer-local run passed the preceding PID-based probe, but predates this increment. Rerun the dedicated Release XPC orchestration before accepting the new check. Network denial, filesystem confinement, child inheritance and sandbox-attributed denials remain unqualified; all production ComfyUI capabilities remain fail-closed.

## 2026-12-13 — Batch F Release XPC orchestration result and next identity gate

Developer-reported `run_comfyui_isolation_tests.sh` output completed with **TEST SUCCEEDED** and **ARCHIVE SUCCEEDED**. Both test and production XPC bundles passed strict signature verification and designated-requirement checks. Signed `Info.plist` metadata and the clean probe-enabled Release/production entitlement and identity metadata comparisons reported PASS. This accepts the live XPC identity/AF_UNIX smoke-test and signature-comparison slice only; it does not prove network denial, filesystem confinement, child inheritance or sandbox-attributed denials.

A follow-up source increment now independently resolves the service-reported PID to a live, dynamically validated code object and compares its signing identity with the XPC response. That PID-based check is not an audit-token binding and is pending developer-local validation. Host capabilities remain fail-closed; Custom Nodes remain disabled; ComfyUI video remains `VIDEO_DRIVER_NOT_REGISTERED`.

## 2026-12-13 — Release XCTest validation of ComfyUI isolation contracts (BOUNDED PASS)

Developer-reported `ComfyUIIsolationTests` Release scheme run completed with **TEST SUCCEEDED**. All seven `ComfyUIIsolationEvidenceTests` and all reported `RunnerTests` cases passed. The invocation did not define `COMFYUI_ISOLATION_PROBE`, so `testComfyUIIsolationProbeExecutesInReleaseXPCService()` was not compiled or executed. This validates the evidence-shape evaluator and existing fail-closed Runner/XPC contract tests only; it does not launch the service for the AF_UNIX probe, compare the signed test service with a production Archive, or prove network/filesystem/child-process isolation. The next local gate is `desktop/macos/scripts/run_comfyui_isolation_tests.sh` after the test invocation is made to enable testability in Release. Production capabilities remain fail-closed, Custom Nodes remain disabled and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## 2026-12-12 — Batch F Release XPC probe Security.framework compile correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The first developer-local run of `./desktop/macos/scripts/run_comfyui_isolation_tests.sh` failed compiling `ComfyUIHostService.swift`: the Swift SDK requires `SecStaticCode` for `SecCodeCopySigningInformation`, while `SecCodeCopySelf` returns `SecCode`. The probe now calls `SecCodeCopyStaticCode` and passes the checked, unwrapped static-code object to the signing-information API. This is a compile-compatibility correction only. The failed run stopped before XPC launch, XCTest, production Archive comparison or any syscall probe; rerun is pending. Production capabilities remain fail-closed and ComfyUI video remains `VIDEO_DRIVER_NOT_REGISTERED`.

## 2026-12-12 — Batch F ComfyUI first same-target Release XPC probe slice (LOCAL VALIDATION PENDING)

The existing ComfyUIHostService target now has a compile-time-only fixed probe method guarded by `COMFYUI_ISOLATION_PROBE`. A dedicated `ComfyUIIsolationTests` scheme selects Release, and a macOS script runs the hosted XPC smoke test, builds a normal production Release archive without the condition, and compares signed entitlements, designated requirement, Team/Bundle identity and XPC Info.plist identity/type. The XPC method reports its own PID and signed identity and executes one AF_UNIX socketpair positive control inside the service process. This does not yet verify PID-to-audit-token binding, sandboxd attribution, network egress denial, filesystem/bookmark scope, child inheritance, descriptor policy or lifecycle cleanup. No local Xcode or signed archive validation has run. Production capabilities remain fail-closed; Custom Nodes remain disabled; video remains `VIDEO_DRIVER_NOT_REGISTERED`. Normative detail: protocol §11.12.4.

## 2026-12-12 — Batch F ComfyUI same-target Release isolation-harness design (IMPLEMENTATION PENDING)

The Xcode execution-path blocker has a candidate resolution: use the existing ComfyUIHostService target in its actual Release configuration and existing production entitlement file, with a compile-time-only fixed probe method enabled solely for a dedicated Release test invocation. RunnerTests orchestrates the launchd-managed XPC connection; syscall probes execute in the XPC service process. A separately built production Release archive must be compared against the test service for normalized signed entitlements, bundle/Team identity, designated requirement, XPC metadata and relevant build settings. The test executable is not byte-identical to production and must never be shipped; only sandbox-profile and service-identity equivalence are claimed. No code, scheme, build setting or entitlement changed yet. AF_UNIX, network denial, filesystem/bookmark scope, child inheritance and cleanup remain unproven. Production host capabilities remain fail-closed; Custom Nodes remain disabled; video remains VIDEO_DRIVER_NOT_REGISTERED. Normative design and acceptance sequence: protocol §11.12.3.

## 2026-12-12 — Batch F dedicated ComfyUI XPC service scaffold (SOURCE COMMITTED; MACOS VALIDATION PENDING)

Added a separate `ComfyUIHostService.xpc` target and embedded Runner client under ADR-144. The versioned bounded XPC contract binds request ID plus Runtime/node-set/filesystem fingerprints and pins both peer identities to bundle ID + expected Team ID. The helper has App Sandbox only and no network or App Group entitlement. All capabilities remain false; launch/cancel/stop return `COMFYUI_HOST_ISOLATION_NOT_QUALIFIED`. No ComfyUI process is launched, no Custom Node runs, and no image/video Driver is registered. Signed Release and adversarial isolation acceptance remain open.

## 2026-12-12 — Batch F ComfyUI native-host boundary audit

The existing Offline Runtime XPC subsystem was inspected and explicitly excluded from reuse as a ComfyUI process host: its Worker accepts only fixed package-environment commands, production command execution is disabled, and its entitlements/staging store do not establish a local ComfyUI server channel or exact Runtime/node/model filesystem scope. Batch F will use a separate ComfyUI-specific XPC host and must prove signed Release identity, child sandbox inheritance, network-egress denial, exact filesystem scope, process-incarnation attestation and reliable cancellation/termination before reporting host capabilities. No host, Custom Node execution, or image/video Driver is enabled. Normative audit: docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md §11.7.

## 2026-12-12 — Batch F ComfyUI process-supervisor boundary (SOURCE COMMITTED; NATIVE HOST PENDING)

Added `backend/agent/inference/comfyui_process_supervisor.py` as the Backend lifecycle gate for an app-owned ComfyUI process. It accepts only an exact Runtime/package-set/filesystem-scope launch identity, requires a verified native isolation host, requires sandbox + network-egress denial + exact filesystem-scope enforcement, binds the returned process incarnation to a loopback endpoint, and revalidates process ownership synchronously before every execution API call. Custom Node mode additionally requires an explicit host capability. The Backend has no subprocess fallback.

This is the Backend supervisor/orchestration contract only. The production macOS XPC host, signed helper capability implementation, Runtime source/manifest qualification, production node/template catalogs and image/video Driver registration remain unimplemented. Therefore no ComfyUI execution capability is enabled by this increment. Developer-local tests/Ruff/compileall/diff-check are pending.

## 2026-12-12 — Batch F ComfyUI node package acquisition/publication (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the existing UMRP one-use consent binding for an exact ComfyUI Runtime plus node-package closure and a package installer that acquires immutable GitHub source files by pinned revision, checks each declared size/SHA-256, atomically publishes inert package directories under a cross-process lock, and re-verifies the complete closure. No Custom Node Python is imported or executed; process isolation and Driver/API integration remain pending. Local validation is pending.


## 2026-12-12 — Batch F ComfyUI UMRP API/operation integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the ComfyUI node-package review endpoint under the existing Runtime Consent API. The request supplies only an exact Runtime version and app-catalog root package IDs; candidate, recursive package plan, source provenance and review details are resolved by Backend-owned authorities. Review context is retained server-side, decision-time revalidation re-resolves the signed ComfyUI Runtime candidate and exact node catalog plan, and approval starts the existing durable `RuntimeInstallOperationManager`. The runner invokes the inert package installer, which consumes the existing one-use `RuntimeConsentDecisionStore` approval. The app exposes `register_comfyui_node_admission_catalog()` for a release-owned immutable catalog before startup. No production catalog records are registered by default, so the endpoint remains fail-closed until such a catalog is supplied. This integration does not execute Custom Nodes or enable image/video Drivers. New service/API tests are committed; developer-local validation is pending.


### Follow-up correction — supervisor ownership recovery and lint

The first developer-local validation exposed a fake-host regression: the fixture kept its ownership flag false after a replacement launch, causing the supervisor to correctly fail closed on the new process. The fixture now models a successful new launch by restoring ownership. The supervisor now treats expected native-host transport/runtime errors during ownership checks as loss of ownership, without broad bare exception catches. The filesystem-scope fingerprint also includes the exact executable path. Re-run of the focused tests/Ruff/compileall/diff-check is pending; no PASS is claimed.


## 2026-12-12 — Batch F ComfyUI process-supervisor focused validation accepted

Developer-reported macOS validation on source HEAD `2d44c56279bb3eb05c58671dd3c9f235bc207f58`: the focused ComfyUI suite passed **139/139 tests**; targeted Ruff reported **All checks passed**; targeted compileall completed without diagnostics. This validates the Backend supervisor/fake-host orchestration source slice only. The latest report did not include the repository-root diff-check. Native macOS Helper/XPC, OS-level process isolation, real ownership attestation, production Runtime and node/template catalogs, and production image/video Drivers remain unimplemented. Custom Node execution and general ComfyUI image/video capability remain disabled.

Source commit: `560fddf3c048cf139f3cf15f78ddd91c8b747e48`. Local macOS validation is still pending.


## 2026-12-12 — Batch F ComfyUI common video-output inspection integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The model-family-neutral `ComfyUIWorkflowExecutionService` now runs every returned video artifact through the existing `inspect_video_output()` contract before returning a successful workflow result. Inspection runs off the asyncio event loop, sequentially to bound CPU/memory pressure, and the total video-artifact batch is capped at 512 MiB. The immutable result carries typed container, codec, dimensions, frame count, FPS, duration and inspection-depth evidence. Unsupported/malformed formats (including WebM, which the common inspector does not support) fail closed; this does not register a Driver or change `VIDEO_DRIVER_NOT_REGISTERED`.

Source commit: `0a90cedf4df8c9cb7b4fd1613fbaddefb4219d1c`. Added focused regressions for valid MP4 inspection and rejection of unsupported WebM. Developer-local ComfyUI tests, Ruff, compileall and root diff-check are pending; no PASS is claimed. This increment does not establish a ComfyUI Runtime, process host, production workflow/template catalog, model-backed video generation or visual-quality acceptance.


### Follow-up test-fixture correction — ComfyUI video inspection

Corrected the MP4/WebM test fixture byte escapes in `backend/tests/test_comfyui_workflow_execution.py` so the synthetic media contains actual binary signatures and box payload bytes rather than literal backslash sequences. Test source correction commit: `6886f9c7917cb958e8bc8c701418f5caa54098a4`. This is a fixture-only correction; local test execution remains pending and no validation PASS is claimed.


### Batch F ComfyUI video-inspection validation and lint correction (2026-12-12)

Developer-reported validation on source HEAD `3372d122d4f329cb4bdc785632b53e59c6c7fb41`: 141 focused ComfyUI tests passed; targeted compileall and repository-root diff-check completed without diagnostics. Ruff identified two import-formatting findings, now corrected in a follow-up source commit; post-correction lint and regression rerun remain pending. The working-tree runtime data/artifacts were preserved and excluded. Video output inspection remains an output-contract increment only; `VIDEO_DRIVER_NOT_REGISTERED` remains the blocked readiness state and no production Driver or Custom Node execution is enabled.


### Batch F ComfyUI video-inspection validation accepted (2026-12-12)

Developer-reported local evidence on e7cfad9fbca423271efc5a7e07a710f21f137fdd: 141 focused ComfyUI tests passed; targeted Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. This accepts only the common video-output inspection integration at the composed workflow boundary. The following evidence-hardening increment is source committed separately and requires its own local validation. VIDEO_DRIVER_NOT_REGISTERED remains the capability state.


### Batch F ComfyUI video-inspection evidence consistency (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Commit c4731c80aff6f86e9de9246a29f60f1217df9bf7 hardens the typed workflow result so MP4/AVI container, media type, extension, codec, inspection depth and decode status must agree with the common inspector's actual capabilities. It also enforces finite bounded timing metadata and frame-count consistency. Three focused regressions cover mismatched evidence profiles, the decoded AVI profile and malformed metadata shapes. Developer-local validation of this increment is pending. No ComfyUI Driver or Custom Node execution is enabled; VIDEO_DRIVER_NOT_REGISTERED remains unchanged.


### Batch F ComfyUI video-inspection evidence consistency — validation accepted (2026-12-12)

Developer-reported local run on main 7d7bc2b5b5bd8797010919814c563ef8e398c181: 144 focused ComfyUI tests passed; Ruff passed; compileall and root diff-check completed without diagnostics. The strict MP4/AVI inspection evidence contract and three added regression tests are accepted. This does not enable video generation or Driver registration; UVG-08 remains blocked.

## Batch F — ComfyUI native host status (2026-12-12)

Backend workflow composition, package admission/acquisition, execution transport, process-supervisor boundary and common video-output inspection are source-implemented in increments. The native `ComfyUIHostService.xpc` remains a fail-closed IPC scaffold: it grants App Sandbox only, reports isolation capabilities false and rejects lifecycle requests. App Sandbox network client/server entitlements do not prove loopback-only TCP control or hostile Custom Node egress denial. The next gate is a supported macOS network-isolation architecture proof plus signed Release/adversarial tests. No ComfyUI process, Custom Node execution, or image/video Driver is enabled; video remains `VIDEO_DRIVER_NOT_REGISTERED`. Normative requirements: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.11.

## Batch F — Native host isolation architecture spike (2026-12-12)

The Network Extension Content Filter is not selected as the general consumer baseline because product-build content-filter configuration is limited to supervised devices. A candidate for a test-only proof harness is a child inheriting the dedicated ComfyUI XPC service App Sandbox, using no network entitlements, with ComfyUI's HTTP API moved to a private AF_UNIX socket and fixed XPC proxy operations. This is not yet proven: AF_UNIX permission, direct TCP/UDP/DNS denial, subprocess inheritance and exact filesystem/bookmark scope require signed Release adversarial tests. The production host remains fail-closed; Custom Nodes and ComfyUI image/video Drivers remain unavailable. Details: protocol §11.12.


## 2026-12-12 — Batch F next implementation boundary

The next source change is limited to a test-only ComfyUI isolation proof fixture executed under the real signed Release XPC sandbox profile. Required positive AF_UNIX and negative network syscall controls, exact filesystem/bookmark scope, descriptor inheritance, child lifecycle and acceptance rules are specified in protocol §11.12. This is not a production launch path; all ComfyUI host capabilities remain false and `VIDEO_DRIVER_NOT_REGISTERED` remains the video state.


## Batch F — ComfyUI isolation evidence gate (2026-12-12)

Added a pure Swift, RunnerTests-only evidence evaluator and regression tests for the future ComfyUI sandbox proof. It requires pinned service/child signing identities, Release configuration, no network/App Group entitlements, complete probe coverage, successful AF_UNIX/approved filesystem positive controls, and direct EPERM/EACCES denial for prohibited network/filesystem probes. This evaluator does not execute probes or prove sandbox isolation. The real signed-Release XPC sandbox test path remains unimplemented; host capabilities stay fail-closed and video remains `VIDEO_DRIVER_NOT_REGISTERED`.

### Batch F — ComfyUI isolation evidence evaluator local XCTest validation (2026-12-12)

Developer-reported Xcode test run on `ee930f4733ec435a57ef491ae7b62d166ae1c230` completed with **TEST SUCCEEDED**. RunnerTests and all seven ComfyUIIsolationEvidenceTests passed. This accepts the test-only evidence-shape evaluator and existing fail-closed XPC contract tests only; no signed Release child launch, AF_UNIX/network syscall probe, filesystem/bookmark adversarial test or OS isolation qualification is established. The next gate remains a test-only fixture under the actual signed Release XPC sandbox profile, as specified in protocol §11.12. Production host capabilities remain false and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## 2026-12-12 — Batch F isolation proof harness execution-path blocker

The existing RunnerTests suite is hosted by the Runner app and the shared Xcode TestAction selects Debug. The ComfyUI XPC service has no test-only probe entry point; its production interface continues to reject launch/cancel/stop. Therefore the evidence-shape evaluator PASS does not demonstrate syscalls inside the signed Release XPC sandbox. Do not add a generally callable production diagnostic API or copy an unverified entitlement profile. An auditable test-execution design under the exact production service sandbox is required before implementing the OS probe harness. No readiness change: host capabilities remain false and `VIDEO_DRIVER_NOT_REGISTERED` remains.


## 2026-12-13 — Batch F clean Release IPv4 network probe (SOURCE COMMITTED; VALIDATION PENDING)

A compile-time-only probe entry point now runs from the probe-enabled Release Runner app outside XCTest. The existing XPC service attempts one fixed IPv4 loopback TCP connection; the orchestration proves the listener is live with an unsandboxed positive control, checks that the service cannot reach it, and requires a unified-log sandbox network-denial record correlated to the verified XPC PID. This is only one network probe and remains unvalidated locally. It does not qualify IPv6/UDP/DNS/raw sockets, child inheritance, filesystem scope, descriptor policy or lifecycle. Production ComfyUI remains fail-closed and VIDEO_DRIVER_NOT_REGISTERED.


### Batch F — IPv4 TCP sandbox attribution checkpoint (2026-12-13)

Developer v6 evidence: Release XCTest and probe-enabled Release build succeeded; XPC service PID equaled the public peer PID; socket creation succeeded; `connect()` returned `EPERM`; and the active listener saw no service connection. The required PID-correlated sandbox `network-outbound` log record was not found, so this is a failed/inconclusive network-isolation probe, not a PASS. The orchestration now queries `com.apple.sandbox.reporting` with info/debug enabled and correlates by exact PID; this source correction awaits local rerun. No ComfyUI host capability, Custom Node execution or video Driver is enabled; `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## Batch F — ComfyUI IPv4 sandbox attribution checkpoint (2026-12-13)

The v7 clean Release probe passed XCTest and the probe-enabled app build, but did not qualify network isolation. XPC service/peer PID 41767 returned EPERM from IPv4 TCP connect and did not reach the positive-control listener. The only sandbox log event identified myagent-backend PID 41768 and file-read-data; the structured log event processID was 0 (kernel logger). It is not evidence of XPC PID 41767 network-outbound denial. A post-run ps returned no rows and establishes no process lineage.

The harness now captures com.apple.sandbox.reporting both live (log stream) and from the persisted log window, while retaining exact XPC PID plus network-outbound correlation. This source change is committed but not locally validated. No network-isolation PASS is accepted. Keep all ComfyUI host capabilities fail-closed, Custom Node execution disabled, and VIDEO_DRIVER_NOT_REGISTERED unchanged.


### Batch F — secure timestamp signing retry (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The v8/v9 local packaging failures were traced to secure timestamp acquisition during managed CPython/XPC signing ("The timestamp service is not available" and "A timestamp was expected but was not found."). The same Apple Development identity later signed a copied dylib successfully with --timestamp, so the evidence does not establish an invalid signing identity. Apple Developer Technical Support has documented this exact timestamp error as an intermittent timestamp-server issue (https://developer.apple.com/forums/thread/654794).

The signing helper now retries only those recognized timestamp-service failures up to three attempts with bounded backoff. Release signing continues to require secure timestamps; no --timestamp=none fallback or signature-verification relaxation is permitted. Source commits: 2983bd2352849e2883ba0de8bdd6badb213429dc and 5fd160e5dc1eb05030d94e6d4c0f10e877ff4ab3. Local validation remains pending. The v9 run did not reach the live ComfyUI network probe; no network-isolation PASS or production host capability is implied.

## 2026-12-13 — Batch F atomic ComfyUI config-writer validation PASS

Developer-reported local validation confirms the config writer and its focused ComfyUI regression suite: 170 tests passed, targeted Ruff passed, and targeted compileall completed without diagnostics. This closes the config-writer validation item only. Process Host lifecycle, real ComfyUI Runtime launch, production model-family template population, image/video model-backed E2E and production Driver registration remain separate pending gates. Normative contract: protocol §11.19; implementation: `backend/agent/inference/comfyui_process_config.py`.


## 2026-12-13 — Batch F native Host launch request contract added (LOCAL VALIDATION PENDING)

The Backend LaunchPlan now has a bounded schema-v2 encoder for the ComfyUI XPC Host. The Swift service DTO validates the same fixed launch-plan fields, loopback endpoint, CLI switches, fingerprints, package IDs and optional generated model-path config. The XPC service still rejects launch after decoding; process lifecycle and Trusted Local execution remain unimplemented and fail-closed. Python and macOS local validation are pending. See protocol §11.20.

## 2026-12-13 — Batch F Swift schema-v2 XCTest fixture correction (LOCAL VALIDATION PENDING)

The schema-v2 native XPC request DTO made the old schema-v1 test initializer incomplete. RunnerTests now constructs the full request and checks rejection of mismatched CLI/endpoint ports. The reported 174 Python tests, Ruff, compileall and root diff-check passed; the subsequent Xcode run failed during Swift test compilation, so no Swift PASS is claimed.


## 2026-12-13 — Batch F schema-v2 native XPC validation checkpoint

Developer-reported Xcode validation now passes: all listed RunnerTests and ComfyUIIsolationEvidenceTests succeeded, including schema-v2 launch-plan binding and oversized request rejection. This closes the native request DTO/XCTest checkpoint only. The Host still returns unavailable and advertises no process-launch capability; actual Trusted Local lifecycle, process readiness/cancellation/reaping, ComfyUI inference and image/video model-family acceptance remain open.


## 2026-12-13 — Batch F Trusted Local capability contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The native XPC capability schema now distinguishes strict sandboxed process launch from Trusted Local execution. Trusted Local is represented only when the helper identity is verified and the Host explicitly makes no child-sandbox, network-egress-denial or filesystem-scope-enforcement claims. The current service advertises neither mode and still refuses process operations. This is a contract/test increment only; actual unsandboxed helper packaging and ComfyUI lifecycle remain pending. Source commit: `e26717870a6680f305a676d382c20c96d243f3e0`.


## 2026-12-13 — ComfyUI fail-closed schema correction

The native ComfyUI Host fail-closed capability value now uses schema v2, consistent with the validator and XPC client. It continues to advertise no execution capabilities. Local XCTest rerun pending.


### Batch F validation update — 2026-12-13

Developer-reported macOS Xcode test action completed with **TEST SUCCEEDED** after the `ComfyUIHostCapabilities.failClosed` schema correction. RunnerTests and all seven ComfyUIIsolationEvidenceTests passed. This accepts the schema-v2 fail-closed DTO and test-evaluator regression slice only; native ComfyUI launch remains disabled, Trusted Local capability is not advertised, and model-backed image/video execution is not validated.

## 2026-12-13 — ADR-144 universal ComfyUI video Driver bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added one application-owned `ComfyUIVideoDriver` adapter for the existing `VideoGenerationExecutionRegistry`. Its descriptor uses explicit wildcard matching for model architecture, artifact format, workflow mode, managed artifact roles and scalar parameter names; task and host target remain constrained. The adapter starts through an injected ComfyUI supervisor readiness callback, resolves model/artifact records through an app-owned inventory callback, and delegates family compatibility to `ComfyUIWorkflowExecutionService.execute_compatible()`. The existing versioned template catalog, package-closure verifier, live node inventory, managed-artifact resolver, typed compiler, bounded execution API and video-output inspector remain the authorities.

The adapter accepts exactly one inspected video output because the current `VideoExecutionResult` contract is single-payload. It binds output metadata, workflow/catalog/package fingerprints, Driver ID, host target, model identity and artifact fingerprint into the returned result. No model-family name allowlist or caller workflow JSON was added.

This is the reusable Driver implementation slice, not a claim that every ComfyUI model is inherently compatible. A model becomes executable only when a reviewed versioned template, required node-package closure, managed artifact records and a functioning ComfyUI Host are present. The current native XPC Host still advertises no launch capability and production template catalogs remain unpopulated; production registration and model-backed qualification remain pending. Developer-local tests, Ruff, compileall and root diff-check are pending.


## 2026-12-13 — ADR-144 fixed-endpoint Trusted Local composition validation

Developer-reported validation on `d04726222229327458891f9846980cdf630ee556`: 8 local-process-host tests and all 198 ComfyUI tests passed; targeted Ruff passed; targeted compileall completed without diagnostics. The process mock's awaitable `wait()` and two Ruff findings are corrected. This accepts only the Python local-host/composition regression slice. Real ComfyUI inference, production catalogs, generation API/provider integration and output delivery remain open. Trusted Local is not an OS isolation boundary.


## 2026-12-13 — ADR-144 ComfyUI Provider/API/Chat bridge

The Backend now contains a typed ComfyUI T2V Provider/API path using the canonical managed model inventory and the existing VideoGenerationExecutionRegistry. Desktop Chat resolves exact readiness/preflight, echoes model/Runtime fingerprints and dispatches through the transient video asset lifecycle. The composition hook accepts release-owned resolver callbacks but remains opt-in; no production Runtime, workflow or node-package catalog is synthesized. This source increment is not locally validated and does not establish real model-backed inference. Trusted Local remains non-isolated.


## 2026-12-13 — Desktop ComfyUI Provider registration source increment

The Add Local AI Providers flow now recognizes pinned Hugging Face Safetensors video artifacts with a declared video task and architecture as ComfyUI Driver candidates. Explicit user registration calls the ComfyUI Provider API with repository:revision identity and Driver ID only; it does not transmit model paths or automatically register downloaded models. Existing GGUF/Wan component handling is unchanged. Backend request/readiness callbacks and production Runtime/workflow/node-package catalogs remain opt-in prerequisites. Flutter validation is pending.


## 2026-12-14 — Native ComfyUI workflow Product API source increment

Added an authenticated Backend API for user-selected native ComfyUI prompt graphs, shared image/video Product execution, output-node binding, request-disconnect cancellation and transient Chat asset registration. The API uses no app-owned model/workflow/node catalog and fingerprints the exact graph. It is only a source-level integration seam: the Product service must be injected by trusted pre-startup composition and is not yet built automatically by the current local video composition. The execution client still requires MYAGENT process ownership. Desktop dispatch, arbitrary already-running user ComfyUI endpoint binding and real model-backed inference remain open. Developer-local validation is pending.



## 2026-12-14 — Native ComfyUI Product API local validation

Developer-reported local validation passed at source checkpoint `ba757e3974a1697c72477d41a248575e17fd8d03`: 3 Product API tests, 5 Product service tests, 211 total ComfyUI tests, targeted Ruff, compileall and repository diff-check. This validates the Python API/asset-registration slice only. The service still requires trusted pre-startup injection and MYAGENT-owned ComfyUI process verification; automatic composition, Desktop dispatch, arbitrary already-running user ComfyUI endpoints and model-backed inference remain open. Evidence details are in `docs/history/VALIDATION_LOG.md`.



## 2026-12-14 — User-owned ComfyUI process binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The native workflow Product service can now be composed at Backend startup for an explicitly selected already-running ComfyUI process. The Backend pins the selected PID's UID/start identity and exact loopback listener, probes the ComfyUI API, and rechecks the binding before transport operations. Configuration requires `MYAGENT_COMFYUI_USER_PROCESS_ID`, `MYAGENT_COMFYUI_USER_PORT` and `MYAGENT_COMFYUI_USER_TRUSTED_LOCAL_ACKNOWLEDGED=1`. The process remains user-owned and is never launched or terminated by MYAGENT. The authenticated Product status route exposes availability and the Custom Node execution-risk disclosure for Desktop. Developer-local validation passed on `2de76e991e4c0239d5e07885e88d856965dfbddb`: 229 ComfyUI tests, focused Backend suites, targeted Ruff, compileall and repository diff-check passed. This accepts Python process-binding and startup-composition regression/static validation only. Desktop configuration/status UI, real model-backed inference and end-to-end image/video dispatch remain open. No OS sandbox, network-egress denial or filesystem confinement is provided; the best-effort PID/socket check retains its documented TOCTOU limitation. See ADR-147, ADR-144 and the ComfyUI Product attachment protocol.


## 2026-12-14 — Desktop ComfyUI Product readiness surface (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

Settings now exposes ComfyUI Workflows. Desktop calls the authenticated Backend status endpoint and displays whether the native Product service is available, image/video task support, process lifecycle and Trusted Local Custom Node disclosure. This is intentionally status-only: no PID/endpoint configuration, native graph submission, Chat asset presentation or model-backed inference is claimed. Focused widget tests are committed; local Flutter validation remains pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G Desktop native ComfyUI workflow integration (SOURCE COMMITTED; VALIDATION PENDING)

Desktop Settings' ComfyUI Workflows surface has advanced from status-only readiness to user-driven native workflow import and dispatch. It accepts ComfyUI API-format prompt JSON (not the ordinary UI workflow export), supports both image and video tasks, requires explicit output node IDs, posts the exact graph to the authenticated local Product API, and validates returned workflow fingerprint and transient asset references. Output assets remain transient and are not saved automatically. The implementation adds no MYAGENT-owned model-family/template/node allowlist and does not take ownership of the user's ComfyUI process.

This source increment is not yet locally validated. Inline media preview/export, live inference across representative model families, and full Desktop-to-Chat asset publication remain open. Canonical details: ADR-144 architecture amendment and `docs/history/VALIDATION_LOG.md`.



## 2026-12-14 — Batch G Desktop native ComfyUI workflow validation PASS

Developer-reported local validation at `ede29fdbfdd2b80576d87731297f0ed820a59958`: 8 workflow-service tests and 5 workflow-screen widget tests passed; targeted Flutter analysis reported no issues; repository-range `git diff --check` completed without diagnostics. This closes focused Desktop native-workflow import/dispatch UI regression validation. Real ComfyUI model-backed image/video inference, representative model-family qualification, inline media preview/export and full Chat asset publication remain open. See ADR-144 and `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G ComfyUI native workflow asset presentation (SOURCE COMMITTED; VALIDATION PENDING)

Desktop now fetches ComfyUI Product output bytes from the existing authenticated image/video Chat asset APIs using the exact request/conversation ownership tuple. The service validates image/video asset ID shape and MIME type and streams at most 256 MiB under bounded timeouts. The workflow screen adds inline image preview and explicit export for image and video; video is opened in the operating system player after export. Assets remain transient and are not automatically saved or inserted into the Chat transcript. Flutter tests/analyze and repository diff-check are pending; see `docs/history/VALIDATION_LOG.md`. Inline video playback, ordinary Chat transcript publication, and actual model-backed inference across user-selected families remain open.

## 2026-12-14 — Batch G ComfyUI native workflow asset presentation (LOCAL VALIDATION PASS)

The developer ran the two focused Flutter suites after pulling `f374031940b3de93bd443c4408a5edbda557ac24`: 11 service tests and 6 workflow-screen tests passed. Targeted `flutter analyze` reported no issues, and repository `git diff --check 47c9805e68bfac1efbc523b3a6e269135b443971..HEAD` completed without diagnostics. This accepts the Desktop request/conversation-bound asset retrieval, inline image preview and explicit image/video export scope. Video playback is delegated to the system player. Inline video playback, normal Chat transcript publication/durable asset lifecycle, and real model-backed image/video inference across user-selected families remain open.

## 2026-12-14 — Batch G ComfyUI Chat transcript publication (SOURCE COMMITTED; VALIDATION PENDING)

ComfyUI native workflow output references are now wired into the existing active Chat transcript. Desktop obtains the actual Conversation ID before dispatch, registers outputs under that owner, appends opaque image/video markers with the exact execution Request ID, and refreshes the transcript only while that Conversation remains active. Failed publication can be retried without re-running ComfyUI. The timeline renders multiple video outputs from one turn. Asset data remains transient and explicit-save-only. Focused Flutter tests/analyze are pending; real model-backed inference and model-family qualification remain open. See ADR-144 and `docs/history/VALIDATION_LOG.md`.

The final implementation follow-ups are committed, including publication marker validation/retry, multi-video rendering and regression tests. Current source HEAD at this update is `9c3905dece8743ae5d66f9701bc8e9780c58dc90`; developer-local Flutter validation remains pending.

### 2026-12-14 — Batch G Chat transcript publication validation accepted

User-reported local Flutter tests passed: workflow service 11, workflow screen 7, Conversation Timeline 31. Targeted Analyze returned 13 info-level lints only, with no errors or warnings. The missing import semicolon was corrected in `69b2bac1c324279257222e310ec2eefa005479cd`. The focused Desktop transcript publication/multi-video rendering slice is accepted. Real model-backed ComfyUI image/video inference and model-family qualification remain open; no diff-check result was provided for this follow-up.

## 2026-12-14 — Batch G Chat inline video playback (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Conversation Timeline now embeds generated video playback with user-controlled play/pause and seeking. Video bytes are staged in a per-player OS temporary directory and cleaned up when the player is disposed; no autoplay or persistent Workspace save is introduced. Explicit Save / Open remains available when the host codec is unsupported. Source commits: `10b98e8a4a00316d70b10b9bea07dbdd63e89219`, `a6239559b17063e5ecf6f864767bbeadc920ce3d`, `09382cce4bae2f098d09df4bb5d42199289fa5c7`, `7615c38d35a13ce1ccc7692e5aaf35eee3fbaecd`, `608445c6f3ae90ddc1fd238ec761b1692f4f310f`, `547b9c4f0d5b42fbcacc31aa1ae8251d65b45916`. Local Flutter validation remains pending. Current player integration is scoped to the repository's macOS Desktop target; real ComfyUI inference and model-family qualification remain open.


## 2026-12-14 — Batch G Desktop-selected ComfyUI process attachment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Settings → ComfyUI Workflows now accepts a user-selected running ComfyUI PID and API port, requires explicit Trusted Local acknowledgement, and calls the authenticated Backend attachment route. Backend verifies same-user process identity, exact loopback listener and ComfyUI API before atomically composing the native image/video Product service. Attachment is rejected if already attached or while a workflow is running; MYAGENT does not launch or terminate the selected process. The UI displays the arbitrary Custom Node execution-risk disclosure before consent and refreshes Product status after attachment.

Implementation details and contract: `docs/architecture/ADR-144-universal-video-model-family-drivers.md`, `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md`, and `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`. Backend/Flutter local validation and diff-check are pending. This does not establish real model-backed inference or representative family compatibility. The generated `desktop/pubspec.lock` dependency resolution for `video_player` is still outstanding.

## 2026-12-14 — Batch G Desktop process attachment validation correction (SOURCE FIX COMMITTED; SCREEN RERUN PENDING)

Developer-local Backend validation passed (233 ComfyUI tests, targeted Ruff and compileall). Desktop service tests passed (13), targeted Flutter analyze reported no issues, and repository diff-check completed without diagnostics. Three ComfyUI workflow-screen widget tests failed because the Trusted Local CheckboxListTile lacked its own Material surface inside the decorated panel. Commit `eb4dffe6e2d49189f758d855a33d9db1003fc8e3` wraps that tile in transparent Material. The corrected screen suite must be rerun before accepting the process-attachment Desktop slice. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G ComfyUI native video metadata envelope (SOURCE COMMITTED; VALIDATION PENDING)

The user-owned native ComfyUI video path no longer inherits the older Wan/CogVideoX Chat metadata limits of 1280px, 24 FPS, 121 frames and 121 seconds. Transient Chat asset validation now aligns with the common bounded video inspector: up to 16,384px dimensions, 240 FPS, 1,000,000 frames and six hours; fractional FPS is retained. AVI/MP4 format validation, byte quotas and request/conversation ownership remain unchanged. Source commits: 80fdc2c378ad8b62b4afc9f7867d6bdcf0abf6d6, 2e0d9248626a4d3c6b8a31a78926b1a675e193eb, 2707c031824ff1cd5b6adcebfdf6b4dec0e9f1a1, e6adbed067982b4d89e2e48cea78e544da28a592. Developer-local Backend validation is pending. This does not qualify actual model-backed inference or add container/codec support.


Test fixture follow-up: d3e0bbfe3678b8db4a099a06cc361f8b74fffdb6 corrects the native video API regression fixture to contain a real MP4 ftyp signature. Backend validation for this metadata-envelope increment remains pending.


The ComfyUI native video metadata envelope also uses overflow-safe numeric validation for FPS and duration; an extreme-integer regression is included. Commits: 1885bca4a0031320d91abf6aadeb3bd36009bd37, ab8099040b391d56755a6330af7de208f35a18b3, df47da539b54fd7bb3eef30cd5bb3b3c17fc78b5. Validation remains pending.


## 2026-12-14 — Batch G TCP disconnect regression import-order follow-up

Ruff I001 persisted after the first import-order edit because `uvicorn` and FastAPI imports were still split by a blank line. Source-only correction commit `6079ed9c0ab9ee373382578973d9707bb5e687c4` makes the third-party import group contiguous. Ruff rerun is pending; prior 18/241 test results apply to the pre-style-fix source only. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G Uvicorn TCP disconnect regression: static validation follow-up

Developer-reported targeted Ruff now passes after the final import-grouping correction, and repository-root `git diff --check` completed without diagnostics. The 18 focused API / 241 ComfyUI test results remain tied to the pre-style-fix source; no post-correction test rerun is claimed. Exact local HEAD SHA was not supplied. The regression remains a loopback Uvicorn transport test with a fake execution client, not live ComfyUI inference or Flutter-originated disconnect. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G Uvicorn TCP disconnect regression validation accepted

Developer-reported post-import-correction Backend validation passed: 18 focused native workflow API tests and 241 ComfyUI wildcard tests (focused tests included), targeted Ruff passed, and repository-root diff-check emitted no diagnostics. This accepts the loopback Uvicorn disconnect regression at its test boundary. Its fake execution client does not establish Flutter-originated TCP disconnect, live ComfyUI process/inference cancellation, or model-family compatibility. Exact local HEAD SHA was not supplied. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G inline video staging lifecycle hardening (SOURCE COMMITTED; VALIDATION PENDING)

Conversation Timeline now abandons video staging after disposal at both asynchronous setup boundaries (temporary-directory creation and staged-byte write), cleaning the temporary directory before a native video controller is created. A deterministic widget regression uses injected directory/controller factories. Source commit `e0b039fe209a91fdadbc9f05f418384fb3250b20`; test commit `c75aecd975013d4aa5e63952980b3175e7563881`. Local Flutter test/analyze and diff-check remain pending. The current `desktop/pubspec.lock` exists but does not include the `video_player: ^2.14.1` dependency declared in `desktop/pubspec.yaml`; dependency resolution must be regenerated with Flutter. This lifecycle fix does not establish native codec playback or model-family inference.


Implementation follow-up: source formatting commit `55afe67ea49e8d8965acf62af464aebabb107dac` and stronger test synchronization commit `c3f221ca7cab94402405e3085f55abd86bc00413` are also on `main`. The regression now asserts the delayed directory factory was actually entered before disposing the player, preventing a false-positive test that could otherwise skip the staging path.


## 2026-12-14 — Batch G inline video staging regression: first developer-local validation (FAILED; correction committed, rerun pending)

Developer-reported `flutter pub get` completed successfully. `flutter test test/widgets/conversation_timeline_test.dart` reached the new `removes staged video directory when player is disposed before setup` regression but failed at the final filesystem assertion: the temporary directory still existed. The targeted `flutter analyze` completed with 12 info-level `unnecessary_underscores` lints and no reported errors/warnings; `git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD` emitted no diagnostics. The test failure is retained as evidence. The test now explicitly pumps the fake-async continuation after completing the delayed directory future before waiting for real filesystem cleanup (test commit `5be52c5ff11aa65d7090484c117119e18490490d`). This is a test synchronization correction, not yet validated. Re-run the focused widget suite and analyzer. `flutter pub get` output alone does not establish that the generated `desktop/pubspec.lock` has been committed to `main`; confirm with `git status --short` and `git diff -- desktop/pubspec.lock`, then commit the actual generated lockfile if changed.


## 2026-12-14 — Batch G inline video staging cleanup regression: deterministic cleanup seam (LOCAL VALIDATION PENDING)

The second developer-local run again failed the final temporary-directory existence assertion after all 31 preceding Conversation Timeline tests passed. The previous pump-only correction did not resolve the fake-async/filesystem timing issue. The cleanup path now accepts an injectable `ConversationVideoTemporaryDirectoryCleanup`; production continues to use asynchronous `Directory.exists`/`Directory.delete`, while the widget regression injects synchronous deletion and asserts that the post-dispose cleanup branch was invoked exactly once, no controller was constructed, and the directory no longer exists. Source commit `851a6f6c10b656b5bbcb6566fc87dff927e9edcd`; regression commit `83f107c5458f0456fccf236cb112148e99545d4c`. This correction has not yet been run locally. The two failed runs remain recorded and are not overwritten. Developer-reported analyzer output contained 12 info-level `unnecessary_underscores` lints and no errors; diff-check emitted no diagnostics. `flutter pub get` changed the local `desktop/pubspec.lock`, but the developer's output does not include its diff/content, and the GitHub `main` lockfile still lacks `video_player`; do not commit an inferred lockfile. The working tree also contains numerous unrelated backend data/artifacts and generated macOS files; preserve them and stage only explicitly reviewed files.


## 2026-12-14 — Latest developer-local Desktop validation

The Batch G Conversation Timeline inline-video staging cleanup regression is developer-locally validated: 32 focused widget tests passed, including disposal before temporary-directory setup completes. Targeted analysis completed with 12 info-level `unnecessary_underscores` findings and no reported errors or warnings; repository-range diff-check emitted no diagnostics. No lockfile diff was reported. Exact local HEAD SHA was not supplied. This is widget-level lifecycle evidence, not proof of ComfyUI inference or model-family compatibility. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Desktop video playback dependency resolution

The developer-generated `flutter pub get` delta is now committed in `desktop/pubspec.lock`, including `video_player 2.14.1`, its platform implementations and the emitted Dart/Flutter SDK minimums. Pub reported successful dependency resolution and 27 newer versions outside current constraints; no broad upgrades were applied. This closes the missing lockfile entry for the declared dependency, but does not establish native playback qualification. See Validation Log.


## 2026-12-14 — Latest Batch G Desktop native workflow validation

Desktop validates that every selected native ComfyUI output-node ID exists in the imported user graph before HTTP dispatch. The regression rejects an unknown ID and confirms zero requests are sent. Developer-local validation passed **18/18** service tests and **15/15** workflow screen tests; formatting check reported **3 files, 0 changed**; targeted analysis reported **No issues found**; repository-range diff-check emitted no diagnostics. See `docs/desktop/DESKTOP_TESTING.md`, the ADR-144 protocol and `docs/history/VALIDATION_LOG.md`.

This check validates graph-key membership only. It does not impose a node/model allowlist or demonstrate live ComfyUI inference or universal model-family compatibility. The developer did not provide the exact local HEAD SHA or working-tree status.


## 2026-12-15 — Batch G Desktop native output asset-reference uniqueness (LOCAL VALIDATION PASS)

Desktop now rejects duplicate transient asset IDs in a native ComfyUI execution response before returning output references for presentation. Distinct assets remain valid. Developer-reported local validation passed 19 workflow-service tests and 15 workflow-screen tests; formatter check reported 2 files / 0 changed and targeted analyzer reported no issues across four files. This is response-contract validation only and does not establish live ComfyUI inference or universal model-family compatibility. Details: docs/desktop/DESKTOP_TESTING.md, docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md and docs/history/VALIDATION_LOG.md.

## 2026-12-15 — Batch G native ComfyUI TCP disconnect regression (DEVELOPER LOCAL VALIDATION PASS)

The native workflow Product API has a loopback TCP/Uvicorn regression for client disconnect during execution. It verifies cancellation of the API-owned task and terminal progress state `cancelled` / `client_disconnected`. Developer-reported local validation passed **28/28** focused Product API tests and **251/251** wildcard ComfyUI tests; targeted Ruff passed, compileall completed without diagnostics, two files were already formatted, and repository-range diff-check emitted no diagnostics. Focused tests overlap with the wildcard suite. This validates Backend disconnect propagation with a fake execution client only; it does not establish real ComfyUI process/inference cancellation or universal model-family compatibility. Details: ADR-144 protocol, Backend Testing and Validation Log.


## 2026-12-15 — Batch G inline video setup-failure fallback regression (LOCAL VALIDATION PENDING)

Added a Conversation Timeline widget regression for failure to construct the native inline video controller after staging bytes. It asserts the preview-unavailable fallback, continued Save / Open action and exactly-once temporary-directory cleanup. Test commit: `526f0e2f7194b2e82f56d565848c1592545c7045`. Local Flutter format, focused tests, analyzer and repository diff-check remain pending; this is not evidence of real codec playback or model-family qualification. Details: `docs/desktop/DESKTOP_TESTING.md`, ADR-144 Product protocol and `docs/history/VALIDATION_LOG.md`.


### 2026-12-15 — Inline video fallback regression harness correction (RETEST PENDING)

The first local run reached 32 passing Timeline tests before the new fallback test timed out at `pumpAndSettle`; targeted analysis reported 12 `unnecessary_underscores` infos. Commit `ba50b4f5959b5129d89c3b9035e4a78381b0ed4c` replaces settling with a bounded pump and normalizes unused callback parameters. Fresh local test, formatter and analyzer evidence is pending. The developer also has an unreviewed local formatter diff in `conversation_timeline.dart`; preserve it for review. No PASS is claimed.


## 2026-12-15 — Inline video controller setup-failure regression (TEST CORRECTION COMMITTED; RETEST PENDING)

The developer-local focused Timeline suite failed in the new inline-controller setup-failure test because the expected unavailable-preview key was not present after a fixed 100 ms delay; targeted analyzer reported no issues. The test synchronization was corrected to await controller-factory entry and cleanup completion using Completers and to assert one factory call. Test commit: `83647f5d8290ca1a9920a5937da555d14902ef9f`. Focused local Flutter rerun is pending; this regression is not yet accepted. See Desktop Testing and Validation Log.


## 2026-12-15 — Inline video controller setup-failure testability correction (SOURCE + TEST COMMITTED; RETEST PENDING)

The Completer-based regression still timed out before controller-factory invocation, while targeted analysis was clean. The test had stalled at asynchronous filesystem staging under Flutter's fake-async zone. Added optional `ConversationVideoFileWriter`; production retains the existing flushed asynchronous file write, and the widget regression injects a synchronous real-file writer before triggering controller-factory failure. Source commit `eb0b29199abd637eb22883a361d2f31f43a25600`; test commit `addc4f947842d626b80ad89ea94fbbb8c8570892`. Focused local test/format/analyze/diff-check are pending. No native codec playback claim is made.


## 2026-12-15 — Batch G Desktop Trusted Local stale-binding recovery (DEVELOPER LOCAL VALIDATION PASS)

Desktop consumes the Native Product `binding_state`, distinguishes a lost Trusted Local ComfyUI process from an unconfigured Product, and clears prior consent after a verified-to-lost transition. Reattachment requires fresh explicit Trusted Local acknowledgement. Developer-reported local validation passed **37/37** focused service/screen tests; targeted Flutter analysis reported no issues; formatter check reported **4 files / 0 changed**; repository-root `git diff --check` emitted no diagnostics. The first screen-test run failed with `StateError: Bad state: No element`; restoring the affected test file from `origin/main` was followed by the passing 37-test rerun. This validates Desktop state/consent UI regressions only, not live inference or OS sandboxing. See `docs/desktop/DESKTOP_TESTING.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-15 — Batch G native ComfyUI Product API validation (DEVELOPER LOCAL PASS)

The focused Backend native ComfyUI Product API suite passed **33/33** tests; targeted Ruff, compileall, two-file format check and repository diff-check all passed. One non-failing AnyIO pytest-plugin deprecation warning was emitted. This accepts the focused Backend Product API regression slice only. Live ComfyUI inference, external process cancellation and universal model-family compatibility remain open. See `docs/backend/BACKEND_TESTING.md`, ADR-144 Product protocol and `docs/history/VALIDATION_LOG.md`.


 
## 2026-12-15 — Batch G Trusted Local ComfyUI binding and detach validation

The Native Product API's Trusted Local process-binding recovery and user-owned detach lifecycle are developer-locally validated. Backend focused API tests passed **33/33**; targeted Ruff, compileall, two-file format check (**2 already formatted**) and repository diff-check passed. Desktop focused service/screen tests passed **37/37**, targeted Flutter analysis reported no issues, formatter check reported **4 files / 0 changed**, and repository diff-check emitted no diagnostics. The initial Desktop screen-test failure and corrected rerun are retained in Validation Log.

Detach closes only MYAGENT's HTTP execution client and clears its binding. The user-owned ComfyUI process remains running; no external inference interruption is claimed. Live model-backed inference and universal model-family compatibility remain open. See ADR-144 Product protocol, Backend/Desktop Testing and Validation Log.


## 2026-12-16 — Computer Use observation-scope regression validation

The Computer Use observation-scope/admission regression slice is developer-locally validated: **163/163** focused Backend tests passed and targeted Ruff reported **All checks passed!**. Exact local checkout SHA was not supplied; source correction commit: `9f39fc83f4231bddbf5121df13c3cd9db1da7061`. This does not validate live TextEdit typing, OCR end-to-end integration or the separate `MODEL_FILE_UNAVAILABLE` inference path. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-12-16 — Batch G Driver-owned Product Runtime resolution validation

The Wan and CogVideoX Product Drivers now own the Runtime-resolution hook used by the generic execution registry. The registry checks the ready model resolution against the exact Driver descriptor, delegates Runtime resolution to that Driver, and validates returned Driver identity, host target and Runtime-result invariants. The Product API no longer accesses the Runtime compatibility resolver directly on these family generation paths. Developer-local validation at source HEAD `f896da42e8f5402beb711d677f729c16c5e4df2c`: **129/129** focused Backend tests passed; scoped Ruff, targeted compileall and repository-root `git diff --check` passed. This does not qualify real model-backed inference, production Runtime/model/accelerator revisions or universal compatibility. Remaining Product lifecycle orchestration is still open. See ADR-144, UVG-01 and Validation Log.


## 2026-12-16 — Batch G Registry-owned Product generation lifecycle validation

The managed Wan and CogVideoX API paths now call the generic registry lifecycle entry point, which sequences Driver-owned request construction, registered execution and Driver-owned Product finalization into a validated execution bundle. Developer-reported validation at source HEAD `53791a3ec44bf969c019b057ccfe66d5df91d516`: **129/129** focused Backend tests passed; scoped Ruff, targeted compileall and repository-root `git diff --check` passed. Expected negative-path parameter-validation logs did not fail the suite.

The API continues to own preflight identity resolution, progress/disconnect monitoring, Wan transcoding and transient-asset registration. Native ComfyUI remains isolated. This does not qualify real model-backed inference, production Runtime/model/accelerator revisions, universal compatibility or actual inference cancellation. Batch G remains open. See ADR-144, UVG-01 and the Validation Log.


## 2026-12-16 — Batch G Product request-task lifecycle validation

An application-owned `VideoGenerationProductService` is now composed at Backend startup and handles disconnect polling plus cancellation/reaping for managed Wan/CogVideoX request tasks and Wan transcoding. The API preserves the existing HTTP 499 cancellation response; Native ComfyUI remains on its separate lifecycle path. Developer-reported local validation passed **102 tests and 34 subtests**, with one non-failing AnyIO pytest deprecation warning; targeted Ruff, compileall and repository-root `git diff --check` passed. See `docs/history/VALIDATION_LOG.md`, ADR-144 and UVG-01.

This lifecycle boundary cancels MYAGENT's awaited Driver/client coroutine only; it does not prove remote Runtime or external inference-process termination. Remaining API callback inversion and Product orchestration ownership gaps keep Batch G open. Real model-backed inference and production Runtime/model/accelerator qualification remain unestablished.


## 2026-12-16 — CU-J.3 validation status

The focused visual-target-resolution/native-input regression suite has developer-reported **47 passing tests** (7 subtests), and targeted Python compileall, Swift typecheck and repository diff-check completed without diagnostics at local HEAD `9e91cd113114f0d8fe62fa9dd474e1f44b2171a9`. Ruff reported one Python 3.10 compatibility annotation inconsistency (UP017); a test-only consistency fix is committed separately and requires rerun. CU-J.3 remains partial pending post-fix local validation and live macOS Retina/multi-display acceptance. See `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md` and `docs/history/VALIDATION_LOG.md`.


### Batch G status update — 2026-12-16

The managed Wan/CogVideoX dedicated generation paths now dispatch Product execution through the application-owned `VideoGenerationProductService.execute_generation`. The API retains preflight, progress/disconnect handling, Wan transcoding and transient asset registration. Native ComfyUI remains independent. Developer-reported focused validation at source HEAD `b6080f83a5679de3f82f259dceb5a75ea5147b1e` passed: 104 tests, 34 subtests, Ruff, compileall and repository-root diff check; one non-failing AnyIO pytest-plugin deprecation warning.

Batch G remains open: generic `POST /generate/driver` still has legacy callback inversion in composition. This increment does not qualify model-backed inference, external process cancellation or universal model-family compatibility.


### Batch G status update — 2026-12-16 (generic Product dispatch)

The generic `POST /generate/driver` API handler now delegates registered Product dispatch through `VideoGenerationProductService.execute_registered_product`; service-side binding validation and regression coverage were added. The dedicated managed Wan/CogVideoX routes continue to dispatch through `execute_generation`. Developer-reported focused local validation at source HEAD `26ed0eaabdcf2cf0be9a32bc252345fed8e1fe03` passed: **106 tests, 34 subtests**, scoped Ruff, targeted compileall and repository-root diff check; one non-failing AnyIO pytest-plugin deprecation warning.

The legacy callback inversion in `main.py` / `VideoGenerationExecutionComposition` remains unresolved, so Product orchestration ownership is not yet fully centralized and Batch G remains open. Preserve API preflight, progress/disconnect handling, cancellation, Wan transcoding and transient asset registration; Native ComfyUI remains independent. No real model-backed inference, external inference-process cancellation or universal compatibility is claimed. See ADR-144, UVG-01 and `docs/history/VALIDATION_LOG.md`.

### 2026-12-16 — Batch G focused Product registration validation

Developer-local validation at source HEAD `ff1d7174944efecafe41209c073384b894175c41` passed for the focused Product-service, Video API, execution-composition and execution-contract suites: **106 passed, 34 subtests passed, 1 non-failing AnyIO deprecation warning**. Ruff, targeted compileall and repository-root `git diff --check` also passed. The CogVideoX generic Product regression now registers through `VideoGenerationProductService`, matching the Wan fixture.

Batch G remains open: generic callback inversion / full application-level Product orchestration ownership migration remains outstanding. This validation is not evidence of real model inference, production Runtime qualification, external inference cancellation, or universal compatibility. Native ComfyUI remains a separate execution boundary.



### 2026-12-16 — CU-J.4 focused action-catalogue validation

Developer-reported local validation at HEAD `05a98536f13f3b6df1f0634fe56674313ea5ff4b` passed: Ruff on the eight scoped implementation/test files reported **All checks passed!**; focused pytest reported **99 passed, 7 subtests passed**, with one non-failing AnyIO pytest-plugin deprecation warning; `git diff --check` was clean. CU-J.4 remains **PARTIAL** pending live macOS/TCC action acceptance and full Desktop↔Backend end-to-end validation.


## 2026-12-16 — Batch G Product Driver-owned executor binding

Trusted composition now registers Wan and CogVideoX Product executors through methods bound to their exact registered Driver instances. The Product service validates both payload-builder and executor identity and rejects foreign-instance callbacks. The current change removes free-standing family orchestration callback injection from `main.py` and adds focused regression coverage. Local validation is pending because the connected environment could not clone the repository (DNS unavailable); no PASS is claimed. Batch G remains PARTIAL pending local validation and the remaining transport-neutral orchestration boundary. See ADR-144, UVG-01 and the Validation Log.


## 2026-12-16 — Batch G Product dependency binding hardening

Wan and CogVideoX registered Product entrypoints now require the typed request context and explicit application-composed Product dependencies. Their hidden module-global fallback is removed; missing composition fails closed with `VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE`. Two focused Driver regressions were added. Local validation is pending; Batch G remains partial. See ADR-144, UVG-01 and the Validation Log.

## 2026-12-16 — Batch G Product parameter-boundary regression correction

The managed Product API now distinguishes Driver-owned public Product payload fields from the low-level execution parameters in the immutable Driver descriptor. Wan declares its Product profile/output-format field names explicitly; other Drivers default to descriptor names. CogVideoX frame-sequence validation remains in Product orchestration so its typed error is preserved. API regression fixtures now register manually composed Wan and CogVideoX Product executors through the application Product service. Developer-local rerun is pending; Batch G remains PARTIAL. See ADR-144 and docs/history/VALIDATION_LOG.md.


## 2026-12-16 — Batch G focused Product parameter-boundary validation

Developer-local validation at exact HEAD `e6372833076da3bac39b2f88d07a48a48bce3017` passed: focused Product service/API/execution-contract/Wan/CogVideoX pytest **127 passed, 34 subtests passed**, one non-failing AnyIO pytest deprecation warning; scoped Ruff passed; targeted compileall and repository-root `git diff --check` emitted no diagnostics. This accepts the named regression slice only. Real model-backed inference, production Runtime/model/accelerator qualification, external process cancellation and universal compatibility remain unproven. Batch G remains PARTIAL. See ADR-144, UVG-01 and `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Developer-local verification follow-up (pytest PASS; Ruff fix pending rerun)

Developer-reported validation at exact HEAD `f285e94106945fcababbd03a55e8864508e8e119`: focused pytest **128 passed, 34 subtests passed**, with one non-failing AnyIO `CallSpec2` deprecation warning; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. Ruff found one `I001` import-order issue in `video_generation_product_orchestration.py`. That import-only correction was committed as `abc23becb8dec23ebe23b215f5f02b3be6c7ceff`. Ruff has not yet been rerun at the corrected HEAD, so lint acceptance remains PENDING. This does not change the scoped pytest result and does not complete Batch G.


### 2026-12-16 — Latest Batch G validation update

The developer-reported scoped Ruff rerun after pulling the latest `main` passed for the Product orchestration module, API adapter and Product-service regression tests (`All checks passed!`). The rerun did not include a local `git rev-parse HEAD`, so no local SHA is assigned. Earlier pytest (128 passed, 34 subtests), compileall and repository diff-check evidence remains tied to the earlier reported checkout. Batch G / ADR-144 remains PARTIAL; model-backed inference, production Runtime/hardware qualification, external process cancellation and universal compatibility are still outstanding. See `docs/history/VALIDATION_LOG.md`.


### 2026-12-16 — Batch G Product dependency bundle hardening

The managed Product request context now requires the application-composed dependency bundle. All seven dependency adapters are validated as callable at construction, and the API adapter no longer exposes an optional dependency argument. Regression tests cover missing/untyped bundles and each malformed adapter. Local validation is pending; Batch G / ADR-144 remains PARTIAL. See the ADR-144 protocol and docs/history/VALIDATION_LOG.md.


### 2026-12-16 — Latest Batch G Product dependency validation

Developer-reported local validation after the Product dependency-bundle SIM117 cleanup: scoped Ruff returned **All checks passed!**; focused Product service/API/Wan/CogVideoX pytest completed **95 passed, 43 subtests passed**, with one non-failing AnyIO `CallSpec2` deprecation warning; targeted compileall completed without diagnostics. The local checkout SHA and repository-root `git diff --check` result were not supplied. The style correction is committed on `main` as `02de0780e71703c75c2f2b4beba1e01fd1e98a8d`, but that remote commit is not assumed to be the tested local SHA. Batch G / ADR-144 remains PARTIAL pending real model-backed inference, production Runtime/hardware qualification, external inference-process cancellation and universal compatibility. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Batch G Managed ComfyUI Product lifecycle service integration

The catalogued Managed ComfyUI video endpoint now delegates bounded progress-record reservation and disconnect-aware execution-task waiting to the application-owned VideoGenerationProductService. The API no longer performs its own unsafe progress-record pruning/eviction, so active requests cannot be displaced by capacity pressure. Typed duplicate/capacity failures preserve the service's HTTP-neutral status/code projection; disconnect continues to map to HTTP 499. Regression coverage verifies duplicate active Request ID preservation and fail-closed behavior when all 64 records are active. This does not change the separate user-owned Native ComfyUI workflow lifecycle. Output provenance validation and transient Chat asset publication remain API responsibilities in this increment. Source/test commit: `d3c017a907c4cba0f24d3cc17f1f72cd75b5c93c`. Local validation is pending; Batch G remains PARTIAL.


## 2026-12-16 — Batch G Managed ComfyUI lifecycle validation checkpoint

Developer-confirmed local checkout at `7a522cc1a9c62ba315c72db50db9c979d563425e`: focused Managed ComfyUI/Product/API pytest **93 passed, 51 subtests passed**; scoped Ruff **All checks passed!**; targeted compileall and repository-root `git diff --check` completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. The Managed ComfyUI lifecycle integration is locally validated at this exact revision. Batch G / ADR-144 remains **PARTIAL**: output provenance/finalization and transient asset lifecycle ownership, external inference-process cancellation, Desktop Chat acceptance, real model inference, production Runtime/hardware qualification and universal compatibility remain open. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Batch G Managed ComfyUI Driver-owned output finalization

The catalogued Managed ComfyUI Driver now owns the bounded Product result projection and output provenance checks through the existing registry finalization contract. The registry revalidates the exact registered Driver identity and request/result provenance. The API consumes the finalized result and still owns request-scoped transient Chat asset publication and HTTP mapping. Source/test commits: `d4f2c34b2bf9b4ac7ca2fc4c75626639a2b104a0`, `c93cac30fd03b7379b285deebd0714078842148c`. Local validation is pending. Batch G remains PARTIAL; transient asset lifecycle ownership, external process cancellation qualification, Desktop Chat acceptance, real model inference and production Runtime/hardware qualification remain open.

## 2026-12-17 — Batch H focused observability/finalization validation PASS

Developer-local validation of the bounded runtime observer composition, measured Driver progress telemetry and Driver Product-finalization events passed: 62 focused Backend tests; scoped Ruff check; final three-file Ruff format check; targeted compileall; and repository-root `git diff --check`. Final reported checkout: `df6488b39cee8a38e594fc4e8fbb990c252c4e0d`. This is a focused slice PASS only; Batch H remains PARTIAL pending decoded-frame inspection, transient asset lifecycle, external process cancellation and real model/family qualification.



## 2026-12-17 — Batch H strict output-inspection schema validation

- Local checkout fast-forwarded to `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **All checks passed** at `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff format --check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **2 files already formatted** at the same HEAD.
- Focused pytest was run immediately before the formatter-only test-layout commits: **23 passed, 5 subtests passed**, with one non-failing AnyIO deprecation warning, at parent `a81edc7400598f62196bfd537455aec2642f9f60`. The subsequent commits `891adb1da83dd385b980d343d8c271a2cfba61c8` and `2d7072317f66eef95cf1eb7fe3941dd8a158192c` only adjusted test formatting; pytest was not rerun at the final HEAD.
- Earlier at `a81edc7400598f62196bfd537455aec2642f9f60`, targeted compileall and repository-root `git diff --check` completed without diagnostics; the later commits only changed test formatting.
- Acceptance: strict `driver_output_inspected` projection and its focused regression tests are accepted for this validation slice. Batch H / ADR-144 remains **PARTIAL**; this does not establish real model inference, output quality, or universal model-family qualification.


## 2026-12-17 — Batch H Product request-task repeated-cancellation cleanup validation

- Developer-local checkout: `d321d2baa6826b3e55715684a52a5bdce22bc824`.
- Focused suite `python -m pytest -q tests/test_video_generation_product_service.py`: **32 passed, 19 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.
- Scoped `ruff check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **All checks passed**.
- Scoped `ruff format --check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **2 files already formatted**.
- `python -m compileall -q agent/inference/video_generation_product_service.py`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.
- The shell was already in `backend/`; the attempted nested `cd backend` therefore returned “No such file or directory”. The pytest and scoped Python/Ruff commands nevertheless ran from the correct `backend/` directory, and the final `cd ..` returned to repository root for `git diff --check`.
- Acceptance: request-task cleanup regression, including repeated cancellation of the waiter while the child task is handling cancellation, is **locally validated PASS**. Cancellation still only guarantees cancellation/reaping of the awaited Python task; it does not prove remote Runtime, external process, or accelerator-kernel termination. Batch H / ADR-144 remains **PARTIAL**.


## 2026-12-17 — Batch H strict Driver output-finalization telemetry

The `driver_output_finalized` schema now requires Driver identity and measured duration for success/failure, an exact bounded five-field success projection, and a stable-reason-only failure projection. Regression tests reject missing correlation/duration, incomplete or extra success attributes, invalid values and malformed failures. Source/test commits: `5f9d2708e591258795336a8fd0d60696fc62ff13`, `35ba2b5b9be66888932b782a7ce6371b7b7ee0a1`; formatter-only commit: `037e5e54f03a7db7aaa9b76c10cfd943dc92cfb5`. Developer-local focused validation after formatting: 65 passed, 23 subtests passed; Ruff format check, Ruff lint, targeted compileall and root diff-check passed, with one non-failing AnyIO `CallSpec2` deprecation warning. The validation output omitted the exact local HEAD, so no SHA-at-validation claim is made. Batch H remains PARTIAL; real model inference, output quality and universal family qualification are not established.


## 2026-12-18 — ComfyUI bundled Runtime and ADR-144 integration plan

Batch CUI-6 (CUI-601–CUI-607) is registered in `myagent.comfyui-bundled-runtime-installation.v1`. It defines explicit integration between the future offline-installed ComfyUI Base Runtime and the existing ADR-144 Universal Video Driver path plus ComfyUI image/video adapters: shared Managed Runtime Registry identity, production Runtime Resolver, existing Driver Registry, Application Composition Root registration, independent readiness dimensions, end-to-end integration tests and ADR-147 user-owned environment compatibility. Installing the Base Runtime alone must not activate image/video capability. Existing Runtime trust, dependency closure, Host isolation, model/workflow/node admission and target qualification blockers remain fail-closed. This is a task registration only; no implementation or local validation is claimed. Contract registration commit: `6b0c263cb696e663210909c423f2d5ff6cc07260`.


## 2026-12-18 — CUI-104 dependency closure re-audit

Rechecked the pinned ComfyUI 0.46.4 metadata and current repository state. Upstream declares `requires-python >=3.10` only; the Pylint Python 3.12 setting is not runtime compatibility evidence. Its requirements mix pins, ranges and unpinned Torch/Torchvision and do not provide a complete transitive, target-specific wheel lock. ComfyUI Manager is separately listed and is not implicitly part of Base Runtime. GPL-3.0 applies to the pinned source; dependency SBOM/notices remain open. No target/CPython ABI is approved, so CUI-104 remains BLOCKED and no wheelhouse/candidate may be claimed. Explicit target/hardware selection must precede reproducible wheel closure and offline installation. Details in `docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md` section 9. No code/tests/local validation are claimed. Contract gate commit: `226241fb0ee0d00ec09e903927cca8f3a63c2e3b`.


## 2026-12-18 — ComfyUI Managed Bundled Runtime target decision (historical Python candidate; superseded by section 11)

The initial product target is fixed to macOS 15+ / Apple Silicon (ARM64). CPython 3.12 was the initial ABI candidate at this checkpoint, not a final lock; the later audit refined the first candidate to CPython 3.13 and retained 3.12 as fallback. Public wheel metadata does not prove the full pinned ComfyUI dependency closure or offline installability. CUI-104 remains blocked until a reproducible macOS build, full wheelhouse/hash lock, MPS probe, SBOM/license review and network-disabled installation are evidenced. This decision applies only to the MYAGENT-managed bundled base Runtime; it does not change ADR-147 ownership of Native/User-Owned environments, models, workflows or Custom Nodes. See docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md section 10.


## 2026-12-18 — ComfyUI dependency audit refinement

The ComfyUI Managed Bundled Runtime product target remains macOS 15+ / Apple Silicon (ARM64). CPython 3.13 is the first ABI candidate; CPython 3.12 is retained as a comparison/fallback candidate. Current upstream installation guidance describes 3.13 as very well supported and 3.12 as fallback. Public wheel metadata for selected key dependencies is encouraging but does not establish full transitive closure or installability. CUI-104 remains blocked pending actual target-host resolution, complete hashed wheelhouse/lock, SBOM and license review, network-disabled installation and MPS/runtime probes. See `docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md` section 11.


## 2026-12-18 — CUI-104 بررسی reuse ابزارهای Diffusers

ممیزی کد موجود نشان داد builder و audit مربوط به Diffusers به CPython 3.14.6+، schemaهای cp314 و root requirements مختص Diffusers مقید هستند؛ بنابراین برای ComfyUI با CPython 3.13 candidate قابل استفاده مستقیم نیستند. فقط الگوهای عمومی مانند resolver روی target host، wheel-only، hash verification، metadata audit، SBOM و Mach-O review می‌توانند پس از طراحی قرارداد مستقل ComfyUI بررسی شوند. هیچ resolver/wheelhouse/SBOM یا نصب ComfyUI اجرا/تولید نشده است. CUI-104 همچنان BLOCKED / IN PROGRESS است. جزئیات در بخش 12 گزارش ممیزی.

## CUI-104 implementation status — 2026-12-18

The first ComfyUI-specific macOS target-host resolver evidence collector and regression tests have been added. Stable PyPI resolution is exploratory only; the upstream-recommended Apple-Silicon nightly profile remains fail-closed pending a trusted immutable macOS source. Run separately on physical macOS 15+ ARM64 with CPython 3.13 and 3.12. Local tests and target resolution have not yet been executed; CUI-104 remains BLOCKED / IN PROGRESS.

## CUI-104 local validation follow-up

Initial developer validation: 10 focused tests passed on the initial resolver commit; Ruff and formatting findings were then corrected directly on main. The remediation has not yet been rerun by the developer, so current lint/format status remains unverified. Target-host resolution on macOS 15+ ARM64 is still pending.


## 2026-12-18 — CUI-104 resolver local validation follow-up

Developer-reported validation at `bf24375299b67c55c4c3c0a672af6f819edcc781`: focused tests **10 passed**; Ruff format check passed; compileall and diff-check emitted no diagnostics. Ruff found one remaining `I001` import-order issue in the resolver test file, corrected in `d04294f566cfc12096b6e23b206bbfbb5abcb372`. The corrected HEAD still requires local rerun; no lint PASS is claimed for it. CUI-104 remains BLOCKED pending target-host resolution and full dependency closure.


## 2026-12-18 — Resolver import-order follow-up

At `77710b59bc18962cc337c7b2682f0e81de0c1d74`, developer reported 10 focused tests passing, format check passing, and compileall/diff-check without diagnostics; Ruff still reported `I001`. A second import-order adjustment was committed as `82c6cd7f1dffc2de3077f2b0cf75bd88b36cf25a`. New-HEAD validation remains pending.

آخرین وضعیت CUI-104 resolver: روی HEAD `a241c9fe74e843e676ce4690c5295162a77e7b3b`، 10 تست و Ruff format موفق بودند و compileall/diff-check diagnostic نداشتند؛ Ruff check یک `I001` باقی گذاشت. Import ordering مطابق diagnostic دقیق Ruff در commit `8dca3b29b174f83a82b3cc6921fee0020ebe355e` اصلاح شد؛ rerun روی HEAD جدید pending است. CUI-104 همچنان BLOCKED / IN PROGRESS است.


Latest CUI-104 resolver check: developer validation at `3b6a5914fdee2a578d6397a38257806f9610f6e5` reported 10 focused tests passed, Ruff format passed, and compileall/diff-check without diagnostics; Ruff still found one `I001`. Import grouping was adjusted in `24e2cd167b3fc0336c85a755c961399afa0584d4`; local revalidation is pending. CUI-104 remains BLOCKED / IN PROGRESS.


CUI-104 resolver: the latest developer run at `d48f439893c4ddafa0bc4f8da5e39436258ea59e` had 10 tests passing, format/compileall/diff-check clean, and one Ruff `I001`. Standard-library import grouping was adjusted in `afed948126efd7d3b27fc7074632b634c4e72cde`; revalidation is pending. CUI-104 remains BLOCKED / IN PROGRESS.

### CUI-104 resolver lint checkpoint (2026-12-18)

The developer supplied Ruff's exact I001 diff; its single surplus blank line was removed in commit `16a4f5f11f3208299565132a6745371a9214a3d4`. Ruff rerun on the corrected HEAD is pending. CUI-104 remains BLOCKED / IN PROGRESS.

### CUI-104 resolver focused validation checkpoint (2026-12-18)

Developer-local checks at `0b18374875203026778ee1670321867a34a86025`: scoped Ruff and format checks passed; 10 focused tests passed with one non-failing AnyIO deprecation warning; targeted compileall and repository-root diff-check emitted no diagnostics. This is a focused implementation/test PASS only; CUI-104 dependency closure remains BLOCKED / IN PROGRESS.

### CUI-104 target-host resolver results (2026-12-18)

Physical macOS ARM64 runs completed successfully for CPython 3.13.18 and 3.12.16 against pinned ComfyUI 0.46.4. Both stable-PyPI dry-run reports contain the same 87 package names, versions and Requires-Dist metadata; 16 wheel filenames/hashes differ by ABI. Key versions include torch 2.16.0 and torchvision 0.29.2 in both reports. CPython 3.13 remains the primary candidate and 3.12 the fallback/comparison candidate, not a final lock. The upstream pinned Apple-Silicon README recommends PyTorch nightly, so the stable-PyPI Torch selection still requires a trusted immutable source decision. Wheel-byte verification, complete lock/wheelhouse, SBOM, offline installation, ComfyUI startup/API and MPS tests remain open. CUI-104 remains BLOCKED / IN PROGRESS. See audit report section 20 and validation log.


## 2026-12-18 — ComfyUI CUI-1 dual-ABI resolution checkpoint

توسعه‌دهنده روی macOS 27.2.1 / Apple Silicon ARM64، resolver را با موفقیت روی CPython 3.13.18 و 3.12.16 اجرا کرد. هر دو گزارش stable-PyPI دارای 87 توزیع با package set، نسخه‌ها و Requires-Dist یکسان هستند؛ 16 Wheel به دلیل ABI در filename و SHA-256 متفاوت‌اند. نسخه‌های مهم شامل torch 2.16.0 و torchvision 0.29.2 است. CPython 3.13 candidate نخست و 3.12 گزینه مقایسه/fallback باقی می‌ماند؛ ABI نهایی قفل نشده است.

این شواهد فقط metadata resolution را تأیید می‌کند. دانلود و hash verification بایت Wheelها، closure مستقل، lock، wheelhouse، SBOM/license، نصب بدون شبکه، startup/API و MPS هنوز انجام نشده‌اند. اختلاف مهم PyTorch نیز باز است: README پین‌شده برای Apple Silicon nightly را توصیه می‌کند، در حالی که resolver فعلی stable PyPI را انتخاب کرده است. بنابراین CUI-104 همچنان BLOCKED / IN PROGRESS و CUI-1 همچنان PARTIAL است. جزئیات در بخش 21 گزارش ممیزی و بخش 14 قرارداد ثبت شده‌اند.


## 2026-12-18 — ComfyUI CUI-104 metadata closure auditor added

ابزار مستقل backend/scripts/audit_comfyui_macos_resolution.py و تست‌های regression آن برای ممیزی گراف PEP 508 بر پایه evidence resolver اضافه شدند. ابزار Source/root identity، target و ABI، marker environment، wheel tags، version constraints، extras و reachability را fail-closed بررسی می‌کند. این ممیزی فقط metadata pip report را مصرف می‌کند؛ بایت Wheelها را دانلود یا verify نمی‌کند و lock/wheelhouse/SBOM یا runtime نصب‌پذیر تولید نمی‌کند. تست‌های جدید هنوز توسط توسعه‌دهنده اجرا نشده‌اند و PASS ادعا نمی‌شود. CUI-104 همچنان BLOCKED / IN PROGRESS و CUI-1 همچنان PARTIAL است. جزئیات در بخش 22 گزارش ممیزی و بخش 15 قرارداد ثبت شده‌اند.


### تکمیل target binding ممیزی ComfyUI

ممیزی dependency closure اکنون SOABI دقیق و نسخه packaging را نیز کنترل می‌کند و برای resolver section خراب یا ABI جایگزین fail-closed است. تست‌های جدید هنوز اجرا نشده‌اند؛ CUI-104 همچنان BLOCKED است.


## 2026-12-18 — ComfyUI CUI-104 fixture validation correction

اجرای اولیه تست ممیزی توسط توسعه‌دهنده با Python 3.14.6 برابر ۵ شکست و ۷ موفقیت بود؛ fixture برای همه rootهای pinned نسخه 1.0 ساخته بود و با pinها/حداقل نسخه‌های واقعی سازگار نبود. fixture اکنون نسخه مطابق Requirement را تولید می‌کند و import/formatting نیز اصلاح شده‌اند. اجرای پس از اصلاح هنوز گزارش نشده است؛ بنابراین PASS ثبت نمی‌شود و CUI-104 همچنان BLOCKED است. جزئیات در بخش ۲۳ گزارش ممیزی و بخش ۱۶ قرارداد آمده است.


## 2026-12-18 — ComfyUI CUI-104 marker اختلاف دو ABI روشن شد

Diagnostic توسعه‌دهنده metadata دقیق سه dependency را بررسی کرد: aiohttp==3.14.5، aiosignal==1.4.0 و httpx2==2.18.1 هرکدام requirement برای typing-extensions با marker شرطی python_version < "3.13" دارند. این marker در CPython 3.12.16 فعال و در CPython 3.13.18 غیرفعال است؛ بنابراین سه edge اضافه در گراف 3.12 رفتار مورد انتظار PEP 508 است، نه نقص closure. Metadata closure sub-gate هر دو ABI همچنان PASS است. این توضیح، CUI-104 را نمی‌بندد: wheel bytes، lock/wheelhouse، SBOM/license، نصب آفلاین، startup/API، MPS، PyTorch provenance و publisher trust همچنان باز هستند؛ CUI-104 BLOCKED و CUI-1 PARTIAL باقی می‌مانند.


## 2026-12-18 — ComfyUI CUI-104 wheel acquisition implementation

پیاده‌سازی اولیه ComfyUIWheelhouseAcquirer و تست‌های واحد آن اضافه شد. این مرحله روی target-host evidence و closure audit همان evidence مقید است، closure را مجدداً اجرا می‌کند، release metadata رسمی PyPI را برای هر package/version با filename، URL و SHA-256 گزارش pip تطبیق می‌دهد، size محدودشده را دریافت می‌کند و بایت Wheelها را در staging خصوصی دانلود و مستقل hash می‌کند. انتشار wheelhouse پس از تکمیل تمام artifactها atomic است. هیچ Wheel استخراج، import، نصب یا اجرا نمی‌شود و publisher identity تأیید نمی‌شود. سقف‌ها 2 GiB برای هر Wheel و 12 GiB برای کل مجموعه‌اند.

فرمان CLI پس از pull:
    
    python -m agent.inference.comfyui_wheelhouse_acquisition --evidence <resolution-evidence.json> --audit <closure-audit.json> --destination-root <private-wheelhouse-root> --consent

کد و تست‌ها هنوز روی دستگاه توسعه‌دهنده اجرا نشده‌اند؛ بنابراین validation برابر PENDING است و هیچ wheelhouse واقعی یا PASS ثبت نمی‌شود. CUI-104 همچنان BLOCKED و CUI-1 همچنان PARTIAL است. PyPI hash تطبیق byte integrity است، نه publisher authentication؛ lockfile، bundle، SBOM/license، offline install و Runtime qualification مراحل بعدی هستند.


## 2026-12-19 — ComfyUI source archive extraction hardening (VALIDATION PENDING)

The direct upstream offline acquisition path now validates and streams source ZIP members manually rather than using `extractall()`. It rejects unsafe paths, encrypted/symlink/special members, duplicate and case-fold collisions, file/directory path conflicts and oversized/high-ratio entries. Required ComfyUI Core source layout is checked before venv creation. Regression coverage was added for symlink and case-insensitive collisions. Local pytest/Ruff/compileall have not been run for this HEAD; no PASS is claimed. CUI-104 remains BLOCKED. See contract section 29.12 and audit section 47.


## 2026-12-19 — ComfyUI offline install postconditions (VALIDATION PENDING)

The direct offline installer now runs `pip check` and requires Torch/TorchVision imports plus an available MPS backend before publishing the runtime directory. Failed checks abort publication. Regression coverage asserts both checks are invoked. No local test/static or physical Apple Silicon evidence exists for this HEAD; no PASS is claimed. See contract section 29.13 and audit section 48.


The install regression additionally verifies that a failed MPS probe leaves the final runtime path unpublished. Test fixtures now use actual newline escapes. Validation remains pending.

## 2026-12-19 — Desktop Dart parser repair (VALIDATION PENDING)

Repaired truncated ComfyUI offline-install SHA-256 validation and malformed ComfyUI/Diffusers review method boundaries in `desktop/lib/services/native_inference_service.dart`. The reported `String`, `Map`, `RegExp`, and collection type errors in dependent Desktop files were consistent with parser fallout from these syntax defects. This is a source repair only: Flutter analyze, Desktop tests and the macOS build have not been run locally, so no PASS is claimed. Re-run validation on the developer Mac before considering this repaired.

## 2026-12-19 — Desktop runtime service duplicate cleanup (VALIDATION PENDING)

`desktop/lib/services/native_inference_service.dart` contained repeated copies of runtime-service methods and malformed ComfyUI/Diffusers review boundaries. The repeated method blocks were deduplicated to one declaration each, and truncated digest-validation expressions were restored. A source-level structural scan found no duplicate static method declarations or malformed raw-regex boundaries. This does not establish Dart compilation: developer-local Flutter analysis, Desktop tests and macOS build remain pending, and no PASS is claimed.

## Desktop analyzer follow-up (2026-12-19)
The latest developer `flutter analyze` output exposed two code defects: the shared SHA-256 regular-expression constant was missing, and the ComfyUI install flow called an undefined inventory-refresh method. The constant is restored and the call now uses the existing `_refreshRuntimeActivationStatus()` method. Re-run `flutter analyze`, `flutter test`, and `flutter build macos` locally; this patch has not yet been locally validated.

## 2026-12-19 — ComfyUI official upstream resolver correction (VALIDATION PENDING)

The direct offline downloader previously queried the legacy `comfyanonymous/ComfyUI` GitHub API endpoint even though the official source, project inventory and runtime catalog use `Comfy-Org/ComfyUI`. The resolver, codeload URL and direct bundle manifest now use `Comfy-Org/ComfyUI`; install-side manifest validation uses the same identity. Regression coverage was added. Source commits: `437c0110ff2b027c9fa84f74d24b605bf2bc3618` and `829bcbd6c7a41408ddd39bbba5db70f9ca57d663`. Local tests/static checks and real Apple Silicon download/install are pending. CUI-104 remains BLOCKED; this fix does not claim runtime installability.

## 2026-12-19 — ComfyUI acquisition progress delivery (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The direct official-source acquisition now runs as a durable `RuntimeInstallOperationManager` operation. The authenticated acquire endpoint returns HTTP 202 and an opaque operation ID; Desktop polls the existing operation status endpoint and can request cooperative cancellation. Backend progress events use the existing bounded stage/completed/total projection. The source ZIP phase reports byte counts and a percentage when the upstream response supplies a valid Content-Length. The dependency phase reports bounded pip-output activity but deliberately keeps an indeterminate progress bar because pip does not expose a reliable total transfer size through the current non-TTY subprocess path. No dependency percentage is fabricated.

After successful completion, Desktop requests a dedicated result endpoint. Backend re-resolves the bundle path from its managed storage root and verifies its file type, declared size and SHA-256 before returning the local path to the authenticated Desktop. The operation snapshot itself does not expose local paths. Cancellation is checked while streaming source bytes and while pip is running; the pip child is terminated with a bounded kill fallback.

Source commits: e9265b1dae4741dc29221c37c7cb7752403b724e, 61d3eb35e880edecc515c547bf92f681fb4802f7, b7d762cc3f7b6bc3c9ac22314df400b114cc8601, f7f7918fa38cdccefa3ca9626d9adbec4a5a0b26, 83ec68a94c982081d0174b7b882dce41785bdb53, 51b2463c4179c0c2314ec14eaefb24e1abc03f07. Current implementation revision: 51b2463c4179c0c2314ec14eaefb24e1abc03f07.

No developer-local tests, Ruff, Dart format, Flutter tests/analyzer, compileall or live acquisition have been run for this increment. Validation is pending. This progress UI does not establish complete dependency closure, publisher authentication, successful offline installation, ComfyUI startup/API readiness or MPS qualification. CUI-104 remains BLOCKED and CUI-1 remains PARTIAL.

