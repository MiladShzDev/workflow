## 2026-11-24 — Debug Desktop acquisition configuration handoff

The existing UMRMP review → consent → install-operation → v2 downloader/installer → Registry path is reused. No second installer or alternate catalog API is introduced.

For a macOS Debug launch, set the Xcode Run scheme environment variable:

```text
MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH=/absolute/path/outside/repository/debug-runtime-acquisition-config.json
```

The Debug Runner reads this bounded external file only when it is a regular non-symlink file outside the app bundle and its trust domain starts with `myagent-debug-`. It passes the validated bytes to the existing Backend provider. Debug never falls back to the bundled Release trust resource; Release continues to read only the signed app-bundle resource. The Backend independently enforces the Development Trust Domain when `MYAGENT_RUNTIME_DEBUG_MODE=1`.

The external config contains public trust roots, the HTTPS signed-manifest endpoint and the exact allowed artifact hosts. Keep the matching Ed25519 private signing key outside the repository and app bundle. Do not place private key material in the config.

After choosing the exact Application State Root used by the Debug app, provision its Development replay checkpoint once using the existing command below (run from `backend/`; it refuses to overwrite an existing checkpoint):

```sh
.venv/bin/python scripts/runtime_batch06_debug_acceptance.py --operation provision-replay --config /absolute/path/outside/repository/debug-runtime-acquisition-config.json --app-state-root /absolute/path/to/app-state --confirm-provision-replay
```

The Native Inference status now reports acquisition as configured only when the provider can parse the config and open the existing checkpoint. This is a local prerequisite check; it does not fetch the manifest or claim that a candidate exists. A real install still requires a currently valid signed v2 manifest containing a host-targeted `llama.cpp-cli` candidate, immutable HTTPS artifacts, complete dependency closure, review metadata, model compatibility and signed probe policies. The GitHub/Homebrew Runtime Discovery catalog is not an install source.

**Validation:** source and regression tests are committed/pending developer-local validation. No signed Development manifest, artifact, real installation, activation or inference is claimed by this configuration handoff.

---

## 2026-11-22 — Batch 06 Debug acceptance scope decision (ADR-106)

**Decision:** Batch 06 is accepted against the existing UMRMP lifecycle contract in the developer's Debug Backend environment. A Desktop Release build, signed app bundle and notarization are not prerequisites for this Debug acceptance. This does **not** waive Production security requirements or claim Production readiness.

**Batch 06 Debug acceptance gates (all required):**
- [ ] Establish an isolated Development Trust Domain with a public trust configuration and locally controlled signing key. Keep the private key outside the repository and application bundle.
- [ ] Publish a signed Development manifest and actual immutable Runtime artifacts; verify exact artifact hashes, candidate fingerprint, dependency closure, provenance/license metadata and artifact-specific signed Health/Capability Probe policies.
- [ ] Explicitly provision the sequence-zero replay checkpoint for the Development Trust Domain. Provisioning must be deliberate, one-time and non-overwriting.
- [ ] Exercise the existing Batch 05 install path and verify the exact installed Runtime dependency closure; do not substitute mocked package records for the real artifact acceptance.
- [ ] From the running Debug Backend, execute the actual Health and Capability Probes, atomically activate the exact candidate, verify the active pointer and Registry reconciliation, roll back and verify exact restoration of the previous active identity.
- [ ] Restart the Backend as a fresh process and verify the existing startup recovery path reconciles the durable pointer and Registry before lifecycle APIs become available.
- [ ] Record the exact local commands, host/OS, Runtime artifact and manifest digests, trust-domain identifier, operation outputs, active identities and developer-local pytest/compileall/Ruff evidence in the Validation Log.

**Security constraints:** Debug is not a verifier bypass. Signature/freshness/replay checks, exact candidate and dependency-closure binding, archive hashes, safe extraction/path containment, signed probe policies, bounded arguments/environment, time/output/concurrency limits and process supervision remain mandatory. Missing or invalid Development Trust / replay / probe inputs must fail closed. Development trust must never be promoted to Production trust implicitly.

**Separate gates — not UMRMP Batch 06 closure criteria:**
- **Production macOS memory isolation (ADR-104): OPEN.** No hard per-process memory cap is claimed. This remains a Production release/security blocker until a reviewed native mechanism is implemented and validated. Debug acceptance is limited to locally controlled Development-signed Runtime artifacts; it is not a sandbox guarantee.
- **Windows-native Job Object acceptance (ADR-105): DEFERRED.** Run on a Windows host; macOS skips are not Windows evidence.
- **ADR-066 bundled-engine inference readiness: SEPARATE.** Its packaged llama.cpp smoke is not a UMRMP Batch 06 output. Model/runtime integration and real Text/Image/Video E2E acceptance remain in Batch 08.

The existing `runtime_batch06_preflight.py` and `runtime_batch06_acceptance.py` remain Release-only and must not be weakened or repurposed. The Release bundled-config preflight now rejects any `myagent-debug-*` trust domain. The separate `scripts/runtime_batch06_debug_acceptance.py` harness is now committed for developer-local execution. It accepts only an external configuration whose trust-domain begins with `myagent-debug-`, explicitly provisions sequence-zero replay state, uses the existing Runtime Provider / Activation Controller / signed probe-policy path, verifies rollback against the complete active RuntimeRecord identity (target, package SHA-256, Manifest sequence/digest, candidate fingerprint, package directory, entrypoint and installation timestamp), and compares that same identity after a separate Python process enters the real FastAPI Backend lifespan for startup recovery. It does not download or install Runtime packages; Batch 05 must have installed the actual candidate and a distinct active last-known-good Runtime first.

**Debug harness commands (run from `backend/`; use canonical absolute paths):**
```sh
.venv/bin/python scripts/runtime_batch06_debug_acceptance.py --operation provision-replay --config /absolute/path/outside/repository/debug-runtime-acquisition-config.json --app-state-root /absolute/path/to/app-state --confirm-provision-replay

.venv/bin/python scripts/runtime_batch06_debug_acceptance.py --operation activate-rollback --config /absolute/path/outside/repository/debug-runtime-acquisition-config.json --app-state-root /absolute/path/to/app-state --app-version 0.1.0 --runtime-id llama.cpp-cli --version CANDIDATE_VERSION
```
The second command also starts a fresh Backend process and verifies its lifespan recovery. The separate `recover` operation can be run independently with the same config/state/version arguments. The config contains public trust roots only; keep the Development signing private key outside the repository and app bundle. The harness is limited to the currently composed primary Runtime ID `llama.cpp-cli`.

**Required local source validation (from `backend/`):**
```sh
.venv/bin/pytest -q tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py
.venv/bin/python -m compileall -q scripts/runtime_batch06_debug_acceptance.py scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_preflight.py
.venv/bin/ruff check scripts/runtime_batch06_debug_acceptance.py scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_preflight.py
git diff --check
```

Source and regression tests are committed. The CLI/import-path and validated-config snapshot slices have developer-reported local validation PASS (latest focused run: 35 tests in 0.76s; compileall, Ruff and `git diff --check` clean). The harness passes the exact parsed-and-validated config snapshot to controller composition and fresh-process startup. These source tests do not establish real signed Development artifacts, actual installed Runtime closure, live probe success, rollback or fresh Backend recovery. Batch 06 remains OPEN.

**Status:** Batch 06 remains OPEN until every Debug acceptance gate above has real developer-local evidence. Production readiness remains blocked by ADR-104 and any other outstanding Release gates.

---

## 2026-11-22 — Batch 06 release startup composition integration (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Gap addressed:** Runtime activation composition previously depended on an external release launcher calling configure_release_runtime_activation() before Backend lifespan. The ordinary lifespan path did not compose a controller, so startup recovery remained not_configured even when release-owned trust/replay inputs were present.

**Implementation:** RuntimeConsentCandidateProvider.activation_target() now resolves the exact local host target using the same SystemProfiler/Metal capability logic as signed catalog resolution. It first requires the validated app-state storage, release acquisition configuration and an already-existing replay checkpoint; it does not fetch a manifest, create trust/replay state or provision directories. Backend lifespan now attempts release composition before setting the lifecycle-started guard, then runs the existing fail-closed startup recovery before serving requests. Missing/invalid release inputs leave the controller unset, mark activation recovery failed and keep lifecycle APIs unavailable without preventing unrelated Backend startup. A controller injected by a release launcher remains supported.

**Source/test commits on main:** bc960d11834b94e1df109ee4bf0bdc649a28cae9; 549952ed007fee15ede0deefe4620bb91f3bd5bb; ccc0ddc0a8972822a90637cd78b4c436b7c44cb0; 53186e71acf0d1507fd2d8b0bf09e3e359318b69; 5a5835a15e8d37912a156311f6084fdb997d5eb1; 13e411fb7575d892118d91ac74a315f86ce63f8d; 2fc20b0a66b7de4f6ff29b00490e277e3a9894f0.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_activation*.py tests/test_runtime_probe_callbacks.py tests/test_runtime_consent_provider.py tests/test_main_lifespan.py
- .venv/bin/python -m compileall -q main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py
- .venv/bin/ruff check main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py

**Developer-reported local validation from `backend/`:** pytest **92 passed, 22 subtests passed in 3.57s**; targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!**. Corrections after that run: `d52a6f6ef30528c8170b7d3c4c188b15a83b3d7a` and `4dccb6892955c91fef1dd413c51d1ac3bbf6b8f7`.

**Status:** Focused macOS startup-composition integration validation PASS. This does not provision or validate production trust anchors, signed probe policy, replay checkpoint, Windows-native Job Objects, packaged restart/recovery, or actual inference. Batch 06 remains OPEN pending those external acceptance gates. Full commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

### Batch 06 progress — Runtime Probe timeout boundary (2026-11-22)

- [x] Normalize direct runner timeout values defensively; reject NaN/infinity and float-conversion overflow/value failures with `RuntimeProbeExecutionError`.
- [x] Developer-reported focused macOS pytest: 14 passed, 5 skipped, 4 subtests passed; targeted compileall and Ruff passed.
- [ ] Windows-native Job Object acceptance remains pending; skipped tests are not acceptance evidence.
- [ ] Signed release probe policy/trust provisioning, real Runtime binaries, packaged lifecycle and actual inference acceptance remain open.

Exact commands and evidence: `docs/history/VALIDATION_LOG.md`. Batch 06 remains OPEN.

---

## 2026-11-22 — Signed Runtime Probe argument policy validation

- [x] Callback tests after policy-boundary validation: **18 passed, 11 subtests passed in 3.36s** (developer-reported).
- [x] Targeted compileall completed without reported errors.
- [x] Fixed Ruff `I001` import formatting in `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`.
- [ ] Rerun targeted Ruff to confirm formatting fix.
- [ ] Windows-native and release/package/inference acceptance gates remain open.

---

## 2026-11-22 — Signed Runtime Probe argument policy validation

- [x] Validate health/capability argument count, per-argument and aggregate UTF-8 byte bounds when constructing `RuntimeProbePolicy`.
- [x] Reject NUL and invalid UTF-8 in policy argument vectors before they reach the runner.
- [ ] Run focused callback pytest, compileall and Ruff after the implementation commits.
- [ ] Keep Windows-native and release/package/inference acceptance gates open.

Implementation and regression tests are committed; local validation is pending. The prior callback PASS predates this slice.

---

## 2026-11-22 — Runtime Probe callback focused re-validation

- [x] Developer-reported macOS callback regression suite: **17 passed, 6 subtests passed in 2.64s**.
- [x] Targeted compileall completed without reported errors.
- [x] Targeted Ruff: **All checks passed!**
- [ ] Windows-native Job Object acceptance.
- [ ] Release-owned signed probe policy and production trust/replay provisioning.
- [ ] Packaged Runtime lifecycle and real inference acceptance.

This is a focused callback-suite validation only; it does not close Batch 06.

---

## 2026-11-22 — Batch 06 Runtime Probe nested package-path symlink rejection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Probe callback resolution walks all components from the canonical Runtime Root through nested package_directory and entrypoint paths.
- [x] Added regression for a symlinked ancestor of a nested package directory.
- [x] Developer-reported macOS focused validation: 14 passed, 2 subtests passed; targeted compileall and Ruff passed.
- [ ] Validate Windows-native Job Object execution, release-owned signed probe/trust provisioning, packaged Runtime lifecycle and real inference.

Source: 006a2f42fbb403e43408824feb829b795eb42551; test: 0457e632ee53a258b14cc15838ad353b6f543761. This static check does not eliminate concurrent path-replacement races or general external-writer interference. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 reject symlinked intermediate Runtime path components (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Runtime Activation path resolution and the independent probe-callback resolver now inspect every component between the managed Runtime Root and the entrypoint. Any symlinked package directory or intermediate entrypoint directory is rejected, even when its resolved destination remains inside the Runtime Root. This closes the gap where checking only the final file and final resolved containment could accept an internal directory symlink.

**Source commits:** Activation `e18aff2a1035bdc84905c8734e5bed7581e86cea`; probe callbacks `2c7256fa966f3af14e50e6a32c4b74f1f8790262`.
**Regression commits:** Activation `c848e683f0160e451ba9551598eeee743ce33b87`; probe callbacks `f705aabd66c9de7278005dd0d2e6b340bd2c5865`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/ruff check agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`

**Developer-reported focused macOS validation: PASS** — **37 passed, 2 subtests passed in 3.04s**; targeted compileall and Ruff passed. Exact commands: `docs/history/VALIDATION_LOG.md`.

- [x] Focused Activation and probe-callback symlink-component regressions passed on developer macOS.
- [ ] Windows-native acceptance, signed release bootstrap, packaged Runtime lifecycle and real inference remain open.

Static symlink-component rejection does not establish concurrent path-replacement race resistance or general external-writer protection. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 POSIX Runtime Probe descendant cleanup (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- [x] POSIX supervisor terminates the complete process group after primary-process exit, even if a descendant retains inherited stdout/stderr handles.
- [x] Regression verifies a SIGTERM-ignoring descendant cannot hold a successful probe open until timeout.
- [x] Developer-reported macOS pytest: **13 passed, 5 skipped in 4.02s** across `test_runtime_probe_runner.py` and `test_runtime_probe_windows.py`.
- [x] Targeted compileall completed without reported errors; targeted Ruff returned `All checks passed!`.
- [ ] Run Windows-native Job Object tests on a Windows host; the five macOS skips are not Windows acceptance evidence.
- [ ] Complete release-owned signed probe policy, trust/replay provisioning, packaged Runtime lifecycle and real inference acceptance.

Source: `ec4f61d64e76df7577bba3df64711f06b01109e1`; regression: `7280ef1418a60d8f41ca56380016c670c60af37f`. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`. No aggregate process-tree quota or OS sandbox is claimed. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 POSIX package-tree durability before publication (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Re-walk newly extracted private package trees without following links; require real directories and regular single-link files.
- [x] On POSIX, fsync package files and then directories bottom-up before rename.
- [x] After staging-to-final rename, fsync the staging parent and managed runtime root before registry publication.
- [x] Preserve final package directories and ownership markers when post-rename directory fsync is ambiguous; reconcile on the next explicit install.
- [ ] Run the focused installer, registry and activation pytest suites, targeted compileall and Ruff on local macOS.
- [ ] Validate on the supported macOS filesystem. Windows package-tree/directory durability remains unimplemented and unvalidated.

Source: `7d559b985166fe12a65114da5237715f16f7019c`; regressions: `461a7bf8a6f823c9049fc91ee4bd6a9f3297177d`; commands: `docs/history/VALIDATION_LOG.md`; decision: ADR-103.

---

## 2026-11-22 — Batch 06 POSIX registry durability and ambiguous installer commit recovery (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Add parent-directory fsync after atomic managed-runtime registry replacement on POSIX.
- [x] On post-replace directory-fsync failure, compare the visible payload and attempt to restore the exact previous registry state; report `runtime_registry_commit_recovery_failed` if recovery cannot be confirmed.
- [x] Preserve installer-owned package directories and publication markers when registry commit recovery is ambiguous; defer reconciliation to the next explicit install.
- [x] Developer-reported local macOS validation: **59 pytest tests + 11 subtests passed in 0.49s**; targeted compileall completed without errors; Ruff `All checks passed!`; `git diff --check` clean. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`.
- [x] POSIX directory-fsync behavior passed the focused developer-local macOS regression suite. Package-tree power-loss durability and Windows directory durability remain separate, unvalidated concerns.

Source commits: `f2b82cf5a144b505cc2ee42e14de586a1a50f6ad`, `a4886e40875a0e5bf81d4880542e33caa28c9d74`, `ab29cc14791c073617476d9deff8ee6ff9a9652b`; exact validation commands: `docs/history/VALIDATION_LOG.md`; decision: ADR-102.

---

## 2026-11-21 — Batch 06 artifact-bound runtime probe callbacks (SOURCE IMPLEMENTED; PRODUCTION RELEASE GATES OPEN)

- [x] Added `RuntimeProbePolicy` with separate health/capability argument vectors, timeout and explicit environment, bound to runtime/version/target, package digest, manifest sequence/digest and candidate fingerprint.
- [x] Added callbacks that resolve executable paths to exactly one installed registry record, require an exact matching release-owned policy, and use the bounded POSIX runner.
- [x] Enforce health exit-code success and strict, bounded, unique JSON capability evidence; reject missing/drifted policy and malformed/nonzero capability results.
- [ ] Run focused Backend pytest, compileall and Ruff commands recorded in `docs/history/VALIDATION_LOG.md`.
- [ ] Supply reviewed artifact-specific policies through release bootstrap; no llama.cpp arguments or capability mapping are assumed by this generic adapter.
- [ ] Implement Windows process-tree supervision and assess OS-level CPU/memory isolation.
- [ ] Wire policy-backed callbacks into packaged release composition only after trust/replay/configuration gates pass.

Source commits and exact validation commands: `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — Batch 06 bounded probe runner implementation (FOCUSED LOCAL VALIDATION PASS)

- [x] Added shell-free bounded POSIX probe execution with package-root executable containment, explicit environment allowlisting, bounded arguments, 30-second timeout ceiling, 64 KiB per-stream output caps, and at most two concurrent probes.
- [x] POSIX runner terminates the process group on timeout/output overflow and now also when the primary probe exits, preventing descendants holding inherited pipe handles from converting a successful exit into a timeout.
- [x] Added Windows Job Object process-tree supervision: create suspended, assign before resume, kill-on-close, bounded output/timeout, and cleanup of descendants after primary exit. CPU and memory limits are per-process, not aggregate Job quotas.
- [x] Focused POSIX primary-exit regression added; local rerun pending. Windows-native Job Object integration tests still require a Windows host.
- [ ] Integrate reviewed, artifact-specific health/capability command policies with activation without inventing llama.cpp flags or capability mappings.
- [ ] Assess and specify any required aggregate process-tree quotas or OS sandbox separately; process supervision alone is not a sandbox.

Source commits and exact validation commands: `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-26 — macOS bundled config parser boundary coverage (VALIDATION PENDING)

- Added native XCTest cases in `desktop/macos/RunnerTests/RunnerTests.swift` for rejecting non-object JSON roots (`[]`, `null`, boolean, number, string) and accepting a valid JSON object padded to the exact 64 KiB maximum.
- These complement existing missing-resource, malformed/empty JSON, invalid UTF-8, symlink, directory, and oversized-resource cases.
- The tests have been committed, but the macOS XCTest/Xcode suite has **not** yet been run for this change. Do not mark native macOS validation PASS until the developer reports a successful Xcode/Flutter test run.
- Production acquisition remains blocked pending reviewed endpoint, host allowlist, trust root, and signed release artifacts.

---

## 2026-10-26 — Focused runtime and native inference validation (DEVELOPER-REPORTED PASS)

- Developer-provided macOS output: `python -m unittest tests.test_runtime_packages tests.test_runtime_catalog_check_api tests.test_native_inference_api -v` passed **64/64 tests** in 1.005s; unittest reported `OK`.
- Coverage includes runtime target/manifest validation, fail-closed catalog configuration (including empty `{}`), native inference API behavior, artifact transport protections, and install/security gates.
- Developer reports `python -m compileall -q .` and `git diff --check` completed without reported errors.
- This is a focused backend test pass, not evidence of production catalog retrieval, artifact installation, or end-to-end inference. Production acquisition remains blocked pending reviewed endpoint, host allowlist, trust root, and release artifacts.

---

## 2026-10-26 — Empty bundled runtime config regression (DEVELOPER-REPORTED PASS)

- Developer-provided macOS output: `python -m unittest tests.test_runtime_catalog_check_api -v` passed **8/8 tests** in 0.180s; unittest reported `OK`.
- The new `test_check_fails_closed_when_bundled_config_is_empty` passed.
- Developer reports `python -m compileall -q api/native_inference.py tests/test_runtime_catalog_check_api.py` and `git diff --check` completed without reported errors.
- This verifies the focused API regression only. It does not validate signed production catalog retrieval, artifact installation, or native inference end-to-end.

---

## 2026-10-26 — Empty bundled runtime config regression (VALIDATION PENDING)

- Added `test_check_fails_closed_when_bundled_config_is_empty` to `backend/tests/test_runtime_catalog_check_api.py`.
- The test exercises the current bundled `{}` configuration with a valid temporary app-state root and asserts the catalog endpoint returns `503` / `RUNTIME_CATALOG_CONFIGURATION_INVALID` before any network fetch can occur.
- This is regression coverage for the existing fail-closed behavior; it does not enable runtime acquisition or supply production trust inputs.
- Local macOS test execution is pending. No PASS is claimed.

---

### Local validation evidence supplied by developer — 2026-10-26

- [x] Developer-provided output: `python -m unittest tests.test_runtime_packages tests.test_runtime_catalog_check_api tests.test_native_inference_api -v` passed **61/61 tests** in 0.996 seconds (`OK`).
- [x] Developer-provided output shows `python -m compileall -q api/native_inference.py agent/inference/runtime_packages.py tests/test_runtime_packages.py tests/test_runtime_catalog_check_api.py tests/test_native_inference_api.py` returned without a reported error.
- [x] Developer-provided output shows `git diff --check` returned without a reported error.
- [ ] This validates the targeted unit/API suites and syntax/whitespace checks only. It does not demonstrate a real signed production catalog, runtime download/activation on a clean machine, model download, or successful real inference.
- Evidence is developer-supplied; it was not executed independently by the assistant.

# چک‌لیست مرجع تکمیل Runtime و استنتاج محلی MYAGENT

> **هدف:** این فایل مرجع پایدار پیگیری کار است؛ وضعیت آن باید با کد، شواهد آزمون و commitهای Repository به‌روز شود، نه بر اساس حافظه گفتگو.
>
> **وضعیت فعلی کل مسیر:** 🟡 در حال انجام — **پذیرش End-to-End انجام نشده است.** ابزارها و بخش‌هایی از قراردادهای امنیتی وجود دارند، اما کاتالوگ/اعتماد تولیدی و آزمون نصب واقعی هنوز تکمیل نشده‌اند.
>
> **قاعده علامت‌گذاری:** `[x]` فقط برای پیاده‌سازی/شواهد مشخص؛ `[ ]` برای کار باقیمانده. «ابزار پیاده‌سازی شده» به معنی «زیرساخت تولیدی فعال و اعتبارسنجی‌شده» نیست.

## نمای کلی وضعیت

| حوزه | وضعیت | شرط بستن |
|---|---|---|
| 1. انتشار Runtime و کاتالوگ امضاشده | 🟡 ابزارها موجود؛ ورودی‌های واقعی انتشار مسدودکننده‌اند | artifactهای بازبینی‌شده، manifest امضاشده واقعی، trust root تولیدی و زنجیره منشأ قابل بررسی |
| 2. پیکربندی امن Backend | 🟡 مسیر fail-closed موجود؛ config بسته‌بندی‌شده خالی است | config تولیدی بازبینی‌شده، مسیر state مناسب، تست بسته‌بندی/اجرا |
| 3. نصب‌کننده Runtime | 🟡 اجزای عملیات/اعتبارسنجی موجود؛ نصب واقعی اثبات نشده | دانلود تا فعال‌سازی، cancellation/recovery و health check روی دستگاه پاک |
| 4. مدیریت موتور استنتاج | 🟡 کشف/وضعیت و انتخاب هدف تا حدی پیاده‌سازی شده | managed runtime و Ollama/llama.cpp موجود با اولویت و خطاهای روشن یکپارچه شوند |
| 5. مدیریت مدل‌ها | 🟡 پیشنهاد/کشف اولیه وجود دارد؛ پذیرش مدل تا استنتاج واقعی باز است | دریافت امن، اعتبارسنجی، ذخیره‌سازی، سازگاری و inference smoke test |
| 6. End-to-End روی macOS/Apple Silicon | ⬜ باز | اجرای واقعی از UI برنامه روی نصب پاک، از تشخیص دستگاه تا پاسخ مدل |

---

## ترتیب اجرای بعدی — macOS Apple Silicon اول، Windows در انتها

با توجه به اینکه در حال حاضر runner یا دستگاه Windows در دسترس نیست، اجرای تست‌های وابسته به Windows از فاز فعلی خارج است؛ این به معنی تأییدشدن target ویندوز نیست. کد و دستورهای build آن می‌توانند آماده بمانند، اما ادعای PASS برای Windows فقط پس از اجرای واقعی روی runner مناسب ثبت می‌شود.

### گام‌های قابل اجرا روی MacBook Air M4

1. **تست‌های backend و قراردادهای امنیتی قابل اجرا روی macOS:** تست‌های متمرکز برای config خالی/ناقص، اعتبارسنجی manifest و catalog، مسیرهای storage، لغو عملیات و بازیابی پس از restart را اجرا و شواهد واقعی ثبت کنید.
2. **تست native runtime محلی:** فقط با checkout ثابت و بازبینی‌شده، build بومی macOS arm64/Metal و audit آن را اجرا کنید؛ تا وقتی artifact، trust root و manifest واقعی بازبینی نشده‌اند، acquisition تولیدی را فعال نکنید.
3. **تست نصب روی محیط پاک macOS:** پس از فراهم‌شدن ورودی‌های انتشار واقعی، نصب از catalog امضاشده تا health/version probe، activation و rollback را روی محیط پاک بررسی کنید.
4. **تست مدل و inference واقعی:** دریافت/شناسایی مدل، سازگاری منابع، انتخاب engine و تولید پاسخ کوتاه را از مسیر UI برنامه تا backend/runtime ثبت کنید.
5. **تست‌های نهایی Windows:** در انتهای فاز پیاده‌سازی، build/audit و نصب/اجرای واقعی را روی Windows runner متناسب با target انجام دهید؛ Windows ARM مجازی جایگزین اثبات سازگاری Windows x86_64 نیست.

**گام اجرایی فعلی:** مورد 1؛ اولویت با آزمون‌های قابل اجرا و fail-closed روی macOS است. هیچ ورودی تولیدی (URL، hash، کلید، key ID یا میزبان مجاز) نباید حدس زده شود. نصب end-to-end با catalog واقعی تا فراهم‌شدن ورودی‌های مورد اعتماد مسدود باقی می‌ماند.

---

## 1. زیرساخت انتشار Runtime

### 1.1 تولید artifact و کاتالوگ رسمی
- [ ] تعیین نسخه/commit دقیق `llama.cpp` برای هر بسته و ثبت سیاست پشتیبانی.
- [ ] تولید artifactهای واقعی و بازبینی‌شده برای هر هدف پشتیبانی‌شده (حداقل macOS Apple Silicon؛ اهداف دیگر فقط پس از تأیید).
- [x] ابزار audit برای بررسی checkout دقیق، origin رسمی و ثبت metadata آرشیو اضافه شده است؛ این ابزار به‌تنهایی منشأ قابل بازتولید artifact را اثبات نمی‌کند.
- [ ] ثبت ارتباط قابل ممیزی بین source commit، تنظیمات build/toolchain و artifact؛ انجام reproducible build یا مقایسه rebuild.
- [ ] ساخت manifest نسخه‌دار شامل OS، معماری، backend/ویژگی‌ها (برای نمونه Metal)، نسخه، URL، SHA-256، اندازه، محدودیت نسخه سیستم‌عامل و metadata لازم.
- [ ] محاسبه SHA-256 از artifact نهایی واقعی؛ هیچ digest یا URL فرضی وارد کاتالوگ نشود.
- [ ] تعریف سیاست نسخه‌بندی، انقضا، rollback و ابطال انتشار.

### 1.2 امضای دیجیتال و مدیریت اعتماد
- [x] ابزار امضای manifest v2 با Ed25519 و اعتبارسنجی payload/allowlist وجود دارد.
- [ ] ایجاد/نگهداری کلید خصوصی فقط در فرایند امن انتشار؛ دسترسی محدود، ثبت چرخه عمر و روش چرخش/ابطال کلید.
- [ ] تعیین key ID و public key واقعی تولیدی از مسیر release review.
- [ ] جاسازی trust root عمومی در نسخه بازبینی‌شده برنامه؛ کلید آزمایشی یا توسعه‌ای جایگزین کلید تولیدی نشود.
- [ ] امضای manifest واقعی و بررسی مستقل آن با verifier خود برنامه.
- [ ] آزمون رد امضای نامعتبر، کلید ناشناخته، manifest منقضی/آینده‌دار، replay/نسخه قدیمی طبق سیاست، URL خارج از allowlist و payload دست‌کاری‌شده.

### 1.3 میزبانی امن
- [ ] انتشار manifest و بسته‌ها روی HTTPS با دامنه‌های مشخص و allowlist محدود.
- [ ] بررسی redirectها و جلوگیری از خروج از دامنه/سیاست مورد اعتماد.
- [ ] بررسی دسترس‌پذیری، cache/versioning و رفتار در قطع شبکه.
- [ ] مستندسازی مالکیت دامنه، دسترسی انتشار و فرایند rollback.

**مانع فعلی:** مستند فعلی Repository می‌گوید config بسته‌بندی‌شده خالی است و endpoint، میزبان‌های مجاز، public key/key ID تولیدی و artifactهای واقعی هنوز باید از فرایند انتشار تأمین و بازبینی شوند.

## 2. پیکربندی Backend در محیط واقعی

- [x] پشتیبانی از `MYAGENT_RUNTIME_ACQUISITION_CONFIG` و `MYAGENT_APP_STATE_ROOT` در مسیرهای acquisition وجود دارد.
- [x] تنظیمات اعتماد در مسیر بسته‌بندی‌شده نباید از shell توسعه‌دهنده یا تنظیمات قابل‌ویرایش کاربر به ارث برسد؛ هم‌ترازی debug macOS با resource بسته‌بندی‌شده انجام شده است.
- [ ] تعیین مقدارهای production برای catalog endpoint، allowlisted hosts، public key/key ID و trust domain؛ مقدارها باید با release review تأیید شوند.
- [ ] تعیین مسیر پایدار state/cache نصب در محیط واقعی، با مجوزهای خصوصی مناسب و بدون نوشتن در پوشه نصب read-only.
- [ ] بررسی رفتار مسیرهای دارای فاصله، دسترسی محدود، disk full، read-only و مسیر نامعتبر.
- [ ] تأیید اینکه config خالی/ناقص یا trust نامعتبر به‌صورت fail-closed مانع دانلود و نصب می‌شود.
- [ ] آزمون بسته نهایی (نه فقط debug) روی نصب تمیز و پس از restart برنامه.

## 3. نصب‌کننده Runtime: دانلود تا فعال‌سازی و بازیابی

- [x] قراردادهای package، بررسی manifest و اجزای مدیریت عملیات نصب/وضعیت در Repository وجود دارند.
- [x] ثبت/بازیابی وضعیت عملیات و علامت‌گذاری عملیات فعال مانده از اجرای قبلی به‌عنوان interrupted پیاده‌سازی شده؛ بازیابی وضعیت به‌خودی‌خود نصب را از سر نمی‌گیرد.
- [x] قصد لغو عملیات بین workerها از طریق رکورد پایدار بررسی می‌شود؛ اجرای آزمون‌های نهایی مربوطه باید مستند شود.
- [ ] اتصال انتخاب target به acquisition واقعی با catalog/trust تولیدی.
- [ ] دانلود با timeout، محدودیت اندازه، progress، cancellation و پاک‌سازی فایل ناقص.
- [ ] بررسی hash با مقدار مورد اعتماد manifest و اعتبارسنجی امضای manifest پیش از اعتماد به URL/package.
- [ ] بررسی ساختار archive و استخراج امن؛ جلوگیری از path traversal، symlink escape، فایل‌های ویژه و خروج از staging directory.
- [ ] نصب اتمیک در مسیر مدیریت‌شده نسخه‌دار؛ عدم overwrite کردن runtime فعال تا آماده‌شدن نسخه جدید.
- [ ] بررسی مجوز/معماری فایل اجرایی و اجرای health/version probe با timeout.
- [ ] فعال‌سازی اتمیک و نگهداری نسخه قبلی برای rollback.
- [ ] تعریف و آزمون rollback برای دانلود ناقص، hash نامعتبر، archive خراب، health check ناموفق، قطع برق/بسته‌شدن برنامه و کمبود فضا.
- [ ] ثبت log/operation state قابل تشخیص برای کاربر، بدون افشای secret یا داده حساس.
- [ ] آزمون cancellation، restart و retry از UI؛ عدم اجرای هم‌زمان نصب‌های تکراری برای یک target.

## 4. مدیریت موتور استنتاج

- [x] پروفایل سیستم موجود است و انتخاب هدف Runtime اکنون از پروفایل سیستم و معماری استفاده می‌کند.
- [x] API وضعیت، هدف runtime (OS، معماری، backend و ABI) را گزارش می‌کند.
- [x] قابلیت کشف Ollama محلی و فهرست مدل‌های نصب‌شده در مسیر وضعیت/آمادگی اضافه شده است.
- [ ] تعریف قرارداد اولویت/انتخاب بین runtime مدیریت‌شده MYAGENT، Ollama موجود و `llama.cpp` موجود.
- [ ] تشخیص نسخه، معماری، مسیر executable و قابلیت واقعی هر موتور؛ صرف وجود فایل یا process کافی نیست.
- [ ] اعتبارسنجی سلامت engine با timeout و خطای قابل فهم؛ مدیریت engine ناسازگار/قدیمی.
- [ ] تعریف رفتار در صورت وجود چند موتور، پورت اشغال، process متوقف یا executable خراب.
- [ ] اتصال انتخاب engine به lifecycle درخواست استنتاج و وضعیت UI.
- [ ] آزمون عدم نصب مجدد غیرضروری و عدم تداخل با Ollama نصب‌شده توسط کاربر.
- [ ] ثبت علت روشن برای target/backend پشتیبانی‌نشده به‌جای انتخاب خاموش یک build ناسازگار.

## 5. مدیریت مدل‌ها

- [x] توصیه مدل متناسب با پروفایل دستگاه و فضای آزاد قابل اندازه‌گیری تا حدی در مسیر startup/refresh پیاده‌سازی شده است.
- [x] inventory مدل‌های Ollama محلی در مسیر آمادگی خوانده و پس از pull موفق refresh می‌شود.
- [ ] تعریف فهرست مدل‌های مجاز/پیشنهادی، منبع رسمی، نسخه/شناسه ثابت و مجوز توزیع.
- [ ] تعریف metadata مدل: URL، اندازه، SHA-256 یا روش اعتبارسنجی مورد اعتماد، قالب، quantization، حداقل RAM/storage و موتورهای سازگار.
- [ ] دانلود با progress/cancel/retry، کنترل فضای دیسک و پاک‌سازی دانلود ناقص.
- [ ] اعتبارسنجی فایل مدل و metadata پیش از ثبت به‌عنوان نصب‌شده.
- [ ] ذخیره‌سازی در مسیر مدیریت‌شده با manifest محلی و عملیات اتمیک.
- [ ] انتخاب مدل با توجه به RAM، فضای دیسک، معماری، backend و context size؛ توضیح دلیل رد گزینه‌ها.
- [ ] انتخاب/تعویض مدل از UI و نمایش وضعیت دانلود/نصب/آماده‌بودن.
- [ ] اجرای آزمایشی واقعی با prompt کوتاه؛ تأیید پاسخ معتبر، timeout، خطا و توقف تمیز.
- [ ] آزمون مدل موجود از قبل و جلوگیری از دانلود تکراری.

## 6. شناسایی دستگاه و انتخاب Runtime سازگار

### شناسایی
- [x] قابلیت موجود تشخیص سخت‌افزار/پروفایل سیستم استفاده می‌شود.
- [x] تست انتخاب هدف برای macOS `arm64`، macOS Intel `x86_64`، Windows `AMD64` و پروفایل ناقص اضافه شده است.
- [ ] تأیید نسخه OS واقعی و حداقل نسخه پشتیبانی‌شده برای هر artifact.
- [ ] تفکیک معماری سخت‌افزار از معماری process در صورت اجرای برنامه تحت ترجمه (برای نمونه Rosetta).
- [ ] تشخیص قابلیت Metal فقط با probe معتبر/قرارداد build؛ صرف Apple Silicon بودن را معادل سلامت همه قابلیت‌ها فرض نکن.
- [ ] ثبت علت دقیق نبود target سازگار، از جمله OS، معماری، نسخه سیستم‌عامل، backend یا فضای دیسک.

### اتصال کاتالوگ به نصب‌کننده — به‌روزرسانی 2026-10-26

- [x] مسیر بازبینی کاتالوگ schema-v2، اعتبارسنجی امضا/ضد replay، تطبیق target و محاسبه fingerprint رضایت در API موجود است.
- [x] مسیر نصب operation-based موجود است: دریافت دوباره manifest مورد اعتماد، تطبیق fingerprint با رضایت، دانلود محدود HTTPS بدون redirect، بررسی اندازه/hash، staging/health check و فعال‌سازی مدیریت‌شده.
- [x] پس از فعال‌سازی، registry در حافظه بازسازی می‌شود و باید به executable فعال‌شده دقیقاً تطبیق داشته باشد.
- [x] در commit `33d95cf4c152a06d43c90fefae6fd14326cd33e9`، انتخاب target در زمان نصب به همان `SystemProfile` و `PlatformCapabilityDetector.detect_profile` مسیر بازبینی کاتالوگ متصل شد؛ این کار اختلاف بین دو مسیر تشخیص را کاهش می‌دهد.
- [ ] اجرای تست محلی پس از این تغییر و تست یکپارچه از کاتالوگ تا فعال‌سازی.
- [ ] این کدها به‌تنهایی به معنی فعال بودن acquisition نیستند؛ config تولیدی خالی است و بدون endpoint، میزبان‌های مجاز، trust root و artifact واقعی، مسیر باید fail-closed بماند.

### انتخاب و دریافت
- [x] انتخاب target به پروفایل مشترک سیستم متصل شده است؛ این فقط انتخاب target را پوشش می‌دهد، نه نصب واقعی.
- [ ] نگاشت صریح و تست‌شده OS + معماری + backend/ABI به package ID در manifest.
- [ ] رد قطعی packageهای فاقد تطابق؛ عدم fallback خاموش به binary ناسازگار.
- [ ] اتصال target انتخاب‌شده به دانلود version-pinned و بررسی integrity.
- [ ] پس از نصب، اتصال امن Runtime آماده به مدیریت مدل و اجرای استنتاج از داخل MYAGENT.

## 7. End-to-End روی macOS / Apple Silicon

- [ ] تهیه ماشین/محیط تمیز با نسخه macOS پشتیبانی‌شده و Apple Silicon؛ ثبت مدل دستگاه، نسخه OS و معماری process.
- [ ] ساخت/نصب نسخه بسته‌بندی‌شده برنامه با trust config واقعی و بازبینی‌شده.
- [ ] تأیید تشخیص سخت‌افزار، OS، نسخه و انتخاب package سازگار با Metal (در صورت پشتیبانی artifact).
- [ ] تأیید دریافت manifest از HTTPS، اعتبارسنجی امضا/تاریخ/نسخه/allowlist و تأیید SHA-256 بسته.
- [ ] تأیید progress و cancellation دانلود از UI.
- [ ] تأیید نصب اتمیک، health check و نمایش نسخه Runtime فعال.
- [ ] تأیید دانلود/اعتبارسنجی مدل، انتخاب مدل و نمایش فضای مصرف‌شده.
- [ ] اجرای inference واقعی از UI و تأیید پاسخ قابل مشاهده.
- [ ] تزریق خطا: شبکه قطع، manifest امضای نامعتبر، hash اشتباه، archive خراب، کمبود فضا، لغو کاربر، health check شکست‌خورده.
- [ ] تأیید rollback، retry و بازیابی وضعیت پس از بستن/بازکردن برنامه.
- [ ] تأیید کارکرد با Ollama یا `llama.cpp` از قبل نصب‌شده.
- [ ] ثبت logهای پاک‌سازی‌شده، نسخه‌ها، نتایج آزمون و محدودیت‌های باقی‌مانده.
- [ ] اجرای smoke/regression suite مرتبط و ثبت شواهد در `docs/history/VALIDATION_LOG.md`.
- [ ] پذیرش نهایی توسط reviewer؛ تا آن زمان Phase 25.7 / Native Inference در وضعیت OPEN باقی بماند.

## 8. شواهد آزمون ثبت‌شده

- [x] طبق خروجی‌ای که توسعه‌دهنده در گفتگو ارائه کرد: `python -m unittest tests.test_runtime_packages tests.test_runtime_catalog_check_api tests.test_native_inference_api` — **61 تست موفق**.
- [x] طبق همان گزارش: `python -m compileall agent api tests` بدون خطای گزارش‌شده پایان یافت.
- [x] طبق همان گزارش: `git diff --check` بدون خروجی خطا.
- [ ] آزمون‌های audit/signing/manifest/fetcher و نصب‌کننده را طبق برنامه تکمیل و نتیجه واقعی را ثبت کن.
- [ ] اجرای تست‌های Flutter و macOS Runner مرتبط با runtime acquisition/recovery پس از آخرین تغییرات.
- [ ] آزمون بسته‌بندی‌شده و inference واقعی روی دستگاه تمیز؛ آزمون‌های واحد به‌تنهایی این مورد را اثبات نمی‌کنند.

**حدود شواهد:** سه مورد علامت‌خورده بالا بر اساس خروجی محلی ارائه‌شده توسط توسعه‌دهنده هستند؛ اینجا مستقل اجرا نشده‌اند. آن‌ها انتخاب target/API و صحت نحوی محدود را پوشش می‌دهند، نه دانلود و نصب واقعی.

## 9. ترتیب اجرای پیشنهادی و معیار عبور

1. **بستن ورودی‌های انتشار (بخش 1):** artifactها، provenance، manifest واقعی، کلید/اعتماد تولیدی و میزبانی.
2. **بستن پیکربندی تولیدی (بخش 2):** config امن و مسیر state، fail-closed و تست بسته‌بندی.
3. **بستن installer (بخش 3):** دانلود → اعتبارسنجی → staging → health check → فعال‌سازی → rollback.
4. **بستن engine orchestration (بخش 4):** managed runtime در کنار Ollama/llama.cpp موجود.
5. **بستن مدل (بخش 5):** دریافت و اعتبارسنجی مدل → انتخاب سازگار → inference smoke test.
6. **پذیرش E2E (بخش 7):** نصب تمیز macOS Apple Silicon از داخل UI و ثبت شواهد.
7. فقط پس از تکمیل شواهد، تیک پذیرش و وضعیت Phase را به COMPLETE تغییر بده.

### آخرین به‌روزرسانی
- تاریخ: 2026-10-26
- وضعیت: انتخاب target و تست‌های واحد مرتبط گزارش شده‌اند؛ acquisition تولیدی به علت نبود ورودی‌های اعتماد/انتشار واقعی هنوز fail-closed است.
- منبع تفصیلی موجود: `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`


## گام بعدی پیاده‌سازی — runbook انتشار ایجاد شد (2026-10-26)
- [x] مستند اجرایی `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` اضافه شد: build روی runner متناسب با target، audit، تولید manifest خام، review، امضای Ed25519، انتشار و بسته شواهد release.
- [ ] اجرای واقعی build و تولید artifact macOS arm64/Metal با commit/toolchain تأییدشده.
- [ ] تأمین host انتشار، کلید خصوصی release در secret storage، public key/key ID/trust domain مورد تأیید و انتشار manifest واقعی.
- **حد شواهد:** runbook و دستورهای نمونه اضافه شده‌اند؛ build، امضا، upload و نصب واقعی در این تغییر اجرا نشده‌اند. Config بسته‌بندی‌شده همچنان خالی و acquisition باید fail-closed بماند.

### Batch 06 validation update — 2026-11-22

- [x] Developer-reported macOS focused validation for nested Runtime Probe package-directory symlink rejection: `tests/test_runtime_probe_callbacks.py` — 14 passed, 2 subtests passed; targeted `compileall` completed without reported errors; targeted Ruff — `All checks passed!`.
- [ ] Windows-native acceptance, signed release probe/trust provisioning, packaged Runtime lifecycle and real inference acceptance remain outstanding. This focused result does not close Batch 06.


## 2026-11-22 — RuntimeProbePolicy environment hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Enforce signed environment allowlist and runner-aligned per-value/aggregate byte limits.
- [x] Reject NUL and values that cannot be encoded as strict UTF-8.
- [x] Add regressions for disallowed keys, NUL/invalid UTF-8, oversized values and aggregate overflow.
- [ ] Run focused callback pytest, compileall and Ruff locally on macOS.
- [ ] Windows-native Job Object acceptance, release-owned signed probe/trust provisioning, packaged Runtime lifecycle and real inference remain open.


## 2026-11-22 — Batch 06 RuntimeProbePolicy argument-vector hardening

- [x] Validate direct RuntimeProbePolicy construction against runner argument-count and byte-size limits.
- [x] Reject empty arguments, NUL and values that cannot be encoded as strict UTF-8.
- [x] Add regression coverage for malformed and oversized argument vectors.
- [x] Focused macOS callback tests: 18 passed, 11 subtests passed; targeted compileall completed without reported errors; targeted Ruff: `All checks passed!` (developer-reported).
- [ ] Windows-native Job Object acceptance, release-owned signed probe/trust provisioning, packaged Runtime lifecycle and real inference acceptance remain outstanding. Batch 06 remains OPEN.


## Batch 06 — Windows-native acceptance registered for later developer execution (2026-11-22)

- [x] ثبت مجموعه تست Windows موجود در `backend/tests/test_runtime_probe_windows.py` (۵ تست native برای Job Object، اجرای suspended/assignment، timeout، output limit و پاک‌سازی descendantها).
- [x] ثبت تست‌های dispatch/ساختار مکمل در `backend/tests/test_runtime_probe_runner.py`.
- [x] ثبت دستورهای دقیق اجرای pytest، compileall و Ruff در `docs/history/VALIDATION_LOG.md`.
- [ ] اجرای native روی Windows و ثبت Windows build، Python architecture/version و خروجی کامل تست‌ها توسط توسعه‌دهنده.
- [ ] بررسی و ثبت Windows package/state durability و lifecycle acceptance؛ تست‌های POSIX fsync نباید به‌عنوان Windows evidence محسوب شوند.

**وضعیت:** DEFERRED، نه PASS. میزبان فعلی macOS است؛ تست‌های native در آن skip می‌شوند. اجرای بعدی باید روی Windows واقعی انجام شود. Batch 06 همچنان OPEN است.

## 2026-11-22 — Batch 06 release-input preflight harness (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- [x] Add a read-only macOS packaged-app preflight that reads only the signed app-bundled acquisition config; rejects symlinked/non-regular/oversized/invalid resources.
- [x] Require the already-provisioned trust-domain replay checkpoint; use `open_existing()` and `load()` only. No replay-state creation or mutation is performed.
- [x] Verify the fetched signed manifest against the existing replay state, resolve the exact local host target and require complete review metadata plus signed probe policy for every compatible dependency-closure package.
- [x] Report Darwin hard memory isolation as unsupported and preserve ADR-066 separation between managed Runtime Activation and bundled Native Inference readiness.
- [ ] Run `tests/test_runtime_batch06_preflight.py`, targeted `compileall` and Ruff locally from `backend/`.
- [ ] Run this preflight against an actual signed macOS app bundle, production trust root, existing replay checkpoint and release manifest.
- [ ] Complete packaged install/health/capability/activation/restart/rollback acceptance and a real inference smoke test. The preflight itself does not close these gates.

Source commits: `d291e809927b5fce345f628c6a9d68ee45bb3`, `2b68605c35e48cc5d2433b0c9ce66dd141913d88`. Test commit: `0f345eefd4c18ab1364332514c589b9eaf0d56bf`. Batch 06 remains OPEN.

- Import-order cleanup for the preflight command is committed as `32b0fba84a4ce9b0d76e0b0cca5ada9228f7ae7f`; local Ruff/test validation is still pending.

- Preflight output is intentionally `release_policy_inputs_verified` only; app-bundle code signature, downloaded artifact bytes and real probe execution are explicitly outside its evidence. Source `c6a0c63c52d8b9887081b025770784038ffd7756`, regression `1ce36a60580e2fa5b4f2dd87107d27628e9fd79c`. Local validation remains pending.

- Final source/test formatting follow-ups committed: `fdf9f1e90f20e814d4fb69f12fcb8ada5ecd56a6`, `c8a82f72ddf5828ef6c696fcd71d49aa2f39e367`. Focused local validation remains pending.

## 2026-11-22 — Batch 06 packaged acceptance harness (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Preflight invokes macOS `codesign --verify --deep --strict --verbose=2` against the canonical app bundle and fails closed on unsupported hosts, verifier errors or invalid signatures.
- [x] Added an opt-in packaged acceptance command that verifies signed release inputs, then uses the actual release-owned candidate/probe-policy resolver to activate an already-installed exact Runtime candidate and roll back to a pre-existing Last-Known-Good activation.
- [x] The activation exercise refuses mutation unless a distinct candidate and valid rollback snapshot exist; after activation it verifies the active pointer, performs rollback, and verifies restoration of the exact previous identity.
- [x] Added a separate recovery operation intended to run in a fresh process and invoke the same recovery manager used by Backend startup. It does not simulate a crash or power loss itself.
- [x] The harness never downloads/installs packages and never changes ADR-066 Native Inference routing.
- [ ] Run expanded preflight and acceptance unit tests, compileall and Ruff locally.
- [ ] Execute both harness operations against a signed packaged app, production trust/replay inputs and actual installed Runtime binaries; capture process-restart evidence.
- [ ] Windows-native Job Object and package durability acceptance remains pending on Windows.
- [ ] Darwin hard memory isolation remains unsupported; no substitute limit is claimed.
- [ ] Actual signed app-bundled inference-engine artifacts and real model inference acceptance remain separate ADR-066 gates.

**Required local validation from `backend/`:**

```sh
.venv/bin/pytest -q tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py
.venv/bin/python -m compileall -q scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py
.venv/bin/ruff check scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py
git diff --check
```

Batch 06 remains OPEN. The harness is source implementation, not evidence that production release inputs or target-device acceptance have been supplied.
**Packaged execution correction:** The acceptance mode is now dispatched by `backend/packaged_entrypoint.py` and explicitly included in the PyInstaller app bundle through hidden imports. Release exercises must invoke `Contents/Resources/backend/myagent-backend --batch06-acceptance ...`, not `python -m` from the source checkout. Added entrypoint dispatch regressions. This makes the acceptance operation run the packaged backend code; it still does not replace actual signed release inputs, target-host execution, process-interruption evidence, or real inference.

Additional local validation required:
- `.venv/bin/pytest -q tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py`
- `.venv/bin/python -m compileall -q packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py`
- `.venv/bin/ruff check packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py`
- `git diff --check`
## 2026-11-22 — Windows Runtime Probe aggregate memory cap (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Retain the 512 MiB per-process Windows Job Object memory ceiling.
- [x] Add a 512 MiB aggregate committed-memory ceiling with `JOB_OBJECT_LIMIT_JOB_MEMORY` on the same kill-on-close Job Object.
- [x] Configure the aggregate and per-process limits before resuming the suspended primary process.
- [x] Extend structural regressions to assert both limit flags and values.
- [ ] Run focused pytest, compileall and Ruff locally.
- [ ] Run Windows-native integration on a supported Windows host; macOS skips are not acceptance.
- [ ] Darwin hard memory isolation remains unresolved under ADR-104.

Decision: ADR-105. Batch 06 remains OPEN.
**Expanded validation matrix (all source changes remain pending local execution):**

```sh
.venv/bin/pytest -q tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py
.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
.venv/bin/python -m compileall -q packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py agent/inference/runtime_probe_windows.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
.venv/bin/ruff check packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py agent/inference/runtime_probe_windows.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
git diff --check
```

Windows-native tests skipped on macOS remain DEFERRED. In addition to this matrix, build and inspect a real signed macOS app and invoke the bundled executable's `--batch06-acceptance` mode. Full platform and inference acceptance remain OPEN.
## 2026-11-22 — Explicit release replay-checkpoint provisioning (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Added a packaged-backend `provision-replay` operation requiring explicit `--confirm-provision-replay`.
- [x] The operation verifies the signed app bundle, parses only the bundled release trust config, and provisions the private sequence-zero checkpoint for its exact trust domain.
- [x] Provisioning never fetches a manifest, creates/exports signing keys, modifies trust roots, or overwrites an existing checkpoint; repeat invocation fails closed.
- [ ] Validate the provisioning tests locally and run once only after release/security approval of a real non-empty trust config.
- [ ] Current checked-in `{}` config remains intentionally invalid for provisioning; production trust values are still not supplied.

Batch 06 remains OPEN.
## 2026-11-22 — ADR-066 bundled GGUF real-inference acceptance operation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Added packaged `inference-smoke` mode independent of UMRMP trust/replay state.
- [x] Verifies the exact bundled `llama-cli` through `BundledRuntimeVerifier`: app/nested signatures, inventory and candidate metadata, artifact SHA-256/size and arm64 architecture.
- [x] Executes the existing `GGUFInferenceService` against an explicitly supplied already-present GGUF model and requires a non-empty real response; records response length and SHA-256 without logging response text.
- [ ] Run the expanded local test/compile/lint matrix.
- [ ] Execute against accepted bundled engine artifacts and a real compatible GGUF model on the packaged macOS app.
- [ ] This operation proves only llama.cpp text generation; it does not prove Whisper, ONNX Runtime, MLC-LLM, Vision/mmproj, or complete Native Inference release readiness.

ADR-066 remains a separate gate; Batch 06 remains OPEN until actual artifacts and target-device evidence are supplied.

## 2026-11-22 — Batch 07/08 Runtime Acquisition Operations & Model Compatibility Handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

### Source implementation

- [x] approve starts an asynchronous runtime-install operation and returns HTTP 202 with an opaque operation ID.
- [x] Add latest/by-ID operation status and cooperative cancellation routes.
- [x] Persist operation state/counters/result/cancellation in SQLite; mark in-flight operations interrupted after Backend restart rather than replaying unsafe side effects.
- [x] Pass progress/cancellation callbacks from operation runner through the consent provider into the Runtime Manifest v2 installer.
- [x] Treat inactive registry publication as installed success; do not conflate it with Batch 06 activation.
- [x] Add managed-model compatibility API with server-resolved path and explicit task.
- [x] Add optional signed model compatibility profile to Manifest v2, candidate fingerprint and unsigned manifest draft CLI.
- [x] Require signed health/capability probe policy for every dependency package before a candidate is marked installable; manifest draft CLI supports explicit probe arguments.
- [x] Filter model-scoped review to exact compatible candidate identity; disable Desktop install CTA without an installable signed candidate.
- [x] Flutter operation polling, latest-operation restoration, progress and cancellation UI.
- [ ] Focused local Backend/Flutter validation and git diff --check.
- [ ] Provide release-owned trust config, signed manifest/profile, replay checkpoint and immutable Runtime artifacts.
- [ ] Execute packaged real-model download/import → candidate review → install → activation/rollback → inference acceptance.

### Required local validation

From backend/:

    .venv/bin/python -m unittest tests.test_runtime_install_operations tests.test_runtime_consent_api tests.test_runtime_consent_provider tests.test_native_inference_api tests.test_runtime_manifest_contract tests.test_runtime_catalog tests.test_prepare_runtime_manifest_v2 -v
    .venv/bin/python -m compileall -q api/runtime_consent.py api/native_inference.py agent/inference/runtime_install_operations.py agent/inference/runtime_consent_provider.py agent/inference/runtime_manifest_contract.py agent/inference/runtime_catalog.py scripts/prepare_runtime_manifest_v2.py tests/test_runtime_install_operations.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py tests/test_native_inference_api.py tests/test_runtime_manifest_contract.py tests/test_runtime_catalog.py tests/test_prepare_runtime_manifest_v2.py
    .venv/bin/ruff check api/runtime_consent.py api/native_inference.py agent/inference/runtime_install_operations.py agent/inference/runtime_consent_provider.py agent/inference/runtime_manifest_contract.py agent/inference/runtime_catalog.py scripts/prepare_runtime_manifest_v2.py tests/test_runtime_install_operations.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py tests/test_native_inference_api.py tests/test_runtime_manifest_contract.py tests/test_runtime_catalog.py tests/test_prepare_runtime_manifest_v2.py
    git diff --check

From desktop/:

    flutter test test/native_inference_service_test.dart
    dart format --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
    flutter analyze --no-fatal-infos lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart

Do not mark Batch 07/08 accepted from source inspection alone. The current macOS acquisition config remains {}; the signed release profile/artifact/replay inputs are not supplied.

## 2026-11-23 — Batch 08 generic package flow hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Keep unsupported/ambiguous downloaded model packages visible without assigning a runnable primary artifact.
- [x] Select only currently inspected GGUF/Safetensors weight artifacts; reject largest-file heuristics and mixed supported formats.
- [x] Preserve pinned pipeline task identifiers verbatim, including hyphens.
- [x] Reject client task overrides that conflict with pinned model metadata during compatibility, consent review and managed inference.
- [ ] Run the focused Backend tests, compileall and Ruff listed below on the developer Mac.
- [ ] Run Desktop service tests, formatter and analyzer on the developer Mac.
- [ ] Validate a real signed Runtime candidate, installation, activation, exact model readiness and inference using a real model artifact.
- [ ] Add additional format/runtime adapters only with real artifacts and end-to-end execution evidence.

The checked-in release acquisition configuration and external signed trust/replay/probe inputs remain prerequisites. These source checkboxes do not represent test acceptance; Batch 08 remains OPEN.


## 2026-11-23 — ADR-107 focused regression validation checkpoint

**Focused local validation: PASS** at source baseline `425ade9e4e5aedf37f23aaf51e3cdc5172294862` (developer-reported):
- Backend: 227/227 targeted unittest tests; compileall across 23 files; Ruff across 15 files.
- Desktop: model presentation 15/15; native inference service 95/95; Dart formatter check 4 files / 0 changed after formatting; Flutter analyzer 69 infos, zero warnings/errors.

**Still OPEN:** production signed trust/replay configuration; real signed Runtime manifest/artifacts/probe policies; actual install, activation, rollback and fresh-process recovery; Darwin hard memory isolation; Windows-native Job Object acceptance; additional trusted inference adapters; Safetensors/ONNX/Diffusers/video inference; packaged real-model end-to-end acceptance. This checkpoint is not Batch 08 operational acceptance.


## 2026-11-25 — Local Backend launcher handoff

When running the Debug Backend through `backend/scripts/run_local_backend.sh` (rather than the packaged Release launcher), provide the external Development config path before starting it:

```sh
export MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH="/absolute/path/outside/repository/debug-runtime-acquisition-config.json"
bash backend/scripts/run_local_backend.sh
```

The script now derives `MYAGENT_APP_VERSION` from the selected app bundle's `CFBundleShortVersionString` and validates the external config through the same bounded Debug loader used by the Batch 06 acceptance harness. It sets the Debug trust mode only after validation; absent config clears inherited acquisition variables and leaves the feature disabled. Do not manually export `MYAGENT_RUNTIME_ACQUISITION_CONFIG` or `MYAGENT_RUNTIME_DEBUG_MODE`.

After confirming the exact Application State Root from `GET /api/v1/native-inference/storage/status`, provision the Development replay checkpoint once, explicitly, using the existing non-overwriting command. For this developer environment the previously reported root was `/Volumes/SSD/myagent`; verify it again before using it:

```sh
cd backend
.venv/bin/python scripts/runtime_batch06_debug_acceptance.py \\
  --operation provision-replay \\
  --config "$MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH" \\
  --app-state-root "/Volumes/SSD/myagent" \\
  --confirm-provision-replay
```

This provisioning mutates only the replay checkpoint for the explicitly named Development Trust Domain and refuses to overwrite an existing checkpoint. Do not run it until the config contains the real public key corresponding to a locally controlled Development signing key and the state-root path has been rechecked. This handoff does not create a signed manifest or Runtime package; those must still be produced and published as immutable HTTPS artifacts under the configured host allowlist.

