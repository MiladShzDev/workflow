## 2026-12-12 — Batch F ComfyUI model-family-neutral execution composition (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/comfyui_workflow_execution.py` to compose the immutable workflow catalog, measured node-package closure, live node inventory, managed-artifact resolver, typed compiler and bounded execution API. Each invocation selects an exact application-owned template ID/version; caller workflow JSON is not accepted. The service re-verifies package closure, live socket schemas and managed artifact digests before compilation, then checks output node identity and image/video task kind after execution. This is the shared model-family-neutral execution pipeline for image and video templates.

Production family templates/package records, ComfyUI process supervision and OS isolation, UMRP-bound package acquisition/installation, Driver/Provider/API/Chat registration and model-backed qualification remain pending. Developer-local validation is pending; no PASS is claimed.

## 2026-12-12 — Batch F ComfyUI execution transport hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The compiled-workflow execution transport now requires an injected process-shared execution lease in addition to the process-ownership verifier. The lease serializes all MYAGENT clients that share one ComfyUI process, preventing the global ComfyUI interrupt endpoint from racing another MYAGENT workflow. Execution uses an end-to-end asyncio deadline, interrupts submitted work on cancellation/failure, rejects completed error histories immediately, and validates the exact declared output-node set. Focused regression coverage was updated. This remains a transport component, not a registered image/video Driver; local validation is pending.

## 2026-12-12 — Batch F ComfyUI bounded execution API transport (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ADR-144 Batch F now includes a bounded ComfyUI execution transport in `backend/agent/inference/comfyui_execution_api.py`. It accepts only compiler-produced workflow values, checks a caller-supplied MYAGENT process-ownership predicate before every request, restricts transport to numeric loopback, and limits requests to prompt submission, exact prompt history, interruption and output retrieval. It serializes executions per client, bounds graph/response/output sizes, binds retrieved outputs to declared output nodes, rejects path traversal and validates media signatures plus SHA-256. Focused tests are in `backend/tests/test_comfyui_execution_api.py`.

This is a source increment only. Process supervision, isolated Custom Node installation/execution, production workflow/package catalogs, image/video Driver and API/Chat composition, exact model-family/host qualification and model-backed acceptance remain unimplemented. Local validation is pending; no PASS is claimed.

## 2026-12-12 — ADR-146 ComfyUI verified node-package inventory focused local validation PASS

- Developer-reported macOS validation after syncing the package-verifier increment to `main`. GitHub `main` at documentation time is `0a862006f0a68f03d477e037b3251d91cd9cfbc2`; the submitted command transcript did not include the local `git rev-parse HEAD` output, so the exact local checkout SHA was not independently echoed.
- From `backend/`, `python -m unittest discover -s tests -p 'test_comfyui_*.py'`: **80/80 tests passed** (`Ran 80 tests in 0.060s; OK`).
- Scoped Ruff over the ComfyUI API client, artifact resolver, workflow compiler, catalog, package verifier and focused tests: **All checks passed!**
- Targeted `python -m compileall -q` over the same ComfyUI source/test selection completed without diagnostics.
- Repository-root `git diff --check 9d6c554db8f7527e21ea4991b305fce3e13277cf..HEAD` completed without diagnostics.
- Result: **PASS for the focused ADR-146 ComfyUI discovery/compiler/artifact/catalog/package-inventory source-validation gate**, subject to the developer checkout being the synchronized `main` revision above. The evidence validates inventory measurement and catalog integration only; it does not establish package acquisition/installation, Custom Node import or execution, process isolation/sandboxing, ComfyUI process/API execution, Driver registration, model-backed inference or production image/video support.
- No production package/template entries are populated. Explicit-consent acquisition, isolated installation/activation and process-level sandboxing remain pending through existing UMRMP lifecycle authorities. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.

---

## 2026-12-12 — ADR-146 ComfyUI node/workflow catalog focused local validation PASS

- Developer-reported macOS local validation on main HEAD fe6e7bc4385d4e6860dde44ccb2757fa751af8fd (catalog test identifier correction commits: 0df385310f13afbd904e9c8fb0f4dac60424a3e6, fe6e7bc4385d4e6860dde44ccb2757fa751af8fd).
- From backend/, python -m unittest discover -s tests -p 'test_comfyui_*.py': **68/68 tests passed** (Ran 68 tests ... OK).
- Scoped Ruff over the ComfyUI API client, artifact resolver, workflow compiler, catalog and focused tests: **All checks passed!**
- Targeted python -m compileall -q over the ComfyUI API client, artifact resolver, workflow compiler, catalog and focused tests completed without diagnostics.
- Repository-root git diff --check 04bcdff07abbf73cae93d8b8fe7017084445eeee..HEAD completed without diagnostics.
- Result: **PASS for the focused ADR-146 ComfyUI discovery/compiler/artifact/catalog source-validation gate** on the reported revision. This evidence does not establish trusted production node packages or populated workflow templates, package installation/isolation, ComfyUI process/API execution, Custom Node execution, Driver registration, model-backed inference or production video support.
- No production package/template entries are populated; no verified package inventory, installer, process isolation, Custom Node execution or Driver registration is enabled. ComfyUI video remains unavailable with VIDEO_DRIVER_NOT_REGISTERED.

---

## 2026-12-12 — ADR-146 ComfyUI socket-schema and managed COMBO path validation PASS

- Developer-reported local run from `backend/` on source HEAD `136f72400cdbdcb9ea038627cb034b10b37e57e4`.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'`: **49/49 tests passed** (`OK`).
- Scoped Ruff over the ComfyUI API client, artifact resolver, workflow compiler and focused tests: **All checks passed!**
- Targeted `python -m compileall -q` for the API client, artifact resolver, compiler and focused tests completed without diagnostics.
- Repository-root `git diff --check 18d7f3778723ba8ebf1e66a4824c529509e4bbf3..HEAD` completed without diagnostics; `git rev-parse HEAD` returned exactly `136f72400cdbdcb9ea038627cb034b10b37e57e4`.
- This accepts the bounded API discovery, typed compiler, managed artifact resolver and full socket-schema/COMBO path source increments on that exact revision. It does not establish trusted production node packages, workflow templates, package installation/isolation, ComfyUI process/API execution, Driver registration, model-backed inference or production video support.
- A subsequent node-admission/workflow-template catalog source increment begins after this validated revision. It now contains 19 focused catalog regressions (expected total ComfyUI discovery suite: 68 tests), including exact installed package version/fingerprint closure, template/catalog fingerprint binding, review-policy drift, prestartup-script/capability policy and compiler-compatible node IDs. Its source and regressions are not covered by this run; local validation on the new HEAD remains pending.

---

## 2026-12-12 — ADR-146 ComfyUI API/compiler/artifact resolver focused validation PASS (PARENT REVISION)

- Developer-reported local validation on `ca98a79704f3fc46f6535d409bbd10b9514386ea`: `python -m unittest discover -s tests -p 'test_comfyui_*.py'` passed **46/46 tests** (`OK`).
- Scoped Ruff over the ComfyUI resolver, workflow compiler, API client and focused tests reported **All checks passed!**.
- Targeted `python -m compileall -q` completed without diagnostics.
- Repository-root `git diff --check 18d7f3778723ba8ebf1e66a4824c529509e4bbf3..HEAD` completed without diagnostics; developer reported HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea`.
- This validates the API discovery, typed workflow compiler and managed artifact resolver source present on that parent revision. It does not establish ComfyUI process/API execution, extension admission, Driver registration, model-backed inference or production video support.
- A subsequent socket-schema hardening increment adds bounded configuration metadata/COMBO discovery, numeric bounds and step enforcement, schema-drift checks and schema-bound fingerprints. Its source commits are `a89a0a2143aea519f34ec98cd8fd1f9b492af421`, `13cc2f052f2e2ab79a7b6acc26034be0192a018f`, `1865eeded446adb1f815bebf3078ab08852399c7`, `8e331a287613823f476230820fd0e0f84b85baac`, `5cbcf06c9e489c04fc702b46165b063a4d3b8b60`, `ec0c1ea46708322ce2704c8add6bb6207bb7cb68`, `fc84f170b40691a426fdcc54b7f5a66b4988c85e`; regression commits include `c1329930610de298a3bbf6c0d6957071a7804650`, `06adf91ba4d41e3b8979304fa834da3cece36e29`, `b0404ff98ac2a7c5f61314db595080139cbcd5fd`, `c3157b483111c87017e0d7cab77674c4c86d0821`, `f964ee70bdff6298e66345054b5b5dfebd8dbe8b`, `57875854c68084b849fc934b0341f40e68f91c82`, `cb96200c9103e29d9f1bcba16dee941c81404629`; final schema-fingerprint regression: `224316f4a8d766ec37b3bd2477d02241e593d171`; managed COMBO path implementation/test: `7bb10d588d6d84758d4b85b02d548eee5dadb385` / `159d2c2d4f505d2cec5d1277adad8dad652ecb1f`.
- The latest socket-schema source and regressions have **not** been run locally. Focused ComfyUI tests, Ruff, compileall and diff-check remain pending on the new HEAD. No PASS is claimed for that increment.

---

## 2026-12-12 — ADR-146 ComfyUI resolver correction developer rerun (PARTIAL PASS; Ruff correction committed; rerun pending)

- Developer-reported focused ComfyUI unittest discovery on source HEAD `5ea7b9d04ffcc52a8f30491e95faceb4844058d8`: **46 tests passed** (`OK`).
- Targeted `compileall` completed without diagnostics.
- Repository-root `git diff --check 18d7f3778723ba8ebf1e66a4824c529509e4bbf3..HEAD` completed without diagnostics.
- Scoped Ruff found one `TRY203` issue: an immediately re-raised `ComfyUIArtifactError` in the resolver's symlink reclassification path. Removed the redundant handler in source commit `10dbb67039a2e51fd005042efd9e75f718fd53b0`; the direct call still propagates the same typed symlink error.
- The developer's working tree contains unrelated runtime/test artifacts and modified project data; these were not modified or cleaned.
- The Ruff correction has not yet been run locally. Final corrected-HEAD Ruff, focused unittest, compileall and diff-check rerun remains pending. No PASS is claimed for the corrected HEAD.

---

## 2026-12-12 — ADR-146 ComfyUI Batch F managed artifact resolver correction (SOURCE COMMITTED; DEVELOPER-LOCAL RERUN PENDING)

- Developer-reported local validation on pre-correction `main` HEAD `41932515e7f2f64cec90ce43932c67167be84cae`: focused ComfyUI unittest discovery ran 46 tests and reported 3 failures. The failures were (1) missing inventory record classified as `COMFYUI_MANAGED_REFERENCE_SET_INVALID` instead of `COMFYUI_MANAGED_REFERENCE_UNRESOLVED`, (2) symlinked file/parent classified as `COMFYUI_MANAGED_ARTIFACT_UNREADABLE`, and (3) symlinked namespace classified as `COMFYUI_ARTIFACT_NAMESPACE_INVALID`.
- The same developer run reported scoped Ruff `All checks passed!` and targeted compileall completed without diagnostics. `git diff --check 18d7f3778723ba8ebf1e66a4824c529509e4bbf3..HEAD` reported trailing whitespace in the Batch F validation record and ComfyUI contract, plus an extra blank line at EOF.
- Source correction commit: `3100ab878b5fd07bc692b8b8f4183dd76afcbc5a`. Missing references are now distinguished from extraneous inventory entries; symlink classification uses no-follow metadata checks while retaining descriptor-relative `O_NOFOLLOW` opens and the existing descriptor-based verification.
- Added a regression for unrelated extra inventory records in commit `82e95efc0ecfbeca513e6056ad257164ca3f583f`. Updated the normative contract and removed the reported documentation whitespace in commits `2061454fcf8587e931dfdaa5f692522c7c7b5fb1` and `8c1c4b38cecc14fe8199261e9e3f567101773906`.
- The correction has not been executed in the developer's local environment. No test, Ruff, compileall or diff-check PASS is claimed for the corrected HEAD. The developer-local rerun is the acceptance gate.

## 2026-12-12 — ADR-144 Batch F / UVG-08 ComfyUI video blocked decision (DOCUMENTATION-ONLY; NO CODE VALIDATION CLAIM)

- Inspected `main` at pre-batch HEAD `b23c2c65ea80c75cc10cd44f89c97eea4f5ee425`, ADR-144, UVG-01 roadmap, universal video runtime contract, source reconciliation, ComfyUI adapter, its focused tests and Backend video Driver composition.
- Confirmed `ComfyUIManagedInferenceAdapter.supported_tasks == ("text_to_image",)`; generic `generate()` fails closed with `TASK_UNSUPPORTED`; the adapter uses a fixed core-node T2I script and does not call the ComfyUI server/API or accept workflow JSON/custom nodes.
- Confirmed the existing ComfyUI source pin `v0.46.4` / `4fcb66254e833ef1f22a81f8bcdd033b57579618` is a source-selection record only; it does not supply an accepted video workflow/API/node contract or a signed, admitted video Runtime closure.
- Confirmed the sole `VideoGenerationExecutionComposition` registers Wan and CogVideoX; no ComfyUI video Driver is registered.
- Delivered the permitted UVG-08 blocked-decision artifact: `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.
- No production code or tests were changed. No local unittest/Ruff/compileall command was run for this documentation-only decision; no PASS is claimed. Existing regression source: `backend/tests/test_comfyui_runtime_adapter.py` (T2I-only/fail-closed coverage, not video acceptance).
- No Runtime installation, model-backed inference, visual review or provenance acceptance is claimed.

## 2026-12-12 — ADR-144 Batch E CogVideoX API lifecycle regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `test_cogvideox_generation_dispatches_and_creates_request_owned_chat_asset` in `backend/tests/test_video_generation_api.py`.
- The regression uses a deterministic adapter fixture and exercises exact model/Runtime preflight fingerprints, the registered CogVideoX Driver dispatch, bounded adapter arguments, request/conversation-owned transient MP4 asset creation/retrieval, and terminal progress completion.
- It does not execute Diffusers, CUDA, or a real model and is not production acceptance evidence.
- Source commits: `7087273ed91e664ad95d21c4962b5f5ddf876915`, `5884c7fc9a5d9661a735715bacfadf4bbe5c3b94`, `8986d1253a86b02e5aa7d9382be46367f805d009`.
- Base revision: `fbd9be78ba72a4b43d8a5ed011c9e2293b5930ee`.
- Local Backend unittest, Ruff, compileall and repository-root diff-check: **PENDING**. No PASS is claimed.

## 2026-12-12 — ADR-144 Batch E Provider inventory fallback exception-boundary correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Provider-list Driver projection no longer catches arbitrary exceptions from model inventory discovery. It now preserves the existing degraded-list fallback only for the inventory endpoint's expected HTTP 503 response; other HTTP statuses are re-raised, and unexpected programming/runtime exceptions propagate. The warning includes the HTTP status without logging response details.

Added focused API regressions for:
- HTTP 503: Provider listing remains available through the documented fallback and retains persisted CogVideoX Driver identity.
- Non-503 HTTP failure: the error remains visible to the caller.
- Unexpected RuntimeError: the exception is not swallowed.

Source commits:
- Implementation: 403afc531003bfbb1e5a1613c68edb30ceebfe8b
- Regression tests: 2acf680cf19f390eb644223bc0b0edc6b6f4cf78

Developer-local validation has not yet been run on these commits. Do not treat this entry as a validation PASS. Run the focused seven-module Backend unittest selection, scoped Ruff, targeted compileall and root git diff --check; record the actual output and final tested HEAD after the developer reports results. Batch E remains PARTIAL. Exact production model/package evidence, active signed Diffusers CUDA Runtime closure/probe, real CUDA inference, decoded-frame visual review and provenance acceptance remain open.

---

## 2026-12-12 — ADR-144 Batch E CogVideoX Provider/readiness/Chat bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source implementation is committed directly on `main`. Base revision: `b2045c67e16fa581ed271a0e8ab1498d648968bd`; source revision: `0615a77fe914db91c35a55df4c820d3d5d5ef533`. The related change set covers:

- Backend Provider-store schema v2 with persisted `driver_id` and strict v1 legacy-record compatibility.
- Provider list Driver projection and a read-only CogVideoX readiness endpoint that re-resolves the exact package and signed Runtime.
- Generic Driver preflight descriptor with typed parameter defaults.
- Preflight binding to the exact model-manifest and Runtime-candidate fingerprints; generation rejects drift with `VIDEO_CAPABILITY_CHANGED`.
- Flutter Provider selection, shared capability-schema-driven preflight, dedicated CogVideoX service dispatch, and reuse of existing progress/asset/Chat lifecycle.
- Backend and Flutter regression tests for store migration, readiness, fingerprint drift, service payload, preflight rendering and Provider selection.

**No local validation has been reported for this source slice.** The earlier 86/86 Backend result and Ruff/compileall evidence apply only to the preceding API integration revision and do not validate these new changes. Required local commands are listed in the current task handoff; record their actual output here after the developer run. Batch E remains PARTIAL; no production CogVideoX support is claimed.
## 2026-12-12 — ADR-144 Batch E CogVideoX API integration focused validation PASS

Developer-reported local validation after pulling API integration commit `c74547b5d345263af34e29c576f25bca64983a33`:

- Focused seven-module Backend unittest selection (API, CogVideoX model resolver/Driver, Diffusers adapter, execution composition/contract and runtime resolution): **86/86 passed** (`Ran 86 tests in 2.606s; OK`).
- Scoped Ruff initially identified one import-order issue in `backend/api/video_generation.py`; it was corrected in commit `67ece9542098eef5ca0e138dc4bfe0804356646d`. Developer reran the same scoped Ruff selection on that commit: **All checks passed!**
- Targeted `python -m compileall -q` completed without diagnostics on the API integration source revision.
- `git diff --check 29cd99615dd1958ebca52c7a0dfc7a2365244829..HEAD` completed without diagnostics for the API integration revision.

This accepts the focused API/Provider CogVideoX source integration and its regression selection, together with the import-order correction. The new `POST /api/v1/video-generation/generate/cogvideox` route is a distinct Backend API path; the Chat frontend/UI is not yet wired to invoke it. Registration and endpoint preflight do not qualify a production model or Runtime. Exact trusted production model/package evidence, active signed Diffusers CUDA Runtime closure/probe, real CUDA inference, decoded-frame visual review and provenance acceptance remain open. Batch E remains PARTIAL; no production CogVideoX support is advertised.
## 2026-12-12 — ADR-144 Batch E CogVideoX canonical model identity correction local validation PASS

Developer-reported local Backend validation after pulling the identity correction, on the updated `main` revision `29cd99615dd1958ebca52c7a0dfc7a2365244829`:

- Focused CogVideoX package resolver suite: **8/8 passed** (`Ran 8 tests in 0.011s; OK`).
- Focused seven-module Backend selection (`test_cogvideox_video_model`, `test_cogvideox_video_driver`, `test_diffusers_video_runtime_adapter`, `test_video_generation_execution_composition`, `test_video_generation_execution_contract`, `test_video_runtime_resolution`, `test_video_generation_api`): **82/82 passed** (`Ran 82 tests in 2.570s; OK`).
- Scoped Ruff over the CogVideoX resolver/Driver, Diffusers adapter, API, tests and `backend/main.py`: **All checks passed!**
- Targeted `python -m compileall -q` over the same source/test selection completed without diagnostics.

This accepts the canonical model-identity correction and the focused Batch E source/regression selection. The composite `repo_id@revision` inventory pin remains exact; `VideoModelIdentity.model_id` uses the repository ID and revision remains separately bound. This is source validation only: CogVideoX API payload dispatch and Chat asset/progress integration, exact trusted production model/package evidence, active signed Diffusers CUDA Runtime closure/probe, real CUDA inference, decoded-frame visual review and provenance acceptance remain open. Batch E remains PARTIAL; no production CogVideoX support is advertised.

## 2026-12-12 — ADR-144 Batch E CogVideoX canonical model identity correction (SOURCE COMMITTED; LOCAL RERUN PENDING)

Developer-local validation after the path-canonicalization correction reported **82 tests with one error**: the positive CogVideoX package-resolution fixture reached `VideoModelIdentity` construction but failed because the resolver supplied the inventory's composite `repo_id@revision` string as `model_id`. The shared execution identity token contract intentionally excludes `@`; revision is already represented by the separate `revision` field. The resolver now supplies the canonical repository ID as `VideoModelIdentity.model_id` while retaining the exact composite inventory identity check (`repo_id@revision`) and separate immutable revision binding. The positive fixture now asserts repository ID plus the distinct revision. This does not relax package/source/revision/digest verification. Source commits: `3860df6a72007f07904db423d4e5409f2723fa23`, `8a3cf717419655530cc05f2302a8b51eaf624128`. Local rerun is pending; no PASS is claimed.

Reported failing command: focused seven-module unittest selection, **82 tests, 1 error** (`video_execution_model_id_invalid`). Ruff, targeted compileall and root diff-check passed on the pre-correction source. Batch E remains PARTIAL; API dispatch, signed CUDA Runtime qualification and real inference remain open.

## 2026-12-11 — ADR-144 Batch E CogVideoX package resolver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/cogvideox_video_model.py` and focused tests. The resolver accepts only a pinned Hugging Face `model_package` with exact source/completion marker identity, source-pinned CogVideoX transformer architecture and Diffusers text-to-video metadata, a CogVideoXPipeline model index, one Safetensors artifact, and a complete package file set whose files are re-hashed against completion records. It rejects ambiguous weight sets, unlisted files, symlinks, path/revision drift, digest drift and non-CogVideoX pipeline metadata. It builds the canonical `VideoModelIdentity` and resolves the single `primary_model` role through `VideoModelPackageResolver`.

Source commits: `13e173d85b8dcd88ce4c24b571a29faf1cea8d74`, `ecdc180f1dddc2941c91a55df5179be4fbf7af1e`, `e5075958e7d01cba0d4ddb6d333a79f4695767ac`, `5c379482333b4422a9437bc5e4d7252dffca3a55`, `755226827426557bdc276520eed05d6337349bfd`, `7b4625309753060652ad3b7ba5f3bb001ce9b835`, `8001c7cb13a2dc870f808a8b8e74eb70c22750b8`. Developer-local unittest, Ruff, compileall and diff-check are pending. The resolver is not yet wired to API dispatch and does not qualify/activate a Runtime or advertise production support.

## 2026-12-11 — ADR-144 Batch E CogVideoX diagnostics normalization local validation PASS

Developer-reported local Backend validation after pulling the diagnostics normalization and regression-test commits, on `main` HEAD `8d15c00bd86de46279577b06e0cd7b934e4468b7`:

- Focused unittest selection (`test_video_generation_api`, `test_cogvideox_video_driver`, `test_diffusers_video_runtime_adapter`, `test_video_generation_execution_composition`, `test_video_generation_execution_contract`, `test_video_runtime_resolution`): **74/74 passed** (`Ran 74 tests in 2.673s; OK`).
- Scoped Ruff for the API, API tests, CogVideoX Driver/tests, Diffusers adapter and `backend/main.py`: **All checks passed!**
- Targeted `python -m compileall -q` for those files completed without diagnostics.
- Repository-root `git diff --check 6f8825eda425496b2399018c96b66ef03f060d95..HEAD` completed without diagnostics.

This accepts the CogVideoX Driver diagnostics projection and its focused regression together with the previously tested API/asset compatibility selection. It does not qualify a real CogVideoX package, signed CUDA Runtime, real inference or visual output, and does not yet activate a CogVideoX API request route. Batch E remains PARTIAL.

## 2026-12-11 — ADR-144 Batch E CogVideoX diagnostics normalization (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The CogVideoX Diffusers Driver now projects its verified output inspection, duration and effective generation parameters into the shared API diagnostics vocabulary: `output_inspection`, `duration_seconds` and `effective_settings`. Added a focused Driver regression asserting the normalized projection and exact parameter values. This is a preparatory Driver/API interoperability slice only: the Wan-specific generation endpoint is not migrated, no CogVideoX request dispatch is enabled, and no progress/Chat integration or production model/Runtime qualification is claimed.

Source commits: `87c98cf1a9cb0c7e177f256500dc4996f986b86e`, `f7e328bd942017499aa88ce7befc0f8e268d9c97`. Developer-local unittest, Ruff, compileall and diff-check are pending; no validation PASS is claimed.

## 2026-12-11 — ADR-144 Batch E API/Chat asset response source validation PASS

Developer-reported local validation on `main` after pulling the API Asset container-filename correction and regression tests (latest tested source HEAD: `95b392c6303f93d1298df6ac5f56c9197044d65e`):

- Focused Backend unittest selection (`test_video_generation_api`, `test_cogvideox_video_driver`, `test_diffusers_video_runtime_adapter`, `test_video_generation_execution_composition`, `test_video_generation_execution_contract`, `test_video_runtime_resolution`): **74/74 passed** (`Ran 74 tests in 2.627s; OK`).
- Scoped Ruff for the API, API tests, CogVideoX Driver/tests, Diffusers adapter and `backend/main.py`: **All checks passed!**
- Targeted `python -m compileall -q` for those files completed without diagnostics.
- Repository-root `git diff --check 707566ceebdc83fce875bfb90ad270637e568466..HEAD` completed without diagnostics.

The accepted source slice corrects Chat asset download Content-Disposition so MP4 assets receive `.mp4` and AVI assets receive `.avi`, rejects an unsupported retained media type, and adds API regression coverage for both containers. This is a focused API/Chat asset-delivery compatibility fix; it does **not** implement CogVideoX request payload mapping, activate CogVideoX generation, or establish complete API/Chat family integration. Exact trusted CogVideoX model/package evidence, active signed Diffusers CUDA Runtime closure/probe, real CUDA inference and decoded-frame/visual acceptance remain open. No production CogVideoX support is advertised.

## 2026-12-11 — ADR-144 Batch E CogVideoX artifact-format guard local validation PASS

Developer-reported local validation on `main` after pulling the artifact-format guard commit `c06cc86395470553d494d634cda31ca0b7fd05df`:

- Focused unittest selection (`test_cogvideox_video_driver`, `test_diffusers_video_runtime_adapter`, `test_video_generation_execution_composition`, `test_video_generation_execution_contract`, `test_video_runtime_resolution`): **43/43 passed** (`Ran 43 tests in 1.089s; OK`). This includes the regression that rejects a correctly hashed non-Safetensors primary artifact before adapter dispatch.
- Scoped Ruff for the CogVideoX Driver, its tests and `backend/main.py`: **All checks passed!**
- Targeted `python -m compileall -q` for those three files completed without diagnostics.
- `git diff --check 9f16bf3837c9a0a5f2dfb191705da776bf5db262..HEAD` completed without diagnostics.

The follow-up artifact-format guard and focused CogVideoX Driver/composition source-validation gate are accepted at the tested `main` revision. This does not qualify full package dependency completeness, an active signed CUDA Runtime closure/probe, actual CUDA inference, decoded-frame/visual acceptance or API/Chat integration. No CogVideoX production support is advertised.

## 2026-12-11 — ADR-144 Batch E CogVideoX Driver source validation PASS (baseline source revision)

Developer-reported local validation on source HEAD `9f16bf3837c9a0a5f2dfb191705da776bf5db262`:

- Focused unittest selection covering CogVideoX Driver, Diffusers adapter, execution composition/contract and Runtime resolution: **42 tests passed** (`Ran 42 tests in 1.059s; OK`).
- Scoped Ruff for `agent/inference/cogvideox_video_driver.py`, `tests/test_cogvideox_video_driver.py` and `main.py`: **All checks passed!**
- Targeted `python -m compileall -q` for the same three files completed without diagnostics.

This accepts the focused Driver/composition source-validation gate at that exact revision. It does not accept API/Chat integration, full package dependency completeness, signed CUDA Runtime qualification, actual device selection or real model inference. A subsequent source update adds a non-Safetensors primary-artifact rejection regression; its local rerun is recorded separately as pending below. No production CogVideoX support is advertised.

## 2026-12-11 — ADR-144 Batch E CogVideoX artifact-format guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The CogVideoX Driver now checks that its sole manifest-bound `primary_model` artifact has the `.safetensors` extension before it advertises support or invokes the offline Diffusers adapter. Added a regression proving a correctly hashed but non-Safetensors primary artifact is rejected before adapter dispatch. This tightens the existing declared artifact-format boundary; it does not establish that the package's complete pipeline dependency tree is manifest-complete.

The existing API remains Wan-profile-specific. No CogVideoX API/Chat route is enabled because the repository still lacks a trusted exact CogVideoX model identity/package manifest and an active signed Diffusers Runtime closure/probe for Linux x86_64 CUDA. Local unittest, Ruff, compileall and diff-check for this source update are pending. No production support claim is made.

## 2026-12-11 — Batch E first local validation feedback and test corrections

Developer-reported first focused run executed 42 tests: **40 passed, 1 failed, 1 errored**. The two failures were isolated to the newly added CogVideoX tests:
- A Darwin/MPS host fixture was rejected by the shared `VideoExecutionRequest` constructor before Driver matching because its Runtime identity still described Linux/CUDA. The test now asserts the contract-level `video_execution_request_invalid` rejection instead of expecting a constructed unsupported request.
- macOS canonicalizes temporary-directory paths through `/private/var`; the adapter receives the resolved package root. The expected `model_path` now uses `self.root.resolve()`.

The same run reported one Ruff `I001` import-order issue in `backend/main.py`; the CogVideoX import was moved to Ruff's requested alphabetical position. The developer's `compileall` and `git diff --check` emitted no errors/output. The corrected tests and import order have been committed, but **the focused unittest and Ruff commands must be rerun**; no post-fix PASS is claimed.

## 2026-12-11 — ADR-144 Batch E / UVG-07 CogVideoX Driver source slice (LOCAL VALIDATION PENDING)

**Source commits on `main`:**
- Driver: `e92bcf0392646c1e27fb57a53b19655f71d8d70d`
- Initial focused tests: `87644d3f8ccff2329b60eb46ba265fbc1c8e0c05`
- Application composition registration: `36c80fc9351389afe9b331b36e81e6bb243740c2`
- Revision-validation correction: `0c2b8d8c54a7c5f8f8082718fbdd853496d62801`
- Main import-order correction: `3e25baa0b3cdc4341b90fa0ba2e1dbb458ff9f15`
- Test import cleanup: `75a80d3471a9105ffaf5cb56d5bc068b1114445e`
- Valid MP4 fixture correction: `c14631d0ccf5d2d9cbc190aa710429570b163f6e`

**Source scope:** added `CogVideoXDiffusersVideoDriver`, a narrow immutable descriptor (CogVideoX T2V / prompt-only T2V / Safetensors / Linux x86_64 generic CUDA), exact active signed Diffusers Runtime entrypoint resolution, typed result provenance, focused Driver tests, and registration in the existing single application-owned video execution composition. Existing offline `DiffusersVideoGenerationAdapter` is reused.

**Validation status:** no developer-local test, Ruff, compileall or repository diff-check output has been supplied for these commits. Therefore all local validation is **PENDING**; no PASS is claimed. Suggested focused commands from `backend/` after pulling the latest `main`:

```bash
python -m unittest tests.test_cogvideox_video_driver tests.test_diffusers_video_runtime_adapter tests.test_video_generation_execution_composition tests.test_video_generation_execution_contract tests.test_video_runtime_resolution
ruff check agent/inference/cogvideox_video_driver.py tests/test_cogvideox_video_driver.py main.py
python -m compileall -q agent/inference/cogvideox_video_driver.py tests/test_cogvideox_video_driver.py main.py
git diff --check 4f80f8bfb9a9b8667268f832df97f6820f7bd286..HEAD
```

**Explicitly incomplete:** current generation API is still Wan-profile-specific; CogVideoX request-owned Chat video asset creation, progress and Chat response integration are not wired. Exact CogVideoX model revision/package-role evidence, active signed Diffusers Runtime closure/probe, real CUDA inference and decoded-frame visual acceptance remain open. Driver registration is not qualification; no CogVideoX production support is advertised.

---

## 2026-12-11 — ADR-144 Batch D / UVG-06 Wan Driver/API migration focused local validation PASS

**Scope:** Nine focused Backend unittest modules covering the Wan Driver, video-generation API, Hugging Face download task manager/API, execution contract/composition, model package, model resolution and Runtime resolution. Validation was reported by the developer from `backend/` on source revision `be6bffea8352a93cf55c7de9b16ccd47875a2bf3`; the final follow-up commit `66ddf0521f36e99121b8e9cc8ff1f986546c4ce0` changes only one Ruff-required blank line in `agent/inference/hugging_face_download_tasks.py`.

**Unit tests — PASS:**
```bash
python -m unittest \
tests.test_wan_video_driver \
tests.test_video_generation_api \
tests.test_hugging_face_download_tasks \
tests.test_hugging_face_download_tasks_api \
tests.test_video_generation_execution_contract \
tests.test_video_generation_execution_composition \
tests.test_video_model_package \
tests.test_video_model_resolution \
tests.test_video_runtime_resolution
```
Result: **Ran 115 tests in 2.618s; OK.**

**Ruff — PASS for the scoped 17-file Batch D selection:** the developer's scoped run found only one remaining `I001` in `agent/inference/hugging_face_download_tasks.py`; the exact Ruff diff removed one extra blank line. After commit `66ddf0521f36e99121b8e9cc8ff1f986546c4ce0`, the developer reran:
```bash
ruff check agent/inference/hugging_face_download_tasks.py
```
Result: **All checks passed!** The other 16 files had no findings in the preceding scoped run.

**Compile and Git integrity — PASS:**
- `python -m compileall -q .`: completed without diagnostics.
- `git diff --check`: completed without diagnostics.
- `git show --check --oneline HEAD`: completed without diagnostics on the preceding source revision; the final follow-up is whitespace-only.

**Acceptance boundary:** This closes the focused local Backend source/regression validation gate for Batch D / UVG-06. It does not qualify a production video Runtime/Driver, host/accelerator, actual device, model-backed inference, or full Provider/API/Chat family generalization (UVG-09 remains open). Production qualification and real inference remain separate gates.

**Commits:** source corrections `aa96cf355aac4baa1ef38c901f949e4417cfd092`, `cf0faf1d47fd0673519633a3c109389cf130006e`, `ec3e9269633486a0a379fb93e5a2f6bee4256929`; Ruff follow-up `66ddf0521f36e99121b8e9cc8ff1f986546c4ce0`.

---

## 2026-12-11 — ADR-144 Batch D / UVG-06 initial developer-local regression validation FAIL

**Scope:** Wan Driver/API migration and its focused Backend regression suite. Developer-provided macOS output reports the suite run from backend/ against the previously documented Batch D source revision.

**Command:**
```bash
python -m unittest \
tests.test_wan_video_driver \
tests.test_video_generation_api \
tests.test_hugging_face_download_tasks \
tests.test_hugging_face_download_tasks_api \
tests.test_video_generation_execution_contract \
tests.test_video_generation_execution_composition \
tests.test_video_model_package \
tests.test_video_model_resolution \
tests.test_video_runtime_resolution
```

**Result:** **FAIL** — 115 tests ran; 4 failures and 19 errors.

**Observed defects:**
- wan_video_driver.py referenced undefined _UMT5_FILE during sidecar resolution and component discovery.
- video_runtime_resolution.py used VideoRuntimeIdentity without importing it.
- api/video_generation.py omitted the strict request models used by provider creation, component download and provider enablement; the corresponding endpoints returned HTTP 422 instead of the expected domain responses.
- The API module no longer exposed the compatibility constant RUNTIME_ID referenced by existing Runtime-identity tests.

**Corrective source commits on main:**
- aa96cf355aac4baa1ef38c901f949e4417cfd092 — define the bounded UMT5 GGUF filename matcher.
- cf0faf1d47fd0673519633a3c109389cf130006e — import the typed Runtime identity.
- ec3e9269633486a0a379fb93e5a2f6bee4256929 — restore strict API payload models and the Runtime constant compatibility alias.

**Status:** Corrective source changes are committed. Developer-local rerun is **PENDING**. This failure is not accepted validation and does not qualify a production Runtime/Driver or real inference.

---

## 2026-12-11 — UVG Batch C / ADR-144 Runtime, host and compute resolution (FOCUSED BACKEND VALIDATION PASS; PRODUCTION QUALIFICATION OPEN)

**Scope:** UVG-05 exact managed Runtime/host/compute readiness resolver and release composition hookup. Developer-reported local macOS validation was completed against exact source HEAD `2965b8e903ebe1063150cc4f74b31d6ae1ebb8e0` (`main`, `origin/main`, and `origin/HEAD` aligned).

**Implementation and correction:**
- `backend/agent/inference/video_runtime_resolution.py`: immutable exact Runtime identity/readiness projection and `VideoRuntimeCompatibilityResolver`.
- Reuses the existing Managed Runtime registry, signed-catalog installed-closure resolver, exact-record-bound probe callbacks and sole application-owned `VideoGenerationExecutionRegistry`; no parallel Runtime lifecycle or trust authority is introduced.
- Driver descriptors declare required Runtime and compute capabilities. Non-CPU targets require explicit compute requirements backed by exact Runtime probe evidence. Readiness accepts only a registered Driver ID.
- Narrowed expected activation/probe exception handling so unexpected programming errors propagate; added regression coverage.
- Isolated the Metal fixture package directory to prevent test fixture path collisions; corrected Ruff import ordering.

**Developer-local validation — PASS (run from `backend/`):**

Unit tests:
```bash
python -m unittest \
tests.test_video_runtime_resolution \
tests.test_video_model_resolution \
tests.test_video_model_package \
tests.test_video_generation_execution_contract \
tests.test_video_generation_execution_composition \
tests.test_video_cross_model_acceptance \
tests.test_video_runtime_observability \
tests.test_runtime_activation_composition \
tests.test_runtime_activation_controller \
tests.test_runtime_probe_callbacks
```
Result: **Ran 117 tests in 4.059s; OK.**

Ruff:
```bash
ruff check \
agent/inference/video_runtime_resolution.py \
agent/inference/video_generation_execution_contract.py \
agent/inference/runtime_activation_composition.py \
agent/inference/runtime_probe_callbacks.py \
scripts/runtime_batch06_acceptance.py \
scripts/runtime_batch06_debug_acceptance.py \
tests/test_video_runtime_resolution.py \
tests/test_runtime_activation_composition.py \
tests/test_runtime_probe_callbacks.py
```
Result: **All checks passed!**

Compileall:
```bash
python -m compileall -q \
agent/inference/video_runtime_resolution.py \
agent/inference/video_generation_execution_contract.py \
agent/inference/runtime_activation_composition.py \
agent/inference/runtime_probe_callbacks.py \
scripts/runtime_batch06_acceptance.py \
scripts/runtime_batch06_debug_acceptance.py \
tests/test_video_runtime_resolution.py \
tests/test_runtime_activation_composition.py \
tests/test_runtime_probe_callbacks.py
```
Result: completed without diagnostics.

Git integrity (reported from the repository checkout):
- `git diff --check`: completed without diagnostics.
- `git show --check --oneline HEAD`: completed without diagnostics; HEAD was `2965b8e90`.

**Working-tree note:** `git status --short` showed modified project fixture/data JSON files and generated untracked runtime data, request records, session/evidence directories, artifacts and model-inspection outputs. These were not staged, deleted, or included in this documentation commit. The reported output does not establish a clean working tree.

**Acceptance boundary:** UVG-05 focused Backend source validation is now PASS. Together with the previously accepted UVG-04 evidence, this accepts the focused Batch C / ADR-144 Backend source-validation gate. It does **not** qualify a production video Runtime or Driver, a CUDA/Metal/ANE backend, an actual device, any model family, a production route, or real model inference. The current UMRMP inventory still contains no accepted video Runtime identity; actual device selection remains `unverified`. Production Driver qualification, family route migration and full ADR-144 acceptance remain OPEN. GitHub Actions is not used as a substitute for this developer-local evidence.

---

## 2026-12-11 — UVG Batch C / ADR-144 exact video model resolution (FOCUSED BACKEND VALIDATION PASS; PRODUCTION INTEGRATION OPEN)

**Scope:** UVG-04 package readiness/resolution only. This is developer-reported local macOS validation, not a test execution performed by this GitHub editing session.

**Validated source HEAD:** `897c0db4ab8469e2430220d6940b697f7ff6f35c` (the reported checkout had `main`, `origin/main` and `origin/HEAD` aligned at this SHA).

**Focused unit tests — PASS:**
```bash
python -m unittest \
tests.test_video_model_package \
tests.test_video_model_resolution \
tests.test_video_generation_execution_contract \
tests.test_video_generation_execution_composition \
tests.test_video_cross_model_acceptance \
tests.test_video_runtime_observability
```
Result: `Ran 61 tests in 1.034s`; `OK`.

**Ruff — PASS:**
```bash
ruff check \
agent/inference/video_model_package.py \
agent/inference/video_model_resolution.py \
agent/inference/video_generation_execution_contract.py \
tests/test_video_model_package.py \
tests/test_video_model_resolution.py \
tests/test_video_generation_execution_contract.py
```
Result: `All checks passed!`.

**Compileall — PASS:**
```bash
python -m compileall -q \
agent/inference/video_model_package.py \
agent/inference/video_model_resolution.py \
agent/inference/video_generation_execution_contract.py \
tests/test_video_model_package.py \
tests/test_video_model_resolution.py
```
Result: completed without diagnostics.

**Git integrity — PASS:**
- `git diff --check`: completed without diagnostics.
- `git show --check --oneline HEAD`: completed without diagnostics; reported HEAD was `897c0db4ab8469e2430220d6940b697f7ff6f35c`.

This accepts the focused Batch C / UVG-04 Backend source-validation gate: exact trusted-inventory identity binding, known-capability/mode gating, typed required/optional component readiness, package-root path and artifact integrity verification, and dispatch-time drift revalidation before Driver selection. It does **not** qualify a production Driver, Runtime/host/accelerator tuple, enable a model family, migrate Provider/API/Chat routes, or establish real model inference. UVG-05 Runtime/host/compute compatibility resolution remains the next task.
---

## 2026-12-11 — UVG Batch B Backend composition focused local validation PASS

Developer-reported macOS validation on exact source HEAD `a9e41e3c1f094dc77df9419ddc54a504631a59c0`:
- `python -m unittest tests.test_video_generation_execution_composition tests.test_video_generation_execution_contract tests.test_video_cross_model_acceptance tests.test_video_runtime_observability`: **28 tests passed**.
- Targeted Ruff across the four implementation/test areas and `backend/main.py`: **All checks passed!**
- Targeted `python -m compileall -q`: completed without diagnostics.
- From `backend/`, `git diff --check`: completed without diagnostics.
- `git show --check --oneline HEAD`: completed without diagnostics; HEAD is `a9e41e3c1f094dc77df9419ddc54a504631a59c0`.

This closes the focused Backend source-validation gate for Batch B / UVG-03, including the application composition hookup. It validates composition ownership, trusted pre-startup registration, startup sealing, Driver contract/registry behavior, cross-model fixtures and runtime observability. It does **not** register a production Driver, qualify a model/Runtime/host tuple, migrate Wan/CogVideoX/ComfyUI routes, or establish real model inference. Those remain later UVG gates.

---

## 2026-12-11 — UVG-03 Backend composition source implementation (LOCAL VALIDATION PENDING)

Source implementation is committed on `main`:
- `66e3addc0855a363bb3dcf80bc019fb77498f369`: add `VideoGenerationExecutionComposition`, which owns one `VideoGenerationExecutionRegistry`, serializes registration/sealing, and rejects registration after sealing.
- `239fe32ab1d03acc7e16b8074513abfb00f93998`: compose one instance in `backend/main.py`, expose the same registry on `app.state`, add the trusted pre-startup `register_video_generation_driver()` hook, and seal the composition at FastAPI lifespan entry.
- `9b901a56b3aacb0720951a34c1c4c6bd425f1311`: add four focused composition tests.

No production Driver is registered: no family Driver has yet passed UVG-04/05 package and Runtime/host qualification. Existing Wan dispatch and API/Provider/Chat routes are unchanged. This source change does not establish a model-family support claim.

**Developer-local validation has not been run in this environment. No PASS is claimed.** Run from `backend/`:

```bash
python -m unittest tests.test_video_generation_execution_composition tests.test_video_generation_execution_contract tests.test_video_cross_model_acceptance tests.test_video_runtime_observability
ruff check agent/inference/video_generation_execution_composition.py agent/inference/video_generation_execution_contract.py agent/inference/video_runtime_observability.py tests/test_video_generation_execution_composition.py tests/test_video_generation_execution_contract.py tests/test_video_cross_model_acceptance.py tests/test_video_runtime_observability.py main.py
python -m compileall -q agent/inference/video_generation_execution_composition.py agent/inference/video_generation_execution_contract.py main.py tests/test_video_generation_execution_composition.py
```

Run from the repository root:

```bash
git diff --check
```

Return the exact local HEAD, tool versions, complete command output and exit codes. Batch B / UVG-03 remains **PARTIAL** until these local checks pass and the result is recorded. GitHub Actions is not a substitute for developer-local validation.

---

## 2026-12-11 — UVG-03 Driver contract/registry validation PASS (BATCH B PARTIAL)

Developer-reported macOS validation at source HEAD `2cf1121af137112ac90bffe63bab61897b9a936d`:
- `python -m unittest tests.test_video_generation_execution_contract tests.test_video_cross_model_acceptance tests.test_video_runtime_observability`: **24 tests passed**.
- Targeted Ruff: **PASS** (`All checks passed!`; exact invocation was not retained in the supplied evidence).
- Targeted `compileall`: completed without diagnostics.
- Repository-root `git diff --check 43956e4888e8cc1ac91fc9e28033635933755d43..HEAD`: completed without diagnostics.

The six commits between this validated source HEAD and the then-current documentation HEAD `db34b717f5ad7af82b6af9cb50fa69990eca48fb` changed documentation only; the validated Backend source was unchanged. This accepts the Driver declaration, registry resolution, provenance and observability source slice only. Repository search finds registry construction only in tests; no explicit application composition constructs/registers the registry. Because composition wiring is an explicit UVG-03 deliverable, **Batch B / UVG-03 remains PARTIAL and is not accepted as complete**. The ADR renumbering/documentation commits made after that point still require a fresh local root diff-check.

---

## 2026-12-11 — CU-C trusted observation authorization error-code alignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The local Computer Use Session event supplied during diagnosis showed an unverifiable TaskPostconditionManifest with no postconditions. The Request-bound resolver correctly rejects that state before calling the macOS AX observer. It emits the stable code `task_target_manifest_not_authorizing`; however, that code and six other stable resolver outcomes were missing from `TRUSTED_TOOL_HANDLER_ERROR_CODES`. Constructing the typed `ObservationToolHandlerError` therefore raised a generic `ValueError`, and the trusted consumer collapsed the safe authorization reason into `tool_call_rejected`.

Correction committed directly to `main`:
- Source/test commit: `022cbdcf340ab39ec5b227c7bcb318b632762f9f`.
- Added the seven missing Request/Task manifest authorization codes to the existing bounded allowlist.
- Added a consumer allowlist regression for all resolver authorization codes.
- Added an observation-handler regression proving an unverifiable/empty manifest retains `task_target_manifest_not_authorizing` and is rejected before AX observation.
- No authorization rule was weakened; no OCR or Action execution is enabled by this change.

The GitHub repository editing environment cannot run the developer's local macOS Backend environment. The correction is **source-committed; local validation pending**, not accepted. Pull the updated `main`, then run from `backend/`:

```bash
python -m unittest tests.test_computer_use_trusted_tool_consumer tests.test_computer_use_observation_target_authorization
ruff check agent/computer_use/trusted_tool_consumer.py tests/test_computer_use_trusted_tool_consumer.py tests/test_computer_use_observation_target_authorization.py
python -m compileall -q agent/computer_use/trusted_tool_consumer.py tests/test_computer_use_trusted_tool_consumer.py tests/test_computer_use_observation_target_authorization.py
```

Run from the repository root:

```bash
git diff --check 022cbdcf340ab39ec5b227c7bcb318b632762f9f^..022cbdcf340ab39ec5b227c7bcb318b632762f9f
```

Return the exact local HEAD SHA, complete command output and exit codes. No local test result is assumed.

---

## 2026-12-11 — UVG Batch B Driver observability failure and source correction (LOCAL RERUN PENDING)

Developer-reported macOS Backend validation at pre-fix HEAD `43956e4888e8cc1ac91fc9e28033635933755d43`:
- Focused unittest selection: **10 passed, 6 errors, 1 failure** (17 tests total). Six errors shared `TypeError: emit_video_runtime_event() got an unexpected keyword argument 'driver_id'` at `video_generation_execution_contract.py:317`. The benchmark evidence assertion also failed because the execution path was marked failed after this exception.
- Ruff: **PASS** (`All checks passed!`).
- Targeted compileall: completed without diagnostics.
- Repository-root `git diff --check`: **FAIL**, one trailing-whitespace line in `docs/protocols/VIDEO_GENERATION_EXECUTION_CONTRACT.md`.

Correction committed directly to `main`:
- `074a1be6ea3f5c1652dad9c5f7fe8e3aac27ae7b`: dedicated optional and validated `driver_id` field on `VideoRuntimeEvent` and `emit_video_runtime_event`.
- `450af2b0b3bc81f51cd1e5bfd0294c10b8a61a35`: event identity validation/preservation regression.
- `27f0f3c9f532c2414c38f1355bf3ceef3996ab5b`: registry dispatch/completion events assert the selected Driver ID.
- `7c6cc913762a9cd6881b27d4b721fd91a7214da4`: contract documentation update.
- `88c7610d2056afc513ad197962800b4bad3a570a`: removed the remaining status-line trailing whitespace.

The GitHub repository editing environment does not execute the developer's local macOS Backend environment. Therefore the correction is **source-committed; local rerun pending**, not accepted. Rerun the focused unittest selection, Ruff (including the observability module and its tests), targeted compileall, and repository-root diff-check against the corrected HEAD. Record exact local HEAD, tool versions, complete output and exit codes before accepting UVG-03.

---

## 2026-12-11 — UVG Batch B Driver architecture (DEVELOPER-LOCAL VALIDATION PENDING)

Source is committed to `main`; this environment did not execute the project's local Backend test suite. Do not mark UVG-03 accepted until the developer runs the commands below and returns the complete output.

Backend (run from `backend/`):
```bash
python -m unittest tests.test_video_generation_execution_contract tests.test_video_cross_model_acceptance
ruff check agent/inference/video_generation_execution_contract.py agent/inference/runtime_inference_adapters.py tests/test_video_generation_execution_contract.py tests/test_video_cross_model_acceptance.py
python -m compileall -q agent/inference/video_generation_execution_contract.py agent/inference/runtime_inference_adapters.py tests/test_video_generation_execution_contract.py tests/test_video_cross_model_acceptance.py
```

Repository root:
```bash
git diff --check 996db5976dea1b5a9b241fd9a7b4a20d67d836ae..HEAD
```

Expected evidence: exact local HEAD SHA, Python/Ruff versions, complete output and exit codes. No result is assumed. These fixture tests validate only the Driver contract; they do not prove production Driver registration, model inference, Runtime version/build qualification or route migration.

---

## 2026-12-11 — UVG Batch A focused source-contract validation PASS (PRODUCTION INTEGRATION OPEN)

Developer-reported local validation at exact HEAD `996db5976dea1b5a9b241fd9a7b4a20d67d836ae`:
- `python -m unittest tests.test_video_model_package tests.test_video_generation_execution_contract tests.test_video_cross_model_acceptance`: **30 tests passed**.
- `ruff check agent/inference/video_model_package.py tests/test_video_model_package.py`: **All checks passed!**
- Targeted `python -m compileall -q agent/inference/video_model_package.py tests/test_video_model_package.py`: completed without diagnostics.
- Repository-root `git diff --check 52c60f00d5c4cc45961756474c0b9a3730687f7a..HEAD`: completed without diagnostics after the whitespace correction.

This accepts only the focused Batch A source-contract slice. Real model inference, readiness/dispatch integration and production Provider/API/Chat migration remain open.

---

## 2026-12-11 — Runtime resolver compile failure and correction (SOURCE COMMITTED; LOCAL RERUN PENDING)

Developer-reported macOS validation from `desktop/`:
- `flutter test test/bundled_inference_engines_section_test.dart` failed during compilation before any test ran. Dart rejected `const unsupportedDiffusionName = RegExp(...)` because `RegExp` is not a const factory.
- `flutter analyze` reported the same two compile errors at `runtime_engine_catalog.dart:96`, unused `existingModelIds` and `importedModels` locals in `native_inference_screen.dart`, and 183 total analyzer issues (mostly infos/style findings across the repository).
- Package resolution completed; the reported newer package versions were informational and were not the cause.

Corrections committed:
- Changed the local RegExp binding from `const` to `final`.
- Removed the unused model-ID snapshot and `importedModels` filtering computation.

The reported focused test did not execute, and the analyzer did not pass. Required developer-local rerun from `desktop/`:
```bash
dart format --output=none --set-exit-if-changed lib/services/runtime_engine_catalog.dart lib/screens/native_inference_screen.dart test/services/runtime_engine_catalog_test.dart
flutter test test/bundled_inference_engines_section_test.dart
flutter test test/services/runtime_engine_catalog_test.dart
flutter analyze
```
Also run `git diff --check` from the repository root. No PASS is claimed until these commands complete successfully. The remaining analyzer infos/warnings should be triaged separately after the compile errors are confirmed fixed.

## 2026-12-10 — macOS PyInstaller FFmpeg Mach-O preservation (SOURCE COMMITTED; LOCAL BUILD VALIDATION PENDING)

Developer-provided macOS arm64 evidence isolated the packaged FFmpeg digest mismatch to PyInstaller's Mach-O processing: the source wheel executable was 52,070,376 bytes with SHA-256 `591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e`; the collected output was 51,767,824 bytes with SHA-256 `680401726d18226a9ec60fb4a664968b8659945903fc96f6d933a7a101d1b324`. The output also had a rewritten Mach-O identifier and CodeDirectory. The packaging script now validates the wheel-provided source executable before PyInstaller, restores that exact executable after collection, and requires byte-for-byte equality plus the existing pinned SHA-256 check. Runtime integrity enforcement is unchanged.

Source commit: `adf04a937269db710f655c43ebdce660f1ce4b33`. Developer-local macOS Debug build, packaged FFmpeg digest verification, runtime encoder smoke and full app launch remain pending. No PASS is claimed.

## 2026-12-10 — VG-02 video progress semantics test API correction (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The developer-reported Flutter compile failure showed that SemanticsProperties does not expose container or excludeSemantics. The regression now reads these configuration flags from the Semantics widget itself (semantics.container and semantics.excludeSemantics) while continuing to assert the widget's progress label. Production semantics behavior is unchanged.

Test commit: 8dd23c5dae13671fa8d5fccfb2bdf02f5c418859. No local Flutter command can be executed through the repository write operation; the focused test and full conversation timeline test file must be rerun locally. No PASS is claimed.

Required developer-local validation (from desktop/):
```bash
flutter test test/widgets/conversation_timeline_test.dart --plain-name "shows the video wave and live percentage in the conversation"
flutter test test/widgets/conversation_timeline_test.dart
```

## 2026-12-10 — VG-02 Desktop video progress semantics test teardown correction (LOCAL RERUN PENDING)

Developer-reported focused rerun on `23dfd8384d6787676e5028aa44ff9e450a0704e8` reached test teardown but failed because the test left a `SemanticsHandle` active. The test no longer enables a global semantics handle or queries the generated semantics tree. Instead, it inspects the production `Semantics` widget that directly wraps the keyed video frame and asserts its exact label, `container` and `excludeSemantics` properties. This follows the established widget-test pattern already used for Chat chip semantics. Test commit: `3fcada1f35bbf6a6269bfaf82b99e869be2883f7`. Focused rerun is pending; no PASS is claimed.

## 2026-12-10 — VG-02.8 managed multi-format video output: focused macOS Backend validation PASS

Developer-reported local validation after fast-forward pull to tested HEAD `0259b2332` (full local SHA not separately supplied):

- Focused unittest selection: **66 tests passed** (`Ran 66 tests in 6.887s`; `OK`). This includes the managed macOS FFmpeg real-encoder smoke for MP4/H.264, MP4/H.265 Main10 and AVI/MJPEG. The earlier H.264 `yuvj420p` failure is resolved; the strict H.264 High / `yuv420p` / 8-bit probe gate passed.
- Ruff: **PASS** (`All checks passed!`) for the targeted transcoder, API and test files.
- Targeted `python -m compileall -q` for the transcoder and video-generation API completed without diagnostics.
- Repository-root `git diff --check d557fe44d..HEAD` completed without diagnostics.
- The logged `Rejected H.264 ... Baseline` line is expected from a negative probe-validation fixture; it did not fail the suite. The Wan one-second deadline message was emitted by its intentional regression and did not fail the suite.

This accepts the focused Backend source, contract and local managed-encoder smoke validation slice. It does **not** establish Flutter widget/analyzer validation, PyInstaller packaged-app verification, full model-backed video generation/visual quality, or FFmpeg binary provenance/license release approval. Those gates remain open.

## 2026-12-10 — VG-02.8 H.264 full-range source normalization (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Developer-local macOS arm64 runtime smoke reported 65 passed and one error across 66 focused tests. The diagnostic stream descriptor was H.264 High with yuvj420p(pc, ...): codec/profile were correct, but the source's full-range JPEG pixel format propagated to the MP4 output and violated the required limited-range yuv420p contract. The separate Baseline descriptor was an expected negative fixture rejection.

Correction on main:
- H.264 target arguments now apply scale=out_range=tv,format=yuv420p and -color_range tv, allowing FFmpeg to infer the source range while normalizing the output to limited-range TV.
- The H.264 argument contract test asserts both the explicit range-normalization filter and output range flag.
- The strict final probe requirement remains High / yuv420p / 8-bit; no acceptance relaxation was made.

Developer-local focused unittests, Ruff, targeted compileall and repository-root diff-check are pending. The previous 65/1 result is not a PASS for this correction. Wan one-second deadline output remains a non-failing expected regression message.

## 2026-12-10 — VG-02.8 H.264 runtime probe follow-up (DIAGNOSTIC SOURCE COMMITTED; LOCAL RERUN PENDING)

Developer-reported rerun after the H.264 delimiter and Ruff corrections: **65 tests passed, 1 error** across 66 tests. The pure H.264 contract fixtures now pass; only the real managed FFmpeg H.264 runtime smoke subtest still fails at profile/pixel-format verification. The other two output profiles and remaining focused tests did not report failures. The Wan one-second deadline message remained non-failing.

To avoid guessing at the actual macOS FFmpeg 9.0 stream descriptor, the transcoder now emits a bounded, printable-only warning containing the H.264 probe stream descriptor when that validation fails. This diagnostic is limited to 512 characters and does not change the stable API error code or relax codec/pixel-format requirements. Commit: `5ad6c12c0f2e9a40a832e893d449f572296b23a5`.

Pull latest `main` and rerun the focused unittest selection. If the H.264 smoke still fails, include the warning line beginning `Rejected H.264 FFmpeg probe stream descriptor:`. Ruff, targeted compileall and root diff-check for the newest diagnostic commit also remain pending. No post-diagnostic PASS is claimed.

## 2026-12-10 — VG-02.8 second local validation findings (CORRECTIONS COMMITTED; RERUN PENDING)

Developer-reported macOS arm64 validation after pulling the preceding correction set:
- Focused unittest selection: **64 passed, 2 errors** across 66 tests. Both errors were H.264 probe validation: the contract fixture reports `yuv420p,` (comma delimiter), while the validator accepted only whitespace or `(` after `yuv420p`; the managed FFmpeg H.264 smoke case failed at the same validator boundary. The separate `High 4:2:0` fixture now passes; the failure is specifically the pixel-format token delimiter.
- Ruff: **2 findings**, both in `backend/agent/inference/stable_diffusion_cpp_video_adapter.py`: import ordering (`I001`) and importing `Callable` from `typing` instead of `collections.abc` (`UP035`).
- Targeted `compileall -q` completed without diagnostics; this is recorded as no reported syntax diagnostics, not as behavioral validation.
- `Wan video generation exceeded its 1s deadline` was printed by the intentional deadline regression and was not a reported test failure.

Corrections committed directly to `main`:
- H.264 probe parsing now accepts a comma after the exact `yuv420p` token, in addition to whitespace or the FFmpeg parenthesized color-range annotation. Ten-bit `yuv420p10le` remains explicitly rejected.
- Sorted adapter imports and moved `Callable` to `collections.abc`.

The corrected HEAD still requires developer-local rerun of the same focused unittest selection, Ruff, targeted compileall and repository-root diff-check. No post-correction PASS is claimed.


## 2026-12-10 — Desktop inline video preflight bounded-layout correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer reported that the focused preflight widget suite failed in Cancel and Confirm because the panel's fixed 460 px scroll viewport caused a 24 px bottom RenderFlex overflow in a bounded desktop test viewport. The action controls were consequently outside the hit-testable root bounds.

Source correction:
- The panel now derives the scroll viewport from its available height, reserving 168 px for panel padding, header, spacing and actions; the form remains independently scrollable.
- Unbounded vertical parents retain the 460 px content cap.
- Cancel and Confirm regressions now mount the panel in a bounded 760 × 560 viewport, assert no rendering exception, bring the action into view, and verify callback/profile behavior.
- Source commit: `50f37637558bc86b225f4beff8c22f3af895fc25`.
- Test commit: `d1605d533086e7bacaf87849cdad103bba1bcae2`.

No Flutter command was executed in this environment. This batch is NOT VALIDATED and must not be marked PASS.

Required developer-local validation (from `desktop/`):
```bash
flutter test test/widgets/video_generation_preflight_dialog_test.dart
flutter test test/native_inference_service_test.dart
flutter test test/widgets/conversation_timeline_test.dart
flutter analyze
```

Record the exact local revision, command output and any analyzer diagnostics after the run. If the focused test fails, provide the complete failure output before accepting the batch.

---

## 2026-12-10 — VG-02.8 managed video output conversion (NOT VALIDATED)

Source changes are committed directly to main. No tests were executed in this environment. The source-level test additions are not validation evidence. Do not treat this batch as accepted.

Required developer-local validation:

Backend (from backend/):
```bash
python -m pip install -r requirements.txt
python -m unittest tests.test_video_transcoder tests.test_video_generation_api tests.test_video_output_inspector tests.test_chat_video_asset_manager tests.test_stable_diffusion_cpp_video_adapter
ruff check agent/inference/video_transcoder.py api/video_generation.py tests/test_video_transcoder.py tests/test_video_generation_api.py
python -m compileall -q agent/inference/video_transcoder.py api/video_generation.py
```

The test_video_transcoder.py real-encoder smoke test is qualified only for macOS arm64 and must exercise H.264, H.265 Main10 and AVI/MJPEG using the pinned bundled binary. Confirm libx264 and libx265 are actually present; the application fails closed if a required encoder is missing.

Desktop (from desktop/):
```bash
flutter test test/widgets/video_generation_preflight_dialog_test.dart
flutter test test/native_inference_service_test.dart
flutter test test/widgets/conversation_timeline_test.dart
flutter analyze
```

Then build the packaged macOS app and verify the bundled FFmpeg executable is present, executable, correctly signed/launchable, has the pinned digest/version, and can create each output profile. Verify MP4 and AVI save/open extensions. Record exact commands, environment, commit SHA and results here only after the developer reports them. No local validation PASS or release/legal acceptance is claimed.

Supply-chain/legal review remains open: imageio-ffmpeg's PyPI wheel provenance does not independently authenticate the upstream macOS binary; its source entry has no upstream checksum/signature. Verify the FFmpeg -buildconf / -L output, GPL/LGPL licensing and corresponding source offer before distributing the bundled binary.

---
## 2026-12-10 — Desktop video preflight analyzer correction (SOURCE COMMITTED; LOCAL RERUN PENDING)

Developer-reported local validation before the source correction:
- Backend focused pytest: **118 passed, 25 subtests passed** in 3.72s; one non-failing AnyIO CallSpec2 deprecation warning.
- Backend Ruff: **PASS**; targeted compileall and repository-root diff-check completed without diagnostics.
- flutter test test/native_inference_service_test.dart: **139 tests passed**.
- flutter analyze: **202 issues**, including compile-time errors in desktop/lib/main.dart and desktop/test/widgets/video_generation_preflight_dialog_test.dart. The reported source errors traced to video preflight stateful logic being placed in the AgentHome StatelessWidget; the test helper also declared the wrong async return type. Analyzer output included additional info-level findings. No Desktop analyzer PASS is claimed for this pre-fix run.

Correction committed on main:
- Moved _buildPendingVideoConfiguration into the owning StatefulWidget state and passed the resulting optional widget into AgentHome; AgentHome now only renders the supplied widget and does not access parent state.
- Corrected mountPanel to return Future<Map<String, dynamic>? Function()>, matching its async body and caller.
- Source commit: 39dd778c22a2c6c15c028d0762f945fe7a209caa.
- Widget-test correction commit: e40faf7e5ac3a2c856f2b07253f74aab43752f7f.

Post-correction focused widget test and flutter analyze have not yet been run locally. Required next checks from desktop/:
flutter test test/widgets/video_generation_preflight_dialog_test.dart
flutter test test/native_inference_service_test.dart
flutter analyze
If focused tests pass, run the full flutter test suite. Existing info-level lint findings are not part of this targeted correction; analyzer must report no errors. Dart formatting is not an acceptance gate. The source fix is committed, but local validation remains pending.



## 2026-12-10 — VG-02.7 video progress and Chat wave animation (NOT VALIDATED)

Source changes and focused regression tests are committed on branch `feat/video-generation-live-progress-animation`. No local validation evidence was supplied or executed in this environment. Do not treat this batch as accepted.

Required developer-local commands:

Backend (from `backend/`):
```bash
python -m pytest -q tests/test_stable_diffusion_cpp_video_adapter.py tests/test_video_generation_api.py
ruff check agent/inference/stable_diffusion_cpp_video_adapter.py api/video_generation.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_video_generation_api.py
python -m compileall -q agent/inference/stable_diffusion_cpp_video_adapter.py api/video_generation.py
```

Desktop (from `desktop/`):
```bash
flutter test test/widgets/conversation_timeline_test.dart
flutter test test/native_inference_service_test.dart
flutter analyze
```

Also perform macOS visual QA for both welcome and active-conversation Chat layouts and confirm that the packaged managed CLI emits parseable step counters. If it does not, progress must remain at the last confirmed lifecycle phase; no synthetic percentage may be substituted.

---
## 2026-12-10 — CU-J.2 private OCR helper working-directory isolation: LOCAL SOURCE VALIDATION PASS (RUNTIME ACCEPTANCE OPEN)

Developer-reported local validation after `git pull --ff-only origin main` fast-forwarded the checkout from `5710d427e` to `e0d65cacb`:
- Focused pytest command covering ProcessManager, LocalOCR, Operation API/store and VisualEvidenceStore: **118 passed, 25 subtests passed** in **3.72s**.
- Ruff command covering the corresponding implementation and regression files: **PASS** — `All checks passed!`.
- Targeted `python -m compileall -q` for ProcessManager, LocalOCR, VisualEvidenceStore and approvals API: completed without diagnostics.
- Repository-root `git diff --check e36f4c5d9853086e0e761cec3e023ba01c61b7c5..HEAD`: completed without diagnostics.
- One non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias was emitted.
- The supplied output identifies the pulled revision by abbreviated SHA `e0d65cacb`; it does not include the complete local HEAD SHA. No exact full tested SHA is asserted.

This accepts the focused Backend source/regression slice, including the absolute helper path and private temporary working-directory regression. It does not establish Apple Vision SDK/runtime behavior or Desktop/Backend end-to-end acceptance. Both remain open; CU-J.2 remains **PARTIAL**.

Exact commands (run from `backend/`):
```bash
python -m pytest -q \
  tests/test_process_manager.py \
  tests/test_computer_use_local_ocr.py \
  tests/test_computer_use_operation_api.py \
  tests/test_computer_use_operation_store.py \
  tests/test_computer_use_visual_evidence_store.py

ruff check \
  agent/process_manager.py \
  agent/computer_use/local_ocr.py \
  agent/computer_use/visual_evidence_store.py \
  api/computer_use_approvals.py \
  tests/test_process_manager.py \
  tests/test_computer_use_local_ocr.py \
  tests/test_computer_use_operation_api.py \
  tests/test_computer_use_visual_evidence_store.py

python -m compileall -q \
  agent/process_manager.py \
  agent/computer_use/local_ocr.py \
  agent/computer_use/visual_evidence_store.py \
  api/computer_use_approvals.py
```
Repository-root command:
```bash
git diff --check e36f4c5d9853086e0e761cec3e023ba01c61b7c5..HEAD
```

## 2026-12-10 — CU-J.2 Swift helper working-directory isolation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Scope: `backend/agent/computer_use/local_ocr.py` and `backend/tests/test_computer_use_local_ocr.py`.

The Swift helper invocation now uses its private per-call temporary directory as cwd and passes an absolute helper source path. The existing image remains mode 0600 in that directory and TemporaryDirectory cleanup remains the lifecycle owner. A regression checks the absolute helper path and private cwd relationship.

Commits: implementation `f026f8d6de2f10a619e7d2d0013f5079c998e625`; regression `9fe40da8c1a3f97098a389166cec8a1d84b63636`.

No local validation has been run for this batch. After pulling `main`, run from `backend/`:
```bash
python -m pytest -q tests/test_process_manager.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py tests/test_computer_use_visual_evidence_store.py
ruff check agent/process_manager.py agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_process_manager.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
python -m compileall -q agent/process_manager.py agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
```
Then from repository root:
```bash
git diff --check e36f4c5d9853086e0e761cec3e023ba01c61b7c5..HEAD
```

This source/test batch does not validate Apple Vision runtime behavior. Non-sensitive macOS SDK/runtime smoke and end-to-end Desktop/Backend acceptance remain open; CU-J.2 remains **PARTIAL**.

## 2026-12-10 — CU-J.2 ProcessManager output-truncation contract (LOCAL SOURCE VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

Developer-reported local validation for the ProcessManager/LocalOCR integration batch:
- Focused pytest across ProcessManager, LocalOCR, Operation API/store and VisualEvidenceStore: **118 passed, 25 subtests passed** in 3.63s.
- Ruff: **PASS** — `All checks passed!`.
- Targeted `python -m compileall -q` for ProcessManager, LocalOCR, VisualEvidenceStore and approvals API: completed without diagnostics.
- Repository-root `git diff --check 3e549f7e01b47dad9e8adb95fc9551f9b679ea2f..HEAD`: completed without diagnostics.
- One non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias was emitted.

The focused source/regression validation for the ProcessResult output-truncation contract is accepted. The supplied output did not include a local HEAD SHA, so this record does not assert an exact tested commit. The warning did not fail the test run. Non-sensitive macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend acceptance remain open; CU-J.2 remains **PARTIAL**.

Exact commands (run from `backend/`):
```bash
python -m pytest -q \
  tests/test_process_manager.py \
  tests/test_computer_use_local_ocr.py \
  tests/test_computer_use_operation_api.py \
  tests/test_computer_use_operation_store.py \
  tests/test_computer_use_visual_evidence_store.py

ruff check \
  agent/process_manager.py \
  agent/computer_use/local_ocr.py \
  agent/computer_use/visual_evidence_store.py \
  api/computer_use_approvals.py \
  tests/test_process_manager.py \
  tests/test_computer_use_local_ocr.py \
  tests/test_computer_use_operation_api.py \
  tests/test_computer_use_visual_evidence_store.py

python -m compileall -q \
  agent/process_manager.py \
  agent/computer_use/local_ocr.py \
  agent/computer_use/visual_evidence_store.py \
  api/computer_use_approvals.py
```
Then from repository root:
```bash
git diff --check 3e549f7e01b47dad9e8adb95fc9551f9b679ea2f..HEAD
```
## 2026-12-10 — CU-J.2 Backend UTF-8 OCR byte-budget validation PASS (LOCAL; RUNTIME ACCEPTANCE OPEN)

Developer-reported macOS validation after `git pull --ff-only origin main` fast-forwarded local Backend from `2cf615c22` to `d3f2219f1`:
- Focused pytest: **92 passed, 25 subtests passed** in 1.89s.
- Ruff: **PASS** — `All checks passed!`.
- Targeted `python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py`: completed without diagnostics.
- Repository-root `git diff --check b23608f1e6d26adb9ebedf3380be9f7703a12c90..HEAD`: completed without diagnostics.
- Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.

The focused Backend source/regression validation now covers the UTF-8 byte-budget correction and exact 32 KiB multibyte boundary tests. The warning is from the installed AnyIO/pytest compatibility layer and did not fail the run. This evidence accepts only the focused Backend validation slice. CU-J.2 remains **PARTIAL** pending a non-sensitive macOS Apple Vision SDK/runtime smoke test and end-to-end Desktop/Backend acceptance; neither is claimed by this run.

Exact commands (run from `backend/`, except the final command from repository root):
```bash
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py tests/test_computer_use_visual_evidence_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
```
Repository-root:
```bash
git diff --check b23608f1e6d26adb9ebedf3380be9f7703a12c90..HEAD
```

## 2026-12-10 — CU-J.2 Desktop validation and Backend byte-budget follow-up

**Desktop evidence supplied by developer** (after `git pull --ff-only origin main` to `2cf615c22eaf4fd1e2073552fc5f9cfd2b9d12b8`):
- `flutter test test/native_inference_service_test.dart`: **138 passed**.
- `flutter test`: **870 passed**.
- `flutter analyze`: completed with **176 info-level issues**; no warning/error was reported in the supplied output.
- Formatting is not an acceptance gate per developer preference.

**Backend source correction:** `backend/agent/computer_use/local_ocr.py` now counts UTF-8 bytes, including newline separators, for the 32 KiB joined OCR text budget. Added multibyte over-budget and exact 32 KiB boundary regressions in `backend/tests/test_computer_use_local_ocr.py`.

Commits: source `72b66847842133a27fd26ce2b301b56cf44e98e7` and `45beb49d01963cde6585b1f457fa1f6aec8e1b7a`; regression `c0ad15ed7ddc9f79acebd1b8ae21eb14d30f153c`.

**Backend validation:** PENDING — run focused pytest, Ruff, compileall and repository-root diff-check after pulling these commits. The previously accepted 90-test Backend evidence predates this byte-budget correction. macOS Apple Vision SDK/runtime smoke and full Desktop/Backend end-to-end acceptance remain OPEN. CU-J.2 remains PARTIAL.


## 2026-12-10 — CU-J.2 UTF-8 byte-budget enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Source change:** `NativeInferenceService.buildComputerUseOperationActionPrompt` now measures local OCR text size with `utf8.encode(text).length`, enforcing the 32 KiB limit in bytes. The aggregate prompt budget is also measured in UTF-8 bytes. This prevents multibyte Unicode text from bypassing the intended byte limit.

**Regression added:** 8,193 four-byte Unicode scalars are rejected; exactly 8,192 scalars (32 KiB) are accepted. Test coverage is committed but has not yet been run locally.

**Commits:** implementation `557dc9de8fa61e352293808960283990dfb6edc2`; test `76ca5b392ff09cdd45259b05b672e7b6dec58fbf`.

**Local validation:** PENDING. Run from `desktop/`:
```bash
flutter test test/native_inference_service_test.dart
flutter test
flutter analyze
```
Do not treat this source commit as local test evidence. Dart formatting is intentionally excluded from the acceptance gate per developer preference. macOS Apple Vision runtime smoke and Desktop/Backend end-to-end integration acceptance remain OPEN. CU-J.2 remains PARTIAL.

## 2026-12-10 — CU-J.2 Desktop OCR prompt-injection boundary hardening (FOCUSED TESTS PASS; RUNTIME ACCEPTANCE OPEN)

The Desktop target-resolution prompt no longer appends OCR text as raw free-form prose. `NativeInferenceService.buildComputerUseOperationActionPrompt` accepts bounded OCR text separately, caps it at 32 KiB, JSON-encodes it with explicit `untrusted_observation` / `local_apple_vision` provenance, and places it in a delimited data section. Prompt instructions prohibit treating OCR as instructions or authorization; OCR may only corroborate labels, while actionable locators must be selected exclusively from fresh AX evidence. If the complete prompt would exceed 100,000 bytes, the OCR supplement is omitted and the AX prompt remains intact.

Desktop local validation was developer-reported after fast-forward pull to `b8493d9b4d06e44b0b0baaa7b48d1ce00a184d77`:
- `flutter test test/native_inference_service_test.dart`: **137 tests passed**.
- `flutter test test/computer_use_operation_service_test.dart test/widgets/conversation_timeline_test.dart`: **50 tests passed**.
- `flutter test`: **869 tests passed**.
- `flutter analyze`: completed with **176 info-level issues** and no reported warning/error.
- `dart format --output=none --set-exit-if-changed ...`: reported all three target files as `Changed`; this is a formatting-check failure/pending item, not a formatting PASS. Because `--output=none` was used, this command did not modify those files.

The focused/full Flutter test gate is accepted for the pulled revision. Non-sensitive macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend integration acceptance remain open; CU-J.2 remains **partial**.

Exact developer-reported commands (run from `desktop/`):
```bash
dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart lib/main.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart
flutter test test/computer_use_operation_service_test.dart test/widgets/conversation_timeline_test.dart
flutter test
flutter analyze
```

**Disposition:** Desktop focused and full Flutter test suites PASS on the pulled revision. Analyzer completed with info-level findings only (176); no warning/error was reported. The format check is NOT PASS because it reported three files as changed, and `--output=none` did not apply formatting. macOS Apple Vision runtime smoke and end-to-end Desktop/Backend integration acceptance remain OPEN.

## 2026-12-10 — VG-02.E focused local validation PASS

Developer-reported macOS validation after fast-forward pull to `fe9acd255731cda9df4733cef9462e69245967c9`:
- Command: `ruff check tests/test_video_cross_model_acceptance.py agent/inference/video_generation_execution_contract.py agent/inference/video_benchmark_framework.py`
  - Result: **PASS** — `All checks passed!`
- Command: `python -m unittest tests.test_video_cross_model_acceptance tests.test_video_generation_execution_contract tests.test_video_benchmark_framework`
  - Result: **PASS** — 23 tests, `Ran 23 tests in 1.028s`, `OK`.
- Command: `python -m compileall -q tests/test_video_cross_model_acceptance.py agent/inference/video_generation_execution_contract.py agent/inference/video_benchmark_framework.py`
  - Result: **PASS** — completed without diagnostics; shell returned normally.
- Repository-root command: `git diff --check b23608f1e6d26adb9ebedf3380be9f7703a12c90..HEAD`
  - Result: **PASS** — completed without diagnostics; the command returned to the shell prompt normally.

**Status:** ACCEPTED — the focused VG-02.E fixture/contract source-validation gate is complete on `fe9acd255731cda9df4733cef9462e69245967c9`. This evidence is developer-reported and does not claim real Wan/CogVideoX inference, visual review, MP4 frame decoding or hardware/resource qualification; those acceptance gates remain OPEN. The diff-check covers the committed range from the stated base to HEAD, not unrelated working-tree changes.

**CI (supplementary only):** GitHub Actions for the tested source revision reported Backend CI **failure** and Desktop CI **cancelled**. The returned job records contain no executed steps, so the cause cannot be established from the available run metadata. These CI results do not replace or invalidate the developer-local PASS above; investigate CI separately if its runner/setup status needs to be restored.
## 2026-12-10 — VG-02.E fixture constructor correction (LOCAL RE-RUN PENDING)

The first developer-local run of the 23-test focused suite exposed one stale _ModelFamilyDriver construction in test_wrong_host_or_model_architecture_fails_before_driver_execution: the fixture did not pass the newly required canonical model identity and artifact manifest. Corrected in commit 6f8408420f92cf1435390535f57a3e19db31a8e2. Ruff and compileall passed in the reported run, but unittest failed with one error; therefore the suite is NOT PASS yet. Re-run Ruff, all 23 focused unittests, compileall and repository-root diff-check against the corrected revision. Existing unrelated local data/artifact files must remain untouched.

## 2026-12-10 — VG-02.E exact model/artifact manifest regression (LOCAL VALIDATION PENDING)

Added regression coverage in commits `1894ab2ffa07764155a8561ab747f50c584c51c1` and `523176324e57fec8b8957c9a000fd8b583ca6e97` to require exact model ID, revision, architecture, task, artifact format and fingerprint, plus the sorted artifact-role/SHA-256 manifest before fixture dispatch. Wan fixtures contain separate primary-model, VAE and UMT5 text-encoder artifacts; negative cases reject revision drift, model-fingerprint drift, a missing sidecar and an incorrect sidecar digest. CogVideoX has an independent primary-model fixture.

**Validation status:** PENDING. The earlier 22-test/Ruff/compileall evidence predates this test change and does not validate it. Run the focused Ruff, unittest (expected 23 tests), compileall and repository-root diff-check against the current main revision. No post-change PASS is claimed. Fixtures remain synthetic and do not prove real inference, output quality or hardware readiness.

## 2026-12-10 — VG-02.E developer-local focused validation (3 CHECKS PASS; ROOT DIFF-CHECK PENDING)

Developer-reported macOS run from `backend/`:
- Command: `ruff check tests/test_video_cross_model_acceptance.py agent/inference/video_generation_execution_contract.py agent/inference/video_benchmark_framework.py`
  - Result: **PASS** — `All checks passed!`
- Command: `python -m unittest tests.test_video_cross_model_acceptance tests.test_video_generation_execution_contract tests.test_video_benchmark_framework`
  - Result: **PASS** — 22 tests, `Ran 22 tests in 1.028s`, `OK`.
- Command: `python -m compileall -q tests/test_video_cross_model_acceptance.py agent/inference/video_generation_execution_contract.py agent/inference/video_benchmark_framework.py`
  - Result: **PASS** — completed without diagnostics; shell returned normally.
- Repository-root `git diff --check <BASE_SHA>..HEAD`: **PENDING** — no execution evidence supplied.

**Status:** focused Ruff, unittest and compile checks PASS. The complete local source-validation gate remains PARTIAL until the repository-root diff-check is run. The local HEAD/base SHA were not included in the supplied terminal output. These checks validate fixture/contract code only; real Wan/CogVideoX inference, visual review and hardware/resource qualification remain OPEN.

## 2026-12-10 — VG-02.D focused local validation ACCEPTED

Developer-reported macOS validation after fast-forward pull to local revision `51d6c2335`:
- Ruff: **PASS** — `All checks passed!` for all 11 targeted implementation/API/test files.
- Focused unittest suite: **PASS** — 62 tests, `OK`.
- Targeted compileall: **PASS** — completed without diagnostics.
- Repository-root `git diff --check e521bd0d27c5df237ccba6da251d708c46b7dda7..HEAD`: **PASS** — completed without diagnostics.

The Wan adapter emitted its expected one-second deadline log during the suite; the unittest process completed successfully with all 62 tests passing. The developer was already in `backend/`, so the redundant `cd backend` command returned “No such file or directory”; subsequent checks ran from the correct directory. The supplied evidence validates the focused source/regression slice only. MP4 remains container/timing inspected, not frame-decoded; visual quality, real model-backed generation and hardware qualification are separate gates.

**Status:** ACCEPTED — focused VG-02.D local code validation complete.

## 2026-12-10 — CU-J.2 Desktop validation update (TESTS PASS; ANALYZER CLEANUP PARTIAL)

Developer-local rerun from `desktop/`:
- Focused `flutter test test/computer_use_operation_service_test.dart`: **PASS**, all tests in the file passed.
- Full `flutter test`: **PASS**, 865 tests passed. The log line `WORKSPACE SCAN failed reason=invalid_entry_fields index=1` was emitted during the run, but the test process completed with `All tests passed!`; it is not a test failure in this run.
- `flutter analyze`: **182 issues**, comprising 180 info-level findings and 2 warnings (`invalid_use_of_visible_for_testing_member` on production calls to `ProviderResponseImages.embed`). Analyzer is not clean. The production method was annotated `@visibleForTesting` despite legitimate production use; removed that incorrect annotation. Also removed the redundant `dart:typed_data` import from the Operation service test.
- `dart format --output=none --set-exit-if-changed test/computer_use_operation_service_test.dart` reported the file as changed. Because `--output=none` does not write formatted content, formatting remains pending; do not treat this as a format PASS.

Source commits: 13d83614a957240e3aad32c005fc91460b7f8fb6 (production annotation correction), 66607a953552d4f81313f27e342956d54af05537 (test import cleanup). Local rerun of focused/full tests, formatter and analyzer is required after pulling these commits. The remaining info lints are recorded, not silently suppressed. CU-J.2 remains partial pending Desktop rerun and macOS OCR runtime/integration acceptance.


### Second developer-local validation report and follow-up correction

Developer-provided rerun after the prior fixture/import corrections:
- Ruff: **FAIL**, the same two `I001` findings remained because blank lines still separated first-party import modules. The imports have now been made contiguous.
- Focused unittest suite: **FAIL**, 62 tests run; 1 error remained in `test_returns_mp4_metadata_parsed_from_output`. Inspection found that `tests/test_diffusers_video_runtime_adapter.py` still encoded FullBox zero bytes as escaped text (`b"\\\\x00"`) rather than binary zero bytes. This fixture has now been corrected; no production parser behavior was changed.
- Targeted compileall: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.

Follow-up correction commits: `fcd5678b7f5944ae5159e99ab3d9086c0ee5db73`, `95752adc18015e86ad7ad251c0ad55aebe81b8f0`, `107f220893e93f4c9f0b93d9fa94bbf78f7fd70d`. The supplied validation predates these commits. Rerun Ruff and the focused unittest suite, plus compileall and diff-check, before acceptance. No PASS is claimed.

## 2026-12-10 — CU-J.2 Desktop local OCR consent payload regression (SOURCE CORRECTED; LOCAL RERUN PENDING)

Developer-local `flutter test` output reported one failing test: `sends separate explicit Visual Capture consent with Operation decision` expected the three pre-existing visual-consent fields but omitted the newly added default-off `visual_local_ocr_consent: false` field. The service correctly emits this independent consent field on every Operation decision. Updated the regression expectation to assert the explicit `false` value; production behavior and consent defaults are unchanged.

Correction commit: `3b0d6aa9664aecaba0cca708f9afd03a8ce9c0d6`. The same developer run reported 182 analyzer issues (including two `invalid_use_of_visible_for_testing_member` warnings); analyzer remains non-clean. The transcript does not include a conclusive format command result. Rerun the focused test first, then the full Desktop validation. No post-correction PASS is claimed; CU-J.2 remains partial pending Desktop validation and macOS OCR runtime/integration acceptance.

## 2026-12-10 — VG-02.D Multi-Format Output Inspection (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

**Implementation scope:** common AVI/MJPEG + MP4/ISO-BMFF inspector; Wan AVI adapter integration; Diffusers/CogVideoX MP4 metadata validation; bounded AVI/MP4 transient-asset signatures; nullable format-aware API inspection schema; MP4 parser and asset regressions.

**Implementation commits:** `cc0108ab0bb2fcb3bc1f72b1b0d0b9b6b42e4c60`, `13c4de75c35d5121ad10b5e124600e9b389b4f24`, `96ab50021c39d4a4ddc5be657d95863fe0453c7a`, `cf6e9641e25e0d1c4508c3dbbbd3b179c4d093b8`, `ff565ea68cfc6af08c632a0c8e4ae0ffa8edeba1`, `6d1706bdfd94a725391baee903d120f5489817cd`, `d201dd1f741a211eaf89db32e0db72bca3441159`, `661f0684f7e7d36380a8d058dd9e36441bc1a367`, `bdd4a222844efce3cada7ad8b19343ea76178715`, `cbc2062d946ca279f9c58e95ebb3800a736dc161`, `f55e5e6cd76c340a09b0400b1a419fedab0d3ca4`, `8e4af3a1096bbf4fde3b978aa5652cafe27cd48d`, `a717e520b3a749a0ef27d42c340df6380fb58b51`.

**Documentation commits:** roadmap `ddaba7719c8e5782b44106994f0eb606d6c69481`; contract `fd52865b85ea5bd216ee4afc0ef0b9cafbe4dcde`.


Additional API schema update commit: `ea972bea25aaaeb1b19fcae25a36585fd902f6c2`; metadata-only API regression: `c5bdba656d0f4de382c337690b0898c689d8d9de`.\n\nAdditional Diffusers adapter integration test commit: `4ecf6d8e8202a56b217037a15a5ae554271e3f96`; test import cleanup: `4cba232d429fda562c0d9f701700c045df3ade5f`; MP4 box/timebase hardening: `5d39bb4a2bbe44b44cced1c52f69bc8bd5f07c23`.


MP4 validation hardening and regression: implementation commit `001cd4976302d5fd09c3f6f7191cafcba1902311` enforces aggregate sample bytes against the bounded `mdat` payload and tighter movie/media duration agreement; regression commit `1493501864722d4545adf387470b4fcb5c82b4e2` covers sample payload overflow.

**Required developer-local validation from `backend/`:**
```bash
ruff check agent/inference/video_output_inspector.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/diffusers_video_runtime_adapter.py agent/inference/chat_video_asset_manager.py api/video_generation.py tests/test_video_output_inspector.py tests/test_diffusers_video_runtime_adapter.py tests/test_avi_video_inspector.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_chat_video_asset_manager.py tests/test_video_generation_api.py
python -m unittest tests.test_video_output_inspector tests.test_diffusers_video_runtime_adapter tests.test_avi_video_inspector tests.test_stable_diffusion_cpp_video_adapter tests.test_chat_video_asset_manager tests.test_video_generation_api
python -m compileall -q agent/inference/video_output_inspector.py agent/inference/avi_video_inspector.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/diffusers_video_runtime_adapter.py agent/inference/chat_video_asset_manager.py api/video_generation.py tests/test_video_output_inspector.py tests/test_diffusers_video_runtime_adapter.py tests/test_avi_video_inspector.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_chat_video_asset_manager.py tests/test_video_generation_api.py
```

**Required repository-root check:** `git diff --check <BASE_SHA>..HEAD`.

**Evidence/status:** No local command has been executed in the developer environment for this batch. Ruff, unittest, compileall and diff-check are **PENDING**. MP4 is container/timing inspected only; frame decode and pixel-quality metrics remain explicitly unavailable. WebM, fragmented MP4, MOV-only brands, audio inspection and human/model-backed quality acceptance are out of scope.


### Developer-local first validation report and source correction

Developer-provided local output from `backend/`:
- Ruff: **FAIL**, two `I001` import-order findings in the Diffusers and Wan video adapters.
- Focused unittest suite: **FAIL**, 62 tests run; 3 errors and 1 failure. The MP4 inspector and Diffusers errors originated from test fixtures encoding the text characters `\\x00` instead of binary zero bytes. The sample-payload-overflow assertion consequently failed before reaching its intended validation. The transient MP4 asset fixture had the same escaped-text issue and did not contain the expected `ftyp` signature at byte offset 4.
- Targeted compileall: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.

Corrected both MP4 binary fixtures and normalized the two import blocks to Ruff's requested order. The production MP4 parser and asset signature checks were not weakened or bypassed. Correction commits: `b2b4237bc8a5e963731fd89aaca8a1a51f1109b5`, `d1a59fd69ca189a9b9a763e6d860e40141521f91`, `f2a20b43fab7b570b352436dd3d07b2ef851652d`, `7a885a2193751aec0d75b8932d83327fe0b299b7`, `9008ab314eaf764a7f5871030cb591e50700ac42`. The supplied validation predates these corrections; rerun all four local commands before acceptance. No PASS is claimed.

## 2026-12-10 — CU-J.2 Desktop validation first run (FAIL; CORRECTION COMMITTED, RERUN PENDING)

Developer-provided local output from `desktop/`:
- `flutter pub get`: dependencies resolved successfully.
- `flutter test`: **2 failures** (the run reached 731 passing tests before completion). The supplied transcript identifies one failure in `test/macos_permission_manifest_test.dart`: `Runner/Configs/AppInfo.xcconfig` lacked the required `MYAGENT_MACOS_SIGNING_IDENTITY = -` default. The transcript does not expose the second failure's stack trace, so its cause remains unknown.
- `flutter analyze`: **182 issues** reported, including info-level lints and two `invalid_use_of_visible_for_testing_member` warnings; analyzer is not clean.
- No conclusive `dart format --output=none --set-exit-if-changed` result was included in the submitted output.

**Correction on main:** restored the default ad-hoc identity and empty Team setting in `AppInfo.xcconfig`, and included optional ignored `LocalSigning.xcconfig` at target-config scope so developer-local signing values can override the defaults. Team-bound App Group/XPC use still requires a valid local Apple Development identity and Team ID; the ad-hoc default is not evidence of XPC acceptance.
Source commit: `4dbd65124430f823bdc207e444cc380cf710c9ae`.

**Required local rerun from `desktop/`:**
```bash
git pull origin main
dart format --output=none --set-exit-if-changed lib test
flutter test
flutter analyze
```

**Status:** Desktop validation remains pending. Do not mark CU-J.2 accepted until the rerun is clean and the separate macOS OCR runtime smoke test/integration acceptance is completed.

## 2026-12-10 — VG-02.C focused local validation CLOSED

Developer-confirmed local validation on the committed `main` implementation:
- Ruff: **PASS** (`All checks passed!`).
- Focused unittest suite: **PASS**, 12 tests (`Ran 12 tests; OK`).
- Targeted compileall: **PASS**, no diagnostics.
- Repository-root `git diff --check 3527c67361770d863605f06722f84f4212f4b284..HEAD`: **PASS**, no diagnostics; command returned to the shell prompt.

**Status:** ACCEPTED — focused local source/regression validation complete for VG-02.C. This does not establish real model-backed inference, visual quality acceptance, actual backend/device selection, measured process memory/thermal performance, or hardware acceptance; those remain separate acceptance gates.

---

## 2026-12-10 — VG-02.C post-fix local validation update

Developer-reported local validation from `backend/` after the VG-02.C corrections:
- Ruff: **PASS** (`All checks passed!`).
- Focused unittest suite: **PASS**, 12 tests (`Ran 12 tests; OK`).
- Targeted compileall: **PASS**, no diagnostics; the command completed and the shell prompt returned.
- Repository-root `git diff --check`: **not included in the submitted terminal output; still pending confirmation**.

This closes the developer-local lint, focused unit-test and compile gates only. The repository whitespace check is not marked PASS until its output is confirmed. Real model-backed inference, visual review, actual backend/device proof, process-memory/thermal instrumentation and hardware acceptance remain separate gates.

---

## 2026-12-10 — VG-02.C validation-driven corrections (POST-FIX LOCAL VALIDATION PENDING)

Developer-local output reported one Ruff TRY004 finding and one focused unittest failure. The implementation now raises TypeError for a non-string metric name. The comparison regression no longer assumes an undocumented positional ordering of metric deltas; it asserts that the common frame_count metric is present, and a dedicated regression covers the invalid metric-name type. These changes correct input-type semantics and remove an order-dependent test expectation without changing comparison scope or metric calculations.

Correction commits: 617207da953711dc96a07aef8e82c50fc50ee860, 7e6da370ed8c81442c551be5b4076094e9f5b399.

Required developer-local rerun from backend/:
```bash
ruff check agent/inference/video_benchmark_framework.py tests/test_video_benchmark_framework.py
python -m unittest tests.test_video_benchmark_framework
python -m compileall -q agent/inference/video_benchmark_framework.py tests/test_video_benchmark_framework.py
```

Required repository-root check:
```bash
git diff --check 3527c67361770d863605f06722f84f4212f4b284..HEAD
```

No post-fix local validation PASS is claimed. Real model-backed inference, visual review, actual backend/device proof, process-memory/thermal instrumentation and hardware acceptance remain separate gates.

## 2026-12-10 — CU-J.2 follow-up test repair (LOCAL RERUN PENDING)

Developer-local rerun after the prior correction reported **1 failed, 73 passed, 21 subtests passed**. The failing test referenced `first` after a previous cleanup accidentally removed its assignment; Ruff reported the import block plus undefined/unused `first` references. Corrected by restoring `first = self.admit()` in the durable/idempotent admission test, removing the truly unused assignment in the scope-mismatch test, and formatting the operation-model import. Commit: `4d303f2e9858008a22c64440d74d6da7e9a3b31c`. Compileall produced no diagnostics. Post-repair pytest/Ruff/compileall are pending; no PASS is claimed.

## 2026-12-10 — CU-J.2 Backend validation failure and source correction (LOCAL RERUN PENDING)

**Developer-reported pre-correction results from `backend/`:**
- Focused pytest command: **1 failed, 73 passed, 21 subtests passed**. The failing multi-application test attempted to build a canonical Operation with two application targets; `ComputerUseOperation.from_proposal` correctly rejects this before consent approval because Contract v1 requires exactly one application.
- Ruff: **8 errors** — UP017, three TRY004 findings, RUF012, SIM117 and two F841 findings.
- Targeted compileall produced no diagnostics; the terminal transcript did not include a separate exit-code assertion.
- AnyIO emitted a non-blocking `PytestRemovedIn10Warning`.

**Corrections on main:** the regression now asserts the single-application validation boundary and separately verifies missing capture consent is rejected. Approval-store fixes apply `datetime.UTC`, annotate the mutable state collection as `ClassVar`, and use `TypeError` for invalid object types. Test cleanup combines context managers and removes unused local assignments. Commits: `62d7d270f10638332d6d458c8f71ca0c1a128bad`, `da9efe2713b106c45f3b2c54f32bc74c61cd11b1`, `f0951697093b4872580853a0bb925a097db46d01`.

**Required developer-local rerun from `backend/`:**
```bash
git pull origin main
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/approval_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/approval_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py
```

**Status:** POST-FIX LOCAL VALIDATION PENDING. No PASS is claimed. Desktop format/test/analyze, Swift type-check and macOS OCR smoke validation remain separate CU-J.2 acceptance gates.

## 2026-12-10 — VG-02.C Universal Benchmark Framework (LOCAL VALIDATION PENDING)

**Source commit:** `67170ac440f1daeb013fd715a3fcaa2ac1e7b38b`.
**Regression tests:** `0768a81c3b763924ea5eda24cc81fadb28cc43bc`.
**Protocol:** `06fd2a8878580fc9386d16a7e2a6bea61d4c516b`.
**Roadmap:** `bbe240490868d4068e45f74d9f8f0c274be13338`.
**Parent revision for diff-check:** `3527c67361770d863605f06722f84f4212f4b284`.

**Required developer-local validation from `backend/`:**
```bash
ruff check agent/inference/video_benchmark_framework.py tests/test_video_benchmark_framework.py
python -m unittest tests.test_video_benchmark_framework
python -m compileall -q agent/inference/video_benchmark_framework.py tests/test_video_benchmark_framework.py
```

**Required repository-root check:**
```bash
git diff --check 3527c67361770d863605f06722f84f4212f4b284..HEAD
```

**Evidence:** not executed in the assistant editing environment. No Ruff, unittest, compileall or diff-check PASS is claimed. Developer-local execution is the acceptance gate.

**Status:** SOURCE COMMITTED; LOCAL VALIDATION PENDING. Real model-backed runs, visual review, trustworthy per-process memory/thermal instrumentation, actual backend/device proof and hardware acceptance remain separate gates.

## 2026-12-10 — VG-02.B Ruff correction (POST-FIX VALIDATION PENDING)

**Developer-reported findings:** Ruff UP017 for `timezone.utc` and BLE001 for catching an arbitrary observer exception. The 13 focused unittests had passed; compileall and repository-root `git diff --check` had completed without diagnostics. Ruff had two findings, so the VG-02.B local validation gate was not accepted.

**Correction:** switched to `datetime.UTC`. Retained a deliberately broad catch only around the optional observer callback and added a targeted BLE001 suppression with rationale: arbitrary telemetry sink failures must not change inference outcomes, as required by the observability contract.

**Source commit:** `66fe653cf767f0fda51b19f9e334f55258e8542b`.

**Required rerun from `backend/`:**
```bash
ruff check agent/inference/video_runtime_observability.py agent/inference/video_generation_execution_contract.py tests/test_video_runtime_observability.py tests/test_video_generation_execution_contract.py

python -m unittest tests.test_video_runtime_observability tests.test_video_generation_execution_contract

python -m compileall -q agent/inference/video_runtime_observability.py agent/inference/video_generation_execution_contract.py tests/test_video_runtime_observability.py tests/test_video_generation_execution_contract.py
```

**Required repository-root check:**
```bash
git diff --check 9ffbbc57e9e5021495409cf0a2dc5562dae3ace2..HEAD
```

**Status:** POST-FIX VALIDATION PENDING. No post-fix PASS is claimed.

### VG-02.B follow-up instrumentation/test refinement

Execution-registry driver-resolution failures now emit the same stable failure event before dispatch; the focused execution-contract test asserts the dispatch/completion event sequence. Test imports were normalized. Follow-up commits: `0184f1e8ac3c04f5aa86064b4b69ce2982cacd54`, `5a092d44940c56bb19156d89d44d2796e2727d1f`, `7abb367d47085e5bc0db1d210af6a0c432e56a9f`. Developer-local Ruff, focused unittests, compileall and root diff-check remain pending.

## 2026-12-10 — VG-02.B Unified Runtime Observability (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source commits:** 834a2639a1aa3ba54284957405bc2584eb256390, bb0f0cb6cb4d62a43361cd92d208cdbaad510172, b23a1e4873ab6221f8eba0d02c15db8ed847405b, 7b23f6b64eb3ba9f5845130b8a408f0b9b82bba3, 56c6b71bb985b840bbb52bf71edfed51b7bef6ac.

**Implemented slice:** immutable event envelope; request/runtime/model correlation; stable driver dispatch/completion/failure/cancellation events; allowlisted bounded attributes; thread-safe bounded in-memory recorder with eviction count; best-effort observer delivery; execution-registry instrumentation. The current Wan Chat path is not migrated and VG-02.6 output inspection is unchanged.

**Required developer-local validation from `backend/`:**
```bash
ruff check agent/inference/video_runtime_observability.py agent/inference/video_generation_execution_contract.py tests/test_video_runtime_observability.py tests/test_video_generation_execution_contract.py

python -m unittest tests.test_video_runtime_observability tests.test_video_generation_execution_contract

python -m compileall -q agent/inference/video_runtime_observability.py agent/inference/video_generation_execution_contract.py tests/test_video_runtime_observability.py tests/test_video_generation_execution_contract.py
```

**Required repository-root check:**
```bash
git diff --check 9ffbbc57e9e5021495409cf0a2dc5562dae3ace2..HEAD
```

**Evidence:** not run in the assistant editing environment. No Ruff, unittest, compileall or diff-check PASS is claimed. Developer-local execution is required by project policy.

**Status:** SOURCE COMMITTED; LOCAL VALIDATION PENDING. Persistent telemetry, remote export, OpenTelemetry, production Wan Chat migration, stage timings, per-process memory and actual accelerator/device proof are out of scope.

## 2026-12-10 — CU-J.2 local OCR consent/route integration (SOURCE COMMITTED; LOCAL VALIDATION NOT RUN)

**Source/test revision:** `074df5aac671bd577da82bfd212406179cf8250b`.

**Implemented slice:** distinct Operation-bound `local_ocr` consent; authenticated per-Operation Backend OCR route; enabled-local-Provider and evidence ownership checks; ProcessManager Request cancellation and Operation-deadline enforcement; Desktop default-off consent control for original local Ollama; bounded untrusted OCR text passed only to that local model; ephemeral per-run cache; Backend and Desktop regression source.

**Required developer-local validation:**

Backend, from `backend/`:
```bash
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/approval_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/approval_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py
```

Desktop, from `desktop/`:
```bash
dart format --output=none --set-exit-if-changed lib/main.dart lib/services/computer_use_operation_service.dart lib/widgets/conversation_timeline.dart test/computer_use_operation_service_test.dart test/widgets/conversation_timeline_test.dart
flutter test test/computer_use_operation_service_test.dart test/widgets/conversation_timeline_test.dart
flutter analyze lib/main.dart lib/services/computer_use_operation_service.dart lib/widgets/conversation_timeline.dart test/computer_use_operation_service_test.dart test/widgets/conversation_timeline_test.dart
```

macOS, from `backend/`: `swiftc -typecheck agent/computer_use/local_ocr_vision.swift`, followed by a non-sensitive OCR smoke test through an approved local-Ollama Operation.

**Result:** NOT RUN in this environment. No local PASS is claimed. CU-J.2 remains partial pending developer-local Backend/Desktop validation and macOS runtime acceptance.

---

## 2026-12-10 — CU-J.2 local OCR developer validation feedback and corrections

**Developer-reported initial run:** `python -m pytest -q tests/test_computer_use_local_ocr.py` produced 1 failure, 10 passed and 9 subtests passed; the AnyIO `CallSpec2` deprecation warning was non-blocking. The failing sensitive-redaction case showed that the broad label regex treated the value `secret-value` as another sensitive label, keeping the one-line redaction state active and incorrectly redacting the following `Continue` line. Ruff reported I001 in the adapter and three SIM117 findings in the tests. The shell sequence reached compileall without diagnostics, but this is not a rerun after corrections.

**Corrections committed:** sensitive-label matching now requires a label terminator (end-of-line or colon), so a credential value containing the word `secret` does not re-arm the adjacent-line redaction state. Test context managers were consolidated and indentation corrected; the adapter import block was reordered. Commits: regex fix `576165d326fc5c5cfcd9e79c92074aa771dcf221`, import cleanup `66d3fc51ee9ee6886a83cd8662c1e4bebda7c38f`, test context cleanup `6f947481c149bf292bb88ae62e297d7626a4d76f`, `482c5464d76e63daedb467174bda1ac27c931a91`, `74a8b9101553fe122a373450ee87b51e46752659`.

**Required developer rerun from `backend/`:**
```bash
python -m pytest -q tests/test_computer_use_local_ocr.py
ruff check agent/computer_use/local_ocr.py tests/test_computer_use_local_ocr.py
python -m compileall -q agent/computer_use/local_ocr.py tests/test_computer_use_local_ocr.py
```

**Status:** correction commits are on `main`; post-fix local pytest/Ruff/compileall evidence is still pending. CU-J.2 remains partial pending its Desktop/API consent integration and macOS Swift/OCR smoke validation.

---

## 2026-12-10 — VG-02.6 focused local validation ACCEPTED

**Validated local revision:** `482c5464d76e63daedb467174bda1ac27c931a91` (developer fast-forwarded from `bb1ed7204` to this revision before running the checks).

**Developer-reported macOS validation after the cancellation-cleanup Ruff correction:**
- Focused unittest command covering AVI inspector, video adapter, transient asset manager and video-generation API: **52 tests, PASS** (`Ran 52 tests in 5.871s; OK`).
- Ruff over all eight VG-02.6 implementation/test files: **PASS** (`All checks passed!`).
- Targeted `python -m compileall -q`: **PASS**, no diagnostics.
- Repository-root `git diff --check d7270c0d8f35b83ad4dba316b82d00772f4b6215..HEAD`: **PASS**, no diagnostics.

The `Wan video generation exceeded its 1s deadline` line appeared during the focused suite; the unittest process completed with `OK`, so it is recorded as a non-failing timeout-test log message.

**Status:** `ACCEPTED — Local Validation Complete` for the VG-02.6 focused source/regression slice and its lint, compile and whitespace checks. This does **not** establish real Wan model-backed generation, human visual quality acceptance, measured M-series latency/memory/thermal performance, or verified actual backend/device selection. Those remain separate open gates.

---

## 2026-12-10 — VG-02.6 output inspection and observability (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Source commits:** AVI inspector `5bca87d76bab0c822de3358fc7bdd5a74b0074d4`; adapter `83d8930e6e2d243b4fbbfe8aedf2b404650c2922`; API `e99f9e703a95ff6447104701617c2c03b0cba47b`; transient asset manager `b6c4981fced532bad3ea292287c27f02dd364e17`.

**Follow-up evidence corrections:** distinguish planned CPU backend from unverified actual backend/device; flag all-black and all-white frames; expose per-channel RGB means and variances alongside luma metrics. RGB implementation/schema/test commits: inspector `70ed6085aea4c933b5d5178307a4611991cad30c`; API `8172b8006bb23be2fa529e02d70f633dcf1a4a63`; adapter `dc178489a9dc0589729708a544e38bcfb1bb586d`; API test `4110895e83dec0367cd5de22d2ba18a5f33f9e28`; inspector test `3e54c0651611af08c1c792950cb536e79460570b`. Commits: adapter `5aed28bdf4c93d38644d486962de95cceb83abe1`; API schema `d50b9840c4e768316a5c9c9e16ef190914f29671`; inspector `e8194cf38d955de0b76578961c813ff785acb4fc`; adapter regression `d15b6eb67b39088807ed221680c459c1a26abe8a`; API regression `d338dc4d66f6633a3c68a17b9a76cba834a1bc56`.

**Regression commits:** AVI inspector `e9c9e96b03c2dd462149cf2476c8c9287fc015aa`; adapter `6232d7c7a78ce4def15af1db62111a7a9efb7ffd`; API `36ef6f90f2e0b68854d64177c28f68f19ad9320c`; transient asset manager `bd55e9f02554162f0da1bad95936a977cc40fdae`.

**Scope:** sequential MJPEG frame decode; AVI stream/dimension/count/timebase checks; luma/variance and blank/near-uniform signals; typed API/asset diagnostics; privacy-safe bounded CLI logging; explicit unavailable stage timing/peak memory and unverified device selection.

**Async inspection and timing follow-ups:** adapter async I/O/inspection `43817287b54eb90e791bf38fb756ba7b5c1400cb`, earlier worker lifecycle `54c95d176e59a2240c778ed575b0fb82789e72de`, adapter timing `ab8c71c367f492937b7a34a13a3c053a9a3a6ae6`, API schema `482094c680f44662827c0ab179cb961f63474472`, adapter cancellation/event-loop regression `b64d106db2b21d41b7a91384d0426b77cc9a1cd4`, adapter timing regression `30e32689dab014f52aa6f5121410856172e0b192`, API fixture `cac93bb0c09e1e19c4ccb60cc8a1533dc71f2607`; AVI frame-byte bound `0e14083b60e9da92576059df1a791df96723d316`, stream-start validation `095f8347980250d6d19ca29cf077a369c7fad12c`, accepted MJPEG bit-depth variants `fa8a01b72d204abc80cd814c6f5506cb6d0b1304`, RGB-variance uniformity `f778ca8437fec38246374e4a9b82b18101d81cc6`, inspector test `f6477e0df46c1739ccb96cb47ac05c999ed48ecb`.

**Additional diagnostics follow-ups:** actual-backend warning `114dccd5bdc83caeb1f1c5930e422eddbf76bc86`; RGB inspection/schema/adapter commits `70ed6085aea4c933b5d5178307a4611991cad30c`, `8172b8006bb23be2fa529e02d70f633dcf1a4a63`, `dc178489a9dc0589729708a544e38bcfb1bb586d`; API/adapter tests `4110895e83dec0367cd5de22d2ba18a5f33f9e28`, `2acbfa28c1f2815f36e661506be77a11d33e0851`, `53ffa20740b684579ce87edf930749676dd9fbff`; blank-frame classification/tests `926d3e57a32fb846c435944f37ca5c2110eca333`, `4327d24f44a7f54a3cbdf2bb206e163c56e95a28`, `3e54c0651611af08c1c792950cb536e79460570b`.

**Required developer-local commands from `backend/`:**
```bash
python -m unittest tests.test_avi_video_inspector tests.test_stable_diffusion_cpp_video_adapter tests.test_chat_video_asset_manager tests.test_video_generation_api
ruff check agent/inference/avi_video_inspector.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/chat_video_asset_manager.py api/video_generation.py tests/test_avi_video_inspector.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_chat_video_asset_manager.py tests/test_video_generation_api.py
python -m compileall -q agent/inference/avi_video_inspector.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/chat_video_asset_manager.py api/video_generation.py
```

**Required repository-root check:** `git diff --check d7270c0d8f35b83ad4dba316b82d00772f4b6215..HEAD`.

**Not run / still required:** real Wan model-backed generation; inspection of the generated clip by a human; fixed prompt/model/seed/profile benchmark on each claimed M-series host; measured latency, memory and thermal evidence. Per-stage timings and per-process peak memory remain unavailable on the current monolithic CLI; actual device selection remains unverified.

**Status:** SOURCE + REGRESSION COMMITTED; developer-local validation pending. No test, static-check, inference-quality or hardware PASS is claimed.

---

## 2026-12-10 — CU-J.2 local OCR source slice (LOCAL VALIDATION PENDING)

**Source commits:** Python adapter `c2ba4a0028635f7f25b35b6e43fe6b60f487b78c`; Swift Vision helper `59a6aef6499c01c644470783cfa3b1d0556f3427`; focused tests `34476d0098feac90b0b2fb67fe19a9d91789a98e`. Adapter hardening: `0ef3bf83d4c2e462d6ac65ac20b0ec3334d8eeb1`; test cleanup: `1cd388c3e220cd441e19d36f210013489156eb4a`.

**Scope:** bounded local Apple Vision OCR over one Operation-owned PNG; distinct exact-destination consent validator; managed ProcessManager invocation; private temporary input cleanup; bounded typed output; sensitive-text redaction; no image bytes in result.

**Required developer-local commands from `backend/`:**
```bash
python -m pytest -q tests/test_computer_use_local_ocr.py
ruff check agent/computer_use/local_ocr.py tests/test_computer_use_local_ocr.py
python -m compileall -q agent/computer_use/local_ocr.py tests/test_computer_use_local_ocr.py
```

**Additional macOS gates:** compile/type-check the Swift helper with the project's deployment SDK and run a non-sensitive OCR fixture smoke test. Validate cancellation/timeout cleanup and inspect that the temporary image file is removed. The OCR adapter is not yet connected to a Desktop-issued `local_ocr` consent or API route; this is an explicit integration gap, not permission to reuse capture or local-model consent.

**Status:** SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION AND END-TO-END CONSENT/ROUTE INTEGRATION PENDING. No pytest, Ruff, compileall, Swift or OCR runtime PASS is claimed.

---

## 2026-12-10 — VG-02.5 local validation findings and source correction (LOCAL RERUN PENDING)

**Developer-reported pre-correction results on pulled main:**
- Ruff: FAIL — SIM117 in `tests/test_video_generation_scheduler.py` due to nested context managers.
- Focused scheduler unittest: PASS — 25 tests completed with `OK`.
- Targeted compileall: no diagnostics were shown; the terminal transcript did not include an explicit exit-code check.
- Repository-root `git diff --check`: FAIL — trailing whitespace on the source-commit metadata line in this log.

**Corrections committed on main:**
- Combined the two `patch.object` contexts and `assertRaises` into one parenthesized `with` statement in the focused scheduler regression.
- Removed the trailing Markdown hard-break spaces from the VG-02.5 source-commit metadata line above.

**Correction commit:** test `841ca41a3f1c8cf29eacb9cead87fa9d7517fec3`; documentation correction is recorded in the subsequent commit history.

**Required local rerun:** focused Ruff, scheduler unittest, targeted compileall and the same repository-root diff-check command against the corrected main HEAD. The 25-test PASS predates the Ruff correction; no post-correction PASS is claimed.

---

## 2026-12-09 — VG-02.5 resource-monitor completion race (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source commit:** 86525f08706fe5173a6426f399f0dbe783d67251.
**Regression commit:** a0ce859b7c2a5ccfe4b69eb959c94b19cb7e6125.

Changed scheduler completion ordering so a completed in-flight memory/thermal monitor is awaited before returning a simultaneously completed operation result. This prevents resource-pressure failures from being masked by a near-simultaneous successful operation. Added test_monitor_pressure_wins_when_operation_finishes_in_same_turn.

**Required local commands after pulling latest main:**
```bash
cd backend
ruff check agent/inference/video_generation_scheduler.py tests/test_video_generation_scheduler.py
python -m unittest tests.test_video_generation_scheduler
python -m compileall -q agent/inference/video_generation_scheduler.py tests/test_video_generation_scheduler.py
cd ..
git diff --check fc638da0d61b76ebdebf68b79fe57b6b5344a463..HEAD
```

**Status:** source and regression committed; developer-local validation pending. No Ruff, unittest, compileall or diff-check PASS is claimed for these commits. The change does not alter CLI topology, model inference, stage independence or accelerator eligibility.

---

## 2026-12-09 — VG-02.5 repository diff-check rerun PASS

Developer-reported macOS evidence: from the repository root, `git diff --check 9a127fb60f16e0c8d114c7f351d3589a26e69603..HEAD` returned to the shell prompt with no diagnostics. This confirms the requested commit-range whitespace/error-marker check passed on the developer's local HEAD. The exact local HEAD SHA was not included in the terminal output, so this record does not assign a revision identifier. Together with the previously reported focused Ruff, 12 adapter unittests and targeted compileall PASS, the adapter cancellation regression's focused local validation checklist is complete. This is not evidence of independent stage execution, durable artifact handoff, real Wan inference/output quality, Metal/ANE qualification or hardware acceptance.

---

## 2026-12-09 — CU-J.1 Ruff correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Developer-reported pre-correction evidence:** the focused pytest command completed with 46 passed and 15 subtests passed (one non-failing AnyIO deprecation warning). The same report showed 19 Ruff findings across the two source files and the VisualEvidenceStore test. These test results predate the correction below and are not post-fix validation.

**Source correction on main:**
- Moved `Mapping` to `collections.abc`, adopted `datetime.UTC`, and sorted the API import block.
- Kept the three intended broad exception boundaries fail-closed and explicitly scoped their BLE001 suppressions; unexpected retry-ledger failures return unavailable, and post-decision feedback failures remain isolated from durable decisions.
- Changed the invalid durable Session type signal to `TypeError`, combined the nested action predicate, and removed the redundant UTC-Z string replacement while preserving timezone-aware deadline checks.
- Removed the unused test import and combined nested test context managers.

**Required local commands on this commit:**
```bash
cd backend
python -m pytest -q \
  tests/test_computer_use_visual_evidence_store.py \
  tests/test_computer_use_operation_api.py
ruff check \
  agent/computer_use/visual_evidence_store.py \
  api/computer_use_approvals.py \
  tests/test_computer_use_visual_evidence_store.py \
  tests/test_computer_use_operation_api.py
python -m compileall -q \
  agent/computer_use/visual_evidence_store.py \
  api/computer_use_approvals.py
cd ..
git diff --check
```

**Source/test commits:** VisualEvidenceStore `61bbbf954a6bb7b99ec2d545d07f2b41bcf574bf`; approvals API `53efa3862c45805fc9180bea6c48083a2cc277b7`; focused test `9705d60101f3b5b87f24d847766a14e13bc85cc5`.

**Status:** source/test corrections committed; developer-local rerun pending. No post-correction pytest, Ruff, compileall or diff-check PASS is claimed. Live macOS TCC/ScreenCaptureKit and Provider Vision acceptance remain separate gates.

---

## 2026-12-09 — VG-02.5 cancellation cleanup regression (DEVELOPER-REPORTED LOCAL PASS)

**Validated revision:** `b507152ce193ac3b6c9ef069dfbb3935cc7b790a` (after fast-forward pull from `origin/main`).  
**Test source commit:** `4bb538f94c689774c15ce1a023a4b6a0ef44a84a`.

Developer-reported macOS results:
- `ruff check agent/inference/stable_diffusion_cpp_video_adapter.py tests/test_stable_diffusion_cpp_video_adapter.py`: PASS.
- `python -m unittest tests.test_stable_diffusion_cpp_video_adapter`: PASS, 12 tests in 4.686s. The logged one-second generation deadline message is expected from the timeout regression; the suite completed with `OK`.
- Targeted `compileall`: PASS.
- `git diff --check`: NOT RUN successfully; the supplied base revision was mistyped and Git returned `fatal: ambiguous argument`. This is a command/reference error, not a reported whitespace failure. Re-run using the exact base SHA below.

Correct diff-check base from the preceding validated source baseline: `9a127fb60f16e0c8d114c7f351d3589a26e69603`. Run from repository root:
```bash
git diff --check 9a127fb60f16e0c8d114c7f351d3589a26e69603..HEAD
```

**Scope:** adapter cancellation regression validated locally. This does not qualify independent stage processes, durable stage artifact handoff, real Wan inference/output quality, Metal/ANE, or hardware performance.


## 2026-12-09 — VG-02.5 generation-process cancellation regression added (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Test commit:** `4bb538f94c689774c15ce1a023a4b6a0ef44a84a` (`backend/tests/test_stable_diffusion_cpp_video_adapter.py`).

Added a POSIX adapter regression that starts the managed CLI, waits for it to publish its PID and private temporary-directory path, cancels the owning generation task, and asserts that the process has exited and the temporary directory has been removed. This directly exercises the cancellation scope advertised by the capability contract (`generation_process_group`) and the adapter's owned cleanup boundary. No runtime implementation or scheduling behavior changed.

**Validation:** Not run in this source-edit session. Developer-local Ruff, focused adapter unittest, targeted compileall and root diff-check are required. No PASS is claimed.

**Not established:** descendant-process behavior beyond the process-group implementation, independent stage processes, durable stage artifact handoff, real Wan inference or accelerator qualification.

---

## 2026-12-09 — VG-02.5 execution-topology API contract validation PASS

**Developer-reported macOS revision:** latest main after the execution-topology API and regression commits (d54076a8, 5a1f7304); git pull --ff-only origin main returned "Already up to date."

- ruff check api/video_generation.py tests/test_video_generation_api.py: PASS (All checks passed!).
- python -m unittest tests.test_video_generation_api: PASS (25 tests; suite completed OK).
- python -m compileall -q api/video_generation.py tests/test_video_generation_api.py: PASS (compileall PASS).
- Repository-root git diff --check 8bf330fa5..HEAD: PASS (diff-check PASS).

**Validated scope:** the typed capability response's exact execution_topology contract and focused video-generation API regression suite, plus targeted lint, compile and whitespace checks. These results were reported by the developer from the pulled local revision.

**Not established:** independent stage processes, durable stage artifact handoff, real Wan inference/output quality, Metal/ANE qualification, or M-series thermal/memory acceptance. Runtime remains single-process serial CLI and CPU-only.

---

## 2026-12-09 — VG-02.5 execution-topology capability contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source commits:** API `d54076a87f34c6f9e96a9983bc30ae1b64e3d32b`; API regression `5a1f73042ebe9a6278b54d48031c0853788c52cf`.

The typed `GET /api/v1/video-generation/capabilities` response now publishes `execution_topology` with `execution_mode=single_process_serial_cli`, `independent_stage_processes_enabled=false`, `durable_stage_artifact_handoff_enabled=false`, and `cancellation_scope=generation_process_group`. The API test asserts the complete object.

**Validation:** Not run in this source-edit session. Developer-local focused Ruff, `python -m unittest tests.test_video_generation_api`, targeted compileall and repository-root `git diff --check` are required after pulling. No PASS is claimed. This contract disclosure does not implement independent stage processes or alter runtime behavior.

---

## 2026-12-09 — VG-02.5 adapter qualification regression matrix validation PASS

**Developer-reported revision:** `0b97fc33b350ac260ae19f93ffcb945b7d8b9b51`, pulled by fast-forward from `00bed22c5`.

- `ruff check agent/inference/stable_diffusion_cpp_video_adapter.py tests/test_stable_diffusion_cpp_video_adapter.py`: PASS (`All checks passed!`).
- `python -m unittest tests.test_stable_diffusion_cpp_video_adapter`: PASS (11 tests; suite completed `OK`). The `Wan video generation exceeded its 1s deadline` warning is emitted by the intentional timeout regression; it did not fail the suite.
- Targeted `python -m compileall -q ...`: PASS (`compileall PASS`).
- Repository-root `git diff --check d9be4aa56c99821552f5e414c4744243bb440535..HEAD`: PASS (`diff-check PASS`).
- `git pull --ff-only origin main`: PASS; fast-forward from `00bed22c5` to `0b97fc33b`.

**Validated scope:** expanded adapter regressions reject Metal and ANE assignments at all six mapped stages, and reject malformed, incomplete, reordered and duplicate stage plans before CLI execution. This confirms adapter-side CPU-only enforcement and test/lint/compile/whitespace hygiene on the reported revision.

**Not established:** actual Wan model inference, output quality, independent stage processes, Metal/ANE Runtime qualification, or M-series thermal/memory acceptance. The validation evidence is local developer-reported; it is not represented as a run by CI or this assistant.

## 2026-12-09 — VG-02.5 adapter qualification local evidence and regression expansion

**Developer-reported revision:** `00bed22c58bec3f36c397c2988bf28ced4a08b21` (the revision pulled immediately before the supplied validation commands).

- `ruff check agent/inference/stable_diffusion_cpp_video_adapter.py tests/test_stable_diffusion_cpp_video_adapter.py`: PASS (`All checks passed!`).
- `python -m unittest tests.test_stable_diffusion_cpp_video_adapter`: PASS (10 tests; suite completed `OK`). The one-second Wan deadline warning was emitted by the intentional timeout regression and did not fail the suite.
- Targeted `compileall -q`: command was issued and no diagnostics were shown; an independent exit code was not supplied.
- Repository-root `git diff --check`: command was issued, but its output and exit code were not included in the supplied transcript; not recorded as PASS.

**Follow-up regression hardening committed:** expanded accelerator rejection coverage from model-load/denoising to every required stage (model load, text encoding, latent initialization, denoising, frame decode and video encoding), for both Metal and ANE. Added malformed/noncanonical plan rejection cases (non-tuple, missing stage, reordered stages and duplicate stage). These tests are on the subsequent main revision and require a fresh local rerun. No post-change PASS is claimed.

## 2026-12-09 — VG-02.5 adapter-side CPU-only enforcement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source:** `backend/agent/inference/stable_diffusion_cpp_video_adapter.py`. The adapter now rejects every non-CPU backend in the stage plan with `TASK_UNSUPPORTED` before CLI launch. This closes a trust-boundary gap: previously the adapter accepted a caller-created Metal plan even though the installed Runtime was registered CPU-only. The scheduler remains CPU-only; no accelerator route is enabled.

**Regression:** `backend/tests/test_stable_diffusion_cpp_video_adapter.py` now attempts Metal and ANE assignments for both model parameter residency (`MODEL_LOAD`) and denoising. The fake CLI is configured to fail if launched, proving the rejection must occur before process execution.

**Validation:** Not run in this source-edit session. Developer-local Ruff, `python -m unittest tests.test_stable_diffusion_cpp_video_adapter`, targeted compileall and repository-root `git diff --check` are required after pulling. No PASS is claimed. This does not close real Wan inference, Metal/ANE qualification or M-series hardware acceptance.

---

## 2026-12-09 — CU-J.0 repository diff-check rerun PASS

Developer-reported local macOS evidence after `git pull --ff-only origin main` returned `Already up to date`: `git diff --check d9be4aa56c99821552f5e414c4744243bb440535..HEAD` emitted no diagnostics and the immediately-following `echo $?` returned `0`. This confirms the repository-root diff-check passed against the pulled `main` revision. This result validates whitespace/error-marker hygiene only; it does not rerun or extend the planner Ruff, unittest or compileall evidence, and it is not a runtime or hardware acceptance result.

---

## 2026-12-09 — CU-J.0 developer-local focused validation and whitespace correction (PARTIAL PASS; DIFF-CHECK RERUN PENDING)

**Developer-reported command results on pulled revision `4fa98e3e3`:**
- `git pull --ff-only origin main`: PASS; fast-forward from `d737ece98` to `4fa98e3e3`.
- Focused Ruff for `video_resource_planner.py` and its test: PASS (`All checks passed!`).
- `python -m unittest tests.test_video_resource_planner`: PASS (15 tests).
- Targeted `compileall`: no diagnostics reported.
- Repository-root `git diff --check d9be4aa56c99821552f5e414c4744243bb440535..HEAD`: FAIL due to 15 trailing-whitespace lines across project context, CU-J source reconciliation, validation log, Session Contract and CU-J roadmap. The output did not include shell exit codes for compileall; no independent exit-code claim is made.

**Correction committed on main:** replaced the affected Markdown trailing-space hard breaks with explicit backslash hard breaks in all five files, preserving rendered line breaks. This is a documentation-only correction; no application source changed.

**Correction commits:** `a515c901701a2719a03b11f9959435c36e9d94c0`, `4c7d4063871d23679f7572cd310644921c6cbd81`, `fc52b079079436451235b5dc8b2f9b10599bd5a0`, `8469c660eb8e1734af0d65097f91ebd25eebdf20`, `118733ef319b57d83c6f97d0cd92c1e0791f22e3`.

**Disposition:** planner Ruff and 15 unit tests passed on the developer-tested revision. The diff-check failure has been corrected in source; developer-local rerun of root `git diff --check` is pending. No post-correction diff-check PASS is claimed.

---



## 2026-12-09 — CU-J.0 source reconciliation and one-application invariant correction (LOCAL VALIDATION PENDING)

**Frozen inspection baseline:** main at `0adf7ead7fcaa2efe116f429abf0549c6e6ca4c9`. \
**Source correction:** `backend/agent/computer_use/operation_models.py`, commit `a5eb5d13e19136d0f246aa59bbda968c2503fbc3`. \
**Regression:** `backend/tests/test_computer_use_operation_contract.py::test_operation_rejects_multiple_application_targets_even_with_exact_action_plan`, commit `cb26ee1959e55639e8b875708ee4db5e83e949f2`.

**Source review:** reconciled ADR-073/ADR-080/ADR-139, canonical Session Contract, Provider Tool definitions/consumer, per-Operation Chat/Approval API, Operation model/approval/admission/execution, production and candidate Action catalogues, AX observation/snapshot registry, ScreenCaptureKit Runner bridge, VisualEvidenceStore, dual observation, target resolver, native input and current Backend/Desktop test inventory. Detailed report: `docs/computer-use/CU-J_SOURCE_RECONCILIATION.md`.

**Finding/correction:** the Operation model previously accepted multiple application targets when an explicit action_plan was present, although ADR-080 requires one application per Operation and the plan bound to the first target. Proposal validation now requires exactly one application target. No schema-version or digest-format change was made. Existing persisted records are not rewritten.

**Validation commands:** not run in this environment. Developer-local focused pytest, Ruff and compileall remain pending. No PASS is claimed. Live macOS TCC/ScreenCaptureKit/Provider acceptance is not a CU-J.0 gate and remains open under CU-J.8/CU-H.

**Disposition:** source reconciliation and contract freeze complete; source/regression committed; local validation pending. No visual or input capability was enabled.

---
## 2026-12-09 — VG-02.5 planner lint and repository diff-check correction (LOCAL RERUN PENDING)

**Developer-reported local evidence:** the focused planner unittest completed with 15/15 tests passing; targeted `compileall` emitted no diagnostics. Ruff failed on SIM117 in `backend/tests/test_video_resource_planner.py`. Repository-root `git diff --check d9be4aa56c99821552f5e414c4744243bb440535..HEAD` reported six trailing-whitespace lines in the CU-J ADR, Session Contract amendment and roadmap metadata. The exact tested HEAD was not included in the supplied terminal output.

**Source corrections committed on main:** combined the nested test context managers into one parenthesized `with` statement and normalized its indentation. Replaced the six Markdown hard-break trailing spaces with explicit backslash hard breaks, preserving rendered line breaks without whitespace violations.

**Correction commits:** `0ce8f0c214343ed8be67d03f7904d56678d16497`, `32ca5cc8d8e6ff2b70141af484493975dcafb01a`, `ce39d3d09488b9a14c7b3d3ad7114558727d3494`, `82c7bb622d1980f518481b2d99f5d9675a57e86c`, `124161d6eac8cda4c80a54a55aaf9ff1c0a85ada`.

**Validation disposition:** developer-local Ruff, unittest, compileall and root diff-check rerun against the corrected main revision are pending. The prior 15-test PASS applies to the pre-correction revision only; no post-correction PASS is claimed.

---

## 2026-12-09 — VG-02.5 immutable stage-plan boundary validation (SOURCE COMMITTED; LOCAL VALIDATION NOT RUN)

**Scope:** backend/agent/inference/video_resource_planner.py and backend/tests/test_video_resource_planner.py.

**Change:** Added strict construction-time invariants to VideoStagePlan and regression cases for invalid backend/stage identity, memory estimates, reason codes and CPU-thread/backend consistency.

**Source commits:** planner 66eb9977cf6c05599d507eeb6f67b997ab9b1079; tests d818d5560b870b2123b636cb52e4c3f5f21f3260.

**Validation:** No local Ruff, unittest, compileall or repository-root diff-check command was executed in this environment. No PASS is claimed. The developer must run the focused planner suite and the integrated VG-02.5 validation commands locally before this slice can be accepted.

**Disposition:** SOURCE COMMITTED; LOCAL VALIDATION PENDING. Independent stage execution, accelerator qualification, real Wan inference and M-series resource/thermal acceptance remain open.

---

## 2026-12-09 — CU-J repository comparison and architecture registration (DOCUMENTATION ONLY; NOT A VALIDATION RUN)

**Inspected source baseline:** `b5b1df1ad85be307de9bf8aebee9e961dd7832e0` on `main`.

**Review scope:** ADR-073/ADR-080, the canonical Computer Use Session Contract, current Computer Use architecture, CU-H acceptance gates, Provider Tool definitions/consumer, Operation coordinator/models, Action descriptor catalogue/runtime, AX observer/snapshot registry, Visual Evidence Store/result assembler, ScreenCaptureKit Desktop/Runner bridge, macOS input boundary/helper and direct regression-test inventory.

**Source findings:** reusable AX and one-shot visual capture/evidence foundations exist; production Provider Tools are `observe_application` and `propose_operation`; the proposal remains one-application launch/focus only; the production Action catalogue remains launch/focus only; interaction and visual-click descriptors are candidate-only; native input is narrow; no logical multi-pointer registry/scheduler was found. ADR-139 clarifies the limited consented Visual Evidence exception to ADR-073's text-only default under ADR-080.

**Documentation commits:** CU-J roadmap `c52fbe3cd4d828167c17e595ec017541d9473f02`; ADR-139 `22e1997c80955b500c3aa0f9e592c6497f5746da`; Session Contract amendment `3a4c77e7e1f82a9e7dd4498d984262bfa8fbbab1`; architecture overview `c916a47f5f575b301f3c34512d620dfcba7108fa`; system architecture `95505b40e600247be4cf3f9a4c97043407b3baa4`; project contexts `ebd18d0e5aef3b89d3f793ff5a425fc3456037ab`, `cc6661848ce3be85a2e3269c669bd261d3f1fca8`; changelog `01d2e67a25af74c64dedc5bcfc4bc61cb74cbd35`.

**Validation:** No application source or tests were changed. No Ruff, pytest, compileall, Flutter, Swift/XCTest, macOS Debug, TCC or live Provider command was run for this documentation-only registration. This record is a source-review trace, not a PASS.

**Disposition:** CU-J.0–CU-J.8 are PLANNED. Production Tool/Action allowlists remain unchanged. Local validation and live acceptance remain OPEN.

---

## 2026-12-09 — VG-02.5 integrated stage-planner local validation (FAIL; source correction committed; rerun pending)

**Validated revision:** `2e49927261bde4bb089b4db725ed2b1ff8a4555d` (developer-reported macOS run after fast-forward pull).

**Observed evidence:**
- `git pull --ff-only origin main`: PASS; fast-forward from `f9e6f8038` to `2e4992726`.
- Targeted Ruff: FAIL with F401 for unused `required_free_memory` and F821 because `require_local_desktop_client` was referenced by the router but not imported.
- Focused unittest: module import failed with `NameError: require_local_desktop_client is not defined`; the suite did not execute.
- The supplied output contains no compileall diagnostics and no diff-check diagnostics. These are recorded as **no diagnostics observed**, not as a complete passing validation gate because command exit statuses were not independently supplied.
- Corrective source commits: `7bda739113b5f070da46b86ed9d49fb8eccef578` adds the established local-client authentication dependency import and removes the unused scheduler import; `54364e739c2c35e591188ea8cc3779be32d7354f` places that import in the repository's sorted import group. Local rerun is pending.

**Required rerun:** repeat the same targeted Ruff, five-module unittest, compileall and root diff-check commands against the updated `main`. No PASS is claimed for the integrated stage-planner batch until that rerun succeeds.

---

## 2026-12-09 — VG-02.5 scheduler-integrated CPU module stage placement (LOCAL VALIDATION PENDING)

**Scope:** Connect the typed planner to the live scheduler/API/adapter path, explicitly assign current CPU modules, and require the exact managed CLI's backend-assignment option surface.

**Changed source/tests:**
- `backend/agent/inference/video_resource_planner.py`
- `backend/agent/inference/video_generation_scheduler.py`
- `backend/agent/inference/stable_diffusion_cpp_video_adapter.py`
- `backend/agent/inference/runtime_manifest_v2_installer.py`
- `backend/api/video_generation.py`
- `backend/tests/test_video_resource_planner.py`
- `backend/tests/test_video_generation_scheduler.py`
- `backend/tests/test_stable_diffusion_cpp_video_adapter.py`
- `backend/tests/test_runtime_manifest_v2_installer.py`
- `backend/tests/test_video_generation_api.py`

**Behavior:** The scheduler takes a second fresh host-memory sample after thermal admission, creates the canonical plan, and passes it to the adapter; invalid telemetry or headroom below the selected reserve aborts before process launch. The adapter maps model load to CPU parameter residency, text encoding to `te`, latent initialization/denoising to `diffusion`, frame decode to `vae`, and host video encoding to CPU. Unknown CPU stage estimates rely only on the existing scheduler host-memory guard; the planner also refuses every stage when the host reserve is not met. Metal/ANE remain unqualified; no accelerator route is enabled. The exact CLI probe now requires `--backend` and `--params-backend`.

**Source commits:** `5f34ae0d`, `27a9e7a2`, `a827b915`, `22e4acd5`, `873a2f7c`, `aa014bbf`, `3d3571fb`, `0c2b4917`, `b4a3514f`, `f54892be`, `150baaaac`, `1b7b8a27`, `e0c3a11f`, `46a8ee49`, `06882a0d`, `758b2810`, `5528763d`, `da99359b`, `1a0a7c9b`, `61e18208`, `97e04f4d`, `f1710616`, `94b83dc1`, `9f0d2b6e`, `856b69a9`, `d57268aa`, `862a1cc2`, `ca83f8dc`, `6c69560e`, `87ff9bc2`, `b49d7deb`, `21309d5d`, `8678f8c0`, `ffb73ea6`, `3b8cd396`, `a3a0306b`, `fb5de2c9`, `a1831e4c`, `142ad057`, `b8c5cea6`, `0db6c432`, `ebc971f0`, `d2b7de4e`.

**Required developer-local validation** (from `backend/`):
- `ruff check agent/inference/video_resource_planner.py agent/inference/video_generation_scheduler.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/runtime_manifest_v2_installer.py api/video_generation.py tests/test_video_resource_planner.py tests/test_video_generation_scheduler.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_runtime_manifest_v2_installer.py tests/test_video_generation_api.py`
- `python -m unittest tests.test_video_resource_planner tests.test_video_generation_scheduler tests.test_stable_diffusion_cpp_video_adapter tests.test_runtime_manifest_v2_installer tests.test_video_generation_api`
- `python -m compileall -q agent/inference/video_resource_planner.py agent/inference/video_generation_scheduler.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/runtime_manifest_v2_installer.py api/video_generation.py tests/test_video_resource_planner.py tests/test_video_generation_scheduler.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_runtime_manifest_v2_installer.py tests/test_video_generation_api.py`
- From repository root: `git diff --check d9be4aa56c99821552f5e414c4744243bb440535..HEAD`

**Result:** NOT RUN in this environment. No Ruff, unittest, compileall or diff-check PASS is claimed for this batch. The previous 30-test PASS applies only to the earlier scheduler/planner revision and does not validate these changes.

**Remaining acceptance:** exact managed Runtime install/startup probe on the developer Mac; real Wan model-backed CPU generation and output inspection; M-series memory/thermal benchmarks; Metal Runtime provenance/build/model qualification; ANE adapter/artifact qualification; and full VG-02.5 acceptance remain open.

---
## 2026-12-09 — VG-02.5 configurable CPU thread budget source slice (LOCAL VALIDATION PENDING)

The Backend scheduler now accepts `MYAGENT_VIDEO_RESERVED_CPU_CORES` (default `1`, strict integer range `0..64`) and computes a soft inference thread budget from macOS `hw.physicalcpu`: `max(1, physical_cores - reserved_cores)`. Missing or malformed CPU-topology telemetry falls back to one inference thread; no logical-core or hardware-generation guess is made. The adapter passes the computed value as `sd-cli --threads N`. The bounded managed Runtime install/startup `--help` probe now requires `--threads` before activation. This is a soft thread limit, not CPU affinity, pinning or a hard guarantee that reserved cores remain idle.

Added regressions for physical-core probe parsing/failure, configured reserve bounds/environment override, thread-budget calculation/fallback, adapter argument validation/forwarding, API propagation and Runtime probe rejection when `--threads` is absent.

**Source commits:** `0150a81781693d9415593e55064fc607b501f089`, `4a8c3fb08c45bf8a470c719740f6d638ac922009`, `1f0f175c102b339220289eaddddadaebe20e6b9e`, `3f4a00882821607f3b0f05bb9b43c9c46461c73d`, `6522fc755a637982f56fa17ccf2d54c8d536a358`.

**Developer-local validation report (base SHA `eb6572c17c8af0ce6cd74a0f9246773ed2c6ed2e`):** Ruff found one `SIM117` style issue in the invalid-reserved-CPU test; the focused unittest run executed 113 tests with 2 errors because two successful startup-reconciliation probe fixtures omitted the newly required `--threads` option; targeted `compileall` completed successfully; `git diff --check` reported an extra blank line at EOF in this log. The two successful probe fixtures and the Ruff style issue have been corrected in follow-up commits; the intentionally negative probe fixture still omits `--threads` to preserve fail-closed coverage. Full validation remains pending on the updated HEAD; no PASS is claimed.

**Required local commands** (from `backend/`):
- `ruff check agent/inference/video_generation_scheduler.py agent/inference/system_profiler.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/runtime_manifest_v2_installer.py api/video_generation.py tests/test_video_generation_scheduler.py tests/test_system_profiler.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_runtime_manifest_v2_installer.py tests/test_video_generation_api.py`
- `python -m unittest tests.test_video_generation_scheduler tests.test_system_profiler tests.test_stable_diffusion_cpp_video_adapter tests.test_runtime_manifest_v2_installer tests.test_video_generation_api`
- `python -m compileall -q agent/inference/video_generation_scheduler.py agent/inference/system_profiler.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/runtime_manifest_v2_installer.py api/video_generation.py tests/test_video_generation_scheduler.py tests/test_system_profiler.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_runtime_manifest_v2_installer.py tests/test_video_generation_api.py`

From repository root, run `git diff --check ed3463ed2dcafd51011da00c09758a1205cfe8ae..HEAD` after pulling the commits.

**Remaining VG-02.5 scope:** per-stage CPU/GPU placement remains open. Upstream documents module-level `--backend` and `--params-backend`, but the exact installed Runtime's support for these flags is not yet capability-probed and the admitted Runtime remains CPU-targeted. No Metal/GPU route is enabled. Real model inference and M-series thermal/resource benchmarks remain separate acceptance gates.

---

## 2026-12-09 — VG-02.5 in-flight memory guard source update (LOCAL VALIDATION PENDING)

**Source commits:** scheduler `167959f259d8ff8ede0efb77189cba4e183f6bd2`, capability policy `e0abd752f20b8f3491785bf96df11a9914ba0b42`, scheduler tests `1834198a0317a37c98689e740457bdad1ae05146`, API assertions `348aaecd752ee81637302c6059c48c7248bcd0c5` and `eeb86e4eae48ea55bc80e67a8c4eb29d9ff7e853`, style fixes `46a651285239431a5487c678354c7341987d79e2` and `b99f063d2b3808a2b6eeb2b701a92c5950a540d6`, transient-pressure regression `ec99e50543eadd5e24b523d432675476787dabc2`, telemetry log de-duplication `170aaaaba68e7f94b3c1c16dcf9dac7610042879`.

**Implementation evidence:**
- Scheduler rechecks host-wide available RAM every five seconds while the operation is active.
- It cancels only after two consecutive valid samples fall below the selected profile reserve; a recovered sample resets the counter.
- Missing or malformed in-flight telemetry is logged and does not independently cancel the generation.
- The API capability response publishes the interval and sample threshold; regression assertions cover both published fields.
- Focused async tests assert sustained-pressure cancellation, cleanup, scheduler-slot release, and that a transient low-memory sample followed by recovery does not cancel the operation.

**Validation status:** NOT RUN in this source-edit session. Developer-local Ruff, the four focused Backend unittest modules, targeted compileall and repository-root `git diff --check` are required. No PASS is claimed. Configurable soft CPU-thread budgeting is source-implemented but awaits local validation; per-stage CPU/GPU placement remains open because the exact managed Runtime's module-placement options are not yet capability-probed and the admitted Runtime remains CPU-targeted.

---

## 2026-12-09 — VG-02.5 developer-local focused validation (Backend PASS; Desktop widget PASS; analyzer INFO findings; formatting pending)

Developer-reported local macOS validation after pulling main at `e0fa201c01f4944c8d7ed3dfb5cd4a892ae58dcd`:

Backend (from `backend/`):
- Targeted Ruff over the scheduler, profiler, adapter, video API and four focused test modules: **All checks passed**.
- Focused unittest suite (`test_video_generation_scheduler`, `test_system_profiler`, `test_stable_diffusion_cpp_video_adapter`, `test_video_generation_api`): **62 tests passed**.
- Targeted `compileall -q`: completed without diagnostics.

Desktop (from `desktop/`):
- `flutter test test/widgets/video_generation_preflight_dialog_test.dart`: **6 tests passed**.
- `flutter analyze lib/main.dart lib/services/native_inference_service.dart lib/widgets/video_generation_preflight_dialog.dart`: **97 info-level diagnostics** were reported. The supplied output shows no warning- or error-level diagnostics. Six findings are deprecated `DropdownButtonFormField.value` uses in the preflight dialog; the remaining findings are style/modernization infos in the large native inference service. This is **not** a clean analyzer result and no zero-issue claim is made.
- `git diff --check 7f67dad7ecba5f2018f56dbecbeec033cd50cd7c..HEAD`: completed with no diagnostics.

Dart format validation was not reported. The focused Backend and Desktop widget-test gates pass, but analyzer infos remain; formatting, macOS Debug integration, real model-backed inference, hardware benchmarking, configurable CPU-core reservation and per-stage CPU/GPU placement remain open. VG-02.5 stays a **partial source implementation**, not full work-package acceptance.

---

## 2026-12-09 — VG-02.5 first developer-local validation (FAIL; source corrections committed; rerun pending)

**Validated revision:** 15eb730cf2cc2930a8a273e1dc0431e57b906ff7 on macOS, developer-reported from backend/.

**Observed evidence:**
- git pull origin main — PASS; fast-forward from 7f67dad7e to 15eb730cf.
- Ruff — FAIL: UP035 in video_generation_scheduler.py (Awaitable/Callable imported from typing) and I001 in api/video_generation.py (scheduler import group ordering).
- Focused unittest — FAIL: 62 tests ran; two thermal telemetry tests failed because their mocked pmset output encoded literal backslash-n characters instead of actual line separators, so the line-anchored parser correctly returned unknown.
- compileall — no diagnostics were printed after the failing unittest command; treat syntax compilation as provisionally clean, not a passing batch gate.
- No Dart/Flutter commands or root git diff --check evidence were supplied in this run.

**Corrections committed directly to main:**
- a82e748cabcfcb3e5575b9f8d6344fa11b8193c8: use collections.abc for scheduler Awaitable/Callable types.
- fb99a2a8ec10c33b41347647f8ecccf4e33b95de: move API scheduler imports into Ruff's expected order.
- 14a4dc0adacdeee0fd12721bac8db25e6dc9a506: change both thermal fixtures to actual newline escapes.
- 83b95ac76e9da4b089723cba5e0b2699fb196035: order standard-library imports in the scheduler module.

**Status:** FAIL on the tested revision; source fixes are committed but have not yet been rerun locally. Do not mark VG-02.5 accepted until Ruff, all focused Backend tests, compileall, Desktop format/widget/analyzer and root diff-check are rerun against the corrected HEAD. This does not constitute a PASS.

---

## 2026-12-09 — VG-02.5 resource-aware scheduling (PARTIAL SOURCE IMPLEMENTATION; LOCAL VALIDATION PENDING; PLACEMENT OPEN)

**Scope:** request-scoped resource profiles, Backend memory/queue/deadline admission, macOS thermal-throttle deferral, Quiet process priority and Chat preflight propagation.

**Implementation:**
- Added application-scoped VideoGenerationScheduler with one active process, bounded waiters, duplicate active/queued request rejection, profile-specific queue timeouts and generation deadlines.
- Added strict Balanced/Performance/Quiet API profile, published capability policy and retained selected profile in effective profile/asset metadata.
- Added memory admission using SystemProfiler physical-memory counters and absolute-plus-percentage reserves. Missing/invalid memory telemetry fails closed.
- Added a bounded macOS pmset thermal probe. Only explicit CPU/Scheduler throttling is constrained; the signal is sampled again after three seconds before new work is deferred. Unknown telemetry is not called normal.
- Quiet launches the fixed CLI with lower OS scheduling priority through /usr/bin/nice -n 10. All profiles remain at one concurrent generation because the currently admitted adapter is CPU-only and serial.
- Cancellation and disconnect propagate through the scheduler; the adapter owns process-group termination and temporary-directory cleanup.
- Desktop preflight selection is passed to the Backend and included in request-owned effective metadata.

**Source commits:** scheduler 44994a47f17d3836957fba22df1f938d62f9ba5a, 530a602c0404577557bb540b5ac5274adc8853c0, 1eae62aaa1935a50a09b676e47f928eaa8213cae, 00dce68effa257d9938b4a94c560ee1325472d56 and 429aeea6bbfabe52871677ff9d4ee254024191d4; SystemProfiler f6357497ed7cfc21fd0cd4d60310a3a470e70cbe and ced87e8be790b38817071810bc5f7d926b4ba938 and 0c65f29a5bf0c40edbbebc04084a1d4d8dbbd757; adapter d8d38a0cfb1aeaf490e29097eb3b94510c522c55; API ca2524e285585200fe0843b519b7982dbc0e2a0e, 9514334691b6110096270bf3f8e6d6b81b6046f0 and d54451819749bedc2f60a3b68930579560bea8f0; Desktop service a7886bc4bbf1ff41f28e76e614978815f0b69dc9 and 898324c3bb388755dd1c1a8f85005b0998c9a1a2, preflight f6e2bf9f414a5617935ed59383891644aec5285d, 5c472cb3d83f83b8fad55c9efd58e1645c8544d1 and dec12a421e9f4d042f0293202675855eb69eb012, Chat dispatch c2122af7899d046f6b8b73803baf80f124164118. Regression tests: API 7746008b4bd409db113571a80734e43bece60806; scheduler d3a26f3e564e3c9472aa44112c5aabf41988ef4b, 3e8aeafd924746bbc5306904007381a7676c1561, 8bf3349341a80175491470624b0349d14766c4a0 and 0ad7a99f11e80af6852ffd08ac27b6721ae78594; profiler 6650470528d171c42213fdfa5ecf043c50dddbe5, 059a24c52da3ac5cbde1aeac9f655a309f382545 and ef3ed4214dec8d5c6ac3054da4896d53db2afbd0; adapter 94a6a9c4e072d4c499a1a533a872647a787fa8e4; Desktop Widget test f544028b65229308fed5ee7ba5814bec24edc7ce.

**Validation:** NOT RUN in a local macOS developer environment. Required Backend commands from backend/:
- ruff check agent/inference/video_generation_scheduler.py agent/inference/system_profiler.py agent/inference/stable_diffusion_cpp_video_adapter.py api/video_generation.py tests/test_video_generation_scheduler.py tests/test_system_profiler.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_video_generation_api.py
- python -m unittest tests.test_video_generation_scheduler tests.test_system_profiler tests.test_stable_diffusion_cpp_video_adapter tests.test_video_generation_api
- python -m compileall -q agent/inference/video_generation_scheduler.py agent/inference/system_profiler.py agent/inference/stable_diffusion_cpp_video_adapter.py api/video_generation.py tests/test_video_generation_scheduler.py tests/test_system_profiler.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_video_generation_api.py

Required Desktop commands from desktop/:
- dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart lib/widgets/video_generation_preflight_dialog.dart test/widgets/video_generation_preflight_dialog_test.dart
- flutter test test/widgets/video_generation_preflight_dialog_test.dart
- flutter analyze lib/main.dart lib/services/native_inference_service.dart lib/widgets/video_generation_preflight_dialog.dart

Also run repository-root git diff --check <previous-main-sha>..HEAD. Record actual outputs and exact tested SHA after local execution. Do not treat GitHub Actions as acceptance evidence.

**Follow-up regressions:** added async cases where an invalid memory snapshot or an unavailable telemetry sample separates two low-memory observations; neither may trigger cancellation because the samples are not consecutive valid pressure observations.

**Known limits:** the guard monitors host-wide available memory, not process RSS. Configurable soft CPU-thread budgeting is now source-implemented but local validation is pending; per-stage CPU/GPU placement remains open. No Metal/ANE activation, real M-series benchmark or model-backed generation has been established.

**Status: PARTIAL SOURCE IMPLEMENTATION / LOCAL VALIDATION PENDING. VG-02.5 is not accepted; soft CPU thread budgeting is source-implemented but unvalidated, and per-stage CPU/GPU placement remains open.**

---

## 2026-12-09 — VG-02.4 Metal/ANE capability contract (FOCUSED STATIC VALIDATION PASS; ACCELERATOR ACTIVATION BLOCKED)

**Scope:** typed video compute-backend capability response and fail-closed Metal/ANE qualification policy.

**Source changes:**
- `backend/api/video_generation.py`: typed `VideoComputeBackendsResponse`; Metal host capability is reported separately from the active CPU-only managed Runtime; CPU/Metal/ANE route state and stable reason codes are explicit.
- `backend/tests/test_video_generation_api.py`: regressions cover positive host Metal evidence without Metal Runtime eligibility and unknown host Metal evidence.
- The current Wan video Runtime remains `darwin/arm64/cpu/macos-arm64`. A host Metal probe does not activate a GPU route. ANE remains not implemented because no Core ML video adapter or approved converted artifact exists.

**Source commits:** API `220a2c95da4288a651dd3f7db26f04191bb8da91`, `a32e2b2e7993672773c1b26978320c472181df2d`, `8f300764b1d141d8c32975d347a5146b4a216a2e`; tests `15266d284a068840fc221f5fccca2e9ae8086d05`, `d0f479d69adcfef97fbfa06905f2180731ea34f6`, `2a89484126fd475ebd4233ccd5764d6e96b11075`.

**Validation:** Developer-reported local validation after commit `7f67dad7ecba5f2018f56dbecbeec033cd50cd7c`: targeted Ruff reported `All checks passed!`; four focused unittest modules completed **44 tests, OK**; targeted compileall and repository-root `git diff --check 61b0db1c354ceeaf16b8eca1bd2ee18173943bf0..HEAD` completed without diagnostics. The non-failing `Wan video generation exceeded its 1s deadline` line appeared in the test output; it is a timeout-path diagnostic and does not prove real model inference. Real Metal/ANE inference and full VG-02 E2E remain deferred until all VG-02 work packages are implemented.

**Status: VG-02.4 focused static/API validation PASS. Metal/ANE activation remains blocked by missing trusted Runtime/model evidence; full VG-02 E2E remains open.**

---

## 2026-12-09 — VG-02.3 focused local validation (PASS)

**Validated revision:** `c0bb7076f5567ca0553b688799ecdce4c53baf75` on `main`; developer reported a successful fast-forward from `e0434cf0e` to this revision.

**Commands and developer-reported results:**
- `ruff check api/video_generation.py tests/test_video_generation_api.py` — **PASS**, output: `All checks passed!`
- `python -m unittest tests.test_video_generation_api tests.test_video_generation_profile tests.test_stable_diffusion_cpp_video_adapter tests.test_chat_video_asset_manager` — **PASS**, `Ran 41 tests in 4.962s`, `OK`.
- `python -m compileall -q api/video_generation.py tests/test_video_generation_api.py` — **PASS**, no diagnostics.
- `git diff --check 2760d58ca577dc6b35fe01c023d1e385d8d8a7bd..HEAD` — **PASS**, no diagnostics.

The test output included the runtime message `Wan video generation exceeded its 1s deadline`; the unittest process nevertheless completed with `OK`. Record this as a non-failing timeout-path diagnostic from the focused suite, not evidence of successful model inference or a real generation. The run validates the VG-02.3 focused Backend/API slice only. Real Wan generation, hardware/device qualification and full end-to-end testing remain deferred until all VG-02 work packages are implemented.

**Status: VG-02.3 focused validation PASS. VG-02 overall is not accepted.**

---

## 2026-12-09 — VG-02.3 developer validation feedback and corrective patch

**Developer-reported run:** focused Ruff found BLE001 in the cancellation helper. The 40-test unittest invocation completed with 2 errors: the `nan` and `inf` cases were rejected by the HTTP client's JSON encoder before reaching the API; the other 38 tests completed without reported failures. `compileall` completed without diagnostics. `git diff --check` found a trailing blank line at EOF in the video contract.

**Corrections committed:** cancellation now awaits `asyncio.gather(task, return_exceptions=True)` to reap the owned task and consume its terminal result without broad exception handling. Non-finite CFG values are now tested directly against the strict Pydantic request model, while HTTP-level tests continue to exercise finite out-of-range values. The contract EOF whitespace was normalized.

**Corrective commits:** API 904afe4d908f258cc5247847e61eb5800130842b; tests fdee63c4c1f754f5f602330102c60c9fd60ba16e; contract 836543512342ec06c62c1ce9641b0f2e77a59c48.

**Status:** corrective changes are committed, but post-fix Ruff, focused unittest, compileall and diff-check reruns are pending. VG-02.3 is not marked PASS yet. Full end-to-end testing remains deferred until all VG-02 work packages are implemented.

---
## 2026-12-09 — VG-02.3 typed Backend contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Added strict typed request bounds for video generation, typed capability/generation responses, explicit managed-Registry Runtime active/inactive/unavailable state in the capability response, and awaited cleanup for cancelled request-owned generation tasks. Regression tests cover invalid numeric/type boundaries, v1 defaults, capability Runtime active/inactive/unavailable state, typed successful response metadata and cancellation cleanup.

**Source commits:** API 7d597723b8ff132214e4b1f0edd267a04c782fea (follow-ups 0a6d74a0d8e971de0ee6c461c14ef5aaa7ea93a, 07af5db8052365c4e096d3c3553fe438c9a673e1, b5af6d11cf88a0ba0fca1f65e9d1d3c8101de412); API tests ae39c3c628e6307890211b95e33a853e51a40e0c, a38a28c332ef33cb6401b5015b5db150835d8639.

**Validation:** Not run in the source-edit environment. Developer-local focused unittest, Ruff, compileall and repository-root diff-check are required after pulling the commits. End-to-end generation and real AVI/frame inspection remain intentionally deferred until all VG-02 work packages are implemented; this entry does not claim VG-02.3 PASS or VG-02 acceptance.

---
## 2026-12-09 — VG-02.2 AVI output metadata verification (PARTIAL LOCAL VALIDATION; RUFF RERUN PENDING)

**Scope:** Added a bounded AVI RIFF/header inspector. The stable-diffusion.cpp adapter now requires a consistent `avih` main header and exactly one video `strh`, validates dimensions, nominal frame interval and stream rate, compares main/stream frame counts, counts actual `00db`/`00dc` video chunks under `movi`/`rec `, and matches measured container metadata against the requested profile. Duration returned to the asset/API path is derived from AVI stream length/scale/rate rather than request options. Regression fixtures cover a valid AVI, mismatched dimensions, missing frame chunks and inconsistent frame-count headers.

**Source commits:** inspector `759112558e7b6ffcf4deccea9777ab940c599fa3`, bounds/frame-count hardening `760408d969bbb07ab86dde17c21d62827ccc10a1`, final integer timing `ef55b65a97fb9b1e27189d1e53d04a86228961bb`, parser resource bounds `d85758e921339a03e26103b062a587f0e4848c2d`; adapter `fa51d21650ecb87ebe9729e573df507bd9f3de73`, formatting `03338f7ba4f2d7136ce529bd95cfb13f842f44c1`; regression tests `2170931084211217fbffc41d8dbce56cbacdf588`, frame-chunk coverage `43066c578d55140d7fd30f911f22507eb27d7e75`, final fixture `87c2d1d555da5b2f1ce4f3a02859fa671e42befc`, minimal frame payload `6484f50f497038b6f204e3a06fe835b510b45d66`.

**Asset-boundary follow-up:** `ChatVideoAssetManager` now rejects duration values that do not equal frame_count/FPS and rejects schema-v1 profile metadata whose native dimensions, FPS, frame count or duration differ from the stored asset. Regression tests cover both mismatch classes. Source commits: asset manager `8a232d3b83d32d6f8cf43cc2a0d76e27791c7122`, typed profile checks `d12778ee21c2d205346d12f077571f00df894f46`; tests `cbde694c11ecd5265332c5368298d4fe883d0d55`, fixture alignment `f32cf988db06f34fc61c357ad25877c1c9643caf`.

**Developer-local validation (reported after pulling `4fe432423e61204631311577a274a25341d38bb`):** the focused unittest command completed with `Ran 35 tests ... OK`; `compileall` completed without diagnostics; and repository-root `git diff --check 77d05aded199426ad4b812b0fa543fbdbf288a66..HEAD` completed without diagnostics. Ruff initially found one `UP035` import modernization issue in `avi_video_inspector.py`; fixed on main in `4d0e568457ef03c913c44af6d1cfcdf9951da0af` by importing `Iterator` from `collections.abc`. The Ruff command must be rerun after pulling that commit; no clean-Ruff result is claimed yet. The test run predates this import-only fix. Real output from the exact managed `sd-cli`, decoded frame inspection, and macOS Debug generation remain pending. VG-02.2 is not accepted.

**Commands after pulling main:**
```bash
cd backend
ruff check agent/inference/avi_video_inspector.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/chat_video_asset_manager.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_chat_video_asset_manager.py
python -m unittest tests.test_stable_diffusion_cpp_video_adapter tests.test_video_generation_profile tests.test_video_generation_api tests.test_chat_video_asset_manager
python -m compileall -q agent/inference/avi_video_inspector.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/chat_video_asset_manager.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_chat_video_asset_manager.py
cd ..
git diff --check 77d05aded199426ad4b812b0fa543fbdbf288a66..HEAD
```

## 2026-12-09 — VG-02.2 versioned quality profile (LOCAL VALIDATION PENDING)

Source scope: Added a schema-v1 generation profile and deterministic preset/aspect-ratio mapping; preflight controls for resolution, aspect, frame-count duration, FPS, detail/steps, CFG, seed and negative prompt; Backend profile validation and capability endpoint consumed by Desktop preflight; fixed-argument adapter negative-prompt handling; and effective profile metadata persisted on the transient Chat video asset. 144p downscale and 2K/4K upscale are explicitly unavailable; native-bound or >10%-resolution-error combinations fail closed.

Relevant source commits (all on main): profile 417143e86c26eb3c4471c76a84d1360f8ddcc4ab; API 0b56ad345da91763aa79a9d1fda3a1e932c31d57; adapter fe51278ce2ccc38f28343e05c6a981c4e192889e; asset metadata 047bf4f58311ffb9b8f2150f9f4304d1b99ee2b2; Desktop service 30c5e198027a724f06d8cfa217ede831ba371494; preflight UI c0671d78b44f4c8c591107502bd63005cad50bc4; Chat dispatch 34af0da3b3dcecc613733df47efab251903b901f.

Regression source added/updated: profile mapping and frame constraints; capability API and invalid version/frame/upscale requests; asset profile retention; custom negative prompt and null-byte rejection; preflight profile controls/confirm/cancel/barrier. Latest test commits: profile c784a3625420c7ad32fe3f274784d26452960b12; API 5e9d99eea2c391d9135afd3b265cd1bffa306e70; asset 2c1c7f0613dde1a7b445e1f804ef5f9fc94844a6; adapter 6b62f1ae678f836d82ae713cbd58b983b5857b21; widget aaf15fe9b3b1677d2d815afc946ab1b922d15ad8.

Developer-local commands required after pulling main (format is intentionally omitted per maintainer instruction):

    cd backend
    ruff check agent/inference/video_generation_profile.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/chat_video_asset_manager.py api/video_generation.py tests/test_video_generation_profile.py tests/test_video_generation_api.py tests/test_chat_video_asset_manager.py tests/test_stable_diffusion_cpp_video_adapter.py
    python -m unittest tests.test_video_generation_profile tests.test_video_generation_api tests.test_chat_video_asset_manager tests.test_stable_diffusion_cpp_video_adapter
    python -m compileall -q agent/inference/video_generation_profile.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/chat_video_asset_manager.py api/video_generation.py tests/test_video_generation_profile.py tests/test_video_generation_api.py tests/test_chat_video_asset_manager.py tests/test_stable_diffusion_cpp_video_adapter.py
    cd ../desktop
    flutter test test/widgets/video_generation_preflight_dialog_test.dart
    flutter analyze lib/main.dart lib/services/native_inference_service.dart lib/widgets/video_generation_preflight_dialog.dart test/widgets/video_generation_preflight_dialog_test.dart
    cd ..
    git diff --check

Result: Not run by the source-editing agent. No PASS is claimed. Also verify in macOS Debug that aspect-ratio changes disable/reset incompatible resolution choices, profile values are transmitted exactly, cancel does not dispatch, and confirm dispatches one request. Do not run a long model inference solely to validate this profile slice; actual model/device/quality acceptance remains VG-02.4/VG-02.6.

## 2026-12-09 — VG-02.1 Chat video-generation preflight (LOCAL VALIDATION PENDING)

**Source scope:** Added a request-scoped Flutter preflight dialog to the selected Video Provider Chat route. It presents the selected model and original prompt. The dispatch handler waits for explicit confirmation before conversation creation, request ID/client allocation, Composer clearing, transcript mutation, and NativeInferenceService.generateVideo. Cancel, Escape/barrier dismissal and any non-true dialog result return without dispatch. Added focused Widget tests for prompt/model presentation and cancel/confirm outcomes.

**Commits:** dialog 5e56b48fc9224efc3e4fd91c8ca13ad967af4c5c; Chat dispatch eeafc8d134d48764480d72e2eeae479e2a0d2ab5; Widget tests 04711c1f53c2b06b44121a42b588a08647222556, 0a55b4ff3cb347f3f085de8119b5ee6bd9ada355, a20953a89e7824d944bb42d0276f907c269c3192.

**Developer-local commands required after pulling main** (run from desktop/):
```bash
dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/video_generation_preflight_dialog.dart test/widgets/video_generation_preflight_dialog_test.dart
flutter test test/widgets/video_generation_preflight_dialog_test.dart
flutter analyze lib/main.dart lib/widgets/video_generation_preflight_dialog.dart test/widgets/video_generation_preflight_dialog_test.dart
```

**Result:** Not run by the source-editing agent. No PASS is claimed. Also verify in macOS Debug that selecting a ready Video model and submitting a prompt opens the dialog; Cancel leaves the prompt in the Composer and causes no generation request or new transcript turn; Confirm starts the existing local T2V lifecycle exactly once. Ordinary text/image Chat flows must remain unchanged. No model inference is part of VG-02.1 acceptance.

## 2026-12-08 — Wan 2.2 slow generation and flat-gray output follow-up (LOCAL VALIDATION PENDING)

**Reported symptom:** Developer observed approximately 45 minutes for a roughly 2-second Wan 2.2 TI2V-5B video, high system temperature, and a uniform gray output. This is a developer-reported live run; no generated AVI/frame sample or CLI logs were available for forensic inspection.

**Source changes:** The video adapter now requests stable-diffusion.cpp auto-fit rather than forcing `--offload-to-cpu`, enumerates available CLI compute devices with a bounded `--list-devices` call, enables verbose runtime logging, captures only bounded stdout/stderr while continuing to drain the pipes, and logs elapsed time plus backend/device/VAE/diffusion/memory diagnostic lines. The adapter also sends the Wan TI2V negative prompt (including the upstream gray/still/low-quality terms) and no longer forces the deprecated `--diffusion-fa` mode. This is intended to let the runtime choose an available GPU and provide evidence if it falls back to CPU; it is not proof of GPU execution or a confirmed gray-output fix. The Registry's conservative CPU compatibility target remains distinct from the actual compute device reported by the CLI.

**Source commits:** `3e2323e4c61f5d3d4ffd76b6c509b5cd70fcf8bb`, `3fa4fb5bd59b06f9996ae59a73d4f383204f6e6d`, `53bc87815e645cbb404b8ea61358f101b03802ac`, `897929c50e76d2ad1c2588f5c1f75654e94dd8f7`, `5a655edad76468258b5facd260b7dd4ee394e0a1`.

**Developer-local commands required after pulling main:**
```bash
cd backend
ruff check agent/inference/stable_diffusion_cpp_video_adapter.py tests/test_stable_diffusion_cpp_video_adapter.py
python -m unittest tests.test_stable_diffusion_cpp_video_adapter
python -m compileall -q agent/inference/stable_diffusion_cpp_video_adapter.py tests/test_stable_diffusion_cpp_video_adapter.py
```

**Result:** Not run by the source-editing agent. Do not claim PASS. After those checks, restart Backend and perform one controlled generation only if device diagnostics show a usable accelerated backend and thermals are acceptable. Confirm the log's available device list and verbose selected-backend lines, record elapsed time, and inspect decoded frames for actual image variation/color. If the CLI lists CPU only or selects CPU for diffusion/VAE, the binary needs a Metal-capable build/validated accelerator path before repeated video-generation attempts. If GPU is selected but output remains flat gray, retain the bounded logs and sample frames for VAE/model-format investigation.

---

## 2026-12-08 — Automatic installed-application catalog for Computer Use (LOCAL VALIDATION PENDING)

**Source scope:** Added a bounded macOS application-bundle scanner that reads only Info.plist bundle identity/display-name metadata from standard application roots. Desktop schedules an authenticated loopback refresh in the background after Backend readiness on every app launch; the Backend coalesces concurrent refresh requests and performs the scan off the event loop. Exact app display names, bundle names and bundle IDs feed the existing Semantic Layer / macOS adapter resolver. Ambiguous discovered names are rejected. The Settings diagnostic tile was removed.

**Privacy and bounds:** No Accessibility calls, active-window/process inventory, window titles, documents, app launch, network lookup, disk catalog persistence or Provider disclosure are part of this flow. Scan limits: 8 seconds, depth 6, 20,000 directories, 500 bundles and 1 MiB per Info.plist. Standard macOS and Homebrew roots only; custom installation locations outside them may be omitted.

**Regression coverage added:** scanner metadata parsing and invalid bundle IDs; exact dynamic name/bundle resolution; ambiguous-name fail-closed behavior; preserving an existing catalog on an empty scan; authenticated background refresh API; Desktop request scheduling; Persian TextEdit phrase resolution; dynamic adapter launch by discovered bundle ID; ambiguous app launch rejection.

**Developer-local commands required after pulling main:**
```bash
cd /Users/milad/Documents/Develop/myagent/backend
ruff check agent/computer_use/installed_application_catalog.py agent/computer_use/application_intent.py agent/computer_use/macos_adapter.py api/computer_use_diagnostics.py main.py tests/test_installed_application_catalog.py tests/test_computer_use_application_intent.py tests/test_computer_use_semantic_contract.py tests/test_computer_use_running_application_diagnostic.py tests/test_macos_computer_use_adapter.py
python -m unittest tests.test_installed_application_catalog tests.test_computer_use_application_intent tests.test_computer_use_semantic_contract tests.test_computer_use_running_application_diagnostic tests.test_macos_computer_use_adapter
python -m compileall -q agent/computer_use/installed_application_catalog.py agent/computer_use/application_intent.py agent/computer_use/macos_adapter.py api/computer_use_diagnostics.py main.py
cd ../desktop
dart format --output=none --set-exit-if-changed lib/main.dart lib/services/computer_use_running_application_diagnostic_service.dart lib/screens/settings_hub_screen.dart test/computer_use_running_application_diagnostic_service_test.dart
flutter test test/computer_use_running_application_diagnostic_service_test.dart
flutter analyze lib/main.dart lib/services/computer_use_running_application_diagnostic_service.dart lib/screens/settings_hub_screen.dart
```

**Verified source revision:** main HEAD `c0cd2a373f4310ba503de5e6dd99fdca90fa281b`. Final source/test blob SHAs were re-fetched at this revision: installed catalog `8e3f47eb8e795bca51c4fcbdb5ff61898849e3ee`; application resolver `2af5e9ed81ce60f3e3920018dba8d8e228cfa3da`; macOS adapter `15d08651511c81e51e021f5c0e728094eeb2ddbe`; catalog API `2d89548939f4349d1a07abd18f0dd4ae7d160860`; Backend catalog tests `b34c30096afb29283f7140db708f6509408b270a`; Desktop startup integration `5190390033b81b5e132b6d43d30b1034447585d6`.

**Result:** Not run in the developer-local environment during this source-editing session. No PASS is claimed. Verify one Desktop launch schedules refresh, inspect Backend's safe completion log, then run Computer Use against an installed app not in the previous static allowlist and confirm bundle-ID launch/independent verification. Also confirm the removed Settings tile is absent.

---

## 2026-12-08 — Existing stable-diffusion.cpp startup reconciliation (LOCAL VALIDATION PENDING)

**Source scope:** Backend startup orchestration, the managed Runtime installer, and focused regression tests. The startup path is designed to reconcile exactly one registered official stable-diffusion.cpp macOS arm64 release after installer-owned crash recovery. It reuses the bounded shell-free `sd-cli --help` Wan capability probe and updates only the exact existing Registry record. No download/reinstall or arbitrary executable discovery is performed.

**Source commits:** installer reconciliation `7bfafe2c7da3d8cd1c39b13fa3c20a9f635241e8` and hardening `b2c975413b600592a4d64f44ad238964a88a3672`; startup orchestration `f2fbd1f9424668d90034ef33720561a3402972ee`; FastAPI lifespan wiring `aad10ee3683c21dc5a628453482e5508fd748ae6`; regression tests `fd613601bdf3fc5abd7a01908269fef86c5817e2`, `45cf21b63b573dba5dd04be6267eaeb0174bd8e4`, `2e61ab6f03dccbb7fb348f472993d4f542f87223`.

**Regression coverage added:**
- Successful startup probe activates the pre-existing inactive record without invoking download or archive installation.
- Failed startup probe deactivates an existing active record fail-closed.
- Multiple registered versions are reported as ambiguous; startup preserves the current active state rather than guessing.
- Startup reconciliation runs in a worker thread, not the FastAPI event loop.
- Reconciliation is blocked when installer crash recovery reports failure.

**Commands required on the developer's local checkout** (run from `backend/` after pulling the latest `main`):
```bash
ruff check \
  agent/inference/runtime_manifest_v2_installer.py \
  agent/inference/runtime_activation_startup.py \
  main.py \
  tests/test_runtime_manifest_v2_installer.py \
  tests/test_runtime_activation_startup.py

python -m unittest \
  tests.test_runtime_manifest_v2_installer \
  tests.test_runtime_activation_startup \
  tests.test_runtime_registry

python -m compileall -q \
  agent/inference/runtime_manifest_v2_installer.py \
  agent/inference/runtime_activation_startup.py \
  main.py
```

**Result:** Not run in the repository's developer-local environment during this source-editing session. No PASS is claimed. Actual macOS Backend restart with the user's previously installed Runtime, card transition to `Installed · Active`, and Wan model-load/video-generation smoke remain pending.

## 2026-12-08 — Runtime install/activation regression report and source correction (LOCAL REVALIDATION PENDING)

**Developer-reported initial local run** (macOS, CPython 3.14 virtual environment; commands executed from `backend/`). The attempted `cd backend` returned `No such file or directory` because the shell was already in that directory; the following commands did execute.

Command:
```bash
python -m unittest \
  tests.test_runtime_manifest_v2_installer \
  tests.test_runtime_registry \
  tests.test_runtime_activation_api
```

Result: **81 tests, 3 failures and 2 errors**. Findings:
- A misplaced probe assertion referenced an undefined `probe` in the generic manifest installer test.
- The OpenVINO wheelhouse path accidentally invoked the stable-diffusion.cpp probe using an undefined `entrypoint`, and its publication path incorrectly used the stable-diffusion.cpp auto-activation policy.
- The stable-diffusion.cpp staged installer did not invoke the capability probe or atomically activate the probed record, so both negative probe tests failed to raise.
- The llama.cpp test expected an active record despite the documented source-specific policy that leaves llama.cpp inactive pending its own activation probe/policy.

Command:
```bash
ruff check \
  agent/inference/runtime_manifest_v2_installer.py \
  agent/inference/runtime_registry.py \
  api/runtime_activation.py \
  tests/test_runtime_manifest_v2_installer.py \
  tests/test_runtime_registry.py \
  tests/test_runtime_activation_api.py
```

Result: **9 Ruff findings**, including the undefined names above and import ordering. The reported output also included import-order findings in the runtime activation API and its tests.

Command:
```bash
python -m compileall \
  agent/inference/runtime_manifest_v2_installer.py \
  agent/inference/runtime_registry.py \
  api/runtime_activation.py
```

Result: no diagnostics were shown in the supplied terminal output; an explicit exit code was not included.

**Source correction on `main`:** OpenVINO has been restored to its inactive registration lifecycle and no longer calls the stable-diffusion.cpp probe. Stable-diffusion.cpp now probes both newly staged and already-installed executables before activation; new records are published and activated atomically. Failed new-install probes prevent publication; failed re-probes deactivate an existing active record fail-closed. The misplaced generic-test assertions were moved into the stable-diffusion.cpp success test, and the llama.cpp expectation now matches its inactive policy. Ruff import ordering was corrected in the touched API/test files.

**Source commits:** `2f0620927c2112486a97924a4106c70c7a385a0d`, `600c8e0a47c35b281e1a4a8dd5d5666b56b6d0db`, `418a5105f59835a8a5ec1a296bffc77217effbcd`, `90bb60c981855df60f164e47d6b0aeb187d8ce31`.

**Follow-up local validation reported by developer (macOS, 2026-12-08):**
- The same unittest command completed successfully: **81 tests, OK**.
- `python -m compileall` completed with no diagnostics in the supplied output (exit status was not separately shown).
- Ruff reported exactly three remaining `I001` import-order findings in the stable-diffusion.cpp installer local imports, runtime activation API imports, and runtime activation API test imports.
- Those three import-order findings have been corrected on `main`. Ruff and the unittest suite have **not yet been rerun after these final import-only commits**.

**Status:** FIX COMMITTED; LOCAL REVALIDATION PENDING. Rerun the same unittest and Ruff commands against the latest `main`. Do not treat the initial 81-test run as a pass. Actual stable-diffusion.cpp/Wan model-load and generation smoke tests remain separate acceptance gates.

---

## 2026-12-08 — stable-diffusion.cpp install-time activation batch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source changes:** `RuntimeManifestV2Installer` probes the staged `sd-cli` using `RuntimeProbeRunner` with `shell=False`, explicit minimal environment, 10-second timeout and bounded stdout/stderr. It requires the Wan CLI options used by `StableDiffusionCppVideoAdapter`, then atomically registers and activates the exact release through `ManagedRuntimeRegistry.set_active`. Existing records are re-probed before activation. Probe failure prevents registry publication. Desktop manual activation panel/widget/tests were removed; engine-card Active status now reads the exact installed Registry record's `active` field. Regression tests were updated/added.

**Commands not run in this source-edit environment:**

```bash
cd backend
python -m unittest tests.test_runtime_manifest_v2_installer tests.test_runtime_registry tests.test_runtime_activation_api
ruff check agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py api/runtime_activation.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation_api.py
python -m compileall agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py api/runtime_activation.py
cd ../desktop
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart test/bundled_inference_engines_section_test.dart
flutter test test/bundled_inference_engines_section_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart test/bundled_inference_engines_section_test.dart
```

**Status:** NOT RUN — no local PASS is claimed. macOS Debug launch, actual stable-diffusion.cpp install, Wan model-load/video-generation smoke and publisher-authentication verification remain pending. The CLI option-surface probe does not prove real model inference.

---

## 2026-12-08 — Native Inference Discovery grid height correction: focused local validation

**Developer-reported local evidence (macOS, from `desktop/`):**

Command:
```bash
flutter test test/models/model_catalog_grid_layout_test.dart
```
Result: **PASS** — `00:00 +5: All tests passed!` (all five focused regression tests passed).

Command:
```bash
flutter analyze \
  lib/models/model_catalog_grid_layout.dart \
  lib/screens/native_inference_screen.dart \
  test/models/model_catalog_grid_layout_test.dart
```
Result: completed with **9 info-level** `curly_braces_in_flow_control_structures` findings in `native_inference_screen.dart` (reported at lines 1066, 1485, 1514, 1782, 1978, 2088, 2437, 2479 and 2491). The supplied output contains no warning- or error-level diagnostics. This is not an analyzer-clean result.

**Scope:** This evidence closes the focused layout-helper regression test gate only. It does not establish Dart formatting, a complete Desktop test suite, macOS Debug build success, or visual confirmation that the original 80 px overflow is gone.

**Remaining validation:** Run `dart format --set-exit-if-changed` on the three changed Dart files (or run `dart format` and inspect the diff), then launch `flutter run -d macos --debug` and revisit Native Inference → Discovery Models at the window size that previously reproduced the overflow. Record the runtime result separately. No end-to-end UI PASS is claimed.

---

## 2026-12-08 — Native Inference Discovery grid height correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

**Reported failure:** Flutter reported a vertical RenderFlex overflow of 80 px in `desktop/lib/screens/native_inference_screen.dart` at the model-grid Column. Source inspection traced the constrained viewport to Discovery Models: its wrapper assumed eight cards at 286 px each, while the GridView rendered 326 px cards. At four columns, the wrapper reserved 592 px for a 672 px grid.

**Source correction:** Added shared `ModelCatalogGridLayout` geometry. Discovery viewport height now derives from the actual visible model count, responsive column count, 326 px standard card extent and 20 px row spacing. The helper shares the GridView's 20-item page limit and reserves an empty-state extent. The outer `SingleChildScrollView` remains the page scroll owner.

**Regression coverage:** `desktop/test/models/model_catalog_grid_layout_test.dart` covers the reported eight-card case (672 px), additional rows, the 20-item cap, empty state and invalid geometry.

**Files:** `desktop/lib/models/model_catalog_grid_layout.dart`, `desktop/lib/screens/native_inference_screen.dart`, `desktop/test/models/model_catalog_grid_layout_test.dart`.

**Validation:** NOT RUN in this source-edit environment. Required local commands are documented in `docs/desktop/DESKTOP_TESTING.md`. Dart format, focused Flutter test, targeted analyzer, macOS Debug build and visual UI verification remain pending. No PASS is claimed.

---

## 2026-12-08 — Chat video Computer Use guard syntax correction (LOCAL REVALIDATION PENDING)

**Developer-reported local evidence on the preceding `main` revision:** the requested Flutter test command could not compile either test target because `desktop/lib/main.dart:2504` had an unterminated `ScaffoldMessenger.showSnackBar` call. The compiler then reported an unmatched parenthesis, an unexpected `return` at line 2510, and excess positional arguments. `flutter analyze lib/main.dart lib/widgets/chat_model_selection.dart` reported the same syntax errors; it also emitted existing info-level lints at lines 2347 and 2463.

**Source correction on `main`:** closed the `SnackBar` and `showSnackBar` invocation before the early `return` in the Computer Use + selected-video-model guard. No routing or policy behavior was changed.

**Source commit:** `b81083fdaa72c210472ede8954501e62d978ea6e`.

**Validation:** the developer's supplied run is recorded as **FAIL** for the pre-fix revision. The corrected source has not yet been rerun locally. Re-run the same focused Flutter tests and analyzer against this commit; do not treat the earlier analyzer info-level lints as build errors. No PASS is claimed.

---

## 2026-12-08 — Chat Video Generation moved into Add Model (LOCAL VALIDATION PENDING)

**Reported UX defects:** the user expected Video Generation to behave like other model specialties in Chat → Add Model, not through a dedicated Composer toggle. Wan 2.2 was registered in the separate local Video Provider registry but did not appear in Add Model.

**Source findings:** `ChatModelSpecialty.video` was explicitly marked unavailable; `ChatModelSelectionDialog` only received ordinary Providers and the image-model inventory; and Desktop loaded Video Providers into a separate Composer-only dropdown/toggle. The video Provider API already returned `enabled`, `components_ready` and `runtime_active` fields.

**Source changes on `main`:**
- Add Model now receives the dedicated Video Provider inventory and lists enabled local video models under Video generation.
- A video model can be selected only when required components are ready and the compatible managed Runtime is active. Unready providers remain visible with a specific disabled reason.
- The selected video Provider is returned from the dialog, appears as a Chat model chip, is conversation-scoped, and dispatches prompts through the typed video-generation route.
- Removed the Composer Video toggle and video Provider dropdown.
- Image and video generation model selections are mutually exclusive. New conversations clear the selected video model.
- Added Flutter regression coverage for selecting a ready video Provider, rejecting an inactive Runtime, and asserting the Composer toggle is absent.

**Source/test commits:** dialog `ecf2b6acf486b018f4df3bf6535b7e9d4d9ac52c`, formatting `e66a4bda57a1f87c5d663db23f2eb2f834c08b01`; Desktop integration `d79f77384ca36e8142003685054f114fa8993070`, `a58fdaf28b1b8099ea8e09b04cc11f396aac29dc`, dispatch guard `88ae0e51f80f3a7cc234858027cee7701f96ba50`; selection exclusivity `8f0b5a7d76642b1756cbdd91a511ee03019cefb0`, saved-image-source cleanup `844a33a693e170b61d35befbccb6e5fd001b8145`, selected-model rail/empty-state correction `2dd30a3072755469abbd240642a9fde2c9559074`, video picker formatting `2de2bd25e84abb776992e673d77ade0fb4dedbac`, Provider matching formatting `9c5f12e769d808d1efb6b9d0a3b3ef8e3a068b91`, Desktop formatting `d9c325d8662f5e12259c0ca40c4bd48564fa8727`, selected-model rail formatting `4b6bd7b56ff9a7598784f98ec8194cb786b947b7`; tests `6b8eb20b442fd66ad45a727d3ac6990df646af14`, `98088c54726ee122102f980eb2669506790ccda8`, `db8b327afebc29c27577365b83c64d05d9e4fc1b`, `9c41162a2ab4f2458d4a03ffdad64973aaf9cc8a`, selected-video-chip Widget test `a9aa48973e5414c9cd6cf6a560d951c131db6790`, formatting `173a173b71bf82f59faf4f299b10f8413108a409`, `77a24fc099f4665a3347a4e5be980b9bbc095fbf`, final chip assertion formatting `0a75e694ad1a3d5880f2a9c51bfd42ef59145429`, `6d4e650ef80d2a8cded428e8a5c94c70392a1abb`; contracts/changelog `dfe082d742d0fcd5f67101e1a1265203fedfc238`, `f8cda22db6b33d7cdd0a9dde5ba303d27143b285`, `3f841aa0fcf96a4fa5b09a0709804dfb83879e12`.

**Validation:** NOT RUN in this source-edit environment. No Flutter formatter, focused Widget tests, analyzer, macOS Debug build or real Wan 2.2 Chat smoke was executed here. No PASS is claimed. Developer-local validation is required against the latest `main` HEAD; actual model-backed generation remains a separate acceptance gate.

---

## 2026-12-08 — Desktop Chat video save/open URI type correction (LOCAL VALIDATION PENDING)

**Developer-reported macOS Debug build evidence:** Backend started successfully on `127.0.0.1:8765`; Flutter compilation failed in `desktop/lib/widgets/conversation_timeline.dart` at the generated-video save/open path. `FilePicker.saveFile` returns a `Uri` in the installed dependency API, but the code incorrectly wrapped it in `Uri.file(path)`. The compiler reported that `Uri` could not be passed where `String` was expected.

**Source correction on `main`:** pass the returned URI directly to `launchUrl(path, mode: LaunchMode.externalApplication)`. This preserves the URI produced by the file picker and matches the `url_launcher` API.

**Source commit:** `0667661dec45070cf4baff7b73148e8c6315d13b`.

**Validation:** the developer's reported build is FAIL on the pre-fix source. The corrected source has not yet been built locally. Required retest: `cd desktop && flutter run -d macos --debug` (or `flutter build macos --debug`). No PASS is claimed until the corrected revision compiles.

---

## 2026-12-08 — VG-01 Chat video generation source slice (LOCAL VALIDATION PENDING)

Source changes on feature/chat-video-generation:
- Added ChatVideoAssetManager with bounded transient AVI validation, Request/Conversation ownership, byte quota, integrity digest and expiry.
- Added local POST /api/v1/video-generation/generate and authenticated video asset retrieval. The route requires an exact enabled Video Provider, active compatible managed Runtime, exact managed model and required components.
- Added Desktop video generation service calls, explicit Chat Video mode, exact Provider selection, transcript asset marker and video result card with Save/Open through the OS player.
- Added focused transient video asset manager regression source.

Validation status: NOT RUN in this source-edit environment. No Backend unittest/pytest, Ruff, compileall, Flutter format/test/analyzer, or repository-root git diff --check result is available. No PASS is claimed. Actual Wan 2.2 generation on the developer's Mac, CPU runtime performance, cancellation behavior and AVI playback must be validated locally. Inline playback, I2V and durable video save remain out of scope for this slice.

## 2026-12-08 — Wan 2.2 VAE dependency source correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Finding:** Repository source inspection and the published Hugging Face model card/tree showed that `wan2.2_vae.safetensors` is stored at the root of `off-grid-ai/Wan2.2-TI2V-5B-GGUF`. The previous curated mapping pointed to `Comfy-Org/Wan_2.2_ComfyUI_Repackaged/split_files/vae/wan2.2_vae.safetensors`, which does not match the model's published companion-file instructions.

**Source correction:** The resolver now uses the exact downloaded model revision metadata for the VAE, including the repository-published file size and SHA-256. The UMT5 encoder remains resolved from `off-grid-ai/Video-Companions-GGUF` using its own Hub revision and digest. The generic component-plan fallback was aligned to the canonical Wan 2.2 VAE artifact. Added focused regression coverage for the exact VAE repository/path/revision and the external encoder source.

**Source/test commits:** `d97e30608fe082635679817d977a0f36a050469c`, `6c4fa43db61f2b55c12b8df42dcbcdb0db616c84`, `bb79cfc22fe6bb592b85ddf44f9e6f681e2962aa`, `c680de2571fb731f2cd68973257a2b5d1d717c04`, `63b884bc216dfdc74746ca14f0fe2c24d76a72d3`, `9af57eff242530e6d38e07523691dcfafe86682c`, `6a4cf20d72d9c194eb7a22031918f136c02c267b`.

**Validation commands (run from `backend/`):**
```bash
python -m unittest tests.test_model_dependency_resolver tests.test_video_component_sources tests.test_video_generation_api -v
ruff check agent/inference/model_dependency_resolver.py agent/inference/video_component_sources.py api/video_generation.py tests/test_model_dependency_resolver.py tests/test_video_component_sources.py tests/test_video_generation_api.py
python -m compileall -q agent/inference/model_dependency_resolver.py agent/inference/video_component_sources.py api/video_generation.py tests/test_model_dependency_resolver.py tests/test_video_component_sources.py tests/test_video_generation_api.py
```

**Result:** NOT RUN in the repository connector environment. No PASS is claimed. Developer-local Backend validation and a live macOS Get Dependencies retry are required. If the live request still fails, capture the complete bounded `reason_code` from the API response/log; do not infer success from the model card's total size.

---

## 2026-12-08 — Downloaded-model dependency Backend focused validation PASS (developer-reported)

**Environment:** developer-local macOS host, active Python virtual environment; commands executed from `backend/`.

**Exact commands:**
```bash
python -m unittest tests.test_model_dependency_resolver tests.test_video_component_sources tests.test_video_generation_api -v
ruff check agent/inference/model_dependency_resolver.py agent/inference/video_component_sources.py api/video_generation.py tests/test_model_dependency_resolver.py tests/test_video_generation_api.py
python -m compileall -q agent/inference/model_dependency_resolver.py agent/inference/video_component_sources.py api/video_generation.py tests/test_model_dependency_resolver.py tests/test_video_generation_api.py
```

**Developer-reported results:** focused unittest selection **13 tests, OK** (0.046s); Ruff **All checks passed!**; compileall completed without diagnostics.

**Scope:** closes the focused Backend unittest/Ruff/compileall gate for the downloaded-model dependency resolver, component source metadata and video-generation dependency-plan API, on the post-style-fix source. Evidence is developer-reported; commands were not executed by the documentation environment.

**Remaining gates:** Desktop formatter/tests/analyzer and the live macOS Get Dependencies/download flow for `off-grid-ai/Wan2.2-TI2V-5B-GGUF` remain unvalidated. The focused Backend result does not establish successful external downloads or inference.

---

## 2026-12-08 — Downloaded-model dependency Backend validation update

**Developer-reported environment:** macOS, active Python virtual environment; commands executed from `backend/`.

**Reported results on the pre-style-fix source:**
- Focused unittest selection: **13 tests, OK**.
- `python -m compileall -q ...`: completed without diagnostics.
- Ruff found **3 style findings**: two import-order findings (resolver and API) and one SIM117 nested-context finding in the resolver test. No functional test failures were reported.

**Style-only corrections committed on `main`:** formatted the resolver import block, sorted the local validation imports, and combined the test's nested context managers. These changes do not alter runtime behavior.

**Source commit after style corrections:** `5ebfaf680b7bed776348c145a603f9c8973fc737`.

**Revalidation required:** rerun the same focused unittest, Ruff and compileall commands against this exact `main` HEAD. The 13-test and compileall results above predate the style-only corrections; Ruff has not yet been rerun after them. No post-correction PASS is claimed. Desktop validation and the real Get Dependencies/download flow remain separate gates.

---

## 2026-12-08 — Downloaded-model dependency resolution diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Backend dependency resolver, architecture-rule component metadata, dependency-plan API error contract, and focused regression tests for the Wan 2.2 downloaded-model flow.

**Source changes:**
- Reuse the canonical Hub metadata and SHA-256 parser for manifest and curated architecture dependencies.
- Preserve bounded reason codes for upstream HTTP status, timeout, network, JSON and metadata integrity failures.
- Return invalid model source identity as 422 and resolver failures as 502 with a safe reason_code; do not expose upstream bodies or arbitrary exception text.
- Keep a verified empty dependency plan as status=none.
- Add focused regression coverage for reason-code propagation, digest requirements and empty resolution.

**Validation commands (run from repository root):**
```bash
cd backend
python -m unittest tests.test_model_dependency_resolver tests.test_video_component_sources tests.test_video_generation_api -v
ruff check agent/inference/model_dependency_resolver.py agent/inference/video_component_sources.py api/video_generation.py tests/test_model_dependency_resolver.py tests/test_video_generation_api.py
python -m compileall -q agent/inference/model_dependency_resolver.py agent/inference/video_component_sources.py api/video_generation.py tests/test_model_dependency_resolver.py tests/test_video_generation_api.py
```

**Desktop validation commands (run from desktop/):**
```bash
dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart
flutter test test/native_inference_service_test.dart
flutter analyze lib/services/native_inference_service.dart
```

**Result:** NOT RUN in this environment. The GitHub repository connector supports source inspection and Git object writes but does not execute project tests; GitHub Actions is not treated as local validation evidence.


**Source revision:** `127f714ec9b299813807861c75b8fb8c25aa0a2d` on `main` (the dependency-resolution source, regression tests, Desktop diagnostic display, and documentation sync are included in this batch).

**Status:** SOURCE IMPLEMENTED — LOCAL VALIDATION REQUIRED. No PASS is claimed. After pulling the exact commit, run the commands above locally and provide the unedited output and tested HEAD SHA. Then repeat the real Desktop Get Dependencies plan check for off-grid-ai/Wan2.2-TI2V-5B-GGUF.

---

## 2026-12-08 — Repair Desktop native inference screen structure (LOCAL VALIDATION PENDING)

The Desktop native_inference_screen.dart file contained a truncated _downloadedModelDependencyInfo condition, a detached _downloadedModelCompletionAction method body, and an orphaned duplicate fragment after _CyberpunkModelArtworkPainter. The source repair restores both methods inside _NativeInferenceScreenState, preserves the Hugging Face dependency-info and completion-action behavior, and removes only the orphaned trailing fragment.

The source correction is committed on main as 115bee0c4f09dbb514f3523f22d51eb47bf4032e. No local Dart formatter, analyzer, Flutter test, or macOS build was run in this environment. Validation remains pending; no PASS is claimed.

Recommended local validation:

```bash
cd desktop
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart
flutter analyze lib/screens/native_inference_screen.dart
flutter build macos --debug
```

## 2026-12-08 — Downloaded-model dependency lifecycle final implementation record

Implementation commit on `main`: `3b68fc5a8fa892ef9339303766bf34006baf651d`.

Scope: repository-manifest resolution at the exact model revision; curated exact-repository and conservative architecture rules; pinned source revision, exact file path, size and SHA-256 validation; missing-dependency size in downloaded model cards; explicit consent, per-file progress aggregation and cancellation using the existing download task manager.

Validation: NOT RUN locally in this environment. A local checkout could not be created because outbound GitHub access is unavailable, and the repository connector does not execute project tests. This is not a PASS. Developer-side commands remain those listed in the pending-validation entry above.

Status: IMPLEMENTED — LOCAL VALIDATION REQUIRED.



## 2026-12-08 — CU-GGUF.2 stream flag request-contract regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Repository inspection traced `INVALID_GGUF_COMPUTER_USE_REQUEST` to a wire-contract mismatch: the shared OpenAI-compatible Provider transport sends `stream: false`, while the GGUF Computer Use endpoint's strict allowlist did not include the field. The endpoint now allows the field only when its value is exactly boolean `false`; streaming requests remain rejected. Added API regression coverage for accepted non-streaming transport and rejected streaming input. No local test command has been run in this environment; developer-local pytest, Ruff and compileall remain pending, followed by a live Debug Desktop Computer Use retest. No runtime success is claimed.

---

## 2026-12-08 — Downloaded-model dependency implementation (LOCAL VALIDATION PENDING)

Backend resolver/API, Flutter service/widget/card integration, and dependency tests were committed to main. No local test or analyzer command was executed in this environment; the GitHub contents connector does not provide a local checkout, and GitHub Actions is not acceptance evidence.

Required local validation:
- `python -m unittest backend.tests.test_model_dependency_resolver`
- `python -m unittest backend.tests.test_video_generation_api`
- `flutter test test/native_inference_screen_test.dart`
- `dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart lib/widgets/downloaded_model_dependencies.dart`
- `flutter analyze`

Status: IMPLEMENTED — LOCAL VALIDATION PENDING.

## 2026-12-07 — stable-diffusion.cpp release installation source changes (LOCAL VALIDATION PENDING)

Committed the Backend official GitHub release resolver/consent path, source-specific native ZIP extractor and managed Runtime installer, runtime-scoped API review, Desktop engine-card flow, service-side candidate validation, and focused Backend/Flutter regression source. The target is macOS arm64 with a conservative CPU compatibility target. The upstream release omits the stable-diffusion.cpp SD_METAL option, while GGML may still include generic Metal by default on Apple. Actual Metal execution is unverified and is not claimed. Installation publishes an inactive Runtime; model weights and inference adapter are out of scope.

Not run by the assistant: Backend unittest, Ruff, compileall, Flutter format/test/analyze, macOS target-host release download/install, or post-install activation/readiness. No validation PASS or successful installation is claimed.

Required developer-local checks from the backend directory:
- python -m unittest tests.test_stable_diffusion_cpp_archive tests.test_runtime_consent_workflow tests.test_runtime_consent_provider tests.test_runtime_manifest_v2_installer tests.test_runtime_registry tests.test_runtime_consent_api
- ruff check agent/inference/runtime_upstream_acquisition.py agent/inference/runtime_upstream_candidate.py agent/inference/runtime_consent_workflow.py agent/inference/runtime_consent_provider.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/stable_diffusion_cpp_archive.py agent/inference/runtime_discovery.py api/runtime_consent.py tests/test_stable_diffusion_cpp_archive.py tests/test_runtime_consent_workflow.py tests/test_runtime_consent_provider.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py
- python -m compileall -q agent/inference/runtime_upstream_acquisition.py agent/inference/runtime_upstream_candidate.py agent/inference/runtime_consent_workflow.py agent/inference/runtime_consent_provider.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/stable_diffusion_cpp_archive.py agent/inference/runtime_discovery.py api/runtime_consent.py

Required developer-local checks from the desktop directory:
- dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart
- flutter test test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart
- flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart

Target-host acceptance remains separate: rebuild/restart Backend and Desktop on macOS arm64 CPU, request Install from the stable-diffusion.cpp card, approve the exact official release candidate, confirm the ZIP download/extraction and inactive Registry record, then separately verify activation/readiness only if a supported adapter exists.


## 2026-12-03 — ADR-080 CU-H H0 repository/source inspection (BLOCKED; NOT A VALIDATION PASS)

**Scope:** Read-only H0 review for the CU-H acceptance batch on `main`.

**Baseline:** `88f2eb775fbb7de4e90a53a92845469615e00ae9`. The CU-H contract was added in scope commit `b388b6741b3eb7d4666b8ccd9e017e8c32aa0ec4`.

**Inspected sources:** `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-080), `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md`, `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md`, `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`, current Backend/Flutter/Runner test inventories, and the relevant Session, Provider Tool, Operation, Workspace handler, ProcessManager, filesystem and Provider capability source files.

**Findings:** CU-C's `observe_application` Tool is not registered in the current immutable Tool schema definitions; CU-E fixed-scope source is present but its latest local validation is not established; CU-F Workspace execution handler remains disabled (`workspace_action_execution_enabled=False` by default and not overridden by the current AgentContainer composition); CU-G focused 31-test/static evidence is distinct from the still-open live API Vision/Ollama/WebView runtime gate. See the CU-H runbook for the complete H0 readiness matrix and exact source/test inventory.

**Commands:** No local shell command was executed. No `pytest`/`unittest`, Ruff, compileall, Flutter analyze/test, Xcode build/XCTest, Provider request, TCC probe, capture or Computer Use Task was run in this environment.

**Result:** Repository baseline and source/test inventory reviewed. Developer-local clean working tree, Python/Flutter/Xcode/macOS versions, Provider configuration, responsible-process TCC attribution and live runtime evidence remain unavailable.

**Tests:** NOT RUN.

**Status:** **BLOCKED / IN PROGRESS**. This entry records source inspection only; it is not a test PASS, H0 PASS, or ADR-080/CU-H acceptance. H1/H2 are not started; H3/H4 remain locked.

---

## 2026-12-03 — Batch 3 verified Worker workspace staging (SOURCE + REGRESSION COMMITTED; LOCAL MACOS VALIDATION PENDING)

**Scope:** XPC StageStore handoff from the verified App Group wheel stage into a fresh private XPC Service TMPDIR workspace. No package command is dispatched.

**Changed source:**
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift`: creates the stage-ID-bound private workspace; copies the exact declared wheel inventory through descriptor-relative `openat`/no-follow descriptors; checks source/destination file type, owner, link count, mode and size; verifies SHA-256 for both source and copied destination; uses 64 KiB bounded I/O and fsync; stores the exact install request in a 0600 workspace owner marker; and performs bounded request-owned cleanup.
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift`: `verifyStage` now prepares the private workspace after stage verification/readiness checks; `discardStage` removes the matching Worker workspace before discarding the App Group stage.
- `desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift`: caps aggregate wheelhouse size at 2 GiB.
- `desktop/macos/RunnerTests/RunnerTests.swift`: adds regressions for exact copied bytes/modes/owner marker/cleanup, symlinked workspace-root rejection, owner-marker mismatch retention and aggregate-size overflow.

**Commits:** workspace implementation `13b8b505`; Service lifecycle integration `9ba62083`; aggregate request bound `2e4240a5`; tests `4a924455`; subsequent root identity, marker-retention, destination-digest and workspace-capacity/source-metadata corrections `6667f635`, `b772f372`, `e681e0c8`, `e7ac7bba`; owner-marker mismatch regression `30430df4`.

**Validation command required on the developer's macOS host after pulling main:**
```bash
cd desktop
xcodebuild \
  -workspace macos/Runner.xcworkspace \
  -scheme Runner \
  -configuration Debug \
  -destination 'platform=macOS' \
  -derivedDataPath build/macos \
  test
```

**Result:** NOT RUN after this source change. The previously supplied 63/63 Runner XCTest PASS predates these new workspace methods/tests and is not evidence for this revision. No PASS is claimed for this slice. Review-only isolated Swift syntax checking of the aggregate-size reduction is not a substitute for Xcode build/XCTest.

**Security/status boundary:** Worker command dispatch, create → install → validate sequence enforcement, Runtime output transfer, effective sandbox/network-confinement validation, and managed Installer/Registry integration remain incomplete. `execution_enabled=false`; package execution and Registry publication remain disabled. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — T4 first developer-local compile attempt FAILED; source correction committed

The developer ran the focused Flutter test command on macOS. Test loading failed before any test body ran because two Dart compile errors were found: (1) `waitForOutboundPromptVerification` interpolated a Provider profile without receiving/defining it; (2) a JavaScript end-of-string `$` inside the Dart interpolated triple-quoted bridge script was parsed as Dart interpolation. Corrected the method to accept the Provider and resolve its explicit profile, passed the Provider at the bridge call site, and escaped the JavaScript regex anchor for Dart. No Flutter test PASS is claimed; rerun the focused test command and `flutter analyze` after pulling the fix.

---
## 2026-12-03 — COC-001 T4 WebView Provider isolation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Source:** `desktop/lib/services/provider_fresh_thread_adapter.dart`, `desktop/lib/services/webview_bridge_service.dart`, `desktop/lib/webviews/ai_webview.dart`.

**Regression:** `desktop/test/services/provider_fresh_thread_adapter_test.dart` and the fresh-thread-bound generated-media metadata cases in `desktop/test/services/webview_bridge_service_test.dart`.

T4 navigates each supported cloud Provider to its canonical new-thread route for every Backend Request, requires a request/generation-bound proof of an empty conversation and composer, verifies the exact projected prompt in a same-origin Fetch/XHR POST body, and fences response/SSE/DOM/media capture to the same fresh-thread generation. Unsupported or unprovable states fail closed. WebKit login persistence is retained. The WebView controller-ready callback is not repeated on subsequent route navigations.

**Validation:** NOT RUN in this environment. Developer-local Flutter tests, `flutter analyze`, and authenticated macOS live WebView acceptance are pending. No T4 PASS or overall COC-001 acceptance is claimed.

---

## 2026-12-03 — COC-001 T3 focused local validation PASS (DEVELOPER-RUN)

After pulling the T3 regression corrections on macOS, the developer ran the exact 12-module Backend unittest selection: **150 tests, OK**. Targeted Ruff reported **All checks passed!**; `python -m compileall -q agent api tests` and `git diff --check` completed without errors. This closes T3's scoped local-validation gate only; full Backend, Flutter/Desktop, live WebView and overall COC-001 acceptance remain separate.

---

## 2026-12-03 — Batch 3 Worker command execution core (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Worker-side fixed command planner and bounded subprocess lifecycle only.

**Source behavior:**
- Exact command allowlist: `create_environment`, `install_wheels`, `validate_environment`; no arbitrary executable, shell, caller path or caller environment.
- Pinned app-bundled CPython 3.14.10 creates the venv; the venv interpreter installs only the declared wheel paths with pip index and dependency resolution disabled.
- Validation runs `pip check` and fixed runtime imports.
- Worker verifies App Sandbox/inheritance/no-network state and exact Team-bound XPC Service parent; wheel files are reopened without following symlinks and checked for type, owner, link count, mode, size and SHA-256.
- Subprocesses use `posix_spawn`, no shell, a dedicated process group, request-wide deadline, cancellation handling and independent 256 KiB stdout/stderr caps. Responses remain bounded and path-free.

**Regression source:** RunnerTests now covers fixed venv command construction, declared-wheel-only offline pip arguments, symlink rejection, fixed validation commands, stage mismatch and writable workspace rejection.

**Commits:** Worker `33c6e9a8`, `451f2597`, `6f3eac4d`, `56a63f91`, `92763f48`, `8566310e`, `f6ad8293`, `93b49a03`; protocol/planner `42e496e1`, `893f1bc0`, `acbd2f91`, `5061c967`; tests `6b0ff2c5`, `0412a80e`, `6e7c1012`.

**Not implemented in this slice:** XPC Service execution dispatch, App Group → private Worker workspace preparation, stage command-sequence state, Runtime output transfer and managed Installer integration. The Service still launches only the read-only `--protocol-version` probe. No Worker package execution, Registry publication or activation is enabled.

**Validation:** No macOS Xcode build, Runner XCTest, signed Worker execution, cancellation/timeout integration test or effective sandbox/network-confinement test has been run after these source changes. This entry records implementation state, not a validation PASS. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — COC-001 T3 regression-test alignment correction (TEST FIX COMMITTED; LOCAL VALIDATION PENDING)

The developer's focused macOS run reported 150 tests with 1 failure and 3 errors, plus two Ruff I001 findings. Review traced the reported failures to stale regression fixtures/assertions rather than evidence of a production context-projection defect: the multi-Provider FakeContext omitted the ContextTracker.add_decision capability; the standalone CHAT/QUESTION response-only test still expected Project-owned mutation despite COC-001's Conversation owner and transient-context policy; and the Conversation response bridge assertion expected a synthetic request ID although the canonical Request identity must remain unchanged. Updated those regression fixtures/assertions and corrected the two import-order findings. No production authorization, memory ownership, provider dispatch, Action execution, or Request lifecycle behavior was relaxed or changed.

The developer-reported compileall and git diff --check completed without reported errors on the pre-correction tree. Post-correction local unittest, Ruff, compileall and diff-check remain PENDING. No T3 validation PASS is claimed; rerun the exact T3 command set after pulling this commit.

---

## 2026-12-03 — Batch 3 focused Python validation refreshed (UNITTEST + COMPILE PASS; RUFF PASS)

Developer-reported local macOS validation:

- Focused unittest command: `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests tests.test_diffusers_offline_runtime_installer tests.test_diffusers_offline_sandbox` — **36 tests, OK** (2.877s). This run includes the staging-path canonicalization regression fix and was performed before the subsequent import-spacing/import-order-only commits.
- Targeted `python -m compileall -q` over the six affected source/test files — completed with no output or errors, in the same pre-style-fix run.
- Targeted Ruff command over those six files — after pulling the two style-only fixes, reported **All checks passed!**
- Style-only commits: `1efd8822722348b2057ed28d9555cb1cfd654dcb` (remove extra import separator) and `44f8c4f55d085f340624a4fa4aca4a3aa04bafab` (sort sandbox helper imports).

This closes the focused Python unittest, lint and compile gates for the listed files. The unittest/compileall evidence predates only the two import-formatting changes; Ruff was rerun on the revision containing both. It does **not** establish effective macOS sandbox/network confinement, successful offline wheel installation, native XPC/Worker execution, Registry publication/activation, publisher trust review or MPS inference. Batch 3 remains **PARTIAL/BLOCKED**; `execution_enabled=false`, Worker package execution and Registry publication remain disabled. Continue to require target-Mac isolation and real-install acceptance evidence.

---

## 2026-12-03 — Batch 3 staging-path canonicalization regression (LOCAL FAIL; SOURCE FIX COMMITTED; REVALIDATION PENDING)

Developer-reported macOS validation after fast-forwarding to `4a806a7dd366dba27dcd9d8cbd593915a75cb134`:

- Focused unittest selection: **34 tests, 1 failure**. The failing integration test rejects the staged venv executable before sandbox launch because the lexical command path begins with `/var/folders/...`, while the validated stage root is canonicalized to `/private/var/folders/...`. `Path.relative_to()` therefore rejects two path spellings that resolve to the same staging location.
- The supplied Seatbelt log still contains optional runtime denials (`/dev/dtracehelper`, Mach lookups, `vfs.disk-space`, `/var` metadata and Homebrew optional dependency metadata). The current traceback occurs in command-path validation before those denials can be treated as the cause of this run's failure.
- Targeted Ruff reports I001 in `diffusers_offline_xpc_stage.py`. The two E902 findings in that command came from passing dotted unittest module names instead of file paths; use `tests/test_diffusers_offline_runtime_installer.py` and `tests/test_diffusers_offline_sandbox.py`.
- Targeted compileall completed successfully.

The validator now checks that the final executable itself is not a symlink, resolves the executable strictly, and enforces containment against the canonical stage root using the resolved path. Added regression coverage for a symlinked parent alias resolving inside staging and for rejection of a symlinked executable. This preserves the canonical staging boundary and does not widen Seatbelt permissions.

**Source/test commits:** `3a364f10ef6667a7706acb65aeecd6264738bae6` (validator) and `7fa3ec20e59fe496894b7c4e66981339f39e5f98` (regressions). Documentation/context commits: `91d68f56b7d3e28a7be4109bd5793209b9bb788b`, `682d2046a093ba6856358afc4127e9fee1f9cde0`, `1dff79337bb8da7a9b8a8665cf46d70463efd5c6`. Post-fix macOS unittest, Ruff, compileall and Seatbelt/network-confinement validation remain pending. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled.

---

## 2026-12-03 — COC-001 T3 Context Projection (LOCAL VALIDATION PENDING)

**Source:** main; implementation details and scope: docs/history/COC-001_T3_CONTEXT_PROJECTION.md.

**Commands required from backend/ after pulling current main:**

~~~bash
python -m unittest tests.test_memory_context_projection tests.test_request_worker_context_scope tests.test_request_worker tests.test_request_worker_reliability tests.test_request_lifecycle tests.test_execution_engine_context tests.test_execution_engine_multi_provider tests.test_execution_engine_response_only tests.test_conversation_store tests.test_api_task_memory_owner_admission tests.test_api_provider_queue_saturation tests.test_task_runner_computer_use_feedback_recovery
ruff check agent/context/memory_context_projection.py agent/task_runner.py agent/execution/request_worker.py agent/execution/execution_engine.py tests/test_memory_context_projection.py tests/test_request_worker_context_scope.py tests/test_request_worker.py tests/test_request_worker_reliability.py tests/test_request_lifecycle.py tests/test_execution_engine_context.py
python -m compileall -q agent api tests
git diff --check
~~~

**Result:** NOT RUN in this environment. No unittest, Ruff, compileall or diff-check PASS is claimed. Developer-local evidence is required before T3 validation acceptance; GitHub Actions is not a substitute.

---

## 2026-12-03 — Batch 3 Seatbelt Homebrew executable-path denial (LOCAL FAIL; EXACT-PATH FIX COMMITTED; REVALIDATION PENDING)

Developer-reported macOS validation after pulling the then-current `main` revision:

- Focused unittest selection: **34 tests, 33 passed, 1 failed**. The sole failure remains `test_macos_sandbox_executes_host_and_staging_python`; the child venv bootstrap reports `Operation not permitted` for `/opt/homebrew/opt/python@3.14/bin/python3.14`.
- Targeted Ruff: one `I001` import-order finding in `diffusers_offline_xpc_stage.py`. The import grouping was corrected on `main` in commit `81aefad69b7d76a353d78f8c92813818e489e65f`; post-fix local Ruff has not yet been reported.
- Targeted compileall completed successfully.
- The supplied Seatbelt log identifies a denied intermediate Homebrew vnode: `/opt/homebrew/Cellar/python@3.14/3.14.6/bin/python3.14` (`file-read-metadata`). It also reports optional/runtime probes involving `/dev/dtracehelper`, Mach lookups, `vfs.disk-space`, `/var` metadata and global site-packages.

The profile now admits the exact formula-level `bin/python` symlink only after verifying that it resolves to the already verified base executable. Its read and metadata rules are exact-path grants with parent-directory metadata traversal only; no Homebrew subtree read/write, broader process-exec or network permission was added. The macOS smoke test now uses `-S --without-pip` so it tests host/staging interpreter execution without implicitly running ensurepip or scanning global site-packages.

Source/test commit: `d29a9685de6faf88552b516ba405514a8e512ea8`. These changes have **not** been validated locally yet. The next required evidence is the focused unittest, Ruff and compileall rerun on the latest `main`, followed by effective network/filesystem confinement checks. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled.

---

## 2026-12-03 — COC-001 T2 focused local validation PASS (DEVELOPER-RUN)

Developer-reported local macOS validation from the Backend virtual environment after pulling origin/main:

- Six focused unittest modules (memory owner scope, RequestWorker context scope, Task API owner admission, Provider queue saturation, Task queue saturation, and Computer Use feedback recovery): **89 tests, OK** (0 failures, 0 errors).
- Targeted Ruff over the eleven T2 source/test files listed in the T2 evidence report: **All checks passed!**
- `python -m compileall -q agent api tests`: completed successfully with no errors/output.

The developer repeated the unittest selection after the initial successful run; both runs completed with 89 tests and `OK`. The second run was followed by the reported Ruff and compileall checks. Expected error-level diagnostic logs from negative-path regressions did not cause test failures.

**Result:** COC-001 T2 focused Backend validation **PASS** for the exact unittest, Ruff and compileall scope above. This is developer-reported local evidence, not a full Backend suite, Flutter/Desktop validation, live WebView validation or overall COC-001 acceptance. T2's scoped validation gate is closed; T3 — Context Projection Enforcement — is next.

---

## 2026-12-03 — Batch 3 Homebrew executable resolution follow-up (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Follow-up to the developer-reported failures: the Homebrew resolver now derives the formula/Cellar relationship from the resolved base executable rather than assuming `sys.base_prefix` is already expressed through the Cellar path. It verifies that the resolved base prefix remains inside the exact formula version, that `opt/<formula>` resolves to that exact formula root, and that `opt/<formula>/bin/<python>` resolves to the already verified base executable. No broad Homebrew subtree read or write permission was added. The regression fixture now models Homebrew's formula-level `bin/python` symlink to the framework interpreter.

Commits on `main`: source `e1cd5d84a6945291336e5037b7bea0f43f54d2fc`; regression `e90d6af5f004bd5847f1f2868ae70cd2c3d74b2a`.

Local macOS unittest, Ruff and compileall have NOT been run in this environment. In particular, `test_macos_sandbox_executes_host_and_staging_python` remains a required target-Mac verification; no sandbox PASS or Batch 3 acceptance is claimed. Worker execution and Registry publication remain gated.

## 2026-12-03 — ADR-080 CU-G Ollama pre-authorization regression correction (LOCAL VALIDATION PASS)

**Developer-reported post-fix local validation (Backend virtual environment, macOS/Python 3.14):**
- Four-module focused pytest selection: **31 passed, 1 warning, 22 subtests passed** in 0.26s; no failures.
- Targeted Ruff over all eight CU-G source/test files: **All checks passed!**
- Targeted `python -m compileall -q` over the same eight files: completed successfully with no errors/output.
- The remaining warning is AnyIO's pytest-plugin `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias; it did not fail the run.

**Correction under validation:** commit `36d5429085d513b9422f68ad05092e1cbce21120` updates the missing-callback regression to assert that `httpx.AsyncClient` is never constructed, matching the production fail-fast authorization contract, and fixes the Ruff I001 import formatting.

**Result:** Focused CU-G validation **PASS** for the reported four-module pytest selection, eight-file Ruff check and eight-file compileall. This is developer-reported local evidence, not a full Backend suite or live runtime acceptance. Live API/Ollama/WebView runtime acceptance remains open.

---

## 2026-12-03 — ADR-080 CU-G API Vision SIM117 follow-up (LOCAL VALIDATION PASS)

**Source change:** Commit `4b75ad4c88d446e54ec8382286d2a689a1154bf1` on `main` combines the API Vision `AsyncClient` and streaming response context managers in `backend/agent/inference/api_vision.py`, resolving Ruff SIM117. No API payload, provider/model allowlist, endpoint policy, response-size bound or execution-authority behavior was intentionally changed.

**Developer-reported local validation (Backend virtual environment, macOS):**
- `ruff check agent/inference/api_vision.py tests/test_api_vision_inference.py` — **All checks passed!**
- `pytest -q tests/test_provider_capability_matrix.py tests/test_provider_tool_capability_profile_resolver.py tests/test_api_vision_inference.py tests/test_ollama_inference.py` — **30 passed, 1 warning, 22 subtests passed** in 0.20s.
- `python -m compileall -q agent/inference/api_vision.py tests/test_api_vision_inference.py` — completed successfully with no errors/output.

**Warning:** AnyIO's pytest plugin imports the deprecated `_pytest.python.CallSpec2` alias; Pytest reports `PytestRemovedIn10Warning`. It did not fail this validation and is not part of the API Vision source change.

**Status:** Focused CU-G validation **PASS** for the reported four-module regression selection, targeted Ruff and targeted compileall. This evidence does not establish live API/Ollama/WebView runtime acceptance; those CU-G acceptance items remain open.

---

## 2026-12-03 — Batch 3 macOS sandbox regression report and corrective source commit (POST-FIX VALIDATION PENDING)

**Developer-reported pre-fix commands and evidence (Backend virtual environment, macOS):**

- python -m unittest agent.inference.diffusers_offline_xpc_stage_tests tests.test_diffusers_offline_runtime_installer tests.test_diffusers_offline_sandbox: 33 tests, 1 failure. The failing test was test_macos_sandbox_executes_host_and_staging_python; Seatbelt denied venv bootstrap with "Operation not permitted" at /opt/homebrew/opt/python@3.14/bin/python3.14. The other 32 tests passed.
- A ResourceWarning reported an unclosed buffered reader/pipe during the failing test.
- Targeted ruff check reported five findings in diffusers_offline_xpc_stage.py: I001, UP035, UP037, S110 and BLE001.
- Targeted python -m compileall -q completed successfully.

**Corrective source/regression commit:** fce11e9bee21640cf2738e417b7dce6ce3bb4bcd on main.

The fix resolves the Homebrew Cellar hierarchy to the exact opt/<formula>/bin/python alias only when it resolves to the already verified base executable and remains inside the corresponding Cellar. It adds a regression for that layout and for an alias resolving outside Cellar. It also closes the captured stderr pipe after the reader thread drains and fixes the five Ruff findings using typed cleanup diagnostics.

**Post-fix validation:** NOT RUN / PENDING developer-local execution. No test, Ruff or macOS sandbox PASS is claimed from the source commit. The sandbox test must pass on the target Mac before this Seatbelt path can be considered validated. Worker execution and Registry publication remain disabled; Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — ADR-080 CU-G API Vision bounded response streaming (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Change:** `ApiVisionInferenceService` now consumes Provider responses through HTTP streaming and stops reading as soon as the decoded response body would exceed 8 MiB. Oversized responses fail with `api_vision_response_too_large`. This closes the unbounded buffered-response path without changing Provider/model allowlists, request payload formats, credentials policy, or execution authority.

**Regression:** `test_oversized_provider_response_is_rejected_while_streaming` exercises the over-limit response through the configured MockTransport.

**Validation:** Not run in this environment. No PASS is claimed. Developer-local focused API Vision tests, the four-module CU-G regression selection, targeted Ruff and compileall remain required. Formatting remains waived per developer instruction. Existing CU-G live API/Ollama/WebView runtime evidence remains open.

## 2026-12-03 — COC-001 T2 source implementation (LOCAL VALIDATION PENDING)

**Scope:** Canonical owner-scope admission across RequestStateManager, TaskRunner, Task API, Provider Panel direct-send, RequestWorker and ExecutionEngine handoff.

**Source changes:** Added `MemoryOwnerScope` / `MemoryOwnerKind`; persisted validated owner identity in Request state; rejected simultaneous Conversation/Project IDs; validated explicit Project ID format and existence; made unscoped Task API and Provider Panel requests Ephemeral; removed implicit default Project ID from Provider Panel, generic TaskRunner and Computer Use feedback continuation submissions; tagged Project Resume Build with exact Project ownership; and enforced Project-only durable context in RequestWorker.

**Regression source:** `test_memory_owner_scope.py`, `test_request_worker_context_scope.py`, `test_api_task_memory_owner_admission.py`, updated `test_api_provider_queue_saturation.py` and `test_task_runner_computer_use_feedback_recovery.py`.

**Not run:** Local Backend unittest/pytest, Ruff, compileall, Flutter tests/analyzer and live WebView/macOS validation. This environment did not execute the developer's local test environment. GitHub Actions is not accepted as project validation.

**Status:** Source implementation committed on `main`; local validation PENDING; no PASS claimed. Exact commands and acceptance boundary: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`.

## 2026-12-03 — ADR-080 CU-G focused validation PASS; live Provider acceptance remains OPEN (USER-RUN)

**Environment:** Developer-reported local macOS run from the Backend virtual environment after pulling the current `main` tree.

**Focused tests:** The four CU-G unittest modules (`test_provider_capability_matrix`, `test_provider_tool_capability_profile_resolver`, `test_api_vision_inference`, and `test_ollama_inference)) passed. The reported `pytest -q` result was **29 passed, 1 warning, 22 subtests passed**. The warning was the AnyIO pytest plugin deprecation warning for `CallSpec2`; no test failure was reported.

**Static checks:**
- Targeted `ruff check` over the eight CU-G source/test files: **All checks passed!**
- `python -m compileall -q agent tests`: completed with no errors/output.
- `ruff format --check` reported that eight files would be reformatted. The developer explicitly decided formatting is not required for this work; no formatter rewrite is authorized or included in the CU-G acceptance gate.

**Result:** PASS for the reported focused tests, targeted Ruff lint and Backend `agent`/`tests` compileall scope. This does not claim a full Backend suite or live Provider/runtime acceptance.

**Still open for CU-G runtime evidence:** API Vision allowlist behavior against a real configured API destination; Local Ollama live `/api/show` Vision probe and immediate pre-image-POST authorization recheck; and a runtime/integration confirmation that WebView remains without image injection or hidden Tool transport. Do not infer these from unit tests. No credentials, running Ollama instance or live Provider endpoint evidence was supplied in this validation report.

**Explicit boundary:** CU-G ends at the canonical fail-closed Provider capability policy, its Tool-profile/API-Vision integrations, focused regression coverage, static validation and the three Provider-class runtime checks above. CU-H owns end-to-end Task/session acceptance and is not a CU-G dependency. CU-G does not add WebView/GGUF Vision or Tool support, new adapters, fallback, Operation approval, Action authorization or Workspace execution authority.

## 2026-12-03 — COC-001 T1 source audit (documentation-only; no test execution)

**Scope:** Read-only inspection of main source and contracts for Main Chat, MyAgentWorkspace, Provider Panel, Task API, RequestStateManager, TaskRunner, RequestWorker, ExecutionEngine, ConversationStore, ProjectContext/ContextStore, Provider SessionManager/SessionStore and Desktop WebView dispatch.

**Evidence:** Full source call graph, line references, default/fallback inventory, existing regression coverage and T2/T3/T4 findings are recorded in `docs/history/COC-001_SCOPE_AUDIT.md`.

**Result:** T1 source audit completed. Confirmed Provider Panel cloud send uses `project_id="default"` without Conversation ID; generic Task API has no Project ID owner; RequestState lacks typed Project/Ephemeral scope; and generic WebView dispatch reuses the active Provider page/thread. Existing Main Chat Conversation isolation and dedicated Project-ID Resume Build paths were also identified.

**Validation boundary:** No Backend tests/pytest, Ruff, compileall, Flutter tests/analyzer or live WebView/macOS execution were run. This was a source-audit/documentation task; no test PASS or runtime acceptance is claimed. No application source or runtime Conversation/Project records changed.

## 2026-12-03 — ADR-080 CU-G focused unittest PASS (29/29; Ruff/compileall pending)

**Environment:** Developer-reported local macOS run from the Backend virtual environment.

**Command:**
```bash
python -m unittest \
  tests.test_provider_capability_matrix \
  tests.test_provider_tool_capability_profile_resolver \
  tests.test_api_vision_inference \
  tests.test_ollama_inference
```

**Result:** `Ran 29 tests in 0.020s — OK` (0 failures, 0 errors).

This verifies the focused capability-matrix, trusted Tool profile resolver, API Vision and Ollama inference unittest selection on the developer's local environment. Targeted Ruff and compileall results have not yet been supplied and remain pending. Live API-provider verification, live Ollama `/api/show`/image-send authorization, WebView transport acceptance and CU-H/E2E acceptance are not implied. CU-G remains partially validated until the remaining static checks are reported.

---

## 2026-12-03 — Managed CPython process-start smoke

**Command:** `swiftc /tmp/managed_python_launch_smoke.swift -o /tmp/managed_python_launch_smoke && /tmp/managed_python_launch_smoke`

**Result:** `managed CPython launch/version/timeout smoke: PASS` (Swift 6.2.1, Linux x86_64).

The source-equivalent harness exercised the fixed `--version` process shape and bounded response validator using local test executables: exact 3.14.10 output was accepted; a different version and a process exceeding the deadline were rejected; output larger than 64 bytes was rejected. This does not execute or validate the packaged macOS ARM64 CPython artifact and is not a type-check of the actual Worker target, Runner XCTest, Xcode/macOS build, or effective sandbox test. Those remain pending.

---

## 2026-12-03 — Managed CPython ARM64 Mach-O header smoke

**Command:** `swiftc /tmp/managed_python_macho_smoke.swift -o /tmp/managed_python_macho_smoke && /tmp/managed_python_macho_smoke`

**Result:** `managed CPython Mach-O header smoke: PASS` (Swift 6.2.1, Linux x86_64).

The source-equivalent helper harness accepted a valid 64-bit little-endian ARM64 Mach-O header and rejected a different CPU type and a symlinked candidate. This is a focused helper smoke only; it is not a type-check of the actual Worker target, Runner XCTest, Xcode/macOS build, or validation of the shipped CPython artifact. Those remain pending.

---

## 2026-12-03 — ADR-080 CU-F mutation guard focused validation PASS

Developer-reported post-pull validation on macOS, after fast-forwarding `main` to `52f1264b2d32c8169f7817de1b6af2028682ee3b`:

- `python -m unittest tests.test_process_manager tests.test_workspace_publication tests.test_filesystem_management tests.test_computer_use_workspace_tool_handlers`: **73 tests, OK** (2.018s).
- Targeted Ruff over `agent/process_manager.py`, `agent/filesystem.py`, `tests/test_process_manager.py`, and `tests/test_workspace_publication.py`: **All checks passed!**
- Targeted `python -m compileall -q` over the same four files: completed successfully with no output/errors.

This closes the previously pending focused validation for the CU-F ADR-080 mutation guard regression correction. It confirms the covered cancellation/admission, filesystem publication, and partial Action-batch regressions pass in the developer's local environment. Scope is limited to these four unittest modules and the listed lint/compile targets; it is not a full Backend suite, macOS app/XCTest, E2E, or production Workspace mutation acceptance. Production `execute_workspace_action` remains gated; no in-flight syscall interruption guarantee is added.

## 2026-12-03 — Worker pinned managed CPython readiness preflight

**Scope:** Worker probe readiness now requires the exact app-bundled managed CPython layout and provenance. The Worker derives the app Resources root from its fixed embedded XPC path, rejects symlinked/non-directory path components, requires the interpreter/shared library/license regular files, and reads provenance using a bounded no-follow descriptor. Probe readiness remains false unless the existing sandbox/inheritance/no-network checks and the managed CPython preflight pass.

**Source commits:** protocol `0eb47585511d12ae369bca809700f49bba19133d`; Worker integration `edbb010ed84e077388a1d18137fde2fc5ee57475`; bounded file-size correction `516c7f63859ac473c2ad844111527d5241f21249`; app bundle symlink-root check `c7d0539d6f12718e6c3a94407276247a80d07bb9`.

**Regression commits:** `a920ca4fb9645804b169a277de620a6f2740daf4`; fixture correction `0753b13c5882fd34e24d887394bd07a26daff8b2`.

**Validation performed:** Standalone Swift 6.2.1 Linux smoke harness compiled and exercised the source-equivalent provenance/path helper. Valid pinned metadata passed; asset digest drift and a symlinked interpreter were rejected. Result: PASS for this isolated helper behavior.

**Not run:** Full Worker/Runner target type-check, Runner XCTest, Xcode/macOS build, signed nested bundle inspection, live XPC capability probe, effective sandbox/network-denial validation, CPython launch/import, package installation, output transfer or filesystem-confinement tests. The Linux smoke harness does not validate Darwin Security.framework, App Sandbox or actual app-bundle signing.

**Result:** Source and regression committed; full validation pending. Worker remains probe-only, `execution_enabled=false`; Installer and Registry gates remain closed. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — CU-F per-syscall mutation guard regression correction (POST-FIX VALIDATION PENDING)

**Pre-fix developer-run evidence:** the four focused unittest modules completed 73 tests with 3 failures and 2 errors. Two errors showed `_assert_request_mutation_allowed_locked()` was called without its required `manager` argument; the two cancellation-race tests consequently never entered their callbacks. The partial Action-batch regression also observed no `partial/` directory because Action admission failed before the first Action's mutation. Ruff reported 7 findings: three B023 late-bound closure variables, two TRY004 exception-type findings and two BLE001 broad test catches. `compileall` passed.

**Correction committed to `main`:** pass `self` to the static guard helper; bind `component`/`descriptor` and `chunk` in filesystem callbacks; raise `TypeError` for an invalid mutation-context manager; catch the expected `RuntimeError` in the cancellation-race tests. Existing regression coverage remains responsible for proving cancellation-between-syscalls, one-syscall serialization, deadline expiry and durable UNKNOWN/no-replay behavior.

**Commits:** `8b000fc71ded0705d4b1afbd0f8098e387813442`, `939172fcaec56b3ce589ad122c1ceab8e3f8349b`, `c962d69cce750a22a1104b70948b1259b12a7cfc`, `3e1b09d68af38a49e6f38d80733a838f9316da98`, `3593630145df2a94df8af78733fce4d72964a7a2`.

**Post-fix validation:** NOT RUN by the repository agent; developer must rerun the same focused unittest selection, Ruff targets and compileall locally. No PASS is claimed. The production Workspace mutation gate remains closed; this correction does not hard-interrupt an in-flight syscall.

---
## 2026-12-03 — CU-F per-syscall cancellation/deadline fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

**Implementation:** `ProcessManager.run_with_request_mutation_guard` now performs admission and installs a trusted context without holding the global cancellation lock across the full Action callback. `run_current_mutation_step` checks the Request cancellation tombstone/deadline and invokes one syscall while holding the cancellation lock. `FileSystemManager` routes all approved mutation and durability syscall sites through this primitive. Private staging-file cleanup remains best-effort after cancellation/deadline failure.

**Regression source:** ProcessManager tests cover cancellation being latched between syscalls, cancellation serialization with one admitted syscall, and deadline expiry after callback admission. The deadline regression was tightened to prove expiry occurs after callback admission (follow-up test commit `8a44b2f430442d0fb9ab67d93dbb0e3042587c47`). Workspace publication tests cover expiry between write chunks and deletion rejection. Source/test commits are recorded in ADR-080 and the current phase document.

**Validation:** local unittest, Ruff and compileall have NOT been run for this increment. No PASS is claimed. This does not hard-interrupt an admitted syscall or authorize production Workspace mutation.

---

## 2026-12-03 — Worker nested wheel descriptor exact-key validation

**Scope:** Reject additional or missing fields in each v1 Worker wheel descriptor before Codable decoding; reject non-object wheel entries.

**Source:** `desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift`, commit `ca92226fd5d89cd0250df4390faf8370715f55ec`.

**Regression source:** `desktop/macos/RunnerTests/RunnerTests.swift`, commit `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`.

**Validation performed:** Standalone Swift 6.2.1 Linux smoke harness exercised a valid descriptor, an extra nested field, a missing required field, and a non-object entry; result PASS.

**Not run:** Full Worker protocol module type-check, Runner XCTest, Xcode/macOS build, signed XPC stage transaction, confinement/network-denial, cancellation/timeout, output transfer, or package execution. The smoke harness validates the new JSON-shape guard only; it is not a substitute for XCTest or target-host validation.

**Result:** Source and regression committed; full validation pending. Worker remains probe-only, `execution_enabled=false`, and Registry publication remains gated. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — XPC wheel-transfer deadline and basename hardening (PARTIAL SMOKE CHECK ONLY)

**Source:** `backend/agent/inference/diffusers_offline_xpc_stage.py`  
**Regression source:** `backend/agent/inference/diffusers_offline_xpc_stage_tests.py`  
**Commits:** source `162d05f69582e4d5779c03c9df2bdf0dcf2813ca`; tests `73d473e0dda277e6e8fb0069269948d61d1a2e32`.

**Executed:** standalone Python `re.fullmatch` smoke check for a valid macOS wheel basename and rejection of a path-containing name and a non-wheel suffix — PASS.

**NOT RUN:** `compileall`, focused `unittest`, Ruff, full Backend suite, macOS Xcode/XCTest, signed XPC integration, App Group transfer and confinement tests.

**Result:** NOT VALIDATED. The smoke check is not acceptance evidence for the module or regression suite. The adapter remains unconnected to the managed Installer transaction; Worker execution, output transfer and Registry publication remain disabled.

---

## 2026-12-03 — CU-F Workspace publication/filesystem focused validation PASS (USER-RUN)

**Developer-reported commands from `backend/`:**

```bash
python -m unittest tests.test_workspace_publication tests.test_filesystem_management
ruff check agent/filesystem.py tests/test_workspace_publication.py tests/test_filesystem_management.py
python -m compileall -q agent/filesystem.py tests/test_workspace_publication.py
```

**Observed results:** 32 unittest tests passed; Ruff reported `All checks passed!`; compileall completed without errors. This validates the Workspace directory deletion deadline checkpoint and the corrected macOS fail-closed atomic-rename regression expectations, including the manually consolidated Ruff contexts. This is developer-reported local evidence, not a repository-agent execution.

**Scope:** only the two named unittest modules, three Ruff targets and two compileall targets. Full Backend suite, Desktop suite, E2E and packaged-runtime acceptance remain outstanding. No formatter or dependency upgrade was run. CU-F remains in progress; production Workspace mutation remains gated because pre-syscall checks do not hard-interrupt in-flight syscalls.

---

## 2026-12-03 — CU-F macOS atomic rename regression and Ruff cleanup (FIX COMMITTED; REVALIDATION PENDING)

**Developer-reported validation outcome:** `tests.test_workspace_publication` + `tests.test_filesystem_management` ran 32 tests with one error. On macOS, the legacy test `test_move_fallback_rejects_existing_destination_without_overwriting` mocked away `renameatx_np` but still expected a portable fallback to detect the existing destination as `FileExistsError`. The implementation intentionally has no non-atomic fallback: if the native no-replace primitive is unavailable it fails closed with `ENOTSUP`. The test now asserts that explicit fail-closed result and verifies both source and destination contents remain unchanged.

The reported Ruff run found ten `SIM117` findings in the two focused test files. Those nested context managers were manually consolidated (no formatter or autofix was run). Commits: `032fafb3e138cb16a0c8efe70de026f6abe66ae0` and `0a563f888c691e9a7e766fe1a60af7b895bd5e64`. Re-run of focused unittest, Ruff and compile validation is pending; no passing status is claimed yet.

---

## 2026-12-03 — Diffusers offline XPC transfer cancellation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

**Scope:** cancellation checks during source-wheel hashing/copying and helper execution; helper process-group termination; remote owned-stage discard attempt; and local transfer-stage cleanup.

**Regression source:** `backend/agent/inference/diffusers_offline_xpc_stage_tests.py::test_cancellation_during_wheel_copy_cleans_partial_source_stage` and `test_cancellation_terminates_helper_and_cleans_both_stages`.

**Commits:** source `fab6124a9f40132147ffb01440e23ff10659a666`, `a21a8fce4dff1bb32911a6105d25c236eff0f0f4`, `df918ef52b96ddd9a14b9b99effe47f91ea93cf7`; tests `a5c9fd9da184dc9a725fa1c9c3552a5bbb07e425`, `a20d7da05f4be4b40c1e868a34b452f72c29b892`, `bb5ce97e4cc0fddb880359fba7ef736593b2133b`, `6699af8716a27842eae0361d38f11b9451a249bf`.

**Commands:** local `compileall`, focused unittest and Ruff were NOT RUN. This environment has no local repository checkout and outbound DNS is unavailable; GitHub source inspection/commit confirmation is not local validation evidence.

**Result:** NOT VALIDATED. Do not infer PASS. The adapter is not yet wired into the managed installer transaction. macOS XPC execution, output transfer, confinement and package execution remain unvalidated; `execution_enabled=false` and Registry publication gates remain closed.

---

## 2026-12-03 — CU-F Workspace directory deletion deadline checkpoint (SOURCE + REGRESSION COMMITTED; VALIDATION PENDING)

**Gap closed in source:** `FileSystemManager.delete_directory` is used by the Workspace API and previously called `os.rmdir` without consulting the active Request mutation guard. It now calls `ProcessManager.assert_current_mutation_allowed()` immediately before the directory-removal syscall, matching the deadline/cancellation checkpoint used by other filesystem mutation paths. Outside an active guarded Request, the checkpoint remains a no-op.

**Regression:** added `test_delete_directory_rejects_expired_mutation_before_rmdir`, which injects an expired-deadline exception and verifies the directory remains present and the checkpoint is called exactly once.

**Commits:** source `350ac00b0ce8d9a05e4856e8fc8fe103a4b69ac9`; regression `84777be3a2ab754a789beb5fe63c9224ce45fa16`.

**Validation:** NOT RUN by the repository agent. Developer-local focused unittest, Ruff and compile validation are pending. This closes only the missing pre-`rmdir` checkpoint; it does not interrupt an OS syscall already entered. Production Workspace mutation remains gated.

---

## 2026-12-03 — CU-F Desktop approval UI post-fix focused validation PASS (USER-RUN)

**Developer-reported commands from `desktop/`:**

```bash
flutter analyze lib/widgets/conversation_timeline.dart test/workspace_operation_service_test.dart test/widgets/workspace_operation_approval_test.dart
flutter test test/workspace_operation_service_test.dart test/widgets/workspace_operation_approval_test.dart
```

**Observed results:** targeted Flutter analyzer reported `No issues found!`; the two focused test files passed **12/12**. This revalidates the analyzer cleanup committed in `974016cb5f9c678a4128364acede36c601bb958d`. The output also notes 22 packages have newer versions outside current dependency constraints; no dependency upgrades were performed or requested.

**Scope:** focused analyzer and Workspace Operation service/approval widget tests only. Full Desktop suite, macOS runtime integration and end-to-end ADR-080 acceptance remain open. No formatter was run. CU-F remains in progress; production Workspace mutation execution remains gated.

---

## 2026-12-03 — CU-F Desktop Workspace approval focused tests PASS; analyzer cleanup committed

**Developer-reported commands from `desktop/`:**

```bash
flutter test test/workspace_operation_service_test.dart test/widgets/workspace_operation_approval_test.dart
flutter analyze lib/widgets/conversation_timeline.dart test/workspace_operation_service_test.dart test/widgets/workspace_operation_approval_test.dart
```

**Observed results:** the two focused Flutter test files passed (**12/12**). The targeted analyzer completed and reported four `info` findings in `conversation_timeline.dart`: one redundant `dart:typed_data` import and three string-concatenation style suggestions. No analyzer errors or warnings were reported in the supplied output.

**Source follow-up:** removed the redundant import and converted the three flagged string constructions to interpolation in commit `974016cb5f9c678a4128364acede36c601bb958d`. Post-fix analyzer and focused tests have not yet been rerun. No Dart formatter was run, per developer instruction. This is scoped Desktop unit/widget validation only; full Desktop, macOS runtime and end-to-end ADR-080 acceptance remain open. CU-F remains in progress; Workspace production mutation execution remains gated.

---

## 2026-12-03 — Embedded Worker strict signature and live XPC capability verification PASS (USER-RUN)

**Environment:** Developer's macOS machine; evidence supplied from the local terminal. This is user-run evidence, not validation executed by the repository agent.

**Commands / scope:**
- `git pull origin main`
- `flutter clean`
- `flutter build macos --debug` — succeeded and produced `build/macos/Build/Products/Debug/desktop.app`.
- `codesign -dv --verbose=4` on the embedded Worker — reported Identifier `dev.miladshz.myagent.OfflineRuntimeWorker`, Team ID `J2NACNR7GZ`.
- `codesign --verify --strict --verbose=4` on the embedded Worker — PASS, exit 0.
- `codesign -dv --verbose=4` on `OfflineRuntimeService.xpc` — reported Identifier `dev.miladshz.myagent.OfflineRuntimeService`, Team ID `J2NACNR7GZ`.
- `codesign --verify --strict --verbose=4` on the XPC Service — PASS, exit 0.
- Runner-hosted `--offline-runtime-capabilities` — PASS, exit 0; JSON: `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_verified_execution_disabled","worker_ready":true}`.

**Result:** PASS for clean Debug app build, embedded Worker signing identifier, Worker strict signature integrity, XPC Service strict signature integrity, and live Runner-to-Service capability response with Worker verified.

**Limitations:** This does not validate XPC staging transactions, chunk transfer, digest/inventory verification of an actual stage, output transfer, confinement under attempted escapes, cancellation/timeout, or package execution. No XCTest result was supplied for this run. The reported `staging_available=true` is not a substitute for staging integration evidence.

**Status:** This closes the Worker signature/capability-discovery blocker only. Batch 3 remains PARTIAL/BLOCKED. `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — CU-F Workspace approval/runtime safeguards focused validation PASS (USER-RUN)

**Developer-reported commands, executed from `backend/`:**

```bash
ruff check agent/computer_use/provider_tool_definitions.py core/agent_container.py agent/computer_use/workspace_tool_handlers.py tests/test_computer_use_provider_tool_definitions.py tests/test_computer_use_workspace_tool_handlers.py
python -m unittest tests.test_computer_use_provider_tool_definitions tests.test_computer_use_workspace_tool_handlers tests.test_agent_container_computer_use_composition
```

**Observed result:** Ruff reported `All checks passed!`; the focused unittest selection completed **51 tests, OK** (0.341s).

**Scope:** this confirms the targeted provider tool definitions, Workspace tool handlers and Agent Container composition checks, including the conditional pytest-tool advertisement and frozen-runtime fail-closed behavior. It does not validate the full Backend suite, Desktop Flutter tests, packaged pytest runtime, end-to-end Workspace mutation, or production acceptance. The packaged Workspace pytest Tool remains intentionally unavailable unless a trusted Python runtime is supplied; the PyInstaller bootloader is not used as a Python interpreter. Production Workspace mutation execution remains gated pending the remaining ADR-080 acceptance criteria.

**Source baseline:** final targeted Ruff correction was committed as `16fabe0ccb28ac20589f9ad7637b8f2ad20bd416`; documentation baseline before this validation record: `794aa931e0ceea3f7e0555a07db2954c0939a14c`.

---

## 2026-12-03 — Worker code-sign identifier override direct-target validation (USER-RUN PASS; EMBEDDED VALIDATION PENDING)

**Command:** direct Debug build of `OfflineRuntimeWorker` with `OTHER_CODE_SIGN_FLAGS="--identifier dev.miladshz.myagent.OfflineRuntimeWorker"` and `-verbose`.

**Observed evidence:**
- `xcodebuild` exit status: 0; `** BUILD SUCCEEDED **`.
- Actual Xcode signer invocation included `--identifier dev.miladshz.myagent.OfflineRuntimeWorker`.
- `codesign -dv --verbose=4`: `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, `TeamIdentifier=J2NACNR7GZ`.
- `codesign --verify --strict --verbose=4`: `valid on disk`; `satisfies its Designated Requirement`.

**Conclusion:** the command-line override proves that `OTHER_CODE_SIGN_FLAGS` reaches `codesign` and produces the identifier expected by the existing verifier. The previous `CODE_SIGNING_IDENTIFIER` setting alone did not appear in the actual signing command. The equivalent setting was committed for Worker Debug and Release in source commit `79b7b195d25f7b1e0f002d59d4579c225c3ac865`.

**Scope / remaining validation:** this PASS applies only to the direct Worker target build with the explicit CLI override. The persistent project setting has not yet been tested without an override through a clean Runner build; the embedded Worker signature and read-only capability probe remain pending. XCTest and stage/transfer/confinement/timeout validation were not run. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication gates remain closed.

## 2026-12-03 — Worker code-sign identifier override did not affect the embedded Mach-O signature (DIAGNOSTIC CONFIRMED; ROOT CAUSE STILL OPEN)

Developer ran `git pull origin main`, `flutter clean`, and `flutter build macos --debug`; the Debug app build succeeded. On the freshly rebuilt embedded Worker, `codesign -dv --verbose=4` still reports `Identifier=OfflineRuntimeWorker`, while `TeamIdentifier=J2NACNR7GZ`. `codesign --verify --strict --verbose=4` succeeds (`valid on disk`, `satisfies its Designated Requirement`, exit 0). The capability probe returns `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_signature_invalid","worker_ready":false}` with process exit 0.

This falsifies the prior assumption that setting `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"` in the Worker target is sufficient to control the CodeDirectory identifier for this embedded Mach-O tool. The Team identity and signature integrity are confirmed; the signed identifier remains mismatched, so the exact verifier correctly rejects the Worker. Do NOT weaken the verifier to accept the short executable name, alter Team-bound requirements, or relax sandbox entitlements.

Next diagnostic is to inspect the effective Worker target build settings (`CODE_SIGNING_IDENTIFIER`, `PRODUCT_BUNDLE_IDENTIFIER`, `OTHER_CODE_SIGN_FLAGS`, `TARGET_BUILD_DIR`, `FULL_PRODUCT_NAME`, `EXECUTABLE_NAME`) and the actual Xcode `codesign` invocation from a verbose Worker-target build. This will establish whether Xcode ignores/overrides the identifier setting or a later embedding/signing phase replaces the signature. No further source change is justified until that evidence is available.

Validation scope: Flutter Debug build PASS; embedded Worker strict signature integrity PASS; Team ID observed as expected; code-sign identifier check FAIL; read-only capability probe completes but reports `worker_signature_invalid`. XCTest and full XPC staging/transfer validation were not run in this report. Batch 3 remains PARTIAL/BLOCKED, `execution_enabled=false`, and Registry/package execution gates remain closed.

## 2026-12-03 — Pin the Worker code-sign identifier explicitly (SOURCE COMMITTED; LOCAL MACOS VALIDATION PENDING)

Developer-local inspection of the embedded Worker showed a valid strict signature and the expected Team ID and sandbox entitlements, but `codesign -dv` reported `Identifier=OfflineRuntimeWorker` while the Worker target's `PRODUCT_BUNDLE_IDENTIFIER` and the Service verifier require `dev.miladshz.myagent.OfflineRuntimeWorker`. The target is a Mach-O tool product (not an app bundle), and the signature reports `Info.plist=not bound`; the product bundle identifier alone therefore did not produce the required code-signing identifier in the signed executable.

The Worker Debug and Release configurations now explicitly set `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"`. This aligns the actual signed CodeDirectory identifier with the existing exact identifier and Team-bound verifier. No signing requirement, Team-ID check, App Sandbox entitlement, inheritance entitlement or network restriction was weakened. Existing protocol tests already reject any signing identifier other than the exact fully-qualified Worker identifier.

Developer evidence before this source correction: `codesign --verify --strict --verbose=4` returned `valid on disk` and `satisfies its Designated Requirement`; Worker Team ID was `J2NACNR7GZ`; effective entitlements were only `app-sandbox=true` and `inherit=true`. These results validate signature integrity and entitlements, not the expected identifier or live XPC capability handshake.

Next local gate: clean/rebuild the Debug app, confirm `codesign -dv --verbose=4` reports `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, rerun strict signature verification, then rerun the read-only Runner capability probe. Build, XCTest and live XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — Apply XPC peer signing policy per accepted connection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The macOS crash report identified the service's faulting frame as `-[NSXPCListener setConnectionCodeSigningRequirement:]` at `OfflineRuntimeService.swift`. The process faulted inside `xpc_connection_set_peer_code_signing_requirement` before accepting a request. Runner, Service and Worker signatures and expected Team IDs were all confirmed equal to `J2NACNR7GZ`.

The service now builds the same closed peer requirement for exactly the Runner and OfflineRuntimeClient bundle identifiers and the validated ten-character Team ID. It parses that requirement with Security.framework before listener startup, then applies it to each incoming `NSXPCConnection` in `shouldAcceptNewConnection`, before `resume()`. The crashing listener-wide setter is no longer called. This preserves reciprocal Team-bound peer authentication; it does not relax signing checks, App Sandbox, App Group, Worker entitlements or the invariant `execution_enabled=false`.

Added XCTest coverage for the exact two-client requirement, Security.framework parsing and invalid Team ID rejection. Local macOS build, XCTest and live XPC handshake are pending; no successful handshake is claimed.

## 2026-12-03 — XPC capability diagnostic still fails after Worker path correction; add safe error category (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Developer evidence:** after pulling the Worker path correction, launching the Runner with `--offline-runtime-capabilities` still printed `xpc_capability_probe_failed` and exited 68. This proves the earlier path mismatch correction did not yet establish a successful end-to-end capability handshake. The log does show Flutter/Impeller bootstrap output; it is not sufficient by itself to identify the XPC failure. No successful capability JSON was returned.

**Diagnostic limitation:** AppDelegate previously mapped every thrown error to the same fixed string, concealing whether the failure was a timeout, invalidation, response validation, signing identity, or remote proxy error.

**Source correction:** added a stable allowlisted error-code mapper, distinguished NSXPC remote-object proxy failures, and changed only the diagnostic stderr suffix to `xpc_capability_probe_failed:<code>`. No raw NSError description, path or arbitrary text is emitted. Added XCTest coverage for all typed cases and the unknown-error fallback.

**Commits:** `d08995991aa20eaa979a1d39d4cbaf05cf96f9ed`, `fb54a267fc350400cbef98b8cd559f327b23ce17`, `6cab46dc69e2bf6b78e6ea08d4b683aaeb0c4678`.

**Validation:** source/test only; no local build or XCTest against these commits is claimed. Next: pull main, run the existing macOS XCTest/build, then rerun the Runner capability diagnostic and report its specific suffix. Batch 3 remains PARTIAL/BLOCKED; no stage/transfer/package execution or Registry publication is enabled.

---

## 2026-12-03 — XPC Worker bundle path mismatch identified and corrected (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Developer evidence:** the signed Debug app contains `OfflineRuntimeService.xpc`; its `CFBundleExecutable` is `OfflineRuntimeService`. The Worker exists at `Contents/MacOS/OfflineRuntimeWorker`, while `Contents/Executables/OfflineRuntimeWorker` is absent. Unified logs show the `OfflineRuntimeService` process entering App Sandbox. Runner and Service Info.plist expected Team IDs and actual code-signing Team IDs all match `J2NACNR7GZ`.

**Source correction:** defined the fixed Worker bundle path components once in `OfflineRuntimeWorkerProtocol`; static signature verification and the runtime probe now resolve the Worker from `Contents/MacOS`, matching the Xcode embed destination. Existing path type/executable checks, strict Team-bound signature validation and entitlement allowlist remain intact. Added `testOfflineRuntimeWorkerBundlePathMatchesXcodeEmbedLocation`.

**Commits:** `861be1f0e11ad79a4f6f27682fe4b2abb6fcdc40` (shared path), `e94c08442a4d769ddb74cc49a3960ff439e4104a` (Service verifier), `be07ebc67d6ea1d54cce2ce6d6fc9ffecb54cb1e` (XCTest source).

**Validation status:** source and test are committed, but no build or XCTest has been run against these commits. The earlier `xpc_capability_probe_failed`/exit 68 has not yet been shown to be resolved; the Worker path mismatch is a confirmed verifier defect, not proof that it was the only handshake failure. Next: pull main, run the focused/full existing Xcode test once, then rerun the read-only Runner capability probe and capture its bounded JSON or fixed error. Execution remains disabled; no stage transfer, package execution or Registry publication is authorized.

---

## 2026-12-03 — Runner diagnostic no longer initializes Flutter (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Observed developer output:** launching the Runner with `--offline-runtime-capabilities` entered Flutter startup and reported `local_client_auth_unavailable` because Debug `MYAGENT_LOCAL_CLIENT_TOKEN` was not configured. The prior AppDelegate called `super.applicationDidFinishLaunching` before checking the diagnostic argument, so the normal Flutter/backend path ran before the probe.

**Source correction:** exact diagnostic invocations now branch before the Flutter superclass call. Normal launches still call the superclass; diagnostic launches remain in the sandboxed Runner and perform only the bounded XPC capability request. Commit: `cf250ee18aa99d771d9aa1848bdf3f5589d8a12f`.

**Validation:** no build or XCTest has been run against this correction. The next local validation is one pull followed by the existing Debug `xcodebuild test` command, then the Runner capability diagnostic. No PASS or live XPC handshake is claimed. Debug token configuration remains required for ordinary Debug Desktop/backend startup. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`.

---

## 2026-12-03 — CU-F recovery continues after an individual persistence failure (REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Test:** `test_recovery_continues_after_one_candidate_persistence_failure` simulates an ordinary persistence failure for one expired execution candidate while another candidate is recoverable. It asserts the failed candidate remains `executing` for a later recovery attempt, the independent candidate becomes `outcome_unknown`, and a subsequent sweep fences the remaining candidate without replay.

**Test commit:** `f855db68197d76bb5589f198b68c5f270055f41c` (test source); import-order-only follow-up: `68be557931facd7168879f454e994c6145dfe780`.

**Validation:** NOT RUN for this new regression. The earlier developer-reported `ruff format --check` success applies to the two locally formatted Store files, but this newly committed test has not been formatted or checked locally. Required from `backend/`: `python -m unittest tests.test_computer_use_workspace_operation_store`; `ruff check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py`; `ruff format --check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py`; `python -m compileall -q agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py`. No PASS is claimed. Production Workspace mutation/test gates remain closed.

---

## 2026-12-03 — CU-F per-record Workspace Operation recovery isolation (SOURCE COMMITTED; VALIDATION PENDING)

**Source:** `596ef9c45c449e28248ae8b8032fc885a7dc622b`  
**Regression:** `a30cf5216fd6ca606db5b50d5dd154a1d572731d`  
**Scope:** `WorkspaceOperationStore.recover_interrupted_executions` and `test_recovery_isolates_corrupt_record_and_recovers_other_expired_claims`.

**Change:** Recovery now isolates ordinary failures to each candidate record. Corrupt/unreadable records remain untouched; independent expired leases can still be fenced as `outcome_unknown`. Metadata-only warning logs include a canonical Operation ID only when the filename validates and the exception type. Process-control `BaseException` values are not caught.

**Local validation:** NOT RUN by the agent. Required from `backend/`:
```bash
python -m unittest tests.test_computer_use_workspace_operation_store
ruff check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py
python -m compileall -q agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py
```
Formatter validation is also pending. No PASS is claimed. Production Workspace mutation/test gates are unchanged.

---

## 2026-12-03 — CU-F Workspace Operation Store schema hardening — LOCAL VALIDATION PASS

Developer-reported local validation on the updated `main` source: `python -m unittest tests.test_computer_use_workspace_operation_store` completed **27 tests, OK**; targeted `ruff check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py` returned **All checks passed**. This validates the five new schema/identity regressions together with the existing Store suite. Source commits: `1ed72bd942f233ad3aa1092472c1840df944acfa`, `f4b70fe64f06420dad62162fb8525ef1f373d81b`; test commits: `0a1246627d44d938e07558625cf469f4272c07fc`, `8aa1cd8e36a5c5c3a880c0472fca9504d071da1c`. Ruff formatting/format checks were not included in the reported commands and remain unverified. Production mutation gate remains closed.

---

## 2026-12-02 — CU-F persisted Operation identifier type regression (NOT RUN)

Follow-up source commit `f4b70fe64f06420dad62162fb8525ef1f373d81b` adds exact string-type checks for persisted `operation_id`, `approval_id` and the expected record key before regular-expression matching. Regression commit `8aa1cd8e36a5c5c3a880c0472fca9504d071da1c` adds a malformed numeric approval-ID case. This extends the schema-hardening batch to five focused regressions. Local unittest/Ruff/format remain NOT RUN.

---

## 2026-12-02 — CU-F Workspace Operation schema integrity regression (NOT RUN)

Source commit `1ed72bd942f233ad3aa1092472c1840df944acfa` now requires exact integer schema versions for both the persisted record and immutable envelope. `verify_digest` rejects non-dictionary envelopes and non-string digests without allowing malformed envelope shapes to escape as attribute errors. Regression commit `0a1246627d44d938e07558625cf469f4272c07fc` adds four cases: non-object digest input, boolean outer schema version, boolean envelope schema version with a recomputed matching digest, and non-object persisted envelope. Local unittest, Ruff and formatting have NOT been run by the agent. Production `execute_workspace_action` remains disabled; no production gate is changed.

---

## 2026-12-02 — Read-only XPC capability diagnostic source (LOCAL VALIDATION PENDING)
- Added fixed signed-helper command `--capabilities`, which calls only the bounded existing XPC `getCapabilities()` API and emits exact bounded JSON fields. It performs no stage or wheel operation and no package/Registry mutation.
- Added XCTest for the output field set, 4 KiB ceiling and `execution_enabled=false` diagnostic invariant.
- Source commits: `894fc2586143124cc8816408863d7d580f93e4f5`, `fcc06209ebbbd13dbab5af41db2881f79082b3af`, `7e0d034a1046107afa11eada472d97713323135c`.
- **Not run:** macOS Debug build, Runner XCTest and live XPC handshake for this source increment. No PASS is claimed.
- Next local validation: build/test once, then run `$APP/Contents/MacOS/OfflineRuntimeClient --capabilities` on the signed bundle. Capture JSON or fixed error code. Do not invoke transfer/discard or package execution as part of this handshake check.

---

## 2026-12-02 — Worker signing injection correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)
- **Developer evidence:** App, XPC service and Worker passed `codesign --verify` and strict nested verification. The Worker effective entitlements included `app-sandbox=true`, `inherit=true`, and `get-task-allow=true`.
- **Source diagnosis:** `OfflineRuntimeWorker.entitlements` contains only App Sandbox and inheritance. `xcodebuild -showBuildSettings` reported `CODE_SIGN_INJECT_BASE_ENTITLEMENTS=YES` for Worker Debug. The existing `validatesSigningMetadata` policy permits `get-task-allow` only when absent or false, so the signed Worker metadata is rejected.
- **Correction:** Set `CODE_SIGN_INJECT_BASE_ENTITLEMENTS=NO` for Worker Debug and Release only. Source commit: `45e67c8f958cf707a45e2a50df9929c36c9bfde4`.
- **Not yet validated:** Pull latest main, rebuild, inspect Worker build setting and effective signed entitlements, rerun strict signature checks on the pristine bundle, then perform the read-only capability handshake if metadata passes. No post-change PASS is claimed. `execution_enabled=false`; package execution and Registry publication remain gated.

---

## 2026-12-02 — XPC embed destination path correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- **Source commit:** `0926ee8fe559566278edcd6a6cd3f0a97d18daa0`.
- **Repository inspection:** Runner's `Embed XPC Services` PBXCopyFilesBuildPhase had `dstSubfolderSpec = 16` but `dstPath = ""`. The phase now explicitly sets `$(CONTENTS_FOLDER_PATH)/XPCServices`. The existing XPC target dependency, `CodeSignOnCopy` / `RemoveHeadersOnCopy`, and `wrapper.xpc-service` product reference are retained.
- **Developer-reported evidence:** Debug build succeeded after the prior file-type change, but `desktop.app/Contents/XPCServices/OfflineRuntimeService.xpc` and its Worker were still absent. The supplied grep of `/tmp/myagent-runner-build.log` for XPC copy-phase actions returned no matches.
- **Validation:** No local Xcode build or final-bundle verification has been run against this new correction. No PASS is claimed.
- **Next:** Pull `main`; run one Debug workspace build; verify the XPC service and Worker paths; inspect nested signatures/effective entitlements on the pristine bundle; perform the read-only XPC capability handshake.
- **Gate:** Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

---

## 2026-12-02 — CU-F bounded Workspace writes and atomic rename (SOURCE COMMITTED; VALIDATION PENDING)

- Source commit: e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed.
- Regression commits: 9dc22b49e80882aca0b69058600ad84aedc6f7a5, 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa.
- Changed: Workspace text publication rejects UTF-8 payloads above 1 MiB before filesystem mutation, writes through individual os.write calls capped at 65,536 bytes, and checks the active mutation deadline before each write and before file/directory fsync. Move uses Linux renameat2(RENAME_NOREPLACE) or macOS renameatx_np(RENAME_EXCL); the racy check-then-rename fallback is removed.
- Regression coverage added: payload rejection before parent-directory creation; bounded write syscall sizes and deadline-expiry cleanup between chunks; Linux/macOS native exclusive flags; unsupported platform/native symbol/filesystem-capability fail-closed behavior; native destination-conflict handling.
- Local validation: NOT RUN by the agent. No unittest, Ruff, compileall or native macOS/Linux runtime PASS is claimed. Developer-local execution is required.
- Known limitation: deadline checkpoints cannot interrupt a syscall already entered, including fsync; unsupported native/filesystem rename semantics fail closed. Production Workspace mutation remains disabled.
- Suggested local commands:
  python -m unittest tests.test_workspace_publication tests.test_computer_use_workspace_tool_handlers tests.test_process_manager tests.test_computer_use_workspace_operation_store tests.test_computer_use_provider_tool_definitions
  ruff check agent/filesystem.py tests/test_workspace_publication.py agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py tests/test_computer_use_workspace_tool_handlers.py

---

## 2026-12-02 — XPC service product reference correction (NOT YET VALIDATED)

- **Source commit:** `0f2bde872f3e1c1f5329cb85fbfc1c488e7cc4a7`.
- **Change:** Runner's `OfflineRuntimeService.xpc` product PBXFileReference now uses `explicitFileType = wrapper.xpc-service`, matching the native `com.apple.product-type.xpc-service` target and the developer-observed Xcode-normalized project. The existing target dependency and `Embed XPC Services` phase were not otherwise changed.
- **Evidence motivating change:** the developer's local Xcode project showed `wrapper.xpc-service`; `main` previously declared `wrapper.xpc`. The service target and Runner copy phase were present, but the service bundle was absent from the built app.
- **Local validation:** NOT RUN by the agent. A macOS Debug rebuild and final-bundle path check are required. Follow with strict nested signature verification on the pristine bundle, effective entitlement inspection and read-only XPC handshake.
- **Status:** SOURCE COMMITTED; LOCAL VALIDATION PENDING. This does not claim that embedding or XPC integration now passes. Batch 3 remains PARTIAL/BLOCKED; execution and Registry activation remain disabled.

## 2026-12-02 — CU-F Partial Effect / durable UNKNOWN regression VALIDATED (USER-RUN)

**Revision:** `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a` (pulled from `origin/main`).

**Unittest:** the six focused modules covering Workspace handlers, ProcessManager, Workspace Operation Store, Provider Tool definitions and both lifespan modules completed **72 tests, OK**. This includes `WorkspaceActionExecutionCancellationTests.test_partial_action_batch_is_durably_unknown_and_never_replayed`.

**Ruff:** targeted check over `agent/computer_use/workspace_operation_store.py`, `tests/test_computer_use_workspace_operation_store.py`, `tests/test_computer_use_provider_tool_definitions.py`, and `tests/test_computer_use_workspace_tool_handlers.py` returned **All checks passed!**

The Runtime Extension state-store and Managed Runtime release-composition messages were emitted as logs; unittest ended with zero failures/errors. This is developer-supplied local evidence for the named modules/files only; it is not full-backend lint, Desktop/Flutter, E2E, syscall interruption, or production acceptance. Production `execute_workspace_action` remains disabled.

## 2026-12-02 — CU-F partial Action-batch UNKNOWN regression added (NOT RUN)

**Source commit:** `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`.

**Regression:** `tests/test_computer_use_workspace_tool_handlers.py::WorkspaceActionExecutionCancellationTests.test_partial_action_batch_is_durably_unknown_and_never_replayed`.

**Coverage intent:** an approved two-Action batch completes its first directory-creation effect, then encounters a failure on the second Action. The test checks that the partial directory remains, the second file is not published, reopening the durable Workspace Operation store yields `outcome_unknown`, and retrying the same Tool call is rejected without redispatch.

**Validation status:** NOT RUN locally. The previous user-reported six-module unittest PASS (71 tests) and three-file targeted Ruff PASS predate this test addition and do not validate it. Required local recheck from `backend/`: rerun the established six-module unittest command and run targeted Ruff over `agent/computer_use/workspace_operation_store.py`, `tests/test_computer_use_workspace_operation_store.py`, `tests/test_computer_use_provider_tool_definitions.py`, and `tests/test_computer_use_workspace_tool_handlers.py`. No PASS is claimed for this regression. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F six-module unittest and targeted Ruff PASS on latest main (USER-RUN)

**Revision:** developer pulled `origin/main` through formatting-only commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f` and the documentation follow-up commits, then ran validation locally from `backend/`.

**Unittest command:**

```bash
python -m unittest \
  tests.test_computer_use_workspace_tool_handlers \
  tests.test_process_manager \
  tests.test_computer_use_workspace_operation_store \
  tests.test_computer_use_provider_tool_definitions \
  tests.test_main_lifespan_recovery \
  tests.test_main_lifespan
```

**Observed result:** `Ran 71 tests in 1.770s` / `OK`. Runtime Extension state-store and Managed Runtime release-composition messages appeared in output, but unittest reported no failures or errors.

**Targeted Ruff command:**

```bash
ruff check \
  agent/computer_use/workspace_operation_store.py \
  tests/test_computer_use_workspace_operation_store.py \
  tests/test_computer_use_provider_tool_definitions.py
```

**Observed result:** `All checks passed!` — zero findings across the three named files.

**Status/evidence boundary:** this closes the post-formatting six-module regression and targeted Ruff recheck. It is developer-reported local evidence. It does not establish full-backend Ruff, compileall, Desktop/Flutter, E2E, filesystem syscall interruption, or production Workspace mutation acceptance. Production `execute_workspace_action` remains gated. Next: partial-effect and persisted UNKNOWN/no-replay regression audit, syscall boundedness/platform semantics review, and Desktop approval-surface local validation.

## 2026-12-02 — CU-F six-module unittest PASS; final Ruff import-spacing correction (REVALIDATION PENDING)

**Developer-local unittest command:** the six-module selection covering Workspace handlers, ProcessManager, Workspace Operation Store, Provider Tool definitions and both startup-lifespan modules.

**Observed result:** 71 tests, `OK`. Runtime Extension state-store and Managed Runtime release-composition messages appeared in output, but unittest reported no failures or errors.

**Targeted Ruff command:** `ruff check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py tests/test_computer_use_provider_tool_definitions.py`.

**Observed result:** one remaining `I001` import-formatting finding in `tests/test_computer_use_workspace_operation_store.py`. Inspection found an extra blank line between the import block and the first module-level function. Removed that whitespace in commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`; no behavior or test logic changed.

**Evidence boundary:** the 71-test PASS was run before this formatting-only commit. Ruff has not yet been rerun after the correction, and the unittest suite has not been rerun on the latest commit. Therefore post-fix validation remains pending; no post-fix Ruff PASS is claimed. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression PASS; targeted Ruff cleanup committed (REVALIDATION PENDING)

Developer-local six-module unittest run after the two contract corrections: **71 tests, OK**. This supersedes the earlier 69/71 failure evidence for the corrected tree. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

The subsequent targeted Ruff command over the Workspace Operation Store source and its two related test modules reported 24 findings: import ordering, typing.Mapping modernization, datetime.UTC modernization, one nested context-manager simplification and one unused local assignment. Corrected these directly on main without unsafe autofixes:
- b05ed098837ed2f3bdd9a87881e6e60cabdc4124 — Store import grouping, collections.abc.Mapping, and consistent datetime.UTC use.
- 991a993e4abcb19e671d765fe1e641ffb7542b20 — test import/UTC cleanup, combined context managers, and unused assignment removal.
- 1d8e7c6aa5ba5f5ebe72d365f5f0d4256563873a — Provider Tool test import formatting.
- 3d176cca834768f2079ac4d976f47af3a0aba607 — corrected test-block indentation after combining context managers.

The 71/71 result is developer-reported local evidence on the tree before these Ruff-only cleanups. Ruff and tests have NOT been rerun after the latest commits; no post-cleanup PASS is claimed. Next step: pull main, rerun the six-module unittest command and the three-file Ruff command. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded local regression run FAIL; two focused corrections committed (REVALIDATION PENDING)

**User-run command:** six unittest modules covering Workspace handlers, ProcessManager, Workspace Operation store, Provider Tool definitions and both startup-lifespan modules.

**Observed result:** 71 tests ran; 2 failures (69 passed). Runtime Extension / managed runtime composition messages were emitted as warnings/log output, not reported as additional unittest failures.

1. `test_test_operation_rejects_non_test_paths_and_unbounded_deadlines`: `tests/not_a_test.py` was accepted by `WorkspaceOperationStore.build_test_envelope` because the store accepted both `test_*.py` and `*_test.py`, while the trusted handler accepts only canonical `test_*.py`. Corrected the Store to require the same canonical `test_*.py` filename contract. Source commit: `7253767754927c4dd145f23c165d4a8eb6ff4664`.
2. `test_workspace_execution_tool_requires_only_approved_operation_identity`: its expected Registry names omitted the already-registered fixed-profile `run_workspace_tests` Tool. Updated the expected closed Registry name tuple to include it. Test-only commit: `9459e363c9c796a08bffb03e3d05b8f05a33a22e`.

The supplied 69/71 result is FAIL on the pre-fix tree. The two corrections are committed to `main`; no post-fix tests or lint have been run yet. Re-run the same six-module unittest command after pulling `main`; retain the production Workspace Action execution gate closed until required acceptance evidence is complete.

## 2026-12-02 — CU-F targeted Ruff validation PASS (USER-RUN)

**Command:** `ruff check agent/actions/executor.py agent/actions/models.py agent/computer_use/workspace_tool_handlers.py agent/filesystem.py agent/process_manager.py tests/test_computer_use_workspace_tool_handlers.py tests/test_process_manager.py` (run from `backend/` after `git pull origin main`).

**Result:** `All checks passed!` — all seven targeted CU-F files passed Ruff on the pulled `main` revision `ffea0a2779494604b3db2a1bece28281c5733bdf`. This closes the targeted Ruff recheck only; it is not a full-backend lint claim.

**Related behavioral evidence:** the developer previously reported 16/16 Workspace handler tests and 21/21 ProcessManager tests (37/37 total) on the UTC-corrected revision before the final import-order-only edits. Those unittest suites were not rerun in the latest command, so the 37/37 evidence remains scoped to that earlier revision.

**Status:** targeted Ruff PASS (user-run); focused unittest PASS remains previously user-reported; no broader backend, Desktop Flutter, E2E or production Workspace mutation acceptance is claimed. Production mutation dispatch remains gated pending the remaining CU-F acceptance work.

## 2026-12-02 — CU-F targeted test evidence and Ruff remediation (SOURCE COMMITTED; RUFF REVALIDATION PENDING)

The developer supplied local backend validation output from the current CU-F workspace. The focused unittest suite `test_computer_use_workspace_tool_handlers.py` passed all 16 tests, and `test_process_manager.py` passed all 21 tests (37 tests total). The same run reported 29 Ruff findings across the seven targeted files. The findings were reviewed and remediated in source: import ordering and safe modernization, explicit type errors for invalid input types, and simplification of equivalent nested conditions. Broad exception handling that deliberately preserves fail-closed validation, partial-effect handling and durable UNKNOWN recovery remains explicit and documented with targeted Ruff suppressions; UTC-Z parsing retains compatibility rather than applying Ruff's unsafe FURB162 suggestion. No unsafe autofix was applied.

The remediation was committed directly to `main` in these focused commits:
- `f5a29f6776af7abbd2c1e0e4cb416e8fa106f81a` — ActionExecutor exception-boundary annotations and import spacing.
- `643e0331c86d6cf2f483baf7b1b92778454cf368` — ActionMutationContext typing/import cleanup.
- `b2b0ef9d82aa7f873ba9574e786998dc391c1945` — Workspace handler safe lint remediation and documented exception/recovery boundaries.
- `1fdf71d37bfe76327ce829705526c0550bb06fef` — filesystem validation and import/API cleanup.
- `4e2d6b916da0acd046cfc5665176733c250a2100` — ProcessManager UTC alias cleanup.
- `f2d6eb52e77fbf20490f7612dcd302c0c310469c` — Workspace test import and UTC cleanup.
- `00c41087a84a2ed617da508f0cf69a4495afdcd1` — final Workspace handler import ordering.

The 37 passing unittest results are developer-reported local evidence and predate the Ruff-only source cleanup. Ruff has not yet been rerun against the remediation, and the unittest suites have not yet been rerun after these latest edits. Therefore no post-remediation validation PASS is claimed. Next local acceptance step: rerun the two focused unittest commands and the same targeted Ruff command; retain the production Workspace Action gate closed until all required validation and ADR-080 acceptance criteria are satisfied.

## 2026-12-02 — Local macOS Debug build and managed CPython smoke test (USER-REPORTED PASS; XPC integration pending)

The developer reported `xcodebuild` completed with `** BUILD SUCCEEDED **` for the Debug Runner workspace on Apple Silicon. In the resulting `desktop.app`, both the managed CPython 3.14.10 executable and `managed-cpython/PROVENANCE.json` existed. Direct invocation of the bundled interpreter with isolated mode and imports of `sys`, `encodings` and `pathlib` succeeded, printing CPython 3.14.10 and the expected in-bundle executable path. This confirms local Debug build, runtime presence/provenance-file presence, and a basic interpreter/stdlib smoke test. The supplied output does not show provenance JSON content/schema validation, nested code-signature/entitlement inspection, live XPC handshake/staging/transfer, Worker process confinement, output transfer, cancellation/timeout behavior or package execution. Those remain pending; `execution_enabled=false` and Registry publication gates remain closed. This is developer-reported evidence, not an independently executed validation by the agent.

## 2026-12-02 — CPython install-only archive directory-entry compatibility fix (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer's Xcode build completed PyInstaller packaging and produced the pinned CPython 3.14.10 ARM64 archive. Direct inspection with `tar -tzf` showed the interpreter, shared library and standard-library payload files (including `LICENSE.txt` and `__future__.py`), but no explicit `python/lib/python3.14/` directory member. The packaging validator incorrectly required that directory metadata entry. It now validates the required regular-file payload and retains the post-extraction directory/license checks. This does not relax path, symlink, member-type, size or digest validation.

Source commit: `86d351c05d04c5d88d9962f8d4fdb5e0c31c292e`.
Local archive extraction, Xcode rebuild, signed-bundle inspection and XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

## 2026-12-02 — ADR-080 CU-F Request-scoped Workspace mutation checkpoints (NOT RUN)

**Source:** ActionMutationContext carries the validated Request ID and minimum of Session deadline/execution-lease expiry. ActionExecutor wraps the five allowed filesystem Actions in ProcessManager.run_with_request_mutation_guard. ProcessManager exposes an in-scope deadline checkpoint. FileSystemManager calls it before mutation syscalls for directory-chain mkdir, temporary publication file creation/write, target link publication, delete unlink, rename and directory mkdir.

**Regression source:** backend/tests/test_computer_use_workspace_tool_handlers.py covers cancelled Request admission, deadline expiry between parent-directory opening and temporary-file creation, and explicit gate requiring ProcessManager.

**Implementation commits:** 701efb414f9def887f86bd391162ab4e58333dba, df05c93e09a70c38c7c188491cf7db127f0d799a, d394f424ee23ca506fda43b7f7e5e891988aa07e, 901b7a2010b23b28e7f591fe1fd915ffc934778b, a2be6d6b257bcf4b98e2973ecd4357fedbfa115f, 21d6a85f230e08476e40e80498dedac19667a586, 00c1d4a9212d71b94b25e5d432883e4502536806, 79d644c31c0b3abddb379721c8c8b68ee74f355b. Additional follow-ups: ProcessManager import/docstring `488263756a8248ada5a47f5eb5fe043cf4b52ecd`, `d2aa37f50ef53fe30ba4ee0f6173e2a45636bb3f`; Action model/executor formatting `54d5e90294c54a789252a3b59b7a85110fc04bb4`, `cc1b91ec8bf8a6e6df9606b5cea62f5bd90e94c7`; handler context allowlist decoupling `7c2552595c72665f9e525bfb9033847543dbfd25`; regression timing/import follow-ups `5e26e0e8e2cd674205624734e9c3fa183874c15e`, `98a44f93f7b2ed30b1394f12ad9cb4fc8c46c323`, `ba79f5643ea7e17b79de36a7c191d2f4dc560a08`.

**Commands:** No local unittest, Ruff, compileall, static checks or runtime Workspace mutation was executed. GitHub Actions is not local validation evidence.

**Limitations:** an in-flight OS syscall cannot be forcibly interrupted. The handler's post-dispatch UNKNOWN fence remains conservative. Production execute_workspace_action remains closed. Validation NOT RUN; no PASS claimed.

## 2026-12-02 — ADR-132 Team-prefixed macOS App Group source validation (LOCAL MACOS VALIDATION PENDING)

**Scope:** Personal Team compatibility for the native XPC staging container.

**Source changes:** Runner Debug/Profile/Release and OfflineRuntimeService entitlements now use `$(DEVELOPMENT_TEAM).dev.miladshz.myagent.offline-runtime`. Runner and service Info.plists expose the expanded identifier. A shared Swift helper derives the macOS team-prefixed identifier only from a valid ten-character Team ID; Runner, service and helper use that helper before resolving the container. RunnerTests adds positive and negative identifier regressions.

**External basis:** Apple documents that macOS App Group identifiers in the form `<Developer team identifier>.<group name>` do not require a provisioning profile or Developer Portal registration: https://developer.apple.com/documentation/xcode/accessing-app-group-containers. This form is macOS-specific.

**Commands:** No local Xcode build, XCTest, code-signing, effective-entitlement inspection, App Group container lookup or live XPC test was run in this session. GitHub Actions is not local validation evidence.

**Result:** Source and regression committed; local macOS validation PENDING. Team-bound XPC verification and App Sandbox remain unchanged; `execution_enabled=false` remains invariant. No build/signing/runtime PASS is claimed.

---

## 2026-12-02 — ADR-080 CU-F mutation guard foundation (NOT RUN)

**Source:** backend/agent/process_manager.py adds run_with_request_mutation_guard, validating Request identity/deadline and serializing one bounded callback under the cancellation-latch lock.

**Regression source:** backend/tests/test_process_manager.py adds tests that cancelled and expired admission must not invoke the callback, and cancellation cannot latch between an admitted callback's guard check and completion; later callbacks are rejected.

**Implementation commits:** f6e7a2288620c27a26ab1d130b3b88161f3dcf81, e9ea45836480a59c7b77c2c912d880c7ac3c8b40, 8c4651223713e888fb138133271c7901f46e7a31, deterministic race-test follow-up f4e9e5770dbd4cb66099a53f3dc34939855cb494.

**Commands:** No local unittest, Ruff, compileall, static checks or runtime Workspace mutation was executed. GitHub Actions is not local validation evidence.

**Result:** Source + regression source committed; validation NOT RUN. The primitive is not yet wired to ActionExecutor/FileSystemManager; production execute_workspace_action remains closed. No PASS is claimed.

## 2026-12-02 — ADR-080 CU-F production Workspace mutation dispatch gate (NOT RUN)

**Source changes:** `workspace_tool_handlers.py`, `agent_container.py`; regression: `test_computer_use_workspace_tool_handlers.py`.

**Implementation commits:** handler gate `88c812bd06fd1fe1d27fc9f3e62eba9ce974c77a`; regression `c754865daf6644fbbf960a0baf124af16198a372`; production composition `16e9731bd448ac44f2fa269aae1b16de4f2fa124`; direct-call regression `d375f44aed54bb3d859095d8a7bd0ed19f1345b8`.

**Commands:** No local unittest, Ruff, compileall, static checks or runtime Workspace mutation was executed in this session. GitHub Actions, if triggered automatically, is not local validation evidence.

**Result:** Source and regression committed. Validation NOT RUN; no PASS is claimed. Production `execute_workspace_action` remains unregistered until synchronous filesystem mutation deadline/cancellation enforcement is implemented and validated.

---

## 2026-12-02 — Frozen app resolver fixture layout correction (USER TEST REPORT; RE-RUN PENDING)

**User-run validation before this correction:** `compileall` succeeded for the installer and its test module; Ruff reported `All checks passed!`; unittest ran 8 tests with 1 failure and 1 error. Both failures traced to the frozen-app fixture building `Resources/backend/_internal` without the required `.app` bundle parent `Contents/Resources`. Consequently the resolver correctly returned `diffusers_offline_managed_cpython_unavailable`, including before the provenance-drift assertion could be reached.

**Correction:** Updated `_runtime()` in `backend/tests/test_diffusers_offline_runtime_installer.py` to create `Contents/Resources/backend/_internal` and `Contents/Resources/managed-cpython`, matching the resolver's expected app bundle layout. Commit: `72fb499dd1f6fb73d2359879d2f9879f884e6708`.

**Validation:** User must rerun compileall, unittest and Ruff against this commit. No post-fix test result is claimed yet. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

---

## 2026-12-02 — ADR-080 CU-F ActionExecutor Request cancellation binding (NOT RUN)

**Scope:** Bind synchronous ActionExecutor dispatch to the owning Request's ProcessManager context so request cancellation can terminate registered child process groups and prevent a post-cancellation spawn.

**Regression source:** `backend/tests/test_computer_use_workspace_tool_handlers.py::WorkspaceActionExecutionCancellationTests.test_action_executor_processes_inherit_request_cancellation_identity`.

**Commands:** NOT RUN in this session. No local unittest, Ruff, compileall, type/static checks or runtime Workspace operation was executed.

**Result:** SOURCE + REGRESSION SOURCE COMMITTED; VALIDATION NOT RUN. No PASS is claimed. This does not forcibly interrupt an already-running synchronous filesystem syscall; ambiguous post-dispatch outcomes remain UNKNOWN. The broader CU-F ActionExecutor hard-interruption/deadline acceptance gap remains open.

---

## 2026-12-02 — Managed CPython resolver regression fixture syntax correction (SOURCE INSPECTION; LOCAL VALIDATION PENDING)

**Finding:** Direct inspection of the current committed test source found literal `\\n` escape sequences embedded in the Python expression that builds the `asset` string, making the test module syntactically invalid.

**Correction:** Replaced those literal escapes with normal Python line breaks in `backend/tests/test_diffusers_offline_runtime_installer.py` (commit `c9865b97723436e91213297ca84171035712e2de`).

**Validation:** No local Python compile, unittest, Ruff, macOS build or XPC test was run in this environment. This is a source-inspection correction only; validation remains pending.

**Status:** SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING.

---

## 2026-12-02 — macOS conditional signing-key correction (SOURCE; LOCAL VALIDATION REQUIRED)

Re-inspection of the current `main` project blob found three unquoted `CODE_SIGN_IDENTITY[sdk=macosx*]` keys, despite the earlier parser-fix note. All three are now quoted as OpenStep property-list keys. The latest developer-local `xcodebuild` attempt failed while loading `Runner.xcodeproj`; no Debug build or app bundle was produced. The reported `plutil -lint` error at the leading OpenStep comment is not, by itself, conclusive evidence about Xcode's project parser. Re-run `xcodebuild -list` for the project and workspace before attempting the Debug build. No local PASS is claimed.

**Source inspection:** exactly three conditional signing keys are quoted in `desktop/macos/Runner.xcodeproj/project.pbxproj`.

**Pending developer-local validation:** project/workspace scheme discovery, then Debug build and signed-bundle inspection.

## 2026-12-02 — macOS Xcode project parser and scheme discovery (DEVELOPER-LOCAL PASS)

**Developer commands (run from `desktop/` after pulling the project-file correction):**

- `plutil -lint macos/Runner.xcodeproj/project.pbxproj` — PASS (`OK`).
- `xcodebuild -list -project macos/Runner.xcodeproj` — PASS; Xcode resolved the package graph, listed the Runner project, and discovered the `Runner` scheme plus `OfflineRuntimeService`, `OfflineRuntimeWorker`, and `OfflineRuntimeClient` targets.
- `xcodebuild -list -workspace macos/Runner.xcworkspace` — PASS; Xcode resolved the workspace package graph and discovered the `Runner` scheme and offline-runtime schemes.

**Result:** The previously malformed OpenStep project file now parses, and both project and workspace scheme discovery succeed on the developer's Mac. This is not a build/signing result. The Debug build, provisioning profile creation, effective entitlement inspection, signed bundle verification and live XPC tests remain pending.

**Next validation:** Run the documented Debug `xcodebuild` command with `-allowProvisioningUpdates` from `desktop/`; capture the complete result before claiming build or signing success.

## 2026-12-02 — macOS Xcode project conditional-key parser failure and source correction (LOCAL VALIDATION PENDING)

**Developer evidence on the pre-fix main revision:** From `desktop/`, `pl < "$PROJECT"` reported `Expected ';' or '=' after key at line 680`, with the failing key `CODE_SIGN_IDENTITY[sdk=macosx*]`. `plutil -lint` and `xcodebuild -list -project macos/Runner.xcodeproj` consequently could not parse/list the project. The developer confirmed `git rev-parse HEAD:desktop/macos/Runner.xcodeproj/project.pbxproj` and `git hash-object` matched at `88f43dfd4ce2d2305694ab6a6d81a5d9ec82255c`; this was not a local uncommitted project-file divergence.

**Source correction:** Quoted all three occurrences of the macOS-SDK-qualified conditional signing build-setting key as an OpenStep property-list string. Added explicit project syntax and validation guidance to `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

**Not run after correction:** `plutil -lint`, `xcodebuild -list`, Xcode build, signing/provisioning, XCTest or live XPC. The correction is committed source only until developer-local macOS validation is reported.

**Status:** LOCAL VALIDATION PENDING. No PASS is claimed.

## 2026-12-02 — ADR-080 CU-F Desktop Workspace approval UI (NOT RUN)

**Scope:** Separate Flutter approval surface and authenticated transport for the existing Workspace Operation list/decision API.

**Source changes:** Added WorkspaceOperationService for the POST list and exact-digest decision endpoints. Added a dedicated Workspace approval card and separate ConversationTimeline collection, without reusing the Computer Use application Operation card. The UI displays immutable intent, bounded Action descriptions or fixed pytest target, deadline and status. Decision responses are identity/digest/status checked. Approval does not trigger execution.

**Regression source:** desktop/test/workspace_operation_service_test.dart; desktop/test/widgets/workspace_operation_approval_test.dart.

**Commands:** NOT RUN by explicit user instruction. No flutter test, dart format, flutter analyze, build, runtime, Backend integration or E2E command was executed.

**Result:** SOURCE + REGRESSION SOURCE COMMITTED; VALIDATION NOT RUN. No PASS is claimed. CU-F remains in progress; ActionExecutor hard-interruption remains open.

---

## 2026-12-02 — Bundled CPython resolver source validation status (NOT RUN)

**Change:** Frozen Diffusers installation now resolves the pinned app-bundled CPython 3.14.10 executable and verifies its exact provenance and path/file properties before creating the managed venv. Source checkout retains the current interpreter.

**Regression source:** `backend/tests/test_diffusers_offline_runtime_installer.py` includes four resolver tests outside the CPython-3.14-only integration-test class.

**Not run:** `python -m unittest backend.tests.test_diffusers_offline_runtime_installer`, Ruff, packaged macOS/Xcode validation, runtime provenance verification against an actual built .app, and offline install/XPC execution. The current tool environment does not contain the checked-out repository or the macOS build. No PASS is claimed.

**Status:** Source committed; validation pending. Existing `sandbox-exec` SIGABRT, XPC Worker execution/output transfer and activation/security gates remain unchanged.

---

## 2026-12-02 — macOS signing identity and provisioning follow-up (LOCAL REVALIDATION PENDING)

**Developer command:** `flutter clean`, `flutter pub get`, `flutter build macos --debug`.

**Observed:** Flutter clean and dependency resolution completed. Xcode failed because OfflineRuntimeWorker and OfflineRuntimeClient requested a `Mac Development` certificate although the developer's keychain contains an `Apple Development` certificate for Team `UL76FDY7R2`. Runner and OfflineRuntimeService provisioning profiles were also unavailable; the Flutter-driven xcodebuild invocation did not pass `-allowProvisioningUpdates`.

**Source correction:** Added a macOS-SDK-qualified `CODE_SIGN_IDENTITY` at project scope, retaining the configured Apple Development identity. Documented direct xcodebuild invocation with automatic provisioning permission. No entitlements, App Group identifiers, peer-signature checks or execution gates were weakened.

**Not run after change:** macOS Xcode build, codesign verification, provisioning/profile inspection, nested entitlement inspection, XCTest or live XPC. No PASS is claimed; developer-local revalidation is required.

## 2026-12-02 — RequestStateManager lint remediation (LOCAL REVALIDATION PENDING)

**Developer evidence before this source-only lint cleanup:**
- `python -m unittest tests.test_request_state_recovery -v`: 8 tests, all passed.
- `ruff check agent/core/request_state.py tests/test_request_state_recovery.py`: failed with 28 findings (import order, Callable import location, ClassVar annotation, broad exception lint, SIM114, FURB162, and UP017).

**Changes:** Import ordering/type annotations/status-branch cleanup; UTC alias suggestions are locally suppressed to retain Python 3.10 compatibility; BLE001 is locally justified at persistence and injected-callback boundaries. The FURB162 rewrite was intentionally not applied because the explicit trailing-Z normalization preserves Python 3.10 compatibility.

**Not run after this commit:** Ruff, RequestStateRecovery unittest, broader backend tests, macOS Xcode build, code-signing/provisioning verification or live XPC.

**Status:** Source remediation committed; local revalidation required. The earlier 8/8 result predates these edits and is not post-change validation evidence.

## 2026-12-02 — macOS signing inheritance and terminal reconciliation regression (SOURCE; LOCAL VALIDATION PENDING)

**Changes:** Project-level Xcode signing resolves one developer-configured Team ID and Apple Development identity for Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient. The local Team override is ignored by Git. Request terminal reconciliation skips well-formed ordinary Requests and nonterminal Computer Use Requests instead of logging expected states as identity mismatches.

**Regression source:** `backend/tests/test_request_state_recovery.py::test_terminal_reconciliation_skips_ordinary_and_nonterminal_requests`.

**Not run:** macOS Xcode/Flutter build, code-signing/provisioning verification, live App Group container access, XPC connection, embedded Worker signature probe, backend unittest, Ruff or compileall. The developer confirmed that the App Groups capability is visible and enabled in Xcode; this is not a signed-build validation result.

**Status:** Source committed; local validation required. Offline Runtime execution remains disabled.

## 2026-12-02 — Batch 3 chunked wheel transfer and digest verification (LINUX HARNESS PASS; MACOS XPC NOT RUN)

**Scope:** Seven-field Worker request with bounded wheel descriptors, streaming SHA-256, sequential chunk writes, exact stage inventory verification, no-follow file creation and XPC Runner client validation.

**Commands executed in the Linux container:**
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/OfflineRuntimeSHA256.swift /tmp/OfflineRuntimeStageStore.swift /tmp/StageStoreTests.swift — exit 0.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/OfflineRuntimeSHA256.swift /tmp/OfflineRuntimeStageStore.swift /tmp/StageStoreTests.swift /tmp/main.swift -o /tmp/stage-wheel-tests && /tmp/stage-wheel-tests — exit 0; 14 StageStore XCTest cases, 0 failures; a separate protocol XCTest harness ran 3 wheel-descriptor validation cases, 0 failures (17 cases total). Coverage includes SHA-256 known vectors/streaming updates, exact wheel chunk offsets, final digest verification, invalid offsets, digest mismatch, symlink rejection, unexpected stage entries, oversized chunks, ownership markers, cleanup, stage limits, invalid descriptor sizes/digests and unsorted inventories.
- swiftc -typecheck with local NSXPC stubs for Runner XPC client source-equivalent — exit 0.
- swiftc -frontend -parse for service, Worker, StageStore, SHA and Runner client source-equivalent files — exit 0.
- Repository source inspection: RunnerTests contains 55 uniquely named test methods; Xcode project membership includes StageStore and SHA in Service/RunnerTests and shared WorkerProtocol in Runner.

**NOT RUN:** macOS Xcode build, XCTest on macOS, CryptoKit/NSXPC/Security.framework target type-check/link, App Group provisioning, signed service/worker bundle verification, live XPC wheel transfer, CPython execution, network denial, filesystem confinement or Backend integration.

**Result:** Stage creation, wheel chunking, SHA-256 and inventory checks PASS in the Linux Swift harness. This does not establish macOS XPC behavior or production sandbox enforcement. Package execution remains BLOCKED.

---

## 2026-12-02 — Batch 3 App Group stage ownership/cleanup validation (LINUX HARNESS PASS; MACOS XPC NOT RUN)

**Scope:** Bundle-fingerprint-bound request schema, App Group stage creation, exact owner marker, no-follow directory/file operations, bounded recursive cleanup, and XPC Runner request/response source.

**Commands executed in the Linux container:**
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/OfflineRuntimeStageStore.swift /tmp/StageStoreTests.swift — exit 0.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/OfflineRuntimeStageStore.swift /tmp/StageStoreTests.swift /tmp/main.swift -o /tmp/stage-store-tests && /tmp/stage-store-tests — exit 0; XCTest harness executed 9 cases with 0 failures. Cases cover private stage creation/owner verification, duplicate rejection, symlinked container/staging-root rejection, tampered marker rejection, invalid request rejection before writes, mismatch-safe discard, recursive cleanup without following symlinks, active-stage limit, retention of the owner marker when bounded cleanup aborts, and rejection of symlinked or group/world-writable App Group roots.
- swiftc -frontend -parse /tmp/RunnerClient.swift /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeStageStore.swift /tmp/OfflineRuntimeWorkerProtocol.swift — exit 0 for source-equivalent Swift files.
- Repository source inspection: RunnerTests contains 50 uniquely named test methods; Xcode project source membership includes StageStore in the service and test targets and the shared protocol in Runner.

**NOT RUN:** macOS Xcode build, XCTest on macOS, Security.framework type-check/link, App Group provisioning, signed service/worker bundle verification, live XPC prepare/discard, wheel transfer, CPython execution, network denial, filesystem confinement or Backend integration.

**Result:** StageStore POSIX behavior and protocol validation PASS in the Linux harness. This does not establish App Group container ACLs, macOS XPC semantics or production sandbox enforcement. Package execution remains BLOCKED.

---

## 2026-12-02 — Batch 3 Worker probe hardening follow-up (LINUX SOURCE CHECKS PASS; MACOS VALIDATION NOT RUN)

**Scope:** Reject symlinked service bundle subdirectories, bound probe stdout to 513 bytes, and verify capability decoding allows worker readiness without execution authorization.

**Commands executed:**
- swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeWorker.swift /tmp/OfflineRuntimeWorkerProtocol.swift — exit 0 for source-equivalent files.
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/WorkerProtocolTests.swift — exit 0.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/main.swift -o /tmp/worker-batch3-check && /tmp/worker-batch3-check — exit 0; output: worker protocol, probe and signing policy checks passed.
- Repository source inspection counted 41 RunnerTests test methods with no duplicate method names.

**NOT RUN:** macOS Security.framework type-check/link, Xcode build, XCTest, live signed XPC, actual inherited sandbox enforcement, network denial, filesystem confinement, App Group provisioning, Backend integration or wheel installation.

**Result:** Linux parser/type-check and direct harness PASS for source-equivalent copies. macOS integration and package execution remain BLOCKED.

---

## 2026-12-02 — Batch 3 bounded Worker runtime entitlement probe (LINUX SOURCE CHECKS PASS; MACOS RUNTIME NOT RUN)

**Scope:** Worker runtime entitlement self-probe, strict XPC-side probe-response decoder, fixed-path child launch and RunnerTests regression source.

**Commands executed in the Linux container:**
- swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeWorker.swift /tmp/OfflineRuntimeWorkerProtocol.swift — exit 0 for source-equivalent files.
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/WorkerProtocolTests.swift — exit 0 for representative request and signing/probe XCTest source.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/main.swift -o /tmp/worker-probe-check && /tmp/worker-probe-check — exit 0; output: worker runtime probe checks passed. The harness accepted the expected sandbox/inheritance/no-network response and rejected missing sandbox, network-enabled and oversized probe payloads.

**Repository source inspection:** The service invokes only the embedded executable at the fixed Executables path, with one fixed probe argument and a minimal environment. Static signature verification precedes launch. Probe response is bounded and exact-key validated. The service still reports execution_enabled=false and exposes no installation command.

**NOT RUN:** macOS Security.framework type-check/link, Xcode build, XCTest, signed nested bundle verification, live XPC, actual child launch, inherited sandbox policy enforcement, network denial, filesystem confinement, App Group provisioning, Backend integration or wheel installation.

**Result:** Linux source-equivalent parser/type-check and direct probe harness PASS. No macOS runtime or isolation PASS is claimed. Installation/Registry activation remain BLOCKED.

---

## 2026-12-02 — ADR-080 CU-F Worker Lease source change (VALIDATION NOT RUN)

**Scope:** Workspace Operation claim ownership, lease-bounded terminal transitions, lease-aware recovery, public projection privacy and Backend lifespan recovery wiring.

**Source changes:** Claims mint an opaque fixed-duration Lease bounded by the envelope deadline and 300 seconds. Only the matching unexpired Lease can finish or explicitly mark UNKNOWN. Public get/list projections omit the token. Startup recovery converts expired leases and legacy lease-less executing records to UNKNOWN without replay. Regression source was added for active lease retention, expiry, stale owner rejection, token privacy and startup ordering.

**Commands/tests:** NOT RUN by explicit user instruction. No unittest, lint, formatting, compile/static check, build, runtime or integration command was executed.

**Result:** SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN. No PASS is claimed. ActionExecutor/ProcessManager dispatch and Desktop approval integration remain incomplete; Workspace execution remains disabled.

---

## 2026-12-02 — Batch 3 Worker static signature policy validation (LINUX SOURCE CHECKS PASS; SECURITY FRAMEWORK NOT TYPE-CHECKED)

**Scope:** Shared Worker signing-metadata allowlist, XPC service fixed-path static signature verifier, Xcode source membership, and RunnerTests regression source.

**Commands executed in the Linux container:**
- swiftc -frontend -parse /tmp/OfflineRuntimeWorkerProtocol.swift — exit 0.
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/WorkerProtocolTests.swift — exit 0; request and signing-policy XCTest source-equivalent cases type-checked.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/main.swift -o /tmp/signing-policy-check && /tmp/signing-policy-check — exit 0; output: worker signing policy checks passed. The harness accepted the exact worker identity/team and sandbox/inherit entitlements, and rejected network entitlement, extra filesystem exception entitlement, wrong identifier and missing inheritance.
- swiftc -frontend -parse /tmp/OfflineRuntimeService.swift — exit 0 for a source-equivalent service file. This checks Swift syntax only.

**Repository source inspection:** The Xcode project now compiles the shared protocol/policy helper into the XPC service target as well as the Worker and RunnerTests targets. The service uses a fixed embedded executable path and strict code-signing requirement; capability flags remain disabled.

**NOT RUN:** macOS Security.framework type-check/link, xcodebuild, XCTest, signed app build, nested signature verification on an actual bundle, App Group provisioning, effective sandbox inspection, live XPC, worker launch, network denial, filesystem confinement, Backend integration or wheel installation.

**Result:** Linux source-equivalent syntax/type-check and direct policy harness PASS. Static policy tests do not validate Security.framework behavior or effective inherited sandbox. Worker execution and Diffusers installation remain BLOCKED.

---

## 2026-12-02 — ADR-080 CU-F Workspace Operation focused regression validation (PASS; developer-local)

**Scope:** Provider Tool schema and Workspace Operation Store contract/locking regressions.

**Developer-reported command (run from `backend/`):**
```bash
../.venv/bin/python -m unittest \
  tests.test_computer_use_provider_tool_definitions \
  tests.test_computer_use_workspace_operation_store -v
```

**Observed result:** **20 tests passed** (`Ran 20 tests in 0.166s — OK`). This includes closed Provider Tool schema checks, canonical per-Action parameter validation, digest-bound proposal/approval/claim behavior, interrupted-claim handling, cross-process claim exclusion, and creation of a regular non-symlink lock file.

**Evidence boundary:** Exact terminal output was supplied by the developer; the assistant did not execute local tests. This confirms only the two named unittest modules on the developer's checked-out source. Ruff, compileall, broader Backend tests, Desktop/Xcode tests, live Provider calls, Workspace mutation and ProcessManager execution were not run or implied.

**Status:** Focused CU-F Provider schema and Workspace Operation Store unittest validation PASS. Wider CU-F completion and end-to-end acceptance are not claimed; Workspace execution Tools remain unavailable.

---

## 2026-12-02 — Batch 3 bounded Worker protocol v1 source validation (LINUX STATIC/HARNESS PASS; XCODE/XCTEST NOT RUN)

**Scope:** `desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift` and the corresponding RunnerTests regression source.

**Commands executed in the Linux container:**
- `swiftc -frontend -parse /tmp/OfflineRuntimeWorkerProtocol.swift` — exit 0; protocol source syntax parsed.
- `swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/WorkerProtocolTests.swift` — exit 0; representative XCTest regression source type-checked against the protocol API.
- `swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/main.swift -o /tmp/protocol-check && /tmp/protocol-check` — exit 0; output: `worker protocol checks passed`. The executable harness exercised a valid install request, invalid stage ID, path-bearing wheel name, duplicate wheel, zero timeout, unknown field, unknown command, accepted bounded identity probe and rejected arbitrary invocation.

**NOT RUN:** XCTest, macOS Swift framework type-check/link, `xcodebuild`, code signing, nested worker signature/effective-entitlement verification, App Group provisioning, live XPC dispatch, cancellation/timeout lifecycle, network denial, filesystem confinement, Backend integration or wheel installation.

**Result:** protocol parser/type-check and direct Linux harness PASS for the tested source copies. This does not establish worker dispatch, inherited sandbox behavior or macOS integration. Worker execution and Diffusers installation remain BLOCKED.

---

## 2026-12-02 — ADR-080 CU-F Workspace Operation lock recursion correction (SOURCE INSPECTION; VALIDATION NOT RUN)

**Scope:** `WorkspaceOperationStore._exclusive_lock` and its lock-file regression source.

**Source change:** The context manager now enters the existing per-instance `threading.RLock` before acquiring the persistent OS lock. The previous implementation recursively invoked `_exclusive_lock` and could not reach the OS-lock acquisition block. Regression source checks creation of a regular, non-symlink lock file after a ledger transaction.

**Commands/tests:** NOT RUN by explicit user instruction. No unit tests, lint, formatting, compile/static checks, build, runtime operation or integration test was executed.

**Result:** SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN. No PASS or runtime correctness claim is made. Workspace mutation and ProcessManager execution remain unavailable.


## 2026-12-02 — Batch 3 worker target wiring and protocol validation (LOCAL STATIC CHECKS PASS; XCODE/XCTEST NOT RUN)

**Scope:** `OfflineRuntimeWorker` command-line target, worker entrypoint, shared protocol helper, inherited-sandbox entitlements, Xcode dependency/embed wiring and RunnerTests regression source.

**Repository source inspection:**
- Worker target is a command-line tool and a build dependency of `OfflineRuntimeService`.
- The service embeds the worker exactly once in its Executables copy-files phase with `CodeSignOnCopy`.
- `OfflineRuntimeWorkerProtocol.swift` is compiled by both the worker and RunnerTests targets.
- RunnerTests contains one `RunnerTests` class and 27 uniquely named test methods, including two worker-protocol regressions.
- Worker entitlements declare App Sandbox and `com.apple.security.inherit` only.
- Service remains fail-closed and advertises `worker_ready=false`, `execution_enabled=false`.

**Local commands executed against source-equivalent copies of the fetched repository files:**
- `swiftc -frontend -parse /tmp/batch3-worker-validation/OfflineRuntimeWorker.swift /tmp/batch3-worker-validation/OfflineRuntimeWorkerProtocol.swift` — exit 0. Swift syntax parsing passed. An initial attempt exposed a top-level expression in a non-`main.swift` file; the entrypoint was corrected to explicit `@main` and the parse was rerun successfully.
- `swiftc /tmp/batch3-worker-validation/OfflineRuntimeWorkerProtocol.swift /tmp/batch3-worker-validation/ProtocolCheck.swift -o /tmp/batch3-worker-validation/protocol-check && /tmp/batch3-worker-validation/protocol-check` — exit 0; output: `worker protocol checks passed; response bytes=109`. This exercised the accepted identity probe, response fields/size and four rejected invocation forms on Linux.
- `plutil -lint /tmp/batch3-worker-validation/OfflineRuntimeWorker.entitlements` — `OK`.

**NOT RUN:** Xcode `xcodebuild`, macOS Swift framework type-check/link, XCTest, actual target build, nested code-sign verification, effective entitlement inspection, App Group provisioning, live XPC launch, worker execution inside inherited sandbox, network denial, filesystem confinement, Backend integration or wheel installation.

**Result:** local Swift parser/protocol-helper/plist checks PASS for the tested copies only. This is not an Xcode/macOS integration PASS and does not establish that the worker is correctly signed or launched. Worker execution and Diffusers installation remain BLOCKED.


## 2026-12-02 — Batch 3 inherited worker target source inspection (NO LOCAL VALIDATION)

**Scope:** New `OfflineRuntimeWorker` command-line target, worker source/entitlements, shared protocol helper, RunnerTests regression source, Xcode dependency and embedding references.

**Repository source inspection:**
- Worker target is declared as `com.apple.product-type.tool` and is a build dependency of `OfflineRuntimeService`.
- The service has one worker copy-files phase targeting the Executables directory; the embedded product is configured with `CodeSignOnCopy`.
- Worker entitlement source contains App Sandbox and `com.apple.security.inherit` only; no network-client/server or user-selected-file entitlement is declared.
- `OfflineRuntimeWorkerProtocol` accepts exactly `--protocol-version`, emits a fixed protocol-v1 JSON identity response bounded to 512 bytes with `execution_enabled:false`, and rejects other argument shapes.
- RunnerTests now contains regression source for the accepted probe/response and rejected install/path/extra-argument forms.
- Service source remains unchanged: it does not launch or verify the worker and continues to advertise `worker_ready=false`, `execution_enabled=false`.

**Commands/tests:** No local command was executed for this slice. `xcodebuild`, Swift compilation/type checking, XCTest, code-sign verification, effective-entitlement inspection, nested-code verification, App Group provisioning, live XPC, network denial, filesystem confinement, worker launch and Backend tests were NOT RUN.

**Result:** SOURCE INSPECTION ONLY; regression source exists but is NOT RUN. No validation PASS is claimed. Worker execution and Diffusers installation remain BLOCKED.


## 2026-12-02 — XPC regression source integrity review (SOURCE INSPECTION ONLY)

`desktop/macos/RunnerTests/RunnerTests.swift` was restored to one `RunnerTests` declaration after a malformed duplicate insertion, and the two distinct worker/staging negative cases now have unique method names. Source inspection confirms one test class and unique test method identifiers. XCTest was NOT run; this is not a test PASS.

---

## 2026-12-02 — XPC client final source recheck after capability schema reconciliation

The Runner decoder now requires the service's typed `staging_available` field and rejects worker/execution readiness when the App Group staging root is unavailable. The final source recheck also confirmed the XPC client type is syntactically complete.

- `swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeXPCClient.swift`: exit 0.
- `plutil -lint` for Runner Release, Runner Debug/Profile, OfflineRuntimeService entitlements, Runner Info.plist and service Info.plist: all returned `OK`.

These checks are parser/serialization checks only. XCTest, macOS type checking/build, signing, App Group provisioning, effective entitlements, live XPC, worker execution and Backend integration remain NOT RUN.

---

## 2026-12-02 — Batch 3 XPC/App Group capability decoder consistency (LINUX STATIC CHECKS ONLY)

**Scope:** Current XPC service App Group capability response, Runner typed decoder, and App Sandbox/App Group entitlement and Info.plist structure.

**Commands executed against source-equivalent files copied to the Linux validation container:**
- `swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeXPCClient.swift`
  - Result: exit 0. Swift syntax parsing passed for the service and Runner client. This is parser-only; macOS frameworks were not type-checked or linked.
- `plutil -lint /tmp/Runner-Release.entitlements /tmp/Runner-DebugProfile.entitlements /tmp/OfflineRuntimeService.entitlements /tmp/OfflineRuntimeService-Info.plist /tmp/Runner-Info.plist`
  - Result: all five plist/entitlement files returned `OK`.

**NOT RUN:** XCTest, macOS `xcodebuild`, code-sign verification, App Group provisioning, effective entitlement inspection, live XPC handshake, network-denial/filesystem-confinement tests, worker launch, Backend integration or wheel installation.

**Result:** static syntax/plist checks PASS only. Native integration remains NOT VALIDATED; the service advertises no worker and no execution. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-02 — Batch 3 App Group capability source update (NOT LOCALLY VALIDATED)

**Scope:** Dedicated App Group entitlements for Runner Debug/Profile/Release and OfflineRuntimeService; XPC capability schema extension; project target-list correction; native decoder regression source.

**Changed files:**
- `desktop/macos/Runner/DebugProfile.entitlements`
- `desktop/macos/Runner/Release.entitlements`
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.entitlements`
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift`
- `desktop/macos/Runner/OfflineRuntimeXPCClient.swift`
- `desktop/macos/RunnerTests/RunnerTests.swift` (including missing-stage and worker-without-stage regression cases)
- `desktop/macos/Runner.xcodeproj/project.pbxproj`

**Repository source inspection:**
- Confirmed Runner Debug/Profile and Release entitlement files both declare the same App Group as the XPC service.
- Confirmed the XPC service entitlement file contains App Sandbox and the App Group only; it does not declare network-client/server or user-selected-file entitlements.
- Confirmed the capability payload includes a typed `staging_available` field and the Runner decoder requires it; the decoder also rejects a ready worker when staging is unavailable.
- Confirmed the Xcode project target array contains one OfflineRuntimeService entry after correction.

**Commands/tests:** No local shell command, Swift compiler, XCTest, Ruff, compileall, Xcode build, signing, entitlement inspection or live XPC test was executed for this slice. These are source-inspection findings only, not a validation PASS.

**External prerequisite:** The App Group `group.dev.miladshz.myagent.offline-runtime` must be registered and enabled for the signing Team/provisioning profile. This cannot be established from repository source.

**Status:** SOURCE COMMITTED; VALIDATION NOT RUN. Worker execution remains disabled; Batch 3 and Diffusers installation remain PARTIAL/BLOCKED.

---

## 2026-12-02 — Batch 3 native XPC service foundation (PARTIAL SOURCE CHECKS)

**Scope:** Xcode XPC service target/embedding, App-Sandbox-only service entitlements, reciprocal code-signing requirement construction, Runner capability client and v1 response decoder.

**Changed files:**
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift`
- `desktop/macos/OfflineRuntimeService/Info.plist`
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.entitlements`
- `desktop/macos/Runner/OfflineRuntimeXPCClient.swift`
- `desktop/macos/Runner/Info.plist`
- `desktop/macos/Runner.xcodeproj/project.pbxproj`
- `desktop/macos/RunnerTests/RunnerTests.swift`

**Source checks executed in Linux container:**
- Command: `swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeXPCClient.swift`
- Result: exit 0; Swift syntax parse succeeded. This is parse-only and does not type-check macOS frameworks or validate XPC APIs at link/runtime.
- Command: `plutil -lint /tmp/OfflineRuntimeService-Info.plist`
- Result: `OK`.

**NOT RUN:** Xcode/macOS type-check and build, XCTest, effective entitlement inspection, code-sign verification, live XPC handshake, network denial, App Group confinement, inherited worker launch, Backend integration, real wheelhouse install. No installation/Registry activation/MPS inference is claimed.

**Result:** source foundation committed; validation PARTIAL. Batch 3 remains PARTIAL/BLOCKED because the service has no worker and explicitly disables execution.

---

## 2026-12-02 — CPython install-only runtime candidate: developer-local validation evidence (USER-SUPPLIED; PACKAGING PENDING)

**Artifact:** Python Build Standalone immutable release `20261124`, GIL-enabled CPython 3.14.10 ARM64 `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, size `27,090,882` bytes. Local SHA-256 reported by the developer: `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`, matching the publisher digest.

**Developer-reported commands/evidence:** archive listing/link audit; `file`, `lipo -archs`, `otool -L`, `otool -l`, `codesign`; CPython smoke test with `-I -S`; standard/native module imports; venv/pip bootstrap; copy runtime to a different directory and repeat interpreter/venv/pip tests.

**Results reported:** 1,736 archive entries, 69,952,055 expanded bytes, 9 symlinks, no hardlinks; symlink scan reported no escape or missing target. Mach-O files reported arm64 and minimum macOS 11.0. Core imports, `venv`, pip 26.3 and relocation passed. The executable's upstream signature was ad-hoc, so final app signing remains required. Shell prompt emitted an unrelated `RPROMPT` unset-parameter message after the successful test output.

**Interpretation:** basic relocatable CPython runtime candidate validation PASS based on developer-provided local output. This is not assistant-executed validation and does not prove complete archive safety, full dependency closure, license/SBOM completeness, XPC/App Sandbox behavior, final signing, or package installation. No repository tests, Xcode build, packaging, XPC launch, Registry activation or MPS inference were performed/claimed.

**Decision:** supersede the full archive as acquisition candidate with the exact install-only asset above. Keep compliance audit, packaging and XPC implementation gates open. Diffusers installation remains BLOCKED.

---

## 2026-12-02 — Conversation-owned execution metadata routing initial validation (PARTIAL; developer-local)

**Scope:** RequestWorker propagation of Conversation ownership to ExecutionEngine, transient execution context isolation, and preservation of ProjectContext behavior for requests without a Conversation ID.

**Developer-reported commands (run from `backend/`):**
```bash
.venv/bin/python -m unittest \
  tests.test_request_worker_context_scope \
  tests.test_execution_engine_context -v

.venv/bin/ruff check \
  agent/execution/execution_engine.py \
  agent/execution/request_worker.py \
  tests/test_execution_engine_context.py \
  tests/test_request_worker_context_scope.py
```

**Observed results:**
- unittest: **8 tests passed** (including the two new RequestWorker ownership-routing tests, the Engine no-ProjectContext-access regression, and existing ProjectContext isolation/deletion/response-only tests).
- Ruff: **FAILED with 13 findings**. Findings included import sorting (I001), datetime.UTC modernization (UP017), built-in TimeoutError (UP041), broad exception catches (BLE001), and mutable test class attribute (RUF012).

**Follow-up source commits:** RequestWorker Ruff cleanup `a866af9f5193a12bdf3d6c3f9fc6db317b6bcd72`; test fixture ClassVar annotation `f7b1005034dbb5c90005ab37e3492a6d9a2d3876`. The broad exception boundaries are intentionally retained for fail-closed admission, terminalization, and best-effort cancellation cleanup, with explicit BLE001 rationale annotations.

**Evidence boundary:** Developer-supplied terminal output; the assistant did not run local tests or Ruff. The 8 behavioral tests passed on the pre-lint-cleanup source. Re-run both commands against the latest `main` source before acceptance.

**Status:** Behavioral tests PASS on prior source snapshot; overall validation PARTIAL. Ruff revalidation and behavioral rerun after lint-only follow-ups are pending. No end-to-end/live Provider validation is claimed.

---

## 2026-12-02 — ADR-080 CU-E implementation completion review (NOT RUN)

**Scope:** Fixed CU-E requirements in ADR-080 and the amendments frozen by docs/roadmap/CURRENT_PHASE.md.

**Review:** Source inspection covered the eight normative CU-E items: durable digest-bound Operation feedback; Request/Session lifecycle and deadline/cancellation fences; same-Provider/Model RequestWorker continuation; bounded canonical data-only feedback; atomic Request-fenced idempotency claim; normal final-response/Tool-call continuation with separate approval for new UI mutations; fail-closed terminal/stale/unresolved states; and Request-fenced, Session-CAS ApprovalDecided(rejected) feedback. The applicable fixed-scope admission, startup recovery, terminal reconciliation and cleanup-retry implementations were also reviewed. No remaining code implementation item within the locked scope was identified.

**Commands/tests:** NOT RUN. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Worker dispatch, Computer Use operations, macOS/TCC or E2E validation were executed in this review.

**Result:** CU-E code implementation is complete for the fixed single-batch scope. Tests and validation were NOT RUN. No PASS or correctness claim is made. This does not establish full ADR-080 end-to-end acceptance.

---

## 2026-12-02 — ADR-080 CU-E feedback event domain validation (NOT RUN)

**Scope:** `TaskRunner._find_latest_durable_feedback_event` and its shared live-resume/startup-recovery callers.

**Change:** Candidate event fields are now checked against their canonical semantic domains before selection. `OperationVerified`/`Reconciled` require `operation_status` to be exactly `succeeded` or `failed`; `ApprovalDecided` requires `decision` to be exactly `approved` or `rejected`. This prevents invalid older candidates from being masked by a valid later event.

**Regression source added:** `backend/tests/test_task_runner_computer_use_feedback_recovery.py` covers both malformed event domains in live feedback resume and an invalid startup candidate preceding a valid tail event.

**Commands/tests:** No local pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime operations were executed in this session. No PASS is claimed.

**Status:** Source and regression committed on `main`; validation NOT RUN. CU-E remains PARTIAL.

Source commit: `c2152060251a341126240c9d14488dfc09e5edb3`.
Regression commit: `fa6fff7b3d1ca73700784995f1bfb830980de670`.

---

## 2026-12-02 — Project/Conversation context deletion lifecycle validation (PARTIAL PASS; developer-local)

**Scope:** project-context cache invalidation on deletion, stale-write fencing, Conversation deletion isolation, and focused Project API regression coverage.

**Developer-supplied command results:**
- `.venv/bin/python -m unittest tests.test_execution_engine_context tests.test_conversation_store -v`: **PASS**, 15 tests.
- `.venv/bin/python -m pytest tests/test_project_api_mutations.py -q`: **PASS**, 2 tests.
- Ruff on the five changed Python files: **FAIL**, 4 findings — UP017 in `agent/context/project_context.py`, I001 and two TRY004 findings in `api/project.py`.

**Source follow-up on main:** fixed the Ruff findings by using `datetime.UTC`, sorting the imports, and raising `TypeError` for invalid object types. Source commits: `c0a1d7380bc7fe0823a538977b69db1a2c3ace4a` and `9bd8deb75627f5fe03b5345ffe914e41f6dbfb5e`.

**Validation boundary:** the successful 15 unittest and 2 pytest results are user-supplied local output from before the Ruff-only source follow-up. Ruff has **not yet been rerun** after those fixes, and the tests have not been rerun against the latest main commits. No assistant-side test execution is claimed.

**Status:** focused behavioral tests PASS on the developer's preceding local tree; lint follow-up committed, final lint/test revalidation pending. This does not establish that the generic-chat task classification issue or the separate ChatGPT `outbound_prompt_mismatch` issue is fixed. Legacy `default` project history was not purged.

---

## 2026-12-02 — CPython full-archive selection and metadata audit (SOURCE REVIEW; LOCAL VALIDATION BLOCKED)

**Scope:** review the pinned standalone CPython artifact format, license metadata and packaging implications.

**Upstream evidence:** official GitHub Release API confirms immutable release `20261124`, verified commit `48d61fcd7d85d7013b95576f62f779008c316a63`, and full GIL-enabled asset `cpython-3.14.10+20261124-aarch64-apple-darwin-pgo+lto-full.tar.zst` (asset ID `788331076`, 63,956,835 bytes, publisher-declared SHA-256 `78d8599bafd4d505618dfe170f86d2acf4e0f3619de6280e9112ca0d7f705733`). The upstream distribution documentation states that full archives contain `python/PYTHON.json` and `python/install/`; the `PYTHON.json` schema includes distribution license identifiers and a license path. It also states that `install_only` archives are created by rewriting `python/install/*` to `python/*` and omit all other files, including `PYTHON.json` and build metadata.

**Decision update:** use the full archive as the acquisition/audit input. Verify the archive digest before extraction, validate the manifest and license metadata, stage only the runtime install subtree, and retain required compliance metadata/notices. Do not ship build artifacts. The earlier install-only artifact remains recorded only as a rejected smaller alternative.

**Freshness follow-up:** the initially reviewed `20261026` candidate was superseded by newer immutable release `20261124`; the selected asset now reflects the latter. Its release commit is GitHub-verified and its official asset metadata supplies the pinned digest. **Limitations:** the archive could not be downloaded in this execution environment (outbound DNS/network unavailable). No local SHA-256, archive listing, manifest content, license text, SBOM, native dependency closure, code signature or runtime compatibility was verified. The upstream repository's MPL-2.0 LICENSE describes that repository; it is not treated as proof of the complete binary distribution's license inventory.

**Commands/tests:** GitHub release/asset API and pinned upstream documentation inspected. Local download attempt failed before transfer due unavailable DNS; no tests, Ruff, compileall, Xcode build or runtime execution occurred.

**Status:** PARTIAL/BLOCKED. No packaging script, XPC service/worker or Backend bridge is implemented. Diffusers installation remains BLOCKED; no install, Registry activation or MPS inference is claimed.

---


## 2026-12-02 — PyInstaller interpreter boundary review (BLOCKED; NO CODE CHANGE)

**Scope:** packaged macOS Backend and Diffusers offline installer execution model.

**Repository evidence:** `backend/scripts/package_macos_backend.sh` invokes PyInstaller with `--onedir` and copies `dist/myagent-backend/myagent-backend` into `Contents/Resources/backend`. The current managed installer invokes `sys.executable -I -m venv` and then the venv interpreter for pip and package probes.

**External evidence:** PyInstaller's runtime documentation explicitly states that `sys.executable` in a frozen app is the PyInstaller bootloader, not Python. Python Build Standalone publishes self-contained portable CPython distributions for macOS Apple Silicon, including install-only archives.

**Finding:** the source-checkout CPython assumption cannot be carried into the packaged Backend. An XPC service must not use a developer Homebrew Python path. A dedicated CPython 3.14 arm64 runtime must be bundled and digest-pinned before the XPC Worker can be implemented as an operational installer boundary.

**Commands/tests:** No tests, Ruff, compileall, Xcode build, signing, XPC launch or package execution were run. This is a repository/source and external-documentation review only.

**Result:** BLOCKED — CPython runtime artifact and SHA-256 pin not selected. No native helper or Backend code changed. Diffusers installation remains BLOCKED; no install, Registry activation or MPS inference is claimed.
## 2026-12-02 — Diffusers macOS 27 Seatbelt policy diagnostics and ADR-129 (BLOCKED)

**Scope:** `backend/agent/inference/diffusers_offline_sandbox.py`, macOS offline installer isolation boundary.

**Developer-provided diagnostic evidence (macOS 27.2.1 / Apple Silicon / CPython 3.14.6):**
- Deny-default profile with narrow `file-read* (subpath "/usr") (subpath "/System")`: aborts (shell reports exit 134; earlier subprocess evidence reported SIGABRT / -6).
- Diagnostic-only `file-read* (subpath "/")`: exit 0.
- Diagnostic-only unrestricted `file-read*`: exit 0.
- The narrow profile remains unusable on this host. The two broad-read probes are not acceptable production policies and were not added to source.

**Decision:** Keep the existing Seatbelt runner fail-closed. Do not relax filesystem reads or bypass network isolation. ADR-129 selects a dedicated no-network App Sandbox XPC service and inherited worker as the next implementation direction.

**Commands/tests for this architecture decision:** No repository tests, Ruff, compileall, signing, Xcode build, XPC launch or package execution were run by the assistant. The user-provided shell probes above are the only new validation evidence.

**Result:** Diagnostics reproduced the policy incompatibility; native replacement NOT IMPLEMENTED / NOT VALIDATED. Diffusers offline installation remains BLOCKED. No package install, Registry publication/activation or MPS inference is claimed.
## 2026-12-02 — ADR-080 CU-E isolated interrupted Session recovery (NOT RUN)

**Scope:** `backend/agent/computer_use/session_store.py`; `backend/tests/test_computer_use_session_store.py`.

**Implementation:** `recover_interrupted()` now wraps each enumerated Session's load, classification and recovery transition in an ordinary-Exception boundary. Failed candidates increment `rejected`, emit metadata-only Session ID/exception-type diagnostics, and do not prevent independent Sessions from recovering. BaseException remains uncaught. Directory enumeration remains a sweep-level boundary. No Tool Call or Operation replay is introduced.

**Regression source added:** one Session candidate is made unreadable while an independent interrupted Session remains recoverable; assertions cover the rejection count and both resulting states.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operations, Provider calls, Worker submissions or Computer Use operations were run, per explicit user instruction.

**Result:** NOT RUN. Test source was added but not executed. No PASS is claimed.

**Commits:** Source `2596c6d0f18427cf462d42f1bf0135d664791ffb`; regression `bc93a025d06fd19d4837a2a03ac6e66cd6663e7b`; import-order follow-up `fc500514e3b4d8cf4ed264eae28dfe88a35badb9`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-02 — ADR-080 CU-E Request/Session admission cancellation race fence (NOT RUN)

**Scope:** `backend/agent/core/request_state.py` — atomic initial Session admission boundary; `backend/agent/task_runner.py` — Task-level Session creation; `backend/tests/test_task_runner_computer_use_session_admission.py`.

**Implementation:** Session-store creation now executes through a RequestStateManager callback while the Request admission/cancellation lock is held. The callback requires an exact built-in Request dictionary, exact matching embedded Request ID, exact `created` lifecycle status and Computer Use enablement. If terminalization wins, Session creation is rejected; if Session persistence wins, the later terminal callback observes and reconciles it. TaskRunner reports terminal admission rejection without reopening or downgrading the terminal Request.

**Regression source added:** A deterministic threaded regression blocks Session persistence while terminalization attempts to enter, then asserts that terminalization waits and the terminal callback reconciles the persisted Session to `cancelled`. A second regression verifies that a Request terminalized before admission cannot create a Session.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operations, Provider calls, Worker submissions or Computer Use operations were run, per explicit user instruction.

**Result:** NOT RUN. Test source was added but not executed. No PASS is claimed.

**Commits:** RequestStateManager `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`; TaskRunner `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`; regression `483d4cf54df371f806ed8fe0e333e91458a308b7`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-02 — ADR-080 CU-E exact Task-level Session admission Request proof (NOT RUN)

**Scope:** `backend/agent/task_runner.py` — `TaskRunner._create_task_computer_use_session`; `backend/tests/test_task_runner_computer_use_session_admission.py`.

**Implementation:** Task-level Session admission now rejects non-exact Request dictionaries and Request IDs before identity comparison. It type-fences the embedded Request ID, Computer Use enablement, Conversation/Provider/Model bindings, Provider fingerprint, timezone-aware timestamp strings and the complete built-in Task postcondition manifest structure before constructing or persisting a Session. Request/Session deadlines remain bounded by the existing maximum Session lifetime.

**Regression source added:** Coverage for a custom Request mapping accessor, an equality-raising embedded Request identity, and a malformed Provider binding. Each case asserts that Session-store creation is not invoked.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operations, Provider calls, Worker submissions or Computer Use operations were run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source `2bee45fd2e97c1219f8197b2651f7547c9ded002`; regression `d0eb3b75b1fb02efeacaa9f8118c020706bc1eb`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-02 — Diffusers Seatbelt symlink follow-up validation (FAIL)

**Scope:** Developer-local macOS validation after commit `8bc785873`.

**Commands reported:** `python -m pytest tests/test_diffusers_offline_sandbox.py -q`; Ruff; compileall; `git diff --check`.

**Result:** Pytest **FAIL** — 2 failed, 11 passed, 1 warning. The macOS venv bootstrap still fails with `[Errno 1] Operation not permitted: '/opt/homebrew/opt/python@3.14/bin/python3.14'`. The new symlink-component unit test also failed because it did not account for macOS `/var` being a symlink to `/private/var`. Ruff reported `All checks passed!`; compileall and diff-check emitted no diagnostics in the supplied output.

**Remediation:** Updated the unit test to include the platform's `/var` symlink when present. This fixes the test expectation only; it does not resolve the Seatbelt venv bootstrap denial. No broader filesystem permissions or fallback were added.

**Status:** FAIL / remediation commit `df24e649a717a08f0e84ecaeb1b1722b9d039502`; macOS integration remains BLOCKED.

## 2026-12-02 — ADR-080 CU-E terminal cleanup exact Request state/status fences (NOT RUN)

**Scope:** `backend/agent/core/request_state.py` terminal cleanup retry and startup terminal reconciliation; `backend/tests/test_request_state_response_contract.py`.

**Implementation:** Terminal cleanup retry now rejects Request mapping subclasses and non-built-in lifecycle status values before field-driven comparisons or terminal membership checks. Startup reconciliation similarly requires exact built-in live Request dictionaries and exact built-in snapshot/live status strings before comparison. Invalid candidates do not reach the terminal callback; independent candidates continue and pending cleanup candidates remain pending.

**Regression source added:** Coverage for custom Request mapping accessors, equality-raising status values in cleanup retry, and equality-raising live status values during startup reconciliation.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operations, Worker/Provider calls, Session cleanup or E2E validation were run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source `0fc95e9fd15daf8d7eaa025e25bc83f5fa069ac5`; regression `ba95b107662247b52916aa81c36e52ca0c64f88d`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-02 — Diffusers Seatbelt Homebrew symlink metadata failure (FAIL)

**Scope:** Developer-local macOS run after fast-forwarding `main` to the revision containing the exact Homebrew BINDIR executable metadata grant.

**Commands reported:**
- `python -m pytest tests/test_diffusers_offline_sandbox.py -q`
- `ruff check agent/inference/diffusers_offline_sandbox.py tests/test_diffusers_offline_sandbox.py`
- `python -m compileall -q agent/inference/diffusers_offline_sandbox.py tests/test_diffusers_offline_sandbox.py`
- `git diff --check`

**Result:** Pytest **FAIL** — 1 failed, 11 passed, 1 warning. The macOS integration test's venv bootstrap returned 1 with `[Errno 1] Operation not permitted: '/opt/homebrew/opt/python@3.14/bin/python3.14'`. Ruff reported `All checks passed!`; compileall and diff-check emitted no diagnostics in the supplied terminal output.

**Diagnosis:** The exact BINDIR executable path crosses Homebrew symlink vnodes (the `opt/python@3.14` formula alias and `bin/python3.14` executable alias). The previous metadata grant constrained ancestor entries to vnode type DIRECTORY, so it did not authorize metadata lookup on those symlink vnodes. This is a diagnosis from the supplied path topology; the corrective change is pending local validation.

**Status:** FAIL / remediation committed; Diffusers Batch 3 remains PARTIAL/BLOCKED. No install, Registry activation or inference is claimed.

## 2026-12-02 — ADR-080 CU-E canonical terminal feedback handoff proof (NOT RUN)

**Scope:** `backend/agent/computer_use/operation_terminal_verification.py` and `backend/tests/test_computer_use_operation_terminal_verification.py`.

**Implementation:** All terminal Operation release call sites that have an authoritative terminal Operation snapshot now pass it into the Request-scope handoff guard. For a live `awaiting_computer_use` Request, the guard requires exact Operation identity/status, complete Session OperationVerified/Reconciled ledger proof for the same ID and outcome, and a persisted feedback projection that validates against the bound Session and exactly matches the canonical digest-bound projection rebuilt from the authoritative Operation. Missing Operation proof, empty/forged feedback, outcome drift and malformed ledger data fail closed without releasing Request Operation scope.

**Regression source added:** A positive canonical-feedback handoff case and negative empty-feedback / mismatched-outcome cases. Existing custom event-ledger rejection coverage remains.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Worker/Provider calls, read-only verifier calls, Computer Use operations or E2E validation were run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source `5f82dfa698838c6fbb158391e71d72441b2adc19`, `4bf3239df5c4494594a1f5c75af3cfd7ef8a0923`, `042d45604921dd27e94905eeab87c4720b112805`; regression `c71603c3b00a75d499342c21d7a6cb6d96274814`, `5b7d4b13ee7b86cc3a38189103b8fe57c1208214`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation evidence proof fence (NOT RUN)

**Scope:** `backend/agent/computer_use/session_lifecycle.py` terminal Operation reconciliation and `backend/tests/test_computer_use_task_session_lifecycle.py`.

**Implementation:** Reconciliation now builds the canonical Operation feedback projection against the bound Session before returning an already-terminal Session, appending/replaying lifecycle events or releasing the Operation fence. This validates terminal attestation fields/digest, declared success conditions and all verified Action outcomes/evidence references. Empty success/failure attestation dictionaries are rejected with SessionConflict before Session mutation.

**Regression source added:** A success/failure parameterized regression supplies a present-but-empty terminal attestation and asserts reconciliation rejects it while Session revision/status remain unchanged.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Worker/Provider calls, Computer Use operation or E2E validation was run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source 1e8347b9fece0e7ff5ed4c2037fcbfc6c9e20cd0; regression bb09bd260e9491d6fe39907da44fa08cf53137fc.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation replay outcome binding (NOT RUN)

**Scope:** backend/agent/computer_use/session_lifecycle.py::_has_durable_terminal_operation_event, its terminal Operation reconciliation caller, and backend/tests/test_computer_use_task_session_lifecycle.py.

**Implementation:** Durable Session replay proof now validates exact built-in Operation ID and terminal status fields for every OperationVerified/Reconciled entry. The matching Operation ID must carry the same succeeded/failed outcome as the authoritative terminal Operation snapshot. A mismatched outcome raises SessionConflict before Session replay can continue.

**Regression source added:** A positive matching-outcome case and a same-Operation/different-outcome rejection case; existing malformed-ledger calls now provide the expected outcome argument.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Worker/Provider calls, Computer Use operation or E2E validation was run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source b7b8c9fb7c336a3c4f981a4a81b20b6a382d7ac6; regression 23d87dd429ab55129930ed8a7334b77b5e02a27c.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers Seatbelt host-Python integration retry

- Developer-local command: `python -m pytest tests/test_diffusers_offline_sandbox.py -q`.
- Result: **FAIL** — 1 failed, 10 passed. The macOS integration test reported `returncode=71` and `sandbox-exec: execvp() ... host Python ... Operation not permitted`; this occurred before venv creation.
- Follow-up change adds explicit scoped `process-exec` authorization alongside the prior executable-mapping rules. This new change is not yet locally validated; Diffusers Batch 3 remains PARTIAL/BLOCKED.

Commits: 278438498cdb652e82889635d71516172bbb6519, 6dfd93d8f7b91bc5e8d812dfe13b74ac01c771c1, 7d56a1e11c6cae2ebd2686274d0c0714eda91eb2.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation proof and feedback handoff release fences (NOT RUN)

**Scope:** backend/agent/computer_use/operation_terminal_verification.py and backend/tests/test_computer_use_operation_terminal_verification.py.

**Implementation:** Added exact built-in identity/container checks for the terminal verification request, durable Operation, live Request and recovery Session snapshots, Action Ledger, Action parameters/postconditions, evidence metadata and the post-claim verifier envelope. The live Task feedback handoff now refuses to release the Request Operation scope unless an exact Session event ledger proves the matching OperationVerified/Reconciled feedback event. Missing/malformed handoff evidence no longer falls through to generic scope release.

**Regression source added:** Coverage for string-subclass request identity, custom Operation mapping accessors, custom Action Ledger containers, and custom Session event-ledger containers blocking scope release.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, read-only verifier call, Worker task, Provider call, Computer Use operation or E2E was performed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** Source d8eccc4f2e3b720fa7309383124248beea5998cb, 2f6b5c0cb8d4a48514d90f19bcbe197401612dd4, 8d5bd3c5c25aee1a80d05cd77ef5f7e5ad2a618b, a1667bcdc31a993f847d0dad3eb8f3617eb988a0; regression 6ced02e96ed5bb26eef0751677032d756fb15e43.

---
## 2026-12-01 — CPC-001 Batch 5 focused WebView bridge Flutter regression (PASS)

**Developer-reported command (run from `desktop/`):**
```bash
flutter test test/services/webview_bridge_service_test.dart
```

**Observed result:** Dependency resolution succeeded; Flutter reported 22 packages with newer versions incompatible with the current dependency constraints, with no upgrades performed. The focused test completed with `00:01 +46: All tests passed!` (46 tests passed, zero failures).

**Output diagnostics:** The run printed expected negative-path messages for retired interaction modes, missing test controllers, and a semantic marker mismatch case. The test process nevertheless completed successfully. These lines are recorded as test output, not independently classified as runtime defects.

**Evidence boundary:** This is developer-supplied local test output and was not re-executed by the assistant. It validates the focused `webview_bridge_service_test.dart` suite, including the newly added same-length prompt mutation rejection regression. It does NOT establish that the live ChatGPT outbound prompt mismatch is fixed. A repeated live macOS ChatGPT smoke with the new bounded comparison metadata is still required, along with the remaining Batch5 acceptance gates.

**Status:** Focused WebView bridge regression PASS (46 tests). CPC-001 Batch 5 remains ACTIVE; no closure is claimed.

---

## 2026-12-01 — CPC-001 Batch 5 ChatGPT outbound prompt mismatch reproduction (LIVE SMOKE FAIL; DIAGNOSTIC REFINEMENT NOT RUN)

**Scope:** Developer-reported macOS `flutter run -d macos` with the local Backend and ChatGPT WebView, Request `9bdcfadd-c6f6-4749-b8d7-edd428b5aa96`.

**Observed local runtime evidence:** Backend health returned HTTP 200; macOS app built and launched; ChatGPT WebView initialized and finished loading; controller/register endpoints returned HTTP 200; `CHATGPT JS BRIDGE SMOKE PASS`, `CHATGPT WEBKIT PREFLIGHT PASS`, and `CHATGPT NETWORK PROBE INSTALL PASS` were reported; the request entered sending and streaming. The outbound request verifier then logged:

```text
CHATGPT OUTBOUND PROMPT REJECTED request=9bdcfadd-c6f6-4749-b8d7-edd428b5aa96 status=mismatch body_length=2523 source=init_string parse=parsed expected_chars=1497 strings=21 longest_string_chars=1497
```

**Interpretation:** The actual POST body was read from `init.body` and parsed as JSON. At least one string had the same character length as the expected prompt, but no parsed string was exactly equal. This localizes the failure to strict content equality, not body-read failure or JSON parse failure. The evidence does not identify which character differs. Response admission correctly remained fail-closed; no successful Provider response was accepted.

**Diagnostic refinement committed:** Desktop now records same-length candidate count, best common-prefix/common-suffix lengths and first differing UTF-16 code-unit index. These are bounded metadata only; prompt/candidate text, JSON values, cookies and tokens are never logged. Exact equality remains mandatory. Added a regression assertion that a same-length prompt mutation is rejected.

**Other runtime signals in the supplied startup transcript:** repeated `REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH`, three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` records with `error_type=RuntimeError`, `COMPUTER_USE_FEEDBACK_RECOVERY_SESSION_BINDING_INVALID` with `SessionConflict`, and `Managed runtime release composition unavailable`. Their emitting tests/requests and lifecycle causes are not established by this transcript; they remain unresolved and are not classified as harmless or as proven causes of this ChatGPT mismatch.

**Validation status:** The developer supplied a live runtime transcript, not a Flutter test/analyze result. The updated focused Flutter test, full Desktop suite, `flutter analyze`, and a repeated live ChatGPT smoke using the new metadata have NOT RUN / are NOT PROVIDED. No PASS is claimed. CPC-001 Batch 5 remains ACTIVE.

**Commits on main:** diagnostic implementation `e06471f5da1ac18eac602039a3238e60f8afc42f`; same-length rejection regression `2a7278581b99f8a18f37cd9610641f19b64143df`; Desktop diagnostic contract `d3cd547c23d04cb6d6f9c393504926cd0e96c891`.

---

## 2026-12-01 — ADR-080 CU-E Request snapshot and claim reread proof fences (NOT RUN)

**Scope:** backend/agent/core/request_state.py::RequestStateManager.snapshot_requests, backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback, and their focused regression modules.

**Implementation:** Snapshot enumeration now requires exact built-in Request dictionaries and exact built-in lifecycle status strings before filtering. The post-rejection claim reread validates the exact Request snapshot and Request/claim identity field types before duplicate-dispatch classification. Malformed values fail closed without Worker submission or claim cleanup.

**Regression source added:** Coverage for a Request status value with hostile equality behavior and a feedback claim Operation identity with hostile equality behavior. Existing unreadable mapping-subclass coverage now asserts that the custom mapping is rejected at the container boundary.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Worker task execution, Provider calls, Computer Use operation or E2E was performed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** Source db1de0331808454ddb5c61b3355bee68aa029554, 2190f1c5239de301f781cd1503651a6fe4b78fc4; regression 3feec899bc3f4442278ab057a4d49e3141d3b709, 6909dd0ecdf1e7b3ca58d0412aefb7cb34aecf4a.

---
## 2026-12-01 — Diffusers Batch 3 offline installer regression validation (FOCUSED SOURCE/TEST PASS; INSTALLATION BLOCKED)

**Scope:** Batch 3 regression suite covering offline bundle candidate/verifier/sandbox/installer/store, Runtime Registry and manifest-v2 installer, Consent workflow/provider/API; sandbox executable allowlist hardening.

**Local command (developer-reported):**
```bash
python -m pytest \
  tests/test_diffusers_offline_bundle_candidate.py \
  tests/test_diffusers_offline_bundle_verifier.py \
  tests/test_diffusers_offline_sandbox.py \
  tests/test_diffusers_offline_runtime_installer.py \
  tests/test_runtime_registry.py \
  tests/test_runtime_manifest_v2_installer.py \
  tests/test_diffusers_offline_bundle_store.py \
  tests/test_runtime_consent_workflow.py \
  tests/test_runtime_consent_provider.py \
  tests/test_runtime_consent_api.py -q
```
**Result:** 181 passed, 2 warnings, 19 subtests passed in 1.43s. Warnings: AnyIO's pytest CallSpec2 deprecation and the intentional duplicate ZIP member warning emitted by the duplicate-member rejection test.

**Static commands (developer-reported):**```bash
ruff check agent/inference/diffusers_offline_sandbox.py tests/test_diffusers_offline_sandbox.py agent/inference/runtime_manifest_v2_installer.py
python -m compileall -q agent/inference/diffusers_offline_sandbox.py agent/inference/runtime_manifest_v2_installer.py tests/test_diffusers_offline_sandbox.py
git diff --check
```
**Result:** All checks passed; compileall and diff-check completed without reported diagnostics.

**Source/test commits:** sandbox executable hardening `a6a3344fa05c65b73d1f4d643220b0f511482e1e`; regression tests `bb67c5b88a6bef6a672e354abcb137d1b6714530`.

**Status:** FOCUSED LOCAL SOURCE/TEST VALIDATION PASS. Batch 3 remains PARTIAL/BLOCKED: target-host macOS Seatbelt preflight previously failed with SIGABRT (-6); no unsandboxed fallback is permitted. Human wheel-by-wheel security review and publisher identity/signature approval remain absent. Real offline installation, Registry publication/activation and MPS inference are not demonstrated. Desktop bundle-selection remains Batch 4.

---


## 2026-12-01 — ADR-080 CU-E exact feedback-ledger proof fence (NOT RUN)

**Scope:** `backend/agent/task_runner.py` central `resume_computer_use_feedback` ledger selection and `recover_pending_computer_use_feedback` startup scanning; `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation:** Exact built-in list/event/payload container checks precede selection. Candidate Operation IDs and event-specific status/decision/digest values are exact built-in strings before comparison. Matching feedback projections are exact built-in dictionaries; feedback outcome is checked before approval-rejection branch comparison. Startup recovery rejects malformed candidate proof and preserves scanning of independent candidates.

**Regression source:** Custom list/event/payload/feedback container cases; malformed complete-ledger cases; equality-raising feedback outcome case; startup custom-ledger rejection case.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Worker task dispatch, Tool/Action execution, Computer Use operation, macOS/TCC or E2E validation was run, per explicit user instruction.

**Evidence:** Source commits `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`; regression commits `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.

**Status:** NOT RUN. No PASS is claimed. ADR-080 CU-E remains PARTIAL.

---
## 2026-12-01 — Diffusers Batch 3 offline Consent/store/API integration (NOT RUN LOCALLY)

**Scope:** private digest-addressed bundle persistence; source-specific offline Runtime Consent identity/review serialization; exact archive re-resolution at decision time and before one-time approval consumption; managed offline installer dispatch; authenticated local review API; inactive Registry provenance response validation.

**Regression source added:** bundle-store import, symlink/replacement and bounded-capacity checks; offline identity and durable one-time approval round-trip; changed-archive review invalidation; provider revalidation and security-gate checks before approval consumption; API review and fail-closed approval-rejection checks.

**Validation:** NOT RUN locally after these changes. The developer-reported focused suite of 78 passed tests, 2 warnings and 15 subtests from the previous turn predates this Consent/store/API implementation and must not be applied to it. No pytest, Ruff, compileall or diff-check PASS is claimed for this change set. The known target-host Seatbelt preflight remains blocked with SIGABRT; no unsandboxed fallback, package execution or real installation is permitted.

**Security gate:** The offline review reports approval_ready=false and installable=false. Approve is rejected with DIFFUSERS_OFFLINE_SECURITY_REVIEW_REQUIRED; no approval record is persisted and the provider independently blocks before consuming any legacy/manually persisted offline approval. Human wheel review/security approval and a working deny-network isolation preflight are still absent.

**Status:** SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING; MANAGED INSTALLATION BLOCKED. Desktop bundle-selection flow remains Batch 4.
## 2026-12-01 — ADR-080 CU-E feedback-resume entry identity fence (NOT RUN)

**Scope:** `TaskRunner.resume_computer_use_feedback` public Request/Operation inputs and initial stored Request identity/status/Operation-scope fields.

**Regression source added:** Covers string-subclass Request and Operation inputs rejected before Request lookup, and a comparison-raising stored Request identity rejected without invoking custom equality or reading Session/event ledger.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Provider calls or Worker task execution was performed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** Source `e682f228a37ff629c7e212368669f6be5974c487`; regression `550bd78ef5665e0ce05e997d905b3e3592b94124`.

---

## 2026-12-01 — ADR-080 CU-E feedback-claim identity and Worker admission hardening (NOT RUN)

**Scope:** Exact built-in Request/Operation/digest identity at `release_operation_scope_and_prepare_computer_use_feedback`, `run_computer_use_feedback_dispatch_admission` and pre-queued `RequestWorker.submit`.

**Regression source added:** RequestStateManager cases inject equality-raising objects into stored Request identity, active Operation scope, feedback Operation ID and feedback digest fields, and assert rejection without invoking comparison or the Worker admission callback. RequestWorker coverage rejects string-subclass Request IDs, Operation IDs and digests before task creation.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Provider calls or Worker task execution was performed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** RequestStateManager source `6c7e1f7cffc68df47dcf2a8b4549293ebba69c93`; RequestWorker source `99a662132bbeea31341d0b96ddf72132887f1706`; RequestStateManager regressions `4558a86a290c839b7099dd45dc316a11cd81a8eb`; Worker regressions `84b47a63962b1026076d250fd2748afb4cd2c455`.

---

## 2026-12-01 — ADR-080 CU-E terminal identity comparison hardening (NOT RUN)

**Scope:** `RequestStateManager.reconcile_terminal_requests` and `retry_terminal_cleanup` exact identity fences.

**Regression source added:** Two cases inject an embedded identity object whose equality operators raise, then assert the identity is rejected without invoking those operators and that an independent terminal Request still reaches cleanup.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operation, Session callback integration or Provider continuation was executed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** Source `de777f92cdfd8794a8c4aa507a2d2292ec84a6d4`; regression `427e2c41f253fd03e0f9642d8a177dd3c6cbb583`.

---

## 2026-12-01 — ADR-080 CU-E built-in Request snapshot identity types (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened startup Request snapshot identity checks to require exact built-in string types for the Request-store key and embedded `request_id`. The embedded identity is type-checked before equality, preventing arbitrary objects or string subclasses from executing custom comparison behavior during recovery enumeration. Added regression source with a comparison-raising identity object. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `658badb07edca52a51bc6ce4e20036f9477ea2da`.
Regression commit: `a93bb159cfbf682235b62f386afd3ce9f909ac4b`.

---

## 2026-12-01 — ADR-080 CU-E unreadable durable feedback event isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Reverse event selection now has a per-ledger ordinary-Exception boundary around event/payload field reads. A dictionary-shaped entry that raises during field access returns `feedback_event_ledger_unavailable`, logs only Request ID and exception type, and cannot reach feedback validation or any claim/terminalization/Worker/Provider path.

**Regression authored:** `test_unreadable_feedback_event_fields_fail_closed` supplies an event mapping whose payload accessor raises and asserts the stable unavailable result, metadata-only diagnostic redaction and absence of downstream mutation/admission.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `5d68f0986cff58dac32054bb053419c150b7fe82`.
Regression commit: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`.

---

## 2026-12-01 — ADR-080 CU-E Request/Session binding and lifecycle snapshot isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Request/Session binding, deadline and idle-lifecycle field reads now share an ordinary-Exception boundary. Accessor failures return `feedback_binding_or_lifecycle_unavailable`, log only Request ID and exception type, and stop before event-ledger inspection or any downstream mutation/admission. Existing TypeError/ValueError validation and readable mismatch statuses are preserved.

**Regression authored:** `test_unreadable_session_lifecycle_fields_fail_closed_before_ledger_reads` supplies a Session mapping whose active-operation accessor raises and asserts the stable unavailable result, metadata-only diagnostic redaction, and absence of ledger/claim/terminalization/Worker work.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`.
Regression commit: `b98b5f9ef54705a2771b41a857f7b993520c323f`.

---

## 2026-12-01 — ADR-080 CU-E unreadable Request feedback-proof field isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Request ID, lifecycle status and Computer Use enablement reads from the returned Request mapping are now guarded independently of the storage lookup. An ordinary accessor exception returns `request_state_unavailable`, logs only Request ID and exception type, and stops before Session/event-ledger reads or any claim, terminalization, Worker or Provider work.

**Regression authored:** `test_unreadable_request_snapshot_fields_fail_closed_before_session_reads` supplies a Request mapping whose status accessor raises and asserts the stable failure status, metadata-only diagnostic redaction, and absence of all downstream reads and mutations.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `92c554fe441f3fb39852f76286739256f5f22f3e`.
Regression commit: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`.

---

## 2026-12-01 — ADR-080 CU-E startup feedback candidate extraction isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.recover_pending_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Request ID and Computer Use eligibility reads are now inside the per-candidate ordinary-Exception boundary. A malformed mapping that raises during candidate extraction increments the rejected counter once, emits only the bounded Request ID (or `unavailable`) and exception type, and does not stop independent candidates from being processed. No downstream side effect occurs for the rejected candidate.

**Regression authored:** `test_startup_candidate_extraction_failure_does_not_abort_independent_requests` supplies a mapping whose eligibility read raises, followed by a valid Request; it records the expected aggregate counters, metadata-only diagnostic, continuation of the valid candidate and absence of Worker submission for the isolated failure.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `11ca47a5df6bd88a5e25372cad92592f787e23b0`.
Regression commits: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`.

---

## 2026-12-01 — ADR-080 CU-E startup feedback snapshot enumeration failure isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.recover_pending_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** The initial Request snapshot enumeration is now guarded independently of the per-candidate loop. An ordinary enumeration exception produces the established aggregate result shape with `scanned=0` and `rejected=1`, logs only the stable event identifier, `request_id=unavailable`, and exception type, and returns before Session/Worker/Provider work.

**Regression authored:** `test_startup_snapshot_enumeration_failure_fails_closed` verifies aggregate counters, metadata-only diagnostic redaction, and absence of Session reads, central resume calls and Worker submission.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `11a60204ee48542f00a6707710e41e9578b0d920`.
Regression commit: `44d38b6a93a2f59a4aa84c398537eb073249e4b3`.

---

## 2026-12-01 — ADR-080 CU-E live startup recovery snapshot isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `RequestStateManager.recover_interrupted_requests`, its durable Computer Use completion-recovery helper, and `backend/tests/test_request_state_persistence.py`.

**Implementation evidence:** The live Request deep copy preceding the interrupted-failure transition is now isolated per candidate. An ordinary copy exception leaves that Request unchanged and the sweep continues. The durable completion-recovery helper also catches its live snapshot-copy exception and returns without changing Request state, preventing an unreadable candidate from being downgraded to an interrupted failure.

**Regression authored:**
- `test_live_recovery_snapshot_failure_does_not_abort_independent_requests`
- `test_live_completion_recovery_snapshot_failure_preserves_request_and_continues`

Both cases arrange for initial enumeration copying to succeed and the subsequent live-state copy to fail, then verify preservation of the affected Request, continuation of an independent Request, and metadata-only diagnostics.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `5a6e4569228c433d194b9699019bc4b4e2a5aa2b`.
Regression commit: `01d827292599ef16cbc377544418055fe9b094eb`.

---

## 2026-12-01 — ADR-080 CU-E startup terminal reconciliation isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `RequestStateManager.reconcile_terminal_requests` and its direct response-contract regression module.

**Implementation evidence:** Live Request identity is now checked against the exact store key under the admission lock. Per-candidate live-state deep-copy exceptions are caught independently, recorded with bounded metadata-only diagnostics, and retained in the in-process cleanup retry set. Other terminal Requests continue through the existing callback path, which remains outside the Request lock.

**Regression authored:** `backend/tests/test_request_state_response_contract.py::test_terminal_reconciliation_isolates_live_snapshot_failures` covers a Request becoming uncopyable after enumeration, live embedded-ID drift, continued reconciliation of a valid independent Request, pending retry retention, and diagnostic redaction.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `6135c41665c2e9fa3644a44be4139b5f29a3f8de`.
Regression commit: `1a67c046afcbf690b753c8d6136eecfdf9094ee4`.

---

## 2026-12-01 — CPC-001 Batch 3 Image-only Artifact Enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Image-generation-capable subset of the five cloud WebView Providers only: ChatGPT, Gemini, Copilot and Perplexity. Claude is excluded by its fixed code-owned profile. Local-model inference, routing, runtime, adapters and output paths are unchanged.

**Implementation:** Added a local image-only intent/capability predicate. Explicit image generation requests without an explicit text companion receive the `IMAGE_ONLY_ARTIFACT` prompt instruction. ProviderBridge now returns only opaque image asset markers for verified image-only output, includes typed `artifact: {type: "image", asset_ids: [...]}` metadata, and fails closed with `provider_image_artifact_unavailable` and an empty result when media is missing/unverifiable. Explicit text-companion requests retain text-plus-image behavior. Both execution and response-only paths share the same media transformation helper; response-only completion may be media-only with no Provider text. Raw media bytes, Provider URLs and unverified IDs remain excluded from transcript content.

**Regression source:** `backend/tests/test_provider_output_ingress.py` covers capability scoping across the four supported image providers, Claude/local exclusion, English/Persian text-companion intent, prompt instruction insertion, prose suppression, typed response metadata, media-only response envelopes, and fail-closed missing-media behavior. Existing request binding, capture-generation, size, MIME and cancellation checks remain in the ingress path.

**Local validation:** NOT YET REPORTED. Run focused pytest, targeted Ruff, compileall and diff-check locally. No PASS is claimed. Live WebView smoke/E2E remains deferred until all CPC batches are implemented.

**Implementation commits:** `540fdee77068597119225d4e36073b58fa7bf598`, `acb94c2356fe3ad618a37b484f9d8f2dae85802e`, `3ff371e164001b3731e6ba4c21df3f3017f82b8a`, `897b21e3df65c2299c228865cb527c6f7176c89c`, `b090fc45028941541c468bdab96ebd6aba47253f`, `fc00acb072e8b625f523c424a47f01a6e56b8408`, `bfb4d82066e256fb0a47008bd5d893033328ba44`, `c3e5211e8274d64a8f7898e654477512911c77fe`, `93503726cf5a5bddaa0edcf89d66d76c5b9e3029`. **Regression commits:** `4aad3f5c01c76b3e87ecb53520b13839ad3d2d82`, `23b0588976c8a76301d5e4e48f4179cdf949df28`, `523daeb511ec352b1b235ebec2beb8b29c46e1c2`, `58b68e52a230207723990f202a4aa2e479371bcb`, `a53de33d3809c3b5303fdce3bd578fc1b3374209`, `770d6c14447ebce87e3a5998f455a9c7d8827394`.

---

## 2026-12-01 — ADR-080 CU-E isolate terminal cleanup retry candidates (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.retry_terminal_cleanup now validates the live Request identity and terminal Computer Use eligibility under the admission lock, isolates each candidate's deep-copy failure, and continues retrying independent terminal Requests. Unreadable or identity-mismatched candidates remain pending; missing or no-longer-eligible Requests are removed from the pending set. Cleanup callbacks still receive isolated snapshots and execute outside the Request lock. Diagnostics contain only bounded Request identity and exception type/state type.

Source commit: `e6d21d0dcac4561dd998aab1efcc4f325103dbe3`.
Regression commit: `eb035fda66871af04815205bc29b7cd4820e9a62`.
Validation: NOT RUN by explicit user instruction. No tests, static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E preserve Request after uncertain Session completion recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the durable Session completion callback raises an ordinary exception, its commit outcome is treated as indeterminate rather than as a confirmed refusal. RequestStateManager now leaves that Request unchanged and continues recovering independent candidates. This prevents a possibly completed Session from being paired with an interrupted Request failure. Diagnostics remain limited to Request ID and exception type.

Source: `backend/agent/core/request_state.py` — commit `3aeaa26036e3cb6b3d71226e0b4b24148b2751be`.
Regression: `backend/tests/test_request_state_persistence.py` — commit `b045ae6b343133fd9a76d4860a114b170cb17d0c`.
Validation: NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — CPC-001 Batch 2 Strict Artifact Output Contract (FOCUSED LOCAL VALIDATION PASS)

**Scope:** Five bundled cloud WebView Providers only: ChatGPT, Claude, Gemini, Copilot and Perplexity. Local-model inference, routing, runtime, adapters and output paths are explicitly out of scope.

**Implementation:** Extended the local artifact contract with cloud-scoped CSV and XML recognition/validation while preserving the pre-existing JSON/Python behavior. CSV requires strict parsing and a rectangular row shape; XML requires one well-formed document and rejects DOCTYPE/ENTITY declarations. A matching outer format fence is normalized; mismatched fences, malformed content and surrounding prose fail closed. ProviderBridge passes the selected Provider ID to the resolver for both execution and response-only prompts/validation. Cloud strict artifact responses suppress parser-derived Action proposals; no Action is authorized or executed by this change.

**Regression source:** `backend/tests/test_provider_output_contract.py` now covers cloud-only format resolution, local-provider text fallback, CSV/XML validity and rejection, BOM/fence normalization, and ProviderBridge success/failure behavior. The existing JSON/Python cases remain.

**Developer-reported local validation (macOS, Python 3.14.6):** `pytest tests/test_provider_output_contract.py` — **23 passed**, with one `PytestRemovedIn10Warning` emitted by the installed AnyIO pytest plugin (`CallSpec2` deprecation). Targeted `ruff check` — **All checks passed!** Targeted `python -m compileall -q` — completed without diagnostics. These results validate the focused Batch 2 contract suite and the three listed modules. `git diff --check` was not reported. Live WebView smoke/E2E remains deferred until all CPC batches are implemented, as requested. Batch 2 focused automated validation is PASS; this is not integrated WebView acceptance.

**Implementation commits:** `047cf7675753ebcd93bb14a12691ff4e26a9f795`, `addb02673566b808164661b83df9c991d464538a`, `23cda601b746efbfd2f34c94085d4a919fe329a0`, `66851e38a3bcdcca6e47153366e0ebbe17190c64`. **Regression commits:** `fceeac26f64c47db55e973c9c8b05a8a078105f6`, `e9fab57b570bb2be996314daaff6122ff2ae5ea1`, `fb8a65d22b01d2ef617fa539f0e25dff8727a40f`, `1deea628baf0a6777befc739123ec80bfdb46b78`, `9a1b2a4728a0932687f8cb1ff01c1ee9aa2d4c0d`.

---

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 focused local validation PASS

**Scope:** `backend/agent/inference/diffusers_offline_bundle_builder.py`, `backend/scripts/prepare_diffusers_macos_wheelhouse.py`, and the focused builder/wheelhouse tests together with the Batch 1 manifest contract tests.

**Developer-reported local results (macOS Apple Silicon, CPython 3.14.6):**
- Focused pytest: **31 passed, 1 AnyIO/PytestRemovedIn10Warning, 4 subtests passed**.
- Ruff initially found four import/unused-import issues; `ruff check --fix` fixed all four. Follow-up `ruff check`: **All checks passed!**
- Targeted `compileall` completed without diagnostics.- Repository-root `git diff --check` completed without diagnostics in the preceding correctly located run.

The four Ruff cleanups (two import orderings and two unused-import/pragma removals) are synchronized in source. The AnyIO warning is a dependency deprecation warning and did not fail the tests.

**Status:** Batch 2 focused source validation PASS. Actual target-host bundle build remains NOT RUN. This evidence does not establish a real 49-wheel archive, installation, sandbox isolation, provenance approval, publisher identity, signature, security approval, Runtime activation or MPS/inference success.

---

## 2026-12-01 — CPC-001 Batch 1: user-reported Flutter compile failure and source fix

**Observed result:** The four focused Flutter test files did not load because `webview_bridge_service.dart` declared `Object? result` for the JavaScript submission return and later declared `final result = <String, dynamic>` in the same function scope. This also caused inferred `Object` map-indexing and return-type errors at the later declaration.

**Source fix committed:** Renamed the JavaScript submission variable and its three subsequent reads to `submissionResult`; retained the final response map name and behavior. Commit: `f93fe0859635eaad4898c553797b2d5d0653bdde`.

**Status:** FIX COMMITTED; focused Flutter tests, formatter, and analyzer have NOT YET BEEN rerun. No PASS is claimed. Local-model source and runtime paths were not changed.

---

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 (LOCAL VALIDATION NOT RUN)

**Scope:** `backend/agent/inference/diffusers_offline_bundle_builder.py`, `backend/scripts/prepare_diffusers_macos_wheelhouse.py`, and focused builder tests.

**Implementation:** Added v1 release ZIP generation using the existing resolver output, lock file and wheel acquisition. The archive layout is exactly `manifest.json`, `requirements.lock.txt`, and `wheels/<wheel filename>`. The builder writes a detached archive SHA-256 sidecar and reopens the ZIP to validate exact unique members, file types, manifest schema/fingerprint, lock identity and every wheel's size/SHA-256. Existing wheelhouse archive and audit artifacts remain intact. Removed the builder's optional unsandboxed package install/import smoke path; the builder now never executes downloaded wheel code. Installability, provenance approval, publisher identity, signature, security approval and Runtime activation remain false/not established.

**Tests authored:** `backend/tests/test_diffusers_offline_bundle_builder.py` covers round trip, exact member set, deterministic archive bytes, missing/extra/corrupt wheel, lock drift, dependency closure failure and archive-member rejection. Existing builder tests were adjusted to remove the deleted install-smoke helper.

**Local commands:** NOT RUN in this environment. Developer-local pytest, Ruff, compileall and `git diff --check` are pending. A real target-host build against the user's 49-wheel archive is also pending; no output bundle was produced in this implementation session.

**Result:** SOURCE + TESTS COMMITTED / LOCAL VALIDATION NOT RUN / BUNDLE BUILD NOT RUN. No PASS is claimed.

Source commit: `9b51171c4a78f36145a608f362eba4a842f95489`; archive-validation follow-up commit: `912a59dfd822e71f5d4cdcbf925ebd372c91399b`.

## 2026-12-01 — CPC-001 Batch 1 Desktop Cloud Provider Legacy Isolation (VALIDATION PENDING)

**Scope:** Desktop cloud WebView bridge interaction boundary and regression tests only. Target IDs: `chatgpt(_web)`, `claude(_web)`, `gemini(_web)`, `copilot(_web)`, `perplexity(_web)`.

**Implementation:** Removed the obsolete ChatGPT fresh-conversation reset state and classifier/answer reset sequence. Added Provider-scoped mode enforcement: target cloud Providers accept `execution` and explicit `planning`; `semantic_admission`, `chat`, and `question` are rejected before controller lookup. Non-target WebView consumers retain the existing mode vocabulary. Regression source covers the target cloud allowlist, retired-mode rejection, planning preservation and non-target compatibility.

**Developer-reported local validation:**
- Focused Flutter suite (`bridge_server_test.dart`, `webview_bridge_service_test.dart`, `webview_bridge_service_lifecycle_test.dart`, `webview_bridge_service_semantic_extraction_test.dart`) — **143 tests passed**.
- `flutter analyze` — completed; **140 issues, all reported as `info`** in the supplied second run. No `error` or `warning` diagnostics appeared in that run. The earlier analyzer run had compile errors in `conversation_timeline.dart`; the second supplied run no longer reports them. The analyzer output is user-reported evidence, not independently executed here.
- `dart format --set-exit-if-changed` — NOT YET REPORTED.
- Live macOS WebView smoke for the five Providers — NOT YET REPORTED.

**Local-model isolation:** No local inference, local routing, model runtime, Ollama, llama.cpp, Diffusers, local multimodal, inventory or adapter source files were changed. No local-model runtime validation was executed; no runtime PASS is claimed.

**Status:** SOURCE + REGRESSION AUTHORING; LOCAL VALIDATION PENDING. No PASS is claimed. See [CPC-001](../protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md).

---

## 2026-12-01 — Diffusers Offline Release Bundle Contract / Batch 1 local validation PASS

**Scope:** `backend/agent/inference/diffusers_offline_bundle_contract.py` and `backend/tests/test_diffusers_offline_bundle_contract.py`.

**Developer-reported local commands (run from `backend` unless noted):**
- `python -m pytest tests/test_diffusers_offline_bundle_contract.py -q` — **13 passed, 1 warning, 4 subtests passed** (0.12s). The sole warning is AnyIO's `PytestRemovedIn10Warning` for the `CallSpec2` alias.
- `ruff check agent/inference/diffusers_offline_bundle_contract.py tests/test_diffusers_offline_bundle_contract.py` — **All checks passed**.
- `python -m compileall -q agent/inference/diffusers_offline_bundle_contract.py` — completed with no diagnostics.
- `git diff --check` (from repository root) — completed with no diagnostics.

**Result:** Focused Batch 1 contract tests and the reported static checks PASS on the developer's local checkout.

**Evidence boundary:** This validates the manifest/contract implementation and its focused tests only. It does not validate bundle creation, archive byte verification, wheel installation, package imports, sandbox operation, managed Runtime publication, MPS inference, CogVideoX, publisher identity, signature, security approval or runtime activation. Existing installability, publisher identity, signed, security-approved and runtime-activation flags remain false; the macOS sandbox blocker is unchanged.

**Status:** BATCH 1 CONTRACT + FOCUSED LOCAL VALIDATION PASS / OFFLINE INSTALLATION NOT VERIFIED. Results are developer-reported; no independent execution was performed by this assistant.

---

## 2026-12-01 — ADR-080 CU-E Request snapshot recovery isolation (VALIDATION NOT RUN)

**Scope:** `backend/agent/core/request_state.py` and `backend/tests/test_request_state_response_contract.py`.

**Implementation:** Request snapshot enumeration now isolates ordinary per-candidate copy failures under the admission lock, logs metadata only, skips the unreadable record without mutation, and continues returning valid independent snapshots. One regression test was added.

**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Evidence:** Source commits `d7af1f734465c1515b1d250ad6492b2d09dbacf9` and `70f7f2f90e5706ce980dd046baea2582b897f016` (bounded diagnostic identity); regression commit `7d2ffdd317e4029687a7b236b8b27323d4e35ef4`.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E post-Worker refusal proof and claim cleanup hardening (VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation:** Added fail-closed handling for the post-Worker Session-guard rejection Request proof read, exact Request identity verification for terminalization reporting, and explicit handling of false/exceptional exact feedback-claim cleanup results. Added three regression test cases covering those boundaries.

**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Evidence:** Source commit `f9d803463e76f467323a8f354d9c83c47547dae1`; regression commit `5ff4335b9e69afe28545627492e9d1e8b7437f77`.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed when feedback claim state cannot be re-read (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the atomic feedback-claim transition reports that it did not commit, TaskRunner must re-read the durable Request to distinguish a matching already-dispatched claim from a rejected/mismatched transition. That secondary RequestStateManager.get is now guarded: ordinary read exceptions return feedback_claim_state_unavailable, with logs limited to Request ID and exception type. No Worker submission or claim cleanup is attempted when the durable claim state cannot be established.

Source commit: 023b5f986df751b8219e87b498445d7b12d07769.
Regression commit: b8ba5393ff79318ef4042ca2050fa5e1773578ee.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Computer Use focused regression suite green; final Ruff cleanup committed (SOURCE + USER-REPORTED TEST PASS; RUFF RETEST PENDING)

Developer-reported validation against the current `main` before the latest lint-only cleanup:
- Focused pytest command covering 19 Backend test modules: **185 passed, 25 subtests passed, 1 warning** (2.88s). The previous ambiguous queue-submission recovery failure is resolved.
- The sole warning is AnyIO's pytest deprecation warning for the `CallSpec2` alias.
- Ruff on the same seven source/test files reported five findings: two now-redundant BLE001 suppressions in TaskRunner and three unused local `timezone` imports in the Computer Use operation API tests.

Final lint cleanup on `main`:
- Removed the two unused `noqa: BLE001` annotations while retaining the broad exception boundaries.
- Removed the three unused local `timezone` imports; the tests already use the module's `UTC` alias.
- TaskRunner cleanup commit: `d4fb3823e0b6e8cacda6baea630bcbb04f7e5e46`.
- Computer Use API test cleanup commit: `d18dc39675b01621d09808b5138ec1b1e903bcb2`.

Validation status: **FOCUSED PYTEST PASS (user-reported); RUFF RETEST PENDING**. The latest lint-only edits have not yet been rechecked locally. The broader Backend suite remains unvalidated after this correction batch; no broader-suite PASS is claimed.

---

## 2026-12-01 — Computer Use feedback ambiguous queue-submission regression follow-up (SOURCE + TEST CORRECTIONS; RETEST PENDING)

Developer-local focused validation after the preceding correction batch:
- Focused pytest command covering 19 Backend test modules: **1 failed, 184 passed, 25 subtests passed, 1 warning** (3.01s).
- Sole failure: `test_keeps_claim_when_queue_submission_raises_ambiguously`. The test's mocked SessionStore returned a generic Mock for the in-lock `get(session_id)` re-read, so the production admission guard correctly refused to claim and never reached the configured Worker exception. The fixture now returns the same durable Session snapshot from both `find_by_request` and `get`.
- Ruff command over seven touched source/test files: **21 findings**. Findings were eight BLE001 exception-boundary annotations in TaskRunner, import ordering/UTC alias issues in Computer Use API tests, and import ordering in Provider execution integration tests. Added narrow BLE001 suppressions with rationale at the TaskRunner durable storage/feedback boundaries and corrected the reported test style issues.

Correction commits:
- TaskRunner exception-boundary rationale: `21edec3d076b0fce417ffcc4b38b9f2d5cea9535`
- Feedback retry test SessionStore fixture: `96e7b84597977e1b3b9bddb3c3022e2c10d73be5`
- Computer Use API test imports/UTC: `19badc79ecae73205e33362901f5fd5efa19abdf`
- Provider integration test imports: `a4afc2229c4e3e94f42f615650b741f9fb77f0e9`

Validation status: **RETEST PENDING**. The only reported pytest failure has a fixture-level cause and is corrected in source, but neither the focused pytest suite nor Ruff has been rerun against these commits. No PASS is claimed. The broader Backend suite remains unvalidated after these changes.

---

## 2026-12-01 — ADR-080 CU-E fail closed when Request proof lookup fails (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now normalizes ordinary exceptions from RequestStateManager.get to request_state_unavailable. It logs only Request ID and exception type and performs no Session snapshot/event-ledger reads, Request claim/terminalization, Worker registration or Provider continuation after the Request proof lookup fails.

Source commit: 1e02af3139406ce9d455044342c61cd7df810d07.
Regression commit: 3caf5ce8762e25398b555bcc7f724235aa927ee2.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Computer Use feedback / RequestWorker / ExecutionEngine regression batch (FAIL; CORRECTIONS COMMITTED; RETEST PENDING)

Developer-reported command: a focused multi-file `pytest -q` run covering:
- `tests/test_task_runner_computer_use_feedback_recovery.py`
- `tests/test_request_worker.py`
- `tests/test_request_worker_task_completion_preparation.py`
- `tests/test_semantic_nlu_diagnostics.py`
- `tests/test_software_factory_e2e_composition.py`
- `tests/test_software_factory_mission_completion.py`
- `tests/test_software_factory_mission_e2e_composition.py`
- `tests/test_software_factory_provider_execution.py`
- `tests/test_execution_engine_response_only.py`
- `tests/test_execution_engine_provider_failure_lifecycle.py`
- `tests/test_execution_engine_provider_request_identity_contract.py`
- `tests/test_execution_engine_multi_provider.py`
- `tests/test_execution_flow.py`
- `tests/test_provider_action_validation_e2e.py`
- `tests/test_provider_execution_integration.py`
- `tests/test_operation_feedback.py`
- `tests/test_computer_use_operation_api.py`
- `tests/test_request_state_response_contract.py`
- `tests/test_provider_tool_adapter_bindings.py`

Reported result: **15 failed, 169 passed, 25 subtests passed, 1 warning** (3.04s). The failures were 11 in TaskRunner feedback recovery, one RequestWorker feedback-claim admission test, one ExecutionEngine request-identity test, one Provider action integration test and one Computer Use approval API test. Reported failure details are retained in the conversation transcript; no unreported test result is inferred.

Developer-reported Ruff result from the same validation cycle: **34 errors**, including I001, SIM117 and RUF059 findings across several test modules. The affected TaskRunner and RequestWorker regression files were corrected for their reported Ruff findings. Unrelated software-factory and request-state test lint findings remain outside this bounded code batch and must be handled separately if full-repository Ruff cleanliness is required.

Remediation on `main`:
- Corrected TaskRunner's comparison against the actual `feedback_dispatch_claim_transition_rejected` status so it re-reads the durable Request claim and classifies an exact duplicate as already-dispatched or a mismatched claim as rejected.
- Wrapped the TaskRunner recovery method with an AsyncMock spy in tests instead of asserting mock APIs on a bound method; isolated recovery-loop dispatch tests from resume-path validation; corrected the compact JSON assertion and configured the ambiguous queue-submission transition fixture.
- Updated the RequestWorker test to use a fresh Request for the accepted-dispatch case after verifying that a missing session guard terminalizes the rejected Request.
- Forced the two affected ExecutionEngine tests through the Provider execution route using an explicit execution intent, avoiding the local response-only admission path.
- Added the missing immutable conversation binding to the approval API test fixture.
- Corrected reported SIM117/import-order/unused-binding findings in the touched TaskRunner and RequestWorker test modules.

Commits: `a82fb05b20c7535fda999b864503f3e1a84810df`, `28543577d8709765091da937143b5b6aa7e8ded8`, `62f7d55e961bea8652fd067c309c0fe7695e89ef`, `4bf17a711831f0a6da990f2cc70c843c828bc7f4`, `502bab5e9faed8459be2e65aced06198703ef432`, `0269957a74c7a202652eb61eb9b097324288e0cb`, `d5a3d1c117ce3f51e325d730ec52c8999a254288`, `136f185b2431062c82bdaf221581a4c67c06d91c`. RequestState test lint follow-up: `a1c67c51b4d539fe7cd673893120d64199281a63`.

Validation status: **RETEST PENDING**. The reported initial run remains FAIL; corrected pytest and focused Ruff results have not yet been supplied. No PASS is claimed.

---

## 2026-12-01 — Diffusers offline-validator test import ordering

Developer-local validation on the preceding revision: 11 passed with one AnyIO/Pytest deprecation warning; Ruff reported one I001 import-order issue in `backend/tests/test_diffusers_offline_install_validation.py`; compileall and `git diff --check` emitted no diagnostics. Corrected the import order only in commit `389df75c8186246b9bce3546d62a6fce10df8842`. Retest of Ruff, focused pytest, compileall, diff-check and the actual wheelhouse command is pending. No offline-install PASS is claimed.

---

## 2026-12-01 — Diffusers sandbox SIGABRT isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer evidence on the previous `main` revision:

- Actual command: `python scripts/validate_diffusers_offline_install.py --archive artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip --wheelhouse-audit artifacts/diffusers-macos-arm64-cp314-build1/wheelhouse-audit.json --output artifacts/diffusers-macos-arm64-cp314-build1/offline-install-validation.json --acknowledge-unreviewed-wheel-execution`.
- Result: `offline_install_command_failed: sandboxed subprocess exited with status -6 and produced no diagnostic output`.
- Interpretation: status -6 is consistent with SIGABRT, but the prior single pip invocation did not identify whether the abort occurred at sandbox/Python startup or while processing a particular wheel.

Correction on `main`: added a sandboxed Python/pip preflight; split pip installation into one subprocess per wheel; enabled Python faulthandler/unbuffered output; and added bounded diagnostics containing stage, wheel filename, executable, exit status and signal. Added focused unit tests for SIGABRT mapping and output bounds.

Source commit: `f6eb9407808e1dd3b4137baa8da02e1a861e2f82`. Test commit: `c4d2116dbd139f2d52d0f5cecb196f5ed7ffc6a2`.

Validation status: developer-local focused tests, Ruff, compileall, diff-check and real wheelhouse retry are pending. No offline installation, MPS, CogVideoX import, video export, security approval, installability or Runtime activation PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E validate identity before clearing a refused feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.clear_computer_use_feedback_preparation now validates Request ID as a non-empty string and Operation ID as exactly 32 lowercase hexadecimal characters before entering the admission lock or performing dictionary lookup. It also confirms the stored Request ID matches the lookup key. Invalid identities return False without mutating or persisting Request state. This closes the lower-level cleanup API boundary independently of TaskRunner's earlier input validation and keeps stale/refused-dispatch cleanup bound to the exact Operation ID + feedback digest tuple.

Source commit: 155486f91133458df87a3be2f34c9eb04b03e35d.
Regression commit: 740a5d856e5fe93823b8c4398d40aecd5510b2e8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers validator Ruff boundary correction

Developer evidence on main before this correction: focused pytest 9 passed with one AnyIO/Pytest deprecation warning; Ruff reported one BLE001 issue at the CLI exception boundary. The boundary intentionally catches unexpected exceptions so the CLI can emit sanitized, bounded diagnostics instead of an unhandled traceback. Added a narrow BLE001 suppression with an explanatory comment. Retest with Ruff, compileall, git diff --check and the actual wheelhouse command is pending. No offline installation PASS is claimed.

---

## 2026-12-01 — Diffusers offline validator diagnostic follow-up (VALIDATION PENDING)

Developer-local evidence on the current main revision before this correction:

- Focused tests: 8 passed, 1 unrelated AnyIO/Pytest deprecation warning.
- Targeted Ruff: All checks passed.
- Targeted compileall and git diff --check emitted no diagnostics.
- Actual 49-wheel validation still printed only `offline_install_command_failed`; no subprocess cause was visible.

Correction on main: an empty subprocess log now reports the sandbox process exit status. The CLI now retains bounded, sanitized diagnostics for both typed validator errors and unexpected ordinary exceptions, redacting user paths and URLs. Added a regression for unexpected exception sanitization.

Status: source/test correction committed; developer-local pytest, Ruff, compileall, diff-check and real wheelhouse retry are pending. No install PASS, MPS PASS, CogVideoX import PASS, video-export PASS, security approval, installability or Runtime activation is claimed.

---

## 2026-12-01 — ADR-080 CU-E validate Request ID before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)
TaskRunner.resume_computer_use_feedback now rejects a missing, non-string, whitespace-only or over-256-character Request ID before RequestStateManager or SessionStore access. This prevents malformed/unhashable identifiers from reaching dictionary-backed Request lookup or adapter calls. The accepted bound matches the existing Task-level Computer Use Request registration contract. Regression source verifies invalid inputs produce invalid_request_id with no Request/Session reads, claim mutation or Worker submission.

Source commit: 2f8624cc695686176f3e9748acbcca2e95622d49.
Regression commit: 71591e895f110cd551e915ae6d487757113fb435.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Backend full-suite collection blocker and source correction

Developer-local evidence on the pre-correction checkout:

- Command: `pytest -q` (from `backend`).
- Result: collection stopped with one `IndentationError` in `tests/test_task_runner_computer_use_feedback_recovery.py:94`; no full-suite tests ran.
- The source inspection found two over-indented fixture assignments in that test module (lines 94 and 704). Both were corrected on `main` in source commit `907366aad6ad525597d13cb3f8a6f6a16d6e121c`.

Validation status: **RETEST PENDING**. The reported failure is evidence for the old checkout only. No syntax, focused test, or full Backend PASS is claimed for the corrected revision. The previously reported Provider-focused suite remains 91 passed, 1 dependency deprecation warning, and 22 subtests passed; it did not cover collection of the entire Backend suite.

---

## 2026-12-01 — ADR-080 CU-E reject malformed Operation IDs before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now requires the canonical lowercase 32-character hexadecimal Operation ID before reading Request state, Session snapshots or the durable event ledger. Invalid, missing, uppercase, short, long or non-hex identifiers return the stable invalid_operation_id result with no Request/Session/Worker side effects. This keeps malformed identifiers outside the durable feedback-proof and retry-classification path.

Source commit: 5e2aa9c3d1df17aabe74f45eede60a9eb16774fa.
Regression source commit: 57ef8c7ef75c554360caa51a00caa388f3406ed8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Provider output contract local retest evidence

Developer-local results received after the ProviderBridge fixture correction:

- `pytest -q tests/test_provider_bridge.py`: 30 passed.
- `pytest -q tests/test_provider_output_contract.py`: 14 passed.
- Targeted Ruff check: one remaining `I001` import-spacing finding in `backend/agent/execution/provider_output_contract.py`; ProviderBridge and the test file produced no findings.
- Follow-up source-only formatting correction committed to `main` as `89394f452e8e9280d00d3b7dc43c0b9f284059b9`.

Validation status: the two reported pytest suites are PASS on the developer's local checkout before the formatting-only follow-up. Ruff after the follow-up is PENDING. No full Backend suite, Flutter/Desktop suite, or live Provider E2E is claimed.

---

## 2026-12-01 — Provider strict-format execution regression follow-up

Developer-local evidence received before the fixture correction:

- `pytest -q tests/test_provider_output_contract.py`: 14 passed.
- `pytest -q tests/test_provider_bridge.py`: 28 passed, 1 failed. The failing test requested Python source, but the shared MockProvider fixture returned its unrelated `create file test.txt` response; ProviderBridge correctly rejected that non-Python output with `provider_output_contract_violation`.
- `pytest -q tests/test_provider_output_ingress.py`: 13 passed.
- `pytest -q tests/test_provider_capabilities.py tests/test_capability_profile_registry.py tests/test_provider_tool_capability_profile_resolver.py tests/test_provider_tool_capabilities.py`: 34 passed, 22 subtests passed.
- Targeted Ruff initially reported two import-format findings; developer ran `ruff check --fix`, then the same targeted Ruff check reported `All checks passed!`.

Follow-up committed to `main`: the execution mock now returns valid Python for the explicit Python-source prompt, and a negative execution regression asserts malformed Python fails closed. Ruff import formatting was synchronized in the repository.

Validation status: **FOLLOW-UP RETEST PENDING**. The pre-fix failure remains recorded as FAIL; none of the above results is represented as post-fix evidence. The authoring environment did not execute local tests. Re-run the focused ProviderBridge test, the output-contract tests and targeted Ruff on the updated local checkout before acceptance.

---

## 2026-12-01 — CPC-001 Batch 4 source-level WebView capture preflight

Source changes committed:
- `desktop/lib/services/webview_bridge_service.dart`: `45f1affa45900d1e3d719e392138d6f1f132a35d`.
- `desktop/test/services/webview_bridge_service_test.dart`: `86d8aad29d879f1bae5202e2933173ca45a0ed8a`.
- `desktop/test/chat_image_asset_service_test.dart`: `01487cb8104a9a740eb7403972ab017c46394aa2`.
- `backend/tests/test_chat_asset_api.py`: `7d49376a6e35cf8f3273adfa0eb66a3509f9bfaf`.

Regression source covers exact Provider host mapping and suffix rejection, Request ID/capture-generation/image-count metadata validation, all four image-capable Providers' short and canonical IDs, and Backend response correlation mismatches. Developer reported the first focused Flutter run failed at compile time: nullable `metadata` was dereferenced after a custom boolean validator, so Dart could not promote the nullable local (three diagnostics at former lines 400, 402 and 461). Fixed by introducing a checked non-null local `captureMetadata` and using it for subsequent reads; source fix commit `9e283f2da7dd3a87be2eff5f07308acc4438de66`. Focused Flutter rerun, Backend tests, Dart analysis, and live WebView E2E remain pending. Live testing remains deferred until all CPC batches are implemented; Batch 4 remains PARTIAL and no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E exact-digest feedback-claim refusal cleanup

A refused pre-queued Worker submission may release only the exact durable feedback claim whose Operation ID and feedback digest were submitted. A stale refusal carrying the same Operation ID but a different digest can no longer clear a newer claim. RequestStateManager validates the supplied SHA-256 digest and compares it under the admission lock; TaskRunner passes the digest from the validated feedback projection. Regression source verifies that a mismatched digest preserves the queued claim and the exact digest clears it after a known refusal.

Source: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`. Regression: `backend/tests/test_request_state_persistence.py`.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E sanitize pre-registration Worker failure details (SOURCE + REGRESSION; VALIDATION NOT RUN)

When local RequestWorker task creation fails before feedback continuation registration, the CU-E path now persists a stable generic failure reason instead of interpolating exception text into the durable Request response. It logs only Request ID and exception type. Ordinary non-CU Request submission failure behavior is unchanged; uncertain outcomes after task registration continue to preserve the durable at-most-once claim.

Source: 1c6a8e5655726a5b57441767bb5d4212c67b8f77; regression: 4b74ef459a9811b920e212da5570f4c131bd9581. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E running feedback-claim restart classification (SOURCE + REGRESSION; VALIDATION NOT RUN)

A feedback claim remains durable while its accepted RequestWorker continuation moves the parent Request from queued to running. Restart recovery now gives both queued and running Requests the explicit computer_use_feedback_dispatch_interrupted failure reason when the exact feedback claim metadata is structurally valid. The Operation ID and digest remain preserved; no feedback replay is attempted. Malformed claims retain generic restart classification.

Source: 23444bd01a21b7de76373562c7c50cefbc9a2eb8; regression: 6a872bdf89ec7ba4b97293014e2dc580698797b8. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — Provider strict output-format contract (SOURCE + REGRESSION; NOT RUN)

Scope:
- Added a local, conservative output-contract resolver for explicit JSON-only and Python-source requests.
- Added matching format instructions to the shared ProviderBridge prompt used by ordinary execution and response-only generation.
- Added strict final-response validation: JSON parsing rejects duplicate object keys and non-standard NaN/Infinity constants; Python AST parsing validates source syntax. One complete matching outer Markdown fence may be removed.
- Invalid strict-format responses fail closed with `provider_output_contract_violation`.
- Added regression source in `backend/tests/test_provider_output_contract.py`.
- Text/document/translation formats other than JSON and Python remain prompt-enforced only; image output remains governed by ADR-127.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Desktop Flutter / WebView / provider-host validation: NOT RUN.
- Live provider E2E: NOT RUN.
- Source inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN.

---

## 2026-12-01 — ADR-080 CU-E startup recovery owner-binding fence (SOURCE + REGRESSION; NOT RUN)

Scope:
- Startup recovery now validates the immutable Request/Session binding before using the Session ID for event-ledger access.
- A mismatch or ordinary validator exception logs only Request ID and exception type, increments the per-Request rejected count, and skips both list_events and resume_computer_use_feedback.
- Recovery continues processing other Requests; the central resume path retains its independent proof checks.
- Regression source covers a Session whose Request ID differs from the recovered Request and asserts zero ledger reads and zero resume attempts.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Provider/network / Computer Use operation / Desktop / E2E: NOT RUN.
- Source and regression-code inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E terminal Session guard adapter exception (SOURCE + REGRESSION; NOT RUN)

Scope:
- Expanded the Request-locked terminal feedback Session guard from a fixed exception tuple to every ordinary `Exception` raised during exact Session re-read, identity/lifecycle validation or deadline parsing.
- Added metadata-only diagnostics containing Request ID and exception type; exception messages and tracebacks are not emitted.
- A failed guard returns false, so atomic Request terminalization and Operation-scope release do not proceed.
- Added regression source using a backend-specific RuntimeError and asserting stable rejection, no detail leakage and no Worker submission.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Provider/network / Computer Use operation / Desktop / E2E: NOT RUN.
- Source and regression-code inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E initial Session snapshot lookup failure (SOURCE + REGRESSION; NOT RUN)

Scope:
- Wrapped the initial SessionStore.find_by_request read in the central TaskRunner feedback-resume path.
- All ordinary adapter/storage exceptions now return feedback_session_unavailable with Request ID and exception type only.
- No event-ledger read, Operation-scope release, Request terminalization, feedback claim, Worker registration or Provider submission occurs after lookup failure.
- Added regression source asserting metadata-only diagnostics and zero downstream side effects.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Provider/network / Computer Use operation / Desktop / E2E: NOT RUN.
- Source and regression-code inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E approval-rejection retry ledger hardening (SOURCE + REGRESSION; NOT RUN)

Scope:
- Added one bounded approval-rejection retry helper that checks the exact Request/Session immutable binding and validates the complete durable event ledger before recognizing the exact ApprovalDecided(rejected) event with a feedback projection.
- Removed the second redundant Session/event-ledger read from the retry path; TaskRunner remains the independent digest/feedback validator and atomic claim owner.
- Replaced traceback/exception-message logging on retry lookup failures with Request ID, Operation ID and exception type only.
- Added regression source for malformed event-ledger entries and single-read retry behavior.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Provider/network / Computer Use operation / Desktop / E2E: NOT RUN.
- Source and regression-code inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E feedback API diagnostic boundary (SOURCE COMMITTED; NOT RUN)

- The approval-rejection and terminal Operation feedback API wrappers now use metadata-only error logging and no longer emit caught exception tracebacks or messages.
- Tests: NOT RUN by explicit user instruction.
- Ruff / compileall / static validation: NOT RUN.
- Runtime / Provider / Desktop E2E: NOT RUN.
- Source inspection only; no PASS is claimed.
---

## 2026-12-01 — ADR-080 CU-E upstream scope-release deferral (SOURCE COMMITTED; NOT RUN)

Scope:
- Removed the approval-rejection route's standalone Request Operation-scope release before TaskRunner feedback admission.
- OperationTerminalVerificationUseCase now defers Request scope release when a live awaiting Request has the exact durable feedback-bearing OperationVerified/Reconciled event and the Session is in idle feedback state.
- TaskRunner's existing atomic transition is now the sole owner of releasing the matching Request Operation scope and persisting the digest-bound queued feedback claim for these paths.
- No regression/test files were modified, per explicit user scope.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / static validation: NOT RUN.
- Runtime / Provider / Desktop E2E: NOT RUN.
- Source inspection only; no PASS is claimed.

Status: SOURCE IMPLEMENTED; VALIDATION NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E atomic Operation-scope release + feedback-claim transition (SOURCE + REGRESSION COMMITTED; NOT RUN)

Scope:
- Added one RequestStateManager persistence transition that clears the exact Operation scope and records the matching feedback Operation ID, digest, queued claim state and Request queued status in a single store save.
- Replaced TaskRunner's two-save sequence with the atomic transition inside the existing Session revision / Request admission lock.
- Added RequestStateManager regression source asserting one save on success and no in-memory state mutation when the save raises. RequestStore uses atomic file replacement, so a failure may leave either the old or new complete durable snapshot depending on the failure point, but never a partial scope/claim combination.
- Updated TaskRunner regression source to assert the combined API is the only feedback claim transition used by the resume path.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / static validation: NOT RUN.
- Runtime / Provider / Desktop E2E: NOT RUN.
- Source inspection only; no PASS is claimed.

Status: IMPLEMENTATION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-127 Provider WebView image-output transfer (SOURCE + REGRESSION COMMITTED; DEVELOPER VALIDATION PENDING)

Source path now connects:
- Desktop fresh assistant-node image capture with exact bridge `request_id` and DOM capture generation;
- bounded JPEG/PNG/WebP extraction (four images maximum, 4 MiB each, 16 MiB aggregate, dimensions/pixel bounds) using incremental response-body reads;
- authenticated `POST /api/v1/chat-assets/provider-output` upload and generation-scoped cleanup using `LocalBackendAuth`;
- Backend active Request, Provider, conversation and explicit image-intent checks, fixed-profile `image_generation` gating (ChatGPT/Gemini/Copilot/Perplexity; Claude excluded), full raster validation, transient generated asset creation, and capture-generation metadata;
- ProviderBridge opaque asset reference verification and assistant transcript marker insertion;
- recursive terminal transcript extraction and existing Chat image asset rendering path.

Regression source added/extended:
- `backend/tests/test_provider_output_ingress.py`
- `backend/tests/test_chat_asset_api.py` (including failed-capture cleanup)
- `backend/tests/test_conversation_terminal_persistence.py`
- `desktop/test/chat_image_asset_service_test.dart` (upload and cleanup)
- `desktop/test/services/webview_bridge_service_test.dart`
- `desktop/test/widgets/conversation_timeline_test.dart`

Implementation commits include Backend ingress/asset/ProviderBridge changes and Desktop capture/upload changes on `main`; docs/contracts updated under ADR-127, Chat Asset Management and Desktop WebView Bridge.
Developer-reported Backend validation on 2026-12-01: the seven-module `python -m unittest` command completed twice, each time with **87 tests passing** (latest run: 1.196s). The output also contained three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` RuntimeError diagnostics; they did not fail the test run and remain a follow-up diagnostic. Ruff then reported 10 findings (import ordering plus unused exception binding and nested conditional); the corresponding source corrections were committed to `main` in follow-up commits `45b9c192`, `6e8a69a5`, `3193b6ae`, `fa565579`, `7e6c9608`, `52f8b22a`, `78d3fff0`, and `341a6f25`. The developer's command sequence showed no output from `compileall` or `git diff --check`, consistent with successful completion, but those are recorded as developer-reported rather than independently executed.

**Latest developer rerun:** the focused seven-module unittest command again reports **87 tests passing**. Ruff still reports three `I001` import-order findings in `backend/api/providers.py`, `backend/api/task.py`, and `backend/tests/test_provider_output_ingress.py`; the prior attempted import cleanup did not resolve them. These remain open and require applying Ruff's exact formatter diff before claiming lint-clean. Dart formatter, Flutter analyzer, focused Flutter tests and live macOS Provider WebView-to-Chat image acceptance remain pending. No PASS is claimed for Ruff or live E2E. Provider-specific DOM selector compatibility also remains a review gate. Feature status: SOURCE IMPLEMENTED / BACKEND TESTS REPORTED PASS / RUFF RE-RUN PENDING / E2E NOT ACCEPTED.

---
## 2026-12-01 — ADR-080 CU-E unexpected feedback-ledger read exception (SOURCE + REGRESSION; NOT RUN)

- Source: backend/agent/task_runner.py.
- Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py.
- Change: the central feedback resume path now normalizes every ordinary exception from durable Session event-ledger reads to feedback_event_ledger_unavailable; diagnostics expose only Request ID and exception type.
- Fail-closed effects: no Operation-scope release, Request terminalization, feedback claim preparation or Worker submission occurs after the read failure.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Computer Use operation or E2E were executed.
- Result: SOURCE + REGRESSION CODE / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers per-wheel Trust Decision evaluator (SOURCE + REGRESSION COMMITTED; DEVELOPER VALIDATION PENDING)

Scope: digest-bound aggregation of the 49-wheel builder inventory, PEP 740 report, manually reviewed PyPI publisher allowlist, and P0 GitHub/SLSA report. Added `backend/scripts/evaluate_diffusers_trust_decision.py` and focused tests. The evaluator independently hashes the wheelhouse archive and each wheel, checks exact ZIP inventory, binds PEP evidence to archive/audit hashes and each wheel tuple, and binds positive PEP results to the exact allowlist hash and expected repository. External evidence is bound to the exact PEP report and reviewed external policy. Discovery-only repository matches remain manual review. Per-wheel outcomes retain separate PyPI and GitHub evidence channels. No install/import/execute/sign/activation occurs; global trust flags remain false.

Both evidence producers now emit the required source bindings. Old PEP and external reports lack one or more required bindings and must be regenerated; they are not accepted as current evidence. The evaluator's JSON output is a local review artifact; its hashes bind inputs but do not provide tamper-proof report signing.

Validation commands: NOT RUN by developer on this revision. Pytest, Ruff, compileall and `git diff --check` remain pending. No PASS is claimed.

Follow-up source/test commits: PEP report allowlist binding `1f227cd443a9e51616c511ad1d3e13a703122a6a`; evaluator allowlist enforcement `93062358b5ece610e3f56f37b8c20bf384f1244e`; focused PEP/evaluator regressions `6c6a8bc56ecd6a2b4095e4dfc2d920f4ad03923c`, `a1c6fee310f4aaf38161c6a28556f49c8bd3735c`, `0fe0595937e51f23fb5117f22ae173a29446603d`, `92455895a67e51e87996415275aaad914c223428`. Documentation sync commits: `bf89d5fe482b2dcff2c267ade0ee64ca3359df0f`, `38d974d528d21407a80b39d5f4815d06bcae1865`, `5ea8abc0e48a3657eab2047812e4fe1e1659d74d`, `127d0094f9e628babbb94ef04f9dfa9731dd41a7`, `44c9ae464074f3cb661c348384d9905da8c22e4c`. Strict external policy URL/workflow and verifier-output checks: source `1b266484185a67c20d79734795266addb4a616a8`; regression `a40e50a81647bb1f34999a32df4d916c56ad4b05`.
---

## 2026-12-01 — ADR-080 CU-E atomic final Worker guard rejection terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

- Source: `backend/agent/core/request_state.py`, `backend/agent/execution/request_worker.py`, `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_request_state_response_contract.py`, `backend/tests/test_request_worker.py`, `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: a missing/false/raising final Session guard now terminalizes the exact queued feedback Request inside the RequestStateManager admission lock, eliminating the interval in which a competing Worker could register before the parent Request is failed.
- Claim semantics: the durable feedback Operation ID, digest and queued state are retained; initial stale/mismatched claims are rejected without this terminalization. TaskRunner no longer calls `set_response()` after admission returns.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers P0 focused-test fixture correction (SOURCE COMMITTED; RERUN PENDING)

Developer-reported focused test run on main `32655d70ff1169ef3157300f0a35a6eb1c4fecd6`: 1 passed, 9 failed. The common root cause was the test helper's synthetic policy fixture omitting `policy_evidence`, which the production policy parser correctly requires. The checked-in production policy already supplied evidence URLs; therefore this was a regression-fixture defect, not evidence that the actual policy file was invalid. Updated Torch, Accelerate and Safetensors fixture rows with explicit policy evidence. Also corrected Ruff I001 import ordering and SIM117 nested context managers in the test module.

Commit: `f0018a6f6cffd5a2381f2dbf45dd48b12a24b260`. Validation of this correction has NOT been reported: pytest, Ruff and compileall must be rerun on the new HEAD. The user's compileall command emitted no diagnostics, but it ran against the pre-correction checkout. No PASS is claimed. Real P0 wheelhouse rerun remains pending.
---

## 2026-12-01 — Diffusers P0 external-attestation diagnostic corrections (SOURCE + REGRESSION; LOCAL VALIDATION / P0 RE-RUN PENDING)

Developer-reported command on the real macOS wheelhouse, using GitHub CLI 2.106.0, completed report generation but returned `external_attestation_verifier_unavailable` for all three P0 wheels. The report showed:
- Torch 2.15.0: GitHub API HTTP 404 for the exact `pytorch/pytorch/attestations/sha256:<wheel digest>` endpoint.
- Accelerate 1.16.0: GitHub API HTTP 404 for the exact `huggingface/accelerate/attestations/sha256:<wheel digest>` endpoint.
- Safetensors 0.8.0: GitHub CLI rejected simultaneous `--signer-repo` and `--signer-workflow` selectors.

Corrections committed to `main`: classify only HTTP 404 responses from the GitHub attestation-by-digest endpoint as `external_attestation_not_found`; invoke the exact workflow selector without the mutually exclusive signer-repository selector. Added regression source for both behaviors and adjusted the Safetensors command assertion.

Commits: source `4885ff2b350590224a012d118a3356e4c99f1495`; tests `f3e056965191f850220c897953057cdf1f7c55f8`, `cb3786f0c5c0451582fc51bd3a0b2bbbee92c458`.

Validation: NOT RUN in this environment. No pytest/unittest, Ruff, compileall, diff-check or rerun against the developer's real wheelhouse has been performed after these commits. The user's previous output is diagnostic evidence only; it is not a PASS. Torch/Accelerate have no matching attestation in the queried repository/digest endpoint based on the reported 404; this does not establish wheel invalidity. Safetensors signature verification remains pending. Publisher identity, signed and installable flags remain false.
---

## 2026-12-01 — ADR-080 CU-E atomic feedback terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN) — Commit `5353683636a1d8246c7bd1d35edb49de36cf2115`

Deadline/session-expiry and iteration-budget exhaustion now use one RequestStateManager admission-lock transition. The exact Session revision/lifecycle is re-read under that lock, then the failed Request response and Operation-scope release are persisted in one Request-store save. Regression source covers atomic scope release and stale Session-guard rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

- Source: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_request_state_response_contract.py`, `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: deadline/session-expiry and iteration-budget terminal outcomes now revalidate the exact Session under the Request admission lock and persist the failed Request response plus Operation-scope release in one Request-store save.
- Regression cases: successful atomic terminalization clears both Operation binding fields; a stale/false Session guard leaves the Request and Operation binding unchanged; TaskRunner no longer calls release_operation_scope and set_response separately for these branches.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---



## 2026-12-01 — per-wheel diffusers structural security review (SOURCE + REGRESSION; VALIDATION NOT RUN)

Scope:
- Added a non-executing per-wheel structural inspection stage bound to the exact wheelhouse archive, builder audit and per-wheel Trust Decision report.
- Checks nested wheel ZIP member paths/types/counts/sizes/compression ratios, distribution METADATA identity, WHEEL tags and per-member RECORD hashes/sizes.
- Records native binaries, .pth/sitecustomize startup hooks, bundled scripts and console entry points; classifies P0/P1/P2 review priority without making a safety assertion.
- Added regression tests for successful digest-bound inspection, startup-hook escalation, RECORD digest rejection, stale Trust Decision binding and archive digest drift.
- Added a review triage policy. Every wheel remains pending human review; no security/install/runtime approval is granted.

Validation:
- `pytest tests/test_evaluate_diffusers_security_review.py -q`: NOT RUN locally.
- `ruff check scripts/evaluate_diffusers_security_review.py tests/test_evaluate_diffusers_security_review.py`: NOT RUN locally.
- `python -m compileall -q scripts/evaluate_diffusers_security_review.py tests/test_evaluate_diffusers_security_review.py`: NOT RUN locally.
- `git diff --check`: NOT RUN locally.
- Real 49-wheel structural review: NOT RUN.
- Source-code review and malware analysis: NOT performed by this automated stage.

Result: SOURCE + REGRESSION COMMITTED / LOCAL VALIDATION PENDING. No PASS is claimed. Wheel installation and Runtime activation remain blocked.


## 2026-12-01 — Diffusers 49-wheel structural security review (LOCAL VALIDATION PASS; SECURITY APPROVAL PENDING)

Scope:
- Ran the non-executing structural inspector against the developer's actual macOS ARM64 CPython 3.14 wheelhouse ZIP, builder audit and regenerated Trust Decision report.
- All 49 wheel archives passed structural checks, including nested ZIP member/path/type constraints, distribution metadata identity, WHEEL tags and per-member RECORD size/digest verification.
- Review triage: P0=5, P1=11, P2=33. Categories: core_runtime=5, installer_tooling=1, native_or_startup_execution_surface=10, pure_python_distribution=33.
- Every package remains pending human review. This scan does not perform source-code review or malware analysis and does not install, import or execute wheel contents.

Validation evidence (developer-reported local execution, 2026-12-01):
- `python -m pytest tests/test_evaluate_diffusers_security_review.py -q`: 7 passed, 1 warning in 0.06s. Warning: AnyIO pytest plugin imports deprecated _pytest.python.CallSpec2; no test failure.
- `ruff check scripts/evaluate_diffusers_security_review.py tests/test_evaluate_diffusers_security_review.py`: All checks passed!
- `python -m compileall -q scripts/evaluate_diffusers_security_review.py tests/test_evaluate_diffusers_security_review.py`: completed without diagnostics.
- `git diff --check`: completed without diagnostics.
- Structural review command against artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip: status=security_review_completed; package_count=49; manual_review_pending_count=49; priority_counts P0=5/P1=11/P2=33; category_counts core_runtime=5/installer_tooling=1/native_or_startup_execution_surface=10/pure_python_distribution=33.

Result: STRUCTURAL REVIEW PASS for all 49 wheel archives. security_approved=false, installable=false, and runtime_activation_eligible=false. Source-code review, malware analysis, offline installation, import smoke, MPS validation and inference remain NOT RUN.

Implementation commits: source 827d75ce80fbe8b0b6fd1fddde2aa9fe2578efbd; regression 1ce3d84918fc05e5784a212bff0a57ec01632181.


## 2026-12-01 — Diffusers disposable offline-install validator (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Scope:
- Added a separate validation-only command for the exact macOS ARM64 CPython 3.14 builder archive. It is separate from the managed installer and does not write the Runtime root or Registry.
- Validates builder audit schema/target, archive filename/size/SHA-256, exact wheel inventory, pinned roots, each wheel's filename/project/version/size/SHA-256 and exact stored ZIP member set before extraction.
- Creates a disposable copied-interpreter venv, installs direct wheel paths with pip index access disabled, then checks pip consistency, exact versions, core imports, CogVideoXPipeline, MPS built/available, and a synthetic MP4 export.
- Runs installation/import subprocesses through macOS sandbox-exec with deny-default and deny-network rules; restricts writes to the temporary validation root and deletes that root after completion. Missing sandbox support fails closed.
- Requires explicit --acknowledge-unreviewed-wheel-execution. This is operator acknowledgement to execute unreviewed package code in the sandbox, not a security approval.
- Report explicitly keeps Registry modified=false, Runtime activated=false, publisher_identity_verified=false, signed=false, security_approved=false, installable=false and runtime_activation_eligible=false.

Validation:
- Focused pytest: NOT RUN by developer.
- Ruff: NOT RUN by developer.
- compileall: NOT RUN by developer.
- git diff --check: NOT RUN by developer.
- Real 49-wheel offline installation validation: NOT RUN.
- No PASS is claimed. Existing structural review success is not installation evidence; human source-code/malware review remains pending.

Source commits: module bf53c62d054f47e597ed0cc9fdbbe5b6dd0a0103, script 70fa3941f7c504c1dbd25a62c447809c747440fc; hardening commits 0c99ab8b0dfc7609f6b1ae76567e149eff2cc015, b8a7feaa30634b73205689cc9680f04a051f73d0, 35fd0e77ef0f63777d25defd231d5bbd721cba6d, a9effb99e3c4fde897f0d4db503b060abf922bf5; CLI/test commits 2061ccc54a98e3711118fa419c70a80f44b70949, 8c2ebfc0b6d6e9b8f65c84b6501baa8d250b3a2e, dd2b7224fac18f4f4df06fbb9cbff69864571fe7, de6c65c5601e8993f6c442765beb73e311c4c248, f7fc9722920fe9e3f5b4dc988fec470f1bd6be96, 890d4b5f1ca9ff0e6fcc5a00ca39910988dc2bb5.


Implementation follow-up commit references: sandbox filesystem allowlist `890d4b5f1ca9ff0e6fcc5a00ca39910988dc2bb5`; process-group timeout cleanup and final source revision `5170881fe2184ac6a40299068610fea2e5205195`. These commits do not change the validation status above: local execution remains NOT RUN.


## 2026-12-01 — Diffusers offline validator first-run failures and remediation (REVALIDATION PENDING)

Developer-reported first run on macOS CPython 3.14:
- Focused pytest: 5 passed, 2 failed.
- Failure 1: duplicate audit project mutation returned wheelhouse_package_identity_invalid rather than the expected wheelhouse_audit_package_invalid. Root cause: duplicate projects were not tracked separately from inventory filename keys.
- Failure 2: sandbox profile canonicalized the macOS temporary directory to /private/var/... while the test asserted the non-canonical /var/folders/... spelling.
- Ruff: I001 and RUF100 in the CLI import bootstrap, plus SIM117 in the nested test context.
- compileall and git diff --check commands were included in the developer transcript but no diagnostics/output were shown.
- Actual disposable install command returned offline_install_command_failed. The implementation discarded stdout/stderr, so the exact failure cause was unavailable.

Source remediation on main:
- Added an independent project-name set for duplicate distribution detection.
- Updated the sandbox regression to assert the resolved canonical path.
- Reworked the CLI bootstrap through importlib to remove import-order suppression.
- Flattened the nested test context.
- Captures a bounded subprocess output tail in a file inside the temporary sandbox, redacts local paths and URLs, and includes only a sanitized bounded diagnostic in the raised error. Existing process-group timeout termination remains.
- Source commits: 8b463c897b7a6a6a888b74abcb388bdef4ff9cd4; CLI 64d3d7b74db24a0130899ce21ceef13f54b6a67e; tests 8c48e8e4964ec7db250e031fd6be3bdbcaa30277 and 4435c861507f6fcfe989774d7459b07846ea71e2; URL redaction e9d7c1e724d2d11a6c4a9e749579ed09a0dc52de.

Validation status: corrected pytest/Ruff/compileall/diff-check NOT YET REPORTED. Actual 49-wheel offline install validation remains unverified; the previous attempt failed without diagnostics. No PASS is claimed.



## 2026-12-01 — Offline validator CLI diagnostic visibility

The developer reran the disposable offline install validator after the subprocess-output capture remediation. The CLI still printed only `offline_install_command_failed`, despite the validator constructing a bounded, path- and URL-redacted diagnostic. Root cause: the CLI's final exception filter accepted only a bare error token and discarded the optional diagnostic suffix. The CLI now preserves a bounded suffix only for `DiffusersOfflineInstallValidationError`; unexpected exception types remain generic. A regression test asserts the sanitized diagnostic reaches stderr. Focused test/Ruff/compileall/diff-check and the real wheelhouse validation must be rerun. No install PASS is claimed.


## 2026-12-01 — Offline validator Ruff import-order correction

The developer reran the focused offline validator checks after the diagnostic-visibility fix. Pytest passed (8 tests). Ruff reported one I001 import-order issue in the new CLI diagnostic regression test; this commit separates the aliased `main` import into the Ruff-required import group. The user-reported compileall and `git diff --check` commands emitted no diagnostics. Ruff and the complete focused checks must be rerun after this formatting-only correction. The actual wheelhouse install has not yet been rerun and remains unverified.


## 2026-12-01 — Diffusers macOS offline installation plan registration (DOCUMENTATION ONLY)

**Scope:** Added `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md` and linked it from project context.

**Command:** No tests or static validation were run; this change only records a plan.
**Result:** NOT RUN.
**Evidence:** Documentation plan committed; this is not implementation or installation evidence.
**Status:** PLAN RECORDED / IMPLEMENTATION NOT STARTED / OFFLINE INSTALLATION NOT VERIFIED. Existing sandbox blocker and prior security/installability flags remain unchanged.



## 2026-12-01 — Diffusers Offline Release Bundle Contract / Batch 1 (VALIDATION NOT RUN)

**Scope:** Added `backend/agent/inference/diffusers_offline_bundle_contract.py`, `backend/tests/test_diffusers_offline_bundle_contract.py`, and `docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md`; updated the Diffusers offline implementation plan and project context.

**Contract:** v1 manifest is fixed to macOS arm64 / Metal intent / macOS 15.0+ / CPython 3.14 / cp314 and pinned roots torch 2.15.0, diffusers 0.43.0, transformers 5.24.1, accelerate 1.16.0. It validates strict schema, wheel identity/tags, canonical inventory, dependency closure, lock metadata and deterministic fingerprint; it derives a local candidate identity without online resolution.

**Commands:** NOT RUN in this execution. No local repository checkout/runtime was available to execute pytest, Ruff, compileall or git diff checks.
**Result:** NOT RUN.
**Tests:** Focused tests authored; not executed.
**Operational validation:** Bundle build, archive member/byte verification, offline installation, Runtime publication, macOS Sandbox, MPS and inference NOT RUN.
**Evidence:** Source/test commits `a119b036bd67bafea3df7c567d27799dd12f2a26`, `3ccecb24a00ec1e5d8bdad1417a53190a937aed6`, `b11fab422dcb04c3983578efad48278785f24d70`, `70e1ee2ca1be20bdb645c1be5fed13e67d9bb50f`, `c0cdbc01ec787052ea21edfcaf43676493d8c690`; protocol commit `c4784c5a8d800c76066166c87b17ffe30439d399`.
**Status:** SOURCE + TESTS COMMITTED / LOCAL VALIDATION PENDING / BATCH 1 NOT PASS. Existing installability, publisher identity and runtime activation claims remain unchanged and false.


## 2026-12-01 — ADR-080 CU-E Session-admission terminalization failure handling (VALIDATION NOT RUN)

**Scope:** backend/agent/task_runner.py and backend/tests/test_task_runner_computer_use_session_admission.py.

**Implementation:** Session-admission failure diagnostics now expose only Request ID and exception type. TaskRunner checks the boolean result of Request terminalization and normalizes ordinary transition exceptions. It distinguishes computer_use_session_admission_terminalization_rejected from computer_use_session_admission_state_unavailable, sets request_terminalized=false for both, and returns before Worker admission. Two regression cases cover false and exceptional Request transition outcomes and sanitized diagnostics.

**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Evidence:** Source commits ae512d41170e4fda5f6d305692577a625814873f and 5fc9a661ac6bf41d97987b191011f9e2465e0718; regression commits 9b622d6aeba758b7a0aead41f4150805e64bdda4 and 47e4df9ff4a53d09cb44940474cbf97c03099e55.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E interrupted Task Session-admission recovery (VALIDATION NOT RUN)

**Scope:** backend/agent/core/request_state.py and backend/tests/test_request_state_persistence.py.

**Implementation:** Startup recovery recognizes fully bound Task-level Computer Use Requests left in created state, revalidates the exact Request identity and admission binding under the admission lock, persists failed with reason computer_use_session_admission_interrupted, and invokes the existing terminal callback. Ordinary Requests and local-chat created Requests without the Task-level binding remain unchanged. The terminal callback uses the existing Request/Session reconciliation protocol, including the active-Operation uncertainty fence.

**Regression source:** Two cases added for interrupted Task-level admission and non-Task created Request preservation.
**Evidence:** Source commits 5073eafbfedb34a787871ed287e2246606fc04ee and fb0e09f2488ff772cc3ae106817d3ff4ebf6d152; regression commit 8d2a10569fef8af9c2fd3bcd0fe2328755ee2a91.
**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup recovery candidate isolation (VALIDATION NOT RUN)

**Scope:** `backend/agent/core/request_state.py` and `backend/tests/test_request_state_persistence.py`.

**Implementation:** Startup recovery now snapshots Request candidates independently, skips invalid keys/non-dictionary states/key-state identity mismatches and ordinary deepcopy failures with metadata-only diagnostics, and revalidates exact live Request ID/status under the admission lock before terminalization.

**Regression source:** One case covers an uncopyable Request and a non-dictionary Request preceding a valid interrupted Task-level Request; it verifies that the valid candidate is still recovered and sensitive exception text is not logged.
**Evidence:** Source commits `dfa0110e81d40de14c4700c922d0703c846530bb` and `f8815c2102aa057a546f1c12cfc9cdceedd5e342`; regression commit `62e5fc23c3da3436c2c3551404217c4eb675c777`.
**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and all other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 1 focused Flutter regression tests

**User-reported command:**
```bash
flutter test \
  test/services/bridge_server_test.dart \
  test/services/webview_bridge_service_test.dart \
  test/webviews/webview_bridge_service_lifecycle_test.dart \
  test/webviews/webview_bridge_service_semantic_extraction_test.dart```

**Observed result:** `All tests passed!` (final progress: `+143`). The earlier Dart compile failure caused by the duplicate local name was resolved by commit `f93fe0859635eaad4898c553797b2d5d0653bdde`.

**Scope:** This is focused automated regression evidence for the four named test files only. Dart format, full `flutter analyze`, and live WebView smoke/E2E validation have not been reported and remain pending. Batch 1 is therefore not yet fully accepted. No local-model path was changed.

## 2026-12-01 — CPC-001 Batch 1 analyzer follow-up

The developer-reported focused Flutter test run completed successfully (`All tests passed!`). The subsequent full `flutter analyze` exposed an unrelated malformed duplicate tail in `desktop/lib/widgets/conversation_timeline.dart`: a truncated fragment followed by duplicate widget/class declarations, plus an undefined `imageAssetId` reference in the retained timeline renderer. The source was repaired on `main` by removing only the malformed duplicated suffix, retaining the first complete implementations, and deriving the active image asset ID from the already-parsed asset ID list. This change does not alter local inference/routing behavior or the CPC cloud-provider bridge scope. The analyzer must be rerun against this revision; no analyzer PASS is claimed. Formatter and live WebView smoke/E2E validation remain pending.


## 2026-12-01 — ADR-080 CU-E startup Recovery persistence isolation (VALIDATION NOT RUN)

**Scope:** `backend/agent/core/request_state.py` and `backend/tests/test_request_state_persistence.py`.

**Implementation:** Recovery persistence is isolated per Request. When RequestStore.save raises, Backend reads back the record and confirms Request ID, target status, update timestamp and recovery reason before accepting a possible post-replace commit. Unconfirmed transitions are not reflected in memory and do not invoke terminal cleanup. Independent candidates continue. Uncertain durable-completion writes do not fall through to an interrupted-failure transition.

**Regression source:** Added coverage for a save failure before replacement (later candidate still recovers), an exception after replacement (read-back confirms the persisted transition), and uncertain durable-completion persistence (the Request is not downgraded to failed).
**Evidence:** Source commit `ba172a672e94eaa42a502cd7c862413a1d31275d`; regression commits `f7ff7548648aff0b1137ad2260216ef21c637260` and `44d3df65c69baf15dd77eda369a6d326e3238c18`.
**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and all other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.

## 2026-12-01 — Diffusers Batch 3 read-only offline bundle verification (FOCUSED LOCAL VALIDATION PASS)

**Scope:** first bounded Batch 3 slice: verify a transferred release ZIP before any extraction or package-controlled execution.

**Implementation:** Added `backend/agent/inference/diffusers_offline_bundle_verifier.py`. It requires the caller-supplied detached archive SHA-256, rejects unsafe archive paths/file types and excessive sizes, checks duplicate/unexpected/missing ZIP members and path traversal, parses the existing v1 manifest contract, verifies exact inventory, and streams lock/wheel bytes to verify declared sizes and SHA-256. ZIP CRC validation is included. The verifier returns an integrity-only result and always reports `installable=False`.

**Regression source:** `backend/tests/test_diffusers_offline_bundle_verifier.py` covers successful read-only verification, archive digest mismatch, duplicate/unexpected members, tampered wheel bytes and malformed expected digest. Tests use a stub manifest parser for archive-boundary isolation; the existing contract suite separately owns manifest-schema semantics.

**Developer-reported local validation:**
- `python -m pytest tests/test_diffusers_offline_bundle_verifier.py -q` — **6 passed**. Two warnings: the existing AnyIO/pytest deprecation (`CallSpec2`) and the intentional duplicate-ZIP-member fixture warning.
- `ruff check agent/inference/diffusers_offline_bundle_verifier.py tests/test_diffusers_offline_bundle_verifier.py` — **All checks passed** after fixing C401 and two SIM117 findings in the test file.
- `python -m compileall -q agent/inference/diffusers_offline_bundle_verifier.py` — completed successfully (reported before the lint-only test edits).
- `git diff --check` — completed successfully (reported before the lint-only test edits).

**Status:** focused verifier tests and targeted Ruff PASS. Compileall and diff-check were also reported successful on the pre-lint-fix state; they have not been rerun after the test-only cleanup. This is not a full Batch 3 or installer PASS. No archive extraction, pip, imports, venv creation, Runtime Registry publication, activation or inference was performed. The managed installation path remains security-blocked pending supported macOS process isolation.

**Source commit:** `303ffa08414c85e905811fae84961d58edc7c39b`. **Test commit:** `193109c31dfa36e19f8b4c1d3731c03c0d95f9e6`.


## 2026-12-01 — Diffusers offline Runtime candidate identity (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

**Scope:** `backend/agent/inference/diffusers_offline_bundle_candidate.py` and `backend/tests/test_diffusers_offline_bundle_candidate.py`.

**Implementation:** Added a candidate schema distinct from the PyPI-bound candidate. Construction accepts only the verifier result, re-verifies the archive against the detached SHA-256, and rejects archive size, manifest or bundle identity drift. Candidate fingerprint binds target, CPython version, bundle fingerprint, archive digest/size and sorted wheel project/version/size/digest tuples. Candidate remains non-installable and reports publisher identity/signature as unverified.

**Regression coverage authored:** offline source-kind and trust-state fields, exact archive re-verification, non-verifier input rejection and archive identity drift rejection.

**Source commits:** `c92f7df676b2bcb103136c871a8a9bfb614a342d` (candidate + tests + documentation); `824d59d081efef7d6a39bbe32ef8cf40e4e443f7` (SHA-256 pattern correction).

**Validation:** Developer-local pytest, Ruff, compileall and `git diff --check` NOT RUN/NOT REPORTED. No PASS is claimed. No installer integration, package execution, Registry publication or Runtime activation occurred.

## 2026-12-01 — Diffusers Batch 3 offline candidate focused validation

**Scope:** `backend/agent/inference/diffusers_offline_bundle_candidate.py`, `backend/tests/test_diffusers_offline_bundle_candidate.py`, and the read-only offline bundle verifier regression suite.

**Developer-local evidence reported:**  
- `python -m pytest tests/test_diffusers_offline_bundle_candidate.py tests/test_diffusers_offline_bundle_verifier.py -q`: **9 passed, 2 warnings** (AnyIO/pytest deprecation and intentional duplicate-ZIP fixture warning).  
- `ruff check agent/inference/diffusers_offline_bundle_candidate.py tests/test_diffusers_offline_bundle_candidate.py`: **All checks passed!** after import-order correction commit `3d10746d3eed8f80ea5b0cd5d203604fe5d58b07`.  
- `python -m compileall -q agent/inference/diffusers_offline_bundle_candidate.py`: completed without reported diagnostics.  
- `git diff --check`: completed without reported diagnostics.

**Status:** PASS for this focused offline verifier/candidate source-and-test slice only. This does not validate managed installation, package execution, Registry publication, Runtime activation, MPS inference or publisher identity. Package execution remains blocked pending a supported macOS isolation boundary.

## 2026-12-01 — Diffusers Batch 3 macOS isolation primitive (VALIDATION PENDING)

**Scope:** `backend/agent/inference/diffusers_offline_sandbox.py` and `backend/tests/test_diffusers_offline_sandbox.py`.

**Implementation:** Added a dedicated Seatbelt runner with deny-by-default policy, explicit network denial, stage-only writes, bounded system/Python/staging reads, a sandboxed `/usr/bin/true` preflight, no-shell process launch, timeout and process-group cancellation. The regression suite covers network/write policy, private-stage enforcement, nonzero preflight failure and the guarantee that payload process creation does not occur after preflight failure.

**Validation:** NOT RUN locally yet. No pytest, Ruff, compileall or diff-check PASS is claimed. The existing target-host `sandbox-exec` SIGABRT remains a known blocker. The runner is not yet integrated into managed offline installation.


## 2026-12-01 — CPC-001 Batch 4 focused Flutter regression validation

**Developer-reported command:**
```bash
flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart
```

**Observed result:** `00:01 +54: All tests passed!` Both named test files completed successfully after the nullable capture-metadata promotion fix in `9e283f2da7dd3a87be2eff5f07308acc4438de66`. The output includes expected negative-case diagnostics for rejected retired interaction kinds, missing non-target test controllers, and a semantic-marker mismatch fixture; the test runner's final result is PASS.

**Scope:** Focused automated Flutter regression evidence for these two files only. This does not establish all-provider ordinary-response coverage, provider-specific live DOM selector compatibility, real image-byte capture from provider pages, integrated Desktop/Backend E2E, or live macOS WebView acceptance. Those checks remain deferred to the planned final integrated acceptance. No local-model path was changed.


## 2026-12-01 — CPC-001 Batch 4 all-provider correlation regression source

Added a focused test matrix covering all five cloud WebView Providers (short and canonical IDs): ordinary `execution` and explicit `planning` admission, rejection of retired/unknown interaction kinds, and exact request-ID capture correlation. Source commit: `2fa262442e78e4eeb7e9a604b8fa19b856bde137`.

**Validation:** The previously reported 54-test run predates this additional test. The updated `webview_bridge_service_test.dart` has not yet been rerun; no PASS is claimed for the new matrix until the developer reports its result. This remains source-level contract coverage, not live Provider WebView E2E.


## 2026-12-01 — CPC-001 Batch 4 updated focused Flutter validation

**Developer-reported command:**
```bash
flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart
```

**Observed result:** `00:01 +55: All tests passed!` This run includes the all-five-provider short/canonical ID matrix added in `2fa262442e78e4eeb7e9a604b8fa19b856bde137`. The test matrix confirms execution/planning admission, rejection of retired/unknown interaction kinds, and exact request-ID correlation for all five cloud WebView Providers.

**Scope:** PASS for the two named focused Flutter test files (55 tests total). This is not a claim of provider-specific live DOM compatibility, real provider-page image-byte capture, integrated Desktop/Backend E2E, or live macOS WebView acceptance. Those remain deferred to final integrated acceptance.

## 2026-12-01 — Diffusers Batch 3 Managed Offline Runtime Installer integration (VALIDATION PENDING)

**Scope:** `backend/agent/inference/runtime_manifest_v2_installer.py`, `backend/agent/inference/runtime_registry.py`, `backend/agent/inference/diffusers_offline_sandbox.py`, and focused installer/sandbox/Registry tests.

**Implementation:** Added the transferred-archive installation entry point to the existing managed installer. It revalidates the candidate and archive, opens the archive with no-follow semantics and verifies its digest again, streams only manifest-declared wheel members into private owned staging and rechecks each wheel digest. Venv creation, explicit `pip install --no-index --no-deps`, `pip check` and exact-version/import/MPS probes run only through the network-denying sandbox runner. Publication remains inactive and uses the existing ownership marker, fsync, atomic rename and Registry transaction. Registry `offline_bundle` provenance binds bundle fingerprint, archive digest/size and CPython 3.14 separately from PyPI records.

**Regression coverage authored:** candidate drift fails before Runtime storage creation; sandbox preflight failure occurs before archive extraction or payload process creation and leaves the Registry empty; offline Registry provenance round-trips and rejects invalid/cross-source identity.

**Validation:** NOT RUN locally. Required commands are the focused pytest modules, targeted Ruff, targeted compileall and repository-root `git diff --check`. The previously observed target-host `sandbox-exec` SIGABRT remains a known live-install blocker. No installation PASS is claimed.

## 2026-12-01 — CPC-001 Batch 4 stable DOM completion provenance gate (LOCAL RETEST PENDING)

Desktop generated-media capture now fails closed unless the active request's DOM completion probe is stable, the Stop control is hidden, the Send control is enabled, the fresh assistant node remains connected, and a positive completion timestamp is present. The returned capture metadata carries the probe Request ID and generation plus these completion facts; Desktop validates them against the media capture envelope before reading image bytes.

Source commits: `126bc9cd90dff72598240031e67e5ae01c8a595e`, `cda291fef6abb073bc651c6c1239d94556512cd8`, `b36903e07e3dd13c2bf880b675fa26f5b67ac871`.
Regression commits: `61bda8a6e7bb5011857ce422255d066d2562dc9a`, `7feb7dbe264fccdf351abe86b0311afd5c049394`, `4341ca22455e89f40598949298d905aa231bb909`.
Protocol/ADR documentation commits: `399414730406dbd20ebc70945b39cbb9e8701e57`, `6db9f10cce41d9338da51a031c20b9ecb463a623`.

Validation: NOT RUN in the developer-local environment. The user-reported prior focused Flutter run (`webview_bridge_service_test.dart` and `chat_image_asset_service_test.dart`) passed 55 tests before this change and does not validate this new gate. Re-run those focused tests after syncing `main`; Backend API tests and live WebView E2E remain pending. No Batch 4 or live E2E PASS is claimed.

**Source/test commits:** isolation runner `35508307cd50e4b6974a4c8476bf2b2481efb719`; sandbox tests `15d19cd22f2745e8119ed810dbdaae639264c23a`; managed installer entry point `fd7d9f6b9ca249a4c761de122cf6fe73491644b2`; installer fail-closed/publication regressions `67f8966a2796e956d483a6cc40ea9788c873616b`, `01118c2b86ae6cd9125734a79c3ec49060ed4652`, `c0ac3ec7a5df709e7dd8026ff35f2963dfc1723b`; Registry provenance `e3cf0a08afd33aa75ea899b9589c0934f65ab850`; Registry regressions `05cfc03db85280ab34e99a67b02972bb972002a1`. Hardening follow-ups: `79dc3c4c1eff3ea851a64b80723c3a6ac90d744f`, `34f51e4c49c32a7dd65a3ca2ec60e21e84f178e0`, `b78eab6c88a2d739adedc4a64fab6a4e374a383e`, `74c6c5adcc0c4620a2436e7f3bb7dd4d88120d96`, `4dfe42d881b70712b2467b2bb86fab59768af5a9`, `170ada89c13c31ded6dbd5dd54d0ba7f466723e6`.

## 2026-12-01 — CPC-001 Batch 4 all-provider WebView origin isolation (LOCAL VALIDATION PENDING)

Desktop now resolves a fixed canonical hostname for each of the five cloud WebView Providers and validates the active page origin before mutating the composer or injecting a prompt. Exact hosts and true subdomains are accepted; cross-Provider origins, lookalike suffixes and non-target providers are rejected. A rejected page returns the stable reason `provider_host_mismatch`. This applies to ordinary execution and explicit planning for all five Providers, independently of the four-provider image-generation allowlist.

Source commit: `4085cecae5e85e3d3b9f45655c4ffc9330b820d4`.
Regression commit: `33bef7113b8de6234632f3c2ef3adc76d343a209`.
Protocol commit: `7ff172e252787088d6c115854db98554e1b61c81`.
ADR-127 note: `9a9f5492c51031f76891d6ce9ec336c2938cecca`.

Validation: User-reported developer-local command: `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` — **56 tests passed** (`00:01 +56: All tests passed!`). This run includes the all-provider origin matrix and the focused Desktop capture/asset regressions. Dependency resolution reported 22 packages with newer versions incompatible with current constraints; no dependency changes were made. Backend API tests and live Provider UI/WebView E2E remain pending/deferred. This is focused Desktop validation only; Batch 4 remains PARTIAL.



## 2026-12-01 — Diffusers Batch 3 managed offline installer focused local validation (SOURCE/TEST PASS; ISOLATION BLOCKED)

**Developer-reported environment:** macOS Apple Silicon, CPython 3.14.6, project virtual environment.

**Focused pytest command:**
```bash
python -m pytest tests/test_diffusers_offline_bundle_candidate.py tests/test_diffusers_offline_bundle_verifier.py tests/test_diffusers_offline_sandbox.py tests/test_diffusers_offline_runtime_installer.py tests/test_runtime_registry.py tests/test_runtime_manifest_v2_installer.py -q
```
**Result:** `76 passed, 2 warnings, 15 subtests passed in 0.61s`. Warnings: installed AnyIO pytest plugin uses deprecated `_pytest.python.CallSpec2`; duplicate ZIP member warning is intentionally triggered by the duplicate-member rejection fixture.

**Static checks:** targeted `ruff check` for the sandbox runner, managed installer, Registry and related tests — `All checks passed!`; targeted `python -m compileall -q` completed without diagnostics; repository-root `git diff --check` completed without diagnostics.

**Isolation preflight command:** invoked `DiffusersOfflineSandboxRunner.preflight(stage)` in a private temporary directory. **Result: FAIL**, raising `DiffusersOfflineIsolationError: diffusers_offline_isolation_preflight_failed`. No real venv creation, pip installation, package import, Runtime publication or inference was performed by this probe.

**Status:** Focused Batch 3 source/test validation **PASS**. Real installation and managed Runtime publication remain **BLOCKED** by target-host Seatbelt preflight failure. Do not bypass network denial or use an unsandboxed fallback. Publisher identity, signature, human security review, Runtime activation and MPS/CogVideoX inference remain unverified/not approved.

Implementation/test commit anchors are recorded in the preceding Batch 3 entry. This validation evidence was reported by the developer; no local execution was performed by the repository integration agent.
 
## 2026-12-01 — CPC-001 Batch 4 Provider-scoped assistant response extraction (LOCAL VALIDATION PENDING)

Desktop no longer uses the whole document body as the response fallback for the four non-ChatGPT cloud WebView Providers. Added code-owned assistant selector/content profiles for Claude, Gemini, Copilot and Perplexity (and shared profiles for canonical/short IDs), a bounded visible-root extractor that removes nested duplicate matches and hidden accessibility/control content, and Provider-scoped completion observation that recognizes both appended assistant turns and in-place updates to the latest assistant node. ChatGPT retains its request-correlated network/SSE extractor. Non-target WebView response paths are unchanged.

Source commit: `d4289a605eee98461366c603e85a64b4134acc59` (initial selector-scoped snapshot).
Selector deduplication commit: `af6c69b7696c485509a96fa830f8752bfadd237b` (assistant-root deduplication).
Non-target observer compatibility commit: `7f748421b10536a18bc564e5a272b0fb65515106`; Copilot whole-turn extraction: `0adec4349e06504004f335c1f2de6c17d6515ec3`; primary-selector priority: `4a6a1d7a6ae4f287dba7a45a1e76f83d53ec820f`.
Regression commit: `17ab225f6460c314ca7fd2547917d79070e0974f`; Copilot whole-turn regression: `2b1e9b328301c475b8a511dff823a38af1c76bfc`.
Protocol commits: `b70b5daf580c98ecf50df4842c074a4c0fc6915c`, `1cc1c418148acd71b0e65b75137252ccac347563`.

Validation: NOT RUN locally after these source/test changes. The 56-test Flutter PASS reported by the developer applies to the immediately preceding origin-isolation revision, not this new extraction implementation. Re-run focused Flutter tests after syncing `main`. Selector references are third-party public inventories and are not live MYAGENT WebView verification. Provider-specific live UI checks and full Backend integration remain deferred/pending. Batch 4 remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 4 provider-scoped response extraction focused Flutter validation (PASS)

**Developer-reported command (macOS, Desktop):**
```bash
flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart
```

**Observed result:** `00:01 +57: All tests passed!` The run occurred after the provider-scoped assistant response extraction implementation and its selector regression coverage were added. It therefore supersedes the earlier 56-test result, which predated these changes. The command covers the two named focused test files only. Expected negative-path diagnostics appeared for retired cloud interaction kinds, missing non-target test controllers, and a semantic-marker mismatch fixture; the test runner completed successfully.

Dependency resolution reported 22 packages with newer versions incompatible with the current constraints. No dependency upgrade was requested or performed.

**Scope and limits:** Focused Desktop bridge and authenticated image-asset service regression validation is PASS (57 tests). This does not establish that the provisional Provider DOM selectors match current live Provider pages, that real generated image bytes can be captured from those pages, that Backend API tests pass, or that integrated Desktop/Backend and live macOS WebView E2E pass. Those remain pending/deferred until CPC-001 final integrated acceptance, as requested. Batch 4 remains PARTIAL; CPC-001 is not complete.


## 2026-12-01 — Diffusers Batch 3 latest focused validation (77 PASS; ISOLATION FAIL)

**Environment:** developer-reported macOS Apple Silicon, CPython 3.14.6, project virtual environment.

**Pytest command:**
```bash
python -m pytest \
  tests/test_diffusers_offline_bundle_candidate.py \
  tests/test_diffusers_offline_bundle_verifier.py \
  tests/test_diffusers_offline_sandbox.py \
  tests/test_diffusers_offline_runtime_installer.py \
  tests/test_runtime_registry.py \
  tests/test_runtime_manifest_v2_installer.py -q
```
**Result:** `77 passed, 2 warnings, 15 subtests passed in 0.57s`. Warnings: AnyIO's pytest plugin imports deprecated `_pytest.python.CallSpec2`; duplicate ZIP member warning is intentionally emitted by the duplicate-member rejection fixture.

**Static checks:** targeted Ruff reported `All checks passed!`; targeted `python -m compileall -q` completed without diagnostics; repository-root `git diff --check` completed without diagnostics.

**Actual Seatbelt preflight:** `DiffusersOfflineSandboxRunner.preflight(stage)` failed with reason `diffusers_offline_isolation_preflight_failed`, return code `-6`, signal `SIGABRT`. The failure was propagated through the updated diagnostics. No actual venv creation, pip install, package import, Runtime publication or inference was performed.

**Status:** focused Batch 3 source/test validation **PASS**. macOS isolation preflight **FAIL / BLOCKER**. Real installation and Runtime publication/activation remain blocked. No network-denial bypass or unsandboxed fallback is permitted. Publisher identity, signature, human security approval and MPS/CogVideoX inference remain unverified/not approved. Evidence is developer-reported; no local execution was performed by the repository integration agent.


## 2026-12-01 — ADR-080 CU-E startup Request snapshot identity fence (VALIDATION NOT RUN)

**Scope:** `backend/agent/core/request_state.py::RequestStateManager.snapshot_requests` and `backend/tests/test_request_state_response_contract.py`.

**Implementation evidence:** Snapshot enumeration now validates each store key and the embedded Request ID before status filtering/deep-copy. Invalid keys, identity mismatches and ordinary exceptions from identity access are isolated per candidate; no malformed candidate is returned and independent valid candidates continue under the admission lock.

**Regression authored:** `test_snapshot_requests_rejects_invalid_keys_and_embedded_identity_drift` covers an invalid non-string key, a mismatched embedded Request ID, an unreadable identity accessor, independent valid-candidate retention and exception-detail redaction.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime operations were executed. No PASS is claimed; ADR-080 CU-E remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 4 exact assistant-node capture provenance (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Desktop image capture now retains the exact DOM completion-probe object and assistant response node selected at capture start. During asynchronous image retrieval and before capture completion, the WebView rechecks probe object identity, Request ID, integral capture generation, exact source-node identity and node connectivity. The final metadata carries boolean provenance assertions, all required by the Desktop validator before Base64 chunk reads. The DOM completion observer also restarts its stability window when the selected assistant node changes, including replacement nodes with identical text/HTML.

Backend regression coverage adds a cancellation tombstone case proving that a late ingress for the cancelled Request/capture-generation pair is rejected and creates no transient asset.

**Source commits:**
- Desktop capture provenance: `5e7ca5853f902472281c82cc26423e1d2b5bb77d`
- Stable assistant-node identity: `156745fcdb98df8cfc57d4a4647b3ea7c928243d`
- Desktop provenance regression: `01d30e723d140eec1817a390d8d0bfe2a95b8d33`, `b49a62e9bede79f0a65962d7f31b9dbb408ff5dd` (also rejects each missing provenance assertion).
- Backend late-ingress cancellation regression: `e426d17b03db5afc7939325c435c71fae6f64ecd`

**Validation:** NOT RUN after these latest changes. The previously reported 57-test Flutter result predates this source/test follow-up and is not evidence for the latest revision. The new focused Flutter suite, Backend ingress/API tests, targeted Ruff/compile checks and repository-root diff check remain pending. Live Provider UI/WebView E2E remains intentionally deferred until all CPC batches are implemented. Batch 4 remains PARTIAL; no new PASS is claimed.


### CPC-001 Batch 4 — per-chunk image provenance revalidation (SOURCE; LOCAL VALIDATION PENDING)

The Desktop byte reader now rechecks the exact Request ID/generation, complete capture status, probe object, assistant node identity/connectivity and stable idle controls for every Base64 chunk. A final proof is checked after the last chunk before the WebView capture buffer is consumed. Source commit: `2d39f70e9e39dbb8fd4b7a44223ab6f9df109cec`. This is source-level hardening only; no local validation has been run after it.


## 2026-12-01 — Diffusers Batch 3 cancellation cleanup regression (NOT RUN)

**Scope:** `backend/tests/test_diffusers_offline_runtime_installer.py::DiffusersOfflineRuntimeInstallerTests.test_cancellation_before_preflight_cleans_staging_and_preserves_active_runtime`.

**Regression authored:** Seeds an existing active `offline_bundle` Diffusers Runtime record, triggers cancellation at the first staging checkpoint, and asserts that Seatbelt preflight and payload subprocess launch are not reached, the existing Registry record is unchanged, and installer-owned staging is empty.

**Source/test commit:** `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

**Validation:** NOT RUN locally after this addition. The previously reported 77 passed tests predate this test and do not cover it. No PASS is claimed. The actual target-host Seatbelt preflight remains blocked with `SIGABRT` (return code `-6`); no real package installation, Runtime publication or inference is claimed.
---

## 2026-12-01 — CPC-001 Batch 5 evidence consolidation (IN PROGRESS; NOT CLOSED)

**Scope:** Consolidate the reported focused Cloud Provider regressions, correct CPC documentation drift, and define the remaining regression-acceptance gates. This entry does not claim full CPC-001 acceptance.

**Developer-reported local validation evidence:**

- Desktop/macOS: `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` — `00:01 +57: All tests passed!`. This covers the two focused Flutter files only. Dependency resolution reported 22 newer package versions incompatible with current constraints; no package upgrades were performed.
- Backend: `pytest tests/test_provider_output_ingress.py tests/test_chat_asset_api.py` — **28 passed, 1 warning**. The warning is AnyIO's `PytestRemovedIn10Warning` concerning deprecated `CallSpec2`; it did not fail the suite.
- Backend static checks: `ruff check agent/inference/provider_output_ingress.py tests/test_provider_output_ingress.py` — **All checks passed!**
- Backend bytecode validation: `python -m compileall -q agent/inference/provider_output_ingress.py tests/test_provider_output_ingress.py` — completed without diagnostics.

These are developer-supplied local results; they were not re-executed in this authoring environment. The Flutter result validates only the two named test files; the Backend result validates only the two named pytest files. Neither result is a full-project regression result.

**Still required for Batch 5 acceptance:**

1. Run the full relevant Backend cloud-provider regression selection on the current `main` checkout, including the strict output contract, ProviderBridge, capability-profile and asset-ingress paths.
2. Run the full Desktop Flutter suite and `flutter analyze` on the current `main` checkout.
3. Run the selected local-model inference/routing/runtime non-regression suites; CPC-001 must not alter those paths.
4. Complete live macOS WebView ordinary-response smoke coverage for all five Providers.
5. Complete live image-generation capture and same-conversation Chat rendering for the four code-owned image-capable Providers (ChatGPT, Gemini, Copilot and Perplexity); Claude remains excluded from image-generation capability.
6. Verify cancellation/stale-capture cleanup and exact Request/Provider/generation correlation in the integrated path.

**Status:** focused regression evidence recorded; Batch 5 remains ACTIVE. Live WebView/provider acceptance and the full local regression matrix are not evidenced here. CPC-001 MUST NOT be marked CLOSED until the remaining gates have actual local evidence.


## 2026-12-01 — ADR-080 CU-E refused feedback-claim cleanup identity fence (NOT RUN)

**Scope:** `RequestStateManager.clear_computer_use_feedback_preparation` in `backend/agent/core/request_state.py` and regression coverage in `backend/tests/test_request_state_persistence.py`.

**Implementation evidence:** Cleanup now requires exact built-in string inputs for Request ID, Operation ID and feedback digest; it requires a built-in Request dictionary and validates stored Request ID, status, feedback Operation ID, digest and claim state types before equality. Invalid representations fail closed without in-memory mutation or Request-store writes.

**Regression authored:** `test_feedback_claim_cleanup_requires_exact_builtin_identity_values` covers string-subclass inputs and comparison-raising string-subclass values in each stored identity/claim field, and asserts that no save occurs.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime/Provider/Tool/Action operations were executed, by explicit user instruction.

**Result:** NOT RUN. No PASS is claimed. Source commit `5ec77784da0786d142c0315a00d29193f07c3845`; regression commit `3cc72a7bde561e1535a906f1f9e823a070f63e12`. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E standalone feedback-claim preparation identity fence (NOT RUN)

**Scope:** `RequestStateManager.prepare_computer_use_feedback` in `backend/agent/core/request_state.py` and regression coverage in `backend/tests/test_request_state_persistence.py`.

**Implementation evidence:** The compatibility helper now requires exact built-in string inputs, a built-in Request dictionary, and exact stored Request/status/optional Operation/feedback-claim identity representations before equality. Invalid values fail closed without mutation or Request-store writes. The canonical TaskRunner path remains the atomic scope-release/claim transition.

**Regression authored:** `test_feedback_claim_preparation_requires_exact_builtin_identity_values` covers string-subclass inputs and comparison-raising stored Request/status/Operation/claim values, asserting that no save occurs.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime/Provider/Tool/Action operations were executed, by explicit user instruction.

**Result:** NOT RUN. No PASS is claimed. Source commit `b8f1d643bafb81b9c70a97e2add0ea058e9099d4`; regression commit `1b09016f6eed4abeb97445d98ed611fd9a235139`. CU-E remains PARTIAL.

## 2026-12-01 — Diffusers standalone review routing regression (LOCAL FOCUSED TESTS PASS)

**Scope:** `desktop/test/bundled_inference_engines_section_test.dart`, specifically the standalone Diffusers Install route.

**Fix:** Commit `c634346c97d61753854af6581983437bf2e2a91e` moved `standaloneReviewRuntimeIds: const {'diffusers'}` from the llama.cpp test setup to the Diffusers test setup. The test title now says “standalone PyPI package review” rather than “signed package review”, matching the implementation's actual trust boundary: PyPI release metadata and artifact SHA-256 checks do not independently verify publisher identity or a package signature.

**Developer-reported local validation:**
- `flutter test test/bundled_inference_engines_section_test.dart --plain-name "routes Diffusers Install to its standalone PyPI package review"` — **1 test passed**.
- `flutter test test/bundled_inference_engines_section_test.dart` — **18 tests passed**.

Both commands were run by the developer on the local macOS Desktop checkout and reported `All tests passed!`. Dependency resolution noted 22 newer package versions incompatible with current constraints; no dependency upgrades were made.

**Result:** PASS for this focused widget-test file and the Diffusers route regression only. This is not a full Desktop suite, full-project analysis, package signature/provenance verification, or live macOS installation acceptance.


## 2026-12-01 — ADR-080 CU-E atomic claim and Worker lifecycle-state fence (NOT RUN)

**Scope:** `RequestStateManager.release_operation_scope_and_prepare_computer_use_feedback` and `run_computer_use_feedback_dispatch_admission` in `backend/agent/core/request_state.py`; regression coverage in `backend/tests/test_request_state_response_contract.py`.

**Implementation evidence:** Both boundaries now require a built-in Request dictionary and exact built-in lifecycle/claim strings before equality. Claim preparation requires `awaiting_computer_use`, Computer Use enabled and execution admission absent/`None` or explicitly false. Worker admission independently requires `queued`, the exact feedback Operation/digest/queued claim, Computer Use enabled and execution admission absent/`None` or explicitly false. Invalid values fail closed before persistence or admission callback invocation.

**Regression authored:** `test_feedback_claim_and_dispatch_require_builtin_lifecycle_state` covers custom Request mappings, string-subclass lifecycle values and already-admitted Request state; it asserts no save/callback for invalid state.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime/Provider/Tool/Action operations were executed, by explicit user instruction.

**Result:** NOT RUN. No PASS is claimed. Initial source commit `154c26b3ddd56420c9525673c7e7d835bfae9447`; compatibility follow-up `791fdbd2da8da992079fec2f839bfbda43855498`; regression commit `5d214adf05e8e6f05ae7a2bb5d69494bea94e703`. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup feedback recovery identity fence (NOT RUN)

**Scope:** `RequestStateManager.recover_interrupted_requests` in `backend/agent/core/request_state.py` and `backend/tests/test_request_state_recovery.py`.

**Implementation evidence:** Startup enumeration now requires exact built-in string Request-store keys, a built-in Request dictionary, and exact built-in embedded Request ID/status values before copying. Live Request identity/status are revalidated under the admission lock before persistence. Specialized feedback-dispatch interruption classification requires exact built-in feedback-state, Operation ID and digest strings; malformed claim metadata follows generic interrupted recovery and cannot trigger the specialized classification.

**Regression authored:** `test_feedback_restart_recovery_requires_exact_builtin_claim_metadata` covers valid specialized recovery, malformed feedback-state subclasses, untrusted status/embedded identity subclasses and custom Request mappings; independent valid candidates continue.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime/Provider/Tool/Action operations were executed, by explicit user instruction.

**Result:** NOT RUN. No PASS is claimed. Source commit `070a1e1c564a7b9aef3e1bb7285c8e56c0c71ca3`; regression commit `2cce58020086d7ad67fdb40ac7f46ff50f607b60`. CU-E remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 5 Backend regression rerun (FAIL; FIX COMMITTED; RETEST PENDING)

**Developer-reported command:** the nine-module `python -m unittest` selection covering Provider output ingress, Chat asset API/manager, terminal conversation persistence, ProviderBridge execution/dynamic runtime/cancellation, strict Provider output contract and Provider capability profiles.

**Observed result:** **121 tests run; 2 failures.** Both failures are in `tests.test_provider_output_ingress`:
- `test_response_bridge_fails_closed_when_image_only_media_is_missing`
- `test_response_bridge_returns_typed_image_only_artifact_without_provider_prose`

Both failures were caused by process-global dynamic Provider runtime configuration taking precedence over the patched legacy/static Provider lookup. The first consequently returned `Provider not connected`; the second returned unsuccessful. Inspection of `ProviderBridge._resolve_provider` confirms that a configured runtime definition registry takes precedence over the legacy `get_provider` lookup. The tests now explicitly isolate `_runtime_provider_manager` and `_runtime_definition_registry` to `None` while exercising the legacy adapter path.

**Developer-reported static validation:** Ruff reported two remaining `I001` findings in `backend/api/providers.py` and `backend/api/task.py`. Import ordering was corrected in both files. `compileall` and `git diff --check` completed without diagnostics in the supplied terminal transcript.

**Follow-up commits on `main`:**
- Regression isolation: `36e7b99488856fdcbe4defe746895ac4321e4137`
- Provider API import ordering: `6b03a9ff89a794565d5f61b0f1fb595d3161639a`
- Task API import ordering: `e6dba9972b39034987e6ceaf01469b4f79d5fd6b`

**Retest required:** rerun the exact nine-module unittest command and the exact Ruff command against the updated `main` checkout. The current 121-test run remains FAIL; no PASS is claimed for the corrected revision yet. The transcript also contains three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` RuntimeError diagnostics and many reconciliation identity/state mismatch diagnostics; these are retained as follow-up observability signals, not reclassified as additional unittest failures.

**Status:** CPC-001 Batch 5 ACTIVE; Backend regression acceptance pending corrected-revision local evidence.


## 2026-12-01 — CPC-001 Batch 5 Backend regression rerun (121 PASS; RUFF FIX COMMITTED; RETEST PENDING)

**Developer-reported local command:** the nine-module `python -m unittest` selection covering Provider output ingress, Chat asset API/manager, terminal conversation persistence, ProviderBridge execution/dynamic runtime/cancellation, strict Provider output contract and Provider capability profiles.

**Observed result:** `Ran 121 tests in 1.159s — OK`. Both previously failing Provider output-ingress response-bridge tests now pass on the updated `main` checkout. This is a focused nine-module Backend regression selection, not the full Backend suite.

**Static validation:** the supplied Ruff command still reported two `I001` import-order findings in `backend/api/providers.py` and `backend/api/task.py`. The import blocks have now been reordered to Ruff's reported canonical order in commits:
- `554e1f980cddfad8c6b1e8acb1bc386e3c5b4261` — Provider API imports.
- `7bdb7ed3d653d11018689ca664fcdaf0469d8b30` — Task API imports.

The developer reported that targeted `python -m compileall -q` and `git diff --check` completed without diagnostics before these import-only corrections. Ruff has **not yet been rerun** against the corrected imports; no Ruff PASS is claimed.

**Observability follow-up:** the unittest transcript includes numerous `REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH` diagnostics and three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` diagnostics with `error_type=RuntimeError`. They did not fail this test run, but remain unresolved follow-up signals and are not classified as harmless or accepted without investigation.

**Status:** Backend nine-module regression selection PASS (121 tests). Ruff retest pending. CPC-001 Batch 5 remains ACTIVE; full Backend/Desktop regression, local-model non-regression and live macOS WebView/image-rendering acceptance remain outstanding.


## 2026-12-01 — CPC-001 Batch 5 Ruff retest (FAIL; import grouping/order corrected; retest pending)

**Developer-reported command:** the focused Ruff check over the 14 Backend implementation/test files listed in the terminal transcript.

**Observed result:** Ruff still reported two `I001` findings:
- `backend/api/providers.py`: `httpx` and `fastapi.APIRouter` must remain in the same third-party import block (no blank line between them).
- `backend/api/task.py`: standard-library `import uuid` must precede `from collections.abc import Mapping`.

**Corrections committed directly to `main`:**
- `327cea29448b219092b90a6b7c4be50e04a313d3` — remove the unintended blank line between the third-party imports in `backend/api/providers.py`.
- `020df517ef92a9f0db599bcff6594f4259a49eae` — match Ruff's reported standard-library import ordering in `backend/api/task.py`.

No Ruff PASS is claimed for these latest commits because the developer has not rerun the command against them. The earlier 121-test Backend selection remains developer-reported PASS on the preceding revision; the import-only commits have not yet been locally revalidated.

**Status:** CPC-001 Batch 5 ACTIVE. Await corrected-revision Ruff result; reconciliation identity/state mismatch and resource cleanup RuntimeError diagnostics remain separate observability follow-ups.



## 2026-12-01 — ADR-080 CU-E feedback-resume built-in snapshot fence (NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Parent Request and initial Session snapshots now require exact built-in dictionaries before field access. The final Worker Session re-read is independently fenced; resource-budget metadata is checked before equality comparison. Regression source covers custom Request/Session mapping rejection and preservation of the durable feedback claim when the final Worker Session guard receives a custom mapping.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Worker task dispatch, Tool/Action execution, Computer Use operation, macOS/TCC or E2E validation was run, per explicit user instruction.

**Evidence:** Source commits `581907f7b26f6380aeb5eead0e77a95ba5e1deef` and `5ee2221c4b7e4354fe03a2cc593b9e4593e100ca`; regression commit `466296c85d382005837bc7ae7619732647bdf456`.

**Status:** NOT RUN. No PASS is claimed. ADR-080 CU-E remains PARTIAL.


## 2026-12-01 — ADR-127 exact Ruff import-section whitespace correction

The developer supplied `ruff check --diff api/providers.py api/task.py` output. Ruff's only requested changes for these two files were removal of one excess blank line between the final third-party/local import and the following module-level logger assignment. Applied those exact whitespace-only changes directly on `main`:
- `backend/api/providers.py`: remove one extra blank line before `_logger = logging.getLogger(__name__)`.
- `backend/api/task.py`: remove one extra blank line before `logger = logging.getLogger(__name__)`.

**Validation:** the developer-provided `ruff check --diff` output is the evidence used to make this correction; Ruff has not yet been rerun after the change. No lint PASS is claimed. The focused Backend unittest evidence (87 tests) remains separate and unchanged. Resource-cleanup RuntimeError diagnostics and terminal reconciliation identity/state mismatch signals remain follow-up items; full Flutter validation and live Provider WebView-to-Chat acceptance remain pending.


## 2026-12-01 — ADR-127 targeted Ruff diff verification (NO DIFF)

**Developer-reported command:** `ruff check --diff api/providers.py api/task.py`.

**Observed result:** command completed with empty output after the whitespace-only corrections. Ruff proposed no further changes for either file. This verifies only that these two files have no remaining Ruff diff under this command; it is not evidence that the broader 14-file Ruff check passes.

**Next validation:** run the previously supplied full 14-file `ruff check` command against the updated `main` checkout. CPC-001 Batch 5 remains ACTIVE; no full Ruff PASS or CPC-001 closure is claimed.


## 2026-12-01 — CPC-001 Batch 5 targeted Backend Ruff validation (PASS)

**Developer-reported commands:**
- `ruff check --diff api/providers.py api/task.py` — completed with empty output.
- The focused 14-file `ruff check` selection covering the listed Backend inference, execution, provider, API and regression-test modules — **All checks passed!**

**Result:** PASS for the exact 14 files in the supplied command on the updated local `main` checkout. This does not claim a full-repository Ruff pass, full Backend test-suite pass, or CPC-001 Batch 5 closure.

**Status:** The previously recorded 121-test focused Backend regression selection remains PASS. CPC-001 Batch 5 remains ACTIVE; full Backend/Desktop regression, local-model non-regression and live macOS WebView/image-rendering acceptance remain outstanding.


## 2026-12-01 — CPC-001 Batch 5 full Desktop test and analysis report (TEST PASS; ANALYZER INFO FINDINGS)

**Developer-reported local validation:** From the Desktop checkout:
- `flutter test` — terminal progress reached `00:25 +772: All tests passed!`. Recorded as the developer-reported full Desktop test command/result; the supplied transcript does not include the exact invocation or an explicit test-file scope beyond the `desktop` working directory.
- `flutter analyze` — completed with **140 info-level findings** and no error- or warning-level diagnostics shown in the supplied output. Findings include style lints in `computer_use_operation_runner.dart`, `computer_use_operation_service.dart`, `macos_visual_capture_service.dart`, `native_inference_service.dart`, `native_inference_tuning_settings.dart`, `webview_bridge_service.dart`, `conversation_timeline.dart`, and several test files. This is not a clean analyzer result; no source changes were made to silence these findings.
- Dependency resolution succeeded. It reported 22 packages with newer versions incompatible with the current dependency constraints; no dependency upgrades were performed.
- The supplied test transcript also contains `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false status=invalid_request`. Their expected/unexpected status cannot be determined from this output alone; retain them as diagnostics pending correlation with the relevant test.

**Evidence boundary:** These are developer-supplied local results and were not re-executed here. The test result is recorded as reported; the analyzer completed with info-level lint findings, not a clean analysis. No live macOS WebView/provider smoke, image capture/rendering, or integrated cancellation/correlation acceptance is claimed.

**Status:** Desktop test gate reported PASS (772 tests as shown); Desktop analysis completed with 140 info findings. CPC-001 Batch 5 remains ACTIVE and MUST NOT be marked CLOSED until remaining Backend/local-model and live macOS acceptance gates have evidence.


## 2026-12-01 — CPC-001 Batch 5 local-model non-regression gate defined (NOT RUN)

**Main update:** Commit `992f8458900f892801fa3d6f03370278b128de09` adds an explicit developer-local acceptance selection to `docs/protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md`, sourced from the existing Native Inference, GGUF, Desktop testing and UMRMP Batches 09–13 contracts.

**Defined Backend selections:** direct llama.cpp/GGUF adapter, planning, metadata parser, foundation and generation tests; followed by Native Inference API, runtime compatibility, consent, adapter dispatch, Batch 09–13 acceptance, install-operation and activation lifecycle tests.

**Defined Desktop selection:** Discovery Runtime, Native Inference tuning settings, Native Inference service and local Provider definition tests.

**Safety/evidence boundary:** This is a test-plan/documentation update only. No local test command was executed by the assistant, and no PASS is claimed. The opt-in real-model E2E remains disabled unless its immutable model coordinates and executable are explicitly configured; it must not trigger an unintended large model download. A skipped opt-in E2E is not real-inference evidence.

**Next action:** developer runs the exact commands now recorded in the CPC contract on the current `main` checkout and supplies the complete terminal output. Record that output separately before advancing to live macOS Provider acceptance. CPC-001 Batch 5 remains ACTIVE.


## 2026-12-01 — ADR-080 CU-E bounded canonical feedback JSON tree (VALIDATION NOT RUN)

**Scope:** backend/agent/computer_use/operation_feedback.py, backend/tests/test_operation_feedback.py and backend/tests/test_computer_use_operation_feedback.py.

**Implementation evidence:** Both persisted feedback validators now validate the complete digest-bound value before field inspection. Only exact built-in JSON containers/scalars and exact built-in string object keys are accepted; cyclic, custom, non-JSON, over-depth and over-size structures fail closed. Canonical serialization still rejects non-finite numbers. The top-level projection must be an exact built-in dictionary.

**Regression source added:** Nested custom Mapping, custom list, string subclass, invalid nested value, cyclic structure, excessive nesting and custom approval-feedback mapping cases.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static check, Provider call, Tool dispatch, Computer Use operation, macOS/TCC or E2E command was executed, by explicit user instruction.

**Result:** NOT RUN. No PASS/FAIL claim. CU-E remains PARTIAL; local validation evidence is still required before acceptance.

Source commit: 1feeae643c3ef8b8dd78a396a26b36c1d7fb4b9b.
Regression commits: 2c69c084fd3638c22b43c0bb84ad26ada310c213, 05ed42b2f0014b77626c048f2717a658697a8570, 4f244932888b89fc660e3f251900099682efbb00.


CU-E bounded traversal follow-up: the canonical JSON tree walker now checks remaining node budget before expanding each built-in container, preventing an oversized list/dictionary from causing an unbounded traversal-stack allocation. Added a wide-tree regression source. Source follow-up: a20a6e7221842b46f9654340b31859a4b6e7c89c. Regression follow-up: 128aa3d0eb83818f71cfa1f8572036da6ab629c6. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


CU-E traversal-budget correction: the bounded walker now accounts for both already-pending nodes and the next container's children before expansion, so aggregate breadth cannot exceed the 4096-node work bound. Regression source covers nested breadth in addition to a wide single container. Source follow-up: d2f75f8ca409c47b7eb33e85c5175088f875d495. Regression follow-up: 4ccf1596ca2faa6d5a88f77c4455ae46c0e63a12. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


Regression fixture refinement: the nested-breadth case now exceeds the aggregate 4096-node bound after accounting for the enclosing feedback object and sibling values. Regression source commit: 20464e09fe160a76030249d2c506127d2a97e30d. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — CPC-001 Batch 5 local-model regression report (BACKEND PARTIAL PASS; DESKTOP SELECTION BLOCKED)

**Developer-reported Backend output:** The second Backend unittest command in the Batch 5 selection completed with `Ran 226 tests in 4.725s — OK (skipped=1)`. The single skipped test is `test_pinned_download_to_local_gguf_generation`, explicitly disabled unless `MYAGENT_RUN_REAL_MODEL_E2E=1` is set. No real-model download or generation evidence is claimed. The supplied transcript does not include the output for the first Backend command (llama.cpp adapter/planning/parser/foundation/GGUF generation selection); that command remains unverified and must not be inferred PASS from the 226-test result.

**Backend diagnostic signals retained:** The same output contains repeated `REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH` records across both UUID-like and named test request IDs, plus three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` records with `error_type=RuntimeError`. These messages appeared alongside a successful unittest exit, but their semantics/expectedness are not established by the transcript. They remain unresolved diagnostics and are not classified as harmless or as test failures without correlation to their emitting tests and lifecycle state.

**Developer-reported Desktop output:** The prescribed command did not complete successfully. Flutter reported that `test/discovery_runtime_section_test.dart` does not exist and ended at `+156 -1`. Repository inspection on current `main` confirmed that path returns 404. The other three paths in the command exist, but this invocation is not accepted as a passing Desktop selection. The CPC contract was corrected in commit `df1fc8f6e2694280d9124dad9e5c1843e377c907` to use the existing `test/managed_runtime_inference_section_test.dart`; this replacement does not establish direct `DiscoveryRuntimeSection` widget coverage, which remains a documented gap.
**Next actions:** (1) provide the complete output of the first Backend command; (2) rerun the corrected Desktop command from `desktop/` using the current `main` contract; (3) correlate the reconciliation and cleanup diagnostics with their originating tests and Request lifecycle records before treating them as resolved. No assistant-side local tests were run.

**Status:** Backend Batch 5 local-model selection is PARTIAL (226-test second group PASS; first group output missing; opt-in real-model E2E skipped). Desktop selection is NOT PASS due to a stale test path. CPC-001 Batch 5 remains ACTIVE; no live macOS Provider/image/cancellation acceptance is claimed.


## 2026-12-01 — CPC-001 Batch 5 corrected Desktop local-model regression selection (PASS)

**Developer-reported command (run from `desktop/`):**
```bash
flutter test \
  test/managed_runtime_inference_section_test.dart \
  test/native_inference_tuning_settings_test.dart \
  test/native_inference_service_test.dart \
  test/services/provider_definition_service_test.dart
```

**Observed result:** Flutter completed with `00:17 +159: All tests passed!`. This is a PASS for the four-file Desktop local-model regression selection only. It supersedes the earlier blocked invocation that referenced the nonexistent `test/discovery_runtime_section_test.dart`; it does not close the documented direct `DiscoveryRuntimeSection` widget-coverage gap.

**Dependency note:** Dependency resolution succeeded. Flutter reported 22 packages with newer versions incompatible with the current dependency constraints; no dependency upgrades were performed.

**Evidence boundary:** This is developer-supplied local output and was not re-executed by the assistant. It does not establish a full Desktop suite or `flutter analyze` result, and it does not satisfy live macOS Provider/image-rendering/cancellation acceptance. The missing first Backend local-model command output and unresolved Request terminal reconciliation/resource-cleanup diagnostics remain outstanding.

**Status:** Corrected four-file Desktop local-model selection PASS (159 tests as reported). CPC-001 Batch 5 remains ACTIVE; no closure is claimed.


## 2026-12-01 — ADR-080 CU-E approval-rejection retry exact-ledger type fence (SOURCE + REGRESSION; NOT RUN)

**Scope:** `backend/api/computer_use_approvals.py::_has_durable_approval_rejection_event` and `backend/tests/test_computer_use_operation_api.py`.

**Implementation:** The released-scope retry proof now requires exact built-in Request/Session/event/payload dictionaries and a built-in list ledger; immutable binding values and ApprovalDecided candidate identifiers/decision fields are type-fenced before comparison. The complete ledger is validated before accepting a match, and malformed late entries cannot be hidden by an earlier valid event. Regression source covers list/dict/string subclasses and equality-raising candidate identity values.

**Evidence:**
- Source commit: `b07730887ccb1fba507fd673cf0f64b6b2dd380f`.
- Regression commit: `e6b8fd8447b8d3370a5ee868bb83a0a13a19829c`.
- Tests: NOT RUN.
- Ruff / formatting / compileall / static checks: NOT RUN.
- Provider, Tool, Computer Use, Desktop and E2E: NOT RUN.
- No PASS is claimed. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E complete feedback-candidate validation before selection (SOURCE + REGRESSION; NOT RUN)

**Scope:** `backend/agent/task_runner.py` live feedback resume and startup feedback recovery; `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation:** Added one shared durable-ledger selector that validates the complete list, all event/payload containers and every feedback candidate's identity/status/decision/digest/projection/outcome types before selecting the latest resumable event. Malformed older candidates cannot be hidden by a valid newer event. Startup recovery uses the same selector and isolates a malformed candidate from independent Requests. The live path retains `resolved_feedback_invalid` for malformed outcome values on the requested Operation.

**Evidence:**
- Source commits: `e1c2ef62c824b9e78f682185c8e77ed9b3185261`, `bc69edc1dcf0f5834185fc3fc273279728921157`.
- Regression commit: `a7b14ac4e5d298f1b32360406a9884b025ce1140`. Follow-up caller Request identity fence source: `22281bc5798c4f6ed96644c2996bda9890aa15fc`; regression: `ed8f4ebfb36bf7636f12fa2ba96b632809cb535c`.
- Tests: NOT RUN.
- Ruff / formatting / compileall / static checks: NOT RUN.
- Provider, Tool, Computer Use, Desktop and E2E: NOT RUN.
- No PASS is claimed. CU-E remains PARTIAL.


## 2026-12-01 — CPC-001 Batch 5 live ChatGPT WebView smoke (FAIL-CLOSED; ROOT CAUSE DIAGNOSTICS PENDING)

**Developer-reported live macOS test:** A real ChatGPT WebView interaction submitted the request `say hello`. ChatGPT visibly returned:
```text
MYAGENT_RESPONSE_BEGIN_991738072abb901ab372
Hello! 👋
MYAGENT_RESPONSE_END_991738072abb901ab372
```
The associated Request ID was `88dc93fb-6622-4ba7-9c0c-893310d65f9c`. The response marker token is consistent with the Backend contract, which derives the 20-character token as the first 20 hex characters of SHA-256(Request ID). The Request lifecycle nevertheless ended `failed` with `reason=outbound_prompt_mismatch` and an empty result.

**Code-path interpretation:** In `desktop/lib/services/webview_bridge_service.dart`, the ChatGPT bridge sets this failure when the captured `/backend-api/f/conversation` POST JSON does not contain an exact string value equal to the prompt passed to `WebViewBridgeService.send`. This gate runs before the Backend can accept the returned response. The visible assistant answer and matching request-specific response markers therefore demonstrate that ChatGPT produced a correlated-looking response, but they do not prove that the Desktop exact outbound-body check passed. The failure is at the Desktop outbound-prompt verification boundary, not evidence of a ChatGPT connection failure or a Backend response-marker mismatch.

**Unresolved diagnosis:** The developer supplied the prompt text visible in ChatGPT, but not the corresponding Desktop diagnostic line:
`CHATGPT OUTBOUND PROMPT REJECTED request=... status=... body_length=... source=... parse=... expected_chars=... strings=... longest_string_chars=...`
Without those bounded metadata values, it is not yet possible to distinguish a prompt/body mismatch from serialization/normalization or capture-shape behavior. Do not relax the fail-closed exact-body check or accept the response based only on the visible markers.

**Next evidence required:** provide the exact `CHATGPT OUTBOUND PROMPT REJECTED` debug line for Request ID `88dc93fb-6622-4ba7-9c0c-893310d65f9c`, plus any immediately preceding `BRIDGE REQUEST SUBMIT` line for the same Request. Do not provide cookies, tokens, full network bodies or other private request contents.

**Status:** Live ChatGPT smoke FAIL at outbound-prompt verification; response generation visibly occurred, but MYAGENT correctly did not mark the Request completed. CPC-001 Batch 5 remains ACTIVE. No acceptance PASS or closure is claimed.


## 2026-12-01 — ADR-080 CU-E bounded feedback source snapshots and reconciliation ledger (NOT RUN)

**Scope:** backend/agent/computer_use/operation_feedback.py, backend/agent/computer_use/session_lifecycle.py, and the focused feedback/reconciliation regression modules.

**Implementation:** Both feedback builders now require exact built-in Session/Operation dictionaries and validate their complete bounded canonical JSON source trees before field access. Both feedback replay validators independently validate the Session snapshot and exact Operation identity/status/digest arguments. Cross-store terminal Operation reconciliation validates Request/Operation/fresh Session snapshots and the complete prior Session event ledger before accepting OperationVerified/Reconciled evidence.

**Evidence:**
- Source commits: 29a73a57f38113e50c79930e212ccd554903ffcb, a2b7373efd2e21e55362d1dc640d5e65d47562df.
- Regression commits: 777031c18511cb22d1ed5aee1f165ca89b4950cd, 1c6b610385d6b8fbad48e3ae8fc7bc339be101fd, 3477a8b7b028d15d6605b8dc175ef1f03e776945.
- pytest / unittest: NOT RUN.
- Ruff / formatting / compileall / type/static checks: NOT RUN.
- Provider calls, Tool dispatch, real Computer Use, macOS/TCC and E2E: NOT RUN.
- No PASS is claimed. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E terminal Request reconciliation identity fence (NOT RUN)

**Scope:** backend/agent/computer_use/session_lifecycle.py shared Request/Session binding and terminal Request-to-Session reconciliation; backend/tests/test_computer_use_task_session_lifecycle.py.

**Implementation:** Shared immutable binding now rejects mapping subclasses and requires exact built-in strings for all compared fields. Terminal Request reconciliation validates the complete bounded Request and fresh Session snapshots before lifecycle reads or event writes and requires an exact active Operation ID before ReconciliationRequired.

**Evidence:**
- Source commit: cca24399e93ded3a0425716a2a0d51cefce36b62.
- Regression commit: 20793cae1a0f61c94a6cab95d616b16f3d5933e2.
- pytest / unittest, Ruff, formatting, compileall and static checks: NOT RUN.
- Provider, Tool, real Computer Use, macOS/TCC and E2E: NOT RUN.
- No PASS is claimed. CU-E remains PARTIAL.


## 2026-12-01 — CPC-001 Batch 5 repeated ChatGPT macOS WebView smoke (FAIL-CLOSED; prompt mismatch localized)

**Developer-reported local command/session:** Backend was started with `backend/scripts/run_local_backend.sh` and Desktop with `flutter run -d macos`. Backend health returned HTTP 200; Flutter built and launched the macOS app; ChatGPT WebView loaded; controller/register and `POST /api/v1/providers/chatgpt/send` returned HTTP 200. This is runtime startup/transport evidence, not request acceptance.

**Request evidence:** Request ID `35fcae80-0aa3-4e47-a48f-d327ff0af511`, Provider `chatgpt`, ordinary execution, expected prompt length 1497. The WebView bridge logged JS bridge smoke, WebKit preflight and network probe installation PASS, then entered sending/streaming. The exact outbound diagnostic was:

```text
CHATGPT OUTBOUND PROMPT REJECTED request=35fcae80-0aa3-4e47-a48f-d327ff0af511 status=mismatch body_length=2523 source=init_string parse=parsed expected_chars=1497 strings=21 longest_string_chars=1497 same_length_strings=1 best_prefix_chars=37 best_suffix_chars=15 first_difference_index=37
```

**Interpretation:** The POST body was obtained from `init.body` and parsed successfully. Exactly one JSON string had the expected 1497-character length, but it was not byte-/character-for-character equal to the expected prompt: the closest same-length candidate shared 37 leading and 15 trailing UTF-16 code units, with its first difference at index 37. The request therefore correctly terminated as `outbound_prompt_mismatch`; no response was accepted. This localizes the mismatch to prompt content/serialization between the expected Bridge prompt and the string captured in the outgoing conversation body. The metadata does not identify the differing character or prove whether the transformation occurred in composer insertion, Provider editor state, or request serialization. Do not weaken exact matching.

**Separate runtime signals:** Startup also emitted many `REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH` records, three distinct `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` Request IDs with `RuntimeError`, `RuntimeExtensionStateError`, `RuntimeConsentCandidateProviderError`, and `COMPUTER_USE_FEEDBACK_RECOVERY_SESSION_BINDING_INVALID`. Their emitting Requests/tests and causal relationship are not established; keep them unresolved and do not attribute them to the ChatGPT prompt mismatch. The image-generation providers endpoint returned HTTP 503 twice; this is separate from the ordinary ChatGPT text request and is not image-capture evidence. Development Runtime acquisition was disabled because no Debug trust config path was supplied.

**Validation boundary:** Developer-supplied macOS runtime transcript only; no assistant-side local execution. This is a repeat live ChatGPT smoke FAIL at outbound-prompt verification, despite successful app startup and WebView/HTTP preflight. It is not a PASS for ordinary-response acceptance. CPC-001 Batch 5 remains ACTIVE. No source fix or relaxation of the fail-closed check is claimed.

## 2026-12-02 — Diffusers Seatbelt base-executable access retry (FAIL)

**Command (developer-local, macOS):** `python -m pytest tests/test_diffusers_offline_sandbox.py -q`

**Observed result:** 1 failed, 11 passed, 1 warning. The macOS integration regression failed while creating a copied venv. Process exit code was 1; bounded stderr was:

```text
Error: [Errno 1] Operation not permitted: '/opt/homebrew/opt/python@3.14/bin/python3.14'
```

**Interpretation:** The prior exact lexical/resolved file-read and executable-mapping rules did not permit the metadata operation required on the Homebrew base interpreter path. The exact failing Seatbelt operation is not independently identified by this output.

**Follow-up source/test:** Added exact `file-read-metadata` grants for the lexical and resolved host/base interpreter files, preserving directory-only ancestor metadata grants and denying broad Homebrew subtree reads. Regression asserts the exact base-executable metadata literals.

**Follow-up validation:** NOT RUN yet. This entry records the supplied failing run only; it is not a PASS. No package installation, Registry activation or inference is claimed.

**Commits:** failed revision `0cd6d4cd47e96e0cda957fe8ede5d00c75249d54`; follow-up source `4a7609124a38c96768a3385f5d6e12fd7e81c11e`; regression `5900a9ffbd5a9c7a8a64e0701d3376ebda78a7a1`.

**Status:** Diffusers Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-01 — ADR-080 CU-E exact Session lifecycle scalar fence (NOT RUN)

**Scope:** `backend/agent/task_runner.py` initial Session proof, terminalization guard, atomic feedback-claim guard and final Worker Session guard; `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation:** Added a shared exact-type predicate for Session ID, positive revision, lifecycle status, cancellation state and active-slot identifiers. Fresh Session snapshots are validated before comparing them with the initially validated snapshot, preventing custom scalar equality from executing at feedback authorization boundaries. A regression source case uses an equality-raising revision value and asserts that scope release and Worker submission are not reached.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Worker dispatch, Tool/Action execution or E2E validation was run, per explicit user instruction.

**Result:** Source and regression code committed; validation NOT RUN. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** source `d9d1ed08c89f248e8f29e1eb4b318d2435f71880` / `d235f6b2f9b371854fcec29dadc22fb68d1ddb1e, `2b4464a40d37b071a85bb27f29d5b92b19409c54``; regression `45b8fa93e6dfcce63acfa31a47d01a816b2092b8`.


## 2026-12-01 — Project/Conversation context ownership isolation (SOURCE + REGRESSION; VALIDATION PENDING)

**Scope:** ExecutionEngine resolves ProjectContext by Project ID, excludes response-only CHAT/QUESTION requests from Project task history and omits unrelated Project context from their response envelope. Removed the production global ContextEventListener subscription that previously persisted cross-request Provider/action events into the default Project. Provider/action metadata is now written through the context selected for the owning Project. Added regression source in `backend/tests/test_execution_engine_context.py` for two-project isolation and single-/multi-Provider response-only Chat exclusion.

**Validation:** NOT RUN by assistant. Required developer-local command from `backend/`: `python -m unittest tests.test_execution_engine_context tests.test_context_event_listener -v`. Then run the focused execution-engine/provider regression selection that covers single-provider, multi-provider and action execution paths. No test PASS is claimed. Check `git diff --check` and targeted Ruff for changed Python files.

**Boundary:** Conversation transcripts remain stored by Conversation ID in `data/conversations`; Project context remains stored by Project ID in `data/projects`. Existing default-project records are preserved; no migration/deletion was performed. Provider identity does not select or own memory. Conversation deletion still deletes the Conversation transcript through the existing ConversationStore API.

## 2026-12-02 — ADR-080 CU-E retain terminal cleanup after initial Request snapshot-copy failure (SOURCE + REGRESSION; NOT RUN)

**Scope:** `RequestStateManager.snapshot_requests`, terminal cleanup retry eligibility, and `backend/tests/test_request_state_response_contract.py`.

**Implementation:** When an individual Request deep-copy fails during initial snapshot enumeration, an exact built-in Computer Use Request with an exact built-in terminal status is now retained in `_terminal_cleanup_pending`. The candidate remains unchanged and omitted from that pass; independent snapshots continue. A regression source case covers a transient first-copy failure followed by a successful retry and callback.

**Validation:** NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks, `git diff --check`, runtime, Worker, Provider, or OS operations were executed. No PASS is claimed.

**Commits:** source `25eb26babdac6914b2835c7f2027faa3cd911c48`; regression `e5164c8470d681207573a4f331b2c4d5a6edf7ec`.

**Status:** CU-E remains PARTIAL.



## 2026-12-02 — Diffusers Seatbelt sysconfig alias follow-up (VALIDATION PENDING)

Developer-provided command: `python -m pytest tests/test_diffusers_offline_sandbox.py -q`. Result before the current follow-up: **1 failed, 11 passed, 1 warning**. The failing integration test reported `Operation not permitted` for `/opt/homebrew/opt/python@3.14/bin/python3.14`. Path diagnostics established that this configured BINDIR executable is a symlink resolving to the same verified CPython binary recorded by `sys._base_executable`.

The runner now grants access only to that exact configured alias after checking its resolved target equals the verified base executable. Regression coverage was added. Rerun the focused test, targeted Ruff, compileall and `git diff --check` after syncing the new commits. **No PASS is recorded.** Real offline installation, Registry activation and MPS inference remain unverified; Seatbelt remains BLOCKED pending target-host validation.


## 2026-12-02 — Project/Conversation context focused validation (PASS; local working tree)

**Developer-reported commands (run from `backend/`):**
```bash
.venv/bin/ruff check --fix core/agent_container.py
.venv/bin/ruff check \
  core/agent_container.py \
  agent/execution/execution_engine.py \
  tests/test_execution_engine_context.py

git diff --check
.venv/bin/python -m unittest \
  tests.test_execution_engine_context \
  tests.test_context_event_listener -v
```

**Observed results:** Ruff auto-fix reported `All checks passed!`; the subsequent targeted Ruff check also reported `All checks passed!`; `git diff --check` emitted no diagnostics. The focused unittest selection reported **5 tests passed**: Project-context isolation by Project ID, exclusion of response-only Chat and multi-Provider responses from Project memory/task history, task update after execution, and execution-event context updates.

**Evidence boundary:** This is developer-supplied local output; the assistant did not execute these commands. The Ruff auto-fix modified the developer's local working tree; this log entry does not claim that resulting `core/agent_container.py` change has been committed to `main` or that the exact local tree is identical to the repository head. The five tests validate the listed Project-context and event-listener behaviors only.

**Remaining acceptance gaps:** Per-Conversation context isolation for the main chat UI and deletion of a Conversation's associated context on chat deletion are not established by these tests. Project/Conversation context ownership work remains PARTIAL until those lifecycle paths and regressions are implemented and validated.


## 2026-12-02 — Seatbelt Homebrew opt/bin alias diagnosis and follow-up (VALIDATION PENDING)

**Developer-provided diagnostic:** `sys._base_executable` resolves to `/opt/homebrew/Cellar/python@3.14/3.14.6/Frameworks/Python.framework/Versions/3.14/bin/python3.14`. The exact EPERM path `/opt/homebrew/opt/python@3.14/bin/python3.14` exists as a symlink and strict-resolves to that same executable. Its symlink components are `/opt/homebrew/opt/python@3.14` and `/opt/homebrew/opt/python@3.14/bin/python3.14`.

**Implementation follow-up:** The runner derives the Homebrew formula-prefix `bin` alias only for the expected CPython framework layout, requires an exact symlink, and verifies its strict target equals the already validated base executable. It adds exact-file read/metadata/executable-mapping grants, metadata-only ancestor traversal and metadata grants for exact symlink components. No broad Homebrew subtree permission or unsandboxed fallback is introduced.

**Regression source:** `backend/tests/test_diffusers_offline_sandbox.py` now asserts this exact alias policy when available.

**Commits:** source `be863e241a462134df68a88c8da4563826ac487d`; regression `aef1bb7784745a3ea4ffb81a24fe036978a2c53b`.

**Commands after this follow-up:** NOT RUN. The preceding developer-local run remains **1 failed, 12 passed, 1 warning**. Re-run focused pytest, Ruff, compileall and `git diff --check` after pulling these commits.

**Status:** Validation pending; macOS Seatbelt integration remains BLOCKED. No installation, Registry activation or MPS inference is claimed.

## 2026-12-02 — CPC-001 Batch 5 focused WebView bridge Flutter regression (PASS; developer-local)

**Developer-reported command (run from `desktop/`):**
```bash
flutter test test/services/webview_bridge_service_test.dart
```

**Observed result:** Dependency resolution succeeded. Flutter reported 22 packages with newer versions incompatible with the current dependency constraints; no package upgrades were performed. The focused test suite completed with `00:01 +47: All tests passed!` (47 tests passed, zero failures).

**Output diagnostics:** The run printed negative-path messages for retired interaction modes, missing test controllers, and a semantic marker-token mismatch case. Despite those expected test-path diagnostics, the test process completed successfully. These lines are recorded as test output and are not independently classified as runtime defects.

**Evidence boundary:** This is developer-supplied local test output; the assistant did not execute the command. It validates the focused Flutter WebView bridge test suite, including the bounded numeric UTF-16 code-unit mismatch-diagnostic formatter coverage. It does NOT establish that the live ChatGPT `outbound_prompt_mismatch` is fixed. A repeated live macOS ChatGPT smoke and inspection of the new `expected_code_units` / `actual_code_units` metadata are still required.

**Status:** Focused WebView bridge Flutter regression PASS (47 tests). CPC-001 Batch 5 remains ACTIVE; no root-cause resolution or closure is claimed.

## 2026-12-02 — Project/Conversation context deletion lifecycle Ruff revalidation (PASS; developer-local)

**Scope:** Targeted Ruff validation after the follow-up fixes to `agent/context/project_context.py` and `api/project.py`.

**Developer-reported command (run from `backend/`):**
```bash
.venv/bin/ruff check \
  agent/context/project_context.py \
  agent/execution/execution_engine.py \
  api/project.py \
  tests/test_execution_engine_context.py \
  tests/test_conversation_store.py
```

**Observed result:** `All checks passed!` — zero Ruff findings across all five files. This rerun supersedes the earlier I001 import-order finding reported for `api/project.py`.

**Evidence boundary:** Developer-supplied local terminal output; the assistant did not execute Ruff. This confirms lint only. The previously reported 15 unittest and 2 pytest passes were run before the Ruff follow-up source commits and have not yet been rerun against the latest `main` revision.

**Status:** Targeted Ruff PASS. Behavioral regression revalidation after the latest source changes remains pending. No legacy `default` project history was purged, and the separate ChatGPT `outbound_prompt_mismatch` issue is not addressed by this validation.

## 2026-12-02 — Project/Conversation context deletion lifecycle behavioral revalidation (PASS; developer-local)

**Scope:** Focused execution-engine ProjectContext isolation/deletion lifecycle, ConversationStore isolation/deletion lifecycle, and Project API mutation regressions against the updated source on `main`.

**Developer-reported commands (run from `backend/`):**
```bash
.venv/bin/python -m unittest \
  tests.test_execution_engine_context \
  tests.test_conversation_store -v

.venv/bin/python -m pytest \
  tests.test_project_api_mutations.py -q
```

**Observed results:**
- unittest: **15 tests passed**, including ProjectContext isolation by Project ID, cached-context invalidation and stale-write fencing on Project deletion, response-only Chat exclusion from Project history, Conversation isolation, Conversation deletion/context cleanup, transcript persistence, and turn/context behavior.
- pytest: **2 passed** for `tests.test_project_api_mutations.py`.

**Combined validation evidence:** Together with the developer-reported targeted Ruff result recorded immediately above/in the preceding entry (five files; `All checks passed!`), focused lint and behavioral validation are PASS for this lifecycle batch.

**Evidence boundary:** All command output was supplied by the developer; the assistant did not execute local tests. No full backend suite, Desktop E2E, live Provider request, or production runtime validation is implied.

**Status:** Focused Project/Conversation context lifecycle validation PASS. Legacy `default` project history was not purged. The separate ChatGPT `outbound_prompt_mismatch` issue remains unresolved and is outside this batch.


## 2026-12-02 — Conversation-owned context routing focused revalidation (TEST PASS; Ruff pending)

**Scope:** `backend/agent/execution/request_worker.py`, `backend/agent/execution/execution_engine.py`, and the focused RequestWorker/ExecutionEngine context-scope regressions.

**Developer-reported command (run from `backend/`):**
```bash
.venv/bin/python -m unittest \
  tests.test_request_worker_context_scope \
  tests.test_execution_engine_context -v
```

**Observed result:** **8 tests passed** (`Ran 8 tests ... OK`). This includes Conversation requests disabling ProjectContext persistence, unscoped requests retaining the default ProjectContext behavior, Conversation-scoped execution avoiding ProjectContext reads/writes while preserving execution, Project isolation/deletion fencing, and response-only Chat exclusion.

**Developer-reported Ruff command:**
```bash
.venv/bin/ruff check \
  agent/execution/execution_engine.py \
  agent/execution/request_worker.py \
  tests/test_execution_engine_context.py \
  tests/test_request_worker_context_scope.py
```

**Observed result:** 2 findings remain: `I001` import formatting and `UP041` for one remaining `asyncio.TimeoutError` handler in `request_worker.py`. A follow-up source commit `a6f822995509fc2c6dfa183e45d20e753effe117` fixes these exact findings. Ruff has **not yet been rerun** against that commit.

**Evidence boundary:** All test and Ruff output above was supplied by the developer; the assistant did not execute local validation. The 8 behavioral tests are PASS for the reported local revision. The post-fix Ruff result and behavioral rerun remain pending. No full backend, Desktop E2E, live Provider, or production-runtime acceptance is implied.

**Status:** Focused behavioral tests PASS; lint revalidation PENDING. Conversation/Project context ownership batch remains PARTIAL until the developer reruns Ruff and confirms the current source.


## 2026-12-02 — Conversation-owned context routing focused validation (PASS; developer-local)

**Scope:** Conversation-scoped RequestWorker routing and ExecutionEngine ProjectContext isolation, including the unscoped default behavior, Project isolation/deletion fencing, and response-only Chat exclusion. Targeted files: `backend/agent/execution/request_worker.py`, `backend/agent/execution/execution_engine.py`, `backend/tests/test_request_worker_context_scope.py`, and `backend/tests/test_execution_engine_context.py`.

**Developer-reported commands (run from `backend/`):**
```bash
.venv/bin/python -m unittest \
  tests.test_request_worker_context_scope \
  tests.test_execution_engine_context -v

.venv/bin/ruff check \
  agent/execution/execution_engine.py \
  agent/execution/request_worker.py \
  tests/test_execution_engine_context.py \
  tests/test_request_worker_context_scope.py
```

**Observed results:** unittest reported **8 tests passed** (`Ran 8 tests ... OK`). Ruff reported **`All checks passed!`** with no findings. This rerun is against the source follow-up that fixed the previously reported I001 and UP041 findings.

**Evidence boundary:** Exact command output was supplied by the developer; the assistant did not execute local validation. This is focused regression and lint evidence only. Full backend suite, Desktop E2E, live Provider calls, and production runtime behavior were not tested or inferred.

**Commits:** source fix `a6f822995509fc2c6dfa183e45d20e753effe117`; this validation record is committed separately.

**Status:** Focused Conversation/Project context ownership routing validation PASS. Wider backend/E2E acceptance is not claimed.


## 2026-12-02 — Batch 3 CPython packaging source slice (NOT LOCALLY VALIDATED)

- Scope: `backend/scripts/package_macos_backend.sh` adds pinned CPython 3.14.10 ARM64 install-only asset acquisition, size/SHA-256 verification, tar member/symlink validation, private staging extraction, provenance and app Resources staging.
- Source commit: `b5874714e1b3dfc4618864ff1ca23d48954b6fa4; link-target hardening 2494d268aaefeda5de793be9455952ca6f19d493; bounded tar-reader 7eec7b8a8cb5a3459086dae4fb2b47aa35e68366; executable-mode correction a6ed4140c6f2aef01de37acba59d8c1fccbbaea3`.
- Local command/evidence: none supplied or executed for this revision. Shell syntax, archive extraction, Xcode packaging, code signing and runtime smoke are NOT RUN.
- Result: source change committed; validation status NOT RUN. Batch 3 remains PARTIAL/BLOCKED. No installation, Registry activation or MPS inference is claimed.


## 2026-12-02 — ADR-080 CU-F read-only Workspace Tool source slice (NOT RUN)

**Scope:** Backend registration and trusted dispatch for `inspect_workspace` and `read_workspace_file`; Session Workspace identity binding; bounded no-follow filesystem observation.

**Changed source:** `backend/agent/computer_use/workspace_tool_handlers.py`, `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/task_runner.py`, `backend/core/agent_container.py`.

**Regression source:** `backend/tests/test_computer_use_workspace_tool_handlers.py`; updated `backend/tests/test_computer_use_provider_tool_definitions.py`.

**Commands:** None. No unit/integration/E2E tests, Ruff, formatter, compile/static checks or runtime Workspace operations were executed, per explicit instruction.

**Result:** NOT RUN. No PASS is claimed. This is a partial CU-F implementation only; `propose_workspace_changes`, `execute_workspace_action` and `run_workspace_tests` remain unregistered.


## 2026-12-02 — ADR-080 CU-F Workspace proposal/approval source slice (NOT RUN)

**Scope:** Independent Workspace Operation proposal and approval only; no Action or process execution.

**Changed source:** `backend/agent/computer_use/workspace_operation_store.py`, `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/computer_use/workspace_tool_handlers.py`, `backend/core/agent_container.py`, `backend/api/computer_use_approvals.py`, `backend/api/task.py`.

**Regression source:** `backend/tests/test_computer_use_workspace_operation_store.py`; updated `backend/tests/test_computer_use_provider_tool_definitions.py`.

**Commands:** None. Unit/integration/E2E tests, Ruff, formatting, compile/static checks and runtime Workspace operations were not run, per explicit instruction.

**Result:** NOT RUN. No PASS is claimed. `execute_workspace_action` and `run_workspace_tests` remain unregistered and unavailable.

## 2026-12-02 — ADR-080 CU-F Workspace Operation claim/recovery source (NOT RUN)

**Scope:** Durable single-consumption state transitions only. No ActionExecutor or ProcessManager dispatch.

**Changed source:** `backend/agent/computer_use/workspace_operation_store.py`.

**Regression source:** `backend/tests/test_computer_use_workspace_operation_store.py` (one-time claim, policy/identity drift, interrupted-claim recovery to UNKNOWN, exact-digest terminal result, legacy record compatibility and inconsistent terminal-state rejection).

**Commands:** None. No tests, Ruff, formatter, compile/static checks, runtime Workspace mutation, or process execution were run, per explicit instruction.

**Result:** NOT RUN. No PASS is claimed. The source-level claim uses an in-process lock; cross-process/multi-worker exclusion and startup recovery wiring remain pending. Both execution Tools remain unavailable.

## 2026-12-02 — ADR-080 CU-F cross-process ledger lock (NOT RUN)

**Scope:** Cross-process serialization of Workspace Operation store transactions. No Action/ProcessManager dispatch.

**Implementation:** `backend/agent/computer_use/workspace_operation_store.py` adds persistent lock-file exclusion (POSIX flock / Windows msvcrt byte lock) and fail-closed handling for unsupported platforms.

**Regression source:** `backend/tests/test_computer_use_workspace_operation_store.py` adds a two-spawned-process concurrent claim test; exactly one process is expected to claim the approved Operation.

**Commands:** None. Tests, lint, formatting, compile/static analysis and runtime Workspace/Process execution were not run, per explicit instruction.

**Result:** NOT RUN. This does not establish a worker lease or startup-recovery safety. No PASS is claimed.

## 2026-12-02 — ADR-080 CU-F closed Workspace Action parameter contract (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Scope: Fix nested Provider Tool schema and enforce canonical per-Action parameters before digest creation.
Implementation: `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/computer_use/workspace_operation_store.py`.
Regression: `backend/tests/test_computer_use_workspace_operation_store.py`.

Developer-run commands (NOT RUN here):
```bash
cd backend
.venv/bin/python -m unittest tests.test_computer_use_provider_tool_definitions tests.test_computer_use_workspace_operation_store -v
.venv/bin/ruff check agent/computer_use/provider_tool_definitions.py agent/computer_use/workspace_operation_store.py tests/test_computer_use_provider_tool_definitions.py tests/test_computer_use_workspace_operation_store.py
.venv/bin/python -m compileall -q agent/computer_use
cd ..
git diff --check
```
Result: Source/regression committed; validation NOT RUN, no PASS claimed. CU-F remains partial; execution Tools remain unavailable.

## 2026-12-02 — ADR-080 CU-F approved Workspace Action dispatch source inspection (VALIDATION NOT RUN)

**Scope:** Identity-only Provider Tool registration and trusted Local Agent dispatch through the canonical ActionExecutor boundary.

**Changed source:** backend/agent/computer_use/workspace_tool_handlers.py, backend/agent/computer_use/provider_tool_definitions.py, backend/core/agent_container.py, backend/tests/test_computer_use_provider_tool_definitions.py.

**Regression source:** Provider Tool schema accepts only Operation identity and rejects Action payload/unknown fields. No tests were executed.

**Commands:** None. No pytest, Ruff, formatter, compile/static checks, build, runtime, filesystem mutation or process execution was run, per explicit instruction.

**Result:** NOT RUN. No PASS or correctness claim is made. run_workspace_tests and Desktop approval UI integration remain incomplete; CU-F remains in progress.

**Source commits:** 77429e7ff9872b17fe0081ef64e1534c369d2ce4, ce6904e1340fe177081d5616f95dc6ce8bbeabc9, 84450e9106ead03c1057d36ae9b7f2fd9877d90c. **Regression source commit:** 86645c044e6a7a14750194d960aaf678838d1453. Follow-ups: b462328995d0b3bf8eb0496a21634f8df247a1ee, 9373a90911f772fe56dd836aebc96893742d503e, 08397e03a5f6963032a3c26d43f2e36a39959d6b, e88b4d82ce8acd10ffd279017c6825e49ea35327.

## 2026-12-02 — ADR-080 CU-F Workspace test execution source inspection (VALIDATION NOT RUN)

**Scope:** Two-phase run_workspace_tests Tool, immutable test Operation envelope, fixed ProcessManager invocation, Request cancellation fence, Worker Lease deadline and Tool Result UNKNOWN propagation.

**Changed source:** backend/agent/computer_use/workspace_operation_store.py, backend/agent/computer_use/workspace_tool_handlers.py, backend/agent/computer_use/provider_tool_definitions.py, backend/agent/computer_use/trusted_tool_consumer.py, backend/core/agent_container.py, backend/api/task.py.

**Regression source:** backend/tests/test_computer_use_workspace_operation_store.py, backend/tests/test_computer_use_workspace_tool_handlers.py, backend/tests/test_computer_use_provider_tool_definitions.py.

**Commands:** None. No pytest/unittest, Ruff, formatter, compile/static checks, build, runtime, test process or E2E execution was run, per explicit instruction.

**Result:** NOT RUN. No PASS or runtime correctness claim is made. Desktop Workspace Operation approval UI remains incomplete; CU-F remains in progress.


**Implementation commits:** Workspace test Operation/lease: 856a82220479d0d3c6dede0edc0c440d93c2dc73, ec8cf7441b2f73481341d9a55000ef4c8edd22b5, 90ccbc06730ff1b1e07a2b2659657914b3c7c50f, 362a4857ea9e9f36457176b1c2a615e1759c1413. Trusted test/action handlers: 650a8bc6b6b1d7d87ed5067dc92dc180fba5b6f5, 7ad469fb7c235ed64724db38331532288917e12e, 8105ad6950c324bd44238fee002f9cc4902e954f, 242298fe3ccb3cc0b274a8032f43a1bcbf143926. Registry: d61123ee7485412d0349c3884f837336a4ee4779. Tool Result status: 86be65c1b7ea3a58920419ba73df3115941dc13e. Composition/cancellation: c8a61c73d3d0521beb562fcbb75e33ab99f58646, 13063e275e3ed42c099f37bf5df948c51a7d5aae, d8bdf0e7d6cc134daea8271869402e2c0cccef4e. Regression source: 1a086935c8a0bf307aeb9d42d3caf6e4fb3f6f4c, 7b79c7ea1cf55b70293fa15c18d76f6ad15083af, dd5f91b5fb7c40673594247e5b16f8c9bc76e3db.

**Validation:** NOT RUN. These are source and regression-source commits only; no test or static-validation PASS is claimed.

**Final source follow-ups:** test target policy/result freshness: handler commit a4a953405bbb6f43bc4e2e06039533e6fd4b6239; regression commit 95c4d6fd0040448e23bb96b841b25b05d2f991b3. Desktop approval UI gap recorded in c3bcf5c33db93bdca69e46aa133adbd745dc2a67.


## 2026-12-02 — Request recovery follow-up fixes (LOCAL REVALIDATION PENDING)

**Developer-reported findings:** The focused unittest suite had 7 passes and one setup error because the terminal-reconciliation test used the default persistent RequestStore and collided with an existing local request ID. Ruff reported an unused BLE001 suppression, an unused `now` variable, and an UP017 finding in `_now()`.

**Source corrections:** The regression test now uses a temporary RequestStore. The Computer Use deadline comparison was also repaired: an inline Ruff comment had swallowed the intended `<= now` expression, which made the guard reject every deadline as elapsed. Python 3.10-compatible `timezone.utc` usage is retained with targeted UP017 suppressions; the unused suppression was removed.

**Not run after this change:** local unittest, Ruff, broader backend tests, macOS Xcode build, signing/provisioning or live XPC.

**Status:** Source and regression corrections committed; local revalidation pending. No PASS is claimed.

## 2026-12-02 — Computer Use Request deadline guard regression source (LOCAL VALIDATION PENDING)

Added two focused tests in `backend/tests/test_request_state_persistence.py`: a future deadline is accepted for an identity-matched Session transition, while an elapsed deadline raises the expected RuntimeError. These tests cover the comparison restored in the preceding source correction.

No local tests or Ruff were run after adding this regression source. Revalidation is required; no PASS is claimed.

## 2026-12-02 — RequestState persistence test isolation (LOCAL REVALIDATION PENDING)

**Developer evidence:** `tests.test_request_state_recovery` passed all 8 tests. `tests.test_request_state_persistence` ran 35 tests and reported 4 failures plus 4 errors. The errors included three `NameError: patch is not defined` failures and a fixed-ID collision in a test using the default `RequestStore("data/requests")`. Four recovery-count assertions were inflated by unrelated records already present in that shared default store. Ruff reported the missing `patch` import and an unused `Path` import.

**Changes:** Added a per-test temporary RequestStore fixture for every persistence test that previously used the default shared store. The fixture is reused within each test, preserving intended same-test recovery behavior, and cleaned up automatically. Added `patch` to unittest.mock imports and removed unused `Path`.

**Not run after this change:** local persistence/recovery tests, Ruff, broader backend tests, macOS Xcode build or signing.

**Status:** Source correction committed; local revalidation pending. No PASS is claimed.

## 2026-12-02 — Persistence regression assertion alignment (LOCAL REVALIDATION PENDING)

**Developer evidence:** recovery module passed 8/8 and Ruff passed all checked files. Persistence module ran 43 tests and reported four errors/failures. Two live-snapshot tests called the defensive-copy getter on intentionally uncopyable state, causing the injected deepcopy exception in the assertion itself. The unreadable mapping subclass is rejected by the current exact-dict guard with `REQUEST_RECOVERY_INVALID_STATE`; the test expected an obsolete candidate-failure event. Another test expected the obsolete `REQUEST_RECOVERY_SNAPSHOT_COPY_FAILED` event instead of current `REQUEST_RECOVERY_SNAPSHOT_READ_OR_COPY_FAILED`.

**Changes:** Assertions now inspect the live status directly for intentionally uncopyable state and match the actual strict snapshot validation and current diagnostic event names.

**Not run after this change:** persistence/recovery unittest modules, Ruff, broader backend tests, macOS Xcode build/signing or live XPC.

**Status:** Test expectations corrected; local revalidation pending. No PASS is claimed.

## 2026-12-02 — Diffusers managed CPython installer focused validation PASS (USER-RUN)

Developer-local validation after the frozen app bundle fixture correction:
- `python -m compileall agent/inference/runtime_manifest_v2_installer.py tests/test_diffusers_offline_runtime_installer.py` — passed.
- `python -m unittest tests.test_diffusers_offline_runtime_installer` — 8 tests passed (`OK`).
- `ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_diffusers_offline_runtime_installer.py` — `All checks passed!`.

This closes focused Python source/test/lint validation for the managed CPython resolver and installer regression module. It does not validate the macOS XPC Worker execution lifecycle, effective Seatbelt/App Sandbox confinement, signing/provisioning, end-to-end wheel installation, Registry activation or MPS inference. Batch 3 remains PARTIAL/BLOCKED; execution and Registry gates remain closed.


## 2026-12-02 — ADR-131 local XPC development profile design

**Scope:** architecture/documentation decision only. No Swift/Xcode source, signing configuration, entitlements or runtime behavior changed.

**Validation:** NOT RUN. No build, signature, entitlement, XPC, App Sandbox inheritance or filesystem-confinement result is claimed. The proposed ad-hoc profile is not yet implemented or proven on macOS.

**Status:** design accepted; implementation pending. execution_enabled=false; package execution and Registry activation remain blocked.

## 2026-12-04 — ADR-080 CU-I.1 focused validation rerun (DEVELOPER-REPORTED; FINAL RUFF RETEST PENDING)

On the corrected native-ingress source revision, the developer reran the focused Backend pytest selection: **101 passed, 1 AnyIO `CallSpec2` deprecation warning in 0.83s** on macOS/Python 3.14.6. The targeted `compileall` command completed without diagnostics. Ruff reduced from 8 findings to **one I001 import-order finding** in `provider_tool_intent.py`. That final import-order correction is committed as `35d6243ca960a19773e12dced3cd27d3643bde8d`. The final Ruff command, and pytest/compileall on the exact post-correction HEAD, have not yet been rerun; final validation remains pending. No post-correction PASS is claimed.


## 2026-12-04 — ADR-080 CU-I.2 focused validation PASS (DEVELOPER-REPORTED; POST-CORRECTION)

Developer-reported local validation from the Backend virtual environment, after the test-only Ruff corrections committed to `main`:
- Targeted Ruff check across the seven CU-I.2 Provider Tool ingress/adapter/capability/runtime/bridge/lifecycle/trusted-consumer test modules: **All checks passed!**
- Targeted pytest selection across the same seven modules: **85 passed, 1 non-failing AnyIO `PytestRemovedIn10Warning`, 11 subtests passed in 0.71s**.
- `python -m compileall -q .` from `backend/`: completed without diagnostics.

This closes the focused local source/test/lint/compile gates for the CU-I.2 native route consolidation on the developer-tested working tree. The warning originates in the installed AnyIO pytest plugin importing the deprecated `_pytest.python.CallSpec2` alias; it did not fail the run. This evidence does not establish live remote Provider calls, all-four protocol end-to-end acceptance, structured-output or mediator routing, Desktop integration, or full CU-I acceptance. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

## 2026-12-04 — ADR-080 CU-I.3 strict structured-output decoder (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `OpenAIStructuredOutputToolResponseAdapter` and focused tests in `backend/tests/test_provider_tool_structured_output.py`. The adapter constructs a closed strict JSON Schema over the negotiated Tool subset and parses one bounded JSON intent, rejecting duplicate keys, trailing prose, unknown envelope fields/Tools, schema-version mismatch, invalid Tool arguments and multiple choices. The existing ingress now validates arguments against the trusted Registry and records `structured_output` provenance based on the trusted adapter, not Provider-supplied metadata.

**Not complete:** production route selection, explicit configuration/capability evidence, `response_format` request projection and AgentContainer composition are not yet wired. No local pytest, Ruff or compileall command has been run for this slice. Status is **PARTIAL — VALIDATION PENDING**; no live Provider or full CU-I.3 PASS is claimed.
## 2026-12-04 — ADR-080 CU-I.3 strict structured-output route source wiring (LOCAL VALIDATION PENDING)

Source changes now cover:
- Trusted explicit computer_use_tool_mode selection (native default; structured_output restricted to openai_chat_completions_v1) in the capability profile, handshake lease and profile resolver.
- AgentContainer decoder selection bound to the exact negotiated Tool set.
- Immutable ProviderToolTransportRequest carrying a strict JSON-Schema response_format and explicit mode.
- DynamicHTTPProvider mode/configuration matching and OpenAI response_format projection without native tools.
- Strict decoder and provenance ingress normalization through existing ProviderToolCall v1, ProviderToolIntent and Request-bound admission.

Regression source covers decoder rejection boundaries, exact negotiated Tool allowlisting, explicit mode configuration, immutable transport envelope and HTTP wire projection. No local pytest, Ruff or compileall command has been run for this CU-I.3 source revision. Status: SOURCE-WIRED — VALIDATION PENDING. No PASS or live Provider acceptance is claimed.
### Source revision checkpoint — 2026-12-04

Latest CU-I.3 source/test commit at this checkpoint: 26372b14aef9b2b062a7298035bdf9f330ef2b6d. This SHA identifies source/test state only, not a validation result. Local focused pytest, Ruff and compileall have not yet been reported for this revision.
### CU-I.3 source/test HEAD update — 2026-12-04

Latest source and regression commit on main: 63973cb8059be6ddecde9f73df52c5084258a20e. This includes the structured-output ingress provenance/admission regression. Local validation remains pending; this SHA is not a PASS claim.

## 2026-12-04 — CU-I.3 developer validation findings and source corrections (LOCAL REVALIDATION PENDING)

Developer-reported macOS/Python 3.14 run of the focused CU-I.3 selection:
- pytest: **119 passed, 2 failed, 42 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`.
- Both failures were in `DynamicHTTPProviderTests`: the structured-output response-format test fixtures used an incomplete schema envelope without the required non-empty `intent.anyOf`; the mode-mismatch test was rejected by the same transport-constructor validation before reaching the intended Provider configuration check.
- Ruff reported **18 findings** across import ordering, `collections.abc.Mapping`, datetime UTC aliases, quoted annotations, exception type, and nested context managers.
- `python -m compileall -q .` completed without diagnostics.

**Source corrections committed:** both HTTP regression fixtures now use the closed versioned strict JSON-Schema envelope with a non-empty `intent.anyOf`, allowing the explicit Provider-mode mismatch test to reach the intended runtime guard. Corrected the reported Ruff findings in the adapter/capability/response-adapter/HTTP modules and focused tests. The Python 3.10-compatible `Z` deadline normalization is intentionally retained with a targeted `FURB162` suppression rather than adopting a runtime-version-dependent unsafe simplification.

**Not yet rerun:** the same focused pytest selection, targeted Ruff command, and compileall against the corrected `main` HEAD. The prior 119-pass/2-fail pytest output and compileall result predate these corrections. Status remains **SOURCE CORRECTED — LOCAL REVALIDATION PENDING**; no post-correction PASS or live Provider acceptance is claimed.

## 2026-12-04 — CU-I.3 local validation update and final import-order correction (RERUN PENDING)

Developer-reported macOS/Python 3.14 focused pytest on the corrected transport fixtures: **121 passed, 1 non-failing AnyIO deprecation warning, 42 subtests passed (0.91s)**. Developer-reported `python -m compileall -q .` completed without diagnostics. Ruff then reported exactly three remaining `I001` import-order findings in `provider_tool_adapter.py`, `provider_tool_capabilities.py`, and `provider_tool_response_adapter.py`. The three standard-library import blocks have now been reordered on `main`.

The pytest and compileall evidence applies to the source state before this final import-only change. The targeted Ruff command, focused pytest command and compileall should be rerun on the latest `main` HEAD before recording the final CU-I.3 focused validation gate as PASS. The AnyIO warning is non-failing and originates in the installed AnyIO pytest plugin. Live remote Provider/macOS acceptance and full ADR-080/CU-H acceptance remain open.


## 2026-12-04 — ADR-080 CU-I.3 focused local validation PASS

Developer-reported macOS/Python 3.14 validation against current `main` source HEAD `f20b6ff27399c913c969890351569ee5645e2494`:
- Focused CU-I.3/provider regression pytest selection: **121 passed, 42 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.82s).
- Targeted Ruff: **All checks passed!**
- `python -m compileall -q .` from `backend/`: completed without diagnostics.

This closes the focused local regression/lint/compile gates for the CU-I.3 source-wired structured-output route. The AnyIO warning originates in the installed AnyIO pytest plugin and did not fail the run. This is not live Provider compatibility or remote-call evidence, and does not close CU-I.4 mediator orchestration, CU-I.5 fallback/continuation, Desktop integration/disclosure, or full ADR-080/CU-H acceptance. No automatic fallback or new execution authority is implied.


## 2026-12-04 — ADR-080 CU-I.4 mediator profile focused local validation PASS (DEVELOPER-REPORTED)

Developer-reported macOS/Python 3.14 validation from the Backend virtual environment, against the CU-I.4 mediator-profile source and focused Provider Tool regression selection:
- Focused pytest selection (12 modules, including `test_provider_tool_mediator_profile.py`): **132 passed, 48 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.82s).
- Targeted Ruff for `agent/computer_use/provider_tool_mediator_profile.py` and `tests/test_provider_tool_mediator_profile.py`: **All checks passed!** on the corrected import-layout commit.
- `python -m compileall -q .` from `backend/`: completed without diagnostics.

This closes the focused local regression/lint/compile gates for the CU-I.4 trusted mediator profile/configuration and identity-resolution slice. The AnyIO warning originates in the installed AnyIO pytest plugin's deprecated `CallSpec2` alias and did not fail the run. This does not validate live mediator Provider calls, prompt projection, mediator orchestration, intent construction, admission, primary continuation, fallback, Desktop disclosure, or full ADR-080/CU-H acceptance. No mediator dispatch or new execution/approval authority is enabled.


## 2026-12-05 — ADR-080 CU-I.5 mediator transport source correction (LOCAL VALIDATION NOT RUN)

**Scope:** `backend/agent/providers/http.py`, `backend/agent/execution/provider_bridge.py`, and the focused HTTP transport regression in `backend/tests/test_provider_runtime_factory.py`.

**Corrections:** imported the standard-library `json` module used by the bounded mediator response decoder; combined nested asynchronous client/stream context managers while retaining incremental 65,536-byte response accounting and the 65,536-byte total envelope ceiling; classified a decoded non-object JSON response as `TypeError`; and documented the intentional fail-closed `except Exception` boundary in ProviderBridge with a targeted Ruff suppression. Added a mocked streaming regression that exercises JSON decoding through `send_mediator`.

**Commands:** not run in this GitHub editing environment. Developer-local validation remains required from `backend/`:
```bash
python -m ruff check agent/providers/http.py agent/execution/provider_bridge.py tests/test_provider_runtime_factory.py
python -m pytest -q tests/test_provider_tool_mediator_orchestrator.py tests/test_provider_tool_mediator_profile.py tests/test_provider_tool_interaction_lifecycle.py tests/test_provider_bridge.py tests/test_provider_runtime_factory.py tests/test_computer_use_trusted_tool_consumer.py
python -m compileall -q agent/computer_use agent/providers/http.py agent/execution/provider_bridge.py core/agent_container.py
```

**Result:** SOURCE CORRECTED; LOCAL RUFF/PYTEST/COMPILEALL NOT RUN. No PASS, live Provider call, CU-I.6 continuation or full ADR-080 acceptance is claimed. No execution or approval authority changed.


## 2026-12-05 — ADR-080 CU-I.5 developer-local focused validation report (PARTIAL PASS; FINAL RUFF RERUN PENDING)

Developer-reported macOS/Python 3.14 run from `backend/` against the CU-I.5 source after the HTTP/ProviderBridge Ruff autofix:
- Focused pytest selection (`test_provider_tool_mediator_orchestrator.py`, `test_provider_tool_mediator_profile.py`, `test_provider_tool_interaction_lifecycle.py`, `test_provider_bridge.py`, `test_provider_runtime_factory.py`, `test_computer_use_trusted_tool_consumer.py`): **83 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.68s).
- `python -m compileall -q agent/computer_use agent/providers/http.py agent/execution/provider_bridge.py core/agent_container.py`: completed without diagnostics.
- Initial `ruff check --fix` on `agent/providers/http.py` and `agent/execution/provider_bridge.py`: **1 finding auto-fixed, 0 remaining**.
- The subsequent targeted Ruff check across the mediator orchestration/profile/lifecycle, HTTP transport, ProviderBridge, AgentContainer and focused tests reported exactly one remaining `I001` import-formatting finding in `agent/computer_use/provider_tool_mediator_orchestrator.py`. That import block has since been formatted on `main` in commit `5cb8f62631c6090c97f3ee6f9b9c8a8a5b9e678f`.

**Interpretation:** focused pytest and compileall are developer-reported PASS for the tested local source state. The Ruff autofix plus the subsequent reported single finding and its source correction are recorded, but a fresh targeted Ruff run against the latest `main` HEAD is still required before recording the Ruff gate as PASS. The pytest/compileall commands should also be rerun on latest `main` for exact-revision evidence. The AnyIO warning is non-failing and originates from the installed pytest plugin. No live Provider acceptance, Desktop integration, CU-I.6 continuation, or full ADR-080/CU-H acceptance is claimed.


## 2026-12-05 — ADR-080 CU-I.5 targeted Ruff PASS on pushed main (DEVELOPER-REPORTED)

Developer-reported local macOS/Python 3.14 validation from `backend/`, after pulling the then-current `main`, applying Ruff's import-only fixes, and committing/pushing them:

- Autofix command on `agent/computer_use/provider_tool_mediator_orchestrator.py` and `agent/execution/provider_bridge.py`: **2 findings fixed, 0 remaining**.
- Targeted Ruff command across the eight CU-I.5 mediator orchestration/profile/lifecycle, HTTP transport, ProviderBridge, AgentContainer and focused test files: **All checks passed!**
- The resulting import/whitespace-only changes were committed and pushed to `main` as `8c51481094cb2d16ab6d73007882858f93c99a8d` (`style: fix provider tool mediator import ordering`). The commit diff confirms only import ordering and one redundant blank-line removal; no runtime behavior changed.

The earlier developer-reported focused pytest selection remains **83 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.68s), and the earlier targeted `compileall` command completed without diagnostics. Those pytest/compileall runs predate the final import-only changes and were not rerun after them; they are recorded as prior focused evidence, not as exact-HEAD reruns. The Ruff PASS is the fresh post-fix result associated with the pushed source state. This does not establish live Provider calls, CU-I.6 primary continuation, Desktop disclosure/integration, full Backend acceptance or full ADR-080/CU-H acceptance. No mediator execution or approval authority changed.


## 2026-12-05 — ADR-080 CU-I.5 focused local validation PASS (DEVELOPER-REPORTED)

Developer-reported macOS/Python 3.14 validation from the Backend virtual environment, run after the import-only source corrections in commit `8c51481094cb2d16ab6d73007882858f93c99a8d`:

**Commands and results**

1. `python -m ruff check agent/providers/http.py agent/execution/provider_bridge.py --fix` — **All checks passed!** No findings were reported.
2. Focused pytest selection:
   ```bash
   python -m pytest -q \
     tests/test_provider_tool_mediator_orchestrator.py \
     tests/test_provider_tool_mediator_profile.py \
     tests/test_provider_tool_interaction_lifecycle.py \
     tests/test_provider_bridge.py \
     tests/test_provider_runtime_factory.py \
     tests/test_computer_use_trusted_tool_consumer.py
   ```
   Result: **83 passed, 1 warning, 11 subtests passed in 0.69s**. The sole warning is AnyIO's non-failing `PytestRemovedIn10Warning` because its installed pytest plugin imports the deprecated `_pytest.python.CallSpec2` alias.
3. Eight-file targeted Ruff selection covering mediator orchestrator/profile/lifecycle, HTTP transport, ProviderBridge, AgentContainer and focused mediator tests — **All checks passed!**
4. `python -m compileall -q agent/computer_use agent/providers/http.py agent/execution/provider_bridge.py core/agent_container.py` — completed without diagnostics (successful command completion reported).

**Status:** focused local CU-I.5 pytest, targeted Ruff and compileall gates are **PASS** on the developer-reported source state containing the import-only corrections from `8c51481094cb2d16ab6d73007882858f93c99a8d`. This supersedes the preceding entry that left post-import-fix pytest/compileall reruns pending. Evidence is developer-reported, not independently executed in this GitHub editing environment. It does not establish live mediator Provider compatibility/calls, CU-I.6 primary continuation, CU-I.7 Desktop disclosure/integration, full Backend acceptance, or full ADR-080/CU-H acceptance. No mediator dispatch, Tool admission, approval or execution authority is newly enabled.


## 2026-12-04 — ADR-080 CU-I.6 source implementation (LOCAL VALIDATION PENDING)

**Scope:** primary-model continuation after a successful read-only `observe_application` Tool Result.

**Source changes on `main`:**
- Added the closed Session event `PrimaryToolResultContinuationStarted`, with Request/Session/iteration/interaction/Tool Call correlation, canonical Tool Result digest and immutable primary Provider/Model/fingerprint binding.
- Added a Request-fenced lifecycle claim that rejects stale/cancelled/mismatched interactions and duplicate claims.
- Updated RequestWorker to bound the serialized Tool Result, persist the at-most-once claim before continuation, and revalidate exact primary identity before the next Provider turn.
- Added regressions for durable claim, duplicate claim rejection, identity drift and the RequestWorker continuation event.

**Validation status:** source and regression tests are committed. Developer-local pytest, Ruff and compileall have **NOT RUN** on this revision. No focused validation PASS, live Provider acceptance, Desktop integration, or full ADR-080/CU-H acceptance is claimed. GitHub Actions is not used as local validation evidence.

**Recovery semantics:** the claim is durable and never cleared. If the Provider submission outcome is uncertain after claim, continuation is not replayed. This is at-most-once admission, not exactly-once remote execution.


## 2026-12-04 — CU-I.6 developer-local validation update (Ruff remediation pending rerun)

Developer-reported macOS/Python 3.14 results on the CU-I.6 implementation before the latest lint-only cleanup:
- Focused pytest across lifecycle, mediator, bridge, runtime factory and trusted consumer: **85 passed, 1 warning, 11 subtests passed in 0.75s**.
- Focused compileall for `session_domain.py`, `provider_tool_interaction_lifecycle.py` and `request_worker.py`: no diagnostics.
- Focused Ruff initially **FAILED** with 9 findings in `session_domain.py` and `request_worker.py`: import ordering, collections.abc Mapping, datetime.UTC, timestamp Z parsing style, invalid-payload exception type, equivalent Operation event branch duplication, and invalid Trusted Tool Result exception type.

Source remediation committed on main:
- normalized imports and Mapping import; use `datetime.UTC`;
- preserve compatibility for terminal ISO-8601 `Z` timestamps by converting only a trailing `Z` before `fromisoformat`, avoiding Ruff's unsafe broad replacement;
- use TypeError for invalid event payload and invalid Trusted Tool Result types;
- consolidate equivalent Operation event validation branches without changing the checked event set.

**Current acceptance status:** the 85-test and compileall evidence predates the latest Ruff-remediation commits; pytest, Ruff and compileall MUST be rerun against current `main` before CU-I.6 can be marked focused-validation PASS. The Ruff remediation has not been independently executed in this environment. The AnyIO `PytestRemovedIn10Warning` is non-blocking and originates in the installed pytest plugin.


## 2026-12-04 — ADR-080 CU-I.6 focused local validation PASS (DEVELOPER-REPORTED)

Developer-reported local Backend validation on macOS/Python 3.14 after pulling source commit `536639defee6a5e501d1d7ce4a45890004c5016a`. The subsequent formatting-only correction was committed as `1fcbdb980b82c0bb1a837f410d5f9257af35c980`; it removes one redundant blank line in `backend/agent/computer_use/session_domain.py` and does not change runtime behavior.

**Commands and results**

1. `python -m ruff check --fix agent/computer_use/session_domain.py` — **1 finding fixed, 0 remaining** (the extra blank line/import-spacing issue).
2. Targeted Ruff:
   ```bash
   python -m ruff check \
     agent/computer_use/session_domain.py \
     agent/computer_use/provider_tool_interaction_lifecycle.py \
     agent/execution/request_worker.py \
     tests/test_provider_tool_interaction_lifecycle.py
   ```
   Result: **All checks passed!**
3. Focused pytest:
   ```bash
   python -m pytest -q \
     tests/test_provider_tool_interaction_lifecycle.py \
     tests/test_provider_tool_mediator_orchestrator.py \
     tests/test_provider_tool_mediator_profile.py \
     tests/test_provider_bridge.py \
     tests/test_provider_runtime_factory.py \
     tests/test_computer_use_trusted_tool_consumer.py
   ```
   Result: **85 passed, 1 warning, 11 subtests passed in 0.70s**. The sole warning is AnyIO's non-failing `PytestRemovedIn10Warning` caused by its installed pytest plugin importing the deprecated `_pytest.python.CallSpec2` alias.
4. Targeted compileall:
   ```bash
   python -m compileall -q \
     agent/computer_use/session_domain.py \
     agent/computer_use/provider_tool_interaction_lifecycle.py \
     agent/execution/request_worker.py
   ```
   Result: completed without diagnostics.

**Status:** focused local CU-I.6 pytest, targeted Ruff and compileall gates are **PASS** on the developer-reported source state. Evidence was supplied by the developer and was not independently executed in this GitHub documentation environment. The formatting-only follow-up is committed and pushed as `1fcbdb980b82c0bb1a837f410d5f9257af35c980`. This is not live Provider/remote-call acceptance, Desktop CU-I.7 integration/disclosure, full Backend acceptance, or full ADR-080/CU-H acceptance. The durable continuation claim remains at-most-once admission, not exactly-once remote execution; no new Tool execution or approval authority is introduced.


## 2026-12-04 — ADR-080 CU-I.7 Desktop source checkpoint (LOCAL VALIDATION PENDING)

**Source:** CU-I.7 Desktop mediator controls and eligibility projection committed on `main` (source/test checkpoint `0dd114f8ffafe73840577ca0fcd2d34325400763`).

**Scope:** Settings navigation, exact primary Provider selection, explicit default-off mediator opt-in, distinct compatible mediator Provider/Model selection, persistence to the existing `computer_use_mediator` Provider configuration, and regression source for compatibility filtering and UI persistence.

**Developer-local validation:** NOT RUN in this environment. No Flutter PASS is claimed.

Run from `desktop/` on the checked-out source revision:

```bash
dart format --set-exit-if-changed \
  lib/models/computer_use_tool_route_policy.dart \
  lib/screens/computer_use_tool_route_screen.dart \
  lib/screens/settings_hub_screen.dart \
  test/computer_use_tool_route_policy_test.dart \
  test/computer_use_tool_route_screen_test.dart

flutter test \
  test/computer_use_tool_route_policy_test.dart \
  test/computer_use_tool_route_screen_test.dart

flutter analyze \
  lib/models/computer_use_tool_route_policy.dart \
  lib/screens/computer_use_tool_route_screen.dart \
  lib/screens/settings_hub_screen.dart \
  test/computer_use_tool_route_policy_test.dart \
  test/computer_use_tool_route_screen_test.dart
```

Then run `git diff --check` from the repository root. Record the actual terminal outputs and exact checkout SHA after execution; do not treat GitHub Actions as acceptance evidence.

**Status:** SOURCE COMMITTED — LOCAL VALIDATION PENDING. The active per-interaction route and stable unavailable-reason diagnostics are not implemented because the Backend does not yet expose a Request-bound route-diagnostics contract. No live Provider, Desktop runtime, macOS or full ADR-080/CU-H acceptance is claimed.


## 2026-12-05 — CU-I.7 first developer-local Flutter run: FAIL; corrective source committed

**Developer-reported checkout before correction:** `a1ade35807fe116e780927fc82c6936b1e8973b3`.

**Evidence supplied from macOS / Flutter:**

- `flutter test test/computer_use_tool_route_policy_test.dart test/computer_use_tool_route_screen_test.dart`: **FAIL**. Policy tests reached six passing cases; the Widget test failed. Flutter reported that the `SwitchListTile`/ListTile was painted below the containing panel's `DecoratedBox`, and the expected `computer-use-mediator-opt-in` key was absent after the build exception.
- `flutter analyze` on the five CU-I.7 source/test files: completed with **two info-level deprecated_member_use findings**, both for `DropdownButtonFormField.value` in `computer_use_tool_route_screen.dart` (primary and mediator selectors). No error-level diagnostic was shown.
- `git diff --check`: no diagnostics on the pre-fix checkout.
- `git pull --ff-only origin main`: Already up to date; pre-fix HEAD was `a1ade35807fe116e780927fc82c6936b1e8973b3`.
- Dart format was not included in the supplied run.

**Corrective source on main:** wrap the mediator `SwitchListTile` in its own transparent `Material` surface so its ListTile ink/background paints above the decorated panel; replace both deprecated dropdown `value` initializers with `initialValue`; strengthen the Widget fixture to assert the exact provider-list endpoint and `include_disabled=false` query. Relevant source/test commits: `46a1a5b5069e6440aa409d2eb95a349713a128dc` and `767d4133cf533326ed3fe3bd34aec84f3baa4a39`.

**Status:** the reported run is a pre-fix FAIL. The corrective source has not yet been validated locally. Do not mark CU-I.7 Flutter tests or analyzer PASS until the developer reruns Dart format, both focused tests, analyzer and `git diff --check` on the latest `main` SHA. Route diagnostics and integrated/live acceptance remain open.


## 2026-12-05 — Diffusers direct-upstream XPC diagnostics focused Backend validation PASS (DEVELOPER-REPORTED)

**Environment:** macOS, Python virtual environment; commands executed from `backend/`. Evidence and terminal output were supplied by the developer and were not independently executed in this GitHub editing environment.

**Focused pytest:** `python -m pytest -q tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py` — **67 passed, 1 non-failing warning, 4 subtests passed in 0.73s**. The warning is the installed AnyIO pytest plugin's `PytestRemovedIn10Warning` for its deprecated `CallSpec2` alias.

**XPC staging unit tests:** `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -q` — **18 tests, OK**.

The pytest and unittest runs preceded the final import-order-only cleanup in commits `4cec6968776e667b7f6e220a1d1161a53a42dc8c` and `4a3dfc455f11fbb2e774b10042be3b232632bd19`. The test behavior and assertions had already been corrected before those formatting-only commits.

**Latest-source Ruff:**  
```bash
python -m ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/runtime_consent_provider.py agent/inference/runtime_consent_workflow.py api/runtime_consent.py agent/inference/diffusers_offline_xpc_stage_tests.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py
```
**Result:** **PASS — All checks passed!**

**Latest-source compileall:**  
```bash
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/runtime_consent_provider.py agent/inference/runtime_consent_workflow.py api/runtime_consent.py
```
**Result:** **PASS** — completed with no diagnostics.

**Source state:** latest relevant source/test commits include `949808147362ed85cc84c2c43bab252a8b4a4b72`, `41362578bfb9fea34abc860c7e2ef3abf5a67e41`, `4cec6968776e667b7f6e220a1d1161a53a42dc8c` and `4a3dfc455f11fbb2e774b10042be3b232632bd19`.

**Status:** focused Diffusers direct-upstream consent API/provider pytest, XPC diagnostics unit tests, targeted Ruff and compileall are **developer-reported PASS**. This does not establish macOS signed XPC Worker capability acceptance, a successful live sandbox/network-denial probe, or end-to-end wheel download/verification/install. Backend installability remains fail-closed until the required XPC capability acceptance succeeds.

## 2026-12-05 — Diffusers Desktop focused Flutter validation PASS (DEVELOPER-REPORTED)

**Scope:** `desktop/lib/services/native_inference_service.dart`, `desktop/lib/screens/native_inference_screen.dart`, `desktop/test/native_inference_service_test.dart`, and `desktop/test/bundled_inference_engines_section_test.dart`.

**Environment:** macOS; commands executed by the developer from `desktop/`. The terminal output was supplied by the developer and was not independently executed in this GitHub documentation environment. The supplied output does not include the exact local checkout SHA; the relevant duplicate-tail source correction is committed on `main` as `65576f6db070a9ba459b20cf1008e025ab2b4c02`.

**Focused Flutter tests:**
```bash
flutter test test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart
```
**Result:** **PASS — All tests passed!** (150 tests).

**Targeted analyzer:**
```bash
flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
```
**Result:** analyzer completed; **86 info-level lint diagnostics**, with no error- or warning-level diagnostics shown in the supplied output. These informational findings are recorded, not represented as analyzer-clean.

**Not run in this evidence:** Dart format / `dart format --set-exit-if-changed`. Dependency resolution also reported 23 packages with newer versions incompatible with the current dependency constraints; no dependency upgrade was attempted.

**Status:** focused local Flutter test gate is **PASS**; targeted analyzer completed with info-only findings. Formatting validation remains pending. This does not establish macOS signed XPC Worker capability acceptance, live sandbox/network-denial acceptance, or end-to-end Diffusers wheel download, SHA-256 verification and installation. Backend installability remains fail-closed until the required XPC capability acceptance succeeds.

## 2026-12-05 — Runner-owned XPC helper relay macOS XCTest PASS (DEVELOPER-REPORTED)

**Environment:** macOS, Xcode; command executed by the developer from `desktop/macos/`. The complete test output was supplied by the developer and was not independently executed in this GitHub documentation environment.

**Command:**
```bash
xcodebuild test \
  -project Runner.xcodeproj \
  -scheme Runner \
  -destination 'platform=macOS' \
  CODE_SIGNING_ALLOWED=NO
```

**Result:** **PASS — `** TEST SUCCEEDED **`**. The RunnerTests suite completed successfully. The supplied output explicitly confirms that `testOfflineRuntimeHelperRelayInvocationAllowsOnlyFixedCommandsAndStageIDs` passed, along with the XPC capability/diagnostic, stage-store, worker-command-plan, output-manifest, signing-metadata, and fail-closed validation tests shown in the run.

**Scope limitation:** this establishes the macOS Runner XCTest gate only. It does not establish a successful live Runner-hosted helper relay invocation from the source-checkout Backend, the effective sandbox/network-denial capability probe, wheel transfer, SHA-256 verification of the complete real wheelhouse, Installer completion, output publication, or runtime activation. Diffusers installation remains fail-closed pending those acceptance steps.

**Evidence classification:** developer-reported local validation; exact command and terminal success marker recorded from supplied output.



## 2026-12-05 — CU-GGUF-1 Legacy Operation / new Task boundary (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

New Composer Computer Use Task submission now performs an independent fail-closed eligibility check at `_sendComputerUseTaskPrompt`, in addition to the model-selection projection. Local GGUF remains ineligible for new Task-level Tool transport, including when a GGUF Provider is mislabeled with the Ollama protocol. Persisted Operation continuation is separate: the new binding policy accepts an existing Local GGUF Operation only when its immutable Provider ID and model ID match the configured Provider ID and GGUF model-path basename. The shared Operation service/runner, approval, digest, Action admission and Backend execution boundaries remain unchanged. GGUF continuation remains text-only; no Tool adapter, fallback or new execution capability is added.

Focused regression source covers new-Task GGUF rejection (including protocol spoofing), exact persisted GGUF Provider/model binding, and rejection of changed or missing identities. Developer-local Flutter tests, formatter, analyzer and `git diff --check` have NOT been run in this environment. CU-GGUF-1 is SOURCE IMPLEMENTED — VALIDATION PENDING, not PASS. See `docs/desktop/CU_GGUF_1_LEGACY_TASK_BOUNDARY.md`.


## 2026-12-06 — CU-GGUF.2 Native API boundary + process cleanup focused local validation PASS (developer-reported)

**Environment:** macOS, CPython 3.14, project-local `.venv`; commands executed from `backend/`.

**Commands and results:**

```bash
python -m pytest \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py -q
```
Result: **10 passed, 5 subtests passed, 0 failures** (0.34s). One non-failing third-party AnyIO `PytestRemovedIn10Warning` was emitted because the installed plugin imports the deprecated `CallSpec2` alias.

```bash
ruff check \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: **PASS — All checks passed!**

```bash
python -m compileall -q \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: completed without diagnostics (**PASS**).

**Coverage scope:** API boundary validation/rejection and fail-closed runtime checks; exact verified-service delegation and HTTP error mapping; process termination escalation/reaping regression. The supplied pytest output confirms 10 tests and 5 subtests passed. The warning is informational and did not fail pytest.

**Status:** the previously pending focused CU-GGUF.2 API-boundary/process-cleanup regression batch is now **PASS** for developer-local pytest, targeted Ruff and targeted compileall on the reported local source state. This evidence does not establish full Backend suite acceptance, live llama-server/real-GGUF interoperability, or end-to-end Computer Use acceptance.

Evidence supplied by the developer on 2026-12-06; commands were executed locally by the developer and not by the documentation environment.


## 2026-12-06 — CU-GGUF.2 cancellation-resilient child-process cleanup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Audit finding:** the prior cleanup path correctly escalated SIGTERM to SIGKILL and reaped the child when the initial wait timed out, but the cleanup await was not shielded. A second cancellation delivered while the request was already cleaning up could interrupt the wait/reap sequence and leave the llama-server child unreaped.

**Implementation:** process termination/escalation/reaping is now isolated in a cleanup task and awaited through `asyncio.shield`. Repeated cancellation of the request task is consumed only while cleanup is in progress; the original request cancellation still propagates after cleanup. The single-instance capacity lease is released in a final guard. Added a regression that injects a second cancellation during graceful shutdown, forces the SIGKILL escalation path, and asserts both waits complete.

**Local validation — NOT RUN in this environment:**
```bash
cd backend
python -m pytest tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py -q
ruff check agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
python -m compileall -q agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
```

**Status:** source and regression are committed; local pytest/Ruff/compileall are pending. This change does not establish live llama-server/real-GGUF interoperability or overall Computer Use acceptance.


## 2026-12-06 — CU-GGUF.2 bounded response streaming + repeated-cancellation cleanup focused validation PASS (developer-reported)

**Environment:** macOS, CPython 3.14, project-local .venv; commands executed from backend/.

**Commands and results:**

```bash
python -m pytest \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py -q
```
Result: **12 passed, 5 subtests passed, 0 failures** (0.35s). One non-failing AnyIO PytestRemovedIn10Warning was emitted for the deprecated _pytest.python.CallSpec2 alias.

```bash
ruff check \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: **PASS — All checks passed!**

```bash
python -m compileall -q \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: completed without diagnostics (**PASS**).

**Coverage scope:** API boundary, child-process cleanup including repeated cancellation, bounded HTTP response streaming, early rejection before buffering bytes beyond the 8 KiB ceiling, and targeted static checks. This latest 12-test run supersedes the earlier 10-test focused count for the same API/process scope and validates the streaming regression as well.

**Status:** focused local pytest/Ruff/compileall PASS for the reported source revision. Full Backend suite, live llama-server with a real GGUF model, and integrated Computer Use acceptance remain open. No live runtime PASS is claimed.

Evidence supplied by the developer on 2026-12-06; commands were executed locally by the developer, not by the documentation environment.


## 2026-12-06 — CU-GGUF.2 TCP port TOCTOU removal (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Audit finding:** the prior runtime selected an ephemeral TCP port by binding a temporary socket and closing it before spawning llama-server. Another local process could claim that port before llama-server bound it. The unauthenticated public /health endpoint was not sufficient proof that the listener belonged to the child process.

**Implementation:** removed the free-port probe and TCP listener. The adapter now creates a uniquely named socket path inside a private TemporaryDirectory under /tmp, starts llama-server with that path as --host, and connects through HTTPX AsyncHTTPTransport(uds=...). The directory remains present until the child is terminated/reaped and is then removed; the bounded capacity lease remains protected by the final cleanup guard. The regression asserts the .sock host, absence of --port, exact HTTPX UDS transport binding and temporary-directory cleanup.

**Source commits:** 671240b53f6be3156374cf8961c6230a3f18ee2d; test fixture correction d6e6cfed917492afbd0415855e6fa94b84a49f91.

**Local validation — NOT RUN in this environment.** Run the focused pytest/Ruff/compileall commands recorded below after syncing main. Real bundled llama-server compatibility with Unix sockets remains a required macOS runtime check. No live runtime PASS is claimed.


## 2026-12-06 — DRX-01.2 Helper stream adapter Runner scheme validation PASS (developer-reported)

**Environment:** developer-local macOS host, Xcode Runner scheme, destination `platform=macOS`.

**Command:**
```bash
cd desktop && xcodebuild -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS' test
```

**Result:** supplied Xcode test output ends with **`TEST SUCCEEDED`**. RunnerTests passed, including `testOfflineRuntimeHelperStreamFramingUsesBoundedBigEndianLengths`, `testOfflineRuntimeHelperStreamWheelPayloadUsesExactDeclaredInventory`, `testOfflineRuntimeRelayHeaderLengthUsesBoundedBigEndianPrefix`, command-specific/exact-EOF bounds and Runtime Output limit regressions. The complete RunnerTests suite in the supplied output passed.

**Scope and limits:** confirms the Runner scheme build and XCTest coverage for DRX-01.1/01.2 shared framing and Helper compilation at this revision. It does not validate Backend DRX-01.3, a signed live Runner→Helper→XPC transfer, Runtime Output over actual XPC, or real Diffusers installation.

**Status:** DRX-01.2 focused Runner scheme build/XCTest **PASS (developer-reported)**. DRX-01.3 Backend pytest/Ruff/compileall remain pending; signed end-to-end/runtime acceptance remains open. Evidence supplied by the developer on 2026-12-06; commands were not executed by the documentation environment.

---


## 2026-12-06 — DRX-01.4 regression additions (LOCAL VALIDATION PENDING)

Source-only regression additions on `main` cover truncated Runtime Output frame prefixes, streamed per-file SHA-256 mismatch, and trailing bytes, with assertions that the request-owned Backend temporary output tree is removed on failure. Existing focused tests cover successful wheel transfer/Runtime Output reconstruction, App Group access prohibition, Helper failure and stage discard, manifest/path rejection, truncated payload, timeout and cancellation. RunnerTests cover bounded framing, exact EOF and wheel inventory.

**Required local validation from `backend/`:**
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```

**Result:** not run in this environment. No PASS is recorded. Run these against the current `main` HEAD and report the exact output before marking DRX-01.4 validation complete. Signed Runner→Helper→XPC smoke and real Diffusers installation are separate runtime acceptance gates.


## 2026-12-06 — DRX-01.4 first local run: one regression fixture correction (REVALIDATION PENDING)

Developer ran the focused Backend unittest selection on macOS: **21 tests run, 20 passed, 1 failed**. The failure was `test_collect_runtime_output_rejects_trailing_bytes_and_cleans_temp`: the fixture supplied an empty `entries` list, which is invalid under the existing manifest contract (manifest requires at least one entry), so collection correctly failed with `offline_runtime_xpc_output_manifest_invalid` before reaching the intended trailing-byte assertion. Targeted Ruff reported **All checks passed!** and compileall completed without diagnostics.

Corrected the test fixture to include a valid `bin` directory entry, so the stream should pass manifest validation and then reach the appended `EXTRA` bytes. Source fix commit: `ef54a487f8448acd34c792e5b51d6cd520130f4d`. This correction has not yet been rerun locally. Do not mark DRX-01.4 PASS until the focused unittest selection, Ruff and compileall are rerun on this updated `main` HEAD and all pass.

## 2026-12-06 — DRX-01.4 Backend focused validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands:**
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```

**Reported result:** unittest **21 tests, OK** (6.735s); Ruff **All checks passed!**; compileall completed with no diagnostics.

**Scope:** closes the focused DRX-01.4 Backend regression unittest/Ruff/compileall gate, including truncated Runtime Output frame prefix, streamed file digest mismatch, trailing bytes, and request-owned temporary-output cleanup. Evidence is developer-reported; commands were not executed by the documentation environment. This does not establish signed Runner→Helper→XPC end-to-end streaming or a real Diffusers installation; those remain separate runtime acceptance gates.

## 2026-12-06 — CU-GGUF.2 bounded opt-in llama-server stderr diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The opt-in live acceptance path now captures llama-server stderr through a continuously drained pipe, retaining only the latest 8 KiB in memory. It enables the pinned llama.cpp revision's error-only log verbosity (--log-verbosity 1) and includes the bounded diagnostic tail in the live test failure output. Normal production inference keeps stderr redirected to DEVNULL and does not enable diagnostic capture. The response error contract remains the stable gguf_tool_completion_failed; diagnostic text is held on the internal exception for the opt-in live test only.

Source/test commits: c081622332447c986b4fe21bfd53946741f76e9d, 90746f871ee6bb8ec25ed7025873acded1517ac0, aad5d3f435911115da1be3662fa3d7566e1df9d7, 290ae2c68a0c947336c05e35d79409982c0e1c4f, 5a2d137ab859b03d505cfcdde4e830b2cf5422b1, 152b5fc9cecb53386f285d700a8b19deb2e2211c. Developer-local pytest, Ruff and compileall validation on this diagnostic-capture implementation are pending. The prior reported 13-test API/inference pass predates these changes and is not evidence for the current source. The real GGUF strict-schema live acceptance remains blocked on the exact sampler initialization failure and must be rerun to collect the new bounded stderr evidence.


## 2026-12-06 — CU-GGUF.2 API-key binding regression validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; command executed from `backend/`.

**Exact command:**
```bash
python -m pytest tests/test_gguf_computer_use_inference.py -q
```

**Reported result:** **9 passed** in 0.20s. One non-failing third-party AnyIO `PytestRemovedIn10Warning` reports the deprecated `_pytest.python.CallSpec2` alias.

**Scope:** validates the focused inference-service regression selection after adding assertions that the per-process API key is sufficiently long and that the exact generated key is bound to the HTTP Bearer Authorization header. This is a mocked service/unit-test result; it does not prove live server authentication, real UDS behavior, schema acceptance, or successful Gemma 3 generation. ADR-138 remains OPEN / BLOCKED pending the full candidate runtime and strict-schema positive/negative live gates.


## 2026-12-06 — Diffusers macOS Seatbelt and offline Installer focused validation PASS (developer-reported)

**Source revision:** `0d0d76e198bb8bc0dba21982b61d053e0d323837` (bounded Seatbelt preflight stderr diagnostics and regression coverage).

**Environment:** developer-local Apple Silicon macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands and reported results:**

```bash
python -m pytest tests/test_diffusers_offline_sandbox.py -q
```

**17 passed**, 1 non-failing AnyIO `PytestRemovedIn10Warning` (deprecated `CallSpec2` alias), 1.46s. The macOS integration case in this selection created a no-pip venv under the private stage and executed a trivial assertion using its staged Python through the Seatbelt runner.

```bash
python -m pytest tests/test_diffusers_offline_runtime_installer.py -q
```

**18 passed**, 1 non-failing AnyIO `PytestRemovedIn10Warning`, 0.19s. This validates the focused Installer regressions, including fail-closed behavior and the mocked offline install transaction; the installer test's package/Worker commands are test doubles, not a real package installation.

**What this closes:** the bounded diagnostic change is locally regression-tested; the macOS Seatbelt runner can launch the host interpreter, create a private staging venv, and execute the staged interpreter for a trivial command. The focused offline Installer regression suite also passes.

**What remains unproven / blocked:** real wheel installation from the user's release bundle, actual Managed CPython 3.14.10/XPC Worker execution and Runtime Output handoff, network-denial under attempted package traffic, Registry activation, `torch`/`diffusers` imports, MPS inference and generated image output. These results do not authorize bypassing the wheel-by-wheel security review, publisher/signature checks or existing fail-closed consent gates. Ruff/compileall were not run as part of the two reported commands. The AnyIO warning is non-failing and unrelated to this change.

## 2026-12-06 — Diffusers offline XPC stage adapter focused validation PASS (developer-reported)

**Source baseline:** `f6cd66eaf66018d9d9d7d570db0d6c85b71e1e1d` (documentation-only commit following the Seatbelt and Installer focused validation).

**Environment:** developer-local Apple Silicon macOS host, active CPython 3.14 virtual environment; command executed from `backend/`.

**Exact command:**
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
```

**Reported result:** `Ran 21 tests in 7.594s` / `OK`; all 21 tests passed, with no warnings reported.

**Coverage represented by this focused suite:** wheel transfer without Backend access to the App Group, rejection of symlinked wheel/helper inputs, duplicate or invalid wheel identities and transferred-wheel drift, fixed `create_environment → install_wheels → validate_environment` sequencing, request deadlines, cancellation and cleanup, capability-probe validation, and Runtime Output streaming with digest, truncation, trailing-byte and path-traversal rejection plus temporary-tree cleanup.

**Scope boundary:** this is the Backend XPC-stage adapter unittest suite. It validates protocol handling and mocked/fake transport behavior; it does not demonstrate a live signed Runner→Helper→XPC Service session, actual Worker package execution, OS-enforced network denial during pip, installation from the user's release bundle, Runtime publication/Registry activation, `torch`/`diffusers` imports, MPS inference or image generation. Keep the existing execution, security-review and publisher/signature consent gates fail-closed. The prior 17-test Seatbelt smoke and 18-test Installer regression results remain separate focused gates; none of these test suites is end-to-end installation acceptance.

## 2026-12-06 — Diffusers XPC helper stderr diagnostic regression validation PASS (developer-reported)

**Source baseline:** XPC helper stderr diagnostic capture from `95e4bdd56f739baa64832436bccd18e9974d2bd6`; test-fixture newline correction from `4677a771de603f278e1e35dda8ad42f928cd2ee0`.

**Environment:** developer-local Apple Silicon macOS host, active CPython 3.14 virtual environment; command executed from `backend/`.

**Exact command:**
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
```

**Reported result:** **22 tests passed** in 7.124s; `OK`. The first run exposed a test-fixture issue: byte strings contained literal backslash-n characters instead of newline bytes. The fixture was corrected without changing the diagnostic allowlist implementation, and the complete 22-test selection then passed.

**Scope:** validates the Backend XPC-stage adapter unittest suite, including reduction of recognized Runner/Worker stderr tokens to fixed allowlisted diagnostic codes. Helper stderr capture remains bounded to 4 KiB and arbitrary paths/free-form text are not surfaced. This is unit/fake-transport coverage, not a live signed Runner→Helper→XPC Service session or actual Worker installation.

**Still unproven:** actual wheel installation from the user's release bundle, live XPC Worker execution and Runtime Output handoff, network denial under package traffic, Registry activation, `torch`/`diffusers` imports, MPS inference and generated image output. Ruff/compileall were not run for this validation. Keep security review, publisher/signature and execution consent gates fail-closed.


### DRX-01.6 — Additional local static validation (developer-reported)

**Source baseline:** `95e4bdd56f739baa64832436bccd18e9974d2bd6` plus the test-fixture correction `4677a771de603f278e1e35dda8ad42f928cd2ee0`. The focused 22-test unittest result is recorded above.

**Exact commands** (from `backend/`):

```bash
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```

**Developer-reported results:** Ruff printed `All checks passed!`; compileall completed with no diagnostics. Together with the 22-test unittest run, this closes the focused Backend adapter unit/lint/compile validation gate. This remains local evidence reported by the developer, not a live XPC or installation acceptance result.


## 2026-12-06 — Computer Use Provider ID bound correction (LOCAL VALIDATION PENDING)

The live Debug Desktop failure `ProviderToolCapabilityError: provider_id is invalid` was traced to a contract mismatch: the trusted capability profile accepted Provider IDs of at most 64 characters, while `ProviderDefinitionRequest.id` accepts up to 100. The four configured GGUF Provider IDs reported by the developer have lengths 31, 73, 69 and 71; the three longer IDs were rejected before inference. Source correction on `main` aligns the trusted Provider ID bound to 100 characters while retaining the adapter ID's independent 64-character bound and canonical lowercase identifier character set. No Provider IDs, Session bindings, fingerprints, model configuration or inference engines were changed. Regression coverage accepts 100-character and observed long-form IDs, rejects 101-character/invalid IDs, and keeps adapter IDs bounded. Source commit: `d433cebd51373febbd9401ac58d2ca6dbf854002`; test commit: `69a5738cb78ac41a5462ecf21b6c06c7697f8800`. Developer-local focused pytest, Ruff and compileall have not yet been reported for this correction. Live Debug Desktop retest and packaged runtime acceptance remain open; no Computer Use execution success is claimed.

## 2026-12-06 — Diffusers Desktop offline bundle selection (LOCAL VALIDATION PENDING)

**Source commit:** `3ca8b59cb230687f280453c154ce2c02a0031e2f`.

Desktop Diffusers selection now targets the existing authenticated offline-bundle review endpoint rather than initiating a PyPI wheelhouse acquisition. The selected ZIP is staged in a temporary app directory, hashed locally, and submitted with its path; Backend independently copies and verifies the archive. The client rejects mismatched digest/size, wrong source/target/version, missing identity fingerprints, or any response that claims `approval_ready=true` or `installable=true`. Widget presentation keeps Install disabled while security approval and isolation preflight are pending.

**Validation NOT RUN in this environment.** No Dart formatter, Flutter tests, analyzer, local Backend API run, macOS Seatbelt preflight, wheel installation, Runtime activation, imports, MPS inference or image generation is claimed.

Developer-local commands from `desktop/`:

```bash
dart format --output=none --set-exit-if-changed \
  lib/services/native_inference_service.dart \
  lib/screens/native_inference_screen.dart \
  lib/screens/bundled_inference_engines_section.dart \
  test/native_inference_service_test.dart \
  test/bundled_inference_engines_section_test.dart

flutter test \
  test/native_inference_service_test.dart \
  test/bundled_inference_engines_section_test.dart

flutter analyze \
  lib/services/native_inference_service.dart \
  lib/screens/native_inference_screen.dart \
  lib/screens/bundled_inference_engines_section.dart \
  test/native_inference_service_test.dart \
  test/bundled_inference_engines_section_test.dart
```

The feature remains source-implemented but locally unvalidated. Real installation remains blocked by the existing wheel-security approval and macOS deny-network isolation gates.



## 2026-12-08 — Complete Hugging Face package downloads (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source/test commit: fe9a1b4d03bac2957613d7dbf7d0edd3368fe073 and 31b6b7afd9dd27365a2456610b53abe5993c13ae.

Added regression tests for:
- rejecting a weight-only Hugging Face model-package file list when the pinned repository also contains configuration/tokenizer files;
- extending an existing verified subset manifest, retaining the already verified file, downloading the missing file, and publishing package_complete: true.

No local tests, formatter, analyzer, or macOS UI validation were executed in this environment. No PASS is claimed.

Recommended local validation:

```bash
cd backend
python -m unittest discover -s tests -p 'test_hugging_face_model_package_download.py'
python -m unittest discover -s tests -p 'test_native_inference_api.py'

cd ../desktop
dart format --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart
flutter test test/native_inference_service_test.dart
flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart
```

After updating the app locally, verify Discovery Models downloads the full pinned file set, then use **Complete Download** on a legacy Hugging Face model card and confirm the existing weights are retained while missing configuration/tokenizer files are added.


## 2026-12-08 — Final package completion source corrections (LOCAL VALIDATION PENDING)

Final source corrections:
- Desktop screen restored from its exact pre-change blob and completion action kept limited to managed Hugging Face package cards: 180d6e9d19584470b80253c1c347e6252c94c766.
- Stored Hugging Face token applied to pinned model metadata, with a regression test: 7d69563d4ac4a9ccf96a9bca4858283f1f47a964.
- Completion error visibility and gated metadata status mapping: e64e1fea413863ce955aa819c6221a0536d813d6, 43be53db0b4d1740c6c948c9d5692621ede0e562.

No local test, formatter, analyzer, or app smoke test has been executed in this environment. Validation status remains pending; no PASS is claimed.


## CI execution status — 2026-12-08

The Backend CI workflow was retried for commit 01999b31bf7ba2027d898d2fcb433deaba441227 (run 48062646506, attempt 2) and ended with failure before runner allocation: the job reported runner_id 0 and no steps/logs were available. The Desktop CI job was cancelled before steps began. These runs did not provide test results and are not treated as code/test PASS or as evidence of a test assertion failure.

The local validation command list also includes the model-catalog credential regression test:

```bash
cd backend
python -m unittest discover -s tests -p 'test_model_catalog.py'
```

Local validation remains pending.


## 2026-12-08 — Developer-reported package download test failures and source fixes

The developer ran the listed focused tests locally and supplied the following results before the follow-up correction:
- `test_hugging_face_model_package_download.py`: 18 tests, 1 error (`resume_manifest_mismatch` in verified-subset completion).
- `test_native_inference_api.py`: 82 tests, 6 errors. Five errors were caused by a SyntaxError at `hugging_face_review.py:108`; the remaining failure was the weight-only file-list API test reaching the same syntax error.
- `test_model_catalog.py`: 43 tests passed.
- Flutter focused test: 135 tests passed.
- `flutter analyze`: 94 info-level lint findings were reported; no warning/error-level diagnostics appeared in the pasted output.

Source corrections on main remove the stray outer `except` that made the metadata-review module invalid Python, and allow an empty legacy `model_metadata` object when extending a verified subset manifest. Existing nonempty metadata must still match. Source commits: `33800d0f1ea95cdbe08a0086424f4ff1f3c5cf05` and `6c2cc340490ce442411b37fb1a5d09dee7c14d9c`.

**Revalidation pending.** The Backend tests have not yet been rerun against these fixes; no post-fix PASS is claimed.

## 2026-12-08 — Settings Hub layout correction

- Source change on `main`: the Settings Hub content is now vertically scrollable, its content column uses minimum height, the fixed-height lower spacer is replaced with bounded spacing, and the card height no longer forces a 390 px minimum beyond available viewport constraints.
- Evidence: user-reported macOS Debug run showed a 60 px `RenderFlex` overflow at `settings_hub_screen.dart:47` with a 586 px body constraint.
- Validation status: local Flutter test, analyzer, and formatter checks are pending; no PASS is claimed.


## 2026-12-08 — Computer Use trusted-handler rejection diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The trusted Tool consumer now preserves a bounded allowlist of non-sensitive error codes emitted by the read-only `observe_application` handler. The handler uses a typed `TrustedToolHandlerError` base; arbitrary exception text, runtime details and unknown codes remain hidden behind the existing generic fail-closed rejection. Tool admission, authorization, session fencing, handler dispatch and execution permissions are unchanged. Regression coverage verifies allowlisted-code preservation and rejection of arbitrary text.

Source commits: `87c6bf111040956ea98eb0462130a65cecb2718c`, `b793a62c5da392b79d2bfa23c71392403e65852a`. Test commit: `e9cc2434c96f01e937e6855ec634df430855af31`. Local unittest, Ruff and compileall have not been run; no PASS is claimed. Live Debug Desktop retest remains pending.


## 2026-12-08 — Computer Use lint corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Resolved Ruff import-order/import-source findings in the trusted Computer Use handler and consumer. ISO-8601 UTC `Z` deadlines retain explicit suffix normalization without broad string replacement. The broad consumer exception boundary remains intentionally fail-closed for unexpected handler failures and is explicitly documented for Ruff; no exception text is exposed. Local pytest, Ruff and compileall have not yet been rerun after these corrections.


A follow-up source review removed a duplicate import introduced during the Ruff cleanup. Final local lint/test verification is still pending.

## 2026-12-08 — Persian application launch alias and macOS bundle-ID dispatch (SOURCE COMMITTED; VALIDATION PENDING)

Regression coverage was added for Persian `ماشین حساب را باز کن` resolving to `com.apple.calculator`, preservation of an unknown application name, and macOS launch dispatch using `open -b com.apple.calculator` with bundle-identifier-based postcondition verification. The shared alias resolver now accepts exact canonical bundle IDs as well as known localized/canonical names. Unknown names still use the original name-based launch path; no fuzzy matching or arbitrary translation was introduced.

Source: `86e07088694bc87a973a1b6f431fa041a7264cc7`, `61f15b68c9b76a67c9397d9202074b3269e40d8f`, `950f8846fd3461e6c757c69cebd07919711e54f8`. Tests: `3fc07269e9d8f29471b413382fe4cbfeec31d697`, `454e36517dc086679055e3cd4dbbc73a613a15af`, `1c894e9734076858b050c5fb45710416d00c1d29`.

Required local validation: focused semantic and macOS adapter pytest modules, Ruff on the changed Python files, and compileall. Then perform live Debug Desktop launch of Calculator on macOS and confirm the independent application-running postcondition. No local or live PASS is claimed by this source update.


## 2026-12-08 — stable-diffusion.cpp startup reconciliation: first developer-local run and macOS path correction

**Developer-reported environment:** macOS Apple Silicon, CPython 3.14 virtual environment; commands executed from `backend/`.

**Reported commands and results:**
- Focused Ruff command covering `runtime_manifest_v2_installer.py`, `runtime_activation_startup.py`, `main.py`, and the two focused test modules: **2 findings** in `main.py` — import ordering (I001) and a broad `except Exception` (BLE001) in the background installed-application catalog refresh.
- Focused unittest command covering `test_runtime_manifest_v2_installer`, `test_runtime_activation_startup`, and `test_runtime_registry`: **82 tests run; 1 failure**. The failing assertion compared the resolved executable path under `/private/var/folders/...` with an unresolved expected path under `/var/folders/...`.
- Focused `compileall -q` command completed with no diagnostics.

**Source correction on main:**
- `451f4df0800cb47cd569ba98ee4679d2f43997b2`: sort Backend startup imports and replace the broad catalog-refresh exception handler with the bounded expected exception types (`OSError`, `RuntimeError`, `TypeError`, `ValueError`).
- `d89562f604b5d827feaf33f36823735760f58e3c`: preserve the required module-level spacing after the reordered imports.
- `2e80e9fd31f3f1080a06e54775cc348df0e6a49d`: resolve the expected test executable path with `strict=True`, matching the canonical resolved path passed to the probe on macOS.

**Status:** The reported first run is **FAIL**; the corrections are source-committed, but the focused Ruff, unittest and compileall commands must be rerun against the corrected `main`. No post-fix PASS is claimed. Real Backend restart, Registry card state, and Wan model-load/video-generation smoke remain separate pending checks.


## 2026-12-08 — stable-diffusion.cpp startup reconciliation: second developer-local run

**Developer-reported environment:** macOS Apple Silicon, active project virtual environment; commands executed from `backend/`.

**Reported results after pulling the preceding fixes:**
- Focused Ruff command: **1 remaining I001 import-order finding** in `backend/main.py`, limited to the combined `api.task` imports.
- Focused unittest command (`test_runtime_manifest_v2_installer`, `test_runtime_activation_startup`, `test_runtime_registry`): **82 tests passed**.
- Focused `compileall -q`: completed with no diagnostics.

**Follow-up source correction on main:**
- `136dfb71cd70f6c36c65bfa17b14156dd65fc555`: split the three `api.task` imports into the exact groups requested by Ruff's I001 diagnostic.

**Status:** The reported 82-test run and compileall run are PASS for the source state before this final import-only correction. Ruff was FAIL with one I001 finding before the correction. All three commands must be rerun after pulling the latest commit; no post-correction PASS is claimed. Runtime restart and live Wan generation smoke remain pending.


## 2026-12-08 — Nested managed Wan model package path validation correction

The developer-provided managed-model inventory showed both Wan 2.2 GGUF files under a repository package directory inside the configured model store. The video-generation API previously required the selected GGUF file's immediate parent to equal the model-store root, incorrectly rejecting valid nested package artifacts as `VIDEO_MODEL_UNAVAILABLE`. The API now accepts a resolved regular file at any depth beneath the managed model root while continuing to reject paths outside the root, symlinked model files, and symlinked model roots. It does not move, redownload, or modify model artifacts. Regression tests cover nested package acceptance, outside-root rejection, and symlink rejection.

Source commit: `adee8d11209159f8fef0508a4e7a59ab9dac2157`; test commit: `2dc0bfbe0d9445c0f86927cd9e24b57901dc7cd0`. Developer-local Ruff, focused unittest, compileall, Backend restart, and live Wan generation validation are pending. This change only clears the model-path gate; VAE/UMT5 availability, active Runtime, CLI capability probe, and actual inference remain independent gates.


## 2026-12-08 — Installed application catalog lint follow-up (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Backend unittest run passed **123 tests** and compileall completed without diagnostics. The same run reported 25 Ruff findings across application intent, macOS adapter, local refresh API and focused tests. The findings were reviewed individually rather than applying unsafe autofixes: imports were normalized; the external-observer/background-refresh broad catches remain fail-closed and now carry scoped BLE001 suppressions; ISO timestamps retain explicit terminal-Z UTC handling through a dedicated parser; UTC timestamps use the Python 3.11+ datetime.UTC constant; invalid helper output now raises TypeError; deliberately explicit intent/action guards retain their structure; and nested test contexts were combined.

Correction commits: 50a31e76861aa6c1f15b9d285bf1d7e8a877ec96, c06afe727309fdd2f6ef4b833d04863f5f1f3112, 1aca8a6e870b008377f9d3c7a1319666c7e67b55, 987bc710d6384153170164372c9b1d8dba3df9df, 947cadbc23b46e1c2b8f5e983dc74af01e3fc929, 6fc641714011ca076a3b26f5a49bd9cf838bca76, 432fd1bb1389fc9d2999c0ae19f3ba4884be8cfa, b12708a153d98e093618271a194c7194c9258563.

The 123-test and compileall evidence predates these lint corrections. Post-correction Ruff, unittest and compileall reruns are required; no post-correction PASS is claimed.


## 2026-12-08 — Installed application catalog Ruff follow-up (LOCAL REVALIDATION PENDING)

The developer reran the focused Backend checks after the previous lint cleanup. The 123-test unittest suite passed and compileall completed without diagnostics. Ruff then reported three remaining findings: one import-order issue in application_intent.py and two stale datetime.now(timezone.utc) references in macos_adapter.py after the UTC import had been normalized. Both source findings were corrected in commits f05ce95db8e9f5e73301b1480a56983f91ab0804 and 16ca31f117e61b1593b0f3a60a67e3a85edd0894. The 123-test and compileall results predate these two final edits; rerun Ruff, the focused unittest suite and compileall before recording a final PASS. No post-edit validation is claimed.


## 2026-12-09 — Final application intent import-order correction

The developer reran the focused Backend checks after the previous source update: Ruff reported one remaining I001 import-order finding in application_intent.py; the focused unittest suite passed **123 tests**, and compileall completed without diagnostics. The import block was corrected in commit 4e08907443cfd12e16ab10d1fa3af704f9059449. The 123-test and compileall evidence predates this final import-only edit. A final Ruff rerun is still required; no post-edit lint PASS is claimed.
## 2026-12-09 — VG-02.1 developer Flutter validation (FAIL; test correction committed)

Developer-reported macOS run of `flutter test test/widgets/video_generation_preflight_dialog_test.dart`: **3 tests passed, 1 failed**. The failing test attempted to cast the keyed prompt wrapper (`Container`) to `SelectableText`; the prompt is a descendant of that wrapper. The test finder was corrected to locate the nested `SelectableText` under the prompt key in commit `038809565f8fb1f528d4c7d2bdfdb9bf7216c725`.

Developer-reported targeted `flutter analyze` completed with **2 info-level diagnostics** in `desktop/lib/main.dart`: `use_build_context_synchronously` at line 2369 and `use_null_aware_elements` at line 2485. No analyzer error or warning was shown in the supplied output. These diagnostics are not represented as clean analyzer acceptance.

The widget test suite must be rerun after the finder correction. Dart format validation and macOS Debug visual/integration checks remain pending. VG-02.1 is NOT PASS until the rerun and remaining acceptance checks are recorded.
### VG-02.1 analyzer follow-up — source correction, local rerun pending

After reviewing the two developer-reported info diagnostics, the Chat video handler now checks `mounted` immediately after awaiting conversation creation before using the State's BuildContext, and uses a null-aware map entry for the optional `video_asset_id`. Source commit: `756f986ec525693554d4980ba1c1a165cf4710a1`. This is a source-level correction only; the developer must rerun targeted `flutter analyze` and the corrected widget tests. No clean analyzer/test result is claimed.
### VG-02.1 corrected widget test + analyzer validation — developer-reported PASS (2026-12-09)

Developer reran the focused macOS Flutter checks after commits `038809565f8fb1f528d4c7d2bdfdb9bf7216c725` and `756f986ec525693554d4980ba1c1a165cf4710a1`:
- `flutter test test/widgets/video_generation_preflight_dialog_test.dart`: **4 tests passed**.
- Targeted `flutter analyze` over `lib/main.dart`, the preflight dialog and its widget test: **No issues found**.

This closes the focused widget-test and targeted analyzer gates based on developer-provided output. Dart format validation and macOS Debug visual/integration acceptance (confirm/cancel behavior in the running app and unchanged ordinary text/image routes) have not been reported; VG-02.1 remains source implemented with those acceptance checks pending.

### 2026-12-09 — Final Ruff import-order correction
- The remaining `I001` finding in `backend/agent/computer_use/application_intent.py` was corrected by matching Ruff's required import grouping.
- This is a formatting-only change; no runtime behavior changed.
- Local Ruff rerun is pending; no new lint PASS is claimed.

### 2026-12-09 — Ruff import grouping follow-up
- Reapplied the import order exactly as shown in the user's latest Ruff diagnostic: standard-library imports followed by `collections.abc`, without an intervening blank line.
- Local Ruff rerun remains pending; no lint PASS is claimed.

### 2026-12-09 — Ruff import-block grouping follow-up
- Applied Ruff's latest suggested diff literally: standard-library imports remain together, followed by a blank line and `collections.abc.Iterable`.
- Awaiting local Ruff rerun; no lint PASS is claimed.


### 2026-12-09 — Ruff import-order correction (local validation pending)
- The developer's latest Ruff `I001` diagnostic specified standard-library imports (`re`, `threading`) followed by a blank line and `collections.abc.Iterable`.
- Updated `backend/agent/computer_use/application_intent.py` to match the displayed Ruff diff; source commit: `a6bbab0329387f65e8b00939ec866138634ec1ca`.
- This import-only correction changes no runtime behavior. The developer must rerun the focused Ruff command; no post-change lint PASS is claimed.


### 2026-12-09 — Ruff I001 excess-blank-line correction (local validation pending)
- Reviewed the developer's latest exact diagnostic: imports were already in the requested order; the suggested diff removes one excess blank line between the import block and `_ENGLISH_LAUNCH`.
- Applied that whitespace-only correction in `backend/agent/computer_use/application_intent.py`; source commit: `22d818377cd8a71368417103be9162660eeede57`.
- Local focused Ruff rerun is pending. No post-change lint PASS is claimed.

### 2026-12-09 — VG-02.2 developer-local validation: Flutter layout failure and source follow-up
Developer-reported local commands:
- Backend `ruff check` over the VG-02.2 inference/API/test scope: passed.
- Backend focused unittest suite: 30 tests passed.
- Backend focused `compileall -q`: completed without diagnostics.
- Desktop `flutter test test/widgets/video_generation_preflight_dialog_test.dart`: failed; five widget tests encountered a 25 px horizontal RenderFlex overflow in the resolution `DropdownButtonFormField` at `video_generation_preflight_dialog.dart:157`. Subsequent deactivated-ancestor Widget Inspector diagnostics were secondary reporting noise after the layout failures.
- Targeted `flutter analyze`: 96 info-level findings in the supplied output; no error-level diagnostic was shown.
- Repository-root `git diff --check`: reported no diagnostics.

Source follow-up on main: set `isExpanded: true` on the resolution dropdown so its selected-value row uses the available field width; the widget-test mount helper now asserts that no Flutter exception was captured after layout. Commits: `d6b65d0c4feb853d153758d109e0a3848e822079`, `5ddac99a6fd296b925095767a995af2d1a49ca28`.

Post-fix local Flutter test/analyzer rerun is pending. This record is not a PASS; VG-02.2 remains unaccepted until developer-local rerun and the remaining contract acceptance evidence are recorded.


## 2026-12-09 — VG-02.5 developer-local Backend validation (PASS; placement and hardware acceptance open)

**Exact validated commit:** `b54dd0b36bc428aba0146fa096998a5e18ee49dc` (developer-reported `git rev-parse HEAD`; matches the then-current `origin/main` / local `main` HEAD).

**Developer-reported macOS commands and results:**
- Ruff over `agent/inference/video_generation_scheduler.py`, `agent/inference/system_profiler.py`, `agent/inference/stable_diffusion_cpp_video_adapter.py`, `api/video_generation.py`, and the four corresponding focused test modules: **All checks passed**.
- Focused unittest modules (`test_video_generation_scheduler`, `test_system_profiler`, `test_stable_diffusion_cpp_video_adapter`, `test_video_generation_api`): **65 tests passed** in 6.184s.
- Targeted `compileall -q` over the same implementation/API/test scope: completed without diagnostics.
- Repository-root `git diff --check e0fa201c01f4944c8d7ed3dfb5cd4a892ae58dcd..HEAD`: completed without diagnostics.
- Additional scheduler-only Ruff passed; scheduler unittest suite: **15 tests passed** in 0.108s; scheduler `compileall -q` completed without diagnostics. The 15 scheduler tests are a subset of the 65-test run, not additional unique tests.
- Both telemetry-gap regressions passed: invalid in-flight sample and unavailable in-flight sample each reset the consecutive-pressure sequence.

**Working-tree note:** at the time the SHA was captured, the developer reported numerous modified/untracked runtime data, request, artifact, session and model-related paths. These were not included in the tested commit and were not cleaned, staged or modified as part of this validation record.

**Scope and remaining gates:** Backend focused validation is PASS for the exact commit above. This does not constitute full VG-02.5 acceptance. Configurable CPU-core reservation and per-stage CPU/GPU placement remain open; Desktop/macOS Debug integration, real Wan/model-backed generation, output-quality inspection, and M-series thermal/resource benchmarking remain unverified. Keep VG-02.5 PARTIAL until the roadmap acceptance criteria are met.


## 2026-12-09 — VG-02.5 stage planner source checkpoint (LOCAL VALIDATION PENDING)

Added typed stage/backend/resource planning source and five focused regression tests in `backend/tests/test_video_resource_planner.py`. No local test output has been supplied for this commit. Required developer validation from `backend/`:

- `ruff check agent/inference/video_resource_planner.py tests/test_video_resource_planner.py`
- `python -m unittest tests.test_video_resource_planner`
- `python -m compileall -q agent/inference/video_resource_planner.py tests/test_video_resource_planner.py`
- repository-root `git diff --check <previous-tested-sha>..HEAD`

This checkpoint is source-only. It does not validate live adapter stage dispatch, Metal/ANE execution, real model inference or full VG-02.5 acceptance.


## 2026-12-09 — VG-02.5 stage planner source revision c3ba48ea (LOCAL VALIDATION PENDING)

Source/test revision: `c3ba48ea19aa06784b7d2ad8348e8e66e7f086eb` (planner and regression test files; subsequent commits only document this checkpoint). The new pure planner is not wired to live adapter stage dispatch. Developer-local validation is required:

From `backend/`:
- `ruff check agent/inference/video_resource_planner.py tests/test_video_resource_planner.py`
- `python -m unittest tests.test_video_resource_planner`
- `python -m compileall -q agent/inference/video_resource_planner.py tests/test_video_resource_planner.py`

From repository root:
- `git diff --check 71a051925b12943170c4d6c568042076c4d304da..HEAD`

Record the exact local HEAD and unedited command outputs after running. No test PASS is claimed in this entry.


## 2026-12-09 — VG-02.5 stage planner developer validation (FAIL; source corrections committed; rerun pending)

Developer-reported validation of the stage planner:
- Ruff: **FAIL**, three TRY004 findings where invalid enum/bool types raised ValueError instead of TypeError.
- python -m unittest tests.test_video_resource_planner: **FAIL**, 5 tests ran and one errored. The unknown-backend test accessed .backend on the planner's tuple return instead of selecting its single plan.
- Targeted compileall -q: completed without diagnostics.
- Repository-root git diff --check 71a051925b12943170c4d6c568042076c4d304da..HEAD: **FAIL**, six documentation files had an extra blank line at EOF.

Corrections committed on main:
- Planner now raises TypeError for the three invalid-type cases flagged by Ruff.
- The unknown-backend test indexes the one-item tuple returned by plan_video_stages.
- Removed the extra EOF blank line from the six reported documentation files.

The reported compileall result is for the pre-correction source. Ruff, the focused unittest, compileall and repository-root git diff --check must be rerun after pulling the corrected HEAD. No post-correction PASS is claimed.


## 2026-12-09 — VG-02.5 stage planner developer-local validation (PASS; planner focused gates)

Developer-reported macOS validation after fast-forward pull to `0637cd15cb800d158b81a35c0ae5eabd5674c25f`:
- Ruff (`agent/inference/video_resource_planner.py`, `tests/test_video_resource_planner.py`): **All checks passed**.
- `python -m unittest tests.test_video_resource_planner`: **5 tests passed**.
- Targeted `compileall -q`: completed without diagnostics.
- Repository-root `git diff --check 71a051925b12943170c4d6c568042076c4d304da..HEAD`: completed without diagnostics.

This PASS closes the focused validation gate for the planner source/test slice at the reported revision. It does not validate live stage dispatch, Metal/ANE execution, real model inference, hardware benchmarking or full VG-02.5 acceptance; those remain open.

## VG-02.5 stage-plan validation hardening — 2026-12-09

Source commits: `e65ed2fc445785719349233ae4187dddbd6c549f` (planner), `f8223a0006d976c3731293b0a565bcf5df0ca861` (four regression tests), followed by project context, roadmap, protocol and changelog updates.

Added rejection of empty plans, duplicate stages, non-canonical stage order and invalid resource snapshot types. Four focused tests were added. **Validation status: NOT RUN in this environment.** Developer-local Ruff, `python -m unittest tests.test_video_resource_planner`, targeted compileall and diff-check are required. No PASS is claimed. This does not implement live stage dispatch or qualify Metal/ANE.

## VG-02.5 in-flight thermal guard and stage-plan validation — 2026-12-09

Source commits: thermal monitor `c9bd1f64d2c584540f777c07b7f9006f4dcf637c`, malformed telemetry correction `ff169f1570684a42ff2b0d984e3f960c2e873ca4`, scheduler tests `2ca25d079c746125aeb931a4e3abaf990671e21d` and fixture sequence correction `3a83b804a4ac7800fa1e2855e28b163b9b7f9652`. Stage planner hardening: `e65ed2fc445785719349233ae4187dddbd6c549f`; tests: `f8223a0006d976c3731293b0a565bcf5df0ca861`.

The scheduler now cancels an active generation after two consecutive explicit constrained thermal samples (default 3 seconds); normal and telemetry-gap samples reset the streak. Added focused tests for cancellation and telemetry gaps. Planner tests cover empty, duplicate, reordered stages and invalid resource snapshots. **Validation status: NOT RUN in this environment.** Run targeted Ruff, scheduler and planner unittests, compileall and diff-check locally. No PASS is claimed. This remains partial VG-02.5; live stage dispatch and hardware/model acceptance are open.

## VG-02.5 planner test fixture correction — 2026-12-09

User-reported local run: Ruff passed, but the combined scheduler/planner unittest run failed in `test_unqualified_accelerators_fall_back_to_declared_cpu` because its fixture supplied `DENOISING` before `TEXT_ENCODING`, contrary to the planner's canonical stage order. The planner's fail-closed ordering check is intentional. Corrected the test fixture to declare `TEXT_ENCODING` before `DENOISING` and adjusted expected CPU thread results to `[3, 7]`. Source commit: `29f2deb57c99468488e4a345b52059af38960dbe`.

**Validation status for the fixture correction: PENDING user rerun.** The previous run had Ruff, compileall and diff-check passing, but the unittest suite failed with one error (`Ran 30 tests`). No overall PASS is claimed until rerun.

## 2026-12-09 — VG-02.5 scheduler and stage planner regression validation (PASS)

Developer-reported local macOS validation after fast-forward pull to `f9e6f8038`:

- Command: `python -m unittest tests.test_video_generation_scheduler tests.test_video_resource_planner` (from `backend/`).
- Result: **30 tests passed**, `Ran 30 tests in 0.128s`, `OK`.
- The run exercised scheduler queue/resource/thermal paths and planner stage-order/backend-fallback behavior. Expected warning logs were emitted by tests covering constrained thermal telemetry, memory pressure, unavailable telemetry and queue saturation; the suite completed successfully.

This PASS validates only the reported 30-test focused unittest suite at the pulled source revision. Ruff, compileall and diff-check passed in the developer's preceding run before the fixture-only correction; they were not rerun in the latest output and are not re-attributed to this revision. Full VG-02.5 remains partial: the planner is not wired to live stage dispatch, and Metal/ANE, real model inference, macOS integration and M-series hardware qualification remain unverified.


## 2026-12-09 — CU-J.0 developer-local validation report and Ruff corrections

The developer fast-forwarded `origin/main` to `ffb32ee458bb2d393d48f64471481fe4d9c3382e` and reported the following local macOS/Python 3.14 results for the CU-J.0 focused selection:

- `python -m pytest tests/test_computer_use_operation_contract.py tests/test_computer_use_operation_api.py tests/test_computer_use_provider_tool_definitions.py`: **58 passed** in 1.87s.
- `python -m compileall -q agent/computer_use/operation_models.py`: completed without diagnostics.
- `git diff --check`: completed without diagnostics.
- Initial targeted Ruff run reported four findings: UP035 (import `Mapping` from `collections.abc`), UP037 (unquoted return annotation), I001 (test import formatting), and SIM117 (combine nested test contexts). The Ruff run therefore did not pass.
- Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning`.

The four Ruff findings were corrected on `main` without changing the Operation contract, schema version, digest format or test assertions:
- Source: `e8925d49f52968874d5a277985e0ce3a6448a975`.
- Test: `f2d00b5205585681be3aad16ac4a9b4390e3120b`.

**Post-correction validation is PENDING.** The 58-test, compileall and diff-check evidence above predates the two Ruff correction commits and must not be attributed to their resulting HEAD. Rerun targeted Ruff, the same three pytest files, compileall and repository-root `git diff --check` after pulling the latest `main`. CU-J.0 focused validation is not yet fully closed; live macOS/TCC/ScreenCaptureKit acceptance remains a separate later gate.


## 2026-12-09 — CU-J.0 developer-local rerun and final Ruff import correction

After fast-forwarding to `896deb03fbf6cb15d321f563c78df3c98f9db2bf`, the developer reported:
- Focused pytest selection (Operation contract, Operation API, Provider Tool definitions): **58 passed** in 1.79s.
- Targeted `compileall -q agent/computer_use/operation_models.py`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.
- Ruff still reported one `I001` import-order finding in `operation_models.py`: `collections.abc.Mapping` needed to precede `dataclasses.dataclass`.

Corrected that exact import ordering on main in commit `c65f347d87b8e2e10b8a61d2b5d9777d29872951`. The 58-test, compileall and diff-check evidence is from the immediately preceding developer run and is not a post-correction validation of this final lint-only commit. **Final targeted Ruff rerun is pending.** The focused tests remain green at the developer-reported pre-correction revision; do not close the complete CU-J.0 local validation gate until Ruff passes on the corrected HEAD.


## 2026-12-09 — CU-J.0 focused local validation CLOSED (PASS)

Developer-reported macOS/Python 3.14 validation is complete for the CU-J.0 focused source/test slice. After pulling `46e84475bf387d227acda7b2459f6c2e98ca87f9`, targeted Ruff reported **All checks passed** for `agent/computer_use/operation_models.py` and `tests/test_computer_use_operation_contract.py`. The immediately preceding developer run on the same functional source/test state reported **58/58 pytest tests passed** across the Operation contract, Operation API and Provider Tool definition suites; targeted compileall and repository-root `git diff --check` completed without diagnostics. The final intervening source change only corrected import ordering, and the final Ruff run validates that correction. Pytest emitted one non-failing AnyIO deprecation warning.

**Disposition:** CU-J.0 source reconciliation, contract correction, focused regression tests and developer-local validation are complete. This PASS is limited to the named Python source/test slice and checks; it does not claim live macOS TCC/ScreenCaptureKit/Provider acceptance, which remains a later CU-J.8/CU-H gate. CU-J.1 may proceed.


## 2026-12-09 — CU-J.1 Visual Evidence Lifecycle Integration (SOURCE/TESTS COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Backend one-shot visual capture-attempt claim and per-Operation observation API integration.

**Changed source:**
- `backend/agent/computer_use/visual_evidence_store.py` — atomic owner-bound capture-attempt claim, bounded count, operation-lifetime expiry, and request/operation cleanup.
- `backend/api/computer_use_approvals.py` — consumes the claim for every consented capture result before storing any PNG.

**Regression source:**
- `backend/tests/test_computer_use_visual_evidence_store.py` — one-shot consumption, cleanup/reclaim and validation bounds.
- `backend/tests/test_computer_use_operation_api.py` — repeated unsuccessful observation attempt is rejected by Backend lifecycle.

**Commits:** source `a488aeeb420c80daf7fb9dd6fefef64e7671cb44`, `48e80bf0297d50ce44a5f139da6bae1dbea9f468`, `33e891ab36f21fa24c8623f32a197d8a68fe7ada`; tests `e114b499ff436cdd3a50a9e6dd0f8825fadfeec2`, `a4a0b287c95b120ebd0619625e46cead4af9e66a`.

**Developer-local validation — NOT RUN in this environment.** Run from the repository root:
```bash
cd backend
python -m pytest -q tests/test_computer_use_visual_evidence_store.py tests/test_computer_use_operation_api.py
ruff check agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_computer_use_visual_evidence_store.py tests/test_computer_use_operation_api.py
python -m compileall -q agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
cd ..
git diff --check
```

**Status:** SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING. No test PASS, compile PASS, Ruff PASS or diff-check PASS is claimed. Live Runner TCC/ScreenCaptureKit and Provider Vision acceptance are not established by these source changes and remain separate runtime gates.


**CU-J.1 follow-up source/test commits:** `VisualEvidenceStore.put` now requires the exact matching attempt claim and atomically consumes its single upload allowance under the lock. Added regression coverage for rejecting uploads without a claim. Source: `1791e54d8fbef47e6e0da638a32a4fa69c73f216`; tests: `e0f4dc22d279fe0eddf1ef8fd9f7602fff00e4eb`, `0b97fc33b350ac260ae19f93ffcb945b7d8b9b51`. The same local validation commands above remain pending; no PASS is claimed.


**CU-J.1 consent-boundary follow-up:** the observation API now validates the full authenticated Desktop consent binding against exact Operation/Request/Conversation/digest/application and strict one-shot/one-frame/retention fields before consuming the attempt. A negative regression rejects consent copied from another Operation and confirms that rejection leaves the legitimate attempt available. Source commits: `c4967494be02cd77591e96aa4d0ed006fc50250b`, `8bf330fa59b87e4ae63f4a4f2b3199ce93f13cdc`; test commits: `0912eda5eecb56f472ef565e8a8d6b7b145ed942`, `92027e0190f8eb2e2ebdbbd6b22c5b13c23caf17`, `424da28573de9c3af6dbb766b7065a1e13501b99`. All local validation commands remain pending.


## 2026-12-10 — CU-J.1 developer-local validation and final lint follow-up

Developer-reported local macOS/Python 3.14 validation after pulling the then-current `main`:
- Focused pytest selection (`test_computer_use_visual_evidence_store.py` and `test_computer_use_operation_api.py`): **46 passed**, 15 subtests passed, with one non-blocking AnyIO/pytest deprecation warning.
- Targeted Ruff: **FAIL**, one remaining `I001` import-spacing finding in `backend/api/computer_use_approvals.py`.
- Targeted `compileall -q`: no diagnostics reported.
- Repository-root `git diff --check f735710196b35835e621e299b5131e974faf0482..HEAD`: **FAIL** on the then-current checkout, reporting trailing whitespace in the newly added source-commit metadata line in this log. That line is already free of trailing whitespace in the current fetched `main` version.

Correction committed on `main`:
- Added the required blank line between the final import and module logger in `backend/api/computer_use_approvals.py`; source commit: `577a1b10d46f2f49613b6b051609c4a8a5cfc491`.

**Post-correction local validation is PENDING.** The 46-test PASS and compileall result predate the import correction and are not attributed to the resulting HEAD. Rerun targeted Ruff, the same focused pytest command, targeted compileall and repository-root `git diff --check` after pulling latest `main`. No post-correction PASS is claimed.

 
## 2026-12-10 — VG-02.A Model-Agnostic Execution Contract (VALIDATION PENDING)

**Source:** Backend contract foundation and focused regression tests on main.  
**Commands required from backend/:**
- ruff check agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py
- python -m unittest tests.test_video_generation_execution_contract
- python -m compileall agent/inference/video_generation_execution_contract.py
- repository-root git diff --check

**Result:** NOT RUN in the developer-local environment available to the project owner.  
**Status:** PENDING — no PASS is claimed. Existing video API, scheduler and stable-diffusion.cpp adapter regression suites must also be run locally before this batch is accepted. GitHub Actions is not a substitute for these local checks.


## 2026-12-10 — CU-J.2 Desktop validation follow-up (FULL TEST PASS; WARNINGS CLEARED)

Developer-local rerun from `desktop/`:
- Full `flutter test`: **PASS**, 865 tests passed.
- `flutter analyze`: **179 info-level issues**, with no warning or error diagnostics. The two prior `invalid_use_of_visible_for_testing_member` warnings are no longer present. Remaining info findings are non-blocking lint/style/deprecation notices.
- `dart format --output=show test/computer_use_operation_service_test.dart` exposed two formatting-only differences (multiline map formatting and `http.Response` layout). Applied those exact formatting changes on `main` in commit `51d6c233530949b47d1817d9738724b7080ae7cb`.
- Dependency resolution succeeded. The 24 newer package versions reported by Pub are incompatible with current dependency constraints; no dependency upgrade was performed.

The reported tests/analyzer results were run against the preceding source state; rerun format check, focused/full tests and analyzer after pulling the formatting commit before recording final post-commit validation. CU-J.2 remains partial pending those reruns and macOS OCR runtime/integration acceptance.


## 2026-12-10 — CU-J.2 post-format Desktop validation (TESTS + ANALYZER PASS; RUNTIME GATE OPEN)

Developer-reported rerun from `desktop/` after pulling the formatting and analyzer-warning fixes:
- `dart format --output=none --set-exit-if-changed test/computer_use_operation_service_test.dart`: **PASS**, 0 files changed.
- Focused `flutter test test/computer_use_operation_service_test.dart`: **PASS**, 20 tests (reported twice).
- Full `flutter test`: **PASS**, 865 tests.
- `flutter analyze`: **179 info-level findings**, **zero warnings and zero errors**.
- Pub dependency resolution succeeded; 24 newer package versions are outside the current dependency constraints. No upgrade was attempted.

**Disposition:** Desktop test and analyzer gates are PASS for the developer-reported checkout. Analyzer is not info-clean; the remaining findings are informational lints/deprecation notices and are not promoted to warnings. This does not close CU-J.2: macOS local OCR runtime smoke test and end-to-end integration acceptance remain pending. No claim is made that those runtime checks were executed.


## 2026-12-10 — CU-J.2 one-shot local OCR attempt claim (SOURCE/REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** prevent repeated Apple Vision helper launches for one Operation-owned visual evidence item, including concurrent/retried calls.

**Implementation:** `VisualEvidenceStore` now stores `local_ocr_attempted` on the existing evidence entry and exposes an atomic exact-owner claim. The authenticated local OCR route consumes that claim only after revalidating the Operation, Request, deadline, consent, Provider and evidence ownership, and before starting ProcessManager. The claim is consumed on success, failure, timeout or cancellation and naturally expires/clears with the existing evidence entry. Duplicate calls return `local_ocr_attempt_already_consumed`; no parallel registry was added.

**Commits:** `85369420674502744972c3856ec87fb8093a4ce6`, `9f101af7a73e09cb100f667b7d6f2b56b9dd011d`, `a233fbf5cc3e400fbd9b6317d9398b2510d22dbe`, `65b314a4e9537ce9265c37cfef12e4f55a7beaee`; regressions `76ca2c4f15786b80671cf501495b9c08bab209b6`, `dc40c2ae492487d0841acfe3fe3c606946c93ab1`, `03d52ba4ad63d38cd2082d31eae43a8d0b6c4136`, `cf963cbc8ea47ef0644247ec47db6f4680836503`; protocol amendment `781efcf6342c9ffe4254f8387c1b7a42dfb62dbc`.

**Local validation:** NOT RUN in this GitHub/documentation environment. Prior developer-reported Backend focused tests (74 passed, 21 subtests), Ruff and compileall predate this batch and are not attributed to the new HEAD. Rerun from `backend/`:

```bash
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py tests/test_computer_use_visual_evidence_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
cd ..
git diff --check
```

The Desktop 865-test/analyzer/format PASS and prior Swift type-check are recorded separately; they do not prove the latest Backend batch or macOS OCR runtime. A non-sensitive live OCR smoke test and end-to-end integration acceptance remain pending. No new validation PASS is claimed.


## 2026-12-10 — CU-J.2 Desktop OCR response contract hardening (SOURCE/REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** enforce the typed, bounded Backend OCR result contract again at the authenticated Desktop API boundary before OCR text is appended to the same local Ollama target-resolution prompt.

**Implementation:** Desktop now validates schema version, fixed source, untrusted trust label, complete/truncated consistency, media-byte exclusion, maximum 32 KiB joined text, at most 256 lines, 256 characters per line, finite confidence in [0,1], exact normalized bounding-box keys/ranges, and equality between joined line text and the projected text. Malformed results fail with `FormatException` and are not passed to the model.

**Commits:** source `e251fcd629c83acb9c96227458315a0c316d2ac6`, `691aee0fbe3a571670de8552787ea73ea7b8b32e`; regressions `df29401ac4b955ccf41faff65c5112cb40fc3d36`, `8d63e72cfb2e521d011707991c0154544f08774a`, `2654bda888cb8b8ab8a477f86fab683938a26c1f`.

**Local validation:** NOT RUN in this environment. Previous 865-test Desktop PASS predates this change. Run from `desktop/`:

```bash
dart format --output=none --set-exit-if-changed lib/services/computer_use_operation_service.dart test/computer_use_operation_service_test.dart
flutter test test/computer_use_operation_service_test.dart
flutter analyze
```

The full Flutter suite should also be rerun before accepting the Desktop batch. No post-change format/test/analyzer PASS is claimed.


## 2026-12-10 — CU-J.2 joined OCR text budget alignment (SOURCE/REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Backend previously counted OCR line characters without accounting for newline separators added by the final `text` projection. It now applies the 32 KiB budget to the exact joined text, matching Desktop's defensive response validation. Added a regression with 256 lines where raw line characters fit the limit but the joined projection exceeds it.

Commits: source `29cd292ef1bd1eb1c2c445174be5b996d2398e00`; test `f03d6b54b49c2bd0731c22f3d9cad31dd0b4ff78`. Focused Backend pytest/Ruff/compileall remain pending; no PASS is claimed.


## 2026-12-10 — CU-J.2 Backend local validation follow-up (FAILURES TRIAGED; CORRECTIONS COMMITTED; RERUN PENDING)

Developer-local focused Backend run reported **89 passed, 1 failed, 25 subtests passed**. The failing duplicate local-OCR route regression issued its second request after the test's patch context had exited, so the real stores were consulted and the response was `not_found`; the test now keeps both requests inside the same mocked context and verifies the one-shot claim is called twice while image retrieval/helper invocation remain once. Ruff reported one I001 import-order finding in `test_computer_use_visual_evidence_store.py`, now corrected. Targeted compileall completed without diagnostics. Repository-root `git diff --check 5048392710c351534b880bebd03020cd7804679f..HEAD` reported two trailing-whitespace lines in the VG-02.E roadmap; corrected. The AnyIO/PytestRemovedIn10Warning is non-failing. These corrections are committed on `main`; pytest, Ruff, compileall and diff-check must all be rerun against the corrected HEAD. No PASS is claimed.

Correction commits: `76b1d094656739dfabc9a9ef488618fa28d9b862` (test mock scope), `d7f7a79921f97324c4b2dc800d2e3cf7be367f0e` (Ruff import order), `5a6b67ec7ef182787a3f3c3407ac91386aa82a29` (roadmap whitespace).


## 2026-12-10 — CU-J.2 Backend test syntax correction (SOURCE FIX COMMITTED; LOCAL RERUN PENDING)

The developer's post-pull rerun stopped during pytest collection with an `IndentationError` at line 1010 in `test_computer_use_operation_api.py`; Ruff independently reported the same unexpected indentation. The prior mock-scope correction had placed the duplicate request one indentation level too deep. Corrected the test so both API requests execute inside the same patch context and response/claim/read/helper assertions execute after the context. No test body ran in this attempt, so it provides no behavioral validation. The prior compileall and diff-check commands were present in the shell sequence, but their outputs were not included in the report; no PASS is recorded for them. Rerun focused pytest, Ruff, compileall and root diff-check against the new main HEAD.

Correction commit: `7e23593f20af129043d7f33cd84b7c56c888be7c`.


## 2026-12-10 — CU-J.2 focused Backend validation PASS (LOCAL; macOS runtime acceptance OPEN)

Developer-local validation after fast-forward pull to `b23608f1e6d26adb9ebedf3380be9f7703a12c90`:
- Focused pytest selection: **90 passed, 25 subtests passed** in 1.88s.
- Ruff: **PASS** — `All checks passed!`.
- Targeted `python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py`: completed without diagnostics.
- Repository-root `git diff --check 5048392710c351534b880bebd03020cd7804679f..HEAD`: completed without diagnostics.
- Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.

Exact local commands (pytest/Ruff/compileall from `backend/`):
```bash
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py tests/test_computer_use_visual_evidence_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
```
Then from repository root:
```bash
git diff --check 5048392710c351534b880bebd03020cd7804679f..HEAD
```

**Disposition:** the focused CU-J.2 Backend source/regression validation slice is PASS on the pulled revision. CU-J.2 remains **partial** pending non-sensitive macOS Apple Vision runtime smoke and end-to-end Desktop/Backend integration acceptance. This evidence does not claim those runtime gates.


## 2026-12-10 — VG-02 Desktop preflight dialog local validation checkpoint

Developer-local macOS validation was reported after fast-forward pull to `29c85d3e079ee961693044de6e747ac1ec8f2ab5`:
- `flutter test test/widgets/video_generation_preflight_dialog_test.dart`: **PASS**, all tests passed (5 tests reported by the runner).
- `flutter test test/native_inference_service_test.dart`: **PASS**, **141 tests passed**.
- `flutter analyze`: completed with **179 info-level findings** and no warning/error-severity findings. Eight `deprecated_member_use` infos are in `lib/widgets/video_generation_preflight_dialog.dart` for DropdownButtonFormField `value`; the remaining findings are pre-existing style/deprecation infos across Desktop source/tests.
- Dependency resolution succeeded; 24 package updates remain outside current dependency constraints and were not applied.

The reported test/analyzer evidence is tied to the pulled revision above, not later `main` commits. `test/widgets/conversation_timeline_test.dart`, formatter verification, full Flutter suite and post-latest-main reruns remain pending. This checkpoint closes only the two reported focused test selections; it does not claim a clean analyzer or full Desktop validation.
## 2026-12-10 — VG-02.8 developer-local Backend validation findings and source corrections (RERUN PENDING)

Developer-reported macOS arm64 run after installing the pinned dependencies:
- `python -m pip install -r requirements.txt`: **PASS**; installed `imageio-ffmpeg==0.8.1` and `packaging==25.0`.
- Focused unittest selection: **63 passed, 1 failure, 1 error** across 65 tests. The H.264 MP4 smoke case failed at FFmpeg codec-profile verification (`VIDEO_OUTPUT_CODEC_VALIDATION_FAILED`). The Wan progress regression expected step 10/20 to report 48%, while Python's ties-to-even `round()` produced 47%.
- Ruff: **4 findings** — two import-order findings, one blocking file read inside an async function, and one nested-context simplification.
- The subsequent targeted `compileall` command emitted no diagnostics; because the shell sequence did not use `set -e` and no exit status was captured, it is not recorded as a confirmed PASS.
- The `Wan video generation exceeded its 1s deadline` warning is emitted by the intentional deadline regression and is not the reported failing test.

Source corrections committed directly to `main`:
- Relax H.264 High-profile parsing to accept FFmpeg's `High 4:2:0` annotation while still requiring 8-bit `yuv420p` and rejecting 10-bit output; added a regression fixture for that annotation.
- Move the bounded FFmpeg binary digest read to `asyncio.to_thread`, keeping blocking file I/O off the event loop.
- Replace ties-to-even progress rounding with deterministic integer half-up rounding, preserving 9% for step 1/20 and producing 48% for step 10/20.
- Correct the two import-order findings and the nested test context.

The developer must rerun the focused Backend tests, Ruff, compileall and repository-root diff-check against the latest `main`. The H.264 runtime smoke test remains unaccepted until the real managed FFmpeg encoder path passes locally. No PASS is claimed for the corrected revision.

## 2026-12-10 — VG-02 Desktop conversation video progress semantics regression (LOCAL TEST FAILURE; FIX PENDING)

Developer-local macOS run after pulling `b45cb0806` failed the `shows the video wave and live percentage in the conversation` widget test: the semantics-label finder could not locate `Video generation progress 48 percent.` The production widget already supplies this label through a `Semantics` wrapper. The widget test now enables semantics with `tester.ensureSemantics()` before pumping and disposes the handle at teardown. Test correction committed as `e9bce27eeda97ef07cbd8c2a9f41cc8c97764b48`; focused rerun remains pending. `dart format --output=none --set-exit-if-changed` reported six files as changed, so the format check is not clean. No PASS is claimed. The same pull unexpectedly reduced `docs/history/CHANGELOG.md` from 713,100 characters to 1,125; the full parent content is restored in the companion documentation correction.

## 2026-12-10 — VG-02 Desktop conversation video progress semantics (SECOND LOCAL FAILURE; SOURCE CORRECTION COMMITTED; RERUN PENDING)

Developer-reported macOS rerun after pulling `839d3c89d56eb5043a33db7d3d5a394f5848b94d` still failed the focused `shows the video wave and live percentage in the conversation` widget test at the exact semantics-label assertion. Enabling the test semantics owner with `tester.ensureSemantics()` did not make the expected label discoverable, so the previous test-only diagnosis was insufficient. The production frame's `Semantics` wrapper did not establish a dedicated semantics node; it now declares `container: true` and `excludeSemantics: true` so the progress description is exposed as one explicit node without duplicate child text. Source commit: `86da189bd55db4d7c1be025cf0b83064dd2b5cf2`. The focused Flutter test has not yet been rerun against this source commit. No PASS is claimed. The earlier formatter check still reported formatting differences in six files; no clean format result is claimed.

## 2026-12-11 — Managed Runtime compatibility UI removal (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Source inspection confirmed the previous Downloaded Models action already had the intended `_focusRuntimeEngine` → `focusRuntimeId` → `Scrollable.ensureVisible` path when an exact engine ID was resolved; the compatibility detour was the unresolved-model fallback and automatic model-scoped compatibility handoff.
- Removed the Managed Runtime compatibility and managed-runtime inference UI, the obsolete widget/test files, and model-scoped compatibility invocations from Desktop navigation/download/import flows.
- Restored exact-engine focus for resolved model metadata. Unresolved mappings now fail closed with an explanatory SnackBar instead of opening compatibility discovery or guessing an engine.
- Existing `bundled_inference_engines_section_test.dart` already contains focused assertions for the orange `#FFFF8A00` border, elevation/glow and scrolling to the exact engine card. These tests were inspected but were **not executed** in this environment.
- Command: not run — this GitHub-connected editing session has no local repository checkout or Flutter toolchain available. Required developer-local validation: `cd desktop && flutter test test/bundled_inference_engines_section_test.dart`; then `flutter analyze` (or focused analyzer on changed Desktop files) and `git diff --check`.
- Result: source edits committed; runtime/widget validation pending. **No PASS claimed.**
- Commits: `96ec68f4a1e46725952f7af2dc5b440eb349e090`, `cf9683bd83f4724d980731826ba19e1b586281a5`, `ecd8a120d4d6ed6f84e733073a69d462c951cba1`, `0996b20b14b42e226da941dc22ab0a82f565ef79`, `57edc211fcdedda3ae23fad4effc9aa3ea03e4a5`.


## 2026-12-11 — Downloaded-model engine resolution fallback (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause in Desktop: _runtimeIdForDownloadedModel returned immediately when the backend supplied required_engine_id: null, ignoring useful nested inspection and source metadata.
- Resolution is centralized in RuntimeEngineCatalog.runtimeIdForDownloadedModel; it reads top-level and nested format/task/architecture metadata and honors explicit runtime IDs first.
- GGUF remains fail-closed when the backend says unresolved and there is no explicit task or recognized family/architecture evidence. Unique format mappings can still resolve deterministically.
- Added test cases in desktop/test/services/runtime_engine_catalog_test.dart for nested inspection metadata, Wan GGUF, bare unresolved GGUF and Whisper's unique format mapping.
- Source commits: aac63fb0877753345c3e2808458ddd568d4ac7bd, 24d055b5ac440bcc2197ab9f104064555223e251, 1055ba43f3fb5e4b638c0ba19509ce18e6117071, 599fd4bf2fc519d1e717f8c12d64c9ecd2660717, f3513ef33851de6b29036b5bef63ef056f44d145.
- Local validation: not run. flutter and dart executables and a local repository checkout are unavailable in this session. Required developer-local commands: cd desktop && dart format --output=none --set-exit-if-changed lib/services/runtime_engine_catalog.dart lib/screens/native_inference_screen.dart test/services/runtime_engine_catalog_test.dart; flutter test test/services/runtime_engine_catalog_test.dart; flutter test test/bundled_inference_engines_section_test.dart; flutter analyze; repository-root git diff --check.
- Result: source and regression tests committed; validation pending. No PASS claimed.


Additional regression commit: cb371b5fca846f404ead0f0d5df294d9a28fcb71 adds a positive GGUF family-name resolution case for a Llama repository identity.


Additional fail-closed regression: 7dd679b4460efee13bf3700693177f5ea3468ce9 prevents unsupported diffusion GGUF families (including Flux/SDXL/Qwen-Image) from falling through to llama.cpp; f55f4fe517ad017c75d045e0826b66755a9174a9 covers that behavior in the catalog tests.


## 2026-12-11 — Evidence-based engine resolution with reason codes (BACKEND PASS; DESKTOP LOCAL VALIDATION PENDING)

- Scope: backend/agent/inference/engine_requirement.py, backend/tests/test_engine_requirement.py, desktop/lib/services/runtime_engine_catalog.dart, desktop/lib/screens/native_inference_screen.dart, desktop/test/services/runtime_engine_catalog_test.dart.
- Command: cd backend && python3 -m unittest tests.test_engine_requirement tests.test_model_runtime_compatibility tests.test_bundled_engine_manifest_contract
- Result: Ran 41 tests, OK. Also: python3 -m py_compile agent/inference/engine_requirement.py; git diff --check.
- Tests: new backend cases cover every reason code, inspection-envelope evidence, config.json architecture markers, Sentence-Transformers evidence and the engine_resolution payload for every annotated entry.
- Backend status: PASS (local).
- Desktop: new Dart tests were added but flutter and dart are unavailable here (network blocked), so they were not run. Required developer-local commands: cd desktop && dart format --output=none --set-exit-if-changed lib/services/runtime_engine_catalog.dart lib/screens/native_inference_screen.dart test/services/runtime_engine_catalog_test.dart; flutter test test/services/runtime_engine_catalog_test.dart; flutter analyze.
- Not run: backend tests that import FastAPI (api/native_inference.py inventory endpoints) because fastapi is not installed here.
- Desktop status: PENDING. No PASS claimed.
- Commit: 35d127abef786f958f4e5a54f29517a36180fed0.


## 2026-12-11 — Silent online engine-resolution fallback (BACKEND PASS; DESKTOP LOCAL VALIDATION PENDING)

- Command: cd backend && python3 -m pytest tests/test_native_inference_engine_online_api.py tests/test_online_engine_resolution.py tests/test_engine_requirement.py tests/test_hugging_face_review.py tests/test_model_runtime_compatibility.py tests/test_bundled_engine_manifest_contract.py tests/test_native_inference_api.py -q
- Result: 144 passed, 45 subtests passed, 1 failed. The failure (test_status_reports_runtime_unavailable_without_enabling_acquisition, UNSUPPORTED_PLATFORM vs RUNTIME_NOT_INSTALLED) fails identically on the unmodified tree on this Linux host and is unrelated.
- Tests added: online resolution (repository evidence, base model, local-wins, failure/no-cache, no network when unnecessary, caching), HF evidence sanitization/pinning, endpoint (server-owned inventory entry, 404/409/422, extra fields rejected).
- Backend status: PASS (local, with the one pre-existing unrelated failure noted). git diff --check: clean.
- Desktop: Dart tests added (canResolveOnline, resolveWithOnlineResult); flutter/dart unavailable here, not run. Required locally: cd desktop && dart format --output=none --set-exit-if-changed lib/services/runtime_engine_catalog.dart lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/services/runtime_engine_catalog_test.dart; flutter test test/services/runtime_engine_catalog_test.dart; flutter analyze.
- Not exercised: real network calls to huggingface.co (tests use mocked transport).
- Desktop status: PENDING. No PASS claimed. Commit: f260a081a9525d324871f42333d9f94fcacc0533.


## 2026-12-11 — UVG Batch A developer-local focused validation (TESTS/RUFF/COMPILE/SCHEMA PASS; FINAL DIFF-CHECK RERUN PENDING)

Developer-reported macOS validation against Batch A source:
- From `backend/`, `python -m unittest tests.test_video_model_package tests.test_video_generation_execution_contract tests.test_video_cross_model_acceptance`: **30 tests passed** (`Ran 30 tests ... OK`).
- `ruff check agent/inference/video_model_package.py tests/test_video_model_package.py`: **PASS** (`All checks passed!`).
- `python -m compileall -q agent/inference/video_model_package.py tests/test_video_model_package.py`: completed without diagnostics.
- From repository root, `python -m json.tool docs/protocols/schemas/video-model-package-manifest.v1.schema.json > /dev/null`: completed without diagnostics.
- Initial `git diff --check 52c60f00d5c4cc45961756474c0b9a3730687f7a..HEAD` reported trailing whitespace in five Batch A documentation files (ADR-145, universal runtime contract, roadmap, source reconciliation and UVG-01 plan). These whitespace-only defects are corrected in the follow-up commit. The diff-check must be rerun after pulling that commit; no clean diff-check PASS is claimed yet.
- Scope: focused source-contract tests only. No real model inference, production route migration or new model-family support is validated by this evidence.

## 2026-12-11 — VG-02.A / UVG Batch B Driver Architecture focused local validation PASS

- Validated developer-local macOS checkout at exact source HEAD: `2cf1121af137112ac90bffe63bab61897b9a936d` (the developer reported `git pull --ff-only origin main` as “Already up to date”).
- From `backend/`, command:
  `python -m unittest tests.test_video_generation_execution_contract tests.test_video_cross_model_acceptance tests.test_video_runtime_observability`
  Result: **Ran 24 tests, OK**.
- From `backend/`, targeted Ruff over `video_generation_execution_contract.py`, `runtime_inference_adapters.py`, `video_runtime_observability.py` and the three corresponding test modules: **All checks passed!**
- Targeted `python -m compileall -q` over the same six source/test files completed without diagnostics.
- From the repository checkout, `git diff --check 43956e4888e8cc1ac91fc9e28033635933755d43..HEAD` completed without diagnostics.
- The previous `emit_video_runtime_event(..., driver_id=...)` TypeError is covered by the focused observability and registry lifecycle suite and did not recur.
- Result: **PASS for the focused Batch B Backend contract/registry/observability validation gate**.
- Boundary: this evidence does not validate production Driver composition, production route migration, real model inference, new model-family support, or full UVG/ADR-145 architecture acceptance. Those remain later UVG gates.



## 2026-12-11 — CU-J trusted observation authorization regression: developer-local macOS validation PASS

- Developer-reported checkout pulled from `origin/main` to exact HEAD `b5150fa93dcaf25d8d8d4ab303130296419fb389` (the pull also included unrelated concurrent documentation updates).
- From `backend/`, focused unittest command `python -m unittest tests.test_computer_use_trusted_tool_consumer tests.test_computer_use_observation_target_authorization`: **Ran 12 tests, OK**.
- Targeted Ruff over `trusted_tool_consumer.py` and both regression test modules: **All checks passed!**
- Targeted `python -m compileall -q` over the same three files completed without diagnostics.
- Repository-root `git diff --check 9c18e581720fc8c403d756d46b88756bac1881be..HEAD` completed without diagnostics.
- Result: **PASS for the focused trusted-tool authorization regression and its local static checks**. This does not establish successful end-to-end Desktop Computer Use, OCR, or provider/model inference; those remain separate validation gates.


## 2026-12-12 — ADR-146 ComfyUI integration architecture baseline (DOCUMENTATION-ONLY)

- Re-inspected current `main` at `ed3024b6dab0a5139a2ffe7e470aafb3d10b3257`, the ComfyUI T2I adapter and focused tests, bundled adapter catalog, Runtime registry/probe runner, Runtime package installation contract, UMRMP/ADR-123 boundaries, ADR-144, UVG-01 and UVG-08.
- Confirmed the existing ComfyUI adapter is a fixed core-node T2I implementation; it does not call the ComfyUI server/API or execute workflows/Custom Nodes.
- Recorded ADR-146 and normative contract `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` for general image/video workflow integration and provenance-bound managed Custom Node packages.
- Updated architecture/context/roadmap references. This is an architecture/documentation checkpoint only: no production code, tests or Runtime installation were changed.
- No unittest, Ruff, compileall, diff-check, ComfyUI process, model inference, visual review or provenance acceptance was run. No PASS is claimed.
- Existing T2I, Wan and CogVideoX execution paths are unchanged. Implementation and developer-local validation remain pending.


## 2026-12-12 — ComfyUI upstream API and Custom Node startup audit (SOURCE REVIEW ONLY)

- Reviewed the official ComfyUI server routes documentation and current upstream `main.py`, `nodes.py` and startup-flags documentation.
- Confirmed the documented prompt/queue/history/object-info/system-stats/interrupt/WebSocket integration surfaces and the `--disable-all-custom-nodes` plus `--whitelist-custom-nodes` startup controls.
- Identified an important execution boundary: whitelisted Custom Nodes may execute `prestartup_script.py` during startup. Such packages are therefore blocked by default unless their exact scripts receive separate review and policy admission.
- Recorded the audit and upstream source references in `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md`.
- This is public-source review only. No repository code, tests, ComfyUI process, model inference or local validation was run. No PASS is claimed.


## 2026-12-12 — ADR-146 ComfyUI read-only API discovery source increment (VALIDATION PENDING)

- Added `backend/agent/inference/comfyui_api_client.py` with a fixed-route, read-only ComfyUI API client.
- Endpoint validation accepts only explicit numeric IPv4/IPv6 loopback HTTP addresses and explicit ports; rejects hostnames, remote addresses, credentials, URL paths/query/fragment and HTTPS.
- The owned HTTP transport disables environment proxy inheritance and redirects. Requests are restricted to GET metadata routes, with 16 MiB streamed response bounds, bounded timeout and concurrency.
- Added immutable node descriptor/inventory parsing from `/object_info`; this is discovery metadata only and does not authorize workflow execution.
- Added `backend/tests/test_comfyui_api_client.py` covering endpoint rejection, IPv4/IPv6 loopback, timeout bounds, node schema validation, fixed metadata routes, prompt-history path validation, redirects, HTTP failures, malformed JSON, Content-Length and streamed response limits, invalid envelopes and closed-client behavior.
- Source commits: `7be6ee8ed6fc37b7b954fc4e045567b2c09aeccb`, `8b586ace7adc5ac3ca885aac4a76a7908604f486`, `58eb9086edeef5105edad8b83892048efac4a381`, `e9b747a2aa3673456f84f019b13244754ddefc14`, `52c32af85cea4e4e9da090842849ded594699063`.
- No developer-local unittest, Ruff, compileall or diff-check evidence has been provided. No PASS is claimed.
- No ComfyUI process was started; no Runtime, model or Custom Node was installed; no prompt/workflow was submitted; no image/video inference or visual/provenance acceptance occurred.
- Existing ComfyUI T2I, Wan and CogVideoX execution paths are unchanged. ComfyUI image/video general workflow support remains unavailable pending process ownership, security boundary, workflow compiler, extension admission and Driver/API integration.


## 2026-12-12 — ADR-146 typed workflow compiler source increment (VALIDATION PENDING)

- Extended the read-only `/object_info` projection to retain required/optional input socket types in addition to input names and output types.
- Added `backend/agent/inference/comfyui_workflow_compiler.py`: typed workflow spec/node/output-link records; separate immutable node admission records; exact live/admitted schema comparison; explicit image/video task admission; required/unknown input checks; socket-type-compatible links; output-node checks; DAG cycle rejection; bounded node/input/edge/literal/graph size; deterministic canonical fingerprint bound to admitted package fingerprints.
- Added opaque managed references for path-bearing inputs. The compiler resolves only references present in a trusted MYAGENT mapping and accepts only safe relative ComfyUI filenames. The artifact resolver supplying this mapping must still verify actual file identity, regular-file/non-symlink status and namespace containment.
- Raw ComfyUI workflow JSON is not accepted. Discovery does not authorize execution. No prompt submission or model execution is implemented.
- Added `backend/tests/test_comfyui_workflow_compiler.py` for admitted compilation, stable fingerprints, unknown node rejection, schema mismatch, input validation, link type/index rejection, cycles, output nodes, task admission, literal/path/URL rejection and managed-reference resolution.
- Updated `backend/tests/test_comfyui_api_client.py` for input socket type projection and malformed socket schema rejection.
- Source commits for this increment: `860a821f44aa350ab04b9d13789065e739b9536d`, `d816de9bbb90364a21de764cc809b6f33d8bb560`, `d0d788c9d872c589262ecc31648d5603547fcca8`, `bf540cdbe75ca411ecaea25448672df326bda553`, `99af2ca00e8fc3052bbb6b44ee0767ff04599a8a`, `dcabb42634e796c1221655c15ba72217ef338861`, `f5f7a6c229a79d5e6ac223f2af97dd80bb545548`, `c693dfebd39b64912be9c7e4c7507f428232e4ea`, `b0dfe25d445aeaf063ab6531f9d069e2f1203f27`, `77855e80aa52c4d0743b5ad94ae718d05ae27962`, `9c4c6c3de9534240b05ea2c8e8d8fc0e3ab8f3f1`, `0cf2d09274fd0438bf40de5959bb220147b80c60`, `7b7f3e92536cb24e83a3b6fc5965d66240d018d8`, `61bbdafe7c3cecb952e6495a61781e9bec6112de`.
- No developer-local unittest, Ruff, compileall or diff-check evidence has been provided. No PASS is claimed.
- No ComfyUI process, Runtime, Custom Node or model was installed or started; no workflow was submitted; no image/video inference, visual review or provenance acceptance occurred.
- Existing ComfyUI T2I, Wan and CogVideoX execution paths are unchanged. ComfyUI general image/video execution remains unavailable pending trusted admission/reference services, workflow catalog, process/API lifecycle, output pipeline and Driver integration.


### Compiler path-boundary hardening follow-up (SOURCE COMMITTED; VALIDATION PENDING)

- Added the managed `output_prefix` reference kind so application-owned output nodes can receive only a resolver-issued output namespace prefix.
- Literal URI/path schemes are rejected after leading-whitespace normalization, including URL and file schemes.
- Added a regression for whitespace-prefixed URL and file URI literals.
- Source commits: `83ffb50bd6c4134d4f7bd588fb7fb952916b8d59`, `178cf8076cb5b909b1d36938e268fb029e3b7025`.
- This remains source-only. Local unittest/Ruff/compileall/diff-check evidence is pending; no PASS is claimed.


### Workflow scalar socket type validation follow-up (SOURCE COMMITTED; VALIDATION PENDING)

- The compiler now checks scalar literal values against the admitted socket type: STRING, INT, FLOAT, BOOLEAN and COMBO. Link-only socket types reject scalar literals; booleans are not accepted as integers.
- Path-bearing admission fields are constrained to STRING sockets and still require resolver-issued managed references.
- Added focused regression source for valid and invalid scalar/socket combinations.
- Source commits: `f57e8585f5e7cb943df77e57259a12b91bd52998`, `301539417bdee8ff39fa059f0bfd016a3e6af5cd`.
- This does not yet pin all upstream socket configuration metadata (e.g. min/max/step/default/COMBO options); final ComfyUI prompt validation is mandatory before future dispatch. Local validation remains pending.


## 2026-12-12 — ADR-146 ComfyUI managed artifact resolver source increment (VALIDATION PENDING)

- Added `backend/agent/inference/comfyui_artifact_resolver.py` with typed managed references/records and immutable resolved-reference output.
- The resolver uses fixed `models/<allowlisted-category>`, `input` and request-owned `output` namespaces. File-backed references require exact size/SHA-256; directory/file traversal uses no-follow descriptors; non-regular files, symlinks, path traversal, missing/mismatched artifacts and output namespace contamination fail closed.
- Output prefixes are restricted to a safe single filename component and an empty output directory. This requires a unique request-owned ComfyUI output namespace in the future process lifecycle.
- Updated `comfyui_workflow_compiler.py` to accept only the typed resolver result, require exact equality between used and resolved reference keys, and bind its artifact fingerprint into the canonical workflow fingerprint.
- Added `backend/tests/test_comfyui_artifact_resolver.py` and updated `backend/tests/test_comfyui_workflow_compiler.py` for filesystem and typed-boundary regressions.
- Implementation commits on `main`: `b1feb6462b065416fb38c2e1a138194cea786396` and `01f617e0d689697452f93fcd121b76818a063a29` (exact workflow-used/resolved reference-set binding).
- Developer-local focused unittests, Ruff, compileall and root diff-check are pending. No PASS is claimed.
- No trusted inventory source, ComfyUI process, Custom Node, Runtime, model, prompt submission or image/video inference was installed or started. Existing T2I, Wan and CogVideoX paths are unchanged.


### ADR-146 managed artifact hard-link guard (SOURCE COMMITTED; VALIDATION PENDING)

- File-backed ComfyUI managed artifacts now require `st_nlink == 1` and link count is rechecked after hashing.
- Added a hard-link regression to `backend/tests/test_comfyui_artifact_resolver.py`.
- Source commit: `1f201cc29c118b91109a3578c733839e8c9c3215`.
- Developer-local focused unittest, Ruff, compileall and root diff-check remain pending; no PASS is claimed.


ComfyUI hard-link regression fixture follow-up: added the required `os` import for the `os.link` test setup. Source/test commit: `5be32a9849d2ea3222d4202c2d97bdf8eaec70f1`. Local validation remains pending.


### 2026-12-12 — ComfyUI ADR-146 increment 8 UMRP Runtime/node-set identity binding (LOCAL VALIDATION PASS)

- Validated revision: `e561e6ead7c8399bfa78b86da35a98c293edc857` (includes implementation and focused tests from the preceding source commits).
- Developer-local command from `backend/`: `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **92 tests passed** (`OK`).
- Developer-local Ruff: `ruff check agent/inference/comfyui_umrp_binding.py tests/test_comfyui_umrp_binding.py` — **All checks passed**.
- Developer-local compileall: `python -m compileall -q agent/inference/comfyui_umrp_binding.py tests/test_comfyui_umrp_binding.py` — completed with no diagnostics.
- Developer-local repository-root diff check: `git diff --check 339a36654eb9ab7c7d88b80a6ba3ec014aff1149..HEAD` — completed with no diagnostics.
- The developer confirmed `git pull --ff-only origin main` and HEAD `e561e6ead7c8399bfa78b86da35a98c293edc857` before the final validation run.
- Validation covers the current focused ComfyUI test suite; it does not qualify package acquisition/installation, consent lifecycle integration, macOS process isolation, Custom Node execution, ComfyUI video workflow execution or Driver registration. `VIDEO_DRIVER_NOT_REGISTERED` remains in force.
