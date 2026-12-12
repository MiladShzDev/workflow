## 2026-12-12 — Batch F ComfyUI model-family-neutral execution composition (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/comfyui_workflow_execution.py` to compose the immutable workflow catalog, measured node-package closure, live node inventory, managed-artifact resolver, typed compiler and bounded execution API. Each invocation selects an exact application-owned template ID/version; caller workflow JSON is not accepted. The service re-verifies package closure, live socket schemas and managed artifact digests before compilation, then checks output node identity and image/video task kind after execution. This is the shared model-family-neutral execution pipeline for image and video templates.

Production family templates/package records, ComfyUI process supervision and OS isolation, UMRP-bound package acquisition/installation, Driver/Provider/API/Chat registration and model-backed qualification remain pending. Developer-local validation is pending; no PASS is claimed.

## 2026-12-12 — Batch F ComfyUI execution transport hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The compiled-workflow execution transport now requires an injected process-shared execution lease in addition to the process-ownership verifier. The lease serializes all MYAGENT clients that share one ComfyUI process, preventing the global ComfyUI interrupt endpoint from racing another MYAGENT workflow. Execution uses an end-to-end asyncio deadline, interrupts submitted work on cancellation/failure, rejects completed error histories immediately, and validates the exact declared output-node set. Focused regression coverage was updated. This remains a transport component, not a registered image/video Driver; local validation is pending.

## 2026-12-12 — Batch F ComfyUI bounded execution API transport (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ADR-144 Batch F now includes a bounded ComfyUI execution transport in `backend/agent/inference/comfyui_execution_api.py`. It accepts only compiler-produced workflow values, checks a caller-supplied MYAGENT process-ownership predicate before every request, restricts transport to numeric loopback, and limits requests to prompt submission, exact prompt history, interruption and output retrieval. It serializes executions per client, bounds graph/response/output sizes, binds retrieved outputs to declared output nodes, rejects path traversal and validates media signatures plus SHA-256. Focused tests are in `backend/tests/test_comfyui_execution_api.py`.

This is a source increment only. Process supervision, isolated Custom Node installation/execution, production workflow/package catalogs, image/video Driver and API/Chat composition, exact model-family/host qualification and model-backed acceptance remain unimplemented. Local validation is pending; no PASS is claimed.

## 2026-12-12 — ADR-146 ComfyUI Runtime/node-set identity binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a pure-domain `ComfyUIRuntimeNodeSetBinding` that binds one trust-verified signed ComfyUI Runtime candidate to an exact application-reviewed node-package dependency closure and the measured installed package identities. The deterministic binding fingerprint includes Runtime candidate/Manifest identity, node admission catalog revision and sorted exact package identities. Runtime Registry records and Custom Node package identities remain separate. Eleven focused regressions cover closure integrity, approval state, cycles/drift and fingerprint invalidation. Local validation is pending. This does not create consent, install packages, activate a Runtime, isolate or launch a process, or import/execute Custom Nodes. The UMRP consent/operation bridge and macOS helper/XPC security gate remain open; ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.

---

## 2026-12-12 — ADR-146 ComfyUI node/workflow catalog foundations (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Immutable application-owned node-package admission and versioned workflow-template catalog domain models are source-implemented. Package identity binds source revision, license/provenance, file inventory, exact dependency closure, declared capabilities and node schemas. Template instantiation requires the exact named parameter set and binds a deterministic template fingerprint into the canonical compiled graph. Exact package/dependency fingerprints and live node schemas are checked before compiler admissions are projected.

Latest catalog implementation source/test commits: `f4655650d321cb4b8c148b2693d5cd75b70255ca` / `a4a7e14eaeb8a17aa5113afc730716fb5e2d8a09`. The composed workflow catalog binds exact installed package IDs, versions and fingerprints, plus both catalog revisions and review-policy state, into the compiled graph fingerprint. Developer-reported local validation on the preceding HEAD `136f72400cdbdcb9ea038627cb034b10b37e57e4` passed 49/49 focused ComfyUI tests, scoped Ruff, targeted compileall and root diff-check. The catalog increment adds 19 focused tests (expected total 68) and requires its own local rerun. No production package/template entries are populated; no verified package inventory, installer, process isolation, Custom Node execution or Driver registration is enabled. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.

---

## 2026-12-12 — ADR-146 ComfyUI input-schema hardening (SOURCE COMMITTED; DEVELOPER-LOCAL VALIDATION PENDING)

The ComfyUI read-only API inventory now retains bounded canonical required/optional socket schemas, ordered COMBO options and numeric configuration metadata. The compiler requires exact live/admitted schema agreement, enforces numeric min/max/step and COMBO membership, and binds package identity/version, task/path declarations and socket schemas into the canonical workflow fingerprint. Added focused API/compiler regressions.

Implementation code/test commits: `a89a0a2143aea519f34ec98cd8fd1f9b492af421`, `13cc2f052f2e2ab79a7b6acc26034be0192a018f`, `1865eeded446adb1f815bebf3078ab08852399c7`, `8e331a287613823f476230820fd0e0f84b85baac`, `5cbcf06c9e489c04fc702b46165b063a4d3b8b60`, `ec0c1ea46708322ce2704c8add6bb6207bb7cb68`, `fc84f170b40691a426fdcc54b7f5a66b4988c85e`, `cb96200c9103e29d9f1bcba16dee941c81404629`, `224316f4a8d766ec37b3bd2477d02241e593d171`.

The preceding API/compiler/artifact-resolver revision `ca98a79704f3fc46f6535d409bbd10b9514386ea` was developer-locally validated: 46/46 focused ComfyUI tests passed, Ruff passed, targeted compileall and root diff-check completed without diagnostics. The new schema hardening, managed COMBO model-path support and their added regressions are not covered by that run; local rerun is required. The compiler also supports explicitly admitted path-bearing COMBO model-loader sockets. These still require resolver-issued managed references and exact membership of the resolved filename in the admitted option set.

This is still a compiler/discovery source increment only. No ComfyUI image/video Driver is registered; ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. Trusted node admission, workflow catalog, authenticated MYAGENT-owned process/API lifecycle, extension isolation, output inspection and exact model/Runtime acceptance remain open.

---

## 2026-12-12 — ADR-146 ComfyUI socket-schema hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The subsequent ADR-146 socket-schema hardening source increment is committed but not yet locally validated. It preserves bounded per-socket configuration/COMBO metadata, enforces numeric min/max/step and exact COMBO values, compares full admitted schemas and binds node-schema fingerprints into the canonical workflow fingerprint. No ComfyUI image/video Driver is registered; video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. The previous API/compiler/artifact-resolver source was developer-locally validated on `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46/46 focused tests, Ruff, compileall and root diff-check passed. The new socket-schema increment is not included in that run.

---

## 2026-12-12 — ADR-146 ComfyUI Batch F resolver correction (FOCUSED VALIDATION PASS)

The managed artifact resolver now distinguishes a missing/mismatched requested inventory record (`COMFYUI_MANAGED_REFERENCE_UNRESOLVED`) from an invalid reference set containing unrelated extra records (`COMFYUI_MANAGED_REFERENCE_SET_INVALID`). Symlink classification now performs no-follow metadata checks before descriptor-relative `O_NOFOLLOW` opens, preserving the stable symlink error code across platform errno differences without weakening descriptor-based file verification. Added a regression for extra inventory records and synchronized the ComfyUI contract. Source commits: `3100ab878b5fd07bc692b8b8f4183dd76afcbc5a`, `82e95efc0ecfbeca513e6056ad257164ca3f583f`, `2061454fcf8587e931dfdaa5f692522c7c7b5fb1`, `8c1c4b38cecc14fe8199261e9e3f567101773906`. Developer-reported focused local validation on `ca98a79704f3fc46f6535d409bbd10b9514386ea` passed 46/46 ComfyUI tests, scoped Ruff, targeted compileall and root diff-check. This evidence covers the resolver correction; it does not cover the later socket-schema increment.

---

## 2026-12-12 — ADR-144 Batch F / UVG-08 ComfyUI video blocked decision

Batch F delivered the explicit UVG-08 blocked-decision artifact: ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. The existing ComfyUI adapter is strictly T2I: only `safetensors + text_to_image` is executable, generic `generate()` fails closed, and it neither calls the ComfyUI server/API nor accepts workflow JSON/custom nodes. No video Driver was registered and no production code was changed. The existing ComfyUI upstream source pin `v0.46.4` / `4fcb66254e833ef1f22a81f8bcdd033b57579618` is not a video API/workflow qualification or an admitted Runtime. Exact video workflow/node allowlist, model manifest, signed Runtime closure/probes, local API boundary, output/provenance contract and adversarial acceptance are documented as re-entry prerequisites in `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`. This is a deliberate fail-closed outcome, not ComfyUI video support. No local tests or Runtime/model-backed validation were run for this documentation-only batch.

---

## 2026-12-12 — ADR-144 Batch E Provider inventory fallback correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Provider-list projection now degrades only for the model-inventory endpoint's expected HTTP 503 response. Non-503 HTTP failures and unexpected runtime/programming exceptions propagate. Three API regressions cover the 503 fallback and both propagation paths. Implementation and tests are committed on main as 403afc531003bfbb1e5a1613c68edb30ceebfe8b and 2acf680cf19f390eb644223bc0b0edc6b6f4cf78. Developer-local validation is pending; Batch E remains PARTIAL and production model/Runtime/CUDA/visual/provenance qualification remains open. See docs/history/VALIDATION_LOG.md.

---

## 2026-12-12 — ADR-144 Batch E CogVideoX Chat bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The restricted CogVideoX Chat bridge is now source-implemented on `main`: Provider-store v2 persists Driver identity with legacy v1 compatibility; Backend readiness re-resolves the exact package and signed Runtime and returns a generic preflight descriptor plus exact model/Runtime fingerprints; Flutter renders that descriptor in the shared preflight panel and dispatches through the dedicated CogVideoX endpoint; Backend rejects fingerprint drift and requires renewed confirmation. The existing Wan request/profile path remains unchanged. This is not a completed generic cross-Driver API/UI migration. The latest source slice has not yet received developer-local Backend/Flutter validation. Exact production model/package evidence, active signed Diffusers CUDA Runtime closure/probe, real CUDA inference and visual/provenance acceptance remain open. Batch E remains PARTIAL; no CogVideoX production support is advertised. See ADR-144, the universal video contract, UVG-01 roadmap, Desktop Chat selection docs and Validation Log.

---
## 2026-12-12 — ADR-144 Batch E CogVideoX API integration focused validation PASS

Developer-reported validation on API integration revision `c74547b5d345263af34e29c576f25bca64983a33`: the focused seven-module Backend unittest selection passed **86/86 tests** (2.606s; `OK`). Targeted compileall and `git diff --check` completed without diagnostics. A single scoped Ruff import-order finding was fixed in `67ece9542098eef5ca0e138dc4bfe0804356646d`; the developer reran scoped Ruff on that commit and reported **All checks passed!**

Batch E now includes a distinct CogVideoX Backend generation endpoint and Provider package-validation path. At this earlier API-only revision, the Chat frontend/UI was not yet wired; that status is superseded by the newer CogVideoX Chat bridge source entry above. This is focused source validation, not production qualification: exact trusted model/package evidence, active signed Diffusers CUDA Runtime closure/probe, real CUDA inference, decoded-frame visual review and provenance acceptance remain open. Batch E remains PARTIAL and no CogVideoX production support is advertised. See `docs/history/VALIDATION_LOG.md` and the UVG-01 roadmap.

---
## 2026-12-11 — ADR-144 Batch E CogVideoX package resolver source slice (LOCAL VALIDATION PENDING)

Added a strict resolver for pinned CogVideoX T2V Diffusers model packages and focused regression tests. It requires exact repository/revision agreement between package markers and trusted inventory, source-pinned CogVideoX/Diffusers metadata, a CogVideoXPipeline index, one Safetensors primary artifact, a complete package file set and matching SHA-256 digests. The resolver is not yet connected to the generation API. Its local validation is pending; no CUDA Runtime or production inference qualification is claimed. See the UVG-01 roadmap and validation log.

---

## 2026-12-11 — ADR-144 Batch E API/Chat asset delivery (FOCUSED SOURCE VALIDATION PASS; COGVIDEOX ROUTE PARTIAL)

Developer-reported local validation on tested source HEAD `95b392c6303f93d1298df6ac5f56c9197044d65e`: the focused Backend selection passed **74/74 tests** (2.627s; `OK`); scoped Ruff reported `All checks passed!`; targeted compileall and repository-root `git diff --check` completed without diagnostics.

The API's transient Chat asset retrieval now preserves the actual container extension in Content-Disposition (MP4 `.mp4`, AVI `.avi`) and fails closed for unsupported retained media types. This validates asset-delivery compatibility, not a CogVideoX generation route. CogVideoX request mapping, complete Chat response/progress integration, exact trusted model/package evidence, active signed Diffusers CUDA Runtime qualification and real CUDA/decoded-frame acceptance remain open. No CogVideoX production support is advertised. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — ADR-144 Batch E / UVG-07 CogVideoX Driver source slice (PARTIAL; FOCUSED SOURCE VALIDATION PASS)

The application-owned CogVideoX Diffusers Driver is registered in the sole Backend video execution composition and is limited to CogVideoX T2V, prompt-only `text_to_video`, Safetensors and Linux x86_64 generic CUDA. The baseline Driver/composition slice and follow-up non-Safetensors primary-artifact rejection guard have passed **43 focused unittests**, scoped Ruff, targeted compileall and root `git diff --check` on the tested `main` revision (`c06cc86395470553d494d634cda31ca0b7fd05df`).

The Wan-specific generation API is not yet migrated for CogVideoX. Request-owned Chat asset creation, progress and Chat response integration remain open. The repository still lacks accepted exact CogVideoX model revision/package-manifest evidence and an active signed Diffusers Runtime closure/probe for the declared host. Real CUDA inference and decoded-frame/visual/provenance acceptance are also open. No CogVideoX production support is advertised. See `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — ADR-144 Batch D / UVG-06 focused Backend validation PASS

Developer-local validation accepted the focused Wan Driver/API migration source slice on source revision `be6bffea8352a93cf55c7de9b16ccd47875a2bf3`: **115/115 focused unittests passed** (2.618s), scoped Ruff is clean after the final exact Ruff import-spacing correction, `python -m compileall -q .`, `git diff --check` and `git show --check` completed without diagnostics. The final Ruff-only commit is `66ddf0521f36e99121b8e9cc8ff1f986546c4ce0`. Batch D / UVG-06 focused Backend source validation is closed. This does not qualify a production Runtime/Driver, actual device/accelerator, real inference or UVG-09 full Provider/API/Chat generalization. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — ADR-144 Batch D / UVG-06 validation correction checkpoint (RERUN PENDING)

The first developer-local focused regression run for the Wan Driver/API migration reported **115 tests, 4 failures and 19 errors**. The failures exposed an undefined UMT5 filename matcher, a missing typed Runtime identity import, absent strict API request payload models and a missing Runtime constant compatibility alias. Source corrections were committed directly to main as aa96cf355aac4baa1ef38c901f949e4417cfd092, cf0faf1d47fd0673519633a3c109389cf130006e and ec3e9269633486a0a379fb93e5a2f6bee4256929. The same local suite must be rerun before Batch D validation can be accepted. No production Runtime/Driver or real inference is qualified. Evidence and commands: docs/history/VALIDATION_LOG.md.

---

## 2026-12-11 — UVG Batch C / ADR-144 Runtime, host and compute resolution (FOCUSED BACKEND VALIDATION PASS; PRODUCTION QUALIFICATION OPEN)

Batch C / UVG-05 now has developer-reported local macOS validation accepted at exact source HEAD `2965b8e903ebe1063150cc4f74b31d6ae1ebb8e0`: 117 focused Backend unittests passed; targeted Ruff reported `All checks passed!`; targeted compileall, `git diff --check` and `git show --check` completed without diagnostics. The resolver reuses the existing Managed Runtime registry, signed-catalog installed-closure resolver, exact-record-bound probe callbacks and sole application-owned `VideoGenerationExecutionRegistry`. It validates exact Runtime/manifest/closure/host identity and Driver-declared Runtime/compute requirements; non-CPU backends require exact probe evidence. Regression coverage confirms unexpected programming errors propagate, and the Metal fixture directory is isolated. Together with the accepted UVG-04 evidence, this accepts the focused Batch C Backend source-validation gate.

This does **not** qualify a production video Runtime or Driver, CUDA/Metal/ANE backend, actual device, model family, production route, or real model inference. The current UMRMP inventory has no accepted video Runtime identity; actual device selection remains `unverified`. Production Driver qualification, family route migration and full ADR-144 acceptance remain open. The local `git status --short` also reported generated/modified data and artifacts; these were left untouched and uncommitted. Exact evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-12-11 — UVG Batch C / ADR-144 exact video model resolution (FOCUSED BACKEND VALIDATION PASS; PRODUCTION INTEGRATION OPEN)

Batch C implements the UVG-04 exact artifact and model-component resolution boundary. Added `VideoModelPackageResolver` and immutable typed component/readiness results. Resolution binds a trusted Backend `VideoModelIdentity` to the exact package manifest identity, requires known capabilities and the selected mode, applies caller-declared mode-required artifact roles, verifies package-relative regular files under the trusted package root, and checks size/SHA-256. Missing optional components remain non-blocking unless the selected mode requires them; missing required components, unknown/unsupported capabilities, identity drift, path/symlink violations and digest/size mismatches block readiness with stable reason codes.

Canonical resolution returns package-root-bound `VideoModelArtifact` references. The existing execution registry revalidates those references immediately before Driver resolution/dispatch, rejecting package artifact drift before any Driver call. Legacy absolute-path artifacts without a package-root binding retain their existing contract until their production route is migrated. No Provider/API/Chat route, production Driver, Runtime lifecycle or model-family support is enabled by this batch.

Source commits: `2d1a42bf7ce329b1f52d3d796900c85fb2d310ee`, `1e4fdaccfef28a9c0f6d3f4cf879e8a159ee5a8d`, `a49e3cdf323f0433ba945337b81b1798ed138146`, `f4acfbd91403621e821f06708b9ae7157ca39f12`, `4faf654eef44eae5bb8c9e8fd46896e20efd09a8`, `3ca74a5f72423e4bf03f7949a12fd69adaff9c95`, `3b08b4d7c7f1aa0c1daa58263373b7e72913be57`, `6aabca39693da2f506cf0808967bfc3da2820a8f`, `5e78d474319f2513d8ddb838601bab0ee732cdef`. Developer-reported macOS validation at `897c0db4ab8469e2430220d6940b697f7ff6f35c` passed 61 focused unittests (1.034s, `OK`), targeted Ruff (`All checks passed!`), targeted compileall, `git diff --check` and `git show --check`. Exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`. This accepts only the focused Batch C / UVG-04 Backend source-validation gate; production Driver, Runtime/host qualification, Provider/API/Chat migration and real inference remain open.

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

## 2026-12-11 — UVG Batch B Driver architecture (FOCUSED BACKEND VALIDATION PASS; PRODUCTION INTEGRATION OPEN)

UVG-03 now has an immutable application-owned Driver descriptor and deterministic resolution in the existing `VideoGenerationExecutionRegistry`. The registry supports multiple distinct Drivers per exact Runtime ID, rejects duplicate Driver IDs and ambiguous matches, and validates exact Driver/model/Runtime/host/artifact provenance on results. `backend/main.py` owns one `VideoGenerationExecutionComposition`, exposes its sole registry and trusted pre-startup registration hook, and seals registration at FastAPI lifespan startup. Developer-local validation of the complete focused Backend composition/contract/cross-model/observability suite passed 28 tests, targeted Ruff, compileall and diff checks at `a9e41e3c1f094dc77df9419ddc54a504631a59c0`. No production Driver is registered, no Wan/CogVideoX/API/Provider/Chat route is migrated, and no additional model family is enabled. Exact evidence is in `docs/history/VALIDATION_LOG.md`. The Driver architecture is ADR-144; ADR-145 remains the existing resource-aware video scheduler decision.

---

## 2026-12-11 — UVG Batch A focused source-contract validation PASS (PRODUCTION INTEGRATION OPEN)

The repository inventory and canonical video package/capability foundation are present on `main`. Developer-reported local validation at `996db5976dea1b5a9b241fd9a7b4a20d67d836ae` passed 30 focused tests, Ruff, targeted compileall and repository-root diff-check. This accepts the Batch A source-contract slice only; production readiness/dispatch integration and real model inference remain open. The Wan-specific Provider/API route remains unchanged; CogVideoX/ComfyUI video are not enabled. The universal model-family Driver decision is ADR-144; ADR-145 remains the existing video resource-aware scheduling decision. Exact evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — Runtime resolver compile correction (LOCAL RERUN PENDING)

Developer-reported Flutter validation exposed an invalid `const RegExp` declaration in the downloaded-model runtime resolver. The declaration is now `final`, and unused locals in the model import flow were removed. The focused widget test had failed before execution; analyzer reported two compile errors plus repository-wide infos/warnings. Local rerun is pending; no PASS is claimed. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-10 — Desktop video progress semantics source correction (LOCAL RERUN PENDING)

The developer-local rerun after commit `839d3c89d56eb5043a33db7d3d5a394f5848b94d` still failed the conversation timeline video progress semantics-label assertion. The earlier test-only semantics-owner correction was insufficient. The production generation frame now exposes a dedicated semantics container and excludes decorative descendant semantics; source commit: `86da189bd55db4d7c1be025cf0b83064dd2b5cf2`. Focused local Flutter rerun is pending; no PASS is claimed. See `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-10 — VG-02.8 managed multi-format output focused Backend validation PASS (DESKTOP/RELEASE GATES OPEN)

Developer-reported validation on tested HEAD 0259b2332: 66 focused Backend tests passed, including real managed FFmpeg smoke for H.264, H.265 Main10 and MJPEG; targeted Ruff passed; compileall and repository-root diff-check completed without diagnostics. The H.264 limited-range normalization resolved the prior yuvj420p mismatch while preserving the strict High / yuv420p / 8-bit contract. Flutter widget/analyzer, packaged-app, model-backed visual-quality and FFmpeg legal/supply-chain gates remain open.

## 2026-12-10 — Inline video preflight responsive layout (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The inline Chat video preflight form now sizes its scrollable content from the available vertical constraints and reserves room for the header and fixed Cancel/Confirm actions. This removes the fixed 460 px form-height assumption when the panel is placed in a bounded desktop viewport. Added bounded-viewport widget regressions for both actions. No local Flutter validation has been run in this environment; acceptance remains pending. See `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-10 — VG-02.8 managed multi-format video output (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Chat video request now carries an explicit output container/codec contract. Default is MP4/H.264 8-bit; MP4 supports H.264 or H.265 Main10 10-bit; AVI supports MJPEG 8-bit only. The inline Flutter preflight panel enforces this pairing and locks AVI to MJPEG. Backend converts adapter-native output through a shared managed FFmpeg boundary before asset registration, verifies the actual container/timing/codec/pixel format, and rejects conversion failures without registering an asset. Desktop asset retrieval and Save/Open now accept the actual MP4 or AVI extension.

The managed runtime is pinned to imageio-ffmpeg 0.8.1 / FFmpeg 9.0 for macOS arm64, verifies the executable SHA-256 and version, ignores system PATH and environment overrides, and is collected into the PyInstaller Backend bundle. Conversion uses argument-vector process launch (no shell), a 300-second timeout, scheduler-derived thread budget, bounded output capture, process-group cancellation/reaping, private temporary storage and a 256 MiB output ceiling. H.265 is accepted only when libx265 is present and the final stream reports Main 10 / yuv420p10le.

Supply-chain/release gate: the package wheel has PyPI publishing provenance, but the pinned macOS arm64 executable's upstream source entry has no upstream checksum/signature published. The executable digest is pinned and checked at runtime, but this does not independently establish the upstream publisher's identity. The FFmpeg build's exact GPL/LGPL configuration and corresponding source offer also require review before distributing the bundled binary. Do not treat this batch as release/legal acceptance.

Local Backend tests, Flutter tests/analyzer, macOS arm64 real-encoder smoke tests and packaged-app verification remain pending. See ADR-124, the video output contracts, docs/history/VALIDATION_LOG.md and the VG-02.D roadmap amendment.

---

## 2026-12-10 — Desktop video preflight analyzer correction (LOCAL VALIDATION PENDING)

The latest developer-local Backend focused validation passed (118 tests + 25 subtests; Ruff, compileall and diff-check clean) and the focused native inference Flutter test passed (139 tests). The same Desktop run's flutter analyze reported compile-time errors in the inline video preflight integration and its widget-test helper. Both source causes are corrected on main in commits 39dd778c22a2c6c15c028d0762f945fe7a209caa and e40faf7e5ac3a2c856f2b07253f74aab43752f7f. Focused video preflight widget test and analyzer rerun are pending; no Desktop analyzer PASS is claimed. See docs/history/VALIDATION_LOG.md and docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md.



## 2026-12-10 — VG-02.7 video generation progress and Chat animation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Video generation now has a request/conversation-bound progress endpoint fed by explicit step counters from the managed Wan CLI. Chat shows the image-inspired dot matrix with a dedicated palette transitioning every three seconds and the same in-frame percentage pill. Backend/Flutter focused validation and macOS visual QA remain pending; see `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`, `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md` and `docs/history/VALIDATION_LOG.md`.
## 2026-12-10 — CU-J.2 Backend source validation accepted (RUNTIME ACCEPTANCE OPEN)

Developer-reported local validation after fast-forward pull to abbreviated revision `e0d65cacb`: focused pytest **118 passed, 25 subtests passed**; Ruff passed; targeted compileall and root diff-check completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning. Full tested local HEAD SHA was not supplied. This accepts the focused Backend source/regression slice only. macOS Apple Vision SDK/runtime smoke and Desktop/Backend end-to-end acceptance remain open; CU-J.2 remains **PARTIAL**. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — CU-J.2 Swift helper working-directory isolation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The fixed Apple Vision helper now runs with the private per-invocation temporary directory as its working directory instead of inheriting the Backend process's current working directory. The helper script path is converted to an absolute path at service construction so the invocation remains valid after changing cwd. The evidence image remains inside the same private directory with mode 0600 and is removed when the invocation exits.

Added a regression assertion that the managed process receives an absolute helper path and uses the evidence file's private temporary directory as cwd. This narrows ambient working-directory coupling without changing the ProcessManager API, OCR consent, evidence ownership, timeout/cancellation, output limits, untrusted-observation semantics or AX-only locator authority.

Source commit: `f026f8d6de2f10a619e7d2d0013f5079c998e625`; regression commit: `9fe40da8c1a3f97098a389166cec8a1d84b63636`. Local validation is pending. macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend acceptance remain open; CU-J.2 remains **PARTIAL**.

## 2026-12-10 — CU-J.2 ProcessManager output-truncation contract (LOCAL SOURCE VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

The ProcessResult output-truncation contract and LocalOCR fail-closed integration regression passed developer-reported local validation: **118 pytest tests + 25 subtests**; Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. One non-failing AnyIO/pytest `CallSpec2` deprecation warning was emitted. The supplied output did not include the tested local HEAD SHA. This accepts the focused Backend source/regression slice only; non-sensitive macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance remain open. CU-J.2 remains **PARTIAL**.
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

## 2026-12-10 — CU-J.2 Backend UTF-8 OCR byte-budget alignment (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Backend now counts UTF-8 encoded bytes, including joined-line separators, when enforcing the 32 KiB OCR text projection limit. Added multibyte rejection and exact-boundary acceptance regressions. This matches the Desktop adapter and preserves all consent, evidence ownership, redaction, untrusted-observation and AX locator boundaries.

Source commits: `72b66847842133a27fd26ce2b301b56cf44e98e7`, `45beb49d01963cde6585b1f457fa1f6aec8e1b7a`; regression: `c0ad15ed7ddc9f79acebd1b8ae21eb14d30f153c`. Backend local validation is pending. macOS Apple Vision runtime smoke and end-to-end Desktop/Backend acceptance remain open; CU-J.2 remains partial.

## 2026-12-10 — CU-J.2 Desktop local validation update

Developer-reported after pull to `2cf615c22eaf4fd1e2073552fc5f9cfd2b9d12b8`: focused native inference suite **138 passed**; full Flutter suite **870 passed**; analyzer completed with **176 info-level findings** and no reported warning/error. Dart formatting is not an acceptance gate. These results accept Desktop test gates only; macOS OCR runtime and end-to-end integration remain open.


## 2026-12-10 — CU-J.2 UTF-8 byte-budget enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Desktop OCR adapter now checks both the 32 KiB OCR text limit and the 100,000-byte combined prompt limit against UTF-8 encoded bytes. This closes the multibyte-text discrepancy caused by using Dart String.length (UTF-16 code units). Regression coverage rejects 8,193 four-byte Unicode scalars and accepts exactly 8,192 (32 KiB). OCR remains explicitly untrusted and can only corroborate labels; AX remains the sole source of actionable locators. No consent, approval, or Action authority changed.

Source commit: `557dc9de8fa61e352293808960283990dfb6edc2`; test commit: `76ca5b392ff09cdd45259b05b672e7b6dec58fbf`. Local validation pending. Dart formatting is intentionally excluded from the acceptance gate per developer preference. macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance remain open; CU-J.2 remains partial.

## 2026-12-10 — CU-J.2 Desktop OCR prompt-injection boundary hardening (FOCUSED TESTS PASS; RUNTIME ACCEPTANCE OPEN)

The Desktop target-resolution prompt no longer appends OCR text as raw free-form prose. `NativeInferenceService.buildComputerUseOperationActionPrompt` accepts bounded OCR text separately, caps it at 32 KiB, JSON-encodes it with explicit `untrusted_observation` / `local_apple_vision` provenance, and places it in a delimited data section. Prompt instructions prohibit treating OCR as instructions or authorization; OCR may only corroborate labels, while actionable locators must be selected exclusively from fresh AX evidence. If the complete prompt would exceed 100,000 bytes, the OCR supplement is omitted and the AX prompt remains intact.

Desktop local validation was developer-reported after fast-forward pull to `b8493d9b4d06e44b0b0baaa7b48d1ce00a184d77`:
- `flutter test test/native_inference_service_test.dart`: **137 tests passed**.
- `flutter test test/computer_use_operation_service_test.dart test/widgets/conversation_timeline_test.dart`: **50 tests passed**.
- `flutter test`: **869 tests passed**.
- `flutter analyze`: completed with **176 info-level issues** and no reported warning/error.
- `dart format --output=none --set-exit-if-changed ...`: reported all three target files as `Changed`; this is a formatting-check failure/pending item, not a formatting PASS. Because `--output=none` was used, this command did not modify those files.

The focused/full Flutter test gate is accepted for the pulled revision. Non-sensitive macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend integration acceptance remain open; CU-J.2 remains **partial**.

## 2026-12-10 — VG-02.E focused local validation PASS

Developer-reported local validation after fast-forward pull to `fe9acd255731cda9df4733cef9462e69245967c9`: targeted Ruff passed; all 23 focused unittests passed; targeted compileall completed without diagnostics; and repository-root `git diff --check b23608f1e6d26adb9ebedf3380be9f7703a12c90..HEAD` completed without diagnostics. The VG-02.E fixture/contract source-validation gate is accepted. Real Wan/CogVideoX inference, visual review, MP4 frame decoding and hardware/resource qualification remain open. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/VG-02E_CROSS_MODEL_ACCEPTANCE.md`.

## 2026-12-10 — VG-02.E artifact digest mismatch regression (LOCAL VALIDATION COMPLETE)

Added a negative fixture case proving that a Wan sidecar with the correct role but incorrect SHA-256 is rejected before driver execution. This complements revision/fingerprint drift and missing-sidecar cases. Test commit: `523176324e57fec8b8957c9a000fd8b583ca6e97`. The expanded 23-test suite subsequently passed local Ruff, unittest, compileall and repository-root diff-check on `fe9acd255731cda9df4733cef9462e69245967c9`; see the validation record immediately above.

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


## 2026-12-10 — VG-02.E exact model/artifact manifest regression expansion (LOCAL VALIDATION PENDING)

Strengthened `backend/tests/test_video_cross_model_acceptance.py` so fixture drivers require the full canonical model identity (model ID, revision, architecture, task, artifact format and fingerprint) and exact sorted artifact role/SHA-256 manifests. Wan fixtures now model primary GGUF, VAE and UMT5 text-encoder artifacts separately; CogVideoX has its own primary-model fixture. Negative regressions reject revision drift, fingerprint drift and missing Wan sidecars before driver execution.

Commit: `1894ab2ffa07764155a8561ab747f50c584c51c1`. The earlier 22-test local evidence predates this change; targeted Ruff, focused unittests (expected 23), compileall and root diff-check must be rerun. This does not execute real model weights or alter production Runtime/Chat paths. See `docs/roadmap/VG-02E_CROSS_MODEL_ACCEPTANCE.md`, `docs/protocols/VIDEO_CROSS_MODEL_ACCEPTANCE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-10 — CU-J.2 Backend test syntax correction (LOCAL RERUN PENDING)

The latest post-pull attempt stopped at pytest collection because the duplicate OCR API regression had an indentation error. The test is corrected on main; the attempt provides no test execution evidence. Re-run focused pytest, Ruff, compileall and root diff-check. CU-J.2 remains partial.

## 2026-12-10 — CU-J.2 Backend validation follow-up (RERUN PENDING)

The latest developer-local Backend run reported 89 passed / 1 failed / 25 subtests passed; the failure was traced to a duplicate OCR request outside its test mock context. The test scope and Ruff import ordering are corrected on main, as are two roadmap trailing-whitespace findings. Compileall completed without diagnostics. Post-correction pytest/Ruff/compileall/diff-check are pending; CU-J.2 remains partial.

## 2026-12-10 — VG-02.E Cross-Model Acceptance (FOCUSED LOCAL CHECKS PASS; ROOT DIFF-CHECK PENDING)

Added `backend/tests/test_video_cross_model_acceptance.py` and the VG-02.E acceptance contract/roadmap. Fixture drivers exercise distinct Wan 2.2 TI2V and CogVideoX T2V model identities, artifact formats, Runtime IDs and host tuples through the VG-02.A execution registry and VG-02.C benchmark ledger. The matrix checks exact allowlist/host matching, one-shot execution, result provenance and rejects cross-host metric comparison. Fixtures do not run real model weights or prove Runtime/device readiness.

Current production boundaries remain unchanged: Wan's Chat path is stable-diffusion.cpp on macOS arm64 CPU; CogVideoX's adapter is Diffusers on Linux x86_64 CUDA and is not Chat-asset integrated; ComfyUI remains T2I-only. Real model inference, complete-clip human review, MP4 visual decoding and hardware/resource evidence remain OPEN. Developer-local targeted Ruff passed, all 22 focused unittests passed, and targeted compileall completed without diagnostics. Repository-root diff-check remains pending. See `docs/roadmap/VG-02E_CROSS_MODEL_ACCEPTANCE.md` and `docs/protocols/VIDEO_CROSS_MODEL_ACCEPTANCE_CONTRACT.md`.

## 2026-12-10 — VG-02.D focused local validation ACCEPTED

Developer-local validation after fast-forward pull to revision `51d6c2335`: targeted Ruff passed; all 62 focused unittests passed; targeted compileall and repository-root diff-check completed without diagnostics. The Wan one-second deadline message was non-failing. This accepts the focused source/regression slice only; MP4 frame decode, visual quality and real model/hardware acceptance remain separate. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — CU-J.2 Desktop test pass (ANALYZER AND FORMAT FOLLOW-UP PENDING)

Developer-local focused Operation service tests and full Flutter suite passed; full suite reported 865 tests passing. `flutter analyze` reported 182 issues (180 info, 2 warnings). Removed the incorrect `@visibleForTesting` annotation from the production-used response image embedding method and a redundant test import. The reported `dart format --output=none --set-exit-if-changed` detected a formatting difference but did not write changes; format remains pending. Source commits: 13d83614a957240e3aad32c005fc91460b7f8fb6, 66607a953552d4f81313f27e342956d54af05537. Rerun Desktop format, tests and analyzer after pulling. CU-J.2 remains partial pending these reruns plus macOS OCR runtime/integration acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — VG-02.D Multi-Format Output Inspection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/video_output_inspector.py` as the shared format-dispatch boundary for AVI/MJPEG and MP4/ISO-BMFF. The existing Wan AVI adapter now uses the common inspector while retaining decoded-frame diagnostics. The Diffusers/CogVideoX adapter inspects actual MP4 container/sample timing metadata and validates output dimensions, frame count and FPS against the request instead of echoing request metadata. The transient asset manager accepts only explicit AVI/MP4 media types and signatures while preserving ownership and quotas. API inspection types can represent metadata-only decode status and unavailable pixel metrics. MP4 is not frame-decoded: decoded-frame and visual statistics remain explicitly unavailable. WebM, fragmented MP4, MOV-only brands and audio inspection are not supported.

Roadmap: `docs/roadmap/VG-02D_MULTI_FORMAT_OUTPUT_INSPECTION.md`. Contract: `docs/protocols/VIDEO_OUTPUT_INSPECTION_CONTRACT.md`. Validation Log: `docs/history/VALIDATION_LOG.md`. Developer-local validation initially exposed MP4 binary-fixture and Ruff import-order issues; these were corrected in commits `fcd5678b7f5944ae5159e99ab3d9086c0ee5db73`, `95752adc18015e86ad7ad251c0ad55aebe81b8f0`, `107f220893e93f4c9f0b93d9fa94bbf78f7fd70d` and earlier fixture corrections `b2b4237bc8a5e963731fd89aaca8a1a51f1109b5`, `d1a59fd69ca189a9b9a763e6d860e40141521f91`, `f2a20b43fab7b570b352436dd3d07b2ef851652d`, `7a885a2193751aec0d75b8932d83327fe0b299b7`, `9008ab314eaf764a7f5871030cb591e50700ac42`. Final developer-local rerun after fast-forward pull to revision `51d6c2335` passed Ruff, all 62 focused unittests, targeted compileall and repository-root `git diff --check e521bd0d27c5df237ccba6da251d708c46b7dda7..HEAD`. The Wan one-second deadline message was non-failing; unittest ended with `OK`. Focused source/regression validation is ACCEPTED. MP4 remains metadata/timing-only; frame decode, visual quality, real model-backed generation and hardware qualification are separate gates.

## 2026-12-10 — CU-J.2 Desktop validation correction (LOCAL RERUN PENDING)

The first developer-local Desktop validation run reported 2 Flutter test failures; one identified failure was the missing default `MYAGENT_MACOS_SIGNING_IDENTITY = -` in Runner's target-level AppInfo config. Restored that default and included the optional ignored `LocalSigning.xcconfig` at target scope so local Team/identity settings can override it. Source commit: `4dbd65124430f823bdc207e444cc380cf710c9ae`. The same run reported 182 analyzer issues; no format/test/analyzer PASS is claimed. Desktop rerun and macOS OCR runtime smoke acceptance remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — CU-J.2 follow-up test repair (LOCAL RERUN PENDING)

A developer-local rerun caught an undefined test variable caused by an over-broad lint cleanup. Restored the durable-admission receipt binding, removed the unused binding from the separate scope-mismatch test, and formatted the import block. Commit: `4d303f2e9858008a22c64440d74d6da7e9a3b31c`. Re-run Backend focused pytest, Ruff and compileall; no PASS is claimed yet. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — CU-J.2 Backend validation correction (LOCAL RERUN PENDING)

Developer-local focused validation reported 1 failing regression, 73 passed and 21 subtests passed; Ruff reported 8 findings. The failure was a stale test expectation conflicting with the canonical exactly-one-application Operation invariant. The test and approval-store lint findings are corrected on main. Correction commits: `62d7d270f10638332d6d458c8f71ca0c1a128bad`, `da9efe2713b106c45f3b2c54f32bc74c61cd11b1`, `f0951697093b4872580853a0bb925a097db46d01`. Developer-local post-fix pytest/Ruff/compileall are pending; no PASS is claimed. Desktop and macOS OCR runtime gates also remain open. See `docs/history/VALIDATION_LOG.md`.

## VG-02.C — Universal Benchmark Framework (ACCEPTED — FOCUSED LOCAL VALIDATION COMPLETE)

Implementation: `backend/agent/inference/video_benchmark_framework.py` (source commit `67170ac440f1daeb013fd715a3fcaa2ac1e7b38b`); focused regression suite `backend/tests/test_video_benchmark_framework.py` (latest test commit `0768a81c3b763924ea5eda24cc81fadb28cc43bc`). Contract: `docs/protocols/VIDEO_BENCHMARK_FRAMEWORK_CONTRACT.md`; roadmap: `docs/roadmap/VG-02C_UNIVERSAL_BENCHMARK_FRAMEWORK.md`.

The framework runs fixed repetitions sequentially through a caller-supplied trusted executor, records immutable prompt-hash/scenario/host/subject identity, validates exact Runtime/model result provenance, stores stable failure/cancellation codes, and keeps a bounded in-memory ledger. Typed metrics distinguish unavailable from zero; summaries expose min/median/max; comparisons require identical host, app commit and scenario. It does not persist data, choose models, enable accelerators, migrate Wan Chat or claim real model/hardware quality.

**Validation:** developer-local Ruff, 12 focused unittests, compileall and root diff-check passed. Focused source/regression validation is accepted; real model/hardware evidence remains separate.

### VG-02.B Ruff correction (POST-FIX VALIDATION PENDING)

Applied the developer-reported UP017 correction using `datetime.UTC`. Kept best-effort observer isolation and documented the narrow BLE001 suppression at the sink boundary, where arbitrary observer exceptions must not alter inference. Commit: `66fe653cf767f0fda51b19f9e334f55258e8542b`. Local focused validation must be rerun; no post-fix PASS is claimed.

### VG-02.B follow-up instrumentation/test refinement

Execution-registry driver-resolution failures now emit the same stable failure event before dispatch; the focused execution-contract test asserts the dispatch/completion event sequence. Test imports were normalized. Follow-up commits: `0184f1e8ac3c04f5aa86064b4b69ce2982cacd54`, `5a092d44940c56bb19156d89d44d2796e2727d1f`, `7abb367d47085e5bc0db1d210af6a0c432e56a9f`. Developer-local Ruff, focused unittests, compileall and root diff-check remain pending.

## 2026-12-10 — VG-02.B Unified Runtime Observability (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a privacy-preserving, bounded event envelope and in-memory recorder for model-agnostic video Runtime execution. The VG-02.A execution registry emits correlated dispatch/completion/failure/cancellation events through an optional best-effort observer. Attributes are allowlisted; prompts, paths, command arguments, raw CLI output, secrets and media bytes are excluded. This does not migrate the current Wan Chat route or replace VG-02.6 frame/output diagnostics. Source commits: 834a2639a1aa3ba54284957405bc2584eb256390, bb0f0cb6cb4d62a43361cd92d208cdbaad510172, b23a1e4873ab6221f8eba0d02c15db8ed847405b, 7b23f6b64eb3ba9f5845130b8a408f0b9b82bba3, 56c6b71bb985b840bbb52bf71edfed51b7bef6ac. Local Backend Ruff, focused unittest, compileall and root diff-check are pending. See the VG-02.B roadmap and observability protocol.

## 2026-12-10 — CU-J.2 local OCR consent/route integration source committed (LOCAL VALIDATION PENDING)

CU-J.2 now connects the fixed Apple Vision OCR adapter to the existing per-Operation consent and visual-evidence lifecycle. Desktop offers a separate default-off local OCR consent only for the original local Ollama Provider; Backend persists exact Operation/Request/Conversation/proposal-digest/Provider/Model/destination binding and exposes an authenticated per-Operation route that verifies capture consent, OCR consent, active Request/Operation, enabled local Provider, exact evidence ownership and Operation deadline. ProcessManager enforces cancellation/deadline. OCR text is bounded, redacted, untrusted, ephemeral to the current Desktop run, and supplied only to the same local Ollama model; OCR consent never sends screenshot bytes or text to remote/API Providers. Existing local image inference remains separately consented. Backend and Desktop regression source is committed through `074df5aac671bd577da82bfd212406179cf8250b`. Local Backend pytest/Ruff/compileall, Desktop format/test/analyze, Swift type-check and macOS non-sensitive OCR smoke validation are pending. CU-J.2 remains partial; no acceptance PASS is claimed.

## 2026-12-10 — CU-J.2 validation-driven OCR corrections (POST-FIX VALIDATION PENDING)

Developer-reported validation exposed an over-broad sensitive-label match: the value `secret-value` re-armed redaction and hid the following ordinary line. The label matcher now requires an end-of-line or colon terminator; test context managers and adapter imports were also corrected for reported Ruff findings. Commits: `576165d326fc5c5cfcd9e79c92074aa771dcf221`, `66d3fc51ee9ee6886a83cd8662c1e4bebda7c38f`, `6f947481c149bf292bb88ae62e297d7626a4d76f`, `482c5464d76e63daedb467174bda1ac27c931a91`, `74a8b9101553fe122a373450ee87b51e46752659`. Focused pytest/Ruff/compileall must be rerun; no post-fix PASS is claimed. CU-J.2 remains partial pending Desktop/API consent integration and macOS Swift/OCR runtime validation. See the CU-J roadmap and Validation Log.

## 2026-12-10 — VG-02.6 output inspection and observability (ACCEPTED — LOCAL VALIDATION COMPLETE)

The VG-02.6 focused Backend source/regression slice has passed developer-local validation on revision `482c5464d76e63daedb467174bda1ac27c931a91`: 52 focused unittests passed, Ruff passed on all eight implementation/test files, targeted compileall completed without diagnostics, and repository-root `git diff --check d7270c0d8f35b83ad4dba316b82d00772f4b6215..HEAD` completed without diagnostics. The timeout regression emitted its expected one-second Wan deadline message; the suite still completed with `OK`. The worker cancellation cleanup Ruff correction is included in the validated revision. This closes the focused local code-validation gate only. Real Wan model-backed generation, human visual review, M-series latency/memory/thermal benchmarks and verified actual backend/device selection remain unvalidated/open. See `docs/history/VALIDATION_LOG.md` and `docs/video-generation/VG-02.6_OUTPUT_QUALITY_AND_BENCHMARK.md`.
## 2026-12-10 — CU-J.2 bounded local OCR source slice (INTEGRATION / LOCAL VALIDATION PENDING)

Added a consent-gated, read-only Apple Vision OCR adapter for Operation-owned PNG evidence. The adapter reuses VisualEvidenceStore bounds and ProcessManager, returns typed normalized text marked untrusted, and redacts sensitive labels/adjacent values and common credential-like strings. The new `local_ocr` consent is intentionally distinct from capture and local-model consent. The Desktop/API consent route is not yet wired, so the adapter is not exposed or automatically invoked. Existing API Vision and local Ollama adapters remain unchanged. Source/test commits: `c2ba4a0028635f7f25b35b6e43fe6b60f487b78c`, `59a6aef6499c01c644470783cfa3b1d0556f3427`, `34476d0098feac90b0b2fb67fe19a9d91789a98e`; helper/test hardening and documentation commits are recorded in the CU-J roadmap. Local pytest, Ruff, compileall, Swift/macOS SDK validation and OCR smoke test are pending. See `docs/computer-use/CU-J2_LOCAL_OCR_IMPLEMENTATION.md`.

## 2026-12-10 — VG-02.5 validation correction (LOCAL RERUN PENDING)

Corrected the reported Ruff SIM117 finding in the scheduler regression by combining the monitor patches and `assertRaises` in one context-manager statement. Removed the reported trailing whitespace from the corresponding Validation Log metadata line. Source/test commit: `841ca41a3f1c8cf29eacb9cead87fa9d7517fec3`; Validation Log commit: `dda59acf5355fe5cd1497abdbf15a2b765900d97`; Changelog commit: `86b61cef4a7e8d1e515cfaa06e5cc1e4ef4687fd`. Developer-local post-correction Ruff, focused unittest, compileall and repository-root diff-check are pending. The pre-correction 25-test result is not treated as post-fix evidence.

## 2026-12-09 — VG-02.5 resource-monitor race correction

The video scheduler now prioritizes completed in-flight memory/thermal monitor failures over a simultaneously completed generation result, and treats unexpected normal monitor exit as a lifecycle failure. A regression covers the completion race. Source/test commits: 86525f08706fe5173a6426f399f0dbe783d67251, a0ce859b7c2a5ccfe4b69eb959c94b19cb7e6125. Developer-local focused Ruff, scheduler unittest, compileall and root diff-check remain pending. The runtime remains a single-process serial CLI; independent stage processes and durable stage artifacts remain unavailable.

## 2026-12-09 — VG-02.5 cancellation regression validation complete

Developer-reported macOS validation: focused adapter Ruff PASS, 12 adapter unittests PASS, targeted compileall PASS and repository-root diff-check PASS against base `9a127fb60f16e0c8d114c7f351d3589a26e69603`. The diff-check emitted no diagnostics; exact local HEAD was not supplied. This is focused adapter lifecycle validation, not independent-stage, model-inference or accelerator/hardware acceptance. See `docs/history/VALIDATION_LOG.md` and the VG-02.5 roadmap.

## 2026-12-09 — CU-J.1 Ruff correction source update

The Ruff findings from the developer's focused CU-J.1 run have been corrected on main. Source commits: VisualEvidenceStore `61bbbf954a6bb7b99ec2d545d07f2b41bcf574bf`; approvals API `53efa3862c45805fc9180bea6c48083a2cc277b7`; focused tests `9705d60101f3b5b87f24d847766a14e13bc85cc5`. The focused pytest result of 46 passed predates these edits. Post-correction local pytest, Ruff, compileall and repository-root diff-check are pending; no new PASS is claimed. Fail-closed Computer Use consent, ownership and execution boundaries remain unchanged. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-12-09 — VG-02.5 cancellation regression validation

The adapter cancellation/process-cleanup regression has developer-reported local PASS for Ruff, 12 focused unittests, and targeted compileall. The initial root diff-check was inconclusive due to a mistyped base SHA and must be rerun. No claim is made for independent stage execution or durable stage artifacts.

## 2026-12-09 — VG-02.5 cancellation lifecycle regression

The video adapter regression suite now checks that cancelling an active CLI generation exits the owned process and removes its private temporary workspace. This tests the existing process-group lifecycle contract; it does not implement independent stages. Local validation is pending. See ADR-124, the video runtime protocol, VG-02.5 roadmap and Validation Log.

## 2026-12-09 — VG-02.5 execution-topology API contract validation

The execution-topology capability contract has developer-reported focused macOS validation: API Ruff PASS, 25 API unittests PASS, targeted compileall PASS and repository-root diff-check PASS. This is contract/API validation only; the current runtime remains single-process serial CLI and independent stage execution is not implemented. See ADR-124, the Video Generation Runtime and Chat Contract, VG-02.5 roadmap and Validation Log.

## 2026-12-09 — VG-02.5 execution topology disclosure

Video-generation capability responses now distinguish per-module CLI placement from independent stage orchestration. The admitted stable-diffusion.cpp path is a single serial CLI process; independent stage processes and durable stage-artifact handoff are not enabled. Local validation of the API contract change is pending. See ADR-124, the Video Generation Runtime and Chat Contract, the VG-02.5 roadmap and Validation Log.


## 2026-12-09 — CU-J.0 source reconciliation complete (LOCAL VALIDATION PENDING)

CU-J.0 now freezes the actual Computer Use source inventory and compatibility rules. It distinguishes the ADR-080 Provider Tool surface (AX observation; one-action launch/focus proposal) from the existing per-Operation Chat/Approval API (one-shot ScreenCaptureKit/TCC capture, VisualEvidenceStore, separate Vision consent/processing and Action lifecycle). Existing owners are reused; no parallel capture, evidence, Tool or input runtime is allowed.

ADR-073 remains text-only by default, with only ADR-080's narrowly consented visual path as an exception. The source now enforces exactly one application target per Operation and has a regression test. CU-J.0 source/regression are committed; local pytest/Ruff/compile validation is pending. Detailed inventory: docs/computer-use/CU-J_SOURCE_RECONCILIATION.md. CU-J.1–CU-J.8 remain planned.
---
## 2026-12-09 — CU-J Computer Use Visual Grounding and Input Orchestration (ARCHITECTURE REGISTERED)

ADR-139 and the CU-J amendment to the canonical Computer Use Session Contract register the next additive Computer Use capability expansion. Repository comparison confirmed reusable AX observation, ScreenCaptureKit one-shot capture, VisualEvidenceStore, evidence projection, target resolution, durable Operation approval/execution and native input foundations. The production Provider proposal and Action catalogue remain launch/focus-only; candidate interaction descriptors are not production authority. No logical multi-pointer scheduler or general native input action surface is currently established.

The registered plan is **CU-J.0–CU-J.8**: source/contract freeze; visual evidence integration; hybrid perception/local OCR; semantic-visual grounding; reviewed mouse/keyboard catalogue; native input completion; logical pointer registry/scheduler; multi-step Session integration; reliability/security/macOS acceptance.

**No source implementation or local validation is claimed for CU-J.** See `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-139), `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` (normative CU-J amendment), `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md` and `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md`.

---

## 2026-12-09 — VG-02.5 stage planner connected to adapter (LOCAL VALIDATION PENDING)

The typed stage planner is now wired through scheduler admission into the stable-diffusion.cpp adapter. The scheduler plans after queue admission and thermal admission, then takes a second fresh host-memory sample immediately before planning; the adapter translates the plan into explicit `te`, `diffusion` and `vae` module assignments, with model parameter residency expressed separately. Current Runtime qualification remains CPU-only, so all assignments are CPU. Missing CPU stage working-set estimates rely on the scheduler's existing host-memory reserve/monitor; non-CPU placement requires an explicit qualified capability and measured stage estimate. The exact CLI install/startup probe now requires `--backend` and `--params-backend`. This is module-level placement inside one serial process, not independent stage scheduling. Metal remains unqualified, ANE remains unimplemented, and upscale remains unavailable. Local validation is pending.

---
## 2026-12-09 — VG-02.5 CPU thread-budget source checkpoint (LOCAL VALIDATION PENDING)

A configurable soft CPU thread budget is now wired through the Backend scheduler and managed stable-diffusion.cpp adapter. `MYAGENT_VIDEO_RESERVED_CPU_CORES` defaults to `1`; physical-core count is obtained from the bounded macOS `sysctl` probe and the CLI receives `--threads max(1, physical_cores - reserved_cores)`. The install/startup probe requires the CLI's `--threads` option. This is not hard CPU affinity. CPU module-level stage placement is now wired through the typed planner; independent stage execution and GPU/Metal placement remain open because the managed Runtime is still CPU-targeted. Local validation of the latest integration is pending. See the VG-02.5 protocol, ADR-124, roadmap and Validation Log.

## 2026-12-09 — VG-02.5 in-flight memory guard source update (LOCAL VALIDATION PENDING)

The Backend video scheduler now rechecks host-wide available RAM every five seconds during generation and cancels only after two consecutive valid samples fall below the selected profile reserve. Recovery resets the pressure counter; unavailable/invalid in-flight samples are logged and do not independently cancel. The capability response publishes the guard interval and sample threshold. Focused regression tests cover sustained-pressure cancellation, transient-pressure recovery, malformed/unavailable telemetry gaps, cleanup, scheduler-slot release and published policy. Local Ruff/unittest/compileall rerun is pending. Soft CPU-thread reservation and CPU module-level placement are implemented in source; independent stage execution and GPU/Metal placement remain open because no qualified accelerator Runtime and measured stage working sets exist. See the VG-02.5 roadmap, video protocol and Validation Log.

## 2026-12-09 — VG-02.5 focused local validation checkpoint

Developer-local Backend validation passed: targeted Ruff, **62 focused unittests**, and targeted compileall. Desktop preflight widget tests passed **6/6**. Targeted Flutter analyze reported **97 info-level diagnostics** (no warning/error diagnostics shown); six are deprecated dropdown `value` usages in the preflight dialog. Repository diff-check completed without diagnostics. Dart format, macOS Debug integration, real model inference, independent stage scheduling and accelerator resource placement are still open. See `docs/history/VALIDATION_LOG.md` and the VG-02.5 roadmap section.

## 2026-12-09 — VG-02.5 validation correction status

Developer-local validation at 15eb730cf found two Ruff findings and two failing thermal telemetry tests (62 tests total). Source corrections are committed on main: a82e748c, fb99a2a8, 14a4dc0a and 83b95ac7. Local rerun remains pending; do not treat VG-02.5 as validated or accepted. See docs/history/VALIDATION_LOG.md.

## 2026-12-09 — VG-02.5 resource-aware scheduling (PARTIAL SOURCE IMPLEMENTATION; LOCAL VALIDATION PENDING; PLACEMENT OPEN)

Chat video preflight now collects Balanced, Performance or Quiet resource profile. Backend capability response publishes the strict profile policy; generation enforces one active CLI process, bounded waiters, duplicate queued/active request rejection, queue deadlines, RAM headroom admission and profile-specific generation deadlines. Quiet runs the fixed local CLI at lower OS scheduling priority. macOS thermal throttling is treated as constrained only when explicit CPU/Scheduler limits below 100 persist across two probes three seconds apart; unknown telemetry remains unknown. Cancellation propagates to process-group termination and temporary-directory cleanup.

The current stable-diffusion.cpp video path remains CPU-only and serial. Performance does not activate GPU/Metal. The scheduler now monitors in-flight host-wide available RAM and cancels after sustained pressure. Soft CPU-thread reservation and CPU module-level placement are implemented in source; independent stage scheduling, accelerator placement and hardware benchmarks remain open. Local Backend/Flutter validation is pending; no PASS is claimed. See the VG-02.5 roadmap, video protocol, ADR-124 and Validation Log.

## 2026-12-09 — VG-02.4 focused local validation PASS

Developer-reported local checks on 7f67dad7ecba5f2018f56dbecbeec033cd50cd7c passed: Ruff clean, 44 focused Backend unittests OK, compileall clean and repository-root diff-check clean. The one-second Wan deadline line was a non-failing timeout-path diagnostic, not real inference evidence. VG-02.4 focused static/API validation is accepted; Metal/ANE activation and full VG-02 E2E remain open.

---

## 2026-12-09 — VG-02.4 compute-backend qualification (PARTIAL; METAL/ANE ACTIVATION BLOCKED; LOCAL VALIDATION PENDING)

The VG-02.4 capability-contract source slice distinguishes host Metal support from the exact managed Runtime target and exposes explicit CPU/Metal/ANE eligibility and reason codes; Metal/ANE activation is not complete. The current stable-diffusion.cpp video Runtime remains CPU-targeted; host Metal detection does not activate GPU execution. ANE remains unavailable because the Wan GGUF video path has no approved Core ML video adapter or converted model artifact. Focused API regressions are added; local Ruff/unittest/compileall/diff-check are pending. Real accelerator inference and full VG-02 E2E remain deferred until all VG-02 packages are implemented. Source commits: API `220a2c95da4288a651dd3f7db26f04191bb8da91`, `a32e2b2e7993672773c1b26978320c472181df2d`, `8f300764b1d141d8c32975d347a5146b4a216a2e`; tests `15266d284a068840fc221f5fccca2e9ae8086d05`, `d0f479d69adcfef97fbfa06905f2180731ea34f6`, `2a89484126fd475ebd4233ccd5764d6e96b11075`. See the VG-02.4 roadmap, video contract, ADR-124 and Validation Log.

---

## 2026-12-09 — VG-02.3 focused validation PASS

Developer-local validation on `c0bb7076f5567ca0553b688799ecdce4c53baf75` passed: targeted Ruff (`All checks passed!`), 41 focused Backend unittests, targeted compileall and repository-root diff-check. The unittest output contained a non-failing Wan 1-second deadline diagnostic but ended `OK`; this does not prove real model inference. VG-02.3 focused Backend/API validation is PASS. Full VG-02 end-to-end testing and real Wan/device qualification remain deferred until all VG-02 work packages are implemented. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---

## 2026-12-09 — VG-02.3 validation-driven correction (LOCAL RERUN PENDING)

Developer validation identified a Ruff BLE001 issue in cancellation cleanup, two non-finite CFG tests that were rejected by the HTTP client's JSON encoder before reaching the API, and contract EOF whitespace. Cancellation now reaps the request-owned task via `asyncio.gather(return_exceptions=True)`; NaN/Infinity are tested directly at the Pydantic boundary; contract EOF whitespace is normalized. Corrective source commits: `904afe4d908f258cc5247847e61eb5800130842b`, `fdee63c4c1f754f5f602330102c60c9fd60ba16e`, `836543512342ec06c62c1ce9641b0f2e77a59c48`. Post-fix local validation is pending; VG-02.3 is not yet marked PASS.

---
## 2026-12-09 — VG-02.3 Backend typed contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Video generation API now enforces strict request bounds and publishes typed capability, effective-profile, asset and generation response schemas. Runtime activation is reported as active, inactive or unavailable from the managed Registry, separately from the supported CPU target; device selection remains unverified. Cancellation awaits request-owned task cleanup. Focused API regressions were added. Developer-local validation remains pending; full E2E is deferred until all VG-02 work packages are implemented. See the video protocol, roadmap and Validation Log.

---
## 2026-12-09 — VG-02.2 AVI output metadata verification (LOCAL VALIDATION PENDING)

The Wan adapter now inspects generated AVI headers and video frame chunks, verifies the measured dimensions/FPS/frame count against the request profile, derives asset duration from AVI stream timing fields, and enforces profile-versus-asset metadata consistency at storage. Focused regression coverage is committed. Developer-local focused Backend tests passed (35 tests), compileall and diff-check completed cleanly. Ruff identified one UP035 import issue, fixed on main in `4d0e568457ef03c913c44af6d1cfcdf9951da0af`; rerun is pending. Real managed-CLI/macOS Debug output inspection remains pending; VG-02.2 is not accepted. See the protocol, roadmap and Validation Log.

## 2026-12-09 — VG-02.2 Flutter layout follow-up

The developer's local Backend validation passed (Ruff, 30 focused unittests, compileall), while the focused Flutter widget suite failed on a 25 px horizontal overflow in the resolution preset dropdown. Main now sets the resolution dropdown to expand within its available width and the widget-test mount helper asserts that layout produced no captured Flutter exception. Post-fix local Flutter test/analyzer reruns are pending; no VG-02.2 PASS is claimed. See docs/history/VALIDATION_LOG.md.

## 2026-12-09 — VG-02.2 versioned video generation profile (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Chat preflight now fetches the Backend capability matrix before opening, displays aligned native dimensions, and collects a versioned quality profile: resolution/aspect, exact frame-count duration, FPS, detail/steps, CFG, seed and optional negative prompt. Backend resolves native dimensions and reports per-aspect capabilities; Desktop fetches that capability matrix before preflight and previews native dimensions plus actual aligned ratio; no resize/upscale is assumed. 144p downscale and 2K/4K upscale remain unavailable; unsupported profiles fail closed. Effective settings are retained with the request-owned AVI asset. Local Backend/Flutter validation and macOS Debug acceptance remain pending. Source commits: profile 417143e86c26eb3c4471c76a84d1360f8ddcc4ab; API 0b56ad345da91763aa79a9d1fda3a1e932c31d57; preflight c0671d78b44f4c8c591107502bd63005cad50bc4; Chat dispatch 34af0da3b3dcecc613733df47efab251903b901f. See docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-09 — VG-02.1 Chat video-generation preflight (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Chat now pauses selected local video-generation submissions at a compact confirmation dialog showing the selected model and unchanged prompt. Cancel/dismiss returns before creating a conversation turn or dispatching the video API; confirmation continues the existing T2V flow. This is only the VG-02.1 preflight UX; quality controls and hardware scheduling remain future tasks. No Backend contract changed. Local Flutter validation and macOS Debug verification are pending. See docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md, docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md and docs/history/VALIDATION_LOG.md. Source/test commits: 5e56b48fc9224efc3e4fd91c8ca13ad967af4c5c, eeafc8d134d48764480d72e2eeae479e2a0d2ab5, 04711c1f53c2b06b44121a42b588a08647222556, 0a55b4ff3cb347f3f085de8119b5ee6bd9ada355, a20953a89e7824d944bb42d0276f907c269c3192.

## 2026-12-08 — VG-02 video quality controls and Apple Silicon optimization (BATCH REGISTERED)

Registered roadmap batch VG-02 under docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md. Scope: pre-generation Chat configuration, resolution/duration/detail contract, native-versus-upscaled output, capability validation, Apple Silicon CPU/GPU qualification, resource-aware scheduling/thermal policy, and a separate ANE feasibility gate. This is a roadmap registration only; implementation and local/hardware validation have not started. The current stable-diffusion.cpp Wan path is conservatively CPU-targeted; Metal execution is unverified and ANE support is not established. See the VG-02 task breakdown and acceptance criteria in the roadmap.

## 2026-12-08 — Computer Use installed-application catalog (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop schedules a local-only installed macOS app catalog refresh after Backend readiness on every launch. The Backend reads only bundle metadata from bounded standard application roots and keeps exact display-name/bundle-name/bundle-ID mappings in process memory. Semantic resolution and the macOS launch adapter use the same mapping; ambiguous names fail closed. Running Applications Diagnostic has been removed from Settings. See ADR-142, docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-08 — stable-diffusion.cpp existing-install startup reconciliation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend lifespan now reconciles one already-registered official stable-diffusion.cpp macOS arm64 installation after installer-owned crash recovery. It validates the exact Registry source/release metadata and managed package path, re-runs the bounded shell-free Wan CLI capability probe, and activates the existing record without downloading or reinstalling. Invalid/missing executables and failed probes remain inactive; multiple installed versions are not guessed. Other Runtime IDs and targets are unchanged. Regression tests cover success, fail-closed probe behavior, startup worker-thread execution and recovery-failure blocking. Local Backend Ruff/unittest/compileall and real macOS startup/card smoke remain pending. See ADR-141, the Runtime Package Installation Contract, CHANGELOG and VALIDATION_LOG.

## 2026-12-08 — stable-diffusion.cpp automatic activation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The official macOS arm64 stable-diffusion.cpp install path now performs a bounded, shell-free `sd-cli --help` health/capability probe against the staged executable, verifies the Wan CLI option surface used by the video adapter, and atomically registers plus activates the exact release. Failed probes do not publish a Runtime record or switch active state. The Desktop Managed Runtime Activation panel and manual controls are removed; Bundled inference engine cards derive Active state from the Registry record. The generic Backend activation API/controller remains for other existing lifecycle consumers.

This is a CLI health/option-surface check, not a Wan model-load or real video-generation test. GitHub publisher authentication is still unverified when no publisher digest is supplied. Backend/Flutter local validation, macOS Debug launch, actual installation and Wan generation remain pending. See ADR-141, the Runtime Package Installation Contract and Validation Log.

## 2026-12-08 — Native Inference Discovery grid validation update

The focused local Flutter regression suite for `ModelCatalogGridLayout` passed (**5 tests**). Targeted analysis completed with 9 info-level curly-braces lints and no warning-/error-level diagnostics in the supplied output. Formatting and macOS Debug visual verification remain pending; the runtime overflow fix is not yet accepted as end-to-end validated. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-08 — Native Inference Discovery grid height correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

The Discovery Models result viewport now derives its height from the number of cards actually rendered, the responsive column count, and the same 326 px card extent / 20 px row spacing used by the GridView. The prior fixed calculation assumed eight cards at 286 px each, while the actual cards were 326 px; at four columns this under-sized the viewport by exactly 80 px. Shared layout constants and regression tests cover the reported eight-card case, additional rows, the 20-card page limit, empty state and invalid geometry. The outer page remains the vertical scroll owner; no nested scrolling or card clipping was introduced.

Source changes: `desktop/lib/models/model_catalog_grid_layout.dart`, `desktop/lib/screens/native_inference_screen.dart`; regression: `desktop/test/models/model_catalog_grid_layout_test.dart`.

Local Dart formatting, Flutter test, analyzer and macOS Debug UI verification are pending. No PASS is claimed until run locally.

## 2026-12-08 — Runtime Activation visibility and fail-closed eligibility (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Managed Runtime Activation panel no longer disappears when the activation-status API is unavailable. Installed inventory remains visible and each runtime row shows an Activate control; the control is enabled only for an exact runtime_id/version returned by the Backend's trusted activation profile. Unconfigured/failed startup recovery and out-of-profile runtimes remain disabled with an explicit reason. stable-diffusion.cpp activation is still blocked by the current Backend profile (llama.cpp-cli/ollama) and the absence of a supported trusted exact-artifact probe policy. This patch does not activate runtimes or weaken fail-closed gates. Widget tests added; local Flutter validation and macOS UI verification pending.

## 2026-12-08 — Chat Video Generation in Add Model (LOCAL VALIDATION PENDING)

Chat Video Generation now follows the standard Chat model-selection flow. The dedicated local Video Provider inventory is passed into Add Model → Video generation; enabled models are selectable only when Wan 2.2 components are ready and the compatible managed Runtime is active. Selection appears as a Chat model chip and activates typed video dispatch on prompt submission. The separate Composer Video toggle and provider dropdown are removed. Image/video generation selection is mutually exclusive and the video model is conversation-scoped. Source commits: `ecf2b6ac`, `d79f7738`, `a58fdaf2`, `8f0b5a7d`, `88ae0e51`, `e66a4bda`, `844a33a6`, `2dd30a30`, `a9aa4897`, `2de2bd25`, `d9c325d8`, `173a173b`, `77a24fc0`, `4b6bd7b5`, `0a75e694`, `9c5f12e7`, `db8b327a`, `6d4e650e`. Regression tests were added; local Flutter validation and macOS Debug build remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-08 — Chat video save/open compile correction (LOCAL VALIDATION PENDING)

The Desktop video result card now forwards the `Uri` returned by `FilePicker.saveFile` directly to `launchUrl`. This corrects the macOS Debug compile-time type mismatch without changing video asset ownership or save behavior. Source commit: `0667661dec45070cf4baff7b73148e8c6315d13b`. The developer must rerun the macOS Debug build; no post-fix validation PASS is recorded. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-08 — Wan 2.2 dependency source correction (LOCAL VALIDATION PENDING)

Repository inspection found the Wan 2.2 VAE source was incorrectly configured as a Comfy-Org split-files artifact. The published generator repository carries `wan2.2_vae.safetensors` at its root. The resolver now obtains the VAE from the exact downloaded model revision and continues to resolve UMT5 from the companion repository with its own immutable revision and digest. The generic component plan is aligned to the same canonical VAE source. Regression tests were added; local Backend validation and a live Desktop retry remain pending.

## 2026-12-08 — Downloaded-model dependency resolution diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The downloaded-model dependency resolver preserves bounded reason codes for Hugging Face metadata/manifest failures and separates invalid model identity (422) from upstream resolution failure (502). Architecture-rule component lookup shares the canonical pinned Hub metadata/digest parser. Empty verified resolution remains status=none. Backend and API regression tests cover safe diagnostic propagation, digest validation, and the no-dependency state. Local validation remains pending; see docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Desktop native inference screen source repair

The malformed desktop/lib/screens/native_inference_screen.dart structure was repaired on main: _downloadedModelDependencyInfo is complete, _downloadedModelCompletionAction has its class-scoped declaration restored, and the orphaned duplicate tail after _CyberpunkModelArtworkPainter was removed. Existing downloaded-model dependency and Hugging Face package-completion behavior is retained. Source commit: 115bee0c4f09dbb514f3523f22d51eb47bf4032e.

Local Dart formatting, targeted analysis, and macOS debug build have not yet been run. Validation remains pending; see docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Dependency acquisition implementation record

Downloaded-model dependency resolution and the Desktop Get Dependencies workflow are implemented on `main`. Implementation commit: `3b68fc5a8fa892ef9339303766bf34006baf651d`. Local validation remains pending; see `docs/history/VALIDATION_LOG.md`.



## 2026-12-08 — CU-GGUF.2 request-contract correction (LOCAL VALIDATION PENDING)

The 422 `INVALID_GGUF_COMPUTER_USE_REQUEST` was traced to the shared OpenAI-compatible Provider transport adding `stream: false`, which the GGUF Computer Use endpoint had not allowed. The endpoint now accepts only the explicit non-streaming boolean and rejects streaming requests. Regression coverage was added. Local Backend validation and live Desktop retest remain pending; see `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-08 — Downloaded-model dependency resolution

Downloaded Hugging Face model cards now resolve external dependencies through a model-repository manifest at the exact downloaded revision, curated repository identity rules, and conservative known-architecture rules. Only dependencies with Hub-pinned revisions, exact paths, sizes, and publisher SHA-256 digests are offered. The Desktop displays the missing dependency size and a consent-gated Get Dependencies action with aggregate progress and cancellation. Unknown model families do not trigger speculative downloads. Local validation is pending; see the validation log.

## 2026-12-07 — stable-diffusion.cpp managed macOS release installation

Source implementation committed; local validation pending. The Bundled inference engines card now has a standalone Runtime review/install path for stable-diffusion.cpp on macOS arm64 CPU. Backend resolves the official leejet/stable-diffusion.cpp GitHub Release, obtains one-time candidate-bound consent, downloads the exact macOS arm64 ZIP, validates archive structure and the unique arm64 sd-cli executable, and publishes an inactive managed Runtime record. The official macOS CI build is universal arm64/x86_64 but CPU-compatible: it does not set -DSD_METAL=ON, and upstream CMake defaults SD_METAL to OFF on Apple platforms.

Trust is upstream release metadata only. GitHub publisher SHA-256 is checked when supplied; a local SHA-256 alone is not publisher authentication. Engine installation does not download model weights or establish model compatibility, activation, readiness, or a working video inference adapter. Those remain separate roadmap work.

## 2026-12-07 — Diffusers Direct PyPI install now uses local Backend Python

The primary macOS Direct Upstream PyPI Diffusers install path no longer uses the XPC Worker or its sandbox/network-denial readiness gate. Backend downloads and byte-verifies the exact approved PyPI wheelhouse, then creates the managed venv and runs pip/import/MPS checks with its own sys.executable. Existing one-time consent, candidate revalidation, private staging, process timeout/cancellation, pip check, exact package versions, atomic inactive Registry publication and separate activation lifecycle remain. The offline ZIP-bundle source is separate. Local Backend/Flutter validation and a live installation retry are pending; no install PASS is claimed.

## 2026-12-07 — Worker request stdin EOF regression

Diffusers 0.43.0 live installation progressed to `create_environment` but failed with `worker_execution_request_invalid`. Source review identified a Worker stdin bug: EOF from `FileHandle.read(upToCount:)` was handled as a read error, causing already-read request bytes to be discarded. A bounded collector now treats nil/empty as EOF, returns accumulated bytes for protocol decoding, and rejects empty, oversized, or errored input. Added regression tests for multi-chunk EOF, empty input and oversized input. Source/test commits: `953cc35d70080e7038f5fced7e7a7987ff60b8d8`, `60164db240bee1c4fc4f6201d663186337c40e19`, `df2b2098c2bb77a371367a45ceea771595302e11`. Latest macOS validation and live install retry are pending; no install success is claimed.

## 2026-12-07 — Diffusers Worker process exit diagnostics

The developer reported a complete macOS `RunnerTests` run ending in `TEST SUCCEEDED`; all displayed tests passed, including request-bound Worker execution response and preflight regression tests. This validates the tested revision only. A live Diffusers 0.43.0 retry still failed at `create_environment` with `worker_process_nonzero_exit`.

The Service now maps fixed Worker process exit status 64 to `worker_execution_request_invalid` and status 78 to `worker_entitlement_probe_unavailable`; other non-zero statuses retain the generic safe code. This preserves only bounded categories and does not expose stderr or weaken security gates. Source: `49c20aac3cad7f3dceddc60d3aa445aa17cb982c`, `d926c30e112995a1c92b339a74d5df1a8b94107f`; regression test: `8c31c00b68e82ef3496a8dd63f76e51430493613`. Latest local RunnerTests/build and live install retry are pending. Installation is not confirmed.

## 2026-12-07 — Diffusers XPC Worker preflight diagnostics

Latest live Diffusers 0.43.0 retry reached `create_environment` but failed with `worker_process_nonzero_exit`. The error confirms a non-zero embedded Worker process exit but does not identify the exact exit path. Source inspection found that the combined Worker preflight guard can return no response for sandbox, inherited-sandbox, network-entitlement or trusted Service-parent rejection, which the entrypoint turns into an opaque exit 64. The Worker now returns request-bound safe categories for those security preflight rejections; malformed requests remain fail-closed. Source/test commits: `47e70924dea30273c949239919ae93a2b556796e`, `89debab9a6e7e8acbe7ba606144975714340f6f5`, `9233da5067f2acc4650bdcb20d7b91497f1a9a15`, `55e391350a48e3801c9dd2e8ad21d40279c60487`. Local macOS XCTest and live install are pending. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-07 — macOS RunnerTests passed for XPC Worker diagnostics

Developer reported that the macOS `RunnerTests` suite passed with `TEST SUCCEEDED`, including the request-bound Worker execution failure-response test. The result validates the Runner test target only; a rebuilt app and live Diffusers 0.43.0 installation have not yet been verified. Next step is to retry installation with the newly built app and inspect the structured failure code if needed.

## 2026-12-07 — XPC Worker execution diagnostics improved (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A developer-reported Diffusers install failed with `OFFLINE_RUNTIME_XPC_WORKER_EXECUTE_INVALID_RESPONSE`. Repository inspection traced this wrapper to a nil or request-invalid XPC execution reply, while the Service had collapsed distinct Worker failures into nil. The Service now returns fixed, request-bound protocol failure codes for valid command requests, and RunnerTests cover the failure-response contract. Source commits: `fcb6c392e578572f60d45c51909aaa162b104313`, `8eb59aad41c6bb6859558a06fb7a4fd0029b91b7`. Local macOS build/XCTest, Backend regression checks and live Diffusers retry are pending; the install remains unaccepted.

## 2026-12-06 — Diffusers review-card overflow correction (FOCUSED FLUTTER SUITE PASS)

The expanded Diffusers candidate review card uses a 456 px height; ordinary cards retain their 300 px height and 100 px activity region. Developer-reported local macOS validation from `desktop/` passed **154 tests** with `flutter test test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart --reporter expanded`. The output ended with `All tests passed!` and showed no RenderFlex overflow. This closes the focused service/Widget regression suite only. Dart format, targeted analyzer, packaged-app/XPC installation and real Diffusers runtime acceptance remain open. Exact evidence: docs/history/VALIDATION_LOG.md.

---

## 2026-12-06 — Provider HTTP diagnostics implemented (LOCAL VALIDATION PENDING)

Dynamic HTTP Provider failures now preserve only HTTP status and a bounded stable API error code; ProviderBridge surfaces these safe fields instead of the generic execution-failed message. Regression tests cover extraction, unsafe-code rejection and bridge propagation. No raw response body or sensitive request/transport data is exposed. Local pytest/Ruff/compileall and a Debug Desktop retest remain pending; the previous Computer Use HTTP 422 cause is still unknown.

---

## 2026-12-06 — CU-GGUF.2 targeted static checks PASS (DEVELOPER-REPORTED; APP RUNTIME GATE OPEN)

After fast-forwarding to main, the developer ran targeted Ruff over the GGUF Computer Use inference module, native inference API and the two GGUF Computer Use inference/live test modules: **All checks passed!** Targeted compileall for the inference module and native inference API also exited successfully without diagnostics. Together with the previously recorded real Gemma live test (**1 passed**) and six-module integration suite (**38 passed, 17 subtests passed**), the targeted CU-GGUF.2 developer-local checks are green.

The fast-forward also added separate GGUF metadata parser and Diffusers XPC files; the reported Ruff/compileall command did not cover those new files. The local llama-server candidate is not the signed /Applications/MyAgent.app runtime. Packaged runtime verification and broader release acceptance remain open; CU-GGUF.2 is not declared fully closed.

---

## 2026-12-06 — CU-GGUF.2 focused and real-model live pytest PASS (DEVELOPER-REPORTED; RELEASE GATES OPEN)

After synchronizing to main at 8d29c270a0ba4c8e66e152ae95eb30552271fbc6, the developer reran the updated live test against the existing Gemma 3 4B IT GGUF and local llama-server candidate: **1 passed in 19.62s**. The six-module focused integration selection then passed **38 tests and 17 subtests in 11.08s**. Both runs reported one non-failing AnyIO PytestRemovedIn10Warning from its deprecated CallSpec2 alias under CPython 3.14.

The live positive completion and deterministic unregistered-Tool rejection control passed. The focused suite covers GGUF API/inference/live, structured output, ingress provenance and route integration. This is developer-reported pytest evidence only: targeted Ruff/compileall reruns on the exact current checkout and signed /Applications/MyAgent.app runtime acceptance remain separate. CU-GGUF.2 is not declared fully closed. The inference engine, shared strict decoder, trusted Registry and Request-bound admission/execution gates remain unchanged.

---

## 2026-12-06 — GGUF focused tests pass; live negative harness corrected (RETEST PENDING)

Developer-reported focused pytest: **38 passed, 17 subtests passed**, with one non-failing AnyIO deprecation warning. The real Gemma positive completion produced `observe_application` with the expected TextEdit argument and passed the production decoder and trusted Registry. The live test's second completion failed only because the unconstrained model did not emit an arbitrary unregistered sentinel requested by a conflicting prompt. The harness now makes one live positive request and derives a deterministic adversarial response by substituting an unregistered Tool name; the unchanged decoder must reject it. Test commit: `a82c3d11cfcacc9e329e86770b61dfaf5796e49d`. Updated live test, Ruff and compileall reruns are pending. CU-GGUF.2 remains OPEN / BLOCKED; no integrated admission or signed-app acceptance is claimed. See the Local GGUF protocol and Validation Log.

---

## 2026-12-06 — Gemma fenced-JSON live failure and narrow GGUF correction

Developer-local evidence: focused suite 34 passed / 1 failed / 15 subtests passed; Ruff and compileall passed. Live Gemma 3 4B IT produced the expected Tool Intent JSON inside a standalone ```json fence, which the shared strict JSON decoder correctly rejected as not raw JSON. The same live test failed when run alone.

A GGUF-boundary-only normalizer is now committed: it removes exactly one complete standalone JSON-labelled fence, without parsing or repairing the JSON. Surrounding prose, alternate labels, malformed/incomplete fences and embedded fences are not normalized. Shared Provider decoder, trusted Registry, Request-bound admission and execution gates remain unchanged. Unit regression tests added. Re-run local tests and live Gemma after this correction; no new PASS is claimed. See `docs/protocols/LOCAL_GGUF_INFERENCE.md` and Validation Log.

---

## 2026-12-06 — ADR-138 GGUF text-completion architecture revised (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

CU-GGUF.2 no longer requires llama.cpp JSON Schema, grammar or constrained decoding. The Backend validates the trusted Tool Intent schema, projects its allowed Tool names and closed argument contracts into bounded prompt text, and sends an ordinary chat completion to the existing unmodified llama-server. The response remains untrusted and is independently decoded by the existing Provider Tool response adapter and validated by the trusted Tool Schema Registry and Request-bound ProviderToolResponseIngress before admission. Existing TrustedProviderToolConsumer, Operation approval and Action execution remain the only execution route.

Source changes:
- `backend/agent/inference/gguf_computer_use_inference.py`: added `GGUFTextCompletionAdapter`; llama-server request no longer includes `response_format`.
- `backend/api/native_inference.py`: documents the text-completion and local-validation boundary.
- `backend/tests/test_gguf_computer_use_inference.py` and `backend/tests/test_gguf_computer_use_live.py`: updated transport and live-test expectations for prompt-guided completion.
- ADR-138 and `docs/protocols/LOCAL_GGUF_INFERENCE.md`: supersede the engine-constrained acceptance gate.

No llama.cpp source, pin, build lock, bundled manifest, verifier, fork or engine binary was modified. The same developer-selected llama-server remains the live test target. Developer-local pytest/Ruff/compileall and real Gemma 3 4B IT live completion are pending; no PASS is claimed. CU-GGUF.2 remains OPEN pending local evidence. See ADR-138, the Local GGUF protocol and Validation Log.

---

## 2026-12-06 — ADR-138 pinned developer candidate binary identity confirmed (IDENTITY PASS; RUNTIME GATE STILL BLOCKED)

The developer supplied the exact local binary version and SHA-256 for the executable used in the live Gemma test:

- Version: `0.7.0-dev (build 11669, commit 620d2225c)`
- Build target: AppleClang 21.0.0.21000401, Darwin arm64
- Full source commit represented by the version: `620d2225cc436ab0b001e3200e590e3b286ef9ab` (the unchanged project pin)
- SHA-256: `cf2f25165b0e6bd8eaf4496fbdc7ea96c4741e95d47ac01e42171d80d00b96d2`
- Developer-reported path: `/Users/milad/Documents/Develop/myagent/build/macos-arm64-inference-artifacts-macos27-candidate-01/candidate/llama.cpp/bin/llama-server`

This confirms the tested executable is the previously identified developer candidate built from the existing pin; it is not a newly built PR #31862 candidate and is not evidence of the executable embedded in the signed `/Applications/MyAgent.app`. It does not change the previous live result: UDS readiness succeeded, but the positive completion failed before generation with the Gemma grammar/prompt prefix mismatch; the negative control did not run.

Upstream review remains source-only: llama.cpp PR #31862 is merged at `57577675aaefbc37119e7246f526843af2f44836`, 1,184 commits ahead of the pinned baseline. Its patch passes JSON Schema into chat parsing and explicitly drops output-format grammar if the chat template returns no grammar text. Therefore the candidate must be built separately and the exact Gemma schema/template path must be proven with both positive and conflicting-schema negative live controls. No pin/build-lock/manifest/verifier change, schema relaxation, retry/fallback, or signed-app acceptance is authorized by this identity evidence. CU-GGUF.2 / ADR-138 remains OPEN / BLOCKED.

---

## 2026-12-06 — ADR-138 live Gemma strict-schema test reproduces sampler prefill failure

The developer reran the opt-in live test with valid model/server paths; it executed rather than skipped. The server passed executable/model preflight, started and reached health readiness over private UDS, then returned HTTP 400 on the positive completion before token generation. Stderr reports `common_sampler_init: error initializing grammar sampler`: the grammar expects `<start_of_turn>model\n` but the actual Gemma generation prompt ends `<start_of_turn>model ` (space). The positive request failed first, so the conflicting-schema negative control did not run. This confirms the old pinned-runtime template/grammar-prefix incompatibility remains reproducible; it is not a schema acceptance result. The extracted template has zero literal json_schema mentions, but that fact alone does not establish parser behavior. Next: isolated build and source/parser review of upstream PR #31862, then rerun positive and negative live controls. No pin, build lock, manifest or verifier changes. CU-GGUF.2 remains OPEN / BLOCKED.

---
## 2026-12-06 — ADR-138 local Ruff and inert template extraction PASS; runtime gate pending

Developer-reported local Ruff now passes after the ClassVar correction. The exact selected Gemma 3 4B IT Q4_0 GGUF chat template was safely extracted (GGUF v3, 1,322 UTF-8 bytes; SHA-256 6d2d8fdb903d7014b50a7c1430dff8e61b21d6a861d81e196197ccd6ac855d59). The extracted text contains zero literal json_schema mentions. This observation alone does not establish whether the template/parser integration consumes structured-output schema; the template was not executed. Focused pytest previously reported 21 passed, 1 skipped (the live test), 1 warning and 5 subtests; compileall completed without diagnostics. The live positive/negative test has not yet been rerun with the now-confirmed environment paths. Candidate build, actual parser/schema compatibility, live strict-schema controls and signed app-bundle verification remain pending. CU-GGUF.2 remains **OPEN / BLOCKED** and the llama.cpp pin is unchanged. See ADR-138, docs/protocols/LOCAL_GGUF_INFERENCE.md and Validation Log.

---
## 2026-12-06 — ADR-138 acceptance tooling source implemented; local validation pending

CU-GGUF.2 remains the active Computer Use workstream. ADR-138 is now operationalized in source through bounded inert extraction of the selected GGUF chat template and a live positive/negative strict-schema acceptance harness. The template extraction is diagnostic only and never executes model-supplied Jinja. The negative control conflicts the requested Tool with the only Tool permitted by the strict schema, detecting a server path that silently drops the constraint.

No llama.cpp source pin, build lock, bundled manifest or verifier was advanced. Local parser pytest/Ruff/compileall, isolated candidate build, actual Gemma template/parser review, live positive/negative model run and signed app-bundle verification are pending. The last developer-reported real-model run against the old pin still failed at grammar sampler initialization (HTTP 400). CU-GGUF.2 remains **OPEN / BLOCKED**; strict mode and fail-closed behavior are unchanged.

Canonical procedure: docs/protocols/LOCAL_GGUF_INFERENCE.md; decision: ADR-138 in docs/03_ARCHITECTURE_DECISIONS.md; evidence: docs/history/VALIDATION_LOG.md.

---

## 2026-12-06 — ADR-137 Gemma 3 inventory focused validation PASS (developer-reported)

The developer reports local macOS/Python 3.14 focused validation from `backend/`: **23 pytest cases passed, 6 subtests passed in 0.24s**; targeted Ruff **All checks passed!**; targeted compileall completed without diagnostics. One non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `CallSpec2` alias remains. This closes only the focused inspector/package inventory synthetic regression, lint and compile gates. Real Gemma architecture/tensor reconciliation, converter feasibility, tokenizer behavioral parity, Core ML conversion/load/generation and ANE execution remain unaccepted. LGCF-ANE-T1 remains **PARTIAL / BLOCKED**. Exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — CU-GGUF.2 upstream patch reviewed; pin update held

Upstream llama.cpp PR #31862 is a candidate correction, not yet a proven fix for the selected Gemma 3 4B IT model. The patch moves JSON Schema into chat-template parsing and clears the output-format grammar when the template produces no grammar text; if Gemma's embedded template does not consume the schema input, strict enforcement may be removed. The merge commit is 1,184 commits ahead of the current pin, so a revision-only update is unsafe. Build lock, bundled manifest, verifier and tests remain unchanged. Next: isolated candidate build, inspect the exact embedded template, run real strict-schema positive and negative controls, then validate the signed app-bundle runtime. CU-GGUF.2 remains BLOCKED / NOT ACCEPTED. See ADR-138 and `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

---

## 2026-12-06 — LGCF-ANE-T1 Gemma 3 architecture metadata inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The bounded GGUF inspector now captures selected Gemma 3 architecture metadata and a sliding-window pattern fingerprint from pinned llama.cpp revision `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`. Managed package compatibility reports/completion markers persist these fields. Synthetic regressions were added; local pytest/Ruff/compileall remain pending. Source/test commit: `33cc2531a5bfb0243c814e1bb0696ff449d0e8da`. This is inventory-only and does not approve a converter or Core ML/ANE execution. LGCF-ANE-T1 remains PARTIAL / BLOCKED. See `docs/backend/GGUF_COMPATIBILITY_INSPECTOR.md` and the compatibility matrix.

---

## 2026-12-06 — CU-GGUF.2 focused gates PASS; live strict-schema blocked by pinned llama.cpp defect

Developer-reported local validation: focused API/inference pytest **14 passed, 5 subtests passed**, targeted Ruff **PASS**, and targeted compileall completed without diagnostics (one non-failing AnyIO deprecation warning). The real Gemma 3 4B IT live smoke still fails with HTTP 400 during grammar sampler initialization. Bounded stderr shows a mismatch between the generated JSON grammar's expected Gemma assistant prefix (`<start_of_turn>model\\n`) and the actual generation prompt suffix (`<start_of_turn>model `).

The pinned llama.cpp source unconditionally pre-fills generation-prompt tokens into output-format grammar. Upstream merged PR [#31862](https://github.com/ggml-org/llama.cpp/pull/31862) at `57577675aaefbc37119e7246f526843af2f44836`, changing JSON Schema handling to flow through chat-template parsing. The project pin is older and is an ancestor of that fix. No MYAGENT schema weakening or fallback was added. CU-GGUF.2 focused code gates are PASS; live GGUF strict-schema acceptance remains BLOCKED pending a controlled runtime pin/build update, rebuilt artifact and successful live validation. See `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — ADR-137 T1 reference-model decision: Gemma 3 4B IT (SELECTED; FEASIBILITY BLOCKED)

Gemma 3 4B IT, represented by the developer-inspected `gemma-3-4b-it-q4_0.gguf`, is now the sole LGCF-ANE-T1 reference target and replaces Phi-4-mini Q8_0. Reported SHA-256: `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2`; reported size: 3,155,051,328 bytes; architecture: `gemma3`; 444 tensors (F32:205, F16:1, Q4_0:238). The inventory and digest are developer-reported and not independently re-hashed in this documentation environment. This selection is not converter or Core ML approval. Tokenizer metadata `llama` does not prove behavioral equivalence. No converter/profile is approved; LGCF-ANE-T1 remains PARTIAL / BLOCKED pending Gemma-specific graph, tokenizer, numerical parity and Apple Silicon conversion/load/generation evidence.

See `docs/protocols/LOCAL_GGUF_COREML_ANE_COMPATIBILITY_MATRIX.md` and ADR-137 in `docs/03_ARCHITECTURE_DECISIONS.md`.

---

## 2026-12-06 — DRX-01.5 documentation and delivery complete (FOCUSED SOURCE VALIDATION PASS; LIVE RUNTIME ACCEPTANCE OPEN)

DRX-01.1 through DRX-01.4 are implemented on `main`: Runner bounded streaming relay, Helper XPC stream adapter, Backend wheel/Runtime Output streaming integration, and focused regression coverage. DRX-01.5 synchronizes the detailed contract, system architecture, project context, changelog and validation evidence. Backend local macOS validation reported by the developer: **21 unittest tests passed**, targeted Ruff passed, and targeted compileall completed without diagnostics. Runner scheme/XCTest PASS evidence for the relay/framing work is recorded separately. Backend no longer directly accesses App Group stage/output files in these two data paths; wheel bytes use Runner/Helper/XPC and Runtime Output is reconstructed only in Backend-owned private temporary storage after strict validation. Signed end-to-end Runner→Helper→XPC streaming and a real Diffusers installation remain unvalidated; no runtime/install acceptance is inferred. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — Developer-reported real Gemma 3 4B IT GGUF inventory (OBSERVATION ONLY; NOT T1 ACCEPTANCE)

A developer-local artifact inspection was supplied for `gemma-3-4b-it-q4_0.gguf`. The script compared the computed SHA-256 with the expected digest, inspected the GGUF with `GGUFCompatibilityInspector`, checked that file size and modification time did not change during inspection, and exported a JSON inventory.

- SHA-256: `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2` (matched the developer-provided expected digest).
- File size: 3,155,051,328 bytes; GGUF version 3; architecture `gemma3`.
- Tensor inventory: 444 tensors — F32: 205, F16: 1, Q4_0: 238.
- Tensor payload layout: complete according to the inspector; unknown type codes: none.
- Tokenizer metadata: model `llama`, pre-tokenizer `default`, vocabulary count 262,144; BOS=2, EOS=1, padding=0, unknown=3.
- Inventory JSON was written to the developer's external model volume as `gemma-3-4b-it-q4_0.inventory.json`.

**Evidence classification:** developer-reported local output; the documentation environment did not independently access or re-hash the model file. This artifact is Gemma 3, not the Phi-4-mini Q8_0 exploratory candidate currently described in this matrix. The inventory does not establish model provenance/license, converter compatibility, tokenizer behavioral parity, operator/graph reconstruction, Core ML conversion, model loading, generation parity, or ANE execution. The `tokenizer_model=llama` field is recorded as GGUF metadata only and must not be interpreted as proof of tokenizer equivalence.

**Disposition:** real-artifact inventory evidence is now available for this Gemma 3 file, but it is not an admitted T1 representative model. No architecture/quantization profile or converter is approved; LGCF-ANE-T1 remains PARTIAL / BLOCKED.

---

## 2026-12-06 — CU-GGUF.2 real-model live request reached llama-server; completion rejected (SOURCE DIAGNOSTICS CORRECTED; REVALIDATION PENDING)

Developer-reported macOS run used the candidate ARM64 llama-server build `11669` at pinned llama.cpp commit `620d2225c` and the local Gemma 3 4B IT Q4_0 GGUF. The live test passed path preflight and server health readiness over private UDS, but `/v1/chat/completions` returned HTTP 400. Combined focused pytest: 12 passed, 1 failed, 5 subtests passed; Ruff found one import-order issue; compileall completed without diagnostics. The inference adapter/test now retain and display bounded upstream rejection diagnostics without changing the public stable error code. A new regression covers diagnostic extraction and process reaping. Source commits: `764b288c8745aec570325b6b95993c8a86da807e`, `f1caca5785f0677594daeec6e0b8da45d46b659a`, `5ede0b6a0b8313eeb5ed9c0894c690c58b25a44d`. Developer-local revalidation is pending; CU-GGUF.2 live acceptance remains open.

---

## 2026-12-06 — LGCF-ANE-T1 bounded GGUF inventory focused local validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands:**
```bash
python -m pytest tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py -q
ruff check agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
python -m compileall -q agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
```

**Reported result:** pytest **16 passed, 1 warning, 6 subtests passed in 0.15s**; Ruff **All checks passed!**; compileall completed with no diagnostics. The sole warning is the third-party AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias; it is non-failing and outside the changed project files.

**Scope:** closes the focused synthetic GGUF inspector/package-inventory pytest, targeted Ruff and compileall gate for the committed implementation, including tensor-data offset accounting, known GGML storage extents, unknown-type handling, serialized type labels and completion-marker persistence. Evidence is developer-reported; commands were not executed by the documentation environment. This does not establish inspection of a real model artifact, converter feasibility, Core ML conversion, model loading, inference, or ANE execution. LGCF-ANE-T1 remains PARTIAL / BLOCKED pending the separately documented real-artifact and converter feasibility gates.

---

## 2026-12-06 — LGCF-ANE-T1 serialized GGML type-label mapping correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused validation reported **1 failed, 15 passed, 6 subtests passed**. Ruff passed and targeted compileall completed without diagnostics. The remaining integration failure exposed a serializer-only mapping defect: `tensor_type_labels` is an ordered tuple of display-label/count pairs, but the downloader treated it as a code-to-label mapping. The serializer now builds its mapping directly from raw `tensor_type_counts` and the inspector's canonical `GGML_TYPES` table. The package integration regression now checks the label on both the tensor entry and the histogram entry. Re-run the focused pytest, Ruff and compileall commands before claiming PASS. No real-model/converter/Core ML/ANE acceptance is claimed.

---

## 2026-12-06 — LGCF-ANE-T1 GGUF tensor-data offset and Ruff correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused output reported **2 failed, 14 passed, 6 subtests passed**. Both failures came from the inspector adding the fixed 24-byte GGUF header twice: the metadata reader begins at file offset zero, so its `bytes_read` already includes magic, version, tensor count and metadata count. The aligned data offset now uses that absolute consumed-byte count plus tensor descriptors, counting the header exactly once. Existing exact-offset coverage exercises this boundary. Ruff's six RUF012 findings are addressed with explicit `ClassVar` annotations, and RUF007 with `itertools.pairwise`. Developer-local Ruff/pytest revalidation is pending; compileall was reported to complete without diagnostics before these corrections. No model/converter/Core ML/ANE acceptance is claimed.

---

## 2026-12-06 — CU-GGUF.2 live smoke preflight correction (SOURCE COMMITTED; LIVE ACCEPTANCE PENDING)

Developer-reported first invocation of the new live smoke used the literal example model path `/absolute/path/to/your-model.gguf`. The 12 existing API/inference tests and 5 subtests passed; the live test failed before process launch because the example path does not exist (`model_file_unavailable`). Therefore this run provides no llama-server/real-GGUF interoperability evidence. The same run found Ruff I001 in the new test's import ordering; compileall completed without diagnostics.

The live test now checks that the configured server path is an existing executable file and the configured model path is an existing file before entering the inference service, with actionable assertion messages. Import ordering was corrected. Source commits: `a034a94c351eeb378f7747f0c08571587459a565` and `30e81ae46b851072ac72baa521a52fb65a2b67f6`. These source fixes have not yet been locally revalidated. CU-GGUF.2 live acceptance remains pending until the test runs with the actual packaged executable and a real local GGUF and reports 1 passed, 0 skipped.

## 2026-12-06 — DRX-01.2 macOS Runner scheme validation PASS (developer-reported)

Developer supplied successful Xcode Runner scheme output (`** TEST SUCCEEDED **`) for `cd desktop && xcodebuild -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS' test`. RunnerTests passed, including DRX-01.2 bounded framing/exact wheel inventory regressions. This is only Runner scheme build/XCTest evidence; Backend DRX-01.3 pytest/Ruff/compileall, signed live XPC streaming and real Diffusers installation remain pending. Exact evidence: docs/history/VALIDATION_LOG.md.

---

## 2026-12-06 — LGCF-ANE-T1 known GGML tensor storage layout inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The bounded GGUF compatibility inventory now computes expected storage byte lengths for recognized GGML block layouts pinned to llama.cpp revision `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`, rejects known out-of-bounds/overlapping ranges and invalid block dimensions, and marks unknown type codes as incomplete rather than guessing. Managed package results/completion markers persist the new fields. Focused synthetic regressions are added; developer-local pytest/Ruff/compileall remain pending. No real-model/converter/Core ML/ANE acceptance is claimed. Details: `docs/backend/GGUF_COMPATIBILITY_INSPECTOR.md`, the LGCF-ANE-T1 compatibility matrix and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — DRX-01.3 Backend stream integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Backend Diffusers wheel transfer and Runtime Output collection now use the DRX-01.1/01.2 framed Runner/Helper stream rather than Backend App Group filesystem access. Wheel inventory/source hashes are revalidated while streaming; input is bounded to the 2 GiB aggregate. Runtime Output is received through a disk-backed bounded stream, manifest/hash/path validated, and reconstructed only in a Backend-owned private temp tree with owner-bound cleanup. Focused regression source is updated. Local Backend unittest/Ruff/compileall are pending; no PASS, signed end-to-end XPC smoke or real Diffusers installation is claimed. Details: docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md (DRX-01.3) and docs/history/CHANGELOG.md.

---

## 2026-12-06 — CU-GGUF.2 real llama-server/real-GGUF smoke harness (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added opt-in `backend/tests/test_gguf_computer_use_live.py`. With explicit executable and model paths, it exercises the production service against the supplied real llama-server and GGUF, including server startup/readiness, private UDS binding, HTTPX UDS transport, API-key authentication, strict JSON Schema completion, response decoding, and process/socket cleanup. It skips when the two required environment variables are absent; a skipped test is not acceptance evidence. The test does not download model data.

Developer-local execution is pending. On macOS, from `backend/`:

```bash
export MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER="/Applications/MyAgent.app/Contents/Frameworks/InferenceEngines/llama-server"
export MYAGENT_GGUF_COMPUTER_USE_MODEL="/absolute/path/to/your-model.gguf"
export MYAGENT_GGUF_COMPUTER_USE_MODEL_ID="$(basename "$MYAGENT_GGUF_COMPUTER_USE_MODEL")"
export MYAGENT_GGUF_COMPUTER_USE_THREADS=4
export MYAGENT_GGUF_COMPUTER_USE_GPU_LAYERS=0
export MYAGENT_GGUF_COMPUTER_USE_CONTEXT_SIZE=2048
python -m pytest tests/test_gguf_computer_use_live.py -q -rs
```

Expected acceptance signal: **1 passed, 0 skipped**. Preserve failures verbatim. Optional hardware/model settings may be adjusted to fit the host, but the executable must be the packaged, verified `llama-server` and the model must be a real local GGUF. This smoke does not establish Desktop routing, full Backend validation, model quality generally, or end-to-end CU-I acceptance. Existing focused API/inference pytest (12 passed, 5 subtests), Ruff and compileall PASS evidence remains scoped to the prior test selection; the new live test has not yet been run. See `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

## 2026-12-06 — CU-GGUF.2 focused Backend validation PASS (pytest/Ruff/compileall)

Developer-reported macOS Backend validation now passes for the focused GGUF Computer Use API/inference selection: the corrected UDS transport regression reports **1 passed**, the combined selection reports **12 passed, 5 subtests passed, 0 failures**, targeted Ruff reports **All checks passed!**, and targeted compileall completes without diagnostics. Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning`. This closes the focused pytest/lint/compile gates only; full Backend validation and live packaged llama-server/real-GGUF interoperability remain outstanding. CU-GGUF.2 is not fully accepted. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — LGCF-ANE-T1 managed GGUF inventory integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The consent-gated GGUF package downloader now runs the bounded compatibility inspector after the existing metadata parser and persists the tensor/tokenizer inventory in its completion marker. Inspection/report-bound errors fail closed; the model remains non-ready and generation-disabled. Synthetic acquisition regressions were added; no model download was initiated. Local pytest/Ruff/compileall remain pending. See the LGCF-ANE-1 contract, compatibility matrix and validation log.

---

## 2026-12-06 — CU-GGUF.2 UDS transport fixture focused pytest PASS

Developer-reported macOS Backend pytest now passes for the corrected HTTPX client-factory test double: the previously failing focused regression reports **1 passed**, and the combined GGUF Computer Use API/inference selection reports **12 passed, 5 subtests passed, 0 failures**. One non-failing AnyIO `PytestRemovedIn10Warning` remains. This closes only the focused pytest gate; Ruff/compileall are not newly evidenced in this run, and full Backend plus live packaged llama-server/real-GGUF interoperability remain outstanding. CU-GGUF.2 is not fully accepted. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — DRX-01.2 Helper stream adapter source implemented (LOCAL VALIDATION PENDING)

The signed OfflineRuntimeClient now consumes the Runner's bounded big-endian request frame, streams wheel payload bytes in bounded chunks through the existing XPC prepare/write/verify APIs, enforces exact EOF and attempts XPC stage discard on transfer failure. Runtime Output collection now emits a framed validated manifest followed by manifest-ordered file bytes read through existing XPC chunk APIs, verifying per-file SHA-256 while streaming. Helper-side App Group wheel source and output materialization code has been removed. Shared framing/aggregate-payload helpers and RunnerTests regressions were added. Source commits: `cfa41ac3b135a71326e5a61f99d95b9e8cca5759`, helper cleanup `c6ad8e12e6c3c6102527c43fb3d955b8ddbed367`, `6a49c9f9ee57093aec9f91a32b71aeca522289f3`, `b6ce73bd088a3a91a94da13735e12794dfc7ed1a`. Local macOS build/XCTest is pending. DRX-01.3 Backend integration remains necessary before the combined protocol is operational; signed live XPC streaming and real Diffusers installation are not validated.

## 2026-12-06 — CU-GGUF.2 UDS transport regression fixture correction (LOCAL VALIDATION PENDING)

Corrected the inference regression's HTTPX test double: the test now constructs _Client through a factory side effect and inspects the actual AsyncClient call arguments, verifying that the UDS transport is injected. Production code is unchanged. Source commit: c3eb53d6ce756fd59d3e2814db69fe94cec8e685. Focused local pytest/Ruff/compileall are pending; real llama-server/model interoperability remains open.

---

## 2026-12-06 — CU-GGUF.2 UDS transport regression fixture correction (LOCAL VALIDATION PENDING)

Corrected the inference regression's HTTPX test double: the test now constructs _Client through a factory side effect and inspects the actual AsyncClient call arguments, verifying that the UDS transport is injected. Production code is unchanged. Source commit: c3eb53d6ce756fd59d3e2814db69fe94cec8e685. Focused local pytest/Ruff/compileall are pending; real llama-server/model interoperability remains open.

---

## 2026-12-06 — CU-GGUF.2 bounded response streaming (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The GGUF Computer Use inference boundary now streams the llama-server completion response and caps the decoded response body at 8 KiB before JSON parsing. Oversized responses stop being consumed immediately; malformed UTF-8/JSON is rejected with the stable invalid-response reason. The assistant content retains its independent byte limit, and the existing process cleanup/capacity release path remains active on rejection. Regression coverage verifies early stop and child-process cleanup. Source commit: cbcd12deb29e96b8f769cf40b14ae4bcb26f3a73. Local focused pytest/Ruff/compileall are pending; real packaged llama-server/model interoperability remains unverified.

---

## 2026-12-06 — CU-GGUF.2 API boundary + process cleanup regression source (LOCAL VALIDATION PENDING)

Added focused Backend tests for the GGUF Computer Use inference API's allowlist, verified-runtime/server fail-closed boundary, exact service argument forwarding and error mapping. Added a process cleanup escalation regression for an unresponsive llama-server child (SIGTERM timeout → SIGKILL → reap). Source commits: `8ec2daf21d11ce0dc24033291b8cd3b01f88e572`, `dba0440810c3da9b00f977f3ef12da1f68ea8410`, `184cfd7834e10600477df09f152f4997e348347`. Developer-local pytest/Ruff/compileall have not been run for this new batch; no PASS is claimed. Exact commands: `docs/history/VALIDATION_LOG.md`. Real packaged llama-server/model acceptance remains open.

---

## 2026-12-06 — CU-GGUF.2 focused Backend + Desktop regression validation PASS

- Backend focused pytest: **50 passed, 7 subtests passed**; targeted Ruff passed; targeted compileall completed without diagnostics.
- Desktop focused Flutter regression suite: **44 tests passed**; targeted analyzer: **No issues found**; `git diff --check`: no diagnostics.
- Desktop source corrections include the post-await widget lifecycle guard and null-aware test fixture maps.
- This is focused regression validation only. Dart formatting was not reported; full Backend/Desktop suites, live llama-server/real-model interoperability and overall Computer Use acceptance remain open.
- Exact commands, warnings and limitations: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — CU-GGUF.2 focused Backend validation PASS

- Developer-local focused pytest: **50 passed, 7 subtests passed** across GGUF inference, Provider Tool capability profile resolution/negotiation, and Provider runtime factory.
- Targeted Ruff: **All checks passed** after the final import-spacing and unused-import corrections.
- Targeted compileall: completed without diagnostics.
- Recorded the non-failing AnyIO pytest deprecation warning and the exact validation sequencing in `docs/history/VALIDATION_LOG.md`.
- The batch contains narrow input-type/error-handling, cancellation cleanup, timeout compatibility and lint/test-maintenance corrections; it does not broaden protocol or execution authority.
- Full Backend, Desktop/Flutter and end-to-end Computer Use acceptance remain outstanding.

---

## 2026-12-06 — LGCF-ANE-T1 bounded compatibility inspector (PARTIAL / BLOCKED)

A separate inspector now inventories GGUF tensor descriptors and fingerprints tokenizer arrays, special-token IDs and chat-template metadata without reading tensor payloads or changing the existing metadata parser (implementation commit f28d1a58a03650e489414945add20b7695749244). Ten synthetic-fixture tests and compileall passed in an isolated CPython 3.13.5 scratch harness; Ruff and the repository Backend environment were unavailable there. The exact bartowski Phi-4-mini Q8_0 artifact is pinned by source-page metadata but not downloaded or rehashed. The external ane-book converter is pinned and MIT-licensed but rejected pending parser hardening, explicit model dimensions, broader tensor-type support and dependency pinning. No model family or converter is approved; no conversion, parity or ANE result is claimed. See the T1 matrix, inspector contract and validation log.## 2026-12-06 — CU-GGUF.2 local Computer Use transport (SOURCE COMMITTED; VALIDATION PENDING)

GGUF Local Providers in the Text & conversation specialty now use CU-I's strict structured-output route over the verified bundled llama-server. Backend-owned JSON Schema constrains the response; the resulting proposal still passes through the existing CU-I provenance, admission and trusted consumer path. The per-interaction server binds to a unique private UDS socket (no TCP listener), remains API-key protected and single-lease, and is cleaned up after child termination/reaping on completion, failure or cancellation. Ordinary GGUF chat remains on llama-cli. Local validation and real-model acceptance are pending; no PASS is claimed. See ADR-136, LOCAL_GGUF_INFERENCE.md and COMPUTER_USE_SESSION_CONTRACT.md.

---

## 2026-12-05 — Runner-owned Offline Runtime helper relay (SOURCE COMMITTED; VALIDATION PENDING)

The Debug source-checkout Backend now routes Diffusers XPC capability checks and fixed helper operations through the sandboxed Runner executable. Runner resolves the signed embedded helper and App Group container from its own bundle, then launches the helper so App Sandbox inheritance is established by the operating system. Backend no longer directly starts the inheriting helper. This corrects the observed `Process is not in an inherited sandbox` failure mode. Local Python validation, macOS Debug build/XCTest, fresh capability probe and real install acceptance remain pending; all installation/security gates remain fail-closed. See ADR-135 and `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-05 — Diffusers XPC readiness diagnostics (SOURCE COMMITTED; VALIDATION PENDING)

The Direct PyPI Diffusers review now carries a sanitized XPC readiness code from the signed helper capability probe to Desktop. This distinguishes helper, XPC process/response, staging, Worker, sandbox/inheritance, network entitlement and managed-CPython blockers while keeping `installable=false` unless every existing capability predicate passes. The approval-time capability recheck and one-time consent flow are unchanged. Local Backend/Flutter validation and target-macOS acceptance remain pending. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-05 — ADR-080 CU-I.8 focused local validation PASS

Developer-reported local Backend validation from `backend/` now passes for the focused three-route ingress convergence slice: pytest **39 passed, 9 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`; the five-file targeted Ruff command reports **All checks passed!** after a single import-formatting correction; and targeted compileall completed without diagnostics. Test contract correction commit: `54431bdec2920c416429eb63fc2dbc3befec99d6`; formatting-only Ruff correction commit: `1bd4572f315434ef290e0f3124e767e8f9246e60`. This closes the focused local CU-I.8 pytest/lint/compile gates only. Live Provider compatibility, integrated end-to-end routing and full ADR-080/CU-H acceptance remain open. Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-05 — ADR-080 CU-I.8 shared ingress convergence (SOURCE IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS)

Mediator proposals now enter `ProviderToolResponseIngress.admit_mediator_intent`; trusted mediator profile and current primary Session provenance are reconstructed and verified before the common canonical intent validation and Request-bound admission function. Native, strict structured-output and mediator route regressions now exercise real Request-bound admission and the existing TrustedProviderToolConsumer. Negative coverage includes disabled mediator, profile drift, timeout, cancellation, one-shot retry prevention, deadline expiry and bounded/redacted projection. Existing RequestWorker tests cover return of Tool Results to the exact primary Provider/Model.

Relevant source commits: ingress `65358db7` (shared provenance path and decoder/mode binding); mediator orchestrator `79c2c6a4`; AgentContainer composition `b37961c9`; three-route integration tests `243914b3`; mediator ingress provenance and route-mode tests `c01e4db4`. Developer-reported focused pytest (39 cases, 9 subtests), targeted Ruff and compileall are PASS as recorded in `docs/history/VALIDATION_LOG.md`. Live Provider acceptance and integrated remote routing remain open; no full ADR-080 or CU-H acceptance is claimed. See `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md` and `docs/roadmap/CURRENT_PHASE.md`.

---

## 2026-12-05 — ADR-080 CU-I.7 focused local validation update

Developer-reported macOS validation now passes for the Request-bound route diagnostics and Desktop Task Execution Viewer slice:
- Backend: 53 pytest cases passed, 8 subtests passed, one non-failing third-party AnyIO deprecation warning; targeted Ruff passed; targeted compileall completed without errors.
- Desktop: 16 Task Execution Viewer tests passed; targeted Flutter analyze reported no issues.
- Dart formatter and `git diff --check` were not run in this validation.

CU-I.7 route persistence, Task status projection and Desktop disclosure are focused-locally validated. CU-I.8 integrated route-path regression and live Provider acceptance remain open; no full ADR-080/CU-H acceptance is claimed. Detailed commands/results: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-05 — CU-I.7 Request-bound route disclosure source implementation

The route selected by Backend during each Computer Use Provider interaction is persisted in Request state and exposed through Task status with Request/Session/iteration/interaction identity. Desktop Task Execution Viewer displays only this evidence; it does not infer active routing from Provider preferences. Native, strict structured-output, mediator and unavailable outcomes are explicit; unavailable reasons use an allowlist. Focused Backend regression source is committed, but local validation is pending. CU-I.7 remains partial; integrated/live routing and full ADR-080/CU-H acceptance remain open.

---

## 2026-12-05 — Diffusers Debug-only XPC execution bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The native OfflineRuntimeService now compiles Worker command/output execution as available only under Swift `DEBUG`; Release/Profile builds retain the hard-disabled gate. The Service advertises `execution_enabled=true` only when staging is available and the Team-signed Worker passes sandbox, inheritance, no-network and managed-CPython readiness checks. The bounded capability status is `worker_verified_debug_execution_enabled`.

Backend now probes the app-bundled OfflineRuntimeClient capability path before making a Diffusers Direct PyPI review approvable. It requires the exact Debug status and diagnostics for a valid Worker response, effective App Sandbox + inheritance, no network-client entitlement and ready managed CPython. Reviews default to non-installable and the capability is rechecked immediately before consent consumption/install. Any missing helper, Release build or failed/malformed probe remains fail-closed.

This does not add an environment-variable switch, arbitrary command/argument execution, public debug bypass, unsandboxed fallback or production execution. Existing verified wheel staging, pinned CPython, fixed command sequence, output-manifest validation and Installer-owned publication remain unchanged. PyPI hashes do not establish publisher identity. Local validation and real in-app installation remain pending. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`, the Diffusers implementation plan and consent/package contracts.

---

## 2026-12-05 — CU-I.7 focused Desktop validation PASS (developer-reported)

Both focused Computer Use route test files pass locally (**8 tests**); targeted Flutter analyzer reports no issues; `git diff --check` is clean. Formatter validation was not included. This closes the focused Desktop widget/policy regression only. CU-I.7 and integrated ADR-080 acceptance remain open pending Backend Request-bound active-route diagnostics and integrated/live validation.

---

## 2026-12-05 — CU-I.7 widget viewport fixture correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The two focused route-screen widget tests now use a deterministic tall viewport to ensure lazy `ListView` children below the fold are built for assertions. Test-only commit: `4cfb8269844ba5f1f3d7fcbaf6d97512669a37d2`. Developer-local rerun is pending; the prior widget run failed while six policy tests and targeted analyzer passed. CU-I.7 and integrated ADR-080 acceptance remain open.

---

## 2026-12-05 — CU-I.7 Desktop widget test dependency isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Computer Use route settings screen now supports optional Provider loader/updater callbacks while retaining ProviderDefinitionService as the production default. Its widget test uses deterministic in-memory Provider definitions and captures the saved mediator binding without mutating the process-global HTTP client; a recoverable load-failure regression was added. Source commit: `10f86d0e482f4dd5057571cf543f7a4a24d8fb64`; test commit: `0128dce298ab45e4ce34768a4be7799418064061`. Local Flutter format/test/analyzer validation is pending. CU-I.7 and integrated ADR-080 acceptance remain open; Request-bound active-route diagnostics are still outstanding.

---

## 2026-12-04 — Prevent XCTest base-entitlement injection into Offline Runtime XPC Service (SOURCE COMMITTED; MACOS VALIDATION PENDING)

The isolated Worker and Worker embedded in an independently built XPC Service were signed with only the required App Sandbox/inheritance entitlements. In the Runner artifact produced by the XCTest build, both the embedded Service and Worker contained XCTest temporary-exception entitlements, which the strict Worker signing allowlist correctly rejects.

Set `CODE_SIGN_INJECT_BASE_ENTITLEMENTS = NO` explicitly on the OfflineRuntimeService Debug and Release configurations. Keep the Runner target's XCTest signing behavior unchanged, and keep the Worker target's existing `NO` setting. This prevents the Service's base-entitlement injection from adding test-only capabilities to the nested Worker during Service signing. The Worker validator remains strict; no temporary exception is allowlisted. Swift and Backend execution gates remain false.

**Validation pending:** developer-local clean Runner XCTest, inspection of the embedded Service and Worker signatures, and a fresh Runner-hosted capability probe. This source change is not yet runtime acceptance.

---

## 2026-12-04 — Managed CPython bundle validation diagnostics (SOURCE COMMITTED; TARGET VALIDATION PENDING)

The Worker capability probe now reports a fixed, allowlisted `managed_python_bundle_failure_code` when the pinned CPython bundle fails structural validation. Categories distinguish bundle path/ancestor layout, each required directory, Worker/interpreter/shared-library/license file checks, ARM64 Mach-O checks, and Provenance readability, JSON, schema and pinned-value failures. The Service promotes the Worker category into its existing bounded `diagnostics.failure_code` as `managed_python_<category>`. No filesystem path, errno, raw error, file contents or environment data is returned.

The validation predicate remains fail-closed and retains its existing filesystem checks; the prior Boolean API remains as a compatibility wrapper. This diagnostic does not relax file validation, execute package commands, invoke pip, install wheels or enable Runtime publication. Both execution gates remain false. Target-macOS Xcode build, Runner XCTest and a fresh Runner-hosted capability probe are pending.

---

## 2026-12-04 — Diffusers Worker runtime probe diagnostics (SOURCE COMMITTED; TARGET VALIDATION PENDING)

The read-only Runner capability probe now reports separate Service Process launch/timeout/exit/response diagnostics, effective Worker entitlement values, and managed CPython bundle/startup status. The Python version probe is skipped unless effective App Sandbox and inheritance are enabled and network-client entitlement is disabled. Output is bounded to fixed status codes and booleans; raw errors, paths, environment values and arbitrary subprocess output are not exposed.

No Worker command execution, pip, wheel installation, Runtime publication or Registry mutation was enabled. Swift and Backend execution gates remain false. Developer-local clean macOS build, Runner XCTest and a fresh Runner-hosted capability probe are pending. See [XPC diagnostic design](desktop/MACOS_OFFLINE_RUNTIME_XPC.md), [Diffusers implementation plan](roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md) and [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-12-04 — Local Chat misleading Vision error corrected in source

Ordinary text-only Local Chat no longer maps a shared GGUF runtime-verification failure to an image/Vision error. `BUNDLED_RUNTIME_NOT_VERIFIED` is returned by the GGUF text route as well as the GGUF Vision route, so Desktop now reports it as runtime readiness. Image-specific errors are shown as Vision/attachment failures only when the current Request includes an explicitly selected image attachment. Focused Flutter regression tests and the attachment contract were added/updated. Source commit `c8b768c083bec98e2d581a7205a68e2f535c2f4d` is committed; developer-local Flutter format/test/analyzer validation is pending. This change intentionally does not bypass the verified bundled-runtime gate. See `docs/protocols/CHAT_ATTACHMENT_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-04 — ADR-080 CU-I.2 focused local pytest PASS (developer-reported)

Developer-reported macOS execution from the `backend/` directory of the seven-file CU-I.2 focused selection:

```bash
python -m pytest \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_adapter_bindings.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_runtime_factory.py \
  tests/test_provider_bridge.py \
  tests/test_provider_tool_interaction_lifecycle.py \
  tests/test_computer_use_trusted_tool_consumer.py -q
```

**Result:** **85 passed, 1 warning, 11 subtests passed in 0.78s**. No test failures or errors. The sole warning is the non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias. This records focused pytest evidence only. The later developer Ruff run reported 9 findings; all source corrections are committed on `main`, while targeted Ruff and post-correction pytest reruns remain pending. Repository-wide compileall completed successfully. Full Backend, live Provider, Desktop/macOS runtime and CU-H end-to-end acceptance are not implied.

## 2026-12-04 — ADR-080 CU-I.2 native route consolidation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

CU-I.2 reuses the closed native request/response adapter registry and the exact Provider-type/protocol capability resolver; no parallel adapter, router, admission ledger or dispatcher was added. Expanded `backend/tests/test_provider_tool_response_ingress_provenance.py` to exercise all four reviewed request projections and matching response decoders through Backend-built `ProviderToolIntent` provenance and the existing Request-bound admission seam: OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. Existing `DynamicHTTPProvider` transport regressions cover the four protocol-specific wire projections; existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer code remains the only production route from typed transport to admitted Tool consumption. The test addition does not claim a live Provider call or full all-four desktop/macOS acceptance.

**Validation:** source/test and documentation are committed; no local pytest, Ruff or compileall command was run in this environment. Developer-local validation is pending. CU-I.2 is **IMPLEMENTED — VALIDATION PENDING**, not PASS. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

CU-I.2 native route source/test slice is committed: all four reviewed native request/response pairs now have common provenance-bound ingress and Request-admission regression coverage, while exact Provider configuration/protocol resolution and the existing Bridge/Worker/trusted-consumer composition are reused. Focused developer-local pytest validation is PASS (85 tests, 11 subtests, one non-failing AnyIO warning); targeted Ruff/compileall remain pending. Overall ADR-080/CU-H and live Provider acceptance are not complete.

---

## 2026-12-04 — ADR-080 CU-I.1 focused local validation PASS

Developer-reported local macOS validation now passes for the CU-I.1 native provenance envelope and ingress composition: 104 focused pytest tests, targeted Ruff, and targeted compileall. The pytest run emitted one non-failing AnyIO deprecation warning. This is a focused Backend checkpoint only; full Backend, Desktop, live Provider and overall CU-I acceptance remain open. CU-I.2 native route consolidation is the next bounded implementation slice. Exact commands and scope are recorded in [Validation Log](history/VALIDATION_LOG.md) and the [CU-I contract](computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md).

---

## 2026-12-04 — Ordinary Web Provider inline-image presentation (VALIDATION PENDING)

The active output-only ChatGPT Web Provider path now carries request-correlated presentation HTML separately from its validated response text. The Desktop bridge captures visible HTTPS images from the stable assistant turn; Backend uses the optional HTML only after response-marker and text output-contract validation. Existing Chat rendering sanitizes the HTML and preserves image order. Structured formats, Action execution and generated-image assets are unchanged. See [Provider contract](protocols/PROVIDER_CONTRACT.md), [Desktop WebView bridge](desktop/DESKTOP_WEBVIEW_BRIDGE.md), and [Validation Log](history/VALIDATION_LOG.md). Desktop: `c3dc29ba0dc5ae3e6535738f3b86e314bf84da09`; Backend: `e28bd0b70f25f7cd963080c498538c402cd073d9`. Local and live validation pending.

---

## 2026-12-04 — Backend Consent and Desktop Install remain fail-closed pending XPC acceptance

The native XPC Service still reports `execution_enabled=false`. Backend now mirrors that state with `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED = False`: a Diffusers Direct Upstream PyPI review may be shown, but `approval_ready=false` / `installable=false`, and the approval API rejects approval before consuming the one-time decision. Desktop displays the explicit reason and keeps the Install Diffusers control disabled. This prevents a user-facing Install action from consuming consent and then failing at the native hard gate.

Do not flip the Backend constant or Swift `workerExecutionEnabled` independently. Both may be enabled only after live signed Helper/Worker XPC execution, effective sandbox inheritance, network denial, workspace confinement, and real macOS installation/recovery acceptance pass.

Backend gate and regression: `0881530987aaf1020239310291a60b52982b9fdb`. Desktop gate and widget regression: `fa59ed8a4c1ef40d6334c5f5344c35cadd825795`. Local validation pending.

---

## 2026-12-04 — Diffusers Direct PyPI → XPC Worker → Installer handoff (SOURCE + FOCUSED BACKEND VALIDATION PASS; LIVE ACCEPTANCE BLOCKED)

The primary in-app Diffusers Install workflow follows official PyPI → exact wheel download/size/SHA-256 verification → signed XPC Worker fixed Create/Install/Validate sequence → manifest-verified Runtime-output handoff → Installer-owned private staging → existing atomic inactive Registry publication. The consent provider passes the collected Worker output to `RuntimeManifestV2Installer.install_diffusers_wheelhouse_runtime_output()`; the Installer revalidates and copies the manifest-bound tree before publication. XPC transfer compares copied wheel bytes with the exact reviewed release inventory before any Worker package command. The separate `offline_bundle` import remains distinct.

Developer-reported focused Backend validation: the consent provider, consent workflow and Diffusers Runtime Installer pytest selection passed **86 tests**, with **1 non-failing AnyIO deprecation warning** and **4 subtests passed**. Exact command and scope are recorded in [Validation Log](history/VALIDATION_LOG.md).

The Worker is pinned to CPython 3.14.10; Direct PyPI acquisition is therefore limited to CPython 3.14. PyPI metadata digests do not prove publisher identity; UI and Registry retain `publisher_identity_verified=false` / `signed_candidate_bound=false`. Keep Swift `workerExecutionEnabled=false` and Backend `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED=false` until live signed macOS XPC execution, effective sandbox/network denial, workspace confinement and real installation/recovery acceptance pass. Focused source/tests do not prove a real installation, activation, readiness or MPS inference.

Local validation evidence and limitations are in the Diffusers implementation plan and Validation Log.
---

## 2026-12-04 — ChatGPT DOM image capture correction (VALIDATION PENDING)

Corrected the image geometry check to use connected Provider DOM elements, expanded ChatGPT response selection to the full assistant turn, and bounded the presentation HTML snapshot at 256 KiB. Response-source diagnostics now distinguish rendered DOM from network text. See [Desktop architecture](desktop/DESKTOP_ARCHITECTURE.md) and [Validation Log](history/VALIDATION_LOG.md). Local and live validation remain pending.

---

## 2026-12-04 — ADR-080 CU-I.1 focused local validation checkpoint

Developer-reported macOS evidence: the focused CU-I.1 pytest selection passed **101 tests with 1 warning**; targeted compileall completed without errors; and targeted Ruff reported **All checks passed!** after Ruff's automatic import-spacing correction. The exact whitespace-only correction is synchronized to `main`. Pytest and compileall were run immediately before that final whitespace-only correction and have not been rerun on the corrected commit. This is focused validation only; full Backend and live Provider acceptance remain open. Structured-output and mediator routes remain unimplemented/disabled. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-04 — Desktop Chat response image preservation (VALIDATION PENDING)

The ChatGPT WebView bridge now preserves inline images from the stable, request-correlated rendered assistant DOM for response-only Chat/Question interactions. It uses bounded HTML and image validation, keeps source order/placement, and falls back to the existing SSE/text response when no eligible image is present. Request Lifecycle and execution behavior are unchanged. Implementation details: [Desktop architecture](desktop/DESKTOP_ARCHITECTURE.md); validation evidence: [Validation Log](history/VALIDATION_LOG.md). Local validation and live Provider smoke test remain pending.

---

**Main-branch synchronization:** the contract and test files were re-added/verified on current `main` after an intervening main update removed the earlier file paths. Current source commit: `a6e31b7deadcce3bb1a613856cf68ccb2eed9177`; current test commit: `3bb0b92366c4dadca892e034754344bd01fadc55`. Both exact paths were fetched successfully from `main`. This synchronization does not change the validation status above.

## 2026-12-04 — ADR-080 CU-I.1 canonical Tool intent provenance contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `provider_tool_intent.py` and focused contract tests. The versioned envelope wraps the existing immutable `ProviderToolCall` without changing its v1 wire contract. It requires origin (`native_provider`, `structured_output`, or `mediator`), Request/Session/revision, primary Provider/Model/fingerprint, active iteration/interaction, original task-prompt digest, bounded projection digest, and exact Tool schema version/digest. Mediator origin additionally requires separately bound Provider/Model/fingerprint and configuration revision; non-mediator origins reject mediator fields. `assert_matches` checks the envelope against a trusted active Session snapshot and independently supplied expected digests/schema identity. This is a contract primitive only: it does not dispatch, authorize, execute, or yet replace the existing native ingress call path. Existing Session event/replay schema and ProviderToolCall v1 remain unchanged; pre-CU-I sessions are not upgraded implicitly. CU-I.2+ must compose this envelope into the route/ingress path before any non-native compatibility route is enabled.

**Validation:** source and test files committed to `main`; no local Python tests, Ruff, formatting or compile checks were run in this environment. Validation is PENDING and no PASS is claimed.

---

CU-I.1 اکنون دارای قرارداد source-implemented برای envelope نسخه‌دار Tool Intent و provenance است. این primitive قرارداد ProviderToolCall v1 را به‌صورت additive می‌پوشاند و origin، Request/Session/revision، هویت primary، interaction، هر دو digest وظیفه و هویت دقیق schema ابزار را bind می‌کند؛ mediator-origin هویت و revision پیکربندی جداگانه می‌خواهد. این تغییر هنوز به ingress متصل نشده و structured-output/mediator فعال نیست. تست محلی و lint/compile در انتظار اجرای توسعه‌دهنده است؛ PASS ادعا نمی‌شود.

---

## 2026-12-04 — ADR-080 CU-I.0 design contract frozen (DOCUMENTATION ONLY)

CU-I.0 is design-complete and recorded in `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`: native → strict structured output → explicit mediator → fail closed; both original Request prompt/task digest and bounded projection digest are mandatory; mediator identity/configuration is separately bound; mediator use is bounded to one call/one intent, 8,192 input bytes, 2,048 output tokens, min(15s, remaining Request deadline), zero automatic retries and cancellation/late-result discard. CU-A through CU-H and the existing trusted execution path are preserved. No runtime code or authority changed; CU-I.1 remains pending.

---

## 2026-12-04 — Web Provider response image rendering (SOURCE COMMITTED; VALIDATION PENDING)

Desktop Chat now renders every URL-backed image found in provider-owned Markdown, safe HTML and AsyncImage src response content in its original transcript order. Numeric image width/height attributes are retained and passed to the image widget; aspect ratio is preserved. Flutter fetches image bytes at display time. This is a presentation-only change: WebView capture, provider response envelope, Backend ingress, Request Lifecycle, request identity and Chat message persistence are unchanged. No Chat Asset persistence is introduced. Focused regression source is committed; local formatter, analyzer, Flutter tests and live Web Provider smoke test remain pending. See docs/desktop/DESKTOP_ARCHITECTURE.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-04 — ADR-080 CU-I model-agnostic Tool Calling plan (PLANNED; NOT IMPLEMENTED)

A planning-only CU-I batch contract is recorded at `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`. It defines native Tool Calling → strict structured output → explicit optional mediator → fail-closed routing, reuses existing Provider Tool/Session/admission/consumer/approval/continuation infrastructure, and prohibits parallel dispatchers, free-text extraction, silent fallback and mediator execution authority. No runtime source changed; CU-I implementation and CU-H/live acceptance remain open.

---

## 2026-12-04 — Provider Tool focused test corrections (LOCAL VALIDATION PENDING)

Corrected three test-only issues reported in the focused Provider Tool/API Vision pytest run: canonical ProviderToolCall argument projection, Provider-specific Session fingerprint fixtures, and HTTPX request-body decoding. Production behavior and Computer Use capability/security boundaries were not changed. The corrections and exact commits are recorded in `docs/history/VALIDATION_LOG.md`. The developer must rerun the same 107-test focused selection against current `main`; no post-fix PASS is claimed.

## 2026-12-04 — Batch 3 focused local validation update

Developer-reported local validation passes for the focused Diffusers offline Installer/verifier/sandbox tests (33 pytest cases), the XPC wheel-staging adapter tests (9 unittest cases), and the macOS Runner workspace XCTest (`TEST SUCCEEDED`). The output-manifest/chunk, manifest decoder and symlink/hardlink inventory regressions passed. The pytest run emitted two non-fatal warnings. See `docs/history/VALIDATION_LOG.md` for exact commands, result bundle and scope limitations.

This does not close Batch 3: signed Helper-to-Backend Runtime output transfer, validation/copy into Installer-owned staging, existing Installer transaction integration, effective sandbox/network denial and real offline install remain outstanding. Keep Worker execution and Registry publication disabled.

## 2026-12-04 — Computer Use model/provider eligibility expansion (SOURCE COMMITTED; VALIDATION PENDING)

Computer Use model eligibility is now protocol-scoped rather than model-name allowlisted. Backend Tool adapters cover API OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent, and Local Ollama Chat. The exact selected model ID remains bound to its Provider and Request/Session. A text-generation-capable Provider is required; Vision-specialty models qualify when they also support text generation. API visual inference additionally requires the Provider's vision or image-input capability; Local Ollama retains a live Vision probe.

The Backend-owned Task Tool Registry is the maximum Tool ceiling when no exact model-keyed declaration exists. An exact model declaration may narrow but cannot expand it. The application-only Tool Registry, CU-F exclusion, user approval, Backend Action admission, independent verification, and Launch/Focus Action catalogue are unchanged.

Local GGUF and WebView remain unsupported by the Backend Computer Use Tool transport. The Gemma GGUF mmproj sidecar is not itself a runnable model or Tool adapter.

Validation of this revision is pending; earlier user-run Flutter tests predate these source changes. See the latest Computer Use entry in VALIDATION_LOG.md and COMPUTER_USE_SESSION_CONTRACT.md.

## 2026-12-04 — Gemma GGUF projector pairing correction (DEVELOPER VALIDATION PENDING)

Current source/test correction commits: `907b9bad7b4e7afb8782a28d55d39cbe4daf9b21`, `8d0200402036ba9e339c8b0e5fb3f3832e8da84c`, `e9b398c507a79d6f839fc99eb0b63c29e5a96b0a`, and `542f6cc182df9b21a22bc9326194f7a9a2a566bb`.

Fixed Local Provider discovery so package membership remains a required constraint and generic projector filenames can be matched safely by an exact parameter-size marker. For `mmproj-model-f16-4B.gguf`, only a 4B main model is compatible through this fallback; a different size or unknown size fails closed. Existing model-family matching remains preferred for named projectors. The sidecar remains non-runnable and is not exposed as a standalone chat Provider. Added focused regressions using `gemma-3-4b-it-q4_0.gguf` and `mmproj-model-f16-4B.gguf`, including a mismatched-size rejection.

**Validation:** source/test changes committed; no Flutter test, Dart formatter/analyzer or live Gemma Vision inference has been run for this revision. Developer-local focused validation is required. No runtime capability or Computer Use permission was widened.

---

---

## 2026-12-04 — Desktop local Ollama provider-ID compile correction (LOCAL VALIDATION PENDING)

Current `main` source commit: `5344022c798bd1c3723ff6de6e265e0a2a4d7ac2`.

Fixed the macOS Flutter compile blocker reported by the developer: `AgentShell` passed `_localOllamaProviderIds` to `AgentHome` without defining that getter. The getter is now derived from the already-loaded enabled provider definitions and includes only providers whose type is `local`, configuration `model_kind` is exactly `ollama`, and ID is a non-empty string. GGUF and API providers are excluded. This is a presentation/capability-classification fix only; no Provider authorization, Tool catalogue, Action catalogue, or Computer Use execution boundary was widened.

**Validation:** no local Flutter command has been run against this commit in the repository environment. The developer must rerun `cd desktop && flutter run -d macos` locally. Treat the compile fix as source-committed / validation pending; do not infer a successful build or app launch. ADR-080/CU-H and macOS runtime acceptance remain open.

---

## 2026-12-03 — COC-001 T4 outbound verification active-state correction (VALIDATION PENDING)

Fixed a stale-closure defect in the Desktop Fetch/XHR outbound prompt observer: each inspection now resolves prompt, Provider host, Request ID and fresh-thread generation from the active request probe state, including after asynchronous body reads. Added multi-turn correlation regression coverage. Exact prompt proof, same-origin POST requirement, generation binding and fail-closed behavior remain unchanged. Developer-local formatter/Flutter validation and authenticated ChatGPT retest are pending; T4 and overall COC-001 acceptance remain OPEN. See docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md and docs/history/VALIDATION_LOG.md.

---
## 2026-12-03 — Final ADR-080 Computer Use Task runtime scope (VALIDATION PENDING)

Current `main` baseline: `07c2db4969f78c93d388d2422a414bb702f0f532`.

The canonical Desktop entry point now routes both eligible Local Ollama and API Computer Use through TaskService/TaskRunner. Desktop no longer uses the legacy inference-only Session/Operation creation path for either provider type. It polls `awaiting_computer_use` as a non-terminal state and keeps the exact Request active while the approval/action UI is available.

TaskRunner derives a TaskPostconditionManifest only for exact, supported, simple application directives when explicit postconditions are omitted: launch → `application_running`; focus/observation → `application_focused`. Compound tasks such as launch-and-type are rejected for inference of a weaker success condition. Unsupported or ambiguous targets remain unverifiable.

The production AgentContainer Tool Registry defaults to application-only and explicitly excludes Workspace inspect/read/propose/execute/test Tools. Desktop provider selection requires a text-capable Provider on a reviewed protocol adapter. An exact-model capability declaration is optional and can only narrow the Backend-owned Task Tool Registry ceiling; generic Vision capability without text generation is not sufficient. Its trusted consumer composes only `observe_application`; `propose_operation` remains the reserved OperationCoordinator path. CU-F is not enabled. The allowed application Action catalogue remains Launch/Focus only.



Observation Task manifests now explicitly declare `required_tool=observe_application`. Only those Tasks require a durable successful AX Tool event bound to the exact manifest target and non-empty evidence refs; Backend then independently re-captures and verifies focus. Focus-only Tasks do not authorize reading application content. This gate is implemented but not yet validated.
Focused regressions were added for application intent, target authorization, observation Tool schema/continuation, TaskRunner admission, CU-F exclusion and approval-waiting polling. **None of these new changes has been locally validated yet.** Earlier 1,164 pytest passes and compileall success predate this revision. Do not mark CU-H/ADR-080 PASS.

Next step: pull this exact `main` revision and run only the focused Backend regression modules plus `flutter test test/services/task_service_test.dart` and targeted Dart analysis. After those pass, execute the controlled macOS TextEdit AX observation and Launch/Focus approval scenarios. No broad suite, global Ruff auto-fix, screenshot, click, typing or Workspace mutation is needed for this next step.

---

## 2026-12-03 — Canonical Task Tool registry narrowed to CU-C/CU-D (VALIDATION PENDING)

Current `main` baseline: `b8556f22533cd80d06519fb75a8aabc3bf8008fc`.

Final scope correction in this batch: the production AgentContainer now builds the Task Provider Tool Registry with Workspace tools and Workspace tests excluded. Its trusted consumer composes only `observe_application`; `propose_operation` remains the reserved OperationCoordinator path. Workspace inspect/read/propose/execute/test Tools are not advertised or dispatched by the canonical Computer Use Task runtime. The separate CU-F implementation remains untouched and disabled.

Desktop Computer Use for both eligible Local Ollama and API providers now queues through TaskService/TaskRunner. The backend derives a verified TaskPostconditionManifest only for exact supported simple application directives when the caller supplies none: launch → running; focus/observation → focused. Compound tasks such as launch-and-type do not receive a weaker application-running manifest and remain unverifiable. Observation target authorization is rechecked against the exact Request prompt digest.

Source changes include the read-only AX Tool/handler, same-Provider continuation, TaskRunner app-intent manifest derivation, Desktop Task/Session routing, approval-waiting polling support and CU-F Tool exclusion. Focused regression tests were added, but **validation has not been run on this revision**. Prior 1,164 pytest passes and compileall success predate these changes. Do not mark ADR-080/CU-H PASS.

Next validation is intentionally narrow: the five focused Backend test modules covering application intent, observation result/authorization, Provider Tool schema/interaction and TaskRunner admission; then the single Desktop TaskService test file and Dart analysis for changed Desktop files. After that, run the controlled macOS AX and approved Launch/Focus scenarios. No broad suite, global Ruff auto-fix, screenshot, click, typing or Workspace mutation is required for this next step.

---

## 2026-12-03 — ADR-080 API Computer Use path aligned to Task/Session/Provider Tools (VALIDATION PENDING)

Current `main` baseline: `82a99360f038f90943df44cf3917680d9846d773`.

Additional source changes after the CU-C AX Tool slice:
- Desktop API Computer Use now queues through `TaskService.queueTask(computerUseEnabled: true)`; it no longer creates an inference-only Session or asks Desktop to manufacture the initial Operation. It polls the canonical Task Request and loads pending Operations while the Request is `awaiting_computer_use`.
- `TaskService` now accepts `awaiting_computer_use` as a known, non-terminal Request status, so polling does not discard the approval phase.
- TaskRunner derives a TaskPostconditionManifest only when no explicit postconditions were supplied and the exact user task matches a closed Backend application-intent rule. Launch maps to `application_running`; explicit focus/observation maps to `application_focused`; app names resolve through a closed Backend bundle-ID mapping. Unsupported/ambiguous app names remain unverifiable.
- Added focused regression source for app-intent mapping, Task manifest derivation and approval-waiting status polling. CU-H/architecture/Session contract docs updated.

**Validation NOT RUN on this new source revision.** Previously reported 1,164 pytest passes and compileall success predate the current code changes. Do not reuse them as evidence. Broad Ruff previously failed and is not the next priority. Run only the focused Python tests for application intent, observation target authorization/result, Provider Tool definitions/interaction lifecycle and TaskRunner Session admission; run the focused Desktop TaskService test and Dart analysis for the changed files. Do not run the broad suite or global auto-fix.

After focused checks pass, practical macOS acceptance should use an API Provider/model supported by the Backend Tool adapter (e.g. the currently UI-eligible OpenAI Chat Completions model). For observation, open TextEdit with harmless sample text and make it the frontmost app, then submit the exact supported directive `Observe the visible UI text in TextEdit.` This tests AX observation and same-Provider continuation without granting mutation. Separately test `Open TextEdit`, review and approve its Operation, then confirm independent Backend verification and Task completion. No live acceptance is claimed yet. CU-F Workspace mutation, CLICK, TYPE_TEXT and screenshot capture remain disabled/not enabled by this batch.

See `docs/computer-use/CU-H_FULL_RUNTIME_ACCEPTANCE.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md` and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-12-03 — T4 source-integrity repair (LOCAL VALIDATION PENDING)

Current main adapter source was found malformed (truncated ChatGPT route regex and duplicate adapter/profile/method declarations), despite an earlier source-integrity note. Rebuilt it from the last known compiling source revision, preserved exact outbound request-body and exact visible-user-turn proof, and reapplied a bounded ChatGPT-only /c/{id} route transition after same-origin POST + exact prompt verification. The route is bound to the active Request ID/generation and only one root-to-conversation transition is accepted. Regression coverage includes the 128-character ID limit. Static source inspection only; focused macOS Flutter tests/format/analyzer and live Provider acceptance remain PENDING. The previous 63-test PASS does not apply to this revision.

---

## 2026-12-03 — ADR-080 CU-C AX observation Tool and same-Provider continuation source update (VALIDATION PENDING)

Implemented on `main`:
- Added `ObservationTargetAuthorizationResolver`. It validates the exact active Request and revalidates the Backend TaskPostconditionManifest against the stored Task prompt digest. Provider arguments cannot create or widen the application allowlist.
- Registered `observe_application` as a closed read-only Tool with exactly one `application_id` argument.
- Added `ObservationToolHandler` and composed it into AgentContainer's trusted Provider Tool consumer. It captures a fresh bounded macOS AX snapshot under the Request ProcessManager identity and returns only the existing assembler's bounded `untrusted_observation` projection; no screenshot or media bytes are sent.
- RequestWorker now handles successful read-only observation results by closing the exact interaction, opening a new bounded Session iteration and returning the observation projection to the same bound Provider. It does not rerun Task intake, switch Provider, grant Action authority or bypass `propose_operation` approval.
- Added focused regression source for target authorization, schema restrictions and RequestWorker observation continuation. Updated CU-H, architecture and Session contract docs. CU-F Workspace mutation configuration was not changed.

Key source commits: `db1741fab454cbbe16633395d2f82fee4bc1d9cd`, `e7847db763eefc2b904e740716050101a1e8c270`, `b9d6b437afea70014e74d5c9e59ae7b44c7afee7`, `24fa9b58b8991c66d10cab14064a01919ec7bb59`, `446c95d2aa809e95b904753dc7daf959e82788d5`, `2d9b3b49c80e0f137df177386b26216f3c7728ed`.

**Validation NOT RUN on this new source revision.** The earlier developer-reported 1,164 pytest passes and compileall success predate these commits and do not validate this change. The earlier broad Ruff failure also remains separate. Do not mark CU-C, CU-H or ADR-080 PASS. Next run only the focused observation/Provider-interaction regressions, then test a real macOS AX observation and the approved Launch/Focus flow. Missing or unverifiable TaskPostconditionManifest intentionally denies observation. No screenshot, click, typing or Workspace mutation capability was enabled.

See `docs/computer-use/CU-H_FULL_RUNTIME_ACCEPTANCE.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md` and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-12-03 — COC-001 T4 ChatGPT conversation-route binding update (VALIDATION PENDING)

The live ChatGPT retest reached the terminal fresh-thread generation gate but failed with `provider_fresh_thread_generation_mismatch`. Source review found a route-lifecycle mismatch: freshness is established on `/`, while ChatGPT can move to `/c/{conversation-id}` after the first message. The response-time proof now permits only that bounded ChatGPT route shape after exact outbound prompt verification and binds the one-way route transition to the active Request ID/generation. Subsequent route changes remain rejected; other Providers retain exact canonical-path enforcement. Regression source was added. Developer-local Flutter validation and authenticated ChatGPT retest are pending; T4 live acceptance remains OPEN.

---

## 2026-12-03 — COC-001 T4 outbound verification source update (VALIDATION PENDING)

T4 outbound prompt verification now accepts either the existing exact same-origin request-body proof or a narrowly bounded exact visible user-turn proof combined with an observed same-origin POST. Both paths remain bound to the active Request ID and fresh-thread generation. Prompt comparison occurs inside the WebView only; no prompt text or raw payload is logged. Regression source covers the accepted proof-source allowlist. Developer-local Flutter validation and authenticated ChatGPT retest are pending; T4 live acceptance remains OPEN. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — ADR-080 CU-H H0 current-main refresh (BLOCKED)

H0 source/readiness review refreshed against `main` HEAD `4a479a78084a41afc5f033199bc19f58a70842d3`. CU-C `observe_application` remains unregistered pending trusted Backend target authorization; CU-E latest-main local validation is not established; CU-F production Workspace mutation remains disabled; CU-G live API Vision/Ollama/WebView acceptance remains open. The T4 diagnostic source integrity correction is present, but its Flutter tests/analyzer have not been rerun. Current Offline Runtime/XPC and RunnerTests changes require fresh local XCTest. No local tests or macOS/Provider runtime checks were run. H0 remains IN PROGRESS/BLOCKED; H1/H2 NOT STARTED; H3/H4 LOCKED; no ADR-080/CU-H PASS is claimed.

---

## 2026-12-03 — COC-001 T4 diagnostic follow-up

The initial authenticated ChatGPT live attempt was rejected before outbound prompt verification with `provider_fresh_thread_contaminated`. Sanitized fresh-thread rejection diagnostics have been added to expose only safe route metadata, turn counts and composer state; no prompt/composer contents or credentials are logged. Diagnostic regression tests are committed but await developer-local execution. The first live retest remains pending and T4 live acceptance is still OPEN.


## 2026-12-03 — ADR-080 CU-H acceptance scope registered (H0 BLOCKED)

The final operational acceptance contract is now `docs/computer-use/CU-H_FULL_RUNTIME_ACCEPTANCE.md`. It separates H0 baseline/source readiness, H1 local regression, H2 macOS/Provider runtime readiness, H3 full Task E2E and H4 failure/security/recovery. The document is registered on `main` at scope commit `b388b6741b3eb7d4666b8ccd9e017e8c32aa0ec4`, reviewed against baseline `88f2eb775fbb7de4e90a53a92845469615e00ae9`.

Current source review is not a PASS: CU-C's observation Tool is not registered, CU-E validation on latest main is not established, CU-F Workspace execution remains disabled, and CU-G live runtime acceptance remains open. Local macOS checkout, TCC and Provider evidence must be supplied by the developer. H0 is IN PROGRESS/BLOCKED; H3/H4 remain locked.

---

## 2026-12-03 — Batch 3 private Worker workspace staging source update

The native XPC stage verification now copies the exact verified App Group wheel inventory into a new private XPC Service TMPDIR workspace. Copying is descriptor-relative/no-follow, bounded, and verifies source and destination SHA-256 plus file ownership/type/link-count/mode/size. The workspace includes private `wheels/`, `tmp/`, and `home/` directories and an exact-request owner marker; discard removes only the matching workspace. Aggregate wheelhouse size is capped at 2 GiB. RunnerTests regression source covers copy, cleanup, symlink rejection, owner-marker mismatch retention and aggregate-size rejection.

This is staging only: Worker command dispatch, create → install → validate sequence enforcement, Runtime output transfer, effective sandbox/network-confinement acceptance and managed Installer integration remain open. The previous 63/63 Runner XCTest PASS predates this slice; local macOS build/XCTest revalidation is pending. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; Worker package execution and Registry publication remain disabled. Details: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — COC-001 T4 focused Flutter validation update

T4's focused developer-local Flutter regression suite now passes: **63 tests** across the fresh-thread adapter, WebView bridge and AI WebView manager tests. The two compile errors from the initial test attempt were corrected. `flutter analyze` reported 141 info-level diagnostics; the supplied output contained no warning/error severity diagnostics, but its process exit code was not supplied, so analyzer is not recorded as a clean PASS. Authenticated live WebView acceptance across the five cloud Providers and overall COC-001 acceptance remain OPEN. Details: `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — COC-001 progress update

T3 Context Projection is source-implemented and its focused developer-local validation is PASS (12 Backend unittest modules, 150 tests; targeted Ruff clean; compileall and `git diff --check` clean). T4 WebView Provider Isolation is now implemented in source on `main`: each of the five supported cloud WebView Providers is navigated to a canonical new-thread route for each Backend Request; an empty-surface proof and exact same-origin outbound prompt-body check are required; response/SSE/DOM/media capture is fenced by Request ID and fresh-thread generation. Unsupported or unprovable states fail closed. T4 Flutter validation, `flutter analyze`, authenticated macOS live WebView acceptance and overall COC-001 acceptance remain pending. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — Batch 3 Worker execution core source committed; local validation pending

The Worker now contains a bounded fixed-command execution core for venv creation, declared-wheel-only offline pip installation and environment validation. It uses pinned managed CPython, verifies the Team-bound XPC Service parent and sandbox entitlements, rechecks wheel digests, and launches no-shell subprocesses with deadline/cancellation/output limits. RunnerTests source covers the command plans and workspace/path rejection. This code is not yet exposed through XPC; Service dispatch, private workspace staging, Runtime output transfer and Installer integration remain next. No macOS Xcode/XCTest validation has been run after these changes. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and Registry publication remain disabled. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`, `docs/history/VALIDATION_LOG.md` and the implementation plan.

---

## 2026-12-03 — COC-001 T3 regression-test alignment correction (TEST FIX COMMITTED; LOCAL VALIDATION PENDING)

The developer's focused macOS run reported 150 tests with 1 failure and 3 errors, plus two Ruff I001 findings. Review traced the reported failures to stale regression fixtures/assertions rather than evidence of a production context-projection defect: the multi-Provider FakeContext omitted the ContextTracker.add_decision capability; the standalone CHAT/QUESTION response-only test still expected Project-owned mutation despite COC-001's Conversation owner and transient-context policy; and the Conversation response bridge assertion expected a synthetic request ID although the canonical Request identity must remain unchanged. Updated those regression fixtures/assertions and corrected the two import-order findings. No production authorization, memory ownership, provider dispatch, Action execution, or Request lifecycle behavior was relaxed or changed.

The developer-reported compileall and git diff --check completed without reported errors on the pre-correction tree. Post-correction local unittest, Ruff, compileall and diff-check remain PENDING. No T3 validation PASS is claimed; rerun the exact T3 command set after pulling this commit.

---

## 2026-12-03 — Batch 3 focused Python validation refreshed

Developer-reported local macOS evidence: focused offline-installer/sandbox/XPC-stage unittest selection **36/36 PASS**; targeted compileall **PASS**; targeted Ruff **PASS** after the two subsequent import-only commits. The unittest and compileall runs predate only those formatting/import-order changes. This closes focused Python validation for the affected files, not platform isolation or real-install acceptance. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled. Details: `docs/history/VALIDATION_LOG.md` and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-03 — COC-001 T3 Context Projection source implementation

Implemented the Backend context projection boundary on main. MemoryContextProjection now selects context by persisted MemoryOwnerScope: only response-only CHAT/QUESTION turns in Conversation scope receive the bounded transcript from the exact ConversationStore ID; TASK/PROJECT intents do not inherit Chat history; Project scope resolves only the exact ProjectContext; Conversation/Ephemeral execution metadata is transient. RequestWorker forwards the persisted typed owner to ExecutionEngine, which rejects owner/project/persistence mismatches. The projected provider prompt remains transient and separate from the original Request prompt, routing/capability selection, event metadata and response envelope. Response-only single/multi-Provider paths share the same owner scope; Project telemetry cannot fall back to a global default Project.

Source and regression details: docs/history/COC-001_T3_CONTEXT_PROJECTION.md. Developer-local unittest, Ruff, compileall and diff-check are PENDING; no T3 validation PASS is claimed. T2 remains locally validated. Next gate: run the exact T3 commands in docs/history/COC-001_T3_CONTEXT_PROJECTION.md. T4 WebView fresh-thread isolation remains separate.

---

## 2026-12-03 — Batch 3 Seatbelt Homebrew executable-path follow-up

The developer's latest macOS run passed 33/34 focused unittest cases; the remaining failure is the Seatbelt host/staging Python venv bootstrap. The Seatbelt log identifies denial of Homebrew's intermediate formula `bin/python` symlink metadata. A narrowly scoped source/test correction now admits only that exact symlink after resolving it to the verified base executable and uses `-S --without-pip` for the interpreter-only smoke test. The developer-reported pre-fix Ruff I001 import issue was corrected on main; compileall passed. Post-fix local unittest/Ruff/compile validation is pending. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled. Evidence: `docs/history/VALIDATION_LOG.md`; implementation boundary: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-03 — ADR-080 CU-G live acceptance package and vision-boundary documentation sync

Added `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md` with bounded positive/negative runtime checks for exact API Vision disclosure, Local Ollama live probe and dispatch authorization, and WebView's text-only/no-hidden-Tool boundary. Synchronized the normative Computer Use Session Contract, Computer Use architecture overview, ADR-080 status, and System Architecture / Ordinary Chat attachment boundary wording. Focused local validation remains PASS (31 tests, Ruff clean, compileall clean); live API/Ollama/WebView acceptance remains OPEN and must be performed on the configured macOS runtime. No Provider capability, consent, Tool, Action or Workspace authority was expanded.

---

## 2026-12-03 — COC-001 T2 focused validation completed

COC-001 T2 Owner Scope Admission source implementation and its scoped local validation are complete. Developer-reported macOS evidence: six focused Backend unittest modules passed (89/89); targeted Ruff passed; `python -m compileall -q agent api tests` completed without errors. This closes T2's scoped validation gate only; it is not full Backend, Flutter/Desktop, live WebView or overall COC-001 acceptance. T3 — Context Projection Enforcement — is next. Detailed evidence: docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-03 — ADR-080 CU-G focused validation PASS after Ollama pre-authorization regression correction

Developer-reported local macOS validation from the Backend virtual environment: the four-module CU-G pytest selection completed with **31 passed, 1 warning, 22 subtests passed** in 0.26s; targeted Ruff over all eight CU-G source/test files reported **All checks passed!**; targeted compileall over the same eight files completed without errors. The sole warning is AnyIO's non-failing `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias.

The regression correction in commit `36d5429085d513b9422f68ad05092e1cbce21120` now asserts that no HTTP client is constructed when the required pre-image-send authorization callback is absent. This matches the existing production fail-fast behavior; no production authorization boundary was changed. Focused CU-G pytest/Ruff/compile validation is PASS. Live API/Ollama/WebView runtime acceptance remains open; this is not a full Backend or E2E validation.

## 2026-12-03 — COC-001 T2 feedback recovery and Ruff corrections (HISTORICAL; VALIDATION LATER PASSED)

Extended the corrective batch after reviewing the developer's exact 89-test/Ruff output. Feedback-ledger validation now rejects custom event/payload mappings as malformed ledger data while allowing feedback dictionary subclasses to reach the intended validation/projection fail-closed boundaries. Recovery inspects dictionary-subclass Request snapshots inside its guarded per-candidate path; regression fixtures now include the required approval digest and Session revision, and isolate terminalization-adapter failure from feedback-schema validation. The capability-failure test now mocks the decomposer method correctly. Ruff findings addressed in the reported scope: three justified broad-exception suppressions at fail-closed boundaries, `RuntimeError` → `TypeError` for a non-callable admission capability, import ordering, and two combined context-manager statements. Commits: `6ef6a6596986ca8531426483bb4a148dde59ace4`, `085e8e2b365556ebc00f0cedf82c3c88a4e5ab66`, `7f85cb8027dc494b63415263b087654f1358d670`, `c43511fe109f172aa47f5fbbe72a37077bfe38a9`, `a2a62f792c74876350a315c72fd39ac749548b6e`, `c345278f52549aed073a1377233b216c8b620232`. No owner-scope contract or Action execution boundary changed. At the time of this corrective batch, the final local rerun was still pending. The subsequent developer-reported 89-test/Ruff/compileall PASS supersedes that status; see docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md and docs/history/VALIDATION_LOG.md.

## 2026-12-03 — ADR-080 CU-G Local Ollama bounded response streaming (SOURCE + REGRESSION; FOCUSED LOCAL VALIDATION PASS)

Both Local Ollama `/api/show` capability-probe responses and `/api/generate` inference responses are now read via HTTPX streaming with an 8 MiB decoded-body ceiling. Oversized responses fail with `response_too_large` before the complete response is buffered; the capability-probe regression also proves that image-send authorization is not invoked after an oversized probe. Source commit: `f748863c799e9277f6351770800f53d1ec2537da`; regression commits: `2e1c085850858445aab085dfe6ae278bf9585ded`, `7ea2e3d04dfa7b6ab7a4457d11e665abd5ba0cc0`, `670cb314d89d11601c1140f3e6dbda2ffdfd8c36`. Developer-reported focused validation passed: four-module pytest 31 passed / 1 warning / 22 subtests, targeted Ruff over eight CU-G files clean, and targeted compileall over the same files clean. The warning is the non-failing AnyIO/PytestRemovedIn10Warning. Live Ollama/API/WebView acceptance remains open.

## 2026-12-03 — COC-001 T2 feedback recovery corrective source fixes (HISTORICAL; VALIDATION LATER PASSED)

Corrected two confirmed issues on `main`: the live feedback-resume path now classifies a non-canonical event-ledger container as `COMPUTER_USE_FEEDBACK_EVENT_LEDGER_INVALID` (rather than an entry-read failure), and the capability-failure regression now installs an explicit `Mock` for the decomposer method before configuring its exception. Commits: `0fe471118c9f2ebb2ddf3a1f232fd5cd16aca954`, `43de29d6a00d28461497d650332a2efd6d247668`. No COC-001 owner-scope semantics or Action execution boundaries changed. At the time of this corrective-source entry, local validation had not yet been rerun. The subsequent developer-reported focused validation PASS supersedes that status; see docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md.

## 2026-12-03 — ADR-080 CU-G API Vision focused validation refreshed

The API Vision HTTP client/stream context managers were combined to resolve Ruff SIM117. Source commit: `4b75ad4c88d446e54ec8382286d2a689a1154bf1` on `main`. Developer-reported local validation passed: targeted Ruff; the four-module CU-G pytest selection (30 passed, 22 subtests passed, one AnyIO/Pytest deprecation warning); and targeted compileall. This establishes focused local validation only. Live API/Ollama/WebView runtime acceptance remains open. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-12-03 — Batch 3 macOS sandbox regression follow-up (SOURCE FIX COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported focused validation ran 33 tests: 32 passed; the Seatbelt venv bootstrap test failed when Homebrew's /opt/homebrew/opt/python@3.14/bin/python3.14 alias was denied with "Operation not permitted". Ruff reported five XPC adapter findings; compileall passed. Commit fce11e9bee21640cf2738e417b7dce6ce3bb4bcd fixes Homebrew Cellar/opt alias resolution, closes the captured stderr pipe and corrects the Ruff findings; a regression covers the Homebrew alias layout. Post-fix local tests, Ruff and compileall are pending. This does not establish Seatbelt confinement/network denial or enable Worker execution/Registry publication. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — ADR-080 CU-G API Vision response bound (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Hardened `backend/agent/inference/api_vision.py` to stream Provider responses and reject decoded bodies above 8 MiB. Added an oversized-response regression. Provider/model allowlists, endpoint policy and execution authority are unchanged. Local validation is pending; no PASS is claimed. CU-G live API/Ollama/WebView evidence remains open.

## 2026-12-03 — COC-001 T2 Owner Scope Admission implemented in source (HISTORICAL; LOCAL VALIDATION LATER PASSED)

Added canonical `MemoryOwnerScope` (Conversation / Project / Ephemeral) and persisted it in Request state. Task API now rejects conflicting owner IDs, validates exact Conversation IDs and path-safe existing Project IDs, and resolves unscoped Tasks to Ephemeral. Provider Panel cloud sends are explicitly Ephemeral and no longer submit with `project_id="default"`. TaskRunner carries the exact owner through deferred identity checks; Project Resume Build remains Project-owned; RequestWorker sends only explicit Project IDs to durable ProjectContext and uses transient execution for Conversation/Ephemeral. Regression source covers scope serialization, API admission, Worker isolation and Provider Panel behavior.

Implementation details: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`. Source is committed on `main`; at the time of this entry Backend tests, Ruff and compileall were still pending. The later developer-reported 89-test, Ruff and compileall PASS is recorded in docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md and docs/history/VALIDATION_LOG.md. No existing Conversation or Project records were deleted, migrated or rewritten. T2 focused validation is complete; T3 context projection follows.

## 2026-12-03 — Batch 3 Managed Offline Runtime Installer boundary locked

The remaining Batch 3 implementation boundary is frozen in `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`: fixed Worker command dispatch for create-environment/install-wheels/validate-environment using pinned managed CPython; bounded, validated Runtime output transfer; enforceable macOS network/filesystem isolation and signed XPC peer identity; integration with the existing `RuntimeManifestV2Installer` transaction; and regression coverage for hostile input, cancellation, timeout, cleanup and active-Runtime preservation. Batch 3 excludes Desktop UI (Batch 4), target-Mac real-install acceptance (Batch 5), and MPS/model inference (Batch 6). Implementation and docs are owned on `main`; developer-local macOS evidence remains required for platform acceptance. Worker execution and Registry publication remain fail-closed until that evidence exists. Scope registration only; no implementation or validation PASS is claimed by this entry.

## 2026-12-03 — COC-001 T1 Scope Audit COMPLETE; T2 next

Completed source-level scope audit on main. The audit confirms that Main Chat ConversationStore ownership and dedicated Project-ID Resume Build paths are present, but cloud Provider Panel requests still submit without an owner and are routed with project_id="default"; RequestState has no canonical Project/Ephemeral owner scope; generic Task API has no project_id field; and generic WebView sends reuse the existing Provider page/thread. Exact call graphs, source locations, existing regression coverage and T2/T3/T4 inputs are recorded in `docs/history/COC-001_SCOPE_AUDIT.md`.

T1 was a read-only source audit and documentation update only. No application source code changed; no local tests, Flutter checks, static checks or live WebView validation were run. No PASS is claimed. Existing Conversation and Project records were not modified. Next: COC-001/T2 — Canonical memory-owner admission.


## 2026-12-03 — ADR-080 CU-G Provider Capability Matrix (SOURCE + REGRESSION COMMITTED; POST-FIX LOCAL VALIDATION PENDING)

Added the canonical Computer Use Provider capability matrix at `backend/agent/provider_capability_matrix.py`. Tool capability is now constrained by Provider class and the exact reviewed adapter pair: API supports the reviewed OpenAI Chat Completions and Ollama Chat pairs; Local supports only Ollama Chat; WebView and Custom expose no Tool adapter. API Vision uses the exact existing protocol/model allowlist; Local Ollama Vision is explicitly live-probe-only; Local GGUF and WebView remain text-only for Computer Use. The API Vision adapter now consumes the same canonical allowlist, and the trusted Tool profile resolver enforces the matrix before composing a profile. No Provider self-claim expands support; no fallback, Action authorization or Workspace execution authority is added.

Developer-reported local macOS validation passed the four focused unittest modules (**29/29**, 0 failures/errors). Targeted Ruff and compileall remain pending. This is focused unit-test evidence only; live API/Ollama/WebView runtime acceptance and CU-H/E2E acceptance are not implied. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-03 — Batch 3 managed CPython launch preflight

Worker readiness now additionally launches the fixed bundled `python3.14 --version` process and requires exact CPython 3.14.10 output, normal exit, bounded output and a one-second deadline with termination escalation. The probe uses fixed arguments/environment and does not execute package code. Added regression source for version drift, extra output and output-size bounds. A source-equivalent Swift 6.2.1 Linux harness passed valid/wrong-version/timeout cases; actual Worker/Runner target type-check, XCTest and macOS sandbox launch validation remain pending. Worker remains probe-only; `execution_enabled=false`; package execution, output transfer and Registry publication remain disabled. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — Batch 3 managed CPython ARM64 preflight hardening

The Worker readiness preflight now requires both the managed CPython interpreter and shared library to have a 64-bit little-endian ARM64 Mach-O header, read through no-follow descriptors. Regression source rejects wrong CPU types for either binary. A source-equivalent Swift 6.2.1 Linux smoke harness passed valid ARM64, wrong-architecture and symlink cases. Actual macOS/Xcode/Runner XCTest validation remains pending. Worker remains probe-only; `execution_enabled=false`; package execution, output transfer and Registry publication remain disabled. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — ADR-080 CU-F mutation guard focused validation PASS

Developer-reported post-pull validation on macOS, after fast-forwarding `main` to `52f1264b2d32c8169f7817de1b6af2028682ee3b`:

- `python -m unittest tests.test_process_manager tests.test_workspace_publication tests.test_filesystem_management tests.test_computer_use_workspace_tool_handlers`: **73 tests, OK** (2.018s).
- Targeted Ruff over `agent/process_manager.py`, `agent/filesystem.py`, `tests/test_process_manager.py`, and `tests/test_workspace_publication.py`: **All checks passed!**
- Targeted `python -m compileall -q` over the same four files: completed successfully with no output/errors.

This closes the previously pending focused validation for the CU-F ADR-080 mutation guard regression correction. It confirms the covered cancellation/admission, filesystem publication, and partial Action-batch regressions pass in the developer's local environment. Scope is limited to these four unittest modules and the listed lint/compile targets; it is not a full Backend suite, macOS app/XCTest, E2E, or production Workspace mutation acceptance. Production `execute_workspace_action` remains gated; no in-flight syscall interruption guarantee is added.

## 2026-12-03 — Worker readiness requires pinned managed CPython (SOURCE + REGRESSION; FULL VALIDATION PENDING)

The Worker probe now validates the exact app-bundled CPython 3.14.10 runtime layout and pinned Python Build Standalone provenance using no-follow filesystem checks and a bounded 4 KiB metadata read. Missing runtime, provenance drift, or symlinked runtime paths keep `worker_ready=false`. Source commits: `0eb47585511d12ae369bca809700f49bba19133d`, `edbb010ed84e077388a1d18137fde2fc5ee57475`, `516c7f63859ac473c2ad844111527d5241f21249`, `c7d0539d6f12718e6c3a94407276247a80d07bb9`; tests: `a920ca4fb9645804b169a277de620a6f2740daf4`, `0753b13c5882fd34e24d887394bd07a26daff8b2`. Standalone Swift helper smoke passed; full XCTest, Xcode/macOS and live XPC validation pending. Worker still accepts only the read-only protocol probe; `execution_enabled=false`; Installer/Registry gates remain closed.

## 2026-12-03 — CU-F per-syscall guard regression correction (SOURCE COMMITTED; POST-FIX LOCAL VALIDATION PENDING)

Corrected the initial Request mutation admission call to pass the ProcessManager instance required by the static guard helper. This was the root cause of callback admission failing with TypeError, which also prevented the partial Action-batch regression from creating its first directory. Bound loop-local descriptor/component and write-chunk values in filesystem syscall callbacks to satisfy Ruff B023 without changing syscall ordering. Invalid mutation-context manager types now raise TypeError; cancellation race tests catch the expected RuntimeError rather than a blind Exception.

Source commits: 8b000fc71ded0705d4b1afbd0f8098e387813442, 939172fcaec56b3ce589ad122c1ceab8e3f8349b, c962d69cce750a22a1104b70948b1259b12a7cfc, 3e1b09d68af38a49e6f38d80733a838f9316da98. Test cleanup commit: 3593630145df2a94df8af78733fce4d72964a7a2.

Developer's pre-fix local run: 73 tests with 3 failures and 2 errors; Ruff reported 7 findings (3 B023, 2 TRY004, 2 BLE001); compileall passed. Post-fix local unittest/Ruff/compileall have not yet been run. No PASS is claimed. Production Workspace mutation remains disabled; in-flight OS syscalls are not forcibly interrupted.
## 2026-12-03 — CU-F per-syscall cancellation/deadline admission (SOURCE + REGRESSION; VALIDATION PENDING)

Refined the Request mutation guard so the Action callback no longer holds the global ProcessManager lock. Each Workspace mutation/durability syscall now runs through run_current_mutation_step, which checks the Request cancellation tombstone and deadline and executes one syscall under the cancellation lock. Cancellation can be latched between syscalls; the next step is rejected. Added regressions for between-step cancellation, cancellation serialization against one syscall, and deadline expiry after admission. Local tests, Ruff and compileall are pending. A syscall already admitted may still block and is not forcibly interrupted; production Workspace mutation remains gated. See ADR-080 and COMPUTER_USE_SESSION_CONTRACT.md.

## 2026-12-03 — Strict Worker wheel descriptor decoding (SOURCE + REGRESSION COMMITTED; FULL VALIDATION PENDING)

The shared macOS Worker request decoder now rejects unknown or missing nested wheel descriptor fields and malformed non-object entries; exact keys are `filename`, `size_bytes`, and `sha256`. Commits: source `ca92226fd5d89cd0250df4390faf8370715f55ec`, Runner test `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`. Standalone Swift schema smoke harness passed. Full Runner XCTest, Xcode/macOS build, XPC execution lifecycle and confinement validation remain pending. Worker is still probe-only; `execution_enabled=false`; package execution and Registry publication remain gated.

## 2026-12-03 — XPC wheel-transfer deadline and basename hardening (FULL VALIDATION PENDING)

Corrected the wheel filename suffix expression and aligned the signed helper's actual subprocess deadline with the per-request timeout. Added regression source for cancellation after a partial wheel copy and per-request timeout. Source commit `162d05f69582e4d5779c03c9df2bdf0dcf2813ca`; test commit `73d473e0dda277e6e8fb0069269948d61d1a2e32`. Standalone regex smoke check passed; module compile, unittest and Ruff remain pending. Backend adapter remains unconnected to the Installer transaction; package execution/output transfer and Registry publication gates remain closed.

## 2026-12-03 — Diffusers offline XPC transfer cancellation source (LOCAL VALIDATION PENDING)

The Backend XPC wheel-transfer adapter now checks cancellation during wheel hashing/copying and helper execution. The signed helper runs in a dedicated process group with SIGTERM/SIGKILL escalation; cancellation attempts remote-stage discard and local source-stage cleanup. Added regressions for copy-time and helper-time cancellation. Source commits: `fab6124a9f40132147ffb01440e23ff10659a666`, `a21a8fce4dff1bb32911a6105d25c236eff0f0f4`, `df918ef52b96ddd9a14b9b99effe47f91ea93cf7`; test commits: `a5c9fd9da184dc9a725fa1c9c3552a5bbb07e425`, `a20d7da05f4be4b40c1e868a34b452f72c29b892`, `bb5ce97e4cc0fddb880359fba7ef736593b2133b`, `6699af8716a27842eae0361d38f11b9451a249bf`. Local compile/unittest/Ruff pending. The adapter remains unconnected to the installer; Worker execution, output transfer, confinement and Registry publication remain gated. See the [Diffusers offline install plan](roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md) and [Validation Log](history/VALIDATION_LOG.md).

## 2026-12-03 — CU-F Workspace directory deletion deadline checkpoint (SOURCE + REGRESSION; VALIDATION PENDING)

The Workspace API's `FileSystemManager.delete_directory` path now checks the active Request mutation deadline/cancellation guard immediately before `os.rmdir`. A focused regression verifies expiry prevents deletion. Commits: source `350ac00b0ce8d9a05e4856e8fc8fe103a4b69ac9`; test `84777be3a2ab754a789beb5fe63c9224ce45fa16`. Local validation pending. This is a pre-syscall checkpoint only; it does not interrupt a syscall already in progress. Production Workspace mutation remains gated.

## 2026-12-03 — Runner XCTest suite PASS (63/63; execution disabled)

Developer-reported local macOS Debug validation for the `Runner` scheme completed with `TEST SUCCEEDED`. The `RunnerTests` suite executed **63 tests with 0 failures and 0 unexpected failures**. This closes the focused Runner XCTest gate.

This is not stage/transfer integration evidence: prepare/write/verify/discard, bounded output transfer, sandbox confinement/network denial, cancellation/timeout and package execution remain unvalidated. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain gated. See the macOS XPC validation log and [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-12-03 — Embedded Worker signature and live XPC capability verification PASS

Developer-reported local validation: a clean Flutter macOS Debug build succeeded. The Worker embedded at `desktop.app/Contents/XPCServices/OfflineRuntimeService.xpc/Contents/MacOS/OfflineRuntimeWorker` reports the exact required signing Identifier `dev.miladshz.myagent.OfflineRuntimeWorker` and Team ID `J2NACNR7GZ`; strict signature verification passed. The containing XPC Service reports `dev.miladshz.myagent.OfflineRuntimeService`, the same Team ID, and also passes strict signature verification.

The Runner-hosted read-only `--offline-runtime-capabilities` invocation completed with exit 0 and returned `status=worker_verified_execution_disabled`, `worker_ready=true`, `staging_available=true`, and `execution_enabled=false`. This is evidence of a successful live capability request and Worker signature verification. It is not a successful stage/transfer transaction; `staging_available` is not a staging integration test.

XCTest, prepare/write/verify/discard staging flow, output transfer, confinement, cancellation/timeout, and package execution remain unvalidated. Batch 3 remains PARTIAL/BLOCKED; package execution and Registry publication gates remain closed. No security boundary was relaxed.

## 2026-12-03 — CU-F focused Backend validation PASS

Developer-reported post-fix validation from `backend/`: targeted Ruff reported `All checks passed!`; the focused provider tool definitions, Workspace tool handlers and Agent Container composition tests passed **51/51**. This is a scoped validation result, not a full Backend/Desktop/E2E or production acceptance claim. Packaged `run_workspace_tests` remains unavailable in frozen builds until a dedicated trusted Python runtime is integrated; production Workspace mutation execution remains gated.

## 2026-12-03 — Worker signing identifier override validated; persistent setting committed (EMBEDDED VALIDATION PENDING)

A developer-local direct Debug build of `OfflineRuntimeWorker` with `OTHER_CODE_SIGN_FLAGS="--identifier dev.miladshz.myagent.OfflineRuntimeWorker"` succeeded. The verbose log confirmed the generated `codesign` command carried that explicit identifier; signature inspection reported `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, Team ID `J2NACNR7GZ`, and strict verification passed. This proves `CODE_SIGNING_IDENTIFIER` alone was not forwarded to the signer, while `OTHER_CODE_SIGN_FLAGS` supplies the required argument.

Committed the same setting for both Worker Debug and Release configurations: `OTHER_CODE_SIGN_FLAGS = "--identifier $(PRODUCT_BUNDLE_IDENTIFIER)"`. Source commit: `79b7b195d25f7b1e0f002d59d4579c225c3ac865`. No verifier, signing requirement, Team ID, sandbox entitlement or execution-policy relaxation was made.

Still pending: clean Runner build using the persisted setting without CLI overrides; inspection of the embedded Worker signature; read-only capability probe; XCTest and XPC staging/transfer validation. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — Worker code-sign identifier override did not affect the embedded Mach-O signature (DIAGNOSTIC CONFIRMED; ROOT CAUSE STILL OPEN)

Developer ran `git pull origin main`, `flutter clean`, and `flutter build macos --debug`; the Debug app build succeeded. On the freshly rebuilt embedded Worker, `codesign -dv --verbose=4` still reports `Identifier=OfflineRuntimeWorker`, while `TeamIdentifier=J2NACNR7GZ`. `codesign --verify --strict --verbose=4` succeeds (`valid on disk`, `satisfies its Designated Requirement`, exit 0). The capability probe returns `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_signature_invalid","worker_ready":false}` with process exit 0.

This falsifies the prior assumption that setting `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"` in the Worker target is sufficient to control the CodeDirectory identifier for this embedded Mach-O tool. The Team identity and signature integrity are confirmed; the signed identifier remains mismatched, so the exact verifier correctly rejects the Worker. Do NOT weaken the verifier to accept the short executable name, alter Team-bound requirements, or relax sandbox entitlements.

Next diagnostic is to inspect the effective Worker target build settings (`CODE_SIGNING_IDENTIFIER`, `PRODUCT_BUNDLE_IDENTIFIER`, `OTHER_CODE_SIGN_FLAGS`, `TARGET_BUILD_DIR`, `FULL_PRODUCT_NAME`, `EXECUTABLE_NAME`) and the actual Xcode `codesign` invocation from a verbose Worker-target build. This will establish whether Xcode ignores/overrides the identifier setting or a later embedding/signing phase replaces the signature. No further source change is justified until that evidence is available.

Validation scope: Flutter Debug build PASS; embedded Worker strict signature integrity PASS; Team ID observed as expected; code-sign identifier check FAIL; read-only capability probe completes but reports `worker_signature_invalid`. XCTest and full XPC staging/transfer validation were not run in this report. Batch 3 remains PARTIAL/BLOCKED, `execution_enabled=false`, and Registry/package execution gates remain closed.


## 2026-12-03 — CU-F implementation follow-up (LOCAL VALIDATION PENDING)

The Workspace approval UI now renders canonical Action names from the immutable Backend envelope. The packaged PyInstaller Backend no longer advertises or registers fixed-profile Workspace pytest execution when its only executable is the PyInstaller bootloader; a trusted interpreter must be explicitly injected. Source and regression changes are committed, but local Ruff, focused Backend tests and Desktop Flutter validation are pending. CU-F remains in progress and production Workspace mutation execution remains gated.

## 2026-12-03 — Pin the Worker code-sign identifier explicitly (SOURCE COMMITTED; LOCAL MACOS VALIDATION PENDING)

Developer-local inspection of the embedded Worker showed a valid strict signature and the expected Team ID and sandbox entitlements, but `codesign -dv` reported `Identifier=OfflineRuntimeWorker` while the Worker target's `PRODUCT_BUNDLE_IDENTIFIER` and the Service verifier require `dev.miladshz.myagent.OfflineRuntimeWorker`. The target is a Mach-O tool product (not an app bundle), and the signature reports `Info.plist=not bound`; the product bundle identifier alone therefore did not produce the required code-signing identifier in the signed executable.

The Worker Debug and Release configurations now explicitly set `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"`. This aligns the actual signed CodeDirectory identifier with the existing exact identifier and Team-bound verifier. No signing requirement, Team-ID check, App Sandbox entitlement, inheritance entitlement or network restriction was weakened. Existing protocol tests already reject any signing identifier other than the exact fully-qualified Worker identifier.

Developer evidence before this source correction: `codesign --verify --strict --verbose=4` returned `valid on disk` and `satisfies its Designated Requirement`; Worker Team ID was `J2NACNR7GZ`; effective entitlements were only `app-sandbox=true` and `inherit=true`. These results validate signature integrity and entitlements, not the expected identifier or live XPC capability handshake.

Next local gate: clean/rebuild the Debug app, confirm `codesign -dv --verbose=4` reports `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, rerun strict signature verification, then rerun the read-only Runner capability probe. Build, XCTest and live XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — CU-F Workspace Operation recovery isolation: focused local validation PASS

Developer-reported local validation on the latest source: targeted Ruff check for the Workspace Operation Store source and test module passed (`All checks passed!`); the focused unittest module passed **29/29** (`OK`). This closes the recovery-isolation change's focused lint and unittest validation only. It does not establish full-backend, Desktop, E2E or production acceptance. CU-F remains in progress; production Workspace mutation and test-execution gates are unchanged.

## 2026-12-03 — Apply XPC peer signing policy per accepted connection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The macOS crash report identified the service's faulting frame as `-[NSXPCListener setConnectionCodeSigningRequirement:]` at `OfflineRuntimeService.swift`. The process faulted inside `xpc_connection_set_peer_code_signing_requirement` before accepting a request. Runner, Service and Worker signatures and expected Team IDs were all confirmed equal to `J2NACNR7GZ`.

The service now builds the same closed peer requirement for exactly the Runner and OfflineRuntimeClient bundle identifiers and the validated ten-character Team ID. It parses that requirement with Security.framework before listener startup, then applies it to each incoming `NSXPCConnection` in `shouldAcceptNewConnection`, before `resume()`. The crashing listener-wide setter is no longer called. This preserves reciprocal Team-bound peer authentication; it does not relax signing checks, App Sandbox, App Group, Worker entitlements or the invariant `execution_enabled=false`.

Added XCTest coverage for the exact two-client requirement, Security.framework parsing and invalid Team ID rejection. Local macOS build, XCTest and live XPC handshake are pending; no successful handshake is claimed.

## 2026-12-03 — Safe XPC diagnostic error classification (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Runner capability diagnostic now reports a stable allowlisted error category instead of collapsing all failures to `xpc_capability_probe_failed`. It distinguishes interruption, invalidation, timeout, invalid response, unsupported schema, unavailable signing identity, remote-object failure and unexpected local errors. It does not expose arbitrary NSError descriptions or private paths. XCTest coverage was added. This is diagnostic observability only; it does not change XPC authorization, sandboxing, staging, or execution policy.

Commits: `d08995991aa20eaa979a1d39d4cbaf05cf96f9ed`, `fb54a267fc350400cbef98b8cd559f327b23ce17`, `6cab46dc69e2bf6b78e6ea08d4b683aaeb0c4678`. Local validation pending; capability handshake still unconfirmed and `execution_enabled=false`.

---

## 2026-12-03 — XPC Worker embedded-path correction (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The built XPC Service bundle places `OfflineRuntimeWorker` at `Contents/MacOS/OfflineRuntimeWorker`. The verifier previously searched the nonexistent `Contents/Executables` directory, so static signature verification and the runtime probe could never reach the embedded Worker. A shared fixed path contract now points both verification and launch to `Contents/MacOS`; the Service retains strict regular-file/executable checks, Team-bound code-signature validation and the existing sandbox-entitlement allowlist. Added an XCTest for the canonical path components.

Commits: `861be1f0e11ad79a4f6f27682fe4b2abb6fcdc40`, `e94c08442a4d769ddb74cc49a3960ff439e4104a`, `be07ebc67d6ea1d54cce2ce6d6fc9ffecb54cb1e`. Developer inspection confirms bundle path and matching Runner/Service Team IDs; local build/test and live handshake after this correction remain pending. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`.

---

## 2026-12-03 — XPC capability diagnostic startup isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The exact Runner `--offline-runtime-capabilities` invocation now bypasses Flutter superclass startup and runs the existing bounded, read-only XPC capability probe from the sandboxed Runner process. Normal app launches still call `super.applicationDidFinishLaunching`. This avoids coupling XPC diagnosis to Debug local-client token/backend initialization. Source commit: `cf250ee18aa99d771d9aa1848bdf3f5589d8a12f`. Local macOS build, XCTest rerun and live XPC handshake are pending; no PASS is claimed. Debug token requirements for ordinary Desktop/backend operation are unchanged. Batch 3 remains PARTIAL/BLOCKED and `execution_enabled=false`.

---

## 2026-12-03 — CU-F recovery persistence-failure isolation regression (SOURCE COMMITTED; VALIDATION PENDING)

Added a Workspace Operation Store regression for an ordinary per-record persistence failure during startup recovery. It verifies independent expired claims still transition to `outcome_unknown`, the failed candidate is retained for a later sweep, and no Operation is replayed. Test commit: `f855db68197d76bb5589f198b68c5f270055f41c` (test source); import-order-only follow-up: `68be557931facd7168879f454e994c6145dfe780`. Local validation pending; production execution gates unchanged.

---

## 2026-12-03 — CU-F Workspace Operation recovery isolation (SOURCE + REGRESSION; VALIDATION PENDING)

Startup recovery now handles Workspace Operation records independently. One malformed or unreadable record is left untouched and no longer blocks unrelated expired claims from being fenced as `outcome_unknown`. Recovery logs only a validated filename Operation ID (if available) and exception type; process-control exceptions propagate.

Source: `596ef9c45c449e28248ae8b8032fc885a7dc622b`; regression: `a30cf5216fd6ca606db5b50d5dd154a1d572731d`. Local focused unittest/Ruff/compile/format validation is pending. No production Workspace execution gate is changed.

---

## 2026-12-03 — CU-F Workspace Operation Store schema hardening — local verification recorded

Developer-reported local checks passed: `python -m unittest tests.test_computer_use_workspace_operation_store` — 27 tests, OK; targeted Ruff check for Store and test module — all checks passed. This closes local validation for the targeted backend unittest and lint scope only; formatter and production mutation acceptance are not implied. Production gate remains closed.

---

## 2026-12-02 — CU-F persisted Operation identifier type validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Follow-up to schema hardening: persisted Operation/Approval identifiers and expected record keys are now exact-string checked before regex matching; numeric approval IDs fail as WorkspaceOperationError rather than escaping as TypeError. Added a fifth regression. Source: `f4b70fe64f06420dad62162fb8525ef1f373d81b`; test: `8aa1cd8e36a5c5c3a880c0472fca9504d071da1c`. Local validation pending; production mutation remains disabled.

---

## 2026-12-02 — CU-F persisted Workspace Operation schema validation hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

WorkspaceOperationStore now rejects boolean/non-integer outer and envelope schema versions and non-object envelope values before digest or binding access. `verify_digest` now returns false for non-dictionary envelopes and non-string digests. Four focused regression tests were added. Source commit: `1ed72bd942f233ad3aa1092472c1840df944acfa`; test commit: `0a1246627d44d938e07558625cf469f4272c07fc`. Local unittest/Ruff/format validation remains pending. This does not enable production Workspace mutation or claim hard interruption of an in-flight filesystem syscall.

---

## 2026-12-02 — Read-only XPC capability diagnostic entry point (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The embedded, separately signed OfflineRuntimeClient now accepts the fixed `--capabilities` command. It invokes only the existing bounded XPC `getCapabilities()` call and emits a bounded JSON record with schema version, staging availability, Worker readiness, execution flag and status. It does not read stdin, create a stage, transfer wheels, execute package code or mutate Registry state. Unknown diagnostic commands fail closed. Added an XCTest for the exact output keys, size ceiling and `execution_enabled=false`.

Source commits: `894fc2586143124cc8816408863d7d580f93e4f5`, `fcc06209ebbbd13dbab5af41db2881f79082b3af`, `7e0d034a1046107afa11eada472d97713323135c`. Local Debug build/test and live XPC handshake have not yet been run against this increment. Next: one build/test, then execute the bundled helper with `--capabilities` and inspect its JSON/error code. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry publication remain disabled.

---

## 2026-12-02 — Worker base entitlement injection disabled (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The OfflineRuntimeWorker Debug and Release configurations now set `CODE_SIGN_INJECT_BASE_ENTITLEMENTS = NO`. The developer-reported signed Worker had `get-task-allow=true`, which the existing strict signing-metadata policy rejects; `xcodebuild -showBuildSettings` confirmed the target inherited `CODE_SIGN_INJECT_BASE_ENTITLEMENTS=YES`. This change prevents Xcode's injected base entitlements while retaining the Worker entitlement file's App Sandbox and inheritance requirements and the existing Team-bound signature checks. Source commit: `45e67c8f958cf707a45e2a50df9929c36c9bfde4`.

Local rebuild, effective-entitlement inspection, strict signature verification and read-only capability handshake remain pending. The previously reported valid signatures and embedded XPC bundle predate this change. `execution_enabled=false`; Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-02 — XPC embed destination path made explicit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Runner's `Embed XPC Services` copy phase now explicitly sets `dstPath = "$(CONTENTS_FOLDER_PATH)/XPCServices"` while retaining `dstSubfolderSpec = 16`, `CodeSignOnCopy`, the existing XPC target dependency, and the `wrapper.xpc-service` product reference. Source commit: `0926ee8fe559566278edcd6a6cd3f0a97d18daa0`.

The developer's latest Debug build succeeded but the final app still lacked `Contents/XPCServices/OfflineRuntimeService.xpc`; the supplied build-log grep contained no XPC copy-phase command. This source correction is based on the empty destination path found in Repository inspection and a known macOS XPC embedding project configuration. Local macOS validation is pending; no embedding or XPC integration PASS is claimed. Batch 3 remains PARTIAL/BLOCKED and execution/Registry gates remain closed.

---

## 2026-12-02 — CU-F filesystem publication bounds and atomic rename (VALIDATION PENDING)

Workspace publication now rejects UTF-8 payloads over 1 MiB before creating filesystem artifacts and writes in chunks no larger than 65,536 bytes, with Request mutation deadline checkpoints between write calls and before file/directory fsync. Move operations use Linux renameat2(RENAME_NOREPLACE) or macOS renameatx_np(RENAME_EXCL); the racy check-then-rename fallback has been removed and unsupported environments fail closed.

Source commit: e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed. Regression commits: 9dc22b49e80882aca0b69058600ad84aedc6f7a5, 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa. Local validation is pending. These controls do not interrupt a syscall already in flight; production execute_workspace_action remains disabled. See ADR-080, the Computer Use Session Contract and Validation Log.

---

## 2026-12-02 — XPC service product file type aligned (LOCAL VALIDATION PENDING)

The Runner Xcode project now declares the `OfflineRuntimeService.xpc` product reference as `wrapper.xpc-service`, matching the XPC target product type and the developer-observed Xcode-normalized local project. The Runner dependency and `Embed XPC Services` phase were already present. Source commit: `0f2bde872f3e1c1f5329cb85fbfc1c488e7cc4a7`.

This source correction is not yet locally validated. Rebuild on macOS and verify the service is physically embedded at `Contents/XPCServices/OfflineRuntimeService.xpc`, then inspect its nested signature/effective entitlements and perform the live capability handshake. Batch 3 remains PARTIAL/BLOCKED; package execution and Registry publication remain disabled.

## 2026-12-02 — CU-F Partial Effect regression validated locally

The developer pulled `main` through `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a`. The six focused backend unittest modules completed **72 tests, OK**, including the new approved two-Action partial-effect test that verifies durable `outcome_unknown` and no replay after reopening the Store. Four-file targeted Ruff, now including `tests/test_computer_use_workspace_tool_handlers.py`, returned **All checks passed!**. This supersedes the prior pending-validation note for this regression. The evidence is user-run and limited to the named test/lint scope. Production Workspace mutation remains gated; syscall boundedness/platform semantics and Desktop approval-surface validation remain open.

## 2026-12-02 — CU-F partial Action-batch effect regression added (VALIDATION PENDING)

Added a focused integration regression in `backend/tests/test_computer_use_workspace_tool_handlers.py`: a two-Action approved batch creates its first directory, then the second Action fails. The test asserts the partial effect remains, the Operation is durably `outcome_unknown` after reopening the Workspace Operation store, and a repeated call cannot replay the batch. Source commit: `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`.

The existing six-module local suite (71 tests) and three-file targeted Ruff check passed on the preceding revision, but this newly added regression has not yet been run. Revalidate the six-module suite and extend targeted Ruff to include `tests/test_computer_use_workspace_tool_handlers.py`. Production Workspace mutation dispatch remains gated. Remaining work includes platform-specific syscall boundedness/semantics and Desktop approval-surface local validation.

## 2026-12-02 — CU-F six-module unittest and targeted Ruff PASS on latest main

After pulling the latest `main`, the developer reran the six-module unittest selection (Workspace handlers, ProcessManager, Workspace Operation Store, Provider Tool definitions, and both lifespan modules): **71 tests, OK**. The three-file targeted Ruff command for Workspace Operation Store source and its two related test modules returned **All checks passed!**. Runtime Extension state-store and Managed Runtime release-composition messages were logs only; no unittest failures/errors were reported.

This supersedes the earlier post-formatting revalidation-pending entries below. The result is developer-reported local evidence. It does not claim full-backend lint, Desktop/Flutter validation, E2E, or production acceptance. Production Workspace mutation dispatch remains gated. Remaining CU-F acceptance work: partial-effect and durable UNKNOWN persistence regression coverage, platform-specific syscall boundedness/semantics audit, and Desktop approval-surface local validation. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/CURRENT_PHASE.md`.

## 2026-12-02 — CU-F six-module regression PASS; final Ruff import spacing fix committed (REVALIDATION PENDING)

Developer-local six-module unittest run passed: **71 tests, OK**. Targeted Ruff then reported one remaining I001 in the Workspace Operation Store test module; an excess blank line between imports and the first module-level function was removed in formatting-only commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`. The 71-test evidence predates this whitespace-only commit. Post-fix Ruff and unittest reruns are pending; no post-fix lint PASS is claimed. Production Workspace mutation dispatch remains gated. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — CU-F expanded regression PASS; targeted Ruff cleanup committed (REVALIDATION PENDING)

Developer-local six-module unittest run after the two contract corrections: **71 tests, OK**. This supersedes the earlier 69/71 failure evidence for the corrected tree. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

The subsequent targeted Ruff command over the Workspace Operation Store source and its two related test modules reported 24 findings: import ordering, typing.Mapping modernization, datetime.UTC modernization, one nested context-manager simplification and one unused local assignment. Corrected these directly on main without unsafe autofixes:
- b05ed098837ed2f3bdd9a87881e6e60cabdc4124 — Store import grouping, collections.abc.Mapping, and consistent datetime.UTC use.
- 991a993e4abcb19e671d765fe1e641ffb7542b20 — test import/UTC cleanup, combined context managers, and unused assignment removal.
- 1d8e7c6aa5ba5f5ebe72d365f5f0d4256563873a — Provider Tool test import formatting.
- 3d176cca834768f2079ac4d976f47af3a0aba607 — corrected test-block indentation after combining context managers.

The 71/71 result is developer-reported local evidence on the tree before these Ruff-only cleanups. Ruff and tests have NOT been rerun after the latest commits; no post-cleanup PASS is claimed. Next step: pull main, rerun the six-module unittest command and the three-file Ruff command. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression run and corrections

The developer ran six focused unittest modules: 71 tests, 2 failures (69 passed). One failure showed Workspace Operation Store accepted `*_test.py` although the handler's canonical contract is `test_*.py`; Store validation was aligned. The second was a stale Registry expected-name tuple missing the registered `run_workspace_tests` tool; its test expectation was updated. Source commit: `7253767754927c4dd145f23c165d4a8eb6ff4664`; test commit: `9459e363c9c796a08bffb03e3d05b8f05a33a22e`. Post-fix local validation is pending; do not treat 69/71 as PASS. Production Workspace Action dispatch remains gated. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — CU-F focused Ruff validation PASS (USER-RUN)

Developer-local targeted Ruff recheck after pulling `main` through `ffea0a2779494604b3db2a1bece28281c5733bdf`: all seven CU-F source/test files passed with `All checks passed!`. This closes the targeted lint recheck only. The 37/37 focused unittest result (16 Workspace handler + 21 ProcessManager) was previously reported on the pre-final-import-order revision and was not rerun in this latest command. Full backend lint, Flutter/Desktop validation and E2E are not claimed. Production Workspace mutation remains gated pending remaining CU-F acceptance work. Exact command and evidence boundary: `docs/history/VALIDATION_LOG.md`.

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

## 2026-12-02 — ADR-080 CU-F Request-scoped Workspace mutation checkpoints (SOURCE + REGRESSION; VALIDATION NOT RUN)

The five approved filesystem Actions now use a trusted Request mutation context, cancellation-serialized ProcessManager admission and per-side-effect deadline checkpoints in FileSystemManager. The context deadline is the earlier Session/execution-lease expiry. Deadline expiry blocks subsequent filesystem effects; an in-flight syscall cannot be forcibly interrupted, and ambiguous outcomes remain UNKNOWN. Production execute_workspace_action remains disabled. Local validation NOT RUN; no PASS claimed. See ADR-080, COMPUTER_USE_SESSION_CONTRACT.md, CURRENT_PHASE.md and VALIDATION_LOG.md.

## 2026-12-02 — ADR-132 Team-prefixed macOS App Group for Personal Team signing

The native XPC staging group now uses the macOS-specific team-prefixed identifier `<DEVELOPMENT_TEAM>.dev.miladshz.myagent.offline-runtime`. Runner and OfflineRuntimeService Info.plists expose the expanded identifier; the shared Swift protocol helper derives and validates it against the exact ten-character Team ID before Runner, service or helper resolves the container. Runner Debug/Profile/Release and the service entitlements use the same build-setting-expanded identifier. This avoids Developer Portal App Group registration/provisioning on macOS while retaining Team-bound XPC peer checks and App Sandbox. The developer's Team ID is local-only and is not hardcoded into the repository. Source and regression committed; local macOS Xcode/signing/effective-entitlement/live-XPC validation remains pending. `execution_enabled=false` remains invariant. See ADR-132 and `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-02 — ADR-080 CU-F cancellation-serialized mutation guard foundation (SOURCE + REGRESSION; VALIDATION NOT RUN)

ProcessManager.run_with_request_mutation_guard now provides Request/deadline validation and cancellation-serialized admission for one bounded mutation callback. Regression source covers cancelled/expired admission and cancellation races. The primitive is not yet wired into ActionExecutor/FileSystemManager; individual filesystem side effects remain unguarded and an in-flight syscall cannot be forcibly interrupted. Production Workspace mutation remains closed. Local validation NOT RUN; no PASS claimed. See ADR-080, COMPUTER_USE_SESSION_CONTRACT.md and VALIDATION_LOG.md.

## 2026-12-02 — ADR-080 CU-F production Workspace mutation dispatch gate (SOURCE + REGRESSION; VALIDATION NOT RUN)

Production AgentContainer no longer injects ActionExecutor/ActionValidator into WorkspaceToolHandlers. The handler defaults to a closed mutation execution gate and only exposes `execute_workspace_action` when explicitly enabled by an isolated regression harness. Direct handler invocation also checks the gate. This prevents a digest-approved Workspace mutation from becoming a production Tool while synchronous filesystem operations still lack hard deadline enforcement. The fixed-profile `run_workspace_tests` path remains separate and retains ProcessManager deadline enforcement.

Regression: `backend/tests/test_computer_use_workspace_tool_handlers.py`. Local tests, Ruff, compileall and static/runtime validation were not run; no PASS is claimed. CU-F remains in progress and production Workspace mutation dispatch remains unavailable.

---

## 2026-12-02 — Frozen app resolver fixture layout correction (USER TEST REPORT; RE-RUN PENDING)

**User-run validation before this correction:** `compileall` succeeded for the installer and its test module; Ruff reported `All checks passed!`; unittest ran 8 tests with 1 failure and 1 error. Both failures traced to the frozen-app fixture building `Resources/backend/_internal` without the required `.app` bundle parent `Contents/Resources`. Consequently the resolver correctly returned `diffusers_offline_managed_cpython_unavailable`, including before the provenance-drift assertion could be reached.

**Correction:** Updated `_runtime()` in `backend/tests/test_diffusers_offline_runtime_installer.py` to create `Contents/Resources/backend/_internal` and `Contents/Resources/managed-cpython`, matching the resolver's expected app bundle layout. Commit: `72fb499dd1f6fb73d2359879d2f9879f884e6708`.

**Validation:** User must rerun compileall, unittest and Ruff against this commit. No post-fix test result is claimed yet. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

---

## 2026-12-02 — ADR-080 CU-F ActionExecutor Request cancellation binding (SOURCE; VALIDATION NOT RUN)

The approved Workspace ActionExecutor batch now runs with the owning Request ID installed in ProcessManager's request-local context and always restores the prior context. Request cancellation can therefore terminate child process groups dispatched by an Action and the ProcessManager cancellation tombstone prevents a spawn when cancellation wins before process registration. A regression test covers the cancellation-before-spawn race and confirms the already-consumed Operation becomes `outcome_unknown`.

This is a cancellation-propagation correction, not proof that an in-flight synchronous filesystem syscall can be forcibly interrupted. Unknown outcomes remain non-replayable. Local validation was not run; see `docs/history/VALIDATION_LOG.md`. CU-F remains in progress.
## 2026-12-02 — Managed CPython resolver test fixture syntax correction (SOURCE FIX; VALIDATION PENDING)

Corrected a malformed test fixture in `backend/tests/test_diffusers_offline_runtime_installer.py`: literal escaped newline sequences inside the `asset` string expression were replaced with actual Python line breaks. Commit: `c9865b97723436e91213297ca84171035712e2de`.

This is a regression-source correction only. Local compile/unittest/Ruff and target macOS Xcode/XPC validation were not run; Batch 3 remains PARTIAL/BLOCKED, Worker execution remains disabled, and Registry activation remains closed.

---

## 2026-12-02 — macOS conditional signing-key correction reapplied (SOURCE; LOCAL VALIDATION PENDING)

The latest developer-local build attempt failed before compilation because Xcode could not load `Runner.xcodeproj`. Re-inspection found three unquoted macOS-SDK-qualified conditional signing keys in the committed project file; all three are now quoted. Build, signing and XPC validation remain pending.

Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS Xcode project parsing and scheme discovery PASS

Developer-local macOS validation confirms `plutil -lint` passes for the Runner project and `xcodebuild -list` discovers the Runner scheme from both project and workspace. Xcode lists the Runner and three OfflineRuntime targets. This does not establish that the app builds or signs successfully; Debug build, provisioning, effective entitlements, signed bundle and live XPC remain pending.

Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS Xcode project parser correction (SOURCE; LOCAL VALIDATION PENDING)

The Xcode project parser failure was traced to three unquoted macOS-SDK-qualified conditional signing keys in `project.pbxproj`. All three keys are now quoted as OpenStep property-list strings. The XPC build guide documents the syntax and the required `plutil`/scheme-discovery checks. Developer evidence identified the pre-fix parser location at line 680; post-fix local Xcode validation has not yet been run. No validation PASS is claimed.

Implementation: `desktop/macos/Runner.xcodeproj/project.pbxproj`.
Documentation: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-02 — ADR-080 CU-F Desktop Workspace approval UI (SOURCE + REGRESSION SOURCE; VALIDATION NOT RUN)

Desktop now loads Workspace Operations independently from Computer Use UI Operations and renders them in a dedicated approval card. Authenticated list/decision transport binds exact Operation, Request, Conversation, approval ID and digest; the card exposes Approve/Reject only while pending and makes clear that approval does not itself execute. Workspace Actions and fixed Python/pytest test proposals are displayed separately from Computer Use application Operation cards.

Implementation: desktop/lib/services/workspace_operation_service.dart, desktop/lib/main.dart, desktop/lib/widgets/conversation_timeline.dart.
Regression source: desktop/test/workspace_operation_service_test.dart, desktop/test/widgets/workspace_operation_approval_test.dart.
Validation NOT RUN. CU-F remains in progress; ActionExecutor hard-interruption remains an outstanding reliability gap.

---

## 2026-12-02 — Frozen Backend resolves pinned managed CPython (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers managed installer now resolves the bundled CPython 3.14.10 executable from the enclosing app `Contents/Resources/managed-cpython` directory using a bounded ancestor walk from PyInstaller `_MEIPASS` when running frozen. It validates the exact pinned `PROVENANCE.json`, rejects symlinked/non-regular/non-executable interpreter files and prevents the resolved interpreter from escaping the managed runtime root. Source-checkout execution continues to use the current Python interpreter. Venv creation now uses the resolved base CPython rather than the PyInstaller bootloader.

Regression source adds non-skipped resolver tests for source mode, the exact frozen bundle layout, provenance drift and symlink rejection. Local unittest/Ruff and packaged macOS validation have not been run; no validation PASS is claimed. This change does not enable package execution, alter the isolation boundary, or open Registry activation.

Implementation: `backend/agent/inference/runtime_manifest_v2_installer.py`.
Regression: `backend/tests/test_diffusers_offline_runtime_installer.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS signing identity/provisioning follow-up (SOURCE; LOCAL VALIDATION PENDING)

The developer's Flutter build resolved dependencies but failed during Xcode signing: Worker and Client requested a legacy `Mac Development` identity while the keychain contains an Apple Development identity for the configured Team; Runner and XPC service provisioning profiles were not available to the Flutter build invocation. Project-level macOS-SDK-qualified signing identity now explicitly selects the configured Apple Development identity. The Xcode CLI build procedure documents `-allowProvisioningUpdates` so automatic signing can create/download profiles. Team-bound XPC checks and App Group entitlements remain unchanged. Local macOS build and signed-bundle validation are pending.

Implementation: `desktop/macos/Runner.xcodeproj/project.pbxproj`.
Contract/build procedure: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Embedded XPC transfer helper and Backend staging adapter source

Added a separately signed OfflineRuntimeClient command-line target embedded at Contents/MacOS. It inherits the Runner sandbox, accepts only fixed transfer-wheelhouse/discard-stage commands, validates the App Group wheel source inventory, streams 256 KiB chunks through the signed XPC service and returns bounded status JSON. AppDelegate passes the helper path, App Group path and Team ID to the Backend. Added a Python staging adapter that hashes and copies wheel inputs into a private App Group transfer directory before invoking the helper. The adapter is not yet wired into the installer transaction; Worker execution remains disabled.

Implementation: desktop/macos/OfflineRuntimeClient/OfflineRuntimeClient.swift, desktop/macos/OfflineRuntimeClient/OfflineRuntimeClient.entitlements, desktop/macos/Runner.xcodeproj/project.pbxproj, desktop/macos/Runner/AppDelegate.swift, desktop/macos/Runner/OfflineRuntimeXPCClient.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, backend/agent/inference/diffusers_offline_xpc_stage.py.
Regression: backend/agent/inference/diffusers_offline_xpc_stage_tests.py.
Validation: macOS helper target/XPC and Python adapter tests NOT RUN in this environment.

---

## 2026-12-02 — Batch 3 wheel transfer and SHA-256 verification source

The Worker request now carries up to 128 sorted wheel descriptors with exact filename, size and SHA-256; each wheel is capped at 2 GiB and XPC chunks at 256 KiB. Added sequential chunk writes, exact size/offset checks, streaming SHA-256 (CryptoKit on macOS, portable pure-Swift fallback), no-follow file creation, exact 0600 file modes, full stage inventory verification and XPC writeWheelChunk/verifyStage APIs. Linux Swift harness passed 14 StageStore cases plus 3 protocol descriptor cases (17 total). Package execution remains disabled; validated output transfer, CPython/Pip dispatch, Backend adapter, App Group provisioning and macOS validation remain pending.

Implementation: desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeSHA256.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/Runner/OfflineRuntimeXPCClient.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 chunked wheel transfer and verification source

Extended the Worker request to a bounded 128-entry wheel descriptor inventory (`filename`, `size_bytes`, `sha256`), with a 2 GiB per-wheel maximum and 256 KiB XPC chunks. Added streaming SHA-256 (CryptoKit on macOS, tested pure-Swift fallback in Linux harness), sequential offset enforcement, per-wheel final digest verification, exact directory inventory verification, and XPC writeWheelChunk/verifyStage methods plus Runner client wrappers. Package execution remains disabled; output transfer, CPython/Pip dispatch, Backend adapter, App Group provisioning and macOS validation remain pending.

Implementation: desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeSHA256.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/Runner/OfflineRuntimeXPCClient.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 App Group stage ownership and cleanup source

Added a bounded XPC stage API: prepareStage creates an owned stage only after Worker readiness, and discardStage verifies the exact owner marker before cleanup. The stage store uses descriptor-relative no-follow filesystem operations, binds the stage to the exact request including the bundle fingerprint, limits active stages to eight, and performs bounded recursive cleanup without following symlinks. Nine source-equivalent XCTest cases passed in the Linux Swift harness, including retention of the owner marker when bounded recursive cleanup aborts and rejection of symlinked or group/world-writable App Group roots. Xcode/macOS XCTest and App Group provisioning remain pending. Wheel transfer, CPython execution, Backend adapter and Registry activation remain blocked.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/Runner/OfflineRuntimeXPCClient.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 Worker probe hardening source

The fixed Worker path verifier now rejects symlinked Contents/Executables directories, and the child probe stdout read is capped at 513 bytes. RunnerTests covers verified worker readiness while execution remains disabled; source inspection finds 41 uniquely named tests. Linux parser/type-check and direct protocol/signing/probe harnesses passed on source-equivalent copies. macOS Security.framework, Xcode, XCTest, live XPC, effective sandbox enforcement and network/filesystem confinement remain unvalidated. No package execution or Registry activation is enabled.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 Worker runtime entitlement probe source

The XPC service now follows strict static Worker signature/entitlement validation with a bounded launch of the fixed embedded executable using only --protocol-version. The Worker reports App Sandbox, sandbox inheritance and network-client entitlement values; the service validates an exact bounded response and can report worker_ready only after the probe succeeds. execution_enabled remains false and no install command is exposed. Linux parser/type-check and a direct probe harness passed on source-equivalent copies; Security.framework, Xcode, XCTest and actual inherited-sandbox/network/filesystem validation remain pending. The probe is not proof of policy enforcement.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorker.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — ADR-080 CU-F Worker Lease ownership and startup recovery (SOURCE; VALIDATION NOT RUN)

Workspace Operation claims now carry a non-renewable opaque execution Lease bounded by the approved envelope deadline (maximum 300 seconds). Only the Lease holder may record a known result or UNKNOWN before expiry; public get/list projections hide the Lease token. Backend startup now recovers only expired Workspace Operation leases and legacy lease-less executing records to `outcome_unknown`, never replaying an Action. Regression source covers lease expiry/ownership/privacy and startup recovery ordering.

Implementation: `backend/agent/computer_use/workspace_operation_store.py`, `backend/main.py`.
Regression source: `backend/tests/test_computer_use_workspace_operation_store.py`, `backend/tests/test_main_lifespan_recovery.py`, `backend/tests/test_main_lifespan.py`.
Validation NOT RUN. Workspace Action and ProcessManager execution remain disabled; CU-F is still in progress.

---

## 2026-12-02 — Batch 3 Worker static signature preflight source

The XPC service now checks the fixed embedded Worker executable path, file type/mode, strict code signature, exact bundle identifier and Team ID, then applies a strict entitlement allowlist requiring App Sandbox and sandbox inheritance while rejecting network and other extra capabilities. The shared policy helper is compiled into the service target and has regression source. Linux Swift parser/type-check and direct policy harness passed on source-equivalent copies; macOS Security.framework validation and XCTest remain pending. Static signature validation is not effective-sandbox validation. Worker launch/dispatch, stage ownership/transfer and Backend integration remain incomplete; worker_ready=false and execution_enabled=false remain invariant.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift, desktop/macos/Runner.xcodeproj/project.pbxproj.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 bounded Worker protocol v1 source

The shared macOS Worker protocol now defines typed, bounded v1 request/response structures, a closed command enum, exact request-key validation, opaque request/stage identifiers, timeout bounds, and sorted/unique basename-only wheel inventory validation. RunnerTests regression source covers valid and rejected protocol shapes. Linux Swift syntax/type-check and a direct protocol harness passed; XCTest and macOS/Xcode integration were not run. The Worker executable remains probe-only, the XPC service does not dispatch install requests, and `worker_ready=false` / `execution_enabled=false` remain mandatory. Diffusers installation remains BLOCKED.

Implementation: `desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift`.
Regression: `desktop/macos/RunnerTests/RunnerTests.swift`.
Validation: `docs/history/VALIDATION_LOG.md`.
Roadmap: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-02 — ADR-080 CU-F Workspace Operation lock recursion correction (SOURCE + REGRESSION; VALIDATION NOT RUN)

Corrected `WorkspaceOperationStore._exclusive_lock`: it now acquires the per-instance reentrant thread lock before taking the persistent OS lock instead of recursively calling the context manager. Added regression source verifying transaction lock-file creation and rejecting symlink lock files. No tests, lint, compile or runtime validation were executed; no PASS is claimed. Worker-lease recovery and ActionExecutor/ProcessManager dispatch remain pending.

Source: `backend/agent/computer_use/workspace_operation_store.py` (`588aea42ea11261abaf0dedf62c5fd450d54439c`). Regression: `backend/tests/test_computer_use_workspace_operation_store.py` (`a4382319e0e5902bda4919e162fd480a3bf3ff76`).

## 2026-12-02 — ADR-080 CU-F closed Workspace proposal parameter contract (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The nested `actions[].parameters` schema is bounded and closed. The trusted Store enforces exact per-Action required/allowed fields for create, write, delete, move and directory creation, including bounded string content and lowercase SHA-256 validation. Regression source covers supported shapes and malformed/missing/extra parameters. Workspace mutation execution remains disabled. Local validation is pending developer-run tests; no PASS is claimed.

Implementation: `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/computer_use/workspace_operation_store.py`.
Regression: `backend/tests/test_computer_use_workspace_operation_store.py`.

## 2026-12-02 — Batch 3 inherited worker executable scaffold (SOURCE + REGRESSION SOURCE)

The macOS Xcode project now includes a worker executable target configured for separate code signing with App Sandbox inheritance entitlements, embedded in the no-network XPC service. Its shared protocol helper accepts only a bounded `--protocol-version` identity probe and rejects install/path/extra arguments; RunnerTests regression source was added. XCTest and macOS build/signing/XPC validation were not run. The service still advertises worker/execution unavailable. Diffusers installation and Registry activation remain BLOCKED.

Details: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`; plan: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`; contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`; evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-12-02 — Batch 3 native XPC service foundation (SOURCE COMMITTED; EXECUTION DISABLED)

Runner embeds a dedicated no-network App Sandbox XPC service with reciprocal Team-ID-bound code-signing requirements. Runner Debug/Profile/Release and the service now declare the dedicated `group.dev.miladshz.myagent.offline-runtime` App Group. The read-only capability handshake reports whether its container root exists as a real directory; worker and execution remain disabled. App Group provisioning, stage ownership/transfer, inherited worker, execution protocol, Backend adapter, macOS signing/build and XPC integration validation remain pending. Diffusers installation remains BLOCKED.

Details: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`; architecture: ADR-129; contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`; implementation plan: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-02 — ADR-130 CPython runtime candidate validated locally (PACKAGING PENDING)

Developer-supplied macOS evidence validates the immutable Python Build Standalone 20261124 CPython 3.14.10 ARM64 install-only asset at a basic runtime level: publisher SHA-256 matched locally; archive link scan reported no escaping/missing targets; arm64 Mach-O/minimum macOS 11.0; core imports, venv/pip and relocation passed. This supersedes the full archive as the acquisition candidate. The install-only asset omits PYTHON.json; preserve pinned release/asset provenance and applicable license notices. License/SBOM completeness, dependency closure, app signing, runtime packaging and XPC implementation remain pending. Diffusers installation remains BLOCKED.

See ADR-130, Runtime Package Installation Contract, Diffusers macOS offline-install roadmap and Validation Log.

---

## 2026-12-02 — Conversation-owned execution metadata routing (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Requests carrying a `conversation_id` now suppress ProjectContext reads/writes through RequestWorker → ExecutionEngine. They use a request-local transient execution context while preserving normal Provider execution and validated Action handling. Requests without a Conversation ID retain ProjectContext persistence. This closes the gap caused by generic local admission returning no semantic intent after Provider-first classification was retired. Regression sources: `backend/tests/test_request_worker_context_scope.py` and `backend/tests/test_execution_engine_context.py`. Local validation pending; no PASS claimed.

---

## 2026-12-02 — ADR-080 CU-E code implementation complete

The single, fixed CU-E implementation scope is complete on main. All eight normative CU-E feedback-routing/continuation items and the applicable fixed-scope lifecycle/recovery amendments have committed source implementations. The completion review found no remaining code item within the locked CU-E scope.

Tests and validation were NOT RUN. No PASS or correctness claim is made. CU-E is not reopened or split into another batch; any new requirement needs a separate explicit project-owner decision. This status is limited to CU-E code implementation and is not full ADR-080 end-to-end acceptance.

---

## 2026-12-02 — ADR-080 CU-E feedback event domain validation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The shared live/startup feedback-ledger selector now rejects invalid Operation outcomes and Approval decisions before selecting feedback: terminal Operation status is limited to `succeeded`/`failed`, and ApprovalDecided decision is limited to `approved`/`rejected`. Malformed older candidates cannot be hidden by a valid later event.

Implementation: `backend/agent/task_runner.py`; regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commit: `c2152060251a341126240c9d14488dfc09e5edb3`; regression commit: `fa6fff7b3d1ca73700784995f1bfb830980de670`.
Tests and static validation NOT RUN; no PASS is claimed. CU-E remains PARTIAL.

---

## 2026-12-02 — ADR-130 CPython runtime prerequisite for XPC isolation (IMPLEMENTATION BLOCKED)

The packaged Backend uses PyInstaller `--onedir`; its frozen `sys.executable` is a bootloader, not a Python interpreter. The managed installer therefore requires a separate bundled CPython 3.14 arm64 runtime. ADR-130 selects Python Build Standalone immutable release `20261124`, GIL-enabled CPython 3.14.10 ARM64 `install_only` asset `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, size `27090882` bytes and publisher-declared SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`. The install-only archive omits `PYTHON.json`; provenance is pinned by immutable release/asset identity and digest. The packaging script source now acquires, verifies and stages this exact asset while validating archive paths/types/links and preserving runtime notices. Local shell/archive/Xcode/signing validation, license/SBOM and dependency review, XPC service/worker and Backend bridge remain pending. No Homebrew dependency or broad-read/unsandboxed fallback is allowed. Diffusers installation remains BLOCKED.

See ADR-130 in `docs/03_ARCHITECTURE_DECISIONS.md`, the Runtime Package Installation Contract, the Diffusers offline-install roadmap and Validation Log.

## 2026-12-02 — Diffusers macOS offline isolation redesign (ADR-129; SOURCE PARTIAL / EXECUTION BLOCKED)

macOS 27.2.1 developer diagnostics show narrow Seatbelt filesystem read rules abort, while root-wide diagnostic read policies succeed but are too permissive for production. The Seatbelt path remains fail-closed; no broad-read or unsandboxed fallback was added.

A dedicated no-network App Sandbox XPC service, App Group entitlement and signed sandbox-inheriting Worker target are now present. The service statically verifies the fixed Worker executable and launches a bounded runtime entitlement probe; the bounded Worker request schema and regression source are also implemented. The service still exposes only capability discovery: no App Group stage ownership/transfer, install-command dispatch, CPython execution or Backend adapter exists. `execution_enabled=false` remains mandatory. macOS signing, effective sandbox enforcement, network denial, filesystem confinement and local Xcode/XCTest validation remain pending. Diffusers offline installation remains BLOCKED. See ADR-129, the Runtime Package Installation Contract, the Diffusers offline-install roadmap and Validation Log.

## 2026-12-02 — Project/Conversation context deletion lifecycle fix (SOURCE + REGRESSION; VALIDATION PENDING)

Project deletion now atomically invalidates the ExecutionEngine cache and deletes the durable Project context record. Stale in-flight ProjectContext references are fenced from recreating deleted records. Conversation deletion remains scoped to the exact Conversation transcript/context file; regression coverage now explicitly checks that transcript and context reads become unavailable after deletion. Workspace files are preserved.

Implementation: `backend/agent/context/project_context.py`, `backend/agent/execution/execution_engine.py`, `backend/api/project.py`.
Regression: `backend/tests/test_execution_engine_context.py`, `backend/tests/test_conversation_store.py`.
Local validation pending; no PASS is claimed.
Source commits: ProjectContext `b993916239332fbf27018abfcd728cdcbc365fb5`; ExecutionEngine `f6507791373516cd8639142e9f30aae29391c026`; Project API `a0f32a4f1ddeeaa7010baa7864d599d56ea3f2e5`.
Regression commits: execution-context tests `6745ca56bb360ab3eb8ba80ef6ba0f019e50d9dd`; conversation-store tests `3b118f34a6522d49ba463c576e8b550b2577a63c`.

---

## 2026-12-02 — ADR-080 CU-E isolated Session startup recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

SessionStore startup recovery now isolates ordinary per-Session load, validation and transition failures, increments `rejected`, logs only Session ID and exception type, and continues independent candidates. BaseExceptions propagate; no unknown Operation is replayed or force-terminalized.

Implementation: `backend/agent/computer_use/session_store.py`.
Regression: `backend/tests/test_computer_use_session_store.py`.
Source: `2596c6d0f18427cf462d42f1bf0135d664791ffb`; regression: `bc93a025d06fd19d4837a2a03ac6e66cd6663e7b`; import-order follow-up: `fc500514e3b4d8cf4ed264eae28dfe88a35badb9`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — ADR-080 CU-E Request/Session admission cancellation race fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Task-level Session creation now runs through a RequestStateManager admission callback under the Request cancellation/terminalization lock. Exact initial Request state is required. This prevents cancellation cleanup from running before a subsequently created Session; if terminalization wins, no Session is created, and if Session creation wins, terminal reconciliation observes it. Threaded regression sources cover both orderings.

Implementation: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`.
Regression: `backend/tests/test_task_runner_computer_use_session_admission.py`.
Source commits: RequestStateManager `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`, typing `3ec73e2880e2256636fe49c79a34fe6cdb9c25b7`; TaskRunner `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`.
Regression commit: `483d4cf54df371f806ed8fe0e333e91458a308b7`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — ADR-080 CU-E exact Task-level Session admission proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

Task-level Session creation now requires an exact built-in Request snapshot and embedded Request identity before comparison. Conversation/Provider/Model bindings, Provider fingerprint, timezone-aware timestamps and any supplied postcondition manifest are type-fenced before Session-store creation. Invalid Request proof fails closed without creating a Session.

Implementation: `backend/agent/task_runner.py`.
Regression source: `backend/tests/test_task_runner_computer_use_session_admission.py`.
Source commit: `2bee45fd2e97c1219f8197b2651f7547c9ded002`; regression commit: `d0eb3b75b1fb02efeacaa9f8118c020706bc1eb`.
Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-02 — ADR-080 CU-E terminal cleanup exact Request state/status fences (SOURCE + REGRESSION; VALIDATION NOT RUN)

Terminal cleanup retry now accepts only exact built-in Request dictionaries and exact built-in lifecycle status strings. Startup terminal reconciliation validates both snapshot and live lifecycle status types before equality/membership checks. Custom mappings and hostile status values fail closed without callback; independent terminal Requests continue.

Implementation: `backend/agent/core/request_state.py`.
Regression source: `backend/tests/test_request_state_response_contract.py`.
Source commit: `0fc95e9fd15daf8d7eaa025e25bc83f5fa069ac5`. Regression commit: `ba95b107662247b52916aa81c36e52ca0c64f88d`.
Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

## 2026-12-02 — ADR-080 CU-E canonical terminal feedback handoff proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

The live Task Request Operation-scope handoff now requires more than a matching Operation ID and a dictionary-shaped feedback field. Every terminal Operation release path passes the authoritative terminal Operation snapshot into the guard. For a live `awaiting_computer_use` Request, release authorization requires the complete Session event ledger to prove the same Operation ID and succeeded/failed outcome, and the persisted feedback must validate against the Session and exactly equal the canonical digest-bound projection rebuilt from the authoritative terminal Operation. Missing Operation proof, empty/forged feedback, mismatched outcome, malformed ledger or unreadable evidence fails closed and preserves the Request Operation scope for the atomic TaskRunner feedback claim.

Implementation: `backend/agent/computer_use/operation_terminal_verification.py`.
Regression source: `backend/tests/test_computer_use_operation_terminal_verification.py`.
Source commits: `5f82dfa698838c6fbb158391e71d72441b2adc19`, `4bf3239df5c4494594a1f5c75af3cfd7ef8a0923`, `042d45604921dd27e94905eeab87c4720b112805`.
Regression commit: `c71603c3b00a75d499342c21d7a6cb6d96274814`, `5b7d4b13ee7b86cc3a38189103b8fe57c1208214`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation evidence proof fence

Session reconciliation now validates the canonical digest-bound terminal feedback proof and complete verified Action outcome ledger against the bound Session before lifecycle transitions or replay return. Empty/forged terminal attestation dictionaries fail closed without Session mutation. Regression source committed; validation NOT RUN. CU-E remains PARTIAL.

Source: 1e8347b9fece0e7ff5ed4c2037fcbfc6c9e20cd0. Regression: bb09bd260e9491d6fe39907da44fa08cf53137fc.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation replay outcome binding (SOURCE + REGRESSION; VALIDATION NOT RUN)

Session reconciliation replay now requires the durable OperationVerified/Reconciled event to match both the exact Operation ID and the authoritative terminal Operation status. Missing/malformed outcome metadata or same-ID outcome drift fails closed. Regression source committed; tests/static/runtime validation NOT RUN. CU-E remains PARTIAL.

Source: b7b8c9fb7c336a3c4f981a4a81b20b6a382d7ac6.
Regression: 23d87dd429ab55129930ed8a7334b77b5e02a27c.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation proof and feedback handoff release fences (SOURCE + REGRESSION; VALIDATION NOT RUN)

Operation terminal verification now type-fences exact request/Operation/Request/Session snapshots, Action Ledger entries, evidence metadata and the post-claim verifier envelope. The live feedback handoff release guard no longer releases Request Operation scope without an exact matching durable Session event-ledger proof. Regression source committed; tests/static validation NOT RUN. CU-E remains PARTIAL. See the Computer Use Session Contract, ADR-080 and Validation Log.

Source: d8eccc4f2e3b720fa7309383124248beea5998cb, 2f6b5c0cb8d4a48514d90f19bcbe197401612dd4, 8d5bd3c5c25aee1a80d05cd77ef5f7e5ad2a618b, a1667bcdc31a993f847d0dad3eb8f3617eb988a0.
Regression: 6ced02e96ed5bb26eef0751677032d756fb15e43.

---
## 2026-12-01 — ADR-080 CU-E Request snapshot and claim reread proof fences (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup Request snapshot filtering now rejects mapping subclasses and type-checks lifecycle status before comparison. The central feedback path also validates the exact Request snapshot and feedback-claim fields after an atomic claim-transition rejection, before deciding whether work was already dispatched. Malformed proof fails closed without Worker submission or claim cleanup. Regression source is committed; tests/static validation NOT RUN. CU-E remains PARTIAL. See docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md, ADR-080, and Validation Log.

Source: db1de0331808454ddb5c61b3355bee68aa029554, 2190f1c5239de301f781cd1503651a6fe4b78fc4.
Regression: 3feec899bc3f4442278ab057a4d49e3141d3b709, 6909dd0ecdf1e7b3ca58d0412aefb7cb34aecf4a.

---
## 2026-12-01 — Diffusers Batch 3 focused local validation PASS; installation gate remains blocked

Developer-reported local validation now covers the complete focused Batch 3 regression suite: **181 passed, 2 warnings, 19 subtests passed**. Targeted Ruff passed; targeted compileall and `git diff --check` completed cleanly. The two warnings are non-failing: AnyIO/pytest CallSpec2 deprecation and the intentional duplicate ZIP member warning from the archive-rejection regression.

This closes the focused source/test validation gate for the current Batch 3 slice, including sandbox executable allowlist hardening. It does NOT close Batch 3 installation acceptance: the target-host macOS Seatbelt preflight remains blocked by SIGABRT (-6), and wheel-by-wheel human security review plus publisher identity/signature approval remain outstanding. No real package execution, offline installation, Registry publication/activation, MPS inference or Desktop flow is claimed. Desktop bundle-selection remains Batch 4.

Source/test commits: `a6a3344fa05c65b73d1f4d643220b0f511482e1e`, `bb67c5b88a6bef6a672e354abcb137d1b6714530`.
Validation Log commit: `cd116c879ba2352a661d8d5c47e38fae7db75257`; changelog commit: `6789f65b7095d3ad55bf1524b61a3b70ee474b69`; roadmap commit: `349f376e26e3bc597cf648b05c2b9e74c3c43a2e`.

## 2026-12-01 — ADR-080 CU-E exact feedback-ledger proof fence

The central feedback-resume and startup recovery paths require exact built-in ledger containers and event/payload types, and validate candidate Operation identity/status/decision/digest strings before comparison. Matching feedback must be a built-in dictionary; its outcome is type-checked before selecting the approval-rejection branch. Malformed proof fails closed before downstream claim/admission; startup recovery continues independent candidates. Regression source committed. Validation NOT RUN by explicit instruction; CU-E remains PARTIAL.

Implementation: `backend/agent/task_runner.py`; regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commits: `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`.
Regression commits: `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.

---
## 2026-12-01 — Diffusers Batch 3 offline Consent integration (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING; ISOLATION BLOCKED)

Added a private digest-addressed offline bundle store and a distinct Runtime Consent identity for Diffusers offline archives. The review API accepts a selected local archive path plus its detached SHA-256; Backend persists the exact bytes under app-state storage and independently verifies the archive contract. Consent binds bundle fingerprint, archive digest/size, CPython 3.14, target and candidate fingerprint. The provider revalidates the exact stored archive at decision time and immediately before consuming the one-time approval, then invokes the existing managed offline installer. The API checks the published inactive Registry record against the approved bundle provenance.

Integrity-only trust is kept separate from publisher identity, signature and security approval. The review reports approval_ready=false and installable=false; approval is rejected until wheel security review is approved and execution isolation is available. Desktop bundle selection and user-facing review integration remain Batch 4 work. Architecture decision: ADR-128, indexed in docs/03_ARCHITECTURE_DECISIONS.md.

Local validation for this new Consent/store/API slice is pending. The prior 78-test focused result predates this change. The actual macOS Seatbelt preflight remains blocked with SIGABRT; no real package execution, installation, Registry publication, Runtime activation or inference is claimed.
## 2026-12-01 — ADR-080 CU-E feedback-resume entry identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume entry now requires exact built-in string Request/Operation IDs and type-checks the initial stored Request identity, lifecycle status and optional Operation-scope identifier before equality. Invalid identities fail closed before Session/event-ledger access or downstream side effects. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL. Source: `e682f228a37ff629c7e212368669f6be5974c487`; regression: `550bd78ef5665e0ce05e997d905b3e3592b94124`.

---

## 2026-12-01 — CPC-001 Batch 5 evidence consolidation (ACTIVE; NOT CLOSED)

Focused developer-reported validation now recorded: Desktop WebView bridge + Chat image-asset tests **57 passed**; Backend Provider output ingress + Chat asset API tests **28 passed, 1 non-blocking AnyIO warning**; targeted Ruff and compileall passed. These are focused suites only. Full Backend/Desktop regression, local-model non-regression, five-Provider live WebView smoke, and actual image rendering in the same Chat conversation remain pending. CPC-001 stays ACTIVE; see `docs/protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-01 — ADR-080 CU-E feedback-claim identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The atomic feedback-claim transition and Worker dispatch-admission fence now require exact built-in string Request/Operation/digest identities and type-check stored fields before equality. Pre-queued Worker submission rejects string subclasses before task lookup/registration. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL. Source: `6c7e1f7cffc68df47dcf2a8b4549293ebba69c93`, `99a662132bbeea31341d0b96ddf72132887f1706`; regressions: `4558a86a290c839b7099dd45dc316a11cd81a8eb`, `84b47a63962b1026076d250fd2748afb4cd2c455`.

---

## 2026-12-01 — ADR-080 CU-E terminal identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup terminal reconciliation and in-process cleanup retry now require exact built-in string Request identities before equality checks. Malformed pending cleanup keys and non-string live embedded identities fail closed without custom comparison; independent cleanup candidates continue. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL. Source: `de777f92cdfd8794a8c4aa507a2d2292ec84a6d4`; regression: `427e2c41f253fd03e0f9642d8a177dd3c6cbb583`.

---

## 2026-12-01 — CPC-001 Batch 4 Provider-scoped assistant response extraction (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The four non-ChatGPT cloud WebView response paths now use Provider-specific assistant selectors and content boundaries instead of whole-page body text. The extractor selects the last visible assistant root, removes nested duplicate matches and hidden UI/accessibility content, and returns bounded response text. The DOM completion observer uses the same selector profiles and supports appended turns and in-place updates. ChatGPT keeps its correlated network/SSE response path; non-target providers are unchanged. Source: `d4289a605eee98461366c603e85a64b4134acc59` (initial selector-scoped snapshot); deduplication: `af6c69b7696c485509a96fa830f8752bfadd237b` (assistant-root deduplication); non-target compatibility: `7f748421b10536a18bc564e5a272b0fb65515106`; Copilot whole-turn extraction: `0adec4349e06504004f335c1f2de6c17d6515ec3`; primary-selector priority: `4a6a1d7a6ae4f287dba7a45a1e76f83d53ec820f`; tests: `17ab225f6460c314ca7fd2547917d79070e0974f`; Copilot whole-turn regression: `2b1e9b328301c475b8a511dff823a38af1c76bfc`; protocol: `b70b5daf580c98ecf50df4842c074a4c0fc6915c`, `1cc1c418148acd71b0e65b75137252ccac347563`. Local validation is pending; live Provider UI verification remains deferred. Batch 4 remains PARTIAL.

---

## 2026-12-01 — CPC-001 Batch 4 all-provider WebView origin isolation (SOURCE + REGRESSION; FOCUSED DESKTOP VALIDATION PASS)

Desktop now validates the active WebView hostname against the selected cloud Provider before composer mutation or prompt injection. All five Providers and short/canonical IDs are mapped; cross-Provider origins, lookalike suffixes and non-target IDs fail closed with `provider_host_mismatch`. Source: `4085cecae5e85e3d3b9f45655c4ffc9330b820d4`; regression: `33bef7113b8de6234632f3c2ef3adc76d343a209`. Protocol: `7ff172e252787088d6c115854db98554e1b61c81`. Developer-reported focused Flutter command `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` passed **56 tests** (`00:01 +56: All tests passed!`). Live WebView validation remains deferred. Batch 4 remains PARTIAL.

---

## 2026-12-01 — CPC-001 Batch 4 stable DOM completion provenance gate (SOURCE + REGRESSION; LOCAL RETEST PENDING)

Desktop generated-image capture now requires a stable request-correlated DOM completion probe, hidden Stop control, enabled Send control, connected fresh assistant node and positive completion timestamp. Final capture metadata is bound to the probe Request ID and generation and is rejected if any completion fact is stale or incomplete. Source: `126bc9cd90dff72598240031e67e5ae01c8a595e`, `cda291fef6abb073bc651c6c1239d94556512cd8`, `b36903e07e3dd13c2bf880b675fa26f5b67ac871`; regression: `61bda8a6e7bb5011857ce422255d066d2562dc9a`, `7feb7dbe264fccdf351abe86b0311afd5c049394`, `4341ca22455e89f40598949298d905aa231bb909`. Documentation: CPC-001 and ADR-127. Local focused retest is pending; live Provider UI validation remains deferred. Batch 4 remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed on unreadable durable feedback event entries (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now treats ordinary event/payload field-access exceptions as an unavailable durable feedback ledger. It returns `feedback_event_ledger_unavailable` with metadata-only diagnostics before feedback validation or downstream side effects. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `5d68f0986cff58dac32054bb053419c150b7fe82`.
Regression commit: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`.

---

## 2026-12-01 — ADR-080 CU-E isolate unreadable Request/Session binding and lifecycle proof fields (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now fails closed when Request/Session binding, deadline or Session idle-lifecycle field access raises an ordinary exception. It returns `feedback_binding_or_lifecycle_unavailable` before event-ledger reads or downstream side effects. Existing invalid-value and readable mismatch results are preserved. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`.
Regression commit: `b98b5f9ef54705a2771b41a857f7b993520c323f`.

---

## 2026-12-01 — ADR-080 CU-E fail closed on unreadable Request feedback-proof fields (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now catches ordinary exceptions raised while reading Request ID, status or Computer Use enablement from the returned Request snapshot. It returns `request_state_unavailable` with metadata-only diagnostics and performs no Session proof reads or downstream side effects. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `92c554fe441f3fb39852f76286739256f5f22f3e`.
Regression commit: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`.

---

## 2026-12-01 — ADR-080 CU-E isolate startup feedback candidate extraction failures (SOURCE + REGRESSION; VALIDATION NOT RUN)

The startup feedback scanner now performs Request ID and Computer Use eligibility extraction inside its per-candidate exception boundary. A malformed candidate mapping rejects only itself with metadata-only diagnostics; independent candidates continue through the existing central Request/Session/event-ledger/digest/lifecycle proof path. Regression source added. Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `11ca47a5df6bd88a5e25372cad92592f787e23b0`.
Regression commits: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`.

---

## 2026-12-01 — ADR-080 CU-E fail closed on startup feedback snapshot enumeration failure (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now catches ordinary exceptions from the initial Request snapshot enumeration in startup feedback recovery. It returns the established aggregate result shape with zero scanned candidates and one rejected aggregate unit, emits metadata-only diagnostics, and performs no Session reads, claim mutation or Worker/Provider submission.

Source commit: `11a60204ee48542f00a6707710e41e9578b0d920`.
Regression commit: `44d38b6a93a2f59a4aa84c398537eb073249e4b3`.
Validation: NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E isolate live startup Request recovery snapshots (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup Request recovery now isolates deep-copy failures at the later live-state transition boundary as well as initial enumeration. An unreadable ordinary recovery candidate remains unchanged while independent candidates continue. The durable Computer Use completion-recovery path also preserves the Request on live snapshot failure instead of downgrading it to an interrupted failure.

Source commit: `5a6e4569228c433d194b9699019bc4b4e2a5aa2b`.
Regression commit: `01d827292599ef16cbc377544418055fe9b094eb`.
Validation: NOT RUN by explicit user instruction. No tests, static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E isolate startup terminal reconciliation candidates (SOURCE + REGRESSION; VALIDATION NOT RUN)

`RequestStateManager.reconcile_terminal_requests` now validates the exact live Request identity under the admission lock, catches ordinary per-candidate live snapshot-copy failures, preserves unreadable terminal Requests in the pending cleanup retry set, and continues reconciling independent terminal Requests. Identity/state mismatches are skipped with metadata-only diagnostics; callbacks remain outside the Request lock.

Source commit: `6135c41665c2e9fa3644a44be4139b5f29a3f8de`.
Regression commit: `1a67c046afcbf690b753c8d6136eecfdf9094ee4`.
Validation: NOT RUN by explicit user instruction. No tests, static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — CPC-001 Batch 4 source-level WebView capture preflight (LOCAL VALIDATION PENDING)

Centralized Desktop host mapping for the four image-capable cloud WebView Providers, added strict host suffix checks, and bound returned capture metadata to the exact active bridge Request ID, positive capture generation and bounded image count. Added source-level regressions for short/canonical Provider IDs and Backend correlation mismatch. This is not live WebView acceptance: provider-specific DOM selector compatibility, all-five-provider smoke coverage and actual same-conversation image rendering remain pending. Local tests/static checks have not been run; live testing remains deferred until all CPC batches are implemented.

## 2026-12-01 — CPC-001 Batch 3 Image-only Artifact Enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Implemented image-only output enforcement for the four cloud WebView profiles whose fixed capability metadata declares image generation: ChatGPT, Gemini, Copilot and Perplexity. Claude is excluded. Explicit image-only requests receive a dedicated Provider prompt instruction; verified outputs return opaque image markers only plus typed image artifact metadata. Missing/unverified media fails closed with an empty result. Explicit text-companion requests retain text-plus-image behavior. Execution and response-only paths share the enforcement helper. Existing authenticated asset ingress and Desktop marker rendering are reused. No local-model inference, routing, runtime, adapter or output path was changed.

Regression tests cover provider capability scope, explicit text companion intent, prompt enforcement, typed media-only response and fail-closed missing media. Developer-local pytest, Ruff, compileall and diff-check are pending; no PASS is claimed. Live WebView smoke/E2E remains deferred until all CPC batches are implemented. See CPC-001, Provider Contract and Validation Log.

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

Implemented deterministic CSV/XML artifact resolution and validation for the five cloud WebView Providers only. CSV uses strict parsing and rectangular-row validation; XML requires one well-formed document and rejects DOCTYPE/ENTITY declarations. Provider identity is carried through both execution and response-only prompt/validation paths. Cloud strict artifacts suppress parser-derived Action proposals. Regression coverage includes cloud-only resolution, local-provider text fallback, valid/invalid CSV/XML and ProviderBridge behavior. No local-model inference, routing, runtime, adapter or output path was changed.

Source and regression commits are recorded in `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`. Developer-reported macOS focused validation: **23 pytest tests passed** with one AnyIO/PytestRemovedIn10Warning; targeted Ruff reported **All checks passed!**; targeted compileall completed without diagnostics. `git diff --check` was not reported. Batch 2 focused automated validation is PASS. Live WebView smoke/E2E remains deferred until all CPC batches are implemented. See [CPC-001](protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md) and [Provider Contract](protocols/PROVIDER_CONTRACT.md).

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 focused local validation PASS

Developer-reported local macOS validation: focused pytest **31 passed, 1 AnyIO/PytestRemovedIn10Warning, 4 subtests passed**; targeted Ruff initially identified four import/unused-import issues, `ruff check --fix` corrected all four, and the follow-up Ruff check reported **All checks passed!**; targeted compileall and repository-root `git diff --check` completed without diagnostics. The four Ruff cleanups are synchronized in source. Batch 2 focused source validation is PASS. The actual target-host bundle build is still pending, so no real release archive, installability, provenance approval, publisher identity, signature, security approval, Runtime activation or MPS/inference success is claimed. See the release-bundle protocol, implementation roadmap and Validation Log.

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 source + tests committed

Added a dedicated archive builder that reuses the existing macOS CPython 3.14 resolver, PyPI report, hash-pinned lock and downloaded wheelhouse. It creates the v1 self-contained release ZIP with exact manifest/lock/wheels members, a detached archive SHA-256 sidecar, and a release-bundle audit section. The completed archive is reopened and exact member set, manifest contract/fingerprint, lock bytes and wheel size/digests are verified. The legacy wheelhouse archive/audit output remains available for current provenance and structural-review tooling. The builder no longer installs/imports downloaded package code; the previous optional offline install smoke flag was removed because it did not establish the required macOS isolation boundary. Source and tests are committed; developer-local validation and a real target-host build are pending.

Source commit: `9b51171c4a78f36145a608f362eba4a842f95489`; archive-validation follow-up commit: `912a59dfd822e71f5d4cdcbf925ebd372c91399b`. Build success does not imply installability, publisher identity, signature, security approval or Runtime activation. See `docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md`, `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-01 — CPC-001 Batch 1: Desktop Cloud Provider Legacy Isolation (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The Desktop WebView bridge now enforces a Provider-scoped allowlist for the five bundled cloud integrations: `execution` and explicit `planning` remain supported; `semantic_admission`, `chat`, and `question` are rejected before controller lookup. The obsolete ChatGPT fresh-conversation reset state/sequence has been removed. Non-target WebView interaction modes and historical task-result rendering compatibility remain intact. No local-model source, routing, runtime, or adapter files were changed. Flutter tests, Dart formatting/analyzer and live macOS WebView validation remain pending. Contract: [CPC-001](protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md).

---

## 2026-12-01 — Diffusers Offline Release Bundle Contract / Batch 1 focused validation PASS

Developer-reported local validation for the v1 manifest contract: focused pytest **13 passed, 1 AnyIO/Pytest deprecation warning, 4 subtests passed**; targeted Ruff reported all checks passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. Batch 1 contract and focused local validation are PASS. This evidence does not cover bundle build/verification, wheel installation, sandbox, managed Runtime activation, MPS/inference, publisher identity or security approval. Those states remain unverified/false; the macOS sandbox blocker remains unchanged. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

## 2026-12-01 — ADR-080 CU-E isolate unreadable Request snapshots during startup recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.snapshot_requests now copies each candidate independently under the admission lock. A non-dictionary or uncopyable Request is skipped with metadata-only diagnostics without aborting enumeration of other Requests or mutating the skipped state. Valid snapshots still require central Request/Session/event-ledger/digest/lifecycle proof before Worker admission. One regression case was added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: `d7af1f734465c1515b1d250ad6492b2d09dbacf9`, `70f7f2f90e5706ce980dd046baea2582b897f016` (bounded diagnostic identity).
Regression commit: `7d2ffdd317e4029687a7b236b8b27323d4e35ef4`.

---

## 2026-12-01 — ADR-080 CU-E post-Worker refusal proof and claim cleanup hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now fails closed when the Request proof read after a Session-guard Worker rejection fails, confirms terminalization only for the exact Request ID, and checks the exact Operation ID + feedback digest cleanup result after a known pre-registration refusal. False/exceptional cleanup results have distinct stable statuses; no feedback replay is authorized. Three regression cases were added. Validation was NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `f9d803463e76f467323a8f354d9c83c47547dae1`.
Regression commit: `5ff4335b9e69afe28545627492e9d1e8b7437f77`.

---

## 2026-12-01 — ADR-080 CU-E fail closed when feedback claim state cannot be re-read (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the atomic feedback-claim transition reports that it did not commit, TaskRunner must re-read the durable Request to distinguish a matching already-dispatched claim from a rejected/mismatched transition. That secondary RequestStateManager.get is now guarded: ordinary read exceptions return feedback_claim_state_unavailable, with logs limited to Request ID and exception type. No Worker submission or claim cleanup is attempted when the durable claim state cannot be established.

Source commit: 023b5f986df751b8219e87b498445d7b12d07769.
Regression commit: b8ba5393ff79318ef4042ca2050fa5e1773578ee.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed when Request proof lookup fails (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now normalizes ordinary exceptions from RequestStateManager.get to request_state_unavailable. It logs only Request ID and exception type and performs no Session snapshot/event-ledger reads, Request claim/terminalization, Worker registration or Provider continuation after the Request proof lookup fails.

Source commit: 1e02af3139406ce9d455044342c61cd7df810d07.
Regression commit: 3caf5ce8762e25398b555bcc7f724235aa927ee2.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Computer Use feedback dispatch and execution regression follow-up (RETEST PENDING)

The developer-reported cross-domain regression run found 15 failures, 169 passes, 25 passing subtests and one AnyIO/Pytest deprecation warning. The failures exposed one production status-classification mismatch in TaskRunner's durable feedback-claim retry path; the remaining failures were stale/incomplete test doubles or assertions that did not reflect the current contracts (AsyncMock spying, compact JSON, terminal-on-guard-rejection semantics, explicit provider-execution routing and immutable Request/Session identity fields). The production mismatch and affected regression fixtures were corrected on `main`. Ruff findings in the affected RequestWorker and TaskRunner tests were also corrected. The original run remains recorded as FAIL; the corrected batch has not yet been rerun and no PASS is claimed.

Implementation/test commits: `a82fb05b20c7535fda999b864503f3e1a84810df`, `28543577d8709765091da937143b5b6aa7e8ded8`, `62f7d55e961bea8652fd067c309c0fe7695e89ef`, `4bf17a711831f0a6da990f2cc70c843c828bc7f4`, `502bab5e9faed8459be2e65aced06198703ef432`, `0269957a74c7a202652eb61eb9b097324288e0cb`, `d5a3d1c117ce3f51e325d730ec52c8999a254288`, `136f185b2431062c82bdaf221581a4c67c06d91c`.

See `docs/history/VALIDATION_LOG.md` for the developer-reported command/result and pending retest. The related RequestState response-contract test's Ruff findings were subsequently corrected in commit `a1c67c51b4d539fe7cd673893120d64199281a63`. Unrelated Ruff findings in other test modules remain outside this bounded batch.

---

## 2026-12-01 — Diffusers validator import-order correction (RETEST PENDING)

Corrected the single Ruff I001 import-order finding in the offline-validator test module. Developer reported 11 focused tests passing; Ruff, compileall and diff-check must be rerun on the corrected commit. Real wheelhouse validation remains pending; no installation or Runtime activation is confirmed.

---

## 2026-12-01 — Diffusers offline validator: SIGABRT isolation (RETEST PENDING)

The developer's macOS run returned `-6` with no subprocess output. The validator now performs a sandboxed Python/pip preflight and installs wheels one at a time, reporting the exact stage and wheel filename plus signal identity. Local focused validation and the real wheelhouse retry are pending. No offline-install, MPS, CogVideoX, video-export or Runtime activation PASS is claimed. See `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-01 — ADR-080 CU-E validate identity before clearing a refused feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.clear_computer_use_feedback_preparation now validates Request ID as a non-empty string and Operation ID as exactly 32 lowercase hexadecimal characters before entering the admission lock or performing dictionary lookup. It also confirms the stored Request ID matches the lookup key. Invalid identities return False without mutating or persisting Request state. This closes the lower-level cleanup API boundary independently of TaskRunner's earlier input validation and keeps stale/refused-dispatch cleanup bound to the exact Operation ID + feedback digest tuple.

Source commit: 155486f91133458df87a3be2f34c9eb04b03e35d.
Regression commit: 740a5d856e5fe93823b8c4398d40aecd5510b2e8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers validator Ruff boundary correction (RETEST PENDING)

Focused tests passed (9 passed, one unrelated AnyIO/Pytest deprecation warning), but Ruff flagged BLE001 on the CLI exception boundary. The catch remains intentionally broad at this outer CLI boundary to sanitize unexpected errors and avoid raw tracebacks/path leakage; an explicit single-line BLE001 suppression now documents that rationale. Targeted Ruff, compileall, diff-check and the real wheelhouse retry remain pending.

---

## 2026-12-01 — Diffusers offline validator diagnostic follow-up (RETEST PENDING)

The second real wheelhouse attempt still produced only the generic offline_install_command_failed token. The validator now supplies a fallback diagnostic containing the sandbox process exit status when the log is empty, and the CLI surfaces bounded sanitized details for expected and unexpected exceptions. A regression covers redaction of paths and URLs. Developer-local tests/Ruff/compileall/diff-check and the actual wheelhouse retry are pending; no offline installation PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E validate Request ID before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now rejects a missing, non-string, whitespace-only or over-256-character Request ID before RequestStateManager or SessionStore access. This prevents malformed/unhashable identifiers from reaching dictionary-backed Request lookup or adapter calls. The accepted bound matches the existing Task-level Computer Use Request registration contract. Regression source verifies invalid inputs produce invalid_request_id with no Request/Session reads, claim mutation or Worker submission.

Source commit: 2f8624cc695686176f3e9748acbcca2e95622d49.
Regression commit: 71591e895f110cd551e915ae6d487757113fb435.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Backend test collection correction (RETEST PENDING)

The full Backend pytest attempt stopped during collection because of two over-indented fixture assignments in `tests/test_task_runner_computer_use_feedback_recovery.py`. Both indentation defects are corrected on `main`; no production code changed. The full Backend suite must be rerun on the corrected checkout. Evidence and exact command/result are recorded in `docs/history/VALIDATION_LOG.md`. Source commit: `907366aad6ad525597d13cb3f8a6f6a16d6e121c`.

---

## 2026-12-01 — ADR-080 CU-E reject malformed Operation IDs before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now requires the canonical lowercase 32-character hexadecimal Operation ID before reading Request state, Session snapshots or the durable event ledger. Invalid, missing, uppercase, short, long or non-hex identifiers return the stable invalid_operation_id result with no Request/Session/Worker side effects. This keeps malformed identifiers outside the durable feedback-proof and retry-classification path.

Source commit: 5e2aa9c3d1df17aabe74f45eede60a9eb16774fa.
Regression source commit: 57ef8c7ef75c554360caa51a00caa388f3406ed8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers offline validator remediation (REVALIDATION PENDING)

The first developer run found two regression-test failures, three Ruff findings and an offline install failure whose subprocess output had been discarded. Main now fixes duplicate project detection, canonical macOS sandbox path expectations, CLI import ordering and test context style, and captures a bounded sanitized subprocess diagnostic for the next install attempt. Corrected local tests/static checks and the actual wheelhouse install remain pending; no PASS is claimed.

## 2026-12-01 — Diffusers disposable offline-install validation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added a separate validation-only command to test the exact 49-wheel macOS ARM64 CPython 3.14 archive in a disposable venv. It verifies the builder audit and every wheel digest, installs with pip index access disabled, runs pip check and Diffusers/CogVideoX/MPS/video-export smoke checks inside macOS sandbox-exec with network denied, then removes the temporary environment. It does not touch the managed Runtime root or Registry and never activates Runtime. Execution requires explicit acknowledgement because wheel installation executes package code. Local tests/static checks and the actual target-host install smoke are pending; no installation PASS or security approval is claimed. See the Runtime Package Installation Contract and Diffusers external-attestation audit roadmap.

---

## 2026-12-01 — Provider strict-format execution regression follow-up

The ProviderBridge failure reported by the developer was traced to the test MockProvider returning its generic file-operation fixture for a request explicitly requiring Python source. Strict validation correctly rejected that fixture response. The fixture now returns valid Python for the Python-source prompt, and a negative execution-path regression covers malformed Python rejection. Ruff-reported import formatting is synchronized. Follow-up local retest is pending; see `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

Commits: `c0aaf981b5bcb7c486f1ce8534ffce8d25ad6e40`, `ae88fab166cd96d509b16d2f5d8677311e7f8307`, `1e88b65a78088b985eff41af39cadd7baf93db63`.

---

## 2026-12-01 — ADR-080 CU-E exact-digest feedback-claim refusal cleanup (SOURCE + REGRESSION; VALIDATION NOT RUN)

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

## 2026-12-01 — Diffusers 49-wheel structural security review (LOCAL PASS; HUMAN REVIEW OPEN)

The non-executing structural review completed on the actual macOS ARM64 CPython 3.14 wheelhouse: 49/49 wheels passed archive structure, distribution metadata/tag and RECORD integrity checks. Triage: P0=5, P1=11, P2=33; all 49 remain pending human review. Source-code review and malware analysis have not been performed. Security approval, installability and Runtime activation remain false. Local evidence: 7 focused tests passed, Ruff passed, compileall and diff-check passed, and the real 49-wheel scan completed. See docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-01 — Provider strict output-format enforcement (SOURCE + REGRESSION; VALIDATION NOT RUN)

The shared output-only Provider prompt now attaches a deterministic local format contract for explicit JSON-only and Python-source requests. ProviderBridge validates the final untrusted response before returning it: JSON must parse as one complete JSON value; Python must parse as valid source; one outer matching Markdown fence may be removed. Surrounding prose and malformed output fail closed with `provider_output_contract_violation`. Ambiguous requests remain text; image artifacts continue through the separate ADR-127 media-ingress path. Other requested formats remain prompt-enforced only and are not claimed to have syntax-level validation.

Implementation: `backend/agent/execution/provider_output_contract.py`, `backend/agent/execution/provider_bridge.py`. Regression source: `backend/tests/test_provider_output_contract.py`.

Validation: NOT RUN by explicit user instruction. No PASS is claimed. See `docs/protocols/PROVIDER_CONTRACT.md`, ADR-126 amendment in `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-01 — ADR-080 CU-E startup recovery owner-binding fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner startup recovery now validates the immutable Request/Session identity before reading the Session event ledger. A mismatch or ordinary validation exception rejects only the current Request, logs metadata only, and performs no ledger read or feedback resume. The central resume path continues to independently validate ownership and feedback evidence. Regression source covers a mismatched Request ID and asserts no ledger access or resume.

Source commit: 910706617bc034dfda80f7dd18721656af7e24f9; regression commit: 8afb4709b322a8f3d750b06e1ad91d7307ae4e43. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E terminal Session guard read failure (SOURCE + REGRESSION; VALIDATION NOT RUN)

The Session re-read inside TaskRunner's Request-locked feedback terminalization guard now catches every ordinary adapter/storage exception, logs only Request ID and exception type, and rejects terminalization without releasing Operation scope or persisting a Request failure. Regression source covers a backend-specific RuntimeError and exception-detail suppression. Source commit: 5d44d97c8666d9a607d3fd87616fca349d642c49; regression commit: 74ee41887b7ed11108509b3ff47bd1e03afd819d. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E initial Session snapshot lookup fail-closed (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now normalizes ordinary exceptions from the initial SessionStore.find_by_request call to feedback_session_unavailable with metadata-only diagnostics. It performs no event-ledger read or Request/Operation/Worker side effects after lookup failure. Regression source verifies exception-detail suppression and no dispatch. Source commit: fe07f309dd440fcd217d890d66891439f436e08a; regression commit: 6dc07681876aeab771a83f9620a43f51e38eb9c1. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E complete-ledger validation for approval-rejection retry (SOURCE + REGRESSION; VALIDATION NOT RUN)

The already-rejected Operation retry path now verifies the exact Request/Session binding and validates the entire Session event ledger before accepting an ApprovalDecided(rejected) event as CU-E retry evidence. It rejects malformed event-ledger containers/entries, reuses the single validated read, and emits metadata-only diagnostics on lookup failures. TaskRunner continues to revalidate the feedback digest and durable proof before claim persistence or Provider submission. Source commit: a52163860dea016c42711c5ba4add2e0c1ebbf74; regression commit: 6f82cf931d7a3612929d8ec3493cd16ce644de1c. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E metadata-only feedback API diagnostics (SOURCE COMMITTED; VALIDATION NOT RUN)

Both API wrappers around CU-E feedback dispatch now avoid traceback and exception-message logging, preserving the metadata-only Request/Operation/exception-type diagnostic boundary. Source commit: 03886aa44a11a64d02a4d6d98eec3bfe89d69cff. Tests/static validation NOT RUN by explicit request.
---

## 2026-12-01 — ADR-080 CU-E preserve Request scope through feedback admission (SOURCE COMMITTED; VALIDATION NOT RUN)

The approval-rejection API and terminal Operation verification paths no longer pre-release the Request Operation scope when a durable feedback continuation is eligible. The scope remains bound until TaskRunner performs the combined single-save scope-release and digest-bound feedback-claim transition. Non-resumable terminal cleanup retains its existing behavior. Source commits: 1cda45413de5bc94aaa3425db45d3eca1d8f13f3, d22bdbea5c802553b14145124d30bc4b4025395b. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E atomic feedback claim persistence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The CU-E feedback admission path now uses one Request-store save to clear the matching Operation scope and persist the digest-bound at-most-once feedback claim. The previous pair of separate Request-store writes is removed from this path, eliminating the partial state where scope release could persist while claim preparation failed. A reported save failure prevents Worker submission and leaves the in-memory Request snapshot unchanged. RequestStore commits by atomic file replacement, so a post-replacement durability error may leave the complete new snapshot on disk; it cannot leave a partially combined scope/claim state. Regression source covers single-save success and failed-save non-mutation. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.

Relevant implementation:
- `backend/agent/core/request_state.py`
- `backend/agent/task_runner.py`
- `backend/tests/test_request_state_response_contract.py`
- `backend/tests/test_task_runner_computer_use_feedback_recovery.py`

Source commits: `3f2b2a5997cca24a0460dc2142f0333f0e5e3b61`, `75c77d736a6fd5c48b5a33f0506e8b2348f89139`. Regression commits: `bf87a2636106f8c22fad1cc7a38f7f8a514e5ccb`, `75e50026885febfa1d3ca47c73db5c0c4f1004c2`.
---

## 2026-12-01 — ADR-127 Provider WebView image-output transfer (SOURCE IMPLEMENTED; VALIDATION PENDING)

Added a request-bound image-output path for the four cloud WebView Providers whose fixed profiles declare image generation (ChatGPT, Gemini, Copilot and Perplexity; Claude is excluded). Desktop captures only images from the fresh assistant response node, enforces provider-host, request/capture-generation, format, dimensions and byte limits, then uploads bytes through the authenticated `POST /api/v1/chat-assets/provider-output` route. Backend derives conversation ownership from active Request state, fully validates and decodes the raster, stores a transient generated asset with capture-generation metadata, and returns opaque asset IDs. Failed or unacknowledged uploads use a generation-scoped cleanup route. ProviderBridge verifies those references and adds opaque image markers to the assistant result; transcript persistence recursively extracts the nested result. Raw Base64 and Provider URLs are not stored in transcript or passed back through ProviderBridge.

Source commits are on `main`. Focused Backend tests/Ruff/compileall, Desktop format/analyzer/Flutter tests, provider-specific selector review and live macOS WebView-to-Chat image acceptance remain pending. The feature is PARTIAL, not accepted; no PASS or image-delivery E2E is claimed. See ADR-127, `docs/backend/CHAT_ASSET_MANAGEMENT_CONTRACT.md`, `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — ADR-080 CU-E unexpected feedback-ledger read failure hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now treats every ordinary exception from Session event-ledger reads as feedback_event_ledger_unavailable, with metadata-only diagnostics and no Request/Operation/Worker side effects. Regression source added. Tests/static validation were not run by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — Diffusers per-wheel Trust Decision gate (IMPLEMENTED; LOCAL VALIDATION PENDING)

The review-only evaluator rehashes the wheelhouse archive and every wheel, binds the PEP 740 report to the exact builder audit, per-wheel identities and manually reviewed publisher-allowlist hash, and binds P0 GitHub/SLSA evidence to the exact PEP report and external policy hash. Positive PEP results must match the expected repository in the reviewed allowlist. Discovery-only Torch/Accelerate policy cannot be promoted by a repository-only attestation. Legacy reports without these bindings are rejected. No install/import/execute/sign/activation occurs; global publisher identity, signed, installable and Runtime activation flags remain false. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md`.
---

## 2026-12-01 — ADR-080 CU-E atomic final Worker guard rejection terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Final feedback Worker Session-guard rejection now terminalizes the parent Request under the same Request admission/cancellation lock that validates the exact queued feedback claim. The durable feedback claim is preserved, stale claims are not terminalized by this path, and TaskRunner no longer performs a racy post-admission `set_response()`. Regression source covers atomic terminalization, claim preservation and stale-claim rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers P0 test fixture correction

The external-attestation test fixture now includes the required `policy_evidence` values for Torch, Accelerate and Safetensors. Test-module import ordering and nested context-manager Ruff findings were corrected. Developer rerun of pytest, Ruff and compileall on the resulting HEAD is pending; no PASS or real-wheelhouse audit completion is claimed. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — Diffusers P0 external-attestation verifier diagnostic fixes

The P0 verifier now classifies GitHub attestation-by-digest HTTP 404 as `external_attestation_not_found` and uses only `--signer-workflow` for Safetensors because the GitHub CLI signer selectors are mutually exclusive. Regression source is committed. Developer's prior real-wheelhouse report showed no matching attestation for the queried Torch/Accelerate wheel digests and a CLI argument conflict for Safetensors. The corrected verifier has not yet been rerun against the real wheelhouse; local tests and static validation are pending. No publisher identity, signing or installability promotion is made. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — ADR-080 CU-E atomic feedback terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Deadline/session-expiry and iteration-budget exhaustion now use one RequestStateManager admission-lock transition. The exact Session revision/lifecycle is re-read under that lock, then the failed Request response and Operation-scope release are persisted in one Request-store save. Regression source covers atomic scope release and stale Session-guard rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-127 cloud WebView image-output ingestion boundary (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

Accepted a narrow exception to ADR-083 for user-requested image outputs from the five built-in cloud WebView Providers. The intended direction is WebView → authenticated Desktop bridge → local Backend ChatAssetManager → same Chat conversation. The policy explicitly forbids local-to-cloud image upload, Backend fetching Provider URLs, remote persistence/sync, Computer Use media, and implicit asset persistence. Request/capture-generation correlation, active Request/conversation verification, bounded JPEG/PNG/WebP bytes, full Backend raster validation and explicit-save-only persistence are mandatory. Existing ChatAssetManager, authenticated API and assistant image asset card are reusable, but current Provider WebView response remains text-only. No extraction, transport, Backend ingress, Chat wiring, tests or E2E are implemented or validated by this architecture commit. See ADR-127 and the updated multimodal, Chat Asset and Desktop WebView contracts.

## 2026-12-01 — Diffusers P0 external GitHub attestation verifier (SOURCE + REGRESSION; LOCAL P0 RUN / VALIDATION NOT RUN)

Added a standalone P0 verifier, regression tests and policy for `torch==2.15.0`, `accelerate==1.16.0`, and `safetensors==0.8.0`. It revalidates exact local wheel bytes and PyPI release metadata, then uses GitHub CLI 2.106.0 for SLSA v1 verification. Safetensors is constrained to canonical repository `safetensors/safetensors`, workflow `python-release.yml`, and tag `v0.8.0`; Torch and Accelerate remain discovery-only pending exact workflow identity review. No wheel is installed/imported/executed; publisher identity, signing and installability flags remain false. Public Safetensors attestations provide a promising upstream signal, but exact local wheel verification has not yet run because the developer wheelhouse ZIP was unavailable. Tests, Ruff, compileall and diff-check are NOT RUN. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — ADR-080 CU-E terminal cleanup metadata-only diagnostics (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager terminal Session cleanup now logs only Request ID, terminal Request status and exception type. Cleanup failures still enter the pending retry set and do not roll back the already-durable Request terminal state. Regression source verifies exception text/traceback suppression and successful retry bookkeeping. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E ambiguous Worker submission diagnostics (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner preserves the durable at-most-once feedback claim and re-raises an ambiguous RequestWorker submission exception, but now logs only Request ID, Operation ID and exception type. Raw exception messages and tracebacks are excluded because submission exceptions may contain sensitive feedback/provider payloads. Regression source asserts metadata-only logging while preserving exception propagation. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — Diffusers external wheel attestation audit design (DESIGN ONLY; IMPLEMENTATION NOT RUN)

Defined a separate digest-bound external-attestation audit for the 20 wheelhouse distributions without PyPI PEP 740 provenance. Priorities: torch 2.15.0, accelerate 1.16.0 and safetensors 0.8.0. The design separates GitHub Artifact Attestations/Sigstore evidence from PyPI provenance, requires exact local wheel SHA-256 and independently reviewed repository/workflow policy, and keeps publisher identity, signing and installability unpromoted. Full scope, package inventory, statuses, report contract, security controls and tests: docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md. No implementation or validation PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E mandatory Session guard at Worker admission (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestWorker now rejects pre-queued Computer Use feedback admission when the Session guard is missing. The guard runs under the Request admission/cancellation lock before Task creation and validates the exact Session revision/lifecycle, Request binding and deadlines. False results or exceptions create no Task; TaskRunner preserves the claim and fails the Request closed. Regression source covers missing, rejected and exceptional guards. Tests/static validation NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E final Session guard at Worker registration (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestWorker now runs a read-only exact Session guard inside the same Request admission lock that registers the feedback continuation Task. The guard compares Session ID/revision/status, cancellation and active-operation state, Request/Session identity and deadlines. A stale or unreadable Session creates no Task; the durable claim is preserved and the parent Request fails closed. Regression source covers stale Session and guard-error rejection. Tests/static validation NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E Session revision compare-and-claim fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now re-reads the owning Session inside the Request admission lock immediately before releasing the Operation scope and persisting the feedback claim. The exact Session ID/revision/status, cancellation state and active-operation fields must still match the snapshot whose durable feedback was validated. A stale or changed Session fails closed before claim or Provider submission. Regression source covers a Session revision/status change in the validation-to-claim window. Tests/static validation NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E complete feedback event-ledger validation (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now validates every event entry in the durable Session ledger before selecting the feedback event. A malformed earlier entry can no longer be hidden by a valid matching event later in reverse scan. Invalid ledgers fail closed before Operation-scope release, Request terminalization, feedback claim or Provider submission. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E feedback admission outcome after Task registration (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestWorker now distinguishes an admission exception before Task creation from an exception after the feedback Task has been registered. A registered Task remains accepted; its coroutine and durable at-most-once claim are preserved, and the Request is not falsely terminalized as a refused submission. Regression source covers an admission wrapper that raises after invoking the registration callback. Tests/static validation NOT RUN; CU-E remains PARTIAL. See ADR-080, the Computer Use Session contract and Validation Log.
---

## 2026-11-30 — ADR-080 CU-E startup recovery ledger validation and safe diagnostics (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup feedback recovery now rejects non-list ledgers and non-object event entries before candidate selection. Recovery exception logs expose only Request ID and exception type, without traceback or exception message content. Regression source covers malformed ledgers and metadata-only error logging. Tests/static validation NOT RUN; CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E unreadable feedback-ledger fail-closed handling (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now converts Session event-ledger read failures and invalid ledger container shapes into feedback_event_ledger_unavailable. It preserves the Request Operation scope and does not terminalize, claim, or submit Provider feedback when durable proof cannot be read. Regression source covers an I/O failure. Tests/static validation NOT RUN; CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E terminal Session expiry dispatch fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

A durable Session status of `expired` now blocks feedback continuation even when the persisted deadline timestamp is in the future. TaskRunner validates the exact durable feedback and Request/Session binding, releases only the matching terminal Operation scope, and terminalizes the idle Request with `computer_use_session_expired`. No feedback claim or Provider Worker submission occurs. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-01 — ADR-080 CU-E approval-rejection consent boundary in Provider continuation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The CU-E continuation prompt now distinguishes durable user approval rejection from execution failure and prohibits repeating, paraphrasing, splitting, or automatically re-proposing the rejected Operation or an equivalent effect. Any later UI mutation still requires a new bounded Operation and separate explicit approval. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

Source: 8425da6e6146f4d5b0f3011b61f6accce6a6b147; regression: d1e4e178934627daef999bed77123d21565115f2.

---

## 2026-12-01 — ADR-126 Cloud WebView output-only request flow (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The five built-in cloud WebView Providers now have immutable, code-owned Capability Profiles. Their API records code_owned=true, rejects manual overrides and Desktop renders them read-only. Generic requests no longer ask a cloud Provider to classify CHAT/QUESTION/TASK/PROJECT; they pass through the local request gate and use a shared output-only prompt contract. Non-executable requests route directly to ProviderBridge.respond without conversation labels. Explicit mission:/project: prefixes remain local compatibility commands.

Provider capability evidence and official references: docs/protocols/PROVIDER_CAPABILITY_TAXONOMY.md. Active Provider request contract: docs/protocols/PROVIDER_CONTRACT.md. Architecture decision: ADR-126 in docs/03_ARCHITECTURE_DECISIONS.md. Historical semantic-admission documentation is marked superseded.

Important limitation: the generic WebView bridge is still text-oriented. Prompting a Provider for an image does not yet deliver a binary image artifact into MYAGENT; typed media capture/transfer/rendering and live E2E remain open.

Backend tests, Ruff, formatting, compileall and live WebView E2E were NOT RUN. No PASS is claimed. Latest source commit: 6ea29b881b61604fd934675207a38b1807117e7e. Validation details: docs/history/VALIDATION_LOG.md.

---
## 2026-12-01 — ADR-080 CU-E terminal cleanup snapshot isolation and live-state revalidation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Terminal cleanup retry now consumes isolated Request snapshots captured under the admission/cancellation lock. Startup reconciliation enumerates a consistent snapshot and revalidates live Request identity/status/Computer Use eligibility before invoking Session cleanup outside the lock. Regression source covers stale candidate rejection and callback mutation isolation. Tests/static validation NOT RUN; CU-E remains PARTIAL.

Source: 75093e4197a372fa24bee7d715ce4bcad2f9e504; regression: b7b4abb3507b9b1485143bfaddc25bd468c9870d.

---

## 2026-11-30 — ADR-080 CU-E restart recovery live-state compare-and-persist fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Interrupted Request recovery now captures a lock-consistent deep-copied candidate snapshot and revalidates each live Request status under the same lock immediately before terminal persistence. Stale recovery cannot overwrite a concurrent lifecycle transition; terminal cleanup callbacks remain outside the lock. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

Source: eabbb5347d9827da02cc170b9f74d0b6eb1b42ec; regression: 9e3566ef105a174ceb02f72fff0917d39746ac96.

---

## 2026-11-30 — ADR-080 CU-E interrupted feedback-claim restart classification (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Restart recovery now identifies a structurally valid queued CU-E feedback claim as computer_use_feedback_dispatch_interrupted, preserving the durable claim and failing closed without replay. Other or malformed interrupted Requests keep the generic restart reason. Regression source added; tests/static validation NOT RUN. CU-E remains PARTIAL. See ADR-080, the Computer Use Session contract and Validation Log.

Source: 0465444f1287a3b18a88dbde4cf9571cdf087bd8; regression: 080a749f9d18c774ebd2b199bfd5ee97092cb587.

---

**Commit evidence:** implementation `64b828ba88be31accaa123f7a26e60e0ae977c37`, `51da3414b83be720fbebbcef3cdc4141023d0f7a`; regression source `e0e38b32259a1b5c7006c09dede9fbdc7a20ec45`, `d406beb6aeee94030f9382b2f473133a62e4e441`. Validation NOT RUN; CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E atomic feedback Worker admission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The pre-queued feedback path now validates its exact durable claim and registers the local RequestWorker task under the Request admission/cancellation lock. Cancellation either wins before task creation or observes the registered task. Regression source covers lock exclusion, digest mismatch and immediate cancellation. Tests/static validation not run; CU-E remains PARTIAL. See docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-30 — ADR-080 CU-E startup recovery snapshot isolation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now enumerates startup feedback-recovery candidates using a lock-consistent, deep-copied RequestStateManager snapshot instead of directly iterating the mutable Request dictionary. Request `get` and `list_requests` reads use the same lock. Candidate snapshots are not trusted as dispatch authorization; the exact Session event, digest, identity, deadline, lifecycle and feedback claim are revalidated in the central resume path. Regression source committed; tests/static validation not run. CU-E remains PARTIAL. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Provider output-only final import-spacing cleanup (LOCAL RECHECK PENDING)

**Scope:** `backend/agent/execution/provider_bridge.py` and `backend/agent/runtime/application_intent_integration.py`.

**Evidence:** Developer-provided `ruff check --select I --diff` output identified exactly one extra blank line after each module's import block. Both whitespace-only findings were corrected directly on `main` (`6c53c2b4ca8ab6ea3a585648f4f6717f1519f063`, `18668ad3b8148a9fa8816c789bf5cfc5ea089e50`). The developer's 45 focused pytest tests passed before these final whitespace-only changes. No Ruff, pytest, compileall, or diff-check rerun after these two commits has been reported; final lint status remains PENDING and no post-cleanup PASS is claimed.


## 2026-11-30 — ADR-080 CU-E pre-approval terminal-condition admission fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Task-level Operation proposal admission now requires success conditions to exactly match trusted Action Descriptor postconditions and the shared terminal-verifier supported set. Unsupported or Action-unbound conditions are rejected before durable Operation creation; idempotent retries are revalidated. The macOS verifier and terminal finalizer share one immutable condition-to-state mapping. Tests and static validation NOT RUN; CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E trusted catalogue postcondition grammar (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Trusted Action Descriptor Catalogue construction now rejects non-canonical postcondition_id values using ^[a-z][a-z0-9_]{0,127}$, aligning the registration boundary with the CU-E feedback contract. Regression source covers invalid hyphen, whitespace and uppercase forms. Tests and static validation NOT RUN; CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E canonical feedback condition identifiers (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Operation feedback construction and replay validation now require machine condition identifiers matching `^[a-z][a-z0-9_]{0,127}$`. This rejects free-form Provider-authored natural language even when normalized, bounded and re-digested. Trusted Backend catalogue extensions must follow the same grammar for postcondition IDs. Regression source committed; tests and static validation NOT RUN. CU-E remains PARTIAL.

Source: `0e99b4afee1fd135149d45cbb24915591aef0a85`; regression: `1ddef39199360058270918d8142ada3ce59f2f4d`.

## 2026-11-30 — ADR-080 CU-E feedback prompt data-boundary hardening (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The CU-E continuation prompt now explicitly treats every string and identifier in the digest-validated feedback JSON as data rather than instructions or policy overrides. Provider-authored condition descriptions cannot authorize disclosure, bypass approval, repeat Operations or mutate UI. A new UI mutation still requires a new bounded Operation and separate explicit approval. Regression source is committed; tests and static validation NOT RUN. CU-E remains PARTIAL.

Source: `f0ade9831a7e728b0d44685be58b2f8b939e2f90`; regression: `f94b58665943834891adb1b61f89ab2a9bbd6480`.

## 2026-11-30 — PEP 740 verifier finalization update (PARTIAL VALIDATION)

The provenance tool now requests the documented PyPI Integrity API media type and has a regression assertion. Its isolated mocked test harness reports 7 passing tests and compileall succeeds. Ruff and real target-host provenance verification remain pending; no trust or installability state is promoted. See the Diffusers dependency audit roadmap for usage and remaining gates.

## 2026-11-30 — Diffusers PEP 740 provenance verification tooling (SOURCE COMMITTED; LIVE REVIEW PENDING)

Added a review-only verifier for the existing macOS arm64 / CPython 3.14 wheelhouse. It checks local wheel bytes against the builder inventory and exact PyPI release metadata, retrieves per-file PEP 740 provenance, and invokes the PyPI attestation verifier only against a human-reviewed expected publisher repository. No Runtime trust, signed status, or installability is promoted. Local isolated harness: 7 tests passed and compileall passed; Ruff and actual target-host verification remain pending. Details and command: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`.

## 2026-11-30 — ADR-080 CU-E RequestWorker feedback-claim admission fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The pre-queued RequestWorker boundary now independently validates the exact durable CU-E feedback Operation ID and digest, Request identity, Computer Use enablement, queued lifecycle and queued feedback-claim state before creating the execution task. TaskRunner passes the exact claim identity. Missing, malformed, mismatched or non-Computer-Use claims fail closed; normal submissions are unchanged. Regression source is committed. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `98d3360aea3163dd72f531839227aef985653554`, `9be8935d57b0d9da562516ff9bb319d2a84af415`; regression: `3aba02541efabbbc685fd97d1aca187ea7486dbd`, `03f136773059b8cb45405cfeb03ab139d96189b8`.

## 2026-11-30 — ADR-080 CU-E startup recovery claim-validation fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Startup recovery now sends every durable feedback candidate through TaskRunner's central resume validator, including Requests with a pre-existing feedback Operation ID claim. The former Operation-ID-only shortcut is removed. Digest, queued claim state and Request lifecycle must all validate before a duplicate is acknowledged; mismatches fail closed without a second Provider submission. Regression source covers mismatched and exact pre-existing claims. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `cb88946b08b48f1666b59e3a0e4c381f44c59198`; regression: `afa5c528853e077f5ffa9daf34e1dcb8bfe2e762`.

## 2026-11-30 — Diffusers dependency provenance review (PARTIAL)

PyPI file-level publish attestations were spot-checked for the resolved `huggingface-hub==2.5.0`, `httpx2==2.17.0` and `httpcore2==2.16.2` wheels. Only 3/49 artifacts are reviewed; no trust promotion or installation approval follows. Remaining artifact provenance, licenses/native dependencies, Hub HTTP compatibility and target-host offline smoke are pending. Details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`.

## 2026-11-30 — ADR-080 CU-E duplicate feedback claim digest binding (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

A concurrent duplicate feedback dispatch is now acknowledged only when the persisted Request claim matches the exact Operation ID and feedback digest, has state `queued`, and the Request is `queued` or `running`. Matching only the Operation ID is insufficient. A mismatched digest or claim lifecycle returns `feedback_dispatch_claim_mismatch` and does not submit another Provider turn. Regression source covers exact and mismatched duplicate claims. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `de16b2ed9d5437b504d0be39174ad2be3cb5a414`; regression: `5b2ccb56401cf660c820c6cb0cd486d77fefd21b`.

## 2026-11-30 — Diffusers PyPI empty Requires-Python metadata compatibility (SOURCE + REGRESSION COMMITTED; VALIDATION PENDING)

The direct PyPI resolver now treats an empty upstream `Requires-Python` string as no declared constraint for both pinned root releases and transitive dependency releases, including wheel-file metadata. Non-empty PEP 440 constraints remain validated; malformed types and oversized values remain fail-closed. Regression coverage exercises root and dependency selection with the observed `mpmath==1.3.0` metadata shape. Developer-local tests, Ruff, compileall, diff-check and a live resolver retry are pending; no end-to-end resolution or installation is claimed.

Source: `53fbe41ed58d17258da89b4c46893dcde0730574`; regression: `5a32f9cdca0dfb030b43037dc512870f2557af8c`.

## 2026-11-30 — ADR-080 CU-E feedback continuation iteration-budget fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

On the non-expired feedback-continuation path, before releasing the exact terminal Operation scope or claiming/queuing Provider work, TaskRunner verifies that the Session resource budget matches the canonical policy and that another Iteration is available. At 20/20, the Request is terminalized as failed with `computer_use_iteration_budget_exhausted`; malformed budget state fails closed without scope release or dispatch. The final permitted iteration (19/20 before increment) remains eligible. Deadline terminalization follows its separate verified-feedback path. No Provider continuation is queued beyond the Session budget.

Regression source covers exhausted budget, malformed budget and the last permitted iteration. Tests and static validation NOT RUN by explicit instruction; CU-E remains PARTIAL. No PASS is claimed.

Source: `0ca4a9d5f12a3ee1e44ed7d49cb9ce28fd786457`; regression: `701e8c653674e4dceb5f928ba8a0f72a34172553`, `a8aecf9e43b435498c7ddabf473b098fa3a1e461`.

## 2026-11-30 — ADR-080 CU-E terminal Session expiry with durable feedback (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner accepts a terminal `expired` Session for expiry closure only when the exact durable OperationVerified/Reconciled or rejected ApprovalDecided event is found and its feedback projection/digest validates. Deadline time is sampled after validation. Immutable Request/Session identity, idle lifecycle slots, non-cancellation and no-admitted-Action checks remain mandatory. Missing feedback and active/unknown Operation state remain fail-closed. No Provider turn, Action or Operation is replayed.

Regression source covers terminal expired Session feedback. Tests and static validation NOT RUN by explicit instruction; CU-E remains PARTIAL.

Source: `c5c3c3a360265bbb0b7427b8b1d4d0f78a88920a`; regression: `355b936eca88f0bf9de3cad09b29470d68d681cc`.

## 2026-11-30 — ADR-080 CU-E expiry closure requires durable feedback proof (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expiry terminalization now occurs only after TaskRunner finds the exact durable feedback event for the requested Operation and validates its projection/digest, in addition to the immutable Request/Session identity, idle-slot, cancellation and Action-admission fences. A missing or invalid event cannot cause an expired Request to be terminalized. The exact terminal Operation scope is released before the bounded failed Request response; existing terminal cleanup reconciles the Session. No Provider turn, Action or Operation is replayed.

Regression source covers idle expiry, active-Operation exclusion and missing durable feedback. Tests and static validation NOT RUN by explicit instruction; CU-E remains PARTIAL and no PASS is claimed.

Source commits: `fb4485a05122470c52c7b53926e7480cf980f2ce`, `8dc036b2b52ff1fbdaaaca3abebfbc151afbe164`. Regression commits: `b8000ea9f146a75158c215f6267a5e86c6e480f6`, `645e729944288bf46c8d49666999f532f66b5dfe`, `3ee26177a34d4edddd5e09c72215fd8c7c8cf89b`.

## 2026-11-30 — ADR-080 CU-E expiry closure requires durable feedback proof (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expiry terminalization now occurs only after TaskRunner finds the exact durable feedback event for the requested Operation and validates its projection/digest, in addition to the immutable Request/Session identity, idle-slot, cancellation and Action-admission fences. A missing or invalid event cannot cause an expired Request to be terminalized. The exact terminal Operation scope is released before the bounded failed Request response; existing terminal cleanup reconciles the Session. No Provider turn, Action or Operation is replayed.

Regression source covers idle expiry, active-Operation exclusion and missing durable feedback. Tests and static validation NOT RUN by explicit instruction; CU-E remains PARTIAL and no PASS is claimed.

Source commits: `fb4485a05122470c52c7b53926e7480cf980f2ce`, `8dc036b2b52ff1fbdaaaca3abebfbc151afbe164`. Regression commits: `b8000ea9f146a75158c215f6267a5e86c6e480f6`, `645e729944288bf46c8d49666999f532f66b5dfe`, `3ee26177a34d4edddd5e09c72215fd8c7c8cf89b`.

## 2026-11-30 — ADR-080 CU-E expired feedback lifecycle closure (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now terminalizes an expired feedback continuation only after validating the exact Request/Session identity, idle Session slots, non-cancelled state and absence of an admitted Action. It releases only the exact terminal Operation scope, then fails the parent Request with the bounded reason `computer_use_feedback_deadline_elapsed`; the existing terminal callback reconciles the Session. Active/unknown Operation state remains fail-closed and is not terminalized by this path. No Provider continuation, Action or Operation replay occurs.

Regression source covers idle expired feedback terminalization and the active-Operation exclusion. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commit: `fb4485a05122470c52c7b53926e7480cf980f2ce`. Regression commits: `b8000ea9f146a75158c215f6267a5e86c6e480f6`, `645e729944288bf46c8d49666999f532f66b5dfe`.

## 2026-11-30 — Diffusers direct PyPI root wheel selection (FOCUSED LOCAL VALIDATION PASS)

The resolver regression is locally validated on macOS: 12 focused pytest tests passed; targeted Ruff reported `All checks passed!`; targeted compileall completed without diagnostics. Pytest emitted one non-failing AnyIO deprecation warning. The four pinned roots are selected using canonical project identity, exact parsed version and CPython/macOS arm64 compatibility tags. Live PyPI acquisition, managed offline installation and model inference remain unverified. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-11-30 — Diffusers direct PyPI root wheel selection fix (FOCUSED LOCAL VALIDATION PASS; see developer-reported evidence above)

The direct PyPI resolver now selects all four pinned root distributions using canonical project identity, exact parsed wheel version and the same ordered CPython/macOS arm64 compatibility tags used by dependency resolution. Removed the incomplete root-project regex map and the stale hard-coded Diffusers 0.32.2 filename. Missing compatible wheels and equal-best ambiguous candidates fail with bounded resolver errors. Regression source exercises the full four-root resolver path and rejects incompatible-platform and unpinned-version wheel filenames.

Source: `backend/agent/inference/diffusers_pypi_acquisition.py`; tests: `backend/tests/test_diffusers_runtime_installation.py`. Local pytest/unittest, Ruff, compileall and diff-check have NOT RUN in this environment; no PASS is claimed. Live PyPI resolution, managed offline installation and inference remain unverified.

## 2026-11-30 — ADR-080 CU-E ambiguous feedback queue submission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now preserves the durable Request feedback claim when RequestWorker submission raises an exception. An exception does not prove that queue acceptance failed; clearing the claim could dispatch the same feedback twice. Only an explicit `False` submission result releases the preparation claim for the existing bounded retry path. Ambiguous outcomes remain fail-closed and are not replayed. No Action or prior Operation is replayed.

Regression source adds coverage for an exception after the feedback claim is prepared and asserts that the claim is not cleared. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commit: `206f5aabb79dfe480f42c434d1e859fa64928ab0`. Regression commit: `7d43690d79a6aaa4b2f56dd050cc2bb54926448a`.

## 2026-11-30 — ADR-080 CU-E durable feedback startup recovery (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Startup now scans persisted non-terminal Task Requests for the latest durable OperationVerified/Reconciled or rejected ApprovalDecided feedback event. It resumes only an exact Session-bound event through TaskRunner's existing identity, digest, deadline, cancellation and lifecycle validation. The exact Request Operation scope release is idempotent, repairing a crash after the Session event commit but before the API release. A persisted feedback claim suppresses duplicate dispatch. No Action or prior Operation is replayed.

This is bounded at-most-once recovery: if the feedback claim was durably stored before queue submission, a restart will not submit it again. A Request interrupted after accepted queue submission remains subject to existing fail-closed Request restart recovery; this change does not claim exactly-once Provider execution.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commits: `e3ba182422cf0ba399d941c1a047167bbb3f8877`, `0894162ec472a89aa2420a67ec80daea3d20aafd`, `b571a8f7b5eb34c168d26481753295dcd3dec955`. Regression commit: `cefa3a8d28bbd4102e2097c11022f84af07e906a`.

## 2026-11-30 — ADR-080 CU-E approval-rejection feedback (PARTIAL; VALIDATION NOT RUN)

Task-level Operation decisions now append a Request-fenced, revision/CAS-protected ApprovalDecided event to the owning Session. A user rejection carries a small versioned feedback projection bound to the exact Session, Request, Conversation, Provider, Model, Provider/policy fingerprints, Operation digest and durable decision timestamp. Session replay validates the projection digest and identity; rejection clears only that Operation slot and leaves the Session ACTIVE, distinct from Action/Operation execution failure and parent-Request rejection.

After the rejection event is durable, the Request Operation scope is released and TaskRunner routes the bounded feedback to the same Session-bound Provider/Model. The existing Request-fenced feedback claim makes dispatch idempotent; if queue submission is refused, the released-scope retry path first requires the matching durable ApprovalDecided event. No Action is executed, repeated or implicitly approved. Legacy per-Operation approval records without a Task-level Computer Use Session retain their existing decision path.

Regression source covers the rejection projection, digest/identity tampering, distinction from execution failure and the durable approved-decision Session event. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction; no PASS is claimed. CU-E and ADR-080 remain PARTIAL.

Source: `backend/agent/computer_use/operation_feedback.py`, `backend/agent/computer_use/session_domain.py`, `backend/agent/task_runner.py`, `backend/api/computer_use_approvals.py`; regression source: `backend/tests/test_computer_use_operation_feedback.py`, `backend/tests/test_computer_use_operation_api.py`.
Implementation commits: `2c3e0687dba04b17bfb77226ca79f4abfaeb6fd1`, `ad4e1506bda5c44d845416845e7f7628a0cfb2d9`, `1c98bd00fb7f3c5140acf4d581ccd010a88afd65`, `be0e918215ab8e5458c2412e1d0e1b68d809d439`, `43adfdf9d6b214d8a3fab9e49ec1381333bf887b`, `fb25870acb50d3f83b2b16e5b151319c47a41911`, `840e29ebefea5fbd9e9478a759c8e08c0877745a`, `83d43ea0219b2ca724ae5803ead9e3a8d0e4a99b`, `cb14d5d271dd08440369933a45e0659af283884f`, `12adc5e847debef06d77e981a9ee4aa23f36b7ac`, `3eafedc88dc97f337d5b695e5eb33a6215510c79`, `6b392691153d09659279e1338ace7eb5a4ab4cbe`. Documentation sync checkpoint: `af65db4dab3db6bd80a6e73fa8072b0540915794`.
## 2026-11-30 — ADR-080 CU-D RequestWorker trusted dispatch integration (PARTIAL; VALIDATION NOT RUN)

Registered one reviewed immutable Provider Tool schema: `propose_operation`. Its argument contract is deliberately narrow: one application target and exactly one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` Action; no Workspace paths, content bindings, visual capture, remote disclosure, arbitrary Actions or Provider-authored approval. The existing `OperationCoordinator` is its only trusted consumer path and persists a pending user-approval Operation; it does not execute an Action.

`AgentContainer` now composes that closed Registry and installs the approval-store-bound `TrustedProviderToolConsumer` into the production `RequestWorker` from the Computer Use approvals API composition. `ExecutionEngine` returns the typed durable admission receipt to RequestWorker rather than prematurely reporting dispatch unavailable. RequestWorker verifies exact turn correlation, invokes the Consumer off the event loop, validates the typed Tool Result, closes the Session interaction/iteration, and leaves the parent Request in `awaiting_computer_use` only when the exact Operation ID is durably bound. If no Consumer exists or a call is rejected, the existing fail-closed rejection path remains. The Tool Result is not sent back to Provider; CU-E feedback/replanning remains separate.

No Action is executed and no user approval is bypassed. No observation Tool is registered because the current code does not supply a trusted Backend application-authorization resolver for Provider-selected targets. Regression source added for the closed schema and RequestWorker→Consumer→pending-approval flow. Tests, lint, formatter, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source commits: `fc3848b8aac1db712485a780306f3e8b7d0944b9`, `5d325cb72ea85176aeda9898f68dc36d2d17b0b1`, `7e09ed2ae08fc4030993e7c92ff88caa44f1438c`, `bb0ba84340e2b918362527694f2d6cd20bc09524`, `688f412d1f7905268c773c787229e12938405dfe`. Regression commits: `50300ca2836a1a2e98101e89c1138dfe8a852a0a`, `a567fd5752e449ce069427b600591df9f28c2bd3`, `94058f267380e27b22baac17a3c72dbe208115b5`.

---

## 2026-11-30 — ADR-080 CU-D implementation progress (PARTIAL; VALIDATION NOT RUN)

Source added for `TrustedProviderToolConsumer`, `OperationCoordinator` and AgentContainer composition. The consumer requires exact durable admission correlation and trusted Registry/handler binding. The coordinator validates the effective Action policy, binds the Operation to the Request's `awaiting_computer_use` state, and records Session proposal lifecycle under the Request fence. Default Registry remains empty; RequestWorker's fail-closed no-dispatch behavior is unchanged. This does not enable Provider Tool dispatch or Action execution. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`. Regression source added; validation NOT RUN.

---

## 2026-11-30 — ADR-080 CU-C Observation Integration source seam (PARTIAL; VALIDATION NOT RUN)

Added and composed `ObservationToolResultAssembler` as a trusted, bounded projection seam. It correlates one admitted `observe_application` call with the exact live Session iteration/interaction/Tool Call and Request binding; limits the application target to Backend-authorized scope; resolves request-owned AX snapshots; redacts secure/editable and obvious credential/OTP values; and optionally joins one-shot visual evidence only under the exact approved Operation and Desktop capture consent. It emits one typed `ProviderToolResult` containing metadata and opaque references only—never image bytes—and independently reports local/API processing consent without dispatching image inference. Dual local+API consent is rejected to prevent fan-out. Publication is fenced against Request cancellation and Session revision drift.

This is a partial CU-C source slice, not an enabled Tool: the production Tool Schema Registry remains empty and the dispatcher is still fail-closed. CU-D's trusted consumer/Operation Coordinator is required to invoke it from Provider Tool Calls. No capture, image processing/disclosure, Action, Workspace access or new approval authority is introduced. Regression source: `backend/tests/test_computer_use_observation_tool_result.py`. Tests, lint, formatting, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source commits: `d962ae751ea304a4cc073e70b607eb764ce63d06`, `03225be85ddffc65e11b2531b7f134b6cfc3bced`, `91e959e6b3fee30ba71803f4b1325dcf846e7adc`, `e80a4a4f768adb36d1581baf38bd0d5766484e27`. Regression source: `75561afd801b60ed0fb1fd3d9b2b9e97d635fd93`.

Next: complete the CU-C→CU-D handoff with the trusted Tool consumer and Operation Coordinator; keep the Registry empty until that dispatch boundary is implemented and reviewed.

---

## 2026-11-30 — ADR-080 CU-B source implementation status (VALIDATION NOT RUN)

CU-B's normative scope in sections 7.1 and 10.1 of `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` is now source-implemented on `main`: exact-model OpenAI Chat Completions v1 / Ollama Chat v1 configured discovery; trusted Chat-specialty and Provider/Model/fingerprint profile resolution; Request-fenced Session-bound capability negotiation; typed Provider turn context through RequestWorker → ExecutionEngine → ProviderBridge; strict paired request projection/response decoding; durable Request-bound Tool Call admission; and fail-closed rejection/turn closure when no trusted dispatcher is composed. The default Tool Schema Registry remains empty by design, so no Tool is advertised or sent. This does not implement dispatch, Operation coordination, Action authorization, Workspace access, or feedback/replanning; those are separate ADR-080 boundaries and must not be implied by CU-B.

Regression source exists for the implemented slices. By explicit instruction, no tests, static checks, formatter, compileall, live Provider calls, real Computer Use operation, or E2E were executed. Validation remains NOT RUN; no PASS is claimed. The next architectural slice is CU-C Observation Integration, not an implicit expansion of CU-B into Operation dispatch.

---

## 2026-11-30 — Stage-A classifier rejection diagnostics

Admission exceptions now include a bounded allow-listed reason code (never provider-controlled free text), such as `classification_markers_missing`, `intent_class_invalid`, or `confidence_out_of_range`. This improves diagnosis without weakening fail-closed validation.

Source: `backend/agent/semantic/nlu.py` — `dae8cba5a50fb6b754591e6e806a13627ff766d0`.
Regression: `backend/tests/test_provider_first_semantic_routing.py` — `61366906bdfc228bed2d1b340a587c2cc96f05bb`.
Validation: NOT RUN; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Stage-A classification marker formatting compatibility

The semantic classifier now tolerates a narrowly bounded Markdown fence around the request-specific BEGIN/END markers and an optional JSON fence around the payload. It still requires exactly one matching marker pair for the active request ID, in order; arbitrary surrounding prose, duplicate/mismatched markers and invalid classification data remain fail-closed. Focused regression cases cover these acceptance/rejection boundaries.

Source: `backend/agent/semantic/nlu.py` — `2a51de742ce4ba1ea39eee555bb27673f75275d2`.
Tests: `backend/tests/test_provider_first_semantic_routing.py` — `eae606856111bb7d71d551beb0f6dccafc3c6cf3`, `37b27f5f624768d9c56a7a202ef6dddd30abc0a2`, `fff725c19948dfb24c28cf336168fda325725bb9`.
Validation: pytest, Ruff, compileall and diff check NOT RUN in this environment. See `docs/history/VALIDATION_LOG.md`; no PASS is claimed.

---

## 2026-11-30 — Diffusers scoped consent API dispatch (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The authenticated Runtime consent review API now routes `runtime_id=diffusers` through `list_reviews_for_runtime("diffusers")`. The provider resolves only signed Runtime Manifest v2 candidates and filters the Diffusers identity, avoiding unrelated OpenVINO/MLX-LM PyPI and llama.cpp GitHub discovery. Added API and provider regression tests for the scoped route and fail-closed behavior.

API source/test: `dd0fca849afc571f26d356dd7a3a7c5976562113` / `8edf200cbc20d3bb9d3afe4607f6d0fb92598d5c`. Provider source/test: `74c50f9360d6d480de058007052e443cc6571cc8` / `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`.

The shared signed wheelhouse installer already provides bounded download/digest verification, private extraction, isolated offline CPython installation, Diffusers smoke and inactive Registry publication. Local validation is pending. No signed Diffusers release artifact or production trust/replay configuration is currently admitted; end-to-end installation remains blocked until these external release inputs are provisioned and exercised.

---

## 2026-11-30 — Diffusers signed-candidate review isolation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers engine-card review now resolves only signed Runtime Manifest v2 candidates and filters the exact Diffusers identity. It avoids unrelated OpenVINO/MLX-LM PyPI and llama.cpp GitHub release discovery. The existing managed signed CPython wheelhouse lifecycle remains in force: one-time consent, fresh manifest/replay/candidate revalidation, artifact download and digest verification, private extraction, isolated offline installation, Diffusers package/accelerator/video-export smoke, and inactive Registry publication. No unsigned/direct-PyPI fallback or parallel installer was introduced.

Source: `backend/agent/inference/runtime_consent_provider.py` — `74c50f9360d6d480de058007052e443cc6571cc8`. Regression: `backend/tests/test_runtime_consent_provider.py` — `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`. Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.

Validation is pending developer-local execution. No signed Diffusers release artifact or packaged trust/replay configuration is currently admitted by this change; the end-to-end download/install acceptance remains blocked until those release inputs are provisioned and tested.

---

## 2026-11-30 — ChatGPT outbound prompt body verification (LOCAL VALIDATION PENDING)

Desktop ChatGPT WebView now verifies the outgoing conversation POST body against the exact original prompt, correlated to the active request ID and capture generation. Verification reads a bounded cloned Fetch body, parses JSON with bounded traversal, and stores only status/body length. Mismatch or unreadable payload fails closed; the original request is not delayed or consumed. This currently covers the Fetch JSON path only; other transport/body formats are not accepted as verified.

Source: `desktop/lib/services/webview_bridge_service.dart` — `cdf680d50d408a4694b6b24b9a1b47284b3eb930`, with bounded-read and in-memory prompt cleanup hardening in `d3f83b6b7e2ecab0645864b93f45435b5e97c3f0`, plus UTF-8 byte-budget enforcement in `3743b901bb31d3bb0849a3e19a8acabc663411fa`; source guard-format `cb44225483e5abfd1391fc894b110eb395954336`; safe verification-status diagnostics `1258c7b3dd8eecd8a8b7750d9b7382897bec9eae`; final guard formatting `cb44225483e5abfd1391fc894b110eb395954336`.
Regression: `desktop/test/services/webview_bridge_service_test.dart` — `ca62922fa14d7a87d0363b4be24a445a2cc8d541`; test formatting `9484aa72e3637f9e26829b217dac6923121a2087`.
Contract: `docs/protocols/PROVIDER_CONTRACT.md`.
Validation: local Flutter format/test/analyzer and live macOS ChatGPT WebView E2E are NOT RUN; no PASS is claimed. Run commands in `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — Diffusers wheelhouse audit focused validation recorded

The audit report's `target` field collision was corrected by giving the wheel extraction output streams distinct local names. A regression assertion now verifies that the persisted JSON target metadata matches the audit return value. Developer-reported local macOS validation passed: 29 focused unittest cases, targeted Ruff (`All checks passed!`), targeted compileall and `git diff --check`. This is a focused validation result only; wheelhouse native dependency closure, legal review, publisher provenance, signing/trust and offline installation remain unverified.

Commits: `99556bcd13ddad383e6788b3080a787f199432ec`, `163068726609f8ea8372deac0b4b456e9ab11eff`.

## 2026-11-30 — ADR-080 CU-B trusted Provider capability profile resolution

Added `ProviderToolCapabilityProfileResolver`. It resolves a trusted capability ceiling only when the exact Session destination still matches an enabled API/Local `DynamicHTTPProvider`, its immutable Provider/Model fingerprint, and an explicitly configured adapter from the closed OpenAI Chat Completions / Ollama Chat request-response pair registry. The profile's Tool names and schema versions come exclusively from the Backend-owned closed Tool Schema Registry; Provider configuration cannot add Tool names. Empty Registry remains an empty profile. Runtime-definition drift, ambiguous Model configuration, disabled/non-dynamic Providers, stale destination fingerprints and unsupported adapters fail closed.

This is trusted profile resolution only. It does not perform a remote Provider capability handshake, create a Session capability lease, send Tool declarations, wire TaskRunner/ProviderBridge, admit/dispatch Tools, create Operations, authorize Actions or access Workspace. Added regression source in `backend/tests/test_provider_tool_capability_profile_resolver.py`.

Source commit: `e5367caa881eb1711dd7a49d157095a451344201`; regression source commit: `62418cc1bb9919bbc847ebddec576b8a9d9550c6`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use operations or E2E were executed. No PASS is claimed.


## 2026-11-30 — ADR-080 CU-B Session-bound capability negotiation composition

Added a discovery-adapter allowlist and Session-bound negotiation service. The service composes trusted profile resolution with the reviewed transport catalogue, performs the injected asynchronous discovery handshake, then re-reads the durable Session and rejects stale revision or destination changes. This is descriptive in-memory capability state only; no concrete remote discovery adapter or production RequestWorker/ProviderBridge wiring is present. Regression source is committed; validation was NOT RUN by request and no PASS is claimed. CU-B remains partial.


## 2026-11-30 — ADR-080 CU-B Request-fenced capability lease completion

Capability negotiation now brackets asynchronous discovery with the RequestStateManager cancellation/deadline/identity fence. It checks the exact Request/Conversation/Provider/Model/fingerprint binding before and after discovery, then re-reads and validates the durable Session while the Request fence is held. Network I/O remains outside the lock. Regression source added for cancellation during discovery; validation NOT RUN by explicit request, no PASS claimed. Concrete discovery adapters and production RequestWorker/ProviderBridge wiring remain open.


### 2026-11-30 — ChatGPT outbound prompt mismatch diagnostics

Desktop WebView now emits safe bounded metadata for outbound prompt verification failures (body source, JSON parse status, expected prompt length, visited string count, longest string length). The exact original-prompt match and fail-closed behavior remain unchanged. No raw prompt/request data is logged. Source commits: `6834b8cb6ca839d94807b08cca2e6fd7a8039b34`, `fcc3cc41cbc229f70f037c3c72973707b8f95c92`. Local Flutter validation and live macOS E2E are pending; see `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — Provider output-only request contract update

Generic user requests no longer enter Provider-backed semantic classification. ProviderBridge now sends the original request with a universal output-only contract and strips response framing before returning user-facing content. Explicit local project admission remains available; Provider output remains untrusted and Workspace mutation remains guarded by ActionProtocol, ActionValidator and ActionExecutor. Implementation commits and pending local validation are recorded in docs/history/CHANGELOG.md and docs/history/VALIDATION_LOG.md. Current status: SOURCE COMMITTED / VALIDATION PENDING.


## 2026-12-01 — Per-wheel Diffusers structural security review (IMPLEMENTED; LOCAL VALIDATION PENDING)

Added a non-executing wheel structural review stage after the digest-bound Trust Decision. It verifies exact archive/audit/report bindings, nested wheel ZIP structure, METADATA/WHEEL identity and RECORD hashes/sizes; it surfaces native binaries, startup hooks, scripts and entry points and creates a P0/P1/P2 manual-review queue. This stage does not inspect source-code semantics or perform malware analysis. Every wheel remains pending human review; security approval, installability and Runtime activation remain false. Local validation and execution against the actual 49-wheel archive are pending. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md`.


## 2026-12-01 — Offline validator CLI diagnostic visibility

The developer reran the disposable offline install validator after the subprocess-output capture remediation. The CLI still printed only `offline_install_command_failed`, despite the validator constructing a bounded, path- and URL-redacted diagnostic. Root cause: the CLI's final exception filter accepted only a bare error token and discarded the optional diagnostic suffix. The CLI now preserves a bounded suffix only for `DiffusersOfflineInstallValidationError`; unexpected exception types remain generic. A regression test asserts the sanitized diagnostic reaches stderr. Focused test/Ruff/compileall/diff-check and the real wheelhouse validation must be rerun. No install PASS is claimed.


## 2026-12-01 — Offline validator Ruff import-order correction

The developer reran the focused offline validator checks after the diagnostic-visibility fix. Pytest passed (8 tests). Ruff reported one I001 import-order issue in the new CLI diagnostic regression test; this commit separates the aliased `main` import into the Ruff-required import group. The user-reported compileall and `git diff --check` commands emitted no diagnostics. Ruff and the complete focused checks must be rerun after this formatting-only correction. The actual wheelhouse install has not yet been rerun and remains unverified.


## 2026-12-01 — Diffusers macOS offline installation plan

**Current phase:** implementation planning recorded; no batch implementation has started.

The canonical six-batch contract is `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`. It defines a self-contained macOS Apple Silicon wheel bundle, managed offline installation reusing the existing Runtime lifecycle, Consent/API/Desktop integration, real macOS acceptance, and a separate MPS inference follow-on. Initial target is CPython 3.14. Existing wheelhouse structural review is not installation evidence; the current macOS sandbox failure remains unresolved and must not be bypassed with unsandboxed package execution.



## 2026-12-01 — Diffusers Offline Release Bundle Contract (Batch 1 source committed; validation pending)

Added the v1 offline release manifest contract and focused regression tests. The manifest binds the fixed macOS arm64 / Metal-intent / CPython 3.14 / cp314 target, exact Diffusers root versions, lock-file size and SHA-256, canonical wheel inventory, wheel tags and active dependency closure. Its deterministic SHA-256 fingerprint excludes only the fingerprint field itself; a separate candidate identity is derived from local manifest data without a PyPI resolver. The online PyPI wheelhouse contract remains unchanged. The field-level contract is documented at docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md.

Source/test commits: a119b036bd67bafea3df7c567d27799dd12f2a26, 3ccecb24a00ec1e5d8bdad1417a53190a937aed6, b11fab422dcb04c3983578efad48278785f24d70, 70e1ee2ca1be20bdb645c1be5fed13e67d9bb50f, c0cdbc01ec787052ea21edfcaf43676493d8c690; protocol documentation commit: c4784c5a8d800c76066166c87b17ffe30439d399.

This is source and test authoring only. No local pytest, Ruff, compileall, diff-check, builder run, archive byte verification, installation, or macOS runtime validation was performed in this execution. Batch 1 is not declared PASS; developer-local validation is required.


## 2026-12-01 — ADR-080 CU-E Session-admission terminalization failure handling

TaskRunner now checks the durable Request terminalization result when Task-level Session creation fails. Rejected and unavailable Request transitions are reported separately, request_terminalized=false is explicit unless the transition is confirmed, and exception diagnostics are metadata-only. Regression source added; tests/static validation NOT RUN by explicit user instruction. RequestStore and SessionStore remain separate durable stores; this amendment does not claim a cross-store transaction or automatic orphan-Session repair. CU-E remains PARTIAL. See docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.


## 2026-12-01 — ADR-080 CU-E interrupted Task Session-admission recovery

Startup recovery now fails a created Request only when its persisted identity proves Task-level Computer Use admission (conversation, Provider, Model and Provider fingerprint) and its exact Request ID matches the Request-store key. The live Request is revalidated under the admission lock; the stable failure reason is computer_use_session_admission_interrupted. Existing terminal callbacks reconcile the matching durable Session without replaying effects and preserve active Operation uncertainty. Ordinary and local-chat created Requests remain untouched. Source commits: 5073eafbfedb34a787871ed287e2246606fc04ee and fb0e09f2488ff772cc3ae106817d3ff4ebf6d152. Regression commit: 8d2a10569fef8af9c2fd3bcd0fe2328755ee2a91. Validation NOT RUN by explicit instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup recovery candidate isolation

General Request startup recovery now snapshots each Request independently. Invalid keys, non-dictionary states, identity mismatches and ordinary copy failures are skipped with metadata-only diagnostics rather than aborting recovery for independent Requests. Exact live Request ID/status are revalidated under the admission lock before terminalization. Regression source added; tests/static validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup Recovery persistence isolation

Startup recovery now isolates RequestStore save failures per candidate and verifies a possible post-replace commit by reading back the exact Request ID/status/update timestamp/recovery reason. Unconfirmed transitions do not mutate in-memory state or invoke terminal cleanup; independent candidates continue. Uncertain completion persistence is not converted into an interrupted failure. Three regression cases added; tests/static validation NOT RUN by explicit instruction. CU-E remains PARTIAL.

## 2026-12-01 — Diffusers Batch 3 archive verification slice (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

Added read-only verification for transferred Diffusers release ZIPs. The verifier checks the detached archive digest, strict member inventory, safe member paths/types, v1 manifest contract, lock bytes and wheel digests without extracting or executing package code. It does not yet install or publish a managed Runtime. Local validation is pending; no PASS, security approval, installability or Runtime activation is claimed. The existing macOS package-execution isolation blocker remains open. See the Diffusers offline bundle protocol, implementation roadmap and Validation Log.


## 2026-12-01 — Diffusers Batch 3 verifier validation update

The read-only transferred-archive verifier now has developer-reported focused validation: 6 pytest tests passed and targeted Ruff passed. The verifier remains integrity-only (`installable=false`); this does not establish a managed offline installer, package execution safety, Runtime activation, publisher identity, security approval or MPS inference. `compileall` and `git diff --check` passed on the pre-lint-fix state and were not rerun after the final test-only lint cleanup. See the protocol and Validation Log for exact commands and warning details.


## Diffusers offline candidate slice — validation pending

Added `backend/agent/inference/diffusers_offline_bundle_candidate.py` and focused tests. Candidate identity is derived from a `VerifiedDiffusersOfflineBundle` and the archive is re-verified before identity construction. It binds the exact archive digest/size, bundle fingerprint and sorted wheel identities; source kind is explicitly `offline_bundle`, separate from the PyPI candidate. This is candidate metadata only: no install, package execution, Registry publication or Runtime activation. Developer-local pytest, Ruff, compileall and diff-check have not yet been reported; no PASS is claimed.

## 2026-12-01 — Diffusers Batch 3 offline candidate identity validation

The transferred-bundle verifier and offline-specific Runtime candidate identity now have focused developer-local validation: 9 tests passed with 2 warnings; targeted Ruff passed after the import-order correction; compileall and diff-check completed without reported diagnostics. This PASS is limited to the read-only verifier/candidate identity slice. The candidate remains non-installable, publisher identity is unverified, and no package execution, installation, Registry publication, Runtime activation or MPS inference is claimed. Managed installer work remains blocked on a supported macOS isolation boundary.

## 2026-12-01 — Diffusers Batch 3 macOS isolation primitive (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

Added a dedicated macOS Seatbelt runner for offline package execution. It denies network access, restricts writes to private staging, bounds filesystem reads, and fails closed unless a sandboxed system-binary preflight succeeds. Focused regression tests cover profile policy and preflight failure before payload launch. This primitive is not yet integrated with the Managed Runtime installer; offline bundle installation, Registry publication and Runtime activation remain unavailable. Local pytest/Ruff/compileall/diff-check are pending. The previously observed host sandbox SIGABRT remains unresolved.


## CPC-001 Batch 4 focused validation update — 2026-12-01

The developer reported successful execution of `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` with `00:01 +54: All tests passed!`. This is focused Flutter regression evidence only. Provider-specific live DOM capture, ordinary-response smoke across all five cloud Providers, integrated Desktop/Backend E2E, and live macOS WebView acceptance remain deferred; no live E2E PASS is claimed.


### CPC-001 Batch 4 source-level provider matrix

A new Flutter regression test covers all five cloud WebView Providers in short and canonical ID form. It verifies execution/planning admission, retired/unknown mode rejection and exact request-ID correlation. Commit: `2fa262442e78e4eeb7e9a604b8fa19b856bde137`. The updated focused test has not yet been rerun locally; live WebView E2E remains deferred.


### CPC-001 Batch 4 updated focused Flutter validation — PASS

The developer reran `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` after adding the five-provider request/correlation matrix. Final output: `00:01 +55: All tests passed!`. This is focused automated coverage only; provider-specific live DOM capture and integrated/live WebView E2E remain pending.

## 2026-12-01 — Diffusers Batch 3 Managed Offline Runtime Installer (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

Connected the verified offline bundle candidate to `RuntimeManifestV2Installer.install_diffusers_offline_bundle()`. The path revalidates archive identity, extracts only declared wheels into owned staging with per-wheel digest checks, runs venv/pip/check/import/MPS commands only through the dedicated network-denying Seatbelt runner, and publishes an inactive Registry record with distinct `offline_bundle` provenance via the existing atomic managed Runtime lifecycle. Regression tests cover sandbox-preflight fail-closed behavior, candidate drift and Registry provenance. Local validation is pending. The known target-host `sandbox-exec` SIGABRT remains an unresolved blocker; real install, security approval, publisher identity, Runtime activation and MPS inference are not claimed.


## 2026-12-01 — Diffusers Batch 3 managed installer validation update

Developer-reported local validation on macOS / CPython 3.14.6: the focused candidate, verifier, sandbox, managed-installer and Registry suite passed **76 tests and 15 subtests** (two warnings); targeted Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. The actual `DiffusersOfflineSandboxRunner.preflight(stage)` probe failed with `diffusers_offline_isolation_preflight_failed`. Therefore focused source/test validation is PASS, but real offline installation remains BLOCKED. No unsandboxed execution, pip installation, package import, Registry publication, Runtime activation or MPS inference is claimed. See the Validation Log and offline-install roadmap.

## CPC-001 Batch 4 validation update — 2026-12-01

The latest developer-reported focused Desktop command,
`flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart`,
completed with `00:01 +57: All tests passed!` after the Provider-scoped assistant response extraction changes. This supersedes the previous 56-test focused result. The result is limited to the two named test files; live Provider DOM compatibility, real image capture, Backend API tests and integrated/live WebView E2E remain unverified. Batch 4 remains PARTIAL and final CPC acceptance is still pending. Dependency resolution noted 22 package updates incompatible with current constraints; none were applied.


## 2026-12-01 — Diffusers Batch 3 managed installer validation update (77 TESTS PASS; SEATBELT BLOCKED)

Developer-reported local validation on macOS Apple Silicon / CPython 3.14.6: the six focused pytest files completed with **77 passed, 2 warnings, 15 subtests passed**. Targeted Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. The actual Seatbelt preflight still fails with `diffusers_offline_isolation_preflight_failed`, return code `-6`, signal `SIGABRT`. Focused source/test validation is PASS; real installation, package execution, Runtime publication/activation and inference remain BLOCKED/NOT VERIFIED. No unsandboxed fallback or network-denial relaxation is permitted. See the Validation Log and offline-install roadmap.


## 2026-12-01 — ADR-080 CU-E startup Request snapshot identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened `RequestStateManager.snapshot_requests` to reject invalid Request-store keys, unreadable embedded Request IDs and key/state identity mismatches before copying or returning a recovery candidate. Failures are isolated per candidate with metadata-only diagnostics; independent valid snapshots continue. Regression source covers all three rejection cases. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 4 exact assistant-node capture provenance (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The generated-image capture path now binds asynchronous media retrieval to the exact completion-probe object and assistant DOM node selected at capture start. Request ID, integral generation, probe identity, source-node identity and connectivity are rechecked during retrieval and before capture completion; Desktop rejects final metadata unless all provenance assertions hold. The completion observer also restarts its stability interval when the selected assistant node changes, even if replacement content is identical. Backend regression coverage now proves that a late upload for a tombstoned cancellation generation is rejected. Source commits: `5e7ca5853f902472281c82cc26423e1d2b5bb77d`, `156745fcdb98df8cfc57d4a4647b3ea7c928243d`; tests: `01d30e723d140eec1817a390d8d0bfe2a95b8d33`, `b49a62e9bede79f0a65962d7f31b9dbb408ff5dd`, `e426d17b03db5afc7939325c435c71fae6f64ecd`. Validation after this follow-up is pending; the previous 57-test Flutter result predates these changes. Live WebView E2E remains deferred; Batch 4 remains PARTIAL.


### CPC-001 Batch 4 per-chunk provenance update

Desktop revalidates exact Request/generation, capture completion, probe object, assistant node identity/connectivity and stable idle controls for every Base64 chunk, then performs a final provenance check before consuming capture buffers. Source commit: `2d39f70e9e39dbb8fd4b7a44223ab6f9df109cec`. Validation after this change is pending; Batch 4 remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E built-in Request snapshot identity types (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened startup Request snapshot identity checks to require exact built-in string types for the Request-store key and embedded `request_id`. The embedded identity is type-checked before equality, preventing arbitrary objects or string subclasses from executing custom comparison behavior during recovery enumeration. Added regression source with a comparison-raising identity object. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `658badb07edca52a51bc6ce4e20036f9477ea2da`.
Regression commit: `a93bb159cfbf682235b62f386afd3ce9f909ac4b`.


### Diffusers Batch 3 — cancellation cleanup regression (2026-12-01)

Added a regression for cancellation at the first staging checkpoint, proving no sandbox/payload process launch, preservation of an existing active offline-bundle Registry record, and cleanup of owned staging. Commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`. Local retest is pending; the earlier 77-test evidence predates this addition. macOS Seatbelt preflight remains blocked (`SIGABRT`, -6), so real package installation remains blocked.


## 2026-12-01 — ADR-080 CU-E refused feedback-claim cleanup identity fence

The final known pre-registration Worker-refusal cleanup boundary now requires exact built-in Request ID, Operation ID and feedback digest strings, and validates stored Request/claim field types before equality. Invalid values fail closed without mutation or persistence. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `5ec77784da0786d142c0315a00d29193f07c3845`; regression: `3cc72a7bde561e1535a906f1f9e823a070f63e12`.


## 2026-12-01 — ADR-080 CU-E standalone feedback-claim preparation identity fence

The retained compatibility feedback-claim preparation helper now requires exact built-in string inputs and validates stored Request/status/Operation/claim identity fields before equality. Invalid values fail closed without mutation or persistence. Production feedback admission continues to use the atomic scope-release/claim transition. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `b8f1d643bafb81b9c70a97e2add0ea058e9099d4`; regression: `1b09016f6eed4abeb97445d98ed611fd9a235139`.


## 2026-12-01 — ADR-080 CU-E atomic claim and Worker lifecycle-state fence

The atomic scope-release/feedback-claim and final Worker admission boundaries now reject custom Request mappings, type-check lifecycle/claim strings before equality, and require execution admission absent/`None` or explicitly false. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `154c26b3ddd56420c9525673c7e7d835bfae9447`, compatibility follow-up: `791fdbd2da8da992079fec2f839bfbda43855498`; regression: `5d214adf05e8e6f05ae7a2bb5d69494bea94e703`.


## 2026-12-01 — ADR-080 CU-E startup feedback recovery identity fence

Startup Request recovery now rejects custom mappings and validates exact built-in Request-store key, embedded Request ID, lifecycle status and feedback-claim metadata before comparison/classification. Malformed claims cannot receive the specialized feedback interruption reason; valid claims are preserved and never replayed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `070a1e1c564a7b9aef3e1bb7285c8e56c0c71ca3`; regression: `2cce58020086d7ad67fdb40ac7f46ff50f607b60`.



## 2026-12-01 — ADR-080 CU-E feedback-resume built-in snapshot fence

The central feedback-resume entry rejects custom Request and Session mapping subclasses before downstream proof reads. The final Worker Session guard independently rejects custom Session snapshots, and resource-budget metadata is checked as an exact built-in dictionary before comparison. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: `581907f7b26f6380aeb5eead0e77a95ba5e1deef`, `5ee2221c4b7e4354fe03a2cc593b9e4593e100ca`; regression: `466296c85d382005837bc7ae7619732647bdf456`.


## 2026-12-01 — ADR-080 CU-E bounded canonical feedback JSON tree

The digest-bound Operation-feedback and approval-rejection validators now require exact built-in JSON trees before field access and digest comparison. Custom nested mappings/lists/scalars, non-string keys, cycles and structures exceeding the depth/node bounds fail closed. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: 1feeae643c3ef8b8dd78a396a26b36c1d7fb4b9b; regressions: 2c69c084fd3638c22b43c0bb84ad26ada310c213, 05ed42b2f0014b77626c048f2717a658697a8570, 4f244932888b89fc660e3f251900099682efbb00.


CU-E bounded traversal follow-up: the canonical JSON tree walker now checks remaining node budget before expanding each built-in container, preventing an oversized list/dictionary from causing an unbounded traversal-stack allocation. Added a wide-tree regression source. Source follow-up: a20a6e7221842b46f9654340b31859a4b6e7c89c. Regression follow-up: 128aa3d0eb83818f71cfa1f8572036da6ab629c6. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


CU-E traversal-budget correction: the bounded walker now accounts for both already-pending nodes and the next container's children before expansion, so aggregate breadth cannot exceed the 4096-node work bound. Regression source covers nested breadth in addition to a wide single container. Source follow-up: d2f75f8ca409c47b7eb33e85c5175088f875d495. Regression follow-up: 4ccf1596ca2faa6d5a88f77c4455ae46c0e63a12. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


Regression fixture refinement: the nested-breadth case now exceeds the aggregate 4096-node bound after accounting for the enclosing feedback object and sibling values. Regression source commit: 20464e09fe160a76030249d2c506127d2a97e30d. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E approval-rejection retry exact-ledger type fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The released-scope approval-rejection retry helper now requires exact built-in Request/Session/event/payload dictionaries and a built-in list for the complete durable ledger. Immutable binding and candidate identity/decision values are type-checked before comparison, and the full ledger is validated before accepting a matching rejection event. Regression source covers custom list/dict/string subclasses and equality-raising candidate identity. Source: `b07730887ccb1fba507fd673cf0f64b6b2dd380f`; regression: `e6b8fd8447b8d3370a5ee868bb83a0a13a19829c`. Tests and static validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E complete feedback-candidate validation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Live feedback resume and startup recovery now share one complete-ledger selector. It validates every candidate's exact Operation identity, event-specific status/decision/digest, feedback dictionary and outcome type before selecting the latest resumable event. Malformed older candidates cannot be hidden by a valid newer event; startup rejects only that candidate and continues the scan. The live path retains `resolved_feedback_invalid` for an invalid outcome on the requested Operation. The approval-rejection retry helper independently requires both the Request snapshot and returned Session to match the caller Request ID; regression covers a mismatched returned Session. Source: `e1c2ef62c824b9e78f682185c8e77ed9b3185261`, `bc69edc1dcf0f5834185fc3fc273279728921157`; regression: `a7b14ac4e5d298f1b32360406a9884b025ce1140`. Tests/static validation NOT RUN; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E feedback source and reconciliation proof hardening

Operation-feedback and approval-rejection builders now require exact built-in Session/Operation dictionaries and bounded canonical JSON source snapshots. Replay validators independently fence the Session snapshot and Operation identity/status/digest arguments. Cross-store terminal Operation reconciliation validates Request/Operation/fresh Session snapshots and the complete prior Session event ledger before using OperationVerified/Reconciled evidence. Malformed snapshots or ledgers fail closed before event append, Operation-scope release or Provider continuation.

Source: 29a73a57f38113e50c79930e212ccd554903ffcb, a2b7373efd2e21e55362d1dc640d5e65d47562df; regression source: 777031c18511cb22d1ed5aee1f165ca89b4950cd, 1c6b610385d6b8fbad48e3ae8fc7bc339be101fd, 3477a8b7b028d15d6605b8dc175ef1f03e776945. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E terminal Request reconciliation identity hardening

The shared Request/Session binding assertion now rejects mapping subclasses and requires exact built-in strings for immutable identity fields. Terminal Request-to-Session reconciliation validates complete bounded Request and fresh Session snapshots before lifecycle reads or event writes, and validates active Operation identity before creating a reconciliation fence. Regression source added. Source: cca24399e93ded3a0425716a2a0d51cefce36b62; regression: 20793cae1a0f61c94a6cab95d616b16f3d5933e2. Validation NOT RUN; CU-E remains PARTIAL.

## 2026-12-01 — Diffusers Seatbelt diagnostics and target-host integration test (LOCAL VALIDATION PENDING)

The offline sandbox runner now supports explicit opt-in bounded stderr capture (8 KiB) and reports subprocess exit/signal metadata on failure; default production execution continues to discard child output. Added a macOS-only integration regression for creating a copied staging venv and executing its interpreter under the exact production Seatbelt policy. This is diagnostic/test infrastructure only. Local validation of these latest commits is pending; Batch 3 remains PARTIAL/BLOCKED and no actual installation, Registry activation or MPS inference is claimed.

Source: `5aeac291be7db54ed54708d8e9b259825ab1d252`, `154fdce63e2e0a319dbc302044a31059fcdf2eda`. Tests: `5cb8833ffd7da3b4f18b1aed8ef0cec0ce3cd5b1`, `aea465f5f4f2b4f46aff43330dc3fddcb90c10dc`, `7015abe5bd91a527e613a8ea5e034f8a25f22911`, `3d461a7029f9dcaf252270a71d7dda4fcdce1cb5`.

## 2026-12-01 — macOS Seatbelt executable mapping correction (LOCAL VALIDATION PENDING)

The first target-host integration run reached production sandbox execution but `sandbox-exec` rejected the host venv Python launcher with exit 71 (`Operation not permitted`). The profile now allows file mapping only for the exact lexical/resolved host Python executable and for executable files under the private staging root; the lexical launcher and parent are included in narrowly scoped read roots for symlink traversal. Regression assertions cover both allowances. No broad root read or network access was introduced. This fix is not locally validated yet.

Commits: `8570b8e5717af2d0e1a8a238a9245c3ea90911f5`, `5e84305777b338e2d35337508f5bbf14e5f83b5b`, `665607e08eca450f3b975814b4a486b74465c2b0`.



## 2026-12-01 — ADR-080 CU-E exact Session lifecycle scalar fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Feedback resume now type-fences the initial Session ID, positive revision, lifecycle status, cancellation state and active-slot identifiers before comparison. The same shared predicate validates fresh Session snapshots at terminalization, atomic scope-release/feedback-claim and final Worker admission boundaries. Custom scalar values (including equality-overriding revision objects), malformed lifecycle fields and non-string active identifiers fail closed before equality, scope release or Worker submission. Existing Session revision matching, Request admission-lock atomicity and at-most-once feedback semantics are preserved.

Implementation: `backend/agent/task_runner.py`; regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commits: `d9d1ed08c89f248e8f29e1eb4b318d2435f71880`, `d235f6b2f9b371854fcec29dadc22fb68d1ddb1e, `2b4464a40d37b071a85bb27f29d5b92b19409c54``.
Regression commit: `45b8fa93e6dfcce63acfa31a47d01a816b2092b8`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.



## 2026-12-01 — Project/Conversation context ownership isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ExecutionEngine now resolves durable ProjectContext by Project ID rather than reusing the default ProjectContext across projects. Response-only CHAT/QUESTION requests do not create or update Project task-history entries and do not return unrelated Project context; prior-turn context remains bound to the explicit Conversation ID. The production global ContextEventListener subscription was removed to prevent Provider/action events from unrelated requests being written into the default Project context. Provider/action metadata is recorded at the project-scoped execution boundary. Added regression source for cross-project context isolation and single-/multi-Provider Chat exclusion. Local Backend validation has not been run; no PASS is claimed. Existing default-project data is preserved without migration or deletion. See ADR in docs/03_ARCHITECTURE_DECISIONS.md and docs/backend/CONVERSATION_MEMORY_CONTRACT.md.

## 2026-12-02 — ADR-080 CU-E startup terminal snapshot retry retention (SOURCE + REGRESSION; VALIDATION NOT RUN)

When initial per-Request deep-copy fails during `snapshot_requests()`, eligible terminal Computer Use Requests are now retained in the process-local terminal cleanup retry set instead of being silently omitted from startup reconciliation. The candidate remains unchanged; independent Requests continue; retry callbacks remain outside the Request lock. Regression source added. Tests/static/runtime validation NOT RUN by explicit user instruction; CU-E remains PARTIAL. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-02 — Batch 3 CPython packaging source slice

The macOS packaging script now has source implementation for acquiring and staging the pinned PBS 20261124 CPython 3.14.10 ARM64 install-only runtime with pre-extraction size/SHA-256 checks, archive path/type/symlink validation, provenance and preserved notices. Commit `b5874714e1b3dfc4618864ff1ca23d48954b6fa4; link-target hardening 2494d268aaefeda5de793be9455952ca6f19d493; bounded tar-reader 7eec7b8a8cb5a3459086dae4fb2b47aa35e68366; executable-mode correction a6ed4140c6f2aef01de37acba59d8c1fccbbaea3`. This source slice has NOT been locally validated or run in an Xcode build. XPC isolation, signing and Backend bridge remain pending; Batch 3 stays PARTIAL/BLOCKED and no package install/Registry activation is claimed.


## 2026-12-02 — ADR-080 CU-F read-only Workspace Tool source slice

The production Registry and trusted consumer now support two bounded read-only CU-F Tools: `inspect_workspace` and `read_workspace_file`. Workspace identity is persisted into new Computer Use Session snapshots before the Request admission callback, preserving the callback's no-Workspace-I/O constraint. Handlers enforce Request/Session identity, deadline and cancellation fences, no-follow path containment, regular-file checks, strict UTF-8 and output bounds.

This is a partial CU-F implementation only. `propose_workspace_changes` is registered as a proposal-only Tool with a separate immutable Workspace Operation approval record. `execute_workspace_action` and `run_workspace_tests` remain unregistered pending complete at-most-once admission, cross-process claim exclusion, startup recovery and the existing ActionProtocol/ActionValidator/ActionExecutor/ProcessManager execution path. Validation NOT RUN; no PASS is claimed.


## 2026-12-02 — ADR-080 CU-F Workspace proposal approval source slice

The CU-F Registry now exposes `propose_workspace_changes` alongside the two bounded read-only Workspace Tools. A separate durable Workspace Operation store binds canonical ActionProtocol Actions, derived relative paths, Request/Session/Conversation/Provider/Model, Workspace identity and policy fingerprint into one immutable SHA-256 envelope. A distinct authenticated Desktop endpoint records exact-digest approval/rejection; terminal Request cancellation invalidates pending/approved proposals.

No Workspace mutation or test/process execution is enabled yet. Source-level at-most-once claim and unknown-outcome recovery primitives exist, but cross-process exclusion, startup recovery wiring and trusted ActionExecutor/ProcessManager admission remain pending. `execute_workspace_action` and `run_workspace_tests` remain unregistered. Validation NOT RUN; no PASS claimed.

## 2026-12-02 — ADR-080 CU-F durable Workspace Operation claim source

Added durable source transitions for exact-digest Workspace Operation consumption: approved → executing → succeeded/failed, or executing → outcome_unknown on ambiguous/interrupted completion. Claim admission binds Request, Session, Conversation, Workspace and current policy fingerprint; repeat claims and stale bindings fail closed. Regression source added.

No Action execution is wired or enabled. Cross-process claim exclusion and startup recovery integration remain pending; `execute_workspace_action` and `run_workspace_tests` remain unavailable. Validation NOT RUN; no PASS is claimed.

## 2026-12-02 — ADR-080 CU-F cross-process Workspace Operation serialization

All Workspace Operation ledger transactions now use a persistent OS-level exclusive lock in addition to the in-process lock (POSIX flock / Windows byte-range lock); unsupported platforms fail closed. Lock descriptor regular-file validation and no-follow opening are included. Regression source adds a two-process concurrent-claim scenario.

This is ledger serialization only, not Action execution or worker-lease recovery. Startup recovery remains unwired to avoid incorrectly expiring another process's live claim. `execute_workspace_action` and `run_workspace_tests` remain unavailable. Validation NOT RUN.

## 2026-12-02 — ADR-080 CU-F approved Workspace Action dispatch source slice

execute_workspace_action is now registered as an identity-only Tool and dispatched by the trusted Local Agent only from a previously approved, digest-bound Workspace Operation. The complete stored Action set is validated before consumption and then routed through the existing ActionExecutor; the durable claim is made under the Request cancellation fence, while side effects occur outside that lock. Worker Lease expiry, Request/Session freshness and Workspace identity are enforced; ambiguous outcomes are never replayed.

This remains partial CU-F implementation. run_workspace_tests and Desktop approval UI integration are not complete. Tests and validation NOT RUN; no PASS is claimed. See docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/roadmap/CURRENT_PHASE.md.

## 2026-12-02 — ADR-080 CU-F fixed-profile Workspace test execution source

run_workspace_tests is now registered as a two-phase Tool. Its first phase creates a separately approved immutable Workspace test Operation bound to a single canonical Python test file, its SHA-256, timeout and full Request/Session/Provider/Model/Workspace/policy identity. The second phase requires the exact approved Operation ID/digest and invokes only Backend-owned Python/pytest arguments through the existing ProcessManager with Request cancellation, Worker Lease deadline enforcement and bounded output. No Provider executable, shell or arbitrary command is accepted. Ambiguous process outcomes are UNKNOWN and never replayed; the Worker Lease cannot outlive the Operation expiry.

Source and regression tests were added but NOT RUN. Desktop presentation of Workspace approval remains incomplete; CU-F is still in progress.

## 2026-12-02 — Diffusers managed CPython installer focused validation PASS

Developer-local validation passed after the frozen `.app/Contents/Resources` fixture correction: compileall passed; `tests.test_diffusers_offline_runtime_installer` passed 8/8; targeted Ruff reported `All checks passed!`. This is focused Python installer/resolver validation only. Native macOS XPC Worker execution, effective sandbox/signing validation, end-to-end wheel installation and Registry activation remain unvalidated. Batch 3 remains PARTIAL/BLOCKED.


### Batch 3 local development path (ADR-131; implementation pending)

A development-only, non-executing XPC profile is selected to support local macOS build/IPC/stage testing without paid Apple Developer Team provisioning. It will retain App Sandbox and Worker inheritance, use the XPC service's private container instead of the provisioned production App Group, and use exact-identifier ad-hoc peer checks. This profile cannot execute CPython, pip or package-controlled code and must always report execution_enabled=false. Production Team-bound signing, App Group provisioning and all production confinement validations remain required. No implementation or macOS validation is claimed yet.


## 2026-12-02 — CU-F UTC regression follow-up

Latest local user-reported validation failed before assertions: 4 NameErrors in the 16-test Workspace handler module and 3 NameErrors in the 21-test ProcessManager module, caused by inconsistent `UTC`/ `timezone.utc` references after lint cleanup. Corrective source commits are `2c8ca9bdeae397e30459b9c92f868cf566447c4d`, `b3fb8b3375c7cf2eb7f43b519bb775b416e9d603`, and `a2ee15e48f1448870d88b9cf1e4258b54acc9920`. Post-fix local tests and targeted Ruff are pending; CU-F remains in progress and production mutation execution remains gated.


## 2026-12-02 — CU-F focused unittest PASS; final import-order lint cleanup pending recheck

Developer-local evidence on the UTC-corrected `main` revision: `test_computer_use_workspace_tool_handlers.py` passed 16/16 and `test_process_manager.py` passed 21/21 (37/37 total). The targeted Ruff command over the seven CU-F files then reported exactly three fixable `I001` import-order findings: WorkspaceToolHandlers, ProcessManager and its Workspace handler test module. No runtime or behavioral test failures were reported in this run.

Applied import-order-only corrections directly on `main` (no behavior changes): `f6b4f9b00a54bf822b36d7ba3969a5661065bb7f` (Workspace handler), `76ae66067ad204599c95ba5281fd5d4715175df1` (ProcessManager), and `88c3ea68f335f8bbb689a024a396d1d52283a487` (Workspace handler tests). The 37/37 test result is developer-reported evidence on the immediately preceding UTC-corrected revision; tests have not been rerun after these import-only edits. Targeted Ruff recheck is pending, so lint is not yet marked PASS. CU-F remains in progress and production Workspace mutation execution remains gated.


Import-order follow-up: final inspection of Ruff's suggested grouping showed the test's `agent.filesystem` import belongs after `agent.core.request_state`; this ordering was corrected in `ff04da3fa057a6a48a49e3fc22e8835710bbaaee`. Ruff has not yet been rerun on the final tree.


## 2026-12-02 — CU-F Desktop Workspace approval response binding

The authenticated Desktop Workspace Operation service now rejects list/decision records whose immutable Operation, Approval, Request, Conversation, digest, envelope identity or lifecycle status is invalid. Regression source covers cross-Conversation and malformed response cases. Local Flutter formatting/tests/analyzer remain pending; CU-F remains in progress and production Workspace mutation remains gated. Implementation details: docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md. Validation evidence/status: docs/history/VALIDATION_LOG.md. Current phase: docs/roadmap/CURRENT_PHASE.md.

Desktop Workspace approval response validation additionally binds the nested envelope Request ID to the top-level record. Regression source covers this mismatch. Local Flutter validation remains pending.

## 2026-12-02 — CU-F Desktop response binding validation update

The developer reports `flutter test test/workspace_operation_service_test.dart` PASS (9/9) and targeted `flutter analyze` PASS (no issues) for the Desktop Workspace Operation response-binding batch. Dart formatting verification remains pending/not evidenced. No dependency upgrades were made. See `docs/history/VALIDATION_LOG.md` for exact commands and evidence. CU-F remains in progress and production Workspace execution gates are unchanged.

## 2026-12-03 — Runner-hosted read-only XPC capability probe (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The direct Terminal invocation of `OfflineRuntimeClient --capabilities` failed at macOS sandbox initialization because the helper requires inherited sandbox context. Runner now accepts the exact opt-in argument `--offline-runtime-capabilities` and calls `getCapabilities()` from the sandboxed app process, returning bounded JSON or a fixed error. Added exact-argument XCTest coverage. This is a source change only; the developer's preceding `TEST SUCCEEDED` predates it. Next local acceptance is one Debug build/test and the Runner-hosted probe. No stage, transfer, package execution or Registry publication is enabled; Batch 3 remains PARTIAL/BLOCKED and `execution_enabled=false`.

## 2026-12-03 — CU-F Workspace Operation recovery formatting evidence

Developer-reported local Ruff formatting completed for `backend/agent/computer_use/workspace_operation_store.py` and `backend/tests/test_computer_use_workspace_operation_store.py`; the follow-up format check reported `2 files already formatted`. This applies only to the developer's local working tree. Formatter-produced source/test contents are not yet synchronized to `main`; post-format behavioral, lint and compile validation remains pending. CU-F remains partial and production mutation/test execution remains disabled.


## 2026-12-03 — Diffusers offline installer cancellation checkpoints (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The offline managed Installer now checks its cancellation callback during each bounded 1 MiB archive-hash read and each bounded 1 MiB wheel-extraction read. The checkpoint does not emit progress events, so it avoids high-frequency UI/report callbacks while making large local I/O cancellable. Callback exceptions fail closed as `runtime_cancellation_check_failed`; a true result raises `runtime_install_cancelled`. Added focused tests for no callback, requested cancellation and callback failure. This does not change the sandbox boundary, execute package code, activate a Runtime or enable Registry publication.

**Validation:** source/test changes committed directly to `main`. Local compile, unittest and Ruff were not run in this environment; the macOS CPython 3.14 installer suite remains developer-local validation pending. No PASS is claimed. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and package execution/Registry publication gates remain closed.

## 2026-12-03 — COC-001 T2 custom Mapping admission correction (LOCAL REVALIDATION PENDING)

The developer-reported focused unittest selection ran 89 tests with 2 failures (87 passed), both involving custom `dict` subclasses at canonical Request/feedback proof boundaries. `TaskRunner.resume_computer_use_feedback` now rejects non-exact Request dictionaries before field access, and durable feedback candidate selection rejects non-exact feedback dictionaries before selection/projection. This preserves the established fail-closed classifications (`request_not_resumable` and `feedback_event_ledger_unavailable`). Source commit: `3fc4bdf78b3a0c6169a9d1349d5ed31a6331f318`. Post-fix local unittest, Ruff and compileall are pending; no PASS is claimed.

## 2026-12-03 — COC-001 T2 custom accessor boundary refinement (LOCAL REVALIDATION PENDING)

Developer-reported macOS/Python 3.14 validation on the preceding revision: 89 focused unittest cases, 3 failures; targeted Ruff passed (`All checks passed!`); `python -m compileall -q agent api tests` completed without errors. The failures showed exact-built-in-dict checks were too strict for custom `dict` subclasses used to exercise guarded field access and projection serialization. Request snapshots and feedback candidates now allow dict subclasses while containing accessor failures at the relevant proof/projection stage. Malformed outer event/payload envelopes remain rejected. A regression test now verifies the feedback accessor failure is classified at validation rather than event selection. Source commit `2327c153dfacf85091e89c113b3a7b8a25f8dad6`; test commit `5a4294105ecb49243de8fea751f0e5274cced6ba`. Post-fix local unittest, Ruff and compileall remain pending; no PASS is claimed.

## 2026-12-03 — Batch 3 Service dispatch/sequence XCTest PASS

Developer-reported macOS Runner XCTest now passes **79/79 listed cases** on the Service-side fixed Worker dispatch and durable Create → Install → Validate sequence source revision. Result bundle: `desktop/build/macos/Logs/Test/Test-Runner-2026.12.03_09-46-59--0800.xcresult`. This validates the local build/XCTest scope only. Worker package execution remains hard-disabled (`workerExecutionEnabled=false`, `execution_enabled=false`). Runtime output transfer, managed Installer integration, effective sandbox/network confinement, real offline installation and Registry lifecycle remain open; Batch 3 remains PARTIAL/BLOCKED. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

T4 latest source correction: ChatGPT post-send conversation route is accepted only after exact outbound prompt verification and same-origin POST correlation; initial fresh-thread proof remains bound to `/`. Focused local Flutter validation is pending; live WebView acceptance remains OPEN.

T4 route-proof correction is now on `main`: the initial ChatGPT fresh-thread proof remains bound to `/`; after a same-origin POST and exact prompt verification, a strictly validated `/c/{conversation-id}` route is accepted for the same Request ID and generation. Source correction commits: `6b51e2eb1196d2d9d93aadbc5313990eb04d3a96`, `01699fd703762a327885a1b226801ac0a588f635`, `4cf47beb4140c710755cf9b13acdaee2f80d80da`. Focused local Flutter validation remains pending; live WebView acceptance remains OPEN.


## 2026-12-04 — Batch 3 output receiver validation update

Developer-reported local checks now pass for the verified output receiver and Installer handoff source: Python compileall, Ruff, 38 focused pytest cases, 13 XPC adapter unittests, focused output-manifest Runner XCTest and the full Runner XCTest suite. This closes those local source/test gates only. Live Worker-to-Installer orchestration, OS-enforced sandbox/network denial, real offline Diffusers installation and Registry lifecycle acceptance remain pending; keep both execution gates disabled.


## 2026-12-04 — ADR-080 CU-I.1 focused validation update

Developer-reported local Backend pytest selection for the canonical Provider Tool Intent contract, Provider Tool contract, admission and interaction lifecycle: **39 passed, 1 non-failing AnyIO deprecation warning in 0.59s**. This is focused regression evidence only. CU-I remains partially implemented; structured-output/mediator routing and full primary-continuation acceptance remain open. See `docs/history/VALIDATION_LOG.md` and `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`.


## 2026-12-04 — ADR-080 CU-I.1 native ingress integration

Native Provider Tool responses now require a Backend-constructed, Session-matched ProviderToolIntent before existing Request-bound admission. The original task digest is sourced from the admitted Session task manifest; the projection digest is computed from the exact outbound Provider prompt; the schema digest comes from the closed Tool registry. Existing call/event schemas and trusted execution/approval boundaries are unchanged. Structured-output and mediator paths remain disabled. Local validation for this source revision is pending; see docs/history/VALIDATION_LOG.md.


CU-I.1 native ingress follow-up: active turn and intent construction recheck the original task digest against the immutable Session task manifest. The exact outbound Provider prompt digest and closed Tool schema digest are matched before admission. This source revision is awaiting focused developer-local revalidation; earlier 39-test evidence predates this integration.


CU-I.1 native ingress also independently verifies the SessionBoundProviderToolCapabilities lease and exact active interaction slot before response decoding/admission. The new ingress regression uses a valid active Session fixture. Latest source requires fresh local pytest/Ruff/compile validation.

### ADR-080 CU-I.1 validation checkpoint — 2026-12-04

The developer-reported focused native Tool ingress suite passed 101 tests with one AnyIO deprecation warning; targeted compileall completed without diagnostics. Eight Ruff import/annotation findings were corrected in source. The corrected revision is awaiting a fresh local pytest, compileall and Ruff rerun. This is not full CU-I acceptance; structured-output and mediator routes remain disabled.

### ADR-080 CU-I.1 validation update — 2026-12-04

Developer-reported focused native-ingress pytest rerun: 101 passed with one AnyIO deprecation warning; targeted compileall completed without diagnostics. Ruff's final I001 import-order finding was corrected in commit `35d6243c`. Re-run Ruff and the focused tests/compileall on the exact current main HEAD before declaring final validation complete.

## 2026-12-04 — ADR-080 CU-I.2 focused validation PASS

Developer-reported post-correction local Backend validation: targeted Ruff across the seven CU-I.2 modules passed with **All checks passed!**; targeted pytest passed **85 tests and 11 subtests**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.71s); and `python -m compileall -q .` completed without diagnostics from `backend/`. This closes the focused local regression/lint/compile gates only. Live remote Provider calls, full all-four protocol end-to-end acceptance, structured-output/mediator routes, Desktop integration and full CU-I acceptance remain unproven/open. Structured-output and mediator routes remain disabled.

## 2026-12-04 — ADR-080 CU-I.3 status

Strict OpenAI structured-output decoding and provenance-bound ingress support are source-committed. Explicit route selection, outbound JSON-Schema response_format projection, AgentContainer wiring, and developer-local validation remain pending. Treat CU-I.3 as PARTIAL, not complete; structured-output is not yet enabled as a production route.
## 2026-12-04 — ADR-080 CU-I.3 source integration update (LOCAL VALIDATION PENDING)

CU-I.3 now has a source-wired strict structured-output route for OpenAI Chat Completions only, gated by explicit trusted Provider configuration computer_use_tool_mode=structured_output; native remains the default. The selected mode is bound through the capability profile and Session lease, projected as an immutable strict JSON-Schema response_format, enforced by DynamicHTTPProvider, and decoded against the exact negotiated Tool set before the existing provenance-bound ingress and Request-bound admission. Native mode remains unchanged; no automatic fallback or additional execution authority exists.

Focused decoder, capability, transport and HTTP regression tests are committed but have not been run locally. CU-I.3 status: SOURCE-WIRED — VALIDATION PENDING. Live Provider compatibility, mediator, primary continuation, Desktop disclosure and full ADR-080/CU-H acceptance remain open.
### Current ADR-080 CU-I.3 implementation snapshot

Source-wired OpenAI structured-output route, explicit opt-in only; native remains default. Latest source/test commit on main: 26372b14aef9b2b062a7298035bdf9f330ef2b6d. Documentation commits follow this source revision. Local regression, Ruff and compile validation for CU-I.3 remain pending; do not report PASS.
### CU-I.3 source/test HEAD update — 2026-12-04

Latest source and regression commit on main: 63973cb8059be6ddecde9f73df52c5084258a20e. This includes the structured-output ingress provenance/admission regression. Local validation remains pending; this SHA is not a PASS claim.

## 2026-12-04 — CU-I.3 correction checkpoint (LOCAL REVALIDATION PENDING)

Developer-local focused run reported 119 passed, 2 failed, 42 subtests passed; Ruff reported 18 findings; compileall completed without diagnostics. Both pytest failures were caused by incomplete structured-output transport fixtures that omitted the required non-empty `intent.anyOf` schema branch. The fixtures and the intended explicit Provider-mode mismatch regression are corrected. Reported Ruff findings are corrected in the affected source/tests. Latest corrected source/test HEAD before this documentation update: `c5c578adcb5628cc6272463b463bd1902965baf6`. The same focused pytest, Ruff and compileall commands must be rerun locally on current main. CU-I.3 remains source-corrected, local revalidation pending; no PASS or live Provider acceptance is claimed.

## 2026-12-04 — CU-I.3 local validation update and final import-order correction (RERUN PENDING)

Developer-reported macOS/Python 3.14 focused pytest on the corrected transport fixtures: **121 passed, 1 non-failing AnyIO deprecation warning, 42 subtests passed (0.91s)**. Developer-reported `python -m compileall -q .` completed without diagnostics. Ruff then reported exactly three remaining `I001` import-order findings in `provider_tool_adapter.py`, `provider_tool_capabilities.py`, and `provider_tool_response_adapter.py`. The three standard-library import blocks have now been reordered on `main`.

The pytest and compileall evidence applies to the source state before this final import-only change. The targeted Ruff command, focused pytest command and compileall should be rerun on the latest `main` HEAD before recording the final CU-I.3 focused validation gate as PASS. The AnyIO warning is non-failing and originates in the installed AnyIO pytest plugin. Live remote Provider/macOS acceptance and full ADR-080/CU-H acceptance remain open.


## 2026-12-04 — ADR-080 CU-I.3 focused local validation PASS

Developer-reported macOS/Python 3.14 validation against current `main` source HEAD `f20b6ff27399c913c969890351569ee5645e2494`:
- Focused CU-I.3/provider regression pytest selection: **121 passed, 42 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.82s).
- Targeted Ruff: **All checks passed!**
- `python -m compileall -q .` from `backend/`: completed without diagnostics.

This closes the focused local regression/lint/compile gates for the CU-I.3 source-wired structured-output route. The AnyIO warning originates in the installed AnyIO pytest plugin and did not fail the run. This is not live Provider compatibility or remote-call evidence, and does not close CU-I.4 mediator orchestration, CU-I.5 fallback/continuation, Desktop integration/disclosure, or full ADR-080/CU-H acceptance. No automatic fallback or new execution authority is implied.


## 2026-12-04 — ADR-080 CU-I.4 mediator profile source implementation (LOCAL VALIDATION PENDING)

CU-I.4 adds trusted opt-in mediator configuration and a separate immutable Provider/Model identity profile, including exact fingerprint, reviewed text protocol, configuration revision and ephemeral credential availability validation. The feature remains configuration-only; mediator dispatch/orchestration, canonical intent admission, primary continuation and Desktop disclosure are not implemented. Local validation pending. See the CU-I contract and ADR-080 decision.


## 2026-12-04 — ADR-080 CU-I.4 focused local validation checkpoint

Developer-reported local Backend validation for the CU-I.4 mediator profile and Provider Tool regression selection: pytest **132 passed, 48 subtests passed, one non-failing AnyIO `PytestRemovedIn10Warning`**; targeted Ruff **All checks passed!**; and `python -m compileall -q .` completed without diagnostics. This closes only the focused mediator configuration/identity resolver source, regression, lint and compile gates. It does not establish live mediator Provider calls, prompt projection/orchestration, intent admission, primary continuation, fallback, Desktop integration/disclosure or full ADR-080/CU-H acceptance. No dispatch or execution authority is enabled. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-04 — ADR-080 CU-I.5 constrained mediator orchestration (SOURCE COMMITTED; VALIDATION PENDING)

The Backend now has a bounded mediator orchestration service and a RequestWorker handoff selected only when trusted primary Tool negotiation returns an empty advertised Tool set and an explicit, distinct mediator profile resolves. The mediator receives the exact Task text plus Backend-validated postconditions, authorized application IDs and closed Registry schemas; credential-like Task text is rejected. Protocol-specific transport enforces a 2,048-token ceiling, 8 KiB input/output text limits and a maximum 15-second deadline across OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. A durable Request-fenced Session attempt event is committed before submission and prevents replay after uncertain outcomes. Exactly one strict versioned intent is decoded, Backend provenance/call identity is created, and the existing Request-bound admission and TrustedProviderToolConsumer remain the only consumer route. Source and regression tests are committed; local pytest/Ruff/compileall validation is pending. CU-I.6 primary continuation, CU-I.7 Desktop disclosure and integrated/live acceptance remain open.


---

## 2026-12-05 — ADR-080 CU-I.5 mediator transport correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Corrected the mediator HTTP transport's missing JSON import, nested async context-manager lint, and non-object response exception type; added a mocked streaming regression. ProviderBridge retains its intentional fail-closed mediator exception boundary with an explicit lint rationale. Local pytest/Ruff/compileall remain pending; no live Provider acceptance or full ADR-080 completion is claimed. See the CU-I contract and Validation Log.


## 2026-12-05 — ADR-080 CU-I.5 focused validation update

Developer-reported local evidence: the focused CU-I.5 pytest selection passed **83 tests and 11 subtests** with one non-failing AnyIO deprecation warning, and the targeted compileall command completed without diagnostics. After the final two import-only Ruff corrections were pulled/applied, the full eight-file targeted Ruff command reported **All checks passed!** The corrections were pushed in source commit `8c51481094cb2d16ab6d73007882858f93c99a8d`. Pytest and compileall were not rerun after those final import-only changes, so exact-HEAD reruns remain pending. CU-I.5 live Provider acceptance, CU-I.6 primary continuation, Desktop disclosure/integration and full ADR-080/CU-H acceptance remain open. See the CU-I contract and Validation Log.


## 2026-12-05 — ADR-080 CU-I.5 focused local validation PASS

Developer-reported local Backend validation after the final import-only source corrections: focused pytest **83 passed, 11 subtests passed**, with one non-failing AnyIO deprecation warning; targeted Ruff on HTTP transport/ProviderBridge and the complete eight-file selection both **All checks passed!**; targeted compileall completed without diagnostics. This closes the focused local CU-I.5 pytest/lint/compile gates only. Live Provider compatibility, CU-I.6 primary continuation, CU-I.7 Desktop disclosure/integration and full ADR-080/CU-H acceptance remain open. Exact commands and evidence scope: `docs/history/VALIDATION_LOG.md` and `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`.


## 2026-12-04 — ADR-080 CU-I.6 primary Tool Result continuation

CU-I.6 source is implemented on `main`: successful read-only observation Tool Results now require a durable Session continuation claim bound to the exact Request/Session/iteration/interaction/Tool Call, canonical result digest and primary Provider/Model/fingerprint. RequestWorker revalidates the same primary identity before dispatching the next turn through the existing ProviderBridge path. The claim is at-most-once and is not replayed after uncertain submission. Regression source is committed; developer-local pytest/Ruff/compileall remain pending. CU-I.7 Desktop disclosure and full ADR-080/CU-H acceptance remain open. See the CU-I contract, Computer Use Session Contract and Validation Log.


## 2026-12-04 — ADR-080 CU-I.6 focused local validation PASS

Developer-reported focused Backend validation now passes: **85 pytest tests, 11 subtests**, one non-failing AnyIO deprecation warning; targeted Ruff reports **All checks passed!**; targeted compileall completes without diagnostics. The only post-validation source edit was a formatting-only removal of one redundant blank line, committed as `1fcbdb980b82c0bb1a837f410d5f9257af35c980`. CU-I.6 focused local gates are PASS; live Provider acceptance, CU-I.7 Desktop disclosure/integration and full ADR-080/CU-H acceptance remain open. Exact evidence is recorded in `docs/history/VALIDATION_LOG.md`.


## 2026-12-04 — ADR-080 CU-I.7 Desktop source checkpoint (LOCAL VALIDATION PENDING)

Desktop now has Settings → Computer Use Tool Calling for exact primary Provider selection and explicit, default-off mediator opt-in. The separate mediator Provider/Model is selected only from enabled text-capable Providers using the reviewed API/Ollama protocols and one unambiguous configured model. The exact identity and a new configuration revision are stored under the existing primary Provider `computer_use_mediator` setting; Backend remains authoritative for credential/runtime/fingerprint/Session validation. Focused policy and widget regression source is committed.

Local Flutter format/tests/analyzer are pending. The screen discloses route precedence but does not infer an active route. Request-bound Backend route diagnostics and stable per-interaction unavailable reasons remain open, so CU-I.7 is partially implemented, not PASS. CU-I.8 integrated/live acceptance and full ADR-080/CU-H acceptance remain open. See `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-05 — CU-I.7 Desktop corrective source checkpoint

The first developer-local Flutter Widget test failed on the pre-fix source because the mediator SwitchListTile was placed under a decorated panel without its own Material surface; the resulting assertion prevented the opt-in control from rendering. Analyzer also reported two info-level dropdown deprecations. The switch now has a transparent Material surface, both dropdowns use `initialValue`, and the Widget fixture asserts the exact Provider Definitions list request. Fix commits: `46a1a5b5069e6440aa409d2eb95a349713a128dc`, `767d4133cf533326ed3fe3bd34aec84f3baa4a39`. Post-fix local format/tests/analyzer remain pending; CU-I.7 is partial, not PASS. See Validation Log for developer-reported commands and results.


## 2026-12-05 — CU-I.7 Backend focused validation checkpoint

Developer-local Backend evidence is now complete for the focused route-diagnostics slice: pytest **53 passed, 8 subtests passed** (one non-failing third-party warning), targeted Ruff **All checks passed!** after the comment-only RUF100 correction, and targeted compileall completed without diagnostics. Pytest/compileall preceded that comment-only correction; Ruff was rerun afterward. This is focused Backend validation only. Desktop Task Execution Viewer tests/formatter/analyzer, integrated/live routing, and full ADR-080/CU-H acceptance remain open. Detailed commands and scope are in `docs/history/VALIDATION_LOG.md`.

## 2026-12-05 — Diffusers Desktop focused Flutter validation

The duplicate tail in `desktop/lib/services/native_inference_service.dart` was removed in source commit `65576f6db070a9ba459b20cf1008e025ab2b4c02`. Developer-reported focused Flutter tests for NativeInferenceService and bundled inference engine UI: **150 passed**. Targeted analyzer completed with 86 info-level diagnostics and no error-/warning-level diagnostics in the supplied output; Dart format validation remains pending. This closes only the focused Flutter test gate. macOS signed XPC Worker capability acceptance, sandbox/network-denial acceptance and end-to-end Diffusers download/hash/install remain open; backend installability remains fail-closed. Exact evidence is in `docs/history/VALIDATION_LOG.md`.



## 2026-12-05 — CU-GGUF-1 Legacy Operation / new Task boundary (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

New Composer Computer Use Task submission now performs an independent fail-closed eligibility check at `_sendComputerUseTaskPrompt`, in addition to the model-selection projection. Local GGUF remains ineligible for new Task-level Tool transport, including when a GGUF Provider is mislabeled with the Ollama protocol. Persisted Operation continuation is separate: the new binding policy accepts an existing Local GGUF Operation only when its immutable Provider ID and model ID match the configured Provider ID and GGUF model-path basename. The shared Operation service/runner, approval, digest, Action admission and Backend execution boundaries remain unchanged. GGUF continuation remains text-only; no Tool adapter, fallback or new execution capability is added.

Focused regression source covers new-Task GGUF rejection (including protocol spoofing), exact persisted GGUF Provider/model binding, and rejection of changed or missing identities. Developer-local Flutter tests, formatter, analyzer and `git diff --check` have NOT been run in this environment. CU-GGUF-1 is SOURCE IMPLEMENTED — VALIDATION PENDING, not PASS. See `docs/desktop/CU_GGUF_1_LEGACY_TASK_BOUNDARY.md`.


## CU-GGUF.2 focused API/process-cleanup validation — 2026-12-06

Developer-reported local validation: focused pytest **10 passed, 5 subtests passed**, targeted Ruff **PASS**, and targeted compileall completed without diagnostics. One non-failing AnyIO deprecation warning was emitted. These results close only the focused API-boundary/process-cleanup regression gate; they do not prove full Backend acceptance or live llama-server/real-GGUF interoperability. See `docs/history/VALIDATION_LOG.md`.


## CU-GGUF.2 focused streaming/process lifecycle validation — 2026-12-06

Developer-reported macOS validation: **12 focused pytest tests and 5 subtests passed**, targeted Ruff passed, and targeted compileall completed without diagnostics. This covers the API boundary, cancellation-resilient child cleanup, and the bounded 8 KiB streamed response regression. One non-failing AnyIO CallSpec2 deprecation warning was emitted. Full Backend and live llama-server/real-GGUF acceptance remain open. See docs/history/VALIDATION_LOG.md.


## CU-GGUF.2 private local transport — 2026-12-06

The inference adapter now uses a per-invocation Unix-domain socket in a private temporary directory instead of selecting an ephemeral TCP port. This removes the free-port probe/bind race and prevents an unrelated local TCP listener from receiving the completion request. HTTPX is explicitly bound to that socket; the directory survives until child-process reaping. Source/regression committed; local tests and real bundled runtime compatibility remain pending. See docs/history/VALIDATION_LOG.md.


## 2026-12-06 — DRX-01.4 focused regression coverage (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added Backend Runtime Output regressions for truncated framing, per-file SHA-256 mismatch, and trailing stream bytes, each asserting fail-closed behavior and cleanup of the request-owned private temporary tree. Existing tests cover streamed wheel transfer, App Group access prohibition, stage discard on Helper failure, manifest traversal, truncated file data, partial Helper failure, timeout and cancellation. RunnerTests already cover bounded framing, exact input EOF, declared wheel inventory and output limits. Latest test source commits: `3f8e83db043ca787c0b2c3e8ec926ddbebbe4033` and fixture correction `27b09351754ef1771008254dfb68edee72dda484`.

Focused Backend unittest/Ruff/compileall must be rerun locally on exact main HEAD; no PASS is claimed for the new tests. Signed end-to-end Runner→Helper→XPC streaming and real Diffusers installation remain unvalidated.

## CU-GGUF.2 opt-in live server diagnostics — 2026-12-06

The opt-in real-runtime test now captures bounded error-level llama-server stderr (8 KiB in memory) to diagnose the unresolved sampler initialization failure. This capture is disabled in the normal production inference path; the public error contract remains unchanged. Source is committed, but local pytest/Ruff/compileall validation and a successful real GGUF strict-schema completion remain pending. See docs/protocols/LOCAL_GGUF_INFERENCE.md and docs/history/VALIDATION_LOG.md.


## 2026-12-06 — CU-GGUF.2 API-key binding regression validation

Developer-reported macOS/Python 3.14 focused pytest for `tests/test_gguf_computer_use_inference.py`: **9 passed**; one non-failing AnyIO CallSpec2 deprecation warning. The regression asserts minimum generated API-key length and exact reuse in the HTTP Bearer Authorization header. This closes only the mocked inference-service unit-test slice; live authentication, UDS/runtime interoperability, strict Tool Intent schema enforcement and Gemma 3 completion remain unproven. ADR-138 / CU-GGUF.2 remains OPEN / BLOCKED. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/LOCAL_GGUF_INFERENCE.md`.


## 2026-12-06 — Diffusers macOS Seatbelt focused validation update

Developer-reported Apple Silicon macOS / CPython 3.14 focused pytest results on source commit `0d0d76e198bb8bc0dba21982b61d053e0d323837`:
- `tests/test_diffusers_offline_sandbox.py`: **17 passed**, one non-failing AnyIO deprecation warning. The macOS integration case successfully created a no-pip private staging venv and executed the staged Python through the Seatbelt runner.
- `tests/test_diffusers_offline_runtime_installer.py`: **18 passed**, one non-failing AnyIO deprecation warning. Installer package commands in these regression tests are mocked; this is not a real installation.

The focused Seatbelt smoke and Installer regression gates are PASS. Real wheel installation, Managed CPython/XPC Worker execution and Runtime Output handoff, package-traffic network-denial, Registry activation, Diffusers/Torch imports and MPS image generation remain unvalidated. Security review and publisher/signature gates remain closed. Exact evidence is in `docs/history/VALIDATION_LOG.md`.

## 2026-12-06 — Diffusers XPC stage adapter focused validation

Developer-reported Apple Silicon macOS / CPython 3.14 run from `backend/`: `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v` completed with **21 tests, OK** in 7.594s and no warnings. Coverage includes streamed wheel transfer, fixed Worker command order, capability-probe checks, cancellation/cleanup, Runtime Output streaming and rejection of digest mismatch, truncation, trailing bytes and traversal. This closes the focused Backend XPC-stage adapter unittest gate only. It is not a live signed XPC Worker execution or real installation; actual wheel installation, network-denial under package traffic, Registry activation, Diffusers/Torch imports and MPS image generation remain unvalidated. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-06 — Diffusers XPC helper diagnostic validation completed

The bounded 4 KiB Helper stderr diagnostic change and newline-fixture correction now have developer-reported local focused validation: **22 unittest tests passed** in 7.124s; targeted Ruff returned `All checks passed!`; targeted compileall completed without diagnostics. This closes only the Backend adapter unit/lint/compile gate. Live signed XPC execution, actual wheel installation, Runtime activation, `torch`/`diffusers` imports, MPS inference and image generation remain unvalidated. See `docs/history/VALIDATION_LOG.md` and `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.


### Computer Use Provider ID validation follow-up — 2026-12-06

A Debug Desktop Computer Use request failed during trusted capability profile composition, before inference, because the profile's Provider ID validator allowed only 64 characters while the Provider API allows 100. The developer's four configured GGUF IDs measured 31, 73, 69 and 71 characters; the three longer IDs triggered the rejection. `provider_tool_capabilities.py` now allows Provider IDs up to 100 characters while preserving the canonical lowercase character set and a separate 64-character adapter ID limit. Regression tests cover observed long IDs and 100/101-character boundaries. No configured IDs or Session/fingerprint bindings were altered. Source/test commits: `d433cebd51373febbd9401ac58d2ca6dbf854002`, `69a5738cb78ac41a5462ecf21b6c06c7697f8800`. Local validation and live Debug Desktop retest are pending; Computer Use remains unaccepted end-to-end.

## 2026-12-06 — Diffusers Desktop offline bundle selection

Source commit `3ca8b59cb230687f280453c154ce2c02a0031e2f` adds a Desktop local ZIP selection path for the existing Diffusers offline-bundle review API. The app stages a temporary copy, computes SHA-256, sends the exact path/digest through local Desktop authentication, and validates the returned offline candidate identity. The candidate UI explicitly separates archive integrity from publisher identity/security approval and keeps installation disabled until the existing wheel review and macOS isolation gates are satisfied.

Validation is pending: no formatter, focused Flutter tests, analyzer or local macOS installation run has been performed after this source change. See `docs/history/VALIDATION_LOG.md` and the offline-install roadmap.


## Latest Desktop UI correction (2026-12-08)

The Settings Hub was updated to handle constrained window heights using a scrollable content column and viewport-bounded card height. The trigger was a user-reported 60 px bottom `RenderFlex` overflow in `settings_hub_screen.dart`. Local formatting, analysis, and Flutter validation are pending; do not treat the source change as locally validated until evidence is reported.


## 2026-12-08 — Computer Use trusted-handler rejection diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The trusted Tool consumer now preserves a bounded allowlist of non-sensitive error codes emitted by the read-only `observe_application` handler. The handler uses a typed `TrustedToolHandlerError` base; arbitrary exception text, runtime details and unknown codes remain hidden behind the existing generic fail-closed rejection. Tool admission, authorization, session fencing, handler dispatch and execution permissions are unchanged. Regression coverage verifies allowlisted-code preservation and rejection of arbitrary text.

Source commits: `87c6bf111040956ea98eb0462130a65cecb2718c`, `b793a62c5da392b79d2bfa23c71392403e65852a`. Test commit: `e9cc2434c96f01e937e6855ec634df430855af31`. Local unittest, Ruff and compileall have not been run; no PASS is claimed. Live Debug Desktop retest remains pending.


## 2026-12-08 — Computer Use lint corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Resolved Ruff import-order/import-source findings in the trusted Computer Use handler and consumer. ISO-8601 UTC `Z` deadlines retain explicit suffix normalization without broad string replacement. The broad consumer exception boundary remains intentionally fail-closed for unexpected handler failures and is explicitly documented for Ruff; no exception text is exposed. Local pytest, Ruff and compileall have not yet been rerun after these corrections.


A follow-up source review removed a duplicate import introduced during the Ruff cleanup. Final local lint/test verification is still pending.

## Computer Use — localized application launch follow-up (2026-12-08)

The legacy Semantic Layer's application-launch path now shares the trusted application alias resolver with the Operation-intent path. Exact known aliases (including Persian `ماشین حساب`) resolve to canonical bundle IDs. macOS dispatches known applications using `open -b` and verifies the process using its bundle identifier; unknown application names remain unchanged and use the prior `open -a` behavior. This is deterministic alias resolution, not fuzzy application search. Source and regression tests are committed; local pytest/Ruff/compileall and live Debug Desktop validation remain pending.


## 2026-12-08 — Installed application catalog lint follow-up (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Backend unittest run passed **123 tests** and compileall completed without diagnostics. The same run reported 25 Ruff findings across application intent, macOS adapter, local refresh API and focused tests. The findings were reviewed individually rather than applying unsafe autofixes: imports were normalized; the external-observer/background-refresh broad catches remain fail-closed and now carry scoped BLE001 suppressions; ISO timestamps retain explicit terminal-Z UTC handling through a dedicated parser; UTC timestamps use the Python 3.11+ datetime.UTC constant; invalid helper output now raises TypeError; deliberately explicit intent/action guards retain their structure; and nested test contexts were combined.

Correction commits: 50a31e76861aa6c1f15b9d285bf1d7e8a877ec96, c06afe727309fdd2f6ef4b833d04863f5f1f3112, 1aca8a6e870b008377f9d3c7a1319666c7e67b55, 987bc710d6384153170164372c9b1d8dba3df9df, 947cadbc23b46e1c2b8f5e983dc74af01e3fc929, 6fc641714011ca076a3b26f5a49bd9cf838bca76, 432fd1bb1389fc9d2999c0ae19f3ba4884be8cfa, b12708a153d98e093618271a194c7194c9258563.

The 123-test and compileall evidence predates these lint corrections. Post-correction Ruff, unittest and compileall reruns are required; no post-correction PASS is claimed.


## 2026-12-08 — Installed application catalog Ruff follow-up (LOCAL REVALIDATION PENDING)

The developer reran the focused Backend checks after the previous lint cleanup. The 123-test unittest suite passed and compileall completed without diagnostics. Ruff then reported three remaining findings: one import-order issue in application_intent.py and two stale datetime.now(timezone.utc) references in macos_adapter.py after the UTC import had been normalized. Both source findings were corrected in commits f05ce95db8e9f5e73301b1480a56983f91ab0804 and 16ca31f117e61b1593b0f3a60a67e3a85edd0894. The 123-test and compileall results predate these two final edits; rerun Ruff, the focused unittest suite and compileall before recording a final PASS. No post-edit validation is claimed.


## 2026-12-09 — Final application intent import-order correction

The developer reran the focused Backend checks after the previous source update: Ruff reported one remaining I001 import-order finding in application_intent.py; the focused unittest suite passed **123 tests**, and compileall completed without diagnostics. The import block was corrected in commit 4e08907443cfd12e16ab10d1fa3af704f9059449. The 123-test and compileall evidence predates this final import-only edit. A final Ruff rerun is still required; no post-edit lint PASS is claimed.

### Latest validation maintenance — 2026-12-09
- Applied a formatting-only import-order correction in `backend/agent/computer_use/application_intent.py` for the final reported Ruff `I001` finding.
- Awaiting the user's local Ruff rerun; do not treat lint as passed until its output confirms success.

### Validation maintenance — 2026-12-09
- The latest Ruff `I001` diagnostic was followed literally for `backend/agent/computer_use/application_intent.py`: `re`, `threading`, then `collections.abc.Iterable` with no blank line between them. Awaiting local Ruff confirmation.

### Validation maintenance — 2026-12-09
- Updated `application_intent.py` import grouping to follow Ruff's displayed diff, separating `collections.abc.Iterable` from the preceding imports. Local lint confirmation remains pending.


## 2026-12-09 — VG-02.5 Backend validation checkpoint

Developer-local macOS validation is confirmed for exact source commit `b54dd0b36bc428aba0146fa096998a5e18ee49dc`: focused Backend Ruff passed, 65 focused unittests passed, targeted compileall completed without diagnostics, and repository diff-check completed without diagnostics. The scheduler-only rerun passed 15/15 tests (a subset of the 65). This closes the focused Backend validation gate only; VG-02.5 remains partial while CPU-core reservation, per-stage CPU/GPU placement, macOS Debug/runtime integration, real model-backed generation, output inspection and hardware resource/thermal qualification remain open. Full command details are in `docs/history/VALIDATION_LOG.md`.


## 2026-12-09 — VG-02.5 typed stage planner foundation (LOCAL VALIDATION PENDING)

A pure typed video stage planner is committed at `backend/agent/inference/video_resource_planner.py`. It models CPU/Metal/ANE qualification, stage working-memory estimates, host RAM reserve and backend memory budgets; unknown/unqualified accelerators fail closed. The planner is not wired to live stage dispatch because the current Wan adapter remains monolithic and CPU-targeted. Focused tests are committed; local validation and runtime integration remain pending.

## 2026-12-09 — VG-02.5 stage-plan validation hardening (LOCAL VALIDATION PENDING)

The typed video stage planner now rejects an empty plan, duplicate pipeline stages, non-canonical stage ordering, and an invalid resource snapshot type before planning. Optional stages may be omitted, but supplied stages must preserve the declared pipeline order. This prevents a future dispatcher from treating duplicate or reordered stage entries as a valid plan. The planner is now connected to scheduler admission and the live adapter's explicit CPU module assignments. Execution remains one monolithic CPU-targeted CLI process; no accelerator dispatch or independent stage scheduling is enabled. Focused local validation of this integration is pending.

## 2026-12-09 — VG-02.5 in-flight thermal guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The video scheduler now monitors explicit macOS thermal telemetry during an active generation, in addition to pre-launch admission. Two consecutive valid `constrained` samples at a configurable internal interval (default 3 seconds) cancel the request through the existing adapter-owned process-group cleanup. `normal` resets the streak; unknown, malformed or unavailable telemetry resets the streak and does not itself cancel. Capability metadata publishes the default interval and threshold. Focused scheduler regressions were added; local validation is pending.

## 2026-12-09 — VG-02.5 scheduler/planner focused tests (PASS)

Developer-local macOS run passed the combined scheduler and typed stage planner unittest suite: **30/30 tests** at the source revision pulled from `f9e6f8038`. The planner's canonical stage-order validation remains strict; its fallback test fixture now supplies stages in canonical order. This closes the earlier focused unittest gate only; those tests predate the scheduler-to-adapter stage-plan integration. The planner is now connected for CPU module placement, while Metal/ANE execution, real model-backed generation, macOS integration and M-series hardware qualification remain open. See `docs/history/VALIDATION_LOG.md` for exact command evidence.


## 2026-12-09 — CU-J.1 Visual Evidence Lifecycle Integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The existing per-Operation observation route now consumes an atomic Backend-side, Operation-bound one-shot capture-attempt claim in the canonical VisualEvidenceStore for all consented capture outcomes, including native failure/unavailable/timeout/cancel. Repeated claims fail closed and cannot upload a second image. Claims bind Operation/approval/Request/Conversation/digest/application identity, are bounded (64 active attempts), expire within the Operation deadline (maximum 900 seconds), and are released on request/operation cleanup. Existing image byte/pixel/entry/aggregate/TTL bounds and the separate API Vision consent route remain unchanged. Production ADR-080 Provider Tool remains AX-only; no parallel capture/store/Tool transport was added.

Regression tests cover failed-attempt consumption, duplicate rejection, cleanup and repeated API observation. Source commits: a488aeeb420c80daf7fb9dd6fefef64e7671cb44, 48e80bf0297d50ce44a5f139da6bae1dbea9f468, 33e891ab36f21fa24c8623f32a197d8a68fe7ada. Test commits: e114b499ff436cdd3a50a9e6dd0f8825fadfeec2, a4a0b287c95b120ebd0619625e46cead4af9e66a. Focused developer-local validation is pending; no PASS is claimed. Live macOS TCC/ScreenCaptureKit/Provider acceptance remains open.


**CU-J.1 follow-up:** the evidence store itself now requires the matching attempt claim before image upload and atomically consumes the upload allowance under its lock. This closes unclaimed and concurrent duplicate image upload paths. Additional source commit: `1791e54d8fbef47e6e0da638a32a4fa69c73f216`; regression commits: `e0f4dc22d279fe0eddf1ef8fd9f7602fff00e4eb`, `0b97fc33b350ac260ae19f93ffcb945b7d8b9b51`. Focused local validation remains pending.


**CU-J.1 consent hardening:** the observation API now verifies the complete authenticated Desktop consent binding (schema/source, Operation/Request/Conversation, approved proposal digest, application, one-shot/one-frame mode and strict retention bounds) before consuming the attempt. Mismatched cross-Operation consent fails closed without consuming the valid attempt. Source commits: `c4967494be02cd77591e96aa4d0ed006fc50250b`, `8bf330fa59b87e4ae63f4a4f2b3199ce93f13cdc`; regression commits: `0912eda5eecb56f472ef565e8a8d6b7b145ed942`, `92027e0190f8eb2e2ebdbbd6b22c5b13c23caf17`, `424da28573de9c3af6dbb766b7065a1e13501b99`. Local validation remains pending.


**CU-J.1 local validation update (2026-12-10):** developer-local focused pytest reported 46 passed and 15 subtests passed (one non-blocking AnyIO deprecation warning); targeted compileall produced no diagnostics. Ruff found one remaining I001 import-spacing issue in `backend/api/computer_use_approvals.py`, corrected on main in `577a1b10d46f2f49613b6b051609c4a8a5cfc491`. The developer also reported a diff-check trailing-whitespace finding in the validation log; the affected metadata line is clean in the current main file. Post-correction local rerun is pending; the earlier test result is not attributed to the corrected HEAD.
 
## 2026-12-10 — VG-02.A Model-Agnostic Execution Contract

**Status:** Source and focused regression tests added; local validation pending. The new Backend contract introduces immutable model/artifact/request/result values and an explicit application-owned video driver allowlist. It pins exact model and Runtime provenance, host target, bounded parameters/output, one-shot dispatch, deadline and cancellation behavior. Existing Wan/stable-diffusion.cpp dispatch remains unchanged; no additional model family, Runtime, accelerator or Chat route is enabled. See docs/protocols/VIDEO_GENERATION_EXECUTION_CONTRACT.md and docs/roadmap/VG-02A_MODEL_AGNOSTIC_EXECUTION.md.


## 2026-12-10 — CU-J.2 one-shot OCR attempt hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The local OCR consent, per-Operation API route and Desktop projection into the same local Ollama model are implemented. The latest hardening consumes exactly one OCR attempt on the canonical VisualEvidenceStore entry before reading evidence bytes or invoking Apple Vision; the claim is owner-bound, atomic under concurrent requests, remains consumed on failure and inherits evidence expiry/cleanup. Duplicate calls fail closed without launching another helper. Source and regression commits are recorded in `docs/history/VALIDATION_LOG.md`; the normative lifecycle is in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` §7.5. Developer-local Backend pytest/Ruff/compileall must be rerun after these changes. Desktop validation remains PASS as previously reported (865 tests; analyzer has 179 info findings, zero warnings/errors; format check clean). macOS OCR runtime smoke and end-to-end integration acceptance remain pending, so CU-J.2 is still partial.

## 2026-12-10 — CU-J.2 Desktop OCR response validation (SOURCE COMMITTED; LOCAL RERUN PENDING)

The Desktop Operation API client now rejects malformed local OCR responses before projection into target-resolution reasoning. It validates the 32 KiB text budget, line count/length, exact joined text, confidence and normalized geometry in addition to schema/trust/status. Focused Flutter test, format, analyzer and full-suite reruns are pending for this newest Dart change. The earlier 865-test/analyzer/format evidence predates it. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-10 — CU-J.2 OCR projection budget alignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend now includes newline separators when enforcing the 32 KiB final OCR text budget, matching Desktop's exact joined-line projection validator. A regression covers the near-limit 256-line case. Backend focused pytest/Ruff/compileall remain pending after this change. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-10 — VG-02 Desktop preflight dialog validation checkpoint

Developer-reported macOS validation on pulled revision `29c85d3e079ee961693044de6e747ac1ec8f2ab5`: preflight dialog Widget tests passed (5 tests), native inference service tests passed (141 tests), and `flutter analyze` completed with 179 info-level findings and no warning/error-severity findings. Eight deprecated DropdownButtonFormField `value` infos are localized to the preflight dialog. Conversation timeline test, formatter verification and full Desktop suite remain pending; focused evidence must not be presented as full Desktop acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-11 — Desktop Local AI Setup compatibility handoff removal

The Desktop System & Inference Engines page no longer includes Managed Runtime compatibility/model inference panels. Downloaded Models Install engine uses exact model-to-engine metadata resolution and the existing focus/scroll/orange-highlight path. Model download/import navigation no longer automatically invokes model-scoped compatibility. Unknown engine mappings fail closed without guessing. Standalone Bundled engine installation remains intact. Source changes are committed on `main`; developer-local Flutter validation remains pending. Details: `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-11 — Downloaded-model engine resolution fallback

Desktop now resolves downloaded model engine requirements through the shared RuntimeEngineCatalog helper. Backend required_engine_id: null no longer suppresses usable nested inspection/source metadata; ambiguous GGUF entries remain fail-closed unless explicit task or recognized family evidence exists. Regression tests were added. Local Flutter formatting, focused tests and analyzer remain pending. See docs/desktop/LOCAL_AI_SETUP_SCREEN.md and docs/history/VALIDATION_LOG.md.


Additional regression commit: cb371b5fca846f404ead0f0d5df294d9a28fcb71 adds a positive GGUF family-name resolution case for a Llama repository identity.


Additional fail-closed regression: 7dd679b4460efee13bf3700693177f5ea3468ce9 prevents unsupported diffusion GGUF families (including Flux/SDXL/Qwen-Image) from falling through to llama.cpp; f55f4fe517ad017c75d045e0826b66755a9174a9 covers that behavior in the catalog tests.


### 2026-12-11 — Engine resolution is Backend-authoritative

Backend engine_requirement is the single decision point for a downloaded model's bundled engine and now reports engine_resolution (reason_code + evidence) per inventory entry. Desktop only displays it and checks the catalog card; it falls back to its own heuristics only for an older Backend. Backend validation passed locally; Desktop Flutter validation is pending (see docs/history/VALIDATION_LOG.md). Commit: 35d127abef786f958f4e5a54f29517a36180fed0.


### 2026-12-11 — Silent online engine fallback

If local evidence cannot select an engine for a Hugging Face-sourced model, the Backend retries with that model's pinned Hub metadata (and base model) through a Backend-owned endpoint; Desktop only triggers it silently. Details: docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md. Backend validated locally; Desktop Flutter validation pending. Commit: f260a081a9525d324871f42333d9f94fcacc0533.


### 2026-12-11 — Universal video model-family Driver architecture registered

ADR-144 and the normative contract `docs/protocols/UNIVERSAL_VIDEO_GENERATION_RUNTIME_CONTRACT.md` define family-neutral video model resolution and separately qualified application-owned Drivers. Implementation is planned as UVG-01 through UVG-13 in `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`. Batch A includes the canonical package/capability source contract and focused tests; its source-contract validation is accepted. No production route or model-family support is enabled. The current Wan-specific Provider gate and the partial production integration of other candidates remain implementation gaps.

## 2026-12-11 — UVG-03 focused Driver registry validation PASS (COMPOSITION OPEN)

Developer-local macOS evidence on `2cf1121af137112ac90bffe63bab61897b9a936d`: 24/24 focused unittests passed; targeted Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. The focused Driver declaration/registry/observability source slice is validated. UVG-03/Batch B remains PARTIAL because explicit Backend composition registration is absent. Route migration and real model-backed acceptance remain later UVG work. See `docs/history/VALIDATION_LOG.md`.



## 2026-12-12 — ComfyUI general image/video integration (ADR-146)

The product requirement is a general ComfyUI workflow integration for compatible image and video models, including workflows requiring admitted Custom Nodes. Architecture baseline: ADR-146; normative contract: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md`. This is not yet implemented. Existing ComfyUI execution remains fixed core-node T2I only; ComfyUI video is unavailable. Implementation must reuse UMRMP lifecycle authorities, require provenance-bound explicit-consent node installation, compile typed workflows rather than submitting arbitrary workflow JSON, and preserve Wan/CogVideoX behavior until validated migration.


## 2026-12-12 — ADR-146 implementation increment 1 (SOURCE COMMITTED; VALIDATION PENDING)

Added a bounded read-only ComfyUI API client and focused test source. It is restricted to explicit numeric loopback HTTP endpoints, fixed metadata GET routes, bounded responses/concurrency and immutable node-inventory projection. Discovery does not authorize node execution. No app-owned ComfyUI process, workflow submission/compiler, Custom Node installation or image/video Driver registration is implemented yet. Existing ComfyUI execution remains fixed T2I only; ComfyUI video remains unavailable. Developer-local validation is pending.


## 2026-12-12 — ADR-146 implementation increment 2 (SOURCE COMMITTED; VALIDATION PENDING)

Added a typed ComfyUI workflow compiler and focused test source. It compares live discovered socket types with separate trusted node-admission records; validates task/input/link/output/cycle/resource constraints; fingerprints canonical graphs with package fingerprints; and requires opaque managed references for path-bearing inputs. It does not submit workflows or execute models and is not yet connected to trusted extension admission, artifact resolution, workflow catalog, ComfyUI process lifecycle or Driver/API/Chat. Existing ComfyUI remains T2I-only; ComfyUI video remains unavailable. Developer-local validation is pending.


Compiler scope: current admission pins required/optional socket names/types, outputs and output-node status, with scalar type checks and managed path references. Full per-socket constraints (numeric ranges/defaults/COMBO options) are not yet pinned; future dispatch must require final ComfyUI prompt validation and block nodes whose configuration constraints are not admitted. No ComfyUI execution path is enabled.


## 2026-12-12 — ADR-146 implementation increment 3 (SOURCE COMMITTED; VALIDATION PENDING)

Added the ComfyUI managed artifact filesystem resolver and typed compiler integration. The resolver consumes exact records from a future trusted MYAGENT inventory; it is not a parallel inventory/trust root. It verifies files under fixed model-category/input namespaces with no-follow file-descriptor traversal, regular-file checks, exact size and SHA-256, and constrains output prefixes to a safe single component in an empty request-owned output directory. The compiler now requires the typed resolver result and binds its artifact fingerprint into the workflow fingerprint.

Focused resolver/compiler regressions are committed, but developer-local unittest, Ruff, compileall and diff-check have not yet been reported. Trusted inventory provenance, process lifecycle/isolation, node admission/install, workflow catalog, prompt submission, output retrieval and image/video Driver integration remain open. Current ComfyUI execution remains the legacy T2I-only path; no general ComfyUI image/video workflow capability is enabled.

Implementation commits: `b1feb6462b065416fb38c2e1a138194cea786396`, `01f617e0d689697452f93fcd121b76818a063a29`. The compiler enforces exact equality between workflow-used and resolver-supplied reference keys.

Hard-link guard follow-up: file-backed ComfyUI managed artifacts with link count other than one are rejected and link count is rechecked after hashing. Source commit: `1f201cc29c118b91109a3578c733839e8c9c3215`; developer-local validation pending.


ComfyUI hard-link regression fixture follow-up: added the required `os` import for the `os.link` test setup. Source/test commit: `5be32a9849d2ea3222d4202c2d97bdf8eaec70f1`. Local validation remains pending.


ComfyUI ADR-146 increment 8 validation update (2026-12-12): developer-local validation is confirmed on revision `e561e6ead7c8399bfa78b86da35a98c293edc857`. The focused ComfyUI unittest discovery reports 92 tests passing; Ruff reports all checks passed; compileall and repository-root `git diff --check` complete without diagnostics. The Runtime/node-set binding remains a pure identity primitive. Existing UMRP consent/operation authorities, package acquisition/install lifecycle, accepted macOS helper/XPC isolation boundary, and any Custom Node execution remain prerequisites; ComfyUI video remains unavailable and `VIDEO_DRIVER_NOT_REGISTERED` is unchanged.


## 2026-12-12 — ADR-146 implementation increment 9 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a pre-install immutable ComfyUI node-package closure plan and a separate Runtime-to-plan binding. The plan resolves the exact approved recursive dependency closure from the application-owned catalog before package files exist, binds catalog revision/root IDs/package identities, and later verifies that measured installed identities match the exact reviewed plan. This corrects the distinction between pre-install consent identity and post-install inventory evidence. Compiler admission now uses the same recursive closure plan and exact transitive installed-package set. No consent/API, acquisition, durable operation, package installation/publication, activation, process launch or Custom Node execution is implemented. The existing measured binding remains the post-install check. The next increment must integrate the plan with existing UMRP authorities and define package-store publication/rollback ownership; the macOS Helper/XPC gate remains mandatory. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.
