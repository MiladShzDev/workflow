## Runtime-install operation preflight — 2026-10-26 (SOURCE UPDATED; VALIDATION PENDING)

- [x] Validate the release acquisition config, app-managed runtime directory, and pre-provisioned replay checkpoint before persisting a new async install operation.
- [x] Add a regression test for the bundled empty config, requiring fail-closed 503 and no queued operation.
- [ ] Run focused backend API/operation tests, `python -m compileall -q api agent/inference tests`, and `git diff --check` locally.
- [ ] Obtain reviewed release-owned endpoint, host allowlist, public Ed25519 key/key ID, signed manifest, and verified runtime artifacts; do not fabricate these inputs.
- [ ] Run clean-machine macOS 15 install-to-generation E2E and record evidence.

Commits: `0b9bd1db7bfb8eb7afebd1d50b3f5911b7430491` and `534e9dc9832132ea57dc3de559279fb2e01dd2b3`, `bd6539943ef67734b1a7dabea14bde570b95260f`. No local validation is claimed. The checked-in acquisition config remains `{}`; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (PINNED SOURCE/ARTIFACT AUDIT TOOL ADDED; VALIDATION PENDING)

- [x] Added `backend/scripts/audit_llama_cpp_build.py`: requires a clean local checkout at an exact Git object ID, checks the origin against the official `ggml-org/llama.cpp` repository, and records measured archive metadata through the existing safe inspector.
- [x] Added `backend/tests/test_audit_llama_cpp_build.py` for pinned revision, dirty checkout, origin rejection, and non-trust reporting.
- [ ] Run the focused audit, inspector, draft-generator, signing, manifest contract/signature/fetcher tests locally and run compileall/diff checks.
- [ ] Establish source-to-artifact linkage with reproducible build/rebuild comparison and reviewed build configuration/toolchain evidence; the audit report deliberately does not claim this.
- [ ] Obtain real reviewed artifacts and release-owned endpoint/public trust inputs. The packaged acquisition config remains empty/fail-closed; no OS/architecture/backend package is declared supported based on this audit alone.

## Release manifest signing tool — 2026-10-25 (IMPLEMENTED; VALIDATION PENDING)

- [x] Added `backend/scripts/sign_runtime_manifest_v2.py`: validates the exact raw v2 payload against the existing package contract, enforces caller-provided artifact host allowlists, signs exact payload bytes with an operator-supplied Ed25519 PEM key, and self-verifies the signature/freshness before emitting the existing transport envelope format.
- [x] Signing refuses non-Ed25519 keys and POSIX private-key files with group/other permissions; output is written atomically with restrictive permissions.
- [x] Added focused tests for valid signing, host allowlist rejection, and expired manifests.
- [ ] Run the new signing tests and related manifest verification suites locally.
- [ ] Configure the release-owned public key/key ID and endpoint through a reviewed application release; provide actual llama.cpp package artifacts and verified digests/provenance.

The tool does not create or store signing keys, publish artifacts, provision the public trust root, or enable runtime acquisition by itself. Never use a developer/test key as the production trust root. Runtime acquisition remains fail-closed until release-owned configuration and real package metadata are reviewed and installed.

Example (run from `backend/` with a protected PEM file):
```bash
python scripts/sign_runtime_manifest_v2.py --payload /secure/release/runtime-manifest-v2.json --private-key-pem /secure/release/runtime-signing-key.pem --key-id release-2026 --allowed-host downloads.example.com --output /secure/release/runtime-manifest-envelope.json
```

---

## Debug backend trust-config parity — 2026-10-25 (IMPLEMENTED; VALIDATION PENDING)

- [x] The macOS debug backend now reads the same bounded, app-bundled `runtime-acquisition-config.json` resource as the packaged backend.
- [x] Trust settings are not inherited from the developer shell and are not accepted from user-editable configuration.
- [ ] Run macOS Runner unit tests and Flutter/backend focused tests locally.
- [ ] Supply reviewed release-owned endpoint, allowlisted host(s), public Ed25519 key/key ID, and signed llama.cpp package metadata before acquisition can be enabled.

This fixes a development/package integration mismatch only. The checked-in config remains empty, so runtime catalog verification and installation remain fail-closed. It does not create or approve trust material and does not prove clean-machine installation or real inference.

---

## Startup discovery and storage-aware model fit — 2026-10-25 (SOURCE CHANGES COMMITTED; VALIDATION PENDING)

- [x] Use the existing host status profile to trigger device-compatible Hugging Face model recommendations automatically on startup/refresh.
- [x] Probe local Ollama availability and show installed model identifiers in setup readiness.
- [x] Refresh the local Ollama inventory after a successful model pull.
- [x] Include available free space on the app-managed storage volume in device status and recommendation calculations; recommendations now require both advisory RAM and storage fit when storage is measurable.
- [x] Add regression coverage for storage-constrained recommendations, invalid storage values, and API storage propagation.
- [ ] Run focused backend and Flutter tests/analyzer locally; source changes are not yet validated.
- [ ] Add trusted, release-owned runtime acquisition configuration and verify real package provenance. Do not populate trust roots or package digests by guessing.
- [ ] Complete in-app installation of a supported engine on a clean machine, then download a model and run a real inference smoke test on supported OS/architectures.
- [ ] Validate cancellation/progress for model acquisition and packaged app lifecycle across supported platforms.

This closes integration gaps only. It does not install Ollama on a clean machine, enable runtime acquisition with the empty trust configuration, or establish end-to-end inference. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## Desktop runtime-operation recovery — 2026-10-25 (FOCUSED FLUTTER VALIDATION USER-REPORTED PASS; BACKEND/PLATFORM VALIDATION OPEN)

- [x] Add a read-only backend endpoint for the latest persisted runtime-install operation so Desktop can recover status after app relaunch without a client preference store.
- [x] Restore active progress and display terminal outcomes; backend startup marks stale active operations interrupted rather than resuming installation.
- [x] Keep recovery observational only: it never restarts downloads or activation.
- [x] Developer-reported from `desktop/`: `flutter test test/native_inference_service_test.dart` — 29 tests passed.
- [x] Developer-reported targeted `flutter analyze` after the string-interpolation cleanup — `No issues found!`; `git diff --check` produced no error output.
- [ ] Run focused backend tests and compile/diff checks after the latest operation-recovery changes; no new backend PASS is claimed here.
- [ ] Validate packaged app relaunch and private state permissions on macOS, Windows, and Linux.

The Flutter results are user-reported and were not independently executed by the assistant. Runtime acquisition remains fail-closed with the bundled configuration empty. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Cross-worker cancellation — 2026-10-25 (IMPLEMENTED; VALIDATION PENDING)

- [x] Durable operation cancellation intent is now polled by the active worker through the shared SQLite record, so a cancel request handled by another backend worker can reach installer checkpoints.
- [x] Add a regression test using two manager instances sharing the same operation database.
- [ ] Run `python -m unittest tests.test_runtime_install_operations -v` from `backend/`.
- [ ] Run `python -m unittest tests.test_native_inference_api -v`, `python -m compileall -q api agent/inference tests`, and `git diff --check`.
- [ ] Continue with restart/navigation recovery and clean-machine runtime-to-generation E2E; do not treat cross-worker cancellation as full crash recovery.

This change only improves cancellation signaling for an already-started operation. It does not change trust policy, add a manifest endpoint/key, populate the empty acquisition config, or enable acquisition. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Desktop operation API wiring — 2026-10-25 (VALIDATION PENDING)

- [x] Wire Flutter service start/status/cancel requests to backend operation endpoints.
- [x] Display current stage and available progress counters in Native Inference UI.
- [x] Expose user-triggered cooperative cancellation and await terminal backend status.
- [x] Add service tests for start, poll, cancel, and malformed operation IDs.
- [ ] Run Flutter tests and analyzer; no validation pass is claimed.
- [ ] Recover operation status across screen/app restart and backend process restart.

This UI slice does not enable acquisition; release trust configuration and end-to-end installation remain mandatory gates.

---

## Progress update — 2026-10-25 (BACKEND OPERATION API ADDED; VALIDATION PENDING)

- [x] Add process-scoped operation IDs and independently queryable install status.
- [x] Add explicit cooperative cancellation endpoint and progress stage/counter snapshots.
- [x] Serialize active runtime installs per backend process and define activation-vs-cancel race behavior.
- [x] Add focused manager and API gate regression tests.
- [ ] Run the new backend tests, compile check, and `git diff --check` locally; no validation pass is claimed.
- [ ] Wire Desktop service/UI progress polling and user cancellation.
- [ ] Add restart-durable operation recovery if required by the final lifecycle contract.
- [ ] Validate Windows/Linux, approved trust inputs and artifacts, and clean-machine runtime/model inference.

This backend slice does not enable acquisition. The acquisition config is still empty; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (82-TEST RUNTIME SECURITY BATCH PASS REPORTED)

- [x] Developer-reported local macOS run from `backend/`: manifest fetcher, trust/replay, signature verification, catalog-check API, manifest-v2 updater, native inference foundation, and system-profiler modules — **82 tests passed in 0.395s** (`OK`).
- [x] Developer-reported `python -m compileall -q api agent/inference tests` and `git diff --check` completed without reported errors.
- [x] Record the evidence as user-reported; the assistant did not independently execute the tests.
- [ ] Still required: Windows/Linux validation, Desktop progress/cancellation wiring, approved release trust inputs and verified artifacts, and clean-machine runtime + model end-to-end inference.

The batch improves confidence in unit-level trust, replay, manifest, installer and profiler behavior but does not establish production artifact acquisition or end-to-end acceptance. Runtime acquisition remains fail-closed. Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED**.

---

## Progress update — 2026-10-25 (LIVE-SOCKET REDIRECT TEST PASS REPORTED; NEXT SECURITY SUITE)

- [x] Developer-reported macOS run from `backend/`: `python -m unittest tests.test_native_inference_api -v` — all 31 tests passed in 0.804s (`OK`).
- [x] Developer reran after the captured HTTP 302 exception cleanup fix; the `ResourceWarning` is no longer present in the supplied output.
- [x] Developer-reported `python -m compileall -q api agent/inference tests` and `git diff --check` completed without reported errors.
- [x] Record this evidence as user-reported, not independently executed.
- [ ] Next local validation: manifest fetcher, trust/replay, signature verification, catalog-check API, manifest-v2 update, native inference foundation, and system profiler tests.
- [ ] Still required: Windows/Linux validation, Desktop progress/cancellation wiring, clean-machine runtime + model inference, and approved release trust inputs/verified artifacts.

The live redirect test uses a loopback HTTP socket; it is not HTTPS/TLS integration coverage. Runtime acquisition remains fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (TRANSPORT FAILURE TESTS PASS REPORTED; PHASE STILL OPEN)

- [x] Developer-reported macOS run from `backend/`: `python -m unittest tests.test_native_inference_api -v` — 28 tests passed in 0.221s, including the three new transport failure/cleanup tests and four Content-Length cases.
- [x] Developer-reported `python -m compileall -q api agent/inference tests` completed without reported errors.
- [x] Developer-reported `git diff --check` completed without reported errors.
- [ ] Still required: socket-level redirect/timeout validation, Windows/Linux validation, Desktop progress/cancellation wiring, clean-machine runtime + model inference, and approved trust inputs/verified artifacts.

This is user-reported evidence, not independent execution by the assistant. Runtime acquisition remains fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (RUNTIME TRANSPORT FAILURE TESTS ADDED; VALIDATION PENDING)

- [x] Factored the runtime artifact downloader into a directly testable helper without relaxing HTTPS host allowlisting, redirect rejection, exact-size checks, or the 60-second open timeout.
- [x] Remove incomplete artifact files when response validation, read/checkpoint, or size verification fails.
- [x] Add focused tests for read timeout, changed final URL/redirect rejection, and mid-stream I/O failure cleanup.
- [ ] Run `python -m unittest tests.test_native_inference_api -v`, `python -m compileall -q api agent/inference tests`, and `git diff --check` locally from `backend/`.
- [ ] Still required: cross-platform validation, Desktop progress/cancellation wiring, clean-machine runtime + model inference, and approved trust inputs/verified artifacts.

Validation is pending; no PASS is claimed. Runtime acquisition remains fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (API TESTS PASS REPORTED; PHASE STILL OPEN)

- [x] Developer-reported local macOS run from `backend/`: `python -m unittest tests.test_native_inference_api -v` — 25 tests passed in 0.213s, including all four HTTP Content-Length parsing regressions.
- [x] Developer-reported `python -m compileall -q api agent/inference tests` completed silently with no reported errors.
- [x] Record the user-provided evidence in the validation log without implying independent execution.
- [ ] Add/validate live HTTP tests for read timeout, redirect rejection, and partial-file cleanup under failure.
- [ ] Validate on Windows/Linux; finish Desktop progress/cancellation wiring; demonstrate clean-machine runtime + model end-to-end inference.
- [ ] Obtain approved release trust inputs and verified artifacts. Runtime acquisition must remain fail-closed until then.

Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (HTTP HEADER VALIDATION HARDENED; VALIDATION PENDING)

- [x] Strictly validate a present HTTP `Content-Length` as unsigned ASCII decimal and require exact agreement with the manifest-declared size.
- [x] Preserve acceptance of a missing `Content-Length`; streamed byte count, exact-size verification, and SHA-256 remain authoritative.
- [x] Add focused unit tests for missing, malformed, mismatched, and exact header values.
- [ ] Run `python -m unittest tests.test_native_inference_api -v` from `backend/` and share the actual output.
- [ ] Run `python -m compileall -q api agent/inference tests` from `backend/`.
- [ ] Still required: live HTTP tests for read timeout, redirect rejection, and partial-file cleanup; cross-platform validation; Desktop progress/cancellation wiring; clean-machine runtime + model inference; approved trust inputs and verified artifacts.

The code change and tests are committed directly to `main`; validation is pending and is not claimed as passing. Runtime acquisition remains fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (UPDATER REGRESSION PASS REPORTED; PHASE STILL OPEN)

- [x] Developer-reported macOS run from `backend/`: `python -m unittest tests.test_runtime_manifest_v2_update -v` — all 12 tests passed in 0.011s, including short and oversized streamed-download rejection.
- [x] Developer-reported `python -m compileall -q api agent/inference tests` — completed without output and no reported compile errors.
- [x] Results recorded in `docs/history/VALIDATION_LOG.md` as user-reported local evidence.
- [ ] Validate streamed acquisition against real HTTP transport behavior, including timeout, malformed Content-Length, redirect rejection, and cleanup under failure.
- [ ] Validate on Windows/Linux, finish desktop progress/cancellation wiring, and demonstrate clean-machine runtime + model end-to-end inference.
- [ ] Obtain approved release trust inputs and verified artifacts; acquisition remains fail-closed until then.

The tests were run by the developer and were not independently executed by the assistant. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (STREAMED SIZE-BOUNDARY TESTS ADDED; VALIDATION PENDING)

- [x] Added regression tests for streamed downloads that are shorter or larger than the exact manifest-declared artifact size; both must fail before installation activation.
- [ ] Run `python -m unittest tests.test_runtime_manifest_v2_update -v` from `backend/` and share the actual output.
- [ ] Run `python -m compileall -q api agent/inference tests` from `backend/` after the test changes.
- [ ] Do not mark this validation as passing until the local output is reviewed. Runtime trust inputs, approved release artifacts, desktop integration, and clean-machine E2E remain unresolved; Phase 25.7 stays OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (USER-REPORTED API TEST PASS; PHASE STILL OPEN)

- [x] Developer-reported macOS run from `backend/`: `python -m unittest tests.test_native_inference_api -v` — all 21 tests passed in 0.219s.
- [x] Developer-reported macOS run from `backend/`: `python -m compileall -q api agent/inference tests` — completed silently, with no reported compile errors.
- [x] Focused managed-storage safety module previously reported passing: 4 tests.
- [ ] Validate default-root and explicit-provisioning behavior on Windows and Linux.
- [ ] Supply and approve official release trust inputs and verified runtime artifacts; acquisition must remain fail-closed until then.
- [ ] Validate streamed acquisition/cancellation, Desktop progress/cancel wiring, and clean-machine runtime + model end-to-end inference.

These are developer-reported local results, not independently executed by the assistant. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Progress update — 2026-10-25 (FOCUSED TEST PASS, BROADER VALIDATION PENDING)

- [x] Developer-reported macOS run: `python -m unittest tests.test_managed_storage -v` — 4 tests passed, covering read-only status, explicit provisioning/private permissions, symlink-root rejection, and relative-root rejection.
- [ ] Run `python -m unittest tests.test_native_inference_api -v` from `backend/` and record the actual output.
- [ ] Run `python -m compileall -q api agent/inference tests` from `backend/`.
- [ ] Validate default-root and explicit-provisioning behavior on Windows and Linux; the reported result covers only the developer's Mac environment.
- [ ] Full dependency acquisition remains blocked until official release trust inputs and verified runtime artifacts are supplied; do not invent them.

## Progress update — 2026-10-25 (VALIDATION PENDING)

- [x] Added focused storage tests for read-only status, explicit provisioning, private directory permissions on POSIX, symlink-root rejection, and relative-path rejection.
- [ ] Execute `python -m unittest tests.test_managed_storage -v` from `backend/`; then run relevant native-inference API regressions and compile checks.
- [ ] Validate default-root and explicit-provisioning behavior on Windows, macOS, and Linux. Source-level tests alone do not establish cross-platform behavior.
- [ ] Full dependency acquisition remains blocked until official release trust inputs and verified runtime artifacts are supplied; do not invent them.

# برنامه تکمیل اجرای محلی مدل با وابستگی‌های مدیریت‌شده توسط برنامه

**وضعیت:** OPEN — پیاده‌سازی و اعتبارسنجی کامل نشده  
**اولویت:** مسدودکننده قابلیت Native Inference / Phase 25.7  
**اصل محصول:** کاربر نباید برای اجرای مدل، Runtime یا وابستگی‌ها را جداگانه نصب کند، ترمینال باز کند یا مسیرها و متغیرهای محیطی را دستی تنظیم کند. MYAGENT باید وابستگی‌های کامل Runtime و مدل را درون برنامه دریافت، اعتبارسنجی، نصب، به‌روزرسانی و مدیریت کند.

این سند محل پیگیری پایدار کارهای باقی‌مانده است. وضعیت هر مورد فقط پس از مشاهده تغییر واقعی و شواهد آزمون به‌روزرسانی می‌شود.

## کارهای باقی‌مانده

### P0 — اعتماد انتشار و پیکربندی

- [ ] دریافت/تأیید ورودی‌های رسمی انتشار: URL ثابت Manifest، کلید عمومی مورداعتماد، شناسه کلید و میزبان‌های مجاز.
- [ ] تعریف Manifest امضاشده با نسخه‌های immutable، URLهای HTTPS مجاز، اندازه و SHA-256 دقیق، وابستگی‌های اجباری، مجوز، منبع، revision و provenance هر بسته.
- [ ] نگه داشتن acquisition غیرفعال در صورت نبود یا نامعتبر بودن trust configuration؛ هرگز کلید، URL، hash یا امضای فرضی وارد نکن.
- [ ] تعیین نحوه مدیریت جداگانه trust configuration برای توسعه و بسته نهایی بدون تضعیف بررسی امضا و replay.

### P0 — بسته‌بندی کامل Runtime برای هدف‌های پشتیبانی‌شده

- [ ] ممیزی زنجیره وابستگی واقعی موتور منتخب و ثبت تمام کتابخانه‌ها/اجزای لازم برای اجرای مستقل؛ مدل به‌تنهایی بسته Runtime محسوب نمی‌شود.
- [ ] تعریف ماتریس پشتیبانی OS/معماری/backend/ABI بر مبنای قابلیت واقعی بسته‌های رسمی و آزمون‌شده.
- [ ] تهیه بسته‌های دقیق و pin‌شده برای هر هدف، همراه با مجوز، منبع رسمی، revision تغییرناپذیر، provenance، اندازه و digest.
- [ ] بررسی کتابخانه‌های سیستمی که ممکن است در سیستم پاک موجود نباشند؛ هیچ پیش‌نیاز نصب دستی از کاربر پذیرفته نیست.
- [ ] عدم اعلام پشتیبانی Windows/macOS/Linux یا CPU/GPU backend تا زمانی که artifact و اجرای آن برای همان هدف تأیید نشده باشد.

### P0 — دریافت، نصب و فعال‌سازی امن

- [ ] اعتبارسنجی و آزمون مسیر دانلود جریانی به فایل موقت که اکنون در API و coordinator وجود دارد؛ بررسی timeout واقعی، لغو در حین خواندن، cleanup، Content-Length نامعتبر و محدودیت حجم.
- [ ] اعتبارسنجی SHA-256 و اندازه حین/پس از دریافت، رد redirectها و میزبان‌های غیرمجاز، پاک‌سازی فایل ناقص و حفظ حداقل فضای دیسک.
- [ ] اتصال progress واقعی از coordinator/API به UI و افزودن کنترل لغو کاربر؛ قطع اتصال کلاینت اکنون cancellation را تحریک می‌کند، اما پیشرفت نصب در پاسخ/رابط کاربری هنوز اثبات نشده است.
- [ ] بررسی کامل استخراج امن، سلامت entrypoint، closure وابستگی‌ها، فعال‌سازی اتمی و حفظ/بازگشت به آخرین Runtime سالم.
- [ ] مدیریت امن و اتمی به‌روزرسانی/حذف نسخه‌های قدیمی بدون دست زدن به فایل‌های کاربر یا مسیرهای سیستمی.

### P0 — تشخیص سخت‌افزار و انتخاب سازگار

- [ ] گسترش SystemProfiler برای تشخیص آزمون‌پذیر CPU features و GPU/backendهای واقعی در Windows و Linux، در کنار macOS.
- [ ] گزارش جداگانه حافظه کل/آزاد سیستم و حافظه دستگاه؛ مقادیر نامعلوم باید unknown بمانند، نه تخمین زده شوند.
- [ ] اتصال پروفایل سخت‌افزار به انتخاب Runtime و مدل، preflight منابع و توضیح محدودیت‌ها قبل از رضایت کاربر.
- [ ] افزودن تست‌های واحد برای خروجی‌های ناقص، خطاهای ابزارهای سیستم و هدف‌های ناشناخته.

### P0 — راه‌اندازی کامل درون Desktop

- [ ] حذف الزام کاربر به تنظیم دستی `MYAGENT_APP_STATE_ROOT`، `MYAGENT_MODEL_STORE_ROOT` یا `MYAGENT_LLAMA_CPP_EXECUTABLE`؛ launcher باید مسیرهای مدیریت‌شده را درون برنامه تعیین کند.
- [ ] تکمیل و اعتبارسنجی یک جریان کاربرمحور: تشخیص سیستم → نمایش candidate و closure → مجوز/منبع/حجم/نیازمندی‌ها → رضایت صریح → دریافت وابستگی‌ها → نصب و health check → انتخاب/دریافت مدل → تولید پاسخ.
- [ ] اتصال progress، cancel، خطای قابل‌فهم، retry و وضعیت فعال‌سازی به UI.
- [ ] ایجاد storage خصوصی با مجوزهای مناسب از مسیر setup صریح؛ بدون نصب به PATH یا دایرکتوری‌های سیستمی.
- [ ] اطمینان از اینکه اجرای GGUF از Runtime فعال‌شده توسط registry استفاده می‌کند و نیاز به executable از قبل نصب‌شده ندارد.
- [ ] تکمیل چرخه مدل: منبع و revision ثابت، بررسی digest، preflight فضای دیسک/RAM، دانلود مدیریت‌شده و نگهداری جدا از فایل‌های اجرایی Runtime.

### P0 — اعتبارسنجی و پذیرش

- [ ] اجرای تست‌های واحد و API برای manifest/trust/replay، closure، دانلود، استخراج، cancellation، health check و activation/rollback.
- [ ] اجرای E2E از نصب پاک تا دانلود همه وابستگی‌ها و مدل و تولید پاسخ واقعی، بدون Runtime یا ابزار خارجی از قبل نصب‌شده.
- [ ] آزمون شکست شبکه، redirect، digest نامعتبر، archive traversal، کمبود فضا/RAM، لغو و حفظ نسخه سالم قبلی.
- [ ] اجرای E2E روی هر هدف OS/معماری/backend که قرار است پشتیبانی شود و ثبت خروجی واقعی.
- [ ] فقط پس از شواهد معتبر، وضعیت Phase 25.7 را از OPEN / NOT ACCEPTED تغییر بده.

## وضعیت پایه ثبت‌شده

- قرارداد Runtime Manifest v2 و حل deterministic dependency closure در مخزن وجود دارند.
- زیرساخت trust/signature/replay، محدودیت میزبان، بررسی اندازه/digest، استخراج امن، health check و activation pointer پیاده‌سازی شده‌اند؛ اعتبارسنجی نهایی همه مسیرها اثبات نشده است.
- API و UI نصب توسعه‌ای گزارش شده‌اند، اما مستندات فعلی validation را pending اعلام می‌کنند.
- `desktop/macos/Runner/runtime-acquisition-config.json` در وضعیت فعلی `{}` است؛ بنابراین acquisition باید غیرفعال بماند تا ورودی‌های رسمی اعتماد تأمین شوند.
- مسیر API فعلی تابع دانلود جریانی `download_artifact_to_file` را به coordinator می‌دهد؛ یک توضیح قدیمی در کد هنوز می‌گوید closure در حافظه نگه‌داری می‌شود. این اختلاف باید اصلاح و با آزمون تأیید شود. مسیر downloader هنوز باید برای timeout، cancellation و cleanup واقعی اعتبارسنجی شود.
- مسیر فعلی GGUF هنوز به Runtime/executable از قبل قابل دسترس و تنظیم ذخیره‌سازی متکی است؛ این برای تجربه نهایی کاربر قابل قبول نیست.
- SystemProfiler فعلی تشخیص accelerator را عمدتاً برای macOS پیاده‌سازی کرده است.
- تست E2E فعلی دانلود مدل به llama.cpp از قبل نصب/پیکربندی‌شده نیاز دارد و اثبات‌کننده نصب کامل درون‌برنامه‌ای نیست.

## روش به‌روزرسانی این فهرست

برای هر مورد فقط پس از تغییر کد/پیکربندی و ثبت آزمون واقعی checkbox را تکمیل کن. اگر به کلید اعتماد، اطلاعات انتشار یا انتخاب سیاستی نیاز است که فقط مالک پروژه می‌تواند تأیید کند، مورد را مسدودشده علامت بزن و مقدار فرضی وارد نکن.

مراجع:
- `docs/protocols/APP_MANAGED_DEPENDENCY_SETUP.md`
- `docs/protocols/RUNTIME_DEPENDENCY_LIFECYCLE.md`
- `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`
- `docs/protocols/LOCAL_GGUF_INFERENCE.md`


## Progress update — 2026-10-25 (VALIDATION PENDING)

- [x] Source change: default per-user storage root is derived when the app-state environment override is absent; read-only inventory remains non-provisioning.
- [ ] Validate default-root and explicit-provisioning behavior on Windows, macOS, and Linux. A focused API regression test was added, but it has not been run.
- [ ] Full dependency acquisition remains blocked until official release trust inputs are supplied; do not invent them.


## Progress update — 2026-10-25 (Desktop operation navigation recovery; VALIDATION PENDING)

- [x] Desktop service now retains the opaque active runtime-install operation UUID for the lifetime of the app process, and clears it when a terminal status is observed.
- [x] Native Inference screen attempts to reconnect to the retained operation when the screen is recreated, and resumes stage/progress polling rather than losing the observer on navigation.
- [ ] Run the new service regression and Flutter analyzer locally. This is process-lifetime navigation recovery only; operation identity is not persisted across a full app restart.
- [ ] Full backend crash recovery/resumption, UI restoration after app relaunch, release-owned trust inputs, runtime acquisition and real inference remain open. Do not enable acquisition without approved trust configuration.


## Progress update — 2026-10-25 (Release artifact inspection CLI; VALIDATION PENDING)

- [x] Added `backend/scripts/inspect_runtime_artifact.py`: inspects a locally obtained ZIP or TAR.GZ without extracting or executing it, validates member paths/types and configured entry-count/unpacked-size limits, verifies the requested entrypoint exists as a regular file, and reports measured SHA-256, archive size, unpacked size, and member count for a manifest draft.
- [x] Added focused tests for measured metadata, missing entrypoint, unpacked-size limit, and unsafe entrypoint rejection.
- [ ] Run `python -m unittest tests.test_inspect_runtime_artifact -v` and the related manifest/signing test suite locally.
- [ ] This tool does not verify upstream provenance or establish trust. Actual reviewed official llama.cpp archives, package metadata, trust root, and signed manifest endpoint remain required; acquisition stays fail-closed.


## Progress update — unsigned manifest draft generator (2026-10-25; VALIDATION PENDING)

- [x] Added `backend/scripts/prepare_runtime_manifest_v2.py`. It derives archive digest and sizes from the local artifact inspector, requires explicit target/release/source/license/provenance metadata, validates the resulting v2 payload against the existing contract and caller-supplied HTTPS host allowlist, and emits an **unsigned** draft for review.
- [x] Added focused tests for a valid draft and an artifact-host mismatch.
- [ ] Run the draft-generator, artifact-inspector, signing, contract, signature and fetcher tests locally.
- [ ] A structurally valid draft is not proof of provenance. Only use real reviewed upstream artifact data; signing and acquisition remain blocked until release-owned trust inputs and a signed endpoint are configured.


## Progress update — unsigned manifest draft generator (2026-10-25; VALIDATION PENDING)

- Added `backend/scripts/prepare_runtime_manifest_v2.py`. It derives archive digest and sizes from the local artifact inspector, requires explicit target/release/source/license/provenance metadata, validates the v2 payload against the existing contract and caller-supplied HTTPS host allowlist, and emits an **unsigned** draft for review.
- Added focused tests for a valid draft and an artifact-host mismatch.
- Local test execution remains pending. A structurally valid draft is not proof of provenance. Use only reviewed upstream artifact data; signing and acquisition remain blocked until release-owned trust inputs and a signed endpoint are configured.


## Progress update — 2026-10-25 (Pinned local llama.cpp build packager; VALIDATION PENDING)

- [x] Added `backend/scripts/build_llama_cpp_runtime.py` to validate an exact clean upstream source revision, run a native CMake/Ninja Release build for `llama-cli`, stage the install tree, and create a TAR.GZ with normalized archive metadata.
- [x] Added focused tests for normalized/stable archive bytes, pre-build rejection of dirty or mismatched source, and preservation of an existing output.
- [ ] Run the focused build-packager test with the release-tooling suite and compile/diff checks locally; no PASS is claimed yet.
- [ ] Pin and record the complete compiler/SDK/CMake/Ninja/toolchain inputs before claiming reproducible native binaries. The current implementation normalizes archive metadata only and explicitly reports binary reproducibility, source linkage, provenance, and trust as unverified.
- [ ] Expand and validate the native build matrix per OS/architecture/backend; the current builder is native-only and accepts macOS/Windows targets, not cross-compilation or Linux.
- [ ] Do not enable runtime acquisition: reviewed release trust inputs, signed manifest publication, packaged install/activation/rollback, and clean-machine inference E2E remain outstanding.

## 2026-10-26 — Unified host-profile runtime target selection (PARTIAL; LOCAL VALIDATION PENDING)

- Added `PlatformCapabilityDetector.detect_profile(profile)` so runtime target resolution consumes the same OS/CPU profile used by native inference rather than independently probing host facts.
- The v2 runtime-catalog check now builds its exact target from `SystemProfiler` output; the read-only status response exposes normalized `runtime_target` metadata.
- Added target regressions for macOS/Apple Silicon, macOS/Intel, Windows/AMD64, incomplete profiles, and the rule that an accelerator name alone never enables a GPU backend. Linux x86_64 selects CUDA only when the bounded fixed-path, root-owned `nvidia-smi` probe returns a valid NVIDIA device name, total VRAM and driver version; absent/malformed output remains CPU.
- **Not complete:** automatic acquisition is still fail-closed. The packaged `desktop/macos/Runner/runtime-acquisition-config.json` is `{}`; no release endpoint, allowlisted artifact host, production Ed25519 public key/key ID, trust domain, signed package manifest, or reviewed binary artifacts are provisioned. The v2 updater is a lifecycle primitive, not yet wired to a consent/install API. Do not replace these inputs with guessed URLs, test keys, or unsigned GitHub release metadata.
- **Validation:** assistant did not run local tests; no PASS is claimed. Run from `backend/`: `python -m unittest tests.test_runtime_packages tests.test_runtime_catalog_check_api tests.test_native_inference_api`, then `python -m compileall agent api tests` and `git diff --check`.
- **Status:** target unification implemented in source; automatic official-release resolution and managed installation remain BLOCKED on release-owned trust/artifact inputs and install orchestration.

## 2026-11-22 — Runtime acquisition operations and model compatibility handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Approval returns HTTP 202 and an opaque operation ID; status/latest/cancel API routes are registered.
- [x] SQLite-backed operation state is wired to the v2 installer progress and cooperative cancellation callbacks; installing is an accepted public progress stage.
- [x] Inactive installed dependency-closure publication is treated as a successful terminal operation, without claiming activation.
- [x] Managed-model compatibility API uses server-owned inventory paths and explicit task input.
- [x] Signed Runtime Manifest v2 compatibility profiles are validated and included in candidate fingerprints; manifest draft CLI accepts explicit profile declarations.
- [x] Production consent filters out candidates without signed health/capability probe policies for every dependency package; manifest draft CLI can emit probe policy and rejects model profiles without probe commands.
- [x] Model-scoped review filters to the exact signed candidate identity; Desktop candidate CTA requires installable=true.
- [x] Flutter polls/reconnects to operation state, displays progress and cancellation, and offers a fresh review as the retry boundary.
- [ ] Run focused Backend unittest, compileall, Ruff and git diff --check locally.
- [ ] Run focused Flutter test, Dart format verification and analyzer locally.
- [ ] Supply a release-owned non-empty trust config, signed manifest with reviewed model compatibility profile, existing replay checkpoint and real immutable Runtime artifact.
- [ ] Exercise a real model download/import → explicit task selection → signed candidate review → approval → operation progress/cancel → inactive install → health check/activation → real inference path.

**Status:** SOURCE IMPLEMENTED / LOCAL VALIDATION PENDING. Current {} acquisition config intentionally keeps live review/acquisition fail-closed. Restart recovery records interrupted operations but does not resume them.
