## 2026-11-20 — Developer-local Backend validation PASS

- Developer ran the focused MLX-Gen image Provider Backend suite locally: 15/15 unittest cases passed; `compileall` completed without errors; Ruff reported “All checks passed!”.
- Desktop Flutter tests, Dart formatting check and Flutter analyzer remain pending. Apple Silicon runtime generation/editing and asset lifecycle acceptance are still separate gates.
- Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Active Image Provider interaction polish (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The Add Image Provider dialog now excludes already-registered models, preventing duplicate-add conflicts. Toggling a selected image Provider refreshes its runtime verification detail.
- Source commits: `136ed072b428ab516db435ee3742aa3455257dcb`, `8d7708d1a50d00d8fd02d71c323cceba53844329`, `6381be37057f087d86b8e690821f1d9ceb4696a8`.
- Local Backend/Flutter validation remains pending.

---

## 2026-11-20 — Typed Provider identity validation hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The persisted image Provider store now validates the deterministic Provider ID and LocalModelRef-compatible model ID grammar before loading or saving records. Invalid registry identities fail closed.
- Source commit: `e98792452a67149f22a34198564d7c2f5463c6b1`. Local Backend and Desktop validation remain pending.

---

## 2026-11-20 — Final fingerprint-state inventory hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Chat inventory now marks an image Provider executable only when the stored enabled state, exact current runtime/model fingerprints and VERIFIED capability-registry evidence all match.
- Active Providers can inspect disabled image Providers; the panel displays whether runtime evidence is currently verified or requires revalidation.
- Desktop service tests cover image Provider list/add/enable/remove; Provider panel and Chat specialty Widget tests cover status and selection presentation.
- Latest source commits: inventory evidence check `0ea334c7fd00310415daa1526e45f47f59eb53dd`; Desktop service client `cf2f8bbe8a76349ded162b8a05219fdeb09538b2`; Active Providers detail/status `b81993fe319b6c1fce78431073d9807416e6328c`; provider panel interaction `a7906d2ad13a14c0e0c707e99389143ab3665411`; Native service lifecycle tests `9d49f8b7d4f21778f8acc55d44bda80d4a8c05bf`; Provider panel tests `83b79816fad6fcc38216c9a43a84be8cba69e52c`; Chat model test `15bb557d2fec8da13ff1251debb203061cfbd278`.
- Local validation remains pending; no PASS is claimed.

---

## 2026-11-20 — Image Provider execution-time enforcement and Desktop lifecycle coverage (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Generate/Edit now check an existing typed Provider record at execution time. Disabled Providers cannot continue running after first capability verification; only the declared first-generation probe is allowed while a new Provider is disabled.
- Existing Provider execution requires exact runtime/model fingerprints. Stale fingerprint bindings are rejected; they are never silently rebound. Inventory exposes runtime verification only when enabled state, exact fingerprints and VERIFIED capability evidence agree.
- Added Backend tests for disabled-provider execution and fingerprint mismatch, plus Desktop service tests for list/add/enable/remove and a Provider panel Widget test for Enable/Remove actions.
- Follow-up source commits: Backend execution guard `a4a5ef925f4efdd624d4adbaa2291861fd8b53d5`; Backend execution tests `7da451c8103592ba2dc4c81face6df37fa0ccc1b`; Desktop Provider service repair `dcfd055b557559b2ea15da2ce3b1413f8e3b54a6`; Desktop Provider panel completion `f4dccf8603914f339c0202211e702f505b4e6862`; Desktop Provider UI/runtime status `b81993fe319b6c1fce78431073d9807416e6328c`; Desktop service tests `9d49f8b7d4f21778f8acc55d44bda80d4a8c05bf`; Provider panel tests `83b79816fad6fcc38216c9a43a84be8cba69e52c`.
- Local validation remains pending; no PASS is claimed.

---

## 2026-11-20 — Typed MLX-Gen Image Generation Provider lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a persistent, typed image Provider registry separate from generic ProviderRegistry/ProviderFactory. It stores model/runtime identity, pinned revision and exact fingerprints without storing arbitrary model paths.
- Added authenticated add/list/enable/disable/remove endpoints. Provider creation requires a downloaded pinned artifact and matching live activation; new records start disabled. Enabling requires VERIFIED capability evidence for the same runtime/model fingerprint pair.
- Active Providers now exposes a dedicated MLX-Gen add flow and enable/disable/remove actions. These actions never route through generic HTTP/Ollama and removal never deletes model artifacts.
- Chat Add Model displays Image Generation Provider state and keeps its assignment independent from Text and Vision. Removing the Chat model chip does not disable the Active Provider. Disabled verified image Providers are excluded from executable Chat selection; declared first-generation verification remains available.
- Generate/Edit continue to use the existing MLX-Gen adapter, fingerprint checks and ChatAssetManager asset lifecycle.
- Source commits: Backend store `0735b98fdc311dde64b36e2df72c30d6a4ad9035`; Backend API final correction `044bdbb71445f37e791b0385c07adffe70fcb76c`; Backend tests `c005f5a946354c68af7b79a77410e0fdff26c132`, `ce3aa6b0c94c4be95333614ffe562b2dd987cdb1`; Desktop Provider service `23827bc58aa580857856ae10e7ccb34249e81de6`; Active Providers panel `ef61452895955159e79a6f9d5f5b5c5b4f841657`; Chat inventory `4688510c5ca51812dae9b245d0eba6bfd97dd982`; Chat picker `7c0a9cda6c16194b4fd98eb11276d9acdc26e168`; Widget regression `15bb557d2fec8da13ff1251debb203061cfbd278`.
- Local Backend/Flutter validation, formatter/analyzer and real Apple Silicon runtime acceptance remain pending. No PASS is claimed.

---

## 2026-11-20 — Recognize FLUX.2 Klein Diffusers folder structure (FOCUSED BACKEND VALIDATION PASS)

- Local image-folder discovery accepts the exact FLUX.2 Klein Diffusers layout (`model_index.json` + `transformer/config.json`) alongside the existing root-`config.json` layout. It validates the declared pipeline/transformer classes and requires non-empty safetensors weights.
- A follow-up fix removed the premature root-`config.json` precondition that prevented Diffusers-layout validation from running. Source commit: `720b07e656ab848091826c7c7c6b7bc61b3a2116`.
- Developer-local focused Backend suite passed **24/24 tests**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** See `docs/history/VALIDATION_LOG.md`.
- Discovery remains metadata-only: the candidate stays runtime-unverified and generation-disabled until the pinned MLX-Gen capability probe succeeds. Actual model inventory response, activation, image generation/editing and asset lifecycle remain unverified.

## 2026-11-20 — Local Provider specialty inventory validation

- Resolved the lazy-sidebar viewport test issue. The focused Provider panel Widget suite now passes 11/11 after the test scrolls back to the Image specialty before selecting it. Three touched Desktop files were formatted; the formatter verification reports zero changes. Scoped analyzer completed with two non-blocking info-level curly-brace style findings.

## 2026-11-20 — Specialty inventory Widget viewport regression follow-up

- The first test correction scrolled down to the Unclassified item but left the ListView at the bottom; the test then attempted to tap the Image specialty while it was off-screen. Updated the test to scroll back to the top before selecting the Image specialty and its inventory item.
- Follow-up test correction commit: `81b29ca56b85b6a8ea05fadbde1310840a3b9072`. Developer-local rerun is pending.

## 2026-11-20 — Scroll specialty inventory in unclassified-model Widget regression

- Corrected the local Provider specialty Widget test to scroll its specialty ListView before tapping the final Unclassified local models item. The UI correctly virtualizes off-screen ListView children; the prior test attempted to find an item before it had been built.
- Test correction commit: `72477562ecb9232bb399a1edbf85f03f115d4111`. Developer-local rerun is pending.

## 2026-11-20 — Preserve specialty metadata for imported local packages

- Corrected read-only specialty annotation so imported package inventory rows, which are identified by `package_id`, receive the same `detected_capabilities` metadata as manually copied folders identified by `model_id`.
- No Provider registration or runtime activation behavior changed. Ruff import-section spacing was normalized in the same source correction.
- Source commit: `9110ea80424ae6c750c056a355b69dd343086838`. Developer-local rerun is pending.

## 2026-11-19 — Unified local-model inventory validation corrections

- Corrected the manually copied model-folder regression to compare canonical resolved paths on macOS.
- Fixed the new Local Provider reconciliation module's module-docstring/import separation and removed the obsolete standalone image-model inventory section after the UI was unified.
- Source/test commits: 693b63766d3d3a7e8acebb2b728a5c06bf9d8fa7, 7cd655c0ae3b5ce08b85f444b59ba8c8482a29e6, a2319d07f9a8eb68f5ce8c7cfd087d45d39b5a53.
- Developer-reported initial focused Flutter test passed 10/10. Backend suite had 85/86 passing; the path assertion was corrected. Ruff reported 26 findings and Dart formatter reported three files needing formatting. Post-correction validation remains pending; no clean lint/format or complete Backend PASS is claimed.

## 2026-11-19 — Refresh downloaded image-model inventory when opening Chat Add Model

- Fixed stale image-model inventory in the Chat picker: Add Model now refreshes Providers and the downloaded local image-generation inventory before constructing the selection dialog, then passes the newly returned image-model list into the dialog.
- Added a Widget regression for the refresh callback and visibility of a refreshed FLUX-like folder model in Image generation & editing. The test harness uses a desktop-sized viewport so the specialty sidebar item is in the dialog's visible hit-test area.
- Developer-local command `flutter test test/screens/agent_home_provider_selector_test.dart` passed **12/12 tests** on commit `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`.
- Production source commit: `65ead926220af8958b57e4bf95298d0e478191e4`; regression/harness commits: `00faf76ae6c0b6af2fda7b6d041adc3039c4580e`, `71e504615d3a1e15ad92cca974ba43a6f7b8b974`, `9c9f76a616228a52f90b920b55d15fad438e3c3e`, `c266c3d51ba283062e4307897d7d5fa9e5fb538f` and `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`.
- This PASS validates the focused Widget flow with a controlled fake inventory only. Actual Backend discovery of the user's FLUX folder, MLX-Gen capability activation, real generation/editing, asset save/reload and broader Desktop validation remain pending.

## 2026-11-19 — Focused Chat model/provider Flutter regression validation

- Corrected the Vision Widget regression to scope specialty-label matching to the Vision sidebar and to verify the selected-model rail's vertical position below the Composer frame, matching the actual sibling layout. The stale Composer expectation for a non-existent `chat-image-generate` control was removed in the preceding test correction.
- Developer-local four-target Flutter suite passed **93/93 tests** on `7e1791e6787eae9843f3aa75110c55ba76a46b29`.
- Scoped analyzer has 27 info-level lints (no errors/warnings); the formatter check still reports six files needing formatting. Full Desktop and real FLUX runtime acceptance remain pending.

## 2026-11-19 — Local image-folder Backend validation passes

- Developer-local focused Backend suite: **22/22 tests passed** across local image-folder discovery, MLX-Gen adapter and image-generation API tests.
- Targeted Python `compileall` completed without reported errors; targeted Ruff returned **`All checks passed!`** after the final import-spacing correction (`9db50ea6231425221a3e2855a4d968c2040e4d16`).
- Flutter validation and real Apple Silicon FLUX runtime activation/generation/editing remain separate pending gates.

## 2026-11-19 — Correct remaining Ruff I001 separator

- Removed the extra empty line between the local image-folder module's final import and `_FOLDER_ID`, matching Ruff's reported expected diff. The developer's latest run had 22/22 focused tests pass and compileall complete without reported errors, while Ruff still failed `I001`; post-correction Ruff confirmation is pending.

## 2026-11-19 — Normalize final local image-folder import spacing

- Normalized the final blank-line layout around the `__future__`, standard-library and project imports, and module constants following Ruff `I001` feedback. Local Ruff confirmation remains pending.

## 2026-11-19 — Isolate canonical-path alias test fixture and refine Ruff import layout

- Fixed the macOS canonical-path alias regression fixture to allocate its symlink parent with a dedicated temporary directory, preventing collisions with stale or concurrent `/parent-alias` entries and ensuring cleanup.
- Adjusted import-section spacing in the local image-folder resolver after Ruff continued to report `I001`. The developer's preceding run had 21/22 tests pass with the canonical-alias fixture error; Ruff remained failing. Post-correction local rerun is pending.

## 2026-11-19 — Correct local image-folder Python import grouping

- Added the required blank-line separation between the `__future__` import section and standard-library imports in `backend/agent/inference/local_image_folder.py` to address Ruff `I001`.
- Developer-reported focused Backend validation immediately before this correction passed 22/22 tests and targeted `compileall`; Ruff still reported `I001`. Post-correction Ruff and regression rerun remain pending.

## 2026-11-19 — Canonical managed model-root path correction

- Fixed local image-folder discovery and activation to operate on the resolved canonical managed model root while preserving the configured path's safe parent-directory aliases (notably macOS `/var` to `/private/var`).
- Added regression coverage for discovery and activation through a parent-path alias. The model-root directory itself and model folders/files remain protected against symlink traversal.
- This corrects the developer-reported initial focused test failure; local rerun and Ruff confirmation are pending.

## 2026-11-19 — Activate manually managed MLX image model folders

- Chat → Add Model → Image generation & editing now lists eligible direct-child model folders copied into the configured managed model root, as well as completed Hugging Face image packages.
- Backend resolves a deterministic folder identity inside the canonical model root, validates a JSON-object `config.json` and non-empty safetensors weights, and requires an explicit MLX-Gen text-to-image capability probe.
- Generate and Edit revalidate the same inventory fingerprint. Existing Hugging Face model activation remains backward-compatible. GGUF Text/Vision Provider discovery is unchanged.
- Discovery and activation do not move, rewrite or delete model files. Arbitrary formats are not implied to be supported.
- Backend/Flutter local validation and real Apple Silicon FLUX activation, generation and editing remain pending. See ADR-089 and `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Discover manually copied model folders

- Added read-only discovery of direct model directories under the configured managed model root and display them in Downloaded Models with a runtime-unverified status.
- Added a Downloaded Models refresh control. Discovery does not import, modify, hash, activate or enable generation for copied folders; symlinks are not followed and file scanning is capped at 20,000 entries.
- Backend/API, Desktop and regression source commits: `11ffc6ee21d20eb1158695a4271aeeec20334b4d`, `76a5a8f239347f5a20ad4d641106a7f6e09b490e`, `f99fc8406e37608080001906e9387dfe45f9a9b7`, `cd8969bb7e3e1c269a6da0ee1506bb75ea9d376b`, `1802b6bd9f950056154885eff90cf99e12ac4ca5`, `1992138d45f76047ac79373f18ae71a001f392bc`, `572f9d7ac1ece9526f652d734d65757eae782fbb`.
- Local validation and manual FLUX folder visibility verification remain pending.

---

## 2026-11-19 — Expand local model ZIP preflight diagnostics

- Replaced quiet ZIP testing with diagnostic `unzip -t` and expose captured stdout/stderr, exit code and archive byte size on failure (diagnostic tail capped at 4,000 characters).
- Invalid archives are still rejected before Backend upload. No source model files are modified.
- Desktop source commit: `00eb51aa9d0bbe704fa06e21d277a601469ddc03`. Local validation and actual FLUX import are pending.

---

## 2026-11-19 — Local model ZIP diagnostics validated locally (FOCUSED PASS; FLUX import pending)

- Developer-local Backend package suite: **8 passed**; targeted Python `compileall` completed without errors.
- Developer-local Desktop focused suites: **78 passed**. Scoped analyzer reports **0 errors, 0 warnings and 2 info-level lints** in `native_inference_screen.dart`.
- The new corrupt-payload regression passes. Real import of the external-volume FLUX folder and end-to-end storage/runtime verification remain pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-19 — Improve local model ZIP failure diagnostics

- Desktop validates the generated ZIP with `unzip -tqq` before upload and surfaces local integrity diagnostics without sending a bad archive to Backend.
- Backend distinguishes an unrecognized/non-ZIP input (`INVALID_MODEL_PACKAGE_ARCHIVE`) from damaged ZIP data found during parsing or extraction (`CORRUPT_MODEL_PACKAGE_ARCHIVE`). Added a compressed-payload corruption regression.
- Source commits: `611613e6f9cba8464e6495f8768704b63d6370ee`, `db652ff4dc2004b95abf5b51cd4398031b3d6710`; test commit: `111cbec174e93ee0ed87611cfde842bbb71e6b1e`. Local validation and real FLUX folder import are pending.

---

## 2026-11-19 — Bound macOS sandbox access for local model import

- The sandboxed macOS Desktop now requests temporary, exact-folder security-scoped access to the configured managed model root before staging a local model ZIP. The scope covers archive creation, `ditto`, Backend upload and temporary archive cleanup; it is released in the Flutter cleanup path and on application termination.
- Kept App Sandbox enabled and aligned Release with Debug for `com.apple.security.files.user-selected.read-write`. No Full Disk Access or persistent bookmark is requested.
- Added Flutter MethodChannel lifecycle tests and native permission-manifest regression assertions. Source/test commits are recorded in `docs/history/VALIDATION_LOG.md`.
- Developer-local Flutter/macOS validation and actual external-volume import remain pending; no runtime or end-to-end import PASS is claimed.

## 2026-11-19 — Generic local model import validation and picker API correction

- Corrected Desktop file/folder picker calls for `file_picker 12.1.2`; commit: `4f15ee09f7737eee9eec3550e88341654a0b9afa`.
- Developer-reported focused validation: Backend importer/API **7 tests passed**, targeted Python compileall succeeded; Desktop native-inference service **72 tests passed**, scoped analyzer reported no errors/warnings and 29 info-level lints.
- Formatter dry-run still flags three Dart files and Backend Ruff reports 24 findings; these gates remain unresolved.
- Actual macOS file/folder import and visual QA remain pending. Imported generic packages remain runtime-unverified unless a compatible adapter validates them.

## 2026-11-19 — Generic local model import in Downloaded Models

- Moved **Load model from this computer** from Model Storage to Downloaded Models. The action now offers a local file or complete folder selection.
- Desktop packages the selected source on the managed model volume and streams it to Backend. The original source remains untouched.
- Backend validates ZIP entry paths and types, rejects symlinks/traversal/duplicates/encrypted and oversized archives, records per-file SHA-256 digests, and publishes packages under `models/local-packages/<content-derived-id>/` with the completion marker last.
- Downloaded Models displays generic packages as **Imported · runtime not verified**. Nested GGUF files enter the Chat inventory only after GGUF parser inspection; other formats remain storage-only until a compatible runtime adapter exists.
- Added focused Backend importer and API tests. Local Backend tests, Flutter format/analyzer/tests and macOS visual QA have not been run. Status: SOURCE COMMITTED / LOCAL VALIDATION PENDING.

---
## 2026-11-19 — Increase spacing above selected Chat model chips

- Added 6 logical pixels to the top gap between the glass Composer frame and the selected-model rail (top inset 8 → 14 px).
- Strengthened the focused Widget regression to assert the 14 px minimum separation. Local validation pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Repair Chat chip hover regression compilation

- Replaced unsupported `WidgetTester.sendMouseMove` calls with a persistent mouse `TestGesture` and switched the hover close glyph to the neutral secondary text token.
- Source: `7cdb6678ace52e1d42476bc74ceda104c45cba57`; test: `9b0846fdc08f1cd0ab383499366b287536407420`. Local revalidation pending.

## 2026-11-19 — Match selected Chat model chips to Composer glass styling

- Increased chip radius to 12 px, matched the chip fill to `MyAgentTokens.glassFrame`, neutralized the outline/task-role text, and removed chip shadows.
- Implementation: `8e47220f2f0e8291d18e54f4780c67102ef9bf34`; regression: `59d614d59787b8a5d9707cf6816f8a0015af8423`. Local validation pending.

## 2026-11-19 — Reduce selected Chat model chip rounding and glow

- Changed chip corner radius to 6 logical pixels and reduced active neon shadow to 7% opacity with 4 px blur.
- Added focused Widget assertions for both visual parameters. Local validation pending.
- Source: `56d58388fb069acf5f84527e5feea49c856d40ec`; test: `3d38d542ebe5b7e0cbee89dec80e0da43adb1f1d`.

## 2026-11-19 — Selected Chat model chips no longer display icons

- Removed the specialty icon from selected-model chips. Model name and task-role/specialty text remain; the hover-only remove overlay is unchanged.
- Added a Widget regression that rejects any icon inside the chip before hover.
- Source: `1d3371e1b63b1c7b6e195e78d319b4b1cfe53433`; test: `1793e928eb3cca5e41e7b3edb2de2f5c6a9e2f51`. Local validation pending.

## 2026-11-19 — Show Chat model-chip close action only on hover
- Source commit: `8b2e9b54459e0e38df4133f52c6ad834cd8d3cd6`; regression test commit: `650f200f077175dea94baf8a7280a4be8454f76c`.

- Removed the inline close icon from the selected-model chip layout. The remove control now appears as a compact elevated close button over the chip's upper-right corner only while the pointer hovers over that chip; it disappears on pointer exit.
- Converted `ChatModelChip` to a stateful hover-aware widget. The chip label, specialty styling, explicit semantics container, enabled-state behavior and remove callback are preserved. The overlay retains the existing remove tooltip and stable key.
- Added Widget regression coverage for hidden-by-default, hover reveal, upper-right overlay placement and hover-before-remove interaction.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.

## 2026-11-19 — Place selected Chat model chips below the glass Composer frame

- Moved `chat-selected-model-rail` from above the glass frame to a sibling immediately below `chat-composer-frame`. The chips remain wrapped, specialty-coloured, accessible and removable.
- Prompt input, operational controls, attachment/source previews, Provider assignment state and exact task-role dispatch remain unchanged.
- Updated the Widget regression to assert the rail is outside and vertically below the glass frame.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.

## 2026-11-19 — Move selected Chat model chips outside the glass Composer frame

- Moved the selected-model rail out of `chat-composer-frame` and placed it immediately above the glass frame as a separate sibling in the Composer layout. The chips remain wrapped, specialty-coloured, accessible and removable.
- Prompt input, operational controls, attachment/source previews, Provider assignment state and exact task-role dispatch remain unchanged.
- Added a Widget regression asserting the selected-model rail is not a descendant of the glass frame and is laid out above it.
- Implementation commit: `36c27e1df636ff72c402ec50e38f2cbaba295f8d`; final source-formatting commits: `faf0c00a97f2cff1c7a4f3479186e7a3da825ba1`, `6721395086fa83c1d8097c4c5c0d5f9d96f969ea`; test commit: `daada2552ee60017624eb692f5bf2c70617e02f5`.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Remove task-selection guidance beneath the Chat prompt

- Removed the redundant sentence `Select one model per task type to keep routing unambiguous.` from the Chat Composer, including its conditional empty-selection presentation. The black prompt inset, selected-model chips, Add Model action, explicit task-role assignment and routing behavior are unchanged.
- Updated the focused Agent Home Provider-selector Widget regression to require that the sentence is absent.
- Source commit: `3be3bdbfb6a770934bc2e801324c56e7ad54075c`; test commit: `b1c6ffaca66da7c1f23acf8bd6cbe5aaa553d363`.
- Local formatter, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Enable accessibility semantics in selected Chat chip Widget test

- Enabled the Flutter semantics tree in the selected-model chip Widget regression so `find.bySemanticsLabel` can inspect the `ChatModelChip` label already provided by the production `Semantics` widget. Registered semantics-handle cleanup with the test teardown.
- Retained the accessibility-label assertion; production UI and routing are unchanged. Test-only commit: `a5cabfba572d2b56d35e7a00c965a78b8a6e4af0`. Local formatter, focused test and analyzer rerun pending.

## 2026-11-18 — Correct ambiguous Vision selected-model chip assertion

- Updated the Agent Home Provider-selector Widget regression to inspect the keyed Vision `ChatModelChip` fields (`specialty.id` and `taskRoleSummary`) instead of expecting the phrase `Image understanding` to occur exactly once in the rendered tree.
- The developer-reported failure found three matching Text widgets; the visible label duplication is a presentation detail, not a Provider-selection or routing defect. Production code is unchanged.
- Test-only commit: `54eb52a183d9a93c4826fad81326af583ae65b3d`. Local formatter, focused test and scoped analyzer rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Repair malformed Desktop Chat source

- Repaired `desktop/lib/main.dart` after the developer's compiler output exposed duplicated UI class declarations and broken regular expressions introduced during model-label work. Restored the last known-good source snapshot and reapplied the model-name normalization as a single helper change.
- GGUF labels now derive from the configured main-model path and display a concise friendly name; local validation remains pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Simplify selected Chat model chip labels

- Selected model chips now show a readable model name and its assigned specialty only; GGUF repository IDs, artifact/projector filenames, quantization tags and generic availability wording are omitted.
- Added a focused Provider-selector Widget regression using the long Gemma GGUF display-name shape. Model identity, exact Provider assignment and routing remain unchanged. Local validation pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Remove task-routing sentence from Chat glass frame

- Removed the redundant task-routing sentence from the glass Composer frame while retaining selected-model chips, task-role labels and all model assignment/routing behavior.
- Updated the focused Provider-selector Widget assertion. Local validation remains pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Restore stable Chat picker scroll target

- Added the `chat-model-picker-list` key to the active Provider specialty results `ListView`, restoring the Widget test's stable scroll target for reaching off-screen Vision candidates. No selection, capability filtering or routing behavior changed.
- Source commit: `8b254b28ad372e622e870238b5349b846c5143c3`. Local test, formatter and analyzer rerun remain pending; see Validation Log.

## 2026-11-18 — Correct multi-specialty Provider picker regression

- Updated the Chat model picker Widget test to reflect the vertical specialty navigation: a Provider with multiple capabilities appears once in each specialty page when that page is active, not twice in one simultaneously mounted list. The test now switches Text → Coding → Text and checks each eligibility path; the code-execution-only candidate remains non-selectable.
- Test-only commit: `7c43932a7e50781dce7b1f8f6f7ad2e45860ae85`. Developer rerun and formatter/analyzer remain pending; see Validation Log.

## 2026-11-18 — Correct Add Model image-selection Widget test failures

- Scoped the duplicate `Text & conversation` test finder to the specialty sidebar; both sidebar label and active results heading remain intentionally visible.
- Replaced `pumpAndSettle()` in the image-selection Widget test with bounded 500 ms pumps to avoid waiting indefinitely on ongoing UI animations.
- Test-only commits: `11c4d42c3bc6e14db917d7c36ffb6ff86d52701b`, `ee64cf639b52eca6135b28566cb84f65318f77df`. Developer rerun, formatter and analyzer remain pending; see Validation Log.

## 2026-11-18 — Move image-generation model selection into Add Model

- The Image generation & editing specialty in Chat → Add Model now lists downloaded local image-generation models and selects one exact model revision for the active conversation.
- Removed the Composer image-model dropdown and No image model hint. Generate/Edit and reuse-image actions remain in the Composer; generation remains disabled until a model is explicitly selected.
- Image understanding remains a separate Vision Provider role. No Backend inference/runtime contract changed.
- Source commits: f6a8a689f5c2ba81e60de73d988661a2af0d2713, 8366fc3ebb10f64ba78c62b7c513665096fe3fe3, 2ed518a5b094f4d27bfa42541c2f1cf03c5d0831, 371a966781fd9b09bfec580960f0e3f75bee8164, 3dce345056aa8982a16e5990f9750200e24d2264. Widget test commits: 701e6c2e16d8615f300a618e70959b477430c9e7, 0b884306a5d511ef0b03de121b262fb3c10eae68, 0a87bdf7f8377bb12ca2b7a44bf69fbc111e6587, 1eb17c34df9b13f97a5b8faf5e4bc1fcb93e011f, 069f7a3fbd9ebcd08a3db020503a0a1f2bc00406. Local Flutter validation, formatter, analyzer and macOS visual QA remain pending.

## 2026-11-18 — Move Chat operational controls into black composer surface

- Moved the complete operational control row into the black prompt inset below the text field, including attachment, web search, Computer Use, Add Model, image actions, Voice and Send/Cancel.
- Kept selected-model chips and supporting previews/guidance outside the inset. Existing action callbacks and task/model routing remain unchanged.
- Added a compact-layout Widget regression. Local validation is pending.

## 2026-11-18 — Fix GGUF Chat generation exit code 1

- Replaced unsupported `llama-cli --no-conversation` with the build-verified `--single-turn` option in the Backend text inference adapter.
- Added a regression assertion that the one-shot flag is passed and the unsupported flag is not.
- The developer's direct Gemma 3 4B Q4_0 one-shot smoke test completed with `LLAMA_EXIT=0`; local Backend regression validation remains pending.

## 2026-11-18 — Specialty sidebar first local validation follow-up

- Recorded the developer-reported failure: Flutter ListTile ink-effect assertions and an ambiguous specialty-label test finder.
- Fixed Provider candidate Material layering and scoped the Provider Widget test finder to the sidebar. Simplified the shared sidebar separator callback.
- Commits: `0ba48d633a41e10ec0790dce5006a3746b56865c`, `959d6373ee88a81d05ed20947e7743da678ab038`, `2519e7c9d4977ea5ba9133d05e8cee7c1582ad51`.
- Post-fix focused tests, analyzer and macOS visual QA remain pending; no PASS is claimed.

## 2026-11-18 — Provider specialty test handles lazy ListView children

- Fixed the Dolphin3 Text-row regression assertion by scrolling its specialty `ListView` until the lazy child is built. Scoped scrolling to the active Text/Vision list rather than the first scrollable in the dialog.
- Test-only commit: `de1f5efa40dab29bc30e1d7cc316a917cf3473f5`. Local revalidation is pending.

## 2026-11-18 — Finalize Provider specialty test assertion placement

- Source re-review caught and corrected an incomplete intermediate edit: Text candidate assertions are now actually before the specialty-tab switch, not merely described as such in a comment.
- Latest test commit: `fb92614cf10ab8d33cd81bd1acb111eb25e9c3ad`. Local test/formatter/analyzer revalidation is pending.

## 2026-11-18 — Provider specialty Widget-test assertion placement correction

- Fixed an incomplete test-only follow-up: Text candidate assertions are now physically located before switching the `TabBarView` to Vision. The previous edit changed only the comment and left those assertions in the inactive-page phase.
- Commit: `6d47c7d630b88aee15bf4a39d3b70b6d399189f5`. Local focused test, formatter and analyzer revalidation are pending.

## 2026-11-18 — Align Provider specialty Widget assertions with active tab

- Corrected the specialty-grouping Widget test to assert Text rows before switching tabs and Vision rows after switching. This matches `TabBarView` active-page mounting behavior; no production code changed.
- Test commit: `aadf08077d8f66c63a43f3b83cf9d543c8797abf`. Local revalidation pending.

## 2026-11-18 — Correct off-screen Vision-tab interaction in Provider Widget test

- The developer-reported Provider-panel test failure was caused by tapping a horizontally off-screen TabBar item. The test now scrolls the Vision tab into view before tapping it.
- Test-only change; no Provider runtime or UI behavior was changed. Local revalidation is pending.

## 2026-11-18 — Repair Provider service parse failure and Chat tab overflow

## 2026-11-18 — Remove remaining duplicate ProviderDefinitionService tail

- The developer-reported macOS test run after `5674b57d5` exposed a second, much larger duplicate method block after the service class terminator. Removed that entire orphaned tail while preserving the valid in-class implementation. The resulting source ends at the single class-closing brace.
- Fix commit: b8cdb70d6d0aff9ba754c7cd6fd398adff8e17d3. Local focused Flutter revalidation, formatter and analyzer remain pending; no PASS is claimed.


- Removed a duplicated orphaned code fragment after the closing brace of ProviderDefinitionService that caused Dart parse failures and cascading unresolved-member errors.
- Changed Chat specialty-tab content to a scrollable ListView to prevent vertical overflow in the constrained dialog viewport.
- Fix commits: `3bab4e5a565e298fbb9bc571907eb93a935816b9` and `dee768a7cb198bd872ee3d1539729cc81cc45676`. Local Flutter revalidation, formatting, analyzer and macOS visual QA remain pending.

## 2026-11-18 — Prevent cross-family GGUF projector pairing

- Corrected Add Local AI Providers so package co-location alone cannot pair an mmproj with a main model. The main GGUF and projector filename must identify the same family; adjacent-file fallback uses the same guard.
- Added regression coverage for Dolphin3 and Qwen3.8 main models sharing package metadata: the Qwen projector is offered only for Qwen, never Dolphin3.
- Local Flutter validation, formatter/analyzer and macOS visual QA remain pending.

## 2026-11-18 — Specialty-grouped local Provider picker

- Reworked Settings → Providers → Add Local AI Providers to use the same specialty taxonomy and visual grouping as Chat's `+ Add Model` picker, including search.
- GGUF main weights and their compatible `mmproj` are presented together as one model-family Provider candidate. Models with a projector appear in Text and Image-understanding groups; projector artifacts are no longer independent rows in this picker.
- Multiple compatible projector choices are resolved from the selected main-model row. Provider storage remains `model_path` plus optional `mmproj_path`; no inference/runtime behavior changed.
- Added Widget regression coverage for specialty grouping, paired sidecar registration and hiding unpaired projectors. Local Flutter validation remains pending.

- Added matching guidance to Settings → Providers explaining that a GGUF projector is paired only with its compatible main model, independently of Chat Text/Vision role assignments; added Widget coverage.

## 2026-11-18 — Clarify independent Chat Text/Vision Provider roles

- Added visible guidance in the Chat model picker that Text and Image understanding roles are independently assigned and may use different model families.
- Clarified that GGUF main-model/`mmproj` compatibility is scoped to the Vision Provider itself, not a requirement that Text and Vision Providers share a family.
- Added a Widget regression asserting the guidance is present. Local Flutter validation remains pending.

## 2026-11-18 — GGUF Vision focused Backend validation PASS

- Developer-reported local Backend run after pulling `main` revision `aff3945b3`: `tests/test_gguf_vision_inference.py` and `NativeInferenceGGUFVisionApiTests` passed (**15 passed, 1 AnyIO/pytest deprecation warning**).
- Together with the focused Flutter suite's 103 passing tests, the focused Desktop and Backend regression gates are green. Real model/image inference, full suites, analyzer/formatter and macOS visual QA remain separate.

## 2026-11-18 — GGUF text/Vision request compile regression validated

- The developer reran the five focused Flutter test targets after pulling the text-only `mmproj_path` compile correction. All **103 tests passed**; the previous Dart compile error is resolved on the tested `main` revision.
- Broader Desktop/Backend validation, analyzer/formatter, real model/image inference and visual QA remain separate gates.

## 2026-11-18 — Fix GGUF text request compile regression

- Removed the Vision-only `mmproj_path` reference from the text-only GGUF request builder. The selected projector remains attached to the GGUF Vision endpoint request.
- The reported Flutter run failed during compilation before test execution; post-fix local revalidation is pending.


## 2026-11-18 — Decouple Chat Vision Provider and support explicit projector choices

- Kept Chat `text` and `vision` assignments independent; the Vision Provider now supplies its own main GGUF and exact `mmproj_path` through image dispatch, without depending on the selected text model.
- Multiple projectors in a package are independently selectable; when the package contains multiple main GGUF candidates, the user explicitly chooses the compatible model. Each selected pair creates a distinct Provider identity. Explicit projector paths are validated package-scoped and are never silently replaced; legacy auto-discovery remains unique-only.
- Added Backend and Desktop regression coverage. Local validation after these changes is pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Unify Add Local AI Providers picker scrolling

- Replaced multiple constrained nested lists in the Add Local AI Providers dialog with one scrollable list containing Ollama models, managed Vision projectors, downloaded GGUF models and manual GGUF selection. This keeps later projector rows reachable and avoids independently clipped/scroll-constrained sections.
- Updated the Widget regression to scroll to off-screen paired and unpaired projector rows before checking disabled state or selecting the paired projector.
- Fix commits: `37faa877ef110d894ffe9afe6efc9b724e2e0ea6`, `35aefe048bc58703f674f42146e6661f8e67c276`. Local Flutter revalidation is pending; no PASS is claimed.

## 2026-11-18 — Selectable managed mmproj pairing in Provider settings

- The Add Local AI Providers dialog now lists the recursively discovered managed Vision projectors separately from runnable GGUF models. A projector can be selected only when it is the unique adjacent sidecar for exactly one main model; selecting it registers the main GGUF Provider and preserves the projector in `configuration.mmproj_path`. Unpaired or ambiguous projectors remain visible but disabled, and no projector is registered as a standalone Provider.
- Added injectable inventory loaders and a focused Widget regression for paired selection, capability registration and disabled unpaired projectors.
- Source commits: `50d650844653a233e9db8b1e554b28c1bf1e09a6`, `8557fe5e0f0f2b872fd381a3d845fa22e1438afc`, `bed6889bdab28471869501af1b3aa9507a4c425d`, `75d8e386cb9bec4f837cb2a05112349f55a47baa`, `3f90d6b85f5cd60776fa2645f3958d7fc87f410a`, `842ecef1db032d4ccf9cde889b98926b1a634da0`, `38f10b92592fb16eb5d129b0eb5410e056a7ef5e`, `56b557e0bf2e2d8b7e0667b52d1a89718704426c`, `b877e29baacf7257ffc00af184d9ae6fbba2d325`, `2934f1f93121d6c38775f4f91ee1aefd9e0cd0f5`. Local Flutter tests, analyzer, formatter and visual QA are pending; no PASS is claimed.

## 2026-11-18 — Managed GGUF projector inventory focused validation

- Developer-reported macOS Backend regression run passed: `python -m pytest tests/test_native_inference_api.py::ManagedGGUFModelInventoryTests -q` — **3 passed, 1 AnyIO deprecation warning**.
- This validates the focused inventory test class only; broader Backend validation, Desktop checks and UI visual QA remain separate.

## 2026-11-18 — Projector inventory test portability correction

- Fixed the projector inventory regression test's relative-path assertion to resolve both filesystem paths before comparison. This handles macOS temporary-directory aliases such as `/var` and `/private/var` without changing production inventory behavior.
- Test-only commit: `f18f1c43bbe0d8ed3b141cd1c631423afbd17f0b`. Local focused revalidation remains pending.

## 2026-11-17 — Show downloaded mmproj artifacts in Local AI Setup


## 2026-11-17 — Discover all managed mmproj sidecars

- Backend projector inventory now scans the managed model directory recursively instead of relying on completed package manifests. Loose root-level files, nested files, and projectors in incomplete/unmanifested package folders are included when their regular `.gguf` filename identifies `mmproj`/`projector`.
- Completed manifests provide optional parent-model associations only. Projectors remain separate, non-runnable inventory items; symlinks and paths outside the managed root remain excluded.
- Added regression coverage for root-level, nested, unmanifested/incomplete and non-delimited `mmproj` filenames. Local backend test execution is pending; no PASS is claimed.

- Extended the managed GGUF inventory with a separate verified projector list, preserving the runnable-model list and package-to-model association.
- Added dedicated Vision projector cards to Settings → Local AI Setup → Downloaded Models. Cards show the actual projector filename and related package model(s), and explicitly cannot be added to Chat.
- Added Backend inventory and Desktop service regression coverage. Local validation is pending; no PASS is claimed.

## 2026-11-17 — Picker test finder scope correction

## 2026-11-17 — Picker test finder scope correction

- Fixed a duplicate local `pickerList` declaration in the model-picker Widget test by reusing the finder created earlier in the test. Production code unchanged.
- Test commit: `7fc62797aea67b29910312860a2935757afe5092`. Local focused-suite rerun pending.

## 2026-11-17 — Reliable scrolling for speech specialties in picker test

## 2026-11-17 — Reliable scrolling for speech specialties in picker test

- Replaced a fixed-distance drag in the model-picker Widget test with `scrollUntilVisible` for off-screen speech specialty entries. Production code remains unchanged.
- Test commit: `e6aef3be82b0367be388dc83bc7f9324a2dfc9d2`. Local rerun pending.

## 2026-11-17 — Task-role picker test scroll synchronization

## 2026-11-17 — Task-role picker test scroll synchronization

- Corrected the model-picker Widget test to scroll its lazy list before looking up the off-screen Vision option. This addresses the reported `Bad state: No element` from `ensureVisible`; production code is unchanged.
- Test commit: `7eb2a085f9808f8822b5b5b112fa0ab9f9e0cd25`. Local suite revalidation pending.

## 2026-11-17 — Task-role routing final review refinements

- Pruned stale/ineligible task-role assignments on Provider refresh, reset image-generation/source selections between conversations, derived the unique selected Provider set from the task-role map, and displayed assigned roles on Composer chips.
- Tightened the image-generation action to require a model still present in the downloaded local inventory, reset task-role/image selections on conversation switch, and exposed assigned roles on each selected-model chip. Local validation remains pending.
## 2026-11-17 — ADR-085 task-role Chat routing and image-generation controls

- Replaced one globally active Provider with explicit `text` and `vision` role assignments. Text and image messages route to their corresponding exact local/Provider targets; each role is singular and no fan-out or automatic fallback is introduced.
- Connected the existing exact local image-generation model selector, Generate/Edit action, saved-image reuse and progress/source controls to the ordinary Chat Composer.
- Added router and Composer-control regression tests and updated the existing model-selection/vision/cancellation Widget tests. Local Flutter validation and Dart formatting remain pending.


## 2026-11-17 — Provider panel analyzer/formatter feedback recorded

- Recorded developer-reported scoped Desktop analyzer output (22 diagnostics: 4 warnings, 18 infos; no errors shown) and formatter dry-run output (2 targeted files require formatting). Cleanup and fresh local revalidation remain pending; no clean-analyzer or formatter PASS is claimed.
## 2026-11-17 — Provider panel GGUF sidecar Widget test fixture correction

- Replaced asynchronous temporary-file setup/cleanup inside the `testWidgets` FakeAsync zone with synchronous fixture operations.
- Replaced unbounded `pumpAndSettle()` calls in the GGUF sidecar test with bounded frame pumps. Test-only commit: `26752f79ea58dce86fa97a478d385f0975125801`.
- Local revalidation is pending; no test PASS is claimed.
## 2026-11-17 — Automatic GGUF Vision and separate projector presentation

- Removed the Local Image Mode toggle from the Chat Composer. A selected local GGUF with one adjacent `mmproj` now exposes Vision capability and uses the existing image attachment/vision endpoint automatically.
- Kept main GGUF weights and `mmproj` in separate Provider configuration fields. Provider management and the Add Model picker display the projector separately; it is not a standalone model.
- Moved selected-model chips outside the dark prompt input and below it, inside the glass Composer frame.
- Added focused service, attachment-policy, Provider-panel and picker/layout regressions. Local validation and macOS visual QA remain pending.

## 2026-11-17 — Chat picker multi-specialty test assertion

- Corrected the Widget test to expect the same Provider label in both Text and Coding groups when it declares both capabilities. Commit: `16db089089432ed512adc3e3f6f77759c8f24683`. Local revalidation pending.

## 2026-11-17 — Chat picker Widget test synchronization follow-up

- Replaced unbounded `pumpAndSettle()` calls inside the specialty-picker Widget test with bounded 500 ms pumps after dialog and scroll interactions. The developer-reported initial run timed out at `pumpAndSettle()`; the fix awaits local revalidation.
- Test commit: `e81ae923ef2e00911bac0f63f49c88a2a4fc51f4`. No validation PASS is claimed.

## 2026-11-17 — Specialty-based Chat model picker

- Replaced the compact single-Provider dropdown with a searchable `+ Add Model` specialty picker and a wrapping neon-outline selected-model rail in the Composer.
- Added explicit active-model selection, remove actions, conversation-scoped state, capability-based grouping and unavailable states for modalities without Chat adapters.
- No backend routing or new modality execution was introduced. Local Flutter validation and macOS visual QA remain pending.

## 2026-11-17 — ADR-085 Chat model selection contract

- Defined capability-grouped `+ Add Model` selection, specialty-coloured Composer chips, explicit single-model dispatch and fail-closed handling for unimplemented modalities.
- Added the Chat Model Selection Contract, Desktop information architecture and ADR-085. Desktop implementation follows as a separate source batch; no new inference capability is claimed.

## 2026-11-17 — Add downloaded GGUF models to Chat

- Replaced the inert Downloaded Models **Select** button with an **Add to chat** action that creates an enabled local Provider using the managed GGUF model's exact path.
- Centralized GGUF Provider registration so the Native Inference screen and Settings → Providers share the same Provider ID, endpoint, body and capabilities. Duplicate registrations are detected, UI progress and result feedback are shown, and auxiliary projector files/relative paths are rejected.
- Added service regression tests for the generated Provider payload and invalid model paths. Local Flutter validation remains pending; adding a Provider does not load the model or prove runtime readiness.

## 2026-11-17 — Targeted image-chat formatter gate passed

- Developer pulled `main` to `25cf70c74` and reran the scoped formatter check across 11 image-chat Dart paths: **Formatted 11 files (0 changed)**.
- Feature-scoped formatter gate is PASS. Repository-wide formatter cleanup remains separately open; no mass formatting was applied.
- Next: scoped review of fresh analyzer informational diagnostics. Batch 6 remains open pending Apple Silicon MLX and full device/end-to-end acceptance.

## 2026-11-17 — Desktop image-chat formatter scope review

- Reviewed the 11 Dart paths in the existing formatter batch against current `main`; all file blobs remain identical to formatter commit `94cf3cf13`. Existing developer-reported targeted formatter check: 11 files, 0 changed.
- Confirmed `main.dart` contains only the four analyzer-fix edits since that formatter commit; no additional formatting-only source commit was necessary.
- The repository-wide 101/118 dry-run remains an open, separately scoped cleanup item; no broad formatting was applied. Batch 6 remains open pending Apple Silicon MLX and full device/end-to-end acceptance.

## 2026-11-17 — Desktop post-fix analyzer and focused image-chat revalidation

- Developer pulled `main` through `6c48861ae6b027d9cbe91bc1d7c9fa4bed3b2b69`.
- Developer-reported `flutter analyze --no-pub`: **110 info diagnostics, 0 warnings, 0 errors**. Remaining infos are still open for scoped review; analyzer is not recorded as fully clean.
- Developer-reported focused image asset/task policy/unified controls/native inference/ConversationTimeline test command: **102/102 passed**.
- Earlier full Flutter suite evidence remains **603/603 PASS** and was not rerun in this update; formatter evidence remains limited to the 11 targeted files.
- Batch 6 remains open pending real Apple Silicon MLX and full device/end-to-end acceptance. Exact evidence is in `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Desktop image-chat analyzer warning fixes

- Fixed the post-`await` `BuildContext` lifecycle check in the generated-image save flow and removed analyzer-confirmed unnecessary non-null assertions in image attachment handling.
- Commit: `f3ac0ec97eada1ed35942e99133a6adc7ae0ebc4`.
- Latest supplied analyzer output: 114 diagnostics (3 warnings, 111 infos); local post-fix analyzer/test rerun is pending.

## 2026-11-17 — Batch 6 Backend full local software validation passed

- Developer-reported focused Ruff 0.17.5 check across 11 Batch 6 Backend implementation/test files: **All checks passed!**
- Developer-reported full Backend suite: **3,233 tests passed, 11 skipped, 0 failures/errors** (`Ran 3233 tests in 14.990s`).
- Developer-reported `python -m compileall -q agent api core tests`: completed without output/errors.
- Validation was run after pulling the Ruff cleanup commits through `9588d7940139712127a9bbbc6c1d80ecf993fae0`.
- Batch 6 remains **not accepted** pending Desktop formatter/analyzer follow-up and all real Apple Silicon MLX, performance, visual quality, offline, failure-path and complete Chat conversation acceptance gates. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.

## 2026-11-17 — Batch 6 Flutter test fixture correction

- Fixed the generated-image timeline widget test's malformed Base64 PNG fixture; commit 572a953e5f5a3e89308f80a60c5a8c94148c5871.
- Developer's pre-fix full Flutter run reported **602 passed, 1 failed**; focused run reported **101 passed, 1 failed**. The sole reported failure was the fixture decode, not image-generation runtime behavior. Post-fix retest remains pending.

## 2026-11-17 — Batch 6 acceptance and integration coverage started

- Added a Backend authenticated API/asset lifecycle integration regression for generate → edit → explicit save → app-manager restart → saved-image reload. The test uses a deterministic fake adapter and is not a substitute for a real MLX-Gen run.
- Added the Batch 6 acceptance protocol for full Backend/Flutter suites, Apple Silicon real-model validation, latency/RAM/quality/stability measurement, offline behavior, failure paths and one complete text + image-analysis + generation + edit conversation.
- Commits: integration test `b399de80fd3e1d91cee61c9bc0111173d54e38d8`; acceptance protocol `a428c7eeec09646c40ef6f8fd5555f98a659ddf3`; roadmap `d00c267a92fa73bf04e8d938ce8f355f30b7d6f9`.
- Local test execution and all Apple Silicon/device acceptance remain pending. No Batch 6 PASS is claimed.

## 2026-11-17 — Batch 5 Unified Chat image integration (FOCUSED TESTS PASSED; FULL ACCEPTANCE PENDING)

- Added a local image-mode surface to the ordinary Chat composer. The user must explicitly select one downloaded image model; no image model is auto-selected or substituted.
- Added explicit Generate/Edit task choices plus a visible Auto capability mode. Auto mode infers generation when no source image exists and source editing when an attached or saved image exists; edit/variation choice is bounded to the exact selected model's reported modes.
- Added same-conversation generated-image rendering, opaque transcript asset markers, explicit save, saved-image library listing and reuse as a later source.
- Added stage-level progress, request-scoped HTTP cancellation, Backend disconnect monitoring that cancels the exact adapter task, diagnostic error reporting and partial-success reporting if generation finishes but preview loading fails.
- Computer Use remains isolated and text-only. Existing text and image-understanding provider paths were not changed.
- Developer-reported focused validation: Backend **53/53** tests, targeted compileall and Ruff passed; Desktop focused tests **84/84** passed. Flutter analyze still reports 115 diagnostics (no errors reported); final format/full-suite and real-device acceptance remain pending. See `docs/history/VALIDATION_LOG.md`.
- Added Desktop tests: `desktop/test/chat_image_asset_service_test.dart`, `desktop/test/unified_image_chat_controls_test.dart` and `desktop/test/chat_image_task_policy_test.dart`; extended `backend/tests/test_image_generation_api.py` with disconnect-cancellation regressions.
- Main implementation commits: `42bf9666dff03cd0eaa91ed20052d4938cbd31cc`, `65ffb2449d5b6be0cad10e384646588940035822`, `d5735a22b7816ba2014d7eefae22adaae3d677fe`, `c7c7270e2b80046d2855f1b59dd9232cb1489cc6`, `67439d2d16f241e7a38807fecc05ff8e2a10afc2`, `074ae4318e128020089a355445824a6cfc79d616`, `2e0597aca3b1c9ae44b2dc45d9596e5d6558c366`, `44cc71cb3d6b8952a4127adcdd1033c4ef1817c2`, `3969040464d37be64e47b9e84fd5e6f542b1a441`, `d909d0503e4e6635c2d8edc35aa19d4d60bcec07`, `96e4809f8d5bffad6ec6aef5880d1bb586d73491`, `a4addfc41a5dcf98a93fda08b4eda915810d05ed`, `6adfcd81208f82c39f3c63fbb6725446353020e9`, `fb0c63db02d15627cfa82025d998642028948ffa`, `9b8467b32f91cfc969498d7c603ffdffd1f1ea47`, `f19c47e5d1d0ea40eb60425239883d4d031c96ff`, `c633c566c0b6bcc82c0a3ddb741a47ae090f33ab`, `b830b22a2259a6a0f6010afaa90c0a064c1101cf`, `bb1ae83457e95fc778026c6a1b6e80cff8f25305`, `ff483465a2748e4cf04a4ac3d910c2b592bf2612`, `8d11054707c14c7171eea7d37dc2c9b2281534fe`, `e24cad2b862bb94e0a724084c72cb43d3724230c`, `5ab3fe6b586f9348b814cd1d1fc82ec989efb466`, `af55b3dfee0d8e6c64b8d9c94c3d8a7eeae6b8f7`, `55a722aeec8045e47568bed23b13aa2fb3b5c9f4`, `b46724172afee4fd787186f51a11d958d153b640`, `218768e0daea92a79106ef5f579f535a3d262214`, `e2aa6c4580a43e53050abde1fed5341175bb240b`, `d305726c7a92c614f3b2d4b65993e18f8dcb0cbe`, `cad9a1d176d2691095b51eeb248e54c7f630759f`, `11f9ff1d3e328728545174dd15c57349e29f7595`, `3b59a7d2c81e5e8561b09d5ecb96112038b32238`, `5012d0c0f5a438d00424ed7732b454e98dd50f66`, `2a74d9fe40842164cc492d5c8fd234d284fa1c75`, `92e91e1d10a1f526d3532d766d039d445dc5a92f`, `e1df3f675a1544a66fd3536fa4ed00d421798612`, `d6a95aec83f6677704756da60f0f74e5d075f904`, `67492f60ada5bcdae1fe2928697170e6e3e78b68`.
- Architecture/contract/roadmap updates: `1bca48051d6b75552d8cc2bdfc6eeefe435a080e`, `de170bcbe80addb569cf2ca3930055fa573dff7c`, `1872596faa5290034bcd9dee51d636eeabf28594`, `cc6c13fda799823ff7ee42d6f0dbea489b36c48e`.
- Local validation is pending for the new Batch 5 source. Developer-local Flutter format/analyzer/tests, Backend focused tests/compileall and full-range `git diff --check` are required before marking the implementation locally validated. End-to-end, real-model and packaged acceptance remain deferred to Batch 6 as requested.
## 2026-11-17 — Batch 4 focused Backend lint passed (developer-reported)

- Ruff 0.17.5 completed successfully on the six Batch 4 Backend implementation/test files: **All checks passed; zero findings**.
- Final import-spacing correction: 8c4af93fd97a5de9ab52a0dd1cd04993dc87d5d1.
- Focused Backend tests (51/51), focused Desktop service tests (71/71) and targeted Backend compileall were also previously reported successful.
- Real Apple Silicon image editing/inpainting, visual QA and save/reload acceptance remain outstanding; Batch 4 is not yet accepted.

## 2026-11-17 — Batch 4 Ruff findings addressed in source; local rerun pending

- Developer installed Ruff 0.17.5 in the Backend virtual environment and ran the six-file focused lint command. The first run reported **24 findings** (13 auto-fixable), including import formatting, unnecessary UTF-8 encode arguments, deprecated asyncio timeout alias use, broad capability-resolution exception handling, intentional `ValueError` type-contract checks and a nested test context manager.
- Reviewed and updated the affected Backend adapter, capability registry, image-generation API and adapter test on `main`. Capability-resolution paths now catch `CapabilityResolutionError` rather than blind `Exception`; validation APIs retain their established `ValueError` contract with explicit `TRY004` suppressions.
- Source commits: `92454a0d039bd12f5d5aae179e7bca43e6ee5360`, `9f1b765c3148716c08c48f58a54b0a96bc6160e1`, `de2e77f1e222e33627cf1b9553ea7dfe4162370f`, `3e645f0d36faef67e53210830d4c7dcbc69d5c9b`.
- Developer-reported `git diff --check` completed without output. Ruff has **not yet been rerun** against these corrections; no lint PASS is claimed. Focused unit tests and compileall must also be rerun after pulling the new commits.
- The local `git status` output contains runtime/request data and a local Xcode scheme modification; none of these are part of the source commits. The Desktop Dart formatter diff remains unreviewed because the supplied diff command used paths relative to `backend/` instead of `../desktop/`.
- **Status:** Ruff correction committed; local lint/test revalidation pending; Batch 4 remains not accepted.

## 2026-11-17 — Batch 4 compile and Desktop service tests pass; lint/format review remains open

- Developer-reported targeted Backend `compileall`: completed without errors.
- Developer-reported `flutter test test/native_inference_service_test.dart`: **71/71 passed**.
- Ruff did not run because the executable is unavailable in the local environment (`zsh: command not found: ruff`).
- Dart formatter changed the two targeted Desktop files; review those local diffs before committing any formatting changes to `main`.
- Full-range `git diff --check`, real Apple Silicon image-to-image/inpainting and visual/save-reload checks remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 4 image-editing focused Backend regressions pass

- Developer-reported local Backend suite: **51/51 passed** across MLX-Gen image generation/editing, image-edit API, multimodal capability registry, ChatAssetManager and Chat Asset API.
- The run also confirms the duplicate empty capability-profile registration regression is fixed by commit `342f8e6a2a768bdc50cbc7ac7c519bcb15ec9957`.
- This is focused Backend unit-test evidence only. Compile/static checks, Desktop tests, real Apple Silicon image-to-image/inpainting and visual/save-reload acceptance remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 2 Image Asset Management focused Backend validation passed

- Developer-reported local focused suite: **51 tests passed** across ChatAssetManager, Chat Asset API and AgentContainer Computer Use composition.
- Targeted `compileall` and `git diff --check 3905072d6014cf0a6e13c6283fca161d68c9a503..HEAD` completed without reported errors.
- The symlinked-ancestor and empty-inventory regressions both pass. Local runtime data and the Xcode scheme change remained untouched.
- This is focused Backend validation, not full Desktop or end-to-end multimodal acceptance. Exact commands/evidence provenance: `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Revalidate Chat asset directory before inventory scan

- Added an `lstat`/resolved-parent validation after allowing a missing assets directory, so a directory that appears before inventory is scanned is still checked for symlink and parent-boundary violations.
- A genuinely absent assets directory continues to return an empty inventory without being created.
- Commit: `d65db4a5702a5ba12e6f186ae30ab3af302d89f1`. Local validation pending.

## 2026-11-17 — Treat an uncreated Chat assets directory as an empty saved inventory

- `ChatAssetManager.list_saved()` now returns an empty list when the configured app-state directory is valid but the `assets/` child has not yet been created. It does not create storage during a read-only inventory operation.
- The configured root and assets symlink checks remain enforced; save still creates the private assets directory. Other read/delete behavior is unchanged.
- Added regression coverage for empty inventory without directory creation. Commits: `25a8154df4f2eaf6d216ccb7d6a39a7d3e8e2dc2`, `eec6750147a137089473cb89cf9d6f01ab7f468f`.
- Local rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Correct macOS app-state path canonicalization for Chat assets

- Fixed `ChatAssetManager` rejecting valid app-state roots whose ancestor path is a platform symlink (such as `/var` → `/private/var`). The configured root itself remains required to be a real directory, and the assets child remains independently symlink-checked.
- Added a regression test for a valid symlinked ancestor; existing symlink-root protections remain in place.
- Developer's first focused Batch 2 run exposed 10 failures/errors (39/49 passed); the fix is committed but requires local rerun. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Add Backend Chat Asset Management (Batch 2)

- Added a dedicated request-bound ChatAssetManager, separate from Computer Use visual evidence storage.
- Added bounded one-frame JPEG/PNG/WebP raster decoding with Pillow, transient TTL/quotas, opaque IDs, request/conversation ownership and explicit generated-output persistence.
- Added private atomic saved-output publication, SHA-256 manifest integrity, source lineage, symlink/traversal protection, saved quotas and cleanup.
- Added authenticated local Chat asset list/metadata/content/save/delete API and wired expiry/shutdown cleanup into the Backend lifecycle. AgentContainer terminal cleanup releases inputs on successful completion and all transient assets on failure/cancellation, while preserving generated outputs for display/save.
- User inputs remain transient and cannot be saved through this API. Generated outputs persist only after an explicit save action. Existing GGUF/Ollama Base64 inference routes and Flutter attachment UI are not yet migrated; Computer Use remains text-only.
- Added focused Backend manager/API regression tests. Developer-local test/compile/diff-check evidence is pending; no validation PASS is claimed.
- See `docs/backend/CHAT_ASSET_MANAGEMENT_CONTRACT.md`, ADR-084 and `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — Define local multimodal Chat Batch 1

- Added ADR-083 and the multimodal Chat contract: local-only execution, manual exact model/runtime selection, highest-quality target and no automatic fallback.
- Added a typed Backend capability registry that admits only verified task capability evidence for the exact selected local model/runtime and immutable artifact fingerprints. It does not discover, rank, load or dispatch models.
- Documented the separate Asset Management, image-generation, image-editing, unified Chat and E2E delivery batches. Existing GGUF/Ollama vision paths and Computer Use isolation are unchanged.
- Developer-reported local Backend validation: 11/11 focused tests passed and targeted `compileall` completed without error. The full-range `git diff --check 570a090178ac0b71d5e8eb7a9ffe057c27e9b6d0..HEAD` was rerun after documentation cleanup and exited with no output. These checks do not imply Desktop/runtime integration, Asset Management, image generation/editing or E2E acceptance.

## 2026-11-16 — Normalize local GGUF text output and improve image attachment UI

- Prevented llama.cpp CLI startup/help framing and leading `Assistant:` labels from leaking into ordinary Local Chat responses; the text CLI now requests non-conversation output.
- Added a rounded-square image preview in the composer with a hover-only close button, plus a slightly larger rounded-square image in the sent user message. Image bytes remain transient and are not persisted.
- Added Backend and Flutter regression tests. Local formatting, tests, analyzer and manual Debug rerun are pending.

## 2026-11-16 — Align macOS inference candidate lock with reported Xcode 27.2 toolchain

- Updated the isolated macOS 27 candidate lock to Xcode 27.2 (27B52), SDK 27.2, CMake 3.31.6, Ninja 1.12.1, Git 2.54.0, Python 3.14.6 and LLVM 19.1.7, based on developer-supplied terminal output.
- Left the canonical pinned baseline unchanged. The candidate remains unvalidated; no build, staging, signing or inference acceptance is implied.
- Updated the inference-engine README to clarify the `llama-server` candidate artifact and preflight requirements.

## 2026-11-16 — Validate GGUF Vision staging guard regression

- Developer-reported local Backend command `pytest -q tests/test_bundled_runtime.py`: **9 passed in 0.06s**.
- The focused guard/manifest regression suite is validated. Clean macOS app build, code signing, staged runtime inventory and real Gemma image inference remain pending.

## 2026-11-16 — Require llama-server in the Xcode staged-payload completeness check

- Fixed the Xcode build phase that could accept an existing text-inference payload as complete without checking for `llama-server`. Such a payload left text chat working but made GGUF image requests unavailable.
- Added Backend regressions for the Xcode project guard and the source manifest's flat runtime paths; corrected the macOS Inference Engines README to list the staged server executable and aligned the manifest with the actual staging layout.
- Existing incomplete app bundles must be rebuilt cleanly. The focused Backend regression subsequently passed (9 tests); macOS build/signing and a real Gemma image smoke test remain pending.

## 2026-11-16 — GGUF vision macOS path fix validated

- Developer-reported focused vision tests passed (8/8).
- Developer-reported targeted Backend suite passed (87/87, 1.873 seconds).
- Documented Python compileall checks completed successfully.
- Validation scope is the targeted tests and compile targets, not the entire repository or hardware-backed model inference. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — Correct GGUF vision macOS canonical-path regression assertion

- Fixed the vision integration test to compare resolved Path values for both the main model and mmproj process arguments. This handles macOS /var to /private/var canonicalization without weakening the assertion that the server receives the intended files.
- Runtime code is unchanged. Test commit: eed97653f8330e46f5eb5b86590ca66e0e783589.
- Focused and full Backend reruns remain pending; no validation PASS is claimed.

## 2026-11-16 — Correct GGUF vision regression fixtures and isolate Keychain-dependent test

- Corrected PNG signature/fixture bytes, compared the resolved macOS executable path, and included the optional `llama-server` digest/size in the runtime-verifier test inventory.
- Isolated public Hugging Face metadata review tests from the machine's real Keychain credential by mocking token lookup to return no token. This prevents test output from including user credentials.
- Follow-up commits: `c0810416bedaf236eec27429fe4ef85af8684779`, `610298a0a5d8067e9d8b7375a4e480a2b6026f2f`, `e3aa31bf0c45d8299e13d46687a7fe12c9293225`, `00a3b2db8781eb99c7f2efd65002a9bcc8e8696a`.
- First developer-reported Backend run: 87 tests, 5 failures, 82 passes. Corrections are committed; rerun required. No PASS claimed.


## 2026-11-16 — Exclude GGUF projector sidecars from chat Providers

- Identified why Gemma's `mmproj-model-f16-4B.gguf` appeared as a second downloadable model: managed GGUF inventory treated every package `.gguf` file as a standalone model.
- Backend inventory now omits delimited `mmproj`/`projector` sidecar filenames but retains their downloaded files in the package.
- Desktop filters auxiliary files from the downloaded-model Provider picker and chat model selector, rejects them in manual GGUF selection, and labels existing saved entries as auxiliary rather than chat models.
- Backend inference rejects a projector file explicitly instead of invoking llama.cpp with it as the primary model.
- Added Backend inventory/inference regressions and a Desktop classification policy test. Local validation and a real Gemma generation check are pending; no PASS is claimed.
- Source/test commit SHAs: Backend/helper: `fcd270e7663754ec610b47265e4decb3c08a7a36`, `3ce2d012ff1f366a447f8db971cad53709e0af4e`, `6efd66e9d47a00be127b1825fb820a911651f0f2`; Backend regressions: `6d91428957ca7fe9f7b9430974c4215661349929`, `5795f064b364b5b2899845640958c63a27f2a45f`; Desktop policy/UI: `fd78975fe7bd965b7adf12b50cef4e7a69684277`, `964176cd88ba51cc566830836867d282cad45381`, `0d8961378f8059f5f35e72a2027b790e23697385`, `c102e00c023aa619b6412a88a3eeede83d298ad3`, `eac9029172d61975c7b595cbfb48cd1f739b4768`, `d2809eb1745ecf660cbb1eb8c7b8015cc176d4e4`.

## 2026-11-16 — Use system browser for gated Hugging Face licence review

- Replaced the embedded gated-model WebView with the operating system's external browser. The model page now uses the browser profile used for OAuth sign-in, avoiding the separate WebView cookie/session context and its reported scrolling problem.
- Kept the OAuth token in the Backend OS-native SecretStore; it is never injected into the browser page. After the user completes the licence/access step, MYAGENT checks the exact pinned package using its stored credential.
- Added explicit guidance to use the same Hugging Face account and browser profile. Manual access requests may still require repository-owner approval.
- Source commit: `267ef3c156bd8b5dae21ef6115b381eab493625f`. Local formatting, focused Flutter tests/analyzer, and live browser/access validation remain pending.

## 2026-11-16 — Fix gated Hugging Face WebView interaction and clarify access retry

- Routed pointer gestures to the embedded WebView so page scrolling works inside the review dialog; made the dialog responsive to the available desktop viewport and added page-load progress.
- Replaced the misleading `I accepted / requested access` action with `Check access & continue`. The action retries the exact package and rechecks upstream access; it does not accept terms or grant access.
- Clarified that the user must use the same Hugging Face account connected in MYAGENT, and that a manual access request may remain pending for owner approval. Access-denied feedback now states this explicitly.
- Local formatting, focused Flutter tests/analyzer, and live WebView/access checks are pending; no PASS is claimed.

## 2026-11-16 — Move Hugging Face connection toggle to Discovery header

- Moved the connection control beside the model-library selector at the top of Discovery.
- Consolidated connect and disconnect into one button whose label reflects credential state (`Connect` / `Disconnect`).
- Removed the connection/token explanatory copy and duplicate inline connection actions. OAuth flow and credential storage were not changed.

## 2026-11-16 — Embedded Hugging Face gated-model licence review

- Replaced the gated-model external-only review step with an in-app WebView showing the exact Hugging Face model page.
- The WebView is entered only for repositories explicitly marked `gated: true`; public model download behavior is unchanged.
- Restricted embedded navigation to HTTPS Hugging Face domains and retained an external-browser fallback for sign-in/identity-provider compatibility.
- OAuth PKCE and token redirect/callback handling are unchanged. Local Desktop formatting, focused Flutter tests/analyzer, and live gated-access validation are pending; no PASS is claimed.

## 2026-11-16 — Fix macOS Keychain "item not found" handling (credential store unavailable)

- Symptom after the OAuth token-format fix: `Could not save Hugging Face token: HUGGING_FACE_CREDENTIAL_STORE_UNAVAILABLE`.
- Root cause: `_MacOSKeychainGateway` treated `status == 44` as "item not found", but the Keychain APIs return `errSecItemNotFound` = `-25300`. The first save looks the item up before adding it, so every first-time save (and every delete of a missing item) raised `NativeSecretStoreError`, which the API reported as a 503.
- Fix: compare against `-25300` for lookup and delete. Other non-zero statuses still fail closed.
- Diagnostics: the credential PUT 503 now carries a bounded `reason` (OS status text for native-store errors, otherwise only the exception class name; never token data) and Desktop appends it to the error message.
- Added regression tests with a fake Security framework covering first-save, missing-item delete and fail-closed behaviour on other statuses. Backend native-secret/Hugging Face suites pass; live macOS confirmation pending.

## 2026-11-16 — Accept dotted Hugging Face OAuth access tokens

- Root cause of `unexpected_token_format; token_length=573; ascii_punctuation:2`: the live OAuth access token has the `hf_` prefix but contains two `.` separators, which the `[A-Za-z0-9_-]` allowlist rejected (the earlier length-limit change was not the actual cause).
- Widened the token allowlist to the RFC 6750 bearer-token alphabet `[A-Za-z0-9._~+/-]` with optional trailing `=` padding, keeping the `hf_` prefix and 10–4,096 length bounds. Applied consistently in Desktop (OAuth exchange, diagnostics, credential save) and Backend (credential storage, metadata review, package download). Whitespace and control characters remain rejected.
- Updated the diagnostic character classes and tests: the malformed-token regression now uses `!`, and the OAuth/credential success tests use a dotted 573-character token.
- Backend Hugging Face tests pass (31). Flutter tests and live OAuth confirmation pending.

## 2026-11-16 — Repair OAuth diagnostic source edit

- Restored `desktop/lib/services/native_inference_service.dart` from the known-good snapshot after a malformed edit caused Dart parser errors, then reapplied the redacted token character-class diagnostic without changing unrelated service code.
- Corrected source commit: `8ea3bdc0a0790628e1cee7604e5acc170772f8db`. Local formatting and Flutter test validation pending.

## 2026-11-16 — Add redacted invalid-character classes to Hugging Face OAuth diagnostics

- HTTP-200 OAuth token format failures now include counts for ASCII punctuation, whitespace and non-ASCII code points only. No token characters or substrings are exposed.
- Added a regression proving a punctuation-containing synthetic token is classified and remains absent from the error.
- Source commit: `ab473725c4cef5b534b02fcd487450e09ae0364e`; test commit: `1567e40e2d7740af8700f47849a832da1713aa09`. Local formatting and Flutter validation pending.

## 2026-11-16 — Accept bounded long Hugging Face OAuth tokens

- The reported safe diagnostic `unexpected_token_format; token_length=573` identified a valid-prefix token rejected by the previous 512-character maximum. Raised the bounded maximum to 4,096 characters while retaining the `hf_` prefix and URL-safe character allowlist.
- Applied the same rule across Desktop OAuth/credential validation and Backend credential storage, metadata review, and package download.
- Added long-token regressions for Desktop OAuth exchange/persistence, Backend credential storage, metadata review, and package download authorization.
- Source commits: `ef36f64966f9678f7338c468961d1fc00a3928ec`, `36cfb720e2f567857afef90de7dc64da3789870a`, `fee79b17f5c4b8ebb7b6a1c67e1fd63f2e5637d1`, `d46ff608b24d977f7459ae5e73a6e6f6debc003b`. Regression commits: `53b18ab109e13eef5309e48dd421bc4b70423aac`, `4e920c6038a6e0fb9a3a0952a99a7cc06c2e686d`, `43c5158f592c178eb054594623f3c38c9abed62f`, `9737c82bd549a680ec14b8ced2db26b72a330f64`, `0dd1fc39c9d33207252b6c779093f9714e1f190b`.
- Local validation pending; live OAuth confirmation pending.

## 2026-11-16 — Add redacted Hugging Face OAuth HTTP-200 response diagnostics

- Added safe metadata to malformed HTTP 200 token-exchange errors so the actual response shape can be identified without revealing credentials or response values.
- Added regressions for missing access-token fields and secret-value redaction.
- Source/test commits: 82695721d50845686e639f5a424ee72819df6820, 02e034dbf4ab675153a877649059ec122ec15a03. Local validation pending.

## 2026-11-16 — Hugging Face OAuth token-exchange diagnostics

- Replaced the generic token-exchange failure with a bounded diagnostic containing the allowlisted OAuth error code (or HTTP fallback) and status. Raw upstream descriptions and credential-bearing response data are not surfaced.
- Added regressions for `invalid_client` and malformed HTTP 200 token responses.
- Documented that the Hugging Face OAuth Application must be public (no configured Client Secret) because the native Desktop client uses Client ID + PKCE and intentionally ships no secret.
- Source/test commits: `90a123848f055dc7ebc1bf2d9ac3fa90748a1ed1`, `3a1f367198846aa0ba5f539ec28da37d5bd21734`. Local validation pending.



## 2026-11-15 — CU-A Evidence Store recovery journal hardening validated

- Added bounded no-follow regular-file reads for recovery journals and regression coverage for FIFO, symlink and oversized journal files.
- Developer-reported focused Backend validation: **58 passed, 14 subtests passed** across evidence store, capture, verifier and finalizer suites.
- This closes only the focused local validation gate for this recovery-journal hardening slice. CU-A remains PARTIAL; CU-B remains BLOCKED; live TCC attribution and final ADR-080 E2E remain outstanding.


## 2026-11-15 — CU-A fail-closed exception boundaries validated

- Adapter observation and evidence persistence now convert unexpected ordinary exceptions into explicit unverified outcomes rather than allowing exceptions to escape the completion-evidence path.
- Added regression coverage for unexpected adapter and persistence exceptions.
- Developer-reported focused Backend validation: **49 passed, 14 subtests passed** across the evidence store, postcondition capture, verifier and finalizer suites; targeted `compileall` for the three affected modules completed without reported errors.
- This closes the focused local validation gate for this exception-boundary slice only. Live macOS/TCC diagnostics and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — CU-A AX element process identity binding (FOCUSED VALIDATION PASS; DEVELOPER-REPORTED)

- Hardened Task postcondition capture so the AX application element PID must equal the uniquely resolved target application's PID.
- For a frontmost target, the AX focused-window element PID must independently match that same target process. AX PID lookup failures or mismatches fail closed as unavailable.
- Added a focused regression assertion for the native helper's process-identity checks. Local pytest and Swift type-check remain pending; live TCC responsible-process attribution remains open.

## 2026-11-15 — CU-A AX process-identity binding focused validation completed

- Developer-reported focused Backend tests: **24 passed, 1 skipped in 0.07s** for `test_macos_accessibility_observer.py` and `test_macos_task_postcondition_capture.py`.
- Developer-reported Swift helper `swiftc -typecheck` and targeted Python `compileall` both completed without reported errors.
- This closes the focused local validation gate for the AX process-identity binding source change only. Live TCC responsible-process attribution and complete ADR-080 acceptance remain open; CU-A remains PARTIAL and CU-B remains BLOCKED. E2E remains deferred until full contract implementation.

## 2026-11-15 — CU-A Desktop parent-cancellation race cleanup

- Added typed cancellation resolution: confirmed cancellation, exact-Request terminal status after a cancellation race, or unresolved.
- Desktop now releases the matching retained Session prompt and stops polling only for confirmed cancellation or a validated terminal Request status. Unknown/live/mismatched status preserves the context and reports unresolved cancellation.
- Added focused TaskService regressions for confirmed cancellation, terminal-race resolution, live Request, mismatched Request identity and blank ID.
- Local Flutter test/formatter validation is pending; CU-A remains PARTIAL, CU-B remains BLOCKED and ADR-080 E2E remains deferred.


## 2026-11-15 — CU-A Desktop parent-cancellation reconciliation focused tests passed

- Developer-reported focused Flutter command covering `task_service_computer_use_cancellation_test.dart` and `native_inference_service_test.dart`: **58 tests passed**.
- Mocked HTTP 409 cancellation-conflict messages appeared in the expected race/unresolved test cases; the suite ended with `All tests passed!`.
- Dart formatter validation remains pending. This closes only the focused Desktop regression-test gate; CU-A remains PARTIAL, CU-B remains BLOCKED and ADR-080 E2E remains deferred until the full contract implementation is complete.

## 2026-11-15 — CU-A terminal cleanup fail-closed regression tests passed

- Developer-reported focused backend suite covering Approval Store, Operation Store, Agent Container composition, Session lifecycle and Request terminal cleanup: **82 passed, 5 subtests passed**.
- The result validates the new corrupt-record fail-closed regression cases within the targeted suites. This is not E2E or full ADR-080 acceptance; CU-A remains PARTIAL and CU-B remains BLOCKED.


## 2026-11-15 — CU-A durable Session file read hardening (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced check-then-read access for Session event ledgers and snapshots with a bounded regular-file reader using `O_NOFOLLOW`, `fstat` regular-file validation and a bounded read loop. This closes the symlink time-of-check/time-of-use gap and rejects oversized records before reading their contents.
- Added focused regressions for symlinked event ledgers, symlinked snapshots and oversized regular files.
- Source commits: `c730183f9610fa52c986bb9d828a2526bfd8d184`, `7f5f3bdd91502090c32653cde53c97554ee543ce`; test commit: `f83aaeb718a4b5fcf7f1d981f9e67991c8fdb882`.
- Local validation is pending. No PASS is claimed. Run the focused Session Store and lifecycle regression modules before treating this hardening as validated. This is not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — CU-A durable Session file read hardening focused tests passed

- Developer-reported focused backend suites for Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission: **44 passed**.
- This validates the bounded no-follow Session file read changes and the relevant lifecycle/admission regressions. Focused tests only; CU-A remains PARTIAL and CU-B remains BLOCKED. No E2E or overall ADR-080 acceptance is claimed.


## 2026-11-15 — Harden Session Store against special files and oversized appends

- Added no-follow/nonblocking regular-file validation for Session lock, snapshot and event-ledger access, and preflight aggregate-size enforcement for event appends.
- Added FIFO and append-overflow regression tests. Local validation pending; no PASS claimed.


## 2026-11-15 — Session Store special-file regression validation passed

- Developer-reported focused Backend validation: **48 passed in 0.52s** across Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission.
- Fixed the FIFO lock test's setup to tolerate an absent initial lock file (`unlink(missing_ok=True)`); test fix commit: `0e2a8704d143d8b40e707a711fc906e6533e7046`.
- This is focused regression evidence only; CU-A remains PARTIAL, CU-B remains BLOCKED, and no E2E or overall ADR-080 acceptance is claimed.


## 2026-11-15 — CU-A Evidence Store duplicate JSON key rejection validated

- Evidence records and recovery journals now reject duplicate JSON object keys rather than accepting ambiguous JSON payloads.
- Added focused regressions for duplicate keys in both persisted record and recovery journal parsing.
- Developer-reported focused Backend validation: **60 passed, 14 subtests passed in 0.36s** across evidence store, capture, verifier and finalizer suites.
- This closes only the focused validation gate for this slice. CU-A remains PARTIAL; CU-B remains BLOCKED; live TCC responsible-process attribution and full ADR-080 E2E remain outstanding.

## 2026-11-15 — CU-A Evidence Store duplicate JSON key validation rerun

- Follow-up developer-reported focused Backend validation: **61 passed, 14 subtests passed in 0.30s** across Evidence Store, postcondition capture, verifier and finalizer suites (same command as the prior 60-test run).
- This confirms the focused duplicate-key/recovery and completion-evidence regression slice only. CU-A remains PARTIAL; CU-B remains BLOCKED; live macOS/TCC responsible-process attribution and full ADR-080 E2E remain outstanding.

## 2026-11-16 — Persist and apply Local AI hardware tuning

- Added Save Changes/Discard changes controls and saved/unsaved/error feedback to Hardware & Model Tuning.
- Persisted versioned per-user GGUF tuning settings and connected the local GGUF provider to use them on subsequent prompts.
- Added unit coverage for persistence, validation, safe defaults and parameter resolution. Local execution of formatter, Flutter tests/analyzer and real inference remains pending.

## 2026-11-16 — Local AI tuning validation follow-up

- Recorded developer-reported focused Flutter test PASS (65 tests) and formatter idempotence.
- Recorded analyzer result transparently: 101 issues, not a clean analyzer pass. Follow-up cleanup addressed diagnostics in the new settings store and test import; local revalidation remains pending.

## 2026-11-16 — Hugging Face package download credentials and actionable recovery (SOURCE + TESTS UPDATED; VALIDATION PENDING)

- Added authenticated Desktop-only token management backed by the OS-native SecretStore; token values are never returned or journaled.
- Scoped Hugging Face bearer authorization to `huggingface.co` and stripped it before CDN/Xet redirects.
- Added actionable HTTP/network/storage error categories and preflight free-space validation while retaining partial files for safe resume.
- Added focused regression tests for credential storage, token secrecy, origin scoping and failure categories. Ollama code paths were not changed; regression validation remains pending.


## 2026-11-16 — Hugging Face public metadata review without Keychain access

- Fixed public Hugging Face metadata review to proceed without an optional token when the OS credential vault is unavailable.
- Kept package-download credential lookup strict; added API regressions proving the review fallback and strict download behavior.
- Developer-reported focused Backend run exposed the regression (2 failed, 71 passed, 18 subtests); revalidation after the fix is pending.


## 2026-11-16 — Stable Hugging Face metadata review error codes

- Prevented free-form exception messages from leaking through the metadata review API error-code field.
- Only exact authentication-required/access-denied service codes map to dedicated 401/403 responses; generic failures use HTTP 502 and `HUGGING_FACE_REVIEW_FAILED`.
- Added API regression coverage. Developer-reported focused run before this fix: **1 failed, 74 passed, 18 subtests passed**; revalidation remains pending.


## 2026-11-16 — Hugging Face focused Backend regression validation passed

- Developer-reported focused suite: **76 passed, 20 subtests passed in 1.66s** across Hugging Face review, package download, recovery, native inference API and Ollama pull tests.
- This confirms the regression fixes for optional Keychain fallback and stable metadata-review error codes within the focused Backend suite.
- Desktop formatting/Flutter validation and manual download/resume/end-to-end checks remain separate and are not claimed as passed.


## 2026-11-16 — Replace manual Hugging Face token entry with OAuth PKCE browser sign-in

- Removed the personal access-token text field and manual device-code entry from the Native Inference model catalog.
- Added public OAuth Authorization Code + PKCE (S256), a one-shot loopback callback, and secure token persistence through the authenticated Backend SecretStore endpoint. No Client Secret is embedded.
- Public model access remains unauthenticated; gated model authentication errors offer Connect Hugging Face and automatically retry the exact pending package after browser consent.
- Added Desktop regressions for PKCE parameters, callback state validation, successful token persistence and explicit user denial. Local formatting, Flutter tests/analyzer and live authorization/download checks remain pending.


## 2026-11-16 — Correct Dart OAuth loopback test socket API

- Replaced the unsupported `Socket.shutdown()` call in the raw loopback OAuth test helper with `Socket.close()` so the request output is closed using Dart's `IOSink` API while the response stream remains readable.
- Developer-reported rerun before this fix failed at test compilation; formatter completed and analyzer reported 99 issues including the compile-time API error. Focused Flutter tests and analyzer must be rerun locally; no PASS is claimed.


## 2026-11-16 — Handle OAuth user denial in the awaited callback flow

- The loopback callback now completes with a nullable no-code result on `access_denied`; the main awaited OAuth flow raises the expected `StateError`. This avoids an unhandled `Completer.completeError` occurring before the caller consumes the callback future.
- Developer-reported validation immediately before this fix: 54 tests passed and the denial test failed; `flutter analyze` reported 90 info-level issues and no errors/warnings. Re-run required; no PASS is claimed.


## 2026-11-16 — Hugging Face Desktop OAuth focused tests pass

- Developer-reported `flutter test test/native_inference_service_test.dart`: **55 tests passed** after the OAuth denial callback fix.
- Developer-reported `flutter analyze`: 90 info-level diagnostics, with no warning/error diagnostics in the supplied output.
- Live browser authorization, public/gated downloads, resume and end-to-end inference remain unverified.
## 2026-11-16 — In-app Hugging Face gated model access prompt

- Propagated Hugging Face's gated-repository flag through catalog search/detail metadata and displayed access status in model details.
- Gated model Download now opens an in-app prompt with repository/license information, a browser handoff to Hugging Face, and an explicit continue/retry action. Hugging Face itself records the user's acceptance or access request; manual approval may still be required.
- Access-denied package tasks retain the exact model details and offer an in-app review/retry path. Public model download and existing safe resume behavior are unchanged.
- Added focused Backend and Desktop regression coverage. Local formatter, Backend/Flutter tests, analyzer and live gated-download flow remain pending; no PASS is claimed.


## 2026-11-16 — Local inference attachment/vision Backend regression tests pass

- Developer-reported focused Backend command covering native inference API, Ollama inference and GGUF vision: **74 passed, 23 subtests passed in 1.62s**.
- This rerun validates the test-fixture correction committed as `2fc05fee1d7a71edeb89cfd4c0c1be215eb53a71`.
- Flutter/Desktop attachment UI validation and live model/hardware inference remain separate pending checks; this is not full Chat Attachment Contract acceptance.
- Evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-17 — Batch 3 local Apple Silicon image generation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Selected MLX-Gen 0.38.0 for Apple Silicon and added a managed-runtime adapter using the public `mlxgen` CLI. Runtime must be provisioned explicitly at `runtimes/mlx-gen`; no automatic executable installation or arbitrary PATH lookup is performed.
- Extended the existing Local AI Setup Hugging Face package task/downloader with optional `package_type=mlx_image`. GGUF remains the default; credentials, task journal, progress, resume, cancellation and managed model storage are shared. Desktop service now exposes image inventory, exact model activation and transient generation; image discovery UI and unified Chat wiring remain pending. Added nested file support and source integrity verification for LFS SHA-256 and Git blob SHA-1.
- Added image model inventory/activation/generation API routes. Activation binds exact model/runtime fingerprints and declares capability; only a successful local generation registers verified evidence.
- Generated output is registered as a transient ChatAssetManager asset. Durable persistence remains explicit through the existing save API.
- Added focused Backend regressions for MLX adapter contracts, nested/Git-hash package download and model package endpoint routing. Extended the Desktop NativeInferenceService with optional `packageType`.
- Local Backend/Flutter tests, formatting/static checks, runtime provisioning, actual Apple Silicon image generation, asset save/reload, cancellation and offline-network checks are pending. No PASS or end-to-end acceptance is claimed.
- Details: `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`, ADR-085, `docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md`.


## 2026-11-17 — Batch 3 image model discovery and activation UI

- Added task-scoped Hugging Face image-generation discovery, pinned MLX package file metadata, and SHA-256/Git blob SHA-1 provenance.
- Integrated image model inventory and explicit revision activation into the existing Local AI Setup Downloaded Models page.
- Reused the existing model package task/downloader and managed storage; GGUF remains the default catalog/package path.
- Local validation and real Apple Silicon generation remain pending.

## 2026-11-17 — Batch 4 local image editing source implementation (LOCAL VALIDATION PENDING)

- Extended the managed MLX-Gen adapter with model-capability-gated image-to-image edit/reference and latent variation.
- Added an authenticated request-bound edit API accepting opaque source and optional mask asset IDs. Inpainting requires explicit masked-edit support from the exact selected model capability response.
- Source images remain unchanged; edited output is a new transient generated asset with source lineage and remains unsaved until explicit save.
- Reused the existing local/offline process lifecycle and added Backend and Desktop regression source. Local tests, compileall, static checks and real Apple Silicon visual QA remain pending.
- See the Batch 4 section in docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md and docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md.

## 2026-11-17 — Batch 6 Desktop Flutter test suites passed (DEVELOPER-REPORTED)

- After commit `c3cd7000d5c24f3a55e77f2e0fb5f8be15e9d916), the focused image/chat/native-inference test set passed: **102/102**.
- Full `flutter test` passed: **603/603**.
- The rerun confirms the generated-image timeline regression after the card and inner Image received distinct keys. Earlier failures were confined to the test fixture/assertion and are superseded by this passing run.
- Formatter/analyzer follow-up, Backend full-suite validation and all real-model/macOS performance and end-to-end acceptance remain pending. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.


## 2026-11-17 — Batch 6 full Desktop test rerun

- Developer-reported full Desktop `flutter test`: **603/603 passed**.
- Formatter dry-run found 101 of 118 files would change; no mass-formatting changes were applied. Formatter gate remains open.
- Prior analyzer result: 110 infos, no warnings/errors.
- Hardware MLX, performance/RAM, visual quality, offline/failure/cancellation and complete ordinary-Chat acceptance remain pending. Batch 6 is not accepted.

## 2026-11-17 — Desktop image-chat dropdown deprecation fix (LOCAL REVALIDATION PENDING)

- Triaged the full developer-provided analyzer output: 110 info diagnostics, no warnings/errors. Kept unrelated legacy/style diagnostics out of this bounded patch.
- Replaced deprecated `DropdownButtonFormField.value` usage in the model and task selectors with `initialValue`; selection-sensitive keys preserve externally driven changes. Added a widget regression for model/task selection updates.
- Commits: `5819a21bdab18b9734aec9ad0d0eae33f48ddbaf`, `b802cd98a83c2ab7699e78e22f2e576649de2fcc`. Local validation after these commits is pending.

## 2026-11-17 — Image-chat dropdown follow-up validation

- Focused widget test reported by developer: 3 passed. Full Desktop analyzer reports 108 info diagnostics and no warning/error diagnostics; the two deprecated dropdown findings are gone.
- Formatter check identified one test file needing formatting. Since check-only mode was used, formatting has not yet been applied; formatter gate remains pending.

## 2026-11-17 — Image-chat formatter validation

- Scoped formatter check reported PASS (2 files, 0 changed) after the developer formatted the test file. Focused widget test: 3 passed; full analyzer: 108 info diagnostics and no warnings/errors shown.
- The test formatting edit remains local and awaits diff review/synchronization to main.

- Synchronized the reviewed formatting-only cleanup in `desktop/test/unified_image_chat_controls_test.dart` to `main` (`181c319216a84405079cd9b31e10df0d2fe0e647`).

## 2026-11-17 — Desktop image asset analyzer cleanup

- Replaced conditional map entries with null-aware entries and endpoint string concatenation with interpolation in the Chat image asset service; removed a redundant typed-data test import.
- Commits: `b7daa86ab78ce334d783e7c908c410c25dcc81f6`, `0efc1733e38806179897517219e482e4bab0c7c1`.
- Local revalidation is pending; no new test/analyzer PASS is claimed.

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


## 2026-11-17 — Local provider detail layout

- Made local GGUF/Ollama provider details vertically scrollable so long model/projector paths and artifact rows do not overflow short content panes.
- Added a widget-test assertion that selecting the local provider produces no Flutter rendering exception.
- Focused local revalidation is pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-17 — Provider panel overflow fix validated

- Developer-reported isolated provider panel widget test passed: **7/7**.
- Developer-reported focused provider/chat regression suite passed: **28/28**.
- The local GGUF/mmproj detail selection no longer produces the previously observed RenderFlex overflow in the focused test. Broader Desktop and platform/device acceptance remain separate gates.


### 2026-11-17 — Chat model picker test Scrollable finder correction

- Corrected the speech-specialty test scrolling helper to pass the actual descendant `Scrollable`, rather than the keyed `ListView` widget finder.
- Test-only change; local focused Flutter revalidation is pending. No PASS is claimed.
- Commit: `f3e482fe33c75181d95ebf9f67d12468769e04b2`.


### 2026-11-17 — Chat model picker lazy-list assertion correction

- Updated the Widget test to assert each speech-specialty heading while it is actually visible, rather than expecting multiple off-screen lazy-list children to remain mounted simultaneously.
- Test-only commit: b44190494f9919987e8fe365749a5daec948ec05. Local focused Flutter revalidation is pending; no PASS is claimed.


### 2026-11-17 — Focused Chat/provider regression suite validated

- Developer-reported focused eight-file Flutter suite passed: **45/45 tests** (`00:05 +45: All tests passed!`). This includes the model-picker lazy-list scrolling/assertion regression.
- Dependency resolution completed; 22 newer package versions remain outside current dependency constraints. No dependency changes were made.
- This closes only the focused eight-file regression gate. Analyzer, formatter, full Desktop suite, and platform/device acceptance remain separate gates. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Scoped Chat/provider analyzer style cleanup

- Reviewed the developer-reported seven-path analyzer output (17 infos, zero warnings/errors) and applied narrow style-only cleanups for null-aware collection syntax, braces and interpolation in the three affected production files.
- Post-edit analyzer and formatter verification remain pending. The focused eight-file regression result of 45/45 predates these style-only edits; no new test pass is claimed.

## 2026-11-17 — Follow-up Dart collection syntax correction

- Corrected analyzer findings introduced by the previous null-aware syntax cleanup: nullable map values now use nullable map spreads, and the optional sidecar label uses a null-check pattern.
- Post-change analyzer and focused test validation are pending; no clean analyzer/test result is claimed.

## 2026-11-17 — Final scoped analyzer lint correction

- Applied the remaining `use_null_aware_elements` cleanup in `provider_panel.dart` using a null-aware map element. Post-change analyzer and regression validation are pending.
## 2026-11-17 — GGUF conditional map-entry fix

- Fixed the invalid null-aware map-key syntax in `desktop/lib/screens/provider_panel.dart` by using a standard conditional map entry for optional `mmproj_path`.
- Commit: `0a2e8e34a4b78ee9e14941e37266eddf238d80af`. Local analyzer, tests, and formatting are still pending.

## 2026-11-17 — GGUF sidecar null-aware map cleanup

- Replaced the conditional map entry for `mmproj_path` with the null-aware value syntax (`'mmproj_path': ?projectorPath`) to address the `use_null_aware_elements` analyzer info.
- Commit: `9874cbc7ccb7fffc40676107441b6237a6dddf5`. Local analyzer, tests, and formatting are pending.


## 2026-11-18 — Add Local AI Providers mmproj picker focused validation

- Developer-reported local command from `desktop/`: `flutter test test/screens/provider_panel_dynamic_test.dart test/models/gguf_artifact_policy_test.dart`.
- Result: **10/10 tests passed** (`00:02 +10: All tests passed!`), covering the Provider-panel dynamic Widget tests and GGUF artifact-policy tests.
- The previously corrected unified scrollable provider-picker layout and projector-row scrolling regression are now validated by this focused suite.
- The 22-package newer-version notice is informational; no dependency upgrades were made. Full Desktop, analyzer/formatter, and macOS visual acceptance remain separate gates. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Fix managed Vision-projector selection for nested packages

- Add Local AI Providers now pairs managed projectors using their inventory `package_model_ids` metadata before considering adjacent-file fallback. A projector in a nested package directory can therefore select its unique main GGUF model.
- Ambiguous package associations remain disabled; selected projectors are stored separately as `mmproj_path`, never as standalone Providers.
- Added a Widget regression with a nested projector path and package association metadata.
- Implementation: `dab34e6a93390996c2ad17d72b05456d43381be3`; test: `fe316be9e755b2f0fbfcbc915a69cf0c1b08b363`. Post-change local Flutter validation is pending.

## 2026-11-18 — Support nested GGUF Vision projectors throughout selection and inference

- Fixed the mismatch where the managed picker accepted a package-associated nested projector but Desktop Provider creation still required an adjacent file. Desktop now resolves the unique regular projector recursively within the main model package.
- Backend GGUF Vision inference now applies the same package-scoped recursive discovery, rejecting symlinks, outside-root resolutions, missing/ambiguous files and invalid sizes.
- Added focused Desktop Provider-creation and Backend inference regressions for nested projectors. Local validation is pending.
- Implementation/test commits: `342b6b47a0e27452db4d27d4f8e4685efa0503f7`, `44426e80af698abf4ed5d6440d732b7d0d2feb5a`, `06323d3ac95a94edcfff3a93e2d226ad27664f85`, `a394db0174ac3640f502e99470d5dc0af8b84ab2`, `1faa1a6d1b1509d23e0bb731f86a765057516857`, `c4d0443e2859ca87c9ecb9b5225097f53a4446f4`. See Validation Log for exact failure evidence and pending gates.
- Follow-up hardening: symlinked projector files are excluded by Backend discovery; added nested-projector Provider enrichment coverage and an explicit Widget assertion that the associated nested projector row is enabled. Commits: `b100944250bb270f1441ed4fd96a2ffb0f0e7dad`, `2ed5fc741783b97a661fa363d228386300439490`, `dcb320c7c8e5831291ff034f292724e4ebbc190b`.
- Final review also preserves the inventory-selected projector path spelling while validating its resolved in-package target, and adds Desktop regressions for nested-projector Provider creation and list-time Vision capability enrichment. Latest related commits: `b7b496406841cb297be0b540681db1e214f48ed1`, `9b7a164f72cc11e754dc275fca3ac1f50afd3f85`, `4fa1e1518d52b9328e911b031beb7b303424064`.
- Final protocol wording sync: loose-projector fallback is documented as the same strict recursive package-scoped lookup (`b134e9b5801efe37e554648f961211c4d99ab7e6`).
- Desktop regression test trailing-whitespace cleanup: `a69263bf3b98c3ae32aa11b48d89710fda6fcccf`.


## 2026-11-18 — Chat Text/Vision role-independence focused Flutter validation

- Developer-reported local five-target Flutter regression command passed **105/105 tests** on pulled revision prefix `d74bf0bc3` (fast-forward from `761c74a3a`).
- Command: `flutter test test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart test/services/provider_definition_service_test.dart test/models/gguf_artifact_policy_test.dart test/native_inference_service_test.dart`.
- Dependency resolution succeeded; 22 newer package versions were noted as incompatible with current constraints and were not upgraded. Full Desktop suite, analyzer/formatter, visual QA and real local inference remain separate validation gates.
- Evidence and scope are documented in `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Specialty tab navigation in model pickers

- Replaced vertically stacked specialty sections with a horizontal, scrollable TabBar in Chat `+ Add Model` and Settings → Providers → Add Local AI Providers.
- Selecting a tab displays only models matching that specialty. Search remains available, and manual GGUF selection is retained.
- Added widget regression coverage for tab switching and specialty isolation. Local Flutter validation and formatting/analyzer checks remain pending.


## 2026-11-18 — Repair malformed GGUF family matcher

- Developer macOS build exposed a syntax error in `ProviderDefinitionService.isProjectorForModelFamily`: a replacement had truncated a RegExp expression and merged the following method documentation into the string literal.
- Replaced the damaged method with a complete fail-closed filename-family matcher and added direct regression coverage: `dolphin3-ollama.gguf` must not pair with `mmproj-Qwen3.8-27B-F16.gguf`; matching Qwen3.8 names must pair.
- Repair commit: `a6e5ddcfe0d292ad16023cbab707bd04237f437f`; regression test commit: `8d57cecc1459a88e5dbe687f87840e871c4fe3cf`.
- **Local verification remains pending.** Please pull `main`, run focused Flutter tests and `flutter run -d macos`; no build/test PASS is claimed from this environment.


## 2026-11-18 — Provider specialty TabBar focused validation

- Developer-reported focused Provider-panel Widget test passed **9/9** on pulled revision `9b6cfdb4d`.
- The targeted Dart formatter check passed after formatting the test file; the final run reported **0 changed**.
- Scoped Flutter analyzer for `provider_panel.dart` and `provider_panel_dynamic_test.dart` passed with **no issues found**.
- This closes the focused Provider specialty Widget, formatter and scoped analyzer gates only. Full Desktop, visual QA and real local inference acceptance remain separate.
- Exact commands and evidence provenance: `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Replace specialty TabBars with a themed sidebar picker

- Replaced horizontal specialty tabs in Chat model selection and Add Local AI Providers with a shared vertical capability sidebar.
- The sidebar uses the MYAGENT dark design-system tokens, semantic specialty accents, selected-state styling and live model counts. Model results and search occupy a separate pane.
- Expanded both picker dialogs to a responsive desktop width of up to 1040 logical pixels. Preserved Chat task-role assignment, local GGUF pairing and manual GGUF selection.
- Added/updated Widget regressions for sidebar navigation, specialty isolation, no TabBar, and dialog width. Chat search now keeps an explicit empty state when the active specialty has no matching model. Local Flutter validation, formatting, analyzer and macOS visual QA are pending; no PASS is claimed.


## 2026-11-18 — Correct Chat model picker Vision test specialty navigation

- Fixed the Widget regression to switch from Text to Image understanding before locating the Vision-specific Provider row. The test now explicitly verifies the same multi-capability Provider in its Text and Vision specialty pages.
- Test-only commit: `f66bd44356096109fb314c34020afba7979c10df`. Local revalidation pending; no Production behavior changed.


## 2026-11-18 — Restore Chat picker scroll finder in Widget test

- Restored the local `pickerList` finder used by the later speech-specialty scrolling assertions after the Vision navigation test refactor. Test-only correction; Production code unchanged.
- Commit: `24ee8e83ac29cef7bd064b4782ec92ae088dad7b`. Local format/test/analyzer rerun pending.


## 2026-11-18 — Make selected Chat model role Widget assertion semantic

- Replaced an ambiguous text-count assertion with direct inspection of the keyed `ChatModelChip`'s specialty and task-role fields. The duplicate rendered label was intentional within one chip. Test-only commit: `517076149cde6d86277557e06ccc3b9909014d1e`; local revalidation pending.


## 2026-11-18 — Align Chat picker Speech regression with specialty navigation

- Updated the Chat model picker Widget test to switch explicitly between the Speech-to-text (`stt`) and Text-to-speech (`tts`) specialty pages. Removed scrolling assumptions that treated separately mounted specialties as one stacked list. Test-only commit: `8946628c860642168548b69ac9fc950ae9ec93d0`; local revalidation pending.


## 2026-11-18 — Unified Chat model picker focused validation

- Developer-reported local Flutter regression suite passed **21/21 tests** across Chat model routing, image-generation controls, Agent Home Provider selection and unified image-chat controls on revision `e6fe8495362110cadf723f3c1a83765131813291`.
- Scoped analyzer over six production/test paths reported **No issues found**. The targeted test file was formatted; the formatter reported one file changed. A separate formatter check-only pass, full Desktop suite, macOS visual QA and real local inference acceptance are not claimed.
- Exact commands, output and evidence provenance: `docs/history/VALIDATION_LOG.md` (validation-record commit `2162fcc4ab9d909149f4dc0777519882a39f484e`).


## 2026-11-18 — Sent Chat image displayed outside message bubble

- User-attached images in the active Chat timeline now render directly without the surrounding glass/message card; optional user-authored prompt text remains in a separate bubble.
- Image sends now require an explicit non-empty user prompt. Removed the automatically injected image-analysis sentence. Composer pending-preview styling is unchanged.
- Added ConversationTimeline Widget regressions. Local formatter, focused Flutter test, scoped analyzer and macOS visual validation are pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Make selected Chat chip semantics test matcher tolerant of merged labels

- Updated the Widget test to match the intended accessible chip label with a regular expression, accommodating Flutter's composed/merged semantics label while preserving the direct keyed-chip role assertions.
- Test-only commit: `46f5fd3b224c78baa6531a6869e323e8b6ef36e3`. Local formatter, focused test and scoped analyzer rerun pending; no production behavior changed.


## 2026-11-18 — Preserve accessible labels on selected Chat model chips

- Made each selected Chat model chip an explicit semantics container with explicit child nodes. The chip's accessible label and selected state now have their own semantics node, while the nested remove button retains a separate accessible action.
- Corrected the Widget test back to an exact accessible-label assertion. Production commit: `ff1b98ec0f6f6e769a69c287be10c0c08cf29027`. Local validation pending.


## 2026-11-18 — Stabilize Chat chip semantics regression and clear scoped lint

- Changed the selected Chat chip accessibility regression to assert the exact label and explicit semantics-container configuration directly on the keyed widget, avoiding a test finder that repeatedly returned no node.
- Replaced string concatenation with interpolation in the local model label helper to address the informational scoped analyzer lint without changing output.
- Local formatter, focused Widget test and scoped analyzer revalidation pending.


## 2026-11-18 — Correct Chat chip semantics test property access

- Updated the regression to read the accessible label through `Semantics.properties.label`, matching Flutter's widget API. Local focused test and analyzer revalidation pending.


## 2026-11-19 — Align selected Chat model chip remove overlay

- Shifted the hover-only remove control 8 logical pixels outward so its hit bounds align with the selected chip's upper-right corner. This addresses the developer-reported geometry assertion without changing model selection behavior.
- Production commit: `35c6948af8df237a913ed7134a628c1183bfbfc2`. Local focused test, formatter and analyzer revalidation remain pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Scope selected Chat chip identifier assertions

- Corrected the Widget regression to check for raw repository identifiers and projector filenames only within the selected-model rail. Provider picker rows may legitimately retain their configured display name elsewhere in the screen.
- Test-only commit: `abd540ee471901d43f76ea984a699d376d09b296`. Local validation remains pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Remove unnecessary semantics handle from Chat model picker test

- Removed `tester.ensureSemantics()` and its teardown callback from the focused Agent Home Provider-selector Widget test. The regression inspects the `Semantics` widget configuration directly and does not require a generated semantics tree; this prevents the test from leaking an active `SemanticsHandle` at teardown.
- Test-only commit: `4ed920d5a797f484e22acdf6dd03907cc0a9cec1`. Local formatter, focused test and scoped analyzer revalidation pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Repair duplicated NativeInferenceService source tail

- Removed two duplicated orphan code tails after the complete `NativeInferenceService` class. The repeated malformed UUID validation fragment caused Dart parsing to fail and generated cascading static-member errors.
- The existing model-storage MethodChannel and scoped-access methods remain in the class. Source correction commit: `57667c486aebf93d509174a760f985b3120c0797`.
- Developer-local Flutter revalidation and macOS external-volume import are pending; no validation PASS is claimed.


## 2026-11-19 — Managed model storage sandbox bridge focused tests pass

- Corrected the focused test harness to initialize Flutter's test binding before accessing the MethodChannel binary messenger. Test-only commit: `0e9df9b41f65d01bd0b60fffead05889e449950a`.
- Developer-reported local command `flutter test test/native_inference_service_test.dart test/macos_permission_manifest_test.dart` passed **78/78 tests**. This is focused test evidence only; analyzer, formatter, macOS build and actual external-volume import remain pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Unified local model inventory and automatic Local Provider registration

- Added idempotent Backend reconciliation from managed model inventories into metadata-only Local Provider definitions. Provider identity is derived from canonical model paths; detected architecture specialties and runtime-unverified state are stored with each managed definition.
- Imported packages and manually copied model folders now register automatically when the local package inventory refreshes. Managed GGUF artifacts and MLX image packages/folders also reconcile through their existing inventory endpoints.
- Unified Downloaded Models cards across GGUF, generic packages, copied folders and MLX image models. Image generation is displayed as card specialty with its existing explicit Prepare action, not as a separate inventory section.
- Local Providers displays managed model specialties and withholds generic enable/edit controls until a task-specific runtime adapter is verified. Model files are not modified during discovery/registration.
- Source commits: 5e1dd720e9e8c889227912e8331ace4f07be6854, 1be5ea377f10df0b1431acf6319697a431e9e574, 9187a8ef45c7b026e2a7b457f87fb81e67a9ec23, 28dfb5c8227d3f7bb8d32817c827af5ff60f81de, b46e5c917821e0e8f05e10f8864f31818ce5fa03, d8fb33e83111dcd95cf65b3d52f1f2b2a6dc1320, e1c09484eb45a4a66d20368a243bb6052ed6f508, 0d96ba0922d1417f61c460dcaa9771a393b4c763, fc660c720d957e40b4a3ada498b39e7cd94a041a, b7c26a69748e3687b9e4433c28ecd4ce110e01f4, b8c6ddcd137fa69f3b4033f68b20ad856702c699, bf9d32ef3cb060cf1c2b6a98f814b91e0f82a4c8, 7b1756da9a410870eabfd2a4606dcd049bc481fa, 276a51cb2d387d80523b3a724e9dc37ba43f79fa, b90d4c676dbccfecc979bc5a413914425b3dd4df, 95d7236e6f9f0a05fe88b43049e32a8dc04053a4.
- Validation: source-only; local Backend/Flutter tests, compile/Ruff, formatter/analyzer, macOS visual QA and real FLUX runtime acceptance are pending. No PASS is claimed.


- Follow-up hardening: the unified inventory refresh now refreshes the MLX image source as well; Local Providers metadata-only entries are protected by Backend API guards against generic enable/edit attempts. Follow-up commits: 34bb05f7b0eeb7afe85094d9315a753d794b8352, 7db5f577fc55bb6d4e7fdc94bac99292af60bba8, 56095555ac0fecac552f0edce8b3948be5acc054, 418a036621efaf3704e244a74ba9d2229d60f6a1. Local validation remains pending.


- Added Desktop Widget regression coverage that a managed FLUX Local Provider displays its detected specialty/runtime-unverified state and does not expose generic Edit/Enable actions. Test source commit: a127b2cd273133aff8675a506d46b80717846c4a. Local execution remains pending.


- Generic local package inventory now labels package artifacts explicitly for the Local Provider metadata contract. Source commit: 0e35641663f6b544e09a9ce4f5ff410b9f9de6a8. Local validation remains pending.


## 2026-11-19 — Unified local model inventory validation update

- Developer-reported Backend focused suite passed **86/86 tests** across local model Provider reconciliation, package inventory, local image folders, image-generation API, native inference API and Provider-definition API.
- Developer-reported `compileall` completed without errors. Ruff initially reported import-order/formatting findings; after sequential source-only corrections, the developer pulled commit `6b31f0f1a2a996b10bc1dd32d1f77f4cd82a25c3` and confirmed the complete scoped Ruff command returned **All checks passed!**.
- Developer-reported focused Flutter Provider-panel Widget test passed **10/10 tests**. Scoped Flutter analyze reported **0 errors, 2 warnings and 4 informational lints**.
- The Dart formatter check-only command reported three files as needing formatting; because it was run with `--output=none`, it did not rewrite those files. Formatter compliance is therefore **not PASS**.
- Backend focused tests, compileall, scoped Ruff and focused Provider-panel Widget tests are validated. Flutter formatter cleanup, analyzer warnings/infos, broader Desktop tests, macOS visual QA and real FLUX runtime acceptance remain outstanding. Evidence is developer-reported terminal output.


## 2026-11-19 — Desktop formatter compliance and analyzer follow-up

- Developer formatted the three unified-inventory Desktop files; the subsequent formatter check-only run reported **3 files, 0 changed**.
- Scoped analyzer completed with 0 errors, 2 warnings and 15 infos. Two unused image-generation state fields and 15 style/maintainability infos remain; details are in `docs/history/VALIDATION_LOG.md`.
- Formatter result applies to the developer's local working tree; local formatting changes have not yet been reconciled to `main`. Post-format focused Widget test rerun is pending.


## 2026-11-19 — Post-format Provider-panel regression PASS

- Focused `provider_panel_dynamic_test.dart` rerun after formatting passed **10/10 tests**. The formatter check-only pass had already confirmed 3 files, 0 changes.
- The developer's targeted Git status/diff output showed no pending changes in the three formatted Desktop source/test files. Numerous unrelated generated Backend data/request files, a modified Xcode scheme and untracked data directories remain local and were deliberately left untouched.
- Analyzer still reports 2 warnings and 15 infos; full Desktop suite, macOS visual QA and real FLUX runtime acceptance remain pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-20 — Correct local Provider registration flow

- Removed automatic ProviderRegistry writes from GGUF, generic package/folder and MLX image inventory discovery. Backend now annotates task specialties only; it does not generate Provider IDs or register Providers during discovery.
- Provider-definition listing hides legacy auto-discovered managed-model metadata, while existing API guards continue to reject generic enable/edit of those legacy records.
- Providers → Add Local AI Providers now merges package/direct-folder and downloaded MLX image inventories with existing GGUF/Ollama candidates. Known capabilities determine specialty; unknown models appear in an explicit Unclassified group. Unsupported runtime candidates are visible but not addable as executable Providers.
- Added backend and Flutter regression source for no automatic registration and inventory-only specialty presentation. Local validation is pending; no PASS is claimed. See ADR-091 and VALIDATION_LOG.md.

- Source commits on main: b48133981cd01b629f8d12b417b3428a640ef752, 036925185393422d19daa598999c3b8b8171e319, b77647a5b4804dfd3e30b1e90ff24ef1e14b6c82, 3c26ec2106dbf089337834302374b302fd73539d, 6223eaf70c3e43f419d33f4a8b65ab8c66ac3da0, aa25f6149fe04f27bc2e46e61457133858cd8de7, 2131e99ff4a38540c4eac3f9fe65b3c6e89419ef, 04eeb5aeaffd66191b52f33cfff9ce115127bae2, a612c1ac016e08547edb9955a98c81577136dad3, 0480aa7fd52fce6b1a25df680dbcfae2f32fbf7c, 8056bb44bb875a98c9c9ae4f9a1cc2b4920e30d6, 7d720d72f12948b1c0f9feef3e7eda7fec1b5065, 671caa01ae91ec0488753f7d6bb9ac75a3191c00, 2daff326782f151f69c525a490ddc6a38eaad61c, 969288240f568a919699b2b203952608f39c65dc, 62ca13d899487fe93a2c63a6a2dc543d5b89448e, a7a9ff64cead8906c8f85e3aedbd4cd4feedaa11, aef54e9e4b500ee602538a21bf33b1b7df16393c, 9873aca72dddf217d3793ebe92fbca34dd8c6641, 87a9b17803f896372e53b35c5268a4370703940a.

- Follow-up source/test commits: a7a9ff64cead8906c8f85e3aedbd4cd4feedaa11, aef54e9e4b500ee602538a21bf33b1b7df16393c, 9873aca72dddf217d3793ebe92fbca34dd8c6641, 87a9b17803f896372e53b35c5268a4370703940a, b61a863239ff62f22665833fd8407d722416806d. ADR/contract/context sync commits: f75be7ceb44b0f62f973beff0a2be1fca7b67686, d895f6b6af09df02f5c908e946746722ac7f96a2, bc6d99a18cdd92ee2a87f88285dc9e1c4f28c0c3, a45f2b1f900fb459f8411c6373e81116b278a706, 89c16a3eee5d22cec5c8de5107d2832b37991491, ba58ee527bb33e3ba215fbc4941f2ffb3056455a, 800101066efde1ac9572e303c487ec921c8caf27, f358f807c709f80bc7b6d93104ddcb1e8062dd70, d2d5bf97eb527387109ebd0fd0d25cfc1657d155.

- Final Desktop specialty-scope and imported-package regression commits: 91859a50fc0ae0bb2deb4b18b38a3bd27d68c3bf, 69ab26cdef7ecabf707cf4966740bf587105df91, b61a863239ff62f22665833fd8407d722416806d. Documentation commit follow-ups: e2556085cee9c56a5577a350cafc78398bf051d0, eb152028b92022c9a4a827a243cb48a7360d7355.
