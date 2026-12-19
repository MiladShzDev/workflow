## 2026-12-18 — ComfyUI standalone signed-package review

The ComfyUI card now exposes a standalone review entry on the macOS arm64 target. It accepts only one backend-issued `signed_manifest_v2` candidate with `installable=true` and the exact `darwin/arm64/metal/macos-arm64` target. Backend review reads only the signed runtime catalog; it does not fan out to unrelated engines' upstream resolvers. Approval stays on the existing one-time consent, durable install-operation, installer and Registry path. Approval refetches the signed manifest and downloads its files; package installation then uses those local files without online dependency resolution. No direct PyPI or unsigned-source fallback was added.

This is not yet a portable offline bundle/import flow: ComfyUI has no offline-bundle review/storage endpoint, and the signed candidate operation still needs network access to fetch the manifest and artifacts. The CUI-104 release candidate, complete dependency closure, trust configuration and target-runtime validation are also unavailable. Therefore this UI wiring does not yet enable an actual ComfyUI installation; without an installable signed candidate, review cannot begin artifact acquisition. Focused Bundled Inference Engines widget tests passed: **25 tests**; the isolated Backend ComfyUI candidate-provider regression passed. Targeted `flutter analyze` is not clean: it reports 9 style infos and 1 unused-local warning in the large screen source; no clean analyzer PASS is claimed.

The current Backend is CPython 3.14.6 while the ComfyUI ABI candidates are 3.13/3.12, and the registered managed ComfyUI inference adapter is Linux CUDA-only. These target mismatches are separately recorded in the CUI-1 audit; even a signed package set would not by itself establish macOS/MPS image or video inference.

The packaged macOS runtime acquisition resource is currently `{}` and is rejected by the launcher; candidate review therefore fails closed before it can fetch a signed catalog. The app also requires an already-provisioned replay checkpoint, while packaged startup does not create one. Both release trust configuration and replay-state provisioning remain prerequisites, separate from the ComfyUI bundle work.

## 2026-12-11 — Runtime resolver Dart compile correction (SOURCE COMMITTED; LOCAL RERUN PENDING)

Developer-reported `flutter test test/bundled_inference_engines_section_test.dart` could not load because `runtime_engine_catalog.dart` declared a non-const `RegExp` factory invocation as `const`. The resolver now initializes that expression with `final`. The same report identified the unused `existingModelIds` snapshot and `importedModels` filtering computation in the downloaded-model import flow; both dead computations were removed.

No runtime behavior or model-routing policy was changed. The developer-reported `flutter analyze` output also contained two compile errors at the RegExp declaration, one unused-local warning, and numerous existing style infos/warnings. The focused test did not execute. Rerun focused tests, formatter and analyzer locally; no PASS is claimed.

## 2026-12-08 — stable-diffusion.cpp automatic activation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The stable-diffusion.cpp engine-card install workflow now proceeds from explicit candidate consent to download, provenance/digest checks, safe extraction, bounded `sd-cli --help` health/capability probe, and atomic Registry activation of the exact release. The Desktop no longer presents a separate Managed Runtime Activation panel or manual Activate/Roll back controls. Engine-card status reads the exact installed Runtime record's `active` field. A failed CLI probe prevents the install from being published as active.

The probe checks the Wan CLI option surface used by the adapter; it does not load model weights or prove real generation. Local Backend/Flutter validation and macOS end-to-end testing remain pending.

## 2026-12-08 — Native Inference Discovery grid height correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

The Discovery Models result viewport now derives its height from the number of cards actually rendered, the responsive column count, and the same 326 px card extent / 20 px row spacing used by the GridView. The prior fixed calculation assumed eight cards at 286 px each, while the actual cards were 326 px; at four columns this under-sized the viewport by exactly 80 px. Shared layout constants and regression tests cover the reported eight-card case, additional rows, the 20-card page limit, empty state and invalid geometry. The outer page remains the vertical scroll owner; no nested scrolling or card clipping was introduced.

Source changes: `desktop/lib/models/model_catalog_grid_layout.dart`, `desktop/lib/screens/native_inference_screen.dart`; regression: `desktop/test/models/model_catalog_grid_layout_test.dart`.

Local Dart formatting, Flutter test, analyzer and macOS Debug UI verification are pending. No PASS is claimed until run locally.

## 2026-12-07 — stable-diffusion.cpp managed macOS release installation

Source implementation committed; local validation pending. The Bundled inference engines card now has a standalone Runtime review/install path for stable-diffusion.cpp on macOS arm64 CPU. Backend resolves the official leejet/stable-diffusion.cpp GitHub Release, obtains one-time candidate-bound consent, downloads the exact macOS arm64 ZIP, validates archive structure and the unique arm64 sd-cli executable, and publishes an inactive managed Runtime record. The official macOS CI build is universal arm64/x86_64 but CPU-compatible: it does not set -DSD_METAL=ON, and upstream CMake defaults SD_METAL to OFF on Apple platforms.

Trust is upstream release metadata only. GitHub publisher SHA-256 is checked when supplied; a local SHA-256 alone is not publisher authentication. Engine installation does not download model weights or establish model compatibility, activation, readiness, or a working video inference adapter. Those remain separate roadmap work.

## 2026-12-06 — ADR-138 GGUF Computer Use transport update

Local GGUF Providers continue to use the reviewed `llama_cpp_chat_completions` protocol and existing OpenAI-compatible llama-server endpoint. The Tool Intent contract is now supplied as bounded prompt text and generated with ordinary chat completion; the Backend no longer requires engine-side strict JSON Schema/grammar generation. The response is still untrusted and must pass the existing local decoder, trusted Tool Registry and Request-bound admission path. No custom llama.cpp fork or engine modification is required.

This supersedes earlier descriptions of the GGUF route as engine-constrained structured output. Local Backend validation and real Gemma 3 4B IT live completion are pending. See ADR-138 and `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

---

## 2026-12-06 — CU-GGUF.2 focused Desktop regression validation PASS

Developer-reported macOS Flutter validation after the Desktop source corrections:
- The focused model-selection, operation/model-binding, operation-service and operation-runner suite passed: **44 tests**.
- Targeted analyzer over `main.dart`, the model-selection and operation/model-binding models, and their direct tests reported **No issues found**.
- `git diff --check` completed without diagnostics.
- A Dart formatter invocation was not reported. This validates the focused Desktop regression surface only; broader Desktop coverage and live llama-server/model interoperability remain outstanding.

Exact commands and evidence: `docs/history/VALIDATION_LOG.md`. Source fixes: `066813d5`, `26944400`, `7d75f1a9`.

---

## 2026-12-06 — CU-GGUF.2: existing and new GGUF Providers enabled for CU-I (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

New Local GGUF Providers are registered with the reviewed `llama_cpp_chat_completions` protocol and CU-I strict structured-output mode. Before Chat or Settings presents providers, Desktop automatically upgrades each eligible legacy GGUF provider in place only when its Provider type, canonical GGUF endpoint and model package path match. The upgrade preserves the Provider ID and package path, adds the exact model ID/protocol/adapter/tool endpoint, and synchronizes the optional mmproj and text/vision capabilities. A different model path or non-GGUF Provider is not overwritten.

Computer Use proposals run through the verified bundled llama-server and return only constrained JSON. The existing CU-I response decoder, Request/Session provenance, durable admission and TrustedProviderToolConsumer remain the only Tool execution path. Ordinary GGUF chat stays on llama-cli. Local Backend/Flutter validation and real-model acceptance remain pending; no PASS is claimed. See ADR-136 and the local GGUF / Computer Use contracts.

---

## 2026-12-05 — Diffusers Install readiness in Debug builds (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The ordinary Diffusers Install action remains the official PyPI → verified wheelhouse → signed XPC Worker → managed Installer flow; a ZIP is not a prerequisite. In a Debug build, the Direct PyPI review can become approvable only when the app-bundled helper obtains the exact `worker_verified_debug_execution_enabled` capability and the Worker reports staging available, valid Team signature, effective App Sandbox + inheritance, no network-client entitlement and managed CPython ready. Backend repeats this check before consuming the user's one-time consent.

Release/Profile builds continue to report execution disabled, so the Install action remains non-approvable there. A missing helper or failed probe also leaves the review non-installable. This does not bypass user consent, wheel inventory/digest checks, fixed Worker commands, output manifest verification or Installer publication. Publisher identity remains unverified where PyPI metadata is the only digest source. Debug source validation and actual in-app installation are pending.

---

## 2026-12-04 — Backend Consent and Desktop Install remain fail-closed pending XPC acceptance

The native XPC Service still reports `execution_enabled=false`. Backend now mirrors that state with `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED = False`: a Diffusers Direct Upstream PyPI review may be shown, but `approval_ready=false` / `installable=false`, and the approval API rejects approval before consuming the one-time decision. Desktop displays the explicit reason and keeps the Install Diffusers control disabled. This prevents a user-facing Install action from consuming consent and then failing at the native hard gate.

Do not flip the Backend constant or Swift `workerExecutionEnabled` independently. Both may be enabled only after live signed Helper/Worker XPC execution, effective sandbox inheritance, network denial, workspace confinement, and real macOS installation/recovery acceptance pass.

Backend gate and regression: `0881530987aaf1020239310291a60b52982b9fdb`. Desktop gate and widget regression: `fa59ed8a4c1ef40d6334c5f5344c35cadd825795`. Local validation pending.

---

## 2026-12-04 — Diffusers primary Install flow: official PyPI → isolated Worker (LOCAL VALIDATION PENDING)

The primary Diffusers Install action is a server-owned Direct Upstream PyPI review, not a local ZIP picker. Desktop presents the reviewed version, exact wheel count/size and explicit trust limitation. The user’s Install decision is the one-time consent; Backend downloads the reviewed wheel closure from official PyPI, checks the exact file sizes and SHA-256 values, then transfers it to the signed XPC Worker. The transfer adapter verifies the copied inventory against the reviewed wheel list before the Worker executes its fixed Create → Install → Validate commands. Installer publishes the validated output as an inactive managed Runtime record.

The button is labelled “Install Diffusers”; supporting text identifies official PyPI as the download source. PyPI release metadata is not publisher authentication: the UI explicitly states that publisher provenance is not verified. The optional local `offline_bundle` intake remains separate and must not be presented as a prerequisite for the ordinary Install action.

The Worker is pinned to CPython 3.14.10, so this direct installation candidate is shown only on the matching CPython 3.14 target. Runtime activation, readiness and inference remain separate. Worker execution and Backend execution gates remain closed pending real macOS confinement and installation acceptance.

Source: `e5a6fdbdffe756d7f3cee66f428980105027481b`; tests: `9fdb48c31d0dedba3c5da466ad5f5fd65ba1f294`. Local validation pending.

---

## 2026-11-29 — Diffusers standalone signed Runtime review (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers engine card exposes standalone Install review without requiring a selected model. Review is offered only for the admitted Linux x86_64 CUDA target or Apple Silicon macOS arm64 Metal target; the Backend independently revalidates NVIDIA device/VRAM evidence or macOS version/Metal capability before artifact acquisition. The action accepts only one installable `signed_manifest_v2` candidate for the exact host target. Its approval scope is bound to the Diffusers runtime ID and does not bypass explicit one-time consent, fresh signed-manifest/replay/candidate revalidation, the durable install operation, or inactive Registry publication.

Backend installability requires the Diffusers root package to carry a signed CPython `python_environment`, match the current host's exact CPython minor, and use one of the two supported target tuples. Signed probe policy and complete review provenance remain mandatory. The generic manifest-draft tool derives wheel inventory and SHA-256 values from the actual archive; the managed installer creates a new venv and installs only those exact wheels offline. Before inactive Registry publication, it also imports CogVideoXPipeline, checks MPS/CUDA availability for the selected host, and exercises the Diffusers MP4 export helper using synthetic frames. This package smoke does not load model weights or prove actual inference.

The static engine discovery catalog remains non-authoritative and continues to declare `install_supported=false`. The Install affordance is a request to review the trusted runtime catalog, not a claim that a release is configured. No installable Diffusers candidate is available until a complete target-specific pinned wheelhouse, signed package manifest, trusted manifest endpoint/replay state, license/SBOM review and release-owned probes are published. CogVideoX inference remains separately gated by its supported adapter/model host matrix. Desktop formatting, widget tests, analyzer and repository-root diff-check are pending developer-local validation.

---

## 2026-11-29 — Restore Downloaded Models GGUF engine routing and card focus (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

The task-aware GGUF mapping initially made format-only GGUF resolution ambiguous after `stable-diffusion.cpp` was added for video generation. Local managed GGUF inventory entries and other legacy GGUF records often have no pipeline task, so the resolver returned no Runtime ID and the Install engine action fell through to generic Model Runtime Discovery. That bypassed the exact engine focus path, which is why the Bundled inference engine card did not receive its focus ID, orange border/shadow or targeted scroll.

The resolver now preserves the old text-model handoff for GGUF entries without task metadata, but explicit task metadata always wins. GGUF architecture metadata is also inspected: Wan-family architecture maps to the catalog's current `stable-diffusion.cpp` video entry; other recognized video architecture families remain unresolved rather than being routed to llama.cpp. Architecture is read from both the GGUF parser's `metadata` object and Hugging Face `model_metadata`. The previous integration missed root-level GGUF files in the Backend inventory: they were listed by extension without running the parser, so Desktop received no architecture and incorrectly retained the legacy text-model route. The inventory now performs the same bounded inspection for root-level files and verified-package artifacts, publishing `metadata.architecture` only when parsing succeeds. The generic format-only resolver still returns null for GGUF, preserving its ambiguity contract. A resolved Runtime ID continues through the existing `_focusRuntimeEngine` → `focusRuntimeId` path, restoring the exact card highlight and scroll.

Regression coverage adds taskless GGUF → llama.cpp, Wan architecture → stable-diffusion.cpp, unsupported video architecture → unresolved, explicit text/video task mapping, and a widget check that the focused card is scrolled into view and highlighted. The engine catalog widget expectations now reflect all 31 catalog entries.

Source commits: `d4a681d4`, `57c7dd4c`; tests: `c89bf652`, `1ac05eb0`. Local Flutter tests, formatter, analyzer and root diff-check remain pending; no validation PASS is claimed.

---

## 2026-11-29 — Restore installed Runtime inventory after Desktop restart (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The installed-engine card previously derived its Installed state from `GET /runtime-activation/status`. That endpoint intentionally requires an injected release-owned activation controller and successful startup recovery; ordinary Backend startup may leave that controller unconfigured when release trust/replay/probe inputs are absent. The screen then started with an empty in-memory list and displayed installed packages as not installed, even though the installer's durable `managed-runtimes.json` Registry remained intact. A successful install could appear Installed during the current session because the install response populated the local list.

A separate authenticated, read-only `GET /runtime-activation/inventory` endpoint now reads the durable ManagedRuntimeRegistry without requiring activation composition. Desktop loads this inventory during screen initialization and uses it for Installed labels. Activation status remains separately gated; this change does not activate a Runtime or bypass release-owned trust/probe requirements. An inventory read failure is rendered as **Inventory unavailable**, not **Not installed**, and the Install action stays disabled until a successful inventory read. Local Backend/Flutter tests, formatter, analyzer and diff-check are pending.

---

## 2026-11-29 — llama.cpp diagnostic test isolation correction

The first local validation of safe install-error propagation found one failing regression test because it reused a single approval fixture for a success invocation and then a second failure invocation. The second invocation correctly stopped at candidate revalidation (`RUNTIME_CANDIDATE_CHANGED_AFTER_APPROVAL`) before reaching the mocked installer failure. The test was split into independent success and failure fixtures, and the reported Ruff import-order/nested-context findings were addressed. Test commits: `747fea93`, `1e6b1a8a`. Rerun focused pytest and Ruff locally; validation is still pending.

## 2026-11-29 — Preserve safe backend install failure codes on the engine card

- The llama.cpp install provider no longer collapses every post-consent exception to one generic failure. It walks a bounded cause chain and retains only stable code-shaped reasons from allowlisted runtime namespaces.
- The durable operation manager validates the provider's `operation_error_code` before storing it. Exception messages, local paths and arbitrary diagnostic text remain private.
- A terminal `0/1` record from the previous implementation cannot identify whether extraction or publication failed because its stage was overwritten with `failed`. A new attempt after updating the backend will expose the safe reason code.
- Regression tests were added; local validation and live installation are pending.

## 2026-11-29 — Ignore stale terminal install operation on app startup

- Desktop previously restored every latest operation, including a failed terminal operation from an earlier session, and displayed it on the llama.cpp engine card before the user initiated a new review. This made a historical failure look like a current install attempt.
- Startup recovery now restores and polls only `queued`/`running` operations. A prior `completed` operation triggers a managed-runtime status refresh but is not shown as a new installation; prior `failed`/`cancelled` operations are not surfaced as current card activity. A failure occurring during the current session remains visible through the normal polling path.
- The backend's durable operation history is unchanged; this is a Desktop presentation/recovery correction. Focused Flutter tests, formatting and analyzer validation are pending.

## 2026-11-29 — llama.cpp rolling release resolution correction (LOCAL VALIDATION PENDING)

The official `ggml-org/llama.cpp` repository's `/releases/latest` endpoint currently resolves to stable tag `v0.8.0`, which contains only `nightly-tag.txt` and no native macOS package. The macOS arm64 binaries are published on the rolling `b*` prereleases. The direct-upstream resolver therefore now examines the newest 30 official releases and selects the newest non-draft release containing exactly one matching macOS arm64 archive. The selected candidate is explicitly marked **PRE-RELEASE** in the engine card and the review fingerprint binds that status. The exact GitHub repository, release tag, asset URL, size and digest checks remain enforced; no download begins before one-time consent.

This fixes the stable-endpoint/no-asset mismatch without treating the local SHA-256 as publisher authentication. Direct-release trust remains `upstream_release_metadata_only`. Backend acquisition/consent tests and focused Flutter tests/analyzer require a fresh local run. No live install is claimed.

---



## 2026-11-29 — Downloaded Models engine handoff and focus (MERGED TO MAIN; FOCUSED TESTS PASS; ANALYZER RERUN PENDING)

Downloaded Models now resolves a managed Runtime from an exact model-declared `runtime_id` or a unique exact format mapping in the app-owned Runtime engine catalog. For example, `gguf` uniquely maps to `llama.cpp-cli`. Ambiguous formats such as `safetensors` do not select an arbitrary engine. When the exact Runtime is installed, the model card shows its engine name; otherwise **Install engine** navigates to System & Inference Engines, scrolls to the corresponding Bundled inference engine card and highlights it with an orange border and shadow. The old model-compatibility handoff panel is not used for this exact engine-selection path.

The stable-diffusion.cpp card now requests a Runtime-scoped review without requiring a selected model. It is offered only for macOS arm64 hosts and resolves the official leejet/stable-diffusion.cpp release ZIP. The upstream macOS workflow creates a universal arm64/x86_64 CPU-compatible package (no -DSD_METAL=ON); the card displays the exact asset, size and whether a publisher digest is supplied. One-time approval precedes download and secure extraction of sd-cli; the Runtime is published inactive. Model weights are separate and no video inference capability is claimed.

The llama.cpp card requests a Runtime-scoped review without requiring model task metadata. For the exact `llama.cpp-cli` Runtime on macOS arm64 CPU, Backend prefers one `direct_upstream_release` candidate resolved from the official `ggml-org/llama.cpp` GitHub Release; it falls back to the signed Manifest v2 candidate only when no direct-release candidate is available. The card's first **Install** click performs candidate discovery and displays the exact release/asset for review; it does not download files. The candidate's **Install verified candidate** action is the one-time explicit consent. Backend then re-resolves the release and installed-version baseline, downloads the exact official asset, verifies its size and SHA-256 (and the publisher digest when supplied), securely extracts it, and publishes an inactive managed Runtime record. No package URL or metadata is accepted from Desktop. The installed Runtime remains inactive; activation, readiness, model loading and inference are separate gates. The direct-release trust status is `upstream_release_metadata_only`, not a MYAGENT signature or publisher-identity claim.

The UI/flow source changes were merged to `main` through PR #348 (merge commit `4b1a6bdbd41b5a60baa1d6cab89afe2c182f1b28`). Developer-reported focused Flutter widget/catalog tests passed 17/17. The subsequent analyzer info diagnostic at the post-frame BuildContext use was corrected on `main` in `848fd006e7ec349592b6bc47660fe46b4d73734e` by checking `targetContext.mounted`; analyzer rerun, formatting and diff-check remain pending. No live llama.cpp installation is claimed.

## 2026-11-29 — Engine-card candidate action layout correction (LOCAL RERUN PENDING)

The OpenVINO candidate decision widget test exposed a 4 px vertical overflow inside the fixed-height engine card. The existing Decline, Defer and Install verified candidate controls were compacted with a smaller minimum height, reduced padding and shrink-wrapped tap targets. Their approval/decline/defer callbacks and the non-MLX consent flow are unchanged. MLX-LM still uses its first Install click as the one explicit consent and does not render a second candidate approval action.

Source commit: `77bd64a8f3bf8738ccd752c94d45c101b45c7fea`. Developer-local rerun of both focused Flutter suites, targeted analyzer, formatter and repository diff-check is pending. No UI validation PASS is claimed until that rerun completes.

---

## 2026-11-29 — MLX-LM card UI validation correction (RERUN PENDING)

The first developer-reported local run of the focused MLX-LM/card widget-test batch failed to compile because its fixture used a non-constant string multiplication inside a const list. The fixture was corrected in commit 577ad75abe5231d44f758a78a515dc4fd216687d. The production UI and one-click consent/install orchestration were not changed by this correction. Both focused Flutter test files and the analyzer require a fresh local run; no PASS is claimed for this batch yet.

---

## 2026-11-28 — MLX-LM card-scoped managed installation path (SOURCE VALIDATED; LIVE SMOKE PENDING)

The MLX-LM engine card now uses the existing Direct Upstream PyPI review/consent and durable installation-operation flow. The card presents its exact candidate review and installation state in context; the Backend operation manager remains authoritative for progress, cancellation and terminal status. This does not add parallel installation or a second consent prompt.

A successful install is represented as an inactive Runtime inventory record. Desktop must not infer activation, Adapter health/readiness or model capability from package installation. Focused Desktop validation on the implementation revision passed 134 tests; targeted `flutter analyze` reported 86 info-level diagnostics and no warning/error diagnostics. Backend Runtime-1 validation on `3204ff1d8ab43659ed7b82484f85dc309a815aa0` passed 116 tests plus targeted Ruff, compileall and root diff-check. Real PyPI acquisition, managed install, model loading and Metal inference remain pending.

---

## 2026-11-28 — Bundled inference engine card-scoped install workflow (Batch UI-1; focused local validation PASS)

Removed the standalone OpenVINO installation review entry point from the Native Inference screen. OpenVINO review and installation are now initiated from its own Bundled inference engine card. Candidate review details and the existing consent actions are rendered in that card; durable install-operation stage/progress, package progress, errors and cancellation are associated with the matching Runtime card. The existing Backend operation lifecycle remains authoritative and still serializes installation; this UI change does not add parallel Runtime installation.

Runtime installation remains separate from activation and readiness. Successful installation must continue to publish an inactive Runtime record; no activation, health/readiness or inference behavior is added by Batch UI-1.

Developer-reported macOS validation after fast-forwarding `main` to `a724d3ed4282d63d0491c01903262b7197c91631`: the focused Bundled inference engine widget suite passed 9 tests; targeted `flutter analyze` over the section, screen and test reported no issues; root `git diff --check` completed without diagnostics. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B5: Direct Upstream OpenVINO install operation (FOCUSED LOCAL VALIDATION PASS)

Desktop now consumes the Direct Upstream PyPI review through the existing Runtime consent and durable install-operation workflow. The Install/Update action is the explicit user consent; it does not introduce a second confirmation. The service submits the server-owned review identity/decision, then the screen tracks the existing operation ID, stage/progress, terminal result and cancellation. On successful installation it refreshes the managed Runtime inventory.

Backend installation creates the managed OpenVINO CPython environment offline and registers one inactive Runtime record. Desktop must not represent that record as active or ready: the install-time package import/version check is not the Adapter health/readiness probe. Activation and inference remain separate lifecycle steps.

Developer-reported macOS validation on source HEAD `4ae295713ed7db2616f207d05777fa68a8cf7ece`: `flutter test test/native_inference_service_test.dart` passed 121 tests. Targeted `flutter analyze` on the service, screen and test reported 86 info-level diagnostics and no warning/error diagnostics. Dart formatting was explicitly waived. Backend validation and clean-tree evidence are recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-28 — Direct Upstream PyPI review parsing (FOCUSED LOCAL VALIDATION PASS)

The Desktop Native Inference service now parses the Direct Upstream review shape containing a wheelhouse fingerprint and multiple exact wheel records (project, version, URL, size and SHA-256). This is review metadata only; it does not create an install action or bypass the existing Backend consent/installer boundary. Direct Upstream approval remains fail-closed while the existing installer accepts only its established signed-manifest contract.

Developer-reported local validation on source HEAD `a0e4c25a8aca10903887d8b813e62626049d8bd2`: `flutter test test/native_inference_service_test.dart` passed 121 tests. Targeted `flutter analyze` reported 85 info-level lint diagnostics and no warning/error diagnostics. No Dart formatting command was run, per developer direction. The complete Backend and root validation evidence is recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — ADR-123 Phase II Batch 3: engine-card Install workflow (FOCUSED LOCAL VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

Bundled inference engine cards are connected to the existing model-scoped compatibility → signed candidate review → one-time consent → durable install operation workflow. Install is enabled only for the exact mapped Runtime ID when the current model/host compatibility response reports both `installable=true` and `inference_adapter_available=true`. The selected model/source/revision/artifact/task context is retained, and review is restricted to that Runtime ID. Approval reuses the existing Backend trust/replay/candidate revalidation, downloader, installer and inactive Registry publication. Desktop polls/restores operation status, displays stage/package progress, supports cancellation and refreshes installed inventory after completion.

Developer-reported macOS focused validation: the two targeted Flutter test files passed **126 tests**; targeted Flutter analyze reported **No issues found**. The focused Backend consent API and install operation suites previously passed **33 tests**. This is source-level validation only. The 30-entry discovery catalog remains non-authoritative (`install_supported=false`); production release trust/replay inputs and signed artifacts are not provisioned, so production acquisition remains fail-closed. No Runtime installation, activation, health or model-backed inference is claimed.

---

## 2026-11-26 — Desktop Whisper acquisition source repair (SOURCE COMMITTED; REVALIDATION PENDING)

Developer-local testing on the pre-repair source checkout reported 127/127 focused Flutter tests passing, but `flutter analyze` exposed a malformed raw regular-expression literal and duplicate package-task method declarations in `native_inference_screen.dart`. The screen's syntax was repaired in source commit `e2162577033065eef5a5330d1821ad313f596dbe`. The one-file verified GGML chooser and dedicated Whisper task handoff are now represented once in the screen implementation. Do not treat the earlier passing tests as validation of this repair; formatting, focused tests, analyzer and `git diff --check` are pending rerun.

---

## 2026-11-26 — Whisper model acquisition from Hugging Face (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The model detail view recognizes the dedicated `whisper_cpp` package only for the exact official `ggerganov/whisper.cpp` repository when its pinned metadata declares `automatic_speech_recognition`. Root-level `ggml-*.bin` candidates are shown with their reviewed size and digest availability. The Download action opens an explicit artifact chooser; selecting a file submits exactly one artifact through the existing managed Hugging Face package task. After completion, Desktop refreshes the verified Managed Whisper ASR inventory.

Unverified files cannot be selected. Nested lookalike paths, arbitrary repositories and generic model packages do not gain Whisper identity. Existing source revision pinning, Hugging Face gated-access review, explicit consent, digest/size verification and managed storage remain authoritative. No new download client or storage path is introduced.

Local Dart formatting, focused Flutter tests and analyzer remain pending for this source update. See `docs/history/VALIDATION_LOG.md` for commands and status.

---


## 2026-11-26 — Restore managed Runtime candidate review entry point (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Reconnected the existing source-aware signed Runtime candidate review method to the Native Inference screen. When the selected model has an installable compatibility result, the screen now exposes an explicit review action; compatibility/review status and errors are rendered in the same panel, while the existing candidate identity details, Approve/Decline/Defer actions, installation operation tracking and separate activation step remain authoritative. No trust or install API was changed.

The same bounded cleanup removes an inert `_generating` flag from tuning-control guards (they now follow the actual `_loadingTuning` state), braces the credential refresh mounted guard, and uses interpolation for the local-folder inventory description. The previously reported three unused-code warnings and three info-level lints are addressed in source; developer-local formatting, Flutter tests and analyzer rerun are pending. This does not claim a clean analyzer result or operational Runtime installation.

Source commits: `954c962a6f9e595c7993887c1ada5603a326e9b6`, `6b3c69aed6596e9a18e60b22c30212311195199a`.

---

## 2026-11-26 — Managed whisper.cpp ASR screen workflow (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Native Inference screen now includes a dedicated Whisper speech-to-text panel. It refreshes the Backend's completed, digest-verified managed Whisper inventory; lets the user select an inventory model and a local WAV/MP3/FLAC/OGG file; enables transcription only when the exact active managed Runtime ID is `whisper.cpp`; and displays the returned transcript or a typed error. The screen delegates inventory and multipart upload to `NativeInferenceService` and the authenticated Backend ASR route.

This UI does not install or activate whisper.cpp and does not download models. Runtime installation/activation stays in the existing managed Runtime lifecycle. The later 2026-11-26 Whisper catalog acquisition handoff supersedes this earlier limitation: Desktop now offers explicit selection of one verified official GGML artifact and submits it through the existing managed package task. Local validation remains pending. Current declared execution target remains macOS 15+ arm64 CPU. Flutter formatting, focused widget tests, analyzer and real model-backed transcription smoke are pending developer-local validation.

---

## 2026-11-26 — Bundled inference engine catalog loading

The fixed 30-entry Runtime catalog is parsed and loaded by `RuntimeEngineCatalog`, separate from the presentation widget. `BundledInferenceEnginesSection` uses this loader by default and supports injecting a loader for deterministic tests. This preserves the app-owned JSON asset as the production source of truth and does not alter Registry matching, Install enablement, activation or managed inference lifecycle. Widget tests reuse the parsed asset loaded in suite setup; the service test directly validates the packaged asset.


## 2026-11-24 — T5 source-aware signed Candidate review (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The **Review candidates** action now sends the exact selected model source selector instead of falling back to the legacy managed-GGUF ID/task-only route:
- Hugging Face: exact source model ID, immutable revision and artifact ID; task is forwarded only when known.
- Local file: exact inventory source model ID; no revision or artifact ID is accepted by this selector.
- Ollama: source identity is preserved for the compatibility check, but daemon-owned model payloads remain outside managed UMRP installation and therefore return no installable candidate.

The Backend reuses the T3 compatibility endpoint internally, then intersects only candidates marked installable with registered inference-adapter support against current signed-catalog review records using exact runtime ID, version, target and candidate fingerprint. The response echoes the selected source identity. Desktop rejects a mismatched response and binds approval to the complete source selector so a stale review cannot be approved after the model source/revision/artifact/task changes. Backend also retains that selector in the one-use review session and repeats compatibility plus exact signed Manifest/candidate identity checks at Approve time.

Upstream Legacy and Extension discovery cards remain discovery-only. Extension review requires a publisher-signed descriptor envelope and an independently verified Manifest v2 candidate; the current connector does not provide descriptor signatures and the Release descriptor trust resource remains empty. No unsigned discovery result is promoted to installable.

The existing explicit Approve/Decline/Defer flow, one-time server review ID, fresh signed-manifest/replay/candidate revalidation, tracked install operation and inactive Registry publication are reused. Installation does not imply activation or readiness.

**Validation:** Backend `tests.test_runtime_consent_api` gained exact Hugging Face selector, non-installable-candidate rejection and source-drift regressions. Desktop Native Inference service tests gained exact selector forwarding, response-identity mismatch and invalid-selector regressions. Developer-local Ruff, unittest, compileall, Flutter test/analyzer and root `git diff --check` remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — T3 Compatibility-backed Runtime Recommendation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Discovery Runtime compatibility check now carries the selected Downloaded Model's canonical source kind, source model ID, revision and artifact ID. Backend resolves that exact identity against the unified inventory, inspects only server-owned managed artifact paths, and matches inspected requirements against measured host target and profiles from the current verified signed Runtime Manifest v2 catalog.

The UI displays four explicit outcomes: **Compatible**, **Incompatible**, **Unknown**, and **Requirements Incomplete**. A compatible profile remains distinct from adapter availability and installability. Ollama daemon-owned models are **Unknown** for UMRP managed-runtime recommendations; missing task or inspectable artifact returns **Requirements Incomplete**. No task or architecture is inferred. Candidate review and Install remain gated by an exact installable signed candidate; compatibility never implies Ready.

Backend and Desktop regression tests have been added. Developer-local Ruff, unittest, compileall, Dart formatting, Flutter tests/analyzer and diff-check are pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T2 Downloaded Models handoff validation PASS

Developer-local validation on `cb3f35e0384deabe881092f539fd168e27b3eb2d`: the four scoped Desktop files pass Dart formatting and clean dry-run; focused Native Inference service tests pass **109/109**; targeted analyzer reports **83 info-level lints, zero errors and zero warnings**. Backend focused validation passes 30/30 tests with Ruff and compileall clean. T2 is accepted for the source-aware handoff only; compatibility recommendation (T3), candidate trust, installation, activation, readiness and inference remain separate.

---

## 2026-11-24 — T2 Desktop analyzer follow-up (SOURCE FIXED; REVALIDATION PENDING)

The developer-reported 109/109 focused Native Inference service tests passed before the follow-up changes. Targeted analysis nevertheless found two screen-level errors:
- Runtime installation completion referenced `_searchController`, which belongs to the extracted `DiscoveryRuntimeSectionState` and is not available in `NativeInferenceScreenState`. The parent now refreshes discovery using an empty query.
- Runtime Extension ZIP selection used the removed `FilePicker.platform` API. It now uses the v12 `FilePicker.pickFile()` single-file API.

Source commits: `0acf2679c193b1bd8a99e1039bd39d928d4e16ee`, `e3705aaa15834a65bdcdf71e841da37b223d88d6`.

Re-run formatter, focused tests and targeted analyzer on the latest `main`. The prior 109 tests do not validate these fixes. Backend validation remains pending and T2 remains open.

---

## 2026-11-24 — T2 Desktop Native Inference service restoration (LOCAL VALIDATION PENDING)

The Desktop service was reconstructed from the last inspected healthy historical baseline, commit `67fd1792452106a8abf9e1ab9c0177cb677a24f3`. The malformed version contained a truncated Runtime Extension consent method and repeated method declarations. The repair reapplies the T2 source-aware Runtime Discovery request contract (source kind, optional revision/artifact/task) and validates the returned source identity. Runtime Extension consent client methods used by the existing screen are retained.

Two focused regressions were added for canonical task propagation and mismatched response source kind. The existing source-aware inventory, Ollama digest, Homebrew discovery and Extension consent tests remain in `desktop/test/native_inference_service_test.dart`.

Source commits: `d69438cb4a16edd9b8ab4dc14bc7f1254b008646` and `5fdea0e7dad1a533ea7358a4c9b7402126ca6eab`; formatting follow-up: `bce28a91013a25ef9735a73c720e33048abce0bd`.

Local Flutter test, analyzer, formatter and diff validation remain pending. T2 is not accepted until those checks pass.

---


## Runtime catalog presentation in Desktop

The Desktop Discovery Runtime search section has been removed. The fixed 30-entry official Runtime identity catalog is now displayed in Bundled inference engines and is independent of the selected model or an upstream search request.

Installed state is derived from exact managed Runtime Registry IDs. The only current card mapping is `llama.cpp-cli` to llama.cpp; no name-based or fuzzy matching is used. Not-installed cards show an Install button, disabled until the corresponding source-specific installer is connected to the existing consent, Installer, Registry and activation lifecycle. The existing llama.cpp direct-upstream action downloads an archive only and does not count as installation.

The Backend Runtime Discovery API and its source-aware model compatibility contracts remain available for internal/service workflows; removing the Desktop section does not promote discovery results to install candidates or change managed Runtime lifecycle authorization.

## 2026-11-24 — T2 Downloaded Models handoff (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Install engine action now carries the canonical source model ID, source kind, revision, artifact ID and task through the Desktop service request. Ollama inventory refresh is included in Downloaded Models initialization and manual refresh. The UI preserves the existing model-card ID separately for downstream compatibility/review state while Runtime Discovery uses the source identity from the T1 inventory contract.

No compatibility recommendation is inferred for Ollama or for incomplete model metadata. T3 remains responsible for connecting compatibility results to runtime recommendations. Local Flutter formatting, focused tests, targeted analyzer and Backend validation remain pending.

## 2026-11-23 — Runtime root bootstrap and validation fixture follow-up

Follow-up source commits:
- `99299ae91dfd64c7f6cacad6ed2398769038d696` — packaged Runtime bootstrap retains the independently configured managed Runtime root as fallback while preserving bundled-executable precedence; Runtime-root environment overrides now fail closed instead of silently ignoring UI configuration.
- `51c7f3b1f83a9f3e4d32d7648f9dbf31de68bb3d` — isolates storage API test configuration from the developer's real per-user storage settings and covers the Runtime-root environment override.

These are source/test changes only. Developer-local Backend and Desktop validation remain pending. Packaged macOS access to an external Runtime volume still requires a real sandbox acceptance check; no permission grant is inferred from path configuration.

## 2026-11-23 — Independent Model Storage and Runtime Storage (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Managed inference storage now has three distinct roots:
- **Application State Root** remains the trusted application-owned state location for replay checkpoints, consent decisions, registry metadata and transaction state.
- **Model Storage** is independently configurable from the Model Storage page.
- **Runtime Storage** is independently configurable from **System & Inference Engines** and is the local destination for downloaded/installed Runtime packages.

The existing `storage.json` configuration now supports optional `model_root` and `runtime_root` absolute paths. When either key is absent, the legacy default remains `app_state_root/models` or `app_state_root/runtimes`. Existing `app_state_root` configuration remains readable. Changing a storage location only updates configuration: it does not move, delete or migrate files. The installer and startup recovery continue to keep registry/replay state under Application State Root while accepting an independent Runtime root.

Runtime Storage resolution is shared by Debug and Release. The packaged macOS launcher no longer overrides the configured Runtime root with a fixed `app_state_root/runtimes` environment value.

**Validation pending:** run the focused Backend storage/API/installer suites and Desktop formatting, service tests and analyzer on the new HEAD. Verify a Runtime installed to a different volume in the actual macOS sandbox; path configuration alone is not evidence that macOS has granted access to an external volume. No local validation PASS is claimed.



Imported local packages and loose model folders are returned by the separate schema-v2 `/models/local-packages` inventory. Each entry carries an explicit discovery and inspection state; loose-folder traversal is bounded by depth, file count and aggregate size. Discovery remains read-only and does not register Providers or assert runtime readiness.


## 2026-11-23 — Generic model inventory and candidate-specific runtime states (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Downloaded Models now consumes the generic versioned `/models` inventory through `listManagedModelInventory` (legacy method names remain as compatibility aliases). Inventory records preserve format and explicit inspection/discovery outcomes. Safetensors header/config inspection is metadata-only; ONNX is visible but explicitly unsupported without a registered inspector. This does not grant inference readiness.

Discovery Runtime now renders all compatible signed-catalog candidates, including candidates that are not installable. The Install action is enabled only when that exact candidate is installable and a matching app-owned inference adapter is registered. Candidate cards show the precise installability reason when disabled. Installed and Active are derived from the activation controller's exact installed inventory/active identity; Ready remains separate.

The registered managed inference adapter remains only `llama.cpp-cli` for GGUF `text_generation`. No other engine has been added. See [the Batch 09–13 acceptance matrix](../roadmap/UMRMP_BATCH_09_13_ACCEPTANCE_MATRIX.md) for validation commands and current operational blockers.
## 2026-11-23 — Remove duplicate comma blocking Dart parsing (SOURCE FIX COMMITTED; REVALIDATION PENDING)

Developer-local validation on the preceding UI commit reported 107 focused Flutter tests passing, but Dart formatting and targeted analysis both failed to parse `desktop/lib/screens/native_inference_screen.dart` at line 2125 due to an accidental duplicate comma (`},,`).

Source correction:
- Commit `be510b3a081f400e93367c6a0ffd573a3a9660a7` removes the duplicate comma only. No runtime detection, model-card layout, navigation or lifecycle behavior is changed.

**Validation status:** the 107 passing tests are useful evidence for the test suite but do not override the parse failure, and do not establish validation of this correction. Re-run Dart format, focused Flutter tests and targeted Flutter analyze against this commit. The three analyzer infos previously reported are non-error lints; confirm the parse error is gone. UI visual approval and Batches 09–13 remain blocked pending revalidation and explicit visual review.
 
---

## 2026-11-23 — Place Downloaded Models runtime status beside task label (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Downloaded Models card now places its runtime indicator or **Install engine** action directly beside the task-specialty chip beneath the model name. The separate lower-card **Inference engine: ...** line and its bottom-row install action are removed. The task/runtime row uses a wrapping layout so narrow cards can move the action to a second line without horizontal overflow.

Runtime recognition is deliberately evidence-based:
- A managed runtime badge is shown only when the model declares a runtime ID that exactly matches an entry in the installed managed-runtime inventory; the badge includes the runtime icon and compact runtime name, with the exact ID/version available in its tooltip.
- Ollama-managed model entries retain their explicit Ollama badge.
- Models without a recognized installed runtime show **Install engine** in the header row and retain the model-specific handoff to System & Inference Engines.
- MLX image preparation and auxiliary projector behavior remain distinct; this UI change does not infer a runtime from a filename or claim model readiness.

Source commit: `2027e940674ce379138cb188696ee3a7c2236736`.

**Validation pending:** Dart formatting, focused Flutter tests, targeted analyzer and narrow-width visual inspection must be run locally against this commit. No local PASS is claimed. UI Preview approval and Batches 09–13 remain blocked until validation and explicit visual approval.
 
---

## 2026-11-23 — Remove direct Add to chat action from Downloaded Models (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer clarified the product's Provider lifecycle: downloaded local models are discovered through **Providers → Add local AI Providers**; the user explicitly adds one to **Active Providers** there; Active Providers are then surfaced in Chat's **Add Models** picker. Downloaded Models is not an alternate Provider-registration or direct-to-chat workflow.

Source change:
- Commit `eaf96c40e39f531d1b27a19f070c0be23564820f` removes the **Add to chat** action and its direct ProviderDefinitionService create/enable path from Downloaded Models cards, along with the now-unused per-card loading/added state.
- The card retains the model-scoped runtime handoff, with the button label changed from ambiguous **Install** to **Install engine**.
- Provider discovery, explicit admission/activation in Providers, and Chat's Add Models selection flow are not modified.

**Validation pending:** this source change has not yet been run through local Dart formatting, Flutter tests, analyzer or manual UI review. Verify Downloaded Models exposes only the appropriate runtime action (or the existing Ollama-managed status) and that the Providers → Add local AI Providers → Active Providers → Chat Add Models flow remains intact. UI Preview approval and Batches 09–13 remain blocked.
 
---

## 2026-11-23 — Compact Downloaded Models runtime action (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-reported UI layout failure: the Downloaded Models card action row overflowed horizontally (114 px, with additional 18 px cases) at a card content width of 227 px. The long **Install inference engine** outlined button was the primary width pressure.

Source fix:
- Commit `80865d900c37c45f05031b7e022becb80cd8fa62` changes the action to a compact `TextButton.icon` labeled **Install**, preserving its stable key and model-specific navigation callback.
- The trailing action area in the shared model-card compatibility row now uses a loose `Flexible`, allowing its internal `Wrap` to receive bounded width and wrap the Install / Add to chat actions instead of forcing horizontal overflow.
- No model handoff, runtime discovery, install consent or lifecycle behavior changed.

**Validation pending:** no local formatter, Flutter test, analyzer or manual UI verification is claimed for this commit. Re-run the focused Desktop checks and inspect Downloaded Models at narrow card widths; confirm there are no horizontal or vertical RenderFlex overflows. UI Preview approval and Batches 09–13 remain blocked.
 
---

## 2026-11-23 — Fix System & Inference Engines navigation reference (SOURCE FIX COMMITTED; REVALIDATION PENDING)

Developer-local validation on the preceding UI revision:
- `dart format --output=none --set-exit-if-changed`: clean after formatting the three changed Dart files (0 files changed on the dry run).
- Focused Flutter tests: **107 passed**.
- `flutter analyze`: **1 error, 1 warning, 12 info**. The error was an obsolete call to undefined `_runtimeManagementPage()`; the warning was the newly renamed `_systemAndInferenceEnginesPage` method being unused. The method declaration and navigation call were inconsistent.

Corrective source commit:
- `c1913cb3dd38579cd1b2fd6ede405a73a6a426a3` — update the navigation switch to call `_systemAndInferenceEnginesPage()`. This removes the undefined-method reference and makes the renamed page reachable from the existing navigation route.

**Validation status:** the 107 passing tests and clean formatter result apply to the pre-fix revision, not this corrective commit. The analyzer and focused tests must be rerun on the new HEAD. No local tests have been run by the assistant. UI approval and Batches 09–13 remain blocked pending clean revalidation and visual review.

---

## 2026-11-23 — Remove redundant Runtime model selector; use Downloaded Models handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The redundant **Select a model** card, downloaded-model dropdown and manually editable task field have been removed from **System & Inference Engines**. Model context now enters this page only through the model-specific **Install inference engine** action in **Downloaded Models**; that handoff preserves the model ID and trusted task metadata and immediately checks compatibility when the task is known. Discovery Runtime no longer offers a second model-selection workflow. If the page is opened without a model context, it shows a concise empty state and an **Open Downloaded Models** action. If task metadata is missing, discovery remains unavailable with an explicit reason; the UI does not ask the user to invent or manually type a task.

The page flow is now ordered: **Discovery Runtime → Review & approve installation** (only after exact candidates are returned) → installed-runtime activation/status and **Bundled Inference Engines**. Installation progress remains operation-backed. No Backend API, trust, consent, install, activation, rollback or inference semantics changed.

Source commits:
- `2898fe7d4862d981493f83692f6374d6d133f1c6` — remove model/task selector and retain Downloaded Models handoff.
- `89a512a4a11d07d79ddcb5bb63de9733961e1ceb` — add Discovery Runtime empty state and navigation action.
- `1cddfc8d6885eaad55ea2fab9f1227cd8e6ae755` — add empty-state widget regression.
- `2856118ffc6edf7d5d39ad90c6494161ec68549c` — preserve local-import handoff and automatically check compatibility when trusted task metadata exists.
- `4214b2313606ce32e197d580762ca8d525527739` — cover missing task metadata and keep compatibility discovery disabled without it.


Local-import handoff is also preserved: when exactly one imported model is identified, its model identity is carried into Discovery Runtime and compatibility is checked automatically only when the imported metadata contains a task.

**Validation:** no local Dart formatting, Flutter tests, analyzer or manual UI verification has been run for these commits. Previous local test results predate this revision and do not validate it. Developer-local validation and visual review are pending; Batches 09–13 remain blocked pending explicit UI approval.

---

## 2026-11-23 — Simplify System & Inference Engines installation flow (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The System & Inference Engines page now has one primary installation path: **Discovery Runtime**. The model selector/task field is context for that section, not a second Runtime Management workflow. The duplicate compatibility/review controls were removed from the model-selection card. The candidate **Install** action in Discovery Runtime is the sole entry point to exact signed-candidate review; the resulting approval UI is labeled **Review & approve installation** and appears only after candidates are returned. Installed-runtime activation/rollback and bundled-engine inventory remain lifecycle/status areas, not alternative installation entry points. The misleading **External Runtime Review & Consent** heading and its duplicate Review candidates button were removed. No Backend API, trust, consent, install, activation or inference behavior was changed.

Source commits: `dbccccdee78e9a353982dc0ee9d0b5d1bfca84ca`, `24a0912372dcb12bc6b9efd833c117753ca310e9`, `7362e28295d16369f70681cd8ec1492476c82ae4`.

**Validation pending:** the prior developer-reported 105 focused tests passed before these UI edits and do not validate this revision. Run Dart format check, focused Discovery Runtime/native inference tests, targeted analyzer and manually verify the single installation path. Do not approve the UI or begin Batches 09–13 until review is complete.

---

## 2026-11-23 — Separate Hardware & Model Tuning from System & Inference Engines (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Local AI Setup now exposes two distinct destinations for these concerns:

- **Hardware & Model Tuning** contains device specifications (OS, architecture, processor, accelerator, memory and available storage) and the existing persisted tuning controls (hardware target, GPU offload layers, CPU budget, context size and response profile). It does not contain Runtime candidate, installation, activation or Bundled Inference Engine management.
- **System & Inference Engines** contains Runtime status, the Bundled Inference Engines section, managed Runtime/model compatibility, trusted candidate review and consent, installation progress, activation and rollback. Hardware specification and tuning controls are not rendered on this page.
- **Model Storage**, **Discovery Models** and **Downloaded Models** remain independent destinations. Model import/download handoffs that require Runtime selection open System & Inference Engines directly; the standalone Runtime Management navigation destination has been removed because its workflow is now part of System & Inference Engines.

The change is limited to Desktop navigation and composition; it does not change Backend APIs, Runtime trust policy, installation semantics or inference adapters.

Source commits: `47faa5ada8d4383982164ed95622c0df8a0f1aa9`, `c393636f3890034a531e3e4cebb7d992730f2188`.

**Validation pending:** from `desktop/`, run:

```bash
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart
flutter test test/native_inference_tuning_settings_test.dart test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart
```

Then manually verify both navigation destinations, hardware-only contents, Runtime-only contents, Bundled Inference Engines visibility, and Download/Import handoffs. No PASS is claimed until the developer reports these results. UMRMP operational acceptance remains separate.

---

## 2026-11-20 — Typed MLX-Gen Image Generation Providers (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Providers exposes a dedicated **Add Image Generation Provider** action for exact downloaded MLX image artifacts with pinned 40-character revisions.
- The action probes/activates the exact `mlxgen_mlx` runtime and stores the model/runtime fingerprints through the dedicated Image Generation Provider API. Newly added records remain disabled until a successful local generation verifies the exact capability.
- Image Generation Providers appear in Active Providers with dedicated Enable/Disable/Remove actions. They never use the generic HTTP/Ollama adapter.
- Remove deletes only Provider metadata; it does not remove the downloaded model. Chat model-chip removal changes only the conversation's Image Generation assignment.
- Chat Add Model shows Provider state and capability evidence in the independent Image Generation specialty. Text and Vision assignments remain independent.
- Local Flutter formatting, focused Widget tests and analyzer validation remain pending. Real Apple Silicon MLX-Gen activation/generation/editing and asset lifecycle remain separate acceptance gates.

## 2026-11-19 — Discover manually copied model folders (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Downloaded Models now refreshes and displays direct child directories found under the configured managed `models/` root, including folders copied there manually. The inventory reports folder name, regular-file count and aggregate size; scans are capped at 20,000 files and do not follow symlinks.
- These entries are labeled **Folder detected · runtime not verified**. Discovery does not import, hash, move, modify, activate or enable generation for the folder. Completed Hugging Face packages and the reserved `local-packages/` directory are excluded from loose-folder discovery.
- A refresh control was added beside **Load model from this computer**. Folders outside the configured managed model root are not discovered.
- Backend/API, Desktop and regression source commits: `11ffc6ee21d20eb1158695a4271aeeec20334b4d`, `76a5a8f239347f5a20ad4d641106a7f6e09b490e`, `f99fc8406e37608080001906e9387dfe45f9a9b7`, `cd8969bb7e3e1c269a6da0ee1506bb75ea9d376b`, `1802b6bd9f950056154885eff90cf99e12ac4ca5`, `1992138d45f76047ac79373f18ae71a001f392bc`, `572f9d7ac1ece9526f652d734d65757eae782fbb`. Local validation remains pending.

---

## 2026-11-19 — Expand local ZIP preflight diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced quiet `unzip -tqq` with diagnostic `unzip -t` for generated model packages. On failure, the UI now includes captured stdout and stderr (bounded to the final 4,000 characters), the exit code and archive byte size.
- This is diagnostic instrumentation only; it does not bypass integrity validation or upload a failed archive. A real FLUX folder import remains pending.
- Source commit: `00eb51aa9d0bbe704fa06e21d277a601469ddc03`. Local formatter, analyzer, focused tests and macOS import validation are pending.

---

## 2026-11-19 — ZIP preflight focused validation

- Developer-local `flutter test test/native_inference_service_test.dart test/macos_permission_manifest_test.dart`: **78 tests passed**.
- Developer-local `flutter analyze lib/screens/native_inference_screen.dart`: 0 errors, 0 warnings and 2 informational lints.
- Real external-volume FLUX folder import remains pending; the focused test result is not an end-to-end import PASS.

---

## 2026-11-19 — Validate generated ZIP before local model upload (LOCAL VALIDATION PENDING)

- After `ditto` creates the temporary package, Desktop runs `/usr/bin/unzip -tqq` before opening the Backend upload stream. Invalid local archives are rejected before the potentially large upload, with the unzip exit code and stderr included in the UI error.
- This is an integrity preflight, not runtime compatibility validation. It reads the generated archive before Backend reads and extracts it; source files are not modified.
- Local Flutter validation and a real external-volume FLUX folder import remain pending.

---

## 2026-11-19 — Scoped macOS access for local model import (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Before creating the temporary ZIP under the configured managed model root, Desktop asks the native macOS host to present an `NSOpenPanel` for that exact folder. The user must select the configured root; cancellation or a different folder aborts the import.
- The native host starts a security-scoped resource access only after selection, and checks the selected folder while that scope is active. Flutter holds the returned in-memory token across temporary archive creation, `ditto` packaging, Backend upload and temporary-directory cleanup, then releases it in `finally`. Outstanding scopes are also released when the app terminates.
- App Sandbox remains enabled. Debug already has `com.apple.security.files.user-selected.read-write`; Release now declares the same entitlement. No Full Disk Access or permanent bookmark is requested.
- The original model source and existing managed model files are not moved, overwritten or deleted by this permission flow. Native UI behavior and external-volume import still require developer-local macOS verification.

## 2026-11-19 — Generic local model import validation update

- Desktop picker API correction is committed as `4f15ee09f7737eee9eec3550e88341654a0b9afa`.
- Developer-reported focused service tests: **72 passed**. Scoped analyzer: **0 errors, 0 warnings, 29 info-level lints**.
- Formatter dry-run reports three targeted Dart files as needing formatting; this is not a formatter PASS.
- Manual macOS UI verification of file and folder selection, import completion, source preservation and Downloaded Models inventory remains pending. Do not treat generic imported packages as runtime-ready.
## 2026-11-19 — Move local model import to Downloaded Models (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Moved **Load model from this computer** out of **Model Storage** and into **Downloaded Models**. Model Storage continues to configure the model root and create the managed storage directories.
- The action offers file or folder selection. Desktop rejects symlinks and special filesystem entries, packages the selected source using macOS `ditto`, writes the temporary archive under the managed model volume to avoid consuming the internal system disk, and streams the archive to Backend.
- Downloaded Models lists the imported package as **Imported · runtime not verified**. A package is not automatically added as a Chat Provider or selected for image generation. Nested GGUF files can enter the Chat inventory only after Backend GGUF metadata inspection.
- The source file/folder is never moved or deleted. Temporary archive data is removed after the request completes or fails.
- Backend importer, API, inventory, Flutter service and screen changes are committed on `main`; local Python/Flutter validation and macOS visual QA remain pending. No PASS is claimed.

---
## 2026-11-18 — Provider sidebar validation failure and follow-up

- First developer-reported local run on sidebar revision `72ea61451` exposed Flutter ink-splash assertions for candidate ListTiles: their colored card `DecoratedBox` was between the nearest Material and the ListTile.
- The specialty-label test finder also matched both the sidebar navigation label and the active results-pane heading. The test now scopes each label lookup to the sidebar key.
- Candidate rows now own a transparent clipped `Material` surface, preserving the card decoration while allowing ListTile ink effects to render.
- Follow-up commits: production Material fix `0ba48d633a41e10ec0790dce5006a3746b56865c`; Widget finder correction `959d6373ee88a81d05ed20947e7743da678ab038`.
- The first run's scoped analyzer also reported two curly-brace infos and one unnecessary-underscore info. The Chat sidebar callback was simplified in `2519e7c9d4977ea5ba9133d05e8cee7c1582ad51`; the two Provider-panel infos remain unverified pending a fresh analyzer run.
- Focused post-fix Flutter tests, formatter/analyzer rerun and macOS visual QA are pending. No PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Handle lazy specialty-list rows in Provider Widget test

- Developer-reported rerun on `d903b3d68` failed at the Dolphin3 Text-row assertion. The model row was below the visible viewport in a `ListView`; Flutter lazily builds off-screen children, so an immediate `findsOneWidget` was not a valid existence check. This is distinct from the prior inactive-`TabBarView` assertion issue.
- Updated the test to assert the initially visible Qwen Text row, scroll the Text specialty's own `Scrollable` until the Dolphin3 row is built, and then assert it. The Vision selection now also scrolls the Vision specialty's own list rather than the first arbitrary `Scrollable` in the dialog. Production code is unchanged.
- Test commit: `de1f5efa40dab29bc30e1d7cc316a917cf3473f5`. Local focused test, formatter and analyzer are pending.

## 2026-11-18 — Finalize active-tab assertion placement

- Follow-up review caught that the first automated edit had removed the newly inserted Text assertions instead of the stale post-switch copy. The test was corrected again and the current source now visibly places both Text candidate assertions before the Vision-tab tap; only Vision assertions remain after the switch.
- Latest test commit: `fb92614cf10ab8d33cd81bd1acb111eb25e9c3ad`. Test-only; production code is unchanged. Local test, formatter and analyzer remain pending.

## 2026-11-18 — Move Text assertions before specialty-tab switch

- Corrected the Provider picker Widget regression: Text candidate rows are asserted while the Text `TabBarView` page is active; after switching, only Vision-page assertions are performed. The previous edit had updated the explanatory comment but accidentally left the Text assertions after the switch.
- This is a test-only correction. Provider production code is unchanged. Local rerun, formatter and analyzer are pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Specialty Widget assertions follow active TabBarView page

- The Provider specialty Widget test now checks Text candidate rows while the Text tab is active, then checks Vision candidate rows after switching to Vision. Inactive `TabBarView` pages are not expected to keep their children mounted in the widget tree.
- Test-only correction; production specialty grouping and Provider behavior are unchanged. Local rerun, formatter and analyzer remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Specialty TabBar Widget-test visibility follow-up

- The specialty TabBar is horizontally scrollable. A Widget test previously found the Vision tab by text while it was still off-screen, then tapped its off-screen center; the modal barrier received the pointer and the Vision page assertion failed.
- The test now scrolls the Vision tab into the visible viewport before tapping. This is a test synchronization/visibility correction only; production specialty navigation and Provider grouping behavior are unchanged.
- Local revalidation of `provider_panel_dynamic_test.dart`, formatting and analyzer remains pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider definition service syntax correction

## 2026-11-18 — ProviderDefinitionService duplicate-tail correction

- Follow-up macOS test output showed that the earlier cleanup removed only a short duplicate fragment; a second copy of ProviderDefinitionService methods still followed the class terminator. The full orphaned tail is now removed. The canonical methods remain defined once inside the class; no Provider API or projector policy change is intended.
- Fix commit: b8cdb70d6d0aff9ba754c7cd6fd398adff8e17d3. Re-run the focused Provider service and Provider panel tests plus formatter/analyzer locally before treating this correction as validated.


- Removed an orphaned duplicate code fragment left after the service class terminator in `ProviderDefinitionService`. The fragment caused the Dart parser to reject the file and generated cascading errors in otherwise valid static service methods.
- The valid family-matching implementation remains inside the class. The correction does not change projector matching policy or Provider API behavior.
- Fix commit: `3bab4e5a565e298fbb9bc571907eb93a935816b9`. Focused local Flutter tests, formatter and analyzer revalidation are pending.

## 2026-11-18 — Enforce GGUF model-family matching for mmproj pairing

- Package membership and package_model_ids are necessary inventory context, not proof that every GGUF in the package belongs to one model family.
- Add Local AI Providers now additionally compares the main GGUF filename family key with the projector filename family key before advertising Vision capability or allowing the sidecar to be selected. Adjacent-file fallback applies the same check.
- A Dolphin3 main model therefore cannot inherit a Qwen3.8 projector merely because both artifacts are in one package directory. Ambiguous or unidentifiable family names fail closed; no cross-family sidecar is attached.
- Added a Widget regression with Dolphin3 and Qwen3.8 main models in the same package association and asserts only the Qwen model receives the Vision choice. Local Flutter tests/formatter/analyzer remain pending; no PASS is claimed.

## 2026-11-18 — Capability-grouped Add Local AI Providers picker

- Settings → Providers → Add Local AI Providers now uses the same canonical `ChatModelSpecialty` taxonomy and specialty labels/icons as Chat's `+ Add Model` picker. It includes model search and keeps specialty sections visible when no local model currently advertises that capability.
- Ollama candidates are grouped under Text & conversation. A downloaded GGUF with an associated compatible `mmproj` appears as one model-family Provider candidate under both Text & conversation and Image understanding; the projector is shown as supporting metadata and is not a standalone selectable Provider row.
- When a main GGUF has multiple associated projectors, the user selects the exact sidecar from that model-family row. The Provider still stores the main path in `configuration.model_path` and the selected sidecar in `configuration.mmproj_path`.
- Manual GGUF file selection remains available. This is a Provider-picker presentation change; inference routing, Provider contracts and runtime verification are unchanged.
- Focused Flutter tests, formatter/analyzer and macOS visual QA must be run locally; no validation PASS is claimed for this source batch.

The Add Local AI Providers dialog now states this boundary beside the projector list: projector pairing is local to its compatible GGUF main model and does not link the Chat Text and Image-understanding assignments. A focused Widget regression covers the explanation.

## 2026-11-18 — Clarify Provider role versus projector pairing

Settings → Providers uses a Vision projector only as a sidecar paired with its compatible main GGUF model. This pairing does not constrain the separate Chat `text` and `vision` role assignments: those roles may select different Providers and different model families. The Chat model picker surfaces this distinction explicitly. The projector must remain compatible with the Vision Provider's own main model; it is never paired with the Text Provider merely because both roles are used in one conversation.

## 2026-11-17 — Downloaded GGUF packages display their mmproj artifacts

- The managed inventory now returns verified auxiliary projector artifacts separately from runnable GGUF models. Downloaded Models renders each projector as its own clearly labelled **Vision projector** card and identifies the text-generation model(s) in the same completed package.
- Projector cards are informational only: they cannot be added to Chat or treated as standalone models. The existing main-model Provider registration and Vision sidecar validation remain unchanged.
- Every regular `.gguf` file whose filename identifies an `mmproj`/projector is discovered recursively anywhere under the managed model directory, including loose root files and incomplete/unmanifested package folders. Projector discovery does not depend on a package manifest or its recorded size. Symlinks and paths resolving outside the managed root remain excluded. Completed package manifests are used only to attach known parent-model associations.
- Projectors remain non-runnable artifacts, but the Add Local AI Providers dialog also lists every discovered Vision projector in the same scrollable list as Ollama and main GGUF choices. A projector is selectable when its package is associated with one or more runnable main GGUFs; multiple main candidates trigger an explicit compatible-model chooser. Multiple projectors in that package are independently selectable and produce distinct Provider configurations. The selected path is stored separately as `configuration.mmproj_path` and validated against the main model package. If a projector is loose/unassociated, its row stays visible but disabled. No projector is registered as a standalone Provider. A single scroll surface keeps every choice reachable without nested, independently constrained lists.
- Backend/Flutter regression source is committed; local tests, analyzer, formatter and visual QA are pending. No validation PASS is claimed.

## 2026-11-17 — GGUF vision projector displayed as a separate Provider artifact

- Main model weights remain the standalone Provider model. The exact selected regular `mmproj` file anywhere inside its package directory (including nested subdirectories) is stored separately in `configuration.mmproj_path`; it is never combined with the main model path or offered as a second runnable model. Multiple projector choices may exist for one package.
- Provider management shows the main GGUF and the separate projector in distinct rows. The Add Model picker shows the associated projector filename under the main model in its Text/Vision specialty rows.
- A main GGUF Provider gains `vision` and `image-input` capability metadata when it has an explicitly selected valid projector, even if other projector artifacts are present in the package. Ordinary Chat independently routes image attachments to the Provider assigned to the `vision` role, while text continues to the `text` role. Backend validates the exact projector and packaged vision runtime for each image request; no Local Image Mode toggle is shown in the Composer.
- Local Flutter formatting, focused tests/analyzer, macOS visual QA and a real Gemma vision smoke test remain pending; no PASS is claimed.

## 2026-11-17 — Downloaded GGUF models can be added to Chat directly

- Replaced the no-op **Select** action in the Downloaded Models cards with **Add to chat**. The action creates an enabled local GGUF Provider definition from the exact managed model path and reports progress/success/failure in the UI; it does not load or execute the model.
- Centralized the local GGUF Provider payload in `ProviderDefinitionService.createLocalGguf`; both Native Inference and Settings → Providers use the same endpoint, configuration, stable ID and chat/text-generation capabilities.
- Existing Provider IDs are detected before registration and shown as already added. The shared helper rejects relative paths and auxiliary projector sidecars.
- Registration does not imply runtime verification or model execution. The existing bundled llama.cpp runtime verification and hardware/resource gates remain authoritative.
- Local Flutter formatter, focused tests and analyzer are pending developer execution; no PASS is claimed.

## 2026-11-16 — Local GGUF image attachment flow (SOURCE COMMITTED; VALIDATION PENDING)

The ordinary local GGUF chat composer can attach one supported image (JPEG, PNG or WebP) to the prompt. Desktop sends the image bytes transiently to the local Backend vision endpoint; it does not persist the image in chat history. Backend uses the separately verified bundled `llama-server` with the selected main GGUF and its unique package-scoped mmproj sidecar. The existing text-only GGUF request remains on `llama-cli`. If the optional vision executable is missing or fails bundle verification, text chat remains available and image analysis fails closed with a typed error. This does not grant image access to Computer Use or other Providers.

The source and Desktop/Backend regressions are committed, but local Backend revalidation, Flutter tests/analyzer, app rebuild/signing and a real-image Gemma smoke test remain pending. Do not represent the UI attachment control as proof that the installed app can yet analyze images.


## 2026-11-16 — Hide GGUF projector sidecars from Local Provider selection

Downloaded packages may include an auxiliary multimodal projector such as `mmproj-model-f16-4B.gguf`. Desktop now presents only standalone model weights in the downloaded-GGUF Provider picker, rejects projector sidecars in the manual file picker, and filters any previously configured projector Provider out of the main chat model selector. Existing Provider configuration and downloaded files are not deleted. Provider management identifies an existing projector entry as an auxiliary file rather than a chat model. Backend inventory and generation validation enforce the same boundary.

Local Dart formatting, focused Flutter tests/analyzer, Backend unit tests and a real Gemma generation check remain pending; no PASS is claimed.

## 2026-11-16 — Gated Hugging Face access uses the system browser

For explicitly gated Hugging Face repositories, Desktop opens the exact model page in the operating system's external browser. The embedded WebView is not used for licence review, avoiding its platform-view scrolling/input issues and allowing the page to use the browser profile from the OAuth connection flow. The user completes sign-in and the repository's licence/access action in the same browser profile/account used to connect MYAGENT, then returns and selects **Check access & continue**.

The OAuth access token is not passed to the browser or injected into page state. Backend retains it in the OS-native SecretStore and uses it for the authoritative package access check. If the system browser is using another profile/account, the user must switch to the connected account or reconnect MYAGENT with the intended account. Manual approval may remain pending. Public model downloads are unchanged.

Source commit: `267ef3c156bd8b5dae21ef6115b381eab493625f`. Local Dart formatting, Flutter focused tests/analyzer, and live browser/gated-access verification remain pending.

## 2026-11-16 — Gated Hugging Face WebView scrolling and access retry

- The gated review WebView now explicitly participates in the Flutter gesture arena through an eager pointer recognizer so vertical and horizontal page gestures reach the embedded browser instead of being lost to the surrounding dialog.
- The review dialog sizes its embedded browser against the available desktop viewport and shows page-load progress.
- Renamed the action to `Check access & continue`: it retries the exact pinned package, allowing the Backend/Hugging Face response to remain the authority. It does not accept a licence or grant access. The explanatory copy now requires the same Hugging Face account connected in MYAGENT and explains that manual requests may remain pending until owner approval.
- Access-denied feedback now distinguishes a failed permission check from the user's local acknowledgement and preserves the existing safe partial-download recovery behavior.
- Local Dart formatting, focused Flutter tests/analyzer and live gated WebView scroll/sign-in/acceptance/retry checks remain pending; no PASS is claimed.

## 2026-11-16 — Compact Hugging Face connection control

- Moved the Hugging Face credential action into the Discovery page header beside the model-library selector. It appears only when Hugging Face is the selected library.
- The single button reads `Connect` when no credential is configured and `Disconnect` when connected; while an operation is running it is disabled and shows a progress indicator.
- Removed the explanatory Hugging Face access/token text and the duplicate connect/disconnect controls from the catalog body. OAuth and secure credential storage behavior are unchanged.

## 2026-11-16 — Gated Hugging Face licence WebView

- Only a model whose Hugging Face catalog metadata is `gated: true` opens the in-app model-page WebView during the gated-access confirmation step.
- Public/non-gated models continue directly through the existing download flow without a WebView.
- The embedded page is restricted to HTTPS Hugging Face domains; an external-browser fallback remains available for identity-provider/sign-in flows that do not work in an embedded browser.
- OAuth PKCE sign-in and its loopback token callback are unchanged and remain outside this WebView. MYAGENT never reads or handles Hugging Face page passwords, session cookies, or OAuth tokens.
- The user must complete the terms/access request on Hugging Face. MYAGENT then relies on the existing Hub authorization result before a download can succeed; manual approval may still be pending.

## 2026-10-30 — Ignore malformed legacy download journals during recovery

- Package-task recovery now treats an invalid persisted task journal as an isolated stale record: `ModelPackageDownloadError` raised while validating its manifest is caught for that journal, and scanning continues for other valid tasks.
- Invalid journal files are retained unchanged for diagnosis; their file-size/hash validation rules are not relaxed, and they are not restored into task history.
- Added regression coverage for a zero-byte `size_bytes` value in one journal while confirming a separate valid journal is still recovered.
- Backend source commit: `6ca94ae2f9b7a7d3824c5cd6e2e94ffd2702f531`; regression test commit: `f10feb047282779c8e57fe8c8013493bd476d7ac`.
- Local backend tests and live model-download verification remain pending.
---

## 2026-10-30 — Unified Discovery model filters (SOURCE UPDATED; VALIDATION PENDING)

- Removed the standalone Recommend for this device toolbar button and replaced it with one filter menu beside Search.
- The menu provides All models, Device match, Popular (descending Likes), Most downloaded (descending Downloads), and model-specialty filters for the supported task labels.
- Device match continues to use the existing device-aware recommendation endpoint. Popularity/download sorting and specialty filtering operate on the currently loaded catalog page or recommendation set; missing counters sort as zero and are never fabricated in the cards.
- Added deterministic, non-mutating filter/sort helpers and regression tests for specialty filtering, Likes sorting, and Downloads sorting.
- Source commits: presentation helper `ab17380772d1f10b8c6f581eb9144edb2ff40d7c`; screen UI `8537b0785c06debc3b604bc6d0c12e6a617d6982`; tests `22c6b1d58383946976bd6aab3a207dfaf75d3064`.
- Dart formatting, focused Flutter tests, analyzer, full Flutter tests, and macOS visual verification remain pending.
---

## 2026-10-30 — Bright compact Discovery task chips (SOURCE UPDATED; VALIDATION PENDING)

- Discovery model task chips now use a vivid two-stop gradient made only from each semantic accent and white; no darkened gradient stop is used. Label text stays saturated and hue-matched rather than being washed toward white.
- Internal chip padding is reduced from 9×5 to 4×2 logical pixels. The chip remains content-width, rounded, borderless, and softly shadowed.
- Unknown task labels use a lighter neutral accent. Task classification and provider metadata are unchanged.
- Source commits: presentation model `d860ffd19f88aa0d6a175a92dd1cdd27908ff7c9`; card UI `c94fbebafcd88a26e64ed0c860ef37a0a925204f`; regression tests `15845fa2b51d9ab57027cc411bbd68011ad61fea`.
- Local Dart formatting, focused Flutter tests, analyzer, and visual verification remain pending.
---

## 2026-10-30 — Discovery card purpose, popularity and publisher trust (SOURCE UPDATED; VALIDATION PENDING)

- Discovery cards now replace the provider/library caption above the description with a model-purpose label (for example Text generation, Code generation, Image generation, Vision & text, or Embeddings). The label comes from provider task metadata first; insufficient metadata is shown as Task unspecified rather than guessed.
- Download and Like counts are displayed inside the same card. Hugging Face uses API counters; Ollama uses counters extracted from its public model page. Missing values remain unavailable (—), never fabricated as zero.
- A gold verified icon is shown only for publishers/model families in the explicit project allowlists. Its tooltip names the publisher/family; this is a curated project trust classification, not cryptographic verification by the provider.
- Local Dart formatting, Flutter analyzer/tests, Python tests, and live UI/provider checks have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.

---

## 2026-10-30 — Correct Discovery provider metadata extraction (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face search explicitly requests the revision and card metadata fields used by Discovery. If the search response omits a revision, Backend resolves it from the model detail endpoint before reading the README and GGUF file metadata.
- Hugging Face card size now means the smallest available GGUF artifact in that repository/revision (not the sum of alternative quantizations). If the detail response has no sizes, the pinned model tree API is used as a fallback.
- Ollama Discovery now uses the public `https://ollama.com/search` page rather than the registry host. Its model-page parser reads the prose under the `Readme` heading and collects rendered page text before parsing the default-tag size, including size strings split across HTML elements.
- Flutter cards display the provider-supplied size label and fall back to the recommendation's selected artifact size when available.
- **Runtime application note:** Debug builds use a separately launched source-checkout backend; restart that backend after source changes. Release builds use `Contents/Resources/backend/myagent-backend`; rebuild and reinstall the app to include source changes. Restarting Flutter alone does not update an already-running external backend.
- Regression tests were added/updated for both provider paths. Python tests, Flutter format/analyzer/tests, macOS build, and live UI verification have not been run. Status: SOURCE UPDATED; VALIDATION PENDING.

---

## 2026-10-30 — Expand Discovery model imagery and cyberpunk fallback (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face Discovery now checks the publisher's `cardData.thumbnail` first, then reads the public model README and extracts the first declared HTML image, Open Graph image, or Markdown image (including relative paths).
- Ollama model pages now support model-scoped `img`, `og:image`, and `twitter:image` declarations, while preserving the exact model asset-path restriction.
- Discovery cards without a working upstream image now render a custom neural-core/circuit cyberpunk illustration with deterministic per-model accent variation instead of a large initial. This artwork is a fallback, not represented as publisher artwork.
- Regression coverage added for model-card HTML metadata and relative image paths; thumbnail-search tests isolate the README enrichment request.
- Local Python tests, Dart formatting, Flutter analyzer/tests, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.
- Source commits on `main`: backend extraction `76608f821f5408a965e5beee5035b9e4905d93f8`, parser hardening `9f82baeaab03a8bb3741495a4ffb23860938f863`, tests `08e9aa3f94fac30c6f44ab829b411f87d8d79c9d`, Discovery artwork `84fba1188ced8a8ea5dae917f2a5da2acf3918c4`.

---

## 2026-10-30 — Display real model catalog thumbnails (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face Discovery now passes through a model card's documented `thumbnail` metadata as `thumbnail_url`, accepting HTTPS URLs only.
- Ollama Discovery now reads each result's public model page with bounded concurrency and extracts only images hosted under that model's own `/assets/library/{model}/` path. Missing or unavailable upstream images are omitted; they are not replaced with a shared fake model image.
- Desktop cards render upstream thumbnails when available. The no-image/error fallback is now a model-specific monogram instead of the same cyberpunk illustration for every card.
- Added regression tests for valid/invalid Hugging Face thumbnail URLs, model-scoped Ollama image extraction, and image enrichment.
- Local Python tests/compileall, Dart formatting, Flutter analyzer/tests, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.
- Implementation commits on `main`: backend `b9e82c1c38d64a375155297a12350133c48dd426`, desktop `851113499881f53c20890ad55c59f291814ad349`, regression tests `c179f617be9aeb18698286bab5b9ebfaa2dff29d`.

---

## 2026-10-30 — Keep Discovery pagination controls fixed and icon-only (SOURCE UPDATED; VALIDATION PENDING)

- Reserved a stable results viewport sized for the eight-card page at the active responsive column count. The centered page-navigation loader occupies that viewport, keeping the pagination controls at the same vertical position rather than moving directly below the loader.
- Previous/Next controls are always rendered in Discovery mode, including when there are no results, and use chevron icons only. Their enabled state follows the current page and next-page availability; the page number remains visible.
- Source code commit on `main`: `6d59b83289e02efeefc12ba5a272ad3e5c6edd0b`.
- Local Dart formatting, Flutter tests/analyzer, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.

---

## 2026-10-30 — Discovery pagination and loading feedback (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face Discovery follows the Hub's Link: rel="next" cursor, and Ollama Discovery requests upstream search pages across the 20-result boundary when filling an 8-card UI page.
- While moving between catalog pages, the results area shows a centered progress indicator; the Search button always retains its search icon and never displays a loading spinner. Model-detail and download progress indicators remain independent.
- Source commit: `28e5e6ac109c3f5304cffc75adc19b77b525ad0a`. Local Dart formatting, Flutter tests/analyzer, backend tests, live upstream pagination checks, and desktop visual verification remain pending.

---

## 2026-10-30 — Make device recommendations a Discovery filter

- Removed the separate Device-aware recommendations card list from Discovery Models. Recommendations now appear in the same model grid as catalog results.
- The Recommend for this device icon toggles a recommendation-only filter; activating it fetches device-aware results, and pressing it again returns to the normal catalog results. Search submission and the Search catalog button refresh whichever mode is active. Recommendations are fetched on demand rather than loaded automatically on screen refresh.
- Source commit: `a8d58074ae1abef519099a3cc2e10804c342bd96`. Local Flutter formatting, analyzer, tests, and visual verification remain pending.

---



## 2026-10-30 — Discovery toolbar button sizing correction

- Reduced the Search catalog and Recommend for this device icon buttons from 52×52 to 44×44 so they no longer dominate the adjacent search field. The search field remains 52 px high and 25% of the available row width; button actions and tooltips are unchanged.
- Source commit: `f1f6c0dc5438f66ccec4cab429369ac04b259e21`. Local Flutter formatting, analyzer, tests, and visual verification remain pending.
## 2026-10-30 — Discovery library filter control

- Discovery source selection is presented as the active library name beside a compact filter icon. Activating the icon opens a narrow, vertically stacked two-option popup card for Hugging Face and Ollama Library; the active source is marked with a selected radio indicator.
- Selecting a different source clears stale discovery details/results, resets pagination, and runs a fresh search when the current query is long enough. This is a UI presentation change; provider-specific catalog behavior remains governed by the model lifecycle protocol.

---

## 2026-10-23 — Current integration status correction

The macOS process launch/root handoff exists in source: `BackendSupervisor` starts the packaged backend and AppDelegate passes the app-state root, managed runtime root, signed-bundle app version and only a validated bundled acquisition config. The checked-in config remains `{}`. The screen now includes UMRMP v2 candidate review and candidate-bound Approve/Decline/Defer controls; approval is consent-only and does not download, install, activate or roll back a runtime. Review remains unavailable until release trust configuration and the already-provisioned replay checkpoint exist. Local Flutter/Xcode tests and packaged-app behavior have not yet been validated. Startup still does not provision replay state. Windows support, production trust configuration, v2 installer lifecycle, model lifecycle and real inference remain open. Do not enable automatic acquisition.

---

# Local AI setup screen contract

**Status:** UI source implemented; local Flutter validation pending. Runtime acquisition and inference remain disabled.

## Purpose

The Settings route exposes the native-inference status contract so developers can see runtime resolution and host system profile without inspecting terminal output. It does not add a second runtime lifecycle or bypass the backend trust boundary.

## Behavior

- Fetches status only on screen entry or explicit refresh.
- Displays OS, architecture, RAM, accelerator facts where the backend can report them, runtime resolution reason, and generation/acquisition flags.
- Fails visibly and offers retry if the backend is unavailable or returns an invalid response.
- Does not scan arbitrary directories, download files, install executables, accept untrusted manifests, or infer that a GGUF is runnable merely from its filename.
- Includes a stable Settings action (`native-inference-setup-button`) and focused service tests.
- Provides an explicit `Check runtime catalog` action. It posts to `/api/v1/native-inference/runtime-catalog/check` only after a user click.
- When the signed catalog is verified, displays manifest sequence/digest and each compatible runtime candidate's runtime ID, version, target, declared size, minimum app version, package SHA-256, and candidate fingerprint. Long digests are selectable for copying.
- The candidate list is review-only. There is no approval, download, install, or activation action in this build.


- Runtime package metadata now supports signed `license_id`, `source_url`, `provenance_url`, and `source_revision` fields. When present, the backend validates metadata URL safety and includes these fields in the candidate fingerprint.
- Candidate cards show license and provenance data. Missing metadata is shown explicitly and marks the candidate as not ready for human approval review; no approval action is exposed.

## Security and current boundary

The backend catalog check requires release-owned `MYAGENT_RUNTIME_ACQUISITION_CONFIG`, an already-existing `MYAGENT_APP_STATE_ROOT`, and a provisioned replay checkpoint at the canonical `runtime-security/runtime-manifest-replay.json` path owned by `RuntimeManifestReplayStateOwner`. It opens this checkpoint through `open_existing()`; it never uses a separate root-level replay file and never provisions state during a catalog check. It verifies signature/freshness/anti-replay and package policy, and fails closed when configuration or state is unavailable. It does not provision replay state, download a package, or install/activate a runtime.

A verified signature/catalog is discovery evidence, not user consent. Candidate-specific approval remains blocked until license/provenance metadata is represented and reviewed, explicit consent is bound to the exact current fingerprint, and the runtime staging, executable health-check, activation and rollback path is connected. The model catalog/lifecycle is separate and not implemented by this screen. No automatic download/install occurs at startup.

## Developer workflow

The Flutter app and FastAPI backend may continue to be launched separately as before. The screen does not require a packaged `.dmg` or a bundled backend executable.

## Validation required

From `desktop/`, run `flutter test test/native_inference_service_test.dart test/backend_supervisor_test.dart`, then `flutter analyze` and the full Flutter test suite. Also manually confirm the screen displays the backend's actual status, candidate metadata for a verified test catalog, and a retryable connection error when FastAPI is stopped. These checks have not been run by the assistant.


## Consent contract progress (UMRMP v2 API/UI SOURCE IMPLEMENTED; RELEASE VALIDATION BLOCKED)

The v1 updater primitive accepts a candidate-bound consent request, and Batch 04 now adds a distinct authenticated UMRMP v2 review/decision API plus Desktop Approve/Decline/Defer controls. The v2 UI submits only a server-issued review ID; the Backend re-fetches and re-verifies the signed manifest, resolves the candidate again and rejects candidate or installed-version drift. The UI does not call the updater and no decision starts download/install. Production review remains unavailable until release-owned trust configuration, signed-bundle app-version handoff and the already-provisioned replay checkpoint are available; v2 installer/health-check/activation/rollback integration remains a later batch.


## Revalidation boundary (SOURCE IMPLEMENTED; INTEGRATION PENDING)

The updater now requires a fresh trusted-manifest callback after consent and before downloading. Approval is rejected if the refresh fails or if the latest manifest sequence/digest or candidate identity changes. The callback must perform a real bounded fetch and signature/freshness/replay verification; a cached object is not sufficient. This is an updater contract only: the current Flutter screen still does not call the updater, and no runtime acquisition has been enabled.


## Replay-state path alignment (SOURCE UPDATED; VALIDATION PENDING)

The UMRMP v2 `RuntimeConsentCandidateProvider` opens replay state through the application-owned `RuntimeManifestReplayStateOwner` at the canonical `runtime-security/runtime-manifest-replay.json` path. It is invoked only on explicit review/decision requests, never provisions the checkpoint and fails closed if it is missing or unsafe. The historical `/runtime-catalog/check` route is not registered in the current Backend router; the new review API is `/api/v1/native-inference/runtime-consent/review`. The macOS AppDelegate now passes the state root and signed-bundle app version; local/package validation and release-owned replay provisioning remain pending.


## Artifact review invalidation (SOURCE UPDATED; VALIDATION PENDING)

Editing the repository ID, immutable revision, or artifact filename now clears the displayed review and explicit download consent. The user must review the newly specified artifact again before the download action can be enabled. These inputs are disabled while review/download requests are active. This prevents the screen from presenting a stale reviewed candidate alongside modified input fields; it does not enable Runtime acquisition or model generation.


## Runtime installation consent and Batch 05 acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The authenticated review/decision API and explicit Desktop Approve/Decline/Defer UI are implemented under `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`. A valid Approve now triggers fresh signed-manifest/replay/candidate verification, consumes the exact one-time approval and automatically starts the Batch 05 v2 downloader/installer. Desktop waits for the bounded result and reports verified package installation.

Batch 05 installs the required dependency closure and atomically registers all installed versions as inactive. It does not activate a runtime, execute an entrypoint, run a health check, load a model or enable inference. Batch 06 owns activation, health-check and rollback. Release trust configuration and the pre-provisioned replay checkpoint remain mandatory; absent inputs fail closed. See `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and ADR-096. Local Backend/Flutter validation remains pending.

## 2026-10-28 — قرارداد الزام‌آور بازطراحی Local AI Setup

- قرارداد کامل و canonical رابط و چرخهٔ عمر مدل‌ها در [`docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`](../protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md) ثبت شد.
- صفحهٔ نهایی فقط سه بخش سطح‌بالا دارد: System & Inference Engines، Model Storage و Models. Models شامل Downloaded Models و Discovery Models، انتخابگر Hugging Face/Ollama، Grid کارت‌ها، صفحه‌بندی حداکثر ۲۰ مدل، سازگاری سخت‌افزاری رنگی، بارگذاری فایل محلی، و دانلود دارای progress واقعی و Stop واقعی است.
- تناقض status/reason code موتور، تفاوت integrity verification با real generation، مسیر storage قابل ویرایش و جدایی lifecycle مدل Ollama از فایل GGUF صریحاً در قرارداد تعریف شده‌اند.
- این سند فقط قرارداد محصول/مهندسی را ثبت می‌کند؛ پیاده‌سازی هنوز آغاز نشده و validation یا real inference موفق ادعا نمی‌شود.
- Phase 25.7 همچنان OPEN / NOT ACCEPTED باقی می‌ماند تا inference واقعی روی مدل واقعی اثبات شود.

## 2026-10-28 — قرارداد الزام‌آور بازطراحی Local AI Setup

- قرارداد کامل و canonical رابط و چرخهٔ عمر مدل‌ها در `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md` ثبت شد.
- صفحهٔ نهایی فقط سه بخش سطح‌بالا دارد: System & Inference Engines، Model Storage و Models. Models شامل Downloaded Models و Discovery Models، انتخابگر Hugging Face/Ollama، Grid کارت‌ها، صفحه‌بندی حداکثر ۲۰ مدل، سازگاری سخت‌افزاری رنگی، بارگذاری فایل محلی، و دانلود دارای progress واقعی و Stop واقعی است.
- تناقض status/reason code موتور، تفاوت integrity verification با real generation، مسیر storage قابل ویرایش و جدایی lifecycle مدل Ollama از فایل GGUF صریحاً در قرارداد تعریف شده‌اند.
- این سند فقط قرارداد محصول/مهندسی را ثبت می‌کند؛ پیاده‌سازی هنوز آغاز نشده و validation یا real inference موفق ادعا نمی‌شود.
- Phase 25.7 همچنان OPEN / NOT ACCEPTED باقی می‌ماند تا inference واقعی روی مدل واقعی اثبات شود.



## 2026-10-28 — Local GGUF import source integration (VALIDATION PENDING)

The Model Storage section now exposes **Load model from this computer** when managed model storage is ready. The file picker accepts one `.gguf` file and streams it to the backend import endpoint. The backend inspects metadata before publishing it to the managed store, refuses path-like names and overwrites, and never deletes the source file. Import is not equivalent to runtime verification or real generation.

Implementation commit: `2fe375dec54bde272ba9f12934512b6ca45f1a49`. Run the focused backend and Flutter tests locally before accepting the change.


## 2026-10-30 — Discovery provider selector UX

- Replaced the side-by-side Hugging Face / Ollama segmented buttons in the Discovery Models heading with a labeled dropdown (Model library).
- The dropdown displays the active source and preserves the existing provider-switch behavior: clear stale results/details, reset pagination, and search the selected provider when the query is long enough.
- Source commit: 52a35179ea3f96ea64978cf69c02560304d4c650.
- Flutter formatting, analyzer, tests, and visual verification remain pending.


## 2026-10-30 — Local AI Setup page header layout

- Moved the active destination title for all five Local AI Setup sections into the top header row, aligned horizontally with the back control. Discovery retains its provider filter at the trailing edge of this row.
- Replaced the text-labeled “Back to MyAgent” action with an icon-only back button; its tooltip preserves the accessible action label.
- Section content and navigation behavior are unchanged.


## 2026-10-30 — Local AI Setup sidebar visual alignment

- Updated the five Local AI Setup navigation controls to match the home AgentSidebar: 76 px rail, 42 px circular icon buttons, 6 px vertical button spacing, the same transparent/inactive and primary-tinted active fills, primary-bright active icon color, and active glow.
- Added topic-specific icons for System & Inference Engines, Model Storage, Discovery Models, Downloaded Models, and Hardware & Model Tuning. Navigation selection behavior and tooltip labels remain intact.
- The compact MYAGENT mark and divider follow the home sidebar's top treatment.


## 2026-10-30 — Local AI Setup sidebar icon and alignment refinement

- Discovery Models now uses `Icons.travel_explore_rounded` to communicate browsing and discovering model catalogs; Downloaded Models uses `Icons.inventory_2_rounded` to communicate the locally available model collection.
- Removed the standalone `M` brand mark and its divider from the Local AI Setup navigation rail. The five navigation controls are vertically centered within the rail; their 42×42 dimensions, spacing, selected/inactive colors, glow, labels and navigation behavior are unchanged.
- Source commits: `1d96485f2810d83825cd7e7d71d658b2aa08cfd8`, `875abcd8a199b9e927fd6b095da6d1621d2ea630`. Local Dart formatting, Flutter analyzer/tests, and visual verification remain pending.


## 2026-10-30 — Sidebar icon reference correction

- Replaced the previous Discovery Models icon with a magnifying-glass search icon and a small `auto_awesome` sparkle overlay, matching the supplied AI-search reference more closely.
- Replaced the Downloaded Models icon with `Icons.download_for_offline_rounded`, matching the circular download-arrow reference.
- Both icons inherit the existing selected/inactive icon colors from their `IconButton`; button dimensions, rail centering and navigation behavior are unchanged. Local Flutter validation and visual verification remain pending.


## 2026-10-30 — Compact inference-engine inventory

- Replaced the horizontally scrolling engine-card row with a shrink-wrapped responsive grid. Cards wrap to additional rows within the available content width and the grid does not create its own scrollable viewport.
- Reduced each engine card to a 116 px grid extent (maximum cross-axis extent 260 px), tighter internal padding, a 32 px title strip and smaller supporting/status text. Engine inventory semantics and readiness/verification labels are unchanged.
- Source commit: `661d1ce6cfcb84381be0eb999a6e80529abfe13a`. Flutter formatting, analyzer/tests and desktop visual verification remain pending.


## 2026-10-30 — Inference-engine card information and truthful status

- Increased bundled inference-engine card height to 190 px and maximum grid width to 320 px, restoring room for readable descriptions and metadata while retaining the responsive non-scrollable grid.
- Cards now show the engine's purpose, pinned version, acceleration backends, signature/digest verification state, and runtime smoke-test state. Engine-specific manifest notes are displayed when present.
- Replaced the generic `NOT VERIFIED` label with an accurate lifecycle label such as `NOT PACKAGED`, `INTEGRITY CHECK PENDING`, or `SMOKE TEST PENDING`. No engine is promoted to Ready: the current manifest explicitly has no packaged artifacts and all verification/smoke-test flags are false.
- Source commit: `4d2c7d69864fad4fee04fa45cfec08906b6e6a55`. Flutter formatting, analyzer/tests and desktop visual verification remain pending.


## 2026-10-30 — Compact Discovery Models search toolbar

- Reduced the model search input to 25% of the available toolbar width and placed both actions inline beside it.
- Converted Search catalog and Recommend for this device into compact icon-only outlined controls. Tooltips preserve their accessible action names; the search/recommend callbacks, disabled states and loading indicators are unchanged. Pressing Enter in the query field still starts catalog search.
- Source commit: `15e917999061b7abcee429b0ea6112e932608626`. Dart formatting, Flutter analyzer/tests and desktop visual verification remain pending.


## 2026-10-30 — Discovery search field height alignment

- Set the Discovery Models search input to an explicit 40 px height, matching the adjacent 40×40 icon buttons. Vertically centered the input text and removed excess vertical content padding; the 25% width and search behavior remain unchanged.
- Source commit: `12a2471ac2f7108dcbb290dde3ceb48bd1737d73`. Flutter formatting, analyzer/tests and visual verification remain pending.


## 2026-10-30 — Discovery search control visual-height correction

- Corrected the overly thin search field: restored 10 px vertical input padding and set its outer height to 44 px. Both adjacent icon buttons now use matching 44×44 px bounds. The search field remains 25% width.
- Source commit: `f0122bfd33c66a761fbfc450e023eec5f23419e6`. Flutter formatting/analyzer/tests and visual verification remain pending.

## 2026-10-30 — Discovery search controls increased to 52 px (SOURCE UPDATED; VALIDATION PENDING)

- Increased the Discovery Models search field outer height and both adjacent icon-button bounds to 52 px; increased vertical input padding to 14 px. The search field remains 25% of the available toolbar width and existing actions are unchanged.
- Source commit: `914ba99af32712fb348a1971e4bb2fa599853375`. Dart formatting, Flutter analyzer/tests, desktop build and visual verification remain pending.

## 2026-10-30 — Discovery model cards glass treatment

- Applied a frosted-glass surface to model cards in Discovery Models, including the recommendation-filter grid: translucent layered gradient, subtle white sheen, softened border surface and 14 px backdrop blur.
- The shared card grid accepts an explicit glass style flag. Downloaded Models retains its existing opaque card treatment; card content, compatibility colors, image behavior, actions and pagination are unchanged.
- Dart formatting, Flutter analyzer/tests, macOS build and desktop visual verification remain pending.

## 2026-10-30 — Downloaded Models glass card treatment

- Enabled the shared frosted-glass card style for Downloaded Models, matching Discovery Models: translucent layered gradient, subtle highlight and 14 px backdrop blur.
- Model inventory content, selection action, compatibility indicators and pagination remain unchanged.
- Source commit: `20f9bb0c8296d0314338c16b69dbe094a7624cd5`. Local Dart formatting, Flutter analyzer/tests, macOS build and desktop visual verification remain pending.

## 2026-10-30 — Hugging Face catalog request compatibility

- Discovery search depends on the backend's Hub API request. The `expand` query property is encoded as repeated values, not as one comma-separated string, matching the Hub's array parameter contract. HTTP 400 from malformed `expand` values previously caused the whole Discovery request to appear unavailable.
- After updating the source, restart the separately launched Debug backend process before retesting the desktop screen.

## 2026-10-30 — Discovery task label solid-color refinement

- Task labels above Discovery model descriptions now use an opaque, darkened fill from each task's semantic accent palette, with near-white text tinted from the same hue. The label has rounded corners, compact internal padding, and no border or translucent/glass treatment.
- Model classification and card behavior are unchanged. Local formatting, Flutter tests/analyzer, macOS build and visual verification remain pending.

## 2026-10-30 — Discovery task labels: compact jelly treatment

- Task labels now size to their text instead of stretching across the model card. A small even inset surrounds the text on every side.
- Replaced muted fills with more saturated semantic hues and a two-stop glossy/jelly gradient plus a restrained colored shadow. The text tint is less white while retaining the task hue. No outline/border is used.
- Local formatting, Flutter tests/analyzer, macOS build and visual verification remain pending.


## Discovery card direct model download

- Hugging Face Discovery cards expose a download icon instead of the file-detail action. Activating it fetches the pinned model manifest internally and starts the complete verified GGUF package task without rendering the file list.
- While a package task is active, the card action becomes a stop control inside a circular progress indicator. Completed packages show a verified completion icon; cancelled/failed packages can be retried and resume retained partial data.
- The card size caption is `Total size`; the backend sums the sizes of all GGUF entries at the pinned revision, with the detail-manifest fallback also summing all reported GGUF files. Local backend/Flutter validation and visual verification are pending.


## 2026-10-30 — Discovery specialty labels: dark neon pill reference

- Replaced the bright jelly task-label fill with a compact, text-sized pill matching the supplied visual reference: dark hue-tinted surface, thin matching outline, fully rounded ends, colored text, and restrained glow.
- Specialty accents now use only the twelve user-approved palette colors. The twelve distinct specialty groups map one-to-one to those colors; “Vision & text” and “Image understanding” intentionally share a semantic group. “Task unspecified” uses an approved palette fallback and is not treated as a specialty.
- Classification, filtering, card metadata, and provider behavior are unchanged.
- Flutter formatting, focused tests, analyzer, full test suite, macOS build, and running-app visual verification are pending. Do not treat this source update as validated.


## 2026-10-31 — Center Discovery loading state

- Discovery Models now replaces the results area with a vertically centered page-level progress indicator while the selected catalog is being fetched or device-match recommendations are loading.
- The empty-state message (`No discovery results. Search the selected library.`) is rendered only after the active request completes and the resulting filtered catalog is empty.
- The separate pagination-only loading flag was removed; the existing request lifecycle flags drive the loading UI for initial search, subsequent searches, page navigation, and recommendation requests.
- Source commit: `29622474b380c45b40a529becc6e700f33342e30` (with initial implementation `87bbba4cf272988243bbd98aafc2edab27b99a1c`). Local Flutter test/analyzer and running-app visual verification are pending.


## 2026-10-31 — Fix large GGUF package size rejection (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face Discovery package downloads now permit one GGUF artifact up to 64 GiB, matching the existing 64 GiB aggregate package limit. This fixes `INVALID_PACKAGE_SIZE` for valid files larger than the former 8 GiB per-file cap.
- Downloaded bytes must still match the pinned revision's reviewed size and SHA-256; resume, GGUF parsing, and safe publication checks remain unchanged.
- Regression tests cover acceptance above 8 GiB and rejection above 64 GiB. Local backend tests and a real large-file download/resume check remain pending.


## 2026-10-31 — Calculate Discovery card compatibility from host resources (SOURCE UPDATED; VALIDATION PENDING)

- Replaced the `Unknown compatibility` fallback with a two-state card result: `Compatible` or `Not compatible`.
- Device-match cards reuse the recommendation endpoint's selected-artifact RAM and storage fit flags. Other catalog cards evaluate desktop OS support and the model artifact's estimated RAM requirement against the host's reported memory budget; missing required evidence fails closed as `Not compatible`.
- Compatible uses the success green and Not compatible uses the danger red for the status text, icon, and card border.
- Desktop formatting, tests, analyzer, and visual verification remain pending.


## 2026-10-31 — Three-level hardware compatibility and CPU/GPU interpretation

- Discovery compatibility now distinguishes Compatible, Difficult to run, and Not compatible. The middle tier is reserved for models whose estimated memory requirement exceeds the normal available-RAM budget but remains within a conservative 1.5× physical-RAM pressure ceiling; this indicates possible launch with heavy memory pressure/swap, not guaranteed inference.
- A recommendation's explicit storage failure remains Not compatible. Explicit RAM-fit failure no longer automatically hides the difficult tier; the selected artifact size is evaluated against the host profile.
- CPU model/core count and accelerator/Metal support are hardware-performance evidence, not extra memory capacity. Metal/GPU acceleration may improve throughput but cannot make weights fit into insufficient unified memory. The current Discovery estimate does not yet have a calibrated per-chip performance benchmark, so it does not invent a CPU/GPU speed score.
- Labels: neon green Compatible, amber Difficult to run, neon red Not compatible. Card borders remain neutral.
- Flutter formatting, tests, analyzer, and visual verification remain pending.

## 2026-10-31 — Keep compatibility styling limited to neon status text

- Restored the model card border to its neutral glass border regardless of compatibility. Removed the compatibility status icon; only the Compatible / Not compatible text remains, using vivid neon green/red with glow shadows.
- Source commit: `980c0c5dabe6980fa9af188ab2805d7b92ded69d`.


## 2026-10-31 — Downloaded Models page cleanup (SOURCE UPDATED; VALIDATION PENDING)

- Removed the `Try a local model` heading and prompt/testing panel from the Downloaded Models page. The downloaded-model inventory, pagination, model selection controls, and other Local AI Setup pages remain unchanged.
- Source commit: `75aba0158ee7f9d5e9618ab7627ee439f0661075`.
- Dart formatting, Flutter tests/analyzer, macOS build, and visual verification remain pending.

## 2026-11-16 — Hardware & Model Tuning persistence and GGUF wiring (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Hardware tuning now has explicit Save Changes and Discard changes actions, saved/unsaved feedback, and a visible load/save error state.
- Settings are persisted in a versioned per-user configuration file under the platform's standard user configuration directory. First-run defaults are conservative CPU-compatible settings.
- The local GGUF provider now loads the saved settings for each generation and passes the resolved thread count, GPU offload layers, context size, and response-profile token budget through the existing NativeInferenceService request. Backend validation and llama.cpp CLI argument mapping remain unchanged.
- The controls are GGUF/llama.cpp-specific. Ollama remains on its separate runtime path and is not affected by these options.
- Added persistence/resolution tests in `desktop/test/native_inference_tuning_settings_test.dart`.
- Local Dart formatting, focused Flutter tests, analyzer, full Flutter suite, and real GGUF inference verification have not been run in this environment. Do not treat the feature as locally validated until those checks pass.
- The local ProviderPanel also displays the Backend-reported thread count, GPU layers, context size and token budget after a successful GGUF request, so the user can inspect the effective request report rather than relying only on the sliders.

## Hugging Face credential handling and download diagnostics (2026-11-16; validation pending)

The Hugging Face discovery panel accepts an optional `hf_…` access token. Desktop submits it only to the authenticated loopback Backend credential endpoint; Backend stores it in the platform SecretStore and returns presence-only status. The token is not persisted by Flutter, model task journals, or logs. Use a token with read access to the gated/private repository and ensure repository licence/access has been accepted.

Package downloads distinguish authentication/access denial, rate limiting, timeout, connection interruption, insufficient disk capacity and local storage permission/I/O errors. Retryable failures preserve `.myagent.partial` bytes and the task journal so Resume can continue. The downloader sends the bearer token only to the canonical Hugging Face origin and strips it on redirects to signed CDN/Xet hosts. Ollama remains on its independent pull path.

## 2026-11-16 — In-app gated model access prompt (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Hugging Face catalog search/detail metadata now carries a normalized gated flag from the Hub API. Model detail shows whether access is public or gated.
- Clicking Download for a known gated model opens an in-app dialog with its repository and license identifier, an external link to the Hugging Face model page, and an explicit continue/retry action after the user has reviewed/accepted the terms or requested access.
- Actual acceptance/request submission remains on Hugging Face in the browser. MYAGENT does not claim to accept terms on the user's behalf. If the author must approve your request manually, wait for approval before continuing.
- An access-denied package result preserves the exact model detail for an in-app review-and-retry action. Existing package task resume and safe partial-byte reuse remain unchanged. Public model downloads do not receive the extra gate prompt.
- Added Backend metadata-normalization/API and Desktop response-contract regressions. Local formatting, focused tests, analyzer and live gated download verification remain pending.


## 2026-11-17 — Shared model package service supports image model packages (SOURCE COMMITTED; UI/LOCAL VALIDATION PENDING)

- `NativeInferenceService.startHuggingFaceModelPackageTask` now accepts optional `packageType` (`gguf` by default, or `mlx_image`) and forwards the image package type to the existing Backend package task endpoint.
- Existing GGUF catalog behavior remains the default. The visible Native Inference catalog is still GGUF-focused; image-model discovery, file selection, activation controls and model-specific status presentation are not yet implemented in this screen.
- Backend image-generation inventory/activation/generation APIs are documented in `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`. Unified Chat UI and model selection remain a later batch.
- Desktop format/tests and the local Apple Silicon runtime/generation workflow remain pending.


## 2026-11-17 — Image model lifecycle service bindings (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Existing Local AI Setup package download helper now routes a detail payload marked `package_type=mlx_image` with `image_files` through the same resumable Hugging Face package task endpoint. It accepts either source SHA-256 or Git blob SHA-1 metadata and keeps `gguf` as the default.
- `NativeInferenceService` exposes `listDownloadedImageGenerationModels` and `activateImageGenerationModel` for the new local image model inventory/activation API. Activation deliberately reports `capability_state=declared`, `generation_enabled=false` and `model_loaded=false` until a real generation succeeds.
- Added Desktop service regression tests for image package task routing, inventory listing and exact revision activation. The existing visible catalog still searches/displays GGUF models; image model discovery, file-list presentation and activation controls remain a UI integration task.
- Local Dart formatting and Flutter tests remain pending.


## 2026-11-17 — Desktop image generation service binding (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- `NativeInferenceService.generateImage` now sends the exact activation model/runtime fingerprints, prompt, request/conversation ownership and bounded image settings to the local image-generation API.
- The service accepts only a completed response with verified capability evidence and a transient asset; it explicitly requires `saved=false`. Durable persistence remains a separate user action.
- Added a Desktop service regression for authenticated image generation and transient asset response handling. Unified Chat UI wiring remains pending.


## 2026-11-17 — MLX image generation discovery and activation UI (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The existing Discovery Models task filter now requests Hugging Face `text-to-image` results through the metadata-only catalog route. GGUF remains the default catalog query and existing GGUF package behavior is unchanged.
- Pinned image-model detail exposes a bounded allowlist of model weights/configuration/tokenizer files with LFS SHA-256 or Git blob SHA-1 provenance. Unsupported executable/code files and unsafe relative paths are excluded.
- The existing resumable model-package task downloads the complete reviewed MLX image file set into the same managed model store. Download completion refreshes the separate image-model inventory.
- Downloaded Models now lists completed MLX image packages and offers exact repository/revision activation through the existing local image-generation API. UI labels activation as declared, not verified; successful generation remains the evidence required to verify capability.
- Unified Chat generation controls remain in the later orchestration batch. Local Dart formatting, Flutter tests/analyzer and live Apple Silicon activation/generation remain pending.


## Add Local AI Providers — focused regression validation (2026-11-18)

The dedicated Vision projectors section is presented within the dialog's single parent scrollable list, alongside Ollama models, downloaded GGUF models and manual GGUF selection. The Widget regression scrolls the dialog's actual scrollable to off-screen projector rows before checking unpaired-projector visibility and selecting an eligible paired projector.

Developer-reported local command from `desktop/`:

```bash
flutter test test/screens/provider_panel_dynamic_test.dart test/models/gguf_artifact_policy_test.dart
```

Result: **10 tests passed** (`00:02 +10: All tests passed!`). This is focused Widget/artifact-policy coverage only; full Desktop tests, analyzer, formatter, macOS visual QA and real inference acceptance remain separate. See `docs/history/VALIDATION_LOG.md`.

### Managed Vision-projector pairing

- The Add Local AI Providers picker uses the managed inventory's `package_model_ids` association when a projector belongs to a completed package. It pairs directly when one main GGUF matches; when multiple main candidates match, it opens an explicit chooser so the user selects the compatible main model instead of guessing.
- The adjacent-file lookup remains the fallback for loose projectors without package association metadata. This supports package layouts where a projector is nested below the package root and is not a sibling of the main model file.
- The selected Provider stores the exact main-model path and projector path separately (`model_path` and `mmproj_path`); the projector is never registered as a runnable model.



### Specialty sidebar navigation — 2026-11-18

- Add Local AI Providers uses a vertical specialty sidebar beside the model-results pane; the horizontal TabBar has been removed.
- The shared 224 px sidebar follows the MYAGENT Desktop design tokens for dark surfaces, subtle borders, typography and primary-accent selection. Specialty icons retain their semantic accent colors and each item displays a live candidate count.
- Selecting a specialty shows only candidates advertising that capability. Search filters the active specialty, while the results pane scrolls independently.
- The picker dialog now uses up to 1040 logical pixels of desktop width and a bounded height. The manual GGUF file action remains in the dialog footer.
- This is presentation/navigation only. Provider capability metadata, family-safe main GGUF/mmproj association and Provider creation semantics are unchanged.


## 2026-11-18 — Repair malformed GGUF family matcher

- Developer macOS build exposed a syntax error in `ProviderDefinitionService.isProjectorForModelFamily`: a replacement had truncated a RegExp expression and merged the following method documentation into the string literal.
- Replaced the damaged method with a complete fail-closed filename-family matcher and added direct regression coverage: `dolphin3-ollama.gguf` must not pair with `mmproj-Qwen3.8-27B-F16.gguf`; matching Qwen3.8 names must pair.
- Repair commit: `a6e5ddcfe0d292ad16023cbab707bd04237f437f`; regression test commit: `8d57cecc1459a88e5dbe687f87840e871c4fe3cf`.
- **Local verification remains pending.** Please pull `main`, run focused Flutter tests and `flutter run -d macos`; no build/test PASS is claimed from this environment.


### Previous TabBar implementation validation — historical evidence (2026-11-18)

Developer-reported local validation on pulled revision `9b6cfdb4d`:

- `flutter test test/screens/provider_panel_dynamic_test.dart`: **9/9 passed**.
- `dart format --output=none --set-exit-if-changed test/screens/provider_panel_dynamic_test.dart`: PASS after running `dart format test/screens/provider_panel_dynamic_test.dart`; final formatter output was 0 changed.
- `flutter analyze lib/screens/provider_panel.dart test/screens/provider_panel_dynamic_test.dart`: PASS — no issues found.

This validates the focused Provider-panel specialty-tab Widget test and the scoped formatting/analyzer checks only. It is not a full Desktop suite or visual/device acceptance result. See `docs/history/VALIDATION_LOG.md`.


### Sidebar redesign validation — 2026-11-18

The vertical specialty sidebar, wider Add Local AI Providers dialog and corresponding Widget assertions are committed on `main`. Local Flutter tests, Dart formatting, analyzer and macOS visual QA for this redesigned layout remain **pending**. The earlier 9/9 Provider-panel test and scoped analyzer/formatter evidence apply to the previous TabBar implementation only. See `docs/history/VALIDATION_LOG.md`.
**Implementation follow-up (2026-11-19):** The import action is disabled outside macOS until a platform-specific archive adapter exists. Temporary archives are staged on the managed model volume, and selecting the managed model root or one of its ancestors is rejected to prevent recursive self-packaging. Latest source tip: `5e5320a12028c3e112db2d42569bdccd6aa48745`. Local Flutter validation and macOS visual QA remain pending.

- Downloaded Models keeps local import success/error feedback beside the imported package inventory. The imported package card remains storage-only until its runtime adapter is verified. Latest source tip: `d37057a0ea6bc417cc39ae6ae6c72907d0081b64`; local validation remains pending.

## 2026-11-19 — Correct Desktop service parser regression

- A developer-local focused Flutter test exposed a compile-time parser failure caused by duplicated orphan source appended after `NativeInferenceService`. Removed the duplicate tail while preserving the complete in-class model-storage access bridge.
- Correction commit: `57667c486aebf93d509174a760f985b3120c0797`. Post-correction local tests, analyzer, formatter, macOS build and external-volume import remain pending.


## 2026-11-19 — Manually managed MLX image folders in Chat (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Chat → Add Model → Image generation & editing now receives eligible direct-child model folders from the image-generation inventory, in addition to completed Hugging Face image packages. The existing model selection and activation service contract is reused.
- The backend candidate label is derived from the folder identity. It remains unverified until MLX-Gen activation probes the exact local folder and explicitly confirms text-to-image capability.
- The folder must contain a valid JSON-object `config.json` and at least one non-empty `.safetensors` file. Incomplete folders and symlink/path escapes are rejected. No model file is imported, moved or rewritten.
- Existing GGUF Chat Providers remain a separate capability surface; FLUX image models are not presented as text/Vision Providers.
- Local Flutter formatting/tests/analyzer, Backend tests/compile checks and real Apple Silicon activation/generation/editing remain pending. See ADR-089 and `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`.



## 2026-11-19 — Unified Downloaded Models and managed Local Provider cards (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Downloaded Models now combines managed GGUF artifacts, imported generic local packages, manually copied folders, Ollama inventory entries and downloaded MLX image models in one card grid. The separate Image generation models section is removed from this screen.
- Each card can show its detected specialty. A downloaded MLX image model remains identifiable as Image generation & editing and retains its explicit Prepare/Re-prepare action in the unified list.
- Managed models are automatically registered in Backend Local Providers when their corresponding inventory is refreshed. The card reports Local Provider registration and runtime-unverified state instead of asking the user to perform a second Add to Chat operation.
- The Local Providers panel displays managed-model entries and their architecture-declared specialties. It does not offer generic Edit/Enable actions for metadata-only managed entries; a task-specific runtime adapter must establish readiness first. Such entries remain excluded from enabled Chat Provider loading.
- A model with unknown architecture is still visible and registered, with Specialty unknown; no specialty is inferred from its name or extension.
- Local Flutter formatting, analyzer, focused Widget tests, macOS visual QA and actual FLUX preparation/generation remain pending.


## 2026-11-20 — Add Local AI Providers inventory boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Downloaded Models remains a discovery inventory and must not create Provider definitions on refresh/import/copy.
- The Add Local AI Providers dialog merges Ollama models, runnable GGUF candidates, imported local packages, copied model folders and downloaded MLX image models. It uses backend-detected capabilities to group candidates into specialties and exposes an Unclassified local models group when architecture metadata is insufficient.
- Models without a verified task-specific Provider adapter remain visible as inventory-only candidates and cannot be added as executable Providers. This is intentional: visibility does not imply runtime support.
- GGUF and Ollama candidates retain their explicit add flow. MLX image models retain Prepare/Activate in Downloaded Models and are not fabricated as generic Chat Providers.
- Legacy automatically generated managed-model metadata is filtered from the Providers list. A user-added Provider appears there only after an explicit add action.
- Focused Widget tests, formatter, analyzer and macOS visual acceptance for this correction remain pending. See ADR-091 and docs/history/VALIDATION_LOG.md.


## UMRMP Batch 04 — Runtime consent UI (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The System & Inference Engines section now includes an explicit **Review candidates** action. It calls the authenticated `POST /api/v1/native-inference/runtime-consent/review` endpoint only after a user click. The screen presents each returned candidate's runtime/version, exact target, manifest sequence/digest, package size/digest, license, required dependency closure, source URL/revision, provenance URL and candidate fingerprint. Candidate review metadata must be complete.

Each review offers Approve, Decline and Defer. Approve for a replacement of an active managed version opens a separate confirmation dialog identifying the installed and proposed versions. A pending request disables duplicate actions. The decision is submitted through `POST /api/v1/native-inference/runtime-consent/decisions`; Desktop never submits package metadata.

The API decision is only a time-limited, candidate-bound consent record. It does not start download, installation or activation. Review and decision sessions expire after 15 minutes; candidate drift requires a new review. Since the packaged acquisition configuration remains `{}` and replay state is not release-provisioned, the current packaged build correctly reports review unavailable until those inputs are supplied. Local Flutter formatter, tests/analyzer and Backend focused validation are pending.

## 2026-11-22 — Dedicated Runtime Management navigation and post-download guidance (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a first-class **Runtime Management** destination in Local AI Setup, reusing the existing UMRMP candidate-review, consent, installed-runtime, activation and rollback controls. This improves discoverability without creating a parallel runtime service.
- After a verified standalone GGUF artifact download, a completed Hugging Face GGUF/MLX image package download, or a local model import, Desktop now opens Runtime Management and shows contextual guidance. MLX image packages explicitly identify the MLX-Gen 0.38.0 prerequisite and disclose that the current image adapter is not yet fully wired into UMRMP acquisition/activation.
- The UI explicitly states that model-to-runtime compatibility is not yet resolved automatically for these flows, and that candidate review is not proof of model compatibility. It preserves fail-closed behavior when release-owned trust configuration, signed manifest or replay checkpoint is unavailable.
- This change does **not** enable runtime acquisition, provision signing keys/replay state, claim model-specific candidate matching, or install/activate any Runtime. The checked-in release acquisition config remains empty and v2 candidates remain non-installable until the accepted installer lifecycle is wired.
- Local Flutter formatting, widget/service tests and analyzer validation are pending; no PASS is claimed.


## 2026-11-23 — Discovery Runtime UI Preview (SOURCE COMMITTED; LOCAL VALIDATION / DEVELOPER APPROVAL PENDING)

### Downloaded Models cards

Each model card now includes an **Inference engine** status based only on known inventory/runtime evidence. Known specialty MLX-Gen models and Ollama-owned models are labeled separately; an explicit runtime ID is displayed when the inventory supplies one; auxiliary projector files are marked non-standalone. Otherwise the card says **Not discovered** rather than guessing an engine from a file suffix. Such model cards expose **Install inference engine**, which navigates to System & Inference Engines with the selected model ID and task context.

The System page model selector includes unique non-projector entries from the complete Downloaded Models collection, including imported folders/packages and specialty models. Missing/ambiguous task metadata remains visible and compatibility checking stays disabled until a valid task is supplied.

### Discovery Runtime

A dedicated **Discovery Runtime** section appears within System & Inference Engines before Bundled Inference Engines. It shows compatibility candidates returned by the existing model-scoped compatibility API as engine cards with a bottom **Install** action. The action does not bypass trust: it invokes the existing exact signed-candidate review flow, and a separate explicit **Approve & Install** consent is still required before the tracked operation starts. Existing operation progress/cancellation remains the source of truth for progress.

The search field filters the model-scoped compatibility candidates currently returned by the Backend. A global upstream runtime catalog search is not connected in this preview and is disclosed in the UI; no search result or installability is fabricated.

### Installed runtime cards

Bundled Inference Engines now also renders an **Installed managed runtimes** subsection from the real installed-runtime inventory. An installed runtime appears there only after the operation result / activation-status inventory confirms it. **INSTALLED** and **ACTIVE** are separate labels; the card does not claim that a runtime is ready for every model. The existing bundled manifest remains unchanged and continues to report its unbuilt/unverified engine entries accurately.

### Changed source and tests

- `desktop/lib/screens/discovery_runtime_section.dart`
- `desktop/lib/screens/native_inference_screen.dart`
- `desktop/lib/screens/bundled_inference_engines_section.dart`
- `desktop/test/discovery_runtime_section_test.dart`

Source commits: `23e7a05ad457ee765985939841a71118a266c6fb`, `f28e3a16b54213a99e959aae35850fba60f2f68b`, `bf8efb14d799dd19bdd623062546b7e0a916fc3e`, `fb7956e74f251cac70da5acd72f3403d46a96481`, `a678c36f09d5d7fd8ce67da37879433084115acd`, `031ad2b7b01bfea463ed51b856065fa2520632fd`.

**Local validation is pending.** From `desktop/`, run `dart format` on the three source files and the new test file, then run `flutter test test/discovery_runtime_section_test.dart test/native_inference_tuning_settings_test.dart test/native_inference_service_test.dart` and `flutter analyze lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/screens/bundled_inference_engines_section.dart`. Manually inspect the complete handoff, consent, progress and installed-card flow. Do not mark this UI approved or Batch 09 started until the developer reviews it and explicitly approves it.

## T4 — Unified Runtime Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The model-scoped Discovery Runtime section now consumes one Desktop service operation that composes:
1. Legacy Runtime Discovery, which resolves the exact Hugging Face/Ollama/local-file model identity and returns its model context and legacy source results.
2. Runtime Extension Discovery, which independently measures the host and returns Descriptor v1 candidates with source/publisher identity, trust state, compatibility state and dependency/requirement plan.

Both result families render in the same **Unified Runtime results** list. Each card retains its discovery origin. Extension cards explicitly show unverified descriptor provenance and host compatibility; they are always non-installable in this flow. Extension lookup failure does not discard successful Legacy results and is reflected separately in source status.

The shared list does not merge or promote trust identities. Legacy Homebrew installation gating remains unchanged. Runtime Extension descriptors cannot invoke the install action; publisher-signature admission and exact signed UMRMP candidate binding remain separate gates. Compatibility, installability, installation, activation and readiness remain distinct.

Changed Desktop source/tests:
- `lib/services/native_inference_service.dart`
- `lib/screens/native_inference_screen.dart`
- `lib/screens/discovery_runtime_section.dart`
- `test/native_inference_service_test.dart`
- `test/discovery_runtime_section_test.dart`

Focused local Flutter validation and targeted analyzer are pending.


## T5 Desktop candidate-review service recovery

The Desktop Native Inference service was reconstructed from the clean T4 baseline and the T5 source-scoped candidate-review method was reapplied in commit `ecff22273300576949a79b8ad6e0e88b2bcaeb25`. Candidate review forwards and verifies the exact source selector (source kind, model ID, revision and artifact ID); approval-time stale-selector checks remain in the screen and Backend review-session revalidation remains authoritative. Local formatter, focused Flutter tests, analyzer and root diff-check are pending; this source repair is not yet Desktop validation acceptance.

## 2026-11-24 — Runtime Discovery source-origin badges (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Each Runtime Discovery result card displays a compact provenance badge beside the engine name: green `official source` for an exact repository identity in MYAGENT's app-owned official allowlist; orange `informal source` (`MyAgentTokens.sourceInformal`, `#F2994A`) for public community results and Runtime Extension records whose publisher signature is not verified. This badge is informational only. It does not authenticate release artifacts or change compatibility, installability, consent, managed installation or activation. Extension trust and host-compatibility details remain separately visible. Source UI commit: `487af5c9d5f25d92e4bd859695cb04ca08e5374a`; widget tests: `fc70fc43c351f3024e43d838a7e6e0f0ca55c66b`. Local validation is pending in `docs/history/VALIDATION_LOG.md`.


## 2026-11-27 — ADR-123 Phase II Batch 3: engine-card install handoff (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The fixed 30-entry Bundled inference engines grid now receives its install affordances from the current model-scoped compatibility response rather than the static discovery catalog. A card's Install action is enabled only when its exact `managed_runtime_ids` mapping intersects a candidate whose Backend facts are both `installable=true` and `inference_adapter_available=true`, and a review callback is present. The static catalog continues to declare `install_supported=false`; no upstream/discovery record is promoted to install authority.

Selecting Install opens the existing authenticated signed-candidate review for the current Downloaded Models handoff (model/source/revision/artifact/task), then filters the returned review sessions to the exact Runtime ID selected on the card. The existing Approve/Decline/Defer controls and explicit update confirmation remain authoritative. Approve starts the existing SQLite-backed RuntimeInstallOperation; Desktop polls by operation ID, restores the latest operation, shows stage/package progress and cooperative cancellation, and refreshes the installed inactive inventory after completion.

No new installer, endpoint, trust root, package URL, runtime version or artifact metadata was added. No model context, compatible signed candidate, installability, or registered adapter means the card remains disabled. Installed, Active and Ready remain separate lifecycle facts.

**Validation pending:** from `desktop/`, run `dart format` on `lib/screens/bundled_inference_engines_section.dart`, `lib/screens/native_inference_screen.dart` and `test/bundled_inference_engines_section_test.dart`; run `flutter test test/bundled_inference_engines_section_test.dart test/native_inference_service_test.dart`; then run targeted `flutter analyze` on the two changed screen files and inspect the model handoff → engine card → consent → operation progress/cancel → installed-inactive flow. Backend operation and consent suites should also be rerun because the existing backend lifecycle is reused. No local PASS or production acquisition is claimed.


## MLX-LM candidate-review request latency (2026-11-28)

The Desktop service call NativeInferenceService.reviewRuntimeCandidates() uses a 60-second request timeout. This accommodates the observed local Backend review latency of approximately 22.6 seconds; the former 15-second timeout caused the Desktop request to time out before the Backend response completed. A regression test deliberately delays the mocked response by 16 seconds.

The timeout only bounds the client wait for candidate review. It does not change Backend acquisition deadlines, package download limits, consent requirements, publisher trust, signed-candidate verification, installation, Registry publication or activation semantics.

Developer-reported focused validation on main at 9e6f968de308a32dd0b47fd41f56c19617a9de47: 125/125 service tests passed; dart format completed; git diff --check passed. Targeted analyzer output contained 86 info-level diagnostics and no warning/error diagnostics; analyzer is not clean. Live review returned HTTP 200 in 22.588128 seconds, but candidate trust remained pypi_release_metadata_only and publisher identity/signed-candidate binding were not verified. Installation and operational acceptance remain separate gates.


## 2026-11-28 — MLX-LM one-click installation and fixed-height engine cards (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The MLX-LM card's first **Install** click is now the single explicit user consent for the exact reviewed PyPI wheelhouse and managed installation. Desktop resolves the host-specific dependency closure, acquires and byte-verifies the exact wheelhouse, requests a fresh server-owned candidate review, then submits the one-time approval for that exact review ID and starts the existing durable Runtime installation operation. The user no longer has to click a second **Install verified candidate** button. Candidate identity, wheelhouse fingerprint, backend revalidation, digest checks, installer policy and operation lifecycle remain enforced; this does not add a trust bypass.

The card shows only the engine name and version for a candidate. PyPI provenance limitations remain available through the compact info tooltip: release metadata digest matching does not verify publisher identity or bind a signed candidate. The Runtime is still published inactive; activation, readiness and inference remain separate lifecycle steps. Existing update approval is not folded into the first-install flow.

All 30 engine cards now use a fixed 300 px height, with a reserved 108 px activity area for candidate identity, progress, cancellation, status and errors. Candidate package inventories and long fingerprint/source details no longer expand the card.

Focused local validation is pending. Run the Bundled engine widget and Native Inference service suites, targeted analyzer, formatter and repository-root diff check; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-29 — Desktop inventory-unavailable widget regression assertion corrected

The corrected regression keeps the Install affordance visible but disabled when inventory is unavailable. The test asserts all 30 keyed Install buttons have null callbacks while the cards show Inventory unavailable and never Not installed. Developer-reported focused Flutter validation: 144 tests passed. Targeted analyzer reported 83 info-level diagnostics and no warning/error diagnostics. Formatter, diff-check and live restart verification remain pending.


## 2026-11-29 — Align installed Runtime badge with model specialty

Downloaded-model cards now render the installed inference engine beside the model specialty in the same metadata row. The former default Material `Chip` is replaced with a compact cyan/mint neon badge: dark teal gradient, luminous outline, restrained glow, and memory icon. The badge retains the exact Runtime ID/version in its tooltip; Ollama receives the same visual treatment. Runtime detection, install actions, model classification and inventory semantics are unchanged. Desktop formatting, widget tests and analyzer validation are pending.


## 2026-11-29 — Lapis-blue neon runtime badge palette

Updated the downloaded-model installed-engine badge palette from mint/teal to lapis/azure blue while retaining its neon treatment, compact inline layout, icon, tooltip, border and glow. The accent is `#4F7DFF`, the dark gradient base is `#0A1D4A`, and the label foreground is `#DCE7FF`. No runtime or inventory behavior changed. Local formatting, tests, analyzer and diff-check are pending.


## 2026-11-29 — Task-aware downloaded-model Runtime identification

Downloaded-model Runtime identification now uses both artifact format and task metadata. This prevents a GGUF video-generation model from inheriting the llama.cpp Runtime merely because both LLM and diffusion weights use GGUF. The catalog now maps `gguf` + `text_generation` to `llama.cpp-cli` and `gguf` + `video_generation` to `stable-diffusion.cpp`; task aliases including `Text-to-Video` are normalized. Ambiguous or unsupported combinations return no Runtime rather than a format-only guess. The catalog contract contains 31 unique entries. The `stable-diffusion.cpp` catalog entry is a compatibility identification only (`install_supported: false`); no managed installer or activation support is implied. Local formatting, tests, analyzer and diff-check pending.


### Follow-up — video Runtime display and installation boundary

The resolver accepts the current Hugging Face-derived display label `Text To Video` (space-separated) as `video_generation`. The stable-diffusion.cpp engine card now supports a standalone official-release review/install action for macOS arm64 with a conservative CPU target. If no exact release candidate is available or the host is unsupported, the downloaded-model card still displays **Requires stable-diffusion.cpp**. Installing the engine alone does not establish model readiness or video inference.

## 2026-12-06 — Diffusers Desktop offline bundle selection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers card's primary action is now **Select offline bundle**. Desktop accepts a local ZIP, rejects non-regular/symlink inputs and archives over the bounded size, copies the selected file to an app-temporary directory for Backend access, and invokes the authenticated offline-bundle review API with a SHA-256 digest calculated from the staged bytes. The existing Backend independently stores and verifies the archive. The candidate panel reports bundle integrity separately from publisher identity and human security approval; Install remains disabled until both the wheel-security and isolation gates pass.

Source commit: `3ca8b59cb230687f280453c154ce2c02a0031e2f`. Local formatter, Widget/service tests, analyzer and real macOS review/install validation are pending.



## 2026-12-08 — Complete Hugging Face model package downloads

Discovery Models now submits the complete pinned Hugging Face repository file inventory (model_files) for model-package downloads instead of selecting only the GGUF/image/primary-weight subset. The explicit Whisper artifact picker remains single-file because that repository contains multiple independent Whisper model artifacts. The Backend re-resolves the exact pinned revision and rejects a partial or truncated file list before creating a task.

Downloaded model inventory exposes package_complete from the verified package marker. Older package markers without that flag show **Complete Download** on Hugging Face-backed model cards. The action retrieves detail at the model's existing immutable revision and submits the full package. The downloader accepts an older verified manifest only when its files are an exact subset of the new inventory, revalidates existing files, downloads missing files, and atomically replaces the completion marker with package_complete: true. Generation/readiness remains unchanged.

Source implementation and regression tests: fe9a1b4d03bac2957613d7dbf7d0edd3368fe073 and 31b6b7afd9dd27365a2456610b53abe5993c13ae. Local Backend/Flutter validation is pending.


### Follow-up source corrections — 2026-12-08

The final Desktop implementation was restored from the exact pre-change source blob and then re-applied as a bounded patch; the final file is not duplicated. Completion errors, including pinned metadata and task-status failures, are surfaced in Downloaded Models. Managed Hugging Face package cards only expose the action when they have an eligible source identity; unrelated local, Ollama, image-generation and projector cards are excluded.

Pinned metadata requests use the stored Hugging Face credential for gated repositories and return distinct authentication/access-denied codes. Source corrections: 180d6e9d19584470b80253c1c347e6252c94c766, 7d69563d4ac4a9ccf96a9bca4858283f1f47a964, e64e1fea413863ce955aa819c6221a0536d813d6, 43be53db0b4d1740c6c948c9d5692621ede0e562. Local validation remains pending.


## 2026-12-11 — Remove Managed Runtime compatibility handoff and restore Bundled engine focus

The Desktop `System & Inference Engines` page no longer renders the **Managed Runtime compatibility** review panel or its model-scoped inference panel. The model-compatibility API is no longer invoked by Downloaded Models/import/download-completion navigation, preventing stale source references from surfacing as a compatibility `FormatException`. The unused Managed Runtime inference section widget and its widget test were removed.

Downloaded Models → **Install engine** now resolves the exact engine from the model's declared/inspected metadata and calls `_focusRuntimeEngine`; this selects System & Inference Engines and passes the exact `focusRuntimeId` to `BundledInferenceEnginesSection`, which scrolls to the card and applies the orange border/glow. If no exact engine can be resolved, Desktop stays on the current page and explains that it cannot safely guess an engine. Standalone engine-card review/install flows remain available.

Source commits: `96ec68f4a1e46725952f7af2dc5b440eb349e090`, `cf9683bd83f4724d980731826ba19e1b586281a5`, `ecd8a120d4d6ed6f84e733073a69d462c951cba1`, `0996b20b14b42e226da941dc22ab0a82f565ef79`, `57edc211fcdedda3ae23fad4effc9aa3ea03e4a5`. Local Flutter tests/analyzer have not yet been run; see `docs/history/VALIDATION_LOG.md`.


## 2026-12-11 — Downloaded-model engine resolution fallback

Follow-up to the Managed Runtime compatibility removal: Downloaded Models could still show “No exact bundled inference engine…” when the backend inventory included required_engine_id: null but the same record carried useful fields inside its nested inspection object. The previous Desktop resolver treated a null backend result as an unconditional stop and did not inspect those nested fields.

Engine resolution is now centralized in RuntimeEngineCatalog.runtimeIdForDownloadedModel. It prefers an explicit runtime_id / non-empty required_engine_id, then reads format, task and architecture from the top-level inventory, nested inspection, model/artifact metadata and source metadata. A uniquely mapped format (for example Whisper) can resolve without a task. For unresolved GGUF, the fallback is deliberately fail-closed unless an explicit task or recognized model-family/architecture evidence distinguishes the engine; a bare .gguf is never assumed to be llama.cpp.

Regression coverage was added for nested GGUF task metadata, Wan architecture routing, unresolved bare GGUF and unique Whisper format routing. The existing _focusRuntimeEngine navigation, targeted scroll and orange neon card highlight remain unchanged.

Source commits: aac63fb0877753345c3e2808458ddd568d4ac7bd, 24d055b5ac440bcc2197ab9f104064555223e251, 1055ba43f3fb5e4b638c0ba19509ce18e6117071, 599fd4bf2fc519d1e717f8c12d64c9ecd2660717, f3513ef33851de6b29036b5bef63ef056f44d145. Flutter tests/analyzer/formatter were not run in this GitHub-only environment; see docs/history/VALIDATION_LOG.md.


Additional regression commit: cb371b5fca846f404ead0f0d5df294d9a28fcb71 adds a positive GGUF family-name resolution case for a Llama repository identity.


Additional fail-closed regression: 7dd679b4460efee13bf3700693177f5ea3468ce9 prevents unsupported diffusion GGUF families (including Flux/SDXL/Qwen-Image) from falling through to llama.cpp; f55f4fe517ad017c75d045e0826b66755a9174a9 covers that behavior in the catalog tests.


## 2026-12-11 — Backend-authoritative engine resolution with explicit reasons

Downloaded Models → **Install engine** no longer re-derives the engine from Desktop-only tables. The Backend inventory (`/models` and `/models/packages`) now publishes `engine_resolution` on every entry: `status` (`resolved`/`unresolved`), `engine_id`, a stable `reason_code`, a human-readable `message` and the `evidence` used (format, task, architecture, library, file count). `required_engine_id` is unchanged and still equals `engine_resolution.engine_id`.

`RuntimeEngineCatalog.resolveDownloadedModel` treats `engine_resolution` as authoritative and additionally verifies that the engine has a card in the bundled catalog. The earlier Desktop heuristics remain only for inventories from an older Backend that does not report `engine_resolution`. When nothing can be selected, the snackbar now shows the exact reason and code instead of the generic "No exact bundled inference engine…" text. Engine-card focus, scroll and the orange neon highlight are unchanged.

Reason codes: `ENGINE_RESOLVED`, `MODEL_PATH_UNAVAILABLE`, `MODEL_FORMAT_UNDETECTED`, `MODEL_TASK_UNDETERMINED`, `GGUF_METADATA_INSUFFICIENT`, `GGUF_ARCHITECTURE_NOT_SERVED`, `GGUF_ARCHITECTURE_UNRECOGNIZED`, `GGUF_TASK_NOT_SERVED`, `NO_BUNDLED_ENGINE_FOR_FORMAT_TASK`, `ENGINE_RESOLUTION_FAILED` (Backend) and `ENGINE_NOT_IN_BUNDLED_CATALOG`, `ENGINE_CATALOG_UNAVAILABLE`, `ENGINE_RESOLUTION_NOT_REPORTED` (Desktop).

Backend evidence now also includes the inspection envelope (format/architecture/task) when model files cannot be listed, and extra `config.json` architecture markers plus Sentence-Transformers files for the task. Source commit: `35d127abef786f958f4e5a54f29517a36180fed0`. Flutter was not available in this environment; see `docs/history/VALIDATION_LOG.md`.


## 2026-12-11 — Silent online engine lookup (no UI change)

When **Install engine** cannot resolve an engine locally and the model has a pinned Hugging Face source, Desktop makes one silent call to `/models/engine-resolution/online` (20 s timeout, de-duplicated per model) and re-resolves with its result via `RuntimeEngineCatalog.resolveWithOnlineResult`. No widget, label, spinner or flow was added or changed; a failed or empty lookup leaves the existing explanatory message. See docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md. Commit: `f260a081a9525d324871f42333d9f94fcacc0533`. Flutter validation pending.

### 2026-12-11 — Online lookup widened (no UI change)

The silent lookup no longer requires a pinned Hugging Face source. Backend (`online_engine_resolution.py`): a pinned source uses its revision; a missing or non-Hugging-Face source falls back to a Hub search that accepts only a repository whose name exactly equals the model name (advisory head metadata, `online_source = online_repository_head`). `engine_requirement.py`: when local files carry no known format marker, the repository file listing supplies the format (local evidence still wins). Desktop `canResolveOnline` now only requires a `model_id`. Backend tests pass; Flutter validation pending.

### 2026-12-11 — Last-resort format detection (no UI change)

`engine_requirement._fallback_format` runs only when no primary marker matched: unusual weight suffixes (`.ckpt`, `.bin` beside `config.json`, `.h5`, `.keras`, `.task`, `.litertlm`), then Hub tags, then `library_name`. Local evidence and declared formats keep precedence. Backend tests pass; Flutter validation pending.

### 2026-12-11 — Content-based format detection (no UI change)

When no name- or suffix-based marker matches, `engine_requirement._sniff_files` reads the first bytes of unrecognized local files (GGUF, safetensors header, TFLite, HDF5, zip/pickle PyTorch) so a model is identified by its content, not its file name. No model-specific data is hardcoded. Backend tests pass; Flutter validation pending.

### 2026-12-11 — Task detection from weights and config (no UI change)

When no task label exists, `engine_requirement` now infers the task from `config.json` `model_type` (language-model families) and from tensor names in the safetensors header (bounded 8 MB read-only: language model, diffusion, speech, embeddings). Explicit labels still win. Backend tests pass; Flutter validation pending.

### 2026-12-11 — Specialty detection for undetected local models (no UI change)

`local_model_provider_sync.annotate_managed_models` previously classified a model only from a whitelist of `config.json` architectures, so models without that file (single safetensors, renamed weights, video/diffusion families such as LTX) appeared as "unclassified". It now falls back to the engine resolver's content- and name-based task detection and maps the task to Provider specialties (text, vision, image, video, speech). Config-based results keep precedence. Backend tests pass; Flutter validation pending.


### 2026-12-14 — ComfyUI native workflow readiness surface (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

Settings now exposes a dedicated ComfyUI Workflows destination. Desktop calls the authenticated `GET /api/v1/comfyui-workflows/status` endpoint through a bounded read-only service, validates the response shape, and displays availability, execution mode, process lifecycle and supported image/video tasks. When Backend reports Trusted Local, Desktop displays the returned Custom Node disclosure, including the absence of OS sandbox, network-egress denial and filesystem confinement. This screen does not configure a PID/port, execute workflows or claim model-backed inference; process attachment remains explicit Backend startup configuration. Focused widget tests were added; Flutter format, test and analyzer validation are pending.


### 2026-12-14 — ComfyUI process attachment from Desktop Settings (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

Settings → ComfyUI Workflows now allows the user to attach an already-running ComfyUI process by entering its PID and API port. The port defaults to 8188 but remains user-editable. Attachment remains disabled until the user explicitly checks the Trusted Local acknowledgement. The screen explains that MYAGENT verifies same-user process ownership, process identity, the exact loopback listener and ComfyUI API; it does not launch, stop or manage the selected process.

The consent text is shown before attachment and states that workflows and Custom Nodes may execute arbitrary code with the user's privileges, without OS sandboxing, network-egress denial or filesystem confinement. On successful attachment, Desktop refreshes the authenticated status response; native graph execution remains disabled until Backend reports the Product available. The UI does not accept arbitrary endpoint URLs or transmit model paths/weights.

Focused screen/service tests were added. Local `flutter test`, targeted `flutter analyze` and repository `git diff --check` remain pending. No local validation PASS is claimed.


### 2026-12-14 — ComfyUI process attachment screen validation accepted

Developer-reported local Flutter validation after the Trusted Local consent-tile Material fix: flutter test test/comfyui_workflows_screen_test.dart passed 8 tests. Repository-root git diff --check f66911eeb26ddc792817bb59cd25c5d86356ca35..HEAD completed without diagnostics. This closes the focused process-attachment screen widget-test checkpoint; Backend attachment tests and model-backed inference remain separate evidence gates. See docs/history/VALIDATION_LOG.md.

### 2026-12-19 — ComfyUI acquisition progress and cancellation (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

The ComfyUI engine card now receives a durable operation snapshot while the official source and dependency bundle are acquired. Desktop polls the existing authenticated Runtime operation endpoint, renders a determinate percentage plus received/expected bytes for the source ZIP when Content-Length is known, and shows an indeterminate bar plus bounded activity count for pip dependency transfer. The dependency phase does not claim a percentage because the current pip non-TTY subprocess path has no reliable total byte count. The existing Cancel action requests cooperative Backend cancellation.

After acquisition completes, Desktop calls the ComfyUI-specific result endpoint; Backend verifies the expected bundle file's type, size and SHA-256 before returning its local path. Desktop then continues with the existing offline install request. The operation snapshot does not expose local paths.

Focused widget regressions cover source byte percentage and the indeterminate dependency phase. Developer-local Dart format, Flutter widget tests/analyzer, Backend tests/Ruff/compileall and live acquisition remain pending. No PASS or real install qualification is claimed.
