## 2026-11-20 — Developer-local Backend validation PASS

- Focused MLX-Gen image Provider Backend validation passed locally: 15/15 unit tests, compileall, and Ruff. Evidence is in `docs/history/VALIDATION_LOG.md`.
- Desktop Flutter tests, Dart format check and Flutter analyze remain pending; real MLX-Gen runtime acceptance remains separate.

---

## 2026-11-20 — Active Image Provider UI polish (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Add Image Provider omits already-registered models; toggling a selected Provider refreshes its runtime-verification details.
- Source commits are recorded in `docs/history/CHANGELOG.md`; focused local validation remains pending.

---

## 2026-11-20 — Final Image Provider inventory binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Chat exposes an image Provider as executable only when persisted enabled state, current runtime/model fingerprints and VERIFIED capability-registry evidence match exactly.
- Active Providers displays runtime revalidation state; disabled providers remain inspectable and removable.
- Desktop list/add/enable/remove, Active Providers Widget and Chat Image specialty regression tests have been added. Local validation remains pending.

---

## 2026-11-20 — Image Provider execution-time enforcement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Image Generate/Edit re-check typed Provider enabled state and exact runtime/model fingerprints at execution time. Disabled verified Providers are blocked; the initial declared capability-verification generation remains a narrow exception. Stale fingerprints fail closed.
- Desktop Active Providers displays runtime verification state; typed Provider service and Chat specialty tests have been added.
- Focused local validation commands are in `docs/history/VALIDATION_LOG.md`; no local PASS is claimed.

---

## 2026-11-20 — Typed MLX-Gen Image Generation Provider lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a separate typed MLX-Gen Provider registry and authenticated lifecycle API; no generic ProviderFactory/HTTP/Ollama route is used.
- Active Providers can add, enable, disable and remove exact pinned image models. New records start disabled; enabling requires VERIFIED capability evidence bound to exact runtime/model fingerprints. Remove affects only Provider metadata, never model files.
- Chat Add Model exposes Image Generation Provider status as an independent role alongside Text and Vision. Chat chip removal is conversation-local and does not disable the Provider. Existing MLX-Gen Generate/Edit and ChatAssetManager asset lifecycle remain in place.
- ADR-090 and the Backend/Desktop/multimodal contracts were updated. Source commits are recorded in `docs/history/CHANGELOG.md`.
- Local Backend/Flutter tests, formatter and analyzer are pending; run the exact commands in `docs/history/VALIDATION_LOG.md`. No validation PASS or real-device runtime acceptance is claimed.

---

## 2026-11-20 — FLUX.2 Klein Diffusers folder discovery correction (FOCUSED BACKEND VALIDATION PASS; RUNTIME PENDING)

- Backend discovery recognizes the FLUX.2 Klein Diffusers structure (`model_index.json` + `transformer/config.json`) and retains the existing root-`config.json` layout. The premature root-config precondition was corrected in source commit `720b07e656ab848091826c7c7c6b7bc61b3a2116`.
- Developer-local focused Backend suite: **24/24 PASS**; targeted compileall: **PASS**; targeted Ruff: **PASS**. See `docs/history/VALIDATION_LOG.md`.
- Discovery is inventory-only: candidate remains `runtime_verified=false` and `generation_enabled=false` until the pinned MLX-Gen capability probe succeeds. Actual running-Backend inventory, activation, generation/editing and asset lifecycle remain unverified. No Provider auto-registration or model-file mutation is introduced.

---

## 2026-11-20 — Focused Provider specialty inventory Desktop validation

- Developer reran the corrected Widget test after pulling `061bf5df56f9f1f93c63dc392cb95d8f3a545e95`: `provider_panel_dynamic_test.dart` **11/11 PASS**.
- Three touched Dart files were formatted and the no-change formatter check passed (`Formatted 3 files (0 changed)`). Scoped Flutter analyzer completed with two info-level curly-brace style findings in `provider_panel.dart`; no errors/warnings. See `docs/history/VALIDATION_LOG.md`.
- Validation documentation commits: log `f95986038c1661122b6840c17a2f7c6b4a48cc31`; changelog `fe3308b5e790aa84c1be3599df0567025ae81fc8`.

---

## 2026-11-20 — Local Provider specialty Widget viewport follow-up

- Developer rerun showed the test reached the Unclassified specialty after scrolling down, then failed when selecting Image because the specialty ListView remained at the bottom. Updated the test to scroll back to the top before selecting Image and its inventory item (commit `81b29ca56b85b6a8ea05fadbde1310840a3b9072`). Rerun pending.
- Backend focused validation remains 86/86 PASS, compileall and Ruff PASS; scoped Flutter analyzer PASS. Focused Widget suite is still pending a successful rerun. Formatter check reported three files requiring formatting; it did not modify files because `--output=none` was used. Developer's git status/diff showed no changes in those three paths.
- See `docs/history/VALIDATION_LOG.md` for evidence and status.

---

## 2026-11-20 — Local Provider specialty Widget test correction (SOURCE COMMITTED; VALIDATION PENDING)

- Backend correction validated locally: 86/86 focused tests passed, targeted compileall emitted no errors, and targeted Ruff returned `All checks passed!`. Scoped Desktop analyzer returned `No issues found!`.
- The focused Provider Widget test then failed because the unclassified specialty was below the visible viewport in a lazily built ListView. The test now scrolls the specialty list before selecting that item (commit `72477562ecb9232bb399a1edbf85f03f115d4111`). Rerun is pending.
- Developer's `dart format` command formatted three files locally; preserve those local modifications when pulling subsequent commits. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Local package specialty annotation correction (SOURCE COMMITTED; VALIDATION PENDING)

- Imported package inventory rows are now annotated using their `package_id` identity, while copied folders continue using `model_id`. This restores `detected_capabilities` for package entries without creating Providers or enabling inference.
- Developer validation on the preceding source reported 85/86 focused Backend tests passing, one missing-`detected_capabilities` error, successful targeted `compileall`, and one Ruff `I001` finding. Both source issues were corrected in commit `9110ea80424ae6c750c056a355b69dd343086838`; local rerun is pending.
- See `docs/history/VALIDATION_LOG.md`. Runtime activation and real model inference remain independently unverified.

---

## 2026-11-19 — Unified local-model validation follow-up (corrections committed; rerun pending)

- Developer-reported initial focused Backend suite: 85/86 tests passed; the one failure was a lexical /var vs canonical /private/var path comparison. Regression now compares resolved paths.
- New reconciliation module import separation corrected; obsolete standalone image-model section removed from the unified Downloaded Models UI.
- Correction commits: 693b63766d3d3a7e8acebb2b728a5c06bf9d8fa7, 7cd655c0ae3b5ce08b85f444b59ba8c8482a29e6, a2319d07f9a8eb68f5ce8c7cfd087d45d39b5a53.
- Focused Flutter Widget suite passed 10/10 before the final cleanup. Ruff reported 26 findings; Dart formatter reported three files requiring formatting. Post-correction rerun is pending; runtime activation and real FLUX generation/editing remain unverified. See docs/history/VALIDATION_LOG.md.

## 2026-11-19 — Chat Add Model image-inventory refresh regression PASS

- Add Model now refreshes the downloaded local image-generation inventory before opening the picker, avoiding a stale image-model list.
- Developer-local focused Widget suite passed **12/12 tests** on `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`; the regression verifies that a refreshed FLUX-like folder model is visible under Image generation & editing.
- This is a focused UI/inventory handoff PASS only. Actual FLUX folder discovery by the running Backend, MLX-Gen capability activation, generation/editing and asset lifecycle remain unverified. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Focused Chat model/provider Flutter regression PASS

- Developer-local focused Flutter suite: **93/93 tests passed** across Agent Home Provider selection, ChatModelRouter, Vision Provider picker and NativeInferenceService on test commit `7e1791e6787eae9843f3aa75110c55ba76a46b29`.
- Scoped analyzer reported 27 info-level lints and no errors/warnings; formatter check reported six files needing formatting. These gates are not marked PASS. Full Desktop suite and actual MLX-Gen/FLUX runtime activation, generation/editing and asset lifecycle remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Local image-folder Backend validation PASS

- Developer-local focused Backend suite passed: **22/22 tests** (`test_local_image_folder`, `test_image_generation_mlx`, `test_image_generation_api`). Targeted `compileall` completed without reported errors and targeted Ruff returned **`All checks passed!`** after source commit `9db50ea6231425221a3e2855a4d968c2040e4d16`.
- Flutter validation and actual Apple Silicon MLX-Gen/FLUX activation, generation, editing and asset lifecycle acceptance remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Ruff I001 exact separator correction

- Latest developer-local run: **22/22 focused Backend tests passed** and targeted `compileall` emitted no errors; Ruff continued to report `I001`. Source inspection identified the remaining discrepancy precisely: two blank lines after the final import where Ruff expected one. Removed the extra blank line in commit `9db50ea6231425221a3e2855a4d968c2040e4d16`. Post-correction local rerun remains pending.

## 2026-11-19 — Final import-spacing adjustment

- Applied a final Ruff-oriented import-spacing normalization in `backend/agent/inference/local_image_folder.py` (`57d42641e8e36754305cb80b32ec339b0e68e3cc`). The isolated canonical-path symlink fixture is committed. Developer-local tests, compileall and Ruff rerun remain pending.

## 2026-11-19 — Canonical-path test fixture and Ruff correction follow-up

- Developer rerun after the prior import-spacing change: 21/22 focused Backend tests passed; the canonical-path alias regression errored with `FileExistsError` because its fixed symlink path collided under the shared temporary parent. Ruff continued to report `I001`; targeted `compileall` emitted no error output.
- Committed a unique `TemporaryDirectory`-scoped symlink fixture and another Ruff import-layout correction (`6039e02637be3baa965fa991dd6b806b64007960`, `c693a6c113862dca584ccfb40268e1817f03eb5b`). Local rerun remains pending; real MLX-Gen capability activation and FLUX generation/editing remain unverified.

## 2026-11-19 — Local image-folder validation follow-up

- Developer-reported focused Backend validation after the macOS canonical-path correction: **22/22 tests passed** across `test_local_image_folder`, `test_image_generation_mlx` and `test_image_generation_api`; targeted `compileall` completed without reported errors.
- Ruff reported one remaining `I001` import-order finding. The import-section spacing correction is committed; rerun of Ruff and focused tests after that correction remains pending. Real MLX-Gen capability activation and FLUX generation/editing remain unverified.

## 2026-11-19 — Manually managed MLX image-folder activation (SOURCE COMMITTED; VALIDATION PENDING)

- Chat → Add Model → Image generation & editing now includes eligible model folders copied directly into the managed model root. The existing Hugging Face package path remains supported.
- Backend uses a folder-derived identity, validates the local MLX model layout and requires explicit MLX-Gen text-to-image capability probing before activation. Generate/Edit revalidate the folder inventory. No absolute path is accepted from Desktop and no source model file is moved or rewritten.
- ADR-089 and contracts: `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`, `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.
- Implementation commits and required local validation commands are recorded in `docs/history/VALIDATION_LOG.md`. **Local validation and real FLUX runtime acceptance remain pending.**

## 2026-11-19 — Manually copied model-folder discovery (SOURCE COMMITTED; VALIDATION PENDING)

- Downloaded Models now has source support to discover direct child folders inside the configured managed model root and display them as **Folder detected · runtime not verified**. A refresh control re-queries the folder and GGUF inventories.
- Discovery is read-only and does not import, hash, modify, move, activate or enable generation. It excludes hidden folders, reserved `local-packages/`, completed Hugging Face package directories and symlinks; file counting is capped at 20,000.
- ADR-088 and the local model lifecycle contract define the boundary. Backend/API, Desktop and regression source commits: `11ffc6ee21d20eb1158695a4271aeeec20334b4d`, `76a5a8f239347f5a20ad4d641106a7f6e09b490e`, `f99fc8406e37608080001906e9387dfe45f9a9b7`, `cd8969bb7e3e1c269a6da0ee1506bb75ea9d376b`, `1802b6bd9f950056154885eff90cf99e12ac4ca5`, `1992138d45f76047ac79373f18ae71a001f392bc`, `572f9d7ac1ece9526f652d734d65757eae782fbb`.
- Local Backend/Flutter validation and manual FLUX visibility verification remain pending; this does not claim runtime support.

---

## 2026-11-19 — Local model ZIP diagnostics expanded (SOURCE COMMITTED; VALIDATION PENDING)

- Desktop no longer suppresses `unzip` output during generated model ZIP preflight. Failure feedback now includes stdout/stderr, exit code and archive byte size; diagnostic text is bounded to 4,000 trailing characters.
- Invalid archives are still rejected before upload. Real FLUX folder import remains pending.
- Source commit: `00eb51aa9d0bbe704fa06e21d277a601469ddc03`. Local formatter, analyzer, focused tests and macOS import validation have not yet been run for this change.

---

## 2026-11-19 — Local model ZIP diagnostic focused validation (PASS; actual FLUX import pending)

- Developer-local Backend package tests: **8 passed**; targeted Python `compileall` completed without errors.
- Developer-local Desktop focused native-inference and macOS permission tests: **78 passed**. Scoped analyzer reports **0 errors, 0 warnings, 2 info-level lints** in `native_inference_screen.dart`.
- The ZIP-corruption regression passes locally. Real external-volume FLUX folder import, managed-storage inventory and source-preservation verification, and runtime activation are still pending. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-19 — Local model ZIP integrity diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop validates the generated macOS model ZIP with `/usr/bin/unzip -tqq` before uploading. Local archive failures now stop before transfer and expose the unzip exit code/diagnostic.
- Backend differentiates non-ZIP input (`INVALID_MODEL_PACKAGE_ARCHIVE`) from archive corruption detected after ZIP recognition (`CORRUPT_MODEL_PACKAGE_ARCHIVE`). A regression test corrupts compressed payload bytes while preserving ZIP structure.
- Commits on `main`: Desktop `611613e6f9cba8464e6495f8768704b63d6370ee`; Backend `db652ff4dc2004b95abf5b51cd4398031b3d6710`; regression `111cbec174e93ee0ed87611cfde842bbb71e6b1e`. Local validation and real FLUX folder import are pending; no PASS is claimed.

---

## 2026-11-19 — Bound macOS sandbox access for local model import (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected the generic local-model staging boundary: Desktop now obtains a short-lived security-scoped grant from a native macOS folder panel for the exact configured managed model root before creating the temporary ZIP. The scope remains active through `ditto`, Backend upload and temporary archive cleanup, then is released; outstanding grants are released on app termination.
- App Sandbox remains enabled. Debug and Release declare user-selected read/write access; no Full Disk Access or persistent bookmark is introduced. Backend import validation and package/runtime contracts are unchanged.
- Implementation commits: `029b58e45f78aa83078c23d944e671bbd8847c0c`, `74986939dceefb2a2fcd7a427eba19946bcda345`, `ed36a4391599ba3d8f441be25391ddabdad551e7`, `8d7b0d6eb6443322e52cd9ccf7112ad7322ac8d3`, `551780692c35a4728bfe171a61030a681af09447`, `57dd5d172faf6ab241bf9a4a834fea97fe97dadf`; regression commits: `d76f69a3199140bfc15c230ebc269916a6e1af3c`, `789c68e8c5ab80219fcb37caa570d3daaffe1784`, `3b3527a851812889de8e92c2bbcb8445d79f2515`, `3c56b95d9429bcf39471a380b7ff563f14a6d280`, `6aa108d0bfb36952dd01e78e5f5add7ef61dff0a`, `1ff4079e63536a640bc78a16b5493157fd6f08a6`.
- Flutter/macOS build, focused tests, analyzer/formatter and actual external-volume import have not yet been run locally. No end-to-end import PASS is claimed. Details: ADR-087, Desktop local AI setup contract and local model lifecycle protocol.

## 2026-11-19 — Generic local model import focused validation (PARTIAL PASS)

- Developer-reported Backend: **7 focused tests passed** and targeted `compileall` succeeded.
- Developer-reported Desktop: **72 focused tests passed**; scoped analyzer has no errors or warnings (29 info-level lints).
- Formatter dry-run still flags three Dart files; Backend Ruff reports 24 findings. Neither check is marked PASS.
- Picker correction commit: `4f15ee09f7737eee9eec3550e88341654a0b9afa`; Backend canonical-path correction: `3cd73baee8fc93a42776594cd043b1ae8740d1f1`.
- macOS visual QA and real file/folder import remain pending. Imported generic packages remain runtime-unverified; no all-format inference support is implied. Details: `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-19 — Generic local model import (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- **Load model from this computer** moved to Downloaded Models and now accepts local files or complete model folders.
- Backend stores generic packages under `models/local-packages/` after bounded ZIP validation and per-file SHA-256 inventory; source files/folders are not moved or deleted.
- Generic packages remain runtime-unverified. Nested GGUF files become Chat candidates only after GGUF parser inspection; other formats require compatible runtime adapters.
- Backend importer/API tests added. Developer-local Python/Flutter validation, formatter/analyzer and macOS visual QA remain pending. See `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and ADR-086.

---
## 2026-11-19 — Increase spacing above selected Chat model chips

- Increased the selected-model rail top inset from 8 to 14 logical pixels (+6 px) so the chips sit slightly farther below the glass Composer frame. Other insets, chip styling, hover removal and Provider behavior are unchanged.
- Strengthened the focused Widget regression to require at least 14 px of separation.
- Production commit: `62d944f63847174df75b7c2a916c3370f5fe7acd`; test commit: `19beaa47473446671ed5108e535399be8e087976`.
- Local formatter, focused Widget test, scoped analyzer and macOS visual QA are pending; see `docs/history/VALIDATION_LOG.md`.

## Chat model chip hover regression compile correction — 2026-11-19

- Replaced unsupported WidgetTester mouse movement calls with a persistent mouse `TestGesture`; neutralized the hover close glyph using `MyAgentTokens.textSecondary`.
- Source: `7cdb6678ace52e1d42476bc74ceda104c45cba57`; test: `9b0846fdc08f1cd0ab383499366b287536407420`. Local validation pending.

## 2026-11-19 — Compact selected Chat model chips
- Increased chip corner radius to 12 logical pixels, matched the fill to `MyAgentTokens.glassFrame`, neutralized the border/task-role text, and removed chip shadows and specialty neon styling. The hover-only remove action remains unchanged.
- Source commit: `8e47220f2f0e8291d18e54f4780c67102ef9bf34`; regression test commit: `59d614d59787b8a5d9707cf6816f8a0015af8423`.
- Local formatter, focused Widget test, scoped analyzer and macOS visual QA are pending; no validation PASS is claimed.

## 2026-11-19 — Remove icons from selected Chat model chips
- Selected-model Composer chips now show the model name and task-role/specialty text without an icon. The hover-only upper-right remove overlay is preserved.
- Source commit: `1d3371e1b63b1c7b6e195e78d319b4b1cfe53433`; regression test commit: `1793e928eb3cca5e41e7b3edb2de2f5c6a9e2f51`.
- Local formatter, focused Flutter test, scoped analyzer and macOS visual QA are pending; no validation PASS is claimed.

## 2026-11-19 — Show Chat model-chip close action only on hover
- Source commit: `8b2e9b54459e0e38df4133f52c6ad834cd8d3cd6`; regression test commit: `650f200f077175dea94baf8a7280a4be8454f76c`.

- Removed the inline close icon from the selected-model chip layout. The remove control now appears as a compact elevated close button over the chip's upper-right corner only while the pointer hovers over that chip; it disappears on pointer exit.
- Converted `ChatModelChip` to a stateful hover-aware widget. The chip label, specialty styling, explicit semantics container, enabled-state behavior and remove callback are preserved. The overlay retains the existing remove tooltip and stable key.
- Added Widget regression coverage for hidden-by-default, hover reveal, upper-right overlay placement and hover-before-remove interaction.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.

## 2026-11-19 — Place selected Chat model chips below the glass Composer frame

- Moved the selected-model rail to a sibling immediately below the glass Composer frame. Chips remain wrapped, specialty-coloured, accessible and removable.
- Prompt input, operational controls, attachment/source previews, Provider assignment and exact task-role dispatch remain unchanged.
- Widget regression updated to assert the rail is outside and below the glass frame.
- Local formatter, focused Flutter test, scoped analyzer and macOS visual QA are pending. No PASS is claimed; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Remove task-selection guidance beneath the Chat prompt

- Removed the redundant sentence `Select one model per task type to keep routing unambiguous.` from the Chat Composer, including its conditional empty-selection presentation. The black prompt inset, selected-model chips, Add Model action, explicit task-role assignment and routing behavior are unchanged.
- Updated the focused Agent Home Provider-selector Widget regression to require that the sentence is absent.
- Source commit: `3be3bdbfb6a770934bc2e801324c56e7ad54075c`; test commit: `b1c6ffaca66da7c1f23acf8bd6cbe5aaa553d363`.
- Local formatter, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat model chip accessibility test harness correction (LOCAL REVALIDATION PENDING)

- The developer's rerun after commit `881924494` passed the prior ambiguous-text assertion but failed to find the chip's explicit accessibility label. The production `ChatModelChip` already provides a `Semantics(label: ...)`; the focused Widget test simply had not enabled semantics collection.
- Added `tester.ensureSemantics()` and teardown disposal to the test, preserving the exact accessible-label regression. Test-only commit: `a5cabfba572d2b56d35e7a00c965a78b8a6e4af0`. Local formatter, focused test and analyzer rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Vision selected-model chip assertion follow-up (LOCAL REVALIDATION PENDING)

- Developer-reported `flutter test test/screens/agent_home_provider_selector_test.dart` failed at line 391 because the global `Image understanding` finder matched three Text widgets. Repository review identified an ambiguous presentation-text assertion, not a production routing failure.
- Updated the test to inspect the keyed `chat-model-chip-local-vision` `ChatModelChip` fields (`specialty.id` and `taskRoleSummary`) while retaining the accessibility-label assertion. Production UI, Provider identity and dispatch are unchanged.
- Test-only commit: `54eb52a183d9a93c4826fad81326af583ae65b3d`. Local formatter, focused test and scoped analyzer rerun remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Desktop Chat model-label source repair (LOCAL VALIDATION PENDING)

- Developer-reported Flutter compiler output identified duplicated UI class declarations and malformed regular expressions in `desktop/lib/main.dart`. The source was restored from the last known-good parent snapshot and the model-label normalization was reapplied in one existing helper.
- Current source commit: `6fffa661d51dec41aee6bf9d68c09b8995ec633a`. Repository-side structural checks confirm one declaration for each duplicated widget class; local format, test, analyze and visual QA are still pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Selected Chat model chips use concise model names (LOCAL VALIDATION PENDING)

- Composer model chips now present only a friendly model name and its assigned specialty. GGUF labels prefer the configured main-model filename and omit repository namespace, artifact extension, quantization/instruction tags and projector metadata; accessibility labels use the same concise wording.
- Added regression coverage for the supplied long Gemma GGUF display-name pattern and the two-line `Gemma 3 4B` / `Image understanding` presentation. Provider IDs, task-role selection and dispatch are unchanged.
- Source commits: `9ef8e06e39104cd6345408643183b54e53fe3a63`, `fa4b7d18ca71ae870d77fac8f9e225bc82f7b518`, `6363010405825c14b4e9d92f144001c0bedf9079`, `4858d2d780e1143f1da731e8fcb56094898de551`; regression commit: `77b7f12273b3c6a013a6b572f91e9c35492b3356`. Local formatter, focused test, analyzer and macOS visual QA remain pending.

## 2026-11-18 — Chat Composer glass-frame guidance removal (LOCAL VALIDATION PENDING)

- Removed the sentence “Text, image understanding and image creation use their assigned models.” from the glass Composer frame. Selected model chips, role labels and routing behavior are unchanged; the no-selection guidance remains available when no model is assigned.
- Updated the focused Provider-selector Widget regression to assert the sentence is absent. Local Flutter validation, formatter/analyzer and macOS visual QA remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat specialty picker scroll target correction (LOCAL REVALIDATION PENDING)

- Developer-reported rerun exposed that the active Provider-results `ListView` lacked the `chat-model-picker-list` key used by the Widget test to scroll to Vision candidates. Added the stable key to the Provider specialty list; no runtime selection/routing behavior changed.
- Source commit: `8b254b28ad372e622e870238b5349b846c5143c3`. Focused local rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat specialty multi-capability test follow-up (LOCAL REVALIDATION PENDING)

- Latest developer test run exposed a stale assertion expecting a multi-capability Provider to appear twice in one specialty page. The redesigned picker mounts only the active specialty; test now navigates Text → Coding → Text and asserts the Provider in each page.
- Test-only commit: `7c43932a7e50781dce7b1f8f6f7ad2e45860ae85`. No Production behavior changed. Rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Add Model image-selection Widget test follow-up (LOCAL REVALIDATION PENDING)

- Developer-reported Flutter test run found two test-only issues: an ambiguous specialty-label finder and an unbounded `pumpAndSettle()` timeout.
- Corrected the finder to target the sidebar subtree and replaced unbounded settle calls with bounded pumps. No production behavior changed.
- Test commits: `11c4d42c3bc6e14db917d7c36ffb6ff86d52701b`, `ee64cf639b52eca6135b28566cb84f65318f77df`. Local rerun remains pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat image-generation model selection moved into Add Model (LOCAL VALIDATION PENDING)

- Chat → Add Model → Image generation & editing now lists downloaded local image-generation models and selects the exact model revision for the active conversation.
- Removed the image-model dropdown and No image model hint from the Composer. Generate/Edit remains gated on explicit selection; Image understanding remains a separate Vision Provider assignment.
- Added focused Widget regression coverage. Source/test commit SHAs, commands and pending local validation: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat Composer operational controls placement (LOCAL VALIDATION PENDING)

- Moved the full operational control row into the black prompt inset beneath the input: attachment, web search, Computer Use, Add Model, image controls, Voice and Send/Cancel.
- Selected-model chips and supporting previews/guidance remain outside the inset. Existing callbacks and routing are preserved.
- Added a compact-width Widget regression. Local Flutter validation, formatting, analyzer and macOS visual QA remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — GGUF Chat exit-code-1 root cause and source correction (LOCAL VALIDATION PENDING)

- Developer's exact bundled llama.cpp build rejected Backend's `--no-conversation` argument. The same Gemma GGUF generated successfully with `--single-turn` and closed stdin (`LLAMA_EXIT=0`).
- Backend text inference now passes `--single-turn`; regression test asserts the supported flag and rejects the obsolete one. Backend local tests and Chat end-to-end verification remain pending.
- Details and exact evidence: `docs/protocols/LOCAL_GGUF_INFERENCE.md`, `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Specialty sidebar validation follow-up (LOCAL REVALIDATION PENDING)

- Developer's first local run on `72ea61451` found Provider candidate ListTile ink-effect framework assertions and a Widget test finder that matched both the sidebar specialty label and the active results heading.
- Follow-up main commits add a local Material surface to candidate rows, scope the test finder to the sidebar, and simplify the sidebar separator callback: `0ba48d633a41e10ec0790dce5006a3746b56865c`, `959d6373ee88a81d05ed20947e7743da678ab038`, `2519e7c9d4977ea5ba9133d05e8cee7c1582ad51`.
- The first formatter dry-run after formatting reported 0 changed. The first scoped analyzer run reported three infos; two Provider-panel curly-brace findings require fresh verification.
- **Post-fix focused tests, analyzer and macOS visual QA are pending.** Exact evidence and next commands: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Specialty picker redesign (LOCAL VALIDATION PENDING)

- User requested replacing the visually unsatisfactory horizontal specialty TabBars with a professional vertical sidebar and widening both picker dialogs.
- Chat → Add Model and Settings → Providers → Add Local AI Providers now share a themed 224 px specialty sidebar with semantic specialty icons/colors, selected-state styling and live candidate counts. The model-results pane and search are separate from the navigation rail.
- Both dialogs are responsive and target up to 1040 logical pixels on desktop. Existing Chat role assignment, capability filtering, GGUF projector pairing and manual GGUF file selection remain in place.
- Source and Widget test commits, plus validation instructions: `docs/history/VALIDATION_LOG.md`.
- **Local validation is pending.** The previous TabBar test PASS applies only to the earlier UI and does not validate this redesign.

## 2026-11-18 — Provider specialty TabBar focused validation PASS

- Developer pulled `main` from `d903b3d68` to revision `9b6cfdb4d`.
- `flutter test test/screens/provider_panel_dynamic_test.dart`: **9/9 passed**.
- Dart formatting completed and the final `--output=none --set-exit-if-changed` check reported **0 changed**.
- `flutter analyze lib/screens/provider_panel.dart test/screens/provider_panel_dynamic_test.dart`: **No issues found**.
- Evidence is developer-supplied terminal output. This closes only the focused Provider specialty Widget, formatter and scoped analyzer gates; it does not claim full Desktop, visual QA or real local inference acceptance. Exact commands are in `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider specialty test lazy-list correction

- Developer-reported rerun on `d903b3d68` failed because the Dolphin3 Text row was a lazy, off-screen `ListView` child and had not been built when the test searched for its key. This is not the earlier inactive-TabBarView problem.
- Updated the Widget test to scroll the active Text specialty list until Dolphin3 is built before asserting it; Vision scrolling is scoped to the Vision specialty list. No Production code changed. Test commit: `de1f5efa40dab29bc30e1d7cc316a917cf3473f5`. Local rerun, formatter and analyzer remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider specialty test placement re-reviewed

- Post-commit source inspection caught an error in the first corrective edit: it had removed the inserted Text assertions while deleting the old post-switch assertions. This was fixed before requesting another developer run.
- Current test source has both Text candidate assertions before the Vision-tab tap and Vision assertions after it. Latest test commit: `fb92614cf10ab8d33cd81bd1acb111eb25e9c3ad`. Local rerun, formatter and analyzer remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider specialty test assertion placement correction

- Developer-reported rerun on `041fb508c` confirmed the prior test edit was incomplete: the comment said Text assertions were before the Vision switch, but the actual assertions remained after it. `TabBarView` had correctly removed inactive Text-page children, causing the failure.
- Moved both Text candidate assertions ahead of the Vision-tab tap; Vision assertions remain after switching. Test-only commit: `6d47c7d630b88aee15bf4a39d3b70b6d399189f5`. Local rerun, formatter and analyzer remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider specialty Widget active-page assertion follow-up

- Developer-reported rerun after `ef1a51e` passed the Vision-tab visibility/navigation step, then failed because the test expected Text candidate rows to remain mounted while Vision was active. `TabBarView` only exposes the active specialty page's children; Text rows are now asserted before switching to Vision.
- Test-only fix committed on `main`: `aadf08077d8f66c63a43f3b83cf9d543c8797abf`. Provider-panel rerun, formatter and analyzer remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider specialty-tab Widget test follow-up

- Developer-reported local validation after pulling `main` revision `53a9d504f`: ProviderDefinitionService **19 tests passed**, Chat model router **6 tests passed**. Provider-panel specialty grouping failed because the test tapped the horizontally off-screen Vision tab; the modal barrier received the pointer.
- Updated the Provider-panel Widget test to scroll the Vision tab into view before tapping. This is test-only; no production UI or Provider behavior changed. Local rerun, formatter and analyzer remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider service parser and Chat specialty overflow follow-up

## 2026-11-18 — ProviderDefinitionService duplicate-tail follow-up

- Developer-reported validation exposed that the previous parser cleanup was incomplete: a second duplicate block of service methods remained after the class terminator. Removed the entire orphaned tail while preserving the complete in-class implementation.
- Direct `main` fix: b8cdb70d6d0aff9ba754c7cd6fd398adff8e17d3. Focused local revalidation, formatter and analyzer remain pending; see `docs/history/VALIDATION_LOG.md`.


- Removed the orphaned duplicate code fragment after ProviderDefinitionService's closing brace that caused Dart compilation failures.
- Replaced the Chat specialty tab's non-scrollable content Column with a ListView to avoid a 7 px vertical overflow in the constrained dialog viewport.
- Fixes committed directly on `main`: service `3bab4e5a565e298fbb9bc571907eb93a935816b9`; Chat UI `dee768a7cb198bd872ee3d1539729cc81cc45676`. Local focused tests, formatter/analyzer and macOS visual QA remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Prevent cross-family GGUF projector pairing

- Add Local AI Providers now requires both package association and matching model-family identity before pairing a main GGUF with an mmproj. Package co-location alone is insufficient; adjacent fallback is also family-gated.
- Regression coverage prevents a Qwen3.8 projector from being attached to a Dolphin3 main model even when both are listed in the same package association.
- Source and Widget regression are committed directly on main; local Flutter validation, formatter/analyzer and macOS visual QA remain pending. See docs/history/VALIDATION_LOG.md.

## 2026-11-18 — Settings local Provider picker grouped by specialty

- Settings → Providers → Add Local AI Providers now uses the same canonical specialty taxonomy and grouped model presentation as Chat's `+ Add Model` picker, including search.
- A GGUF main model and its compatible `mmproj` are shown as one model-family Provider candidate; the projector is not an independent Provider row. Text/Vision grouping follows the candidate's capability metadata.
- Source and Widget regression are committed directly on `main`. Local Flutter validation, formatter/analyzer and macOS visual QA remain pending; no PASS is claimed.
- Details: `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`; validation: `docs/history/VALIDATION_LOG.md`.

- The Add Local AI Providers dialog also clarifies that projector compatibility is scoped to its own GGUF main model and does not couple Chat Text/Vision roles. A focused Widget regression was added; local validation remains pending.

## 2026-11-18 — Chat Provider role independence clarified in UI

- The Add models to Chat dialog now explains that Text and Image understanding are independently assigned Provider roles and may use different model families. GGUF main-model/projector compatibility applies only within the Vision Provider pair.
- Added a focused Widget regression for the guidance. Local Flutter validation and macOS visual QA are pending; no PASS is claimed. See `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — GGUF focused Backend regression validation PASS

- Developer-reported local Backend command after pulling `main` revision `aff3945b3`: `python -m pytest tests/test_gguf_vision_inference.py tests/test_native_inference_api.py::NativeInferenceGGUFVisionApiTests -q` — **15 passed, 1 AnyIO `PytestRemovedIn10Warning` in 0.29s**.
- Together with the focused Flutter result (**103 tests passed** on `0b8b48dc2`), both reported focused Desktop and Backend suites pass. This is not evidence of real local model/image inference or full-suite/analyzer/visual-QA acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — GGUF request-scope Flutter regression validation PASS

- Developer-reported local run on pulled `main` revision `0b8b48dc2`: all five focused Flutter test targets passed (**103 tests**), including `native_inference_service_test.dart`; the previous text-only `mmprojPath` compile error is resolved.
- This is focused Flutter test evidence only. Backend rerun, analyzer/formatter, full Desktop suite, real GGUF image inference and macOS visual QA remain separate gates. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — GGUF request scope compile correction (SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING)

- Removed an out-of-scope `mmprojPath` reference from text-only GGUF request construction; Vision requests retain the selected `mmproj_path`.
- User-reported Flutter run on the preceding revision failed at Dart compilation. Revalidation after the correction is pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Independent Chat Vision Provider and explicit projector selection (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Chat `text` and `vision` roles remain independent: the text Provider can be Gemma while the vision Provider uses a different main GGUF and its own selected `mmproj_path`.
- Multiple projectors in a package are independently selectable when one or more main GGUF candidates are inventoried; if multiple main models exist, Desktop asks the user to select the compatible one. Each projector/model pair creates a distinct Provider; Desktop preserves the exact projector path and passes it through Chat dispatch. Backend validates that exact package-scoped file and does not silently substitute another projector.
- Legacy Providers without an explicit projector retain conservative unique-projector discovery. Projectors remain auxiliary files, never standalone Providers.
- Added regression coverage across Provider creation/listing, picker selection, Chat request payload and Backend projector resolution. Local revalidation is pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Add Local AI Providers mmproj picker (FOCUSED VALIDATION PASS)

- Developer-reported local macOS command from `desktop/`: `flutter test test/screens/provider_panel_dynamic_test.dart test/models/gguf_artifact_policy_test.dart`.
- Exact result: **10/10 tests passed** (`00:02 +10: All tests passed!`). This closes the focused Provider/mmproj picker regression gate after consolidating the Add Local AI Providers dialog into one scrollable list and updating the Widget test to scroll to off-screen projector rows.
- The 22-package newer-version notice is informational; no dependency upgrades were made. The terminal output did not include a Git SHA.
- Full Desktop suite, analyzer/formatter, macOS visual QA and real local inference acceptance remain separate. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider picker unified scroll surface (SOURCE COMMITTED; VALIDATION PENDING)

- The Add Local AI Providers dialog now places Ollama models, managed Vision projectors, downloaded GGUF models and manual GGUF selection in one scrollable list. Its Widget regression scrolls to off-screen projector rows before asserting and selecting them. Focused Flutter revalidation remains pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Managed mmproj selection in Provider settings (SOURCE COMMITTED; VALIDATION PENDING)

- Settings → Providers → Add Local AI Providers now presents discovered `mmproj` files in a dedicated Vision projectors section. Only a projector that is the unique adjacent sidecar for exactly one main GGUF is selectable; selection creates the main model Provider and stores the projector separately in `configuration.mmproj_path`. Unpaired/ambiguous projectors are visible but disabled, and projectors are never standalone Providers.
- Desktop GGUF artifact classification now recognizes `mmproj` anywhere in the basename, matching Backend recursive inventory behavior, including non-delimited names such as `visionmmprojf16.gguf`.
- Added focused Widget regression coverage. Local Flutter tests, analyzer, formatter and macOS visual QA remain pending; no PASS is claimed. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Managed GGUF projector inventory validation

- Developer-reported local macOS command `python -m pytest tests/test_native_inference_api.py::ManagedGGUFModelInventoryTests -q`: **3 passed, 1 AnyIO pytest deprecation warning**.
- This is a PASS for the focused Backend inventory test class only. Full Backend/Desktop validation and UI visual QA remain separate. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Projector inventory test portability follow-up

- Developer-reported `ManagedGGUFModelInventoryTests` run: **2 passed, 1 failed** due to macOS temporary-directory path aliasing in the new test assertion, not the inventory implementation. Corrected the assertion to resolve both paths before computing the relative path.
- Test-only fix commit: `f18f1c43bbe0d8ed3b141cd1c631423afbd17f0b`. Revalidation is pending; no PASS is claimed.

## 2026-11-17 — Local AI Setup downloaded mmproj visibility (SOURCE COMMITTED; VALIDATION PENDING)


## 2026-11-17 — Discover all managed mmproj sidecars

- Backend projector inventory now scans the managed model directory recursively instead of relying on completed package manifests. Loose root-level files, nested files, and projectors in incomplete/unmanifested package folders are included when their regular `.gguf` filename identifies `mmproj`/`projector`.
- Completed manifests provide optional parent-model associations only. Projectors remain separate, non-runnable inventory items; symlinks and paths outside the managed root remain excluded.
- Added regression coverage for root-level, nested, unmanifested/incomplete and non-delimited `mmproj` filenames. Local backend test execution is pending; no PASS is claimed.

- Settings → Local AI Setup → Downloaded Models now has a separate informational card for each verified `mmproj` artifact found inside a completed GGUF package, with its package model association. Projectors remain non-runnable and cannot be added to Chat.
- Backend inventory exposes `projectors` separately from runnable `models`; Desktop parses and displays both without changing Provider registration semantics.
- Implementation/test commits are recorded in Git history. Local Backend/Flutter validation, formatter/analyzer and macOS visual QA remain pending; no PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Picker test compilation follow-up (REVALIDATION PENDING)

## 2026-11-17 — Picker test compilation follow-up (REVALIDATION PENDING)

- Third local run failed at compilation because `pickerList` was declared twice in the same Widget test scope. Fixed by reusing the existing finder; test-only commit: `7fc62797aea67b29910312860a2935757afe5092`. Focused suite must be rerun locally.

## 2026-11-17 — Model-picker speech-section test follow-up (REVALIDATION PENDING)

## 2026-11-17 — Model-picker speech-section test follow-up (REVALIDATION PENDING)

- Second local run after the first test fix: 43 passed, one failed because a fixed drag did not materialize the off-screen Speech to text entry in the lazy list.
- Corrected the test to use `scrollUntilVisible` for each speech-section assertion; test-only commit: `e6aef3be82b0367be388dc83bc7f9324a2dfc9d2`. Focused suite rerun is still required.

## 2026-11-17 — Task-role picker Widget test follow-up (REVALIDATION PENDING)

## 2026-11-17 — Task-role picker Widget test follow-up (REVALIDATION PENDING)

- Developer-reported local run after pulling `c43303c7`: 43 tests passed, one model-picker Widget test failed because the test queried an off-screen lazy-list Vision row before scrolling.
- Corrected the test to scroll the picker list before lookup; test-only commit: `7eb2a085f9808f8822b5b5b112fa0ab9f9e0cd25`. The same local focused suite must be rerun; no PASS is claimed yet. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Task-role routing final review refinements (SOURCE COMMITTED; VALIDATION PENDING)

- Final source review prunes task-role assignments against executable capability/projector state, resets task-role and image-generation/source selections between conversations, derives the unique selected Provider set from the role map, labels Composer chips with assigned roles and disables image generation if the selected exact model is no longer downloaded.
- Latest Desktop source commit: `0026412658cd661ad03e717ec8bf041753076f80`; latest router regression test: `1e31a7a55fdcce3bfac59e37fbba456a63c907c7`; latest selection/router widget commit: `46a9a8146c1876a3d02aba056ae7d7322964de83`; latest image Composer test: `a26b5d0db20f2db372a508e2df78a12ccdac5cb1`. Local Flutter validation and the requested two-file Dart formatter run remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — ADR-085 task-role routing and in-Composer image generation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the single-active-Provider rule with explicit `text` and `vision` task-role assignments. Each role has one exact Provider target; one Provider may fill both roles. Text messages route to `text`, image attachments route to the local projector-gated `vision` role, and no operation fans out.
- Connected the existing downloaded local image-generation inventory and Generate/Edit, saved-image reuse, progress and clear-source controls to the ordinary Chat Composer. Image generation continues through its exact local model/runtime and asset lifecycle, not a text Provider endpoint.
- Added deterministic task-router regression coverage and Composer control coverage. Source commits: `befad67f34cc45578e5bf46aab70c862b2a6df14`, `7ab4355f6c3474bd15de49e974d7e89900b24050`, `5fb3466210d1b3a9e02147110d5435fc7cdab815`, `cf67a4838a1231ab4e42f22895d9839f3fa8f4ee`, `ab922cbaa7d20c378753624be4b1ecd6f112cfbc`; test commits: `86017d28b15c4d1d57bfb104a2cb09e194105db6`, `8bed5b9218536a1d60346e4f92e5a737000fab05`, `a9f2738a34ee3759cb88902aea5f2bd894f521d5`, `481abf387ec8fbcfda4b32dcb37c1b2410ba1f56`, `04beb0e28bd4c8b44dc28b01f1d8259570af1cc0`.
- Updated ADR-085, the Chat model-selection protocol and Desktop design. Local Flutter validation and macOS visual QA remain pending. The two requested Provider-panel files still need an actual `dart format` run; no formatter PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Provider panel analyzer/formatter feedback (CLEANUP PENDING)

- Developer-reported scoped Desktop analyzer output: 22 diagnostics (4 warnings, 18 infos; no errors shown), including unused declarations in `lib/main.dart`. The targeted formatter dry run reports two files requiring formatting: `provider_panel.dart` and `provider_panel_dynamic_test.dart`.
- No clean-analyzer or formatter PASS is claimed. The previously recorded focused regression suite remains 28/28 PASS; cleanup and fresh local validation are pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Provider panel GGUF Widget test fixture follow-up

- The developer's isolated single-concurrency run completed the first two Provider-panel tests, then was manually interrupted during the GGUF main-model/mmproj test. The stream/sink errors appeared during interrupted shutdown and are not treated as the root cause.
- Updated the test fixture to use synchronous temporary-file setup/cleanup in the Widget test FakeAsync zone and bounded frame pumps. Test-only commit: `26752f79ea58dce86fa97a478d385f0975125801`.
- Local revalidation is pending; no PASS is claimed. See `docs/history/VALIDATION_LOG.md`.
## 2026-11-17 — Chat vision local test feedback follow-up

- Developer's first focused run found two test-only issues: a fixed GGUF test path could detect a real local projector, and a Vision label assertion matched both picker and chip content. Tests were isolated/scoped; no production behavior changed.
- Test commits: `20d7d49305dde57e2b6fa221d71c81a9353cd157`, `be77a7768aeddbb540fca063296903d489f764e1`. Local focused revalidation pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Chat vision capability and separate GGUF projector presentation

- Removed the Local Image Mode Composer toggle. A local GGUF with exactly one regular adjacent `mmproj` is registered with separate `configuration.mmproj_path` metadata and `vision`/`image-input` capabilities; image attachments then use the existing GGUF vision route automatically when that Provider is active.
- Provider management and the `+ Add Model` picker display the main GGUF and auxiliary projector separately. Projectors remain excluded as standalone runnable models.
- Moved selected model chips below the dark prompt input while retaining them inside the glass Composer frame.
- Regression source added for sidecar registration/list enrichment, ambiguous-sidecar pruning, image-attachment gating, picker visibility and Composer layout. Latest source revision: `b1ec31287e595784da947760a88bdea1be81f7d7`. The existing provider-selector test file was left unchanged on `main` to preserve the developer's local formatter-only edit; new vision/layout coverage is in a separate test file. Local formatter, Flutter tests/analyzer and macOS visual QA are pending; no PASS is claimed. See the specialized contracts and Validation Log.

## 2026-11-17 — ADR-085 multi-specialty picker test assertion correction

- Updated the picker Widget test to expect the same Provider in both Text and Coding sections when both capabilities are declared.
- Commit: `16db089089432ed512adc3e3f6f77759c8f24683`. Local focused revalidation remains pending; see Validation Log.

## 2026-11-17 — ADR-085 picker Widget test synchronization correction

- Replaced unbounded `pumpAndSettle()` calls in the specialty-picker Widget test with bounded 500 ms pumps after route and scroll interactions.
- Fix commit: `e81ae923ef2e00911bac0f63f49c88a2a4fc51f4`.
- Developer's first focused run failed with a `pumpAndSettle` timeout; rerun is pending. The analyzer reported 16 infos and no warnings/errors. See `docs/history/VALIDATION_LOG.md`.
 
## 2026-11-17 — ADR-085 Composer UX final source update

- Added explicit activate-model guidance and accessible active-state feedback to the specialty chips. Latest source/test commit: `a09a535bd17c5ed3f4fd6d240e28ed4d2af389d1`.
- Local Flutter validation and macOS visual QA remain pending; see Validation Log.

## 2026-11-17 — ADR-085 final source review update

- Capability admission follow-up and regression for code-execution-only Providers: `501ff6f236a7083894ead827ec8c7dedaa202f98`.
- Latest Validation Log and Desktop design sync: `4a37a33b920768419a19c9a8e8c0364c8e58be2e`.
- Ordinary Chat remains single-active-model; code execution and unimplemented modalities remain unavailable. Local Flutter validation and macOS visual QA are pending.

## 2026-11-17 — ADR-085 Chat picker source review update

- Latest Desktop implementation/test commit: `01eb3abf142f1e09c7029f15f53e38b3c7899e9b`; taxonomy/design synchronization commit: `38a31a10860d6b2ea430b980b63073ec5aad1511`.
- Provider inventory is refreshed when opening the picker; exactly one explicitly active model is required. Text/vision selection requires a text-chat path; unsupported modality sections remain disabled.
- Local focused Flutter validation and macOS visual QA are still pending. No PASS is claimed.

## 2026-11-17 — ADR-085 Chat model picker implementation committed

- Added the ordinary Chat `+ Add Model` picker, canonical capability-based specialty groups and specialty-coloured outlined model chips. Multiple models can be present in one conversation; exactly one must be explicitly activated for a message.
- Conversation selection is in-memory, resets on conversation switch, and is pruned when Providers are disabled/removed. Unimplemented specialties remain visible but unavailable; image generation remains on its separate verified local image-mode flow.
- Implementation commits: `adbcc93b8aedaa317d240846f74da723f1eaa91c`, `eb3a828d4b1e14f22a042ad0db26e5e322a5aba5`, `ef41f1c0179838fe934d882270fdcfe3478d8090`, `24a2e27b6ee9aa79343b3c6e28fb73540251eb84`, `29f8acccf9a47aca83cd4bc757b3bd38a31f309b`.
- Local Flutter validation and macOS visual QA are pending. See `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — ADR-085 Chat model selection contract

- Accepted a capability-grouped `+ Add Model` picker and multi-model conversation selection with exactly one explicitly active Provider per message. Specialty grouping uses canonical capability IDs; declared metadata is not runtime evidence.
- Unsupported speech/audio/video/embedding specialties remain visible but unavailable until typed execution contracts and adapters exist. Existing local image generation, attachment policy, Computer Use isolation and ActionProtocol boundary remain unchanged.
- Contract: `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`; Desktop design: `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md`. Desktop implementation begins on `main`; local validation is pending.

## 2026-11-17 — Downloaded model to Chat Provider action

- Native Inference Downloaded Models cards replace the no-op **Select** action with **Add to chat**. It registers the managed GGUF model as an enabled local Provider using its exact path, with progress and result feedback.
- Settings → Providers uses the same centralized GGUF registration helper. Duplicate Provider IDs are detected, and auxiliary projector sidecars/relative paths are rejected.
- Added focused ProviderDefinitionService tests. Local Flutter validation is pending; registration does not execute/load the model or close any runtime/hardware acceptance gate.

## 2026-11-17 — Targeted image-chat formatter gate passed

- Developer pulled `main` to `25cf70c74` and confirmed the 11 scoped image-chat/model/service/widget/test Dart paths with `dart format --output=none --set-exit-if-changed`: **Formatted 11 files (0 changed)**.
- The bounded image-chat formatter gate is PASS. The separate repository-wide formatter gate remains open (earlier dry-run: 101/118 files would change; no broad formatting was applied).
- Next: obtain fresh full `flutter analyze --no-pub` output and triage only relevant informational diagnostics. Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and complete device/end-to-end acceptance.

## 2026-11-17 — Desktop image-chat formatter scope review

- Reviewed the 11 Dart paths covered by the existing image-chat formatter commit/check. Their current `main` blobs are unchanged from formatter commit `94cf3cf13`; the previously recorded developer formatter check reported 11 files, 0 changes. No additional feature-scope formatting patch is needed.
- `desktop/lib/main.dart` contains only the four scoped analyzer corrections since that formatter commit (one post-await `mounted` guard and three unnecessary null-assertion removals); it was not part of the 11-file formatter batch.
- The broad `lib test` dry-run reported 101/118 would change but did not rewrite files and is not a reason to reformat unrelated code.
- No source/runtime/local files were changed in this review. The repository-wide formatter gate remains open; Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and full device/end-to-end acceptance. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 6 Desktop post-fix revalidation (focused PASS; device acceptance pending)

- Developer-reported `flutter analyze --no-pub` after pulling main: **110 info diagnostics, 0 warnings, 0 errors**. The prior three warnings are resolved; remaining informational lints are still open.
- Developer-reported focused image-chat/native-inference/ConversationTimeline Flutter tests: **102/102 PASS**.
- Earlier full Flutter suite remains **603/603 PASS** (developer-reported; not rerun in this update). Formatter evidence remains scoped to the 11 targeted Dart files.
- Full commands, tested revision and evidence provenance: `docs/history/VALIDATION_LOG.md`.
- **Batch 6 remains OPEN / NOT ACCEPTED.** Real Apple Silicon MLX model execution, exact capability evidence, RAM/latency, visual quality, stability, offline/network isolation, cancellation/process cleanup and complete ordinary-Chat text/vision/generation/edit/save/reload acceptance remain pending. See `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.

## 2026-11-17 — Batch 6 software validation update (Backend PASS; device acceptance pending)

- Developer-reported Backend focused Ruff 0.17.5 check across 11 image-generation, capability, asset and lifecycle files: **All checks passed!**
- Developer-reported full Backend suite: **3,233 tests passed; 11 skipped; no failures/errors** (`14.990s`).
- Developer-reported `python -m compileall -q agent api core tests`: **PASS**, no output/errors.
- Desktop developer-reported focused Flutter tests: **102/102 PASS**; full `flutter test`: **603/603 PASS**. The developer's latest analyzer run reported **114 diagnostics** (3 warnings, 111 infos; no errors in the supplied output). The 11 targeted Dart files passed the formatter check. Analyzer-warning fixes are committed on `main` and await local revalidation; full analyzer cleanup and device acceptance remain open.
- Validation evidence and exact Backend commands are recorded in `docs/history/VALIDATION_LOG.md`.
- **Batch 6 remains OPEN / NOT ACCEPTED.** Real Apple Silicon MLX model execution, exact capability evidence, RAM/latency, visual quality, stability, offline/network isolation, cancellation/process cleanup and the complete ordinary-Chat text/vision/generation/edit/save/reload flow remain pending. See `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.

## 2026-11-17 — Batch 5 Unified Chat image integration (FOCUSED VALIDATION PASSED; ACCEPTANCE PENDING)

- Ordinary Chat now has local image mode, explicit exact-model selection, source-bounded Auto capability, generated-image timeline rendering, saved-image reuse, stage progress, request cancellation and diagnostic/partial-success handling.
- Developer-reported focused validation: Backend 53/53 tests, compileall and Ruff passed; Desktop focused tests 84/84 passed. Flutter analyze reports 115 diagnostics (no errors reported); final format/full-suite checks remain pending. End-to-end and real-model acceptance are handled by Batch 6.
## 2026-11-17 — Batch 4 validation status

- Focused Backend Ruff 0.17.5 check: **PASS**, six targeted files, zero findings (developer-reported; final formatting commit 8c4af93fd97a5de9ab52a0dd1cd04993dc87d5d1).
- Focused Backend unit tests: **51/51 PASS**; focused Desktop service tests: **71/71 PASS**; targeted Backend compileall: PASS (developer-reported).
- Batch 4 is still **not accepted** until real Apple Silicon image-to-image/inpainting, visual QA, save/reload and target-device failure-path validation pass. See docs/history/VALIDATION_LOG.md and docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md.

## 2026-11-17 — Batch 4 Ruff findings addressed in source; local rerun pending

- Developer installed Ruff 0.17.5 in the Backend virtual environment and ran the six-file focused lint command. The first run reported **24 findings** (13 auto-fixable), including import formatting, unnecessary UTF-8 encode arguments, deprecated asyncio timeout alias use, broad capability-resolution exception handling, intentional `ValueError` type-contract checks and a nested test context manager.
- Reviewed and updated the affected Backend adapter, capability registry, image-generation API and adapter test on `main`. Capability-resolution paths now catch `CapabilityResolutionError` rather than blind `Exception`; validation APIs retain their established `ValueError` contract with explicit `TRY004` suppressions.
- Source commits: `92454a0d039bd12f5d5aae179e7bca43e6ee5360`, `9f1b765c3148716c08c48f58a54b0a96bc6160e1`, `de2e77f1e222e33627cf1b9553ea7dfe4162370f`, `3e645f0d36faef67e53210830d4c7dcbc69d5c9b`.
- Developer-reported `git diff --check` completed without output. Ruff has **not yet been rerun** against these corrections; no lint PASS is claimed. Focused unit tests and compileall must also be rerun after pulling the new commits.
- The local `git status` output contains runtime/request data and a local Xcode scheme modification; none of these are part of the source commits. The Desktop Dart formatter diff remains unreviewed because the supplied diff command used paths relative to `backend/` instead of `../desktop/`.
- **Status:** Ruff correction committed; local lint/test revalidation pending; Batch 4 remains not accepted.

## 2026-11-17 — Batch 4 compile and Desktop service tests (developer-reported)

- Targeted Backend `compileall`: PASS (no errors).
- `flutter test test/native_inference_service_test.dart`: **71/71 passed**.
- Ruff unavailable in the developer shell; no lint pass is claimed.
- `dart format` changed two local Desktop files. Review the local diff before any formatting changes are committed to `main`.
- Full diff-check and real Apple Silicon image-to-image/inpainting plus visual/save/reload acceptance remain open.

## 2026-11-17 — Batch 4 focused Backend image-editing tests passed (developer-reported; acceptance pending)

- The developer reran the five focused Backend unittest modules after the registry fix: **51/51 passed** (`Ran 51 tests in 0.197s`, `OK`).
- Fix commit on `main`: `342f8e6a2a768bdc50cbc7ac7c519bcb15ec9957`.
- This closes the focused Backend unit-test gate only. Compileall, Ruff, Dart format, Flutter tests, diff-check, real Apple Silicon image-to-image/inpainting and visual/save-reload acceptance remain open.
- See `docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 3 image-model discovery and activation UI source committed (LOCAL VALIDATION PENDING)

- Local AI Setup now has image-generation discovery, pinned MLX package file selection/download, downloaded image-model inventory and explicit exact-revision activation.
- The existing resumable Hugging Face model package downloader and managed model storage remain the sole model acquisition path; GGUF remains the default.
- Backend/Desktop regression source is committed but local validation and real Apple Silicon generation remain pending. Unified Chat generation controls and full end-to-end acceptance are still open.
- Details: `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`, `docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md`, `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 2 Image Asset Management focused Backend validation passed

- Developer pulled through `638558906ec72f9387af027c6f849601a1210cdd` and reran the three focused Backend unittest modules: **51/51 passed**.
- Targeted `compileall` and the full-range `git diff --check` from the developer's command output also completed without errors.
- Local Git reports `main...origin/main`; pre-existing runtime data and Xcode scheme modifications remain local and were not included in commits.
- **Batch 2 focused Backend validation: PASS (developer-reported).** This does not imply Desktop/UI or full end-to-end acceptance. See `docs/history/VALIDATION_LOG.md`.

### Multimodal Chat Batch 2 — inventory path revalidation hardened — 2026-11-17 (REVALIDATION REQUIRED)

- Follow-up review added an `lstat` and resolved-parent check before inventory scans, preserving symlink and app-state boundary enforcement if the assets directory appears after the missing-directory check.
- Commit: `d65db4a5702a5ba12e6f186ae30ab3af302d89f1`.
- All Batch 2 follow-up changes remain locally unvalidated; rerun the focused tests, compileall and full-range diff-check. Batch 2 remains unaccepted.

### Multimodal Chat Batch 2 — empty-inventory regression follow-up committed — 2026-11-17 (REVALIDATION REQUIRED)

- Developer rerun: 49/50 focused tests passed. The remaining error was `list_saved()` treating an uncreated `assets/` child as unconfigured storage, before the symlinked-ancestor save path was exercised.
- Updated saved inventory to validate the configured app-state root and return an empty list when the assets directory has not yet been created; no directory is created by inventory. Added a regression for this behavior.
- Fix commits: `25a8154df4f2eaf6d216ccb7d6a39a7d3e8e2dc2` and `eec6750147a137089473cb89cf9d6f01ab7f468f`.
- Re-run the focused Batch 2 suite, targeted compileall and full-range diff-check after pulling. The correction is not locally validated; Batch 2 remains unaccepted. See `docs/history/VALIDATION_LOG.md`.

### Multimodal Chat Batch 2 — macOS storage-root correction committed — 2026-11-17 (REVALIDATION REQUIRED)

- Developer's first focused run reported 49 tests: 39 passed, 6 failures and 4 errors. The common cause was rejecting valid app-state paths when a macOS ancestor (for example `/var`) resolves through a platform symlink.
- Updated `ChatAssetManager._safe_asset_root` to reject a symlink at the configured root itself while comparing the resolved root against its resolved parent and final component. Added regression coverage for a valid symlinked ancestor; existing symlink-root and assets-directory protections remain.
- Fix commits: `d02ed72b85fc25bd466500c31abb775bc80ebd3e` and `3809cddd752def84f8d709892c1f918c2604f54f`.
- Developer must rerun the focused Batch 2 test suite, compileall and full-range `git diff --check`. The correction is not locally validated; Batch 2 remains unaccepted. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md`.

### Multimodal Chat Batch 2 — Backend Asset Management implemented — 2026-11-17 (LOCAL VALIDATION PENDING)

- Added `backend/agent/inference/chat_asset_manager.py`: request/conversation-bound opaque IDs; transient-only input and generated assets; JPEG/PNG/WebP single-frame Pillow decode; 4 MiB encoded, 8192-axis and 4,194,304-pixel limits; 64-entry / 16 MiB transient quotas; 15-minute TTL; generated-output-only explicit persistence; 256-entry / 512 MiB durable quotas; SHA-256 manifests, atomic staging-directory publication, source lineage, symlink/traversal checks, integrity validation, partial-write/staging cleanup and deletion.
- Added authenticated local routes in `backend/api/chat_assets.py` for transient upload, saved-asset listing, metadata/content read, explicit generated-output save and delete. Wired route, 30-second expiry sweep and shutdown memory cleanup in `backend/main.py`. Added pinned `Pillow==12.3.0`.
- Added `backend/tests/test_chat_asset_manager.py` and `backend/tests/test_chat_asset_api.py`. No local tests, compileall or diff-check have been run by the assistant; developer validation is pending.
- Existing Local GGUF/Ollama inference payloads remain Base64 and Flutter attachment integration is not included in Batch 2. Generated outputs are not advertised as available because no accepted generation runtime exists. Computer Use remains text-only and separate.
- Code file-head commits: manager `57381d4943959ab0f4c74d85df3ff5f7e45a723e`; API `29270417812142767e7c79bffbaa8dbf62400b65`; app lifecycle `a465408db45de97c18315a621f2e692cf65bffc4`; AgentContainer terminal cleanup `3bac137fa5002b2bc5314e5245265af6a342bcc0`; Pillow pin `a05fa8a0add00a7b964abb414f65466cea903fd9`; manager tests `33afb0c1314f12e40379c8ed3d5c2ff9ad8f4aa5`; API tests `e655bb13dac10cb39e763cc3dbee2aecbb12eafe`.
- Architecture/contract/docs: ADR-084 `9442d692628c8e1d4d959dd10c6a1cca34717d54`; Backend Asset contract `df85f96500f24710eb67c56187cb00ff93884438`; Multimodal contract `5e24ddb5ed5954f1d6551e7ee9293a2963ed741a`; Chat Attachment contract `b505a4a93512bd9e93261701a89da254a5d3b67d`; roadmap `c486067feea0c6f51bfd2561ee88b6fed39efa85`; system architecture `145445c36fa3e63923e0c886e9240521c975100a`; project context `8605fc9f12a0842211ce38c3963586992d2386ae`; Validation Log `cb85cbacadf63a10b2dd15d92746507ac8f11a43`; Changelog `5cc2cbec40dd69782579e9f1f7de733471757265`.

**Developer-local validation required from `backend/`:**
```bash
python -m pip install -r requirements.txt
python -m unittest tests.test_chat_asset_manager tests.test_chat_asset_api tests.test_agent_container_computer_use_composition -v
python -m compileall -q agent/inference/image_input.py agent/inference/chat_asset_manager.py api/chat_assets.py core/agent_container.py tests/test_chat_asset_manager.py tests/test_chat_asset_api.py tests/test_agent_container_computer_use_composition.py
git diff --check 3905072d6014cf0a6e13c6283fca161d68c9a503..HEAD
```

### Multimodal Chat Batch 1 — focused local validation and full-range whitespace check confirmed — 2026-11-16 (DEVELOPER-REPORTED)

- Reviewed the current architecture, ADR-081/082, Chat Attachment Contract, Native Inference delivery plan, existing provider capability taxonomy and actual local GGUF/Ollama inference adapters.
- Accepted ADR-083: execution local-only; exact model/runtime selection manual; highest-quality target; no cloud, automatic routing, substitution or fallback.
- Added a separate typed Backend multimodal capability registry. Admission requires verified task evidence bound to the exact local `runtime_id`, `model_id`, runtime fingerprint and model fingerprint. The registry does not discover, rank, load or dispatch models.
- Existing Local GGUF/Ollama text and image-understanding paths remain unchanged. No accepted local image-generation or image-editing runtime was established; those capabilities remain unavailable pending dedicated engine, Asset Management, orchestration and real-model validation.
- Computer Use remains text-only; Workspace mutations remain behind ActionProtocol → ActionValidator → ActionExecutor. Native Inference / Phase 25.7 remains OPEN / NOT ACCEPTED.
- Source commits: capability contract `196991f8c5e1132612349c7ca2c179bd3fc7fd50`, fingerprint/type hardening `d0219fe88f906a169609268eb2889810158c6576`, `8a229b47b9bc7a28ea38f7c1388a5bea67b162c2`, strict policy validation `1eb6f456dfcd46eb006d26da5f888f14972495ea`, SHA-256 identity enforcement `51b5de459eaa24b1e010a257d1ddc892779c00a9`, source cleanup `9a89a3fa0570f7da6b96f768f964ab0c57136fe6`; tests `300b70f813c90df39d258cf96d0b1875c9c3b7fb`, `8ae23a7a5e905e2022ef9d801e76b6d42765a96a`, `a3f39f71340f9276ed6d9c5b359122b2f98ed187`, `597083a3b1ba542b404feff175a8039125c55506`, strict policy regressions `db73b0ed3aeca8747bf621d8503b1ddfd4893a5c`, SHA-256 regressions `3291c2cc41d331f48af6f68398ec3e4f42169152`, test cleanup `594a579e2eb2d4700dc4502d89efb5304e884684`.
- Protocol `5214fa831d41f45e7f615fba3a8cbca61200dff7` (fingerprint clarifications `261be6d2a0a959aab69496f51fa607f3d980027b`, `67260e48bab75f6950eeac88bfa7f6bc196cb07d`); roadmap `c1c9d5ba1fc6833992c597860f34d85068ac7f2d`; ADR `440b60b7ccee34fa305f9d5766c43f630e7e5cf8` (identity clarification `1e7aa46f12f40a72773988f0876e6bec2577ae6e`).
- Validation ledger correction: `c3c86d1d5440a003020c3dd2a9ff37b8eb970ec0`; full-range whitespace-check command correction: `077d653238ede8be16573d245970c513ab403219`. Developer reports 11/11 focused Backend tests PASS and targeted compileall PASS. The initial full-range whitespace check found documentation whitespace only; fixes are committed as `f511e8713bd532105f2f83f5c1e831d5c45c0ae5`, `27f2f682ccd8246acaa89e7ee9fc549a621b35c1`, `7686116af910eddce0a2bcce1d70bdcb0df87d52`. Developer reran `git diff --check 570a090178ac0b71d5e8eb7a9ffe057c27e9b6d0..HEAD` after pulling the cleanup commits; it exited with no output (**PASS**, developer-reported). Validation ledger update: `1e617104325736b88796eeedf3235ae49dbcbfe5`; project context update: `0f4a7407c794afb97c419e1fe6bfcd40fe731613`; changelog update: `3d05c05ef341a415ecf62e69cfadaf962dd76590`; delivery-plan status: `c43fe4fd2a2a3227744e555cd3d3e0c141062151`; multimodal-contract status: `664a8e5d2660b896f1e9a34e6e71e3bb43b26521`. Desktop/runtime integration remains pending. See `docs/history/VALIDATION_LOG.md`.

### Gemma 3 Debug image request confirmed; local output and attachment presentation fixes committed — 2026-11-16 (LOCAL RERUN PENDING)

- Developer-reported fresh macOS Debug app build/launch succeeded with the Xcode 27.2 candidate. The app bundle contains all four staged executables (`llama-cli`, `llama-server`, `llama-gguf`, `whisper-cli`) plus candidate/staged metadata.
- Developer-reported strict code-signature verification passed for the app and bundled `llama-server`; verification of the outer app also validated nested engine binaries.
- Developer reports that Gemma 3 4B correctly described the attached white `M` image and answered a follow-up question. This is a positive real image/text request smoke-test report; Metal/CoreML execution is not established by this evidence.
- Fixed local text CLI invocation/output normalization: request non-conversation mode and strip recognized CLI framing/role labels; startup/help text is not treated as an answer. Added a rounded 104×104 composer image preview with hover-only close control and a 176×176 rounded-square image in the current sent message. Image bytes remain transient and are not persisted.
- Backend and Flutter regressions are committed; local tests, formatting/analyzer and manual Debug rerun remain pending. See `docs/protocols/LOCAL_GGUF_INFERENCE.md`, `docs/protocols/CHAT_ATTACHMENT_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.
- Code/test commit heads: Backend implementation `7b57d3fdf55664b9e7cf07a8bae5126e08c6da79` (final parser matcher), Backend regressions `b2e73cf29bef70b7b92dd3c7ebc7d5e34981568f`, Desktop UI `9cfb88d3e9e5b11445ad1d9c9886a6ca522ab843` (final local-chat context scoping), Flutter regressions `51acaf6a47daaecb340fdaf698fd30bcf2dd1e4c`.

### macOS 27.2 inference candidate lock aligned — 2026-11-16 (LOCAL BUILD VALIDATION PENDING)

- Developer-reported toolchain: Xcode 27.2 (27B52), macOS SDK 27.2, CMake 3.31.6, Ninja 1.12.1, Git 2.54.0, Python 3.14.6 and LLVM 19.1.7.
- Updated only `desktop/macos/InferenceEngines/build-lock.macos-27-candidate.json`; the canonical `build-lock.json` remains unchanged.
- Updated the inference-engine README to reflect the candidate lock and that `llama-server` is required in the candidate payload.
- The developer's four prior candidate metadata files omit `llama-server`; the local Debug app build therefore remains blocked until a fresh candidate is built and verified.
- No local candidate build, app build/signing or real Gemma image inference has been validated. See `docs/history/VALIDATION_LOG.md`.

### GGUF Vision staging guard corrected — 2026-11-16 (BACKEND REGRESSION PASS; PLATFORM VALIDATION PENDING)

- Confirmed that Hugging Face package download already keeps the main GGUF and its mmproj sidecar together in a revision-scoped directory. Only the main model is listed as selectable; hiding the projector is intentional.
- Fixed the Xcode existing-payload guard, which previously considered `llama-cli`, `llama-gguf`, `whisper-cli` and metadata sufficient and could skip staging when `llama-server` was absent. The guard now requires the executable server as well.
- Added Backend regressions checking the Xcode build-phase contract and the source manifest's flat runtime path contract; updated the macOS inference-engine documentation and aligned manifest paths with the staged bundle.
- Commits: Xcode guard `2687258e1192a4e25f84b675bd48d05eb38c0bfd`; regression and test escape correction `30b848c1adb61b1cc7468512c377bd8dff90782d`, `4ddcabeb0f92b12d668ede857ae7a9274e5fb9cd`; docs `21d2f49c14d88bcf54530ec3f6850d313cf74720`, `97b52cf09c9312e3a8f17738c869b075e7e6af0d`, `8cdab95bf9b2fe720e2937b2276e0b35f218bb66`, protocol path correction `b9b13308572a451d2332d3959eb8c63bb90f8b79`, manifest alignment `66c25d0f96794cd452b66cbc0b86036bb0505dda`, and manifest regression `012b5379bf32b0186000b14a4fcb7c05d1232392`.
- Developer-reported local Backend validation: `pytest -q tests/test_bundled_runtime.py` — **9 passed in 0.06s**. This closes the focused Backend regression gate only; clean macOS app build/signing and a real Gemma 3 image request remain pending.

### Local inference attachment/vision Backend validation confirmed — 2026-11-16

- Developer reran from `backend/`: `pytest -q tests/test_native_inference_api.py tests/test_ollama_inference.py tests/test_gguf_vision_inference.py`.
- Result: **74 passed, 23 subtests passed in 1.62s; 0 failures**.
- This confirms the focused Backend regression slice after test-fixture fix commit `2fc05fee1d7a71edeb89cfd4c0c1be215eb53a71`; evidence is developer-reported in `docs/history/VALIDATION_LOG.md`.
- Flutter/Desktop attachment picker/composer validation, broader repository suites and live model/hardware inference remain pending. The broader Chat Attachment Contract is not yet marked fully validated.

### GGUF vision local validation confirmed — 2026-11-16

- Developer confirmed focused GGUF vision tests: 8/8 PASS.
- Developer confirmed targeted Backend suite: 87/87 PASS in 1.873 seconds.
- Developer confirmed the documented compileall command completed without errors.
- This validates the targeted suite only; it is not a claim that the full repository suite or physical model/hardware inference was exercised. See `docs/history/VALIDATION_LOG.md`.

### Local GGUF vision macOS canonical-path test follow-up — 2026-11-16 (TEST FIX COMMITTED; LOCAL RERUN PENDING)

- Corrected the remaining vision integration-test assertions for both --model and --mmproj: compare resolved Path values instead of requiring the original /var/folders string spelling. The runtime continues to pass canonical resolved paths; production code is unchanged.
- Test commit: eed97653f8330e46f5eb5b86590ca66e0e783589.
- The focused vision test and complete 87-test Backend suite must be rerun locally. No PASS is claimed; see docs/history/VALIDATION_LOG.md.

### Local GGUF image understanding — 2026-11-16 (SOURCE + TEST FIXES COMMITTED; RE-RUN PENDING)

- Added an image-understanding path for ordinary local GGUF chat using a separately verified optional `llama-server`, the selected main model and its unique adjacent mmproj. Existing text chat remains on `llama-cli`; image bytes are transient; Computer Use image boundaries are unchanged.
- First developer-reported Backend run: 87 tests, 5 failures, 82 passes. Four test-fixture/verifier expectation defects and one Keychain test-isolation defect were corrected.
- Test-fix commits: `c0810416bedaf236eec27429fe4ef85af8684779`, `610298a0a5d8067e9d8b7375a4e480a2b6026f2f`, `e3aa31bf0c45d8299e13d46687a7fe12c9293225`, `00a3b2db8781eb99c7f2efd65002a9bcc8e8696a`.
- Backend rerun, Flutter validation, macOS app rebuild/signing and real-image Gemma test are pending. No image-understanding runtime acceptance is claimed. See `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/history/VALIDATION_LOG.md`.


### GGUF projector sidecar handling — 2026-11-16 (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Managed GGUF inventory now excludes auxiliary `mmproj`/`projector` sidecars from standalone model selection without deleting the downloaded files.
- Desktop prevents sidecars from becoming chat Providers and filters previously saved sidecar Providers out of the main chat selector. Backend rejects a projector path as a primary inference model.
- Source/test commits: Backend/helper: `fcd270e7663754ec610b47265e4decb3c08a7a36`, `3ce2d012ff1f366a447f8db971cad53709e0af4e`, `6efd66e9d47a00be127b1825fb820a911651f0f2`; Backend regressions: `6d91428957ca7fe9f7b9430974c4215661349929`, `5795f064b364b5b2899845640958c63a27f2a45f`; Desktop policy/UI: `fd78975fe7bd965b7adf12b50cef4e7a69684277`, `964176cd88ba51cc566830836867d282cad45381`, `0d8961378f8059f5f35e72a2027b790e23697385`, `c102e00c023aa619b6412a88a3eeede83d298ad3`, `eac9029172d61975c7b595cbfb48cd1f739b4768`, `d2809eb1745ecf660cbb1eb8c7b8015cc176d4e4`.
- Local Backend/Flutter validation and a real Gemma generation check remain pending. See `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/history/VALIDATION_LOG.md`.

### Hugging Face gated access system-browser handoff — 2026-11-16 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the embedded gated-model WebView with the operating system's external browser. The model page now uses the browser profile used by OAuth sign-in, eliminating the separate WebView session and embedded scrolling issue.
- The OAuth token remains in Backend's OS-native SecretStore and is not injected into browser cookies, headers, JavaScript or page state. User completes licence/access manually, then MYAGENT checks package access using the stored credential.
- Source commit: `267ef3c156bd8b5dae21ef6115b381eab493625f`; documentation commits: `0ccb4b0257d588dab55bc7809d8c4876cc925407`, `056ca12a096898c5335de284432122c69362c515`, `c65ed298e29bb105538a930996778d94510031ac`, `b8666100165a82b9f2c20df7e5434461be4f8b44`.
- Local formatter, focused Flutter tests/analyzer, and live browser/gated-access checks remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md`, and `docs/history/VALIDATION_LOG.md`.

### Hugging Face gated WebView scrolling and access retry — 2026-11-16 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The gated-only WebView now explicitly receives pointer gestures for page scrolling and is sized against the current desktop viewport, with page-load progress feedback.
- Source commits: `707e436029cb9356a6de52921c089ef8313bf71d`, `db1f17cea4f49362abef2762ce4aff64cee004d8`, `f705361ff2dbb67b6af901343ced3b3033aa4e19`, `ae767d6de5b359fb4d037269eac4905b82348545`, `e55efe47ac7af853819c5b9c1d906d6bc216a14f`.
- The primary dialog action now says `Check access & continue`; it retries the exact pinned package and relies on Hugging Face's authorization result. It does not accept terms or grant access.
- The dialog and access-denied feedback require the same Hugging Face account as the MYAGENT connection and explain that manual requests may remain pending for owner approval.
- Local formatter, analyzer, focused Flutter tests and live gated-flow checks remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md` and `docs/history/VALIDATION_LOG.md`.

### Hugging Face header connection toggle — 2026-11-16 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Consolidated Hugging Face connection management into one `Connect` / `Disconnect` button beside the Discovery library selector; only visible when Hugging Face is selected.
- Removed the descriptive access/token instructions and duplicate inline connection controls. Active operations show a spinner and disable the button.
- OAuth external-browser authorization, callback/token exchange, secure storage and pending-download continuation are unchanged.
- Local formatter, Flutter analyzer/tests, and manual UI verification remain pending. See `docs/history/VALIDATION_LOG.md` and `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.

### Hugging Face gated-only WebView scope and regression policy — 2026-11-16

- Centralized the decision in `ModelCatalogPresentation.requiresHuggingFaceGateReview`: only an explicit boolean `gated: true` opens the in-app licence/access WebView. `forceGatePrompt` cannot override this metadata gate, so public or malformed/unknown catalog records do not open the WebView.
- Centralized HTTPS Hugging Face host validation and added pure regression tests for explicit gated metadata, malformed/missing flags, HTTPS enforcement, and lookalike/non-Hugging-Face hosts.
- Source commits: `7e8c137f9c802f86de82ce5252f033a168a16f37`, `c31054a1253665ee4fe5e7e26f85fcb12bec5665`, `d1954c00d65fe8f02a2b6e3e55bb27f115238e27`, `323e8aa9414ff2de21fbb4ebbdb961da09affcb6`, `55939788151c4c284eee7bf44736c8c3b79fe163`. Documentation/validation records updated separately. Local formatter, Flutter tests/analyzer, and live gated repository checks remain pending; no PASS is claimed.

### Hugging Face gated-model licence WebView — 2026-11-16 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Embedded the exact Hugging Face model page in the gated-access dialog. It is invoked only when catalog metadata says `gated: true`; public model downloads retain their existing flow and do not instantiate a WebView.
- Embedded navigation is HTTPS-only and limited to Hugging Face domains. An external-browser fallback remains for sign-in/identity-provider compatibility.
- OAuth PKCE and the external-browser + loopback token callback are unchanged; the WebView does not receive or handle OAuth tokens.
- User acceptance/request remains a human action on Hugging Face; Hub authorization remains authoritative. Manual approval may remain pending.
- Desktop formatter, focused Flutter tests/analyzer, and live gated-access checks remain pending. No PASS is claimed; see `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md` and `docs/history/VALIDATION_LOG.md`.

### OAuth diagnostic source repair — 2026-11-16

A malformed diagnostic edit caused a Dart compilation failure. The Desktop service file has been restored from the last known-good snapshot and the redacted character-class diagnostic reapplied in a bounded edit. Corrected source commit: `8ea3bdc0a0790628e1cee7604e5acc170772f8db`. Local formatting and focused Flutter tests are pending; do not treat this correction as validated until those checks pass.

### Hugging Face OAuth invalid-character diagnostics — 2026-11-16 (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- The 573-character HTTP-200 token is no longer rejected due to the former 512-character ceiling. Its expected `hf_` prefix and bounded length pass, but the current URL-safe character allowlist still rejects it.
- Desktop now reports only counts of ASCII punctuation, whitespace and non-ASCII code points, without exposing token values or characters.
- Source/test commits: `ab473725c4cef5b534b02fcd487450e09ae0364e`, `1567e40e2d7740af8700f47849a832da1713aa09`. Local formatter/test validation and live OAuth confirmation are pending.

### Hugging Face OAuth 573-character token compatibility — 2026-11-16 (FOCUSED TESTS PASS; FORMAT CHECK + LIVE OAUTH PENDING)

- Developer-reported Backend focused tests: **69 passed, 20 subtests passed in 1.51s**.
- Developer-reported Desktop focused Flutter test: **58 passed**.
- The Dart formatter clean-check and live Connect Hugging Face attempt remain pending. Exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`.

### Hugging Face OAuth HTTP-200 response diagnostics — 2026-11-16 (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- When Hugging Face returns HTTP 200 but Desktop cannot validate the access token, the error now includes only safe response-shape metadata: JSON shape, bounded field names, token type/prefix category and token length. Response values, token contents, authorization codes and descriptions are never included.
- Added regressions for missing access_token field reporting and for ensuring malformed token values are not exposed.
- Source commit: 82695721d50845686e639f5a424ee72819df6820; regression commit: 02e034dbf4ab675153a877649059ec122ec15a03.
- Hugging Face's OAuth docs show access tokens in the hf_oauth_… family, which is compatible with the existing hf_… validation pattern. The live response shape remains unknown until the developer shares the new redacted diagnostic suffix. See docs/history/VALIDATION_LOG.md.

### Hugging Face OAuth token-exchange diagnostics — 2026-11-16 (SOURCE + REGRESSIONS COMMITTED; VALIDATION PENDING)

- Token-exchange failures now expose only a bounded OAuth error code and HTTP status; upstream descriptions and credential material are not surfaced. HTTP 200 responses without a valid access token have a distinct safe error.
- Regression tests cover `invalid_client` without leaking the response description and malformed successful token responses.
- The Hugging Face OAuth Application must be public (Client Secret removed); the native Desktop client uses PKCE and does not embed a secret.
- Source/test commits: `90a123848f055dc7ebc1bf2d9ac3fa90748a1ed1`, `3a1f367198846aa0ba5f539ec28da37d5bd21734`.
- Local validation is pending. The live token-exchange root cause is not yet confirmed. See `docs/history/VALIDATION_LOG.md`.



### CU-A Evidence Store recovery journal hardening — focused validation passed (2026-11-15; DEVELOPER-REPORTED)

- Recovery journal reads use bounded no-follow regular-file access; FIFO, symlink and oversized-journal rejection regressions are included.
- Developer-reported focused Backend validation: **58 passed, 14 subtests passed in 0.30s** across Evidence Store, postcondition capture, verifier and finalizer suites.
- Focused validation only. Live macOS/TCC responsible-process attribution and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED. See `docs/history/VALIDATION_LOG.md`.


### CU-A fail-closed exception-boundary validation — 2026-11-15

- Unexpected ordinary exceptions at the macOS adapter observation and evidence persistence boundaries now produce explicit unverified outcomes; focused regression tests cover both boundaries.
- Developer-reported local Backend validation: **49 passed, 14 subtests passed in 0.32s** across evidence store, postcondition capture, verifier and finalizer suites. Targeted `compileall` for the three affected modules completed without reported errors.
- This is focused local validation only, not full CU-A acceptance. Live macOS/TCC responsible-process attribution and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED.
- All ADR-080 E2E tests remain deferred until the complete contract implementation is finished. See `docs/history/VALIDATION_LOG.md` for exact commands and scope.


### CU-A native AX process-identity binding — 2026-11-15 (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Task postcondition capture now validates the AX application element PID and, for a frontmost target, the AX focused-window element PID against the exact resolved target process. Failures/mismatches return unavailable.
- Added a focused regression assertion. Local pytest, Swift type-check and compileall are pending; no PASS is claimed.
- This does not prove TCC responsible-process attribution, which still requires live Debug-build macOS diagnostics. CU-A remains PARTIAL; CU-B remains BLOCKED. E2E remains deferred to the final ADR-080 gate.

### CU-A native AX process-identity binding — focused validation completed (2026-11-15; DEVELOPER-REPORTED)

- Focused Backend regression suites: **24 passed, 1 skipped in 0.07s**.
- Swift native helper type-check completed without reported errors.
- Targeted Python compileall for the observer and adapter completed without reported errors.
- This closes only the focused local validation gate for AX application/focused-window PID binding. It does not prove live TCC responsible-process attribution or full ADR-080 acceptance. The terminal output was supplied by the developer; no local checkout SHA was supplied.
- CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies. See `docs/history/VALIDATION_LOG.md`.

### CU-A Desktop parent-cancellation reconciliation — 2026-11-15 (SOURCE COMMITTED; VALIDATION PENDING)

- Desktop parent Request cancellation now has three explicit outcomes: confirmed cancellation, exact-Request already-terminal, and unresolved.
- Prompt cleanup and polling shutdown occur only for confirmed cancellation or a validated terminal status read for the same Request ID. Unavailable/mismatched/non-terminal status preserves context.
- Source/test commits: a4561681d1dbc36e5fbd4e5df94e5f5ddbf37737, 172a15f61d3cd71aaf8bc3b40e404bc6575e8f88, 871949513472223e29e7526e5a8cfa9f37fe8296.
- Focused Flutter tests and Dart formatter check are pending; CU-A remains PARTIAL and CU-B remains BLOCKED. See the canonical contract and Validation Log.


### CU-A Desktop parent-cancellation reconciliation — focused tests passed (2026-11-15; DEVELOPER-REPORTED)

- From `desktop/`, focused Flutter tests for cancellation resolution and native inference regressions: **58 passed**.
- Mocked HTTP 409 conflict logs were expected in race/unresolved scenarios; the suite ended with `All tests passed!`.
- Dart formatter check remains pending. This closes only the focused regression-test gate, not full CU-A or ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. All ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies. See `docs/history/VALIDATION_LOG.md`.

### CU-A terminal cleanup fail-closed inventory — focused tests passed (2026-11-15; DEVELOPER-REPORTED)

- Backend focused suite covering Approval Store, Operation Store, Agent Container composition, Session lifecycle and Request terminal cleanup: **82 passed, 5 subtests passed**.
- Includes fail-closed regressions for corrupt persisted approval records. Focused validation only; CU-A remains PARTIAL, CU-B remains BLOCKED and ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and dependencies. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-15 — CU-A durable Session file read hardening (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced check-then-read access for Session event ledgers and snapshots with a bounded regular-file reader using `O_NOFOLLOW`, `fstat` regular-file validation and a bounded read loop. This closes the symlink time-of-check/time-of-use gap and rejects oversized records before reading their contents.
- Added focused regressions for symlinked event ledgers, symlinked snapshots and oversized regular files.
- Source commits: `c730183f9610fa52c986bb9d828a2526bfd8d184`, `7f5f3bdd91502090c32653cde53c97554ee543ce`; test commit: `f83aaeb718a4b5fcf7f1d981f9e67991c8fdb882`.
- Local validation is pending. No PASS is claimed. Run the focused Session Store and lifecycle regression modules before treating this hardening as validated. This is not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


### CU-A durable Session bounded no-follow reads — focused tests passed (2026-11-15; DEVELOPER-REPORTED)

- Backend focused suites for Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission: **44 passed**.
- This validates symlink and oversized-file rejection for durable Session files. Focused validation only; CU-A remains PARTIAL, CU-B remains BLOCKED and ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and dependencies. See `docs/history/VALIDATION_LOG.md`.


### CU-A Session Store special-file hardening (2026-11-15; validation pending)

- Added no-follow/nonblocking regular-file checks for Session lock, snapshot and event-ledger access; event appends preflight aggregate storage bounds.
- Added FIFO lock/read/append and aggregate append-overflow regressions. Run focused Session Store/lifecycle tests before claiming validation. See docs/history/VALIDATION_LOG.md.


### CU-A Session Store special-file hardening — focused tests passed (2026-11-15; DEVELOPER-REPORTED)

- Backend focused suites for Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission: **48 passed in 0.52s**.
- Covers FIFO lock/read/append rejection and aggregate event-ledger append bounds. The lock FIFO test setup correction is committed: `0e2a8704d143d8b40e707a711fc906e6533e7046`.
- Focused validation only; CU-A remains PARTIAL, CU-B remains BLOCKED and ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies. See `docs/history/VALIDATION_LOG.md`.


### CU-A Evidence Store duplicate JSON key rejection — focused validation passed (2026-11-15; DEVELOPER-REPORTED)

- Persisted Evidence Store records and recovery journals reject duplicate JSON object keys; both parsing paths have focused regression coverage.
- Developer-reported focused Backend validation: **60 passed, 14 subtests passed in 0.36s** across evidence store, postcondition capture, verifier and finalizer suites.
- Focused validation only; CU-A remains PARTIAL, CU-B remains BLOCKED, live TCC responsible-process attribution remains unproven, and ADR-080 E2E remains deferred. See `docs/history/VALIDATION_LOG.md`.

### CU-A Evidence Store duplicate JSON key rejection — follow-up validation (2026-11-15; DEVELOPER-REPORTED)

- Latest focused Backend validation: **61 passed, 14 subtests passed in 0.30s** across Evidence Store, postcondition capture, verifier and finalizer suites. The prior run reported 60 passed, 14 subtests passed in 0.36s.
- This is focused local regression evidence only. Live macOS/TCC responsible-process attribution and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED. See `docs/history/VALIDATION_LOG.md`.


### CU-A attestation invalid-Unicode JSON rejection — focused validation passed (2026-11-15; DEVELOPER-REPORTED)

- Corrected regression fixture writes a single JSON escape for an unpaired Unicode surrogate, exercising UTF-8 canonicalization failure; fixture correction commit: `27adec39326718ba979fdf7786b1cf070e40db7d`.
- Developer-reported focused Backend validation: **44 passed, 5 subtests passed in 0.20s** across attestation store, finalizer and verifier suites.
- Focused validation only. Live macOS/TCC responsible-process attribution and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED. See `docs/history/VALIDATION_LOG.md`.


### CU-A attestation candidate Unicode-scalar validation — focused validation passed (2026-11-15; DEVELOPER-REPORTED)

- Candidate text validation now rejects strings containing unpaired Unicode surrogates before canonical digest calculation; regression fixture uses an actual surrogate via `chr(0xD800)`. Fixture correction commit: `102bca6b9a7779c17f3b523279284119cce99b86`.
- Developer-reported focused Backend validation: **45 passed, 5 subtests passed in 0.19s** across attestation store, finalizer and verifier suites.
- Focused validation only. Live macOS/TCC responsible-process attribution and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED. See `docs/history/VALIDATION_LOG.md`.

### 2026-11-16 — Local AI Hardware & Model Tuning persistence (SOURCE UPDATED; VALIDATION PENDING)

- Added explicit Save Changes/Discard changes behavior and saved/unsaved/error feedback to the Hardware & Model Tuning screen.
- Added schema-versioned per-user persistence with conservative CPU-only first-run defaults.
- Connected saved tuning to the actual local GGUF provider generation call: CPU threads, GPU offload layers, context size and response-profile token budget now flow into the existing Backend request and llama.cpp CLI mapping. Ollama is explicitly unaffected.
- Added focused persistence and resolution tests. Local Dart formatting, Flutter tests/analyzer and real GGUF inference remain pending; no PASS is claimed. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

### 2026-11-16 — Local AI Hardware Tuning validation update (DEVELOPER-REPORTED)

- Developer-reported focused Desktop test suites passed: **65 tests** across tuning settings, native inference service and ProviderPanel dynamic tests. Dart formatting was idempotent on the second run.
- `flutter analyze` reported 101 issues; the supplied output shows no error-level diagnostics, but this is not a clean analyzer result. Follow-up cleanup commits address the new settings-store and test-import diagnostics; local revalidation is pending.
- Real GGUF inference and confirmation of Backend-reported effective settings remain outstanding. See `docs/history/VALIDATION_LOG.md`.

### Hugging Face package download authentication and recovery — 2026-11-16 (SOURCE UPDATED; VALIDATION PENDING)

- Added authenticated local Desktop credential management backed by the existing platform SecretStore. The token is not returned by status APIs, written to logs, or serialized in task journals.
- Hugging Face Authorization is sent only to `huggingface.co` and stripped before signed CDN/Xet redirects.
- Added stable HTTP, timeout, network, disk-full and storage-permission error categories plus free-space preflight.
- Existing `.myagent.partial` resume files and journal recovery are retained. Ollama download/pull code was not changed.
- Focused tests and local formatter/analyzer validation are pending. No PASS is claimed; see `docs/history/VALIDATION_LOG.md`.


### 2026-11-16 — Hugging Face metadata review Keychain fallback (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Public, read-only Hugging Face metadata review proceeds without an optional token when the OS credential vault is unavailable; gated repository access remains enforced upstream.
- Package-download credential lookup remains strict. Regression coverage was added for both the public-review fallback and strict download lookup.
- The developer's initial focused Backend run reported 2 failures, 71 passes and 18 passing subtests. The fix is committed directly on `main`; focused local revalidation is pending and no PASS is claimed. See `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md` and `docs/history/VALIDATION_LOG.md`.


### 2026-11-16 — Hugging Face review stable error codes (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- The metadata review API now maps only exact, recognized upstream authentication/access codes to dedicated 401/403 responses. All other review-service failures return HTTP 502 with `HUGGING_FACE_REVIEW_FAILED`; raw exception text is not exposed as an API code.
- Added regressions for recognized auth/access mappings; the existing generic-service-failure test verifies the stable fallback.
- Developer-reported pre-fix validation: **1 failed, 74 passed, 18 subtests passed**. The follow-up is committed on `main`; local revalidation is pending and no PASS is claimed. See the protocol and Validation Log.


### 2026-11-16 — Hugging Face focused Backend validation passed (DEVELOPER-REPORTED)

- Focused Backend suite covering Hugging Face review, package download/recovery, native inference API and Ollama pull tests: **76 passed, 20 subtests passed in 1.66s**.
- This validates the focused Backend regression slice for the Keychain fallback and stable review error-code fixes. It does not claim Desktop formatting/Flutter/analyzer, live download/resume, disk-space or end-to-end GGUF validation.
- Exact command and evidence provenance are recorded in `docs/history/VALIDATION_LOG.md`.


### Hugging Face Desktop OAuth PKCE browser sign-in — 2026-11-16 (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced manual HF token entry and device-code copy/paste with public OAuth Authorization Code + PKCE (S256). Desktop opens the browser, receives the authorization code through a one-shot loopback callback, and stores the resulting access token through the authenticated Backend endpoint in the OS-native SecretStore.
- No Client Secret is embedded. The OAuth app must grant only `gated-repos` and register `http://127.0.0.1/oauth/callback`; public model access remains available without sign-in. A gated package automatically retries after successful browser approval.
- Added regressions for PKCE parameters, callback state validation, token persistence and user denial. The first developer-reported test run had 53 passes and 2 failures because Flutter Test intercepts HttpClient loopback calls; the tests now use raw loopback sockets. A subsequent rerun exposed an unsupported `Socket.shutdown()` call at compile time; this was replaced with `Socket.close()`. Latest developer-reported rerun: `flutter test test/native_inference_service_test.dart` **55 tests passed**. `flutter analyze` completed with **90 info-level diagnostics and no warnings/errors** in the supplied output. This confirms only the focused Desktop service suite; live browser OAuth, public/gated downloads, resume, SecretStore behavior on-device and end-to-end inference remain pending. Evidence is recorded in `docs/history/VALIDATION_LOG.md`.
- Details: `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, `docs/history/VALIDATION_LOG.md`.

### Hugging Face gated model licence/access UX — 2026-11-16 (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Hugging Face catalog metadata now exposes normalized gated-repository status (true, auto, manual).
- Download on gated model cards opens an in-app dialog with repository/license information, a browser link to the exact Hugging Face model page, and an explicit continue/retry action after the user submits acceptance/access request there. MYAGENT cannot accept terms on behalf of the user; manual approval may still be required.
- Access-denied package tasks preserve the pinned model details and provide an in-app review/retry action. Public model download and safe partial resume remain unchanged.
- Regression coverage added for metadata normalization and Backend/Desktop contract propagation. Local Python/Dart/Flutter validation and live gated download remain pending; no PASS claimed.
- Details: docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md, docs/desktop/LOCAL_AI_SETUP_SCREEN.md, docs/history/VALIDATION_LOG.md.


### Batch 3 — Local Apple Silicon image generation (2026-11-17; SOURCE COMMITTED, LOCAL VALIDATION PENDING)

- MLX-Gen 0.38.0 selected as the first Apple Silicon image generation engine; the adapter uses the public CLI and a pinned executable inside managed `runtimes/mlx-gen`.
- Model acquisition is integrated with the existing Local AI Setup package downloader/task manager. `package_type=mlx_image` is additive; GGUF remains the default. The existing credential store, task journal, progress, resume/cancel and managed model directory are reused. Nested file packages support pinned LFS SHA-256 and Git blob SHA-1 verification.
- Added image model inventory, exact revision activation and text-to-image generation endpoints. Activation is only declared capability evidence; successful local generation registers the exact model/runtime pair as verified.
- Generation runs with network/offline flags, bounded dimensions/prompt, serial concurrency and timeout cleanup. The resulting image is a transient ChatAssetManager asset until explicit save.
- Runtime installation, local Backend/Desktop validation, actual Apple Silicon generation and saved-asset reload are still pending. Desktop service bindings now expose shared image package download, inventory, exact revision activation and transient generation. The visible Local AI Setup catalog remains GGUF-focused; image model discovery/file-list/activation presentation and unified Chat orchestration remain future work.
- See `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`, ADR-085, roadmap Batch 3 and `docs/history/VALIDATION_LOG.md`. No acceptance PASS claimed.

## 2026-11-17 — Batch 4 Image Editing (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Extended the pinned local MLX-Gen adapter and authenticated API with capability-gated image-to-image editing and optional inpainting.
- Source/mask inputs are request-bound opaque ChatAssetManager IDs. The original source remains intact; every successful edit produces a distinct transient generated asset with source lineage. Existing explicit save is still required for durable persistence.
- Inpainting is enabled only when the exact selected model's capability JSON explicitly advertises mask support. Image-to-image modes are selected from the model's declared capability response; no model-name inference or fallback.
- Focused regression source was added for task/mode/mask parsing, capability-registry evidence merging and Desktop service request handling. Local validation and real Apple Silicon visual QA remain pending.
- Details: docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md, docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md, docs/history/VALIDATION_LOG.md.

### Batch 6 — Desktop Flutter validation update (2026-11-17; DEVELOPER-REPORTED)

- Focused image/chat/native-inference Flutter tests passed **102/102**.
- Full Desktop `flutter test` passed **603/603** after commit `c3cd7000d5c24f3a55e77f2e0fb5f8be15e9d916`.
- The generated-image timeline test now verifies distinct keys for the image card and its inner Image. This closes the current Flutter test-suite gate only.
- Flutter formatter/analyzer follow-up, full Backend validation, and real Apple Silicon model/performance/offline/full-chat acceptance remain pending. Batch 6 is not yet accepted.
- Evidence: `docs/history/VALIDATION_LOG.md`; procedure: `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.


### Batch 6 — Full Desktop test and formatter check (2026-11-17; DEVELOPER-REPORTED)

- Fresh full Desktop `flutter test`: **603/603 passed**.
- `dart format --output=none --set-exit-if-changed lib test` reported that **101 of 118 files would change**. This is a dry-run finding, not evidence that files were modified; formatter gate remains open. No broad formatting patch was applied.
- The command sequence included a harmless `cd desktop` failure because the shell was already in that directory; subsequent commands ran from the correct location.
- Latest analyzer evidence remains **110 info, 0 warning, 0 error** from the previous supplied run.
- Full test gate is passed; Batch 6 remains open pending scoped formatting/analyzer review and real Apple Silicon MLX/hardware/end-to-end acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Desktop analyzer triage and image dropdown deprecation fix (LOCAL REVALIDATION PENDING)

- Developer-provided full analyzer output: 110 info diagnostics, zero warnings and zero errors. Remaining informational findings were triaged by scope; only the two deprecated dropdown value properties in the image-chat controls were changed in this slice.
- Migrated image model/task dropdowns to `initialValue` while using selection-sensitive keys to preserve parent-driven updates; added a widget regression for externally changed model/task selections.
- Source commits: `5819a21bdab18b9734aec9ad0d0eae33f48ddbaf`, `b802cd98a83c2ab7699e78e22f2e576649de2fcc`. Post-change local analyzer and widget-test evidence is pending.
- Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and complete device/end-to-end acceptance.

## 2026-11-17 — Follow-up local validation (formatter pending)

- Developer-reported focused image-chat widget test: **3 passed**.
- Full Desktop analyzer: **108 info diagnostics**, no warning/error diagnostics shown; two deprecated dropdown diagnostics disappeared after the migration. Analyzer is not lint-clean.
- Formatter check found `test/unified_image_chat_controls_test.dart` would change (1 of 2 files); because `--output=none` was used, no formatting was applied. Formatter gate remains pending.
- Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and full device/end-to-end acceptance.

## 2026-11-17 — Focused formatter validation PASS

- Developer formatted the image-chat widget test and reran the scoped check-only formatter command; result: 2 files, 0 changed (PASS).
- The formatting edit is currently local only; its exact diff must be reviewed and synchronized to main before considering the repository source formatted. Focused widget test: 3 passed. Full analyzer: 108 info diagnostics, no warnings/errors shown.
- Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and full device/end-to-end acceptance.

- The reviewed formatting-only diff for `desktop/test/unified_image_chat_controls_test.dart` is now synchronized to `main` (`181c319216a84405079cd9b31e10df0d2fe0e647`).

## 2026-11-17 — Targeted image-chat analyzer cleanup committed; local revalidation pending

- Developer-reported analyzer output on `28e206c39`: 108 infos, zero warnings/errors. Applied behavior-preserving collection/string cleanups to the Chat image asset service and removed one redundant import from its focused test.
- Commits: `b7daa86ab78ce334d783e7c908c410c25dcc81f6`, `0efc1733e38806179897517219e482e4bab0c7c1`.
- Pull and locally rerun `flutter analyze --no-pub` plus `flutter test test/chat_image_asset_service_test.dart`; these new commits are not yet locally validated. Other analyzer findings remain out of scope. Batch 6 remains OPEN / NOT ACCEPTED.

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


### Provider panel local-detail layout (2026-11-17; LOCAL REVALIDATION PENDING)

- Local GGUF/Ollama provider detail content is now vertically scrollable within the existing content pane to avoid RenderFlex overflow in short viewports.
- Added a widget regression assertion that selecting a local provider produces no rendering exception.
- Commits: `4ff667e12403d4d445b8884be605fdbb4a69d69d`, `ba66c09004e8d57e11f17e391e1c6f998224827c`, `2a6c9c3dea2c5329d81d4f6aac7f71c5c71206ae`, `0a97c8528828fa62de54933a004dbf6485bf4984`.
- The developer's pre-fix isolated run exposed a 169 px overflow; post-fix local test rerun remains pending. No PASS is claimed. See `docs/history/VALIDATION_LOG.md`.


### Provider panel focused validation (2026-11-17; DEVELOPER-REPORTED)

- Isolated `provider_panel_dynamic_test.dart`: **7/7 passed** after pulling `dcdc36182`.
- Focused four-file provider/chat regression suite: **28/28 passed**.
- The local GGUF/mmproj detail test now completes without the previously observed RenderFlex overflow.
- This closes only the focused regression gate; full Desktop, analyzer/formatter and platform/device acceptance remain separate. See `docs/history/VALIDATION_LOG.md`.


### Current validation follow-up — Chat model picker test (2026-11-17)

- Latest developer-run focused eight-file Flutter suite: 43 passed, 1 failed. Failure was a Flutter test API finder-type mismatch: `scrollUntilVisible` requires a `Scrollable` finder, not the keyed `ListView` finder.
- Test-only correction committed on `main`: `f3e482fe33c75181d95ebf9f67d12468769e04b2`. The test now finds the `Scrollable` descendant of the picker ListView.
- Focused suite rerun is pending. No PASS is claimed for this correction.


## 2026-11-17 — Model-picker lazy-list assertion follow-up (REVALIDATION PENDING)

- Developer's latest focused eight-file Flutter run: **44 passed, 1 failed**. The prior Scrollable finder type error is resolved; the remaining test incorrectly expected several off-screen lazy-list headings to stay mounted after scrolling past them.
- Updated the test to assert each heading immediately after it becomes visible. Production code is unchanged.
- Test-only commit: b44190494f9919987e8fe365749a5daec948ec05.
- Pull latest main and rerun the focused eight-file suite. No PASS is claimed until the new local output confirms it. See docs/history/VALIDATION_LOG.md.


## 2026-11-17 — Focused Chat/provider regression suite PASS (DEVELOPER-REPORTED)

- Developer pulled `main` through commit `d57f01a43` and ran the focused eight-file Flutter regression command from `desktop/`.
- Exact result: **45/45 tests passed** (`00:05 +45: All tests passed!`). The model-picker lazy-list test now passes along with the ChatModelRouter, image-generation controls, Vision provider, cancellation, provider panel, attachment policy, and provider-definition service tests.
- The 22-package newer-version notice was informational; no dependency upgrades were performed.
- This closes only the focused eight-file regression gate. It is not evidence of a full Desktop suite, analyzer/formatter pass, or platform/device acceptance.
- Next validation: run the scoped Flutter analyzer command recorded in the project context. Formatter status for `provider_panel.dart` and `provider_panel_dynamic_test.dart` remains independently pending.

## Latest validation pointer — 2026-11-17

- Chat/provider focused regression: developer-reported 45/45 pass.
- Scoped analyzer review identified 17 info-only style diagnostics and no warnings/errors; narrow cleanups are committed, with post-edit analyzer pending.
- Scoped Dart formatting remains pending for the Provider panel source and dynamic test. See `docs/00_PROJECT_CONTEXT.md` and `docs/history/VALIDATION_LOG.md`.

## Latest validation pointer — 2026-11-17

- Follow-up Dart collection-syntax corrections are committed after the developer reported 5 warnings and 2 info diagnostics; rerun of the scoped analyzer is pending.
- The focused 45/45 Chat/provider test result predates these latest corrections. Formatter gate remains open. See `docs/00_PROJECT_CONTEXT.md` and `docs/history/VALIDATION_LOG.md`.

## Latest validation pointer — 2026-11-17

- The sole remaining scoped analyzer info (`use_null_aware_elements` in `provider_panel.dart`) was corrected on `main`. Post-change analyzer, focused tests, and formatting are pending; see `docs/00_PROJECT_CONTEXT.md` and `docs/history/VALIDATION_LOG.md`.

## Latest validation pointer — 2026-11-17

- `provider_panel.dart` now uses null-aware map value syntax for optional GGUF `mmproj_path` after the analyzer's `use_null_aware_elements` info diagnostic (commit `9874cbc7ccb7fffc40676107441b6237a6dddf5`). Post-change analyzer, focused tests, and formatting remain pending; see `docs/00_PROJECT_CONTEXT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Managed Vision-projector package association correction (LOCAL VALIDATION PENDING)

- Fixed Add Local AI Providers pairing to consume the managed inventory's `package_model_ids` for completed-package projectors, including projectors nested below the package root. Desktop enables selection only for exactly one matching runnable main GGUF; ambiguous/empty associations remain fail-closed, with strict adjacent-file fallback for loose projectors.
- Added a Widget regression whose projector is nested separately from the main GGUF and is paired through package metadata.
- Commits: implementation `dab34e6a93390996c2ad17d72b05456d43381be3`; regression `fe316be9e755b2f0fbfcbc915a69cf0c1b08b363`; Desktop docs `436203f9ad89a87c75c9c72f23b4a7dc8799db96`; protocol `fbb6b0f8af829e316df58eb09c2baf1f82ef260e`; validation log `7dc9628d90914243261d985dc2b509786aa8dbac`; changelog `9f3cbc5d5ec15a9e311866ced2170fba9e59b161`.
- The developer's 10/10 focused Flutter result predates this correction. Re-run the focused suite on the new main revision; no post-change PASS is claimed.

## 2026-11-18 — Nested managed GGUF Vision projector support (LOCAL VALIDATION PENDING)

- Developer's latest local focused Flutter result on `b2b4a5e63ca4ab3bb606a6f58bd56f4ecf458587`: **9 passed, 1 failed**. The failing assertion found no created Provider payload after selecting a nested package projector.
- Root cause was a cross-layer contract mismatch: picker pairing used package association metadata, while Desktop Provider creation and Backend Vision inference still required a projector adjacent to the main model file.
- Desktop now resolves the unique non-empty regular projector recursively within the main model package, rejects symlinks and paths outside the package directory, and validates explicitly selected projectors against that same resolver. Backend Vision inference now performs equivalent recursive package-scoped discovery with symlink pruning, containment and file-size/readability checks.
- Added regressions for nested projector Provider creation and Backend Vision runtime discovery; updated Desktop, Backend and Chat protocol documentation.
- Source/test commits: `342b6b47a0e27452db4d27d4f8e4685efa0503f7`, `44426e80af698abf4ed5d6440d732b7d0d2feb5a`, `06323d3ac95a94edcfff3a93e2d226ad27664f85`, `a394db0174ac3640f502e99470d5dc0af8b84ab2`, `1faa1a6d1b1509d23e0bb731f86a765057516857`, `c4d0443e2859ca87c9ecb9b5225097f53a4446f4`, `fd042a2a5ef214f6d062db5ec2bd4e24080a22e8`, `13c636065850828928b8c0157c1af6a2b74bb149`. Contract documentation commits are listed in the changelog and Validation Log.
- No post-correction Flutter/Backend PASS, analyzer/formatter PASS, full-suite acceptance, visual QA or real-model inference is claimed.
- Follow-up hardening excludes symlink projector files in Backend discovery and adds regressions for nested-projector Provider enrichment and the picker row's enabled state. Commits: `b100944250bb270f1441ed4fd96a2ffb0f0e7dad`, `2ed5fc741783b97a661fa363d228386300439490`, `dcb320c7c8e5831291ff034f292724e4ebbc190b`.
- Final review also preserves the inventory-selected projector path spelling while validating its resolved in-package target, and adds Desktop regressions for nested-projector Provider creation and list-time Vision capability enrichment. Latest related commits: `b7b496406841cb297be0b540681db1e214f48ed1`, `9b7a164f72cc11e754dc275fca3ac1f50afd3f85`, `4fa1e1518d52b9328e911b031beb7b303424064`.
- Final protocol wording sync: loose-projector fallback is documented as the same strict recursive package-scoped lookup (`b134e9b5801efe37e554648f961211c4d99ab7e6`).
- Desktop regression test trailing-whitespace cleanup: `a69263bf3b98c3ae32aa11b48d89710fda6fcccf`.


## 2026-11-18 — Chat Text/Vision role-independence focused validation

- Developer reported a successful local focused Flutter run: **105/105 tests passed** on pulled main revision prefix `d74bf0bc3`.
- The selected five targets cover chat model routing, provider-panel widgets, provider definitions, GGUF artifact policy and native inference service. This is not a full-suite/analyzer/formatter/visual-QA or real-inference claim.
- Evidence is recorded in `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Specialty tabs in Chat and local Provider model pickers

- Both model pickers now place specialty navigation in a horizontal, scrollable TabBar. Only candidates for the active specialty are rendered; search remains available.
- Added focused Widget regressions for tab switching and specialty isolation. Local Flutter tests, Dart formatting, analyzer and macOS visual QA remain pending; no PASS is claimed.
- Details: `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`; validation: `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Repair malformed GGUF family matcher

- Developer macOS build exposed a syntax error in `ProviderDefinitionService.isProjectorForModelFamily`: a replacement had truncated a RegExp expression and merged the following method documentation into the string literal.
- Replaced the damaged method with a complete fail-closed filename-family matcher and added direct regression coverage: `dolphin3-ollama.gguf` must not pair with `mmproj-Qwen3.8-27B-F16.gguf`; matching Qwen3.8 names must pair.
- Repair commit: `a6e5ddcfe0d292ad16023cbab707bd04237f437f`; regression test commit: `8d57cecc1459a88e5dbe687f87840e871c4fe3cf`.
- **Local verification remains pending.** Please pull `main`, run focused Flutter tests and `flutter run -d macos`; no build/test PASS is claimed from this environment.


## 2026-11-18 — Chat Vision specialty Widget test navigation correction (LOCAL REVALIDATION PENDING)

- Developer-reported run failed because the test searched for a Vision-specialty row while Text was active. The test now switches to Image understanding before locating/selecting the Vision row; Production code is unchanged.
- Test-only commit: `f66bd44356096109fb314c34020afba7979c10df`. Rerun evidence and next commands: `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Chat picker test compile correction (LOCAL REVALIDATION PENDING)

- Restored the `pickerList` finder used by subsequent speech-specialty scrolling assertions; the preceding test refactor had removed its declaration, causing a Dart compile error. Production code is unchanged.
- Test-only commit: `24ee8e83ac29cef7bd064b4782ec92ae088dad7b`. Rerun evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Selected Chat chip assertion disambiguation (LOCAL REVALIDATION PENDING)

- The selected Text chip intentionally renders the same phrase as both specialty label and task-role summary; the prior `findsOneWidget` text assertion was invalid. The test now inspects the keyed chip's specialty/task-role fields. Test-only commit: `517076149cde6d86277557e06ccc3b9909014d1e`; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Chat picker Speech test navigation correction (LOCAL REVALIDATION PENDING)

- The Speech regression had assumed specialty content was stacked in one scrollable list. The vertical picker mounts only its active specialty; the test now switches explicitly to `stt` and `tts` before checking their content. Test-only commit: `8946628c860642168548b69ac9fc950ae9ec93d0`; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Chat model picker focused validation PASS (DEVELOPER-REPORTED)

- On revision `e6fe8495362110cadf723f3c1a83765131813291`, the developer's four-target Flutter suite passed **21/21 tests** and the scoped analyzer across six related paths reported **No issues found**.
- The test suite covers Chat model routing, image-generation controls, Agent Home Provider selection and unified image-chat controls. The Speech specialty test file was formatted; a separate formatter check-only result was not supplied.
- This is focused test/analyzer evidence only; full Desktop, macOS visual QA and real local inference acceptance remain separate. Details: `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Sent Chat image presentation update (LOCAL VALIDATION PENDING)

- User-attached images render directly in the active Chat timeline, outside the message bubble/card; any user-authored prompt remains in its own bubble. Composer preview styling is unchanged.
- Image submission now requires an explicit user-authored prompt; the automatic Persian image-analysis fallback was removed.
- ConversationTimeline Widget regression coverage was added. Local formatter, focused test, scoped analyzer and macOS visual acceptance remain pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Selected Chat chip semantics test matcher follow-up

- Developer-reported rerun on `2746fa38c` failed only at the exact-string semantics label finder. Updated the test to use a regex finder for the composed Flutter semantics label, retaining direct keyed-chip specialty/task-role assertions.
- Test-only commit: `46f5fd3b224c78baa6531a6869e323e8b6ef36e3`. Formatter, focused test and scoped analyzer revalidation remain pending; no PASS is claimed and production behavior is unchanged.


### Selected Chat model chip semantics correction — 2026-11-18

The regex finder still found no semantics node on the developer's rerun, so the issue was not merely label matching. Updated `ChatModelChip` to create an explicit semantics container and explicit child nodes, keeping the chip label/selected state distinct from the nested remove button. Restored exact accessible-label matching in the Widget test. Production commit: `ff1b98ec0f6f6e769a69c287be10c0c08cf29027`; local formatter/test/analyzer rerun pending, no PASS claimed.


### Chat chip semantics test follow-up — 2026-11-18

The `find.bySemanticsLabel` finder continued to return zero matches on `987f621c5`. The Widget regression now verifies the keyed chip's own `Semantics` widget configuration directly: exact label, explicit container and explicit child nodes. Also fixed the informational scoped analyzer lint in `main.dart` using interpolation. Local formatter/test/analyzer rerun pending; no PASS claimed.


### Chat chip semantics property access correction — 2026-11-18

The latest developer run found that Flutter's `Semantics` widget does not expose a direct `label` getter. The test now reads `Semantics.properties.label`; container and explicit child-node assertions remain. Local test/analyzer rerun pending; no PASS claimed.


## 2026-11-19 — Selected Chat chip remove-overlay alignment

- The developer-reported focused Widget test exposed a 4 logical-pixel miss in the hover remove-control's upper-right alignment assertion. The overlay is now shifted outward by 8 logical pixels; model selection and removal behavior are unchanged.
- Production commit: `35c6948af8df237a913ed7134a628c1183bfbfc2`. Validation remains pending until the developer reruns the formatter, focused Flutter test and scoped analyzer. Details: `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Selected Chat chip identifier assertion scope

- The developer's rerun passed the remove-overlay alignment assertion, then exposed an over-broad screen-global negative text assertion: the Provider's configured display name was still present outside the selected Composer rail. The regression now scopes both raw repository identifier and projector filename checks to the selected rail.
- Test-only commit: `abd540ee471901d43f76ea984a699d376d09b296`. Local revalidation remains pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Chat model picker SemanticsHandle teardown correction (LOCAL REVALIDATION PENDING)

- Developer-reported focused Flutter test on `1896901dd` passed its preceding assertions and reached `00:02 +10 -1`, then failed at teardown because a `SemanticsHandle` remained active.
- The test directly inspects the selected chip's `Semantics` widget properties and does not query the generated semantics tree. Removed the unnecessary `tester.ensureSemantics()` handle and its teardown callback; no production UI behavior changed.
- Test-only commit: `4ed920d5a797f484e22acdf6dd03907cc0a9cec1`. Formatter, focused test and scoped analyzer rerun remain pending; no PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Local model package import hardening follow-up

- Generic local file/folder import now publishes the completed package with one directory rename, keeps the package marker separate from user files, moves extraction I/O off the async request loop, checks free disk space before expansion, and rejects incomplete/tampered inventory entries. Folder import is currently enabled only on macOS; the action is disabled on other desktop platforms.
- Latest source commit: `5e5320a12028c3e112db2d42569bdccd6aa48745`. Local Backend/Flutter tests, formatter/analyzer and macOS visual QA remain pending; no PASS is claimed.

---

## 2026-11-19 — Local package GGUF/projector inventory follow-up

- Imported local packages now associate inspected nested GGUF main models with their package-scoped projector sidecars. The inventory API returns bounded package summaries rather than full per-file manifests.
- Latest source commit: `d37057a0ea6bc417cc39ae6ae6c72907d0081b64`. Developer-local validation remains pending; no PASS is claimed.

---

## 2026-11-19 — Repair duplicated NativeInferenceService tail (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

- Developer-local focused Flutter test exposed a Dart parser failure in `desktop/lib/services/native_inference_service.dart`. Inspection found the valid `NativeInferenceService` class ending at line 2867 followed by two accidentally duplicated orphan tails; the malformed repeated UUID-regex fragment caused the parser cascade and made `_managedModelStorageChannel` appear undefined.
- Removed only the duplicated content after the complete class closing brace. The service now contains one class, one Computer Use output contract and the in-class model-storage channel/bridge methods.
- Source correction commit: `57667c486aebf93d509174a760f985b3120c0797`.
- The developer must pull this commit and rerun focused tests, analyzer, formatter and macOS build. The sandboxed external-volume import remains unverified; no PASS is claimed.


## 2026-11-19 — Managed model storage sandbox focused Flutter tests PASS

- Developer pulled `main` through `0e9df9b41f65d01bd0b60fffead05889e449950a` and ran `flutter test test/native_inference_service_test.dart test/macos_permission_manifest_test.dart` from `desktop/`.
- Exact terminal result: **78 tests passed** (`00:00 +78: All tests passed!`). The test-only fix initializes `TestWidgetsFlutterBinding` before MethodChannel messenger access.
- This closes the focused two-file test gate only. Analyzer, formatter, macOS debug build, visual QA and real import from the external managed model volume remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Canonical managed model-root path correction

- Fixed macOS canonical path handling for managed local image-folder discovery/activation and added a parent-directory alias regression test.
- Initial developer-local focused validation exposed this issue and Ruff findings. Corrective commits are on `main`; the focused Backend suite and Ruff must be rerun before acceptance. See `docs/history/VALIDATION_LOG.md`.



## 2026-11-19 — Unified local model inventory and automatic Local Provider registration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Downloaded Models now uses one card list for managed GGUF, imported local packages, manually copied folders and MLX image models. Image generation is a card specialty, not a separate inventory category.
- Backend automatically reconciles discovered managed model artifacts into metadata-only Local Provider definitions using canonical path identity. Specialty metadata is shown in cards and Local Providers; entries remain disabled/runtime-unverified until a task-specific runtime adapter is verified.
- Eligible MLX image models retain the existing explicit Prepare/Activate path. No unsupported model is claimed runnable, and discovery does not modify model files.
- Source is committed on main under ADR-090. Local Backend/Flutter validation, formatter/analyzer, macOS visual QA and real FLUX generation/editing remain pending. See docs/history/VALIDATION_LOG.md.

- The generic Provider API also blocks enabling or editing managed entries while their runtime remains unverified; metadata discovery cannot be used to bypass runtime admission.


## 2026-11-19 — Unified local model inventory validation status

- Developer-reported Backend focused suite: **86/86 tests passed**; compileall completed cleanly; scoped Ruff returned **All checks passed!** after final import-spacing correction `6b31f0f1a2a996b10bc1dd32d1f77f4cd82a25c3`.
- Focused Provider-panel Flutter Widget test: **10/10 passed**.
- Scoped Flutter analyzer has no errors, but 2 warnings and 4 infos remain. Dart formatter check-only reported three files needing formatting and did not write changes. These Desktop quality gates are not yet clean.
- Full Desktop suite, macOS visual QA and real FLUX runtime acceptance remain pending. Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Desktop formatter/analyzer status

- Developer formatted the three unified local inventory Desktop files; check-only formatter rerun reported **3 files, 0 changed**.
- Scoped analyzer: **0 errors, 2 warnings, 15 infos**. Unused image-generation fields and style/maintainability infos remain. Formatted local changes have not yet been synchronized to `main`; rerun focused Provider-panel Widget test after formatting. Full Desktop suite, macOS visual QA and real FLUX runtime acceptance remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-20 — Local Provider registration correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected ADR-090's unwanted automatic Provider registration. Model discovery is now read-only with respect to ProviderRegistry; specialty metadata is attached to inventory entries only.
- Legacy auto-discovered managed metadata is filtered from the Providers API. Add Local AI Providers merges GGUF/Ollama, imported packages, copied folders and MLX image inventory; unknown specialties are explicit, and unsupported runtime candidates remain non-selectable.
- ADR-091 and local lifecycle/Desktop contracts record the corrected boundary. Backend/Flutter validation and macOS UI acceptance remain pending; do not treat this source commit as a validation PASS.
