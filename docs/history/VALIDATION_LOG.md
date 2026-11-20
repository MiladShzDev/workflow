## 2026-11-20 — Typed MLX-Gen Image Generation Provider lifecycle (BACKEND VALIDATION PASS; DESKTOP PENDING)

**Source:** committed on `main`; Backend validation output was supplied by the developer on 2026-11-20.

**Backend commands (run from `backend/`):**
```zsh
.venv/bin/python -m unittest tests.test_image_generation_provider_store tests.test_image_generation_provider_api tests.test_image_generation_api -v
.venv/bin/python -m compileall -q agent/inference/image_generation_provider_store.py api/image_generation.py tests/test_image_generation_provider_store.py tests/test_image_generation_provider_api.py tests/test_image_generation_api.py
.venv/bin/ruff check agent/inference/image_generation_provider_store.py api/image_generation.py tests/test_image_generation_provider_store.py tests/test_image_generation_provider_api.py tests/test_image_generation_api.py
```

**Desktop commands (run from `desktop/`):**
```zsh
flutter test test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart test/native_inference_service_test.dart
dart format --output=none --set-exit-if-changed lib/screens/provider_panel.dart lib/services/native_inference_service.dart lib/main.dart lib/widgets/chat_model_selection.dart test/screens/provider_panel_dynamic_test.dart test/native_inference_service_test.dart test/models/chat_model_router_test.dart
flutter analyze lib/screens/provider_panel.dart lib/services/native_inference_service.dart lib/main.dart lib/widgets/chat_model_selection.dart test/screens/provider_panel_dynamic_test.dart test/native_inference_service_test.dart test/models/chat_model_router_test.dart
```

**Expected coverage:** typed registry persistence, symlink rejection and Provider/model identifier grammar; exact activation and fingerprint checks; enable blocked until VERIFIED capability-registry evidence; Generate/Edit blocked for disabled Providers and stale fingerprints; metadata-only removal; existing Generate/Edit and asset regressions; Desktop Provider list/add/enable/remove; Chat Image specialty Provider-state display.

**Developer-local Backend result (2026-11-20):**
- `.venv/bin/python -m unittest tests.test_image_generation_provider_store tests.test_image_generation_provider_api tests.test_image_generation_api -v` — **PASS**, 15 tests.
- `.venv/bin/python -m compileall -q agent/inference/image_generation_provider_store.py api/image_generation.py tests/test_image_generation_provider_store.py tests/test_image_generation_provider_api.py tests/test_image_generation_api.py` — **PASS**, no compilation errors reported.
- `.venv/bin/ruff check agent/inference/image_generation_provider_store.py api/image_generation.py tests/test_image_generation_provider_store.py tests/test_image_generation_provider_api.py tests/test_image_generation_api.py` — **PASS**, “All checks passed!”.

**Result:** Backend focused validation **PASS**. Desktop Flutter tests, Dart format check and Flutter analyze remain **PENDING**. Real Apple Silicon activation, generation/editing and asset lifecycle acceptance remain separate gates.

---

## 2026-11-20 — FLUX.2 Klein Diffusers folder discovery (FOCUSED BACKEND VALIDATION PASS; RUNTIME PENDING)

- User-provided configuration output identifies `Flux2KleinPipeline` and `Flux2Transformer2DModel`. The prior folder validator required a root `config.json`, so this valid Diffusers folder layout was excluded from the image-generation inventory.
- Source now accepts the exact FLUX.2 Klein Diffusers config pair and retains non-empty safetensors, bounded recursive inventory, symlink rejection and managed-root constraints. Unknown Diffusers pipeline/transformer classes are rejected. A follow-up correction removed the premature root-`config.json` precondition so the Diffusers-specific validation branch can execute.
- Regression tests cover successful discovery/resolution with the Diffusers layout and rejection of an unknown pipeline class.
- Source commits: initial layout support `541a0248b295fb8491fad74ea95ef45ebc9553da`; root-config precondition correction `720b07e656ab848091826c7c7c6b7bc61b3a2116`. Test commit: `911f7970a79d0a87df00359807aa9587d12b8d31`.
- Developer pulled `main` through `720b07e656ab848091826c7c7c6b7bc61b3a2116` and ran from `backend/`:
  `.venv/bin/python -m unittest tests.test_local_image_folder tests.test_image_generation_mlx tests.test_image_generation_api -v` — **24 tests passed** (`Ran 24 tests ... OK`).
  `.venv/bin/python -m compileall -q agent/inference/local_image_folder.py tests/test_local_image_folder.py` — completed without reported errors.
  `.venv/bin/ruff check agent/inference/local_image_folder.py tests/test_local_image_folder.py` — **All checks passed!**
- **Status: focused Backend tests 24/24 PASS; targeted compileall PASS; targeted Ruff PASS.** This does not establish that the running Backend returns the user's actual model folder, that MLX-Gen 0.38.0 verifies `text-to-image`, or that real generation/editing and asset lifecycle work. Runtime acceptance remains pending.

## 2026-11-20 — Local Provider specialty inventory focused Desktop validation (PASS with info lints)

- Developer pulled `main` through `061bf5df56f9f1f93c63dc392cb95d8f3a545e95`, then ran `dart format` on the three touched Desktop files: 3 files formatted. The subsequent formatter check reported `Formatted 3 files (0 changed)` (PASS).
- Focused Widget suite `flutter test test/screens/provider_panel_dynamic_test.dart`: **11 tests passed** (PASS).
- Scoped analyzer `flutter analyze lib/screens/provider_panel.dart lib/widgets/chat_model_selection.dart test/screens/provider_panel_dynamic_test.dart`: completed with **2 info-level** `curly_braces_in_flow_control_structures` findings in `provider_panel.dart` (reported at local lines 1584 and 1586); no errors or warnings were reported. Record as analyzer completed with non-blocking info lints, not a clean zero-issue PASS.
- Backend focused validation remains 86/86 tests, compileall, and Ruff PASS from the previously supplied developer run. This does not constitute full application or runtime acceptance.

## 2026-11-20 — Specialty inventory Widget viewport follow-up (RERUN PENDING)

- Developer rerun confirmed the first scroll correction allowed the Unclassified specialty selection, but the test then failed when it tried to tap the Image specialty after scrolling the sidebar to the bottom. The Image item was also outside the lazy ListView viewport.
- Updated the test to scroll the specialty ListView back to the top before selecting Image and tapping its model. Source test correction: `81b29ca56b85b6a8ea05fadbde1310840a3b9072`; changelog synchronization: `480205da2c646cb64a9e8331cadd24bedece7b8c`.
- Backend 86/86, compileall, Ruff, and scoped Flutter analyzer remain PASS based on the prior developer output. The focused Widget suite remains **FAIL pending rerun**; no final Desktop validation PASS is claimed.
- The developer's `dart format --output=none --set-exit-if-changed` output reported three files as needing formatting; this is a formatter check result, not evidence that the command modified those files. The supplied `git status` and `git diff` showed no tracked changes in those three source/test files.

## 2026-11-20 — Local Provider specialty Widget validation (FAIL; test correction committed, rerun pending)

- Developer-reported Backend validation after source correction: **86/86 tests passed**; targeted `compileall` completed without reported errors; targeted Ruff returned **`All checks passed!`**.
- Developer-reported Desktop scoped analyzer: **No issues found!** The formatter command formatted three files (`provider_panel.dart`, `chat_model_selection.dart`, `provider_panel_dynamic_test.dart`), so the formatter dry-run is not recorded as a clean check.
- Focused Widget test ran 10 tests successfully before failing the unclassified inventory test. The test attempted to tap the final specialty in a lazily built `ListView` without first scrolling it into view; the finder therefore found zero widgets. Added a scroll of the specialty ListView before tapping. Test correction commit: `72477562ecb9232bb399a1edbf85f03f115d4111`.
- **Backend tests, compileall, Ruff and scoped analyzer: PASS. Focused Widget suite: FAIL pending rerun. Formatter: files formatted; dry-run not yet repeated.** No full Desktop or runtime acceptance PASS is claimed.

## 2026-11-20 — Local model inventory correction validation (FAIL; source fix committed, rerun pending)

- Developer pulled `main` through `62c414671` and ran the focused Backend command covering `test_local_model_provider_sync`, `test_local_model_package_api`, `test_local_image_folder`, `test_image_generation_api`, `test_native_inference_api` and `test_provider_definition_api`.
- Exact result: **86 tests run, 85 passed, 1 errored**. The failing test was `test_imports_package_and_lists_it_without_enabling_generation`; the package inventory row omitted `detected_capabilities` because the annotation helper required `model_id`, while imported package rows carry `package_id`. The helper now accepts the package identity field without adding a Provider identifier or registering a Provider.
- Targeted `compileall` completed without reported errors. Targeted Ruff reported one `I001` import-order/spacing finding in `local_model_provider_sync.py`; the extra import-section blank line was removed in the same correction.
- Correction source commit: `9110ea80424ae6c750c056a355b69dd343086838`. The Backend test suite and Ruff must be rerun after pulling this commit. **Current batch status remains FAIL / rerun pending; no PASS is claimed.**

## 2026-11-19 — Unified local-model inventory validation follow-up (FAIL; narrow corrections committed, rerun pending)

- Developer-reported focused Backend suite ran **86 tests: 85 passed, 1 failed**. The sole failure compared a macOS temporary-folder path lexically (/var/... vs /private/var/...). The API intentionally resolves the model path for stable provider identity; the regression now compares Path(...).resolve() values instead. Test correction: 693b63766d3d3a7e8acebb2b728a5c06bf9d8fa7.
- Developer-reported targeted Ruff check found **26 findings** across the requested Backend files, including import-layout findings and B008 dependency-default findings in api/native_inference.py. Added the missing module-docstring/import separator in the new reconciliation module: 7cd655c0ae3b5ce08b85f444b59ba8c8482a29e6. The complete Ruff gate is **not PASS** and must be rerun; existing findings are not silently treated as resolved.
- Developer-reported Flutter focused Widget test passed **10/10**. Scoped analyzer reported **0 errors, 0 warnings and 5 info/warning-level findings** in the output: four informational style findings and one unused obsolete image-section declaration. Removed that obsolete section: a2319d07f9a8eb68f5ce8c7cfd087d45d39b5a53. The formatter check still reported **3 Dart files requiring formatting**; formatting is not PASS.
- The supplied log showed the focused Flutter test passing, but no post-correction Backend/Flutter rerun is available yet. Compileall emitted no diagnostic output in the supplied excerpt; its exit status was not independently shown.
- **Current status: focused Flutter test PASS on the pre-cleanup source; Backend suite FAIL on the pre-correction test; Ruff FAIL; formatter FAIL; analyzer has no errors/warnings but reports style findings.** Rerun all focused gates after pulling the correction commits. No real FLUX runtime activation, generation/editing or end-to-end PASS is claimed.

## 2026-11-19 — Add Model refreshes downloaded image-model inventory (FOCUSED FLUTTER PASS)

- Developer pulled `main` through test-harness correction commit `4b4ff5f06c3c3859cb7912c338894ac87d2784c7` and ran from `desktop/`:
  `flutter test test/screens/agent_home_provider_selector_test.dart`.
- Exact terminal result: `00:01 +12: All tests passed!` — **12 tests passed, no failures**.
- The new regression `Add Model refreshes the downloaded image-model inventory` confirms that opening Add Model invokes the image-inventory refresh callback and that the refreshed FLUX-like local image model appears under Image generation & editing.
- The production refresh wiring is in `desktop/lib/main.dart` (source commit `65ead926220af8958b57e4bf95298d0e478191e4`). Regression test and subsequent harness corrections: `00faf76ae6c0b6af2fda7b6d041adc3039c4580e`, `71e504615d3a1e15ad92cca974ba43a6f7b8b974`, `9c9f76a616228a52f90b920b55d15fad438e3c3e`, `c266c3d51ba283062e4307897d7d5fa9e5fb538f` and final viewport/test correction `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`.
- **Focused Add Model inventory-refresh Widget gate: PASS.** This does not prove that the user's actual FLUX folder is returned by the running Backend, that MLX-Gen runtime capability probing succeeds, or that real FLUX generation/editing and asset lifecycle work. Full Desktop suite, formatter, scoped analyzer, macOS visual QA and real-runtime acceptance remain separate gates.

## 2026-11-19 — Focused Chat model/provider Flutter regression PASS (formatter/analyzer and runtime gates separate)

- Developer pulled `main` through test-only commit `7e1791e6787eae9843f3aa75110c55ba76a46b29` and ran from `desktop/`:
  `flutter test test/screens/agent_home_provider_selector_test.dart test/models/chat_model_router_test.dart test/screens/agent_home_vision_provider_test.dart test/native_inference_service_test.dart`.
- Exact terminal result: **93 tests passed** (`00:02 +93: All tests passed!`). This includes the corrected Vision specialty navigation/label and selected-model-rail geometry regression, the Composer control regression, Chat routing and native inference service tests.
- The preceding scoped `flutter analyze` over seven related files reported **0 errors, 0 warnings and 27 info-level lints**. The analyzer did not report a clean/no-issues result.
- The preceding `dart format --output=none --set-exit-if-changed` run reported **6 files changed by formatting**. Formatting is therefore **not PASS**; the command used check-only mode and did not rewrite those files. The final Vision test-only adjustment landed after that formatter run and has not yet been format-checked.
- **Focused Flutter test gate: PASS.** Full Desktop suite, formatter, analyzer cleanup, macOS build/visual QA, managed MLX-Gen capability activation, real FLUX generation/editing, asset save/reload and network/cancellation acceptance remain separate pending gates. No end-to-end runtime PASS is claimed.

## 2026-11-19 — Manual local image-folder Backend regression validation (PASS; Flutter/runtime gates pending)

- Developer pulled `main` through `1559cfab5` (including source correction `9db50ea6231425221a3e2855a4d968c2040e4d16`) using `git pull --ff-only origin main`.
- From `backend/`, ran `.venv/bin/python -m unittest tests.test_local_image_folder tests.test_image_generation_mlx tests.test_image_generation_api -v` — **22 tests passed** (`Ran 22 tests ... OK`).
- Ran `.venv/bin/python -m compileall -q agent/inference/local_image_folder.py api/image_generation.py tests/test_local_image_folder.py` — completed with no reported errors.
- Ran `.venv/bin/ruff check agent/inference/local_image_folder.py api/image_generation.py tests/test_local_image_folder.py` — **`All checks passed!`**
- **Focused Backend validation: PASS.** Flutter formatter/tests/analyzer, managed runtime capability probe, actual FLUX activation, generation/editing, asset save/reload and network/cancellation acceptance remain pending. No real-runtime or end-to-end PASS is claimed.

## 2026-11-19 — Ruff I001 root-cause correction (LOCAL RERUN PENDING)

- Developer-reported rerun after commit `f50d1e5a1`: all **22 focused Backend tests passed**; targeted `compileall` emitted no error output. Ruff still reported `I001` in `backend/agent/inference/local_image_folder.py`.
- Inspection of the committed source showed two empty lines between the final project import and `_FOLDER_ID`; Ruff's diff expected one. Earlier changes had corrected the other import-section spacing but left this extra blank line.
- Removed exactly the extra blank line. Source commit: `9db50ea6231425221a3e2855a4d968c2040e4d16`.
- The 22-test and compileall results are from before this final one-line formatting correction. Ruff and focused regression rerun after this commit are **pending**; no final lint PASS is claimed.

## 2026-11-19 — Final Ruff import-spacing adjustment (LOCAL RERUN PENDING)

- A follow-up source review found the first Ruff spacing correction left one extra blank line before module constants. Normalized the import block to one blank line after the `__future__` import, one separator between standard-library and project imports, and two blank lines before module-level constants.
- Final spacing commit: `57d42641e8e36754305cb80b32ec339b0e68e3cc`.
- Ruff and focused regression rerun remain pending; this commit is not marked as a lint or test PASS.

## 2026-11-19 — Canonical-path regression fixture and Ruff follow-up (FAIL; correction committed)

- Developer reran the focused Backend commands after commit `777725823c0a2c49108ee14afe391fda5a3a5154`: the suite ran **22 tests, 21 passed and 1 errored**. The error was `FileExistsError` while creating the test's fixed `/parent-alias` symlink under the shared temporary-directory parent; this is a test-fixture collision, not a model-folder resolver assertion failure.
- Targeted `compileall` emitted no error output. Ruff still reported `I001` in `agent/inference/local_image_folder.py`; the previous whitespace-only adjustment did not resolve import formatting.
- Corrected the test to create its alias symlink inside a separately allocated `TemporaryDirectory`, guaranteeing an isolated path and automatic cleanup. Reworked import-section spacing to match Ruff's import grouping.
- Source commit: `6039e02637be3baa965fa991dd6b806b64007960`; regression fixture commit: `c693a6c113862dca584ccfb40268e1817f03eb5b`.
- **Post-correction focused tests, compileall and Ruff are pending developer-local rerun. No PASS is claimed for this correction.**


## 2026-11-19 — Local image-folder canonical-path regression validation and Ruff follow-up

- Developer-reported command sequence from `backend/`: `python -m unittest tests.test_local_image_folder tests.test_image_generation_mlx tests.test_image_generation_api -v`; `python -m compileall -q agent/inference/local_image_folder.py api/image_generation.py tests/test_local_image_folder.py`; `ruff check agent/inference/local_image_folder.py api/image_generation.py tests/test_local_image_folder.py`.
- Exact reported result: **22 tests passed** (`Ran 22 tests ... OK`); targeted `compileall` completed without reported errors. Ruff reported one `I001` import-order finding in `agent/inference/local_image_folder.py`; no Ruff PASS is claimed.
- Corrected the missing section separation after `from __future__ import annotations` in source commit recorded below. **Rerun of Ruff and the focused suite after this correction is pending.**
- Source correction commit: `777725823c0a2c49108ee14afe391fda5a3a5154`.

## 2026-11-19 — Manually managed MLX image-folder activation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added read-only discovery for direct-child managed model folders containing a JSON-object `config.json` and at least one non-empty `.safetensors` file. Hidden/reserved folders, completed Hugging Face package folders, symlinks, special files, path escapes and incomplete layouts fail closed; recursive scans are capped at 20,000 files.
- The image inventory exposes a stable synthetic folder identity through the existing Chat image-model selection and activation contract. Backend activation requires the pinned MLX-Gen runtime's explicit text-to-image capability report. Generate and Edit both re-resolve and compare file inventory fingerprints.
- Regression source: `backend/tests/test_local_image_folder.py` covers discovery, identity, traversal/revision mismatch, exclusions, incomplete folders and symlink rejection.
- Source commits: resolver `37570f1da8ac18cdfaf001ceabc759bae342a61d`, API `b82178a8e59f2eb578b22459fcabbdb015ee5ee8`, regression `e9ded692ab247a94e27fa5582413766b46b8b16f`, config validation `6b108ff6cfdb915c031302015e5dd24cd78be168`, API error mapping `b22b5d56450fe84e703d53ac1bb27c444d0eab77`, fingerprint strengthening `e89850b4c00eba1b352c3a465bc56dd3864ca763`, fail-closed unreadable-folder scan `e3edee345f53449e411f82257982939c91993da2`, regression cleanup `97b566b0886e84624a583ede91916e5b30f2824c`, unused-import cleanup `6f55a48945da5a2d157484c44c4654c8d35c4726`, Chat display label `eff09ead4c9aae20b9e60a5ba662232f5548eb16`, ADR-089 `2810744d290d40af924d8cc6b21b84fca0d2fee4`, runtime contract `1afb6db5414d050bf5de37af3dd4936c11af6a0c`, lifecycle protocol `be97f8742ab9914955ffb80146e46d865c2c7e7a`, Desktop contract `562002c5bdd0532cf765cc743bb2de4e1f5525d8`, changelog `045ffc3a1e0da4727c8ca66d32ab1d0b4ee18efd`, project context `e326a7f2a726da7d56fb9545edb43de0544e448d`, root context `0ed5d5ac0fcaad96da883abed3b39f030d6c0e60`.
- **Validation status: PENDING.** No local Python unit test, compileall, Ruff, Flutter test, formatter, analyzer, runtime capability probe or real FLUX generation/edit was executed for this batch. Static repository inspection is not a test PASS.

## 2026-11-19 — Manually copied model-folder discovery (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause from repository inspection: Downloaded Models previously merged only top-level managed GGUF inventory and marker-verified `models/local-packages/<id>/` packages. A model directory copied directly into `models/<folder>/` had no inventory path and was therefore invisible.
- Added a separate `folders` inventory for direct child directories of the configured managed model root. Discovery does not follow symlinks, does not mutate files or enable generation, and caps regular-file scanning at 20,000 entries. Desktop now renders these as **Folder detected · runtime not verified** and exposes an inventory refresh control.
- Added Backend API regression coverage for a manually copied FLUX-like folder and Desktop service contract coverage for the new response field.
- Source commits: Backend/API `11ffc6ee21d20eb1158695a4271aeeec20334b4d`; Backend test `76a5a8f239347f5a20ad4d641106a7f6e09b490e`; Desktop screen `f99fc8406e37608080001906e9387dfe45f9a9b7`, `1992138d45f76047ac79373f18ae71a001f392bc`, `572f9d7ac1ece9526f652d734d65757eae782fbb`; Desktop service `cd8969bb7e3e1c269a6da0ee1506bb75ea9d376b`; Desktop test `1802b6bd9f950056154885eff90cf99e12ac4ca5`.
- **Validation: PENDING.** No local Python tests, compileall, Dart formatter, Flutter tests or analyzer have been run for this batch. Actual visibility of the user's FLUX folder and runtime activation remain unverified.

---

## 2026-11-19 — Expanded local ZIP preflight diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Developer-reported FLUX folder import stopped before Backend upload with: `Bad state: The generated model ZIP failed local integrity validation (unzip exit 2)`.
- Source inspection found that Desktop invoked `unzip -tqq` and only surfaced stderr, suppressing the useful per-entry output that may be emitted on stdout. The failure did not identify the offending archive entry.
- Desktop now invokes `unzip -t` and includes stdout, stderr, exit code and archive size in the error; diagnostic output is bounded to its final 4,000 characters. Failed ZIPs remain blocked before upload.
- Source commit: `00eb51aa9d0bbe704fa06e21d277a601469ddc03`. Documentation sync commits: Desktop `42044ba96218f2e2fddf363626d77c28d3e591db`, protocol `dc524378bc362eea8f38539f6600c3f7fa1d2192`, changelog `f067ffcc4d104e31ceb55c085f8023b353ee84e6`, project context `b18609604e30466fef8e0275d053a8fd9f8f1ec6`, root context `abbfa7d10acbd8c7d87445c123752b98a99598c4`.
- **Local validation: PENDING.** No formatter, analyzer, Flutter test or real FLUX import has been run after this diagnostic change. This is not an import PASS.

---

## 2026-11-19 — Local model ZIP diagnostics focused validation (PASS; real FLUX import pending)

- Developer-local Backend command: `.venv/bin/python -m unittest discover -s tests -p 'test_local_model_package*.py' -v` — **8 tests passed**, including `test_distinguishes_corrupt_zip_payload_from_non_zip_input`.
- Developer-local Backend command: `.venv/bin/python -m compileall -q agent/inference/local_model_package_importer.py api/native_inference.py tests/test_local_model_package_importer.py tests/test_local_model_package_api.py` — completed without reported errors.
- Developer-local Desktop command: `flutter test test/native_inference_service_test.dart test/macos_permission_manifest_test.dart` — **78 tests passed**.
- Developer-local Desktop command: `flutter analyze lib/screens/native_inference_screen.dart` — **0 errors, 0 warnings, 2 info-level lints** (`prefer_final_fields` at line 111 and `curly_braces_in_flow_control_structures` at line 254). Analyzer exited successfully; informational lints remain.
- `git pull --ff-only origin main` reported `Already up to date`. The developer ran these commands after receiving commits `611613e6f9cba8464e6495f8768704b63d6370ee`, `db652ff4dc2004b95abf5b51cd4398031b3d6710` and `111cbec174e93ee0ed87611cfde842bbb71e6b1e`.
- **Focused Backend and Flutter test gates: PASS.** Python compile gate: PASS. Scoped analyzer: PASS with two informational lints. Dart formatter and Backend Ruff were not run in this validation cycle. Real macOS FLUX folder import, managed-storage inventory verification, source preservation check and runtime activation remain pending; no end-to-end import PASS is claimed.

---

## 2026-11-19 — Bound macOS sandbox access for local model import (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Changed the Desktop/native boundary so the sandboxed Runner requests a user-selected security scope for the exact configured managed model root before probing or creating the temporary import directory.
- The scope is held during temporary ZIP creation, `ditto` packaging, Backend upload and archive cleanup. Flutter releases the token in `finally`; AppDelegate releases any outstanding scope at application termination. Wrong-folder selection is rejected and releases the scope; cancellation returns without staging an archive.
- Added the Release `com.apple.security.files.user-selected.read-write` entitlement (Debug already declared it), Flutter MethodChannel lifecycle tests, and macOS permission-manifest assertions for entitlement parity and scope ordering.
- Source commits: `029b58e45f78aa83078c23d944e671bbd8847c0c`, `74986939dceefb2a2fcd7a427eba19946bcda345`, `ed36a4391599ba3d8f441be25391ddabdad551e7`, `8d7b0d6eb6443322e52cd9ccf7112ad7322ac8d3`, `551780692c35a4728bfe171a61030a681af09447`, `57dd5d172faf6ab241bf9a4a834fea97fe97dadf`; test commits: `d76f69a3199140bfc15c230ebc269916a6e1af3c`, `789c68e8c5ab80219fcb37caa570d3daaffe1784`, `3b3527a851812889de8e92c2bbcb8445d79f2515`, `3c56b95d9429bcf39471a380b7ff563f14a6d280`, `6aa108d0bfb36952dd01e78e5f5add7ef61dff0a`, `1ff4079e63536a640bc78a16b5493157fd6f08a6`.
- **Validation status: NOT RUN LOCALLY.** No Flutter test, Dart formatter/analyzer, Xcode/macOS build or real external-volume import was executed in the developer environment for this change. Static repository inspection is not treated as a test PASS. Run the local commands supplied in the handoff and then verify actual file/folder import, source preservation, inventory persistence and Backend logs.
- No claim is made that the original `PathAccessException` is resolved until the developer-local macOS import succeeds.

## 2026-11-19 — Generic local model import focused validation (PARTIAL PASS; manual QA pending)

- Repository revision pulled by developer: picker correction `4f15ee09f7737eee9eec3550e88341654a0b9afa`; Backend path canonicalization `3cd73baee8fc93a42776594cd043b1ae8740d1f1`.
- Backend command: `.venv/bin/python -m unittest discover -s tests -p 'test_local_model_package*.py' -v` — **7 tests passed**.
- Backend command: `.venv/bin/python -m compileall -q agent/inference/local_model_package_importer.py api/native_inference.py tests/test_local_model_package_importer.py tests/test_local_model_package_api.py` — completed without reported errors.
- Backend command: `.venv/bin/ruff check agent/inference/local_model_package_importer.py api/native_inference.py tests/test_local_model_package_importer.py tests/test_local_model_package_api.py` — **FAIL: 24 findings** (21 marked auto-fixable). This is not recorded as a lint PASS; findings include import ordering/unused imports and B008 dependency defaults in the scoped API module.
- Desktop command: `flutter test test/native_inference_service_test.dart` — **72 tests passed**.
- Desktop command: `flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` — **0 errors, 0 warnings, 29 info-level lints**.
- Desktop command: `dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` — reports all three files as needing formatting; formatter gate is not PASS.
- **Overall status: PARTIAL PASS.** Focused functional tests and Python compilation passed. Formatting and Ruff did not pass. macOS UI visual QA and actual local file/folder import (including source preservation and resulting Downloaded Models inventory) remain pending. No runtime support is claimed for arbitrary model formats.

## 2026-11-19 — Increase spacing above selected Chat model chips (LOCAL VALIDATION PENDING)

- Increased `chat-selected-model-rail` top padding from 8 to 14 logical pixels (+6 px); left/right/bottom padding and Composer/chip behavior are unchanged.
- Updated the Agent Home Provider-selector Widget regression to require the rail's top edge to be at least 14 px below the glass Composer frame's bottom edge.
- Production commit: `62d944f63847174df75b7c2a916c3370f5fe7acd`; regression commit: `19beaa47473446671ed5108e535399be8e087976`.
- The prior revision's focused Widget test passed 11/11, but this spacing change and strengthened assertion have not yet been locally revalidated. **No new PASS is claimed.** From `desktop/`, run:
  - `dart format --output=none --set-exit-if-changed lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - `flutter test test/screens/agent_home_provider_selector_test.dart`
  - `flutter analyze lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - Visually verify the modest 6 px increase at wide and narrow macOS window sizes.

## 2026-11-19 — Fix focused Chat chip regression compilation (LOCAL VALIDATION PENDING)

- Developer-reported `flutter test test/screens/agent_home_provider_selector_test.dart` failed at compile time: the hover test used unavailable `WidgetTester.sendMouseMove` calls, and the neutral chip refactor left the hover close glyph referencing the removed local `color` variable.
- Replaced the invalid test calls with a persistent `TestGesture` configured as `PointerDeviceKind.mouse`, and changed the close glyph to `MyAgentTokens.textSecondary`.
- Source fix: `7cdb6678ace52e1d42476bc74ceda104c45cba57`; test fix: `9b0846fdc08f1cd0ab383499366b287536407420`.
- The reported test run is **FAIL**; rerun formatter, focused test and scoped analyzer after pulling these fixes. No PASS is claimed.

## 2026-11-19 — Match selected Chat model chips to Composer glass styling (LOCAL VALIDATION PENDING)

- Increased selected chip corner radius from 6 px to 12 px (`MyAgentTokens.radiusMedium`).
- Replaced specialty-colored fills with the exact `MyAgentTokens.glassFrame` fill used by the Composer; neutralized the outline to `MyAgentTokens.glassBorder` and task-role text to `MyAgentTokens.textSecondary`.
- Removed chip shadows entirely. Model name contrast, no-icon presentation, chip placement, accessibility and hover-only remove behavior remain unchanged.
- Implementation commit: `8e47220f2f0e8291d18e54f4780c67102ef9bf34`; regression commit: `59d614d59787b8a5d9707cf6816f8a0015af8423`.
- **Status: source and regression committed; local formatter, focused Flutter test, scoped analyzer and macOS visual QA pending. No PASS is claimed.**

## 2026-11-19 — Show Chat model-chip close action only on hover
- Source commit: `8b2e9b54459e0e38df4133f52c6ad834cd8d3cd6`; regression test commit: `650f200f077175dea94baf8a7280a4be8454f76c`.

- Removed the inline close icon from the selected-model chip layout. The remove control now appears as a compact elevated close button over the chip's upper-right corner only while the pointer hovers over that chip; it disappears on pointer exit.
- Converted `ChatModelChip` to a stateful hover-aware widget. The chip label, specialty styling, explicit semantics container, enabled-state behavior and remove callback are preserved. The overlay retains the existing remove tooltip and stable key.
- Added Widget regression coverage for hidden-by-default, hover reveal, upper-right overlay placement and hover-before-remove interaction.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.

## 2026-11-19 — Place selected Chat model chips below the glass Composer frame (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Moved `chat-selected-model-rail` to a sibling immediately below `chat-composer-frame`. It remains outside the glass surface; chip content, wrapping, accessibility labels and remove callbacks are unchanged.
- Updated the focused Widget assertions to verify the rail is not inside the glass frame and its top edge is at or below the frame's bottom edge.
- **Status: source and regression committed; local validation pending.** No PASS is claimed. Run from `desktop/`:
  - `dart format --output=none --set-exit-if-changed lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - `flutter test test/screens/agent_home_provider_selector_test.dart`
  - `flutter analyze lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - Launch `flutter run -d macos` and visually verify the chips sit below/outside the glass frame at wide and narrow window sizes, while remaining removable.

## 2026-11-19 — Move selected Chat model chips outside the glass Composer frame (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Moved `chat-selected-model-rail` from the glass frame's child Column to a sibling above `chat-composer-frame`. Selected models now render outside the glass surface; model chip content, wrapping, accessibility labels and remove callbacks are unchanged.
- Added Widget assertions that the rail is not a descendant of the glass frame and its bottom edge is no lower than the frame's top edge.
- Implementation commit: `36c27e1df636ff72c402ec50e38f2cbaba295f8d`; final source-formatting commits: `faf0c00a97f2cff1c7a4f3479186e7a3da825ba1`, `6721395086fa83c1d8097c4c5c0d5f9d96f969ea`; test commit: `daada2552ee60017624eb692f5bf2c70617e02f5`.
- **Status: source and regression committed; local validation pending.** No PASS is claimed. Run from `desktop/`:
  - `dart format --output=none --set-exit-if-changed lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - `flutter test test/screens/agent_home_provider_selector_test.dart`
  - `flutter analyze lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - Launch `flutter run -d macos` and visually verify the chips sit above/outside the glass frame at wide and narrow window sizes, while remaining removable.

## 2026-11-18 — Remove Chat Composer task-selection guidance (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Removed the conditional guidance sentence `Select one model per task type to keep routing unambiguous.` from `desktop/lib/main.dart` beneath the black Chat prompt inset.
- Updated `desktop/test/screens/agent_home_provider_selector_test.dart` to assert `findsNothing` for that sentence. Selected-model chips, Add Model, explicit task-role state and dispatch are unchanged.
- Source commit: `3be3bdbfb6a770934bc2e801324c56e7ad54075c`; test commit: `b1c6ffaca66da7c1f23acf8bd6cbe5aaa553d363`.
- **Status: implementation committed; local validation pending.** No PASS is claimed. Run from `desktop/`:
  - `dart format --output=none --set-exit-if-changed lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - `flutter test test/screens/agent_home_provider_selector_test.dart`
  - `flutter analyze lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - Launch with `flutter run -d macos` for visual confirmation that the sentence is absent and Composer controls remain intact.

## 2026-11-18 — Enable semantics for selected Chat model chip accessibility regression (FAIL; test correction committed; local revalidation pending)

- Developer reran `flutter test test/screens/agent_home_provider_selector_test.dart` after pulling `881924494`. The previous ambiguous global text assertion was resolved; the next assertion failed because `find.bySemanticsLabel('Gemma 3 4B, Image understanding')` found no semantics nodes.
- Repository inspection confirmed `ChatModelChip` explicitly supplies that label through a `Semantics` widget. The Widget test had not enabled the semantics tree, so the finder had no semantics data to inspect. This is a test harness setup gap, not evidence that the production chip label is missing.
- Enabled semantics for the focused Widget test using `tester.ensureSemantics()` and registered `SemanticsHandle.dispose` with `addTearDown`. Retained the exact accessibility-label assertion so it continues to verify the production accessibility contract.
- Test-only commit: `a5cabfba572d2b56d35e7a00c965a78b8a6e4af0`.
- **Status: developer-reported test FAIL on `881924494`; semantics test-harness correction committed but not rerun locally.** Formatter, focused test and scoped analyzer remain pending. No PASS is claimed.
- Next local commands from `desktop/`: `dart format --output=none --set-exit-if-changed test/screens/agent_home_provider_selector_test.dart`; `flutter test test/screens/agent_home_provider_selector_test.dart`; `flutter analyze lib/main.dart lib/widgets/chat_model_selection.dart test/screens/agent_home_provider_selector_test.dart`.

## 2026-11-18 — Vision selected-model chip assertion follow-up (FAIL; test-only correction committed; local revalidation pending)

- Developer ran `flutter test test/screens/agent_home_provider_selector_test.dart` from `desktop/` after fast-forwarding `main` to `560eccc3e`. The run reached the selected-model rail and failed at line 391: `find.text('Image understanding')` expected one match but found three Text widgets.
- Repository inspection confirmed the assertion was too broad: the selected Vision chip exposes its specialty and task-role summary as separate presentation fields, and the phrase also occurs elsewhere in the rendered chat surface. The test should validate the keyed `ChatModelChip` contract rather than count a repeated display string.
- Replaced the global text-count assertion with direct inspection of `chat-model-chip-local-vision`, asserting `specialty.id == 'vision'` and `taskRoleSummary == 'Image understanding'`. Kept the accessible-label assertion for `Gemma 3 4B, Image understanding`. Production UI, Provider identity and routing are unchanged.
- Test-only commit: `54eb52a183d9a93c4826fad81326af583ae65b3d`.
- **Status: developer-reported focused test FAIL on the prior revision; correction is committed but has not been rerun locally.** Formatter, focused test and scoped analyzer evidence for the correction are pending. No PASS is claimed.
- Next local commands from `desktop/`: `dart format test/screens/agent_home_provider_selector_test.dart`; `flutter test test/screens/agent_home_provider_selector_test.dart`; `flutter analyze lib/main.dart lib/widgets/chat_model_selection.dart test/screens/agent_home_provider_selector_test.dart`.

## 2026-11-18 — Repair malformed Desktop Chat source (SOURCE REPAIRED; LOCAL VALIDATION PENDING)

- Developer-provided `flutter test` output showed `desktop/lib/main.dart` contained repeated UI class declarations and truncated/multiline `RegExp` expressions. Repository inspection confirmed the malformed expansion entered in commit `9ef8e06e39104cd6345408643183b54e53fe3a63` (+5,081/-66 lines in `main.dart`).
- Reconstructed `main.dart` from the last known-good parent snapshot `16ea79ffde0ab71b1952b4b8d0e5f49a92b1f5db`, then reapplied the intended model-label behavior as a bounded helper change. The restored file has 4,397 lines and exactly one declaration each for `_PendingImageAttachmentPreview`, `_ComposerToggle`, `StatusCard`, `AgentSidebar` and `TopBar`.
- GGUF model labels now prefer the configured `model_path` basename, strip file/quantization/instruction metadata and normalize tokens (e.g. `Gemma 3 4B`). Provider routing and model identity are unchanged.
- Local formatter, focused Widget test, analyzer and macOS visual QA have NOT been rerun after repair. No PASS is claimed. Run the documented local commands from `desktop/`.

## 2026-11-18 — Simplify selected Chat model chip labels (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- `desktop/lib/main.dart` now derives a friendly chip name from the configured GGUF main-model path when available, removes file/repository/package/projector/quantization details, and formats model families such as `gemma-3-4b` as `Gemma 3 4B`.
- `desktop/lib/widgets/chat_model_selection.dart` now exposes only the model name and assigned specialty in the chip's accessibility label; removed the redundant selected/available phrase and hover tooltip.
- Updated `agent_home_provider_selector_test.dart` with the supplied long Gemma Provider display-name shape and assertions for the concise model name, specialty and absence of technical metadata. Provider IDs, role assignments and routing are unchanged.
- Local validation has NOT been run. From `desktop/`, run `dart format lib/main.dart lib/widgets/chat_model_selection.dart test/screens/agent_home_provider_selector_test.dart`, then `flutter test test/screens/agent_home_provider_selector_test.dart`, then `flutter analyze lib/main.dart lib/widgets/chat_model_selection.dart test/screens/agent_home_provider_selector_test.dart`. No PASS is claimed.

## 2026-11-18 — Remove task-routing guidance from the glass Composer frame

- Removed the sentence “Text, image understanding and image creation use their assigned models.” from the Chat Composer glass frame. Selected-model chips, task-role labels, model assignment and routing behavior are unchanged; the no-selection guidance remains conditional on having no assigned model.
- Updated the Provider-selector Widget regression to assert that the removed guidance is not rendered while selected model chips remain visible.
- Local Flutter test, formatter, analyzer and macOS visual validation have not been run for this change; no PASS is claimed.

## 2026-11-18 — Chat specialty picker scroll target key regression (FAIL; source fix committed, rerun pending)

- Developer reran the four focused Flutter test files after pulling `81ab81d4e`. The previous multi-specialty assertion no longer failed; the test progressed to the subsequent Vision-selection step and failed at `agent_home_provider_selector_test.dart:362` because `find.byKey('chat-model-picker-list')` matched zero widgets when `tester.drag` attempted to scroll.
- Source inspection confirmed `_buildSpecialty` returned the active Provider-results `ListView` without the stable key that the existing Widget test uses as its scroll target. This is a missing testability/accessibility identifier on the intended scrollable, not a missing list or a production interaction regression. Added `ValueKey<String>('chat-model-picker-list')` to that Provider-results `ListView`; the image-inventory list remains separately rendered.
- Source fix commit: `8b254b28ad372e622e870238b5349b846c5143c3`. No selection/routing behavior changed.
- **Status: developer-reported run FAIL; source correction committed but not rerun.** No PASS is claimed. The preceding run no longer reported the earlier duplicate-model assertion; that does not establish a full pass.
- Next commands from `desktop/`: `dart format lib/widgets/chat_model_selection.dart test/screens/agent_home_provider_selector_test.dart`; rerun `flutter test test/models/chat_model_router_test.dart test/widgets/chat_image_generation_controls_test.dart test/screens/agent_home_provider_selector_test.dart test/unified_image_chat_controls_test.dart`; then run the scoped analyzer command recorded in the Add Model validation entry below.

## 2026-11-18 — Chat specialty multi-capability assertion follow-up (FAIL; test correction committed, rerun pending)

- Developer reran the four focused test files after pulling `1cd58edc6`. The earlier two failures no longer appeared in the supplied output; the run then failed at `agent_home_provider_selector_test.dart:337` because the test expected two visible copies of the same Provider name while the redesigned picker renders only the currently active specialty page.
- The production behavior is correct: one Provider declaring both `text-generation` and `code-generation` is eligible in both specialties, but only one specialty's candidate ListView is mounted at a time. Updated the regression to assert the model once in Text, navigate to Coding and assert it once there, verify the code-execution-only row remains non-selectable, then navigate back to Text before assigning its Text role.
- Test-only commit: `7c43932a7e50781dce7b1f8f6f7ad2e45860ae85`. No production code changed.
- **Status: developer-reported run FAIL; this test correction is committed but has not been rerun.** The prior reported image-generation test timeout did not recur in the latest supplied run, but this is not a complete PASS for that test file or the full command.
- Next commands from `desktop/`: `dart format test/screens/agent_home_provider_selector_test.dart`; rerun `flutter test test/models/chat_model_router_test.dart test/widgets/chat_image_generation_controls_test.dart test/screens/agent_home_provider_selector_test.dart test/unified_image_chat_controls_test.dart`; then run the scoped analyzer command in this log's prior Add Model follow-up entry.

## 2026-11-18 — Add Model image-selection local test run (FAIL; test-only corrections committed, rerun pending)

- Developer ran from `desktop/`: `flutter test test/models/chat_model_router_test.dart test/widgets/chat_image_generation_controls_test.dart test/screens/agent_home_provider_selector_test.dart test/unified_image_chat_controls_test.dart` after fast-forwarding to `58886ef37`.
- The run resolved dependencies and started the tests, then reported two Widget test failures:
  - `agent_home_provider_selector_test.dart:325`: `find.text('Text & conversation')` matched both the specialty label in the sidebar and the active specialty heading. The production UI intentionally renders both. Corrected the assertion to scope the finder to `chat-model-specialty-sidebar`.
  - `chat_image_generation_controls_test.dart:72`: `pumpAndSettle()` timed out while opening Add Model. Replaced unbounded settle calls in this test with bounded 500 ms pumps; the existing picker Widget tests already use bounded transition pumps.
- Test-only correction commits: `11c4d42c3bc6e14db917d7c36ffb6ff86d52701b` and `ee64cf639b52eca6135b28566cb84f65318f77df`.
- **Status: FAIL on the developer-reported revision; corrected test source is committed but has not yet been rerun.** No test PASS is claimed. Dart formatting and scoped analyzer have not yet been reported for these corrections.
- Next local commands from `desktop/`: `dart format test/screens/agent_home_provider_selector_test.dart test/widgets/chat_image_generation_controls_test.dart`; rerun the same four-file `flutter test` command above; then run `flutter analyze lib/main.dart lib/widgets/chat_model_selection.dart test/screens/agent_home_provider_selector_test.dart test/widgets/chat_image_generation_controls_test.dart`.

## 2026-11-18 — Image-generation selection moved into Add Model (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Chat → Add Model → Image generation & editing now lists the downloaded local image-generation inventory. Each row represents an exact model_id/repository/revision; selecting a row stores that exact model ID in the active conversation. Image-generation models are not conflated with the separate vision Provider role.
- Removed the Composer chat-image-model-selector Dropdown and the No image model hint. Also removed the unused legacy UnifiedImageChatControls model Dropdown; that widget now points to Add Model while retaining its separate image-task selector. Generate/Edit remains disabled until the selected ID is present in the downloaded inventory; saved-image reuse remains available.
- The dialog result now carries both the existing Text/Vision Provider assignments and the selected image-model ID. Added a Widget regression that selects a model through the Add Model specialty and then invokes Generate, plus a Composer regression asserting the dropdown is absent.
- Source commits: f6a8a689f5c2ba81e60de73d988661a2af0d2713, 8366fc3ebb10f64ba78c62b7c513665096fe3fe3, 2ed518a5b094f4d27bfa42541c2f1cf03c5d0831, 371a966781fd9b09bfec580960f0e3f75bee8164, 3dce345056aa8982a16e5990f9750200e24d2264. Test commits: 701e6c2e16d8615f300a618e70959b477430c9e7, 0b884306a5d511ef0b03de121b262fb3c10eae68, 0a87bdf7f8377bb12ca2b7a44bf69fbc111e6587, 1eb17c34df9b13f97a5b8faf5e4bc1fcb93e011f, 069f7a3fbd9ebcd08a3db020503a0a1f2bc00406.
- Validation commands (run from desktop/): `dart format lib/main.dart lib/widgets/chat_model_selection.dart test/widgets/chat_image_generation_controls_test.dart test/screens/agent_home_provider_selector_test.dart test/unified_image_chat_controls_test.dart`; `flutter test test/models/chat_model_router_test.dart test/widgets/chat_image_generation_controls_test.dart test/screens/agent_home_provider_selector_test.dart test/unified_image_chat_controls_test.dart`; `flutter analyze lib/main.dart lib/widgets/chat_model_selection.dart lib/widgets/unified_image_chat_controls.dart test/widgets/chat_image_generation_controls_test.dart test/screens/agent_home_provider_selector_test.dart test/unified_image_chat_controls_test.dart`.
- These commands have NOT been run in the developer's local Flutter environment. No test, formatter, analyzer, macOS build or visual-QA PASS is claimed. Manual QA must verify Add Model image selection, disabled Generate before selection, enabled Generate after selection, conversation-switch reset, and no dropdown/empty hint at wide and compact widths.

## 2026-11-18 — Chat operational controls moved into black composer surface (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Moved the complete action row below the prompt field into the same black inset surface. This includes attachment, web-search, Computer Use, Add Model, image-model/actions, Voice and Send/Cancel controls.
- Kept selected-model chips, role guidance and attachment/source previews outside the black inset in the surrounding glass frame. Existing callbacks and routing are unchanged.
- Added a compact-width Widget regression asserting every operational control is a descendant of the black composer surface and that the layout produces no Flutter exception. The assertion includes the image-model selector.
- Source commit: `e5440ed778f1e2eac9266548cdcd196ed72f1c02`; Widget regression commit: `b0831da1db2830b5ca806296e91996cc02a1747b`.
- Local Flutter test, Dart formatting, analyzer, macOS build and manual wide/narrow visual QA have not yet been run. No validation PASS is claimed.

## 2026-11-18 — GGUF text inference CLI flag correction (SOURCE + REGRESSION COMMITTED; LOCAL BACKEND VALIDATION PENDING)

- Developer reproduced the original Chat failure as `LLAMA_CPP_EXIT_1`. Runtime integrity/status checks passed, and the managed Gemma 3 4B Q4_0 model plus bundled `llama-cli` were present.
- Direct execution against the exact bundled executable and managed GGUF first exposed that the diagnostic `--no-conversation` option is unsupported by build `0.7.0-dev (b11669-620d2225c)`. The diagnostic command was corrected and the model then generated a real response. A second non-interactive run using `--single-turn`, closed stdin, `--no-display-prompt`, and `--simple-io` exited successfully with `LLAMA_EXIT=0`.
- Root cause in `backend/agent/inference/gguf_inference.py`: Backend still passed the unsupported `--no-conversation` flag, so the child process exited before loading/generating and the API surfaced `LLAMA_CPP_EXIT_1`.
- Replaced the unsupported flag with the build-verified `--single-turn` option and updated `backend/tests/test_gguf_inference.py` to assert the supported invocation contract.
- Evidence provenance: direct model execution and CLI help output supplied by the developer. Backend test suite, formatter/type checks and end-to-end Chat rerun are pending; no Backend test PASS is claimed.
- Scope: text-only GGUF `llama-cli` invocation. The separate `llama-server` Vision route, projector pairing, model files and Runtime trust checks are unchanged.

## 2026-11-18 — Specialty sidebar first local validation (FAIL; follow-up fixes committed, rerun pending)

- Developer-reported run after fast-forwarding to sidebar redesign revision `72ea61451`:
  - `flutter test test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart`: **FAIL** in `groups local GGUF model families by Text and Vision specialties`; the remaining tests in the combined invocation progressed, but the suite ended with one failure.
  - Flutter framework reported three `ListTile background color or ink splashes may be invisible` exceptions for local-provider candidate rows. The rows were placed inside a colored `DecoratedBox` without their own `Material` surface.
  - The same Widget test expected one `Text & conversation` label but found two: the specialty label in the sidebar and the active specialty heading in the results pane. This was an ambiguous finder, not evidence of duplicate specialty entries.
  - `dart format` formatted four targeted files; the subsequent `dart format --output=none --set-exit-if-changed` reported **0 changed**.
  - Scoped `flutter analyze` reported **3 info diagnostics, 0 warnings/errors shown**: two `curly_braces_in_flow_control_structures` in `provider_panel.dart` and one `unnecessary_underscores` in `chat_model_selection.dart`.
  - `flutter run -d macos` was started but interrupted with Ctrl+C; no visual QA evidence was produced.
- Follow-up fixes committed directly on `main`:
  - `0ba48d633a41e10ec0790dce5006a3746b56865c`: give each local Provider candidate ListTile its own transparent, clipped Material surface so ink effects paint above the card decoration.
  - `959d6373ee88a81d05ed20947e7743da678ab038`: scope specialty-label assertions to the sidebar subtree, distinguishing navigation labels from the active results heading.
  - `2519e7c9d4977ea5ba9133d05e8cee7c1582ad51`: replace the redundant `__` separator callback parameter with the Dart wildcard `_`.
- **Post-fix local validation is PENDING.** The reported two curly-brace infos are not marked resolved without a fresh analyzer run and matching source context. Re-run the focused tests, formatter check and scoped analyzer from the updated `main`; then capture macOS screenshots for visual QA. No PASS is claimed.

## 2026-11-18 — Provider specialty lazy-list test failure (FAIL; test correction committed, rerun pending)

- Developer-reported local command from `desktop/`: `flutter test test/screens/provider_panel_dynamic_test.dart` on pulled revision `d903b3d68`.
- Result: **FAIL** in `groups local GGUF model families by Text and Vision specialties`, at line 371. The Qwen Text row was found, but the Dolphin3 Text row was not mounted yet.
- Root cause: specialty rows are children of a `ListView`, whose off-screen children are lazily built. The test attempted an immediate key lookup for a lower row without scrolling it into the viewport. This failure does not establish that Dolphin3 is absent from Text capability data.
- The current Provider implementation also gates projector association by package path and model-family match; the Qwen projector does not match the Dolphin3 family. No production change was made.
- Test correction committed on `main`: `de1f5efa40dab29bc30e1d7cc316a917cf3473f5`. The test now scrolls the Text list to Dolphin3 before asserting it, and uses the Vision list's own scrollable for the Vision selection.
- **Validation after this correction: PENDING.** Re-run the focused test, then formatter and scoped analyzer. No PASS is claimed.

## 2026-11-18 — Provider specialty test assertion placement final source review

- A source review immediately after the first correction commit found that the Text assertion block had not actually landed before the tab switch. The attempted edit removed the inserted block while deleting the stale copy. This was caught by re-fetching the committed source before asking for another local run.
- Corrected the edit: both Text candidate assertions are now visibly before the Vision-tab tap, and the duplicate post-switch assertions are removed. Latest test commit: `fb92614cf10ab8d33cd81bd1acb111eb25e9c3ad`.
- No production code changed. **Validation remains PENDING** until the developer reruns `flutter test test/screens/provider_panel_dynamic_test.dart` from `desktop/`; formatter and scoped analyzer are also pending.

## 2026-11-18 — Provider specialty test assertion placement (FAIL; correction committed, rerun pending)

- Developer-reported local command from `desktop/`: `flutter test test/screens/provider_panel_dynamic_test.dart`.
- Result on pulled `main` revision `041fb508c`: **FAIL** in `groups local GGUF model families by Text and Vision specialties`, at line 385. The Vision tab had been activated, but the test still expected Text candidate keys to be mounted. `TabBarView` keeps the active specialty page's children in the widget tree; inactive Text rows are not valid post-switch assertions.
- Root cause: the preceding test-only edit moved the explanatory comment but did not move the two Text candidate assertions. This was an incomplete correction; the previous claim that those assertions had been moved was inaccurate.
- Corrected on `main` in `6d47c7d630b88aee15bf4a39d3b70b6d399189f5`: Text candidate assertions now execute before the Vision-tab tap; Vision candidate assertions remain after the switch. No production code changed.
- **Validation after this correction: PENDING.** Re-run the focused test, then formatter and scoped analyzer. Do not treat this test as passed until fresh local output confirms it.

## 2026-11-18 — Provider specialty Widget assertions aligned with active TabBarView page (TEST FIX COMMITTED; REVALIDATION PENDING)

- Developer-reported rerun after commit `ef1a51e`: the test successfully scrolled to and selected the Vision tab, but then failed because it expected the Text-specialty candidate rows to remain mounted while Vision was active.
- `TabBarView` exposes the active specialty page to the widget tree; the inactive Text page's rows are not simultaneously findable. Updated the test to assert Text candidates while Text is active, then switch to Vision and assert Vision-specific candidates there. Production code is unchanged.
- Test fix commit: `aadf08077d8f66c63a43f3b83cf9d543c8797abf`. Re-run `flutter test test/screens/provider_panel_dynamic_test.dart` locally; formatter and analyzer are also still pending. No PASS is claimed for this target yet.

## 2026-11-18 — Provider specialty-tab Widget test follow-up (TEST FIX COMMITTED; REVALIDATION PENDING)

- Developer-reported local run after pulling `main` revision `53a9d504f`: `provider_definition_service_test.dart` passed **19 tests** and `chat_model_router_test.dart` passed **6 tests**.
- `provider_panel_dynamic_test.dart` reached the specialty-grouping test but failed when tapping the horizontally off-screen `Image understanding` tab. The finder located the Text widget, but its center was outside the dialog content and the hit test landed on the modal barrier; the expected Vision page key was consequently absent. This is a test interaction/visibility failure, not evidence that Vision model filtering or Provider creation failed.
- Updated the Widget test to call `ensureVisible` on the Vision tab and settle the horizontal scroll before tapping. Test-only commit: `ef1a51eb6f4951b41940a3591c4fcf411c34597b`.
- **Revalidation pending:** rerun `flutter test test/screens/provider_panel_dynamic_test.dart` locally. The two passing test targets above remain valid developer-reported evidence for this run; no PASS is claimed for the Provider-panel target, formatter or analyzer.

## 2026-11-18 — Provider service syntax and Chat specialty overflow follow-up (SOURCE FIX COMMITTED; LOCAL REVALIDATION PENDING)

## 2026-11-18 — ProviderDefinitionService duplicate-tail parse regression (DEVELOPER-REPORTED FAIL; SOURCE FIX COMMITTED; REVALIDATION PENDING)

- Developer pulled `main` through `5674b57d5` and ran the three focused Flutter targets. `chat_model_router_test.dart` passed **6 tests**. `provider_definition_service_test.dart` and `provider_panel_dynamic_test.dart` both failed to compile because a second copy of ProviderDefinitionService methods remained after the class closing brace at line 449; Dart then reported invalid top-level `static` declarations and unresolved class members. These are one shared source parse failure, not independent UI failures.
- Removed the entire orphaned duplicate tail, preserving the complete first in-class implementation. Fix commit: b8cdb70d6d0aff9ba754c7cd6fd398adff8e17d3.
- **Revalidation pending.** The developer must rerun the two previously failing tests and the Chat router test, then run the scoped formatter/analyzer. The reported Chat PASS predates this source correction. No post-fix PASS is claimed.


- Developer-reported local Flutter output exposed a malformed duplicate fragment immediately after the closing brace of ProviderDefinitionService. The stray `), '');` plus duplicated family-key statements appeared after the class terminator, causing the parser to treat subsequent methods as top-level declarations and producing cascading `static`, undefined-member and duplicate-declaration errors.
- Removed only the orphaned trailing fragment; retained the valid in-class `isProjectorForModelFamily` implementation and the remainder of ProviderDefinitionService.
- The Chat specialty-tab Widget test independently reported a 7 px vertical RenderFlex overflow. Replaced the specialty page's non-scrollable Column with a ListView so rows and guidance can scroll within the bounded TabBarView viewport.
- Source commits on `main`: service `3bab4e5a565e298fbb9bc571907eb93a935816b9`; Chat specialty layout `dee768a7cb198bd872ee3d1539729cc81cc45676`.
- Evidence provenance: developer-supplied macOS Flutter output. The reported focused test run failed; the Dart compiler errors prevented the Provider service and Provider panel test targets from loading. The Chat router suite also failed on the 7 px overflow. These results are recorded as FAIL, not PASS.
- **Revalidation required locally** after pulling `main`: run the focused Provider service, Chat router and Provider panel tests; then targeted `dart format --output=none --set-exit-if-changed` and scoped `flutter analyze`. No post-fix validation has been run by the assistant; no PASS is claimed.

## 2026-11-18 — Cross-family GGUF projector association fix (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Root cause: Desktop treated Backend package_model_ids as proof of projector compatibility. Backend metadata currently represents package membership, so a package containing multiple GGUF model families could incorrectly attach one family's projector to every model in that package.
- Added ProviderDefinitionService.isProjectorForModelFamily and require a matching family key in addition to package association and package-path validation. Adjacent-file fallback is also family-gated. Unknown/non-matching family identifiers fail closed.
- Added Widget regression with Dolphin3 and Qwen3.8 main models in one package association; it asserts Qwen gets the Vision row and Dolphin3 does not.
- Commits: service fbfb55a3a0a83b562d4b33b1254192ee23447085; picker 97c0b4dedc18f7bb1b1bcfea33d7c7cb7ba0f016; regression 129285c6115c686b46e27542461005af636e8425.
- Validation has NOT been run locally. Run the focused Widget test, dart format --output=none --set-exit-if-changed on the changed Dart files, and scoped flutter analyze. No PASS is claimed.

## 2026-11-18 — Specialty-grouped local Provider picker (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Updated `desktop/lib/screens/provider_panel.dart` to reuse the Chat `ChatModelSpecialty` taxonomy for Settings → Providers → Add Local AI Providers. The dialog now has specialty sections, search, and model rows grouped by declared local capabilities.
- A GGUF main model and its associated projector are represented as one model-family candidate. The exact projector remains stored in `configuration.mmproj_path`; orphan projectors are not shown as standalone Provider choices. Multiple associated projectors are selected from the main model's row.
- Added/updated `desktop/test/screens/provider_panel_dynamic_test.dart` to cover the guidance, one-family Provider detail and capability-grouped Text/Vision registration.
- Source commits: `361091bfecd2c7e0505835cbe73e11c37ea00fdf` (specialty grouping) and `a99538ee6ebb3f05e1bb1434bd2c66f58c2f8e15` (specialty-aware search); test commits: `f78134dc8975d79f1ea419e6943e72c1f1fd570f` and `fe9b144cc2f27549a9e269bceebe02baa7c6903c` (both specialty rows asserted), plus `9b3d496c1e0c9a3e878c777ce69d01b7c8dbc75f` (orphan projector excluded).
- **Validation status: NOT RUN locally.** Run `flutter test test/screens/provider_panel_dynamic_test.dart` from `desktop/`, then targeted `dart format --output=none --set-exit-if-changed lib/screens/provider_panel.dart test/screens/provider_panel_dynamic_test.dart` and scoped `flutter analyze`. No PASS is claimed.

- Also updated `desktop/lib/screens/provider_panel.dart` to explain the projector/main-model pairing boundary in Add Local AI Providers, with a Widget regression in `desktop/test/screens/provider_panel_dynamic_test.dart`.
- Additional source commit: `604894fc4abf31607147844f09cce45f7fb6beb9`.
- Additional test commit: `f07314a26f8fe604c92735beb00fc02293721daa`.
## 2026-11-18 — Independent Chat Provider role guidance (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Updated `desktop/lib/widgets/chat_model_selection.dart` to explain directly in the Add models to Chat dialog that Text and Image understanding use independent Provider assignments and may use different model families. The note distinguishes this from the required compatibility between a GGUF Vision main model and its own `mmproj` sidecar.
- Added a Widget regression in `desktop/test/models/chat_model_router_test.dart` that asserts the guidance is rendered.
- Source commit: `9cfcf96c9a4e05d2337404a11a900437f0663d34`.
- Test commit: `51ad8fe0f85e0b6014a560d49211bdc5177e1e98`.
- Validation command to run locally from `desktop/`: `flutter test test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart test/services/provider_definition_service_test.dart test/models/gguf_artifact_policy_test.dart test/native_inference_service_test.dart`.
- **Status: SOURCE/TEST COMMITTED; LOCAL VALIDATION PENDING.** No Flutter test, analyzer, formatter, real-model inference or visual-QA PASS is claimed.

## 2026-11-18 — GGUF Vision Backend focused regression validation PASS

- Developer-reported local command, run from `backend/` after `git pull --ff-only origin main` advanced the checkout from `0b8b48dc2` to `aff3945b3`:
  `python -m pytest tests/test_gguf_vision_inference.py tests/test_native_inference_api.py::NativeInferenceGGUFVisionApiTests -q`.
- Exact terminal result: **15 passed, 1 warning in 0.29s**. Both the GGUF Vision inference tests and the `NativeInferenceGGUFVisionApiTests` class passed.
- The sole warning is AnyIO's `PytestRemovedIn10Warning`: its plugin imports the deprecated pytest `CallSpec2` alias. It did not fail the run.
- Evidence provenance: developer-supplied local macOS terminal output. The assistant did not execute pytest.
- **Status: PASS for these two focused Backend test targets on the pulled `main` revision `aff3945b3`.** Together with the separately recorded 103-test focused Flutter PASS, this closes the reported focused Desktop/Backend regression suites. It does not establish the full Backend/Desktop suites, analyzer/formatter cleanliness, real local GGUF model/image inference, packaged runtime verification, or macOS visual QA.

## 2026-11-18 — GGUF text/Vision request compile regression revalidation PASS

- Developer-reported local command, run from `desktop/` after `git pull --ff-only origin main` updated the checkout from `9e99cf81f` to `0b8b48dc2`:
  `flutter test test/screens/provider_panel_dynamic_test.dart test/services/provider_definition_service_test.dart test/models/gguf_artifact_policy_test.dart test/native_inference_service_test.dart test/models/chat_model_router_test.dart`.
- Exact terminal result: **`00:02 +103: All tests passed!`**. The prior `Undefined name 'mmprojPath'` compilation failure did not recur; the complete requested focused suite loaded and passed.
- Evidence provenance: developer-supplied local macOS terminal output. The assistant did not execute Flutter tests.
- **Status: PASS for these five focused Flutter test targets on the pulled `main` revision `0b8b48dc2`.** This does not establish `flutter analyze`, formatting, the full Desktop suite, Backend revalidation, real GGUF image inference, or macOS visual QA.

## 2026-11-18 — GGUF projector payload compile-scope correction (SOURCE FIX COMMITTED; LOCAL REVALIDATION PENDING)

- User-reported local command from `desktop/`: `flutter test test/screens/provider_panel_dynamic_test.dart test/services/provider_definition_service_test.dart test/models/gguf_artifact_policy_test.dart test/native_inference_service_test.dart test/models/chat_model_router_test.dart`.
- Result on `main` revision `9e99cf81ff7b5240f34ce15391f6b7722d398124`: **FAIL during Dart compilation**. `generateWithLocalGGUF` (text-only method) referenced `mmprojPath`, which is not a parameter or local variable in that method. No test PASS can be inferred from this run.
- Corrected the request construction by removing `mmproj_path` from text-only GGUF generation. The field remains in `generateWithLocalGGUFVision`, where `mmprojPath` is an explicit optional parameter. Existing focused test `routes an attached image to the local GGUF vision endpoint` asserts that the exact selected projector path is present in the Vision request body.
- Fix commit: `20c6b88149e432bffb20d0908f2c574a9ee729e1`.
- **Validation after correction: PENDING.** Re-run the same focused Flutter command from `desktop/`; run the Backend command recorded in the preceding independent Vision Provider entry from `backend/`. Real model/image inference and macOS visual QA remain separate acceptance gates.

## 2026-11-18 — Independent Vision Provider and explicit multi-projector selection (SOURCE + REGRESSION TESTS COMMITTED; LOCAL REVALIDATION PENDING)

- User-reported validation on the preceding `main` revision `8dde5992e65063e256f426f17dbe6e4bffbb16c9`: the focused Desktop command `flutter test test/screens/provider_panel_dynamic_test.dart test/services/provider_definition_service_test.dart test/models/gguf_artifact_policy_test.dart` completed with `All tests passed!` (`+26`), and `python -m pytest tests/test_gguf_vision_inference.py -q` reported **9 passed, 1 AnyIO pytest deprecation warning**. These results predate this follow-up and are not evidence for the changes below.
- The follow-up removes the single-projector restriction for explicit selection: multiple projector files in a package are independently selectable when the inventory identifies one or more main GGUF candidates. A single candidate is paired directly; multiple candidates open an explicit compatible-main-model chooser. Each selected pair creates a distinct Provider identity, and the exact configured `mmproj_path` is preserved during Provider listing.
- Chat dispatch now carries the `mmproj_path` from the Provider assigned to the independent `vision` role through Desktop to Backend. Backend validates the exact projector within that main model package; legacy callers without an explicit path retain unique-projector discovery. The `text` role remains independent and may use another Provider/model.
- Added Desktop Provider service, multi-projector/multi-main picker and inference-service regressions plus Backend explicit-selection and package-containment regressions.
- **Validation status: NOT RUN locally after this follow-up.** Re-run `flutter test test/screens/provider_panel_dynamic_test.dart test/services/provider_definition_service_test.dart test/models/gguf_artifact_policy_test.dart test/native_inference_service_test.dart test/models/chat_model_router_test.dart` from `desktop/`, and `python -m pytest tests/test_gguf_vision_inference.py tests/test_native_inference_api.py::NativeInferenceGGUFVisionApiTests -q` from `backend/`. Real model/image inference and macOS visual QA remain separate acceptance gates.

## 2026-11-18 — Provider picker scroll regression follow-up (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

- Developer-reported command: `flutter test test/screens/provider_panel_dynamic_test.dart test/models/gguf_artifact_policy_test.dart` (run from `desktop/`). Result: **FAIL**; the new Widget test could not find the unpaired `mmproj-unpaired.gguf` row before selection. The run did not establish a failure in paired Provider creation because the assertion stopped the test first.
- Source inspection confirmed the dialog split choices across several independently constrained `Flexible`/`ListView` children. The picker now uses one vertically scrollable list for Ollama models, projectors, downloaded GGUF models and manual file selection; the Widget regression explicitly scrolls to off-screen projector rows before asserting/selecting them.
- Fix commits: `37faa877ef110d894ffe9afe6efc9b724e2e0ea6` (single scrollable picker), `35aefe048bc58703f674f42146e6661f8e67c276` (off-screen Widget assertions).
- **Validation status: FIX COMMITTED; focused Flutter suite must be rerun locally. No PASS is claimed.**

## 2026-11-18 — Managed mmproj selection in Add Local AI Providers (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- `desktop/lib/screens/provider_panel.dart` now reads the complete managed GGUF inventory and displays all discovered projector artifacts in a dedicated **Vision projectors** section. A row is enabled only if `ProviderDefinitionService.findAdjacentProjectorPath` resolves that exact projector for exactly one runnable main GGUF. Selecting it creates the main GGUF Provider with separate `configuration.mmproj_path`; unpaired and ambiguous projectors remain visible but disabled. No projector becomes a standalone runnable Provider.
- Added `desktop/test/screens/provider_panel_dynamic_test.dart` coverage for a uniquely paired projector, an unpaired projector, and the resulting Provider payload/capabilities. The inventory loader is injectable for deterministic Widget tests.
- Source/test commits: `50d650844653a233e9db8b1e554b28c1bf1e09a6`, `8557fe5e0f0f2b872fd381a3d845fa22e1438afc`, `bed6889bdab28471869501af1b3aa9507a4c425d`, `75d8e386cb9bec4f837cb2a05112349f55a47baa`, `3f90d6b85f5cd60776fa2645f3958d7fc87f410a`, `842ecef1db032d4ccf9cde889b98926b1a634da0`, `38f10b92592fb16eb5d129b0eb5410e056a7ef5e`, `56b557e0bf2e2d8b7e0667b52d1a89718704426c`, `b877e29baacf7257ffc00af184d9ae6fbba2d325`, `2934f1f93121d6c38775f4f91ee1aefd9e0cd0f5`.
- **Validation status: NOT RUN locally after this implementation.** Run the focused Provider panel Widget test, then scoped analyzer/formatter and visual QA. No PASS is claimed.

## 2026-11-18 — Managed GGUF projector inventory focused validation PASS

- Developer pulled `main` from `004480152` to `38dd17893` using `git pull --ff-only origin main`.
- Command, run from `backend/`: `python -m pytest tests/test_native_inference_api.py::ManagedGGUFModelInventoryTests -q`.
- Exact result: **3 passed, 1 warning in 0.21s**. All tests in `ManagedGGUFModelInventoryTests` passed, including recursive projector discovery, separation from runnable models, package association and symlink exclusion coverage.
- The sole warning is the installed AnyIO pytest plugin's `PytestRemovedIn10Warning` for the deprecated `CallSpec2` alias; it did not fail the run.
- Evidence provenance: developer-supplied local terminal output. The assistant did not execute the test command.
- **Status: PASS for this focused Backend inventory test class only.** This does not establish a full Backend suite pass, Desktop/Flutter validation, analyzer/formatter cleanliness, or macOS UI visual QA.
- Test portability correction: `f18f1c43bbe0d8ed3b141cd1c631423afbd17f0b`. Documentation/evidence update: `docs/history/VALIDATION_LOG.md` and related project context commits on `main`.

## 2026-11-18 — Projector inventory test path portability correction

- Developer-reported local command: `python -m pytest tests/test_native_inference_api.py::ManagedGGUFModelInventoryTests -q`.
- Result: **2 passed, 1 failed**. The failing assertion constructed a path relative to the unresolved temporary model-root path. On macOS, the temporary directory resolves through `/private/var/...`, while the unresolved root remained under `/var/...`, causing `Path.relative_to()` to raise `ValueError`.
- Corrected the test to resolve both the returned artifact path and model root before computing the relative path. Test-only commit: `f18f1c43bbe0d8ed3b141cd1c631423afbd17f0b`.
- The AnyIO `PytestRemovedIn10Warning` is a dependency deprecation warning and was not the failure cause.
- **Revalidation pending:** the developer must rerun the same focused class after pulling the correction. No PASS is claimed for the corrected test or inventory batch.

## 2026-11-17 — Downloaded mmproj visibility batch (LOCAL VALIDATION PENDING)


## 2026-11-17 — Discover all managed mmproj sidecars

- Backend projector inventory now scans the managed model directory recursively instead of relying on completed package manifests. Loose root-level files, nested files, and projectors in incomplete/unmanifested package folders are included when their regular `.gguf` filename identifies `mmproj`/`projector`.
- Completed manifests provide optional parent-model associations only. Projectors remain separate, non-runnable inventory items; symlinks and paths outside the managed root remain excluded.
- Added regression coverage for root-level, nested, unmanifested/incomplete and non-delimited `mmproj` filenames. Local backend test execution is pending; no PASS is claimed.

- Scope: managed GGUF package inventory, NativeInferenceService inventory parsing, and Local AI Setup → Downloaded Models presentation.
- Backend now returns verified package projector artifacts separately from runnable models, with package model associations. Desktop renders projector-only cards and blocks the Add to chat action for them.
- Regression source updated: `backend/tests/test_native_inference_api.py` verifies a completed package exposes its main GGUF in `models` and its `mmproj` in `projectors`; `desktop/test/native_inference_service_test.dart` verifies the separate inventory contract.
- Source/test commits: Backend inventory `8ff1e08b9d7a34cfb586b251079541941e57b237`, Backend regression `0bb82fc6d22988b9f1b9315e2e8b3d5fef124047` and naming cleanup `8e0e9aa76772329fb9b6225854d65d09d2c4cded`; Desktop service `76499420ae1c05e7d66472f4899e6de68e5f0c19`, service regression `c64b6f51f4e7daa56acf32cc51bf135379f9d5d3`, UI `eaf72ba04ca7cd58a5782239994263445074d498`, UI review fixes `775690366662a60cf79bff38de82f0cdbf79fc76` and `358d77d9e03d332e3299dd92a61305f9528f1246`; legacy runnable-inventory compatibility regression `edc0e47700947d001008596aa6140e2e20a1fe1f`.
- **Validation status: NOT RUN locally after these changes.** Run the focused Backend API test class, the focused Desktop service test, targeted Dart formatting and analyzer. macOS visual QA is also required to confirm the Downloaded Models card layout.
- No PASS is claimed. Projectors remain auxiliary artifacts and are not standalone runnable models or Chat Providers.

## 2026-11-17 — Picker test compile correction

## 2026-11-17 — Picker test compile correction

- The third developer-run focused suite did not reach the model-picker assertions: compilation failed because the test declared `pickerList` twice in the same test scope (lines 337 and 367).
- Removed the second declaration and reused the existing finder. Test-only commit: `7fc62797aea67b29910312860a2935757afe5092`.
- **Revalidation pending:** rerun the focused suite after pulling this commit. The third run is a compile failure, not a test assertion result; no passing status is claimed.

## 2026-11-17 — Picker test follow-up: off-screen speech specialties

## 2026-11-17 — Picker test follow-up: off-screen speech specialties

- Developer reran the focused eight-file suite after the first picker-test correction. The suite again reported **43 passing tests and 1 failing test**, now at the later assertion for `Speech to text` in the same model-picker Widget test. The second dialog used a fixed-distance drag, which did not reliably bring the lazy-list speech section into the widget tree.
- Replaced the fixed drag with `WidgetTester.scrollUntilVisible` for the Speech to text, Text to speech and Speech Model entries. Test-only commit: `e6aef3be82b0367be388dc83bc7f9324a2dfc9d2`.
- **Revalidation pending:** rerun the focused suite locally. The prior 43/1 result is not a pass for this new correction.

## 2026-11-17 — Task-role picker Widget test failure and test-fixture correction

## 2026-11-17 — Task-role picker Widget test failure and test-fixture correction

- Developer ran the requested focused suite locally after pulling `c43303c7`: **43 tests passed and 1 failed**. The only failure was `chat model picker groups capabilities and adds removable specialty chips` in `desktop/test/screens/agent_home_provider_selector_test.dart`, at the call to `ensureVisible` for the Vision option.
- Source review confirmed the dialog uses a lazy `ListView`; the Vision section was below the initial viewport and had not been built, so the finder returned no element. This was a test synchronization/scrolling defect, not evidence of a production routing failure.
- Corrected the test to scroll the keyed picker list before finding and ensuring visibility of the Vision option. Test-only commit: `7eb2a085f9808f8822b5b5b112fa0ab9f9e0cd25`.
- **Revalidation pending:** rerun the same focused suite locally. No PASS is claimed for the corrected test or suite until that rerun completes.

## 2026-11-17 — Task-role routing final source review follow-ups (LOCAL VALIDATION STILL PENDING)

- Final source review follow-ups on `main`: task-role assignments are pruned against current executable capability/projector state on Provider refresh; conversation switches clear task-role assignments, selected image-generation model and unsaved source image; the unique selected Provider ID set is derived from the task-role map; Composer chips show their assigned role labels; the image-generation action is disabled unless the exact selected model remains in the downloaded inventory.
- Latest Desktop implementation commit: `0026412658cd661ad03e717ec8bf041753076f80` (`main.dart`); latest selection/router widget commit: `46a9a8146c1876a3d02aba056ae7d7322964de83`. Latest task-router regression test: `1e31a7a55fdcce3bfac59e37fbba456a63c907c7`; latest image-generation Composer test: `a26b5d0db20f2db372a508e2df78a12ccdac5cb1`; latest Provider-selector test: `fcbcee160f68333bdf298d5e1136f5e8a8e35b36`. latest Provider-selector test: `fcbcee160f68333bdf298d5e1136f5e8a8e35b36`. The Coding section remains unavailable as a separate task role; image creation uses the exact local image-model selector.
- **Validation status remains NOT RUN locally after this implementation.** Do not infer a PASS from source review or earlier 28/28 tests; the earlier result predates this task-role/image-generation integration.
## 2026-11-17 — ADR-085 task-role routing and in-Composer image generation (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the single-active-Provider requirement with a per-conversation task-role map. Ordinary text dispatch resolves only the explicit `text` role; image attachments resolve only the explicit local `vision` role. Vision GGUF candidates fail closed without a non-empty separate `mmproj_path`. One Provider may be assigned to both roles; each role has one exact target and no fan-out occurs.
- The existing downloaded local image-generation model inventory is now exposed in the ordinary Chat Composer. The exact selected image model drives the existing Generate/Edit path; saved-image reuse, source clearing and progress status are wired to the same surface. Image generation remains separate from text Provider dispatch and uses its existing local inference/asset lifecycle.
- Added `desktop/test/models/chat_model_router_test.dart` for role routing and projector gating, and `desktop/test/widgets/chat_image_generation_controls_test.dart` for Composer control wiring. Updated the Provider selector, vision Provider and cancellation widget tests for the task-role API.
- Source commits: `befad67f34cc45578e5bf46aab70c862b2a6df14`, `7ab4355f6c3474bd15de49e974d7e89900b24050`, `5fb3466210d1b3a9e02147110d5435fc7cdab815`, `cf67a4838a1231ab4e42f22895d9839f3fa8f4ee`, `ab922cbaa7d20c378753624be4b1ecd6f112cfbc`. Test commits: `86017d28b15c4d1d57bfb104a2cb09e194105db6`, `8bed5b9218536a1d60346e4f92e5a737000fab05`, `a9f2738a34ee3759cb88902aea5f2bd894f521d5`, `481abf387ec8fbcfda4b32dcb37c1b2410ba1f56`, `04beb0e28bd4c8b44dc28b01f1d8259570af1cc0`.
- Updated ADR-085, `CHAT_MODEL_SELECTION_CONTRACT.md` and `UNIFIED_CHAT_MODEL_SELECTION.md`. **Validation status: NOT RUN locally after these changes.** Run the focused routing, Composer, vision and cancellation tests, then the broader focused suite and scoped analyzer. No PASS is claimed.
- The earlier formatter dry-run identified `desktop/lib/screens/provider_panel.dart` and `desktop/test/screens/provider_panel_dynamic_test.dart` as needing formatting. This execution environment has no Dart/Flutter SDK, so the formatter could not be run here; no formatting PASS is claimed. Keep this separate from local validation and do not overwrite unrelated local files.



## 2026-11-17 — Provider panel scoped analyzer and formatter feedback (LOCAL REVALIDATION; CLEANUP PENDING)

- Developer pulled `main` through `fc8bef2d4fdafa125dc617592e5b3bb59b2fcedf` and ran the scoped Desktop analyzer across `lib/main.dart`, `lib/models/chat_attachment_policy.dart`, `lib/services/provider_definition_service.dart`, `lib/widgets/chat_model_selection.dart` and `lib/screens/provider_panel.dart`.
- Reported result: **22 diagnostics total: 4 warnings and 18 infos**. The supplied output contains no `error` diagnostics. Warnings are unused declarations in `lib/main.dart` (`_imageProgressLabel`, `_chooseSavedChatImage`, `_clearSelectedChatImage`, `_sendImageGenerationPrompt`); informational lints include `prefer_final_fields`, null-aware collection/operator suggestions and brace/string-style suggestions.
- Developer ran `dart format --output=none --set-exit-if-changed` for `lib/screens/provider_panel.dart` and `test/screens/provider_panel_dynamic_test.dart`. Reported result: **2 files would change**. Because `--output=none` was used, neither file was modified.
- **Status: analyzer is not clean; formatter gate is not passed.** No additional Flutter tests were reported in this update. The 28/28 focused regression result recorded above remains the latest test evidence and is not invalidated by this analyzer/format feedback.
- Next action: review and apply only justified source/test formatting and analyzer cleanups on `main`, then rerun the scoped analyzer, formatter gate and focused regression tests locally. No unrelated local files are to be touched.
## 2026-11-17 — Provider panel GGUF sidecar Widget fixture hang follow-up (TEST FIX COMMITTED; LOCAL REVALIDATION PENDING)

- Developer reran `flutter test --concurrency=1 -r expanded test/screens/provider_panel_dynamic_test.dart`. The first two tests completed; the GGUF main-model/mmproj Widget test started but did not complete before the developer interrupted the process with Ctrl-C at approximately 20 seconds.
- The shutdown then emitted `Bad state: Cannot close sink while adding stream` and `Bad state: Cannot add event while adding stream`. Because the process was manually interrupted, these shutdown errors are not evidence of an assertion failure or proof of a Flutter Test transport defect.
- Source review found asynchronous temporary-directory creation and file writes inside `testWidgets`, which runs in a FakeAsync zone. The fixture now uses synchronous temporary-file setup/cleanup, and this test uses bounded frame pumps rather than global `pumpAndSettle()`.
- Test-only fix commit: `26752f79ea58dce86fa97a478d385f0975125801`. No Production behavior was changed. The suspected stall cause remains unconfirmed until local rerun.
- **Validation status: NOT RUN after the correction.** Re-run the isolated test first, then the four-file focused suite. Do not record PASS until fresh local output is supplied.

  ```bash
  flutter test --concurrency=1 -r expanded test/screens/provider_panel_dynamic_test.dart
  flutter test \
    test/models/chat_attachment_policy_test.dart \
    test/services/provider_definition_service_test.dart \
    test/screens/provider_panel_dynamic_test.dart \
    test/screens/agent_home_vision_provider_test.dart
  ```

## 2026-11-17 — Chat vision local test feedback corrections (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

- Developer-reported focused Flutter run exposed two test expectation issues after pulling `e43eb8dd3d02b97ba87fc7b5b5d74786c4fcad5a`:
  - The text-only GGUF registration test used a fixed model directory that may contain a real adjacent `mmproj`; it now creates an isolated temporary directory so it deterministically verifies the no-projector case.
  - The post-selection Vision specialty label appears both in picker context and the selected chip; the assertion now scopes the expected label to the selected-model rail.
- Test-only fixes: `20d7d49305dde57e2b6fa221d71c81a9353cd157` and `be77a7768aeddbb540fca063296903d489f764e1`.
- No production behavior was changed in response to these test failures. The local focused suite has **not** yet been rerun after these corrections; no PASS is claimed.
- Re-run the four focused Flutter test files listed below from `desktop/`, then the scoped analyzer. Preserve all pre-existing runtime data, `data/` and Xcode scheme modifications.

## 2026-11-17 — Chat vision sidecar and Composer layout batch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop source now discovers one unambiguous non-empty regular adjacent GGUF projector, using the same candidate inventory boundary as Backend separately from the main model, stores it as `configuration.mmproj_path`, and enriches local GGUF Provider capabilities with `vision`/`image-input`. Missing or ambiguous sidecars do not enable the GGUF vision attachment path.
- Latest source/test commit at this review point: `b1ec31287e595784da947760a88bdea1be81f7d7` (main branch).
- Provider management and the `+ Add Model` picker display the projector separately; it remains excluded as a standalone model. The Local Image Mode toggle was removed from the Chat Composer; vision image attachments use the selected Provider automatically.
- Selected-model chips now sit below the dark prompt field, as a sibling surface inside the outer glass Composer frame.
- Added regression source for provider registration/list enrichment, ambiguous-sidecar pruning, Provider detail display, picker vision admission/sidecar label, fail-closed GGUF image attachment gating, removed Composer toggle and chip layout. The pre-existing `agent_home_provider_selector_test.dart` was restored unchanged on `main` so the developer's local formatter-only modification to that file remains isolated; the new vision/layout Widget coverage lives in `agent_home_vision_provider_test.dart`.
- **Validation status: NOT RUN by assistant.** Run the focused Flutter tests and analyzer below from `desktop/`; then run the full suite as needed. No formatter, test, analyzer, real-model or macOS visual PASS is claimed.

  ```bash
  flutter test \
    test/models/chat_attachment_policy_test.dart \
    test/services/provider_definition_service_test.dart \
    test/screens/provider_panel_dynamic_test.dart \
    test/screens/agent_home_vision_provider_test.dart
  flutter analyze --no-pub \
    lib/main.dart lib/models/chat_attachment_policy.dart \
    lib/services/provider_definition_service.dart \
    lib/widgets/chat_model_selection.dart lib/screens/provider_panel.dart
  ```

- After software validation, macOS visual QA must confirm the selected-model rail is outside the dark prompt field, inside the glass frame; Provider and Add Model screens must show main GGUF and projector as separate artifacts. A real GGUF image turn still requires verified `llama-server` and successful model/runtime evidence.

## 2026-11-17 — ADR-085 Chat picker and related Desktop regression suite passed (DEVELOPER-REPORTED)

- Developer pulled `main` from `2377d0665` to `5199c2b7f` with `git pull --ff-only origin main`.
- From `desktop/`, developer ran the seven-file focused regression suite:
  `flutter test test/screens/agent_home_provider_selector_test.dart test/screens/provider_panel_dynamic_test.dart test/services/provider_definition_service_test.dart test/chat_image_asset_service_test.dart test/chat_image_task_policy_test.dart test/unified_image_chat_controls_test.dart test/widgets/conversation_timeline_test.dart`.
- Exact result: **59 tests passed; no failures** (`00:02 +59: All tests passed!`).
- Developer then ran scoped analysis on `lib/main.dart`, `lib/widgets/chat_model_selection.dart` and `test/screens/agent_home_provider_selector_test.dart`: **15 info diagnostics; 0 warnings; 0 errors**. Findings are informational style lints, including existing style findings in `main.dart`; this is not a warning-free/clean analyzer result.
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute local Flutter or Dart commands.
- **Status:** seven-file focused Desktop regression gate **PASS (developer-reported)**; scoped analyzer completed with 15 infos and no warnings/errors. Full Desktop suite, full analyzer, macOS visual QA and runtime/device acceptance are not established by this run.

## 2026-11-17 — ADR-085 Chat model picker focused Widget test passed (DEVELOPER-REPORTED)

- Developer pulled `main` from `5536772c5` to `2377d0665` using `git pull --ff-only origin main`.
- Developer ran `dart format test/screens/agent_home_provider_selector_test.dart`; terminal output confirms the test file was formatted (1 file changed).
- Developer then ran `flutter test test/screens/agent_home_provider_selector_test.dart` from `desktop/`: **10 tests passed; 0 failures** (`+10: All tests passed!`).
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute local Flutter or Dart commands.
- This confirms the focused picker Widget test, including the assertion that a Provider declaring both text-generation and code-generation appears in both specialty groups. It does not establish the broader focused regression suite, analyzer status, full Desktop suite or macOS visual QA.
- **Status:** focused ADR-085 picker test **PASS (developer-reported)**. Next: run the broader focused regression command covering picker, Provider panel/definition service, image-chat policies/assets/controls and conversation timeline; then provide a fresh scoped analyzer result. macOS visual QA remains pending.

## 2026-11-17 — ADR-085 multi-specialty picker assertion correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

- Developer reran the focused Widget test after the pump synchronization fix. The timeout was resolved; the test then exposed an incorrect expectation that a Provider declaring both text and code-generation capabilities appears only once in the picker. The actual UI correctly lists it in both specialty groups.
- Updated the test to expect two matching model labels and documented why the duplicate is intentional. Source/test commit: `16db089089432ed512adc3e3f6f77759c8f24683`.
- The focused test, formatter and analyzer have not yet been rerun after this correction. No PASS is claimed.

## 2026-11-17 — ADR-085 picker test pump synchronization correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

- Developer-reported focused suite reached the new Chat picker Widget test and failed at its first `pumpAndSettle()` with a timeout. The supplied run reports 55 completed tests before the failure; this is a failed suite, not a pass.
- Developer-reported scoped analyzer result: 16 info diagnostics, 0 warnings and 0 errors.
- Updated the picker Widget test to use bounded 500 ms frame pumps for dialog open/close and list-scroll transitions instead of waiting for global animation quiescence. This avoids coupling the test to unrelated continuously scheduled animations in the surrounding Chat screen.
- Test correction commit: `e81ae923ef2e00911bac0f63f49c88a2a4fc51f4`.
- The correction has not yet been run locally. Rerun the focused picker test and the complete focused regression command; formatter/analyzer recheck and macOS visual QA remain pending. No PASS is claimed.

## 2026-11-17 — ADR-085 Composer guidance and chip accessibility (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added explicit guidance when models are added but none is active, active-state tooltip/semantics on specialty chips, and corrected Composer copy to avoid implying cloud execution.
- Added a Widget assertion for the add → activate guidance transition.
- Latest source/test commit: `a09a535bd17c5ed3f4fd6d240e28ed4d2af389d1`.
- Local formatting, focused Flutter tests, analyzer and macOS visual QA remain pending. No PASS is claimed.

## 2026-11-17 — ADR-085 capability boundary review (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Follow-up source review tightened coding admission: `code-generation` may use the ordinary text Chat route; `code-execution` alone remains visible but disabled and cannot imply an execution adapter. Vision selection also requires a text-chat path and remains subject to the existing attachment policy.
- Added regression coverage for a code-execution-only Provider being unavailable in ordinary Chat.
- Latest source/test commit: `501ff6f236a7083894ead827ec8c7dedaa202f98`. Full feature branch head before this validation-log sync: this commit.
- Local formatter, focused Widget tests, analyzer and macOS visual QA remain pending. No PASS is claimed.

## 2026-11-17 — ADR-085 specialty-based Chat model picker (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a searchable specialty picker and multi-model selection rail in the ordinary Chat Composer. Selected Provider IDs are conversation-scoped; the user explicitly activates one chip for the next message. Provider refresh prunes disabled/missing IDs and conversation switches clear selection.
- Specialty grouping uses canonical capability IDs. Text/coding and vision are selectable only where the current Chat path can attempt the request; image generation stays on its existing exact local image-mode path. Speech, audio, video, file/research and embeddings specialties are visible but unavailable until typed Chat adapters exist.
- Computer Use, attachment policy, request cancellation and Backend routing were not changed. No multi-provider fan-out or new inference capability is claimed.
- Added focused Widget coverage for specialty grouping, adding, activating, unavailable modalities and removing a selected model.
- **Local validation pending.** From `desktop/`, run:
  ```bash
  dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/chat_model_selection.dart test/screens/agent_home_provider_selector_test.dart
  flutter test test/screens/agent_home_provider_selector_test.dart
  flutter analyze --no-pub lib/main.dart lib/widgets/chat_model_selection.dart
  ```
- After focused tests, run the relevant existing attachment/image-chat/provider panel regression tests. Real macOS visual QA is also required; no local command has been run by the assistant.
## 2026-11-17 — Downloaded GGUF to Chat Provider registration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Source changes replace the inert Downloaded Models **Select** control with **Add to chat**, which registers the exact managed GGUF path as an enabled local Provider definition. The UI prevents duplicate taps, reflects successful/already-present registration and reports errors.
- `ProviderDefinitionService.createLocalGguf` centralizes the registration contract and is reused by Settings → Providers. It preserves the exact absolute path, stable local Provider ID, existing GGUF generation endpoint, request body and chat/text-generation capabilities; it rejects relative paths and auxiliary projector sidecars.
- Added service tests covering the exact registration payload and rejection of projector/relative paths. No local tests or analyzer commands were run by the assistant; no PASS is claimed.
- Developer validation from `desktop/`:
  - `dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/provider_panel.dart lib/services/provider_definition_service.dart test/services/provider_definition_service_test.dart`
  - `flutter test test/services/provider_definition_service_test.dart test/screens/provider_panel_dynamic_test.dart`
  - `flutter analyze --no-pub lib/screens/native_inference_screen.dart lib/screens/provider_panel.dart lib/services/provider_definition_service.dart`
- This action only registers a Provider; it does not load or run the model. Runtime verification, available-memory checks and real generation remain separate gates.

## 2026-11-17 — Developer-confirmed targeted image-chat formatter gate passed

- Developer pulled `main` successfully from `2b9ca1fd5` to `25cf70c74` using `git pull --ff-only origin main`.
- From `desktop/`, developer ran `dart format --output=none --set-exit-if-changed` against the 11 scoped image-chat/model/service/widget/test Dart paths listed in the preceding formatter scope review.
- Exact result: **Formatted 11 files (0 changed)**. The targeted formatter gate is now **PASS** on the pulled revision.
- Evidence provenance: terminal output supplied by the developer; no local command was run by the assistant.
- This does not close the separate repository-wide formatter gate: the earlier `lib test` dry-run reported 101/118 files would change, and no broad formatting was applied.
- Next scoped follow-up is review of the remaining analyzer informational diagnostics; request a fresh full `flutter analyze --no-pub` output before selecting any feature-specific correctness/deprecation fixes. Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and complete device/end-to-end acceptance.

## 2026-11-17 — Desktop image-chat formatter scope review (SOURCE REVIEW COMPLETE; LOCAL BROAD GATE OPEN)

- Reviewed the exact 11 Dart paths changed by formatter commit `94cf3cf13da3204a0820439491091e89bcc252a1`: `desktop/lib/models/chat_attachment_policy.dart`, `desktop/lib/models/chat_image_task_policy.dart`, `desktop/lib/services/chat_image_asset_service.dart`, `desktop/lib/services/native_inference_service.dart`, `desktop/lib/widgets/conversation_timeline.dart`, `desktop/lib/widgets/unified_image_chat_controls.dart`, and the five corresponding image-chat/native-inference/timeline test files.
- All 11 current `main` file blobs are identical to their blobs at `94cf3cf13`. The prior developer-reported targeted formatter check recorded `Formatted 11 files (0 changed)`; source review therefore found no new formatter drift in this bounded feature set.
- `desktop/lib/main.dart` is not one of those 11 formatter-targeted paths. Compared with `94cf3cf13`, its only source changes are the post-await `mounted` guard and three unnecessary-null-assertion removals from analyzer fix commit `f3ac0ec97eada1ed35942e99133a6adc7ae0ebc4`; no broad formatting rewrite is warranted.
- The later developer-reported dry-run across all `lib test` scanned 118 files and reported 101 that would change. That broad result does not identify the paths or justify formatting unrelated files; `--output=none` did not rewrite them.
- No Dart source files changed in this review. No local files, runtime data, Xcode scheme or unrelated working-tree state were accessed or modified.
- **Status:** bounded image-chat formatter scope reviewed; no code patch required. The repository-wide formatter gate remains open until the remaining paths are separately scoped. Existing developer-reported 603/603 Flutter suite and 110-info/zero-warning/zero-error analyzer evidence remain attributed to the developer. Batch 6 remains OPEN / NOT ACCEPTED pending actual Apple Silicon MLX and complete device/end-to-end acceptance.

## 2026-11-17 — Desktop post-fix analyzer and focused image-chat revalidation passed (DEVELOPER-REPORTED)

- Tested revision: `6c48861ae6b027d9cbe91bc1d7c9fa4bed3b2b69` on `main`; developer confirmed `git pull --ff-only origin main` fast-forwarded from `94cf3cf13` to `6c48861ae`.
- From `desktop/`, command `flutter analyze --no-pub`: **110 info diagnostics; 0 warnings; 0 errors**. The analyzer is not fully clean because informational lints remain. This confirms the three previously reported warnings are no longer present in the supplied post-fix output.
- Focused regression command:
  ```bash
  flutter test \
    test/chat_image_asset_service_test.dart \
    test/chat_image_task_policy_test.dart \
    test/unified_image_chat_controls_test.dart \
    test/native_inference_service_test.dart \
    test/widgets/conversation_timeline_test.dart
  ```
  Result: **PASS — 102 tests passed; All tests passed!**
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute local Flutter commands.
- Earlier developer-reported full Flutter suite remains **603/603 PASS**; it was not rerun in this update. The prior formatter check remains limited to the 11 targeted Dart files.
- **Desktop post-fix focused regression gate: PASS.** Remaining 110 info diagnostics require scoped review; no broad auto-fix or suppression is applied. Full analyzer cleanliness and full-suite rerun are not claimed.
- **Batch 6 remains OPEN / NOT ACCEPTED.** Real Apple Silicon MLX execution, hardware/model capability evidence, latency/RAM, visual quality, repeated-run stability, offline/network isolation, failure-path cleanup and complete ordinary-Chat end-to-end acceptance remain pending.

## 2026-11-17 — Desktop analyzer review and warning fixes committed (LOCAL REVALIDATION PENDING)

- Developer supplied the full `flutter analyze --no-pub` output: **114 diagnostics** total, comprising **3 warnings** and **111 infos**; the supplied output contains no `error` diagnostics.
- Fixed the `use_build_context_synchronously` finding in the image-save flow by checking `mounted` again after the awaited model refresh. Removed three analyzer-confirmed unnecessary non-null assertions from image attachment handling.
- Source commit: `f3ac0ec97eada1ed35942e99133a6adc7ae0ebc4` on `main`.
- Developer-reported formatter check passed for the 11 targeted Dart files (`Formatted 11 files (0 changed)`). This does not establish that every file under `desktop/lib` and `desktop/test` is formatted.
- **Retest required:** rerun `flutter analyze --no-pub` and the focused image-chat tests after pulling the commit. No post-fix analyzer or test PASS is claimed. Remaining info diagnostics are not broadly suppressed or auto-fixed; they require scoped review.

## 2026-11-17 — Batch 6 Backend full local software validation passed (DEVELOPER-REPORTED)

- Tested source revision: `9588d7940139712127a9bbbc6c1d80ecf993fae0` on `main` (the developer pulled the latest Ruff formatting corrections before these runs).
- From `backend/`, focused Ruff 0.17.5 command covering 11 files:
  ```bash
  python -m ruff check agent/inference/chat_asset_manager.py agent/inference/image_generation_mlx.py agent/inference/multimodal_capabilities.py api/image_generation.py api/chat_assets.py tests/test_chat_asset_api.py tests/test_chat_asset_manager.py tests/test_image_generation_mlx.py tests/test_image_generation_api.py tests/test_multimodal_chat_image_lifecycle.py tests/test_multimodal_capabilities.py
  ```
  Result: **PASS — All checks passed!**
- Full Backend test suite:
  ```bash
  python -m unittest discover -s tests -p 'test_*.py' -v
  ```
  Result: **3,233 tests run in 14.990s; OK; 11 skipped; no failures or errors.**
- Syntax compilation:
  ```bash
  python -m compileall -q agent api core tests
  ```
  Result: **PASS** — command completed with no output or reported errors.
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute these local commands.
- Earlier Batch 6 Desktop evidence remains: focused Flutter suite **102/102 PASS** and full `flutter test` **603/603 PASS** (developer-reported). `flutter analyze` had **115 diagnostics** (no errors reported), so analyzer is not recorded as clean; formatter follow-up remains pending.
- **Software validation status:** Backend Ruff, full unittest suite and compileall **PASS**; Desktop focused/full tests **PASS**; Desktop analyzer/formatter follow-up **PENDING**.
- **Batch 6 / Native Inference acceptance remains OPEN / NOT ACCEPTED.** Real Apple Silicon MLX execution, exact model/runtime capability evidence, latency/RAM, image quality, repeated-run stability, offline/network isolation, cancellation/resource cleanup, and complete ordinary-Chat text → vision → generation → edit → explicit save/reload scenario remain unverified. Follow `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.
 
## 2026-11-17 — Batch 6 developer-reported Flutter full-suite failure and fixture correction

- Developer ran the full Flutter suite: **602 passed, 1 failed**. The only reported failure was the new ConversationTimeline generated-image widget test, which threw FormatException inside base64Decode before the widget was constructed.
- The same failure reproduced in the focused image/NativeInference test command (**101 passed, 1 failed**).
- Root cause: the embedded PNG fixture was 82 Base64 characters and had invalid padding for Dart's strict Base64 decoder. Replaced it with a verified 92-character Base64 1×1 PNG fixture (decoded and image-loaded successfully during source review).
- Fix committed to main: 572a953e5f5a3e89308f80a60c5a8c94148c5871.
- **Retest required:** rerun the focused Flutter command and the full Flutter suite. No post-fix PASS is claimed yet. Backend full-suite, real Apple Silicon model, RAM/latency/quality/stability and complete conversation acceptance remain pending.

## 2026-11-17 — Batch 6 acceptance harness and integration regression committed (LOCAL VALIDATION PENDING)

- Added `backend/tests/test_multimodal_chat_image_lifecycle.py`, an authenticated FastAPI integration regression covering image generation, capability evidence registration, source-bound edit, source immutability, transient-by-default behavior, explicit save, proof that unsaved transient assets do not survive restart, and saved-asset reload through a fresh `ChatAssetManager` instance.
- The adapter is deterministic and mocked in this test. It validates the Backend API/asset lifecycle integration only; it does **not** execute MLX-Gen or establish image quality, runtime performance or Apple Silicon compatibility.
- Added `desktop/test/widgets/conversation_timeline_test.dart` coverage for rendering the generated assistant image, hiding the opaque marker and binding explicit save to the correct request/conversation. The timeline now skips a redundant metadata request when image bytes and saved state are already present.
- Added `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md` with full Backend/Flutter commands, exact-model macOS runtime gates, RAM/latency/quality/stability evidence requirements, full ordinary-Chat conversation scenario and failure-path checklist.
- Source commits: Backend lifecycle regression `b399de80fd3e1d91cee61c9bc0111173d54e38d8`; Flutter timeline regression `0d951702d09a0f9eca1b98263820e0920661d870`; timeline metadata-fetch optimization `8ad1b55cc2145126ad6ca4fc161993ea7cdf006e`; acceptance protocol `a428c7eeec09646c40ef6f8fd5555f98a659ddf3`; roadmap updates `d00c267a92fa73bf04e8d938ce8f355f30b7d6f9` and `b4402525fa393e26a2d58208fd63e7c4bff0f185`.
- **Validation status:** the new integration test has not yet been run locally. No Batch 6 test, real-model, performance, visual-quality, offline, packaged or full-conversation PASS is claimed. Run the commands and record actual device evidence from the acceptance protocol before closing the batch.

## 2026-11-17 — Batch 5 focused local validation evidence supplied by developer

- Backend command covering image API, MLX adapter, capability registry, ChatAssetManager and Chat Asset API: **53/53 tests passed**. Targeted `compileall` completed without errors; targeted Ruff output: **All checks passed!**
- Desktop command covering Chat image asset service, deterministic task policy, composer controls and NativeInference regressions: **84/84 tests passed**.
- `flutter analyze` reported **115 diagnostics**, including 3 unnecessary non-null assertion warnings and info/deprecation diagnostics; no analyzer errors were reported. This is not a clean analyzer pass.
- `dart format` formatted one file locally; the subsequent reported Git status showed no remaining diff for that service file. A final non-mutating formatter check and full-suite validation are still pending.
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute these commands.
- Batch 5 focused Backend/Desktop test gates are developer-reported PASS. Full suite, clean analyzer/formatter, real Apple Silicon model, visual QA and end-to-end acceptance remain open and are now covered by the Batch 6 acceptance protocol.

## 2026-11-17 — Batch 4 focused Ruff validation passed (developer-reported)

- Developer pulled main through commit 8c4af93fd97a5de9ab52a0dd1cd04993dc87d5d1 and ran Ruff 0.17.5 from backend/ against the six Batch 4 Backend files using the documented six-file `python -m ruff check` command.
- Result: **PASS — All checks passed!** (zero Ruff findings).
- The final Ruff correction removed one excess blank line between the import block and _IDENTIFIER; commit: 8c4af93fd97a5de9ab52a0dd1cd04993dc87d5d1.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute Ruff locally.
- Previously supplied focused Backend unit tests remain **51/51 PASS** and focused Desktop service tests **71/71 PASS**; targeted Backend compileall also completed without errors. These are separate developer-reported validations.
- **Status:** focused Backend Ruff PASS. Batch 4 remains **not accepted** pending real Apple Silicon image-to-image/inpainting validation, visual QA, save/reload and target-device failure-path checks.

## 2026-11-17 — Batch 4 Ruff findings addressed in source; local rerun pending

- Developer installed Ruff 0.17.5 in the Backend virtual environment and ran the six-file focused lint command. The first run reported **24 findings** (13 auto-fixable), including import formatting, unnecessary UTF-8 encode arguments, deprecated asyncio timeout alias use, broad capability-resolution exception handling, intentional `ValueError` type-contract checks and a nested test context manager.
- Reviewed and updated the affected Backend adapter, capability registry, image-generation API and adapter test on `main`. Capability-resolution paths now catch `CapabilityResolutionError` rather than blind `Exception`; validation APIs retain their established `ValueError` contract with explicit `TRY004` suppressions.
- Source commits: `92454a0d039bd12f5d5aae179e7bca43e6ee5360`, `9f1b765c3148716c08c48f58a54b0a96bc6160e1`, `de2e77f1e222e33627cf1b9553ea7dfe4162370f`, `3e645f0d36faef67e53210830d4c7dcbc69d5c9b`.
- Developer-reported `git diff --check` completed without output. Ruff has **not yet been rerun** against these corrections; no lint PASS is claimed. Focused unit tests and compileall must also be rerun after pulling the new commits.
- The local `git status` output contains runtime/request data and a local Xcode scheme modification; none of these are part of the source commits. The Desktop Dart formatter diff remains unreviewed because the supplied diff command used paths relative to `backend/` instead of `../desktop/`.
- **Status:** Ruff correction committed; local lint/test revalidation pending; Batch 4 remains not accepted.

## 2026-11-17 — Batch 4 Backend compile and Desktop service test validation (developer-reported; lint/format review pending)

- Developer-reported Backend syntax compilation completed without errors:
  ```bash
  python -m compileall -q \
    agent/inference/image_generation_mlx.py \
    agent/inference/multimodal_capabilities.py \
    api/image_generation.py \
    tests/test_image_generation_mlx.py \
    tests/test_image_generation_api.py \
    tests/test_multimodal_capabilities.py
  ```
- Ruff was **not run**: the shell returned `zsh: command not found: ruff`. This is an unavailable-tool result, not a lint pass or a source lint failure. The pinned Backend runtime requirements do not currently include Ruff.
- Developer ran `dart format --set-exit-if-changed` on `lib/services/native_inference_service.dart` and `test/native_inference_service_test.dart`; formatter reported **2 files changed**. These are local modifications and have not yet been reviewed or committed to `main`.
- Developer-reported Desktop test result: `flutter test test/native_inference_service_test.dart` — **71 tests passed** (`All tests passed!`).
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute local commands.
- **Status:** Backend compile PASS; focused Desktop tests PASS; Ruff pending; formatter-produced source diff requires review before it can be applied to `main`; full-range diff-check and real Apple Silicon image-editing/inpainting acceptance remain pending.

## 2026-11-17 — Batch 4 focused Backend image-editing validation passed (developer-reported; full batch pending)

- Developer supplied the local Backend unittest output after pulling the duplicate-empty-profile registration fix on `main`.
- Command from `backend/`:
  ```bash
  python -m unittest \
    tests.test_image_generation_mlx \
    tests.test_image_generation_api \
    tests.test_multimodal_capabilities \
    tests.test_chat_asset_manager \
    tests.test_chat_asset_api -v
  ```
- Result: **51 tests passed, 0 failures, 0 errors** (`Ran 51 tests in 0.197s`, `OK`). This covers the MLX-Gen image-generation/edit capability adapter, edit API, capability registry, ChatAssetManager and Chat Asset API.
- The preceding registry correction is committed on `main`: `342f8e6a2a768bdc50cbc7ac7c519bcb15ec9957` (`reject duplicate empty capability profile registrations`).
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute these local tests.
- Compileall, Ruff, Dart format, Flutter tests, full-range diff-check, real MLX-Gen image-to-image/inpainting on capability-matched models, visual QA and save/reload checks are **not evidenced by this run**.
- **Status: BATCH 4 FOCUSED BACKEND UNIT TESTS PASS (developer-reported); BATCH 4 NOT YET ACCEPTED.**

## 2026-11-17 — Batch 2 Image Asset Management focused Backend validation passed (DEVELOPER-REPORTED)

- Developer pulled `origin/main` from `e7803ca09` to `638558906ec72f9387af027c6f849601a1210cdd` with a fast-forward; the pull updated the asset-manager implementation, regression test and project records.
- From `backend/`, the developer ran:
  ```bash
  python -m unittest \
  tests.test_chat_asset_manager \
  tests.test_chat_asset_api \
  tests.test_agent_container_computer_use_composition -v
  ```
- Result: **51 tests passed, 0 failures, 0 errors** (`Ran 51 tests in 0.128s`, `OK`). This includes the symlinked-ancestor regression and the empty saved-inventory/no-directory-creation regression.
- Targeted syntax validation completed successfully (no output/errors):
  ```bash
  python -m compileall -q \
  agent/inference/image_input.py \
  agent/inference/chat_asset_manager.py \
  api/chat_assets.py \
  core/agent_container.py \
  tests/test_chat_asset_manager.py \
  tests/test_chat_asset_api.py \
  tests/test_agent_container_computer_use_composition.py
  ```
- Whitespace validation completed successfully (no output/errors):
  ```bash
  git diff --check 3905072d6014cf0a6e13c6283fca161d68c9a503..HEAD
  ```
- Git status reported `main...origin/main` with no ahead/behind count. Existing local runtime data and the local Xcode scheme modification remained present; they were not staged, overwritten or included in project commits.
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute local tests, compileall or diff-check.
- **Status: BATCH 2 FOCUSED BACKEND VALIDATION PASS (developer-reported).** This closes the listed focused Backend test/compile/diff gates only; it does not claim Desktop/UI or end-to-end acceptance for later multimodal batches.

## 2026-11-17 — Revalidate the assets child before saved-inventory scan (LOCAL VALIDATION PENDING)

- Follow-up security review of the missing-directory fix found that the newly allowed missing path must be revalidated if it appears between the initial check and inventory scan.
- `list_saved()` now uses `lstat`, rejects non-directory/symlink entries, resolves the assets directory and verifies its direct parent is the validated app-state root before scanning. A genuinely absent directory still returns an empty inventory.
- Commit: `d65db4a5702a5ba12e6f186ae30ab3af302d89f1`.
- This additional hardening has not been locally tested; rerun the complete focused Batch 2 validation after pulling all follow-up commits.

## 2026-11-17 — Batch 2 revalidation exposed missing-directory inventory regression; follow-up committed (LOCAL REVALIDATION PENDING)

- Developer reran the documented focused command from `backend/`: **50 tests run; 49 passed; 1 error**. The sole error was `test_app_state_root_accepts_symlinked_ancestor`, raised by `list_saved()` when the configured app-state directory existed but its `assets/` child had not yet been created.
- The failure was not evidence of a remaining symlink-ancestor rejection: `list_saved()` failed on the absent assets directory before the test exercised the later generated-save path.
- Corrected `_safe_asset_root` with an explicit `missing_ok` option used only by saved-asset inventory. The app-state root and assets symlink checks still run; a missing assets child now yields an empty inventory without creating storage. Other read/delete paths retain their not-configured/not-found behavior, and save still creates the directory.
- Added `test_empty_saved_inventory_does_not_create_asset_directory`; the existing symlinked-ancestor test also exercises the save/create path.
- Fix commits: manager `25a8154df4f2eaf6d216ccb7d6a39a7d3e8e2dc2`; regression `eec6750147a137089473cb89cf9d6f01ab7f468f`.
- Developer-reported `compileall` and `git diff --check` completed without reported errors for the preceding commit range, but they predate this follow-up. The assistant did not run local tests, compileall or diff-check.
- Re-run the focused three-module unittest command, targeted compileall and full-range diff-check after pulling both commits. **Batch 2 remains unaccepted until fresh local evidence is supplied.**

## 2026-11-17 — Multimodal Chat Batch 2 first developer validation FAILED; storage-root correction committed

- Developer ran from `backend/` with the project virtual environment:
  ```bash
  python -m pip install -r requirements.txt
  python -m unittest tests.test_chat_asset_manager tests.test_chat_asset_api tests.test_agent_container_computer_use_composition -v
  ```
- Dependency installation completed; pinned `Pillow==12.3.0` was already installed.
- Test result: **49 tests run; 39 passed; 6 failures and 4 errors**. All 10 failing/error cases shared an initial storage-root rejection (`unsafe_asset_storage_root`); the generated-save API regression consequently returned HTTP 503 instead of 200. The unaffected AgentContainer lifecycle cases passed.
- Root cause: the asset manager compared a configured root's resolved absolute path directly with its lexical path. On macOS, valid temporary/user paths can contain a symlinked ancestor (commonly `/var` resolving to `/private/var`), so the check rejected a legitimate app-state directory even though the configured root itself was not a symlink.
- Corrected `_safe_asset_root` to require an absolute path, reject a symlink at the configured root itself, and validate the resolved root against its resolved parent plus the unchanged final directory name. Added a regression covering a valid symlinked ancestor while retaining the existing leaf-root and assets-directory symlink rejection tests.
- Fix commits: manager `d02ed72b85fc25bd466500c31abb775bc80ebd3e`; regression `3809cddd752def84f8d709892c1f918c2604f54f`.
- The assistant did not run local tests, compileall or diff-check. Re-run the focused suite, compileall and full diff-check from the developer machine; this correction is **not yet validated** and Batch 2 remains unaccepted.
- **Status: DEVELOPER-REPORTED FIRST RUN FAIL (39 PASS / 10 FAIL-OR-ERROR); SOURCE FIX + REGRESSION COMMITTED; REVALIDATION REQUIRED.**


## 2026-11-17 — Multimodal Chat Batch 2 Asset Management (SOURCE + REGRESSION TESTS COMMITTED; DEVELOPER VALIDATION PENDING)

**Scope implemented on `main`:**
- Added `ChatAssetManager` for ordinary Chat images, separate from Computer Use `VisualEvidenceStore`.
- Added opaque asset IDs and request/conversation-bound transient ownership.
- Added full single-frame JPEG/PNG/WebP raster decoding via pinned Pillow, with 4 MiB encoded size, 8192-pixel axis, 4,194,304-pixel, 64-entry, 16 MiB aggregate transient limits and 15-minute TTL.
- Added explicit save-only-for-generated-output, private app-state asset storage, 256-entry / 512 MiB saved quotas, SHA-256 manifests, atomic staging-directory publication, cleanup and source lineage.
- Added authenticated local list/metadata/content/save/delete APIs. Existing GGUF/Ollama inference payloads and Flutter attachment flow remain unchanged; Computer Use remains text-only.
- Added focused manager/API and AgentContainer terminal-lifecycle regressions for ownership, decode rejection, transient/saved quotas, expiry, path traversal, symlink isolation, partial writes, staging cleanup, request-scoped cancellation, generated-output retention, integrity and authentication.

**Implementation commits (file-head commits):**
- Manager: `085247255d33bd964100d67c28d123b6bf0f2216` (final ID/purpose validation).
- API: `29270417812142767e7c79bffbaa8dbf62400b65` (registers manager with lifecycle container).
- App router/lifecycle wiring: `a465408db45de97c18315a621f2e692cf65bffc4`; AgentContainer terminal cleanup integration: `3bac137fa5002b2bc5314e5245265af6a342bcc0`.
- Pillow dependency: `a05fa8a0add00a7b964abb414f65466cea903fd9`.
- Shared image-input limits: `676a76dfe0e4fa710221af3e99116b8f12b8da62`; manager tests: `2c82b3165d539bc0db52b3ef2520ff0a18e447f3` (request-scoped cancellation regression).
- API tests: `e655bb13dac10cb39e763cc3dbee2aecbb12eafe`.
- Contract: `25f91de2e07c7f0777052b285f3af4c2a6effecd`; ADR-084: `ee842a38a49379c8ff619669386962d36d7b5f04`; multimodal protocol: `5e24ddb5ed5954f1d6551e7ee9293a2963ed741a`; attachment protocol: `b505a4a93512bd9e93261701a89da254a5d3b67d`; roadmap: `01490bfa0cca4236165e0af9c517775cbd659a85`; system architecture: `00de2b03bb5e5c14d56456561b84a7b049e1ba03`.

**Commands required locally from `backend/` (not run by the assistant):**
```bash
python -m pip install -r requirements.txt
python -m unittest tests.test_chat_asset_manager tests.test_chat_asset_api tests.test_agent_container_computer_use_composition -v
python -m compileall -q agent/inference/image_input.py agent/inference/chat_asset_manager.py api/chat_assets.py core/agent_container.py tests/test_chat_asset_manager.py tests/test_chat_asset_api.py tests/test_agent_container_computer_use_composition.py
git diff --check 3905072d6014cf0a6e13c6283fca161d68c9a503..HEAD
```

**Status:** SOURCE + CONTRACT + REGRESSION TESTS COMMITTED; developer-local tests, compileall and full-range diff-check are pending. No PASS is claimed. Flutter attachment integration, migration of GGUF/Ollama inference to asset IDs, generation/editing runtimes and E2E remain future work. Computer Use and Native Inference / Phase 25.7 acceptance are unchanged.

---

## 2026-11-16 — Multimodal Chat Batch 1 local test report and whitespace remediation

**Developer-reported local results (Backend, `.venv`):**
- `python -m unittest tests.test_multimodal_capabilities -v`: **PASS**, 11 tests, 0 failures/errors.
- `python -m compileall -q agent/inference/multimodal_capabilities.py tests/test_multimodal_capabilities.py`: **PASS**, exited without output/error.
- `git diff --check 570a090178ac0b71d5e8eb7a9ffe057c27e9b6d0..HEAD`: **FAILED** on documentation whitespace only: trailing spaces in the newly added Multimodal Chat contract and delivery plan, plus an extra blank line at EOF in the Chat Attachment Contract.

**Remediation committed on `main`:**
- Chat Attachment Contract EOF cleanup: `f511e8713bd532105f2f83f5c1e831d5c45c0ae5`.
- Multimodal Chat contract trailing-whitespace cleanup: `27f2f682ccd8246acaa89e7ee9fc549a621b35c1`.
- Multimodal delivery plan trailing-whitespace cleanup: `7686116af910eddce0a2bcce1d70bdcb0df87d52`.

**Full-range whitespace validation (developer-reported):** after pulling the three cleanup commits, the developer reran `git diff --check 570a090178ac0b71d5e8eb7a9ffe057c27e9b6d0..HEAD` from `backend/`. The command exited with no output, so the full-range whitespace check is **PASS**.

The reported Backend unit-test result (11/11 PASS) and targeted compileall (PASS) remain developer-reported local evidence. Desktop integration, asset management, local image generation/editing and E2E remain out of scope/not validated.

## 2026-11-16 — Multimodal Chat Batch 1 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** ADR-083, local/manual/highest-quality execution policy, typed capability contracts/registry, and focused Backend regressions.

**Source commits:**
- Capability contract: `196991f8c5e1132612349c7ca2c179bd3fc7fd50`; fingerprint binding/type correction `d0219fe88f906a169609268eb2889810158c6576`, `8a229b47b9bc7a28ea38f7c1388a5bea67b162c2`; strict policy validation `1eb6f456dfcd46eb006d26da5f888f14972495ea`; SHA-256 fingerprint enforcement `51b5de459eaa24b1e010a257d1ddc892779c00a9`; source formatting cleanup `9a89a3fa0570f7da6b96f768f964ab0c57136fe6`.
- Focused tests: `300b70f813c90df39d258cf96d0b1875c9c3b7fb`; fingerprint-isolation regressions `8ae23a7a5e905e2022ef9d801e76b6d42765a96a`, `a3f39f71340f9276ed6d9c5b359122b2f98ed187`; missing-capability/remote-policy regressions `597083a3b1ba542b404feff175a8039125c55506`; strict policy flags `db73b0ed3aeca8747bf621d8503b1ddfd4893a5c`; SHA-256 regressions `3291c2cc41d331f48af6f68398ec3e4f42169152`; test formatting cleanup `594a579e2eb2d4700dc4502d89efb5304e884684`.
- Multimodal protocol: `5214fa831d41f45e7f615fba3a8cbca61200dff7`; fingerprint clarification `261be6d2a0a959aab69496f51fa607f3d980027b`; SHA-256 contract clarification `67260e48bab75f6950eeac88bfa7f6bc196cb07d`.
- Delivery plan: `c1c9d5ba1fc6833992c597860f34d85068ac7f2d`.
- ADR: `440b60b7ccee34fa305f9d5766c43f630e7e5cf8`; immutable identity clarification `1e7aa46f12f40a72773988f0876e6bec2577ae6e`.
- System architecture: `e9f087459787073c6a221a54cb3e24a9b453f955`; identity clarification `c6e3ea7c03f5c0201e57c80a5f5e2aa132429e83`.


**Commands required locally from `backend/` (not run by the assistant):**
```bash
python -m unittest tests.test_multimodal_capabilities -v
python -m compileall -q agent/inference/multimodal_capabilities.py tests/test_multimodal_capabilities.py
git diff --check 570a090178ac0b71d5e8eb7a9ffe057c27e9b6d0..HEAD
```

**Expected coverage:** fixed local/manual/highest-quality policy; remote/automatic/fallback rejection; exact selected model/runtime resolution; declared-only capability rejection; missing model/capability fail-closed behavior; duplicate profile and malformed identity rejection.

**Not validated:** local execution of the new tests/compile checks; integration with model discovery or Native Inference APIs; Desktop selection UI; asset persistence; image generation/editing engines; packaged runtime; real-model quality or E2E behavior.

**Status:** SOURCE + CONTRACT + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING. No PASS is claimed. Native Inference / Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-11-16 — Local GGUF response normalization and image attachment presentation (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Backend `GGUFInferenceService` now launches the one-shot text CLI with `--no-conversation` and normalizes recognized interactive framing, leading assistant role labels, timing/footer text and startup banners. Startup-only output cannot be surfaced as a model answer.
- Desktop image attachments now show a rounded 104×104 preview in the composer with a hover-only close control; after send, the current in-memory user message shows a rounded 176×176 image. Image bytes remain transient and are not persisted in conversation history.
- Added Backend parser/argument regressions and Flutter widget regressions for hover removal and sent-image rendering.
- **Not run by the assistant:** `pytest -q tests/test_gguf_inference.py` from `backend/`; `dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/screens/agent_home_provider_selector_test.dart test/widgets/conversation_timeline_test.dart`, focused `flutter test`, and targeted `flutter analyze` from `desktop/`.
- Manual acceptance remains required: restart the source Backend, launch Debug, confirm clean local text answers (no CLI banner/role labels), attach/hover/remove an image, send it, and verify the larger image remains visible in the current chat while the model receives it. Reloading persisted history intentionally does not restore image bytes.
- **Status: SOURCE + REGRESSIONS COMMITTED; LOCAL FORMAT/TEST/ANALYZER AND MANUAL UI/CLI RERUN PENDING. No PASS is claimed.**
- Implementation commits on `main`: Backend `58408bab468fc384217fc30a551af3f7223fc8b1`, `4ac16bbcff984670424bdf29d2ab83bb2bf45e26`, final regex correction `7b57d3fdf55664b9e7cf07a8bae5126e08c6da79`; Backend regressions `7098e97cb061e62586dd96a4a4fc988ab36bb7e1`, `72005abdd082f1950017f40ba75b80538a99e129`, `b2e73cf29bef70b7b92dd3c7ebc7d5e34981568f`; Desktop UI `801e41877ef7093026fbb5f23494bba84ec24478`, `50f7013256e5998586cfbf7c809e54b31d6da5ce`, `be94fe9ca6ba8a731551d8b461c69ac6f53e7af8`, `3c43c35b2dfadadd9f3fc3725f109b1095f77c1b`, `33f247e00b3cd4a62e09d25ee5c359b3cb0371b5`, `c31388160ff7797a6bac14b6392d60806a885a08`, `9cfb88d3e9e5b11445ad1d9c9886a6ca522ab843`; Flutter regressions `bf728826b0376bc1a0a4bb54e6bb999688dfbedd`, `d9f9cf9b3e8216e338af16c93dac680bfff55a44`, `4fa053137a39201e5a44900925363bbbf378c8b5`, `51acaf6a47daaecb340fdaf698fd30bcf2dd1e4c`.

## 2026-11-16 — macOS 27.2 candidate toolchain lock aligned (LOCAL BUILD VALIDATION PENDING)

- Developer-reported toolchain from the target Apple Silicon Mac: Xcode 27.2 (27B52), macOS SDK 27.2, CMake 3.31.6, Ninja 1.12.1, Git 2.54.0, Python 3.14.6 and LLVM 19.1.7.
- Updated only `desktop/macos/InferenceEngines/build-lock.macos-27-candidate.json` to these reported Xcode/SDK/tool versions. The canonical `build-lock.json` baseline remains unchanged.
- Updated the inference-engine README to document the candidate lock and the required `llama-server` artifact in the CMake candidate build/preflight.
- No local toolchain-check, source preparation, candidate build, staging, signing, or model smoke test has been run for this update. The four existing local candidates remain incomplete because their candidate directories do not contain `llama-server`.
- Next local evidence required: run the candidate `check-toolchain.sh`, build into a new empty artifact root, verify the generated candidate metadata and all four executables, then use the exact candidate root for a Debug app build.
- **Status: LOCK + DOCUMENTATION UPDATED; LOCAL BUILD VALIDATION PENDING. No candidate or app acceptance is claimed.**

## 2026-11-16 — GGUF Vision Xcode staging completeness regression (DEVELOPER-REPORTED LOCAL PASS)

**Command (run by developer from `backend/`):**
```bash
pytest -q tests/test_bundled_runtime.py
```

**Result:** `9 passed in 0.06s` (9 tests passed; 0 failures).

- This directly validates the Backend regression suite covering the Xcode staged-payload completeness guard and flat llama.cpp manifest path contract.
- Status: developer-reported local PASS for `tests/test_bundled_runtime.py` only. The assistant did not execute this command.
- Still required: clean macOS Debug/Release app build, confirmation that executable `Contents/Frameworks/InferenceEngines/llama-server` is staged and signed, staged-inventory verification, and a real Gemma 3 image prompt in ordinary Local Chat. No app-build, signing, or live image-inference PASS is claimed.

## 2026-11-16 — GGUF Vision Xcode staging completeness regression (SOURCE + BACKEND REGRESSION VALIDATED; PLATFORM VALIDATION PENDING)

- Added a regression in `backend/tests/test_bundled_runtime.py` that inspects the Xcode staging phase and requires `llama-server` in the existing-payload preservation guard.
- Corrected `desktop/macos/Runner.xcodeproj/project.pbxproj` so an app bundle without an executable `Contents/Frameworks/InferenceEngines/llama-server` is not treated as a complete inference payload. This prevents an older text-only payload from silently bypassing the stage script.
- Aligned `desktop/assets/inference_engines/bundled_engines_manifest.json` with the flat executable/resource paths emitted by `stage-cmake-candidates-into-app.sh`; added a second regression for manifest/runtime path consistency.
- Local command to run from `backend/`: `pytest -q tests/test_bundled_runtime.py`.
- Required platform validation: clean macOS Debug/Release app build, inspect the staged `llama-server`, verify nested/outer signatures and staged inventory, then submit a real Gemma 3 image prompt in ordinary Local Chat.
- Status: source and regression committed; no local tests, app build/signing, or live model inference were executed by the assistant. No PASS is claimed.
- Source/test commits: Xcode guard `2687258e1192a4e25f84b675bd48d05eb38c0bfd`; Xcode regression `30b848c1adb61b1cc7468512c377bd8dff90782d` and fixture-escape correction `4ddcabeb0f92b12d668ede857ae7a9274e5fb9cd`; manifest alignment `66c25d0f96794cd452b66cbc0b86036bb0505dda` and manifest regression `012b5379bf32b0186000b14a4fcb7c05d1232392`.

## 2026-11-16 — GGUF vision final local Backend validation (DEVELOPER-REPORTED PASS)

- Developer reran the focused command `python -m unittest tests.test_gguf_vision_inference -v`: 8 tests passed.
- Developer reran `python -m unittest tests.test_gguf_vision_inference tests.test_gguf_inference tests.test_native_inference_api tests.test_build_llama_cpp_runtime tests.test_bundled_runtime -v`: 87 tests passed in 1.873 seconds; 0 failures.
- Developer reran the documented `python -m compileall -q agent/inference/gguf_vision_inference.py agent/inference/bundled_runtime.py api/native_inference.py scripts/build_llama_cpp_runtime.py`: exited successfully with no output.
- Status: focused GGUF vision tests, the 87-test targeted Backend suite, and the listed compileall checks are developer-verified PASS. This does not claim the entire repository test suite or runtime/model hardware inference was exercised.

## 2026-11-16 — GGUF vision macOS model/projector path assertion follow-up (TEST FIX COMMITTED; LOCAL RERUN PENDING)

- The developer's subsequent run isolated a remaining assertion defect in test_runs_server_with_main_model_and_projector_and_posts_image_data_url: the test still searched the process argument tuple for the original /var/folders/... spelling, while production correctly passes the resolved /private/var/folders/... path on macOS.
- Updated the test to compare the --model and --mmproj argument values as Path objects against each fixture's resolved path. This verifies filesystem identity/canonical path behavior without depending on the temporary-directory symlink spelling. Runtime implementation is unchanged.
- Test commit: eed97653f8330e46f5eb5b86590ca66e0e783589.
- Required local validation from backend/: python -m unittest tests.test_gguf_vision_inference -v, then rerun the previously reported 87-test suite and the supplied compileall command.
- Status: test source committed on main; no local rerun has been performed by the assistant. The prior 87-test run remains FAIL until rerun evidence is supplied. No PASS is claimed.

## 2026-11-16 — GGUF vision first local Backend validation (DEVELOPER-REPORTED FAIL; TEST FIXES COMMITTED; RE-RUN PENDING)

**Command (run by developer from `backend/`):**
```bash
python -m unittest tests.test_gguf_vision_inference tests.test_gguf_inference tests.test_native_inference_api tests.test_build_llama_cpp_runtime tests.test_bundled_runtime -v
python -m compileall -q agent/inference/gguf_vision_inference.py agent/inference/bundled_runtime.py api/native_inference.py scripts/build_llama_cpp_runtime.py
```

**Result:** 87 tests ran; 5 failed and 82 passed. The reported failures were:
- `test_rejects_images_above_pixel_budget` and `test_rejects_images_without_readable_dimensions`: PNG test bytes were double-escaped, so media-type validation failed before dimensions were examined.
- `test_runs_server_with_main_model_and_projector_and_posts_image_data_url`: macOS canonicalized the temporary executable path under `/private/var`; the test compared it to the uncanonicalized `/var` spelling.
- `test_verifies_digest_signatures_and_arm64`: test inventory omitted the already-created optional `llama-server` digest/size artifact.
- `test_hugging_face_review_returns_metadata_only`: test reached the developer's real macOS Keychain and passed a stored OAuth token into the mock assertion, exposing the credential in the assertion output. The test now mocks the token lookup as `None`, isolating the public-metadata contract from machine credentials.

The follow-up changes are test-only:
- `c0810416bedaf236eec27429fe4ef85af8684779` — canonical path comparison and vision test fixture correction.
- `610298a0a5d8067e9d8b7375a4e480a2b6026f2f` — include the optional vision server digest in the verifier fixture.
- `e3aa31bf0c45d8299e13d46687a7fe12c9293225` — isolate HF metadata review from the real Keychain.
- `00a3b2db8781eb99c7f2efd65002a9bcc8e8696a` — correct PNG byte signatures.

The developer's `compileall` command produced no reported errors. The assistant did not execute local tests. **Status: FAIL on first run; test corrections committed on `main`; complete rerun required. No PASS is claimed.** The exposed OAuth credential should be revoked and reconnected before further testing; never paste credential-bearing assertion output.


## 2026-11-16 — GGUF projector sidecar exclusion (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Added a shared Backend classification rule for delimited `mmproj`/`projector` filename markers. Managed-model inventory excludes auxiliary files from both flat storage and completed package manifests, while retaining package bytes.
- GGUF generation rejects an auxiliary projector path with `AUXILIARY_GGUF_ARTIFACT_NOT_RUNNABLE` (HTTP 422).
- Desktop filters projector sidecars from downloaded-model Provider creation and the main chat selector, blocks manual selection, and identifies previously saved auxiliary Provider entries.
- Added Backend tests for package inventory filtering and inference rejection, plus a Flutter unit test for path classification.
- Backend commands (run from `backend/`):
  ```bash
  python -m unittest tests.test_gguf_inference tests.test_native_inference_api -v
  python -m compileall -q agent/inference/gguf_artifacts.py agent/inference/gguf_inference.py api/native_inference.py
  ```
- Desktop commands (run from `desktop/`):
  ```bash
  dart format --set-exit-if-changed lib/models/gguf_artifact_policy.dart lib/main.dart lib/screens/provider_panel.dart test/models/gguf_artifact_policy_test.dart
  flutter test test/models/gguf_artifact_policy_test.dart test/native_inference_service_test.dart
  flutter analyze lib/models/gguf_artifact_policy.dart lib/main.dart lib/screens/provider_panel.dart test/models/gguf_artifact_policy_test.dart
  ```
- The assistant did not execute local tests or formatting. **No PASS is claimed. Status: SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING.** After local validation, verify that the main Gemma GGUF is the only chat choice and generates a response; verify the projector remains downloaded but is not independently selectable.
- Source/test commit SHAs: Backend/helper: `fcd270e7663754ec610b47265e4decb3c08a7a36`, `3ce2d012ff1f366a447f8db971cad53709e0af4e`, `6efd66e9d47a00be127b1825fb820a911651f0f2`; Backend regressions: `6d91428957ca7fe9f7b9430974c4215661349929`, `5795f064b364b5b2899845640958c63a27f2a45f`; Desktop policy/UI: `fd78975fe7bd965b7adf12b50cef4e7a69684277`, `964176cd88ba51cc566830836867d282cad45381`, `0d8961378f8059f5f35e72a2027b790e23697385`, `c102e00c023aa619b6412a88a3eeede83d298ad3`, `eac9029172d61975c7b595cbfb48cd1f739b4768`, `d2809eb1745ecf660cbb1eb8c7b8015cc176d4e4`.

## 2026-11-16 — Gated Hugging Face system-browser handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Changed gated model licence review from an embedded WebView to the operating system's external browser. This removes the embedded WebView scrolling path and uses the browser profile used by OAuth authorization.
- OAuth bearer token remains in Backend's OS-native SecretStore; no token is copied into browser cookies, headers, JavaScript or page state. User acceptance remains manual; package access is checked using the stored credential.
- Source commit: `267ef3c156bd8b5dae21ef6115b381eab493625f`.
- Commands to run from `desktop/`:
  ```bash
  dart format --set-exit-if-changed lib/screens/native_inference_screen.dart
  flutter test test/native_inference_service_test.dart test/models/model_catalog_presentation_test.dart
  flutter analyze
  ```
- Manual checks: connect MYAGENT to Hugging Face in the system browser; select a gated model; confirm its page opens in that browser/profile; complete sign-in and licence/access step using the connected account; return and choose Check access & continue; verify immediate approval proceeds and pending/manual approval remains denied with a clear retry path; confirm public downloads are unchanged.
- Evidence: source committed through GitHub; the assistant did not execute local Dart/Flutter commands. **No PASS is claimed. Status: SOURCE COMMITTED; LOCAL VALIDATION PENDING.**

## 2026-11-16 — Gated Hugging Face WebView scrolling and access retry (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added an eager gesture recognizer to the embedded `WebViewWidget`, responsive viewport sizing, and page-load progress feedback.
- Source commits: `707e436029cb9356a6de52921c089ef8313bf71d`, `db1f17cea4f49362abef2762ce4aff64cee004d8`, `f705361ff2dbb67b6af901343ced3b3033aa4e19`, `ae767d6de5b359fb4d037269eac4905b82348545`, `e55efe47ac7af853819c5b9c1d906d6bc216a14f`.
- Changed the dialog action to `Check access & continue`; it retries the pinned package against the upstream access authority and is not represented as a licence-acceptance action.
- Clarified same-account sign-in and pending manual approval in the dialog and access-denied error text.
- Required local validation from `desktop/`:
  - `dart format --set-exit-if-changed lib/screens/native_inference_screen.dart`
  - `flutter analyze lib/screens/native_inference_screen.dart`
  - `flutter test test/models/model_catalog_presentation_test.dart test/native_inference_service_test.dart`
  - Manually verify vertical/horizontal WebView scrolling, Hugging Face sign-in with the same account as the connected OAuth credential, actual terms acceptance/access request, and the retry behavior for granted versus pending/denied access.
- **Status: source committed; local formatter, analyzer, Flutter tests and live gated-flow checks have not been run by the assistant. No PASS is claimed.**

## 2026-11-16 — Hugging Face header connection toggle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Moved the single Hugging Face connect/disconnect control beside the library selector in the Discovery header; it is shown only while Hugging Face is selected.
- Button text is `Connect` without a configured credential and `Disconnect` when configured. During an active operation it is disabled and shows progress.
- Removed explanatory connection/token text and duplicate connect actions. OAuth launch, PKCE callback, secure token storage, and pending download continuation remain unchanged.
- Required local validation from `desktop/`: `dart format --set-exit-if-changed lib/screens/native_inference_screen.dart`; `flutter analyze lib/screens/native_inference_screen.dart`; `flutter test test/models/model_catalog_presentation_test.dart test/native_inference_service_test.dart`; manually verify Connect, successful authorization, Disconnect, and switching to Ollama hides the Hugging Face button.
- **Status: source committed; local formatter, tests/analyzer and manual UI checks pending. No PASS is claimed.**

## 2026-11-16 — Gated Hugging Face licence WebView (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop now embeds the exact Hugging Face model page only inside the existing `gated == true` branch. Public/non-gated model downloads do not instantiate this WebView.
- Embedded navigation accepts HTTPS Hugging Face domains only. An external-browser fallback remains for sign-in/identity-provider flows unsupported by embedded browsers.
- OAuth PKCE, external authorization launch, loopback callback, token exchange and SecretStore persistence were not changed.
- Added pure presentation-policy regressions proving that only the explicit boolean `gated: true` enables the review flow and that embedded navigation rejects HTTP, lookalike hosts, and non-Hugging-Face domains.
- Required local validation from `desktop/`: `dart format --set-exit-if-changed lib/models/model_catalog_presentation.dart lib/screens/native_inference_screen.dart test/models/model_catalog_presentation_test.dart`; `flutter test test/models/model_catalog_presentation_test.dart test/native_inference_service_test.dart`; `flutter analyze lib/models/model_catalog_presentation.dart lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/models/model_catalog_presentation_test.dart test/native_inference_service_test.dart`; then manually verify a public model does not show the WebView and a gated model does, including sign-in/acceptance and denied/pending access.
- **Status: source committed; all local validation and live gated-flow checks pending. No PASS is claimed.**

## 2026-11-16 — Repair malformed OAuth diagnostic edit (SOURCE RESTORED; LOCAL VALIDATION PENDING)

- Developer-reported Flutter compilation failed because the preceding diagnostic edit accidentally spliced a large section of `native_inference_service.dart` into the token validator. This was an implementation error in the prior edit, not a Flutter/dependency issue.
- Restored the complete service from the known-good `553542b658a91fbb5c3039753c6b3ffbbfa94366` snapshot, then reapplied the redacted character-class diagnostic as a narrowly scoped edit.
- Corrected source commit: `8ea3bdc0a0790628e1cee7604e5acc170772f8db`. Source now has 2,286 lines; structural inspection confirms the token regex is complete and the detached fragment is absent. Test file remains at blob `2ef0a0c4db72471fa486d01f21f9d7752d6405d9` with the diagnostic regression.
- Formatting and focused Flutter test must be rerun locally; no pass is claimed yet.

## 2026-11-16 — Hugging Face OAuth invalid-character diagnostics (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- The live HTTP-200 response still reports a 573-character token with the expected `hf_` prefix but rejected by the URL-safe allowlist. Length is no longer the failing bound; the exact disallowed character class is not yet known.
- Desktop now reports counts only for disallowed ASCII punctuation, whitespace, and non-ASCII code points. It never returns token characters, token fragments, response values, or raw response content.
- Added a regression using a synthetic punctuation-containing token and asserting the exact redacted class counts and absence of the token value.
- Source commit: `ab473725c4cef5b534b02fcd487450e09ae0364e`; regression commit: `1567e40e2d7740af8700f47849a832da1713aa09`.
- Local Dart formatting and focused Flutter tests are pending. Do not relax the allowlist until the next safe diagnostic identifies the character class.

## 2026-11-16 — Hugging Face 573-character OAuth token compatibility (FOCUSED TESTS PASS; FORMAT CHECK + LIVE OAUTH PENDING)

- Developer-reported Backend command: `pytest -q tests/test_native_inference_api.py tests/test_model_source_contract.py tests/test_hugging_face_review.py tests/test_hugging_face_model_package_download.py` → **69 passed, 20 subtests passed in 1.51s**.
- Developer-reported Desktop command: `flutter test test/native_inference_service_test.dart` → **58 tests passed** (`00:01 +58: All tests passed!`). Dependency resolution completed; newer package notices did not fail the test run.
- The focused Flutter test and Backend regression suites pass against the long-token compatibility changes.
- Still pending: run `dart format --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart` from `desktop/` and confirm zero files changed; then retry Connect Hugging Face once to verify the real OAuth exchange and credential persistence.
- No live OAuth success is claimed. Do not share the token or raw OAuth response.

## 2026-11-16 — Hugging Face OAuth HTTP-200 response-shape diagnostics (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Developer's latest live report: browser authorization and loopback callback complete, then Desktop reports HTTP 200 without a valid access_token. This proves neither the JSON response shape nor token contents; the actual response body is not available to the assistant.
- Desktop now classifies the response without exposing values: invalid JSON/body byte count, JSON top-level shape, bounded JSON field names, access-token JSON type, prefix category, and token length. It never logs or displays the token, raw response body, authorization code, or arbitrary response values.
- Added a regression that checks missing-field diagnostics and another that proves a malformed token value is not present in the error.
- Source commit: 82695721d50845686e639f5a424ee72819df6820; test commit: 02e034dbf4ab675153a877649059ec122ec15a03.
- Hugging Face's official OAuth documentation demonstrates OAuth access tokens using the hf_oauth_… prefix. This is consistent with the existing hf_… validator, so no validation relaxation is justified without the actual redacted shape metadata. Source: https://huggingface.co/docs/hub/oauth.
- **Validation: LOCAL VALIDATION PENDING.** The assistant did not run Dart formatting, Flutter tests, or analyzer. No PASS is claimed. Live token exchange root cause remains unconfirmed. After syncing latest main, run the focused service test and report only the diagnostic suffix in the UI error; do not share any token or raw response body.

## 2026-11-16 — Hugging Face OAuth token-exchange diagnostics (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Live developer report: Hugging Face authorization completed and the loopback callback displayed its success page, but Desktop then reported a generic token-exchange failure. This localizes the observed failure after callback/state validation, at the token endpoint response or token payload validation; the actual upstream response was not available in the previous implementation.
- Desktop now reports the allowlisted OAuth `error` code (or HTTP status fallback) and HTTP status for non-200 token responses. It does not expose `error_description`, response body text, authorization codes, or tokens. A malformed HTTP 200 response has a separate safe diagnostic.
- Added regression tests for `invalid_client` handling without leaking `error_description`, and for a malformed successful token response.
- Hugging Face's current OAuth documentation states that public apps use Client ID + PKCE without a secret; apps with a secret may require client authentication. The MYAGENT desktop client intentionally has no embedded secret, so its registered OAuth Application must be public (remove any configured Client Secret). Source: https://huggingface.co/docs/hub/oauth.
- Source commit: `90a123848f055dc7ebc1bf2d9ac3fa90748a1ed1`; regression test commit: `3a1f367198846aa0ba5f539ec28da37d5bd21734`.
- Developer must rerun from `desktop/`: `dart format --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart`, then `flutter test test/native_inference_service_test.dart`. No local validation has yet been supplied for this change; no PASS is claimed.
- **Status: SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING; LIVE TOKEN EXCHANGE ROOT CAUSE NOT YET CONFIRMED.**

## 2026-11-16 — Hugging Face OAuth PKCE first Desktop validation (DEVELOPER-REPORTED FAILURE; REGRESSION FIX COMMITTED; RE-RUN PENDING)

- Developer ran from `desktop/`: `flutter pub get`, `flutter test test/native_inference_service_test.dart`, and `flutter analyze`.
- `flutter pub get`: completed successfully; 21 packages have newer versions outside current dependency constraints (informational only).
- Flutter test result: **53 passed, 2 failed**. The successful-callback test received HTTP 400 and Flutter Test warned that requests made with `HttpClient` are intercepted and return 400. The user-denial test then timed out after 30 seconds for the same blocked-loopback-client test design. This is a test-harness defect in the newly added tests, not evidence of a failed live Hugging Face OAuth exchange.
- `flutter analyze`: **92 issues** (91 info, 1 warning). The warning was `invalid_null_aware_operator` on the OAuth callback server close; it has been corrected. The OAuth callback HTML string-concatenation info was also corrected. Remaining analyzer info diagnostics are not claimed as resolved.
- Regression fix: OAuth callback tests now send HTTP requests over a raw loopback `Socket` rather than Flutter-test-intercepted `HttpClient`. The helper validates the actual loopback HTTP status response; both success and denial paths use it. The service closes its known-non-null callback server without a redundant null-aware operator.
- Evidence provenance: the initial command output and failure counts were supplied by the developer. The assistant did not run Flutter/Dart locally. The regression fix is committed to `main`; its corrected test result is **not yet known**.
- Next local validation from `desktop/`: `dart format --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart`, then `flutter test test/native_inference_service_test.dart`, then `flutter analyze`.
- **Status: INITIAL TEST RUN FAILED; TEST-HARNESS FIX COMMITTED; RE-RUN REQUIRED. No PASS is claimed.**




## 2026-11-15 — ADR-080 CU-A Task Evidence recovery journal hardening (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py`
- Result: **58 passed, 14 subtests passed in 0.30s**.
- This run includes recovery-journal rejection regressions for FIFO, symlink and oversized regular files, alongside evidence-store, capture, verifier and finalizer coverage. The bounded no-follow journal reader was committed separately from the regression tests.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command. No local checkout SHA was supplied.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** All ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — ADR-080 CU-A fail-closed exception boundaries (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported focused Backend command from `backend/`:
  `pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py`
- Result: **49 passed, 14 subtests passed in 0.32s**.
- Developer-reported targeted `python -m compileall -q agent/computer_use/task_completion_evidence_store.py agent/computer_use/task_postcondition_evidence_capture.py agent/computer_use/macos_adapter.py` completed without reported errors.
- This validates the focused evidence-store, capture, verifier and finalizer regression slice, including fail-closed handling of unexpected ordinary exceptions at adapter observation and evidence persistence boundaries. Evidence is the terminal output supplied by the developer; the assistant did not execute the local commands.
- Scope boundary: focused Backend tests and compilation only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed. Per product-owner sequencing, all ADR-080 E2E remains deferred until the complete contract implementation is finished.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.**


## 2026-11-15 — ADR-080 CU-A AX process-identity binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Changed `backend/agent/computer_use/macos_accessibility_observer.swift` to verify `AXUIElementGetPid` for the target AX application element against the exact `NSRunningApplication` PID. When the target is frontmost, the focused AX window element PID is also checked against that same PID.
- Added regression assertions in `backend/tests/test_macos_accessibility_observer.py` for both process identity checks.
- Source commits: `1f233ffc48f4fcee2c5f7c91f9ffc97061765516`, `651d5d7732072bd11477b1db6fdc1714eb383c8f`; test commit: `52ff31f0d93c11310d0fc2fab852b3e7872d0213`.
- Developer-reported local validation from `backend/`: `pytest -q tests/test_macos_accessibility_observer.py tests/test_macos_task_postcondition_capture.py` — **24 passed, 1 skipped in 0.07s**; `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` completed without reported errors; and `python -m compileall -q agent/computer_use/macos_accessibility_observer.py agent/computer_use/macos_adapter.py` completed without reported errors.
- Evidence was supplied as terminal output by the developer; the assistant did not execute the local commands and the exact local checkout SHA was not supplied.
- This closes the focused local validation gate for this source change only. It does not prove TCC responsible-process attribution; that still requires bounded live Debug-build diagnostics and remains separate from final ADR-080 E2E. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A AX process-identity binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- From `backend/`, developer-reported command:
  `pytest -q tests/test_macos_accessibility_observer.py tests/test_macos_task_postcondition_capture.py`
- Result: **24 passed, 1 skipped in 0.07s**.
- From `backend/`, `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` returned to the shell without reported errors.
- From `backend/`, `python -m compileall -q agent/computer_use/macos_accessibility_observer.py agent/computer_use/macos_adapter.py` completed without reported errors.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute these local commands. The exact local checkout SHA was not supplied.
- This closes the focused local pytest, Swift type-check and Python compilation gate for the AX process-identity binding change. It does not prove live TCC responsible-process attribution, packaged Debug-build behavior, full CU-A acceptance, or overall ADR-080 acceptance.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** All ADR-080 E2E remains deferred until the complete CU-A through CU-H contract implementation and required dependencies are finished.

## 2026-11-15 — CU-A Desktop parent-cancellation terminal-race reconciliation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- TaskService adds cancelTaskAndResolve, which returns one of three typed outcomes: cancelled only when the exact cancellation response is confirmed; alreadyTerminal only when a subsequent validated status read matches the same Request ID and a terminal status; otherwise unresolved.
- Desktop's normal parent Task cancellation and existing setup-failure cleanup now share this resolution. Both release the exact prompt only for cancelled or alreadyTerminal; unresolved status preserves prompt/context and leaves the UI lifecycle active.
- Source commits: a4561681d1dbc36e5fbd4e5df94e5f5ddbf37737 (desktop/lib/services/task_service.dart), 172a15f61d3cd71aaf8bc3b40e404bc6575e8f88 (desktop/lib/main.dart); test commit: 871949513472223e29e7526e5a8cfa9f37fe8296 (desktop/test/task_service_computer_use_cancellation_test.dart).
- Focused local validation required from desktop/: flutter test test/task_service_computer_use_cancellation_test.dart test/native_inference_service_test.dart; dart format --set-exit-if-changed lib/services/task_service.dart lib/main.dart test/task_service_computer_use_cancellation_test.dart.
- No local PASS is claimed. The assistant did not run Flutter tests or Dart formatting. This is not E2E acceptance and does not alter Backend Request/Session authority. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies.


## 2026-11-15 — CU-A Desktop parent-cancellation terminal-race reconciliation (FOCUSED LOCAL TEST PASS; DEVELOPER-REPORTED)

- From `desktop/`, developer-reported command: `flutter test test/task_service_computer_use_cancellation_test.dart test/native_inference_service_test.dart`.
- Result: **58 tests passed**. The output included expected mocked `HTTP 409` cancellation-conflict logs in the race/unresolved scenarios; the test process completed with `All tests passed!`.
- This closes the focused Flutter regression-test gate for confirmed cancellation, exact-Request terminal-race reconciliation, live/unresolved Request, mismatched Request identity, blank Request ID, and the existing native inference regression suite.
- Dart formatter validation remains pending; no formatter PASS is claimed. Evidence is the terminal output supplied by the developer; the assistant did not execute the command and no local checkout SHA was supplied.
- Scope boundary: focused Desktop unit/regression tests only. No E2E, Backend Session transition, live macOS/TCC attribution, or overall ADR-080 acceptance is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED. All ADR-080 E2E remains deferred until complete CU-A through CU-H contract implementation and required dependencies are finished.
 

## 2026-11-15 — CU-A terminal cleanup fail-closed inventory (FOCUSED BACKEND TEST PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_computer_use_approval_store.py tests/test_computer_use_operation_store.py tests/test_agent_container_computer_use_composition.py tests/test_computer_use_task_session_lifecycle.py tests/test_computer_use_request_terminal_cleanup.py`
- Result: **82 passed, 5 subtests passed in 0.55s**.
- This validates the targeted Approval Store and Operation Store regression coverage, Agent Container composition, Session lifecycle, and Request terminal cleanup suite after adding fail-closed behavior for corrupt/non-regular persisted approval records.
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute the command; no local checkout SHA was supplied.
- Scope: focused backend regression tests only. No E2E, full ADR-080 acceptance, or live macOS/TCC attribution is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H contract implementation and required dependencies are finished.


## 2026-11-15 — CU-A durable Session file read hardening (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced check-then-read access for Session event ledgers and snapshots with a bounded regular-file reader using `O_NOFOLLOW`, `fstat` regular-file validation and a bounded read loop. This closes the symlink time-of-check/time-of-use gap and rejects oversized records before reading their contents.
- Added focused regressions for symlinked event ledgers, symlinked snapshots and oversized regular files.
- Source commits: `c730183f9610fa52c986bb9d828a2526bfd8d184`, `7f5f3bdd91502090c32653cde53c97554ee543ce`; test commit: `f83aaeb718a4b5fcf7f1d981f9e67991c8fdb882`.
- Local validation is pending. No PASS is claimed. Run the focused Session Store and lifecycle regression modules before treating this hardening as validated. This is not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — CU-A durable Session bounded no-follow reads (FOCUSED BACKEND TEST PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`: `pytest -q tests/test_computer_use_session_store.py tests/test_computer_use_task_session_lifecycle.py tests/test_session_provider_interaction_correlation.py tests/test_task_runner_computer_use_session_admission.py`.
- Result: **44 passed in 0.41s**.
- This validates Session Store persistence/read regressions, lifecycle handling, Provider interaction correlation, and Task Runner Session admission after introducing bounded no-follow reads for Session snapshots and event ledgers, including symlink and oversized-file rejection tests.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the command and no local checkout SHA was supplied.
- Scope: focused backend tests only. No E2E, full ADR-080 acceptance, or live macOS/TCC attribution is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — CU-A Session Store special-file and append-bound hardening (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Session lock, snapshot and event-ledger reads/writes now use no-follow and nonblocking regular-file opens with descriptor-level file-type checks; FIFO/special files are rejected before blocking operations.
- Event append now verifies the existing ledger size plus the encoded record remains within the configured aggregate ledger bound before writing.
- Added regressions for FIFO lock files, FIFO bounded reads, FIFO event-ledger append and aggregate append overflow.
- Commits: source c706a6c84e7c22d099683089859ef8be17915408, 51f691a5d6ebf7ef80abba0173b9942556db3f9d; tests a4c503c2b568d24dd37798741fc9a9bebc4ee3ee, cfc34b1fb82741c0825d9efc01d61351c3b3cb44.
- Local validation pending. No PASS is claimed. This is focused Session Store hardening, not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — CU-A Session Store special-file and append-bound hardening (FOCUSED LOCAL TEST PASS; DEVELOPER-REPORTED)

- From `backend/`, developer reran: `pytest -q tests/test_computer_use_session_store.py tests/test_computer_use_task_session_lifecycle.py tests/test_session_provider_interaction_correlation.py tests/test_task_runner_computer_use_session_admission.py`.
- Result: **48 passed in 0.52s**.
- The first run exposed a test-fixture assumption: the lock file was not guaranteed to exist before unlink. Regression setup now uses `unlink(missing_ok=True)`; test fix commit: `0e2a8704d143d8b40e707a711fc906e6533e7046`.
- This validates the focused FIFO lock/read/append rejection and aggregate event-ledger append-bound regressions together with the Session lifecycle, Provider correlation and Task Runner admission suites.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute tests and no local checkout SHA was supplied. Focused local validation only; no E2E or complete ADR-080 acceptance is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — CU-A Evidence Store duplicate JSON key rejection (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py`
- Result: **60 passed, 14 subtests passed in 0.36s**.
- The focused suite includes rejection of duplicate JSON object keys in durable evidence records and recovery journals, alongside evidence-store, capture, verifier and finalizer regressions.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command. This is focused local validation only, not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED; live TCC responsible-process attribution remains unproven.

## 2026-11-15 — ADR-080 CU-A Evidence Store duplicate JSON key rejection (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED; FOLLOW-UP RUN)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py`
- Latest result: **61 passed, 14 subtests passed in 0.30s**. An earlier run of the same command reported 60 passed, 14 subtests passed in 0.36s; this entry records the later run as the latest evidence.
- The suite covers Evidence Store persistence/recovery, duplicate JSON-key rejection, postcondition capture, independent verification and finalization regressions.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command and no local checkout SHA was supplied.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** All ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.

## 2026-11-15 — ADR-080 CU-A strict integer schema-version validation (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py`
- Result: **63 passed, 14 subtests passed in 0.31s**.
- The focused suite includes regressions rejecting boolean `schema_version` values in both recovery journals and persisted evidence records, alongside Evidence Store, postcondition capture, verifier and finalizer coverage.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command and no local checkout SHA was supplied.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.

## 2026-11-15 — ADR-080 CU-A verifier clock failure handling (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py`
- Result: **64 passed, 14 subtests passed in 0.34s**.
- This run includes the new regression proving that an exception from the injected verifier clock returns `unverified` with `verifier_clock_invalid` and no attestation candidate, plus the related Evidence Store, capture and finalizer suites.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command and no local checkout SHA was supplied.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.

## 2026-11-15 — ADR-080 CU-A verifier clock normalization regression (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py`
- Result: **65 passed, 14 subtests passed in 0.28s**.
- This run includes the clock callback exception and invalid timezone-offset regression cases. The timezone test fixture was corrected before this successful run.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command and no local checkout SHA was supplied.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.

## 2026-11-15 — ADR-080 CU-A timezone-naive persisted evidence timestamp rejection (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py`
- Result: **66 passed, 14 subtests passed in 0.35s**.
- This run includes the regression that corrupts a persisted observation's timestamp to remove its timezone and verifies that the independent Task verifier rejects it as malformed without producing an attestation candidate. The Evidence Store continues to reject timezone-naive timestamps at write time.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command and no local checkout SHA was supplied.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.

## 2026-11-15 — ADR-080 CU-A durable attestation duplicate-key rejection (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_completion_attestation_store.py tests/test_task_completion_finalizer.py tests/test_task_postcondition_verifier.py`
- Result: **41 passed, 5 subtests passed in 0.24s**.
- This run covers duplicate JSON object-key rejection for persisted completion attestations and the related finalizer and verifier regressions.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command and no local checkout SHA was supplied.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.

## 2026-11-15 — ADR-080 CU-A attestation schema-version type validation (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_completion_attestation_store.py tests/test_task_completion_finalizer.py tests/test_task_postcondition_verifier.py`
- Result: **42 passed, 5 subtests passed in 0.26s**.
- This run covers rejection of boolean values as persisted attestation schema versions, alongside attestation-store, finalizer and verifier regressions.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.

## 2026-11-15 — ADR-080 CU-A attestation deeply nested JSON rejection (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_completion_attestation_store.py tests/test_task_completion_finalizer.py tests/test_task_postcondition_verifier.py`
- Result: **43 passed, 5 subtests passed in 0.19s**.
- This run covers fail-closed handling of deeply nested persisted attestation JSON, alongside attestation-store, finalizer and verifier regressions.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — ADR-080 CU-A attestation invalid-Unicode JSON rejection (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_completion_attestation_store.py tests/test_task_completion_finalizer.py tests/test_task_postcondition_verifier.py`
- Result: **44 passed, 5 subtests passed in 0.20s**.
- This run validates fail-closed handling of a persisted JSON string containing an unpaired Unicode surrogate. The regression fixture was corrected in commit `27adec39326718ba979fdf7786b1cf070e40db7d` to write a single JSON Unicode escape, ensuring the test reaches UTF-8 canonicalization failure rather than only a digest mismatch.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — ADR-080 CU-A attestation candidate Unicode-scalar validation (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported command from `backend/`:
  `pytest -q tests/test_task_completion_attestation_store.py tests/test_task_completion_finalizer.py tests/test_task_postcondition_verifier.py`
- Result: **45 passed, 5 subtests passed in 0.19s**.
- This run validates rejection of an attestation candidate containing an actual unpaired Unicode surrogate. The test fixture uses `chr(0xD800)` rather than a literal backslash-u sequence; fixture correction commit: `102bca6b9a7779c17f3b523279284119cce99b86`.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local command.
- Scope: focused Backend regression tests only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.

## 2026-11-16 — Local AI Hardware & Model Tuning (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Scope: Desktop Hardware & Model Tuning UI, per-user settings persistence, and local GGUF provider parameter wiring.
- Source commits: `ca690e4d8d855fd2159717dfa8497b20f488a667`, `50f36cfb227722c0e18c683e0ef631824bd2e49d`, `1d1ee809c9263c8458211d32c16356209f49ac94`, `f5d956d668bbaa06d562776d19e79cfcd8631c51`, `9ed5a8bd1f29c32a21fdfcfa2e441863e69059cd`, `6249efb3828fd9712529f0f54dfed23fe9377028`, `57d91c54dc034f047eb75ac09e76e67f45f69521`, `56585afdf19e66c300665ab0accb968dec1f22fa`, `c40ce1d57786a356f65c41bbcfaa1a9cbc09287d`, `892fdeadbde0f37e1e398338f383151ffddc1d17`, `179a305f06fae7ae875bfdd94855b26d71576f67`.
- Added focused tests: `desktop/test/native_inference_tuning_settings_test.dart`. Existing Backend tests already assert that valid `threads`, `gpu_layers` and `context_size` values map to `--threads`, `--n-gpu-layers` and `--ctx-size` respectively.
- Commands not run by the assistant: `dart format --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/provider_panel.dart lib/services/native_inference_tuning_settings.dart test/native_inference_tuning_settings_test.dart`; `flutter test test/native_inference_tuning_settings_test.dart test/native_inference_service_test.dart test/screens/provider_panel_dynamic_test.dart`; `flutter analyze`; real local GGUF inference.
- **Status: SOURCE UPDATED; LOCAL VALIDATION PENDING.** No test/build PASS is claimed. Run the commands from `desktop/` on the developer's machine and verify the resulting Backend response includes the saved inference settings. Ollama is intentionally outside this tuning contract.

### 2026-11-16 — Hardware tuning code-review follow-up

- Static source review caught and corrected a stale token-budget display reference after the UI began rendering the persisted effective token budget, and made the resolved CPU thread count explicitly integer-typed.
- Follow-up source commits: `6778eefc361ad7f2aa51792eaaa05a680d46c75a`, `c8061233bf5e631556c53df1eb2d2e9b77811748`.
- No local Flutter/Dart command was executed. The batch remains **LOCAL VALIDATION PENDING**.

- Final UI wording follow-up commit: `a2a222d192822b572d9f931a8ad067c84bdce44c`; the clean state no longer claims a settings file was saved when first-run defaults are active.
- Added a request-body regression assertion for the GGUF `max_tokens` value (in addition to threads/GPU layers/context): source commit `a9484607ee77342bb5d6f847e387eae39a011cec`. Runtime settings are also surfaced from the Backend response in ProviderPanel (source commit `04a7cbcb08eb56421b92540c479d87c61c6d2509`, follow-up reset `04b5f0f7b4e12086f348b9243a44300c64627a7f`). Local execution remains pending.

## 2026-11-16 — Local AI hardware tuning validation (DEVELOPER-REPORTED)

- From `desktop/`, developer ran `dart format` over the five affected Dart files: **5 files formatted**. A second `dart format --set-exit-if-changed` reported **0 files changed**.
- Developer ran `flutter test test/native_inference_tuning_settings_test.dart test/native_inference_service_test.dart test/screens/provider_panel_dynamic_test.dart`: **all tests passed (+65)**.
- Developer ran `flutter analyze`: reported **101 issues**, comprising analyzer info-level findings and a warning. No error-level diagnostic appears in the supplied output. Findings include pre-existing project-wide lint debt and findings in touched files; this is not a clean-analyzer PASS.
- Follow-up source cleanup commits `29e367d2ce04e48a324c0dcaa3f1ee5d40cce344` and `ecb0cc79fc7a9687342a9eb4bef911dc3b550e3b` address the tuning-store unnecessary non-null assertion/constructor/list-element lints and the new test's relative lib import. These follow-ups have not yet been revalidated locally.
- **Status: FOCUSED TESTS PASS (developer-reported); FORMAT PASS; ANALYZER NOT CLEAN; POST-CLEANUP REVALIDATION PENDING.** Real GGUF inference with a captured Backend effective-settings report is still required for end-to-end acceptance.

## 2026-11-16 — Hugging Face package download reliability (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Implemented OS SecretStore-backed Hugging Face token management, authenticated loopback credential endpoints, origin-scoped bearer authorization, HTTP error classification, disk-space preflight and explicit network/storage error categories.
- Preserved `.myagent.partial` files and existing task recovery journal behavior for retryable failures; tokens are transient in-memory task state only and are excluded from journal serialization.
- Added focused Backend tests for token validation, authorization header scope, redirect credential stripping, disk-space checks, credential endpoint access control and token secrecy. Existing Ollama pull regression tests remain part of the validation gate.
- **Not validated yet.** Developer must run the commands below from the local checkout and report the complete output. Do not treat this batch as accepted until focused tests and formatter checks complete.
- Backend: `cd backend && pytest -q tests/test_hugging_face_review.py tests/test_hugging_face_model_package_download.py tests/test_hugging_face_model_package_recovery.py tests/test_native_inference_api.py tests/test_ollama_model_pull.py`
- Desktop: `cd desktop && dart format --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart && flutter test test/native_inference_service_test.dart`
- Manual checks: gated/private HF repository with a read token; invalid token; public repository without a token; interrupt/resume; insufficient free space; verify no Authorization header reaches redirected CDN/Xet hosts; verify Ollama pull remains unchanged.


## 2026-11-16 — Hugging Face metadata review Keychain regression (DEVELOPER-REPORTED FAIL; FIX COMMITTED; REVALIDATION PENDING)

- Developer-run command from `backend/`: `pytest -q tests/test_hugging_face_review.py tests/test_hugging_face_model_package_download.py tests/test_hugging_face_model_package_recovery.py tests/test_native_inference_api.py tests/test_ollama_model_pull.py`.
- Result: **2 failed, 71 passed, 18 subtests passed in 1.65s**. Both failures were API metadata-review tests receiving HTTP 503 instead of the expected 200/502 because a Keychain read error prevented optional-token public metadata review.
- Fix committed on `main`: metadata review now treats an unavailable OS credential vault as “no optional token”; package-download token lookup remains strict and fails closed. Added regressions for both behaviors.
- This entry records the failure evidence only. The focused suite must be rerun locally before any PASS is claimed; formatter/analyzer and manual gated/public download checks remain separate gates.


## 2026-11-16 — Hugging Face review error-code stability (DEVELOPER-REPORTED FAIL; FIX COMMITTED; REVALIDATION PENDING)

- Developer reran the focused Backend command after the Keychain fallback: **1 failed, 74 passed, 18 subtests passed in 1.63s**. The sole failure was the generic review-service error mapping: HTTP 502 was correct, but the API leaked the free-form exception text `UPSTREAM UNAVAILABLE` instead of returning the stable code `HUGGING_FACE_REVIEW_FAILED`.
- Fixed the API boundary to map only the exact recognized upstream authentication/access codes to their dedicated 401/403 responses. All other review-service exceptions now map to HTTP 502 / `HUGGING_FACE_REVIEW_FAILED` without exposing exception text as a code.
- Added regression coverage for exact authentication-required and access-denied mappings. Existing generic-failure coverage asserts the stable fallback code.
- Re-run the focused suite locally before claiming PASS. No validation PASS is claimed for these follow-up commits.


## 2026-11-16 — Hugging Face package download and review focused validation passed (DEVELOPER-REPORTED)

- Developer ran the focused Backend command from `backend/`:
  ```bash
  pytest -q \
    tests/test_hugging_face_review.py \
    tests/test_hugging_face_model_package_download.py \
    tests/test_hugging_face_model_package_recovery.py \
    tests/test_native_inference_api.py \
    tests/test_ollama_model_pull.py
  ```
- Exact reported result: **76 passed, 20 subtests passed in 1.66s**.
- This supersedes the earlier pending revalidation note for the two Hugging Face metadata-review fixes and validates the listed focused Backend regression slice, including the Ollama pull regression suite.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the command.
- Scope limitation: this is focused Backend test evidence only. Desktop Dart formatting/Flutter tests/analyzer, real gated/public model downloads, interrupted-download resume, CDN credential stripping in a live transfer, disk-space behavior on the target machine and end-to-end GGUF inference remain separate validation items.
- **Status: FOCUSED BACKEND TEST PASS (developer-reported); broader Desktop/manual/end-to-end validation remains pending.**


## 2026-11-16 — Hugging Face OAuth denial callback regression (54 PASS / 1 FAIL; FIX COMMITTED; RE-RUN REQUIRED)

- Developer reran `flutter test test/native_inference_service_test.dart`: **54 passed, 1 failed**. The only failure was `Hugging Face OAuth PKCE handles user denial without exchanging a code`; the callback handler's `Completer.completeError` surfaced as an unhandled asynchronous error before the expected `StateError` assertion consumed it.
- Developer ran `flutter analyze`: **90 issues, all reported as `info` diagnostics**; no error- or warning-level diagnostic appears in the supplied output.
- Changed the denial callback to complete the callback future with a nullable no-code result. The main OAuth flow now converts that result into the expected `StateError`, keeping error propagation in the awaited flow and avoiding an unhandled completer error.
- This is a source-level correction committed to `main`; the assistant did not execute Flutter locally. Re-run the focused test and analyzer. No PASS is claimed for this correction; live OAuth and gated/public download checks remain pending.
- **Status: DEVELOPER-REPORTED 54 PASS / 1 FAIL; SOURCE FIX COMMITTED; REVALIDATION REQUIRED.**


## 2026-11-16 — Hugging Face Desktop OAuth loopback test correction (DEVELOPER-REPORTED COMPILE FAIL; FIX COMMITTED; RE-RUN REQUIRED)

- Developer reran `dart format` for the OAuth service, screen and test; all three files were formatted (3 changed). `flutter pub get` completed successfully.
- `flutter test test/native_inference_service_test.dart` did not start: compilation failed because `Socket.shutdown()` is not a Dart `Socket` API. `flutter analyze` independently reported the same error at `test/native_inference_service_test.dart:33:16` and **99 total issues**; the output contains numerous info-level lints and one error-level diagnostic.
- Replaced the unsupported half-close call with `await socket.close()`, which closes the request sink while the socket stream can still receive the HTTP response. This is a source-level correction only; it has not been executed locally by the assistant.
- Re-run formatting, the focused test and analyzer locally. Do not interpret this fix as a passing OAuth test; callback success/denial tests and live OAuth/download checks remain pending.
- **Status: DEVELOPER-REPORTED COMPILE FAIL; SOURCE FIX COMMITTED; REVALIDATION REQUIRED.**


## 2026-11-16 — Hugging Face public OAuth PKCE browser sign-in (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the device-code flow with public OAuth Authorization Code + PKCE (S256), using a cryptographically random verifier/state and one-shot HTTP callback bound only to 127.0.0.1. Browser login/consent returns directly to MYAGENT; users do not copy a code.
- Added the public Client ID and least-privilege `gated-repos` scope. The Hugging Face OAuth app must register `http://127.0.0.1/oauth/callback`; the ephemeral callback port is allowed by Hugging Face's native-app loopback redirect rule.
- The access token is sent only to the authenticated loopback credential endpoint and stored in Backend's OS-native SecretStore. Public model access remains available without sign-in; after approval, a package task blocked by authentication automatically retries.
- Added Desktop regressions for PKCE URL parameters, invalid-state rejection, successful callback/token exchange/credential persistence, and user denial. Existing Backend SecretStore, token secrecy, origin restriction, CDN redirect stripping, package resume and Ollama regressions remain relevant.
- Commands to run from `desktop/`:
  ```bash
  dart format --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
  flutter test test/native_inference_service_test.dart
  flutter analyze
  ```
- If dependencies are not already resolved, run `flutter pub get` first. Manual checks: public GGUF download without connection; gated download opens browser; after consent callback returns and pending package automatically retries; denial/timeout/state mismatch are handled; Disconnect removes the credential; no token, verifier or authorization code appears in logs or journals; Ollama remains unaffected.
- Evidence provenance: source and test changes were committed through GitHub; the assistant did not execute local Dart/Flutter commands. No PASS is claimed.
- **Status: SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING.**


## 2026-11-16 — Hugging Face Desktop OAuth focused validation PASSED (DEVELOPER-REPORTED)

- Developer ran from `desktop/`:
  ```bash
  flutter test test/native_inference_service_test.dart
  flutter analyze
  ```
- Focused Desktop service suite: **55 tests passed; all tests passed**. This includes the OAuth PKCE callback success and user-denial regression cases after the nullable callback-result correction.
- `flutter analyze`: **90 issues, all `info` diagnostics** in the supplied output; no warning or error diagnostics were reported. This is not a zero-lint result, but the analyzer run completed without errors.
- Dependencies resolved successfully. The 21 packages with newer versions outside the current dependency constraints are informational and were not upgraded.
- Evidence provenance: output was supplied by the developer in the conversation; the assistant did not execute Flutter locally.
- Scope limitation: this validates the focused Desktop service test file only. It does not establish full Desktop suite, formatting gate, live browser OAuth, public/gated model downloads, resume, SecretStore behavior on the user's machine, or end-to-end inference.
- **Status: FOCUSED DESKTOP TESTS PASS (55); ANALYZER COMPLETES WITH 90 INFO-LEVEL ISSUES; LIVE END-TO-END CHECKS PENDING.**
## 2026-11-16 — Hugging Face gated model licence/access UX (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Scope: Backend catalog metadata, Desktop Native Inference gated-download interaction, and focused regression fixtures.
- Hub gated metadata is normalized from true / auto / manual and propagated through catalog search/detail responses. Desktop model details display access status.
- For a gated model, clicking Download now opens an in-app dialog with the model/license metadata, an external Hugging Face model-page action, and an explicit user-confirmed continuation. Hugging Face remains responsible for recording terms acceptance/access requests; manual author approval may still be required. A later HUGGING_FACE_ACCESS_DENIED failure retains the exact package detail and exposes an in-app review/retry action.
- Public models retain the existing direct download flow. Package pinning, digest checks, credential origin restrictions, CDN redirect stripping, and safe partial-file resume are unchanged.
- Regression coverage added/updated in backend/tests/test_model_catalog.py, backend/tests/test_native_inference_api.py, and desktop/test/native_inference_service_test.dart.
- Source/test commits: 77b5b9d69c31457896d879be21b25ac7ca5f9647, 9f0eb922f159e127ab657f54a824ef97f8d3961c, 6270f76be382278ff65ab1b970c5923f33ef444f, 752528b29597e366870a8f0511007a38a02b327e, 32a739e2bfd15d88db41e36795eb51233e972a47, edaff19e5972ac2ea441a5cf349a43db7b092cbe, 789910bf7f3181d460c6b57fbbb666d83bf4ab36, 322c5aa27bb9857c920bd7355d6b486f947cd05b, 784a5cde582ea7445c56c3e58b429a37174d6c66, a4c6e35bfc4da4f30fcbdc8a1fe77646bde86880, 103be909684f17e10712165886844a29b44edd9f, 3df238b788e4447d00f536950235dac4700c72c2, e4518c13e2b77e902b3fddad679ac162bf13033f, e5a22938fbf812453f17e6e07029a6a1d2f8a853, 4501970ef2820a1c02d960e0d8e0784caf703b9e.
- The assistant did not run local Python/Dart/Flutter commands. Required local validation:
  - Backend: pytest -q tests/test_model_catalog.py tests/test_native_inference_api.py
  - Desktop (from desktop/): dart format --set-exit-if-changed lib/screens/native_inference_screen.dart test/native_inference_service_test.dart && flutter test test/native_inference_service_test.dart
  - Manual: public model downloads without extra prompt; gated model opens the in-app prompt; browser acceptance/request returns to MYAGENT; immediate/approved access starts the pinned package; manual approval pending remains denied until approved; resume preserves only safe partial bytes; Ollama unaffected.
- Status: SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING. No PASS claimed.


## 2026-11-16 — Local inference attachment/vision Backend regression validation passed (DEVELOPER-REPORTED)

- After commit `2fc05fee1d7a71edeb89cfd4c0c1be215eb53a71` corrected the GGUF vision API test fixture to use the actual image byte sequence, the developer reran from `backend/`:
  ```bash
  pytest -q tests/test_native_inference_api.py tests/test_ollama_inference.py tests/test_gguf_vision_inference.py
  ```
- Result: **74 passed, 23 subtests passed in 1.62s; 0 failures**.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the command.
- Scope: this confirms the focused Backend native inference API, Ollama inference and GGUF vision regression slice. It does not validate the Flutter/Desktop attachment picker and composer, full repository suites, or live model/hardware inference. The broader Chat Attachment Contract remains subject to its remaining Desktop/manual acceptance checks.
- **Status: FOCUSED BACKEND REGRESSION PASS (developer-reported); Desktop and end-to-end attachment validation remain pending.**


## 2026-11-17 — Batch 3 MLX image generation source and regression tests committed (LOCAL VALIDATION PENDING)

- Source changes on `main` add the MLX-Gen 0.38.0 adapter, authenticated image model inventory/activation/generation endpoints, shared Local AI Setup package-type support, nested model snapshot file review, Git blob SHA-1 verification and transient ChatAssetManager output registration.
- Focused regression source added/updated:
  - `tests/test_image_generation_mlx.py`
  - `tests/test_model_source_contract.py`
  - `tests/test_hugging_face_model_package_download.py`
  - `tests/test_hugging_face_model_package_recovery.py`
  - `tests/test_hugging_face_review.py`
  - `tests/test_native_inference_download_api.py`
  - `desktop/test/native_inference_service_test.dart`
- Desktop service now exposes optional `packageType='mlx_image'`, downloaded image inventory, exact model activation and transient image generation; existing GGUF callers retain the default.
- The assistant did not execute Python, Flutter, Dart, formatter, analyzer, model downloads or generation. No local validation PASS is claimed.
- Required Backend commands from `backend/`:
  ```bash
  python -m unittest tests.test_model_source_contract tests.test_hugging_face_review tests.test_hugging_face_model_package_download tests.test_hugging_face_model_package_recovery tests.test_native_inference_download_api tests.test_image_generation_mlx -v
  python -m compileall -q agent/inference/model_sources.py agent/inference/model_package_downloader.py agent/inference/hugging_face_model_package_tasks.py agent/inference/image_generation_mlx.py agent/inference/hugging_face_review.py api/native_inference.py api/image_generation.py main.py tests/test_model_source_contract.py tests/test_hugging_face_review.py tests/test_hugging_face_model_package_download.py tests/test_native_inference_download_api.py tests/test_image_generation_mlx.py
  git diff --check
  ```
- Required Desktop commands from `desktop/`:
  ```bash
  dart format --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart
  flutter test test/native_inference_service_test.dart
  ```
- Manual acceptance still requires explicit runtime provisioning at `runtimes/mlx-gen`, Apple Silicon/Metal confirmation, download through Local AI Setup, exact model activation, a real generated image, transient asset retrieval, explicit save/reload, cancellation/timeout cleanup and confirmation that activation/generation make no network requests.
- Status: **SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION AND REAL-DEVICE ACCEPTANCE PENDING.**


## 2026-11-17 — Batch 3 Local AI Setup image-model discovery and activation UI (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added an explicit Hugging Face `text-to-image` catalog task filter while retaining `gguf` as the default search contract. Image-model detail now exposes a bounded package file list with nested relative paths, LFS SHA-256 or Git blob SHA-1 identity; unsafe paths and executable/code extensions are excluded.
- The existing Desktop model-package task drives MLX image model acquisition through the same authenticated/resumable/cancellable downloader and managed storage. No parallel downloader or runtime auto-installer was introduced.
- Local AI Setup now presents the downloaded image-model inventory and exact revision activation. The UI preserves declared-versus-verified semantics and does not claim successful generation from activation.
- Added Backend catalog/API regressions and a Desktop service regression. These source tests have not been executed by the assistant. Developer-local focused Backend tests, compileall, Dart formatting and Flutter tests are required before treating this UI slice as validated.
- Unified Chat generation controls, real Apple Silicon generation, asset retrieval/save, cancellation/timeout and network-isolation acceptance remain open.

## 2026-11-17 — Batch 4 image editing implementation (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added MlxGenImageGenerationAdapter.edit and authenticated POST /api/v1/image-generation/edit. Requests bind exact activated model/runtime fingerprints and request/conversation-owned source and optional mask asset IDs.
- Capability admission is model-specific: image-to-image requires an explicit image-to-image public task and advertised edit/latent mode; inpainting additionally requires explicit mask support. Mask dimensions must exactly match the source; mask bytes are normalized to binary grayscale PNG (white repaints, black preserves).
- Source bytes are never mutated. Every successful edit creates a separate transient generated asset with source_asset_id lineage. Existing explicit generated-asset save remains the only persistence path.
- The adapter reuses managed executable pinning, offline environment, serial lock, bounded prompt, 30-minute timeout, cancellation/process reaping and private temporary cleanup.
- Added Backend regressions for image-edit task/mode/mask capability parsing and registry evidence merging, plus authenticated API shape/evidence and Desktop service regressions.
- Validation evidence: not run by the assistant; no local test, compile, Ruff, Flutter, real-runtime or visual-quality PASS is claimed. Run the focused Backend and Desktop commands and test on Apple Silicon with exact models that advertise the required capabilities.

## 2026-11-17 — Batch 6 Desktop Flutter validation passed (DEVELOPER-REPORTED)

- Developer supplied terminal output after pulling commit `c3cd7000d5c24f3a55e77f2e0fb5f8be15e9d916`.
- Focused image/chat/native-inference regression command:
  `flutter test test/chat_image_asset_service_test.dart test/chat_image_task_policy_test.dart test/unified_image_chat_controls_test.dart test/widgets/conversation_timeline_test.dart test/native_inference_service_test.dart`
  **102 tests passed; 0 failures**.
- Full Desktop suite: `flutter test` — **603 tests passed; 0 failures** (`All tests passed!`).
- This rerun verifies the generated-image timeline test after separating the image-card key from the inner Image key. It supersedes the earlier developer-reported 602-pass/1-failure run caused by the malformed test fixture, and the subsequent 101-pass/1-failure duplicate-key assertion.
- Evidence is developer-provided terminal output; the assistant did not execute these local commands.
- Still pending: final formatter check, Flutter analyzer follow-up (previous run reported 115 diagnostics, no errors), full Backend suite/compile/static checks, and all real Apple Silicon MLX runtime, RAM/latency/quality/stability, offline, cancellation and full ordinary-Chat conversation acceptance gates.
- Status: **DESKTOP FLUTTER TEST GATE PASSED; BATCH 6 AND MULTIMODAL ACCEPTANCE PENDING**.


## 2026-11-17 — Batch 6 full Desktop suite and formatter dry-run (DEVELOPER-REPORTED)

- Developer supplied terminal output after fast-forward pull to root-context commit `2b9ca1fd5` (implementation source unchanged from the previously validated main revision).
- Full Desktop `flutter test`: **603 tests passed; 0 failures** (`All tests passed!`). This is a fresh full-suite run and confirms the focused 102-test pass recorded above.
- Formatter check command: `dart format --output=none --set-exit-if-changed lib test`. It reported **118 files scanned, 101 files would change**. Because `--output=none` was used, this is a dry-run report; it does not establish that files were rewritten. Formatting gate is **NOT PASSED**; broad formatting changes are intentionally not applied.
- The shell was already in `desktop`; the extra `cd desktop` returned “No such file or directory”. Subsequent Flutter and formatter commands still ran from the correct Desktop directory, as confirmed by test paths.
- Previous post-fix analyzer run: **110 info diagnostics, 0 warnings, 0 errors** (developer-reported). No fresh analyzer run was included in this terminal output.
- Evidence is developer-provided; assistant did not execute local commands.
- Remaining: review formatter scope and analyzer infos safely, then complete real Apple Silicon MLX model/performance/RAM/visual quality/stability/offline/cancellation and full ordinary-Chat acceptance.
- Status: **FULL DESKTOP TEST GATE PASSED; FORMATTER GATE OPEN; BATCH 6 NOT ACCEPTED**.

## 2026-11-17 — Full Desktop analyzer output triaged; image dropdown deprecations migrated (LOCAL REVALIDATION PENDING)

- Developer supplied the complete `cd desktop && flutter analyze --no-pub` output: **110 info diagnostics, 0 warnings, 0 errors**. This is a successful analyzer execution with informational lints remaining, not a clean analyzer gate.
- Scoped findings: two deprecated `DropdownButtonFormField.value` usages in `unified_image_chat_controls.dart`; informational style lints in image asset/native inference/timeline files; remaining findings span Main, Computer Use, WebView, native inference screen and tests and are not automatically attributed to the image-chat batch.
- Migrated both image-chat dropdowns to `initialValue`. Their keys now include the externally supplied selection so parent-driven model/task changes reinitialize the FormField instead of leaving stale internal selection state.
- Added a widget regression covering externally changed model and task selections. Source commits: `5819a21bdab18b9734aec9ad0d0eae33f48ddbaf` and `b802cd98a83c2ab7699e78e22f2e576649de2fcc`.
- The developer-provided 110-info output predates these commits; no post-change analyzer/test PASS is claimed. Pull latest `main`, rerun the focused widget test and full analyzer, then provide the output. Batch 6 remains OPEN / NOT ACCEPTED pending device/MLX acceptance.

## 2026-11-17 — Developer validation after image-chat dropdown migration

- Developer pulled `main` through `d65263f79` and ran `flutter test test/unified_image_chat_controls_test.dart`: **3 tests passed**.
- Developer reran `flutter analyze --no-pub`: **108 info diagnostics**, with no warning/error diagnostics shown. This is two fewer info diagnostics than the preceding 110-info run; the two deprecated dropdown-value findings are absent. This is not a clean analyzer gate.
- Formatting check was invoked with `dart format --output=none --set-exit-if-changed` and reported `Changed test/unified_image_chat_controls_test.dart` / `Formatted 2 files (1 changed)`. Since `--output=none` is a check-only mode, the test file remains unformatted; formatter gate is **NOT PASS** until the file is actually formatted and rechecked.
- No formatter or test result is claimed beyond the developer-supplied output. Next: run `dart format test/unified_image_chat_controls_test.dart`, then repeat the check-only formatter command and focused widget test. Batch 6 remains OPEN / NOT ACCEPTED pending device/MLX acceptance.

## 2026-11-17 — Focused image-chat formatter gate PASS

- Developer formatted `test/unified_image_chat_controls_test.dart` locally, then reran the scoped check-only command for `unified_image_chat_controls.dart` and `unified_image_chat_controls_test.dart`.
- Reported result: `Formatted 2 files (0 changed)`. **Scoped formatter validation: PASS.**
- The formatter's initial invocation changed the test file locally. The resulting formatted source diff has not yet been supplied/synchronized to `main`; do not treat the local formatting edit as committed. Request the exact `git diff -- test/unified_image_chat_controls_test.dart` (or equivalent patch) to review and apply it.
- Focused widget test remains developer-reported PASS (3 tests). Latest full analyzer remains 108 info diagnostics with no warnings/errors shown. Batch 6 remains OPEN / NOT ACCEPTED pending Apple Silicon MLX/device acceptance.

- Follow-up synchronization: reviewed the developer-provided formatting-only diff and applied it to `desktop/test/unified_image_chat_controls_test.dart` on `main` in commit `181c319216a84405079cd9b31e10df0d2fe0e647`. No behavioral source changes were included.

## 2026-11-17 — Targeted image-chat analyzer cleanup committed (local revalidation pending)

- Developer-reported `flutter analyze --no-pub` on `main` revision `28e206c39`: **108 info diagnostics, 0 warnings, 0 errors**. This is not a clean analyzer result; the supplied output identifies eight informational findings in `chat_image_asset_service.dart` and one redundant import in its focused test.
- Applied behavior-preserving Dart lint cleanups only to `desktop/lib/services/chat_image_asset_service.dart`: null-aware map entries and string interpolation for local asset endpoint construction. Removed the redundant `dart:typed_data` import from `desktop/test/chat_image_asset_service_test.dart` (the Flutter services import already provides the used typed-data symbols).
- Source commit: `b7daa86ab78ce334d783e7c908c410c25dcc81f6`; focused test import cleanup: `0efc1733e38806179897517219e482e4bab0c7c1`.
- No local commands were run by the assistant. **Retest pending:** pull `main`, rerun `flutter analyze --no-pub` and `flutter test test/chat_image_asset_service_test.dart`. The pre-change analyzer output is evidence for revision `28e206c39`, not for the new commits. No post-change PASS is claimed.
- Findings in `native_inference_service.dart`, `main.dart`, Computer Use, WebView and unrelated tests remain untouched; they require separate bounded reviews. Batch 6 remains OPEN / NOT ACCEPTED pending the documented real Apple Silicon MLX and full-conversation acceptance gates.

## 2026-11-17 — Targeted Chat image asset cleanup revalidated by developer

- Developer pulled `main` from `28e206c39` to `18322b47b` with `git pull --ff-only origin main`.
- Developer ran `flutter test test/chat_image_asset_service_test.dart`: **6/6 tests passed**.
- Developer reran `flutter analyze --no-pub`: **97 info diagnostics, 0 warnings, 0 errors**. This is a reduction from 108 infos on the preceding revision; the 10 service diagnostics and one redundant test import targeted in the cleanup no longer appear in the supplied output.
- Evidence is developer-provided terminal output. No local test/analyzer command was run by the assistant. The full analyzer is not clean; remaining infos are outside this completed narrow cleanup.
- Next: run the broader focused Chat image regression set (`chat_image_asset_service_test.dart`, `chat_image_task_policy_test.dart`, `unified_image_chat_controls_test.dart`, `conversation_timeline_test.dart`, and `native_inference_service_test.dart`). Do not mass-fix unrelated analyzer infos. Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and complete end-to-end device acceptance.

## 2026-11-17 — Focused Unified Chat image regression suite passed

- Developer-reported command from `desktop/`: `flutter test test/chat_image_asset_service_test.dart test/chat_image_task_policy_test.dart test/unified_image_chat_controls_test.dart test/widgets/conversation_timeline_test.dart test/native_inference_service_test.dart`.
- Exact terminal result: **103 tests passed; no failures reported** (`00:01 +103: All tests passed!`).
- Evidence provenance: terminal output supplied by the developer; no local Flutter command was run by the assistant.
- This closes the focused five-file Desktop regression gate only. It does not establish a full Flutter suite pass, real MLX execution, visual quality, memory/latency, cancellation/process-reaping, offline isolation or complete end-to-end acceptance.
- Next acceptance work remains the Batch 6 target-device checklist in `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`. Batch 6 remains OPEN / NOT ACCEPTED.

## 2026-11-17 — Full Desktop Flutter suite passed (DEVELOPER-REPORTED)

- Developer pulled `main` from `5199c2b7f` to `4dbd77e5e` with `git pull --ff-only origin main`.
- From `desktop/`, developer ran the complete Desktop suite: `flutter test`.
- Exact terminal result: **606 tests passed; no failures** (`00:11 +606: All tests passed!`).
- The run included the full Desktop test inventory, including the chat model picker regression tests previously recorded as a focused 59-test pass.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute Flutter or other local commands.
- Dependency resolution completed successfully. The notice that 22 packages have newer versions incompatible with current dependency constraints is informational; no dependency upgrade was performed or required for this test pass.
- This confirms the full Flutter test gate only. It does not establish a fresh analyzer/formatter pass, macOS visual QA, live provider OAuth, or Apple Silicon MLX runtime, performance, memory, image-quality, offline, cancellation, and end-to-end acceptance.
- **Status: FULL DESKTOP FLUTTER TEST SUITE PASS (606); remaining platform/device acceptance gates stay open.**



## 2026-11-17 — Local GGUF provider details overflow fix (LOCAL REVALIDATION PENDING)

- Developer pulled `main` from `b09c3f24e` to `dfc2f9818` and reran `flutter test --concurrency=1 -r expanded test/screens/provider_panel_dynamic_test.dart`.
- The prior FakeAsync/filesystem stall no longer occurred. The run exposed a real layout failure in `shows the main GGUF and mmproj as separate Provider artifacts`: `RenderFlex overflowed by 169 pixels` in `provider_panel.dart` while the local provider detail view had only 211 px of vertical space.
- Changed the local provider detail content to a `SingleChildScrollView`, preserving the surrounding provider header and request lifecycle panel. Added an explicit `tester.takeException() == null` regression assertion after selecting the local provider.
- Source commits: `4ff667e12403d4d445b8884be605fdbb4a69d69d`, `ba66c09004e8d57e11f17e391e1c6f998224827c`, `2a6c9c3dea2c5329d81d4f6aac7f71c5c71206ae`; test commit: `0a97c8528828fa62de54933a004dbf6485bf4984`.
- This is a narrow UI layout correction; no provider persistence, inference, backend data, or user-local data was changed. The developer's local `backend/data` changes and untracked files were left untouched.
- **Validation status: PENDING.** The reported run is pre-fix evidence; rerun the isolated test on the latest `main`, then the four-file provider/chat regression suite. Do not claim PASS until the post-fix terminal output is supplied.


## 2026-11-17 — Provider panel overflow fix revalidated by developer

- Developer pulled `main` from `dfc2f9818` to `dcdc36182` using `git pull --ff-only origin main`.
- Isolated command: `flutter test --concurrency=1 -r expanded test/screens/provider_panel_dynamic_test.dart`.
- Exact reported result: **7 tests passed; no failures** (`00:00 +7: All tests passed!`). The local GGUF/mmproj artifact test completed without the previous 169 px RenderFlex overflow.
- Focused four-file regression command: `flutter test test/models/chat_attachment_policy_test.dart test/services/provider_definition_service_test.dart test/screens/provider_panel_dynamic_test.dart test/screens/agent_home_vision_provider_test.dart`.
- Exact reported result: **28 tests passed; no failures** (`00:01 +28: All tests passed!`).
- Evidence provenance: developer-supplied terminal output. Dependency resolution completed; the notice about 22 packages with newer versions incompatible with current constraints is informational and no dependency upgrade was made.
- **Status: focused provider/chat regression gate PASS (28 tests).** This does not establish a full Desktop suite, analyzer/formatter gate, or platform/device acceptance. The next bounded check is the scoped Flutter analyzer command for the affected provider/chat source files.


## 2026-11-17 — Picker Scrollable finder correction (LOCAL REVALIDATION PENDING)

- Developer reran the focused eight-file Flutter suite after commit `7fc62797`: **43 tests passed and 1 failed**. The failure was a test-framework type error in `scrollUntilVisible`: the test passed the keyed `ListView` finder where Flutter requires a finder resolving to its descendant `Scrollable`.
- Updated the test to locate the `Scrollable` beneath the keyed picker ListView and use that finder for the three speech-specialty scroll operations. This is a test-only correction; production code is unchanged.
- Source commit: `f3e482fe33c75181d95ebf9f67d12468769e04b2`.
- **Revalidation pending:** rerun the focused eight-file suite locally after pulling this commit. The previous 43/1 result is not a pass for this correction.


## 2026-11-17 — Picker lazy-list assertion correction (LOCAL REVALIDATION PENDING)

- Developer reran the focused eight-file Flutter suite after the Scrollable finder correction: **44 tests passed and 1 failed**. Scrolling completed without a framework type error, but the test asserted three off-screen specialty headings simultaneously. The picker intentionally uses a lazy ListView, so earlier off-screen children can be disposed as the test scrolls to later sections.
- Updated the test to assert each specialty heading immediately after scrolling it into view. The Speech Model row's disabled-selection assertion remains after scrolling to that row. Production code is unchanged.
- Test-only commit: b44190494f9919987e8fe365749a5daec948ec05.
- **Revalidation pending:** rerun the same focused eight-file suite on the latest main. The reported 44/1 run is a failure and does not establish a PASS.


## 2026-11-17 — Focused eight-file Chat/provider regression suite PASS (DEVELOPER-REPORTED)

- Developer pulled `main` from `09ef83a9f` to `d57f01a43` using `git pull --ff-only origin main`.
- From `desktop/`, developer ran `flutter test --concurrency=1 -r expanded` against `test/models/chat_model_router_test.dart`, `test/widgets/chat_image_generation_controls_test.dart`, `test/screens/agent_home_provider_selector_test.dart`, `test/screens/agent_home_vision_provider_test.dart`, `test/widgets/agent_home_cancellation_test.dart`, `test/screens/provider_panel_dynamic_test.dart`, `test/models/chat_attachment_policy_test.dart`, and `test/services/provider_definition_service_test.dart`.
- Exact terminal result: **45 tests passed; no failures** (`00:05 +45: All tests passed!`). This validates the focused eight-file regression gate, including the chat model picker lazy-list test that had failed in the preceding runs.
- Evidence provenance: developer-supplied terminal output. The assistant did not execute Flutter locally. Dependency resolution completed; the notice that 22 packages have newer versions incompatible with current constraints is informational and no dependency upgrade was performed.
- This is not a full Desktop test-suite, analyzer, formatter, or platform/device acceptance result. Continue with the scoped analyzer gate for the affected Chat/provider files; formatter work previously identified for `provider_panel.dart` and `provider_panel_dynamic_test.dart` remains separate and must not be assumed complete.
- **Status: focused eight-file Chat/provider regression gate PASS (45).**

## 2026-11-17 — Scoped Chat/provider analyzer review and style cleanup

- Developer-reported scoped `flutter analyze --no-pub` on the pulled revision `badec8133` completed with **17 info diagnostics, 0 warnings and 0 errors** across seven requested paths. The diagnostics were style-only: null-aware collection elements/operators, flow-control braces and string interpolation.
- Applied narrow style-only edits on `main` to `desktop/lib/main.dart`, `desktop/lib/screens/provider_panel.dart` and `desktop/lib/services/provider_definition_service.dart`. No behavior change was intended; the analyzer has not yet been rerun against these edits.
- **Post-change analyzer validation pending.** Dart formatting is also still pending for the previously identified `desktop/lib/screens/provider_panel.dart` and `desktop/test/screens/provider_panel_dynamic_test.dart`; no formatter pass is claimed.
- The previously developer-reported focused eight-file Chat/provider suite remains **45/45 passed** on its tested revision; it has not yet been rerun after this style-only cleanup.

## 2026-11-17 — Follow-up analyzer correction (post-change validation pending)

- Developer-reported scoped analyzer after the prior style cleanup: **5 warnings and 2 info diagnostics**, with no error diagnostics. The warnings were caused by incorrectly applying null-aware collection markers to non-null map keys/list elements; the two remaining infos were conditional map-entry null checks.
- Corrected the collection expressions using nullable map spreads and a null-check pattern for the optional sidecar label. No behavior change is intended.
- The latest source commits are on `main`; rerun the same seven-path analyzer command before claiming a clean result. Focused regression tests and Dart formatting have not yet been rerun for this correction.

## 2026-11-17 — Final scoped analyzer lint correction

- Developer-reported analyzer after the previous correction: **1 info, 0 warnings, 0 errors** (`use_null_aware_elements` at `desktop/lib/screens/provider_panel.dart:276`).
- Replaced the remaining conditional map entry with Dart's null-aware map element syntax in commit `d698f9d7ff81444ab0477e4ac0dc777019a0e9a6`. This is intended as a syntax-only change; post-change analyzer, focused tests, and formatting remain pending.
## 2026-11-17 — Correct invalid null-aware map entry

- Corrected `desktop/lib/screens/provider_panel.dart` to use a valid conditional map entry (`if (projectorPath != null) 'mmproj_path': projectorPath,`) after developer-reported analyzer diagnostic `invalid_null_aware_operator`.
- Commit: `0a2e8e34a4b78ee9e14941e37266eddf238d80af`.
- Post-change local analyzer, focused regression tests, and formatting are pending; no PASS is claimed.

## 2026-11-17 — Null-aware GGUF sidecar map element

- Replaced the conditional map-entry null check with the Dart 3.8+ null-aware map value element (`'mmproj_path': ?projectorPath`) in `desktop/lib/screens/provider_panel.dart` following the developer-reported `use_null_aware_elements` info diagnostic.
- Commit: `9874cbc7ccb7fffc40676107441b6237a6dddf5`.
- Post-change local analyzer, focused regression tests, and formatting are pending; no PASS is claimed.


## 2026-11-18 — Add Local AI Providers mmproj picker focused Flutter validation PASS (DEVELOPER-REPORTED)

- Command, run from `desktop/`: `flutter test test/screens/provider_panel_dynamic_test.dart test/models/gguf_artifact_policy_test.dart`.
- Exact terminal result: `00:02 +10: All tests passed!` — **10 tests passed, no failures**.
- The run includes the Provider-panel dynamic Widget regressions and GGUF artifact-policy tests. This closes the focused two-file regression gate for the unified Add Local AI Providers scroll surface and managed Vision-projector classification/selection behavior.
- Dependency resolution completed. Flutter reported 22 packages with newer versions incompatible with the current dependency constraints; this is informational, and no dependency upgrades were performed.
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute Flutter locally. The terminal output did not include a Git SHA, so the exact checked-out revision is not independently established by this evidence.
- Scope limitation: this is not a full Desktop test-suite, analyzer, formatter, macOS visual-QA, or end-to-end local inference acceptance result.
- **Status: focused Provider/mmproj Flutter regression gate PASS (10).**

## 2026-11-18 — Managed projector package-association correction (LOCAL REVALIDATION PENDING)

- Developer-reported focused Flutter command immediately before this correction: `flutter test test/screens/provider_panel_dynamic_test.dart test/models/gguf_artifact_policy_test.dart` — **10 tests passed** (`00:02 +10: All tests passed!`). This validates the preceding picker/list implementation only, not the package-association correction below.
- Repository review identified why the projector can remain disabled despite appearing in the list: Backend inventory returns package projectors with `package_model_ids`, including nested projectors, while Desktop previously attempted to pair every projector only by same-directory adjacency. The Backend's package inventory can place the main GGUF at package root and the projector in a nested directory.
- Desktop now resolves non-empty `package_model_ids` against the runnable model inventory and enables the projector only when exactly one main model matches. Strict adjacent-file lookup remains the fallback when package association metadata is absent/empty; zero or multiple matches remain disabled.
- Regression fixture now puts the projector in a nested package subdirectory and supplies its package model ID, so it specifically exercises package-based association rather than adjacency.
- Commits: implementation `dab34e6a93390996c2ad17d72b05456d43381be3`; regression `fe316be9e755b2f0fbfcbc915a69cf0c1b08b363`; Desktop documentation `436203f9ad89a87c75c9c72f23b4a7dc8799db96`; protocol documentation `fbb6b0f8af829e316df58eb09c2baf1f82ef260e`.
- **Status: SOURCE + REGRESSION COMMITTED; POST-CORRECTION LOCAL VALIDATION PENDING.** The earlier 10-test PASS is not attributed to these new commits. No analyzer, formatter, full Desktop suite, visual QA, or real inference PASS is claimed.

## 2026-11-18 — Nested managed Vision-projector end-to-end correction (LOCAL REVALIDATION PENDING)

- Developer-reported command on commit `b2b4a5e63ca4ab3bb606a6f58bd56f4ecf458587`: `flutter test test/screens/provider_panel_dynamic_test.dart test/models/gguf_artifact_policy_test.dart` — **9 passed, 1 failed**. Failure at `provider_panel_dynamic_test.dart:343`: `createdPayload` remained null after selecting the nested projector.
- Root cause: Desktop picker pairing had been extended to use `package_model_ids`, but `ProviderDefinitionService.createLocalGguf` still rejected projectors unless they were adjacent to the main GGUF. The Backend vision runtime also searched only the model's immediate directory. Consequently the picker could close on selection, but Provider creation failed validation before the POST; nested projectors would also not have worked for actual image inference.
- Desktop projector resolution now recursively searches the main model package directory, rejects symlinks/non-regular files/out-of-package resolved paths, and requires exactly one non-empty auxiliary GGUF. Explicit nested projector selection is accepted only when it is the unique result of that same package-scoped resolver.
- Backend vision inference now recursively discovers the unique projector under the main model package, prunes symlink directories, rejects symlink candidates and resolved paths outside the package root, and retains size/readability checks.
- Added Desktop service coverage for nested projector Provider creation and Backend vision inference coverage for nested projector discovery. Existing ambiguity/missing-projector checks remain.
- Commits: Desktop resolver `342b6b47a0e27452db4d27d4f8e4685efa0503f7`; Backend resolver `44426e80af698abf4ed5d6440d732b7d0d2feb5a`; Backend regression `06323d3ac95a94edcfff3a93e2d226ad27664f85`; Desktop service regression `a394db0174ac3640f502e99470d5dc0af8b84ab2`; Desktop validation correction `1faa1a6d1b1509d23e0bb731f86a765057516857`; Backend fixture correction `c4d0443e2859ca87c9ecb9b5225097f53a4446f4`; UI copy `fd042a2a5ef214f6d062db5ec2bd4e24080a22e8`; formatting `13c636065850828928b8c0157c1af6a2b74bb149`.
- Contract/docs commits: `9d0df266664600b4b37f4fe62f237e253391a564`, `d5aaea98ed754911b37bb2ad1d3fa0acc1d76337`, `f7b925d8501fbee96a0f96a96361580d247f8ff6`, `a723105c32b47a24fce6a640e5f2358800558a60`, `15cf62a5de3afcae813f1469556ec3adabdefb46`.
- **Status: SOURCE + REGRESSION + CONTRACT UPDATES COMMITTED; LOCAL REVALIDATION PENDING.** No Flutter, Backend, analyzer, formatter, full-suite or real-model PASS is claimed for this correction.
- Follow-up hardening/tests: Backend symlink-file exclusion `b100944250bb270f1441ed4fd96a2ffb0f0e7dad`; Desktop nested-provider enrichment regression `2ed5fc741783b97a661fa363d228386300439490`; Widget enabled-state assertion `dcb320c7c8e5831291ff034f292724e4ebbc190b`. Documentation wording was reconciled in `a427c7055835ae7003fd1334340d1edd603cfd1f`, `1830371f8897e2da1b458934e3f5b752b4b0cc74`, `eea428170b1c09836317da622fd1880350fa72ac`, and `5b53986aef03ded7633351bebf2c0f55f5f06b0b`.
- Final review follow-ups: preserved the selected projector's original path spelling while using resolved paths only for containment/equality checks (`b7b496406841cb297be0b540681db1e214f48ed1`); expanded the Desktop service test to cover both Provider creation and list-time capability enrichment (`2ed5fc741783b97a661fa363d228386300439490`, `9b7a164f72cc11e754dc275fca3ac1f50afd3f85`, `4fa1e1518d52b9328e911b031beb7b303424064`). These remain source-level changes pending developer execution.
- Final protocol wording sync: loose-projector fallback is documented as the same strict recursive package-scoped lookup (`b134e9b5801efe37e554648f961211c4d99ab7e6`).
- Desktop regression test trailing-whitespace cleanup: `a69263bf3b98c3ae32aa11b48d89710fda6fcccf`.


## 2026-11-18 — Chat Text/Vision role-independence focused Flutter validation

- Developer-reported local command from `desktop/`: `flutter test test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart test/services/provider_definition_service_test.dart test/models/gguf_artifact_policy_test.dart test/native_inference_service_test.dart`.
- Pulled source revision prefix: `d74bf0bc3` (fast-forward from `761c74a3a`).
- Exact terminal result: **105 tests passed; 0 failures** (`00:02 +105: All tests passed!`). Dependency resolution succeeded. Flutter reported 22 packages with newer versions outside current dependency constraints; no upgrades were applied.
- This is developer-supplied local evidence and closes the selected five test targets at the pulled revision only. It does not imply full Desktop test-suite, analyzer, formatter, macOS visual QA, or real local inference acceptance.


## 2026-11-18 — Specialty TabBar model pickers (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Chat `+ Add Model` and Settings → Providers → Add Local AI Providers now use horizontal, scrollable specialty tabs. Each selected tab shows only its own specialty's model candidates; search remains available.
- Added Widget regressions for tab switching and for hiding candidates belonging to non-selected specialties in both pickers.
- Source commits: `53a8ce54e5ed56f11b22d8b7b0ec1dd1a5ff6b28`, `7e9cf40b045036fcaa6017d06bc148d65466474a`; test commits: `82cc9eb5e6166770ca7c8b29a6b080dd15d0606e`, `5067185a037349449907f9bd0fdc2e3d4a569dc2`.
- **Validation: NOT RUN locally.** Run `flutter test test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart` from `desktop/`, then scoped `dart format --output=none --set-exit-if-changed` for the four changed Dart files and `flutter analyze` on the relevant scope. No PASS is claimed.


## 2026-11-18 — Repair malformed GGUF family matcher

- Developer macOS build exposed a syntax error in `ProviderDefinitionService.isProjectorForModelFamily`: a replacement had truncated a RegExp expression and merged the following method documentation into the string literal.
- Replaced the damaged method with a complete fail-closed filename-family matcher and added direct regression coverage: `dolphin3-ollama.gguf` must not pair with `mmproj-Qwen3.8-27B-F16.gguf`; matching Qwen3.8 names must pair.
- Repair commit: `a6e5ddcfe0d292ad16023cbab707bd04237f437f`; regression test commit: `8d57cecc1459a88e5dbe687f87840e871c4fe3cf`.
- **Local verification remains pending.** Please pull `main`, run focused Flutter tests and `flutter run -d macos`; no build/test PASS is claimed from this environment.


## 2026-11-18 — Provider specialty TabBar focused validation PASS (DEVELOPER-REPORTED)

- Tested revision: `9b6cfdb4d` (developer pulled `main` with `git pull --ff-only origin main` from `d903b3d68`).
- Command from `desktop/`: `flutter test test/screens/provider_panel_dynamic_test.dart` — exact result: `00:01 +9: All tests passed!` (**9/9 passed**).
- Scoped formatting: initial check-only invocation reported the file as needing formatting; developer then ran `dart format test/screens/provider_panel_dynamic_test.dart` and reran `dart format --output=none --set-exit-if-changed test/screens/provider_panel_dynamic_test.dart`. Both final commands reported `Formatted 1 file (0 changed)`; formatter gate is PASS.
- Scoped analyzer from `desktop/`: `flutter analyze lib/screens/provider_panel.dart test/screens/provider_panel_dynamic_test.dart` — `No issues found! (ran in 2.0s)`; analyzer gate is PASS.
- Evidence provenance: terminal output supplied by the developer; commands were not executed by the assistant. Flutter dependency resolution noted 22 newer packages outside current constraints; no package upgrades were performed.
- **Status: focused Provider specialty Widget test, scoped formatter and scoped analyzer PASS.** This does not establish a full Desktop test-suite pass, full-project analyzer cleanliness, macOS visual QA, or real local-model inference acceptance.


## 2026-11-18 — Replace specialty TabBars with responsive sidebars (LOCAL VALIDATION PENDING)

- Replaced the horizontal specialty TabBar in Chat → Add Model and Settings → Providers → Add Local AI Providers with a shared vertical specialty sidebar. The sidebar uses MYAGENT design tokens, specialty-specific icon accents, selected-state treatment and live candidate counts.
- Widened both dialogs to a responsive desktop maximum of 1040 logical pixels and reorganized the content into a sidebar plus independently scrollable results pane. The manual GGUF picker remains in the local Provider dialog footer.
- Updated Widget regressions to verify sidebar navigation, specialty isolation, absence of TabBar widgets and the wider dialog layout.
- Source commits: Chat picker `ed35568b0a95d5dc5687b138e37f5da5ce170b4c`, interpolation correction `309bbefd23bcb57ca66a427560fcae561a88c92a`, Chat empty-state correction `836f5f4b6d9a2fbc8804de9f98cb67343a586c42`, local Provider picker `2093e7f9d55d4ea1040fbc5f5f7fa8e4c0e598eb`; Widget test commits: Chat `2d1aecd6ffce8d82cf28d3fa62f4dbf14f3a20d4`, Provider `8dd62e6047eaf8b16f818be314c748bc95442b45`.
- **Validation status: PENDING.** No Flutter test, formatter, analyzer, macOS build or visual acceptance PASS is claimed for this redesign. Developer must pull `main` and run the commands supplied in the handoff.


## 2026-11-18 — Chat Vision specialty Widget navigation correction (DEVELOPER-REPORTED FAIL; TEST FIX COMMITTED; REVALIDATION PENDING)

- Developer reran the four focused Flutter targets after pulling `c1610cd81`. The run failed in `agent_home_provider_selector_test.dart:367`: finder `chat-model-option-local-vision-vision` returned zero widgets.
- Source review confirmed that the Provider results list is scoped to the active specialty. The test had remained on Text and searched for the Vision-specific row key; the same multi-capability Provider is represented there by `chat-model-option-local-vision-text`. This was a test navigation error, not evidence that Vision capability filtering or Provider configuration was absent.
- Updated the test to assert the Provider's Text row, switch to the Vision sidebar entry, and then assert/select its Vision row. Production code and routing are unchanged.
- Test-only commit: `f66bd44356096109fb314c34020afba7979c10df`.
- **Status: FAIL on developer-reported revision; corrected test has not yet been rerun.** No PASS is claimed. Next: pull `main`, format the test file, rerun the same four-target Flutter command, then run the scoped analyzer.


## 2026-11-18 — Chat specialty picker test compilation correction (DEVELOPER-REPORTED COMPILE FAIL; TEST FIX COMMITTED; REVALIDATION PENDING)

- Developer pulled `8cf8a1971` and ran the four focused Flutter test targets. Compilation failed in `agent_home_provider_selector_test.dart:443` with `Undefined name 'pickerList'`.
- Source review found the previous Vision-navigation test edit had removed the local `pickerList` finder declaration, while a later speech-specialty scrolling section in the same Widget test still referenced it. Restored the finder immediately before the later scroll operation, using the existing stable `chat-model-picker-list` key. This is a test-scope/compile correction; Production code is unchanged.
- Test-only commit: `24ee8e83ac29cef7bd064b4782ec92ae088dad7b`.
- **Status: compile FAIL on developer-reported revision; corrected source has not been formatted or rerun.** No PASS is claimed. Next: pull `main`, format the test file, rerun the same four-target Flutter command, then run the scoped analyzer.


## 2026-11-18 — Selected Chat model chip assertion disambiguation (DEVELOPER-REPORTED TEST FAIL; TEST FIX COMMITTED; REVALIDATION PENDING)

- Developer reran the four focused Flutter targets after pulling `d23344c62`. The Widget test failed at the selected-model role assertion: `find.text('Text & conversation')` matched two Text widgets.
- Source review of `ChatModelChip` confirmed the duplicate is intentional: the selected Text chip renders the specialty label and the task-role summary, both with the same text. The prior `findsOneWidget` assertion was therefore ambiguous and did not indicate duplicate Provider chips or a routing defect.
- Replaced the text finder with a semantic assertion against the keyed `ChatModelChip` for `local-model`, checking `specialty.id == 'text'` and `taskRoleSummary == 'Text & conversation'`. No Production code changed.
- Test-only commit: `517076149cde6d86277557e06ccc3b9909014d1e`.
- **Status: focused test FAIL on developer-reported revision; corrected test has not yet been formatted or rerun.** No PASS is claimed. Next: pull `main`, format the test, rerun the four-target Flutter suite, then run scoped analyzer.


## 2026-11-18 — Chat picker Speech specialty test follows active-page navigation (DEVELOPER-REPORTED FAIL; TEST FIX COMMITTED; REVALIDATION PENDING)

- Developer reran the four focused Flutter targets after pulling `c4c1f9c3c`. The Chat picker Widget test failed in `scrollUntilVisible` with `StateError: Bad state: No element` while looking for the scrollable beneath `chat-model-picker-list`.
- Source review confirmed the test still treated Speech to text, Text to speech & audio output and their model rows as sections in one stacked list. The production picker intentionally mounts only the active specialty page; after reopening with a Text assignment, the active page is Text, so the test's attempt to scroll that page to Speech content was invalid. No Production defect was found.
- Reworked the test to navigate explicitly to the `stt` sidebar specialty and assert its heading inside the active results list, then navigate to `tts` and assert its heading and Speech Model row. The obsolete cross-specialty `scrollUntilVisible` calls were removed. No Production code changed.
- Test-only commit: `8946628c860642168548b69ac9fc950ae9ec93d0`.
- **Status: developer-reported run FAIL; corrected test has not yet been formatted or rerun.** No PASS is claimed. Next: pull `main`, format the test, rerun the four-target Flutter suite, then run scoped analyzer.


## 2026-11-18 — Unified Chat model picker focused validation PASS (DEVELOPER-REPORTED)

- Tested revision: `e6fe8495362110cadf723f3c1a83765131813291` (developer fast-forwarded `main` from `c4c1f9c3c` with `git pull --ff-only origin main`).
- From `desktop/`, command: `flutter test test/models/chat_model_router_test.dart test/widgets/chat_image_generation_controls_test.dart test/screens/agent_home_provider_selector_test.dart test/unified_image_chat_controls_test.dart` — exact terminal result: `00:02 +21: All tests passed!` (**21 tests passed**).
- Formatting command: `dart format test/screens/agent_home_provider_selector_test.dart` — developer terminal reported `Formatted 1 file (1 changed)`; formatting was applied. A separate check-only formatter run was not supplied.
- Scoped analyzer from `desktop/`: `flutter analyze lib/main.dart lib/widgets/chat_model_selection.dart lib/widgets/unified_image_chat_controls.dart test/screens/agent_home_provider_selector_test.dart test/widgets/chat_image_generation_controls_test.dart test/unified_image_chat_controls_test.dart` — exact result: `No issues found! (ran in 2.1s)` (**6 items analyzed**).
- Evidence provenance: command output supplied by the developer; no Flutter test/analyzer command was executed by the assistant. Dependency resolution noted 22 newer package versions outside current constraints; no dependency upgrades were performed.
- **Status: focused four-target Flutter tests PASS (21/21); scoped six-item analyzer PASS.** This does not establish full Desktop-suite coverage, a full-project analyzer pass, a clean formatter check, macOS visual QA, or real local image-generation/inference acceptance. The test suite is focused regression coverage for Chat model routing, Add Model image-generation controls, Agent Home Provider selection and unified image-chat controls.


## 2026-11-18 — Sent Chat image presentation and explicit prompt ownership (LOCAL VALIDATION PENDING)

- Scope: ordinary Chat user-image presentation only. The sent image is now rendered outside the user message bubble/card; any user-authored prompt remains in a separate text bubble. The pending Composer preview is unchanged.
- Sending an image with an empty prompt is blocked with guidance to enter the intended question. Removed the automatic Persian image-analysis prompt; no default instruction is sent on the user's behalf.
- Added ConversationTimeline Widget regression coverage for image-outside-bubble and image-only layout.
- Local validation required from `desktop/`:
  - `dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`
  - `flutter test test/widgets/conversation_timeline_test.dart`
  - `flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`
  - Rebuild/run macOS and visually verify sent-image layout, prompt separation and unchanged Composer preview.
- **Status: NOT RUN locally; no PASS is claimed.**

## 2026-11-18 — Selected Chat chip semantics finder follow-up (DEVELOPER-REPORTED FAIL; TEST FIX COMMITTED; REVALIDATION PENDING)

- Developer pulled `main` through `2746fa38c` and reran `flutter test test/screens/agent_home_provider_selector_test.dart` from `desktop/`. The test progressed through the picker interactions but failed at the exact-string semantics finder for `Gemma 3 4B, Image understanding` (0 matching semantics labels).
- Source inspection confirms `ChatModelChip` supplies the intended label through a `Semantics` widget. The exact-string finder was too strict for the composed semantics label exposed by Flutter's merged semantics tree. The test now uses a `RegExp` pattern for the intended label while keeping semantics enabled and retaining direct assertions on the keyed chip's `specialty.id` and `taskRoleSummary`.
- Test-only commit: `46f5fd3b224c78baa6531a6869e323e8b6ef36e3`. Production UI, Provider selection and task routing are unchanged.
- **Status: developer-reported focused test FAIL on `2746fa38c`; the revised assertion has not yet been run.** No PASS is claimed. Formatter, focused test and scoped analyzer remain pending.


## 2026-11-18 — Selected Chat chip semantics node correction (PRODUCTION ACCESSIBILITY FIX; LOCAL REVALIDATION PENDING)

- The developer reran the focused Agent Home test on `797f3725b`; the regex semantics finder still found no matching node. This disproved the previous hypothesis that the failure was only an exact-string matcher issue.
- Flutter source review identified the actual semantics-tree issue: the chip's outer `Semantics` wrapper did not request its own node, allowing descendant interactive semantics (including the nested remove `IconButton`) to affect how the label was exposed. Updated `ChatModelChip` to use `container: true` and `explicitChildNodes: true`, preserving the chip's accessible label/selected state as its own node and keeping the remove control as a child node. Restored the exact accessible-label assertion in the Widget test.
- Production accessibility commit: `ff1b98ec0f6f6e769a69c287be10c0c08cf29027`; test assertion commit follows this entry's implementation.
- **Status: previous developer-reported run FAIL on `797f3725b`. The new semantics implementation has not been run locally.** No PASS is claimed; formatter, focused test and scoped analyzer are pending.


## 2026-11-18 — Chat chip semantics assertion made implementation-focused (DEVELOPER-REPORTED FAIL; REVALIDATION PENDING)

- Developer pulled `987f621c5` and reran formatting, the focused Widget test and scoped analyzer. Formatter reported both targeted files changed; focused test still failed because `find.bySemanticsLabel` could not locate the label even after the production semantics wrapper was made an explicit container. Scoped analyzer reported one informational lint in `main.dart:3380` (`prefer_interpolation_to_compose_strings`), with no errors reported.
- Replaced the brittle semantics-tree finder with direct inspection of the `Semantics` widget owned by the keyed `ChatModelChip`. The regression now asserts the exact accessible label, `container` and `explicitChildNodes` configuration, while continuing to verify specialty and task role separately. This validates the accessibility contract at the widget boundary without assuming how Flutter's test semantics finder indexes the merged tree.
- Fixed the unrelated scoped analyzer info by using string interpolation in the local model label helper; output is unchanged.
- **Status: developer-reported focused test FAIL on `987f621c5`. The revised test and lint fix have not been run locally.** No PASS is claimed; formatting, focused test and scoped analyzer remain pending.


## 2026-11-18 — Correct Semantics widget label property access (DEVELOPER-REPORTED COMPILE FAIL; REVALIDATION PENDING)

- Developer pulled `d89b6266f`, formatting completed and the formatter check-only pass reported no changes. The focused Widget test failed to compile because Flutter's `Semantics` widget exposes its label through `properties.label`, not a direct `label` getter. Scoped analyzer reported the same single compile-time issue at test line 454.
- Corrected the assertion to read `chipSemantics.properties.label`. The semantics container and explicit-child-node assertions remain unchanged.
- **Status: developer-reported compile FAIL on `d89b6266f`; this property-access correction has not been run locally.** No PASS is claimed. Focused test and scoped analyzer revalidation pending.


## 2026-11-19 — Remove icons from selected Chat model chips (LOCAL VALIDATION PENDING)

- Removed the specialty icon from each selected-model Composer chip; the model name and task-role/specialty text remain. The hover-only upper-right remove overlay is unchanged.
- Added a focused Widget regression asserting that the chip contains no `Icon` before hover, while retaining the existing hover reveal/exit and overlay-position assertions.
- Production commit: `1d3371e1b63b1c7b6e195e78d319b4b1cfe53433`; test commit: `1793e928eb3cca5e41e7b3edb2de2f5c6a9e2f51`.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.


## 2026-11-19 — Compact selected Chat chip radius and glow (LOCAL VALIDATION PENDING)

- Reduced selected-model chip corner radius to 6 logical pixels in both the InkWell hit surface and chip decoration.
- Reduced the active specialty-colored shadow from 22% opacity / 12 px blur to 7% opacity / 4 px blur. Border, text and hover-only remove overlay are unchanged.
- Added Widget assertions for the 6 px radius and the exact shadow blur/opacity.
- Production commit: `56d58388fb069acf5f84527e5feea49c856d40ec`; test commit: `3d38d542ebe5b7e0cbee89dec80e0da43adb1f1d`.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.


## 2026-11-19 — Selected Chat chip remove-overlay alignment (DEVELOPER-REPORTED FAIL; LOCAL REVALIDATION PENDING)

- Developer-reported focused test run reached the hover-overlay geometry assertion and failed: expected the remove control's right edge to be greater than `visionChipRect.right - 8`, but measured `735.5` against threshold `739.5`. The remaining focused test run therefore did not pass.
- Adjusted the hover-only remove overlay's `Positioned.right` from `0` to `-8` so its interactive bounds sit farther over the chip's upper-right corner and satisfy the existing corner-alignment contract. No selection/routing behavior changed.
- Production commit: `35c6948af8df237a913ed7134a628c1183bfbfc2`.
- **Status: developer-reported focused test FAIL before this fix; formatter, focused Flutter test and scoped analyzer have not yet been rerun on the fix. No PASS is claimed.**


## 2026-11-19 — Selected Chat chip privacy assertion scope (DEVELOPER-REPORTED FAIL; TEST FIX COMMITTED; REVALIDATION PENDING)

- After pulling production overlay fix `35c6948`, the developer reran `flutter test test/screens/agent_home_provider_selector_test.dart`. The previous upper-right geometry assertion passed; the test then failed because a global finder found the original Provider display name (`google/gemma-3-4b-it-qat-q4_0-gguf:... · mmproj-model-f16-4B`) elsewhere in the widget tree.
- The intended contract is that the selected Composer chip does not expose repository identifiers or projector filenames; it does not require those strings to be absent from the entire screen, where a Provider picker row may legitimately display its configured name. Scoped both negative assertions to `chat-selected-model-rail`.
- Test-only commit: `abd540ee471901d43f76ea984a699d376d09b296`. Production code unchanged in this follow-up.
- **Status: developer-reported focused test FAIL on `182b0de8f`; revised test has not yet been run. Formatter, focused test and scoped analyzer remain pending. No PASS is claimed.**

## 2026-11-19 — Chat model picker SemanticsHandle teardown failure (DEVELOPER-REPORTED FAIL; TEST FIX COMMITTED; REVALIDATION PENDING)

- Developer pulled `main` through `1896901dd` and ran `flutter test test/screens/agent_home_provider_selector_test.dart` from `desktop/`.
- The revised test passed its preceding assertions and reached the end of the suite with `00:02 +10 -1`, then failed teardown with `A SemanticsHandle was active at the end of the test` in `chat model picker groups capabilities and adds removable specialty chips`.
- Repository review confirmed the test no longer uses a semantics-tree finder: it inspects the keyed `Semantics` widget directly and reads `Semantics.properties.label`, `container` and `explicitChildNodes`. The `tester.ensureSemantics()` handle was therefore unnecessary. Removed the handle creation and `addTearDown(semantics.dispose)` registration; production UI and semantics configuration are unchanged.
- Test-only commit: `4ed920d5a797f484e22acdf6dd03907cc0a9cec1`.
- **Status: developer-reported focused test FAIL before this test-only correction. Formatter, focused Flutter test and scoped analyzer have not yet been rerun on the correction. No PASS is claimed.**

## 2026-11-19 — NativeInferenceService parser regression and source correction

- Developer-local command: `flutter test test/native_inference_service_test.dart test/macos_permission_manifest_test.dart` — **FAIL** during Dart compilation. The compiler reported an unterminated raw UUID RegExp, unexpected declarations and `_managedModelStorageChannel` undefined.
- Repository inspection identified two duplicated orphan tails appended after the valid `NativeInferenceService` class closing brace. The valid class already contained the storage access bridge; the duplicate tails were the source of the parser cascade.
- Corrected source by retaining the complete class and removing only the duplicated trailing content. Commit: `57667c486aebf93d509174a760f985b3120c0797`.
- **Post-correction local validation: NOT RUN.** The developer must pull the correction and rerun focused Flutter tests, analyzer, formatter and macOS debug build. Actual external-volume import remains pending. No PASS is claimed.


## 2026-11-19 — Managed model storage sandbox bridge focused Flutter validation PASS

- Developer pulled `main` through test-fix commit `0e9df9b41f65d01bd0b60fffead05889e449950a` and ran from `desktop/`:
  `flutter test test/native_inference_service_test.dart test/macos_permission_manifest_test.dart`.
- Exact terminal result: `00:00 +78: All tests passed!` — **78 tests passed, no failures**.
- The initial run on the preceding source revision exposed two test setup errors: `TestDefaultBinaryMessengerBinding.instance` was accessed before Flutter test binding initialization. Test-only fix initializes `TestWidgetsFlutterBinding.ensureInitialized()` at the start of `main()`; commit `0e9df9b41f65d01bd0b60fffead05889e449950a`.
- Evidence is developer-reported terminal output. This closes only the two-file focused Flutter test gate. Analyzer, formatter, macOS debug build, visual QA and an actual import from the external managed model volume remain pending; no end-to-end import PASS is claimed.


## 2026-11-19 — Local image-folder validation failure and canonical-path correction

- User-executed Backend command: `.venv/bin/python -m unittest tests.test_local_image_folder tests.test_image_generation_mlx tests.test_image_generation_api -v`.
- Evidence: 21 tests ran; 4 failures and 1 error in the new local-folder suite. Existing MLX adapter and image API tests passed. Failures shared one root cause: the implementation rejected a model-root path when `Path.resolve()` returned a canonical macOS path different from its lexical `/var` alias. This prevented discovery and caused subsequent validation assertions to report the wrong error.
- User-executed compileall completed without reported errors.
- User-executed Ruff reported two issues: import sorting (`I001`) and unnecessary UTF-8 argument to `str.encode` (`UP012`). The `UP012` issue was corrected in source. Import sorting still requires confirmation from the next local Ruff run.
- Correction commits: canonical path handling `b56178502bfe5f3f0d6f116a373fe2c3063672db`; canonical-path alias regression `586c7d0622bdaf8ca49eb31f42e56c6036988fb2`, refined test fixture `301e438863fb98d565488f8ed6dfe631714ec38b`.
- **Status: FAIL — initial local validation.** Corrective source is committed; rerun the focused suite and Ruff before considering this batch accepted. Real MLX-Gen capability activation and FLUX generation/edit acceptance remain unverified.



## 2026-11-19 — Unified local model inventory / Local Provider registration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added Backend metadata-only Local Provider reconciliation for imported local packages, manually copied model folders, managed GGUF inventory and completed MLX image packages/folders. Registration is idempotent and uses the canonical resolved model path as its stable identity.
- Added regression coverage for FLUX folder specialty detection, metadata-only disabled Provider registration, idempotent reconciliation, unknown-specialty behavior and symlink rejection; extended local package API and image-folder inventory tests.
- Desktop Downloaded Models now combines image models with the general model card list, shows detected specialties/provider-registration state, and removes the separate image-generation section. Local Providers shows managed model specialties without offering generic enable/edit controls.
- Source commits are recorded in docs/history/CHANGELOG.md and ADR-090.
- No local validation has been executed for this batch. Required commands after git pull --ff-only origin main:
  - Backend: .venv/bin/python -m unittest tests.test_local_model_provider_sync tests.test_local_model_package_api tests.test_local_image_folder tests.test_image_generation_api tests.test_native_inference_api -v
  - Backend: .venv/bin/python -m compileall -q agent/inference/local_model_provider_sync.py agent/inference/local_image_folder.py api/native_inference.py api/image_generation.py tests/test_local_model_provider_sync.py tests/test_local_model_package_api.py tests/test_local_image_folder.py
  - Backend: .venv/bin/ruff check agent/inference/local_model_provider_sync.py agent/inference/local_image_folder.py api/native_inference.py api/image_generation.py tests/test_local_model_provider_sync.py tests/test_local_model_package_api.py tests/test_local_image_folder.py
  - Desktop: dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/provider_panel.dart
  - Desktop: flutter analyze lib/screens/native_inference_screen.dart lib/screens/provider_panel.dart
  - Desktop focused Widget tests should cover unified inventory cards and metadata-only managed Provider rows; no such local execution evidence is recorded yet.
- Real FLUX MLX-Gen preparation, generation/editing, transient asset save/reload, and full Backend/Desktop suites remain pending.


- Follow-up source changes refresh all three managed inventories from the Downloaded Models refresh action and reject generic Provider API enable/edit attempts for metadata-only managed models. Additional focused regression: tests.test_provider_definition_api. Validation remains pending; include this module in the focused Backend command.


- Added focused Desktop regression in test/screens/provider_panel_dynamic_test.dart for metadata-only managed Provider presentation and guarded menu actions. Include it in the local Desktop test command: flutter test test/screens/provider_panel_dynamic_test.dart.


### Exact focused validation commands for the unified-inventory batch

From the repository root:

```zsh
cd backend
.venv/bin/python -m unittest tests.test_local_model_provider_sync tests.test_local_model_package_api tests.test_local_image_folder tests.test_image_generation_api tests.test_native_inference_api tests.test_provider_definition_api -v
.venv/bin/python -m compileall -q agent/inference/local_model_provider_sync.py agent/inference/local_image_folder.py api/native_inference.py api/image_generation.py api/provider_definitions.py tests/test_local_model_provider_sync.py tests/test_local_model_package_api.py tests/test_local_image_folder.py tests/test_provider_definition_api.py
.venv/bin/ruff check agent/inference/local_model_provider_sync.py agent/inference/local_image_folder.py api/native_inference.py api/image_generation.py api/provider_definitions.py tests/test_local_model_provider_sync.py tests/test_local_model_package_api.py tests/test_local_image_folder.py tests/test_provider_definition_api.py
cd ../desktop
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/provider_panel.dart test/screens/provider_panel_dynamic_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/provider_panel.dart test/screens/provider_panel_dynamic_test.dart
flutter test test/screens/provider_panel_dynamic_test.dart
```

These commands are acceptance requests only; they have not been run in the developer's local macOS environment. No validation PASS is recorded.


- The package inventory response now emits artifact_type=local_package explicitly; this is covered by the same focused local package API and provider reconciliation validation commands above. No local execution evidence is available yet.


## 2026-11-19 — Unified local model inventory focused validation results

- Developer-reported command: `.venv/bin/python -m unittest tests.test_local_model_provider_sync tests.test_local_model_package_api tests.test_local_image_folder tests.test_image_generation_api tests.test_native_inference_api tests.test_provider_definition_api -v` — **86 tests passed** (`Ran 86 tests ... OK`).
- Developer-reported compile command completed with no output/errors: `.venv/bin/python -m compileall -q agent/inference/local_model_provider_sync.py agent/inference/local_image_folder.py api/native_inference.py api/image_generation.py api/provider_definitions.py tests/test_local_model_provider_sync.py tests/test_local_model_package_api.py tests/test_local_image_folder.py tests/test_provider_definition_api.py`.
- Scoped Ruff initially reported import-formatting issues. After source corrections, the developer pulled `6b31f0f1a2a996b10bc1dd32d1f77f4cd82a25c3` and reran the full scoped command over all nine implementation/test paths. Exact terminal result: **All checks passed!**.
- Developer-reported `flutter test test/screens/provider_panel_dynamic_test.dart` passed **10/10 tests** (`00:01 +10: All tests passed!`).
- Scoped `flutter analyze lib/screens/native_inference_screen.dart lib/screens/provider_panel.dart test/screens/provider_panel_dynamic_test.dart` reported **2 warnings and 4 infos**, with no errors: two unused image-generation state fields, one local variable eligible for `final`, curly-brace style, and two interpolation style suggestions. These diagnostics remain to be cleaned up.
- `dart format --output=none --set-exit-if-changed ...` reported that `native_inference_screen.dart`, `provider_panel.dart` and `provider_panel_dynamic_test.dart` would change. Since `--output=none` was used, no formatting changes were written. Formatter gate remains **not passed**.
- **Status:** Backend focused tests, compileall, scoped Ruff and focused Provider-panel Widget tests PASS based on developer-reported output. Desktop formatter gate remains failing; analyzer has warnings/infos. Full Desktop suite, macOS visual QA and actual FLUX task-runtime/generation acceptance remain pending. This record does not claim end-to-end completion.


## 2026-11-19 — Unified local model inventory Desktop formatting/analyzer follow-up

- Developer ran `dart format` on `lib/screens/native_inference_screen.dart`, `lib/screens/provider_panel.dart` and `test/screens/provider_panel_dynamic_test.dart`; formatter reported all three files changed. A subsequent check-only run over the same paths reported **3 files, 0 changed**, confirming formatter compliance in the developer's local working tree.
- Scoped Flutter analyzer completed with **17 diagnostics: 2 warnings and 15 infos, 0 errors**. Warnings are unused fields `_imageGenerationError` and `_imageGenerationMessage` in `native_inference_screen.dart`. Infos comprise one `prefer_final_fields`, twelve `curly_braces_in_flow_control_structures` and two `prefer_interpolation_to_compose_strings` findings across the three analyzed source/test paths (reported locations: 15 in native_inference_screen.dart, 2 in provider_panel.dart; no test-file diagnostics).
- Formatter PASS is based on developer-reported local output only. The formatted working-tree changes have not yet been synchronized to GitHub `main`; inspect and reconcile the local diff before any further source update. Analyzer is not clean. Focused Widget test should be rerun after formatting; no post-format test result was supplied.


## 2026-11-19 — Post-format Provider-panel regression PASS

- Developer reran `flutter test test/screens/provider_panel_dynamic_test.dart` after formatting the three unified-inventory Desktop files. Exact terminal result: **10 tests passed** (`00:01 +10: All tests passed!`).
- Developer then ran `git status --short`, `git diff --stat` and a targeted `git diff` for the three formatted Desktop files. The targeted files did not appear in the status output and the targeted diff was empty; therefore there is no visible local source diff from those files to reconcile in this report. The working tree does contain numerous unrelated generated Backend data/request files, a modified macOS Xcode scheme, and untracked data directories. None were staged, modified remotely, or included in this change.
- This closes the focused Provider-panel Widget regression gate after formatting. The analyzer's 2 warnings and 15 infos remain; full Desktop suite, macOS visual QA and actual FLUX task-runtime acceptance remain pending.


## 2026-11-20 — Explicit local Provider registration correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Changed the discovery/registration boundary: Backend model inventory annotates specialties without writing ProviderRegistry; legacy managed_model entries are excluded from Provider-definition listing.
- Desktop Add Local AI Providers now loads imported package/direct-folder and MLX image inventories in addition to existing GGUF and Ollama candidates. Unknown architecture is grouped as Unclassified; inventory-only models are visible but not selectable without a verified task-specific Provider runtime.
- Added/updated regression source: `tests.test_local_model_provider_sync`, `tests.test_local_model_package_api`, `tests.test_provider_definition_api`, and `desktop/test/screens/provider_panel_dynamic_test.dart`.
- Required developer-local validation from repository root:

  Backend: `.venv/bin/python -m unittest tests.test_local_model_provider_sync tests.test_local_model_package_api tests.test_local_image_folder tests.test_image_generation_api tests.test_native_inference_api tests.test_provider_definition_api -v`

  Backend: `.venv/bin/python -m compileall -q agent/inference/local_model_provider_sync.py api/native_inference.py api/image_generation.py api/provider_definitions.py tests/test_local_model_provider_sync.py tests/test_local_model_package_api.py tests/test_provider_definition_api.py`

  Backend: `.venv/bin/ruff check agent/inference/local_model_provider_sync.py api/native_inference.py api/image_generation.py api/provider_definitions.py tests/test_local_model_provider_sync.py tests/test_local_model_package_api.py tests/test_provider_definition_api.py`

  Desktop: `dart format --output=none --set-exit-if-changed lib/screens/provider_panel.dart lib/widgets/chat_model_selection.dart test/screens/provider_panel_dynamic_test.dart`

  Desktop: `flutter analyze lib/screens/provider_panel.dart lib/widgets/chat_model_selection.dart test/screens/provider_panel_dynamic_test.dart`

  Desktop: `flutter test test/screens/provider_panel_dynamic_test.dart`

- These commands have not been run in the developer's local macOS environment for this correction. No validation PASS is recorded. Manual UI verification should confirm downloaded models appear only in Add Local AI Providers by specialty, and no discovered model appears in Active Providers before explicit addition. Real runtime acceptance remains separate.

- Source commits on main: b48133981cd01b629f8d12b417b3428a640ef752, 036925185393422d19daa598999c3b8b8171e319, b77647a5b4804dfd3e30b1e90ff24ef1e14b6c82, 3c26ec2106dbf089337834302374b302fd73539d, 6223eaf70c3e43f419d33f4a8b65ab8c66ac3da0, aa25f6149fe04f27bc2e46e61457133858cd8de7, 2131e99ff4a38540c4eac3f9fe65b3c6e89419ef, 04eeb5aeaffd66191b52f33cfff9ce115127bae2, a612c1ac016e08547edb9955a98c81577136dad3, 0480aa7fd52fce6b1a25df680dbcfae2f32fbf7c, 8056bb44bb875a98c9c9ae4f9a1cc2b4920e30d6, 7d720d72f12948b1c0f9feef3e7eda7fec1b5065, 671caa01ae91ec0488753f7d6bb9ac75a3191c00, 2daff326782f151f69c525a490ddc6a38eaad61c, 969288240f568a919699b2b203952608f39c65dc, 62ca13d899487fe93a2c63a6a2dc543d5b89448e, a7a9ff64cead8906c8f85e3aedbd4cd4feedaa11, aef54e9e4b500ee602538a21bf33b1b7df16393c, 9873aca72dddf217d3793ebe92fbca34dd8c6641, 87a9b17803f896372e53b35c5268a4370703940a.

- Follow-up source/test commits: a7a9ff64cead8906c8f85e3aedbd4cd4feedaa11, aef54e9e4b500ee602538a21bf33b1b7df16393c, 9873aca72dddf217d3793ebe92fbca34dd8c6641, 87a9b17803f896372e53b35c5268a4370703940a, b61a863239ff62f22665833fd8407d722416806d. ADR/contract/context sync commits: f75be7ceb44b0f62f973beff0a2be1fca7b67686, d895f6b6af09df02f5c908e946746722ac7f96a2, bc6d99a18cdd92ee2a87f88285dc9e1c4f28c0c3, a45f2b1f900fb459f8411c6373e81116b278a706, 89c16a3eee5d22cec5c8de5107d2832b37991491, ba58ee527bb33e3ba215fbc4941f2ffb3056455a, 800101066efde1ac9572e303c487ec921c8caf27, f358f807c709f80bc7b6d93104ddcb1e8062dd70, d2d5bf97eb527387109ebd0fd0d25cfc1657d155.

- Final Desktop specialty-scope and imported-package regression commits: 91859a50fc0ae0bb2deb4b18b38a3bd27d68c3bf, 69ab26cdef7ecabf707cf4966740bf587105df91, b61a863239ff62f22665833fd8407d722416806d. Documentation commit follow-ups: e2556085cee9c56a5577a350cafc78398bf051d0, eb152028b92022c9a4a827a243cb48a7360d7355.
